# Portfolio API Backend

One FastAPI application, the `public` domain, running as a zip Lambda behind an
API Gateway HTTP API, with one DynamoDB cache table. It serves the live system
figures the site shows. Every page is static content built from
`frontend/src/content/`, and the frontend build also writes `sitemap.xml` and
`robots.txt`.

## Layout

```
app/
├── common/                 Non-domain logic. Imports no domain package
│   ├── config.py           Settings, re-exported from composition
│   ├── version.py          The version reported by OpenAPI, / and /health
│   ├── composition/        Root A: the whole surface in one process
│   │   ├── wiring.py       The domain registry and build_domain_app
│   │   ├── app.py          Every router on one application
│   │   └── settings.py     Portfolio's Settings on the shared package's base
│   ├── core/               logging
│   └── db/                 tables, client
└── domains/
    └── public/             /, /health, /api/v1/public/figures
scripts/                    canary_fault_zip
run.sh                      What the Web Adapter execs on Lambda
tests/                      pytest suite backed by moto
e2e/                        Browser suite for a whole stack, see the root README
page-budget.json            Page weight and timing limits the e2e suite enforces
page-budget.production.json The same limits for production, which has no blog post yet
```

`app/domains/public/entrypoint.py` is root B, the module the deployed function
runs. The registry in `wiring.py` keeps the shared `webbpulse.composition`
shape, so a second domain would be one more row and one more entrypoint.

## Routes

| Route | What it does |
| --- | --- |
| `GET /` | Service name and version |
| `GET /health` | Liveness plus a read on the cache table, 503 when the read fails |
| `GET /api/v1/public/figures` | Live public figures, cached in `public-cache` and refreshed about every 15 minutes |

## Configuration

| Variable | Purpose | Default |
| --- | --- | --- |
| `DYNAMODB_TABLE_PREFIX` | Tables are named `{prefix}-{entity}` | `webbpulse-development` |
| `DYNAMODB_ENDPOINT_URL` | Point at DynamoDB Local | unset |
| `ENVIRONMENT` | Environment label | `development` |
| `CORS_ORIGINS` | Comma-separated origins; localhost dev origins are always added | the portfolio origin and localhost |
| `LOG_LEVEL` | Root log level | `INFO` |

The function reads no secret, so it has no `secretsmanager:GetSecretValue` grant.

## Data model

One on-demand table, `public-cache`, keyed by a string `pk` with TTL on `ttl`.
It holds the computed `public-figures` item and its refresh lease.
`app/common/db/tables.py` is the single source of truth for its shape.

## Local development

Dependencies live in `pyproject.toml` and are pinned by the committed `uv.lock`.
Install the uv version `pyproject.toml` requires, then point it at the CodeArtifact index that serves the
private `webbpulse` package. The index URL carries the `aws@` username, and uv
authenticates through the `keyrings.codeartifact` keyring backend: set
`UV_KEYRING_PROVIDER=subprocess` and point your keyringrc at the
`WebbPulse-Artifacts/AgentToolkit` profile. Never put a CodeArtifact token on a
command line.

```bash
uv sync

docker compose up -d
export DYNAMODB_ENDPOINT_URL=http://localhost:8001
export DYNAMODB_TABLE_PREFIX=webbpulse-development
uv run webbpulse-tables create-local --specs app.common.db.tables:ALL_TABLES --no-identity
```

**Root A**, `app.common.composition.app`, is built from the same `wiring.DOMAINS`
list as the entrypoint. Nothing deploys it.

```bash
uv run uvicorn app.common.composition.app:app --reload   # http://localhost:8000
```

**Root B**, the way Lambda runs it. `run_uvicorn` binds `AWS_LWA_PORT`, then
`PORT`, then 8080.

```bash
PORT=8013 uv run python -m app.domains.public.entrypoint
```

Docs are at `/docs` and `/redoc`.

## Tests and lint

CI runs these through `.github/workflows/ci.yml`, which delegates to the org
reusable `python-ci.yml@v3` and additionally runs `pyright`, `bandit -r app -ll`
and `pip-audit` over `uv export`.

```bash
uv run python -m pytest
uv run ruff check app tests e2e
uv run ruff format --check app tests e2e
uv run pyright
```

Tests run against moto; no AWS credentials or local DynamoDB are needed. See
`tests/README.md`. `pytest.ini` defines the markers `unit`, `api`,
`integration` and `slow`.

`tests/entrypoints/test_gateway_routes.py` keeps the gateway's route keys in
`apigateway.tf` and the served paths in agreement in both directions.

## Logging

One JSON object per line on stdout, from `webbpulse.logging`. The entrypoint's
`main()` calls `configure_logging(...)` before building the application, and
`app/common/core/logging.py` exports the `logger` every module imports.

`request_id` comes from a `webbpulse.log_context` ContextVar that the formatter
merges into every record. It is bound by `RequestIdMiddleware`: an inbound
`X-Request-ID` is honoured and bounded to 128 characters, a UUID4 minted
otherwise, and the value echoed on the response. It also goes onto the active
OpenTelemetry span as `webbpulse.request_id`.

Extra fields go through `extra={...}`.

```python
logger.info("Refreshed figures", extra={"count": 3})
```

## Lambda package

The deployed function, `webbpulse-<env>-api`, runs a zip of `app/` and
`run.sh` with its locked dependencies, built for arm64 by the org
`python-lambda-zip.yml@v3` workflow. There is no Lambda handler and no Mangum: the function
carries the Lambda Web Adapter layer, which execs `run.sh` (kept at 0755, which
`tests/entrypoints/test_run_script.py` checks). `run.sh` runs
`python -m app.domains.public.entrypoint`, and the adapter turns each invoke
into an HTTP request against `127.0.0.1:8080`.

To run the same process locally, start DynamoDB Local with `docker compose up -d`,
create the table, then `PORT=8013 uv run python -m app.domains.public.entrypoint`.

## Deploys

A push to `staging` or `main` runs `deploy-backend.yml` when it touches
`terraform/**` or the deployed parts of `backend/**`; tests, e2e, scripts and
this README do not count. The workflow:

1. Picks the GitHub Environment from the branch and waits for the control plane
   to finish applying that commit's Terraform.
2. Builds the zip from `uv.lock` into the Environment's `LAMBDA_ARTIFACT_BUCKET`.
3. Publishes it as a new version of `webbpulse-<env>-api`, moves the `live` alias
   to that version, and checks `GET /health` by invoking the function. On staging
   the alias moves as a CodeDeploy canary.

The e2e suite then runs read only against the live gateway. Roll back with
`aws lambda update-alias --name live`, naming the previous published version.

To rehearse a canary rollback, dispatch the workflow on `staging` with
`canary_fault_injection`, which deploys a version that fails at startup.

The gates are `STAGING_DEPLOY_ENABLED`, which turns staging deploys off and
never touches production, and `LAMBDA_ARTIFACT_BUCKET`, without which no zip is
built.

## Scripts

| Script | What it does |
| --- | --- |
| `canary_fault_zip.py` | Rewrite a built zip so its versions fail at startup, for the staging canary rollback drill |

Tables come from `webbpulse-tables` (webbpulse `ops`), not a script here. `create-local --specs app.common.db.tables:ALL_TABLES --no-identity` creates them against DynamoDB Local; `export-json --specs app.common.db.tables:ALL_TABLES --out ../terraform/dynamodb_tables.json` regenerates the file Terraform reads, and `tests/common/test_table_export.py` fails when it drifts.
