"""Browser traces stay out of the folder the shared e2e workflow uploads publicly (SEC-88)."""

from __future__ import annotations

from pathlib import Path

from webbpulse.e2e.browser import DEFAULT_ARTIFACTS_DIR

BACKEND_DIR = Path(__file__).resolve().parent.parent
"""The `backend/` directory, whose `e2e-browser-artifacts` folder `e2e.yml@v3` uploads."""


def test_browser_artifacts_land_outside_backend(browser_artifacts_dir: Path) -> None:
    """The overridden fixture hands out an existing directory that is not under `backend/`.

    Args:
        browser_artifacts_dir: The directory traces and screenshots are written to.
    """
    resolved = browser_artifacts_dir.resolve()
    assert resolved.is_dir()
    assert not resolved.is_relative_to(BACKEND_DIR)
    assert not resolved.is_relative_to((BACKEND_DIR / DEFAULT_ARTIFACTS_DIR).resolve())
