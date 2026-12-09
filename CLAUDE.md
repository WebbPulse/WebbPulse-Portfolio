# CLAUDE.md

WebbPulse personal portfolio and blog: a React/TypeScript frontend and one
FastAPI/Python Lambda serving the live public figures.

## Commands

### Frontend (`frontend/`)

```bash
npm run dev:local        # Dev server on 5173, proxies /api to localhost:8000
npm run dev:remote-api   # Dev server against https://api.portfolio.webbpulse.com/api/v1
npm run build            # tsc -b + Vite build + prerender
npm run lint             # ESLint (prettier/prettier runs as a rule)
npm run format:check     # Prettier check
npm run test:run         # Vitest once; CI appends -- --coverage
```

There is no `npm run dev`. `@webbpulse/*` packages resolve from CodeArtifact
through `frontend/.npmrc`: run `aws codeartifact login` before installing.

### Backend (`backend/`)

```bash
uv sync
docker compose up -d
export DYNAMODB_ENDPOINT_URL=http://localhost:8001
uv run python scripts/create_local_tables.py
uv run uvicorn app.common.composition.app:app --reload   # root A, every route
PORT=8013 uv run python -m app.domains.public.entrypoint # root B, as deployed
docker compose --profile domains up --build              # real image under the Lambda Web Adapter; needs a CodeArtifact token
```

`run_uvicorn` binds `AWS_LWA_PORT`, then `PORT`, then 8080.

## Standards

- **Targeted tests.** Backend (moto-backed, no AWS needed):
  `uv run pytest tests/path/test_x.py::test_name -o addopts=` (the `pytest.ini`
  addopts add coverage). Markers: `unit`, `api`, `integration`, `slow`.
  Frontend: `npm run test:run -- path/to/file.spec.ts`.
- **Lint and format.** Backend: `uv run ruff check app tests`,
  `uv run ruff format --check app tests`, `uv run pyright`. Frontend:
  `npm run lint`, `npm run format:check`; typechecking happens in
  `npm run build` (`tsc -b`). Terraform: `terraform fmt -check`,
  `terraform validate`.
- **Docstrings.** Python: Google style. TypeScript: TSDoc. Terraform: a
  `description` on every variable and output.
- **Typing target.** Python: pyright `strict`, everything annotated. Today
  `backend/pyrightconfig.json` is `standard`, excludes `tests/`, and downgrades
  optional-access and general type issues to warnings. TypeScript: `strict` and
  `noUncheckedIndexedAccess`, both already on through the
  `@webbpulse/tsconfig` base preset (plus `exactOptionalPropertyTypes`).
- **Lint target.** Ruff from `ALL`; today `pyproject.toml` selects only
  `E`, `F`, `I`. ESLint `strict-type-checked` + `stylistic-type-checked`; today
  `@webbpulse/eslint-config` extends `recommendedTypeChecked`.
- **Content rules.** No em dashes in AWS resource names, descriptions or site
  copy. Management addresses (DMARC, contact forms) use `tyler@webbpulse.com`.

## Architecture

### Frontend

- **Pages**: `/`, `/blog`, `/blog/:slug`, `/privacy`, `/work/:slug`. Every other
  path, `/admin` included, is the 404 page. No admin panel, no sign-in
- **Content**: public pages read `src/content/` (typed data plus
  `blog/*.md` and `work/<slug>.md`) at build time via `import.meta.glob`.
  Content changes go through a PR; public routes make no `/api/v1` content
  calls, and `SITE_CONTENT_DEFAULTS` parity no longer applies to the frontend
- **Prerender**: `npm run build` builds `src/entry-server.tsx` and runs
  `scripts/prerender.js`, writing `dist/<route>/index.html` for every route and
  published post, plus `404.html`, `sitemap.xml` and `robots.txt` (CloudFront
  does not route `/robots.txt` to the backend), with head tags from
  `useDocumentMeta`. `main.tsx` hydrates when the root's `data-prerendered`
  path matches the URL, otherwise renders fresh. Browser-only values (theme,
  reduced motion, platform) go through `useSyncExternalStore` with a server
  snapshot so hydration matches. The `spa-frontend` `viewer_request_function`
  maps `/work/x` to `/work/x/index.html`; with the staging gate it runs inside
  the gate's function
- **Code splitting**: the home page is the main chunk; blog, case study and
  privacy are `lazyPage` chunks in `src/routing/pages.ts`, preloaded by
  `main.tsx` before hydrating. Case study bodies live in the case study chunk
  (`content/caseStudyBodies.ts`); the main bundle reads `?raw&frontmatter`
  imports, cut by `build/markdownFrontmatter.ts` to frontmatter plus
  `has_write_up`
- **Scroll reveal**: `useInViewReveal` keeps content visible in prerendered
  HTML and hides below-the-fold elements only after hydration when motion is
  allowed
- **API layer**: `src/services/api.ts` holds only `getPublicFigures()`. The
  transport `@webbpulse/api-client` rejects on non-2xx, so `ApiService` adapts
  it back to Portfolio's `{ data, error }` envelope. Content types stay in
  `api.ts` because `src/content/types.ts` imports them
- **API base**: dev proxies `/api/*` to `localhost:8000`; a production build
  reads `VITE_API_BASE_URL`, falling back to
  `https://api.portfolio.webbpulse.com/api/v1`

### Backend

- **Runtime**: one FastAPI app, the `public` domain, as Lambda
  `webbpulse-<env>-public` (Python 3.13, arm64), a container image from
  `backend/Dockerfile` (`DOMAIN` selects the entrypoint and adapter readiness
  stage). No handler and no Mangum: the Lambda Web Adapter turns each invoke
  into HTTP against `127.0.0.1:8080`. `wiring.py` keeps the shared
  `webbpulse.composition` registry shape; another domain is one more row and
  entrypoint. Root A (`app/common/composition/app.py`) is never deployed
- **Routes**: `GET /`, `GET /health` (reads the cache table, 503 on failure),
  `GET /api/v1/public/figures`. API Gateway uses explicit route keys and no
  `$default`, so unmatched paths are gateway 404s.
  `tests/entrypoints/test_gateway_routes.py` keeps route keys and served paths
  in agreement both ways; `tests/fixtures/route_contract.json` is the published
  contract
- **CORS is owned by API Gateway**: an `OPTIONS` preflight matches no method
  key and would 404 without CORS headers, so `module "api"` sets
  `cors_configuration` from `local.cors_origins`. The app's `CORSMiddleware`
  is configured to match
- **No auth**: no auth routes, users or tokens; the function reads no secret
  and has no Secrets Manager grant
- **Database**: one DynamoDB table, `webbpulse-<env>-public-cache` (string
  `pk`, TTL `ttl`), holding computed figures and their refresh lease
  (`app/domains/public/figures.py`). Definitions in `app/common/db/tables.py`
- **Config**: `DYNAMODB_TABLE_PREFIX`, `ENVIRONMENT`, `CORS_ORIGINS`,
  `LOG_LEVEL`, `DYNAMODB_ENDPOINT_URL`
- **Rate limiting**: API Gateway stage throttling (burst 200, rate 100) only
- **Observability**: OpenTelemetry via `webbpulse.otel`, X-Ray active tracing,
  7-day log groups, `webbpulse.logging` JSON with `request_id` from
  `webbpulse.log_context`. No powertools: its correlation is a handler
  decorator and there is no handler under the Web Adapter

## Deployment

- Accounts: staging `621554169154`, production `036807648992`, both
  `us-west-2` (the CloudFront cert is in `us-east-1` via a provider alias).
- Terraform org `WebbPulse`, workspaces `WebbPulse-Portfolio` (`main`) and
  `WebbPulse-Portfolio-staging` (`staging`). Terraform never ships application
  code: functions get a placeholder with `ignore_changes` on code attributes
  and CI updates the code. Custom domains exist only with
  `staging_profile = "full"` and a zone id; `none` refuses to plan, `reduced`
  uses default AWS hostnames.

| Workflow | Trigger | What it does |
|---|---|---|
| `ci.yml` | PR to `main`/`staging` | `paths-filter` gates `python-ci.yml@v3` (uv, pytest on moto per domain shard, ruff, pyright, bandit, pip-audit), `typescript-ci.yml@v3` (lint, format check, Vitest with coverage, build) and `e2e-local.yml@v3`. `all-checks-passed` is the required gate and counts a skipped shard as a pass |
| `deploy-backend.yml` | push to `main`/`staging`, `backend/**` minus tests, e2e, scripts, docs | Calls `lambda-domains-deploy.yml@v3`: builds the image (an existing tag is reused), points the function at its digest, smoke-tests `GET /health`. A `zip` job also builds a Lambda zip via WebbPulse-Artifacts when `LAMBDA_ARTIFACT_BUCKET` is set |
| `deploy-frontend.yml` | push to `main`/`staging`, `frontend/**` | Calls `spa-deploy.yml@v3`: build, `s3 sync --delete`, CloudFront invalidation |
| `e2e.yml` | after either deploy completes | Live-gateway e2e suite |

- **Path-scoped runs**: `actions/affected-domains@v3` computes the import
  closure of each `app/domains/<name>/entrypoint.py`. In `ci.yml` it narrows
  pytest shards (lint, typecheck and security still cover the whole backend).
  In `deploy-backend.yml` the diff base is the head sha of the last successful
  run on the branch, so a partial failure widens the next diff; a change to
  `deploy-backend.yml` rebuilds every domain.
- Deploys assume `vars.AWS_DEPLOY_ROLE_ARN` via OIDC from the branch's
  Environment and never wait on Terraform. Environment variables:
  `AWS_DEPLOY_ROLE_ARN`, `API_BASE_URL` (output `backend_url`, no trailing
  slash), `FRONTEND_S3_BUCKET`, `CLOUDFRONT_DISTRIBUTION_ID`,
  `LAMBDA_ARTIFACT_BUCKET`. Repository-scoped: `CODEARTIFACT_DOMAIN_OWNER`,
  `CI_AWS_ROLE_ARN`, and `STAGING_DEPLOY_ENABLED` (a job-level `if` is
  evaluated before the Environment is selected, so it cannot be an Environment
  variable).
- `codeartifact-domain-owner` is a `with:` input to `container-image.yml` but a
  `secrets:` entry to `python-ci.yml`, `typescript-ci.yml` and
  `spa-deploy.yml`. Deliberate; do not copy one caller's line to the other.

### Terraform configuration: each value lives in exactly one place

| Where | What |
| --- | --- |
| `terraform/env/<environment>.tfvars` | `bootstrap_image_tag`, `manage_spans_log_group`. Loaded via the workspace's `TF_CLI_ARGS_plan` |
| Workspace variables pushed by WebbPulse-Platform | `environment`, `staging_profile`, `route53_zone_id`, `route53_write_role_arn`, `route53_read_role_arn` (used when `webbpulse_run_phase=plan`), staging gate variables, cloud identity env vars. Never repeat in tfvars |
| `webbpulse-<env>/app` Secrets Manager secret | Empty and unread. Operator keys: `webbpulse-config --secret-id webbpulse-<env>/app secret set <KEY>` |

## Gotchas

- **An API Gateway route key cannot end in a slash**, and a path part cannot
  mix a literal with a `{var}`. Both fail at apply with `BadRequestException`
  on a green plan.
- **Curl a preflight** before declaring a route change live; explicit method
  keys 404 `OPTIONS` without gateway CORS.
- **API Gateway CORS rejects `chrome-extension://` origins** at apply time.
- **`aws/spans` is a reserved log group.** Let X-Ray create it on the first
  span, then set `manage_spans_log_group` to import it for retention.
- **Plan JSON carries sensitive variable values in plaintext.** Fetch it only
  through a jq filter; never save the raw output.
