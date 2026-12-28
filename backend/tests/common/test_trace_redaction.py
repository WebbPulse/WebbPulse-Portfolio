"""A browser trace scrubbed by `webbpulse.e2e` keeps no staging gate cookie value or session credential (SEC-88).

The shared e2e workflow uploads failed cases' traces as a public artifact, and Playwright
records the gate cookies with every request. The shared `context` fixture scrubs the
gate's policy, signature and key pair id through `redact_zip`, so this proves that a
trace shaped like Playwright's keeps each cookie's name and none of its value. Every
value here is made up.

webbpulse 0.246.0 also runs every failed case's trace through `scrub_trace`, which finds
a signed-in session's access token and refresh cookie by where they sit in the trace,
without being told their values, and refuses a trace it cannot read. The session cases
prove that on a sign-in-shaped trace.

These check the public scrubbers on traces shaped like Playwright's, not the wiring that
hands a failed case's trace to them. That wiring is private to webbpulse and covered by
its own unit tests.
"""

import json
import zipfile
from pathlib import Path

import pytest
from webbpulse.e2e.browser import TRACE_REDACTION_MARKER, redact_zip
from webbpulse.e2e.gate import COOKIE_NAMES, GateCookies
from webbpulse.e2e.trace_scrub import TraceScrubError, scrub_trace

FAKE_GATE = GateCookies(
    policy="ZmFrZS1wb2xpY3ktbm90LXJlYWw~",
    signature="ZmFrZS1zaWduYXR1cmUtbm90LXJlYWw_",
    key_pair_id="KFAKEKEYPAIRID000",
    domain="staging.example.invalid",
    expires=4102444800,
)
"""A gate session whose every value is invented for this test."""

FAKE_SESSION_ACCESS = "fake-access-token-not-a-real-jwt-0000"
"""An invented access token, as a login response body would carry it."""

FAKE_SESSION_REFRESH = "fake-refresh-token-not-real-1111"
"""An invented refresh token, as a login response's refresh cookie would carry it."""

REFRESH_COOKIE_NAME = "refresh_token"
"""The name the fake login response gives its refresh cookie."""


def _write_fake_trace(path: Path, gate: GateCookies) -> None:
    """Write a zip shaped like a Playwright trace whose requests carry the gate cookies.

    Args:
        path: Where the trace zip is written.
        gate: The gate session whose cookies the requests send.
    """
    cookie_header = "; ".join(f"{name}={value}" for name, value in gate.values.items())
    request = {
        "type": "resource-snapshot",
        "snapshot": {
            "request": {
                "url": f"https://{gate.domain}/blog",
                "headers": [{"name": "Cookie", "value": cookie_header}],
                "cookies": [{"name": name, "value": value} for name, value in gate.values.items()],
            }
        },
    }
    with zipfile.ZipFile(path, "w") as writer:
        writer.writestr("trace.network", json.dumps(request) + "\n")
        writer.writestr("trace.trace", json.dumps({"type": "context-options", "cookies": cookie_header}) + "\n")


def test_scrubbed_trace_keeps_gate_cookie_names_and_no_values(tmp_path: Path) -> None:
    """Scrubbing the gate's three secrets leaves their names and replaces every value.

    Args:
        tmp_path: pytest's per-test temporary directory.
    """
    raw = tmp_path / "raw-trace.zip"
    scrubbed = tmp_path / "scrubbed-trace.zip"
    _write_fake_trace(raw, FAKE_GATE)

    changed = redact_zip(raw, scrubbed, (FAKE_GATE.policy, FAKE_GATE.signature, FAKE_GATE.key_pair_id))

    assert changed == 2
    with zipfile.ZipFile(scrubbed) as reader:
        entries = {name: reader.read(name) for name in reader.namelist()}
    for data in entries.values():
        for secret in (FAKE_GATE.policy, FAKE_GATE.signature, FAKE_GATE.key_pair_id):
            assert secret.encode() not in data
        for name in COOKIE_NAMES:
            assert f"{name}={TRACE_REDACTION_MARKER.decode()}".encode() in data


def _write_fake_sign_in_trace(path: Path) -> None:
    """Write a zip shaped like a Playwright trace of a sign-in and one signed-in request.

    The login response carries the access token in its JSON body and the refresh token in
    `Set-Cookie`, and the next request sends both back, as a signed-in case's trace would.

    Args:
        path: Where the trace zip is written.
    """
    login = {
        "type": "resource-snapshot",
        "snapshot": {
            "request": {"url": "https://api.example.invalid/api/auth/login", "method": "POST", "headers": []},
            "response": {
                "status": 200,
                "headers": [
                    {
                        "name": "Set-Cookie",
                        "value": f"{REFRESH_COOKIE_NAME}={FAKE_SESSION_REFRESH}; Path=/; HttpOnly; Secure",
                    }
                ],
                "cookies": [{"name": REFRESH_COOKIE_NAME, "value": FAKE_SESSION_REFRESH, "path": "/"}],
                "content": {
                    "mimeType": "application/json",
                    "text": json.dumps({"access_token": FAKE_SESSION_ACCESS, "token_type": "bearer"}),
                },
            },
        },
    }
    follow_up = {
        "type": "resource-snapshot",
        "snapshot": {
            "request": {
                "url": "https://api.example.invalid/api/me",
                "method": "GET",
                "headers": [
                    {"name": "Authorization", "value": f"Bearer {FAKE_SESSION_ACCESS}"},
                    {"name": "Cookie", "value": f"{REFRESH_COOKIE_NAME}={FAKE_SESSION_REFRESH}"},
                ],
            },
            "response": {"status": 200, "headers": []},
        },
    }
    with zipfile.ZipFile(path, "w") as writer:
        writer.writestr("trace.network", json.dumps(login) + "\n" + json.dumps(follow_up) + "\n")
        writer.writestr("trace.trace", json.dumps({"type": "log", "message": f"token {FAKE_SESSION_ACCESS}"}) + "\n")


def test_scrubbed_trace_keeps_no_session_access_token_or_refresh_cookie(tmp_path: Path) -> None:
    """Scrubbing by shape removes a session's token and refresh cookie it was never told about.

    Args:
        tmp_path: pytest's per-test temporary directory.
    """
    raw = tmp_path / "raw-trace.zip"
    scrubbed = tmp_path / "scrubbed-trace.zip"
    _write_fake_sign_in_trace(raw)

    found = scrub_trace(raw, scrubbed)

    assert FAKE_SESSION_ACCESS in found
    assert FAKE_SESSION_REFRESH in found
    with zipfile.ZipFile(scrubbed) as reader:
        entries = {name: reader.read(name) for name in reader.namelist()}
    assert set(entries) == {"trace.network", "trace.trace"}
    for data in entries.values():
        assert FAKE_SESSION_ACCESS.encode() not in data
        assert FAKE_SESSION_REFRESH.encode() not in data
    assert REFRESH_COOKIE_NAME.encode() in entries["trace.network"]


def test_trace_that_cannot_be_read_is_refused_and_not_written(tmp_path: Path) -> None:
    """A trace entry that does not parse as its name promises fails the scrub and writes nothing.

    Args:
        tmp_path: pytest's per-test temporary directory.
    """
    raw = tmp_path / "raw-trace.zip"
    scrubbed = tmp_path / "scrubbed-trace.zip"
    with zipfile.ZipFile(raw, "w") as writer:
        writer.writestr("trace.network", f'{{"access_token": "{FAKE_SESSION_ACCESS}"\n')

    with pytest.raises(TraceScrubError):
        scrub_trace(raw, scrubbed)

    assert not scrubbed.exists()
