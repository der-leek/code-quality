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
