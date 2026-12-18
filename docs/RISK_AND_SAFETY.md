# Risk and safety case for the synthetic demonstration

**Intended use** is personal record organization, source inspection and workflow demonstration on approved synthetic examples. Descriptive analytics explain data. Offline experiments quantify technical performance. The system does not diagnose, triage, estimate a user's disease risk, recommend treatment, issue emergency alerts or make clinical decisions. A trained human reviewing a draft does not extend this intended use.

This is a design-stage risk register. Priorities reflect plausible consequence and exposure. Probability has not been measured. The Phase 1 and Phase 2 control reviews distinguish implemented controls from later design goals. This document makes no regulatory classification, privacy certification or claim of clinical validation. Real-data use would require a separate intended-use, jurisdiction, privacy, security and clinical assurance assessment.

## Safety invariants

- Never accept a user-supplied workspace, role or subject identifier as authorization. Apply least privilege to reads, jobs, exports, evidence and caches. Deny by default.
- Never turn a missing value into zero, a provisional result into a final result or an uncertain unit into a guessed conversion. Retain source context and explicit exclusions.
- A draft is a labeled, reversible annotation. A review is an accountable human action with named scope, evidence version and outcome. Neither may overwrite a measurement, expand sharing or issue a care recommendation.
- Fail closed on compromised authorization, provenance or safety checks. Keep unrelated record browsing available when only a nonessential dependency fails.
- Restrict all examples, prompts, artifacts and telemetry to the approved data policy. Never send record content to public validators, hosted models, analytics vendors or support tickets.

## Threat and hazard register

**Critical** means potential disclosure, dangerous misinformation, unauthorized effect or irrecoverable loss. **High** means materially incorrect, misleading or unavailable behavior. The owner is the engineering area responsible for evidence. One developer may hold several roles. Assign a named reviewer before enabling a controlled release.

| ID and owner | Failure and consequence | Prevention and detection | Safe response, residual risk and proof |
| --- | --- | --- | --- |
| H01 · Critical · Access | Guessed object ID, stale grant or pooled database context exposes another workspace. | Server policy, composite keys, forced row policies, expiry and object-specific grants. Test reads, writes, jobs, search and downloads. | Deny and audit, revoke sessions, investigate all affected paths. A compromised application role remains a risk. T02, T09. |
| H02 · Critical · Data | Wrong patient, unit, specimen or correction produces a misleading series. | Scoped identity, unit allowlist, decimal and version checks, explicit absence, lineage and independent test oracles. | Quarantine, invalidate derived data and reprocess from a reviewed mapping. Upstream source error can persist. T03, T06, T07. |
| H03 · High · Exchange | A successful HTTP response hides an invalid resource or a lossy mapping. | Inspect OperationOutcome, pin versions and terminology, verify graph links and round-trip semantic fields. | Block the exchange and retain reason codes. Unsupported profiles remain outside scope. T06. |
| H04 · Critical · AI | Fabricated values, missed negation or advice is mistaken for a source fact. | Limit intents, extract typed facts, verify spans, separate drafts, score unsafe outputs and require human review. | Abstain, disable the candidate and keep the original source visible. Finite tests cannot cover all wording. T08. |
| H05 · Critical · AI security | Retrieved instructions cause disclosure, tool execution or access expansion. | Filter before ranking, delimit evidence, deny tools and egress, validate output, reauthorize references and escape markup. | Discard output, retain a sanitized event and isolate the model. Novel attacks remain possible. T02, T08, T09. |
| H06 · High · Analytics | Subject leakage, outcome-dependent sampling or a simple generator inflates results. | Subject and time separation, frozen availability snapshots, shifted-scenario tests, simple baseline and uncertainty. | Withdraw overstated results, rerun on a fresh holdout and disclose limitations. Synthetic effects may never transfer. T07, T08. |
| H07 · Critical · Workflow | Duplicate events, stale workers or concurrent reviews create multiple effects. | Transactional outbox, unique effects, leases with fencing, versioned decisions and bounded replay. | Pause affected rules and reconcile receipts. Any future remote action needs independent deduplication. T05. |
| H08 · Critical · Privacy | Raw records, tokens or retained copies survive in logs, exports or backups. | Allowlisted log fields, ephemeral exports, scoped audit roles, retention jobs, restored-deletion checks and seeded sentinels. | Restrict access, rotate exposed secrets, purge eligible copies and investigate. Copies downloaded earlier cannot be recalled. T04, T09, T10. |
| H09 · High · Platform | Worker backlog, database failure or unavailable model leaves a misleading success state. | Separate probes, bounded timeouts, rate controls, state history, oldest-job alert and dependency-specific status. | Surface pending or failed state, restore capacity and reconcile overdue work. Polling adds delay. T01, T05, T10. |
| H10 · Critical · Operations | A migration or restore loses records, revives access or repeats actions. | Additive migrations, private backups, separate deletion ledger, invalidation of restored sessions and grants, staged cutover and reconciled receipts. | Freeze writes, restore in isolation and validate before reopening. Recovery targets need repeated drills. T09, T10. |
| H11 · High · Supply chain | A malicious archive, dependency or model introduces code execution or license exposure. | Approved manifests, bounded plain-text formats, pinned digests, dependency and image scans, safe weight formats and disabled remote model code. | Reject or isolate the artifact and rebuild from reviewed inputs. Upstream compromise remains possible. T01, T03, T08, T10. |
| H12 · High · Product | A chart, stale draft or inaccessible cue obscures uncertainty and users over-trust the result. | Plain labels, collection and issue times, table equivalent, keyboard access and visible withdrawn states. | Suppress stale summaries and provide a source-only view. Usability still needs observation. T04, T08. |

## Phase 2 control review

| Hazard | Evidence under AC-02 | Residual risk and response |
| --- | --- | --- |
| H01 · Broken access control | Session-derived owner, workspace and subject filters plus forced RLS. [Tests](../backend/tests/test_workspace.py) exercise conflicting scopes, concurrent owners and reuse of one connection after commit and rollback. | The runtime can set custom PostgreSQL settings. Compromise of the service or arbitrary SQL execution can defeat this trust boundary. Preserve parameter binding and role separation. Stop the workspace on suspected leakage. |
| H08 · Credentials and traces | Argon2id, random opaque cookies, exact origin and CSRF checks, expiry, revocation, authenticated reads with an insert-only audit trail. [Negative tests](../backend/tests/test_workspace.py) check log fields and invalid requests. | Local HTTP is restricted to development. A privileged host administrator can access secret files. No external identity recovery, MFA, scheduled audit purge or tamper-proof storage. Never reuse this stack for real data. |
| H02 and H12 · Misleading observations | [Composite ownership, coded units and constraints](../backend/migrations/versions/0002_workspace.py), [synthetic fixtures](../backend/app/seed.py) and a browser assertion comparing source details to API output. | Fixture semantics do not validate third-party mappings. The chart groups matching source and method and shows at most 12 recent observations. No interpretation or clinical decision follows. |

See [Phase 2 limitations](PHASE_2.md) before widening access.

## Phase 1 control review

| Hazard | Control and test | Residual exposure |
| --- | --- | --- |
| H08 · R09 | [API tests](../backend/tests/test_api.py) check redaction, secret errors, request IDs and disabled production docs. [Permission checks](../backend/tests/permissions.py) challenge runtime authority. | Development secrets are local files. A Docker administrator can read them. No user isolation or audit ledger exists yet. |
| H09 · R08 | [T01](../scripts/verify.py) exercises real database shutdown and restart with separate probes and an unchanged API process. | A stopped database does not cover every form of network partition or resource exhaustion. |
| H10 · R08 | [Migration 0001](../backend/migrations/versions/0001_foundation.py) creates an empty schema and uses a restrictive downgrade. T01 reverses and reapplies it on disposable storage. | No data-bearing rollback or backup restoration has been proven. |
| H11 · R08 | [CI](../.github/workflows/ci.yml) checks workflow syntax, credentials, dependency advisories and locked builds. | Signature scanning has false negatives. Base image vulnerability analysis and hosted CI execution require separate evidence. |

See the [Phase 1 decision](PHASE_1.md) for results. All wider mitigations below are design requirements.

## Controls at trust boundaries

| Boundary | Required controls |
| --- | --- |
| Browser and identity | For future federated deployments follow [OpenID Connect Core](https://openid.net/specs/openid-connect-core-1_0.html) and [OAuth security guidance](https://www.rfc-editor.org/rfc/rfc9700.html). Use code flow, PKCE, CSRF protection, secure server sessions and restrictive content security policy. No tokens in local storage. Rate-limit login at the issuer. |
| Data and audit | Restrict storage to private networks. Encrypt managed storage, backups and transport. Keep keys in a secret store and prevent credential output. Record successful and denied access, data edits, exports, reviews, grant changes, workflow replay and safety configuration changes. Bound audit readers and audit their access. |
| Logs and traces | Follow [OWASP logging guidance](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html). Omit bodies, query strings with values, tokens, authorization headers, cookies, prompts, evidence text and user identifiers from telemetry. Treat exception messages and validation diagnostics as sensitive inputs. |
| Model and retrieval | [OWASP prompt injection guidance](https://genai.owasp.org/llmrisk/llm01-prompt-injection/) motivates defense in depth. Treat a report as untrusted data. Restrict retrieval to exact authorized versions. Never let a prompt choose a tenant or tool. Keep a default-off server-side release switch tied to model, prompt, guard and corpus versions. |
| Operator and delivery | Require scoped operator identity and logged recovery access. Separate deployment, migration and runtime roles. Protect release environments, pin build inputs, rotate credentials and test rollback. No privileged automation on an untrusted pull request. |

## Review, incidents and release

1. Before a change, map each affected requirement to hazards, control, failure test and evidence. Reassess scope when adding a data source, role, model, endpoint or external effect. Use the [NIST AI Risk Management Framework](https://www.nist.gov/itl/ai-risk-management-framework) as a review aid. It does not certify this project.
2. For a suspected leak, harmful answer, wrong-person result or duplicate effect, disable the affected route, rule or model. Stop work that could spread damage. Preserve minimal audit and configuration evidence with restricted access. Record detection time, affected versions and operations. Do not copy content into the incident ticket.
3. Identify impacted scopes, revoke credentials or grants as needed and reconcile source data and effects. On restore, reapply the deletion ledger and invalidate all restored sessions and grants. Add a regression case before re-enabling the path.
4. Document the cause, correction, verification, residual risk, responsible reviewer and next review point. A critical failure blocks that capability. A shared access-control or data-integrity failure blocks the whole release. A deadline or favorable aggregate score cannot override a safety failure.
5. Re-evaluate on model, prompt, guard, retrieval, label or preprocessing changes. An expired approval or mismatched artifact digest disables generation. Report the last valid configuration and the exact reason for a hold.

See [acceptance criteria](ACCEPTANCE_CRITERIA.md) for release decisions and [test strategy](TEST_STRATEGY.md) for required observations.
