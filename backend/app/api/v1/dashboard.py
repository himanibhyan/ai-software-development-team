from __future__ import annotations

import json
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import verify_auth
from app.config import settings
from app.core.logging import get_logger
from app.db.session import get_db_session
from app.models.db.artifact import ArtifactModel
from app.models.db.execution import ExecutionModel
from app.models.db.project import ProjectModel
from app.services.storage_service import storage_service

logger = get_logger(__name__)

router = APIRouter(dependencies=[Depends(verify_auth)])

AGENT_EXECUTION_ORDER = [
    "requirements",
    "architect",
    "developer",
    "code_review",
    "tester",
    "documentation",
]


@router.get("/metrics", tags=["Metrics"])
async def get_metrics(
    session: AsyncSession = Depends(get_db_session),
) -> dict:
    """Return aggregate metrics across all projects."""
    total = await session.scalar(select(func.count()).select_from(ProjectModel))
    running = await session.scalar(
        select(func.count()).select_from(ProjectModel).where(ProjectModel.status.in_(["running", "refining"]))
    )
    completed = await session.scalar(
        select(func.count()).select_from(ProjectModel).where(ProjectModel.status == "completed")
    )
    failed = await session.scalar(
        select(func.count()).select_from(ProjectModel).where(ProjectModel.status == "failed")
    )
    pending = await session.scalar(
        select(func.count()).select_from(ProjectModel).where(ProjectModel.status == "pending")
    )
    total_artifacts = await session.scalar(select(func.count()).select_from(ArtifactModel))

    avg_gen_time = await session.scalar(
        select(
            func.avg(
                func.extract("epoch", ProjectModel.completed_at - ProjectModel.created_at)
            )
        ).where(
            ProjectModel.status == "completed",
            ProjectModel.completed_at.isnot(None),
            ProjectModel.created_at.isnot(None),
        )
    )

    return {
        "total_projects": total or 0,
        "running_projects": running or 0,
        "completed_projects": completed or 0,
        "failed_projects": failed or 0,
        "pending_projects": pending or 0,
        "total_artifacts": total_artifacts or 0,
        "average_generation_time_seconds": round(avg_gen_time, 2) if avg_gen_time else 0,
    }


@router.get("/projects/{project_id}/executions", tags=["Dashboard"])
async def get_project_executions(
    project_id: UUID,
    session: AsyncSession = Depends(get_db_session),
) -> dict:
    """Return per-agent execution data for a project.

    Primary source: agent_executions table (populated by each agent node
    during pipeline execution). Falls back to NDJSON logs for projects
    that ran before the table was populated.
    """
    project = await session.execute(
        select(ProjectModel)
        .options(selectinload(ProjectModel.artifacts))
        .where(ProjectModel.id == project_id)
    )
    project = project.scalar_one_or_none()
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project {project_id} not found",
        )

    project_status = project.status.value if hasattr(project.status, "value") else project.status

    # Fetch execution records from DB
    result = await session.execute(
        select(ExecutionModel)
        .where(ExecutionModel.project_id == project_id)
        .order_by(ExecutionModel.started_at.asc())
    )
    db_executions = result.scalars().all()

    # Build lookup: agent_type -> execution record
    exec_by_agent: dict[str, ExecutionModel] = {}
    for ex in db_executions:
        exec_by_agent[ex.agent_type] = ex

    # Fetch NDJSON log entries as fallback
    ndjson_logs = storage_service.load_execution_logs(str(project_id))

    # Build artifact map from project_artifacts table
    artifact_map: dict[str, bool] = {}
    for a in project.artifacts:
        artifact_map[a.agent_type] = True

    executions = []
    for agent in AGENT_EXECUTION_ORDER:
        db_ex = exec_by_agent.get(agent)
        artifact_generated = artifact_map.get(agent, False)

        if db_ex:
            started_at = db_ex.started_at.isoformat() if db_ex.started_at else None
            ended_at = db_ex.ended_at.isoformat() if db_ex.ended_at else None
            exec_status = db_ex.status
            duration_ms = db_ex.duration_ms or 0
            error_count = 1 if db_ex.error else 0
        else:
            # Fallback: derive from NDJSON logs
            agent_logs = [e for e in ndjson_logs if e.get("agent") == agent]
            started_at = None
            ended_at = None
            exec_status = "pending"
            duration_ms = 0
            error_count = 0

            if agent_logs:
                last_log = agent_logs[-1]
                started_at = last_log.get("started_at")
                ended_at = last_log.get("timestamp")
                duration_ms = last_log.get("duration_ms", 0)
                error_count = last_log.get("error_count", 0)
                log_status = last_log.get("status", "unknown")
                if log_status == "failed" or error_count > 0:
                    exec_status = "failed"
                elif log_status == "completed":
                    exec_status = "completed"
                elif project_status in ("running", "refining"):
                    exec_status = "running"

            # Infer status for failed projects with no logs/artifacts
            if project_status == "failed" and not artifact_generated and not agent_logs:
                exec_status = "failed"

        exec_entry: dict = {
            "agent_type": agent,
            "status": exec_status,
            "started_at": started_at,
            "completed_at": ended_at,
            "duration_ms": duration_ms,
            "artifact_generated": artifact_generated,
            "error_count": error_count,
        }
        if db_ex and db_ex.error:
            exec_entry["error_message"] = (db_ex.error or {}).get("message", "")
            exec_entry["error_type"] = (db_ex.error or {}).get("error_type", "")
        executions.append(exec_entry)

    return {
        "project_id": str(project_id),
        "project_status": project_status,
        "executions": executions,
    }


@router.get("/projects/{project_id}/logs", tags=["Dashboard"])
async def get_project_logs(
    project_id: UUID,
    limit: int = 100,
) -> dict:
    """Return execution log entries for a project.

    Reads from the NDJSON execution log file written by the pipeline.
    """
    logs = storage_service.load_execution_logs(str(project_id))

    return {
        "project_id": str(project_id),
        "total": len(logs),
        "entries": logs[-limit:],
    }


@router.get("/projects/{project_id}/failed-dumps", tags=["Dashboard"])
async def get_failed_agent_dumps(
    project_id: UUID,
) -> list[dict]:
    """List failed agent output dump files for a project."""
    from pathlib import Path

    failed_dir = Path(settings.STORAGE_ROOT or "/app") / "storage" / "logs" / "failed_agents"
    if not failed_dir.is_dir():
        return []

    slug = str(project_id)[:8]
    dumps: list[dict] = []
    for f in sorted(failed_dir.iterdir(), reverse=True):
        if slug in f.name and f.suffix == ".json":
            try:
                data = json.loads(f.read_text())
                dumps.append({
                    "filename": f.name,
                    "timestamp": data.get("timestamp", ""),
                    "agent": data.get("agent", ""),
                    "attempt": data.get("attempt", 0),
                    "error": data.get("error", ""),
                    "has_stack_trace": bool(data.get("stack_trace")),
                    "has_system_prompt": bool(data.get("system_prompt")),
                    "has_user_prompt": bool(data.get("user_prompt")),
                    "has_raw_response": bool(data.get("raw_response")),
                })
            except Exception:
                continue
    return dumps


@router.get("/projects/{project_id}/failed-dumps/{filename}", tags=["Dashboard"])
async def get_failed_agent_dump_detail(
    _project_id: UUID,
    filename: str,
) -> dict:
    """Return the full content of a failed agent dump file."""
    from pathlib import Path

    failed_dir = Path(settings.STORAGE_ROOT or "/app") / "storage" / "logs" / "failed_agents"
    file_path = failed_dir / filename
    if not file_path.is_file() or not file_path.name.endswith(".json"):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Dump file {filename} not found",
        )
    try:
        return json.loads(file_path.read_text())
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to read dump file: {e}",
        ) from e
