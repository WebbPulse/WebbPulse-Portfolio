"""Settings resolution: environment overrides and aliases."""

import pytest

from app.common.config import LOCALHOST_ORIGINS, Settings

PRODUCTION_ORIGIN = "https://portfolio.webbpulse.com"
STAGING_ORIGIN = "https://staging.portfolio.webbpulse.com"


@pytest.mark.unit
@pytest.mark.parametrize("raw", ["development", "dev", "local"])
def test_explicitly_local_environment_adds_the_localhost_origins(monkeypatch: pytest.MonkeyPatch, raw: str) -> None:
    """An explicit local spelling keeps the configured origins and adds every localhost one.

    Args:
        monkeypatch: Sets the environment variables.
        raw: The local spelling under test.
    """
    monkeypatch.setenv("ENVIRONMENT", raw)
    monkeypatch.setenv("CORS_ORIGINS", f"{PRODUCTION_ORIGIN}, {STAGING_ORIGIN}")
    origins = Settings(_env_file=None).cors_allow_origins
    assert PRODUCTION_ORIGIN in origins
    assert STAGING_ORIGIN in origins
    assert set(LOCALHOST_ORIGINS) <= set(origins)


@pytest.mark.unit
@pytest.mark.parametrize("raw", ["staging", "production", "prod", "test", "whatever"])
def test_other_environments_keep_only_the_configured_origins(monkeypatch: pytest.MonkeyPatch, raw: str) -> None:
    """Deployed, test and unrecognised environments allow exactly the configured origins.

    Args:
        monkeypatch: Sets the environment variables.
        raw: The environment spelling under test.
    """
    monkeypatch.setenv("ENVIRONMENT", raw)
    monkeypatch.setenv("CORS_ORIGINS", PRODUCTION_ORIGIN)
    assert Settings(_env_file=None).cors_allow_origins == [PRODUCTION_ORIGIN]


@pytest.mark.unit
def test_cors_origins_accept_a_json_list(monkeypatch: pytest.MonkeyPatch) -> None:
    """A JSON list of origins parses the same as the comma separated form.

    Args:
        monkeypatch: Sets the environment variables.
    """
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.setenv("CORS_ORIGINS", f'["{PRODUCTION_ORIGIN}", "{STAGING_ORIGIN}"]')
    assert Settings(_env_file=None).cors_allow_origins == [PRODUCTION_ORIGIN, STAGING_ORIGIN]


@pytest.mark.unit
def test_log_level_mirrors_onto_the_base_field(monkeypatch: pytest.MonkeyPatch) -> None:
    """`LOG_LEVEL` feeds the base class's `log_level`, upper cased.

    Args:
        monkeypatch: Sets the environment variables.
    """
    monkeypatch.setenv("LOG_LEVEL", "debug")
    assert Settings(_env_file=None).log_level == "DEBUG"


@pytest.mark.unit
@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("development", "local"),
        ("dev", "local"),
        ("local", "local"),
        ("test", "test"),
        ("testing", "test"),
        ("stage", "staging"),
        ("staging", "staging"),
        ("production", "production"),
        ("prod", "production"),
    ],
)
def test_environment_aliases_map_to_the_base_literal(monkeypatch, raw, expected):
    """Each environment alias maps to its base literal, leaving the raw value intact."""
    monkeypatch.setenv("ENVIRONMENT", raw)
    settings = Settings(_env_file=None)
    assert raw == settings.ENVIRONMENT
    assert settings.environment == expected


@pytest.mark.unit
@pytest.mark.parametrize("raw", ["DEVELOPMENT", "Dev", "  development  "])
def test_environment_aliases_ignore_case_and_surrounding_space(monkeypatch, raw):
    """Alias matching ignores case and surrounding whitespace."""
    monkeypatch.setenv("ENVIRONMENT", raw)
    assert Settings(_env_file=None).environment == "local"


@pytest.mark.unit
def test_unrecognised_environment_falls_back_to_local(monkeypatch):
    """An unknown value lands on "local" rather than failing validation."""
    monkeypatch.setenv("ENVIRONMENT", "whatever")
    settings = Settings(_env_file=None)
    assert settings.ENVIRONMENT == "whatever"
    assert settings.environment == "local"
    assert settings.is_production is False


@pytest.mark.unit
def test_environment_defaults_to_development_when_unset(monkeypatch):
    """With no environment set the default is development, which maps to local."""
    monkeypatch.delenv("ENVIRONMENT", raising=False)
    settings = Settings(_env_file=None)
    assert settings.ENVIRONMENT == "development"
    assert settings.environment == "local"


@pytest.mark.unit
@pytest.mark.parametrize(
    ("raw", "is_production", "is_deployed"),
    [
        ("production", True, True),
        ("prod", True, True),
        ("staging", False, True),
        ("stage", False, True),
        ("development", False, False),
        ("test", False, False),
        ("whatever", False, False),
    ],
)
def test_production_and_deployed_follow_the_mapped_environment(
    monkeypatch: pytest.MonkeyPatch, *, raw: str, is_production: bool, is_deployed: bool
) -> None:
    """`is_production` is production only; `is_deployed` is staging and production alike.

    Args:
        monkeypatch: Sets the environment variables.
        raw: The environment spelling under test.
        is_production: The expected `is_production`.
        is_deployed: The expected `is_deployed`.
    """
    monkeypatch.setenv("ENVIRONMENT", raw)
    settings = Settings(_env_file=None)
    assert settings.is_production is is_production
    assert settings.is_deployed is is_deployed


@pytest.mark.unit
def test_settings_carry_no_secret_fields():
    """The public domain reads no secret, so the settings declare none."""
    fields = set(Settings.model_fields)
    assert not fields & {"SECRET_KEY", "ADMIN_USERNAME", "ADMIN_PASSWORD", "ADMIN_EMAIL", "IDENTITY_ISSUER"}
