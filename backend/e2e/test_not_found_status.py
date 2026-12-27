"""Unknown paths answer a real 404 through the edge, and known routes still answer 200.

CloudFront serves the prerendered `/404.html` with status 404 for any key the bucket does
not hold, through the `spa-frontend` `not_found_page_path` input. Each case opens the
page in a new browser context on the web origin, with the staging gate cookies where
there is a gate, so the status read is the one a crawler sees. A local run serves the
build through `vite preview`, which has no edge and answers every path with the SPA shell,
so the unknown-path cases run only against a deployed environment.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Final

import pytest

if TYPE_CHECKING:
    from collections.abc import Iterator

    from webbpulse.e2e.gate import GateCookies

UNKNOWN_PATHS: Final = ("/no-such-page-port39", "/blog/no-such-post-port39", "/work/no-such-study-port39")
"""Paths no prerendered object stands behind, at each depth the site routes."""

KNOWN_PATHS: Final = ("/", "/blog", "/privacy", "/work/standupless")
"""Prerendered routes that must keep answering 200."""

NOT_FOUND_MARKER: Final = "[data-testid=page-not-found]"
"""The root element of the not-found page."""


@pytest.fixture
def web_page(browser: Any, e2e_env: Any, gate_cookies: GateCookies | None) -> Iterator[Any]:
    """A page in a new browser context on the web origin, closed when the case ends.

    Args:
        browser: The run's browser.
        e2e_env: The run's environment.
        gate_cookies: The staging web gate cookies, or None where there is no gate.

    Yields:
        The page.
    """
    context = browser.new_context(base_url=e2e_env.web_base_url)
    if gate_cookies is not None:
        context.add_cookies(gate_cookies.as_playwright_cookies())
    try:
        yield context.new_page()
    finally:
        context.close()


@pytest.mark.parametrize("path", UNKNOWN_PATHS)
def test_unknown_path_answers_404_with_the_not_found_page(path: str, web_page: Any, e2e_env: Any) -> None:
    """An unknown path answers status 404 and renders the not-found page.

    Args:
        path: The unknown path to open.
        web_page: A page on the web origin.
        e2e_env: The run's environment.
    """
    if e2e_env.is_local:
        pytest.skip("The local stack has no CloudFront edge to answer a missing key with 404.")
    response = web_page.goto(path)
    assert response is not None
    assert response.status == 404, f"GET {path} answered {response.status}"
    web_page.locator(NOT_FOUND_MARKER).wait_for(state="visible")


@pytest.mark.parametrize("path", KNOWN_PATHS)
def test_known_route_answers_200(path: str, web_page: Any) -> None:
    """A prerendered route answers status 200.

    Args:
        path: The known route to open.
        web_page: A page on the web origin.
    """
    response = web_page.goto(path)
    assert response is not None
    assert response.status == 200, f"GET {path} answered {response.status}"
