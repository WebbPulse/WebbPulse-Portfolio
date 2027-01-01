"""The production page budget gates a blog post as soon as production publishes one (PORT-127).

Production has no fixture post, so its budget leaves `blog_post` out while no real post is
published. This lives in the e2e suite because that suite also runs on content-only pull
requests, where the backend unit tests do not.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Final

REPO_DIR: Final = Path(__file__).resolve().parents[2]
"""The repository root."""

PRODUCTION_BUDGET: Final = REPO_DIR / "backend" / "page-budget.production.json"
"""The budget the e2e run holds production to."""

POSTS_DIR: Final = REPO_DIR / "frontend" / "src" / "content" / "blog"
"""The posts every build includes, unlike the staging fixtures."""


def is_published(markdown: str) -> bool:
    """Whether a post's frontmatter publishes it, as `buildPosts` in the frontend decides.

    Args:
        markdown: The post file's text.

    Returns:
        True when the frontmatter sets `published_at` and does not mark the post a draft.
    """
    parts = markdown.split("---", 2)
    frontmatter = parts[1] if len(parts) == 3 else ""
    has_date = re.search(r"^published_at:[ \t]*\S", frontmatter, re.MULTILINE) is not None
    is_draft = re.search(r"^draft:[ \t]*[\"']?true[\"']?[ \t]*$", frontmatter, re.MULTILINE) is not None
    return has_date and not is_draft


def test_production_budgets_a_blog_post_exactly_when_one_is_published() -> None:
    """`blog_post` is in the production budget if and only if production has a post to measure."""
    budget = json.loads(PRODUCTION_BUDGET.read_text(encoding="utf-8"))
    published = [post.name for post in POSTS_DIR.glob("*.md") if is_published(post.read_text(encoding="utf-8"))]

    assert ("blog_post" in budget["pages"]) == bool(published), (
        f"Published posts: {published}. Copy blog_post from page-budget.json into "
        "page-budget.production.json when a post is published, and remove it when none is."
    )
