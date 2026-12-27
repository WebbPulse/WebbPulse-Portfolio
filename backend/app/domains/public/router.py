"""The public domain's router: the unauthenticated, unprefixed surface.

Mounts the service root and the health check with no prefix and no tags, and the
live system figures under `/api/v1/public`.
"""

from typing import TypedDict

from fastapi import APIRouter, Response
from webbpulse.http import deployed_commit

from app.common.version import VERSION

from .figures import FiguresResponse, current_figures
from .service import database_status

router = APIRouter()


class RootResponse(TypedDict):
    """The service root's body.

    Attributes:
        message: The service name.
        version: The deployed version.
    """

    message: str
    version: str


class HealthResponse(TypedDict):
    """The health check's body.

    Attributes:
        status: Always "healthy" once the process answers.
        database: "healthy" or "unhealthy", from the DynamoDB read.
        version: The deployed version.
        commit: The deployed git commit's 40 character sha, or `None` when the
            deployment carries none.
    """

    status: str
    database: str
    version: str
    commit: str | None


@router.get("/")
async def root() -> RootResponse:
    """The service name and version, for a quick reachability check.

    Returns:
        The service name and version.
    """
    return {"message": "Portfolio Blog API", "version": VERSION}


@router.get("/health")
async def health_check(response: Response) -> HealthResponse:
    """Liveness plus a DynamoDB read, answering 503 when the read fails.

    Args:
        response: The outgoing response, whose status turns 503 on a failed read.

    Returns:
        The process and database status, the deployed version and the deployed commit.
    """
    database = database_status()
    if database != "healthy":
        response.status_code = 503
    return {
        "status": "healthy",
        "database": database,
        "version": VERSION,
        "commit": deployed_commit(),
    }


FIGURES_MAX_AGE = 300
"""Seconds browsers and caches may reuse a figures response with figures in it."""

EMPTY_FIGURES_MAX_AGE = 60
"""Seconds an empty figures response may be reused, so a cold or failing cache retries soon."""


@router.get(
    "/api/v1/public/figures",
    tags=["public"],
    response_model_exclude_none=True,
)
def get_figures(response: Response) -> FiguresResponse:
    """Live public system figures, served from a cache refreshed about every 15 minutes."""
    figures = current_figures()
    max_age = FIGURES_MAX_AGE if figures else EMPTY_FIGURES_MAX_AGE
    response.headers["Cache-Control"] = f"public, max-age={max_age}"
    return FiguresResponse(figures=figures)
