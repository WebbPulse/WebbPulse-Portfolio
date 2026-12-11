"""The Lambda Web Adapter startup script the zip package runs."""

import os
import stat
from pathlib import Path

import pytest

RUN_SCRIPT = Path(__file__).resolve().parents[2] / "run.sh"


@pytest.mark.unit
def test_run_script_is_executable():
    """The adapter execs run.sh directly, so the zip must carry it as 0755."""
    mode = RUN_SCRIPT.stat().st_mode
    assert mode & stat.S_IXUSR
    assert mode & stat.S_IXGRP
    assert mode & stat.S_IXOTH
    assert os.access(RUN_SCRIPT, os.X_OK)


@pytest.mark.unit
def test_run_script_has_a_shebang():
    """Without an interpreter line the kernel cannot exec the script."""
    assert RUN_SCRIPT.read_text().splitlines()[0] == "#!/bin/sh"


@pytest.mark.unit
def test_run_script_execs_the_public_entrypoint():
    """The last command replaces the shell with the module the image CMD runs."""
    lines = [line.strip() for line in RUN_SCRIPT.read_text().splitlines() if line.strip()]
    assert lines[-1] == "exec python -m app.domains.public.entrypoint"
