# Frontend

The portfolio site: React 19 and TypeScript on Vite, styled with Tailwind CSS
and prerendered to HTML at build time. Content lives in typed files under
`src/content/`; there is no admin panel and no sign-in.

## Routes

| Path                   | What it is                                            |
| ---------------------- | ----------------------------------------------------- |
| `/`                    | The portfolio                                         |
| `/work/:slug`          | A project case study                                  |
| `/blog`, `/blog/:slug` | The blog index and a post. No posts are published yet |
| `/privacy`             | The public privacy policy                             |
| anything else          | The 404 page                                          |

## Getting started

Prerequisites: Node 22, npm, and an AWS login to the WebbPulse Identity Center
for the shared packages.

```bash
npm ci            # fetch a CodeArtifact token first, below
npm run dev:local # :5173, proxies /api to localhost:8000
```

### Shared packages from CodeArtifact

The `@webbpulse/*` packages in `package.json` are published to CodeArtifact
rather than the public registry. `frontend/.npmrc` points the `@webbpulse` scope
at that repository but deliberately holds no token. Before your first install,
fetch a 12 hour one:

```bash
aws codeartifact login --tool npm \
  --domain webbpulse --domain-owner 432410731887 \
  --repository npm --namespace webbpulse --region us-west-2 \
  --profile WebbPulse-Artifacts/AgentToolkit >/dev/null 2>&1
```

That writes the token for the `@webbpulse` scope to `~/.npmrc`, leaving the
checked-in `frontend/.npmrc` untouched. Never read `~/.npmrc` or call
`aws codeartifact get-authorization-token` in a shell. Re-run the login when an
install starts returning 401.

A `ReadOnlyAccess` profile is not enough: the AWS managed policy omits
`sts:GetServiceBearerToken`, which `codeartifact login` requires. CI does not
use these profiles at all and obtains a token over OIDC.

## Scripts

| Command                          | What it does                                                    |
| -------------------------------- | --------------------------------------------------------------- |
| `npm run dev:local`              | Dev server on :5173, proxying `/api` to localhost:8000          |
| `npm run dev:remote-api`         | Dev server against `https://api.portfolio.webbpulse.com/api/v1` |
| `npm run build`                  | Type-check, build, then prerender every route                   |
| `npm run lint`, `lint:fix`       | ESLint                                                          |
| `npm run format`, `format:check` | Prettier                                                        |
| `npm run test`                   | Vitest in watch mode                                            |
| `npm run test:run`               | Vitest once. CI appends `-- --coverage`                         |
| `npm run preview`                | Serve the built site                                            |

There is no `npm run dev`. Use `dev:local`.

## Configuration

The bundle's configuration comes from the deploy workflow's build step only.
There is no `.env` file and no Terraform input for it.

| Variable                | Meaning                                                                                                         |
| ----------------------- | --------------------------------------------------------------------------------------------------------------- |
| `VITE_API_BASE_URL`     | API base. Set from the environment's `API_BASE_URL`; falls back to `https://api.portfolio.webbpulse.com/api/v1` |
| `VITE_STAGING_FIXTURES` | `true` on staging builds only. Publishes a fixture blog post so the e2e suite can measure a post page           |

In local dev Vite proxies `/api/*` to `http://localhost:8000`, so neither variable
needs setting.

## API layer

`src/services/api.ts` (`apiService`) holds only the anonymous
`getPublicFigures()` read. The transport is `@webbpulse/api-client` and startup
configuration is `@webbpulse/config`. That client rejects on a non-2xx, so
`ApiService` adapts it back into Portfolio's own `{ data, error }` envelope.

## Structure

`src/` holds the application; see [src/README.md](src/README.md). `build/` holds
the Vite plugins, `scripts/prerender.js` writes each route's HTML, `sitemap.xml`
and `robots.txt`, and `public/` holds static files.

## Deploys

A push to `staging` or `main` touching `frontend/**` runs `deploy-frontend.yml`,
which calls the org `spa-deploy.yml@v3`: CodeArtifact login, `npm ci`,
`npm run build`, then an upload to the site bucket. HTML is uploaded with
`no-cache`, so the deploy makes no CloudFront invalidation.

## Image credits

Hero images for `Projects` cards, in `public/projects/`.

| File               | Source                                                                              |
| ------------------ | ----------------------------------------------------------------------------------- |
| `webbpulse.jpg`    | Self-captured screenshot of webbpulse.com                                           |
| `carmodpicker.jpg` | Self-captured screenshot of carmodpicker.com                                        |
| `standupless.jpg`  | Self-captured screenshot of standupless.dev                                         |
| `inventory.jpg`    | Unsplash — `photo-1551650975-87deedd944c3` (license: free, attribution optional)    |
| `diagnostic.jpg`   | Unsplash — `photo-1518770660439-4636190af475` (license: free, attribution optional) |
| `crawler.jpg`      | Unsplash — `photo-1551033406-611cf9a28f67` (license: free, attribution optional)    |
| `terraform.jpg`    | Unsplash: `photo-1558494949-ef010cbdcc31` (license: free, attribution optional)     |
| `omnissiah.svg`    | Omnissiah project icon, supplied by the Omnissiah repository                        |
