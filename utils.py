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
    """Yield files matching extension under src and tests."""
    for base_dir in ("src", "tests"):
        if not pathlib.Path(base_dir).exists():
            continue
        for root, dirs, files in os.walk(base_dir):
            dirs[:] = sorted(d for d in dirs if d != "__pycache__")
            root_path = pathlib.Path(root)
            for filename in sorted(files):
                if filename.endswith(extension):
                    yield root_path / filename
