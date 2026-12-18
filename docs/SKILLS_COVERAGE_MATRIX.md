# Skills coverage and portfolio evidence

This matrix translates typical role responsibilities into demonstrations a reviewer can inspect. The responsibilities reflect the project's target roles. The Phase 1 table links actual implementation evidence. The broader target matrix remains a plan until each gate is verified.

## Phase 2 implementation evidence

| Role and capability | Implementation | Verification and limits |
| --- | --- | --- |
| Digital health full-stack developer · authenticated React workflow | [Login](../web/src/Login.tsx), [typed API](../web/src/api.ts), [generated schema](../web/src/schema.d.ts) and [trend and provenance UI](../web/src/Workspace.tsx) | R02 · AC-02 · [component states](../web/src/Workspace.test.tsx) and [browser journey](../e2e/workspace.spec.ts) |
| Health informatics and data engineering · observation semantics | [Measurement schema](../backend/migrations/versions/0002_workspace.py) and [deterministic fixture generation](../backend/app/seed.py) | R02 · H02 · [invalid-write checks](../backend/tests/constraints.py) and source fidelity. FHIR validation is deferred. |
| Backend developer · session policy and least privilege | [Argon2id, expiration, revocation and auditing](../backend/app/auth.py) and [scoped queries](../backend/app/workspace.py) | R09 · H01, H08 · [independent API and database controls](../backend/tests/test_workspace.py) |
| Healthcare QA engineer · reproduce failures and prevent regressions | [Combined verification](../scripts/verify.py) and [separate Chromium contexts](../e2e/workspace.spec.ts) | R08, R09 · T01, T02 and T04 · [run and screenshots](PHASE_2.md). No hosted CI claim. |

## Verified Phase 1 work

| Target skills | Requirement and hazard | Implementation and test evidence |
| --- | --- | --- |
| Full-stack development · typed API and responsive client | R08 · H09 | [React status](../web/src/Status.tsx), [component tests](../web/src/Status.test.tsx), [FastAPI probes](../backend/app/main.py) and [API tests](../backend/tests/test_api.py) |
| Data engineering · schema lifecycle and least privilege | R08, R09 · H08, H10 | [Role bootstrap](../infra/init.sql), [Alembic revision](../backend/migrations/versions/0001_foundation.py), [real privilege denials](../backend/tests/permissions.py) |
| QA automation · failure injection and recovery | R08 · H09 | [T01 isolated outage drill](../scripts/verify.py) and [AC-01 evidence](PHASE_1.md) |
| Platform engineering · reproducible builds and CI | R08 · H11 | [Compose](../compose.yaml), [workflow](../.github/workflows/ci.yml), [uv lock](../backend/uv.lock) and [npm lock](../web/package-lock.json). Hosted Actions remains unverified. |

## Job requirement to implementation

| Role and job requirement | Feature to demonstrate | Implementation evidence to retain | Gate |
| --- | --- | --- | --- |
| Digital health software developer · build a secure typed web application | R02, R09 · M2 and M8 sign-in, protected workspace and typed API | OpenAPI diff, generated TypeScript client, session tests and two-owner browser trace | P2 · AC-02 · T02, T04 |
| Digital health software developer · present complex records accessibly | R02 · M2 timeline, source detail, missing-data state and personal export | Component tests, keyboard journey, chart/table reconciliation and reviewed export fixture | P3 · AC-03 · T04 |
| Clinical data engineer · design replayable ETL and manage schema quality | R01 · M1 source registration, row outcomes, idempotency, quarantine and revision lineage | Schema migration, fixture manifest, six-row reconciliation, concurrent import test and correction history | P3 · AC-03 · T03 |
| Clinical data engineer · build trustworthy longitudinal cohorts | R01, R03 · M1 and M3 availability-aware projections, method grouping and exclusions | Point-in-time query, cohort flow, exclusion table and future-correction regression | P6 · AC-06 · T07 |
| Health informatics analyst · preserve clinical meaning across formats | R01, R07 · M1 and M7 LOINC identity, UCUM conversion, specimen, absence and time semantics | Versioned data dictionary, independently calculated expected values and mapping exceptions | P3, P5 · AC-03, AC-05 · T03, T06 |
| Biomedical data analyst · distinguish change from sampling artifacts | R03 · M3 serial hemoglobin change, gaps, comparable measurement methods and sampling sensitivity | Hand-derived reference series, shifted-generator report, subgroup counts and statement of limitations | P6 · AC-06 · T07 |
| Healthcare applied AI engineer · train and compare a model responsibly | R03, R06 · M3 and M6 ridge regression against last-value baseline | Reproducible pipeline, split hashes, leakage tests, paired MAE intervals and error analysis | P6 · AC-06 · T07 |
| Clinical AI developer · extract facts with context and provenance | R04 · M4 report sections, negation, historical mentions and span-linked typed fields | Annotated examples, extraction test cases, exact-span micro-F1 and reviewer disagreement log | P7 · AC-07 · T08 |
| Healthcare applied AI engineer · implement grounded generation | R04, R09 · M4 authorized retrieval, constrained local inference, citation verification and fallback | Retrieval traces with synthetic IDs, pinned model and prompt, raw versus guarded outputs and failure demonstrations | P8 · AC-08 · T08, T09 |
| Healthcare AI evaluator · create a reproducible benchmark | R06 · M6 corpus partitions, independent scorer, negative controls and baseline | Annotation guide, manifest, split checks, mutated-answer failures and repeatable baseline scorecard | P7 · AC-07 · T08 |
| Healthcare AI evaluator · assess safety versus usefulness | R04, R06 · M4 and M6 adversarial set, refusal and supported-answer metrics, release interlock | Case-level comparisons, intervals, adjudication record, failed-gate test and documented hold or enable decision | P8 · AC-08 · T08 |
| AI workflow automation engineer · configure and operate durable rules | R05 · M5 import triggers, condition branches, leases, retries, review and replay | Two rule configurations, state transition tests, worker termination trace, retry log and unique effect receipts | P4 · AC-04 · T05 |
| AI workflow automation engineer · constrain human approval | R04, R05 · M4 and M5 draft review with stale evidence and concurrent decisions | Decision audit, race test and proof that approving a draft cannot edit observations | P8 · AC-08 · T05, T08 |
| FHIR integration developer · implement resource exchange and validation | R07 · M7 R4 Patient, Observation, DiagnosticReport and collection Bundle | Mapper, example bundle, pinned HAPI capabilities and OperationOutcome evidence, semantic round-trip diff | P5 · AC-05 · T06 |
| HL7 integration developer · interpret versioned messages and handle duplicates | R07 · M7 ORU sender scope, PID matching, OBR/OBX identity and control-ID collision handling | Field map, valid and malformed synthetic messages, rejection reasons and replay proof | P5 · AC-05 · T06 |
| Healthcare QA automation engineer · build a risk-based CI suite | R08, R09 · M8 probes, migration, policy, API, browser and fault tests | CI workflow, coverage report with exclusions, reproducible defect case and denied-access matrix | P1–P4 · AC-01–AC-04 · T01–T05 |
| Healthcare QA automation engineer · verify privacy throughout the data lifecycle | R09 · M2 and M8 deletion, redaction, restored access and optional sharing | Sentinel leak scan, purge timer, expired grant test if enabled and restored-deletion evidence | P3, P9 optional, P10 · AC-03, AC-09, AC-10 · T09, T10 |
| Health informatics developer · design professional review boundaries | R10 · M2 report-scoped access with separate attributed notes | Grant policy, revocation race, owner and reviewer journeys and prohibited-action tests | P9 optional · AC-09 · T02, T04, T09 |
| Production engineer · deliver, monitor and recover a health application | R08 · M8 versioned infrastructure, private deployment, dashboards and restore | Image and migration digests, alert timeline, load distributions, timed recovery, rollback and teardown report | P10 · AC-10 · T10 |

## What the interdisciplinary background contributes

| Perspective | Design decision to defend in an interview | Where to inspect the rationale now |
| --- | --- | --- |
| Molecular biology and biomedical engineering | Why specimen, analyte identity, assay context, units and collection time determine whether two results can be compared | [Data architecture](DATA_ARCHITECTURE.md) |
| Computer science and full-stack engineering | How a single product can preserve ownership, bounded transactions and an understandable interface across eight reusable modules | [System architecture](SYSTEM_ARCHITECTURE.md) and [product requirements](PRODUCT_REQUIREMENTS.md) |
| Applied ML and clinical NLP | Why future revisions leak information, how a naive baseline tests value and why abstention requires a usefulness measure | [Test strategy](TEST_STRATEGY.md) |
| Medical device QA/RA and software testing | How intended use becomes a hazard, a control, a failing test and a release decision without claiming certification | [Risk and safety](RISK_AND_SAFETY.md) and [acceptance criteria](ACCEPTANCE_CRITERIA.md) |

## Evidence discipline

For every portfolio claim, show the input, implementation change, expected behavior, observed behavior, a failure case and remaining limits. Prefer a reproducible run over a screenshot alone. Use [phase checkpoints](DEVELOPMENT_ROADMAP.md) to select a coherent demonstration. Label optional, blocked and offline-only capabilities clearly. Never describe a planned feature, synthetic score or design target as deployed clinical experience.
