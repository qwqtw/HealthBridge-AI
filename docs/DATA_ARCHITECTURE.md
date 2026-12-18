# Data architecture and interoperability

PostgreSQL is authoritative for the product. Preserve what arrived, how it was interpreted and what a user actually saw. FHIR and HL7 are boundary formats. The first vertical slice supports one quantitative blood analyte. New analytes require separate mappings, evidence and tests.

## Data admission

Use a seeded local generator with fictional identifiers, controlled report templates, irregular sampling and deliberate defects. Manifests record dataset ID, version, origin, permitted purpose, generator commit, seed, file digests, schema, synthetic status, restrictions and split assignment. Never seed from a real chart. A hosted demo accepts server-side fixture IDs and preset questions only. Local fixture tools validate an approved manifest and digest before processing.

For a proposed public dataset, record its publisher, source URL, license version and copy, attribution, permitted derivative and redistribution uses, re-identification risks, review date and decision. Reject unclear terms, identifiable records and unauthorized combinations. Keep restricted assets out of Git and CI. An approved public dataset must still meet the no-real-patient-record policy. Review [LOINC terms](https://loinc.org/kb/license) and [UCUM terms](https://ucum.org/license) before packaging terminology assets. Keep model weights and external assets separately inventoried.

## Logical model

Names are design contracts. Every workspace-owned row has a non-null `workspace_id` and opaque ID. Include the workspace in parent keys, foreign keys, data uniqueness and query predicates. Global identity, configuration, job-claim metadata and offline evaluations have explicit separate permissions.

| Owner | Entities and key relationships | Invariants |
| --- | --- | --- |
| M2 and M8 | Actor keyed by issuer and subject, server session, workspace, owner membership, optional grant and grant scope | One owner and one synthetic subject per personal workspace. A reviewer references an explicit report revision, allowed result revisions, actions, expiry and revocation version. |
| M1 | Source artifact, import batch, row outcome, mapping release | Batch references an immutable input digest and parser version. Each row has an ordinal, source key, reason and exactly one outcome. Source bytes are bounded and retained separately. |
| M1 | Measurement lineage, observation revision, current revision pointer, report and report-result link | External identity is namespaced by source and workspace. A unique revision number and one current pointer per lineage prevent duplicate current results. Report links pin exact revisions. |
| M4 | Document version, passage, extracted field, answer draft, evidence link | Evidence references a document digest and half-open character offsets in a specific text version. Drafts are separate from clinical measurements. |
| M5 | Rule release, outbox, run, step attempt, decision, effect receipt | Pin rule version and input revision. Unique logical effect and one decision per review version. Track attempt, lease token, next due time and reason. |
| M7 | Source identifier mapping, exchange receipt, validation issue | Store standard version, message digest, sender scope, validator configuration, outcome and sanitized issue location. No public validation endpoint. |
| M8 | Audit event, idempotency receipt, deletion request | Append-only for ordinary roles. Audit contains actor, scope, action, resource ID, outcome, time and trace ID. Store no raw measurements or document text in telemetry. |
| M3 and M6 | Frozen analysis snapshot, split manifest, prediction, evaluation run and case score | Separate offline store and credentials. Use approved synthetic fixtures only. Record exact source versions and availability cutoff. |

Index timeline scans by workspace, code, effective time and ID. Index pending jobs by state and next due time, grants by actor and resource, and passages by document version with PostgreSQL text search. Measure query plans before adding secondary stores.

### Isolation and lifecycle

Use a migration owner distinct from runtime roles. Enable and force [PostgreSQL row-level security](https://www.postgresql.org/docs/17/ddl-rowsecurity.html) on workspace tables. Use both read predicates and write checks. Runtime roles are non-owner, non-superuser and lack BYPASSRLS, DDL and TRUNCATE. Resolve membership or grant with a narrowly scoped lookup, set transaction-local actor and workspace, and deny missing context. Restrict reviewer reads to explicit versioned objects in both policy and service. Test reused connections after commit and rollback. Cross-workspace job claiming exposes only queue metadata through a restricted operation. No worker-wide unrestricted content role.

Use the following **proposed synthetic-demo defaults**, subject to review before staging.

- Keep raw files and quarantine detail for 7 days. Keep structured values, original row fields, report text and derived content until workspace deletion or a 30-day demo reset. After raw expiry show source ID, digest and retained fields, with no broken file link.
- On deletion immediately revoke access, block outstanding work and invalidate grants. Purge content, indexes, drafts, decisions containing content, temporary exports and queued payload references within 24 hours. Restrict audit to minimal pseudonymous events for 90 days, then expire under a separate retention role. No silent administrative edits.
- Keep encrypted staging backups for 7 days. Maintain a minimal deletion ledger outside the database restore boundary beyond the backup window, proposed 30 days. Persist a deletion intent there before acknowledging the request. If unavailable, deny local access, flag the pending intent for reconciliation and block restore cutover until the ledger is complete. Reapply deletions, invalidate all restored sessions and sharing grants, and rebuild derived data before reopening a restore. Verify with a deleted synthetic subject and a previously revoked grant. Never imply immediate erasure from backups.

## Implemented P2 subset

[Revision 0002](../backend/migrations/versions/0002_workspace.py) uses one account per personal workspace and distinct owner, workspace and subject UUIDs. A composite foreign key binds all three on each measurement. Final numeric readings use constrained decimal values, unit and terminology systems, instant or period, status, source identifiers, provenance and record timestamps. Only the migrator can seed measurements. The runtime can read its scoped rows only. Account and session lookup and write-only audit are separate from measurement policies. See [security limitations](PHASE_2.md).

## Measurement contract for future product phases

Separate a person's stable internal subject ID from the login, workspace and source identity. Bind external identifiers by workspace, issuing system, identifier type and value through reviewed links. Record resource type, source base, logical ID and version separately from business identifiers. A conflicting identity blocks import.

Use a measurement revision with a coded concept (system, code, display and version), typed value or absence, original and canonical unit codes, status, effective instant or interval, offset and precision, issued time, available time, source artifact and locator, device, method, specimen where applicable and transformation provenance. Link grouped components to a parent measurement. Keep a device's sampling window and aggregation method alongside any summary. Preserve source precision and never auto-merge on time alone.

The analytics input is a sequence keyed by subject, concept and comparability group. A reviewed per-concept registry supplies accepted units, transformations, value types, comparable contexts and allowed statistics. Examples include a blood assay, paired blood pressure components and a wearable's daily step interval. A daily total cannot be treated as an instantaneous sample. Reject unsupported operations. Hemoglobin is the first fixture and mapping. No analyte-specific constants belong in the generic time-series engine. P3 and P6 must exercise an additional synthetic concept in contract tests to detect coupling. No measurement tables ship in P1.

## CSV contract and reconciliation

P3 accepts UTF-8 CSV with a header, at most 1 MiB and 1,000 data rows. Define a strict dialect, byte and field limits and fixed schema. Reject malformed file structure, duplicate columns and unexpected encodings before row writes. Only a trusted fixture registry supplies the workspace binding. Inputs include source namespace, subject key, result ID, revision, status, analyte code system and code, specimen context, value, unit system and code, effective timestamp, issued timestamp and optional absent reason. Record ingestion time from the server.

1. Match subject keys through the scoped source registry. No name matching. Reject an ambiguous or mismatched subject before exposing content. Parse decimal values without binary float conversion. Keep raw strings, precision, original offset and time meaning. Require offsets for instants. Store UTC plus original representation and keep observation, issue and availability times distinct.
2. For [LOINC 718-7](https://loinc.org/718-7) accept hemoglobin mass concentration in blood with [case-sensitive UCUM](https://ucum.org/ucum) `g/L` or `g/dL`. Use `http://loinc.org` and `http://unitsofmeasure.org` as [FHIR coding systems](https://hl7.org/fhir/R4/terminologies-systems.html). Convert g/dL to g/L by multiplying by 10. A synthetic `13.2 g/dL` becomes `132 g/L`. Retain original precision. Never infer a unit, silently convert a different specimen or classify a value as clinically abnormal.
3. Require exactly one finite supported quantity or explicit supported absent reason. A missing result is never zero. Store a valid absence for display and exclude it from numerical analysis. Quarantine unknown codes, incompatible dimensions, ambiguous precision or time, unsupported status, comparators and conflicting revisions. Preserve bounded reason codes and row numbers.
4. Scope the logical key to workspace, source namespace, subject and stable result identifier. Equal revision and canonical payload hash is a duplicate. Equal revision with different content is a conflict. A newer explicitly linked correction supersedes the current result under a row lock. A withdrawal marks the lineage unavailable. Never overwrite history or infer a correction from timestamp alone. A stale or unlinked revision is quarantined.
5. Commit bounded batch, outcomes, accepted revisions, audit and, from P4, one completion event atomically. Count `input rows = accepted + duplicate + quarantined`. Accepted includes absences, corrections and withdrawals with separate subcounts. Replaying the identical batch returns its receipt. A file-level rejection produces no observation changes. A quarantine acknowledgement never promotes data.
6. Invalidate dependent summaries, drafts, prior grant visibility for changed results and future retrieval of superseded evidence on correction or withdrawal. Keep restricted provenance for history. Export the owner's structured records as a versioned JSON package with a manifest, original and normalized fields, source references and explicit exclusions. Exchange export is a separate constrained format.

A repeated measurement from another source is not automatically a duplicate. Require a verified shared source-identifier mapping or flag possible overlap and exclude ambiguous pairs from pooled analysis. Normalize observations once, regardless of transport.

## Exchange contract for P5

### FHIR R4 4.0.1

Use the published [R4 Bundle](https://hl7.org/fhir/R4/bundle.html), [Patient](https://hl7.org/fhir/R4/patient.html), [Observation](https://hl7.org/fhir/R4/observation.html) and [DiagnosticReport](https://hl7.org/fhir/R4/diagnosticreport.html) definitions. The following restrictions are local product decisions. They do not constitute a published implementation guide.

| Local contract | Mapping and rejection behavior |
| --- | --- |
| One JSON `Bundle.type = collection` with one synthetic Patient, one or more Observations and optional DiagnosticReport | Unique `urn:uuid:` entry fullUrls. Resolve references inside the bundle only. Reject dangling, duplicate, remote, cross-subject or unsupported references. Never follow input URLs. |
| Identity and status | Require scoped business identifiers and matching subject references. Use source revision metadata from the approved fixture manifest. Accept final results in the first exchange slice. Reject unsupported correction messages explicitly until source-specific identity and revision rules are tested. |
| Quantity and time | Map `Observation.code`, `subject`, `effectiveDateTime`, `issued` and `valueQuantity` with system and code, or a supported `dataAbsentReason` with no value. Enforce [R4 value constraints](https://hl7.org/fhir/R4/observation-definitions.html). Export source quantity and precision. Compare normalized meaning on return. |
| Report | Require final status, code, identifier, subject and resolvable `result` references. Reject unsupported modifier extensions, extra clinical content or unrepresentable records. Disclose every excluded item before export. Never relabel a correction as final. |

Check [capabilities](https://hl7.org/fhir/R4/http.html) with `GET [base]/metadata`. Pin the HAPI image, R4 core package, [instance validator](https://hapifhir.io/hapi-fhir/docs/validation/instance_validator.html) configuration and terminology coverage. Exercise [R4 validation](https://hl7.org/fhir/R4/validation.html) with valid and deliberately invalid inputs. Use [type-level $validate](https://hl7.org/fhir/R4/operation-resource-validate.html) on the bundle and supported resources as applicable. Inspect `OperationOutcome.issue` even on HTTP success. Block fatal and error issues, unknown warnings, unavailable required checks and transport failures. Record narrowly reviewed warning exceptions. Run local identity, terminology allowlist, graph and round-trip tests separately. Reject the entire exchange on failure. HAPI is a private validator, never an authority for product access or a permanent copy.

### HL7 v2.5.1

Limit inbound fixtures to pipe-encoded `ORU^R01^ORU_R01`, one patient group, one order and one or more numeric final OBX results. Use the [HL7 v2.5.1 standard listing](https://www.hl7.org/implement/standards/product_brief.cfm?product_id=144), R4 [Observation](https://hl7.org/fhir/R4/observation-mappings.html) and [DiagnosticReport](https://hl7.org/fhir/R4/diagnosticreport-mappings.html) mappings and HL7's informative [ORU](https://hl7.org/fhir/uv/v2mappings/ConceptMap-message-oru-r01-to-bundle.html) and [OBX](https://hl7.org/fhir/uv/v2mappings/ConceptMap-segment-obx-to-observation.html) maps. Verify the actual v2.5.1 message and field definitions against the licensed edition in P5. The informative maps alone cannot prove conformance.

The [HL7 v2.5.1 laboratory reporting guide, chapter 4](https://www.in.gov/dA/0821ca7dab/HL7_2.5.1_ELR_Implementation_Guide.pdf?language_id=1#page=92) illustrates two pitfalls in this message structure. A result lacks a standalone OBX instance identifier, and multiple specimens can make attribution ambiguous. This project adopts a narrower synthetic sender agreement and makes no claim to implement that public health guide.

- Parse MSH-1/2 delimiters and escapes, check MSH-9 and MSH-12, match MSH-3/4 to a configured sender and scope MSH-10 message deduplication to that sender and workspace. A reused control ID with changed bytes is a conflict.
- Bind PID-3 using its assigning authority. Require a single unambiguous blood specimen context from the approved source contract. Require OBR-3 to be a stable filler identifier unique within the configured sender namespace, and OBR-4 to identify the service. Require final report status in OBR-25. If the sender cannot guarantee this identity contract, reject the message.
- Form a result key from the scoped order identity, OBX-3 code and coding system, and OBX-4 sub-ID. Require distinct stable sub-IDs for repeated analytes. The message control ID identifies a delivery only. Replaying the same results under a new control ID must not add measurements. Quarantine changed content for an existing result under this final-only agreement.
- Require OBX-2 `NM`, map OBX-3 coding, OBX-5 decimal, OBX-6 unit, OBX-11 `F` and offset-bearing OBX-14 observation time. Use OBR-22 for the report status-change time in this final-report contract. Never substitute message send time for collection time.
- Test delimiters, repetitions, control-ID replay, malformed segments, wrong versions, missing offsets and unsupported statuses. Quarantine failed messages as a unit. No live MLLP listener, ACK negotiation, outbound v2 conversion or general HL7 certification.

## Analytics and document projections

At each analysis cutoff include only revisions available by that time. Compute a current descriptive series separately from historical training snapshots. Stratify by source and comparable method where known, flag method uncertainty and missing intervals, and never smooth away withdrawals. [Test strategy](TEST_STRATEGY.md) specifies the target and leakage controls.

For documents start with UTF-8 report text, stable section boundaries and Unicode code-point offsets into a pinned normalized version. Keep a mapping back to displayed source text. Identify analyte, value, unit, time, negation, historical context and supporting spans. Apply access filters **before** ranking. Recheck exact evidence versions before returning an answer. No raw text in event envelopes or application logs. Deletion or revocation invalidates derived access immediately.
