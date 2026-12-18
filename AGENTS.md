# Working on HealthBridge AI

HealthBridge AI is a consumer-first digital health portfolio project. Start with [product requirements](docs/PRODUCT_REQUIREMENTS.md), then find the active phase in the [roadmap](docs/DEVELOPMENT_ROADMAP.md) and its gates in [acceptance criteria](docs/ACCEPTANCE_CRITERIA.md).

**Phase 2** adds a local, read-only synthetic workspace. Read [setup instructions](README.md), [P1 evidence](docs/PHASE_1.md) and [P2 security boundaries](docs/PHASE_2.md). Run the combined disposable T01/T02 checks with `py scripts/verify.py`. Never run outage tests against the ordinary development database. Keep services local, never push without approval and wait for explicit approval before P3.

## Before a change

1. Read the nearest instructions and inspect `git status --short --branch`. Preserve unrelated work. Use Windows PowerShell examples and repository-relative paths. Keep secrets, local usernames and machine-specific paths out of commits.
2. Name the requirement, affected modules, hazards and acceptance IDs. Keep the change independently testable. Scope each pull request to a coherent slice. Record important design changes and their costs in the relevant document.
3. Consult [architecture](docs/SYSTEM_ARCHITECTURE.md), [data contracts](docs/DATA_ARCHITECTURE.md) and [stack and setup](docs/TECH_STACK.md). Keep a modular monolith with explicit public interfaces. Add infrastructure only for a demonstrated need.
4. Use locked project dependencies and isolated containers once available. Ask before installing system dependencies, provisioning paid resources, publishing externally or destroying data. Never assume a running Docker engine or a disposable database.

## Non-negotiable boundaries

- Use generated synthetic fixtures by default. Admit public data only after documented license, privacy and redistribution review. Never use patient records, personal health uploads, production credentials or real identifiers, even in screenshots, issues, prompts, traces or tests.
- Keep diagnoses, triage, treatment, medication changes and autonomous clinical actions out of scope. Output is informational. A generated draft cannot become a source measurement or execute a workflow action. Enforce this in code and tests.
- Derive actor and permitted workspace on the server. Authorize every object, query, export, job, review and retrieval. Use transaction-scoped database isolation and exercise a second workspace in tests. Do not bypass access checks for background tasks.
- Preserve original measurements, provenance, status and mapping version. Quarantine ambiguous inputs. Check standards against the pinned release and named subset. Do not claim general interoperability, regulatory compliance, clinical validation or measured performance without corresponding evidence.
- Treat retrieved content as untrusted. Default to local inference with outbound data transfer disabled. A failed safety gate keeps generation disabled.
- Keep raw data out of operational logs. Use opaque correlation IDs and a separate access-controlled audit trail. Include migration, rollback or forward-repair, and retention implications with every persisted change.

## Verification and handoff

Follow the [test strategy](docs/TEST_STRATEGY.md) and [risk register](docs/RISK_AND_SAFETY.md). Run affected checks plus regression tests for failure paths. For a defect, first capture the failing case. Report exact commands, results, skipped work and blockers. A missing service, mock or skipped suite is never a passing integration test.

For documentation, check links, requirement-to-test coverage, numbering, terminology and consistency across files. Use `git diff --check` for tracked changes and explicitly inspect new files. For software, publish reproducible evidence tied to the commit and update the [skills matrix](docs/SKILLS_COVERAGE_MATRIX.md) only with real artifacts. Separate targets, observations and limitations. Never generate a success report by hand.
