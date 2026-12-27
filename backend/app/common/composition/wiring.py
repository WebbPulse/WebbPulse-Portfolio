"""Portfolio's domain registry and the builder both composition roots go through.

The descriptor, the builder, the entrypoint pair and tracing come
from `webbpulse.composition`. What stays here is Portfolio's own: the registry row for the
public domain and the trailing slash and domain header middleware. The public domain
names no secret, so the shared startup check has nothing to require.

The builder's `readiness`, `include_root`, `startup_check` and `telemetry_flush` options
stay off. `include_root` and `readiness` only take effect with the shared `/health`, which
is liveness only and would shadow the public router's `/health`, the one that reports the
cache table and answers 503 when it cannot be read. The Lambda Web Adapter polls the
public router's `/`, which touches no table (PORT-81). `domain_entrypoint`'s `main` already
runs `check_secrets` once before serving, so a lifespan check would run it twice, and the
function is instrumented, so `run_uvicorn` flushes telemetry on every invocation. The
gateway throttles requests and the app runs no rate limiter, so the shared exempt paths
have nothing to exempt.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, TypedDict, Unpack

from webbpulse import composition
from webbpulse.http import DomainHeaderMiddleware, TrailingSlashMiddleware

from app.common.composition.settings import Settings, get_settings
from app.common.version import VERSION

if TYPE_CHECKING:  # pragma: no cover - typing only
    from collections.abc import Sequence

    from fastapi import APIRouter, FastAPI

ERROR_ENVELOPE = "detailed"
"""Error envelope shape shared by both composition roots, so the same failure
renders the same body whichever root served it. The named shape implies the
`error_codes` and `validation_details` options it replaced, and drops the legacy
top-level `errors` key from a 422."""

SERVICE_NAME_TEMPLATE = "webbpulse-portfolio-{domain}"
"""Service name pattern. Terraform sets `SERVICE_NAME` to the same string, which
becomes the OpenTelemetry `service.name` and the `service` log field."""


def _public_routers() -> list[APIRouter]:
    """Import and return the public domain's routers."""
    from app.domains.public.router import router  # noqa: PLC0415

    return [router]


DOMAINS = composition.DomainRegistry(
    [
        composition.Domain(
            name="public",
            title="WebbPulse Portfolio public",
            load_routers=_public_routers,
            router_prefix="",
            service_name_template=SERVICE_NAME_TEMPLATE,
        ),
    ]
)

DOMAIN_NAMES = DOMAINS.names


class AppOptions(TypedDict, total=False):
    """The `create_app` options a composition root may pass through `build`.

    Attributes:
        title: The OpenAPI title.
        description: The OpenAPI description.
        service_name: The service name for logs and traces.
        include_health: Whether the shared `/health` route is mounted.
    """

    title: str
    description: str
    service_name: str
    include_health: bool


def add_routing_middleware(domain_header: str) -> composition.AppConfigurer:
    """A hook adding trailing slash handling and the `X-WebbPulse-Domain` header.

    Args:
        domain_header: The value the `X-WebbPulse-Domain` header carries.

    Returns:
        The hook `build_domain_app` runs once every router is in.
    """

    def hook(app: FastAPI, domains: Sequence[composition.Domain]) -> None:  # noqa: ARG001
        """Outermost middleware, added last, so every response carries the header."""
        app.add_middleware(TrailingSlashMiddleware, router=app.router)
        app.add_middleware(DomainHeaderMiddleware, domain=domain_header)

    return hook


def build(
    domains: composition.Domain | str | Sequence[composition.Domain | str],
    *,
    domain_header: str,
    settings: Settings | None = None,
    before_routing: Sequence[composition.AppConfigurer] = (),
    **create_app_kwargs: Unpack[AppOptions],
) -> FastAPI:
    """Both roots' builder: the shared `build_domain_app` with Portfolio's middleware.

    Middleware is added once every router is in: `before_routing` first, then trailing
    slash and the domain header outermost.

    Args:
        domains: The domain, domain name or several of either to mount.
        domain_header: The value the `X-WebbPulse-Domain` header carries.
        settings: The settings to build with; the process-wide ones when omitted.
        before_routing: Hooks run after the routers and before the routing middleware.
        **create_app_kwargs: The `create_app` options this root sets.

    Returns:
        The composed application.
    """
    resolved = settings if settings is not None else get_settings()
    return composition.build_domain_app(
        domains,
        registry=DOMAINS,
        settings=resolved,
        after_routers=[
            *before_routing,
            add_routing_middleware(domain_header),
        ],
        instrument=True,
        version=VERSION,
        redirect_slashes=False,
        error_envelope=ERROR_ENVELOPE,
        **create_app_kwargs,
    )


def build_domain_app(domain: composition.Domain | str, *, settings: Settings | None = None) -> FastAPI:
    """Build one domain's application: root B's whole job.

    Both roots go through `build`, so the middleware stack is identical locally, in
    the suite and in each deployed function.

    Args:
        domain: The domain or its registered name.
        settings: The settings to build with; the process-wide ones when omitted.

    Returns:
        The domain's application.
    """
    resolved_domain = DOMAINS[domain] if isinstance(domain, str) else domain
    return build(
        resolved_domain,
        settings=settings,
        domain_header=resolved_domain.name,
        include_health=resolved_domain.name != "public",
    )
