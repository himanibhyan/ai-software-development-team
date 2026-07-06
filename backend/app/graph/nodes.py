from __future__ import annotations

import json
from datetime import UTC, datetime

from sqlalchemy import create_engine, text

from app.agents import registry as agent_registry_module
from app.agents.registry import AgentRegistry
from app.config import settings
from app.core.exceptions import AppException
from app.core.logging import get_logger
from app.graph.state import GraphState
from app.graph.validation import validate_artifact
from app.worker.events import EventPublisher

logger = get_logger(__name__)

# Sync engine for writing agent execution records to PostgreSQL
# (same pattern as worker/tasks.py — avoids event-loop conflicts)
_SYNC_DB_URL = settings.DATABASE_URL.replace("+asyncpg", "+psycopg2")
_sync_engine = create_engine(_SYNC_DB_URL, pool_pre_ping=True)

_SKIP_MAP: dict[str, tuple[str, str]] = {
    "requirements": ("requirements", "requirements"),
    "architect": ("architecture", "architecture"),
    "developer": ("development", "source_code"),
    "code_review": ("code_review", "review_report"),
    "tester": ("testing", "test_suite"),
    "documentation": ("documentation", "documentation"),
}


def _should_skip(state: GraphState, agent_name: str) -> bool:
    if not state.get("resume_mode", False):
        return False
    entry = _SKIP_MAP.get(agent_name)
    if entry is None:
        return False
    step_name, artifact_key = entry
    return step_name in state.get("completed_steps", []) and state.get(artifact_key) is not None


def _publisher(state: GraphState) -> EventPublisher:
    return EventPublisher(state["project_id"])


def _get_registry() -> AgentRegistry:
    reg = agent_registry_module.registry
    if reg is None:
        raise AppException("Agent registry not initialized. Call init_registry() during startup.")
    return reg


def _sync_save_agent_execution(
    project_id: str,
    agent_type: str,
    status: str,
    started_at: datetime,
    ended_at: datetime,
    input_tokens: int = 0,
    output_tokens: int = 0,
    error: str | None = None,
) -> None:
    duration_ms = int((ended_at - started_at).total_seconds() * 1000)
    try:
        with _sync_engine.begin() as conn:
            conn.execute(
                text("""
                    INSERT INTO agent_executions
                        (id, project_id, agent_type, status,
                         input_tokens, output_tokens, duration_ms,
                         error, started_at, ended_at)
                    VALUES
                        (gen_random_uuid(), :project_id, :agent_type, :status,
                         :input_tokens, :output_tokens, :duration_ms,
                         CAST(:error AS jsonb), :started_at, :ended_at)
                """),
                {
                    "project_id": project_id,
                    "agent_type": agent_type,
                    "status": status,
                    "input_tokens": input_tokens,
                    "output_tokens": output_tokens,
                    "duration_ms": duration_ms,
                    "error": json.dumps({
                        "message": error or "",
                        "error_type": (
                            "validation_error"
                            if error and "validation" in error.lower()
                            else "execution_error"
                        ),
                    }) if error else None,
                    "started_at": started_at,
                    "ended_at": ended_at,
                },
            )
    except Exception as e:
        logger.warning("agent_execution_save_failed", agent=agent_type, error=str(e))


def _save_step_checkpoint(
    state: GraphState,
    agent_name: str,
    start_time: datetime | None = None,
    duration_ms: int = 0,
    input_tokens: int = 0,
    output_tokens: int = 0,
) -> None:
    from app.services.storage_service import storage_service

    try:
        storage_service.save_checkpoint(
            project_id=state["project_id"],
            state=state,
            description=f"Step completed: {agent_name}",
        )

        execution_log = {
            "timestamp": datetime.now(UTC).isoformat(),
            "agent": agent_name,
            "status": state.get("status", "unknown"),
            "revision": state.get("revision", 0),
            "completed_steps": state.get("completed_steps", []),
            "pending_steps": state.get("pending_steps", []),
            "error_count": len(state.get("errors", [])),
            "warning_count": len(state.get("warnings", [])),
            "duration_ms": duration_ms,
            "started_at": start_time.isoformat() if start_time else None,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
        }
        storage_service.save_execution_log(state["project_id"], execution_log)
    except Exception as e:
        logger.warning("step_checkpoint_failed", agent=agent_name, error=str(e))


def _save_execution_on_error(
    project_id: str,
    agent_type: str,
    error_msg: str,
    start_time: datetime,
) -> None:
    ended_at = datetime.now(UTC)
    _sync_save_agent_execution(
        project_id=project_id,
        agent_type=agent_type,
        status="failed",
        started_at=start_time,
        ended_at=ended_at,
        error=error_msg,
    )
    from app.services.storage_service import storage_service

    try:
        storage_service.save_execution_log(
            project_id,
            {
                "timestamp": ended_at.isoformat(),
                "agent": agent_type,
                "status": "failed",
                "revision": 0,
                "completed_steps": [],
                "pending_steps": [],
                "error_count": 1,
                "warning_count": 0,
                "duration_ms": int((ended_at - start_time).total_seconds() * 1000),
                "started_at": start_time.isoformat(),
                "error": error_msg,
            },
        )
    except Exception as e:
        logger.warning("execution_error_log_failed", agent=agent_type, error=str(e))


async def requirements_node(state: GraphState) -> dict:
    logger.info("node:requirements_agent", project_id=state["project_id"])
    if _should_skip(state, "requirements"):
        logger.info("requirements_agent skipped (resume)")
        return {"current_agent": "requirements"}
    agent = _get_registry().get_agent("requirements")
    pub = _publisher(state)

    start_time = datetime.now(UTC)
    try:
        await pub.agent_started("requirements")
        updates = await agent.process(state)
        errors = validate_artifact("requirements", updates.get("requirements"))
        if errors:
            logger.warning("requirements_validation_issues", errors=errors)
        updates["completed_steps"] = ["requirements"]
        merged = {**state, **updates}
        end_time = datetime.now(UTC)
        tu = (updates.get("token_usage") or [{}])[-1]
        duration_ms = int((end_time - start_time).total_seconds() * 1000)
        pt = tu.get("prompt_tokens", 0)
        ct = tu.get("completion_tokens", 0)

        _save_step_checkpoint(
            merged, "requirements",
            start_time=start_time, duration_ms=duration_ms,
            input_tokens=pt, output_tokens=ct,
        )
        _sync_save_agent_execution(
            project_id=state["project_id"], agent_type="requirements",
            status="completed", started_at=start_time, ended_at=end_time,
            input_tokens=pt, output_tokens=ct,
        )
        await pub.agent_completed("requirements", duration_ms, tu)
        return updates
    except Exception as e:
        logger.error("requirements_node_failed", error=str(e))
        _save_execution_on_error(state["project_id"], "requirements", str(e), start_time)
        await pub.agent_error("requirements", str(e))
        return _error_updates(state, "requirements", str(e))


async def architect_node(state: GraphState) -> dict:
    logger.info("node:architect_agent", project_id=state["project_id"])
    if _should_skip(state, "architect"):
        logger.info("architect_agent skipped (resume)")
        return {"current_agent": "architect"}
    agent = _get_registry().get_agent("architect")
    pub = _publisher(state)

    start_time = datetime.now(UTC)
    try:
        await pub.agent_started("architect")
        updates = await agent.process(state)
        errors = validate_artifact("architect", updates.get("architecture"))
        if errors:
            logger.warning("architecture_validation_issues", errors=errors)
        updates["completed_steps"] = ["architecture"]
        merged = {**state, **updates}
        end_time = datetime.now(UTC)
        tu = (updates.get("token_usage") or [{}])[-1]
        duration_ms = int((end_time - start_time).total_seconds() * 1000)
        pt = tu.get("prompt_tokens", 0)
        ct = tu.get("completion_tokens", 0)

        _save_step_checkpoint(
            merged, "architect",
            start_time=start_time, duration_ms=duration_ms,
            input_tokens=pt, output_tokens=ct,
        )
        _sync_save_agent_execution(
            project_id=state["project_id"], agent_type="architect",
            status="completed", started_at=start_time, ended_at=end_time,
            input_tokens=pt, output_tokens=ct,
        )
        await pub.agent_completed("architect", duration_ms, tu)
        return updates
    except Exception as e:
        logger.error("architect_node_failed", error=str(e))
        _save_execution_on_error(state["project_id"], "architect", str(e), start_time)
        await pub.agent_error("architect", str(e))
        return _error_updates(state, "architecture", str(e))


async def developer_node(state: GraphState) -> dict:
    logger.info(
        "node:developer_agent",
        project_id=state["project_id"],
        rework=state.get("review_report") is not None,
    )
    if _should_skip(state, "developer"):
        logger.info("developer_agent skipped (resume)")
        return {"current_agent": "developer"}
    agent = _get_registry().get_agent("developer")
    pub = _publisher(state)

    start_time = datetime.now(UTC)
    try:
        await pub.agent_started("developer")
        updates = await agent.process(state)
        errors = validate_artifact("developer", updates.get("source_code"))
        if errors:
            logger.warning("developer_validation_issues", errors=errors)
        if "completed_steps" not in updates:
            updates["completed_steps"] = ["development"]
        merged = {**state, **updates}
        end_time = datetime.now(UTC)
        tu = (updates.get("token_usage") or [{}])[-1]
        duration_ms = int((end_time - start_time).total_seconds() * 1000)
        pt = tu.get("prompt_tokens", 0)
        ct = tu.get("completion_tokens", 0)

        _save_step_checkpoint(
            merged, "developer",
            start_time=start_time, duration_ms=duration_ms,
            input_tokens=pt, output_tokens=ct,
        )
        _sync_save_agent_execution(
            project_id=state["project_id"], agent_type="developer",
            status="completed", started_at=start_time, ended_at=end_time,
            input_tokens=pt, output_tokens=ct,
        )
        await pub.agent_completed("developer", duration_ms, tu)
        return updates
    except Exception as e:
        logger.error("developer_node_failed", error=str(e))
        _save_execution_on_error(state["project_id"], "developer", str(e), start_time)
        await pub.agent_error("developer", str(e))
        return _error_updates(state, "development", str(e))


async def code_review_node(state: GraphState) -> dict:
    logger.info(
        "node:code_review_agent",
        project_id=state["project_id"],
        attempt=state.get("review_attempts", 0) + 1,
    )
    if _should_skip(state, "code_review"):
        logger.info("code_review_agent skipped (resume)")
        return {"current_agent": "code_review"}
    agent = _get_registry().get_agent("code_review")
    pub = _publisher(state)

    start_time = datetime.now(UTC)
    try:
        await pub.agent_started("code_review")
        updates = await agent.process(state)
        errors = validate_artifact("code_review", updates.get("review_report"))
        if errors:
            logger.warning("code_review_validation_issues", errors=errors)
        updates["review_attempts"] = state.get("review_attempts", 0) + 1
        updates["completed_steps"] = ["code_review"]
        merged = {**state, **updates}
        end_time = datetime.now(UTC)
        tu = (updates.get("token_usage") or [{}])[-1]
        duration_ms = int((end_time - start_time).total_seconds() * 1000)
        pt = tu.get("prompt_tokens", 0)
        ct = tu.get("completion_tokens", 0)

        _save_step_checkpoint(
            merged, "code_review",
            start_time=start_time, duration_ms=duration_ms,
            input_tokens=pt, output_tokens=ct,
        )
        _sync_save_agent_execution(
            project_id=state["project_id"], agent_type="code_review",
            status="completed", started_at=start_time, ended_at=end_time,
            input_tokens=pt, output_tokens=ct,
        )
        await pub.agent_completed("code_review", duration_ms, tu)
        return updates
    except Exception as e:
        logger.error("code_review_node_failed", error=str(e))
        _save_execution_on_error(state["project_id"], "code_review", str(e), start_time)
        await pub.agent_error("code_review", str(e))
        return _error_updates(state, "code_review", str(e))


async def tester_node(state: GraphState) -> dict:
    logger.info("node:tester_agent", project_id=state["project_id"])
    if _should_skip(state, "tester"):
        logger.info("tester_agent skipped (resume)")
        return {"current_agent": "tester"}
    agent = _get_registry().get_agent("tester")
    pub = _publisher(state)

    start_time = datetime.now(UTC)
    try:
        await pub.agent_started("tester")
        updates = await agent.process(state)
        errors = validate_artifact("tester", updates.get("test_suite"))
        if errors:
            logger.warning("tester_validation_issues", errors=errors)
        updates["completed_steps"] = ["testing"]
        merged = {**state, **updates}
        end_time = datetime.now(UTC)
        tu = (updates.get("token_usage") or [{}])[-1]
        duration_ms = int((end_time - start_time).total_seconds() * 1000)
        pt = tu.get("prompt_tokens", 0)
        ct = tu.get("completion_tokens", 0)

        _save_step_checkpoint(
            merged, "tester",
            start_time=start_time, duration_ms=duration_ms,
            input_tokens=pt, output_tokens=ct,
        )
        _sync_save_agent_execution(
            project_id=state["project_id"], agent_type="tester",
            status="completed", started_at=start_time, ended_at=end_time,
            input_tokens=pt, output_tokens=ct,
        )
        await pub.agent_completed("tester", duration_ms, tu)
        return updates
    except Exception as e:
        logger.error("tester_node_failed", error=str(e))
        _save_execution_on_error(state["project_id"], "tester", str(e), start_time)
        await pub.agent_error("tester", str(e))
        return _error_updates(state, "testing", str(e))


async def documentation_node(state: GraphState) -> dict:
    logger.info("node:documentation_agent", project_id=state["project_id"])
    if _should_skip(state, "documentation"):
        logger.info("documentation_agent skipped (resume)")
        return {"current_agent": "documentation"}
    agent = _get_registry().get_agent("documentation")
    pub = _publisher(state)

    start_time = datetime.now(UTC)
    try:
        await pub.agent_started("documentation")
        updates = await agent.process(state)
        errors = validate_artifact("documentation", updates.get("documentation"))
        if errors:
            logger.warning("documentation_validation_issues", errors=errors)
        updates["completed_steps"] = ["documentation"]
        merged = {**state, **updates}
        end_time = datetime.now(UTC)
        tu = (updates.get("token_usage") or [{}])[-1]
        duration_ms = int((end_time - start_time).total_seconds() * 1000)
        pt = tu.get("prompt_tokens", 0)
        ct = tu.get("completion_tokens", 0)

        _save_step_checkpoint(
            merged, "documentation",
            start_time=start_time, duration_ms=duration_ms,
            input_tokens=pt, output_tokens=ct,
        )
        _sync_save_agent_execution(
            project_id=state["project_id"], agent_type="documentation",
            status="completed", started_at=start_time, ended_at=end_time,
            input_tokens=pt, output_tokens=ct,
        )
        await pub.agent_completed("documentation", duration_ms, tu)
        return updates
    except Exception as e:
        logger.error("documentation_node_failed", error=str(e))
        _save_execution_on_error(state["project_id"], "documentation", str(e), start_time)
        await pub.agent_error("documentation", str(e))
        return _error_updates(state, "documentation", str(e))


async def validate_input_node(state: GraphState) -> dict:
    logger.info("node:validate_input", project_id=state["project_id"])

    if state.get("resume_mode", False):
        logger.info("input validation skipped (resume)")
        return {"status": "running", "revision": state["revision"]}

    if not state["idea"] or len(state["idea"].strip()) < 10:
        error_msg = "Input idea must be at least 10 characters"
        logger.error("input_validation_failed", error=error_msg)
        return {
            "status": "failed",
            "errors": [{"agent": "validator", "message": error_msg}],
            "revision": state["revision"] + 1,
        }

    return {
        "status": "running",
        "revision": state["revision"] + 1,
    }


async def persistence_node(state: GraphState) -> dict:
    from datetime import datetime

    logger.info("node:persistence", project_id=state["project_id"])

    try:
        from app.services.storage_service import storage_service

        storage_service.save_checkpoint(
            project_id=state["project_id"],
            state=state,
            description="Pipeline complete",
        )

        storage_service.save_execution_log(
            state["project_id"],
            {
                "timestamp": datetime.now(UTC).isoformat(),
                "agent": "persistence",
                "status": "completed",
                "revision": state.get("revision", 0),
                "completed_steps": state.get("completed_steps", []),
                "pending_steps": [],
                "error_count": len(state.get("errors", [])),
                "warning_count": len(state.get("warnings", [])),
                "duration_ms": 0,
                "started_at": None,
                "input_tokens": 0,
                "output_tokens": 0,
            },
        )

        source = state.get("source_code")
        if source and isinstance(source, dict):
            files = source.get("files", [])
            if files:
                storage_service.save_generated_code(
                    project_id=state["project_id"],
                    files=files,
                    revision=state.get("revision", 1),
                )

        manifest = {
            "project_id": state["project_id"],
            "status": "completed",
            "revision": state.get("revision", 0),
            "completed_at": datetime.now(UTC).isoformat(),
            "artifacts": {
                k: v is not None
                for k, v in state.items()
                if k in ("requirements", "architecture", "source_code", "test_suite", "documentation", "review_report")
            },
        }
        storage_service.save_manifest(state["project_id"], manifest)

    except Exception as e:
        logger.warning("persistence_node_disk_failed", error=str(e))

    summary = {
        "agent": "persistence",
        "artifacts": {
            k: v is not None
            for k, v in state.items()
            if k in ("requirements", "architecture", "source_code", "test_suite", "documentation", "review_report")
        },
        "total_tokens": sum(t.get("total_tokens", 0) for t in state.get("token_usage", [])),
    }

    return {
        "status": "completed",
        "end_time": datetime.now(UTC).isoformat(),
        "current_agent": None,
        "agent_results": [summary],
        "revision": state["revision"] + 1,
    }


async def error_node(state: GraphState) -> dict:
    from datetime import datetime

    logger.error(
        "node:error_handler",
        project_id=state["project_id"],
        errors=state["errors"],
    )

    return {
        "status": "failed",
        "end_time": datetime.now(UTC).isoformat(),
        "current_agent": None,
        "revision": state["revision"] + 1,
    }


def _error_updates(state: GraphState, step: str, error_msg: str) -> dict:
    return {
        "errors": [{"step": step, "message": error_msg, "agent": state.get("current_agent")}],
        "status": "failed",
        "current_agent": None,
        "revision": state["revision"] + 1,
    }
