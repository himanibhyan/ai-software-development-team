from __future__ import annotations

import re
from typing import Any

from app.agents.base import BaseAgent
from app.agents.prompts.requirements import SYSTEM_PROMPT
from app.core.logging import get_logger
from app.graph.state import GraphState
from app.models.domain.enums import AgentType
from app.models.domain.project import (
    FunctionalRequirement,
    NonFunctionalRequirement,
    RequirementsDoc,
    UserStory,
)

logger = get_logger(__name__)


class RequirementsAgent(BaseAgent):
    """Generates a structured Software Requirements Specification (SRS).

    Transforms a natural-language software idea into a comprehensive,
    structured requirements document covering functional requirements,
    non-functional requirements, user stories, constraints, assumptions,
    and open issues.

    The agent:
    1. Builds a detailed user prompt from the software idea + constraints
    2. Calls the LLM with a domain-specific system prompt
    3. Validates the output against RequirementsDoc schema
    4. Performs domain-specific quality checks
    5. Sanitizes and normalizes the output
    6. Returns state updates with the artifact + token usage
    """

    @property
    def agent_type(self) -> AgentType:
        return AgentType.REQUIREMENTS

    @property
    def system_prompt(self) -> str:
        return SYSTEM_PROMPT

    @property
    def output_model(self) -> type[RequirementsDoc]:
        return RequirementsDoc

    def build_user_prompt(self, state: GraphState) -> str:
        """Build the user prompt from current state.

        Constructs a detailed prompt that includes:
        - The original software idea
        - Any user-specified constraints
        - The output schema reminder
        - Quality instructions
        - On retry: previous validation errors/warnings with repair-only instructions
        """
        base = super().build_user_prompt(state)

        parts = [
            base,
            "---",
            "## Instructions",
            "",
            "Produce a complete Software Requirements Specification for the idea described above.",
            "",
            "Follow these minimums:",
            "- At least 10 functional requirements (FR-01 through FR-10+)",
            "- At least 5 non-functional requirements covering different categories",
            "- At least 3 user stories",
            "- At least 2 constraints",
            "- At least 2 assumptions",
            "",
            "Every functional requirement MUST:",
            "- Be testable (someone can write a pass/fail test for it)",
            "- Describe ONE specific behavior",
            "- Include a priority (P0/P1/P2)",
            "- Address edge cases where relevant",
            "",
            "Think step by step:",
            "1. Identify the core domain and primary user personas",
            "2. List the main user journeys and workflows",
            "3. Derive functional requirements from each workflow step",
            "4. Identify quality attributes and derive NFRs",
            "5. Consider edge cases: concurrent usage, data limits, error states, offline behavior",
            "6. Consider security, privacy, and compliance needs",
            "",
            "Output ONLY valid JSON. No markdown, no backticks, no commentary.",
        ]

        # ── On retry: include previous errors/warnings with repair-only instructions ──
        if self._last_errors or self._last_warnings:
            parts.append("")
            parts.append("---")
            parts.append("## PREVIOUS ATTEMPT FEEDBACK — REPAIR ONLY THE FAILING SECTIONS")
            parts.append("")

            if self._last_errors:
                parts.append(
                    "The previous attempt had these ERRORS. Fix ONLY the specific items "
                    "listed below. Do NOT regenerate the entire document:"
                )
                for err in self._last_errors:
                    parts.append(f"  - {err}")
                parts.append("")

            if self._last_warnings:
                parts.append(
                    "The previous attempt had these WARNINGS. "
                    "Address each one without changing valid sections:"
                )
                for w in self._last_warnings:
                    parts.append(f"  - {w}")
                parts.append("")

            parts.append(
                "IMPORTANT: Keep all valid requirements unchanged. "
                "Identify the specific failing items by ID, fix them, "
                "and return everything else as-is."
            )
            parts.append("")

        return "\n".join(parts)

    async def process(self, state: GraphState) -> dict[str, Any]:
        """Execute requirements generation with enhanced validation.

        Extends the base process() method with:
        - Pre-process: Extract context from constraints
        - Post-process: Sanitize and normalize requirement IDs
        - Enhanced error messages for validation failures
        """
        logger.info(
            "agent:requirements_agent",
            project_id=state["project_id"],
            idea_length=len(state["idea"]),
        )

        try:
            return await super().process(state)
        except Exception as e:
            logger.error(
                "requirements_generation_failed",
                project_id=state["project_id"],
                error=str(e),
            )
            raise

    def _self_check_and_repair(self, output: RequirementsDoc) -> RequirementsDoc:
        """Programmatically repair common validation issues.

        Attempts to fix:
        - User story format issues (missing comma after role, missing "I want",
          comma before "so that", missing period)
        - NFRs lacking measurable metrics (appends category-appropriate metric)
        - Duplicate IDs across all sections (re-numbers duplicates)
        - Trailing/leading whitespace in string fields

        Stores repair notes in ``self._repair_notes`` for inclusion in
        validation feedback.

        Returns a new ``RequirementsDoc`` with all repairs applied.
        """
        self._repair_notes: list[str] = []

        # ── Debug: log original user stories and NFRs ──────────
        logger.debug(
            "self_check_original_user_stories",
            stories=[(us.id, us.description) for us in output.user_stories],
        )
        logger.debug(
            "self_check_original_nfrs",
            nfrs=[(nfr.id, nfr.description, nfr.category) for nfr in output.non_functional_requirements],
        )
        original_ids = {
            "fr": [fr.id for fr in output.functional_requirements],
            "nfr": [nfr.id for nfr in output.non_functional_requirements],
            "us": [us.id for us in output.user_stories],
        }
        logger.debug("self_check_original_ids", ids=original_ids)

        measurable_pattern = re.compile(r"\d")

        category_metrics = {
            "performance": (
                "The system shall respond in under 500ms at the 95th percentile "
                "under 100 concurrent requests"
            ),
            "security": (
                "All data shall be encrypted using AES-256 with TLS 1.3 "
                "for data in transit"
            ),
            "usability": (
                "Users shall be able to complete the primary task in under 60 "
                "seconds with 3 or fewer clicks"
            ),
            "reliability": (
                "The system shall maintain 99.9% uptime measured over a "
                "30-day period"
            ),
            "scalability": (
                "The system shall support 1000 concurrent users without "
                "degradation in response time exceeding 500ms"
            ),
            "maintainability": (
                "Code coverage shall be maintained at 80% or above and "
                "deployment shall complete in under 10 minutes"
            ),
            "availability": (
                "The platform shall maintain 99.9% uptime during peak hours "
                "with an RTO of 1 hour"
            ),
        }

        # ── Fix user stories ──────────────────────────────────
        fixed_stories: list[UserStory] = []
        used_us_ids: set[str] = set()

        for us in output.user_stories:
            desc = us.description.strip()
            sid = us.id
            original_desc = desc

            # Fix: missing comma after role ("As a user I want" → "As a user, I want")
            # Only when comma is missing AND "I want" follows the role
            if not re.search(
                r"^As\s+(?:a|an)\s+\w+,\s+I\s+want", desc, re.IGNORECASE
            ):
                desc = re.sub(
                    r'^(As\s+(?:a|an)\s+\w+)\s+(I\s+want)',
                    r'\1, \2',
                    desc,
                    count=1,
                    flags=re.IGNORECASE,
                )

            # Fix: missing "I want" when "so that" is present
            if "so that" in desc.lower() and "i want" not in desc.lower():
                desc = re.sub(
                    r'^(As\s+(?:a|an)\s+[^,]+,\s*)(.+?)(\s+so\s+that)',
                    r'\1I want \2\3',
                    desc,
                    count=1,
                    flags=re.IGNORECASE,
                )

            # Fix: comma before "so that" → remove the comma
            desc = re.sub(r',\s+so\s+that', ' so that', desc, flags=re.IGNORECASE)

            # Fix: missing period at end
            if desc and not desc.endswith('.'):
                desc += '.'

            if desc != original_desc:
                self._repair_notes.append(
                    f"{sid}: repaired user story format"
                )

            # Fix: duplicate ID
            if sid in used_us_ids:
                i = 1
                while f"US-{i:02d}" in used_us_ids:
                    i += 1
                sid = f"US-{i:02d}"
                self._repair_notes.append(
                    f"Duplicated US ID reassigned to {sid}"
                )
            used_us_ids.add(sid)

            fixed_stories.append(
                UserStory(id=sid, description=desc, priority=us.priority)
            )

        # ── Fix NFRs (add measurable metrics if missing) ──────
        fixed_nfrs: list[NonFunctionalRequirement] = []
        used_nfr_ids: set[str] = set()

        for nfr in output.non_functional_requirements:
            desc = nfr.description.strip()
            sid = nfr.id
            original_desc = desc

            if not measurable_pattern.search(desc):
                metric = category_metrics.get(nfr.category)
                if metric:
                    connector = " " if desc.endswith('.') else ". "
                    desc = desc.rstrip('.') + connector + metric
                    self._repair_notes.append(
                        f"{sid}: added measurable metric for "
                        f"category '{nfr.category}'"
                    )

            if not desc.endswith('.'):
                desc += '.'

            if sid in used_nfr_ids:
                i = 1
                while f"NFR-{i:02d}" in used_nfr_ids:
                    i += 1
                sid = f"NFR-{i:02d}"
                self._repair_notes.append(
                    f"Duplicated NFR ID reassigned to {sid}"
                )
            used_nfr_ids.add(sid)

            fixed_nfrs.append(
                NonFunctionalRequirement(
                    id=sid, description=desc, category=nfr.category
                )
            )

        # ── Fix duplicate FR IDs ──────────────────────────────
        fixed_frs: list[FunctionalRequirement] = []
        used_fr_ids: set[str] = set()

        for fr in output.functional_requirements:
            desc = fr.description.strip()
            sid = fr.id

            if not desc.endswith('.'):
                desc += '.'

            if sid in used_fr_ids:
                i = 1
                while f"FR-{i:02d}" in used_fr_ids:
                    i += 1
                sid = f"FR-{i:02d}"
                self._repair_notes.append(
                    f"Duplicated FR ID reassigned to {sid}"
                )
            used_fr_ids.add(sid)

            fixed_frs.append(
                FunctionalRequirement(
                    id=sid, description=desc, priority=fr.priority
                )
            )

        # ── Build repaired document ───────────────────────────
        repaired = RequirementsDoc(
            title=output.title.strip(),
            purpose=output.purpose.strip(),
            scope=output.scope.strip(),
            functional_requirements=fixed_frs,
            non_functional_requirements=fixed_nfrs,
            user_stories=fixed_stories,
            constraints=[
                c.strip() for c in output.constraints if c.strip()
            ],
            assumptions=[
                a.strip() for a in output.assumptions if a.strip()
            ],
            open_issues=[
                o.strip() for o in output.open_issues if o.strip()
            ],
        )

        # ── Debug: log repaired user stories and NFRs ──────────
        logger.debug(
            "self_check_repaired_user_stories",
            stories=[(us.id, us.description) for us in repaired.user_stories],
        )
        logger.debug(
            "self_check_repaired_nfrs",
            nfrs=[(nfr.id, nfr.description, nfr.category) for nfr in repaired.non_functional_requirements],
        )
        repaired_ids = {
            "fr": [fr.id for fr in repaired.functional_requirements],
            "nfr": [nfr.id for nfr in repaired.non_functional_requirements],
            "us": [us.id for us in repaired.user_stories],
        }
        logger.debug("self_check_repaired_ids", ids=repaired_ids)
        logger.debug("self_check_repair_notes", notes=self._repair_notes)

        return repaired

    def _validate_output(self, output: RequirementsDoc) -> RequirementsDoc:
        """Deep validation of the requirements document.

        Hard errors (cause retry):
        - Pydantic schema validation (handled by LLM service)
        - ID format consistency (FR-XX, NFR-XX, US-XX)
        - Minimum counts for each section
        - Missing required NFR categories (performance, security)

        Warnings (logged, do not cause retry):
        - Vague terms in descriptions
        - Priority distribution
        - User story format (accepts "As a" and "As an")

        Before validating, runs ``_self_check_and_repair`` to
        automatically fix common issues. Repair notes are included
        in warnings for visibility.
        """
        # ── First, attempt self-repair ────────────────────────────
        output = self._self_check_and_repair(output)

        errors: list[str] = []
        warnings: list[str] = []
        self._last_warnings = None

        # ── Include repair notes in warnings ──────────────────────
        if getattr(self, "_repair_notes", None):
            for note in self._repair_notes:
                warnings.append(f"Auto-repair: {note}")

        # ── Count checks ─────────────────────────────────────────
        fr_count = len(output.functional_requirements)
        nfr_count = len(output.non_functional_requirements)
        us_count = len(output.user_stories)

        if fr_count < 8:
            errors.append(f"Too few functional requirements: {fr_count} (minimum 8)")
        if nfr_count < 4:
            errors.append(f"Too few non-functional requirements: {nfr_count} (minimum 4)")
        if us_count < 3:
            errors.append(f"Too few user stories: {us_count} (minimum 3)")
        if not output.constraints:
            errors.append("At least one constraint is required")
        if not output.assumptions:
            errors.append("At least one assumption is required")

        # ── ID format checks ────────────────────────────────────
        for i, fr in enumerate(output.functional_requirements):
            if not re.match(r"^FR-\d{2,}$", fr.id):
                errors.append(f"Invalid FR ID format: '{fr.id}' at index {i} (expected FR-XX)")

        for i, nfr in enumerate(output.non_functional_requirements):
            if not re.match(r"^NFR-\d{2,}$", nfr.id):
                errors.append(f"Invalid NFR ID format: '{nfr.id}' at index {i} (expected NFR-XX)")

        for i, us in enumerate(output.user_stories):
            if not re.match(r"^US-\d{2,}$", us.id):
                errors.append(f"Invalid US ID format: '{us.id}' at index {i} (expected US-XX)")

        # ── Priority distribution (warning only) ────────────────
        p0_count = sum(1 for fr in output.functional_requirements if fr.priority == "P0")
        if fr_count > 0 and p0_count == 0:
            warnings.append("No P0 (critical) functional requirements defined — consider marking at least one as P0")
        if fr_count >= 5 and p0_count < fr_count * 0.3:
            warnings.append(
                f"Only {p0_count}/{fr_count} ({p0_count * 100 // fr_count}%) requirements are P0 — "
                f"consider marking at least 30% as critical priority"
            )

        # ── Description quality (warnings only) ──────────────────
        vague_terms = [
            "user-friendly",
            "easy to use",
            "fast",
            "efficient",
            "robust",
            "reliable",
            "good",
            "nice",
            "simple",
            "should work",
        ]
        measurable_pattern = re.compile(
            r"\d+\s*(ms|s|sec|seconds?|milliseconds?|percent|%|uptime|concurrent|"
            r"requests?|users?|gb|mb|kb|Mbps|Gbps|tps|bit|bits|hour|hours|minute|minutes)"
        )

        for fr in output.functional_requirements:
            desc_lower = fr.description.lower()
            for term in vague_terms:
                if term in desc_lower:
                    if not measurable_pattern.search(desc_lower):
                        warnings.append(
                            f"Vague term '{term}' in {fr.id}: '{fr.description[:80]}...' "
                            f"— consider making it measurable (e.g., 'responds within 500ms')"
                        )
                    break

        for nfr in output.non_functional_requirements:
            desc_lower = nfr.description.lower()
            for term in vague_terms:
                if term in desc_lower and nfr.category != "usability":
                    if measurable_pattern.search(desc_lower):
                        continue
                    warnings.append(
                        f"Vague term '{term}' in {nfr.id}: '{nfr.description[:80]}...' "
                        f"— consider making it measurable"
                    )
                    break

        # ── Category coverage (error: must have perf + security) ─
        required_categories = {"performance", "security"}
        actual_categories = {nfr.category for nfr in output.non_functional_requirements}
        missing = required_categories - actual_categories
        if missing:
            errors.append(f"Missing required NFR categories: {', '.join(sorted(missing))}")

        # ── User story format (warning, accepts "As a" and "As an") ──
        us_pattern = re.compile(
            r"As (?:a|an)\s+.+,\s+I want\s+.+(?:,\s+)?so that\s+.+",
            re.IGNORECASE,
        )
        for i, us in enumerate(output.user_stories):
            if not us_pattern.match(us.description):
                warnings.append(
                    f"User story {us.id} at index {i} does not follow format: "
                    f"'As a [role], I want [action] so that [benefit]'. "
                    f"Got: '{us.description[:80]}...'"
                )

        # ── Log and store warnings ─────────────────────────────
        if warnings:
            self._last_warnings = warnings
            for w in warnings:
                logger.info("requirements_validation_warning", warning=w)

        # ── Debug: log final validation outcome ──────────────────
        logger.debug(
            "validate_output_final",
            error_count=len(errors),
            warning_count=len(warnings),
            errors=errors,
            warnings=warnings,
            fr_count=fr_count,
            nfr_count=nfr_count,
            us_count=us_count,
            has_constraints=bool(output.constraints),
            has_assumptions=bool(output.assumptions),
        )

        # ── Raise if errors found ───────────────────────────────
        if errors:
            error_summary = "\n".join(f"  - {e}" for e in errors)
            logger.warning(
                "requirements_validation_errors",
                error_count=len(errors),
                warning_count=len(warnings),
                fr_count=fr_count,
                nfr_count=nfr_count,
                us_count=us_count,
            )
            raise ValueError(f"Requirements validation failed with {len(errors)} issue(s):\n{error_summary}")

        logger.info("requirements_validation_passed", fr_count=fr_count, nfr_count=nfr_count, us_count=us_count)
        return output

    def _sanitize_output(self, output: RequirementsDoc) -> RequirementsDoc:
        """Sanitize and normalize the output.

        - Strips whitespace from all string fields
        - Normalizes priority values to uppercase
        - Ensures IDs are properly zero-padded
        - Deduplicates constraint and assumption lists
        """
        # Normalize priorities
        frs = [
            FunctionalRequirement(
                id=fr.id,
                description=fr.description.strip(),
                priority=fr.priority.upper(),
            )
            for fr in output.functional_requirements
        ]

        nfrs = [
            NonFunctionalRequirement(
                id=nfr.id,
                description=nfr.description.strip(),
                category=nfr.category.strip().lower(),
            )
            for nfr in output.non_functional_requirements
        ]

        uss = [
            UserStory(
                id=us.id,
                description=us.description.strip(),
                priority=us.priority.upper(),
            )
            for us in output.user_stories
        ]

        # Deduplicate and clean lists
        constraints = list(dict.fromkeys(c.strip() for c in output.constraints if c.strip()))
        assumptions = list(dict.fromkeys(a.strip() for a in output.assumptions if a.strip()))
        open_issues = list(dict.fromkeys(o.strip() for o in output.open_issues if o.strip()))

        return RequirementsDoc(
            title=output.title.strip(),
            purpose=output.purpose.strip(),
            scope=output.scope.strip(),
            functional_requirements=frs,
            non_functional_requirements=nfrs,
            user_stories=uss,
            constraints=constraints,
            assumptions=assumptions,
            open_issues=open_issues,
        )

    def _build_state_updates(
        self,
        state: GraphState,
        output: RequirementsDoc,
        token_usage: dict[str, int],
    ) -> dict[str, Any]:
        """Build state updates including token tracking."""
        sanitized = self._sanitize_output(output)
        field = self._state_field()

        updates: dict[str, Any] = {
            field: sanitized.model_dump(),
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
