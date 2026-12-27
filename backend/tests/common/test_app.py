"""The application-wide endpoints: root, health, CORS and trailing slashes."""

from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

DEPLOYED_SHA = "0123456789abcdef0123456789abcdef01234567"
STAMPED_SHA = "fedcba9876543210fedcba9876543210fedcba98"


@pytest.fixture
def no_deployed_commit(monkeypatch: pytest.MonkeyPatch) -> None:
    """Clear both commit sources so health reports no commit."""
    monkeypatch.delenv("DEPLOY_COMMIT_SHA", raising=False)
    monkeypatch.delenv("LAMBDA_TASK_ROOT", raising=False)


@pytest.mark.api
def test_root(client: TestClient):
    """The root endpoint names the API and its version."""
    assert client.get("/").json() == {
        "message": "Portfolio Blog API",
        "version": "1.0.0",
    }


@pytest.mark.api
@pytest.mark.usefixtures("no_deployed_commit")
def test_health(client: TestClient):
    """Health reports healthy when the database answers, with no commit when none is deployed."""
    assert client.get("/health").json() == {
        "status": "healthy",
        "database": "healthy",
        "version": "1.0.0",
        "commit": None,
    }


@pytest.mark.api
@pytest.mark.usefixtures("no_deployed_commit")
def test_health_reports_commit_from_environment(client: TestClient, monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    """A valid DEPLOY_COMMIT_SHA environment variable wins over the stamped file."""
    (tmp_path / "DEPLOY_COMMIT_SHA").write_text(f"{STAMPED_SHA}\n", encoding="utf-8")
    monkeypatch.setenv("LAMBDA_TASK_ROOT", str(tmp_path))
    monkeypatch.setenv("DEPLOY_COMMIT_SHA", DEPLOYED_SHA)
    assert client.get("/health").json()["commit"] == DEPLOYED_SHA


@pytest.mark.api
@pytest.mark.usefixtures("no_deployed_commit")
def test_health_reports_commit_stamped_in_the_zip(client: TestClient, monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    """Without the variable, the commit stamped at the Lambda task root is reported."""
    (tmp_path / "DEPLOY_COMMIT_SHA").write_text(f"{STAMPED_SHA}\n", encoding="utf-8")
    monkeypatch.setenv("LAMBDA_TASK_ROOT", str(tmp_path))
    assert client.get("/health").json()["commit"] == STAMPED_SHA


@pytest.mark.api
@pytest.mark.usefixtures("no_deployed_commit")
@pytest.mark.parametrize(
    "value",
    ["not-a-sha", DEPLOYED_SHA[:39], DEPLOYED_SHA.upper(), f"{DEPLOYED_SHA}0"],
)
def test_health_rejects_an_invalid_commit(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, value: str
):
    """A commit that is not exactly 40 lowercase hex characters is reported as null."""
    (tmp_path / "DEPLOY_COMMIT_SHA").write_text(value, encoding="utf-8")
    monkeypatch.setenv("LAMBDA_TASK_ROOT", str(tmp_path))
    monkeypatch.setenv("DEPLOY_COMMIT_SHA", value)
    assert client.get("/health").json()["commit"] is None


@pytest.mark.api
@pytest.mark.usefixtures("no_deployed_commit")
def test_health_reports_unhealthy_database(client: TestClient, dynamodb_resource: Any):
    """A missing table makes health answer 503 with the database unhealthy."""
    client.get("/")
    dynamodb_resource.meta.client.delete_table(TableName="webbpulse-test-public-cache")
    response = client.get("/health")
    assert response.status_code == 503
    assert response.json() == {
        "status": "healthy",
        "database": "unhealthy",
        "version": "1.0.0",
        "commit": None,
    }


@pytest.mark.api
@pytest.mark.parametrize("path", ["/api/v1/public/figures", "/api/v1/public/figures/"])
def test_trailing_slash_variants_do_not_redirect(client: TestClient, path, monkeypatch):
    """Both slash forms of a route are served directly rather than redirected."""
    monkeypatch.setattr("app.domains.public.router.current_figures", list)
    response = client.get(path, follow_redirects=False)
    assert response.status_code == 200, path


@pytest.mark.api
def test_cors_headers(client: TestClient):
    """A preflight from the dev origin is allowed and permits credentials."""
    response = client.options(
        "/api/v1/public/figures",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"
    assert response.headers["access-control-allow-credentials"] == "true"


@pytest.mark.api
@pytest.mark.parametrize(
    "path",
    [
        "/api/v1/posts",
        "/api/v1/projects",
        "/api/v1/site-content",
        "/api/v1/admin/users",
        "/api/auth/login",
        "/sitemap.xml",
        "/robots.txt",
    ],
)
def test_retired_routes_are_gone(client: TestClient, path):
    """The content, resume, identity and SEO routes are no longer served."""
    assert client.get(path).status_code == 404
