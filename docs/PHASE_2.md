# Phase 2 · Secure personal health workspace

**Local review · 17 December 2026 · AC-01 and AC-02 passed.** The implementation is on `codex/phase-2-workspace` at `0df5088`, based on Phase 1 commit `b53717b`. Use the [setup and sign-in guide](../README.md) to try the two generated accounts. All records are fictional. No real patient data, clinical interpretation or public service is involved.

[Sign-in screen](evidence/phase-2/login.png) · [Desktop overview](evidence/phase-2/overview.png) · [Mobile overview](evidence/phase-2/mobile.png) · [Provenance view](evidence/phase-2/provenance.png)

## Follow a request

1. **Authentication** establishes who signed in. [Setup](../scripts/setup.py) generates independent secrets for `avery` and `jordan`. A migration-side [seeder](../backend/app/seed.py) hashes them with [argon2-cffi](https://argon2-cffi.readthedocs.io/en/stable/howto.html) using Argon2id. Only development and test seed fixtures. The running API has the database runtime secret and no plaintext fixture password mount.
2. The client gets a random login challenge, then posts credentials as JSON. The browser must send both the challenge cookie and its matching custom header from the expected origin. Login failures use generic responses and an unknown name still triggers password verification against a dummy hash. A database counter limits attempts to eight per minute per recognized name, with a shared unknown-name bucket. A successful login resets that bucket.
3. The server creates a random 256-bit opaque session token. PostgreSQL stores its SHA-256 digest, account link, independent CSRF token and an absolute 30-minute expiry. Login revokes the presented prior session. An expired session is denied even if the browser replays its cookie. Expired rows are pruned on successful login. Other device sessions are independent.
4. Cookies are host-only, HttpOnly, SameSite Strict and path-scoped to `/`. HTTPS uses Secure and a `__Host-` prefix. Development permits loopback HTTP. Production rejects plain HTTP for product routes, requires the configured HTTPS origin for mutations, and disables API docs and seeding. No TLS termination was deployed. See [OWASP session guidance](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html) and [CSRF guidance](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html).
5. **Authorization** determines what that actor may do. The backend looks up the live session and current account, checks the role's permission for each operation, then sets the owner and workspace scope for that database transaction. Only owners can use the personal read path. There is no professional access grant or administrative browsing route.
6. Logout verifies origin and the session-specific CSRF token, deletes the session row and expires the cookie. The browser replaces the route and notifies other open tabs. A failed logout displays an error. An unauthenticated direct link returns to sign-in. The UI keeps records in memory and application responses use `no-store`.

## Database security and limits

[Revision 0002](../backend/migrations/versions/0002_workspace.py) forces PostgreSQL Row-Level Security (RLS) on measurements. The connection pool reuses physical database connections across requests. A session-level database setting could expose a prior owner's rows. The [authorization context](../backend/app/auth.py) uses [transaction-local set_config](https://www.postgresql.org/docs/17/functions-admin.html) on the same connection used for the query. Both commit and rollback discard it. Missing or reset settings yield no match.

| Layer | What is enforced | How it was challenged |
| --- | --- | --- |
| API | Explicit actor, workspace, subject and final status predicates, regardless of requested record ID | A valid foreign record returns 404. An extra test deliberately applied B's valid database scope while authenticating A. The API returned an empty list and 404 for B's detail. |
| Database | The restricted runtime can only select measurement rows matching both scoped actor and workspace. It lacks ownership, BYPASSRLS and measurement writes. | Raw SQL with no owner filter, absent scope, mismatched scope and reused backend PID after both transaction outcomes. Wrong-owner reads returned zero. Direct writes were denied. |
| Audit | Insert-only runtime access. Minimal events contain action, outcome, opaque actor and optional resource UUID, time and correlation UUID. | The separate migration role checked allowed and denied authentication and record operations. The runtime could neither read nor delete audit rows. |

**Threat boundary.** RLS limits damage from missing query filters. The application is trusted to set the identity correctly. Arbitrary SQL under runtime credentials can change those settings. Account lookups and session-table privileges are also sensitive. The migrator has a separate fixture policy and can change the schema. Superusers, compromised application processes and Docker administrators are outside this isolation guarantee. See [PostgreSQL row security](https://www.postgresql.org/docs/17/ddl-rowsecurity.html). Parameter binding, narrow privileges and server-side checks remain essential.

Request logs include a generated correlation ID, route template, status and duration. Credentials, cookies, session tokens, query strings, measurement values and raw URLs are omitted. Audit rows are restricted operational data. Malformed requests rejected before authorization appear in request telemetry without a domain access event. Scheduled retention, independent audit storage, enrollment, password recovery, MFA and external OIDC remain future work.

## Healthcare model and client integration

Each owner has 12 heart-rate observations, 12 daily step totals and six hemoglobin results. The [seed data](../backend/app/seed.py) assigns deterministic UUIDs and timestamps independently of the random credentials. The fields support future Observation mapping.

| Internal field group | Meaning |
| --- | --- |
| IDs | A composite foreign key ties owner, workspace and subject. Login identity and patient identity have distinct identifiers. The source namespace and record ID identify an external observation. |
| Measurement | A code system and code identify [heart rate](https://loinc.org/8867-4), [24-hour steps](https://loinc.org/41950-7) or [blood hemoglobin](https://loinc.org/718-7). Decimal values retain a unit and unit system. |
| Timing and provenance | Effective instant or interval, status, creation and update times, acquisition method, source system, source record ID and fixture version. Daily steps cover the 24 hours ending at the displayed observation time. |
| Presentation | The UI groups by code, unit, source and method. It plots up to 12 recent readings using elapsed time. A keyboard-accessible history lists the values. The detail dialog fetches the individual record again. |

The [generated types](../web/src/schema.d.ts) are checked against live OpenAPI. Under `/api/v1` the browser uses `GET /auth/challenge`, `POST /auth/login`, `GET /me`, `GET /measurements`, `GET /measurements/{record_id}` and `POST /auth/logout`. Queries accept category, code and limit 1–50. Continue in descending order with the last observed timestamp and UUID as `before` and `before_id`. The demo fetches the newest 50, which covers every seeded record, and expands history locally. Larger collections will need client-side cursor traversal.

Only final numeric records are served. These interfaces do not establish FHIR conformance, terminology validation, clinical accuracy or support for arbitrary source files. External interoperability and validation remain P5 work.

## Reproducible evidence

Run `py scripts/verify.py --cold` with Docker Desktop using Linux containers. [The verifier](../scripts/verify.py) isolates the database, ports and outage drill from the development stack. It runs the migration owner only for setup and constraint checks. API integration and direct RLS tests use the restricted role. The browser runner uses separate sessions. Inspect generated screenshots and browser XML under the ignored artifacts directory before sharing.

| Test or review | Observed result |
| --- | --- |
| [Combined T01/T02 transcript](evidence/phase-2/verification.txt) | Fresh schema, downgrade to base and reapplication to 0002 passed. All six original SQL denials passed. Readiness returned 503 in 3.33 seconds after database stop, liveness remained 200, and readiness returned 200 in 0.01 seconds on the first check after database health. Process start ticks stayed at 95165381. |
| [Backend report](evidence/phase-2/backend.txt) | 11 pytest checks passed, including 12 concurrent list requests, replay, expiry, input manipulation, scope reset and filtering. Application statement coverage was 88.33%. Seeding runs separately from coverage. This focused rerun includes the extra mismatched API/database identity assertion added after the cold build began. |
| [Constraints and audit](../backend/tests/constraints.py) | Ten invalid measurement updates rejected. Argon2id hashes and correlated audit outcomes verified. |
| [Client tests](../web/src/Workspace.test.tsx) and [status tests](../web/src/Status.test.tsx) | Six Vitest checks passed with 90.68% line coverage across the measured modules. Generated types, lint, formatting, strict types and production build passed. |
| [Playwright JUnit](evidence/phase-2/browser.xml) | Two Chromium journeys passed, including protected links, real API provenance comparisons, two isolated browser contexts, mobile width and logout. Browser shots show synthetic data only. |

The transcripts omit terminal control sequences and Docker progress. The initial browser login returned 403 because Vite rewrote the host. Preserving the original host fixed the mismatch without relaxing origin checks. A strict typing failure in the HTTPS guard was corrected before the successful cold run. Component testing also revealed a brittle accessible-name assertion, now backed by an explicit reading label.

Local verification covers Chromium, the inspected Windows host and Linux containers. The development configuration is private and uses local files for secrets. No hosted CI run, external security assessment, clinical deployment or public access was attempted. Reversing revision 0002 drops the demo tables. Only rehearse reversal on disposable data. Preserve a backup and use forward repair for persistent environments.

## Interview practice

| Level | Question | Simple answer |
| --- | --- | --- |
| Entry | Why check permissions after a successful login? | Login proves who I am. Permission checks decide which records I may see. |
| Entry | Why hash passwords? | The service can verify a password without keeping the original password in the account table. |
| Entry | What does provenance mean? | It tells me which system produced a result, how it was measured and which source record it came from. |
| Intermediate | What could go wrong with connection pooling? | A second request could inherit the first owner's identity. I set scope for one transaction and tested the same connection after commit and rollback. |
| Intermediate | Why test the API and RLS separately? | A correct database policy can hide a missing API filter. I tested raw SQL first and then gave the API a conflicting database scope to check its own filter. |
| Intermediate | Why use an opaque cookie? | The server can invalidate a session immediately by deleting its row. The cost is a database lookup on protected requests. |
| Intermediate | Why use local accounts here? | They make a controlled two-person demo easy to reproduce. A deployed product would need a separate identity lifecycle and a reviewed provider integration. |

See the [skills matrix](SKILLS_COVERAGE_MATRIX.md), [risk register](RISK_AND_SAFETY.md) and [acceptance decision](ACCEPTANCE_CRITERIA.md). Phase 3 has not started.
