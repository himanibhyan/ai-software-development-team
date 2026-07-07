from __future__ import annotations

import json
import traceback
from abc import ABC, abstractmethod
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ValidationError

from app.config import settings
from app.core.exceptions import AgentException
from app.core.logging import get_logger
from app.graph.state import GraphState
from app.models.domain.enums import AgentType
from app.services.llm_service import LLMService

logger = get_logger(__name__)

FAILED_OUTPUTS_DIR = Path(settings.STORAGE_ROOT or "/app") / "storage" / "logs" / "failed_agents"


def _save_failed_output(
    project_id: str, agent_type: str, attempt: int,
    system_prompt: str, user_prompt: str, raw_response: str | None,
    error: str, stack_trace: str | None = None,
) -> None:
    """Persist a failed agent output to disk for post-mortem debugging."""
    FAILED_OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(UTC).strftime("%Y%m%d_%H%M%S")
    slug = project_id[:8]
    dump_file = FAILED_OUTPUTS_DIR / f"{timestamp}_{slug}_{agent_type}_attempt_{attempt}.json"
    try:
        dump_file.write_text(
            json.dumps(
                {
                    "timestamp": timestamp,
                    "project_id": project_id,
                    "agent": agent_type,
                    "attempt": attempt,
                    "error": error,
                    "stack_trace": stack_trace,
                    "system_prompt": system_prompt,
                    "user_prompt": user_prompt,
                    "raw_response": raw_response,
                },
                indent=2,
            )
        )
        logger.info("failed_output_saved", path=str(dump_file))
    except Exception as e:
        logger.warning("failed_output_save_error", error=str(e))


class BaseAgent(ABC):
    """Abstract base class for all agents in the pipeline.

    Each agent:
    1. Reads relevant context from shared state
    2. Calls the LLM with a domain-specific system prompt
    3. Validates and parses the structured output
    4. Returns state updates to be merged by LangGraph
    """

    # Maps agent_type → shared state field name
    STATE_FIELD_MAP: dict[AgentType, str] = {
        AgentType.REQUIREMENTS: "requirements",
        AgentType.ARCHITECT: "architecture",
        AgentType.DEVELOPER: "source_code",
        AgentType.CODE_REVIEW: "review_report",
        AgentType.TESTER: "test_suite",
        AgentType.DOCUMENTATION: "documentation",
    }

    def __init__(self, llm_service: LLMService) -> None:
        self.llm = llm_service
        self.max_retries: int = 2
        self._last_errors: list[str] | None = None
        self._last_warnings: list[str] | None = None

    @property
    @abstractmethod
    def agent_type(self) -> AgentType: ...

    @property
    @abstractmethod
    def system_prompt(self) -> str: ...

    @property
    @abstractmethod
    def output_model(self) -> type[BaseModel]: ...

    @property
    def max_tokens(self) -> int | None:
        return None

    def build_user_prompt(self, state: GraphState) -> str:
        """Build the user prompt from current state context."""
        context_parts = [f"## Software Idea\n{state['idea']}"]
        if state.get("constraints"):
            context_parts.append(f"## Constraints\n{state['constraints']}")
        return "\n\n".join(context_parts)

    async def process(self, state: GraphState) -> dict[str, Any]:
        agent_type = self.agent_type.value
        project_id = state["project_id"]
        logger.info("agent_started", agent_type=agent_type, project_id=project_id)

        for attempt in range(self.max_retries + 1):
            user_prompt = self.build_user_prompt(state)
            try:
                logger.debug(
                    "agent_prompt",
                    agent_type=agent_type,
                    project_id=project_id,
                    attempt=attempt + 1,
                    system_prompt_length=len(self.system_prompt),
                    user_prompt_length=len(user_prompt),
                    user_prompt_preview=user_prompt[:500],
                )

                parsed, token_usage = await self.llm.generate(
                    system_prompt=self.system_prompt,
                    user_prompt=user_prompt,
                    response_model=self.output_model,
                    max_tokens=self.max_tokens,
                )

                self._last_errors = None
                self._last_warnings = None
                validated = self._validate_output(parsed)
                if self._last_warnings:
                    for w in self._last_warnings:
                        logger.warning(
                            "agent_validation_warning", agent_type=agent_type, warning=w, project_id=project_id
                        )
                updates = self._build_state_updates(state, validated, token_usage)

                logger.info(
                    "agent_completed",
                    agent_type=agent_type,
                    project_id=project_id,
                    attempt=attempt + 1,
                    token_usage=token_usage,
                    warning_count=len(self._last_warnings) if self._last_warnings else 0,
                )

                return updates

            except (ValidationError, ValueError) as e:
                self._last_errors = [str(e)]
                logger.warning(
                    "agent_validation_error",
                    agent_type=agent_type,
                    attempt=attempt + 1,
                    error=str(e),
                    project_id=project_id,
                )
                if attempt >= self.max_retries:
                    raw = getattr(e, "details", {}).get("raw_content", None) if hasattr(e, "details") else None
                    _save_failed_output(
                        project_id=project_id,
                        agent_type=agent_type,
                        attempt=attempt + 1,
                        system_prompt=self.system_prompt,
                        user_prompt=user_prompt,
                        raw_response=raw if raw else str(e),
                        error=str(e),
                        stack_trace=traceback.format_exc(),
                    )
                    raise AgentException(
                        agent_type=agent_type,
                        message=f"Validation failed after {self.max_retries + 1} attempts: {e}",
                    ) from e

            except Exception as e:
                self._last_errors = [str(e)]
                logger.error(
                    "agent_execution_error",
                    agent_type=agent_type,
                    attempt=attempt + 1,
                    error=str(e),
                    project_id=project_id,
                )
                if attempt >= self.max_retries:
                    raw = getattr(e, "details", {}).get("raw_content", None) if hasattr(e, "details") else None
                    _save_failed_output(
                        project_id=project_id,
                        agent_type=agent_type,
                        attempt=attempt + 1,
                        system_prompt=self.system_prompt,
                        user_prompt=user_prompt,
                        raw_response=raw if raw else str(e),
                        error=str(e),
                        stack_trace=traceback.format_exc(),
                    )
                    raise AgentException(
                        agent_type=agent_type,
                        message=f"Execution failed after {self.max_retries + 1} attempts: {e}",
                    ) from e

        raise AgentException(
            agent_type=agent_type,
            message=f"Process exited loop without returning after {self.max_retries + 1} attempts",
        )

    def _validate_output(self, output: BaseModel) -> BaseModel:
        """Validate the agent's output. Override for domain-specific checks."""
        return output

    def _state_field(self) -> str:
        """Get the shared state field name for this agent's output."""
        return self.STATE_FIELD_MAP.get(self.agent_type, self.agent_type.value)

    def _build_state_updates(
        self,
        state: GraphState,
        output: BaseModel,
        token_usage: dict[str, int],
    ) -> dict[str, Any]:
        """Build state updates from validated output.

        Includes:
        - The generated artifact (serialized to dict)
        - Current agent type for tracking
        - Incremented revision number
        - Token usage for cost tracking
        """
        field = self._state_field()
        updates: dict[str, Any] = {
            field: output.model_dump(),
            "current_agent": self.agent_type.value,
            "revision": state["revision"] + 1,
        }
        if token_usage:
            updates["token_usage"] = [
                {
                    "agent": self.agent_type.value,
                    **token_usage,
                }
            ]
        return updates
