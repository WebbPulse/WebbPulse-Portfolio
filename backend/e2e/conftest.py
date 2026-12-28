"""Fixtures the `webbpulse.e2e` plugin cannot know: this product's OpenAPI document,
the headers its web client sends, and which of the plugin's cases it has nothing for.

The document is built from the same app factory the deployed function uses, so it
describes exactly the commit under test rather than a checked-in snapshot.

Portfolio has no sign-in, so every case that signs in, mints a token or writes is
skipped here, whatever the environment, rather than left to fail against routes that
no longer exist.
"""

from __future__ import annotations

import os
from typing import TYPE_CHECKING, Any, Final

import pytest
from webbpulse.e2e import ExpectVisible, Goto, Journey, RouteSpec

if TYPE_CHECKING:
    from collections.abc import Mapping
    from pathlib import Path

    from webbpulse.e2e import E2EEnvironment
    from webbpulse.e2e.page_budget import RequestFilter

DOCUMENT_ENVIRONMENT = {
    "TESTING": "1",
    "AWS_DEFAULT_REGION": "us-west-2",
    "DYNAMODB_TABLE_PREFIX": "webbpulse-e2e-document",
    "ENVIRONMENT": "test",
    "LOG_LEVEL": "WARNING",
}
"""Settings that let the app factory build without AWS. Building the document reads no
table, so these only have to satisfy `Settings` validation."""

NO_SIGN_IN_REASON = "Portfolio has no sign-in, so there is no user to sign in as and nothing to write."
"""Why the plugin's signed-in, minting and writing cases are skipped in every environment."""

SIGN_IN_FIXTURES = frozenset(
    {
        "api",
        "user_session",
        "stepped_up_session",
        "credentials",
        "ephemeral_user",
        "admin_mint_token",
        "minted_subject",
    }
)
"""Plugin fixtures that sign in or mint, so a case asking for one has nothing to run against."""

NO_SIGN_IN_GROUPS = frozenset({"TestIdentity"})
"""Plugin groups that exercise the identity service, which Portfolio no longer runs."""

SCHEMA_ONLY_PATHS = frozenset({"/docs", "/docs/oauth2-redirect", "/redoc", "/openapi.json"})
"""Paths FastAPI adds for its own documentation, which the gateway does not route."""


def _gateway_path(path: str) -> str:
    """The spelling API Gateway routes, which never carries a trailing slash.

    The application declares collection routes with one and tolerates either through
    `TrailingSlashMiddleware`, but that middleware runs only once a request has already
    been routed. `terraform/apigateway.tf` declares the keys unslashed, and the gateway
    neither normalises an inbound slash nor matches a key carrying one, so a slashed
    request falls through to the `{proxy+}` catch-all with no authorizer claims. The
    document has to describe the unslashed spelling or the coverage assertions would be
    made against paths the edge never sees.
    """
    return path if path == "/" else path.rstrip("/")


def _merged_document() -> dict[str, Any]:
    """Every domain's OpenAPI document merged into the one the gateway fronts.

    Each function serves its own routers behind one origin, so the deployed surface is
    the union rather than any single document. Built per domain through
    `build_domain_app`, the same factory each entrypoint calls.
    """
    for name, value in DOCUMENT_ENVIRONMENT.items():
        os.environ.setdefault(name, value)

    from app.common.composition.wiring import DOMAIN_NAMES, build_domain_app  # noqa: PLC0415

    merged: dict[str, Any] = {}
    info: dict[str, Any] = {}
    for name in DOMAIN_NAMES:
        document = build_domain_app(name).openapi()
        info = info or dict(document.get("info", {}))
        for path, item in document.get("paths", {}).items():
            if path in SCHEMA_ONLY_PATHS:
                continue
            merged.setdefault(_gateway_path(path), {}).update(item)

    return {"openapi": "3.1.0", "info": info, "paths": merged}


def e2e_openapi_document() -> dict[str, Any]:
    """The deployed commit's OpenAPI document, read at collection time.

    A module level function as well as a fixture because the plugin parametrises the
    coverage and reachability cases before any fixture has run.
    """
    return _merged_document()


@pytest.fixture(scope="session")
def openapi_document() -> Mapping[str, Any]:
    """The same document, for the fixtures that take it."""
    return e2e_openapi_document()


@pytest.fixture(scope="session")
def cors_request_headers() -> tuple[str, ...]:
    """The header names `@webbpulse/api-client` sends on a cross origin request.

    `x-retry-attempt` is in the list because the client stamps it on every retry and a
    gateway allow list that omits it rejects exactly the requests a flaky call depends
    on, which is invisible to any probe that never retries.
    """
    return ("authorization", "content-type", "x-request-id", "x-retry-attempt")


REAL_404_DESELECTED: Final = frozenset({("TestFrontend", "test_unknown_path_renders_the_shell")})
"""Shared cases that expect an unknown path to answer 200 with the shell.

Portfolio answers unknown paths with a real 404 through `not_found_page_path`, and the
shared suite has no option for that yet (PLAT-910). `test_not_found_status.py` asserts
the 404 and the not-found page in their place.
"""


def _expects_shell_on_unknown_path(item: pytest.Item) -> bool:
    """Whether a collected case is one the real 404 deselects.

    Args:
        item: The collected case.

    Returns:
        True for exactly the shared cases in `REAL_404_DESELECTED`.
    """
    return (getattr(getattr(item, "cls", None), "__name__", ""), item.name) in REAL_404_DESELECTED


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    """Deselect the shared unknown-path case and skip every case that signs in, mints or writes.

    Args:
        config: The pytest configuration.
        items: The collected cases, edited in place.
    """
    deselected = [item for item in items if _expects_shell_on_unknown_path(item)]
    if deselected:
        config.hook.pytest_deselected(items=deselected)
        items[:] = [item for item in items if not _expects_shell_on_unknown_path(item)]
    skip = pytest.mark.skip(reason=NO_SIGN_IN_REASON)
    for item in items:
        group = getattr(getattr(item, "cls", None), "__name__", "")
        fixtures = set(getattr(item, "fixturenames", ()))
        if group in NO_SIGN_IN_GROUPS or fixtures & SIGN_IN_FIXTURES or item.get_closest_marker("e2e_writes"):
            item.add_marker(skip)


def pytest_e2e_cleanup() -> None:
    """Nothing to clean up: no case writes, so a run creates nothing.

    Takes none of the hook's arguments, which pluggy allows for an implementation that
    reads none of them.
    """


def pytest_e2e_routes() -> list[RouteSpec]:
    """Every route `App.tsx` declares, all of them public.

    The site has no sign-in, so no route is protected or guest-only and the plugin's
    browser sign-in cases skip, as no `pytest_e2e_login_form` hook is implemented. The
    catch-all and the removed `/admin` panel answer a real 404 at the edge, which the
    shared clean-render case counts as a console error, so they are not declared here.
    `test_not_found_status.py` covers both against the not-found marker, so the removed
    panel still cannot quietly come back.

    Each `root_locator` names the page's own marker rather than the shared `main`, so a
    route that renders a different page than the one asked for fails here instead of
    passing on whatever the router happened to mount.
    """
    return [
        RouteSpec(path="/", access="public", root_locator="[data-testid=page-home]"),
        RouteSpec(path="/blog", access="public", root_locator="[data-testid=page-blog-list]"),
        RouteSpec(path="/privacy", access="public", root_locator="[data-testid=page-privacy]"),
        RouteSpec(
            path="/work/standupless",
            access="public",
            root_locator="[data-testid=page-case-study]",
        ),
    ]


def pytest_e2e_journeys() -> list[Journey]:
    """The one flow a reader takes through the real UI.

    The public blog index has to paint its own list rather than the shell alone, which
    is the failure a 200 hides.
    """
    return [
        Journey(
            name="a visitor reads the blog index",
            signed_in=False,
            steps=[
                Goto("/blog"),
                ExpectVisible("[data-testid=page-blog-list]"),
            ],
        ),
    ]


@pytest.fixture(scope="session")
def page_budget_request_filter() -> RequestFilter:
    """Count every request a measured page makes, preflights aside, not only API calls.

    The shared filter keeps the API host's calls and fails a page that made none, and the
    blog and case study pages are prerendered and call no API, so the document, chunks,
    styles, fonts and images are the requests worth counting here.

    Returns:
        The request filter.
    """

    def is_counted(method: str, url: str) -> bool:
        """Whether a request is counted: every one but a CORS preflight.

        Args:
            method: The HTTP method.
            url: The request URL.

        Returns:
            True unless the request is a preflight.
        """
        del url
        return method != "OPTIONS"

    return is_counted


@pytest.fixture(scope="session")
def browser_artifacts_dir(e2e_env: E2EEnvironment, tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Where browser traces and screenshots go: a pytest temporary directory outside `backend/`.

    Overrides the `webbpulse.e2e.browser` fixture of the same name and scope for SEC-88.
    Playwright traces carry the signed staging gate cookies and, for a signed-in case, the
    access token in the login response body and the refresh cookie in `Set-Cookie`. The
    shared `e2e.yml@v3` uploads `backend/e2e-browser-artifacts` as a public artifact with
    no way to turn that off, so nothing may be written there. `E2E_BROWSER_ARTIFACTS_DIR`
    is ignored for the same reason. webbpulse 0.246.0 scrubs the gate cookies, the e2e
    users' passwords and a signed-in session's token and refresh cookie from every failed
    case's trace, but still misses a bare token in a URL fragment, and the upload itself is
    still unscanned and public. This override stays until Portfolio is on the `webbpulse`
    release with the PLAT-1030 fix (0.248.0) and calls the shared scanned-upload step from
    PLAT-1014, and is then removed in a PR that goes to SEC for review.

    Args:
        e2e_env: The environment under test, taken so the signature matches the plugin's.
        tmp_path_factory: pytest's session temporary directory factory.

    Returns:
        A fresh directory under pytest's base temporary directory.
    """
    del e2e_env
    return tmp_path_factory.mktemp("e2e-browser-artifacts")


pytest_plugins = ["webbpulse.e2e", "webbpulse.e2e.page_budget"]
