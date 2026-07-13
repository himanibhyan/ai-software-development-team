"""Temporary benchmark runner — invokes the full agent pipeline for all 5 projects."""
import asyncio
import os
import sys
import json
import time
from datetime import UTC, datetime
from pathlib import Path

# Ensure we can import from backend/
sys.path.insert(0, str(Path(__file__).parent / "backend"))
os.chdir(str(Path(__file__).parent))

from app.config import settings
from app.graph.state import create_initial_state, GraphState
from app.graph.pipeline import get_pipeline
from app.services.llm_service import llm_service
from app.agents.registry import init_registry

BENCHMARK_PROJECTS = [
    {
        "name": "Expense Tracker",
        "idea": "Build a CLI expense tracking app that lets users add, list, categorize, and summarize expenses with SQLite storage. Users can add expenses with amount, category, and date, view spending summaries by category and month, and export data to CSV.",
        "complexity": "small",
    },
    {
        "name": "Habit Tracker",
        "idea": "Build a personal habit tracking CLI app with streaks. Users can define habits with daily/weekly frequency, mark them as done, track streak counts, and view progress reports. Data persisted in SQLite.",
        "complexity": "small",
    },
    {
        "name": "URL Shortener",
        "idea": "Build a URL shortening web service with FastAPI. Users can submit long URLs and receive short codes, visit short URLs to be redirected, track click counts, and list all created short links. Store mappings in SQLite via SQLAlchemy.",
        "complexity": "medium",
    },
    {
        "name": "Kanban Board",
        "idea": "Build a Kanban board web application with FastAPI and SQLAlchemy. Users can create boards with columns (To Do, In Progress, Done), create and drag tasks between columns, assign priorities and due dates, and collaborate with team members via comments.",
        "complexity": "medium",
    },
    {
        "name": "Blog Platform",
        "idea": "Build a full-featured blog platform with Django. Users can register and log in, create/edit/delete blog posts with Markdown content and tags, publish and schedule posts, browse posts by category and tag, search posts, and leave comments. Include RSS feeds, sitemap, and SEO-friendly URLs.",
        "complexity": "large",
    },
]


results = []


async def run_project(project):
    print(f"\n{'='*60}")
    print(f"Running: {project['name']} ({project['complexity']})")
    print(f"{'='*60}")

    state = create_initial_state(idea=project["idea"])

    pipeline = get_pipeline()
    project_id = state["project_id"]
    start = time.time()

    agent_results = {
        "project": project["name"],
        "complexity": project["complexity"],
        "project_id": project_id,
        "agents": {},
        "total_duration_s": 0,
        "overall_status": "unknown",
        "warnings": [],
    }

    try:
        result = await pipeline.ainvoke(state, {"configurable": {"thread_id": project_id}})
        duration = time.time() - start
        agent_results["total_duration_s"] = round(duration, 1)
        agent_results["overall_status"] = result.get("status", "unknown")
        agent_results["warnings"] = result.get("warnings", [])

        for agent_type in ["requirements", "architecture", "developer", "code_review", "tester", "documentation"]:
            key_map = {
                "requirements": "requirements",
                "architecture": "architecture",
                "developer": "source_code",
                "code_review": "review_report",
                "tester": "test_suite",
                "documentation": "documentation",
            }
            artifact_key = key_map[agent_type]
            artifact = result.get(artifact_key)
            token_usage = result.get("token_usage", [])

            agent_tokens = [t for t in token_usage if t.get("agent") == agent_type]

            agent_results["agents"][agent_type] = {
                "success": artifact is not None,
                "has_artifact": artifact is not None,
                "token_usage": agent_tokens[-1] if agent_tokens else {},
            }

        print(f"  Status: {result.get('status', 'unknown')}")
        print(f"  Duration: {duration:.1f}s")
        for agent_type, ar in agent_results["agents"].items():
            icon = "PASS" if ar["success"] else "FAIL"
            tu = ar.get("token_usage", {})
            print(f"  {icon:5s} {agent_type:20s} tokens={tu.get('total_tokens', '?')}")

    except Exception as e:
        duration = time.time() - start
        agent_results["total_duration_s"] = round(duration, 1)
        agent_results["overall_status"] = "error"
        agent_results["error"] = str(e)
        print(f"  Pipeline error: {e}")

    results.append(agent_results)
    print(f"{'='*60}\n")
    return agent_results


def generate_report():
    print("\n\n")
    print("=" * 70)
    print("BENCHMARK RESULTS — ROUND 2")
    print("=" * 70)

    total = len(results)
    passed = sum(1 for r in results if r["overall_status"] == "completed")
    failed = total - passed

    print(f"\n## Overall Pipeline Success Rate: {passed}/{total} ({passed/total*100:.0f}%)")

    # Per-project
    print(f"\n## Per-Project Results")
    for r in results:
        status = "PASS" if r["overall_status"] == "completed" else "FAIL"
        print(f"\n### {r['project']} — {status} ({r['complexity']})")
        print(f"  Status: {r['overall_status']}")
        print(f"  Duration: {r['total_duration_s']}s")
        for agent_type in ["requirements", "architecture", "developer", "code_review", "tester", "documentation"]:
            ar = r["agents"].get(agent_type, {})
            icon = "PASS" if ar.get("success") else "FAIL"
            tokens = ar.get("token_usage", {}).get("total_tokens", "?")
            print(f"  {icon:5s} {agent_type:20s} tokens={tokens}")
        if r.get("error"):
            print(f"  ERROR: {r['error']}")

    # Agent failure rates
    print(f"\n## Agent Failure Rates")
    for agent_type in ["requirements", "architecture", "developer", "code_review", "tester", "documentation"]:
        agent_passes = sum(1 for r in results if r["agents"].get(agent_type, {}).get("success"))
        rate = agent_passes / total * 100
        print(f"  {agent_type:20s}: {agent_passes}/{total} ({rate:.0f}%)")

    # Success by complexity
    print(f"\n## Success Rate by Complexity")
    for complexity in ["small", "medium", "large"]:
        projs = [r for r in results if r["complexity"] == complexity]
        if projs:
            passes = sum(1 for r in projs if r["overall_status"] == "completed")
            print(f"  {complexity:8s}: {passes}/{len(projs)} ({passes/len(projs)*100:.0f}%)")

    # Comparison
    print(f"\n## Comparison vs Previous Benchmark")
    print(f"  Previous success rate: 60% (3/5 projects)")
    print(f"  New success rate:      {passed}/{total} ({passed/total*100:.0f}%)")
    improvement = (passed / total * 100) - 60
    print(f"  Improvement:           {improvement:+.0f} percentage points")

    # Root causes for failures
    failures = [r for r in results if r["overall_status"] != "completed"]
    if failures:
        print(f"\n## Root Causes for Remaining Failures")
        for r in failures:
            print(f"\n### {r['project']}")
            if r.get("error"):
                print(f"  Error: {r['error']}")
            failed_agents = [a for a, ar in r["agents"].items() if not ar.get("success")]
            print(f"  Failed agents: {', '.join(failed_agents)}")

    print(f"\n{'='*70}\n")


async def main():
    print("Initializing LLM service and agent registry...")
    await llm_service.initialize()
    if not llm_service.is_available:
        print("ERROR: LLM service not available. Check API key.")
        sys.exit(1)
    init_registry(llm_service)
    print(f"LLM ready (model={settings.OPENAI_MODEL})")

    # Pre-compile pipeline
    print("Compiling pipeline...")
    get_pipeline()

    for project in BENCHMARK_PROJECTS:
        await run_project(project)

    generate_report()


if __name__ == "__main__":
    asyncio.run(main())
