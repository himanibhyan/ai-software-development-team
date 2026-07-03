from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import verify_auth
from app.core.logging import get_logger
from app.db.session import get_db_session
from app.models.db.artifact import ArtifactModel
from app.models.db.project import ProjectModel
from app.services.storage_service import storage_service

logger = get_logger(__name__)

router = APIRouter(dependencies=[Depends(verify_auth)])


@router.get("/metrics", tags=["Metrics"])
async def get_metrics(
    session: AsyncSession = Depends(get_db_session),
) -> dict:
    """Return aggregate metrics across all projects.

    Computes project counts by status, total artifacts, and average
    generation time for completed projects.
    """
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

    Reads from execution logs on disk, which are populated by the
    pipeline after every agent step. Complements the per-agent
    artifact data from the project detail endpoint.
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

    logs = storage_service.load_execution_logs(str(project_id))

    agent_steps = [
        "requirements",
        "architect",
        "developer",
        "code_review",
        "tester",
        "documentation",
    ]

    artifact_map: dict[str, bool] = {}
    for a in project.artifacts:
        artifact_map[a.agent_type] = True

    executions = []
    for agent in agent_steps:
        agent_logs = [e for e in logs if e.get("agent") == agent]

        started_at = None
        completed_at = None
        status = "pending"
        error_count = 0
        duration_ms = 0

        if agent_logs:
            completed_at = agent_logs[-1].get("timestamp")
            status = "completed" if artifact_map.get(agent) else "completed"
            error_count = agent_logs[-1].get("error_count", 0)
            raw_ms = agent_logs[-1].get("duration_ms", 0)
            if raw_ms:
                duration_ms = raw_ms

        artifact_generated = artifact_map.get(agent, False)

        if project.status == "failed" and not artifact_generated:
            checkpoint_logs = [e for e in logs if e.get("agent") == agent]
            if not checkpoint_logs:
                status = "failed"
            elif error_count > 0 or not artifact_generated:
                status = "failed"

        if project.status == "running" and not artifact_generated:
            status = "running"

        executions.append({
            "agent_type": agent,
            "status": status,
            "started_at": started_at,
            "completed_at": completed_at,
            "duration_ms": duration_ms,
            "artifact_generated": artifact_generated,
            "error_count": error_count,
        })

    return {
        "project_id": str(project_id),
        "project_status": project.status.value if hasattr(project.status, "value") else project.status,
        "executions": executions,
    }


@router.get("/projects/{project_id}/logs", tags=["Dashboard"])
async def get_project_logs(
    project_id: UUID,
    limit: int = 100,
) -> dict:
    """Return execution log entries for a project.

    Reads from the NDJSON execution log file written by the pipeline.
    Entries are ordered chronologically (oldest first).
    """
    logs = storage_service.load_execution_logs(str(project_id))

    return {
        "project_id": str(project_id),
        "total": len(logs),
        "entries": logs[-limit:],
    }
