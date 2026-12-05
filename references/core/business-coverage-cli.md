# Native Business Coverage CLI — P1/P2

Source committed; runtime acceptance pending. This is a local, single-operator service. It reads the canonical project, current requirements, actual test steps, case digests, approvals and stored run records. It adds four append-only tables (bc_maps, bc_reviews, bc_gap_reviews, bc_snapshots) to the existing private SQLite database. It does not alter application code, execute tests or approve cases. QA Manager consumes its output through a separate human-reviewed coverage binding and managed release gate; see [Workbench integration](business-coverage-workbench.md). Back up the database using the existing manager backup command before first use, with all writers stopped. Keep project files and outputs Git-excluded.

## Start with existing project

Use the installed skill path and the actual existing TESTHERO_DB. Do not create a second database for an existing project. Read the existing project and catalogue with documented commands; construct business inventory independently using the skill. The included examples are synthetic, not real project or human approvals.

    python workbench/codex_cli.py coverage --help
    python workbench/codex_cli.py coverage status PROJECT
    python workbench/codex_cli.py coverage preview PROJECT private-map.json
    python workbench/codex_cli.py coverage import PROJECT private-map.json --token PREVIEW_TOKEN --confirm
    python workbench/codex_cli.py coverage status PROJECT
    python workbench/codex_cli.py coverage show PROJECT

Preview validates references and returns a token bound to the exact document, current project version, canonical case digests and next map revision. Import requires the same token plus explicit human confirmation; it appends a draft without approval. Changes require preview again. Project IDs are CLI arguments, not part of map JSON. The example file templates/business-coverage-example.json matches the bundled synthetic two-portal demo (check actual current case IDs/revisions). Replace all synthetic sources and review actual scope.

## Map contract

Top-level required keys: schema_version (1), sources, nodes, rules, scenarios, obligations, mappings, unknown_scope, requirement_exclusions. Source, node, rule, scenario and obligation rows have stable id and positive revision. Change content only with an increased revision; retain old stable entities and mark obsolete scenarios excluded through human review. Previous map revisions remain accessible. Source reference/version/kind pin the human-supplied provenance; source text is not independently retrieved or authenticated. Use a private reference, not credentials or sensitive customer records.

- Nodes: type module/process/use_case, parent_id, title, source_ids; hierarchy validated.
- Rules: statement and source_ids.
- Scenarios: use_case_ids, title, risk (critical/high/medium/low), proposed applicability (applicable/excluded/unknown), source_ids and dimensions object containing named lists of distinct string values. Examples: role, state, configuration, integration, data, time.
- Obligations: scenario_id, expected, oracle, source_ids, rule_ids, requirements object of exact canonical requirement ID → revision, components list of atomic assertion-component IDs. At least one component. Map cross-cutting obligations deliberately; never infer correctness from application implementation.
- Mappings: id, obligation_id, component, case_id, case_revision, assertion, datasets, rationale. Automated assertion is 1-based index in actual main test steps and must refer to an assertion action; manual assertion is the string expected. Datasets are exact known IDs or [null] for a no-dataset case. Each listed dataset is required. Multiple adequate links for a component are cumulative requirements, not interchangeable alternatives. The same assertion/dataset cannot be duplicated for the same component. Human reviewers must still assess semantic test strength.
- unknown_scope: unresolved areas as text. requirement_exclusions: requirement ID → {revision, reason}. Requirements with applicable or unknown linked obligations cannot be accepted as excluded. Missing or stale requirements stay visible.

## Human review and gap disposition

Use current revision, fingerprint and review_id from status (review_id becomes previous_review_id; null on first review). Complete all decisions explicitly. Use templates/business-coverage-review-example.json as a safe incomplete example; replace fields with actual human decisions. The skill may propose reasons but cannot act as reviewer or pass --confirm on the user's behalf.

    python workbench/codex_cli.py coverage review PROJECT private-review.json --confirm
    python workbench/codex_cli.py coverage gaps PROJECT
    python workbench/codex_cli.py coverage impact PROJECT
    python workbench/codex_cli.py coverage history PROJECT
    python workbench/codex_cli.py coverage show PROJECT --revision 1
    python workbench/codex_cli.py coverage review-record PROJECT REVIEW_ID

Review input has revision, fingerprint, previous_review_id, reviewer, scope_confirmed (boolean), scope_reason, and explicit decision/reason objects keyed by all scenario IDs, rule IDs, obligation IDs, mapping IDs and excluded requirement IDs:

| Field | Allowed decision |
|---|---|
| scenarios | applicable, excluded, unknown |
| rules | verified, unverified, conflicting |
| oracles | confirmed, unconfirmed |
| mappings | adequate, partial, weak, rejected |
| exclusions | accepted, rejected |

An adequate link requires current case/requirement revision, confirmed oracle, verified linked rules and applicable scenario. The service does not establish human reviewer identity or oracle correctness independently. A new map needs new review; project/case fingerprint drift makes scope review stale. Unchanged mapping credit is preserved for unaffected exact case/requirement versions. A review is never executable-case approval.

Gap disposition input contains revision, fingerprint, coverage_review_id, gap_key (from status), previous_disposition_id (null if no current disposition), reviewer, owner, decision (open/planned/accepted-risk) and reason. Dispositions are immutable, scoped to the current revision/review/fingerprint. They do not close coverage gaps, change metrics or waive a critical obligation. Close a gap through revised mapping, rule and actual evidence, not a status toggle.

    python workbench/codex_cli.py coverage dispose-gap PROJECT gap-decision.json --confirm

## Metrics and export

    python workbench/codex_cli.py coverage status PROJECT
    python workbench/codex_cli.py coverage status PROJECT --build QA-002
    python workbench/codex_cli.py coverage status PROJECT --public
    python workbench/codex_cli.py coverage snapshot PROJECT --build QA-002 --confirm
    python workbench/codex_cli.py coverage report PROJECT --build QA-002 --out coverage.html --confirm-private
    python workbench/codex_cli.py coverage report PROJECT --snapshot SNAPSHOT_ID --out historical.html --confirm-private
    python workbench/codex_cli.py coverage report PROJECT --format csv --out traceability.csv --confirm-private
    python workbench/codex_cli.py coverage report PROJECT --format json --out coverage.json --confirm-private
    python workbench/codex_cli.py coverage report PROJECT --out aggregate.html --public

Design, automation, execution and verified ratios are separate, for reviewed/proposed known-applicable obligations, scenarios, use cases, processes and modules, plus named dimensions. Draft links get zero coverage credit. Unknown scope and exclusions are reported separately; zero denominator has null percent. Without build, execution and verified numerator/percent are null (not assessed). A module is not complete if a required child remains incomplete. All adequate required links/datasets must meet evidence criteria for verified coverage. Exact build, project, profile, case digest, revision, dataset and assertion step must match; interrupted, missing or incompatible latest attempts prevent reuse of a pass. Manual evidence uses current approved manual case, actual result and evidence note. Case result PASS without required step results cannot establish verified automated coverage. Deployment identity and independent live evidence still need operator verification. Current implementation is advisory: READY FOR HUMAN REVIEW concerns the reviewed known scope and proposed critical/high design coverage, not execution or release readiness.

Reports are local, offline, escaped HTML or JSON and CSV traceability; no external fetches. File exports use exclusive creation with restrictive permissions. Private output requires explicit confirmation; stdout and private snapshots contain project-sensitive references. Public HTML/JSON aggregate only, without project names, IDs, build IDs, rule text, mapping details, sources or run evidence. Public CSV is not supported. Never publish private output.

## Acceptance and boundaries

Run python scripts/validate.py and python -m unittest discover -s workbench/tests -p 'test_business_coverage.py', then the full existing workbench regression suite in the pinned local runtime. Tests in test_business_coverage.py are synthetic; seeded runs are not actual browser outcomes. The P3 Workbench and mapped-release gates are now implemented in source; actual unit, API, browser and behavioral validation remain pending. Unchanged approved direct regression and explicitly scoped managed diagnostic subsets retain their existing safety gates. See the [integration guide](business-coverage-workbench.md) and [P4 evaluation](business-coverage-evaluation.md). No exhaustive discovery claim.
