"""Page-load measurements for Portfolio's public pages, recorded for the shared page-budget gate.

Each case opens one page through the `page_budget` harness from `webbpulse.e2e.page_budget`,
which throttles the browser to the `slow4g` profile, waits for the page's own
`data-testid` marker, and appends one JSON line per load to `PERF_RESULTS_PATH` with its
ready time, LCP, request count and waterfall depth.

The shared e2e workflow holds the medians to `page-budget.json`: only `max_ready_ms` and
`max_lcp_ms` gate, request count and depth are reported only. Every run opens the page in a
new browser context, so the HTTP cache is empty and each of the `runs` loads is cold, as a
first visit is. The site has no sign-in and every case only reads, so nothing is seeded and
the cases run on read-only environments too.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Final
from urllib.parse import urlsplit

import pytest

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator

    from webbpulse.e2e.gate import GateCookies
    from webbpulse.e2e.page_budget import PageBudgetHarness

pytestmark = [pytest.mark.xdist_group("page_budget")]

VIEWPORT: Final = {"width": 1440, "height": 900}
"""The desktop viewport every measured load uses."""

POST_LINK: Final = "[data-testid=page-blog-list] a[href^='/blog/']"
"""A link from the blog index to one published post."""


@dataclass(frozen=True)
class PageCase:
    """One public page to measure.

    Attributes:
        name: The page's name in the report and its key in `page-budget.json`.
        path: The route to open.
        marker: The `data-testid` of the element whose appearance means the page is usable.
    """

    name: str
    path: str
    marker: str


PAGES: Final = (
    PageCase("home", "/", "page-home"),
    PageCase("blog", "/blog", "page-blog-list"),
    PageCase("case_study", "/work/standupless", "page-case-study"),
)
"""The fixed public pages; a blog post is found from the index at run time."""


def wait_for_marker(marker: str) -> Callable[[Any], None]:
    """A readiness callable that returns once the page's marker element is visible.

    Args:
        marker: The `data-testid` of the page's root element.

    Returns:
        The callable the harness runs against each measured page.
    """

    def ready(page: Any) -> None:
        """Wait until the page's marker element is visible.

        Args:
            page: The Playwright page being measured.
        """
        page.locator(f"[data-testid={marker}]").wait_for(state="visible")

    return ready


@pytest.fixture
def fresh_context(browser: Any, e2e_env: Any, gate_cookies: GateCookies | None) -> Iterator[Any]:
    """A factory of empty browser contexts on the web origin, closed when the case ends.

    The plugin's `context` fixture records a trace, which would load the timings, and is
    one context per case, which would warm the HTTP cache after the first run.

    Args:
        browser: The run's browser.
        e2e_env: The run's environment.
        gate_cookies: The staging web gate cookies, or None where there is no gate.

    Yields:
        A callable returning a new context with the gate cookies attached.
    """
    opened: list[Any] = []

    def new_context() -> Any:
        """Open a new context and remember it for closing.

        Returns:
            The context.
        """
        instance = browser.new_context(base_url=e2e_env.web_base_url, viewport=VIEWPORT)
        if gate_cookies is not None:
            instance.add_cookies(gate_cookies.as_playwright_cookies())
        opened.append(instance)
        return instance

    try:
        yield new_context
    finally:
        for instance in opened:
            instance.close()


def record_cold(page_budget: PageBudgetHarness, new_context: Any, case: PageCase) -> None:
    """Measure one page `runs` times, each in a new context, and record every run.

    Args:
        page_budget: The shared page-load harness.
        new_context: The factory of empty browser contexts.
        case: The page to measure.
    """
    for run in range(1, page_budget.runs + 1):
        context = new_context()
        report = page_budget.measure(context, case.path, wait_for_marker(case.marker), name=case.name, run=run)
        page_budget.check(report)
        context.close()


@pytest.mark.parametrize("case", PAGES, ids=[case.name for case in PAGES])
def test_page_load_is_measured(case: PageCase, page_budget: PageBudgetHarness, fresh_context: Any) -> None:
    """Each public page reaches its own content cold, and every load is recorded.

    Args:
        case: The page to open.
        page_budget: The shared page-load harness.
        fresh_context: The factory of empty browser contexts.
    """
    record_cold(page_budget, fresh_context, case)


def test_blog_post_load_is_measured(page_budget: PageBudgetHarness, fresh_context: Any) -> None:
    """The first post the blog index links to reaches its content cold, and every load is recorded.

    Skips while no post is published, since the index then links to none.

    Args:
        page_budget: The shared page-load harness.
        fresh_context: The factory of empty browser contexts.
    """
    index = fresh_context().new_page()
    index.goto("/blog")
    index.locator("[data-testid=page-blog-list]").wait_for(state="visible")
    links = index.locator(POST_LINK)
    if links.count() == 0:
        pytest.skip("No blog post is published, so the index links to none.")
    href = links.first.get_attribute("href") or ""
    record_cold(page_budget, fresh_context, PageCase("blog_post", urlsplit(href).path, "page-blog-post"))
