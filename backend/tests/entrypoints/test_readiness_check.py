"""The Lambda Web Adapter readiness check the zip API function polls on every cold start."""

import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.common.composition.wiring import build_domain_app
from app.domains.public import router

REPO = Path(__file__).resolve().parents[3]
LAMBDA_API_TF = REPO / "terraform" / "lambda_api.tf"

READINESS_PATH = re.compile(r'^\s*web_adapter_readiness_check_path\s*=\s*"(?P<path>[^"]+)"', re.MULTILINE)


def readiness_check_path() -> str:
    """The readiness path `lambda_api.tf` passes to the lambda-api module.

    Returns:
        The path the Web Adapter polls before the function takes its first request.
    """
    match = READINESS_PATH.search(LAMBDA_API_TF.read_text(encoding="utf-8"))
    assert match is not None, "lambda_api.tf must set web_adapter_readiness_check_path"
    return match.group("path")


@pytest.mark.unit
def test_the_readiness_check_is_not_the_database_health_check():
    """`/health` reads DynamoDB, which would put a table read on every cold start."""
    assert readiness_check_path() != "/health"


@pytest.mark.unit
def test_the_readiness_check_answers_without_dynamodb(monkeypatch: pytest.MonkeyPatch):
    """The readiness path answers 200 even when every DynamoDB read would fail."""

    def unreachable_database() -> str:
        """Fail the test if the readiness path reaches the database."""
        message = "the readiness check read DynamoDB"
        raise AssertionError(message)

    monkeypatch.setattr(router, "database_status", unreachable_database)
    with TestClient(build_domain_app("public")) as client:
        response = client.get(readiness_check_path())
    assert response.status_code == 200
