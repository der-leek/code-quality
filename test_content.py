"""Code quality tests for notebooks, encoding, linting, and type safety."""

from __future__ import annotations

import ast
import json
import subprocess
from typing import TYPE_CHECKING
import warnings

import pytest

import utils

if TYPE_CHECKING:
    from collections.abc import Iterator
    import pathlib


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
            violations.append(
                f"{py_file}: {line_count} lines (max {max_lines})"
            )

    if violations:
        details = "\n".join(violations)
        raise pytest.fail.Exception(
            f"Found {len(violations)} file(s) exceeding "
            f"{max_lines} lines:\n{details}"
        )


def test_max_indentation_depth() -> None:
    """Validate function body indentation limits across repository files."""
    violations: list[str] = []
    for py_file in utils.iter_files():
        tree = utils.parse_python_file(py_file)
        if tree is None:
            continue
        lines = py_file.read_text(encoding="utf-8").splitlines()
        violations.extend(_check_tree_indentation(py_file, tree, lines))

    if violations:
        details = "\n".join(violations)
        raise pytest.fail.Exception(
            f"Found {len(violations)} indentation violation(s):\n{details}"
        )


def _check_tree_indentation(
    py_file: pathlib.Path,
    tree: ast.Module,
    lines: list[str],
) -> list[str]:
    """Return indentation violations for all functions in one AST."""
    max_func_indents = 3
    max_nested_indents = 1
    skip_str_lines = _multiline_string_lines(tree)
    violations: list[str] = []
    for func_node, is_nested in _iter_functions(tree, in_func=False):
        max_indents = max_nested_indents if is_nested else max_func_indents
        msg = _function_indent_violation(
            py_file,
            func_node,
            lines,
            skip_str_lines=skip_str_lines,
            max_indents=max_indents,
            is_nested=is_nested,
        )
        if msg is not None:
            violations.append(msg)
    return violations


def _iter_functions(
    node: ast.AST,
    *,
    in_func: bool,
) -> Iterator[tuple[ast.FunctionDef | ast.AsyncFunctionDef, bool]]:
    """Yield (func_node, is_nested) pairs across AST subtrees."""
    for child in ast.iter_child_nodes(node):
        if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
            yield child, in_func
            yield from _iter_functions(child, in_func=True)
        else:
            yield from _iter_functions(child, in_func=in_func)


def _multiline_string_lines(tree: ast.Module) -> set[int]:
    """Collect continuation line numbers inside multiline string literals."""
    lines: set[int] = set()
    for node in ast.walk(tree):
        is_str = isinstance(node, ast.Constant) and isinstance(node.value, str)
        if not is_str:
            continue
        end = node.end_lineno or node.lineno
        if end > node.lineno:
            lines.update(range(node.lineno + 1, end + 1))
    return lines


def _function_indent_violation(
    py_file: pathlib.Path,
    func_node: ast.FunctionDef | ast.AsyncFunctionDef,
    lines: list[str],
    *,
    skip_str_lines: set[int],
    max_indents: int,
    is_nested: bool,
) -> str | None:
    """Return a violation message if func_node exceeds max_indents."""
    indent_width = 4
    body_indent = func_node.col_offset + indent_width
    excluded = _nested_def_lines(func_node) | skip_str_lines
    start = func_node.body[0].lineno
    end = func_node.end_lineno or start
    worst_spaces = 0
    worst_line = start
    for line_no in range(start, end + 1):
        if line_no in excluded:
            continue
        raw = lines[line_no - 1]
        stripped = raw.lstrip(" ")
        if not stripped:
            continue
        extra = len(raw) - len(stripped) - body_indent
        if extra > worst_spaces:
            worst_spaces = extra
            worst_line = line_no
    if worst_spaces <= max_indents * indent_width:
        return None
    kind = "nested function" if is_nested else "function"
    indents = worst_spaces / indent_width
    return (
        f"{py_file}:{worst_line}: {kind} '{func_node.name}' "
        f"has +{indents:g} indents (max {max_indents})"
    )


def _nested_def_lines(
    func_node: ast.FunctionDef | ast.AsyncFunctionDef,
) -> set[int]:
    """Collect line numbers belonging to nested defs or classes."""
    excluded: set[int] = set()
    for stmt in func_node.body:
        excluded.update(_collect_nested_ranges(stmt))
    return excluded


def _collect_nested_ranges(stmt: ast.AST) -> set[int]:
    """Collect line ranges of any nested FunctionDef or ClassDef nodes."""
    excluded: set[int] = set()
    def_types = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
    for sub in ast.walk(stmt):
        if isinstance(sub, def_types):
            end = sub.end_lineno or sub.lineno
            excluded.update(range(sub.lineno, end + 1))
    return excluded


if __name__ == "__main__":
    pytest.main(["-xvs", __file__])
