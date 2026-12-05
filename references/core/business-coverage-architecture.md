# TestHero enhanced architecture — business coverage intelligence

Status: P0 architecture, P1/P2 native service/CLI, P3 Workbench and mapped-release design/plan plus attached assertion-evidence gates, and P4 blinded benchmark and acceptance fixtures are committed in source. Benchmark scoring self-check verified; full runtime, browser, actual independent agent and live project acceptance remain pending. The logical entities below are a design model; P1 stores them as validated append-only JSON map revisions, reviews, gap dispositions and snapshots in four additive SQLite tables, not ten normalized tables. This is an intentional first implementation trade-off. Preserve existing capabilities, local-first standalone use, approvals, security boundaries, domain pack provenance and deterministic regression. No new external model, API, hosted service, agent dependency or enterprise authentication is required.

## Layered design

```mermaid
flowchart TD
  S[Authorized sources and existing tests] --> L[Learn: source and business knowledge]
  L --> M[Map: use cases, scenarios, obligations]
  M --> D[Design: map assertions and propose tests]
  D --> R[Review: challenge gaps and oracles]
  R --> C[Coverage service: deterministic counts]
  C --> G[Gap backlog and scope review]
  G -->|Improve| D
  G -->|Human review| A[Existing case and profile approval]
  A --> E[Authorized existing runner]
  E --> V[Evidence and release governance]
  V --> L
  K[(Private SQLite project knowledge and version history)] --- L
  K --- M
  K --- R
  K --- C
  K --- V
  C --> W[Coverage Workbench and CLI reports]
```

Use one reasoning model with distinct learning, design and challenge passes. Deterministic code handles validation, identity, revision invalidation, graph traversal, rollups and reports. Human reviewers own business decisions, gap dispositions and execution approvals; separate passes do not confer independent review. Native runtime must consume one canonical service, never calculate coverage differently in CLI and UI.

## Logical data model

Add migrations to the existing private SQLite store after inspecting actual schema and backup/restore paths. No second canonical project database. Suggested entities (names illustrative, not existing tables):

| Entity | Key content |
|---|---|
| coverage_scope | project, revision, target scope, source revisions, owner, applicability and review state |
| knowledge_source | stable reference, version/digest, effective date, provenance, sensitivity, access status |
| business_node | stable ID, revision, type module/process/use case, parent links, title, lifecycle, sources |
| business_rule | ID/revision, rule, source, confidence, owner decision, upstream requirement revision |
| business_scenario | ID/revision, use-case links, risk, actors, preconditions, workflow, configuration, applicability |
| coverage_obligation | scenario revision, expected behavior, rule/requirement links, required assertion components, independent oracle |
| obligation_mapping | obligation/component revision, existing case ID/revision/digest, exact assertion reference, dataset/profile scope, proposed/reviewed status |
| coverage_review | scope and mapping fingerprint, human decision, reviewer, timestamp, reasons, approved exclusions, gap dispositions |
| coverage_gap | stable ID, type, severity, obligation/source references, owner, disposition, closure evidence |
| coverage_snapshot | immutable scope, exact revisions, counts, source/run references, generated timestamp; retain history |

Use referential constraints, unique IDs, immutable revisions or append-only events, transactional writes and optimistic version checks. Existing case catalogue, requirement IDs, case approvals and run evidence are authoritative; reference them, never duplicate executable case logic or results. Source confidence (observed/proposed/verified/conflicting) is not approval. Case revisions, assertion digest, rule changes, profile/dataset changes and applicability changes invalidate only dependent mappings, scope reviews and evidence as appropriate. Existing historical snapshots remain immutable. New requirements or uncovered discovered areas cannot silently disappear from denominator or gap list. Use existing project isolation and protected export/backup; do not add secrets or raw customer data to public repository.

## Service and interface boundaries

1. Learning/mapping compiler: accepts draft structured proposals; validates IDs, graph edges, source provenance, applicable scope and completeness; previews changes before persistence. Never auto-confirms requirements or mappings.
2. Coverage service: pure deterministic calculation over a pinned scope and revision set; implement the definitions in business-coverage.md. Reject dangling references and cycles in parent hierarchy. Cross-links are allowed, deduplicated by stable ID. Report no percentage for empty denominators. Separately display candidate/unknown scope.
3. Review service: validates exact revision fingerprint, records explicit human decisions, invalidates stale reviews. Coverage review is not case approval. Review and run authorization remain separate.
4. Change impact: traverse source → rule → obligation → case → review → evidence links; preserve unaffected mappings and historical snapshots. Recompute only relevant scope; flag new obligations and orphan cases.
5. Reporting: private HTML/JSON/CSV with business tree, traceability, missing/weak/stale cases, review status, denominators, unknowns and exact evidence references. Aggregate-only export removes private identifiers and source content.
6. Workbench: add Coverage Map tab with Business Map, Traceability, Coverage Gaps and Review subviews. Drill from module to scenario, obligation, test assertion and run evidence. Show revision, scope, risk, applicability and status filters. Edits use preview/versioned service contracts, human approval and existing local authorization boundaries.
7. CLI: proposed coverage subcommands for import/preview, status, mapping review, gap report, impact and HTML export. Define exact contracts only after inspecting the current CLI architecture; do not advertise them as runnable yet.
8. QA Manager integration: link a frozen reviewed scope and coverage snapshot to release/cycle without replacing existing requirement coverage, evidence or gates. For newly mapped full-suite/changed-scope readiness, unresolved critical scope and required critical gaps block readiness. Scoped diagnostic execution and unchanged approved regression remain possible under existing authorization with explicit visible limitations. Backward compatibility: old projects are NOT ASSESSED rather than silently covered or blocked from unchanged regression. Migration is additive, transactional, backed up and explicitly accepted by operator.

## Implementation and acceptance status

P1/P2 source: `workbench/business_coverage.py`, `workbench/coverage_cli.py`, `workbench/coverage_report.py`, `workbench/tests/test_business_coverage.py`. Actual CLI contracts are documented in [coverage CLI](business-coverage-cli.md). The review is conservative: a new scope revision requires new human review; changed project/case fingerprints invalidate scope freshness, while unchanged adequate mappings retain design credit. Multiple adequate links for a component are required together. Runtime coverage status is advisory outside mapped-release management. P3 binds the exact anchor map/review to new mapped releases; existing QA Manager cycle authorization now checks design and exact plans, and release readiness additionally checks attached assertion evidence. Direct legacy regression remains unchanged. See [P3 integration](business-coverage-workbench.md) and [P4 evaluation](business-coverage-evaluation.md). Only the standalone benchmark self-check is measured; no actual full suite, browser or Codex evaluation is claimed.

## Phased implementation and acceptance

| Phase | Deliverable | Acceptance |
|---|---|---|
| P0 Skill and architecture | default lifecycle, guidance, artifact contract, examples | existing modes and safety unchanged; natural language routes correctly |
| P1 Core model and coverage calculator | additive SQLite migrations, canonical service, mapping/review APIs, fixture tests | stable revisions, deduplication, partial/weak/stale, zero denominator, unknown scope, rollback and isolation |
| P2 CLI and reports | deterministic import/preview/review/status/impact/export, private HTML | same counts as core; approval concurrency and privacy tested |
| P3 Workbench and QA Manager | business map, traceability, gaps, review and release linking | actual browser acceptance; exact snapshot, stale review and regression compatibility |
| P4 Evaluation and acceptance | blinded synthetic cases and real authorized project review | measured gap recall/precision, mapping adequacy and reviewer agreement; publish limitations |

Acceptance scenarios: all existing tests pass but critical rule is absent; one case covers two obligations without double counting; title matches but assertions are weak; one of two required assertion components missing; unconfirmed financial formula; N/A not reviewed; requirement changes after approval; compatible vs incompatible evidence; duplicated/retired cases; no applicable children; inaccessible role; old project regression without map; no-execution request; explicit diagnostic scope; stale coverage approval; private export protection. All are planned, not measured. Run existing structural validation, regression tests and independent agent evaluations when available, and add deterministic and browser tests for new runtime behavior. Never claim success without executed evidence.

## Non-goals and failure modes

No exhaustive discovery guarantee, automatic business confirmation, automated release approval, fabricated oracle, automatic execution, combined quality score or full enterprise ALM replacement. Key risks: denominator manipulation, self-review bias, mapping by title, stale test approval, using implementation as oracle, private source leakage, excessive model context and breaking existing regressions. Mitigate with reviewed scope/versioning, assertion-level links, explicit unknowns, smallest relevant domain pack, deterministic service and staged rollout.

## Initial pilot

Choose one business module with approved requirements and an existing suite; freeze source scope; compare the map with the product owner's independent use-case inventory. Review false positive mappings and missed scenarios. Do not execute as part of the mapping pilot unless separately authorized. Expand only after reviewer acceptance and runtime tests.

## P5–P8 — Operator observation extension
The [observation learning architecture](observation-learning.md) adds a separate as-is observation ledger to the same private database, deterministic contextual hypotheses, selected-session comparison and human-reviewed cross-role handoffs. Candidate links and private handoff packets feed the canonical business coverage service without mutating scope, approval or coverage evidence. Static JS checks and mock-event filter checks passed; native runtime, actual Chromium observer and independent agent acceptance remain pending.

## P9–P12 — Conversational Dual intelligence
The [Dual copilot](dual-copilot.md) adds project-scoped append-only discussion records, versioned checkpoints, scoped reviewed candidate rule memory, risk-first canonical-gap and observed-hypothesis ranking, and incremental manual design preview/export. It reads the same coverage engine and observation DB; does not mutate canonical maps/cases or authorize runs. The active TestHero/Codex conversation is the reasoning host; Workbench is the local transcript and explicit handoff/reply bridge. No external inference dependency. Full runtime/agent acceptance remains separate.

## P13–P18 — Intelligent Auto Explore
See [auto-explore](auto-explore.md). A separate bounded exploration ledger stores version-pinned reviewed state/action plans, synthetic seed/variant, risk/coverage priority, alias-only transitions, findings and human decisions. Existing canonical coverage is read only; explicit uncovered obligation references inform scheduling. New candidate designs flow through the existing independent oracle, business map and case review. A separate actor browser context and common synthetic reference probe support handoffs; no automatic entity correlation or exhaustive discovery. No native model call or new approval path.

## P19–P30 — Explore-to-test intelligence
See [test-intelligence](test-intelligence.md). The evidence-to-design pipeline reads current discovery, canonical map and explicit reviewed Auto Explore plans; four additive private tables preserve campaigns, fixture reservations, generation batches and reviews. The native compiler emits complete unapproved cases and candidate assertion/component links against independently reviewed obligations. Only observed read-only paths compile automatically; mutations remain manual until a separate safe execution design. Synthetic target faults and independent private inventory scoring are separate evidence. No autonomous map edit or approval.
