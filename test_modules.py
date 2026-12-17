"""Tests for __init__.py structure and module-only imports."""

from __future__ import annotations

import ast
import functools
import importlib
import inspect
import pathlib
import re

import pytest

import utils

_MODULES_HEADER_PATTERN = re.compile(r"^\s*Modules:\s*$")
_MODULE_ENTRY_PATTERN = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*)\s*:")
_EXEMPT_MODULES = (
    "typing",
    "typing_extensions",
    "collections.abc",
    "six.moves",
    "__future__",
)


def test_lean_init_files() -> None:
    """Validate that __init__.py files only contain module docstrings."""
    violations = []
    docstring_issues = []

    for py_file in utils.iter_files():
        if py_file.name != "__init__.py":
            continue
        file_violations, file_issues = _validate_init_file(py_file)
        violations.extend(file_violations)
        docstring_issues.extend(file_issues)

    errors = []
    if docstring_issues:
        details = "\n".join(f"  {entry}" for entry in docstring_issues)
        errors.append(f"Incomplete docstrings:\n{details}")
    if violations:
        details = "\n".join(f"  {v}" for v in violations)
        errors.append(f"Non-docstring statements found:\n{details}")

    if errors:
        raise pytest.fail.Exception(
            "__init__.py violation(s) found!\n" + "\n\n".join(errors)
        )


def _validate_init_file(
    py_file: pathlib.Path,
) -> tuple[list[str], list[str]]:
    """Return violations and Modules section issues for an __init__.py file."""
    tree = utils.parse_python_file(py_file)
    if tree is None:
        return [], []

    docstring_text = ""
    body_nodes = tree.body
    if (
        tree.body
        and isinstance(first := tree.body[0], ast.Expr)
        and isinstance(first.value, ast.Constant)
        and isinstance(first.value.value, str)
    ):
        docstring_text = first.value.value
        body_nodes = tree.body[1:]

    violations = [
        f"{py_file}:{node.lineno}: {type(node).__name__} statement found"
        for node in body_nodes
    ]
    return violations, _validate_modules_section(py_file, docstring_text)


def _validate_modules_section(
    py_file: pathlib.Path,
    docstring_text: str,
) -> list[str]:
    """Compare the Modules docstring section against modules on disk."""
    if not docstring_text:
        return []

    actual_modules = _get_package_modules(py_file)
    if not actual_modules:
        return []

    documented = _parse_documented_modules(docstring_text)
    if documented is None:
        return [f"{py_file}: No 'Modules:' section"]

    issues = []
    if missing := actual_modules - documented:
        issues.append(f"{py_file}: Missing {sorted(missing)}")
    if stale := documented - actual_modules:
        issues.append(f"{py_file}: Stale {sorted(stale)}")
    return issues


def _get_package_modules(init_file: pathlib.Path) -> set[str]:
    """Return module and subpackage names inside init_file's directory."""
    modules = set()
    for item in init_file.parent.iterdir():
        is_module = (
            item.is_file()
            and item.suffix == ".py"
            and item.name != "__init__.py"
        )
        if is_module:
            modules.add(item.stem)
        elif item.is_dir() and (item / "__init__.py").exists():
            modules.add(item.name)
    return modules


def _parse_documented_modules(docstring: str) -> set[str] | None:
    """Extract module names from a Google-style Modules docstring section."""
    lines = docstring.splitlines()
    header_index = next(
        (
            i
            for i, line in enumerate(lines)
            if _MODULES_HEADER_PATTERN.match(line)
        ),
        None,
    )
    if header_index is None:
        return None

    header_line = lines[header_index]
    header_indent = len(header_line) - len(header_line.lstrip())
    names: set[str] = set()
    entry_indent: int | None = None

    for line in lines[header_index + 1 :]:
        stripped = line.strip()
        if not stripped:
            continue
        indent = len(line) - len(line.lstrip())
        if indent <= header_indent and stripped.endswith(":"):
            break
        if entry_indent is None:
            entry_indent = indent
        if indent <= entry_indent and (
            match := _MODULE_ENTRY_PATTERN.match(stripped)
        ):
            names.add(match.group(1))

    return names


def test_no_direct_member_imports() -> None:
    """Validate that imports target modules rather than individual members."""
    violations = []

    for py_file in utils.iter_files():
        tree = utils.parse_python_file(py_file)
        if tree is None:
            continue

        for node in ast.walk(tree):
            if not isinstance(node, ast.ImportFrom) or node.module is None:
                continue
            if any(
                node.module == exempt or node.module.startswith(f"{exempt}.")
                for exempt in _EXEMPT_MODULES
            ):
                continue
            violations.extend(
                f"{py_file}:{node.lineno}: "
                f"from {node.module} import {alias.name}"
                for alias in node.names
                if alias.name != "*"
                and not _is_module_import(node.module, alias.name)
            )

    if violations:
        details = "\n".join(violations)
        raise pytest.fail.Exception(
            f"Found {len(violations)} direct member import(s):\n{details}"
        )


@functools.cache
def _is_module_import(module_name: str, member_name: str) -> bool:
    """Return whether member_name in module_name resolves to a module."""
    rel_parts = pathlib.Path(*module_name.split("."))
    for root_dir in (pathlib.Path("."), pathlib.Path("src")):
        base_path = root_dir / rel_parts
        if (base_path / f"{member_name}.py").exists() or (
            base_path / member_name / "__init__.py"
        ).exists():
            return True

    try:
        module = importlib.import_module(module_name)
        if inspect.ismodule(getattr(module, member_name, None)):
            return True
    except ImportError:
        pass

    try:
        importlib.import_module(f"{module_name}.{member_name}")
    except ImportError:
        return False
    return True


if __name__ == "__main__":
    pytest.main(["-xvs", __file__])
