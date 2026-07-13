from __future__ import annotations

from unittest.mock import MagicMock
from uuid import uuid4

import pytest

from app.agents.developer_agent import (
    COMMON_WORDS,
    DeveloperAgent,
    _normalize_endpoint_path,
    _singularize,
    _tokenize_name,
)
from app.models.domain.enums import AgentType
from app.models.domain.project import ProjectFile, ProjectTree
from app.services.llm_service import LLMService


def _make_state(**overrides) -> dict:
    state: dict = {
        "project_id": str(uuid4()),
        "idea": "Build a CLI todo app",
        "constraints": None,
        "status": "running",
        "current_agent": None,
        "errors": [],
        "warnings": [],
        "requirements": {
            "title": "Todo App",
            "purpose": "Manage tasks",
            "scope": "CLI",
            "functional_requirements": [
                {"id": "FR-01", "description": "Add tasks", "category": "core", "priority": "P0"}
            ],
            "non_functional_requirements": [{"id": "NFR-01", "description": "CLI only", "category": "usability"}],
            "user_stories": [{"id": "US-01", "description": "As a user, I want to add tasks", "priority": "P0"}],
            "constraints": ["Python only"],
            "assumptions": ["Single user"],
            "open_issues": [],
        },
        "architecture": {
            "title": "Todo App Arch",
            "overview": "A simple CLI app",
            "architecture_pattern": "Layered",
            "components": [
                {
                    "name": "CLI",
                    "description": "Handles CLI args",
                    "technology": "Python",
                    "responsibilities": ["Parse args"],
                    "dependencies": [],
                }
            ],
            "data_flow": [{"step": "1", "source": "CLI", "target": "App"}],
            "tech_stack": {"language": "Python"},
            "deployment_strategy": "Single file deployment",
            "security_considerations": ["Input validation"],
        },
        "source_code": None,
        "test_suite": None,
        "documentation": None,
        "review_report": None,
        "start_time": "2025-01-01T00:00:00",
        "end_time": None,
        "revision": 0,
        "token_usage": [],
        "agent_results": [],
        "review_attempts": 0,
        "max_review_attempts": 3,
        "resume_mode": False,
        "completed_steps": [],
        "pending_steps": [],
    }
    state.update(overrides)
    return state


@pytest.fixture
def agent():
    llm = MagicMock(spec=LLMService)
    return DeveloperAgent(llm)


class TestDeveloperAgentProperties:
    def test_agent_type(self, agent: DeveloperAgent):
        assert agent.agent_type == AgentType.DEVELOPER

    def test_system_prompt(self, agent: DeveloperAgent):
        assert "Senior Software Engineer" in agent.system_prompt
        assert "Output ONLY valid JSON" in agent.system_prompt
        assert "Example of properly escaped content" in agent.system_prompt
        assert "JSON ESCAPING RULES" in agent.system_prompt

    def test_output_model(self, agent: DeveloperAgent):
        assert agent.output_model == ProjectTree

    def test_max_tokens(self, agent: DeveloperAgent):
        assert agent.max_tokens == 32000


class TestComplexity:
    def test_compute_complexity_small(self, agent: DeveloperAgent):
        tree = ProjectTree(
            root="app",
            files=[
                ProjectFile(path="main.py", content="x = 1", language="python"),
                ProjectFile(path="README.md", content="# App", language="markdown"),
            ],
        )
        assert agent._compute_complexity(tree) == "small"

    def test_compute_complexity_medium(self, agent: DeveloperAgent):
        content = "\n".join(f"line_{i}" for i in range(1000))
        files = [ProjectFile(path=f"file_{i}.py", content=content, language="python") for i in range(10)]
        files.append(ProjectFile(path="README.md", content="# App", language="markdown"))
        tree = ProjectTree(root="app", files=files)
        assert agent._compute_complexity(tree) == "medium"

    def test_compute_complexity_large(self, agent: DeveloperAgent):
        content = "\n".join(f"line_{i}" for i in range(2000))
        files = [ProjectFile(path=f"file_{i}.py", content=content, language="python") for i in range(20)]
        files.append(ProjectFile(path="README.md", content="# App", language="markdown"))
        tree = ProjectTree(root="app", files=files)
        assert agent._compute_complexity(tree) == "large"

    def test_estimate_output_tokens(self, agent: DeveloperAgent):
        tree = ProjectTree(
            root="app",
            files=[
                ProjectFile(path="main.py", content="x = 1", language="python"),
            ],
        )
        assert agent._estimate_output_tokens(tree) == 1

    def test_complexity_dep_count_large(self, agent: DeveloperAgent):
        deps_content = "django\nflask\nrequests\nclick\npydantic\nsqlalchemy\nredis\ncelery\npytest\nblack"
        tree = ProjectTree(
            root="app",
            files=[
                ProjectFile(path="main.py", content="x = 1", language="python"),
                ProjectFile(path="README.md", content="# App", language="markdown"),
                ProjectFile(path="requirements.txt", content=deps_content, language="text"),
            ],
            dependency_files=["requirements.txt"],
        )
        assert agent._compute_complexity(tree) == "medium"

    def test_complexity_stored_after_validation(self, agent: DeveloperAgent):
        code = "def main():\n    pass\n\nif __name__ == '__main__':\n    main()"
        tree = ProjectTree(
            root="app",
            files=[
                ProjectFile(path="main.py", content=code, language="python"),
                ProjectFile(path="README.md", content="# App", language="markdown"),
                ProjectFile(path="requirements.txt", content="click", language="text"),
            ],
        )
        agent._validate_output(tree)
        assert agent._complexity is not None
        assert isinstance(agent._complexity, str)
        assert agent._complexity in ("small", "medium", "large")


class TestValidateOutput:
    def test_rejects_empty_files(self, agent: DeveloperAgent):
        tree = ProjectTree(root="app", files=[])
        with pytest.raises(ValueError, match="zero files"):
            agent._validate_output(tree)

    def test_rejects_no_main_entry(self, agent: DeveloperAgent):
        tree = ProjectTree(
            root="app",
            files=[
                ProjectFile(path="utils.py", content="x = 1", language="python"),
            ],
        )
        with pytest.raises(ValueError, match="No main entry point"):
            agent._validate_output(tree)

    def test_accepts_subdirectory_app_file_not_as_entry(self, agent: DeveloperAgent):
        """Files like app/models.py should NOT count as entry points."""
        tree = ProjectTree(
            root="app",
            files=[
                ProjectFile(path="app/models.py", content="x = 1", language="python"),
                ProjectFile(path="README.md", content="# App", language="markdown"),
            ],
        )
        with pytest.raises(ValueError, match="No main entry point"):
            agent._validate_output(tree)

    def test_rejects_empty_root(self, agent: DeveloperAgent):
        tree = ProjectTree(
            root="",
            files=[
                ProjectFile(path="main.py", content="print('hi')", language="python"),
            ],
        )
        with pytest.raises(ValueError, match="root name is empty"):
            agent._validate_output(tree)

    def test_rejects_absolute_paths(self, agent: DeveloperAgent):
        tree = ProjectTree(
            root="app",
            files=[
                ProjectFile(path="/etc/main.py", content="print('hi')", language="python"),
            ],
        )
        with pytest.raises(ValueError, match="invalid path"):
            agent._validate_output(tree)

    def test_rejects_path_traversal(self, agent: DeveloperAgent):
        tree = ProjectTree(
            root="app",
            files=[
                ProjectFile(path="../main.py", content="print('hi')", language="python"),
            ],
        )
        with pytest.raises(ValueError, match="invalid path"):
            agent._validate_output(tree)

    def test_rejects_empty_content(self, agent: DeveloperAgent):
        tree = ProjectTree(
            root="app",
            files=[
                ProjectFile(path="main.py", content="", language="python"),
            ],
        )
        with pytest.raises(ValueError, match="empty content"):
            agent._validate_output(tree)

    def test_rejects_duplicate_paths(self, agent: DeveloperAgent):
        tree = ProjectTree(
            root="app",
            files=[
                ProjectFile(path="main.py", content="print('hi')", language="python"),
                ProjectFile(path="main.py", content="print('bye')", language="python"),
            ],
        )
        with pytest.raises(ValueError, match="Duplicate"):
            agent._validate_output(tree)

    def test_rejects_missing_language(self, agent: DeveloperAgent):
        tree = ProjectTree(
            root="app",
            files=[
                ProjectFile(path="main.py", content="print('hi')", language=""),
            ],
        )
        with pytest.raises(ValueError, match="no language"):
            agent._validate_output(tree)

    def test_rejects_missing_required_files(self, agent: DeveloperAgent):
        tree = ProjectTree(
            root="app",
            files=[
                ProjectFile(path="main.py", content="print('hi')", language="python"),
            ],
        )
        with pytest.raises(ValueError, match="README.md"):
            agent._validate_output(tree)

    def test_warns_on_main_file_missing_entry_guard(self, agent: DeveloperAgent):
        tree = ProjectTree(
            root="app",
            files=[
                ProjectFile(path="main.py", content="print('hello')", language="python"),
                ProjectFile(path="README.md", content="# App", language="markdown"),
            ],
        )
        result = agent._validate_output(tree)
        assert result is tree
        assert agent._last_warnings is not None
        assert any("def main()" in w for w in agent._last_warnings)

    def test_warns_on_missing_config_files(self, agent: DeveloperAgent):
        code = "def main():\n    pass\n\nif __name__ == '__main__':\n    main()"
        tree = ProjectTree(
            root="app",
            files=[
                ProjectFile(path="main.py", content=code, language="python"),
                ProjectFile(path="README.md", content="# App", language="markdown"),
            ],
        )
        result = agent._validate_output(tree)
        assert result is tree
        assert agent._last_warnings is not None
        config_warnings = [w for w in agent._last_warnings if "config" in w.lower() or "Consider adding" in w]
        assert len(config_warnings) > 0

    def test_warns_on_undeclared_import(self, agent: DeveloperAgent):
        code = "import requests\n\ndef main():\n    print('hi')\n\nif __name__ == '__main__':\n    main()"
        tree = ProjectTree(
            root="app",
            files=[
                ProjectFile(path="main.py", content=code, language="python"),
                ProjectFile(path="README.md", content="# App", language="markdown"),
                ProjectFile(path="requirements.txt", content="# dependencies\n", language="text"),
            ],
        )
        result = agent._validate_output(tree)
        assert result is tree
        assert agent._last_warnings is not None
        assert any("imports" in w and "requests" in w for w in agent._last_warnings)

    def test_detects_broken_internal_import(self, agent: DeveloperAgent):
        main_code = (
            "import utils\n"
            "def main():\n"
            "    utils.helper()\n\n"
            "if __name__ == '__main__':\n"
            "    main()"
        )
        tree = ProjectTree(
            root="app",
            files=[
                ProjectFile(path="src/utils.py", content="def helper(): pass\n", language="python"),
                ProjectFile(path="main.py", content=main_code, language="python"),
                ProjectFile(path="README.md", content="# App", language="markdown"),
            ],
        )
        with pytest.raises(ValueError, match="imports 'utils'|'utils' matches"):
            agent._validate_output(tree)

    def test_accepts_valid_output(self, agent: DeveloperAgent):
        code = "def main():\n    print('hello')\n\nif __name__ == '__main__':\n    main()"
        tree = ProjectTree(
            root="app",
            files=[
                ProjectFile(path="main.py", content=code, language="python"),
                ProjectFile(path="README.md", content="# App", language="markdown"),
                ProjectFile(path="requirements.txt", content="click", language="text"),
            ],
        )
        result = agent._validate_output(tree)
        assert result is tree

    def test_detects_kanban_board_style_dotted_import(self, agent: DeveloperAgent):
        main_code = (
            "from src.models import Board\n"
            "def main():\n"
            "    pass\n\n"
            "if __name__ == '__main__':\n"
            "    main()"
        )
        tree = ProjectTree(
            root="kanban",
            files=[
                ProjectFile(path="main.py", content=main_code, language="python"),
                ProjectFile(path="models/board.py", content="class Board: pass\n", language="python"),
                ProjectFile(path="README.md", content="# Kanban", language="markdown"),
            ],
        )
        with pytest.raises(ValueError, match="'src' \\(full.*does not resolve"):
            agent._validate_output(tree)

    def test_rejects_manage_py_without_guard(self, agent: DeveloperAgent):
        code = "def main():\n    pass\nmain()"
        tree = ProjectTree(
            root="blog",
            files=[
                ProjectFile(path="manage.py", content=code, language="python"),
                ProjectFile(path="README.md", content="# Blog", language="markdown"),
            ],
        )
        with pytest.raises(ValueError, match="manage.py.*missing.*guard"):
            agent._validate_output(tree)

    def test_accepts_manage_py_with_guard(self, agent: DeveloperAgent):
        code = "def main():\n    pass\n\nif __name__ == '__main__':\n    main()"
        tree = ProjectTree(
            root="blog",
            files=[
                ProjectFile(path="manage.py", content=code, language="python"),
                ProjectFile(path="README.md", content="# Blog", language="markdown"),
                ProjectFile(path="requirements.txt", content="django", language="text"),
            ],
        )
        result = agent._validate_output(tree)
        assert result is tree

    def test_cross_agent_warns_missing_component(self, agent: DeveloperAgent):
        state = _make_state(
            architecture={
                "title": "App Arch",
                "overview": "An app",
                "architecture_pattern": "Layered",
                "components": [
                    {"name": "DatabaseLayer", "description": "Handles DB", "technology": "SQLite",
                     "responsibilities": ["CRUD"]}
                ],
                "data_flow": [],
                "tech_stack": {"language": "Python"},
                "deployment_strategy": "Single file",
                "security_considerations": [],
            }
        )
        agent.build_user_prompt(state)
        code = "def main():\n    pass\n\nif __name__ == '__main__':\n    main()"
        tree = ProjectTree(
            root="app",
            files=[
                ProjectFile(path="main.py", content=code, language="python"),
                ProjectFile(path="README.md", content="# App", language="markdown"),
            ],
        )
        result = agent._validate_output(tree)
        assert result is tree
        assert agent._last_warnings is not None
        assert any("databaselayer" in w.lower() for w in agent._last_warnings)

    def test_cross_agent_warns_missing_endpoint(self, agent: DeveloperAgent):
        state = _make_state(
            architecture={
                "title": "API App",
                "overview": "An API",
                "architecture_pattern": "Layered",
                "components": [
                    {"name": "API", "description": "Handles requests", "technology": "FastAPI",
                     "responsibilities": ["Serve"]}
                ],
                "data_flow": [],
                "tech_stack": {"language": "Python"},
                "deployment_strategy": "Docker",
                "security_considerations": [],
                "api_spec": {
                    "protocol": "REST",
                    "endpoints": [
                        {"path": "/api/items", "method": "GET", "description": "List items"}
                    ],
                },
            }
        )
        agent.build_user_prompt(state)
        code = "def main():\n    pass\n\nif __name__ == '__main__':\n    main()"
        tree = ProjectTree(
            root="app",
            files=[
                ProjectFile(path="main.py", content=code, language="python"),
                ProjectFile(path="README.md", content="# App", language="markdown"),
            ],
        )
        result = agent._validate_output(tree)
        assert result is tree
        assert agent._last_warnings is not None
        assert any("/api/items" in w for w in agent._last_warnings)

    def test_cross_agent_detects_language_mismatch(self, agent: DeveloperAgent):
        state = _make_state(
            architecture={
                "title": "TS App",
                "overview": "A TS app",
                "architecture_pattern": "Layered",
                "components": [
                    {"name": "App", "description": "Main app", "technology": "Node",
                     "responsibilities": ["Serve"]}
                ],
                "data_flow": [],
                "tech_stack": {"language": "TypeScript"},
                "deployment_strategy": "Docker",
                "security_considerations": [],
            }
        )
        agent.build_user_prompt(state)
        code = "def main():\n    pass\n\nif __name__ == '__main__':\n    main()"
        tree = ProjectTree(
            root="app",
            files=[
                ProjectFile(path="main.py", content=code, language="python"),
                ProjectFile(path="README.md", content="# App", language="markdown"),
            ],
        )
        result = agent._validate_output(tree)
        assert agent._last_warnings is not None
        assert any("language" in w and "typescript" in w for w in agent._last_warnings)

    def test_handles_large_output(self, agent: DeveloperAgent):
        content = "\n".join(f"line_{i}" for i in range(2000))
        files = [ProjectFile(path=f"src/file_{i}.py", content=content, language="python") for i in range(20)]
        files.append(ProjectFile(path="manage.py", content="def main():\n    pass\n\nif __name__ == '__main__':\n    main()", language="python"))
        files.append(ProjectFile(path="README.md", content="# Blog", language="markdown"))
        files.append(ProjectFile(path="requirements.txt", content="django\ndjangorestframework\ndjango-filter", language="text"))
        tree = ProjectTree(root="blog", files=files, dependency_files=["requirements.txt"])
        result = agent._validate_output(tree)
        assert result is tree
        assert agent._complexity in ("medium", "large")


class TestSanitizeOutput:
    def test_strips_whitespace(self, agent: DeveloperAgent):
        tree = ProjectTree(
            root="  App  ",
            files=[
                ProjectFile(path="  main.py  ", content="  print('hi')  ", language="  PYTHON  "),
            ],
        )
        result = agent._sanitize_output(tree)
        assert result.root == "app"
        assert result.files[0].path == "main.py"
        assert result.files[0].content == "print('hi')"
        assert result.files[0].language == "python"

    def test_deduplicates_files(self, agent: DeveloperAgent):
        tree = ProjectTree(
            root="app",
            files=[
                ProjectFile(path="main.py", content="v1", language="python"),
                ProjectFile(path="main.py", content="v2", language="python"),
            ],
        )
        result = agent._sanitize_output(tree)
        assert len(result.files) == 1
        assert result.files[0].content == "v1"

    def test_sorts_files_by_path(self, agent: DeveloperAgent):
        tree = ProjectTree(
            root="app",
            files=[
                ProjectFile(path="z.py", content="z", language="python"),
                ProjectFile(path="a.py", content="a", language="python"),
            ],
        )
        result = agent._sanitize_output(tree)
        assert result.files[0].path == "a.py"
        assert result.files[1].path == "z.py"


class TestBuildStateUpdates:
    def test_includes_sanitized_output(self, agent: DeveloperAgent):
        state = _make_state()
        tree = ProjectTree(
            root="  App  ",
            files=[
                ProjectFile(path="main.py", content="print('hi')", language="  PYTHON  "),
                ProjectFile(path="README.md", content="# App", language="markdown"),
                ProjectFile(path="requirements.txt", content="click", language="text"),
            ],
        )
        updates = agent._build_state_updates(state, tree, {"prompt_tokens": 10, "completion_tokens": 5})
        source_code = updates["source_code"]
        assert source_code["root"] == "app"
        main_file = next(f for f in source_code["files"] if f["path"] == "main.py")
        assert main_file["language"] == "python"
        assert updates["revision"] == 1

    def test_includes_token_usage(self, agent: DeveloperAgent):
        state = _make_state()
        tree = ProjectTree(
            root="app",
            files=[
                ProjectFile(path="main.py", content="print('hi')", language="python"),
                ProjectFile(path="README.md", content="# App", language="markdown"),
                ProjectFile(path="requirements.txt", content="click", language="text"),
            ],
        )
        updates = agent._build_state_updates(state, tree, {"prompt_tokens": 10, "completion_tokens": 5})
        assert len(updates["token_usage"]) == 1
        assert updates["token_usage"][0]["agent"] == "developer"
        assert updates["token_usage"][0]["prompt_tokens"] == 10


class TestBuildUserPrompt:
    def test_includes_requirements_and_architecture(self, agent: DeveloperAgent):
        state = _make_state()
        prompt = agent.build_user_prompt(state)
        assert "Todo App" in prompt
        assert "Layered" in prompt
        assert "CLI" in prompt

    def test_includes_review_feedback_when_present(self, agent: DeveloperAgent):
        state = _make_state(
            review_report={
                "summary": "Bad code",
                "weaknesses": ["No tests"],
                "security_concerns": [],
                "overall_score": 4.0,
                "comments": [],
                "strengths": [],
                "recommendations": ["Add tests"],
            }
        )
        prompt = agent.build_user_prompt(state)
        assert "Previous Code Review Feedback" in prompt
        assert "Bad code" in prompt
        assert "No tests" in prompt


class TestTokenizeName:
    def test_camel_case(self):
        assert _tokenize_name("DatabaseLayer") == {"database", "layer"}

    def test_kebab_case(self):
        assert _tokenize_name("auth-service") == {"auth", "service"}

    def test_snake_case(self):
        assert _tokenize_name("scheduler_service") == {"scheduler", "service"}

    def test_file_path(self):
        assert _tokenize_name("routers/auth.py") == {"routers", "auth", "py"}

    def test_multi_word_name(self):
        assert _tokenize_name("CLI Interface") == {"cli", "interface"}

    def test_pascal_case(self):
        assert _tokenize_name("PurchaseOrderItem") == {"purchase", "order", "item"}

    def test_dotted_name(self):
        assert _tokenize_name("purchase_order_items") == {"purchase", "order", "items"}


class TestNormalizeEndpointPath:
    def test_curly_braces_to_colon(self):
        assert _normalize_endpoint_path("/api/items/{id}") == "/api/items/:id"

    def test_angle_brackets_to_colon(self):
        assert _normalize_endpoint_path("/habits/<habit_id>") == "/habits/:habit_id"

    def test_strips_trailing_slash(self):
        assert _normalize_endpoint_path("/api/items/") == "/api/items"

    def test_no_params(self):
        assert _normalize_endpoint_path("/api/items") == "/api/items"

    def test_multiple_params(self):
        assert _normalize_endpoint_path("/items/{cat_id}/{item_id}") == "/items/:cat_id/:item_id"


class TestSingularize:
    def test_regular_plural(self):
        assert _singularize("completions") == "completion"

    def test_ies_ending(self):
        assert _singularize("categories") == "category"

    def test_ses_ending(self):
        assert _singularize("addresses") == "address"

    def test_already_singular(self):
        assert _singularize("status") == "status"

    def test_ss_ending(self):
        assert _singularize("class") == "class"

    def test_underscored_name(self):
        assert _singularize("purchase_order_items") == "purchase_order_item"


class TestCrossAgentValidationFixes:
    def test_component_token_match_auth_service(self, agent: DeveloperAgent):
        """Auth Service component should match routers/auth.py via token 'auth'."""
        state = _make_state(
            architecture={
                "title": "App",
                "overview": "An app",
                "architecture_pattern": "Layered",
                "components": [
                    {"name": "Auth Service", "description": "Auth", "technology": "FastAPI",
                     "responsibilities": ["Auth"]}
                ],
                "data_flow": [],
                "tech_stack": {"language": "Python"},
                "deployment_strategy": "Single",
                "security_considerations": [],
            }
        )
        agent.build_user_prompt(state)
        code = "def main():\n    pass\n\nif __name__ == '__main__':\n    main()"
        tree = ProjectTree(
            root="app",
            files=[
                ProjectFile(path="main.py", content=code, language="python"),
                ProjectFile(path="routers/auth.py", content="from fastapi import APIRouter\n", language="python"),
                ProjectFile(path="README.md", content="# App", language="markdown"),
            ],
        )
        result = agent._validate_output(tree)
        assert result is tree
        # Should NOT warn about Auth Service — token "auth" matches routers/auth.py
        if agent._last_warnings:
            assert not any("auth service" in w.lower() for w in agent._last_warnings)

    def test_component_token_match_scheduler_service(self, agent: DeveloperAgent):
        """Scheduler Service component should match src/services/scheduler_service.py."""
        state = _make_state(
            architecture={
                "title": "App",
                "overview": "An app",
                "architecture_pattern": "Layered",
                "components": [
                    {"name": "Scheduler Service", "description": "Scheduling",
                     "technology": "Python", "responsibilities": ["Schedule"]}
                ],
                "data_flow": [],
                "tech_stack": {"language": "Python"},
                "deployment_strategy": "Single",
                "security_considerations": [],
            }
        )
        agent.build_user_prompt(state)
        code = "def main():\n    pass\n\nif __name__ == '__main__':\n    main()"
        tree = ProjectTree(
            root="app",
            files=[
                ProjectFile(path="main.py", content=code, language="python"),
                ProjectFile(path="src/services/scheduler_service.py", content="def schedule(): pass\n",
                           language="python"),
                ProjectFile(path="README.md", content="# App", language="markdown"),
            ],
        )
        result = agent._validate_output(tree)
        assert result is tree
        if agent._last_warnings:
            assert not any("scheduler service" in w.lower() for w in agent._last_warnings)

    def test_endpoint_normalization_flask(self, agent: DeveloperAgent):
        """Flask <param> routes should match architect {param} paths."""
        state = _make_state(
            architecture={
                "title": "App",
                "overview": "An app",
                "architecture_pattern": "Layered",
                "components": [{"name": "App", "description": "Main", "technology": "Flask",
                                "responsibilities": ["Serve"]}],
                "data_flow": [],
                "tech_stack": {"language": "Python"},
                "deployment_strategy": "Single",
                "security_considerations": [],
                "api_spec": {
                    "protocol": "REST",
                    "endpoints": [
                        {"path": "/habits/{habit_id}/complete", "method": "POST",
                         "description": "Complete habit"}
                    ],
                },
            }
        )
        agent.build_user_prompt(state)
        code = "def main():\n    pass\n\nif __name__ == '__main__':\n    main()"
        tree = ProjectTree(
            root="app",
            files=[
                ProjectFile(path="main.py", content=code, language="python"),
                ProjectFile(
                    path="routes.py",
                    content="@app.route('/habits/<habit_id>/complete', methods=['POST'])\ndef complete(): pass\n",
                    language="python",
                ),
                ProjectFile(path="README.md", content="# App", language="markdown"),
            ],
        )
        result = agent._validate_output(tree)
        assert result is tree
        if agent._last_warnings:
            assert not any("habit_id" in w.lower() or "habits" in w.lower() for w in agent._last_warnings)

    def test_table_singularization_match(self, agent: DeveloperAgent):
        """Table 'users' should match model class 'User' via singularization."""
        state = _make_state(
            architecture={
                "title": "App",
                "overview": "An app",
                "architecture_pattern": "Layered",
                "components": [{"name": "App", "description": "Main", "technology": "FastAPI",
                                "responsibilities": ["Serve"]}],
                "data_flow": [],
                "tech_stack": {"language": "Python"},
                "deployment_strategy": "Single",
                "security_considerations": [],
                "database_design": {
                    "tables": [
                        {"name": "users", "description": "User accounts"}
                    ],
                },
            }
        )
        agent.build_user_prompt(state)
        code = "def main():\n    pass\n\nif __name__ == '__main__':\n    main()"
        tree = ProjectTree(
            root="app",
            files=[
                ProjectFile(path="main.py", content=code, language="python"),
                ProjectFile(path="models/user.py", content="class User:\n    pass\n", language="python"),
                ProjectFile(path="README.md", content="# App", language="markdown"),
            ],
        )
        result = agent._validate_output(tree)
        assert result is tree
        if agent._last_warnings:
            assert not any("user" in w.lower() and "table" in w.lower() for w in agent._last_warnings)

    def test_table_singularization_ies(self, agent: DeveloperAgent):
        """Table 'categories' should match model class 'Category' via singularization."""
        state = _make_state(
            architecture={
                "title": "App",
                "overview": "An app",
                "architecture_pattern": "Layered",
                "components": [{"name": "App", "description": "Main", "technology": "FastAPI",
                                "responsibilities": ["Serve"]}],
                "data_flow": [],
                "tech_stack": {"language": "Python"},
                "deployment_strategy": "Single",
                "security_considerations": [],
                "database_design": {
                    "tables": [
                        {"name": "categories", "description": "Categories"}
                    ],
                },
            }
        )
        agent.build_user_prompt(state)
        code = "def main():\n    pass\n\nif __name__ == '__main__':\n    main()"
        tree = ProjectTree(
            root="app",
            files=[
                ProjectFile(path="main.py", content=code, language="python"),
                ProjectFile(path="models/category.py",
                           content="class Category:\n    pass\n", language="python"),
                ProjectFile(path="README.md", content="# App", language="markdown"),
            ],
        )
        result = agent._validate_output(tree)
        assert result is tree
        if agent._last_warnings:
            assert not any("categorie" in w.lower() for w in agent._last_warnings)
