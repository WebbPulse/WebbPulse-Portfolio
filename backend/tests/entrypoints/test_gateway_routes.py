"""The gateway's route keys against the routes the public application actually serves."""

import re
from pathlib import Path

from app.common.composition.wiring import build_domain_app
from tests.routes import DOCUMENTATION_PATHS, served_routes

REPO = Path(__file__).resolve().parents[3]
APIGATEWAY_TF = REPO / "terraform" / "apigateway.tf"

ROUTE_ENTRY = re.compile(
    r'"(?P<key>(?:ANY|GET|POST|PUT|PATCH|DELETE|HEAD|OPTIONS) /[^"]*)"\s*='
    r'\s*\{\s*integration\s*=\s*"(?P<integration>[^"]+)"'
)

INTEGRATIONS_BLOCK = re.compile(r"^\s*integrations\s*=\s*\{(?P<body>[^}]*)\}", re.MULTILINE)


def _terraform_source() -> str:
    """The apigateway.tf file as text."""
    return APIGATEWAY_TF.read_text(encoding="utf-8")


def _strip_comments(source: str) -> str:
    """The file with `#` comment lines removed, for checks about configuration."""
    return "\n".join(line for line in source.splitlines() if not line.lstrip().startswith("#"))


def gateway_route_keys() -> dict[str, set[str]]:
    """Route keys per integration, as written in `apigateway.tf`."""
    keys: dict[str, set[str]] = {}
    for match in ROUTE_ENTRY.finditer(_terraform_source()):
        keys.setdefault(match.group("integration"), set()).add(match.group("key"))
    return keys


def public_method_paths() -> set[str]:
    """`METHOD /path` for every application route the public domain serves."""
    app = build_domain_app("public")
    return {
        f"{method} {route.path}"
        for route in served_routes(app)
        if getattr(route, "methods", None) and route.path not in DOCUMENTATION_PATHS
        for method in route.methods
        if method not in ("HEAD", "OPTIONS")
    }


def test_the_terraform_file_is_where_the_test_thinks_it_is():
    """The Terraform file this module parses is where it expects it."""
    assert APIGATEWAY_TF.is_file(), APIGATEWAY_TF


def test_api_is_the_only_routed_integration():
    """Every route key goes to the zip API function's live alias, none to the image function."""
    assert set(gateway_route_keys()) == {"api"}


def test_api_route_keys_are_the_three_literal_paths():
    """The api integration is wired to exactly the public domain's three literal paths."""
    assert gateway_route_keys()["api"] == {
        "GET /health",
        "GET /",
        "GET /api/v1/public/figures",
    }


def test_route_keys_and_served_routes_are_the_same_set():
    """No served route falls through, and no key points at a path the function would 404."""
    assert gateway_route_keys()["api"] == public_method_paths()


def test_the_gateway_declares_only_the_zip_api_integration():
    """The image function's integration is gone; the only integration is the zip API's live alias."""
    match = INTEGRATIONS_BLOCK.search(_strip_comments(_terraform_source()))
    assert match is not None
    assert re.findall(r"^\s*(\w+)\s*=", match.group("body"), re.MULTILINE) == ["api"]
    assert "module.api_lambda.http_api_integration" in match.group("body")


def test_no_route_key_ends_in_a_slash():
    """API Gateway rejects a route key whose path ends in a slash."""
    for key in gateway_route_keys()["api"]:
        key_path = key.split(" ", 1)[1]
        assert key_path == "/" or not key_path.endswith("/"), key


def test_no_default_route():
    """`default_integration` is null, so an unrouted path never reaches a function."""
    source = _terraform_source()
    assert re.search(r"^\s*default_integration\s*=\s*null\s*$", source, re.MULTILINE)
    assert not re.search(r'^\s*default_integration\s*=\s*"', source, re.MULTILINE)


def test_no_identity_jwt_authorizer():
    """Nothing on the public surface needs a caller, so the gateway carries no JWT authorizer."""
    source = _strip_comments(_terraform_source())
    assert "identity_jwt" not in source
    assert "require_identity_jwt" not in source
