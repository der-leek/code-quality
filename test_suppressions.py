"""Tests ensuring no new lint or type suppression comments are added."""

from __future__ import annotations

import os
import pathlib
import re
import subprocess

import pytest

_SUPPRESSION_PATTERN = re.compile(
    r"#\s*(?:(?:ruff:\s*)?noqa|(?:type|ty):\s*ignore)"
)
_HUNK_HEADER_PATTERN = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@")


def test_no_new_suppressions() -> None:
    """Fail if new suppression comments appear in changed or untracked files."""
    target = _resolve_diff_target()
    diff_result = subprocess.run(
        ["git", "diff", "--unified=0", target],
        capture_output=True,
        text=True,
        check=False,
    )
    findings = _extract_diff_suppressions(diff_result.stdout)
    findings.extend(_extract_untracked_suppressions())

    if findings:
        details = "\n".join(f"  {finding}" for finding in findings)
        pytest.fail(
            f"New suppression(s) found!\n{details}\n\n"
            f"{len(findings)} new suppression comment(s) detected."
        )


def _resolve_diff_target() -> str:
    """Return the git ref to diff against, or the empty tree if unborn."""
    target = os.environ.get("HEAD", "HEAD")
    check = subprocess.run(
        ["git", "rev-parse", "--verify", target],
        capture_output=True,
        text=True,
        check=False,
    )
    if check.returncode == 0:
        return target

    empty_tree = subprocess.run(
        ["git", "hash-object", "-t", "tree", "/dev/null"],
        capture_output=True,
        text=True,
        check=True,
    )
    return empty_tree.stdout.strip()


def _extract_diff_suppressions(diff_output: str) -> list[str]:
    """Return file:line: content entries for added suppression comments."""
    findings = []
    current_file = ""
    line_num = 0

    for line in diff_output.splitlines():
        if line.startswith("+++ b/"):
            candidate = line.removeprefix("+++ b/")
            current_file = candidate if _is_checked_file(candidate) else ""
        elif line.startswith("+++ "):
            current_file = ""
        elif hunk := _HUNK_HEADER_PATTERN.match(line):
            line_num = int(hunk.group(1))
        elif line.startswith("+") and current_file:
            content = line[1:]
            if _SUPPRESSION_PATTERN.search(content):
                findings.append(f"{current_file}:{line_num}: {content.strip()}")
            line_num += 1
        elif line.startswith(" "):
            line_num += 1

    return findings


def _extract_untracked_suppressions() -> list[str]:
    """Return file:line: content entries for suppressions in untracked files."""
    untracked = subprocess.run(
        ["git", "ls-files", "--others", "--exclude-standard"],
        capture_output=True,
        text=True,
        check=False,
    )
    findings = []
    for raw_path in untracked.stdout.splitlines():
        if not _is_checked_file(raw_path):
            continue
        file_path = pathlib.Path(raw_path)
        if not file_path.is_file():
            continue
        lines = file_path.read_text(
            encoding="utf-8",
            errors="replace",
        ).splitlines()
        for line_num, line in enumerate(lines, start=1):
            if _SUPPRESSION_PATTERN.search(line):
                findings.append(f"{file_path}:{line_num}: {line.strip()}")
    return findings


def _is_checked_file(path_str: str) -> bool:
    """Return whether path_str is a Python file or pyproject.toml."""
    path = pathlib.Path(path_str)
    return path.suffix == ".py" or path.name == "pyproject.toml"


if __name__ == "__main__":
    pytest.main(["-xvs", __file__])
