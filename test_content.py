"""Code quality tests for notebooks, encoding, linting, and type safety."""

from __future__ import annotations

import json
import subprocess
import warnings

import pytest

import utils


def test_notebooks_have_no_outputs() -> None:
    """Strip outputs from Jupyter notebooks and warn if any were found."""
    cleaned_notebooks = []

    for notebook_path in utils.iter_files(extension=".ipynb"):
        notebook = json.loads(notebook_path.read_text(encoding="utf-8"))
        changed = False
        for cell in notebook.get("cells", []):
            if cell.get("outputs") or cell.get("execution_count"):
                cell["outputs"] = []
                cell["execution_count"] = None
                changed = True

        if changed:
            cleaned_notebooks.append(str(notebook_path))
            notebook_path.write_text(
                json.dumps(notebook, indent=1, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )

    if cleaned_notebooks:
        paths = "\n".join(f"  {nb}" for nb in cleaned_notebooks)
        warnings.warn(
            f"Purged outputs from {len(cleaned_notebooks)} notebook(s):\n"
            f"{paths}\nPlease commit the cleaned files.",
            UserWarning,
            stacklevel=1,
        )


def test_only_ascii_characters() -> None:
    """Validate that Python source files contain only ASCII characters."""
    violations = [
        f"{py_file}:{line_num}:{char_idx}: "
        f"Non-ASCII character '{char}' (U+{ord(char):04X})"
        for py_file, line_num, line in utils.scan_files_by_line()
        for char_idx, char in enumerate(line, start=1)
        if not char.isascii()
    ]

    if violations:
        details = "\n".join(violations)
        raise pytest.fail.Exception(
            f"Found {len(violations)} non-ASCII character(s):\n{details}"
        )


def test_readability() -> None:
    """Validate that code passes Ruff lint checks."""
    if subprocess.run(["ruff", "check", "."], check=False).returncode != 0:
        raise pytest.fail.Exception("Readability error(s) found!")


def test_type_safety() -> None:
    """Validate that code passes ty type checks."""
    if subprocess.run(["ty", "check", "."], check=False).returncode != 0:
        raise pytest.fail.Exception("Typing error(s) found!")


def test_max_file_length() -> None:
    """Validate that Python files do not exceed 500 lines."""
    max_lines = 500
    violations = []

    for py_file in utils.iter_files():
        with py_file.open(encoding="utf-8") as f:
            line_count = sum(1 for _ in f)
        if line_count > max_lines:
            violations.append(f"{py_file}: {line_count} lines (max {max_lines})")

    if violations:
        details = "\n".join(violations)
        raise pytest.fail.Exception(
            f"Found {len(violations)} file(s) exceeding {max_lines} lines:\n{details}"
        )


if __name__ == "__main__":
    pytest.main(["-xvs", __file__])
