"""Run Requirements Agent with the 'Emergency Disaster Response Platform' prompt."""
import asyncio
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "backend"))
os.chdir(str(Path(__file__).parent))

from app.config import settings
from app.agents.requirements_agent import RequirementsAgent
from app.graph.state import create_initial_state
from app.services.llm_service import llm_service
from app.agents.registry import init_registry

DISASTER_RESPONSE_PROMPT = """Build an emergency disaster response platform that enables real-time coordination between first responders, dispatchers, and command centers during natural disasters and large-scale emergencies. The system should support incident reporting, resource tracking (personnel, equipment, supplies), real-time mapping of affected areas, mass notification systems, multi-agency coordination, field data collection, situation status updates, and post-event analysis. It must handle 10,000+ concurrent users during peak events, support offline field operations with sync-on-reconnect, integrate with weather and seismic monitoring APIs, and comply with emergency management standards."""


async def main():
    print("=" * 70)
    print("DISASTER RESPONSE: Requirements Agent Diagnostic")
    print("=" * 70)
    print(f"LLM Model: {settings.OPENAI_MODEL}")
    print(f"Base URL: {settings.OPENAI_BASE_URL}")
    print(f"API Key available: {bool(settings.OPENAI_API_KEY)}")
    print()

    # Initialize LLM
    print("Initializing LLM service...")
    await llm_service.initialize()
    if not llm_service.is_available:
        print("ERROR: LLM service not available!")
        sys.exit(1)
    print("LLM service ready.")
    print()

    # Create agent
    agent = RequirementsAgent(llm_service=llm_service)
    agent.max_retries = 3  # allow more retries for diagnostic

    # Create state
    state = create_initial_state(idea=DISASTER_RESPONSE_PROMPT)

    print(f"Project ID: {state['project_id']}")
    print(f"Idea length: {len(state['idea'])} chars")
    print()

    # Check the prompt
    user_prompt = agent.build_user_prompt(state)
    print(f"--- PROMPT (first 500 chars) ---")
    print(user_prompt[:500])
    print("...")
    print(f"Prompt total length: {len(user_prompt)} chars")
    print()

    # Run the agent
    print("--- RUNNING AGENT ---")
    try:
        result = await agent.process(state)
        req = result.get("requirements", {})
        token_usage = result.get("token_usage", [])

        print("AGENT SUCCEEDED!")
        print(f"  FR count: {len(req.get('functional_requirements', []))}")
        print(f"  NFR count: {len(req.get('non_functional_requirements', []))}")
        print(f"  US count: {len(req.get('user_stories', []))}")
        print(f"  Constraints: {len(req.get('constraints', []))}")
        print(f"  Assumptions: {len(req.get('assumptions', []))}")
        print(f"  Token usage: {token_usage}")
        print()

        # Save full output
        out_path = Path(__file__).parent / "validation_results" / "disaster_response_requirements.json"
        out_path.parent.mkdir(exist_ok=True)
        out_path.write_text(json.dumps(req, indent=2, default=str))
        print(f"Full requirements saved to: {out_path}")

    except Exception as e:
        print(f"AGENT FAILED: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()
        print()
        print(f"Last errors: {agent._last_errors}")
        print(f"Last warnings: {agent._last_warnings}")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
