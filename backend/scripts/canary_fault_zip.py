"""Rewrite a built Lambda zip so every version published from it fails at startup.

deploy-backend.yml runs this between the zip build and the deploy, on staging only and
only when a manual dispatch sets canary_fault_injection, to prove that a CodeDeploy
canary rolls the live alias back. The fault lives in the rewritten copy of the zip, never
in the source tree.
"""

import argparse
import base64
import hashlib
import sys
import zipfile
from pathlib import Path

FAULT_MESSAGE = "canary fault injection: this version fails at startup on purpose"
FAILING_HANDLER = f'#!/bin/sh\necho "{FAULT_MESSAGE}" >&2\nexit 1\n'.encode()


class HandlerNotFoundError(Exception):
    """The zip has no entry at the handler path, so there is nothing to replace."""


def inject_startup_fault(source: Path, destination: Path, handler: str) -> None:
    """Copy a zip entry by entry, replacing the handler with a script that exits 1.

    Every other entry is copied unchanged, with its permissions and compression, so the
    only difference between the two zips is the handler.

    Args:
        source: The zip the build uploaded.
        destination: Where to write the rewritten zip. It must not be `source`.
        handler: The handler's path inside the zip, such as `run.sh`.

    Raises:
        HandlerNotFoundError: The zip has no entry named `handler`.
    """
    with zipfile.ZipFile(source) as original:
        if handler not in original.namelist():
            message = f"{source} has no {handler} entry to replace."
            raise HandlerNotFoundError(message)
        with zipfile.ZipFile(destination, "w") as rewritten:
            for info in original.infolist():
                data = FAILING_HANDLER if info.filename == handler else original.read(info)
                rewritten.writestr(info, data)


def code_sha256(path: Path) -> str:
    """Return the base64 SHA-256 of a file, the form Lambda reports as CodeSha256.

    Args:
        path: The file to hash.

    Returns:
        The base64-encoded SHA-256 digest of the file's bytes.
    """
    return base64.b64encode(hashlib.sha256(path.read_bytes()).digest()).decode()


def main(argv: list[str] | None = None) -> int:
    """Rewrite the zip and print the new zip's CodeSha256 on stdout.

    Args:
        argv: Command line arguments, or None to read `sys.argv`.

    Returns:
        0 on success, 1 when the zip has no handler entry.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--handler", default="run.sh")
    args = parser.parse_args(argv)
    try:
        inject_startup_fault(args.source, args.destination, args.handler)
    except HandlerNotFoundError as error:
        sys.stderr.write(f"{error}\n")
        return 1
    sys.stdout.write(f"{code_sha256(args.destination)}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
