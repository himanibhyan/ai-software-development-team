"""Run a single project through the pipeline and save result to a JSON file."""
import asyncio
import os
import sys
import json
import time
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "backend"))
os.chdir(str(Path(__file__).parent))

from app.config import settings
from app.graph.state import create_initial_state
from app.graph.pipeline import get_pipeline
from app.services.llm_service import llm_service
from app.agents.registry import init_registry


async def run_project(project_name: str, idea: str, complexity: str) -> dict:
    state = create_initial_state(idea=idea)
    pipeline = get_pipeline()
    project_id = state["project_id"]
    start = time.time()

    agent_keys = [
        ("requirements", "requirements", "Requirements"),
        ("architecture", "architecture", "Architect"),
        ("developer", "source_code", "Developer"),
        ("code_review", "review_report", "Code Review"),
        ("tester", "test_suite", "Tester"),
        ("documentation", "documentation", "Documentation"),
    ]

    entry = {
        "project": project_name,
        "expected_complexity": complexity,
        "project_id": project_id,
        "agents": {},
        "total_duration_s": 0,
        "overall_status": "unknown",
        "errors": [],
        "warnings_list": [],
        "error": None,
        "retries": {},
    }

    try:
        result = await pipeline.ainvoke(state, {"configurable": {"thread_id": project_id}})
        duration = time.time() - start
        entry["total_duration_s"] = round(duration, 1)
        entry["overall_status"] = result.get("status", "unknown")
        entry["errors"] = list(result.get("errors", []))
        entry["warnings_list"] = list(result.get("warnings", []))

        token_usage = result.get("token_usage", [])

        for agent_type, artifact_key, label in agent_keys:
            artifact = result.get(artifact_key)
            agent_tokens = [t for t in token_usage if t.get("agent") == agent_type]
            agent_errors = [e for e in entry["errors"] if e.get("step") == agent_type or e.get("agent") == agent_type]

            entry["agents"][agent_type] = {
                "success": artifact is not None,
                "has_artifact": artifact is not None,
                "token_usage": agent_tokens[-1] if agent_tokens else {},
                "error_count": len(agent_errors),
                "errors": agent_errors,
            }

        # Count retries per agent from token_usage entries
        for agent_type, _, _ in agent_keys:
            entries_for_agent = [t for t in token_usage if t.get("agent") == agent_type]
            entry["retries"][agent_type] = max(0, len(entries_for_agent) - 1)

        # Compute complexity from source_code if available
        entry["computed_complexity"] = None
        source = result.get("source_code")
        if source and isinstance(source, dict):
            files = source.get("files", [])
            if files:
                from app.agents.developer_agent import DeveloperAgent
                from app.models.domain.project import ProjectFile, ProjectTree
                tree = ProjectTree(
                    root=source.get("root", "app"),
                    files=[ProjectFile(**f) for f in files],
                    dependency_files=source.get("dependency_files", []),
                )
                try:
                    dummy_agent = DeveloperAgent.__new__(DeveloperAgent)
                    dummy_agent._current_state = {}
                    entry["computed_complexity"] = dummy_agent._compute_complexity(tree)
                except Exception:
                    pass

        print(f"  Status: {result.get('status', 'unknown')}")
        print(f"  Duration: {duration:.1f}s")
        print(f"  Complexity: {entry.get('computed_complexity', '?')}")
        for agent_type, artifact_key, label in agent_keys:
            ar = entry["agents"].get(agent_type, {})
            icon = "PASS" if ar.get("success") else "FAIL"
            tu = ar.get("token_usage", {})
            total_t = tu.get("total_tokens", "?")
            errs = ar.get("error_count", 0)
            retries = entry["retries"].get(agent_type, 0)
            print(f"  {icon:5s} {label:15s} tokens={str(total_t):>6s} retries={retries} errs={errs}")

    except Exception as e:
        duration = time.time() - start
        entry["total_duration_s"] = round(duration, 1)
        entry["overall_status"] = "error"
        entry["error"] = str(e)
        print(f"  Pipeline error: {e}")

    output_dir = Path(__file__).parent / "validation_results"
    output_dir.mkdir(exist_ok=True)
    safe_name = project_name.lower().replace(" ", "_").replace("-", "_")
    out_path = output_dir / f"{safe_name}.json"
    out_path.write_text(json.dumps(entry, indent=2, default=str))
    print(f"  Saved: {out_path}")
    return entry


async def main():
    if len(sys.argv) < 3:
        print("Usage: python _run_single.py <project_index> <project_name>")
        print()
        print("Projects:")
        projects = [
            (8, "Emergency Disaster Response Platform", "Build an emergency disaster response platform that enables real-time coordination between first responders, dispatchers, and command centers during natural disasters and large-scale emergencies. The system should support incident reporting, resource tracking (personnel, equipment, supplies), real-time mapping of affected areas, mass notification systems, multi-agency coordination, field data collection, situation status updates, and post-event analysis. It must handle 10,000+ concurrent users during peak events, support offline field operations with sync-on-reconnect, integrate with weather and seismic monitoring APIs, and comply with emergency management standards.", "large"),
            (0, "Smart Habit Tracker", "Build a personal habit tracking application with Python. Users can define habits with daily/weekly frequency, mark them as done with optional notes, track streak counts and completion rates, view progress reports with charts (weekly/monthly), receive reminders for pending habits, and export data to CSV. Store data in SQLite via SQLAlchemy. Provide both CLI and a simple web interface using Flask.", "small"),
            (1, "Kanban Task Manager", "Build a Kanban board web application with FastAPI and SQLAlchemy. Users can create multiple boards with customizable columns (e.g., To Do, In Progress, Done), create and edit tasks with titles, descriptions, priorities (P0-P2), and due dates, drag tasks between columns to update status, assign tasks to team members, add comments to tasks, and view activity logs. Use SQLite for storage and Jinja2 templates for the web UI.", "medium"),
            (2, "Campus Event Management System", "Build a campus event management web application using FastAPI and SQLAlchemy. Users can browse upcoming events by category (academic, sports, cultural, workshop), register for events with ticket limits, create and manage events as organizers with venue and date/time details, receive notifications for event reminders and cancellations, view event calendar with filtering, and submit feedback after events. Store data in SQLite. Use Jinja2 templates for frontend.", "medium"),
            (3, "Blog Platform", "Build a full-featured blog platform with Django. Users can register and log in, create/edit/delete blog posts with Markdown content and tags, publish and schedule posts, browse posts by category and tag, search posts, leave comments, and manage a personal profile with avatar. Include RSS feeds, sitemap, SEO-friendly URLs, and an admin dashboard. Use SQLite for storage.", "large"),
            (4, "AI Resume Analyzer", "Build an AI-powered resume analyzer web application using FastAPI and SQLAlchemy. Users can upload resumes in PDF or DOCX format, the system parses and extracts structured information (name, contact, education, work experience, skills, projects), analyzes resume content against job descriptions and provides match scores, suggests improvements for weak sections, generates ATS compatibility reports, and tracks analysis history. Use NLP techniques for text extraction and analysis. Use SQLite for storage and Jinja2 templates for UI.", "large"),
            (5, "Inventory Management System", "Build an inventory management web application with FastAPI and SQLAlchemy. Users can add and manage products with SKU, name, description, category, price, and quantity, track stock levels with low-stock alerts, record purchase orders and supplier information, manage sales orders and customer information, generate reports on inventory turnover and sales trends, and export data to CSV/Excel. Use SQLite for storage. Use Jinja2 templates for the web interface.", "medium"),
            (6, "Learning Management System", "Build a learning management system web application with Django. Instructors can create courses with modules, lessons, quizzes, and assignments; students can enroll in courses, track progress, submit assignments, take quizzes with auto-grading, and receive certificates upon completion. Include a discussion forum per course, announcement system, gradebook, and admin dashboard. Use SQLite for storage and Django templates for frontend.", "large"),
            (7, "Real-Time Chat Application", "Build a real-time chat application with FastAPI and WebSocket support. Users can register and log in, create chat rooms (public/private), send and receive messages in real-time, see typing indicators, view online user presence, share files and images in chat, search message history, and receive notifications for new messages. Use SQLite via SQLAlchemy for persisting messages and user data. Use Jinja2 templates for the web UI with JavaScript for WebSocket client.", "large"),
        ]
        for idx, name, idea, comp in projects:
            print(f"  {idx}: {name} ({comp})")
        sys.exit(1)

    index = int(sys.argv[1])
    name = sys.argv[2]

    projects = [
        (8, "Emergency Disaster Response Platform", "Build an emergency disaster response platform that enables real-time coordination between first responders, dispatchers, and command centers during natural disasters and large-scale emergencies. The system should support incident reporting, resource tracking (personnel, equipment, supplies), real-time mapping of affected areas, mass notification systems, multi-agency coordination, field data collection, situation status updates, and post-event analysis. It must handle 10,000+ concurrent users during peak events, support offline field operations with sync-on-reconnect, integrate with weather and seismic monitoring APIs, and comply with emergency management standards.", "large"),
        (0, "Smart Habit Tracker", "Build a personal habit tracking application with Python. Users can define habits with daily/weekly frequency, mark them as done with optional notes, track streak counts and completion rates, view progress reports with charts (weekly/monthly), receive reminders for pending habits, and export data to CSV. Store data in SQLite via SQLAlchemy. Provide both CLI and a simple web interface using Flask.", "small"),
        (1, "Kanban Task Manager", "Build a Kanban board web application with FastAPI and SQLAlchemy. Users can create multiple boards with customizable columns (e.g., To Do, In Progress, Done), create and edit tasks with titles, descriptions, priorities (P0-P2), and due dates, drag tasks between columns to update status, assign tasks to team members, add comments to tasks, and view activity logs. Use SQLite for storage and Jinja2 templates for the web UI.", "medium"),
        (2, "Campus Event Management System", "Build a campus event management web application using FastAPI and SQLAlchemy. Users can browse upcoming events by category (academic, sports, cultural, workshop), register for events with ticket limits, create and manage events as organizers with venue and date/time details, receive notifications for event reminders and cancellations, view event calendar with filtering, and submit feedback after events. Store data in SQLite. Use Jinja2 templates for frontend.", "medium"),
        (3, "Blog Platform", "Build a full-featured blog platform with Django. Users can register and log in, create/edit/delete blog posts with Markdown content and tags, publish and schedule posts, browse posts by category and tag, search posts, leave comments, and manage a personal profile with avatar. Include RSS feeds, sitemap, SEO-friendly URLs, and an admin dashboard. Use SQLite for storage.", "large"),
        (4, "AI Resume Analyzer", "Build an AI-powered resume analyzer web application using FastAPI and SQLAlchemy. Users can upload resumes in PDF or DOCX format, the system parses and extracts structured information (name, contact, education, work experience, skills, projects), analyzes resume content against job descriptions and provides match scores, suggests improvements for weak sections, generates ATS compatibility reports, and tracks analysis history. Use NLP techniques for text extraction and analysis. Use SQLite for storage and Jinja2 templates for UI.", "large"),
        (5, "Inventory Management System", "Build an inventory management web application with FastAPI and SQLAlchemy. Users can add and manage products with SKU, name, description, category, price, and quantity, track stock levels with low-stock alerts, record purchase orders and supplier information, manage sales orders and customer information, generate reports on inventory turnover and sales trends, and export data to CSV/Excel. Use SQLite for storage. Use Jinja2 templates for the web interface.", "medium"),
        (6, "Learning Management System", "Build a learning management system web application with Django. Instructors can create courses with modules, lessons, quizzes, and assignments; students can enroll in courses, track progress, submit assignments, take quizzes with auto-grading, and receive certificates upon completion. Include a discussion forum per course, announcement system, gradebook, and admin dashboard. Use SQLite for storage and Django templates for frontend.", "large"),
        (7, "Real-Time Chat Application", "Build a real-time chat application with FastAPI and WebSocket support. Users can register and log in, create chat rooms (public/private), send and receive messages in real-time, see typing indicators, view online user presence, share files and images in chat, search message history, and receive notifications for new messages. Use SQLite via SQLAlchemy for persisting messages and user data. Use Jinja2 templates for the web UI with JavaScript for WebSocket client.", "large"),
    ]

    matched = [p for p in projects if p[0] == index and p[1] == name]
    if not matched:
        print(f"Project '{name}' (index {index}) not found")
        sys.exit(1)

    _, pname, pidea, pcomp = matched[0]

    print("=" * 60)
    print(f"VALIDATION ROUND 2 — {pname} ({pcomp})")
    print("=" * 60)
    print(f"LLM model: {settings.OPENAI_MODEL}")
    print()

    print("Initializing LLM service and agent registry...")
    await llm_service.initialize()
    if not llm_service.is_available:
        print("ERROR: LLM service not available. Check API key.")
        sys.exit(1)
    init_registry(llm_service)
    print("LLM ready. Compiling pipeline...")
    get_pipeline()
    print("Pipeline ready.")
    print()

    result = await run_project(pname, pidea, pcomp)
    print(f"\nDone: {result['overall_status']}")


if __name__ == "__main__":
    asyncio.run(main())
