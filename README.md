# HealthBridge AI

The local Phase 2 workspace lets two fictional consumers independently explore heart rate, daily steps and laboratory results. Each reading is traceable to its synthetic source. There is no medical decision support, import, real patient data or public deployment.

[Phase 2 security and product walkthrough](docs/PHASE_2.md) · [Actual browser screenshots](docs/evidence/phase-2/overview.png)

[Technical walkthrough](docs/PHASE_1.md) · [Roadmap](docs/DEVELOPMENT_ROADMAP.md) · [Acceptance](docs/ACCEPTANCE_CRITERIA.md) · [Architecture](docs/SYSTEM_ARCHITECTURE.md)

## Clean setup on Windows

Use a supported Windows release with Git, Docker Desktop running Linux containers, Compose with `--wait`, and Python 3.11+ to run the standard-library setup scripts. Run commands in PowerShell from the repository root. The pinned images supply Python 3.13, uv, Node 24 and PostgreSQL 17. Docker needs network access to the image and package registries. The optional local Python environment is independent of Compose.

```powershell
git status --short --branch
docker version --format '{{.Server.Os}}/{{.Server.Arch}}'
docker compose version
py scripts/setup.py
docker compose config --quiet
docker compose up -d --build --wait --wait-timeout 100
docker compose ps -a
Invoke-RestMethod http://127.0.0.1:8000/health/ready
```

Open the [personal workspace](http://127.0.0.1:5173/). Sign in as `avery` or `jordan` with the generated password of the same name. To copy a password on a private Windows machine, run one of the following commands from the repository root. Clear clipboard history afterward if enabled.

```powershell
Get-Content -Raw .secrets/avery | Set-Clipboard
Get-Content -Raw .secrets/jordan | Set-Clipboard
```

Choose a summary card to switch the trend. Filter measurement history, open a reading and check **Source & provenance**. Sign out before switching owners, or use a separate browser profile. The same process upgrades an existing P1 database to revision 0002. Rerun setup first to generate the two additional passwords. Seeding preserves existing accounts and never resets their passwords. Keep the files with their matching volume.

Open the [status screen](http://127.0.0.1:5173/status) and select **Check again**. Both services should say Available. Inspect [API docs](http://127.0.0.1:5173/docs) or the [OpenAPI schema](http://127.0.0.1:5173/openapi.json). The migration container should exit with code 0. The API and database remain healthy. PostgreSQL has no host port.

- Defaults work without an environment file. To change the ports, copy `.env.example` to an untracked `.env` and edit `API_PORT` or `WEB_PORT`. `HB_ENV` accepts development, test or production. Production suppresses OpenAPI, Swagger and demo seeding. It requires HTTPS for product endpoints and an exact HTTPS `HB_ORIGIN` for mutations. Never reuse a demo volume in another environment. This Compose stack remains development-only in every mode.
- Setup generates three database credentials and two independent local demo passwords in ignored `.secrets/` files. It preserves existing files. Keep this directory private and outside sync or sharing. On Windows it inherits the checkout's ACLs. On Linux the containing directory is owner-only. The database reads credentials during initial volume creation only. Changing files alone will break authentication. Restore matching secrets for an existing volume or perform a planned role rotation. Never paste secret values into tickets.
- React source is mounted read-only with Vite refresh. Rebuild for API, migration, dependency or configuration changes. Check `docker compose logs --tail 30 api migrate` for failures. Review logs before sharing. If readiness is 503, check database health and the migration exit code. Check Docker Desktop if the server pipe is missing.
- Stop with `docker compose down`. This preserves the named development database. Avoid deleting the volume. The verification script allocates and removes a separate disposable database.

## Verification

```powershell
py scripts/verify.py --cold
```

This command generates any missing development secrets, creates a unique Compose project on ephemeral loopback ports, rebuilds without Docker layer cache, exercises empty database migration and reversal, runs audits and both quality suites, checks real permissions, stops and restores only the test database and compares API process start times. It removes its own disposable containers, images and volume on exit. Omit `--cold` for a faster cached rerun. A nonzero exit means verification failed. Audits need current registry connectivity and can change over time.

The full run includes runtime-role integration tests and Chromium, with screenshots and browser JUnit output in ignored `artifacts/`. It also verifies the committed API types against live OpenAPI. The focused commands below omit the disposable integration tests and their coverage gate. Run them only for quick feedback.

```powershell
docker compose exec -T api sh -ec "ruff check . && ruff format --check . && mypy app tests && python -m pytest -q tests/test_api.py"
docker compose exec -T api python -m tests.permissions
docker compose run --rm --no-deps web sh -ec "npm run lint && npm run typecheck && npm test && npm run build"
```

For native backend unit tests with an installed CPython 3.13, run `uv sync --locked --python 3.13 --no-python-downloads` and `uv run --locked python -m pytest` from the backend directory. Use Node 24 LTS instead of the end-of-life Node 23 for any native client work. The Compose route requires no host Node change.

[CI](.github/workflows/ci.yml) uses read-only checkout access, checks workflow syntax and secrets before local credential generation, then runs the same verification script on Ubuntu. Keep dependency changes in reviewed lockfile updates. See [contributor guidance](AGENTS.md) for the safety boundaries.
