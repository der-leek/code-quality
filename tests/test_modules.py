"""Validation tests for module structure and import checks."""

from __future__ import annotations

import contextlib
from typing import TYPE_CHECKING

import pytest

import test_modules

if TYPE_CHECKING:
    import pathlib


def test_lean_init_files_pass(tmp_path: pathlib.Path) -> None:
    """Pass when __init__.py files contain only matching docstrings."""
    pkg = tmp_path / "sample_pkg"
    subpkg = pkg / "subpkg"
    subpkg.mkdir(parents=True)
    (pkg / "alpha.py").write_text('"""Alpha module."""\n', encoding="utf-8")
    (subpkg / "__init__.py").write_text(
        '"""Subpackage."""\n',
        encoding="utf-8",
    )
    (pkg / "__init__.py").write_text(
        '"""Sample package.\n\nModules:\n    alpha: Alpha.\n'
        '    subpkg: Subpackage.\n"""\n',
        encoding="utf-8",
    )
    empty_pkg = tmp_path / "empty_pkg"
    empty_pkg.mkdir()
    (empty_pkg / "__init__.py").write_text("", encoding="utf-8")

    with contextlib.chdir(tmp_path):
        test_modules.test_lean_init_files()


def test_init_with_statements_fails(tmp_path: pathlib.Path) -> None:
    """Fail when __init__.py contains executable statements."""
    pkg = tmp_path / "stmt_pkg"
    pkg.mkdir()
    (pkg / "__init__.py").write_text(
        '"""Package."""\n\nVALUE = 1\n',
        encoding="utf-8",
    )

    with (
        contextlib.chdir(tmp_path),
        pytest.raises(
            pytest.fail.Exception,
            match="Non-docstring statements found",
        ),
    ):
        test_modules.test_lean_init_files()


def test_init_without_modules_section_fails(tmp_path: pathlib.Path) -> None:
    """Fail when a package __init__.py omits the Modules docstring section."""
    pkg = tmp_path / "no_section_pkg"
    pkg.mkdir()
    (pkg / "worker.py").write_text('"""Worker."""\n', encoding="utf-8")
    (pkg / "__init__.py").write_text('"""Package."""\n', encoding="utf-8")

    with (
        contextlib.chdir(tmp_path),
        pytest.raises(pytest.fail.Exception, match="No 'Modules:' section"),
    ):
        test_modules.test_lean_init_files()


def test_init_with_stale_and_missing_modules_fails(
    tmp_path: pathlib.Path,
) -> None:
    """Fail when __init__.py Modules section is missing or stale."""
    pkg = tmp_path / "mismatch_pkg"
    pkg.mkdir()
    (pkg / "actual.py").write_text('"""Actual."""\n', encoding="utf-8")
    (pkg / "__init__.py").write_text(
        '"""Package.\n\nModules:\n    ghost: Missing file.\n"""\n',
        encoding="utf-8",
    )

    with (
        contextlib.chdir(tmp_path),
        pytest.raises(pytest.fail.Exception, match=r"Missing.*actual") as exc,
    ):
        test_modules.test_lean_init_files()

    assert "Stale" in str(exc.value)
    assert "ghost" in str(exc.value)


def test_module_and_exempt_imports_pass(tmp_path: pathlib.Path) -> None:
    """Pass for module imports, submodule imports, and exempt imports."""
    pkg = tmp_path / "valid_import_pkg"
    subpkg = pkg / "nested"
    subpkg.mkdir(parents=True)
    (pkg / "__init__.py").write_text("", encoding="utf-8")
    (pkg / "helper.py").write_text('"""Helper."""\n', encoding="utf-8")
    (subpkg / "__init__.py").write_text("", encoding="utf-8")
    (tmp_path / "consumer_ok.py").write_text(
        "from __future__ import annotations\n\n"
        "import json\n"
        "from typing import Any\n"
        "from collections.abc import Iterator\n"
        "from valid_import_pkg import helper\n"
        "from valid_import_pkg import nested\n",
        encoding="utf-8",
    )

    with contextlib.chdir(tmp_path):
        test_modules.test_no_direct_member_imports()


def test_direct_member_imports_fail(tmp_path: pathlib.Path) -> None:
    """Fail when importing a non-module member directly."""
    pkg = tmp_path / "invalid_import_pkg"
    pkg.mkdir()
    (pkg / "__init__.py").write_text("", encoding="utf-8")
    (pkg / "items.py").write_text(
        "def build_item() -> int:\n    return 1\n",
        encoding="utf-8",
    )
    (tmp_path / "consumer_bad.py").write_text(
        "from json import loads\n"
        "from invalid_import_pkg.items import build_item\n",
        encoding="utf-8",
    )

    with (
        contextlib.chdir(tmp_path),
        pytest.raises(
            pytest.fail.Exception,
            match=r"from json import loads",
        ) as exc,
    ):
        test_modules.test_no_direct_member_imports()

    assert "from invalid_import_pkg.items import build_item" in str(exc.value)
