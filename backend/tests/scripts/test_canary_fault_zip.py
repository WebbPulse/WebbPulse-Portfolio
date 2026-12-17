"""The canary fault zip rewrite: only the handler changes, and it exits non-zero."""

import base64
import hashlib
import importlib.util
import subprocess
import zipfile
from pathlib import Path
from types import ModuleType

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "canary_fault_zip.py"
HANDLER_MODE = 0o100755 << 16


def load_script() -> ModuleType:
    """Import the script by path, since `scripts/` is not a package.

    Returns:
        The loaded module.
    """
    spec = importlib.util.spec_from_file_location("canary_fault_zip", SCRIPT)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


canary_fault_zip = load_script()


def build_zip(path: Path) -> None:
    """Write a zip shaped like the deployed one: an executable run.sh plus app code.

    Args:
        path: Where to write the zip.
    """
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        handler = zipfile.ZipInfo("run.sh")
        handler.external_attr = HANDLER_MODE
        archive.writestr(handler, b"#!/bin/sh\nexec python -m app.domains.public.entrypoint\n")
        archive.writestr("app/domains/public/entrypoint.py", b"print('ok')\n")


@pytest.mark.unit
def test_rewrite_replaces_only_the_handler_with_a_failing_script(tmp_path: Path) -> None:
    """The handler becomes an executable script that exits 1; every other entry is unchanged.

    Args:
        tmp_path: Holds the zips and the extracted handler.
    """
    source = tmp_path / "source.zip"
    destination = tmp_path / "fault.zip"
    build_zip(source)

    canary_fault_zip.inject_startup_fault(source, destination, "run.sh")

    with zipfile.ZipFile(source) as original, zipfile.ZipFile(destination) as rewritten:
        assert rewritten.namelist() == original.namelist()
        assert rewritten.read("app/domains/public/entrypoint.py") == original.read("app/domains/public/entrypoint.py")
        assert rewritten.getinfo("run.sh").external_attr == HANDLER_MODE
        handler = tmp_path / "run.sh"
        handler.write_bytes(rewritten.read("run.sh"))
    handler.chmod(0o755)
    result = subprocess.run([str(handler)], capture_output=True, text=True, check=False)  # noqa: S603
    assert result.returncode == 1
    assert canary_fault_zip.FAULT_MESSAGE in result.stderr


@pytest.mark.unit
def test_missing_handler_fails_without_writing_a_zip(tmp_path: Path) -> None:
    """A zip without the handler is refused, so the deploy never ships an unfaulted copy.

    Args:
        tmp_path: Holds the zips.
    """
    source = tmp_path / "source.zip"
    destination = tmp_path / "fault.zip"
    build_zip(source)

    assert canary_fault_zip.main([str(source), str(destination), "--handler", "bootstrap"]) == 1
    assert not destination.exists()


@pytest.mark.unit
def test_main_prints_the_rewritten_zips_code_sha256(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """The printed hash is the base64 SHA-256 Lambda reports as CodeSha256 for the new zip.

    Args:
        tmp_path: Holds the zips.
        capsys: Captures stdout.
    """
    source = tmp_path / "source.zip"
    destination = tmp_path / "fault.zip"
    build_zip(source)

    assert canary_fault_zip.main([str(source), str(destination)]) == 0

    expected = base64.b64encode(hashlib.sha256(destination.read_bytes()).digest()).decode()
    assert capsys.readouterr().out.strip() == expected
