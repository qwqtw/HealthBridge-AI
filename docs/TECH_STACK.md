# Technology decisions and Windows readiness

**Assessment date — 17 December 2026.** The original Phase 0 assessment covered stack selection and read-only inventory. That inspection preceded the Phase 1 builds below.

## Phase 1 update · 17 December 2026

Docker Desktop was started after the original inventory. Server 29.8.2 reported Linux/amd64 under Compose 5.5.1. Local execution succeeded on this workstation despite the OS servicing gap. The host still resolves Node 23.3.0. Use the pinned container with Node 24.24.0 now and migrate native tooling to Node 24 LTS after approval. No host runtime or OS installation was made.

Before locking, uv resolved the CPython 3.13 wheel set in a project virtual environment. The Starlette test client deprecated its older HTTP transport, so the replacement httpx2 dependency also went through a dry run before the final lock. See [actual local verification](PHASE_1.md) and [setup](../README.md) for current commands.

## Original Phase 0 inventory

| Component | Observed | Consequence and action |
| --- | --- | --- |
| Operating system | Windows 11 Pro x64, 23H2, build 22631.6199. PowerShell 7.6.9. | **Support gap.** [Microsoft lifecycle](https://learn.microsoft.com/en-us/lifecycle/products/windows-11-home-and-pro) lists end of servicing in November 2025. [Docker Desktop requirements](https://docs.docker.com/desktop/setup/install/windows-install/) also require a serviced Windows release. Plan an approved move to a supported OS, for example eligible Windows 11 Pro 25H2. The build number alone does not establish support. |
| Capacity | About 31.7 GiB RAM, 28 logical processors, 46.1 GiB free on C at inspection. | Snapshot only. Check WSL allocation, image cache and free space before combining HAPI, identity and local model workloads. No GPU assumed. |
| Git and Codex | Git 2.56.0.windows.4, Codex CLI 0.171.0-alpha.13.2, main tracking origin/main on GitHub. Initially only `.gitattributes` tracked. | Local Git works. GitHub CLI absent from PATH and optional. Remote write access, Actions permissions and branch protections unverified. |
| Python | `py` and `python` default to 3.11.9. pip 24.3.1. uv 0.13.7 also finds CPython 3.13.18. The 3.13 interpreter ran and imported venv and ssl. | **Ready with explicit selection.** Pin 3.13 for the project. Avoid the implicit 3.11 interpreter. Resolve package compatibility under locks in P1 and the ML phase. |
| WSL | WSL 3.0.5.0. Ubuntu running on WSL 2. The docker-desktop WSL 2 distribution was stopped. | WSL is present. Distribution version 2 and WSL package version are distinct. |
| Docker | Desktop 4.94.0.241994, CLI 29.8.2, Compose v5.5.1. Active context `desktop-linux`. Missing Linux engine named pipe, no running Desktop backend observed and Desktop status unavailable. | **Local integration blocked.** Start Desktop when ready on a supported host, then verify the server reports `linux`. Engine version, available images, container connectivity and resource allocation remain unknown. No evidence that reinstallation is necessary. |
| Frontend | Active Node.js 23.3.0 and npm 10.8.0. No nvm, fnm, Volta or global tsc found on PATH. | **Frontend runtime gap for native P1 development.** [Node.js releases](https://nodejs.org/en/about/previous-releases) lists 23 as EOL and 24 as LTS. Use a pinned Node 24 container or an approved host LTS installation. Install TypeScript in the project when the client exists. |
| Data and exchange | `psql`, `redis-cli` and `java` were absent from PATH. | Host tools are optional. Plan containerized PostgreSQL, Redis and HAPI. Image presence and server health were not verifiable with the engine stopped. No host Java build is planned. |

A supported Linux CI runner can exercise P1 while local readiness is addressed. Report CI and Windows reproduction separately. A CI pass cannot establish this workstation's readiness. The Docker connection failure does not establish its cause beyond the unavailable endpoint.

### Repeatable checks

These read-only PowerShell checks do not install software. Recheck after a host change. Capture versions and outcomes without personal paths or credentials.

```powershell
Get-CimInstance -ClassName Win32_OperatingSystem | Select-Object Caption, Version, BuildNumber
Get-ItemProperty -Path 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion' | Select-Object DisplayVersion, UBR
git --version
git status --short --branch
py -0p
uv --version
uv python find 3.13 --no-python-downloads
node --version
npm.cmd --version
wsl --version
wsl --list --verbose
docker context show
docker compose version
docker version --format '{{.Server.Version}} {{.Server.Os}}/{{.Server.Arch}}'
```

For P1 require a responding Linux server and a real PostgreSQL transaction from the application container. P1 now includes the supported frontend runtime in Docker. P2 adds the identity service. Verify a Node container inside that container, even if the host still resolves 23. No Phase 0 startup command exists.

## One primary stack

Use version families below as selection criteria. At implementation time verify supported releases, CVEs, license terms and platform wheels, commit exact locks and record container digests. Do not depend on floating image tags. Review upgrades in isolated pull requests with migration and regression evidence.

| Area | Selection | Practical trade-off and decision trigger |
| --- | --- | --- |
| API and domain | [Python 3.13](https://devguide.python.org/versions/), [uv](https://docs.astral.sh/uv/concepts/projects/sync/), [FastAPI](https://fastapi.tiangolo.com/features/), Pydantic, SQLAlchemy 2, psycopg 3 and Alembic | One language for ETL, APIs and evaluation. OpenAPI supports a typed client. More explicit identity and admin integration than Django. Begin with synchronous database operations and bounded pools. Move slow work to the worker. |
| Client | React, strict TypeScript, [Vite](https://vite.dev/guide/), Node 24 LTS, npm lockfile, generated API types and native accessible controls | One responsive app for both views. Server rendering and a second UI framework add little for a private workspace. A table must convey all chart values. |
| Identity | [Keycloak container](https://www.keycloak.org/server/containers) for development and integration, OIDC backend session, approved managed OIDC issuer in staging | Avoid custom passwords and tokens. Adds startup and redirect configuration. Keep issuer-specific logic in an adapter and exercise the real login flow. |
| Persistence | [PostgreSQL 17](https://www.postgresql.org/support/versioning/), relational constraints, row policies, full-text search and bounded source blobs | A single transactional store simplifies corrections, scoped retrieval and recovery. Restrict source sizes. Consider object storage only with measured pressure and a deletion and restore design. |
| Jobs and rate limits | PostgreSQL outbox and leased step table, one Python worker, Redis 8 for expiring admission counters from P4 | One durable state machine avoids broker and database divergence. Polling costs database capacity and requires lease tests. Reconsider a broker when measured contention or dispatch latency warrants it. Review [Redis license options](https://redis.io/legal/licenses/) before distributing an image. |
| Interoperability | Private [HAPI FHIR JPA starter](https://github.com/hapifhir/hapi-fhir-jpaserver-starter) with R4 instance validation, Python mapping adapters and a version-aware HL7 v2 parser | Java is isolated in the validator container. Do not operate a second health record store. Prove the parser accepts 2.5.1, handles escapes and passes fixtures before selecting a locked release. Avoid hand-splitting messages. |
| Analysis | Python Decimal at ingestion, pandas and NumPy for cohort analysis, scikit-learn pipelines for the study | Inspectable features and a simple baseline keep small synthetic studies reviewable. No online prediction service or separate feature store. |
| NLP and evaluation | Deterministic extraction, PostgreSQL text ranking, local Transformers CPU inference in an optional dependency group, versioned Python scorers | Lexical search gives an inspectable baseline. Evaluate missed synonyms before adding embeddings. [Qwen2.5-1.5B-Instruct model card](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct) identifies a candidate and license. Check pinned weights, license, memory, latency and safety before use. No clinical suitability inferred. |
| Quality | Ruff, mypy, pytest, Hypothesis, coverage.py, ESLint, TypeScript, Vitest, Testing Library, Playwright and axe | Unit tests provide fast feedback. Real PostgreSQL, OIDC, HAPI and browser journeys catch configuration errors. Add tools in the phase that exercises them. |
| Delivery | [Docker Compose](https://docs.docker.com/compose/how-tos/startup-order/), GitHub Actions, OpenTelemetry, Azure Bicep and Container Apps | Compose handles local dependencies. Managed staging reduces maintenance and adds cost and vendor coupling. No Kubernetes cluster or multi-cloud deployment. |

## Deployment constraints

Use [GitHub Actions OIDC](https://docs.github.com/en/actions/concepts/security/openid-connect) with protected environments and narrowly scoped identity. Use Azure Container Registry, [Container Apps revisions](https://learn.microsoft.com/en-us/azure/container-apps/revisions), a [manual migration job](https://learn.microsoft.com/en-us/azure/container-apps/jobs), Key Vault, [Azure Managed Redis](https://learn.microsoft.com/en-us/azure/redis/overview) and [PostgreSQL Flexible Server point-in-time restore](https://learn.microsoft.com/en-us/azure/postgresql/backup-restore/concepts-backup-restore). Confirm regional support, private networking, selected engine versions, Redis command compatibility, [worker minimum replicas](https://learn.microsoft.com/en-us/azure/container-apps/scale-app), retention and budget before provisioning. Account for idle database, cache and polling-worker costs. Start with a time-limited private environment and a tested teardown plan.

See [system architecture](SYSTEM_ARCHITECTURE.md) for runtime failure behavior and [roadmap](DEVELOPMENT_ROADMAP.md) for when each dependency becomes necessary.
