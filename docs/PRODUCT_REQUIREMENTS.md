# Product requirements

**Phase 0 · Design baseline · 17 December 2026**

HealthBridge AI is designed to help a person organize measurements, check where a result came from and inspect evidence in a report. The first demonstration follows a synthetic consumer from a file import to a traceable timeline, then adds automation, exchange and evaluated document assistance. A small product team should be able to run the core locally without a hospital, an electronic medical record system, a cloud account or a professional user.

## Product boundaries

The demonstration uses simulated people and records. The consumer selects approved examples, including deliberately flawed ones. There is no free-form health-data intake in the hosted demo. Use synthetic credentials and fixed example questions there. Show a persistent synthetic-data notice and clear unavailable, excluded and pending states. No real-world care delivery, diagnosis, risk triage, emergency monitoring, prescribing, medication adjustment, claims processing or EHR write-back. No claim of safety for clinical deployment.

| Actor | Goal | Authority |
| --- | --- | --- |
| Consumer (owner) | Understand their records and data quality | Own one personal workspace, inspect sources, request export or deletion, review tasks and control optional sharing |
| Professional reviewer (optional) | Check a specific shared report for transcription issues | Time-limited read of the named report and explicitly shared result versions, plus a separate review note if granted |
| Product operator | Diagnose failures and recover service | Operational metadata and restricted recovery procedures. No routine content browsing or right to grant self-access |
| Evaluator | Reproduce an experiment | Isolated approved benchmark corpus and reports. No access to live workspaces |

## Independent product configurations

- A personal lab tracker uses M1, M2 and M8. It can add M3 summaries without running document inference or a standards server.
- A report organizer can use M2, M4 and M8 with its own approved text catalog and no lab feed. M6 supplies offline evidence before enabling generated answers. Saving drafts adds the M5 review flow.
- A team with an existing consumer interface can reuse M7 and M1 against a scoped storage adapter and M8 access controls. It need not adopt the React client or professional view.

These configurations share contracts and a codebase. They do not require separate deployments or product forks.

## Earliest demonstration

P1 connects the React status screen through the API to a migrated database. P2 pairs identity and isolation with longitudinal lab, vital-sign and wearable series and their sources, exercised from browser to database. P3 adds import and the full history journey. Keep P2 small enough to demonstrate the product before building automation or inference.

## A demonstrable journey

1. Sign in as synthetic owner A and choose a sample lab file. See accepted, repeated and quarantined rows with reason codes. Repeating the import leaves the timeline unchanged.
2. Inspect a hemoglobin series in a table and chart. Open a point to compare the supplied value, unit, collection time, source status and normalized value. A correction supersedes the old point without erasing its history.
3. Open a task raised by a file with unresolved rows. Review the reason, acknowledge it or dismiss it. Neither decision certifies a result. A clean file produces an in-app receipt through the same engine.
4. Inspect the same type of result arriving through a standards adapter. Export supported records and follow a report link back to each source measurement. A failed validation gives an explanation.
5. Ask a permitted factual question about a synthetic report. Inspect its quoted evidence and reject an incorrect draft. An unsupported question receives an abstention. With generation off, source browsing and extraction remain useful.
6. Optionally share one report with reviewer B, revoke access, then verify that a stale link fails. All core journeys also work with sharing disabled.

## Requirements and release boundaries

The IDs below are stable. A feature becomes demonstrable only after its [acceptance gates](ACCEPTANCE_CRITERIA.md) pass. M1–M8 are reusable modules, distinct from delivery phases.

| ID | Module and required outcome | First proof |
| --- | --- | --- |
| R01 | **M1 Integration and ETL.** Register permitted sources, validate file and row contracts, normalize units and times, reconcile duplicates and corrections, classify failures and retain lineage. | P3 mixed-file reconciliation |
| R02 | **M2 Personal product.** Provide authenticated responsive timeline, accessible table alternative, date filters, detail, correction history, personal export and deletion. Distinguish no data, missing data, errors and in-progress actions. | P2 identity, P3 complete journey |
| R03 | **M3 Biomedical analytics.** Use measurement-agnostic analytics for laboratory, vital-sign and wearable series. Show comparable serial measurements, gaps, sample counts and descriptive change. In an offline study compare next-measurement estimation with a simple baseline, including sampling bias and uncertainty. | P6 study and consumer summary |
| R04 | **M4 Document intelligence.** Process approved text reports, recognize negation and historical mentions, return source-linked fields, retrieve authorized evidence and evaluate a local generator for bounded factual answers. | P7 baseline, P8 candidate |
| R05 | **M5 Workflow automation.** Version event rules, evaluate typed conditions, run durable asynchronous steps, retry transient failures, expose state, wait for an authorized human and support controlled replay. | P4 two configurations, P8 draft review |
| R06 | **M6 Evaluation and safety.** Version examples and gold labels, freeze splits and scoring rules, compare baselines with candidates, run adversarial tests and enforce release decisions independently of the model. | P6 study controls, P7 harness, P8 decision |
| R07 | **M7 Interoperability.** Support a documented FHIR R4 lab subset in both directions and a constrained inbound HL7 v2.5.1 ORU message. Prove semantics and rejection paths with pinned validators and fixtures. | P5 exchange suite |
| R08 | **M8 Engineering.** Supply repeatable local setup, CI, dependency control, telemetry, deployment, outage tests, rollback and timed restoration. | P1 foundation through P10 release |
| R09 | **Cross-cutting privacy.** Enforce ownership, least privilege, auditability, bounded retention, deletion and isolation across all modules including workers and retrieval. | P2 policy, extended every phase |
| R10 | **Optional M2 professional view.** Allow narrowly scoped expiring grants, explicit revocation and attributable review notes. No global patient directory, bulk access or independent decision authority. | P9 only |

### Quality goals

- **Correctness** means every input has an accounted outcome, every displayed measurement has a source and repeated work has one intended effect.
- **Accessibility** means a keyboard user can operate the main journeys, read values without a chart and recover from validation errors. Check focus, labels, status announcements and contrast against selected [WCAG 2.2 criteria](https://www.w3.org/TR/WCAG22/). A scan alone cannot establish conformance.
- **Safety** means users can distinguish source, calculation, draft and abstention. A failed model, validator or optional module must leave existing authorized records readable.
- **Quality evidence** includes negative controls, latency distributions under a declared load, recovery timings and confidence intervals. [Test strategy](TEST_STRATEGY.md) defines the experiments. Targets are provisional engineering decisions, with no measured results in Phase 0.

## Phase 2 traceability

| Requirement | Implemented boundary | Failure checks and job evidence |
| --- | --- | --- |
| R02 · M2 | [Owner dashboard](../web/src/Workspace.tsx) and [measurement API](../backend/app/workspace.py) for 30 readings per synthetic owner | H01, H02, H12 · AC-02 · T02 and T04 · [Chromium journeys](../e2e/workspace.spec.ts) |
| R09 · M2, M8 | [Authentication and audit](../backend/app/auth.py), [row policies](../backend/migrations/versions/0002_workspace.py) | H01, H08 · AC-02 · T02 · [session, permission and pool tests](../backend/tests/test_workspace.py) |
| R08 · M8 | [Combined verification](../scripts/verify.py) keeps all foundation checks and adds browser and database assertions | H09–H11 · AC-01 and AC-02 · [technical evidence](PHASE_2.md) |

P2 implements a protected read path only. Imports, corrections, date filtering, export and deletion remain P3 work. See [job skills evidence](SKILLS_COVERAGE_MATRIX.md).

## Phase 1 traceability

R08 covers the M8 runtime, M2 status screen and automated delivery checks. R09 begins with restricted secrets, database roles and safe errors. Ownership, patient data and row policies are deliberately deferred. [T01](../scripts/verify.py) exercises AC-01 against H08, H09, H10 and H11. The [walkthrough](PHASE_1.md) connects the tested source to the [career evidence](SKILLS_COVERAGE_MATRIX.md).

## Scope decisions and questions

| Decision needed | Working default | Resolve before |
| --- | --- | --- |
| Which consumer scenario best fits the portfolio? | Serial blood hemoglobin from independent synthetic lab files. Do not generalize conversion rules to other analytes. | P3 fixture freeze |
| Which external implementation guide or jurisdiction? | Base R4 plus documented local restrictions. No regional conformance statement. | Any partner-specific extension after P5 |
| Who can independently adjudicate benchmark labels? | Record author-only review as a limitation. Keep generated answers outside the product until independent review passes. | P8 enablement |
| Is the professional view worth the extra access surface? | Off by default. Implement only if selected as an extension. | P9 |
| What budget, region, identity provider and access audience are approved? | Local development, private synthetic staging proposal only. No paid resources or public launch assumed. | P10 provisioning |

See [system architecture](SYSTEM_ARCHITECTURE.md) for module interfaces and [roadmap](DEVELOPMENT_ROADMAP.md) for independently checkable increments.
