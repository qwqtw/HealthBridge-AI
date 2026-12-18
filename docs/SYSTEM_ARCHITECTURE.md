# System architecture

**Design decision** — one repository, one Python application with module boundaries, one React client and a PostgreSQL database. Add a worker process from the same application when asynchronous work exists. The product remains useful without HAPI, inference, sharing or a cloud account. This topology limits deployment and distributed transaction work for a small team while allowing API and worker capacity to change separately.

The [requirements](PRODUCT_REQUIREMENTS.md) define the actors. [Data architecture](DATA_ARCHITECTURE.md) defines identifiers, ownership and exchange. [Technology decisions](TECH_STACK.md) explain alternatives.

## Runtime and trust boundaries

```mermaid
flowchart LR
    U["Consumer or granted reviewer"] -->|HTTPS| UI["React UI, same origin"]
    UI -->|Session and CSRF token| API["FastAPI and policy checks"]
    API -.->|Future OIDC| IDP["Identity provider"]
    API -->|Scoped transaction| DB[("PostgreSQL")]
    API -->|Rate counters only| REDIS[("Redis")]
    W["Python worker"] -->|Claim, lease, finish| DB
    W -->|Private validation| H["HAPI FHIR R4"]
    W -->|Bounded evidence| L["Local model process"]
    API --> O["Redacted telemetry"]
    W --> O
    E["Offline evaluation runner"] --> C[("Isolated synthetic corpus")]
    E -->|Same model interface| EL["Isolated evaluation model"]
```

The model interface is shared code. Evaluation runs use isolated instances, credentials and storage. Only the web origin and configured identity endpoints face the browser. In development Vite proxies the API. The release image serves the built client and API under one origin. No browser database, inference or HAPI credentials. In production-like staging require TLS at ingress and on managed service connections, private service routes and controlled outbound destinations.

## Reusable module contracts

Each proposed module exposes typed commands, queries or events through a small public Python interface. Inject I/O via adapters. Domain logic takes explicit inputs, a clock and versioned configuration. Other modules cannot mutate its tables. Use one transaction coordinator for synchronous cross-module writes. Avoid a shared ORM object graph.

| Module and owner | Public boundary | Independent proof or reuse |
| --- | --- | --- |
| M1 Integration | Import an approved source into a batch of validated observations or rejections. Emit `import.completed.v1` from P4. Own sources, batches, mappings and measurement revisions. | Run the same normalizer over CSV rows or mapped messages with a fixture store. |
| M2 Personal product | Authorize workspace operations, query the timeline through M1, manage grants, tasks view and owner export. Own workspaces, membership and sharing. | Render the UI against an OpenAPI contract. Exercise policy separately with two identities. |
| M3 Analytics | Consume a point-in-time observation projection. Return a versioned descriptive summary or offline study artifact. | Replay a frozen cohort without HTTP, workflow or model service. |
| M4 Documents | Extract spans, retrieve allowed passages and propose grounded drafts. Own documents, passages and draft versions. | Run extraction and search on an isolated report bundle with generation off. |
| M5 Automation | Accept a typed event and rule version, maintain runs, attempts, reviews and effect keys. Invoke registered actions through module commands. | Replay an import event using a test clock and recording action adapter. |
| M6 Evaluation | Take a corpus manifest, candidate adapter and score policy. Produce case results, aggregate metrics and a release decision. | Compare a deterministic baseline and a real model with the same scorer, outside user storage. |
| M7 Exchange | Parse the accepted HL7 and FHIR subset into M1 inputs. Build and validate export bundles from authorized projections. Own exchange receipts and validation outcomes. | Round-trip a synthetic report through a private HAPI instance with no UI. |
| M8 Platform | Supply identity, transaction context, audit, configuration, health probes, rate limits, telemetry, deployment and recovery. | Smoke-test dependencies, policy boundaries and recovery independently of clinical features. |

Begin with `backend/` for the Python project and tests, `web/` for the client, `infra/` for deployment, `fixtures/` for approved examples and `evals/` for offline studies. Create directories only with working deliverables. Keep shared code limited to identifiers, clocks, errors, transaction handling and event envelopes. Enforce allowed imports in CI as boundaries appear. Split a service only after evidence of independent scaling, ownership, dependency isolation or security needs.

## Request, access and consistency model

- In P1 expose only `GET /health/live` for process health and `GET /health/ready` for a bounded runtime database query and compatible migration revision. Return minimal status. Do not use a database failure to force a process restart.
- From P2 use versioned JSON under `/api/v1` with an OpenAPI-derived TypeScript client. Stable cursor order uses observation time plus ID. Validate ranges and page limits. Invalid fields yield safe errors with a reason code and correlation ID. Use 401 for no session, 404 for inaccessible objects, 409 for conflicting reuse or stale version, 422 for invalid input and 503 for unavailable required services.
- In P2 local Argon2id verification and PostgreSQL sessions implement the [workspace trust boundary](PHASE_2.md). The developer status screen now lives at `/status`.
- For a future identity provider, terminate OIDC authorization code with PKCE at the backend. Validate issuer, audience, signature, time, nonce, state and exact redirect. Bind issuer plus subject to a local actor. Rotate opaque sessions after sign-in, expire them server-side and invalidate on logout. Cookies use HttpOnly, Secure and SameSite. Require origin checks and anti-CSRF tokens for mutations. Keep bearer tokens outside browser storage.
- M2 resolves the resource and permission for the authenticated actor. M8 sets transaction-local workspace and actor context. Enforce application permissions plus database policies. A workspace ID in a path or event is a lookup hint only. Recheck access on retries, retrieval, draft display and downloads. Serialize revocation and protected writes against the same grant version.
- A synchronous mutation, its audit entry and any required outbox event commit together. Store idempotency keys scoped to actor, workspace and operation, with a request digest. Replay identical submissions, reject changed bodies and enforce source uniqueness independently. For asynchronous submissions return 202 and an authorized status location after commit. Never treat acceptance as completion.
- P3 handles bounded CSV synchronously. P4 adds outbox delivery. P5 exchange and P8 generation use worker jobs, outside database locks. Critical services enforce timeouts and bounded concurrency. Admission controls reject excess work. Check dependency health only for the affected route.

## Workflow engine

A reviewed configuration contains a stable rule ID, immutable version, event type, allowed field comparisons, ordered actions, limits and review policy. Validate types and permissions at registration. Allow equality, membership and bounded numeric comparisons. No user scripts, recursive triggers, arbitrary URLs, model-authored rules or clinical thresholds. A rule change affects future events only.

| Event | Condition | Actions and outcomes |
| --- | --- | --- |
| `import.completed.v1` | `quarantined_count > 0` | Create one owner review. Acknowledge records an inspection and completes. Dismiss closes without altering data. |
| `import.completed.v1` | `quarantined_count = 0` | Create one in-app receipt for the batch. No external notifications. |
| `document.draft_ready.v1` | Current candidate is allowed and evidence is current | Ask the owner to save or reject a labeled draft. Approval saves an annotation only. No observation edits or external actions. |

Set an explicit deadline per action, a shorter I/O timeout and a maximum run age. A worker may renew only its own unexpired lease within that deadline. A timeout with an uncertain external effect requires reconciliation before retry. P4 tests must include concurrent claims, timeout during commit, process death before and after the effect and repeated replay under the same idempotency key.

1. Append an outbox record containing event ID, schema version, workspace, resource ID and revision, counts, occurrence time, correlation ID and rule-set revision. Do not include a report body. A dispatcher claims a bounded batch with [PostgreSQL row locks and SKIP LOCKED](https://www.postgresql.org/docs/17/sql-select.html) and atomically records matching runs plus delivery status. A unique event, rule and version key prevents duplicate runs. Record a reason for no match.
2. A worker claims a due step in a short transaction. Increment the attempt and fencing token, commit a lease and release locks before slow work. A restricted claim interface exposes opaque job metadata only. Rehydrate the authorized resource under scoped policy. Recheck the lease token, source version and permission on completion. Expired leases become eligible for recovery. Reject late completions.
3. Run states are `queued → running → succeeded`, with branches to `waiting_review`, `retry_wait`, `failed` or `cancelled`. A due retry or approved review returns to `queued`. A rejection, expiry or revocation cancels remaining work. Use a version check to accept one decision. Never hold a worker while waiting for a person.
4. Retry timeouts, temporary unavailability and throttling with jittered exponential delay, honoring bounded server retry hints. Start with three total attempts per step, 5 s base and 60 s cap. Invalid content fails immediately. Exhaustion records a sanitized failure, visible in a restricted failed-run queue. A recovery operator may request an audited replay after correction, linked to the old run. Preserve the logical effect key.
5. Commit a local effect and unique key (`workspace, event, rule version, step`) with step completion. A worker crash may repeat computation. A repeated effect must converge. If an external effect is ever added, require recipient deduplication or reconciliation before replay. Delivery is at least once.

## Operations and failure containment

| Failure | User impact and response | Signal or recovery proof |
| --- | --- | --- |
| Database unavailable | Fail readiness and protected operations closed. Keep liveness independent. Retry connections with bounds. | Probe failures, error ratio, recovery without process churn |
| Worker dies or backlog grows | Existing data remains readable. Expose pending state, reclaim leases and reconcile stale jobs. | Oldest due age, expired leases, duplicate-effect count |
| Redis unavailable | Pause rate-limited expensive submissions. Keep authenticated reads and durable work available. | Separate 503 reason and restoration test |
| HAPI or inference unavailable | Exchange stays unverified or failed. Suppress generation and keep source evidence accessible. | Validator timeouts, abstention reasons, dependency recovery |
| Suspect release or data corruption | Disable affected capability, stop writes if necessary, capture audit evidence and roll back or restore into isolation. | Revision IDs, timed drill and reconciliation report |

Collect structured logs, traces and metrics through OpenTelemetry. Use route templates, latency buckets, dependency status and low-cardinality error classes. Keep audit separate. Start with alerts for failed readiness over 2 minutes, oldest due work over 5 minutes, or 5xx above 2% over 5 minutes with at least 100 requests. A privacy or safety violation immediately disables the affected path regardless of traffic. Tune only from recorded data.

## Deployment path

Build Python and client from locks, scan and publish immutable images to a private registry. Use federated CI identity, environment approval and infrastructure as code. In private Azure staging, deploy the web app and a no-ingress worker with at least one active replica for polling. Use managed PostgreSQL and Redis, a configured OIDC issuer, managed secrets and private networking. Keep HAPI and model dependencies isolated and enabled only where their capabilities are tested. Run additive migrations once as a job. Smoke-test a new revision before shifting traffic. Drain incompatible workers and retain old event readers until queues empty. Remove obsolete columns in a later release.

Rollback moves traffic and worker images to the compatible revision. Destructive schema or data damage requires a rehearsed restore or forward repair. Restore to a new database, reconcile deletion records, invalidate all restored sessions and sharing grants, rebuild derived indexes and reconcile effects before resuming workers. Owners must explicitly grant any access again. The [test strategy](TEST_STRATEGY.md) defines what a timed recovery must prove. No availability, cost or recovery result has been measured.
