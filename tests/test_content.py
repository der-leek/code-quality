"""Validation tests for content quality checks."""

from __future__ import annotations

import contextlib
import json
from typing import TYPE_CHECKING
import warnings

import pytest

import test_content

if TYPE_CHECKING:
    import pathlib


def test_notebooks_without_outputs_pass(tmp_path: pathlib.Path) -> None:
    """Pass without warnings when notebooks already have empty outputs."""
    notebook_path = tmp_path / "clean.ipynb"
    original_data = {
        "cells": [
            {
                "cell_type": "code",
                "execution_count": None,
                "outputs": [],
                "source": ["x = 1\n"],
            }
        ],
        "metadata": {},
        "nbformat": 4,
        "nbformat_minor": 5,
    }
    notebook_path.write_text(
        json.dumps(original_data, indent=1) + "\n",
        encoding="utf-8",
    )

    with (
        contextlib.chdir(tmp_path),
        warnings.catch_warnings(record=True) as recorded,
    ):
        warnings.simplefilter("always")
        test_content.test_notebooks_have_no_outputs()

    actual_data = json.loads(notebook_path.read_text(encoding="utf-8"))
    assert recorded == []
    assert actual_data == original_data


def test_notebooks_with_outputs_warn_and_strip(tmp_path: pathlib.Path) -> None:
    """Strip notebook outputs and emit a UserWarning when outputs exist."""
    notebook_path = tmp_path / "dirty.ipynb"
    dirty_data = {
        "cells": [
            {
                "cell_type": "code",
                "execution_count": 3,
                "outputs": [{"output_type": "stream", "text": ["hello\n"]}],
                "source": ["print('hello')\n"],
            }
        ],
        "metadata": {},
        "nbformat": 4,
        "nbformat_minor": 5,
    }
    notebook_path.write_text(
        json.dumps(dirty_data, indent=1) + "\n",
        encoding="utf-8",
    )

    with (
        contextlib.chdir(tmp_path),
        pytest.warns(UserWarning, match="Purged outputs from 1 notebook"),
    ):
        test_content.test_notebooks_have_no_outputs()

    cleaned = json.loads(notebook_path.read_text(encoding="utf-8"))
    assert cleaned["cells"][0]["outputs"] == []
    assert cleaned["cells"][0]["execution_count"] is None


def test_ascii_only_files_pass(tmp_path: pathlib.Path) -> None:
    """Pass when Python files contain only ASCII characters."""
    (tmp_path / "ascii_ok.py").write_text(
        '"""ASCII module."""\n\nVALUE = "hello"\n',
        encoding="utf-8",
    )

    with contextlib.chdir(tmp_path):
        test_content.test_only_ascii_characters()


def test_non_ascii_character_fails(tmp_path: pathlib.Path) -> None:
    """Fail with codepoint details when a Python file has non-ASCII text."""
    non_ascii = "\u00e9"
    (tmp_path / "non_ascii.py").write_text(
        f'"""Bad module."""\n\nTEXT = "caf{non_ascii}"\n',
        encoding="utf-8",
    )

    with (
        contextlib.chdir(tmp_path),
        pytest.raises(pytest.fail.Exception, match=r"U\+00E9"),
    ):
        test_content.test_only_ascii_characters()


def test_readable_code_passes(tmp_path: pathlib.Path) -> None:
    """Pass when Python code satisfies Ruff lint checks."""
    (tmp_path / "clean_code.py").write_text(
        '"""Clean module."""\n\n\ndef add(left: int, right: int) -> int:\n'
        '    """Add two integers."""\n    return left + right\n',
        encoding="utf-8",
    )

    with contextlib.chdir(tmp_path):
        test_content.test_readability()


def test_lint_violation_fails(tmp_path: pathlib.Path) -> None:
    """Fail when Python code has Ruff lint violations."""
    (tmp_path / "lint_error.py").write_text(
        "import os\n",
        encoding="utf-8",
    )

    with (
        contextlib.chdir(tmp_path),
        pytest.raises(pytest.fail.Exception, match="Readability error"),
    ):
        test_content.test_readability()


def test_valid_types_pass(tmp_path: pathlib.Path) -> None:
    """Pass when Python code has valid type annotations."""
    (tmp_path / "typed_ok.py").write_text(
        '"""Typed module."""\n\nCOUNT: int = 1\n',
        encoding="utf-8",
    )

    with contextlib.chdir(tmp_path):
        test_content.test_type_safety()


def test_type_mismatch_fails(tmp_path: pathlib.Path) -> None:
    """Fail when Python code has a type mismatch."""
    (tmp_path / "typed_bad.py").write_text(
        '"""Mistyped module."""\n\nCOUNT: int = "not an int"\n',
        encoding="utf-8",
    )

    with (
        contextlib.chdir(tmp_path),
        pytest.raises(pytest.fail.Exception, match="Typing error"),
    ):
        test_content.test_type_safety()


def test_file_within_line_limit_passes(tmp_path: pathlib.Path) -> None:
    """Pass when Python files have at most 500 lines."""
    max_lines = 500
    (tmp_path / "within_limit.py").write_text(
        "VALUE = 1\n" * max_lines,
        encoding="utf-8",
    )

    with contextlib.chdir(tmp_path):
        test_content.test_max_file_length()


def test_file_exceeding_line_limit_fails(tmp_path: pathlib.Path) -> None:
    """Fail when a Python file exceeds 500 lines."""
    over_limit = 501
    (tmp_path / "too_long.py").write_text(
        "VALUE = 1\n" * over_limit,
        encoding="utf-8",
    )

    with (
        contextlib.chdir(tmp_path),
        pytest.raises(
            pytest.fail.Exception,
            match=r"too_long\.py: 501 lines",
        ),
    ):
        test_content.test_max_file_length()


def test_function_within_indentation_limit_passes(
    tmp_path: pathlib.Path,
) -> None:
    """Pass when functions and methods stay within three extra indents."""
    source = (
        '"""Valid indentation."""\n\n\n'
        "def shallow(flag: bool) -> int:\n"
        '    """Stay at plus three indents."""\n'
        "    if flag:\n"
        "        for idx in range(1):\n"
        "            while idx < 1:\n"
        "                return idx\n"
        "    return 0\n\n\n"
        "class Worker:\n"
        '    """Sample class."""\n\n'
        "    def run(self, flag: bool) -> int:\n"
        '        """Method at plus three indents."""\n'
        "        if flag:\n"
        "            for idx in range(1):\n"
        "                while idx < 1:\n"
        "                    return idx\n"
        "        return 0\n"
    )
    _write_module(tmp_path, "indent_ok.py", source)

    with contextlib.chdir(tmp_path):
        test_content.test_max_indentation_depth()


def test_function_exceeding_indentation_limit_fails(
    tmp_path: pathlib.Path,
) -> None:
    """Fail when a top-level function exceeds three extra indents."""
    max_func_indents = 3
    excess_indents = 4
    worst_line = 10
    source = (
        '"""Too deeply nested."""\n\n\n'
        "def deep(flag: bool) -> int:\n"
        '    """Exceed the function indent limit."""\n'
        "    if flag:\n"
        "        for idx in range(1):\n"
        "            while idx < 1:\n"
        "                if idx == 0:\n"
        "                    return idx\n"
        "    return 0\n"
    )
    _write_module(tmp_path, "indent_bad.py", source)
    expected = (
        rf"indent_bad\.py:{worst_line}: function 'deep' "
        rf"has \+{excess_indents} indents \(max {max_func_indents}\)"
    )

    with (
        contextlib.chdir(tmp_path),
        pytest.raises(pytest.fail.Exception, match=expected),
    ):
        test_content.test_max_indentation_depth()


def test_nested_function_within_indentation_limit_passes(
    tmp_path: pathlib.Path,
) -> None:
    """Pass when a nested function uses at most one extra indent."""
    source = (
        '"""Valid nested function."""\n\n\n'
        "def outer(flag: bool) -> int:\n"
        '    """Define a nested helper inside a branch."""\n'
        "    if flag:\n"
        "        if not flag:\n"
        "            def inner(value: int) -> int:\n"
        "                if value > 0:\n"
        "                    return value\n"
        "                return 0\n\n"
        "            return inner(1)\n"
        "    return 0\n"
    )
    _write_module(tmp_path, "nested_ok.py", source)

    with contextlib.chdir(tmp_path):
        test_content.test_max_indentation_depth()


def test_nested_function_exceeding_indentation_limit_fails(
    tmp_path: pathlib.Path,
) -> None:
    """Fail when a nested function exceeds one extra indent."""
    max_nested_indents = 1
    excess_indents = 2
    worst_line = 9
    source = (
        '"""Too deeply nested inner function."""\n\n\n'
        "def outer() -> int:\n"
        '    """Contain an over-indented nested function."""\n'
        "    def inner(flag: bool) -> int:\n"
        "        if flag:\n"
        "            if not flag:\n"
        "                return 1\n"
        "        return 0\n\n"
        "    return inner(True)\n"
    )
    _write_module(tmp_path, "nested_bad.py", source)
    expected = (
        rf"nested_bad\.py:{worst_line}: nested function 'inner' "
        rf"has \+{excess_indents} indents \(max {max_nested_indents}\)"
    )

    with (
        contextlib.chdir(tmp_path),
        pytest.raises(pytest.fail.Exception, match=expected),
    ):
        test_content.test_max_indentation_depth()


def test_multiline_string_indentation_is_ignored(
    tmp_path: pathlib.Path,
) -> None:
    """Pass when only multiline string continuations are deeply indented."""
    source = (
        '"""Multiline string inside function."""\n\n\n'
        "def build_message() -> str:\n"
        '    """Return a deeply indented multiline literal."""\n'
        '    return """\n'
        "                        deep line\n"
        '    """\n'
    )
    _write_module(tmp_path, "multiline_ok.py", source)

    with contextlib.chdir(tmp_path):
        test_content.test_max_indentation_depth()


def test_async_function_in_tests_dir_exceeding_limit_fails(
    tmp_path: pathlib.Path,
) -> None:
    """Fail when an async function under tests exceeds the indent limit."""
    max_func_indents = 3
    excess_indents = 4
    worst_line = 10
    source = (
        '"""Async test module."""\n\n\n'
        "async def run_check(flag: bool) -> int:\n"
        '    """Exceed the indent limit in an async function."""\n'
        "    if flag:\n"
        "        for idx in range(1):\n"
        "            while idx < 1:\n"
        "                if idx == 0:\n"
        "                    return idx\n"
        "    return 0\n"
    )
    _write_module(tmp_path, "tests/async_bad.py", source)
    expected = (
        rf"tests/async_bad\.py:{worst_line}: function 'run_check' "
        rf"has \+{excess_indents} indents \(max {max_func_indents}\)"
    )

    with (
        contextlib.chdir(tmp_path),
        pytest.raises(pytest.fail.Exception, match=expected),
    ):
        test_content.test_max_indentation_depth()


def test_syntax_error_file_is_skipped_by_indentation_check(
    tmp_path: pathlib.Path,
) -> None:
    """Skip unparseable Python files without failing the indentation check."""
    _write_module(tmp_path, "broken.py", "def broken(:\n")

    with contextlib.chdir(tmp_path):
        test_content.test_max_indentation_depth()


def _write_module(
    root: pathlib.Path,
    relative_path: str,
    source: str,
) -> pathlib.Path:
    """Write a Python module under root, creating parent directories."""
    target = root / relative_path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(source, encoding="utf-8")
    return target
