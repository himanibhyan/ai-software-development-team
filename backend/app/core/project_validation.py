from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import Enum
from pathlib import PurePosixPath
from typing import Any


class ValidationSeverity(Enum):
    ERROR = "error"
    WARNING = "warning"
    INFO = "info"


@dataclass
class ValidationFinding:
    severity: ValidationSeverity
    message: str
    category: str = "structure"

    def dict(self) -> dict[str, str]:
        return {"severity": self.severity.value, "message": self.message, "category": self.category}


@dataclass
class ValidationReport:
    passed: bool
    score: int
    max_score: int
    findings: list[ValidationFinding] = field(default_factory=list)

    def dict(self) -> dict[str, Any]:
        return {
            "passed": self.passed,
            "score": self.score,
            "max_score": self.max_score,
            "findings": [f.dict() for f in self.findings],
        }


ORPHAN_RULES: list[tuple[str, str, str]] = [
    ("package-lock.json", "package.json", "package-lock.json exists without package.json"),
    ("yarn.lock", "package.json", "yarn.lock exists without package.json"),
    ("pnpm-lock.yaml", "package.json", "pnpm-lock.yaml exists without package.json"),
    ("npm-shrinkwrap.json", "package.json", "npm-shrinkwrap.json exists without package.json"),
    ("poetry.lock", "pyproject.toml", "poetry.lock exists without pyproject.toml"),
    ("composer.lock", "composer.json", "composer.lock exists without composer.json"),
    ("Gemfile.lock", "Gemfile", "Gemfile.lock exists without Gemfile"),
    ("Cargo.lock", "Cargo.toml", "Cargo.lock exists without Cargo.toml"),
    ("go.sum", "go.mod", "go.sum exists without go.mod"),
]

NODE_ARTIFACTS: set[str] = {
    "package.json", "package-lock.json", "yarn.lock", "pnpm-lock.yaml",
    "npm-shrinkwrap.json", ".babelrc", "webpack.config.js", "vite.config.js",
    "vite.config.ts", "tsconfig.json", ".eslintrc.js", ".prettierrc",
    "node_modules/",
}

PYTHON_ARTIFACTS: set[str] = {
    "requirements.txt", "setup.py", "setup.cfg", "pyproject.toml",
    "Pipfile", "Pipfile.lock", "poetry.lock", "MANIFEST.in",
}

ENTRY_POINTS: set[str] = {"main.py", "manage.py", "index.py", "app.py", "server.py", "cli.py"}
COMMON_SOURCE_DIRS: set[str] = {"app/", "src/", "backend/", "server/", "core/", "project/"}
ENTRY_POINT_SUBDIRS: set[str] = {f"{d}{ep}" for d in COMMON_SOURCE_DIRS for ep in ENTRY_POINTS}

REQUIRED_DOCS: set[str] = {"README.md"}


def _root_file_names(files: list[dict[str, Any]]) -> set[str]:
    return {f["path"].rsplit("/", 1)[-1] for f in files if "/" not in f["path"]}


def _file_paths(files: list[dict[str, Any]]) -> set[str]:
    return {f["path"].strip() for f in files}


def _detect_languages(files: list[dict[str, Any]]) -> set[str]:
    langs: set[str] = set()
    ext_map: dict[str, str] = {
        ".py": "python", ".js": "javascript", ".ts": "typescript",
        ".jsx": "javascript", ".tsx": "typescript",
        ".go": "go", ".rs": "rust",
        ".java": "java", ".kt": "kotlin",
        ".rb": "ruby", ".php": "php",
        ".swift": "swift", ".c": "c", ".h": "c",
        ".cpp": "cpp", ".hpp": "cpp",
    }
    for f in files:
        for ext, lang in ext_map.items():
            if f["path"].endswith(ext):
                langs.add(lang)
                break
    return langs


def _check_orphan_files(
    fp_set: set[str],
    root_names: set[str],
    findings: list[ValidationFinding],
) -> None:
    for lockfile, manifest, message in ORPHAN_RULES:
        if lockfile in fp_set or lockfile in root_names:
            if manifest not in fp_set and manifest not in root_names:
                findings.append(ValidationFinding(
                    severity=ValidationSeverity.ERROR,
                    message=message,
                    category="orphan_file",
                ))

    lockfile_names = {r[0] for r in ORPHAN_RULES}
    manifest_names = {r[1] for r in ORPHAN_RULES}
    orphans_with_manifest = set()
    for f_path in fp_set:
        fname = f_path.rsplit("/", 1)[-1]
        if fname in lockfile_names:
            parent_manifest = next((r[1] for r in ORPHAN_RULES if r[0] == fname), None)
            if parent_manifest and (parent_manifest in fp_set or parent_manifest in root_names):
                orphans_with_manifest.add(fname)

    # Check for unknown configuration files
    for f_path in fp_set:
        fname = f_path.rsplit("/", 1)[-1]
        if fname in lockfile_names:
            parent_manifest = next((r[1] for r in ORPHAN_RULES if r[0] == fname), None)
            if parent_manifest and (parent_manifest in fp_set or parent_manifest in root_names):
                continue  # has its manifest, ok
            # already caught by the loop above


def _check_entry_point(
    files: list[dict[str, Any]],
    fp_set: set[str],
    root_names: set[str],
    findings: list[ValidationFinding],
) -> None:
    has_entry = bool(ENTRY_POINTS & root_names)
    if not has_entry:
        file_names = {f.rsplit("/", 1)[-1] for f in fp_set}
        has_entry = bool(ENTRY_POINTS & file_names)
    if not has_entry:
        findings.append(ValidationFinding(
            severity=ValidationSeverity.ERROR,
            message=f"No main entry point found (expected one of: {', '.join(sorted(ENTRY_POINTS))} at any level)",
            category="entry_point",
        ))


def _check_readme(fp_set: set[str], findings: list[ValidationFinding]) -> None:
    missing = REQUIRED_DOCS - fp_set
    if missing:
        findings.append(ValidationFinding(
            severity=ValidationSeverity.ERROR,
            message=f"Missing required documentation: {', '.join(sorted(missing))}",
            category="documentation",
        ))


def _check_dependency_manifest(
    languages: set[str],
    fp_set: set[str],
    findings: list[ValidationFinding],
) -> None:
    PYTHON_MANIFESTS = {"requirements.txt", "setup.py", "setup.cfg", "pyproject.toml", "Pipfile"}
    NODE_MANIFESTS = {"package.json"}

    if "python" in languages:
        if not PYTHON_MANIFESTS & fp_set:
            findings.append(ValidationFinding(
                severity=ValidationSeverity.WARNING,
                message="Python project missing dependency manifest (expected one of: requirements.txt, pyproject.toml, setup.py, setup.cfg, Pipfile)",
                category="dependency_manifest",
            ))
    if "javascript" in languages or "typescript" in languages:
        if not NODE_MANIFESTS & fp_set:
            findings.append(ValidationFinding(
                severity=ValidationSeverity.WARNING,
                message="Node.js project missing package.json",
                category="dependency_manifest",
            ))


def _check_file_structure(
    files: list[dict[str, Any]],
    findings: list[ValidationFinding],
) -> None:
    seen_paths: set[str] = set()
    for i, f in enumerate(files):
        fp = f["path"].strip()
        if not fp:
            findings.append(ValidationFinding(
                severity=ValidationSeverity.ERROR,
                message=f"File at index {i} has an empty path",
            ))
            continue
        if fp.startswith("/") or fp.startswith(".."):
            findings.append(ValidationFinding(
                severity=ValidationSeverity.ERROR,
                message=f"File '{fp}' has an invalid path (must be relative)",
            ))
            continue
        if PurePosixPath(fp) is None:
            findings.append(ValidationFinding(
                severity=ValidationSeverity.ERROR,
                message=f"File '{fp}' is not a valid POSIX path",
            ))
            continue
        if fp in seen_paths:
            findings.append(ValidationFinding(
                severity=ValidationSeverity.ERROR,
                message=f"Duplicate file path: '{fp}'",
            ))
        seen_paths.add(fp)

        content = f.get("content", "")
        fname = fp.rsplit("/", 1)[-1]
        if not content.strip() and fname not in {"__init__.py", ".gitkeep"}:
            findings.append(ValidationFinding(
                severity=ValidationSeverity.ERROR,
                message=f"File '{fp}' has empty content",
            ))


def _check_ecosystem_consistency(
    languages: set[str],
    fp_set: set[str],
    root_names: set[str],
    findings: list[ValidationFinding],
) -> None:
    is_python_only = languages == {"python"}
    has_node = bool(languages & {"javascript", "typescript"})

    if is_python_only:
        for artifact in NODE_ARTIFACTS:
            if artifact in fp_set or artifact in root_names:
                findings.append(ValidationFinding(
                    severity=ValidationSeverity.WARNING,
                    message=f"Unexpected Node.js artifact '{artifact}' in Python-only project",
                    category="ecosystem_consistency",
                ))


def _check_dockerfile_paths(
    files: list[dict[str, Any]],
    fp_set: set[str],
    findings: list[ValidationFinding],
) -> None:
    for f in files:
        if f["path"] == "Dockerfile" or f["path"].endswith("/Dockerfile"):
            content = f.get("content", "")
            for m in re.finditer(r"^COPY\s+(\S+)\s+", content, re.MULTILINE):
                src_path = m.group(1)
                if src_path.startswith("/"):
                    continue
                if src_path.startswith(".."):
                    findings.append(ValidationFinding(
                        severity=ValidationSeverity.ERROR,
                        message=f"Dockerfile COPY references parent directory '{src_path}'",
                        category="dockerfile",
                    ))
                    continue
                resolved = src_path.rstrip("/")
                if resolved not in fp_set and not any(
                    p.startswith(resolved + "/") for p in fp_set
                ):
                    # It could be a Docker build context path; warn but don't error
                    findings.append(ValidationFinding(
                        severity=ValidationSeverity.WARNING,
                        message=f"Dockerfile COPY references '{src_path}' which is not in the project files",
                        category="dockerfile",
                    ))


def validate_project_tree(data: dict[str, Any]) -> ValidationReport:
    """Validate a ProjectTree dict for internal consistency.

    Returns a ValidationReport with findings grouped by severity.
    """
    findings: list[ValidationFinding] = []
    files: list[dict[str, Any]] = data.get("files", [])

    fp_set = _file_paths(files)
    root_names = _root_file_names(files)
    languages = _detect_languages(files)

    # Check 1: Entry point
    _check_entry_point(files, fp_set, root_names, findings)

    # Check 2: README
    _check_readme(fp_set, findings)

    # Check 3: Dependency manifest
    _check_dependency_manifest(languages, fp_set, findings)

    # Check 4: File structure (paths, duplicates, empty content)
    _check_file_structure(files, findings)

    # Check 5: Orphan files
    _check_orphan_files(fp_set, root_names, findings)

    # Check 6: Ecosystem consistency
    _check_ecosystem_consistency(languages, fp_set, root_names, findings)

    # Check 7: Dockerfile path consistency
    _check_dockerfile_paths(files, fp_set, findings)

    # Compute score
    total_checks = 10
    passed_checks = total_checks

    error_count = sum(1 for f in findings if f.severity == ValidationSeverity.ERROR)
    warning_count = sum(1 for f in findings if f.severity == ValidationSeverity.WARNING)

    # Deduct for errors (2 points each) and warnings (1 point each)
    deduction = error_count * 2 + warning_count
    score = max(0, total_checks - deduction)

    overall_passed = error_count == 0

    return ValidationReport(
        passed=overall_passed,
        score=score,
        max_score=total_checks,
        findings=findings,
    )
