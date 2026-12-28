"""`page-budget.json` gates every page the page-load e2e suite measures on ready and LCP time.

The shared e2e workflow reads the file and fails the deployed run when a page's median
ready or LCP time is over its limit. A page with an empty budget is measured but never
fails, so these tests keep every page on a timing limit.
"""

import json
from pathlib import Path
from typing import Final, TypedDict

BUDGET_PATH: Final = Path(__file__).resolve().parents[2] / "page-budget.json"
TIMING_LIMITS: Final = ("max_ready_ms", "max_lcp_ms")
MEASURED_PAGES: Final = frozenset({"home", "blog", "case_study", "blog_post"})


class PageBudget(TypedDict, total=False):
    """One page's limits in `page-budget.json`."""

    max_ready_ms: int
    max_lcp_ms: int


def load_pages() -> dict[str, PageBudget]:
    """Read the per-page limits from `page-budget.json`.

    Returns:
        The `pages` member, keyed by page name.
    """
    document = json.loads(BUDGET_PATH.read_text(encoding="utf-8"))
    pages: dict[str, PageBudget] = document["pages"]
    return pages


def test_every_measured_page_has_a_budget() -> None:
    """Each page the page-load suite records appears in the budget file."""
    assert set(load_pages()) == MEASURED_PAGES


def test_every_page_gates_on_ready_and_lcp_time() -> None:
    """Every page sets a positive ready and LCP limit, with LCP no tighter than ready."""
    for page, limits in load_pages().items():
        for name in TIMING_LIMITS:
            value = limits.get(name)
            assert isinstance(value, int), f"{page} has no {name}"
            assert value > 0, f"{page} {name} must be positive"
        assert limits["max_lcp_ms"] >= limits["max_ready_ms"], f"{page} LCP limit is under its ready limit"


def test_blog_post_shares_the_content_page_limits() -> None:
    """The blog post page is held to the same limits as the blog index and case study."""
    pages = load_pages()

    assert pages["blog_post"] == pages["blog"] == pages["case_study"]
