"""Unknown paths answer a real 404 through the edge, and every real route still answers 200.

CloudFront serves the prerendered `/404.html` with status 404 for any key the bucket does
not hold, through the `spa-frontend` `not_found_page_path` input. Each case opens the
page in a new browser context on the web origin, with the staging gate cookies where
there is a gate, so the status read is the one a crawler sees. A local run serves the
build through `vite preview`, which has no edge and answers every path with the SPA shell,
so the unknown-path cases run only against a deployed environment.

These cases stand in for the shared suite's unknown-path and catch-all route cases, which
expect 200 and count the browser's own log of the 404 document as a console error, until
the shared suite can declare a real-404 catch-all (PLAT-910).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Final
from urllib.parse import urlsplit

import pytest
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError

if TYPE_CHECKING:
    from collections.abc import Iterator

    from webbpulse.e2e.gate import GateCookies

NOT_FOUND_PATHS: Final = (
    "/no-such-page-port39",
    "/blog/no-such-post-port39",
    "/work/no-such-study-port39",
    "/admin",
    "/does-not-exist",
)
"""Paths no prerendered object stands behind: one at each depth the site routes, the
removed admin panel, and the catch-all the shared route list used to declare."""

NOT_FOUND_HEADING: Final = "Page not found"
"""The heading the not-found page paints."""

MISSING_ENTRY_HEADINGS: Final = {
    "/blog/": "Post not found",
    "/work/": "Case study not found",
}
"""The heading each slug route paints, on the client, for a slug with no entry."""

KNOWN_PATHS: Final = ("/", "/blog", "/privacy", "/work/standupless")
"""Prerendered routes the sitemap must list, so an empty sitemap cannot pass vacuously."""

NOT_FOUND_MARKER: Final = "[data-testid=page-not-found]"
"""The root element of the not-found page."""

NOT_FOUND_RESOURCE_ERROR: Final = "Failed to load resource: the server responded with a status of 404"
"""The console error a browser logs for a document that answered 404."""

QUERY_SUFFIX: Final = "?ref=e2e-port39"
"""A query string a shared or tracked link carries, which must not change the route."""

SITEMAP_LOCATION: Final = re.compile(r"<loc>([^<]+)</loc>")
"""One URL entry in `sitemap.xml`."""

PAGE_MARKERS: Final = {
    "/": "[data-testid=page-home]",
    "/blog": "[data-testid=page-blog-list]",
    "/privacy": "[data-testid=page-privacy]",
}
"""The root element of each page that has a fixed path."""

PREFIX_MARKERS: Final = {
    "/blog/": "[data-testid=page-blog-post]",
    "/work/": "[data-testid=page-case-study]",
}
"""The root element of each page served under a slug."""


@dataclass
class ConsoleLog:
    """Every console error and uncaught page error one page produced, with its URL."""

    entries: list[tuple[str, str | None]] = field(default_factory=list)

    def record(self, message: Any) -> None:
        """Keep one console message if it is an error.

        Args:
            message: The Playwright console message.
        """
        if message.type != "error":
            return
        location = message.location
        url = location.get("url") if isinstance(location, dict) else None
        self.entries.append((message.text, str(url) if url else None))

    def record_page_error(self, error: Any) -> None:
        """Keep one uncaught page error.

        Args:
            error: The Playwright page error.
        """
        self.entries.append((f"pageerror: {error}", None))


def is_not_found_document_error(entry: tuple[str, str | None], document_url: str) -> bool:
    """Whether a console entry is the browser's log of the 404 document itself.

    Args:
        entry: The console text and the URL it names.
        document_url: The URL of the document that answered 404.

    Returns:
        True only for the 404 resource error located at that document.
    """
    text, url = entry
    return text.startswith(NOT_FOUND_RESOURCE_ERROR) and url == document_url


def not_found_page_for(path: str) -> tuple[str, str]:
    """The root element and heading an unknown path settles on once the client renders.

    The edge answers every unknown path with the prerendered not-found page, but the
    blog post and case study routes match any slug on the client and replace it with
    their own missing-entry page, so an unknown slug there settles on that page instead.

    Args:
        path: The unknown path.

    Returns:
        The marker selector and the heading it paints.
    """
    for prefix, heading in MISSING_ENTRY_HEADINGS.items():
        if path.startswith(prefix):
            return PREFIX_MARKERS[prefix], heading
    return NOT_FOUND_MARKER, NOT_FOUND_HEADING


def marker_for(path: str) -> str:
    """The root element the page for a real route renders.

    Args:
        path: The route, without a trailing slash or query string.

    Returns:
        The page's marker selector.

    Raises:
        AssertionError: The sitemap lists a path no page is known to render.
    """
    if path in PAGE_MARKERS:
        return PAGE_MARKERS[path]
    for prefix, marker in PREFIX_MARKERS.items():
        if path.startswith(prefix):
            return marker
    msg = f"the sitemap lists {path}, which no page marker covers"
    raise AssertionError(msg)


def route_variants(path: str) -> tuple[str, ...]:
    """The spellings of a route a visitor can arrive on.

    Args:
        path: The route, without a trailing slash or query string.

    Returns:
        The route as is, with a trailing slash, and with a query string.
    """
    if path == "/":
        return ("/", f"/{QUERY_SUFFIX}")
    return (path, f"{path}/", f"{path}{QUERY_SUFFIX}")


@pytest.fixture
def console_log() -> ConsoleLog:
    """An empty console log for the case's page.

    Returns:
        The log.
    """
    return ConsoleLog()


@pytest.fixture
def web_page(browser: Any, e2e_env: Any, gate_cookies: GateCookies | None, console_log: ConsoleLog) -> Iterator[Any]:
    """A page in a new browser context on the web origin, closed when the case ends.

    Args:
        browser: The run's browser.
        e2e_env: The run's environment.
        gate_cookies: The staging web gate cookies, or None where there is no gate.
        console_log: The log the page's console errors are recorded in.

    Yields:
        The page.
    """
    context = browser.new_context(base_url=e2e_env.web_base_url)
    if gate_cookies is not None:
        context.add_cookies(gate_cookies.as_playwright_cookies())
    try:
        page = context.new_page()
        page.on("console", console_log.record)
        page.on("pageerror", console_log.record_page_error)
        yield page
    finally:
        context.close()


def sitemap_paths(web_page: Any) -> list[str]:
    """The path of every route the deployed `sitemap.xml` lists.

    Args:
        web_page: A page on the web origin, whose context carries any gate cookies.

    Returns:
        The paths, each without a trailing slash.
    """
    response = web_page.request.get("/sitemap.xml")
    assert response.status == 200, f"GET /sitemap.xml answered {response.status}"
    paths = [urlsplit(url.strip()).path or "/" for url in SITEMAP_LOCATION.findall(response.text())]
    return [path if path == "/" else path.rstrip("/") for path in paths]


@pytest.mark.parametrize("path", NOT_FOUND_PATHS)
def test_unknown_path_answers_404_with_the_not_found_page(
    path: str, web_page: Any, e2e_env: Any, console_log: ConsoleLog
) -> None:
    """An unknown path answers 404, paints its not-found page and logs nothing else.

    The browser logs one resource-load error for the 404 document itself, which is the
    only console error allowed; any other, or a second one, fails the case.

    Args:
        path: The unknown path to open.
        web_page: A page on the web origin.
        e2e_env: The run's environment.
        console_log: The page's console errors.
    """
    if e2e_env.is_local:
        pytest.skip("The local stack has no CloudFront edge to answer a missing key with 404.")
    response = web_page.goto(path, wait_until="domcontentloaded")
    assert response is not None
    assert response.status == 404, f"GET {path} answered {response.status}"
    marker_selector, heading = not_found_page_for(path)
    web_page.locator(marker_selector).get_by_role("heading", name=heading).wait_for(state="visible")
    web_page.wait_for_timeout(500)
    unexpected = [entry for entry in console_log.entries if not is_not_found_document_error(entry, response.url)]
    allowed = len(console_log.entries) - len(unexpected)
    assert not unexpected, f"{path} logged console errors: {unexpected}"
    assert allowed <= 1, f"{path} logged the 404 document error {allowed} times: {console_log.entries}"


def test_every_real_route_answers_200_with_its_page(web_page: Any) -> None:
    """Every sitemap route answers 200 and paints its own page, slashed or with a query.

    The edge maps an extensionless path and a slashed one to the route's prerendered
    `index.html`, and a route the prerender missed now answers 404 rather than the shell,
    so each spelling a deep link can arrive on is opened.

    Args:
        web_page: A page on the web origin.
    """
    paths = sitemap_paths(web_page)
    missing = sorted(set(KNOWN_PATHS) - set(paths))
    assert not missing, f"the sitemap does not list {missing}"
    failures: list[str] = []
    for path in paths:
        marker = marker_for(path)
        for variant in route_variants(path):
            response = web_page.goto(variant, wait_until="domcontentloaded")
            if response is None or response.status != 200:
                failures.append(f"GET {variant} answered {response.status if response else 'nothing'}")
                continue
            try:
                web_page.locator(marker).wait_for(state="visible", timeout=10_000)
            except PlaywrightTimeoutError:
                failures.append(f"GET {variant} did not paint {marker}")
    assert not failures, "real routes failed: " + "; ".join(failures)
