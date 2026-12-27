"""A browser trace scrubbed by `webbpulse.e2e` keeps no staging gate cookie value (SEC-88).

The shared e2e workflow uploads failed cases' traces as a public artifact, and Playwright
records the gate cookies with every request. The shared `context` fixture scrubs the
gate's policy, signature and key pair id through `redact_zip`, so this proves that a
trace shaped like Playwright's keeps each cookie's name and none of its value. Every
value here is made up.

This checks `redact_zip` on a gate-shaped trace, not the wiring. It also passes on
webbpulse 0.242.0, because `redact_zip` did not change in #438, and it does not guard
that `context` hands the gate values to `redact_zip`. That wiring is private to
webbpulse and covered by #438's own unit test.
"""

import json
import zipfile
from pathlib import Path

from webbpulse.e2e.browser import TRACE_REDACTION_MARKER, redact_zip
from webbpulse.e2e.gate import COOKIE_NAMES, GateCookies

FAKE_GATE = GateCookies(
    policy="ZmFrZS1wb2xpY3ktbm90LXJlYWw~",
    signature="ZmFrZS1zaWduYXR1cmUtbm90LXJlYWw_",
    key_pair_id="KFAKEKEYPAIRID000",
    domain="staging.example.invalid",
    expires=4102444800,
)
"""A gate session whose every value is invented for this test."""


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
