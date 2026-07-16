from __future__ import annotations

import re
from pathlib import PurePosixPath

from app.agents.base import BaseAgent
from app.agents.prompts.developer import SYSTEM_PROMPT
from app.core.logging import get_logger
from app.core.project_validation import (
    ValidationSeverity,
    validate_project_tree,
)
from app.graph.state import GraphState
from app.models.domain.enums import AgentType
from app.models.domain.project import ProjectFile, ProjectTree

logger = get_logger(__name__)

REQUIRED_PROJECT_FILES = {"README.md"}
_EMPTY_OK = frozenset({"__init__.py", ".gitkeep"})

# Stdlib modules that should always resolve without explicit dependency declarations
STDLIB_MODULES = frozenset({
    "os", "sys", "json", "re", "datetime", "typing", "abc", "uuid", "pathlib",
    "collections", "math", "random", "statistics", "functools", "itertools",
    "operator", "heapq", "bisect", "copy", "enum", "dataclasses", "decimal",
    "fractions", "hashlib", "hmac", "base64", "binascii", "struct", "io",
    "tempfile", "shutil", "glob", "fnmatch", "linecache", "pickle", "shelve",
    "marshal", "sched", "subprocess", "threading", "multiprocessing",
    "concurrent", "asyncio", "queue", "contextlib", "weakref",
    "types", "numbers", "string", "textwrap", "pprint", "logging",
    "getpass", "curses", "platform", "errno", "ctypes", "email",
    "xml", "html", "urllib", "http", "ftplib", "smtplib", "socket",
    "ssl", "select", "selectors", "signal", "mmap", "graphlib", "zipfile",
    "tarfile", "gzip", "bz2", "lzma", "zipapp", "sqlite3", "csv",
    "configparser", "netrc", "plistlib", "secrets",
    "venv", "ensurepip", "argparse", "getopt", "inspect", "traceback",
    "pdb", "profile", "timeit", "doctest", "unittest", "compileall",
    "py_compile", "tokenize", "ast", "symtable", "dis", "pickletools",
    "importlib", "pkgutil", "modulefinder", "runpy",
    "atexit", "trace", "warnings", "this", "antigravity", "site",
    "code", "codeop", "rlcompleter", "builtins", "__future__",
})

# Config files expected based on detected language ecosystem
ECOSYSTEM_CONFIG_FILES: dict[str, set[str]] = {
    "python": {"requirements.txt", "setup.py", "setup.cfg", "pyproject.toml", "Pipfile"},
    "javascript": {"package.json", "package-lock.json"},
    "typescript": {"package.json", "tsconfig.json", "package-lock.json"},
    "go": {"go.mod", "go.sum"},
    "rust": {"Cargo.toml", "Cargo.lock"},
    "java": {"pom.xml", "build.gradle"},
    "ruby": {"Gemfile", "Gemfile.lock"},
    "php": {"composer.json", "composer.lock"},
}


def _detect_ecosystems(tree: ProjectTree) -> set[str]:
    """Detect programming language ecosystems from file extensions."""
    ecosystems: set[str] = set()
    ext_map: dict[str, str] = {
        ".py": "python", ".js": "javascript", ".ts": "typescript",
        ".jsx": "javascript", ".tsx": "typescript",
        ".go": "go", ".rs": "rust",
        ".java": "java", ".kt": "kotlin",
        ".rb": "ruby", ".php": "php",
        ".swift": "swift", ".c": "c", ".h": "c",
        ".cpp": "cpp", ".hpp": "cpp",
    }
    for f in tree.files:
        for ext, eco in ext_map.items():
            if f.path.endswith(ext):
                ecosystems.add(eco)
                break
    return ecosystems


def _extract_python_imports(content: str) -> set[str]:
    """Extract top-level imported module names from Python source code."""
    imports: set[str] = set()
    for m in re.finditer(r"^import\s+(\S+)", content, re.MULTILINE):
        imports.add(m.group(1).split(".")[0])
    for m in re.finditer(r"^from\s+(\S+)\s+import", content, re.MULTILINE):
        top = m.group(1).split(".")[0]
        if top != "__future__":
            imports.add(top)
    return imports


def _extract_python_imports_detailed(content: str) -> dict[str, set[str]]:
    """Extract top-level → {full dotted paths} for all Python imports."""
    result: dict[str, set[str]] = {}
    for m in re.finditer(r"^import\s+(\S+)", content, re.MULTILINE):
        full = m.group(1)
        result.setdefault(full.split(".")[0], set()).add(full)
    for m in re.finditer(r"^from\s+(\S+)\s+import", content, re.MULTILINE):
        full = m.group(1)
        top = full.split(".")[0]
        if top != "__future__":
            result.setdefault(top, set()).add(full)
    return result


def _extract_node_imports(content: str) -> set[str]:
    """Extract top-level imported module names from JavaScript/TypeScript."""
    imports: set[str] = set()
    for m in re.finditer(
        r'(?:import\s+(?:\w+\s*,?\s*)?\{(?:[^}]*)\}\s*from\s*["\']([^"\']+)["\']'
        r'|import\s+(\w+)\s*from\s*["\']([^"\']+)["\']'
        r'|import\s+["\']([^"\']+)["\']'
        r'|require\s*\(\s*["\']([^"\']+)["\']\s*\))',
        content,
    ):
        specifier = m.group(1) or m.group(2) or m.group(3) or m.group(4) or m.group(5)
        if specifier and not specifier.startswith(".") and not specifier.startswith("/"):
            imports.add(specifier.split("/")[0])
    return imports


def _extract_imports(content: str, language: str) -> set[str]:
    """Extract top-level imports based on language."""
    lang = language.lower()
    if lang == "python":
        return _extract_python_imports(content)
    if lang in ("javascript", "typescript", "js", "ts", "jsx", "tsx"):
        return _extract_node_imports(content)
    return set()


def _file_stem(path: str) -> str:
    """Extract the module name from a file path."""
    name = path.rsplit("/", 1)[-1]
    for ext in (".py", ".js", ".ts", ".jsx", ".tsx", ".go", ".rs", ".java", ".rb", ".php"):
        if name.endswith(ext):
            return name[: -len(ext)]
    return name.rsplit(".", 1)[0]


COMMON_WORDS: frozenset[str] = frozenset({
    "service", "app", "core", "manager", "module", "handler",
    "controller", "component",
})


def _tokenize_name(name: str) -> set[str]:
    """Extract word tokens from a name, file path, or identifier."""
    result = re.sub(r'[-_/\\.]', ' ', name)
    result = re.sub(r'([a-z])([A-Z])', r'\1 \2', result)
    result = re.sub(r'([A-Z])([A-Z][a-z])', r'\1 \2', result)
    tokens: set[str] = set()
    for token in result.lower().split():
        token = token.strip()
        if token and len(token) > 1:
            tokens.add(token)
    return tokens


def _normalize_endpoint_path(path: str) -> str:
    """Normalize URL parameter syntax to a common form.

    Converts {id} and <id> to :id  so that paths from the architect
    (which may use {param}) match routes in Flask (<param>)
    or FastAPI ({param}).
    """
    path = re.sub(r'\{(\w+)\}', r':\1', path)
    path = re.sub(r'<(\w+)>', r':\1', path)
    return path.rstrip('/')


def _singularize(word: str) -> str:
    """Rough singularization of English nouns."""
    if word.endswith('ies'):
        return word[:-3] + 'y'
    if word.endswith('ses'):
        return word[:-2]
    if word.endswith('ss'):
        return word
    if word.endswith('us'):
        return word
    if word.endswith('s') and len(word) > 3:
        return word[:-1]
    return word


class DeveloperAgent(BaseAgent):
    """Generates complete source code from requirements and architecture."""

    @property
    def agent_type(self) -> AgentType:
        return AgentType.DEVELOPER

    @property
    def system_prompt(self) -> str:
        return SYSTEM_PROMPT

    @property
    def output_model(self) -> type[ProjectTree]:
        return ProjectTree

    @property
    def max_tokens(self) -> int | None:
        return 32000

    def _compute_complexity(self, output: ProjectTree) -> str:
        file_count = len(output.files)
        total_chars = sum(len(f.content) for f in output.files)
        estimated_tokens = total_chars // 4
        # Factor in dependency count
        total_dep_lines = 0
        for f in output.files:
            if f.path in output.dependency_files:
                total_dep_lines += len([l for l in f.content.splitlines() if l.strip() and not l.startswith("#") and not l.startswith("-")])
        dep_score = min(total_dep_lines // 3, 5)

        # Factor in architecture pattern complexity
        pattern_score = 0
        arch = getattr(self, "_current_state", {}).get("architecture", {})
        pattern = (arch.get("architecture_pattern") or "").lower()
        complex_patterns = {"microservices", "event-driven", "cqrs", "hexagonal", "event sourcing", "serverless"}
        if any(p in pattern for p in complex_patterns):
            pattern_score = 3
        elif pattern in ("layered", "mvc", "monolithic", "n-tier"):
            pattern_score = 1

        total_score = (
            (1 if file_count >= 5 else 0)
            + (1 if file_count >= 15 else 0)
            + (1 if estimated_tokens >= 8000 else 0)
            + (1 if estimated_tokens >= 24000 else 0)
            + (1 if dep_score >= 3 else 0)
            + pattern_score
        )
        if total_score <= 0:
            return "small"
        if total_score <= 2:
            return "medium"
        return "large"

    @staticmethod
    def _estimate_output_tokens(output: ProjectTree) -> int:
        return sum(len(f.content) for f in output.files) // 4

    def _cross_agent_validate(self, output: ProjectTree, errors: list[str], warnings: list[str]) -> None:
        arch = self._current_state.get("architecture", {}) if hasattr(self, "_current_state") else {}
        if not arch:
            return

        tech_stack = arch.get("tech_stack", {})
        if tech_stack:
            detected_langs: set[str] = set()
            ext_map = {".py": "python", ".js": "javascript", ".ts": "typescript",
                       ".tsx": "typescript", ".jsx": "javascript", ".go": "go",
                       ".rs": "rust", ".java": "java", ".rb": "ruby", ".php": "php"}
            for f in output.files:
                for ext, lang in ext_map.items():
                    if f.path.endswith(ext):
                        detected_langs.add(lang)
                        break
            expected_lang = tech_stack.get("language", "").lower()
            if expected_lang and expected_lang not in detected_langs:
                warnings.append(
                    f"Architecture specifies language '{expected_lang}' but no '{expected_lang}' files found. "
                    f"Detected: {detected_langs or 'none'}"
                )

        # ── Component name matching (tokenized, word-level) ────
        component_names = {c.get("name", "").lower() for c in arch.get("components", [])}
        all_file_content = "\n".join(f.content for f in output.files)
        all_file_paths_lower = {f.path.lower() for f in output.files}
        for comp_name in component_names:
            if not comp_name:
                continue
            comp_tokens = _tokenize_name(comp_name)
            if not comp_tokens:
                continue

            found_in_files = False
            for f_path in all_file_paths_lower:
                path_tokens = _tokenize_name(f_path)
                if not path_tokens:
                    continue
                common = comp_tokens & path_tokens
                if not common:
                    for ct in comp_tokens:
                        if len(ct) <= 4:
                            continue
                        for pt in path_tokens:
                            if len(pt) <= 4:
                                continue
                            if ct.startswith(pt) or pt.startswith(ct):
                                common = {ct}
                                break
                        if common:
                            break
                if not common:
                    continue
                if len(comp_tokens) == 1:
                    found_in_files = True
                    break
                non_common = common - COMMON_WORDS
                if non_common or len(common) >= 2:
                    found_in_files = True
                    break

            if not found_in_files:
                found_in_code = any(t in all_file_content.lower() for t in comp_tokens)
            else:
                found_in_code = True

            if not (found_in_files or found_in_code):
                warnings.append(
                    f"Architecture component '{comp_name}' not found in generated code — "
                    f"no file or class name matches this component"
                )

        # ── API endpoint path matching (normalized syntax) ────
        api_spec = arch.get("api_spec", {})
        endpoints = api_spec.get("endpoints", []) if api_spec else []
        if endpoints:
            for ep in endpoints:
                ep_path = ep.get("path", "").lower()
                if not ep_path:
                    continue
                normalized = _normalize_endpoint_path(ep_path)
                found_endpoint = False
                for f in output.files:
                    if f.language not in ("python", "javascript", "typescript", "js", "ts", "jsx", "tsx"):
                        continue
                    content_lower = f.content.lower()
                    if normalized in content_lower:
                        found_endpoint = True
                        break
                    if ep_path in content_lower:
                        found_endpoint = True
                        break
                    normalized_content = _normalize_endpoint_path(content_lower)
                    if normalized in normalized_content:
                        found_endpoint = True
                        break
                if not found_endpoint:
                    warnings.append(
                        f"Architecture specifies API endpoint '{ep.get('method', 'GET')} {ep_path}' "
                        f"but no matching route definition found in generated code"
                    )

        # ── Database table / model matching (singular/plural) ──
        db_design = arch.get("database_design", {})
        tables = db_design.get("tables", []) if db_design else []
        if tables:
            for tbl in tables:
                tbl_name = tbl.get("name", "").lower()
                if not tbl_name:
                    continue
                variants = {tbl_name, _singularize(tbl_name)}
                found_table = False
                for f in output.files:
                    if f.language not in ("python",):
                        continue
                    content_lower = f.content.lower()
                    for variant in variants:
                        if variant in content_lower:
                            found_table = True
                            break
                    if found_table:
                        break
                if not found_table:
                    warnings.append(
                        f"Architecture specifies database table '{tbl.get('name', '')}' "
                        f"but no matching model class found in generated code"
                    )

    def build_user_prompt(self, state: GraphState) -> str:
        self._current_state = state
        base = super().build_user_prompt(state)
        reqs = state.get("requirements", {})
        arch = state.get("architecture", {})

        review_feedback = ""
        if state.get("review_report"):
            review_feedback = (
                f"## Previous Code Review Feedback\n"
                f"Note: This is a revision based on the following review:\n"
                f"{state['review_report'].get('summary', '')}\n"
                f"Weaknesses to address: {state['review_report'].get('weaknesses', [])}\n"
                f"Security concerns: {state['review_report'].get('security_concerns', [])}\n"
                f"Please fix all issues mentioned above.\n"
            )

        error_feedback = ""
        if self._last_errors:
            error_feedback = (
                "## Previous Output Validation Errors (MUST FIX)\n"
                + "\n".join(f"  - {e}" for e in self._last_errors)
                + "\n\n"
            )

        warning_feedback = ""
        if self._last_warnings:
            warning_feedback = (
                "## Previous Output Warnings (should address)\n"
                + "\n".join(f"  - {w}" for w in self._last_warnings)
                + "\n\n"
            )

        return (
            f"{base}\n\n"
            f"## Requirements Summary\n"
            f"Title: {reqs.get('title', 'N/A')}\n"
            f"Purpose: {reqs.get('purpose', 'N/A')}\n"
            f"Functional Requirements: {len(reqs.get('functional_requirements', []))}\n\n"
            f"## Architecture Summary\n"
            f"Pattern: {arch.get('architecture_pattern', 'N/A')}\n"
            f"Components: {[c.get('name') for c in arch.get('components', [])]}\n"
            f"Tech Stack: {arch.get('tech_stack', {})}\n\n"
            f"{review_feedback}"
            f"{error_feedback}"
            f"{warning_feedback}"
            f"## Instructions\n"
            f"Generate a complete, working implementation. "
            f"Include all source files needed for a functional project. "
            f"Code MUST be syntactically valid and all imports must resolve correctly. "
            f"Include a main entry point with proper if __name__ block, "
            f"configuration files (requirements.txt, Dockerfile, .env.example), "
            f"and declare all dependencies."
        )

    def _validate_output(self, output: ProjectTree) -> ProjectTree:
        errors: list[str] = []
        warnings: list[str] = []
        self._last_warnings = None

        if not output.root:
            errors.append("Project root name is empty")

        if not output.files:
            raise ValueError("Code generation produced zero files")

        # ── Entry point validation ─────────────────────────────
        entry_names = {"main.py", "manage.py", "index.py", "app.py", "server.py", "cli.py"}
        fp_set = {f.path for f in output.files}
        root_file_names = {f.path.rsplit("/", 1)[-1] for f in output.files if "/" not in f.path}
        all_file_names = {f.path.rsplit("/", 1)[-1] for f in output.files}
        has_entry_path = bool(entry_names & root_file_names) or bool(entry_names & all_file_names)
        if not has_entry_path:
            errors.append(
                f"No main entry point found (expected one of: {', '.join(sorted(entry_names))} at any level)"
            )

        entry_stems = {"main", "manage", "index", "app", "server", "cli"}
        main_files = [
            f for f in output.files
            if "/" not in f.path and _file_stem(f.path) in entry_stems
        ]
        for mf in main_files:
            if mf.language == "python":
                has_name_main = (
                    'if __name__ == "__main__"' in mf.content
                    or "if __name__ == '__main__'" in mf.content
                )
                has_main_func = bool(re.search(r"^def main\s*\(", mf.content, re.MULTILINE))
                if not (has_name_main or has_main_func):
                    warnings.append(
                        f"Entry point '{mf.path}' lacks 'def main()' or 'if __name__ == \"__main__\"' guard"
                    )

        # ── File structure validation ─────────────────────────
        seen_paths: set[str] = set()
        for i, f in enumerate(output.files):
            fp = f.path.strip()
            if not fp:
                errors.append(f"File at index {i} has an empty path")
                continue
            if fp.startswith("/") or fp.startswith(".."):
                errors.append(f"File at index {i} has an invalid path: '{fp}' (must be relative)")
                continue
            try:
                PurePosixPath(fp)
            except Exception:
                errors.append(f"File at index {i} has an invalid path: '{fp}'")
                continue
            if fp in seen_paths:
                errors.append(f"Duplicate file path: '{fp}'")
            seen_paths.add(fp)
            if not f.content.strip():
                fname = fp.rsplit("/", 1)[-1]
                if fname not in _EMPTY_OK:
                    errors.append(f"File '{fp}' has empty content")
            if not f.language.strip():
                errors.append(f"File '{fp}' has no language specified")

        fp_set = {f.path.strip() for f in output.files}
        missing_required = REQUIRED_PROJECT_FILES - fp_set
        if missing_required:
            errors.append(f"Missing required project files: {', '.join(sorted(missing_required))}")

        # ── Config file recommendations ────────────────────────
        ecosystems = _detect_ecosystems(output)
        for eco in ecosystems:
            expected = ECOSYSTEM_CONFIG_FILES.get(eco, set())
            missing_config = expected - fp_set
            if missing_config:
                warnings.append(
                    f"Consider adding ecosystem config files for '{eco}': {', '.join(sorted(missing_config))}"
                )

        # ── Orphan file and ecosystem consistency checks ──────
        tree_dict = output.model_dump()
        validation = validate_project_tree(tree_dict)
        for finding in validation.findings:
            if finding.severity == ValidationSeverity.ERROR:
                errors.append(finding.message)
            else:
                warnings.append(finding.message)

        # Check for Dockerfile and .env.example across all ecosystems
        if "Dockerfile" not in fp_set and "Dockerfile" not in {p.rsplit("/", 1)[-1] for p in fp_set}:
            warnings.append("Consider adding a Dockerfile for containerized deployment")
        env_candidates = {p for p in fp_set if ".env" in p or ".env.example" in p}
        if not env_candidates:
            warnings.append("Consider adding a .env.example file for environment configuration")
        gitignore_candidates = {p for p in fp_set if ".gitignore" in p or "gitignore" in p}
        if not gitignore_candidates:
            warnings.append("Consider adding a .gitignore file")

        # ── Import validation ─────────────────────────────────
        file_stems = {_file_stem(f.path) for f in output.files if f.language != "markdown"}
        declared_deps: set[str] = set()
        for dep_file_path in output.dependency_files:
            dep_content = ""
            for f in output.files:
                if f.path == dep_file_path:
                    dep_content = f.content
                    break
            if dep_file_path.endswith(".txt") or "requirements" in dep_file_path:
                for line in dep_content.splitlines():
                    line = line.strip()
                    if line and not line.startswith("#") and not line.startswith("-r") and not line.startswith("--"):
                        pkg = re.split(r"[=~<>\s]", line)[0].strip()
                        if pkg:
                            declared_deps.add(pkg.lower())
            elif dep_file_path.endswith(".toml") or dep_file_path.endswith(".cfg"):
                for m in re.finditer(r'["\']([a-zA-Z_][a-zA-Z0-9_\-]*)["\']', dep_content):
                    candidate = m.group(1).lower()
                    if candidate not in (
                        "name", "version", "description", "author", "license", "python", "dependencies"
                    ):
                        declared_deps.add(candidate)

        all_imports: dict[str, set[str]] = {}
        for f in output.files:
            if f.language == "markdown" or not f.content.strip():
                continue
            imports = _extract_imports(f.content, f.language)
            if imports:
                all_imports[f.path] = imports

        for file_path, imports in all_imports.items():
            for imp in imports:
                if imp in file_stems:
                    continue
                if imp in STDLIB_MODULES:
                    continue
                if imp in declared_deps:
                    continue
                for dep in declared_deps:
                    if imp.lower() == dep or dep.startswith(imp.lower()):
                        break
                else:
                    warnings.append(
                        f"File '{file_path}' imports '{imp}' which is not declared in any dependency file "
                        f"and is not a stdlib module"
                    )

        # ── Internal import consistency ────────────────────────
        def _resolve_module_path(module: str) -> list[str]:
            path = module.replace(".", "/")
            candidates = [
                f"{path}.py",
                f"{path}/__init__.py",
            ]
            return [c for c in candidates if c in fp_set]

        project_dirs: set[str] = set()
        for p in fp_set:
            parts = p.split("/")
            for i in range(len(parts) - 1):
                project_dirs.add("/".join(parts[: i + 1]))

        all_imports_detailed: dict[str, dict[str, set[str]]] = {}
        for f in output.files:
            if f.language == "python" and f.content.strip():
                detailed = _extract_python_imports_detailed(f.content)
                if detailed:
                    all_imports_detailed[f.path] = detailed

        for file_path, imports_detailed in all_imports_detailed.items():
            for top_imp, full_paths in imports_detailed.items():
                if top_imp in STDLIB_MODULES or top_imp in declared_deps:
                    continue

                resolved_top = _resolve_module_path(top_imp)
                if resolved_top:
                    continue

                any_full_resolved = any(_resolve_module_path(fp) for fp in full_paths)
                if any_full_resolved:
                    continue

                if top_imp in file_stems:
                    stem_paths = [p for p in fp_set if _file_stem(p) == top_imp]
                    if stem_paths:
                        errors.append(
                            f"File '{file_path}' imports '{top_imp}' which matches local file(s) {stem_paths} "
                            f"but no '{top_imp}.py' or '{top_imp}/__init__.py' exists at the expected location"
                        )
                    continue

                has_dotted_import = any("." in fp for fp in full_paths)
                if has_dotted_import:
                    sub_parts: set[str] = set()
                    for fp in full_paths:
                        for part in fp.split(".")[1:]:
                            sub_parts.add(part)
                    matching_subdir = any(
                        sp in project_dirs
                        or any(sp == p.split("/")[0] for p in fp_set)
                        for sp in sub_parts
                    )
                    if matching_subdir:
                        errors.append(
                            f"File '{file_path}' imports '{top_imp}' (full: {sorted(full_paths)}) "
                            f"which does not resolve to any known module — "
                            f"import path doesn't match project structure"
                        )

        # ── Cross-agent consistency validation ─────────────────
        self._cross_agent_validate(output, errors, warnings)

        # ── Project structure validation ────────────────────────
        root_files = [f.path for f in output.files if "/" not in f.path]
        has_subdir = any(
            f.path.startswith(d) for f in output.files for d in ("src/", "app/", "lib/")
        )
        if len(root_files) > 5 and not has_subdir:
            warnings.append(
                f"Project has {len(root_files)} files at root level; "
                "consider organizing into src/, app/, or lib/ directories"
            )

        # Check for Django manage.py with proper guard
        has_manage_py = "manage.py" in fp_set
        if has_manage_py:
            manage_file = next((f for f in output.files if f.path == "manage.py"), None)
            if manage_file:
                has_guard = (
                    'if __name__ == "__main__"' in manage_file.content
                    or "if __name__ == '__main__'" in manage_file.content
                )
                if not has_guard:
                    errors.append(
                        "'manage.py' is missing the 'if __name__ == \"__main__\"' guard — "
                        "Django projects require it for 'python manage.py' commands"
                    )

        # Check for config/settings module in Django-style projects
        settings_files = [f.path for f in output.files if "settings" in f.path.lower()]
        if has_manage_py and not settings_files:
            warnings.append(
                "Django-style project with manage.py but no settings module found; "
                "consider adding a settings module (e.g., project/settings.py)"
            )

        # Log complexity score
        self._complexity = self._compute_complexity(output)
        estimated_tokens = self._estimate_output_tokens(output)
        logger.info(
            "developer_complexity",
            complexity=self._complexity,
            file_count=len(output.files),
            estimated_tokens=estimated_tokens,
            max_tokens=self.max_tokens,
        )

        if warnings:
            self._last_warnings = warnings
            for w in warnings:
                logger.info("developer_validation_warning", warning=w)

        if errors:
            error_summary = "\n".join(f"  - {e}" for e in errors)
            logger.warning(
                "developer_validation_errors",
                error_count=len(errors),
                file_count=len(output.files),
            )
            raise ValueError(f"Developer validation failed with {len(errors)} issue(s):\n{error_summary}")

        return output

    def _build_state_updates(
        self,
        state: GraphState,
        output: ProjectTree,
        token_usage: dict[str, int],
    ) -> dict:
        sanitized = self._sanitize_output(output)
        field = self._state_field()
        updates: dict = {
            field: sanitized.model_dump(),
            "current_agent": self.agent_type.value,
            "revision": state["revision"] + 1,
        }
        if token_usage:
            updates["token_usage"] = [{"agent": self.agent_type.value, **token_usage}]
        return updates

    def _sanitize_output(self, output: ProjectTree) -> ProjectTree:
        seen: dict[str, ProjectFile] = {}
        for f in output.files:
            path = f.path.strip()
            if path in seen:
                continue
            seen[path] = ProjectFile(
                path=path,
                content=f.content.strip(),
                language=f.language.strip().lower(),
            )
        sorted_files = sorted(seen.values(), key=lambda x: x.path)
        return ProjectTree(
            root=output.root.strip().lower().replace(" ", "-"),
            files=sorted_files,
            dependency_files=list(dict.fromkeys(output.dependency_files)),
        )
