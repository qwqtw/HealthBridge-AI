# Phase 1 technical walkthrough

**17 December 2026 · Local AC-01 passed · Hosted GitHub Actions unverified**

Code commit `bb8c43abdf68575335d699cf32a54dff57e7cfcf` follows the preserved Phase 0 baseline `8dc3a36`. The [setup guide](../README.md) reproduces the stack. The [T01 transcript](evidence/phase-1-t01.txt) contains captured output from the clean run with Compose progress and color codes omitted. The ports in that run were temporary.

## Follow one request

1. [React and TypeScript](../web/src/Status.tsx) fetch two same-origin URLs. Vite forwards them across the private Compose network. The page reports the last check, offers a retry and distinguishes an unknown response from a failed readiness check.
2. [FastAPI](../backend/app/main.py) assigns an opaque request ID, records the route template, status and elapsed time as JSON and returns the ID in a response header. Errors expose only an error code and request ID. Unknown paths, exception text and query values stay out of the application request log.
3. Liveness checks that the API can answer. Readiness uses a [SQLAlchemy connection](../backend/app/database.py) with the runtime role to read the expected Alembic revision. The connection pool checks reused connections before handing them out. A failed database query or wrong revision returns 503.
4. [PostgreSQL bootstrap](../infra/init.sql) creates separate logins on an empty volume. A one-shot migration container owns changes to the application schema. [Revision 0001](../backend/migrations/versions/0001_foundation.py) grants the runtime role schema usage and read access to revision metadata only. The API never mounts the other two passwords.

## Why these choices

| Choice | Benefit and cost |
| --- | --- |
| Python 3.13, FastAPI and Pydantic | One future language for APIs and data work, with validated settings and OpenAPI. Synchronous database work uses a thread pool. Connection and query timeouts must stay bounded. |
| PostgreSQL, psycopg, SQLAlchemy and Alembic | Real grants and transactional schema changes can be tested before storing health records. Bootstrap and migrations have distinct lifecycles. A schema change needs an explicit compatibility decision for the readiness revision. |
| React, TypeScript and Vite | Typed client states and a fast development loop. Runtime JSON still needs validation. The development proxy is unsuitable as a production ingress. |
| Docker Compose, uv and npm | Image digests and lockfiles reduce drift across Windows and Linux. Cold builds need registry access. Revisit pins and security advisories regularly. |
| pytest, Vitest, static checks and GitHub Actions | Focused tests exercise failure cases cheaply. A disposable database drill catches permission and startup errors mocks miss. It takes longer and needs Docker. |

## What was verified

The clean run exported Git tree `0cf93351e1fa99a70cb890e976bc36dbeb84046a` into a fresh directory, scanned it before setup and ran `py -V:Astral/CPython3.13 scripts/verify.py --cold`. The Windows launcher selected CPython 3.13.18. Linux containers ran on Docker 29.8.2 with Compose 5.5.1. The build reused pinned base images and disabled Docker layer cache. The isolated project generated fresh secrets and a new volume.

| Requirement and risk | Observed evidence |
| --- | --- |
| R08 · H10 · migration | PostgreSQL 17.12 initially had neither the application schema nor the revision table. Upgrade, downgrade, re-upgrade and the normal startup upgrade succeeded. Final revision was 0001. |
| R09 · H08 · privileges | The [permission test](../backend/tests/permissions.py) read the revision and checked role flags. All six prohibited SQL operations returned insufficient privilege. Only the runtime password was mounted in the API. |
| R08 · H09 · recovery | Readiness returned 200, then 503 in 3.33 seconds after database stop. Liveness still returned 200. The first readiness request after database health returned 200 in 0.01 seconds. API process start ticks stayed at 95025570. These are individual probe times, excluding database startup. |
| R08, R09 · H08, H09 · quality | Four pytest tests passed on Linux and Windows. Two Vitest tests passed on Linux. Reported statement coverage was 94/94 in the Python app. The React status component had 100% line and 94.73% branch coverage. These figures exclude infrastructure and client bootstrap. Ruff, mypy, ESLint, Prettier, TypeScript and Vite build passed. |
| R08 · H11 · supply chain | Gitleaks found no leaks in the clean source export. uv audit reported no known vulnerabilities in 41 packages and npm audit found zero. actionlint passed. The workflow itself has not run on GitHub. |
| R08 · M2 · browser | A local browser showed both probes available. Check again updated the timestamp. Swagger UI listed both operations. No authenticated or clinical journey exists yet. |

## Problems that changed the implementation

- Docker Desktop was initially stopped. Starting the existing Linux engine restored the server connection. Windows 11 Pro 23H2 remains outside its servicing window. Use a supported host for ongoing development.
- The host defaults were Python 3.11 and Node 23. An isolated 3.13 environment resolved compatible wheels before locking. A pinned Node 24 container avoided changing the host. Starlette warned about the older HTTP test client, so the development lock now uses httpx2.
- A broad mock of file reads interfered with psycopg package metadata. The revised test uses a temporary secret directory. Strict type checking also caught an untyped scalar result and a settings constructor issue.
- The first cold run stopped while printing a Vitest checkmark through a Windows code page. The verifier now uses UTF-8, strips terminal color codes and cleans its disposable project even after a failure. A new clean export passed the full sequence.

## Interview practice

| Level | Question | Simple answer |
| --- | --- | --- |
| Entry | Why commit a lockfile? | It records the exact dependency versions that worked together. A fresh build can install the same set. |
| Entry | Why have two health URLs? | A process can answer requests while its database is down. Keeping it alive lets it reconnect. |
| Entry | What does a migration do? | It moves a database from one known schema version to another using reviewed steps. |
| Intermediate | Why separate database roles? | A request handler only needs permission for its normal work. Keeping schema changes under a different login limits damage from mistakes. |
| Intermediate | How did you prove recovery? | I stopped the test database, observed the failure, brought it back and checked that readiness recovered with the same API process. |
| Intermediate | What would a mock miss? | It can simulate an error but cannot prove the real database grants, container network or connection pool behave correctly. |

## Review boundary

The [skills matrix](SKILLS_COVERAGE_MATRIX.md) links implementation and tests. The [risk register](RISK_AND_SAFETY.md) records residual exposure. Local secrets are files and the development images contain quality tools. There is no production deployment, user isolation, benchmark or clinical functionality. After review, P2 should demonstrate an owner reading one synthetic measurement with provenance and a second owner being denied access.
