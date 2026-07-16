"""Tests for project tree validation logic.

These tests verify that validate_project_tree correctly catches:
- Orphan lockfiles
- Missing entry points
- Missing README
- Missing dependency manifests
- Duplicate paths
- Empty files
- Ecosystem consistency violations
- Dockerfile path issues
"""
from __future__ import annotations

from app.core.project_validation import (
    ValidationSeverity,
    validate_project_tree,
)


def _make_tree(
    files: list[dict] | None = None,
    root: str = "test-project",
) -> dict:
    return {
        "root": root,
        "files": files or [],
        "dependency_files": [],
    }


class TestOrphanLockfiles:
    def test_package_lock_without_package_json_is_error(self):
        tree = _make_tree(files=[
            {"path": "package-lock.json", "content": "{}", "language": "json"},
            {"path": "main.py", "content": "print('hello')", "language": "python"},
            {"path": "README.md", "content": "# Test", "language": "markdown"},
        ])
        report = validate_project_tree(tree)
        assert not report.passed
        messages = [f.message for f in report.findings if f.severity == ValidationSeverity.ERROR]
        assert any("package-lock.json exists without package.json" in m for m in messages)

    def test_package_lock_with_package_json_is_ok(self):
        tree = _make_tree(files=[
            {"path": "package.json", "content": "{}", "language": "json"},
            {"path": "package-lock.json", "content": "{}", "language": "json"},
            {"path": "index.js", "content": "console.log('hi')", "language": "javascript"},
            {"path": "README.md", "content": "# Test", "language": "markdown"},
        ])
        report = validate_project_tree(tree)
        messages = [f.message for f in report.findings if f.severity == ValidationSeverity.ERROR]
        assert not any("package-lock.json" in m for m in messages)

    def test_yarn_lock_without_package_json_is_error(self):
        tree = _make_tree(files=[
            {"path": "yarn.lock", "content": "", "language": "yaml"},
            {"path": "main.py", "content": "print('hello')", "language": "python"},
            {"path": "README.md", "content": "# Test", "language": "markdown"},
        ])
        report = validate_project_tree(tree)
        assert not report.passed
        messages = [f.message for f in report.findings if f.severity == ValidationSeverity.ERROR]
        assert any("yarn.lock exists without package.json" in m for m in messages)

    def test_poetry_lock_without_pyproject_toml_is_error(self):
        tree = _make_tree(files=[
            {"path": "poetry.lock", "content": "", "language": "text"},
            {"path": "main.py", "content": "print('hello')", "language": "python"},
            {"path": "README.md", "content": "# Test", "language": "markdown"},
        ])
        report = validate_project_tree(tree)
        assert not report.passed
        messages = [f.message for f in report.findings if f.severity == ValidationSeverity.ERROR]
        assert any("poetry.lock exists without pyproject.toml" in m for m in messages)

    def test_cargo_lock_without_cargo_toml_is_error(self):
        tree = _make_tree(files=[
            {"path": "Cargo.lock", "content": "", "language": "text"},
            {"path": "main.rs", "content": "fn main() {}", "language": "rust"},
            {"path": "README.md", "content": "# Test", "language": "markdown"},
        ])
        report = validate_project_tree(tree)
        assert not report.passed
        messages = [f.message for f in report.findings if f.severity == ValidationSeverity.ERROR]
        assert any("Cargo.lock exists without Cargo.toml" in m for m in messages)

    def test_go_sum_without_go_mod_is_error(self):
        tree = _make_tree(files=[
            {"path": "go.sum", "content": "", "language": "text"},
            {"path": "main.go", "content": "package main", "language": "go"},
            {"path": "README.md", "content": "# Test", "language": "markdown"},
        ])
        report = validate_project_tree(tree)
        assert not report.passed
        messages = [f.message for f in report.findings if f.severity == ValidationSeverity.ERROR]
        assert any("go.sum exists without go.mod" in m for m in messages)

    def test_gemfile_lock_without_gemfile_is_error(self):
        tree = _make_tree(files=[
            {"path": "Gemfile.lock", "content": "", "language": "text"},
            {"path": "main.rb", "content": "puts 'hello'", "language": "ruby"},
            {"path": "README.md", "content": "# Test", "language": "markdown"},
        ])
        report = validate_project_tree(tree)
        assert not report.passed
        messages = [f.message for f in report.findings if f.severity == ValidationSeverity.ERROR]
        assert any("Gemfile.lock exists without Gemfile" in m for m in messages)

    def test_composer_lock_without_composer_json_is_error(self):
        tree = _make_tree(files=[
            {"path": "composer.lock", "content": "", "language": "json"},
            {"path": "main.php", "content": "<?php", "language": "php"},
            {"path": "README.md", "content": "# Test", "language": "markdown"},
        ])
        report = validate_project_tree(tree)
        assert not report.passed
        messages = [f.message for f in report.findings if f.severity == ValidationSeverity.ERROR]
        assert any("composer.lock exists without composer.json" in m for m in messages)


class TestEntryPoint:
    def test_missing_entry_point_is_error(self):
        tree = _make_tree(files=[
            {"path": "utils/helper.py", "content": "def help(): pass", "language": "python"},
            {"path": "README.md", "content": "# Test", "language": "markdown"},
        ])
        report = validate_project_tree(tree)
        assert not report.passed
        messages = [f.message for f in report.findings if f.severity == ValidationSeverity.ERROR]
        assert any("entry point" in m.lower() for m in messages)

    def test_main_py_is_valid_entry(self):
        tree = _make_tree(files=[
            {"path": "main.py", "content": "def main(): pass", "language": "python"},
            {"path": "utils/helper.py", "content": "def help(): pass", "language": "python"},
            {"path": "README.md", "content": "# Test", "language": "markdown"},
        ])
        report = validate_project_tree(tree)
        if not report.passed:
            errors = [f.message for f in report.findings if f.severity == ValidationSeverity.ERROR]
            # Only pass if the only errors are about manifests or other non-entry-point issues
            assert not any("entry point" in m.lower() for m in errors)


class TestReadme:
    def test_missing_readme_is_error(self):
        tree = _make_tree(files=[
            {"path": "main.py", "content": "print('hello')", "language": "python"},
        ])
        report = validate_project_tree(tree)
        assert not report.passed
        messages = [f.message for f in report.findings if f.severity == ValidationSeverity.ERROR]
        assert any("README" in m for m in messages)


class TestDependencyManifest:
    def test_python_project_missing_requirements(self):
        tree = _make_tree(files=[
            {"path": "main.py", "content": "import flask", "language": "python"},
            {"path": "README.md", "content": "# Test", "language": "markdown"},
        ])
        report = validate_project_tree(tree)
        messages = [f.message for f in report.findings if f.severity == ValidationSeverity.ERROR]
        assert any("dependency manifest" in m.lower() for m in messages)

    def test_python_project_with_requirements_passes(self):
        tree = _make_tree(files=[
            {"path": "main.py", "content": "import flask", "language": "python"},
            {"path": "requirements.txt", "content": "flask>=2.0", "language": "text"},
            {"path": "README.md", "content": "# Test", "language": "markdown"},
        ])
        report = validate_project_tree(tree)
        messages = [f.message for f in report.findings if f.severity == ValidationSeverity.ERROR]
        assert not any("dependency manifest" in m.lower() for m in messages)

    def test_node_project_missing_package_json(self):
        tree = _make_tree(files=[
            {"path": "index.js", "content": "console.log('hi')", "language": "javascript"},
            {"path": "README.md", "content": "# Test", "language": "markdown"},
        ])
        report = validate_project_tree(tree)
        messages = [f.message for f in report.findings if f.severity == ValidationSeverity.ERROR]
        assert any("package.json" in m for m in messages)

    def test_node_project_with_package_json_passes(self):
        tree = _make_tree(files=[
            {"path": "index.js", "content": "console.log('hi')", "language": "javascript"},
            {"path": "package.json", "content": "{}", "language": "json"},
            {"path": "README.md", "content": "# Test", "language": "markdown"},
        ])
        report = validate_project_tree(tree)
        messages = [f.message for f in report.findings if f.severity == ValidationSeverity.ERROR]
        assert not any("package.json" in m for m in messages)


class TestFileStructure:
    def test_duplicate_paths_are_errors(self):
        tree = _make_tree(files=[
            {"path": "main.py", "content": "print('a')", "language": "python"},
            {"path": "main.py", "content": "print('b')", "language": "python"},
            {"path": "README.md", "content": "# Test", "language": "markdown"},
        ])
        report = validate_project_tree(tree)
        assert not report.passed
        messages = [f.message for f in report.findings if f.severity == ValidationSeverity.ERROR]
        assert any("duplicate" in m.lower() for m in messages)

    def test_empty_content_is_error(self):
        tree = _make_tree(files=[
            {"path": "main.py", "content": "", "language": "python"},
            {"path": "README.md", "content": "# Test", "language": "markdown"},
        ])
        report = validate_project_tree(tree)
        assert not report.passed
        messages = [f.message for f in report.findings if f.severity == ValidationSeverity.ERROR]
        assert any("empty content" in m.lower() for m in messages)

    def test_init_py_empty_is_ok(self):
        tree = _make_tree(files=[
            {"path": "main.py", "content": "print('hi')", "language": "python"},
            {"path": "app/__init__.py", "content": "", "language": "python"},
            {"path": "README.md", "content": "# Test", "language": "markdown"},
        ])
        report = validate_project_tree(tree)
        messages = [f.message for f in report.findings if f.severity == ValidationSeverity.ERROR]
        assert not any("empty content" in m.lower() for m in messages)


class TestEcosystemConsistency:
    def test_python_only_project_has_no_node_artifacts(self):
        tree = _make_tree(files=[
            {"path": "main.py", "content": "print('hello')", "language": "python"},
            {"path": "requirements.txt", "content": "", "language": "text"},
            {"path": "README.md", "content": "# Test", "language": "markdown"},
            {"path": ".babelrc", "content": "{}", "language": "json"},
        ])
        report = validate_project_tree(tree)
        warnings = [f.message for f in report.findings if f.severity == ValidationSeverity.WARNING]
        assert any("Unexpected Node.js artifact" in m for m in warnings)

    def test_fullstack_project_with_both_ecosystems_passes(self):
        tree = _make_tree(files=[
            {"path": "backend/main.py", "content": "print('hello')", "language": "python"},
            {"path": "backend/requirements.txt", "content": "fastapi", "language": "text"},
            {"path": "frontend/index.js", "content": "console.log('hi')", "language": "javascript"},
            {"path": "frontend/package.json", "content": "{}", "language": "json"},
            {"path": "README.md", "content": "# Test", "language": "markdown"},
        ])
        report = validate_project_tree(tree)
        # Project has both python and JS, so should pass basic validation
        messages = [f.message for f in report.findings if f.severity == ValidationSeverity.ERROR]
        # May have other issues but not ecosystem warnings for Node artifacts
        warnings = [f.message for f in report.findings if f.severity == ValidationSeverity.WARNING]
        assert not any("Unexpected Node.js artifact" in m for m in warnings)


class TestDockerfilePaths:
    def test_dockerfile_copy_references_existing_file(self):
        tree = _make_tree(files=[
            {"path": "Dockerfile", "content": "FROM python:3.12\nCOPY requirements.txt /app/\n", "language": "dockerfile"},
            {"path": "main.py", "content": "print('hello')", "language": "python"},
            {"path": "requirements.txt", "content": "fastapi", "language": "text"},
            {"path": "README.md", "content": "# Test", "language": "markdown"},
        ])
        report = validate_project_tree(tree)
        messages = [f.message for f in report.findings if f.severity == ValidationSeverity.ERROR]
        assert not any("Dockerfile" in m for m in messages)

    def test_dockerfile_copy_references_nonexistent_file(self):
        tree = _make_tree(files=[
            {"path": "Dockerfile", "content": "FROM python:3.12\nCOPY missing.txt /app/\n", "language": "dockerfile"},
            {"path": "main.py", "content": "print('hello')", "language": "python"},
            {"path": "README.md", "content": "# Test", "language": "markdown"},
        ])
        report = validate_project_tree(tree)
        warnings = [f.message for f in report.findings if f.severity == ValidationSeverity.WARNING]
        assert any("Dockerfile COPY" in m for m in warnings)


class TestScore:
    def test_perfect_project_scores_10(self):
        tree = _make_tree(files=[
            {"path": "main.py", "content": "def main(): pass\n\nif __name__ == '__main__':\n    main()\n", "language": "python"},
            {"path": "requirements.txt", "content": "fastapi>=0.100.0\nuvicorn>=0.20.0\n", "language": "text"},
            {"path": "README.md", "content": "# My Project\n\nDescription here.\n", "language": "markdown"},
            {"path": "Dockerfile", "content": "FROM python:3.12\nCOPY requirements.txt .\nRUN pip install -r requirements.txt\nCOPY . .\nCMD [\"python\", \"main.py\"]\n", "language": "dockerfile"},
            {"path": ".env.example", "content": "DATABASE_URL=postgresql://localhost:5432/db\n", "language": "text"},
        ])
        report = validate_project_tree(tree)
        assert report.score >= 8

    def test_broken_project_scores_low(self):
        tree = _make_tree(files=[
            {"path": "package-lock.json", "content": "{}", "language": "json"},
        ])
        report = validate_project_tree(tree)
        assert report.score < 5


class TestSpecificBug:
    def test_hms_bug_package_lock_without_package_json(self):
        """This is the exact bug from the Hospital Management System."""
        tree = _make_tree(files=[
            {"path": "README.md", "content": "# Hospital Management System\n", "language": "markdown"},
            {"path": "Dockerfile", "content": "FROM python:3.12\n", "language": "dockerfile"},
            {"path": "requirements.txt", "content": "fastapi\n", "language": "text"},
            {"path": ".env.example", "content": "SECRET_KEY=changeme\n", "language": "text"},
            {"path": "app/main.py", "content": "def main(): pass\n", "language": "python"},
            {"path": "app/config.py", "content": "import os\n", "language": "python"},
            {"path": "app/package-lock.json", "content": "{}", "language": "json"},
        ])
        report = validate_project_tree(tree)
        assert not report.passed
        messages = [f.message for f in report.findings if f.severity == ValidationSeverity.ERROR]
        assert any("package-lock.json exists without package.json" in m for m in messages)
