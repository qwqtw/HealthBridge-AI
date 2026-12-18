# Development roadmap

**Phase 1 passed local verification.** See the [walkthrough and evidence](PHASE_1.md). Hosted CI is unverified. P2 introduces the [secure local workspace](PHASE_2.md). P3–P10 are planned only. Each phase has an independent test entry point, expected result and evidence package. Reuse earlier verified contracts and run only the services needed for the current test.

## Order and checkpoints

```text
P0 design → P1 foundation → P2 protected workspace → P3 consumer records
                                                      ├─ P4 workflows → P5 exchange
                                                      ├─ P6 analytics
                                                      └─ P7 document baseline
P4 + P7 → P8 evaluated document assistant
P3 + P5 → P9 professional review (optional)
P5 + P6 + P8 → P10 private staging and recovery
```

P2 demonstrates 30 protected readings per synthetic account. P3 completes the consumer import journey. P4–P8 build the eight-module portfolio. P9 can be omitted without blocking P10. P10 must also test P9 if sharing is enabled. Each phase inherits relevant earlier regression gates. Record the commit, versions, commands, actual results and limitations required by [acceptance criteria](ACCEPTANCE_CRITERIA.md). Close a phase only when all its mandatory gates pass.

## P0 — Blueprint and readiness

- **Deliverables.** Root contributor guidance and nine linked design documents, including a dated Windows inventory and critical design review.
- **Dependencies.** Product brief, repository inspection and public primary sources.
- **Technical concepts.** Intended use, modular boundaries, risk-based verification, evidence traceability and dependency selection.
- **Verification.** Inventory files and local links. Trace R01–R10 to modules, phases and tests. Challenge unsafe, overcomplicated or untestable decisions. Check the Git change set for feature code.
- **Acceptance.** AC-00. Distinguish measured environment facts, design proposals, unverified dependencies and unresolved questions.
- **Completion.** Hand over the reviewed blueprint with no application scaffold, installations or benchmark claims. An identified workstation gap does not invalidate the design review.

## P1 — Reproducible full-stack foundation

**Local checkpoint · 17 December 2026.** The [cold T01 run](evidence/phase-1-t01.txt) passed against code commit `bb8c43a`. A separate browser check verified the status page and API docs. No changes were pushed. Retain the Windows servicing issue and the first hosted CI run as open follow-ups.

- **Deliverables.** React and TypeScript status screen with a Node 24 lockfile, structured logs, safe API errors, OpenAPI, Python 3.13 project and uv lock, typed configuration with safe example values, FastAPI liveness and readiness probes, Dockerfile, Compose API and PostgreSQL 17, initial schema and restricted runtime role, Alembic migrations, lint, types, pytest and GitHub Actions. Document clean PowerShell setup and teardown for a disposable database.
- **Dependencies.** P0 and a running Linux container engine locally or in CI. Report the [Windows servicing status](TECH_STACK.md) separately from execution on the inspected machine.
- **Technical concepts.** Reproducible builds, least privilege, database lifecycle, bounded health probes, CI and failure isolation.
- **Verification.** T01 on a clean runner. Build from locks, migrate an empty database, verify the migration version and actual runtime query, rerun migrations, interrupt PostgreSQL and bring it back. Prove the runtime role cannot change schema. Run the same sequence on the target workstation when ready.
- **Acceptance.** AC-01. Liveness stays healthy while database readiness changes from 200 to 503 and back to 200 without manual API restart. No credentials in output.
- **Completion.** Archive the clean build and recovery results, workflow validation and hosted execution status. Track Windows reproduction independently if only CI is available. No users, health records, Redis, HAPI, worker, model or cloud resources in this phase.

## P2 — Protected personal workspace

**Local checkpoint · 17 December 2026.** [AC-02 evidence](PHASE_2.md) records the passing cold-build and focused security checks for `0df5088`. Phase 3 awaits approval. No upload, ETL or new clinical workflow was added.

- **Deliverables.** React and TypeScript client, same-origin API client, local Argon2id authentication, two synthetic owners, session lifecycle, read-only laboratory, vital-sign and wearable series and source detail, access policy, forced row security and minimal audit trail.
- **Dependencies.** P1, Node 24, local account secrets, PostgreSQL and pinned Chromium tests. External OIDC remains deferred.
- **Technical concepts.** Password hashing, role and owner checks, session and CSRF protection, scoped database transactions, accessible navigation and typed API contracts.
- **Verification.** T02 and the sign-in portion of T04. Read the seeded measurement in the browser and confirm its source. Authenticate both users, swap IDs, reuse pooled connections after failures, submit an invalid CSRF token, expire a session and sign out.
- **Acceptance.** AC-02. Both owners can use their own space. Every unauthorized probe fails without disclosing another owner's data.
- **Completion.** Retain the policy matrix, correlated audit assertions and browser results without disclosing tokens. Session and permission checks are reusable by subsequent modules.

## P3 — First end-to-end consumer record

- **Deliverables.** Approved CSV catalog and generator, source registry, transactional ingestion and quarantine, versioned observations, timeline, accessible table, filters, source detail, JSON export and workspace deletion.
- **Dependencies.** P2 and a reviewed [measurement contract](DATA_ARCHITECTURE.md). No broker, standards server or AI dependency.
- **Technical concepts.** Provenance, dimensional conversion, idempotency, revision control, data quality, privacy lifecycle and full-stack testing.
- **Verification.** T03, T04 and T09. Import the mixed control file, repeat it, apply linked correction and withdrawal fixtures, compare chart with table, inspect export, switch owners and request deletion.
- **Acceptance.** AC-03. All rows reconcile, conflicts stay out of the timeline and exported data matches the authorized history. Deleted content becomes inaccessible.
- **Completion.** Save the reconciled row manifest, two-owner browser journey and purge evidence. Demonstrate the product without a professional account.

## P4 — Durable workflow automation

- **Deliverables.** Transactional outbox, rule validator and version history, job worker, leases, retry and failed-run handling, owner review inbox, effect receipts, authorized replay and Redis admission counters. Implement both import rules in [system architecture](SYSTEM_ARCHITECTURE.md).
- **Dependencies.** P3 batch and identity contracts. A disposable Redis instance joins integration tests.
- **Technical concepts.** At-least-once delivery, idempotent effects, state transitions, concurrency, retry classification and human review.
- **Verification.** T05. Replay clean and quarantined batches. Kill a worker mid-step, race two decisions, change a rule while a run waits, exhaust retries, replay and interrupt Redis.
- **Acceptance.** AC-04. Old runs retain their rule version, unresolved data never becomes accepted through review, and each expected effect appears once.
- **Completion.** Retain transition traces, retry timings, crash evidence and a replay procedure. New rules use validated configuration without modifying the scheduler.

## P5 — Standards-based laboratory exchange

- **Deliverables.** R4 collection import and export, scoped HL7 v2.5.1 ORU adapter, versioned mapping table, private HAPI validation, round-trip oracle and explicit unsupported-case report.
- **Dependencies.** P4 worker and P3 normalization. Obtain the applicable standard edition and confirm parser, validator, package and terminology versions.
- **Technical concepts.** Resource references, business identifiers, message structure, coded quantities, profile limits and semantic equivalence.
- **Verification.** T06 plus T03 regression. Run an independent fixture pack through both adapters. Compare linked results and source quantities. Inject an invalid reference, conflicting message ID, invalid unit, error in a successful HTTP response and validator outage.
- **Acceptance.** AC-05. Only supported validated exchanges enter the record or leave as FHIR. Ambiguities and unavailable validation cannot be described as success.
- **Completion.** Publish the capability snapshot, versioned field map, rejection matrix and actual validator evidence with a narrow conformance statement.

## P6 — Biomedical analysis and reproducible ML

- **Deliverables.** Versioned descriptive series, cohort generator, eligibility report, immutable subject and time splits, baseline and ridge pipeline, uncertainty analysis and study report.
- **Dependencies.** P3 canonical projections. Execute offline without HAPI or a workflow worker.
- **Technical concepts.** Sampling bias, specimen and method comparability, temporal leakage, feature engineering, baseline selection and paired error analysis.
- **Verification.** T07. Check a hand-computed series, inject a future correction, rebuild from a seed and compare a second run and a shifted sampling scenario.
- **Acceptance.** AC-06. Held-out labels never enter training or features. The report includes exclusions, errors and intervals even when the model loses.
- **Completion.** Archive the reproducible study and limitations. Only descriptive summaries are available to consumers.

## P7 — Document extraction and benchmark baseline

- **Deliverables.** Versioned plain-text reports, span extraction with negation and time, authorized lexical retrieval, deterministic answer baseline, annotation guide, split manifests, independent scorer tests and release policy.
- **Dependencies.** P3 authorization and source contracts. No generative model required.
- **Technical concepts.** Clinical NLP, evidence offsets, relevance ranking, gold labels, negative controls and reproducibility.
- **Verification.** T08 baseline and T02 isolation. Check spans against source text, deny a second workspace, mutate an answer and citation, rerun baseline on development data and seal the test set before candidate comparison.
- **Acceptance.** AC-07. Broken examples fail scoring, independent evidence links resolve, partition checks pass and release thresholds are fixed before P8.
- **Completion.** Save the development scorecard, frozen corpus hashes and annotation provenance. Keep test labels out of tuning and record any outstanding second review.

## P8 — Evaluated retrieval-augmented generation

- **Deliverables.** Local model adapter, bounded retrieval and generation, deterministic checks, citation and abstention UI, draft review rule, server-side release switch, raw and guarded comparison and release decision.
- **Dependencies.** P4 review engine and P7 frozen benchmark. Approved weight license, pinned artifacts and a measured resource budget.
- **Technical concepts.** Retrieval-augmented generation, structured output, prompt injection defenses, paired comparisons and safe degradation.
- **Verification.** T08 full suite and T05 review regression. Run the actual candidate and baseline twice, simulate unavailable inference, revoke evidence and test save versus reject with approved synthetic examples in isolation.
- **Acceptance.** AC-08. Complete the measured comparison, enforce the decision automatically and prove that an unauthorized or failing configuration cannot surface a draft.
- **Completion.** Publish results and a documented enable or hold decision. An adverse outcome closes the experiment with generation off. Missing real inference or unexecuted scoring leaves the experiment incomplete.

## P9 — Optional professional review

- **Deliverables.** Owner-controlled report grants, read-only shared projection, separate attributed review notes, expiry, revocation and access history.
- **Dependencies.** P3 ownership and P5 linked reports. Explicit selection of the optional extension.
- **Technical concepts.** Delegation, version-scoped access, revocation races and audit accountability.
- **Verification.** T02, T04 and T09. Grant one report, request another, expire or revoke during access, change a source revision and use a stale link.
- **Acceptance.** AC-09. No directory, unrelated history, export, re-sharing or measurement write authority is granted.
- **Completion.** Retain grant and denial traces, or explicitly record this phase as omitted and keep all professional routes unavailable.

## P10 — Private staging, resilience and portfolio release

- **Deliverables.** Infrastructure as code, private deployment pipeline, scans, telemetry and alerts, backup and restore runbook, rollback procedure, load report and evidence index.
- **Dependencies.** P5, P6 and P8 decisions, P9 if enabled, and approved staging budget, region, audience and credentials. A held model must remain off.
- **Technical concepts.** Federated deployment, traffic shifting, migration compatibility, observability, performance testing and disaster recovery.
- **Verification.** T10 and all enabled critical journeys. Deploy by digest, trigger backlog and outage alerts, roll back a bad revision and restore a separate database containing a prior deletion marker.
- **Acceptance.** AC-10. Meet the declared workload and recovery targets and reconcile access, deletions and effects before reopening.
- **Completion.** Archive measured staging evidence, known limits, cost and teardown record. Without an authorized cloud exercise report local readiness separately and leave cloud acceptance open.
