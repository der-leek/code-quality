"""Utilities for code quality checks."""

from __future__ import annotations

import ast
import os
import pathlib
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterator


def parse_python_file(file_path: pathlib.Path) -> ast.Module | None:
    """Parse a Python file into an AST, or return None on syntax errors."""
    try:
        return ast.parse(
            file_path.read_text(encoding="utf-8"),
            filename=str(file_path),
        )
    except SyntaxError:
        return None


def scan_files_by_line() -> Iterator[tuple[pathlib.Path, int, str]]:
    """Yield (file_path, line_number, line) for each line in Python files."""
    for py_file in iter_files():
        with py_file.open(encoding="utf-8") as f:
            for line_num, line in enumerate(f, start=1):
                yield py_file, line_num, line


def iter_files(extension: str = ".py") -> Iterator[pathlib.Path]:
    """Yield repository files matching extension, pruning caches and envs."""
    excluded_dirs = {
        ".venv",
        "venv",
        ".env",
        "env",
        ".git",
        ".ipynb_checkpoints",
        "__pycache__",
        ".pytest_cache",
        ".ruff_cache",
        ".ty_cache",
        ".mypy_cache",
    }
    for root, dirs, files in os.walk("."):
        dirs[:] = sorted(d for d in dirs if d not in excluded_dirs)
        root_path = pathlib.Path(root)
        for filename in sorted(files):
            if filename.endswith(extension):
                yield root_path / filename
