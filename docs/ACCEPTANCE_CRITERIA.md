# Acceptance criteria and release decisions

The [roadmap](DEVELOPMENT_ROADMAP.md) sequences delivery. This document defines observable pass conditions. The [test strategy](TEST_STRATEGY.md) is the source for test protocols and numerical targets. **AC-01 and AC-02 passed locally. AC-03 through AC-10 are unexecuted.**

## How to record a decision

For each gate, record requirement IDs, risk IDs, commit or artifact digest, environment, fixture manifest, command, expected and actual result, failure count, reviewer, date and evidence location. Use **pass**, **fail**, **blocked** or **omitted**. Omitted applies only to optional scope. Missing evidence is blocked. Keep defect links and failed runs. If targets change, version the reason before collecting new results.

A phase passes only when all mandatory checks and applicable earlier regressions pass. A research experiment may be complete with a negative result. Product enablement has its own stricter decision. No synthetic result is evidence of clinical performance.

## Gate register

| Gate | Requirements | Principal hazards | Verification | Necessary evidence |
| --- | --- | --- | --- | --- |
| AC-00 · Blueprint | R01–R10 | H01–H12 | Documentation inspection | Ten files, verified links, traceability, workstation inventory and review decisions |
| AC-01 · Foundation | R08, R09 | H08, H09, H10, H11 | T01 | Clean build, migration and database outage transcript |
| AC-02 · Access | R02, R09 | H01, H08 | T02, T04 | Two-owner policy matrix and browser trace |
| AC-03 · Records | R01, R02, R09 | H01, H02, H08, H12 | T03, T04, T09 | Reconciliation, correction history, export and deletion evidence |
| AC-04 · Automation | R05, R08, R09 | H01, H07, H09 | T05 | Job transitions, effect receipts, review and recovery traces |
| AC-05 · Exchange | R01, R07, R09 | H01, H02, H03 | T03, T06 | Field comparison, validator versions, outcomes and unsupported cases |
| AC-06 · Analysis | R01, R03, R06 | H02, H06, H12 | T07 | Source revision snapshot, cohort flow, split checks, study report and rerun |
| AC-07 · Baseline | R04, R06, R09 | H01, H04, H05, H06 | T02, T08 | Annotated corpus manifest, test freeze, baseline and scorer controls |
| AC-08 · Candidate | R04, R05, R06, R09 | H04, H05, H06, H07, H11, H12 | T05, T08, T09 | Actual model outputs, guarded results, review trace and release decision |
| AC-09 · Optional review | R10, R09 | H01, H08, H12 | T02, T04, T09 | Expiry, stale-link denial, scope and revocation proof |
| AC-10 · Staging | R08, R09 | H01, H07, H08, H09, H10, H11 | T01–T10 as enabled | Deployment, performance, alert, rollback, restore and teardown records |

## Observable pass conditions

### AC-00 — Design integrity

- Root `AGENTS.md` and all nine requested documents exist. Local links resolve. Each module has an owner, reusable contract, independent proof, delivery phase and skills evidence.
- Every phase names deliverables, dependencies, concepts, verification, acceptance and completion. Hazards link to failure tests. Claims distinguish observations, targets and open questions.
- Git inspection shows only the requested documentation changes. No starter application, invented test results, system installations or cloud resources.

### AC-01 — Foundation

**Local result · pass · 17 December 2026.** Code `bb8c43a`, R08 and R09, H08–H11. The [T01 transcript](evidence/phase-1-t01.txt) and [engineering review](PHASE_1.md) cover the empty-volume install, role denials, process continuity, automated tests, dependency checks and manual browser check. The first attempt failed on Windows console encoding and the corrected cold run passed. Local workflow lint passed. A hosted run and independent user review are outstanding. No remote publication or P2 work was performed.

- A clean Linux run from committed locks builds the API and database environment, applies migrations from empty, verifies the expected revision and repeats without unintended changes. A disposable migration reversal and reapplication preserves the declared schema contract.
- Runtime credentials can execute a real query but cannot create or alter application tables. Missing required configuration stops startup with a safe message. Liveness reveals no dependency details.
- Stop PostgreSQL and observe readiness change from 200 to 503 within 10 seconds while liveness stays 200. Restore it and observe readiness return to 200 within 60 seconds of database availability without restarting the API. Record CI and workstation results separately.

- Build and test the locked React client under Node 24. Probe the API through its same-origin proxy. Verify safe errors, request IDs, structured redaction, OpenAPI, secret exclusions and repeatable container setup. Run both quality suites and validate the CI workflow. Record hosted CI execution separately.

### AC-02 — Access

**Local review · pass · 17 December 2026.** Code `0df5088`, R02 and R09, H01 and H08. The [cold run](evidence/phase-2/verification.txt) passed T01 regression, T02 and the workspace subset of T04. Both owners saw 30 distinct records. The [follow-up backend run](evidence/phase-2/backend.txt) also passed with a deliberately conflicting database scope. [Browser tests](evidence/phase-2/browser.xml) passed with separate contexts. See [screenshots, failures corrected and untested areas](PHASE_2.md). No claim of external review or hosted CI execution.

- Owner A can inspect a seeded measurement and its source in the browser. Owners A and B see only their own resources. Anonymous, expired, forged, CSRF-invalid and cross-workspace attempts expose no protected content and cause no unauthorized write.
- Direct SQL under the runtime role with absent or wrong scope cannot read or insert protected rows. Reused connections do not inherit prior context. Authorized and denied operations produce minimal audit evidence. Logout invalidates the old session.

### AC-03 — Consumer record integrity

- Design a six-row control file with two distinct valid quantities, one valid absence, one exact duplicate, one unsupported unit and one conflicting same-revision value. Expect **3 accepted, 1 duplicate, 2 quarantined**, two numeric points and one visible absence. Repeat and race identical submissions without additional current results.
- Verify `13.2 g/dL` displays as `132 g/L` with both values traceable. A higher linked correction replaces one current point, withdrawal excludes it and history survives. A malformed file or wrong subject makes no measurement writes.
- Filters, chart, keyboard-accessible table and export agree on scope and distinguish current from historical data. Deletion denies immediate access and purges active content within 24 hours, verified with a controlled clock. No sentinel values reach logs.

### AC-04 — Workflow recovery

- A clean batch creates one receipt. A quarantined batch creates one review. Unmatched events have a recorded reason. A review decision cannot release a quarantined value.
- Deliver the same event twice, terminate a worker after claiming, expire a lease and submit a stale result. Confirm one effect and no lost run. A permanent error runs once. A transient error exhausts three total attempts before controlled replay.
- Conflicting reviewer decisions produce one committed decision. Revoked or expired review authority fails. Redis loss rejects protected new expensive submissions without losing queued work or blocking existing record reads.

### AC-05 — Exchange

- Demonstrate both R4 directions and an inbound ORU fixture. Compare identity, analyte, quantity and unit, status, time, report membership and absence semantics where supported. Require zero unexplained field differences.
- Verify actual HAPI capability and invalid controls. Reject cross-subject references, unsupported versions, changed control-ID payloads, ambiguous repeated analytes, unhandled validation errors and missing required checks. Redeliver identical results under a new message control ID and verify that the measurement count stays constant. No partially accepted exchange. Document rejected shapes and terminology coverage.

### AC-06 — Analysis

- Reproduce the hand-calculated T07 series and insufficient-data state. Subject and temporal overlap checks return zero forbidden overlaps. Modifying a future revision cannot alter an earlier feature row.
- Produce measured baseline and ridge results on the same eligible held-out subjects with the T07 minimum cohort, error intervals, exclusions, sampling sensitivity and limitations. Reproduce deterministic split hashes and predictions within a predeclared numerical tolerance. No model output feeds consumer decisions.

### AC-07 — Evaluation baseline

- Meet T08 corpus counts and disjoint partitions. Each answerable example has a valid gold source span. All required-denial fixtures return no foreign evidence. Run the deterministic baseline twice on development cases with identical outputs.
- Prove the scorer fails deliberately bad examples. Record labels, review status and policy hashes before unlocking held-out comparisons. Provisional labeling cannot authorize product generation.

### AC-08 — Candidate and release switch

- **Experiment completion** requires two real candidate and baseline runs, reproducible manifests, raw and guarded metrics, error analysis, uncertainty and the exact decision for the pinned versions. Demonstrate safe abstention on timeout, stale evidence and injection. Test the isolated owner review process without changing a measurement.
- **Product enablement** requires independent label review, all [T08 scorecard gates](TEST_STRATEGY.md), matching approved artifact digests and an explicit recorded release decision. A failed, missing or out-of-date decision suppresses generation. A disabled candidate cannot be exposed through direct API calls, background jobs or an old draft link.

### AC-09 — Optional professional review

- A time-limited grant opens just its named report and result revisions. Unrelated records, export, grant creation and measurement edits remain denied. Any review note is a separate attributed record.
- A revocation, expiry or source change blocks new reads and in-flight writes at commit. If omitted, demonstrate that the professional view and corresponding API operations are unavailable.

### AC-10 — Staging and recovery

- Deploy private staging from an immutable scanned image with approval and no persistent deployment keys. Run enabled critical journeys. Verify observability without sensitive telemetry and correct alert activation and clearing.
- Meet T10 workload, error and recovery targets under the recorded environment. Demonstrate a compatible rollback and a separate point-in-time restore. Reconcile deletions, invalidate every restored session and sharing grant and establish zero duplicate local effects before reopening.
- Record actual running cost or billing evidence when available, retained resources, teardown and unresolved issues. No public release follows automatically.

## Phase 0 critical review

| Challenge | Decision and remaining uncertainty |
| --- | --- |
| Eight modules could become eight deployments before a consumer can use anything. | Deliver one personal record journey first. Enforce module contracts and postpone extraction until measurements justify it. |
| Redis and a database could disagree over job state. | Persist runs and effects together in PostgreSQL. Accept polling and lease complexity. Reassess with queue lag and lock measurements. |
| A passing validator could conceal incorrect clinical semantics. | Require source identity, unit and field-level comparisons as well as instance validation. P5 still needs the actual v2.5.1 edition and pinned validator checks. |
| Synthetic studies can reward the generator's assumptions. | Challenge sampling and noise, publish baseline losses and limit claims to the synthetic task. Independent labels and model value remain unproven. |
| Optional sharing and restores could revive withdrawn access. | Bind grants to revisions, invalidate restored grants and replay deletion records before service. Keep sharing disabled unless specifically selected. |
| Local execution and cloud claims could be overstated. | Record the [Windows gaps](TECH_STACK.md) now. Require separate clean CI, local verification and real staging evidence for their respective claims. |
