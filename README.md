# Tyler Webb's portfolio

The source of [portfolio.webbpulse.com](https://portfolio.webbpulse.com), the
personal site of Tyler Webb, a software engineer. Visitors can read about the
projects, open a case study on the larger ones, explore an interactive map of
how the systems fit together, and see experience and skills. There is a blog
section, which has no posts yet.

The site is also a working example of how those projects are built and shipped:

- **Frontend** (`frontend/`): React and TypeScript on Vite, with every page
  prerendered to HTML at build time. Projects, experience, skills and copy are
  typed files in `frontend/src/content/`. There is no admin panel and no
  sign-in; content changes through a pull request.
- **Backend** (`backend/`): a small FastAPI app on AWS Lambda that serves the
  live figures shown on the site, cached in DynamoDB.
- **Infrastructure** (`terraform/`): CloudFront, S3, API Gateway, Lambda and
  DynamoDB in separate staging and production AWS accounts.
- **Delivery** (`.github/workflows/`): checks on every pull request, a staging
  deploy with browser tests, then a release to production.

Each part has more detail in [backend/README.md](backend/README.md),
[backend/tests/README.md](backend/tests/README.md),
[frontend/README.md](frontend/README.md) and
[frontend/src/README.md](frontend/src/README.md). `docs/` holds the resume PDF.

## Run it locally

You need Python 3.13 with uv, Node 22 and Docker. The shared `webbpulse` and
`@webbpulse/*` packages come from a private CodeArtifact repository, so installs
work only for people with WebbPulse AWS access. The backend and frontend READMEs
explain the login for each.

### Backend

```bash
cd backend
uv sync
docker compose up -d                        # DynamoDB Local on :8001
export DYNAMODB_ENDPOINT_URL=http://localhost:8001
uv run webbpulse-tables create-local --specs app.common.db.tables:ALL_TABLES --no-identity
uv run uvicorn app.common.composition.app:app --reload    # :8000, docs at /docs

uv run python -m pytest                     # moto-backed, no AWS or database
uv run ruff check app tests e2e
uv run ruff format --check app tests e2e
```

### Frontend

```bash
cd frontend
npm ci
npm run dev:local      # :5173, proxies /api to localhost:8000
npm run build
npm run lint
npm run test:run
```

### End to end tests

The suite in `backend/e2e/` drives a whole stack with a browser: a backend, a
built frontend and a DynamoDB endpoint. It is anonymous and read only, because
nothing on the site signs in. It runs in two places:

- On a pull request that changes the backend or frontend, against a stack the
  runner builds from that commit. The check is part of `all-checks-passed`.
- After a deploy, against the deployed staging or production site.

To run it yourself, start DynamoDB Local and the backend as above, serve the
frontend, then point the suite at both:

```bash
cd backend
export E2E_ENVIRONMENT=local E2E_READ_ONLY=true E2E_AWS_REGION=us-west-2
export E2E_API_BASE_URL=http://127.0.0.1:8000 E2E_WEB_BASE_URL=http://127.0.0.1:5173
export E2E_RUN_ID=local E2E_BROWSER=chromium E2E_HEADLESS=true
uv run python -m pytest e2e -o addopts=
```

## Architecture

One FastAPI app, the `public` domain, runs as the zip Lambda
`webbpulse-<env>-api`, and every route goes to its `live` alias. It serves `/`,
`/health` and the live figures at `/api/v1/public/figures`. There is no Lambda
handler and no Mangum: the Lambda Web Adapter layer execs `backend/run.sh`,
which starts the app, and turns each invoke into an HTTP request against
`127.0.0.1:8080`, so the same process runs on Lambda and locally.

API Gateway routes with explicit route keys and no `$default`, so an unmatched
path is a gateway 404 rather than a fall-through. CORS is owned by the gateway,
not the function: with only explicit method keys, an `OPTIONS` preflight
matches no route and gets a 404 with no CORS headers, so `module "api"` sets
`cors_configuration`.

DynamoDB holds one table, `webbpulse-<env>-public-cache`, where the figures are
cached with a TTL.

## Shipping a change

```
feature/* ──PR──▶ staging ──PR──▶ main
```

Branch from `staging` and open a pull request into `staging`. `ci.yml` runs the
checks for the areas that changed, and `all-checks-passed` combines them.
Merging deploys to staging: `deploy-backend.yml` and `deploy-frontend.yml` ship
the code, then `e2e.yml` tests the result. A release is a pull request from a
`release/<date>-<commit>` branch, cut from `staging` by the organization's
release automation, into `main`. Merging it deploys to production the same way.

Hotfixes go through staging first. Branch from `main`, land the change on
`staging`, and once the staging e2e run is green open the pull request into
`main`. Back-merge `main` into `staging` right after.

Shared package versions are locked. Builds install exactly what
`backend/uv.lock` and `frontend/package-lock.json` record, so taking a new
version of a `webbpulse` package is a pull request.

## Infrastructure

`terraform/` is applied by the WebbPulse control plane at `terraform.webbpulse.com`:
workspace `WebbPulse-Portfolio` tracks `main` (production, account 036807648992) and
`WebbPulse-Portfolio-staging` tracks `staging` (account 621554169154). Both are
`us-west-2`. There is no backend block: the plane's runner writes an S3 backend per
run, and AWS credentials come from the workspace's run role. `required_version` is a
range that admits both workspaces' exact engine versions.
Terraform never ships application code: functions are created with a placeholder
and `ignore_changes` on the code attributes, and CI updates the code.

A staging branch does not imply staging infrastructure: `staging_profile` is
`none`, `reduced` or `full`. With `none` the workspace refuses to plan and
provisions nothing. `reduced` provisions Lambda, DynamoDB, the HTTP API and
S3/CloudFront on default AWS hostnames; `full` adds the custom domains.

Most of the stack comes from the shared modules at
`terraform.webbpulse.com/WebbPulse/platform-modules/aws`, including the
CloudFront site, the HTTP API, the Lambda, the tables, the certificates, the
alarms and the GitHub Actions roles. The site and `api` alias records in
`route53.tf` are written here, because production writes DNS cross-account
through the `aws.dns` provider alias.

### Transaction Search and the `aws/spans` log group

`transaction_search.tf` switches X-Ray trace storage to CloudWatch Logs, which
the X-Ray OTLP endpoint requires. It is account-wide for the region, and
removing the resources does not revert it: someone has to set the X-Ray trace
segment destination back to `XRay`.

Standing it up takes **two applies**, because X-Ray creates `aws/spans` itself
on the first span and CloudWatch reserves the `aws/` prefix so Terraform cannot
pre-create it. Leave `manage_spans_log_group` unset for the first apply; set it
`true` after the first span so the existing group is imported and its retention
set to 7 days. Setting it before the group exists fails the plan on the import.
Both existing environments are past this and have it set.

### Staging access gate

Staging sits behind the `staging-access-gate` module when `staging_access_gate`
and `staging_access_users` are set on the workspace. Production never receives
them, so its plan is a no-op.

- Any visit without a live session is redirected to a Cognito hosted UI. Only
  invited addresses can sign in. Sessions are CloudFront signed cookies scoped
  to `staging.portfolio.webbpulse.com`.
- The frontend calls the API on its own host,
  `https://api.staging.portfolio.webbpulse.com`. The signed cookies cover that
  host too, and the gate's authorizer checks them on every route. `API_BASE_URL`
  in the GitHub environment must match the Terraform output
  `frontend_api_base_url`.
- The HTTP API's `execute-api` endpoint is disabled. A caller that cannot sign
  in through a browser sends the `x-origin-verify` header, whose value is in the
  SSM parameter `/webbpulse-staging/access-gate/origin-verify`.
- `/_auth/logout` ends a session. For sign-in problems check the pool named by
  the `staging_access_gate_user_pool_id` output.

## Related

The company landing page at [webbpulse.com](https://webbpulse.com) lives in
[WebbPulse-Site](https://github.com/WebbPulse/WebbPulse-Site).

## License

[PolyForm Strict License 1.0.0](LICENSE).
