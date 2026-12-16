"""Validation tests for suppression comment checks."""

from __future__ import annotations

import contextlib
import subprocess
from typing import TYPE_CHECKING

import pytest

import test_suppressions

if TYPE_CHECKING:
    import pathlib


def test_unchanged_suppressions_pass(tmp_path: pathlib.Path) -> None:
    """Pass when existing committed suppressions are unchanged."""
    noqa_tag = "# " + "noqa: F401"
    _init_git_repo(tmp_path)
    tracked_py = tmp_path / "existing.py"
    tracked_py.write_text(f"import os  {noqa_tag}\n", encoding="utf-8")
    _git_commit_all(tmp_path, "Initial commit")

    tracked_py.write_text(
        f"import os  {noqa_tag}\nVALUE = 1\n",
        encoding="utf-8",
    )
    (tmp_path / "notes.txt").write_text(
        f"ignored text {noqa_tag}\n",
        encoding="utf-8",
    )

    with contextlib.chdir(tmp_path):
        test_suppressions.test_no_new_suppressions()


def test_added_suppression_in_python_file_fails(
    tmp_path: pathlib.Path,
) -> None:
    """Fail with line location when a suppression is added to a Python file."""
    _init_git_repo(tmp_path)
    tracked_py = tmp_path / "module.py"
    tracked_py.write_text("VALUE = 1\n", encoding="utf-8")
    _git_commit_all(tmp_path, "Initial commit")

    type_ignore = "# " + "type: ignore[assignment]"
    tracked_py.write_text(
        f'VALUE = 1\nBAD: int = "bad"  {type_ignore}\n',
        encoding="utf-8",
    )

    with (
        contextlib.chdir(tmp_path),
        pytest.raises(
            pytest.fail.Exception,
            match=r"module\.py:2:",
        ) as exc,
    ):
        test_suppressions.test_no_new_suppressions()

    assert "New suppression" in str(exc.value)


def test_added_suppression_in_pyproject_fails(tmp_path: pathlib.Path) -> None:
    """Fail with line location when a suppression is added to pyproject.toml."""
    _init_git_repo(tmp_path)
    pyproject = tmp_path / "pyproject.toml"
    pyproject.write_text('[project]\nname = "demo"\n', encoding="utf-8")
    _git_commit_all(tmp_path, "Initial commit")

    ruff_noqa = "# " + "ruff: noqa"
    pyproject.write_text(
        f'[project]\nname = "demo"  {ruff_noqa}\n',
        encoding="utf-8",
    )

    with (
        contextlib.chdir(tmp_path),
        pytest.raises(
            pytest.fail.Exception,
            match=r"pyproject\.toml:2:",
        ),
    ):
        test_suppressions.test_no_new_suppressions()


def test_untracked_suppression_in_unborn_repo_fails(
    tmp_path: pathlib.Path,
) -> None:
    """Fail with line location for an untracked file in an unborn repo."""
    _init_git_repo(tmp_path)
    ty_ignore = "# " + "ty: ignore"
    (tmp_path / "untracked.py").write_text(
        f"VALUE = 1  {ty_ignore}\n",
        encoding="utf-8",
    )

    with (
        contextlib.chdir(tmp_path),
        pytest.raises(
            pytest.fail.Exception,
            match=r"untracked\.py:1:",
        ),
    ):
        test_suppressions.test_no_new_suppressions()


def _init_git_repo(repo_dir: pathlib.Path) -> None:
    """Initialize a temporary git repository with local identity."""
    subprocess.run(
        ["git", "init"],
        cwd=repo_dir,
        check=True,
        capture_output=True,
        text=True,
    )
    subprocess.run(
        ["git", "config", "user.name", "Test User"],
        cwd=repo_dir,
        check=True,
        capture_output=True,
        text=True,
    )
    subprocess.run(
        ["git", "config", "user.email", "test@example.com"],
        cwd=repo_dir,
        check=True,
        capture_output=True,
        text=True,
    )


def _git_commit_all(repo_dir: pathlib.Path, message: str) -> None:
    """Stage and commit all files in repo_dir."""
    subprocess.run(
        ["git", "add", "."],
        cwd=repo_dir,
        check=True,
        capture_output=True,
        text=True,
    )
    subprocess.run(
        ["git", "commit", "-m", message],
        cwd=repo_dir,
        check=True,
        capture_output=True,
        text=True,
    )
