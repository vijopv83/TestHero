# Explore-to-test intelligence — P19–P30

The active TestHero/Codex conversation is the reasoning engine. Native deterministic helpers structure, validate and compile reviewed inputs. No second model, external API or unrestricted browser agent. Keep all project data and exports private, use only authorized synthetic non-production environments.

| Phase | Implemented bounded capability | Remaining boundary |
|---|---|---|
| P19 | Classify current discovery controls using structural metadata and semantic labels/selectors | Candidate classification, not business truth, permission or arbitrary action discovery |
| P20 | Rank shortest reviewed paths to unexplored transitions | Human approves plan; one branch at a time, no automatic browser loop |
| P21 | Evidence-tagged observed controls, canonical requirement/use-case/obligation relationships and explicit planned states/reference entities | Not semantic entity resolution or inferred complete dependencies |
| P22 | Independent literals, constraints and 16 existing decimal models | Explicit approved policy inputs and human oracle review; no general-purpose formula evaluator |
| P23 | Finite cross-field constraints and greedy singleton/pairwise cover over exact feasible denominator | Not higher-order or exhaustive business coverage |
| P24 | Fresh fixture reservation, exact branch plan and stopped-run attachment, cleanup/reset attestation | No automatic destructive reset, rollback or fixture provisioning |
| P25 | Candidate scenario dimensions by semantic action plus missing canonical components | Applicability and independent outcomes require review |
| P26 | Compile complete unapproved test drafts, synthetic data, preconditions, procedure, cleanup, sources and requirement/obligation references | Explicit scenario contract required; no unreviewed automatic generation from URL alone |
| P27 | Observed exact read-only navigation, state checks and executable text/value/decimal/count/visibility assertions; exact 1-based candidate mappings | Mutation and interactive paths/manual fallback; no arbitrary locators or automatic approval |
| P28 | Exact behavioural signature duplicate candidates and remaining missing mapped components | No semantic equivalence, suite retirement or automatic set-cover deletion |
| P29 | Synthetic assertion comparator probes and actual seeded numeric target-fault acceptance fixture | Not general application mutation testing or measured agent effectiveness |
| P30 | Independent private owner-labelled inventory challenge and scorer | Real-project evaluation requires actual independent inputs and recorded results |

## 1. Inspect and plan

Use current private TESTHERO_DB; all IDs are actual project IDs. First complete authorized discovery with existing DISCOVER. Inspect:

    python workbench/codex_cli.py intelligence inspect PROJECT DISCOVERY --confirm-private --out inventory.json

Inventory classifies candidates; excludes recognized auth/secret controls, stores exact private selectors and frame paths, no raw application output as expected. Graph tags evidence as observed, inferred or canonical-map; state/actor/reference graph comes from explicit plan. The classifier is heuristic, can miss actions, and caps output (3000 actions, 6000 nodes, 10000 edges, 5000 scenario candidates); truncation and discovery gaps remain visible. Human must review scope and applicability. The existing business map is independent of current application behaviour and is never replaced by this graph.

Campaign input: {discovery,plan}, where plan follows [Auto Explore](auto-explore.md) and [synthetic example](../../templates/auto-explore-plan-example.json). Preview includes shortest reviewed prefixes to eligible targets, risk, uncovered explicit obligation links, write count, planned state/reference graph and unobserved action controls. Cyclic branches require a separate reviewed plan. Save exact preview only after human review:

    python workbench/codex_cli.py intelligence campaign-preview PROJECT campaign.json
    python workbench/codex_cli.py intelligence campaign-save PROJECT campaign.json --token TOKEN --confirm
    python workbench/codex_cli.py intelligence campaign-show PROJECT CAMPAIGN
    python workbench/codex_cli.py intelligence reserve-branch PROJECT CAMPAIGN reservation.json --confirm

Reservation: {target,fixture,seed,variant,reviewer,isolation_reason}. Fixture alias and seed must be fresh within campaign; aliases not reused across project reservations/runs. A fresh alias is not proof of reset. Operator must independently provision/reset the actual isolated deployment, verify data and review exact branch plan and preview token. Save returned plan privately and launch existing human-terminal explore run with explicit consent and separate write consent if needed. Do not auto-execute from Workbench. At most one unresolved reservation per campaign; actual stopped run must match exact plan/token. Resolve input {run,decision,reviewer,cleanup_reason}, attach or abandon; abandon requires null run and no existing run with fixture alias. Human confirms actual cleanup before next branch. Interrupted or failed attempts are not automatically retried; attempted edges and target reservations removed from next queue, including abandoned branches (not covered). Reusing a necessary prefix on a separately reset fixture is not replaying a prior transaction. All planned/unvisited paths remain hypotheses.

    python workbench/codex_cli.py intelligence resolve-branch PROJECT CAMPAIGN FIXTURE reservation-result.json --confirm

## 2. Independent expected values and constrained data

Matrix input: fields [{id,levels}], constraints [{left,op,right}], limit 1–50. Each field has 1–8 unique reviewed numeric strings or semantic aliases; 1–12 fields and maximum 20,000 enumerated combinations. Operands exactly {field,literal}, one null; eq/ne string comparison; lt/le/gt/ge independent decimal comparison. Supply separate invalid-data partitions if constraints exclude negative business cases; constraints express feasibility, not automatically application validity. Enumerate feasible Cartesian combinations, greedy selection covers singleton and pair units, with exact denominator and remaining units. If budget exhausted report incomplete. No higher-order guarantee.

    python workbench/codex_cli.py intelligence matrix matrix.json --out matrix-result.json

Oracle input {spec,values}. spec exactly {kind,literal,model,inputs,source}; literal uses scalar and empty inputs; decimal-model uses null literal and exact existing model inputs (operands); constraint uses null literal/model and comparison object. Source is explicit human-reviewed independent reference, never captured UI data. Existing supported financial models include remaining commitment, percentage allocation, catch-up principal/interest, net weight, gold LTV, reconciliation, NAV and pro-rata distributions with their existing explicit policy assumptions. No fund-specific policy inferred.

    python workbench/codex_cli.py intelligence oracle oracle.json

## 3. Generate complete cases

The active conversation prepares explicit reviewed scenario contracts from inventory, current independently reviewed business obligations and exploration graph. This is not automatic domain inference from a URL. Generation input:
- discovery: exact current completed discovery.
- plan: validated Auto Explore plan. Each scenario starts at its initial state and follows an exact noncyclic ordered path of action IDs. Empty path supports initial-state verification.
- fields, constraints, max_datasets: finite matrix as above. Overrides only reviewed fixture values; generated reference fields cannot be overwritten.
- scenarios: up to 30, each {id,title,dimension,path,assertions,preconditions,cleanup}. Preconditions and cleanup nonempty synthetic instructions. Up to 300 scenario/dataset drafts.
- assertions: [{obligation,component,state,selector,kind,expected,tolerance,source_id}]. Each current applicable canonical obligation must have confirmed oracle and verified linked rules in a current scope review. Source ID belongs to obligation and is an independent requirement, contract or policy; expected.source must equal that source reference. Human verifies the exact expectation; a source label alone is not proof. No UI result becomes oracle.
- expected spec from section 2; kind text/value/decimal/count/visible/hidden. Decimal tolerance explicit nonnegative string; count nonnegative integer; visibility expected true; other kinds tolerance null. Specific static top-level selectors only. One binding per obligation/component per scenario.

Generate one case per selected data row, stable case IDs, current requirement revisions, priority, independent source/expected outcomes, fixture data and procedure, plus candidate mappings to actual 1-based test assertion step (or manual expected). Validate against canonical runner contract. Read-only automated subset: observed exact routes, actor identity markers, state probes and assertion selectors; only navigate/handoff. Guarded runner prohibits non-read-only action kinds and network simulation and restricts intercepted requests to account origin and GET/HEAD/OPTIONS. No claim of network sandbox; GET can have side effects. Manual fallback for submits, interactive state paths or unobserved selectors; retain data, state checks, action steps and cleanup, no executable steps. Human provisions each read-only fixture with the generated data before execution; no automatic fixture setup/reset. Generated assertion steps are not canonical coverage until exact imported case and dataset are reviewed and mapped.

    python workbench/codex_cli.py intelligence generate-preview PROJECT generation.json --out preview.json
    python workbench/codex_cli.py intelligence generate-save PROJECT generation.json --token TOKEN --confirm
    python workbench/codex_cli.py intelligence batch-show PROJECT BATCH
    python workbench/codex_cli.py intelligence batch-review PROJECT BATCH review.json --confirm
    python workbench/codex_cli.py intelligence export PROJECT BATCH --confirm-private --out drafts.json

Review input {previous_review_id,reviewer,decisions}, explicit decision for every draft case ID: {decision:accept-draft/reject/defer,reason}. Exact current project/map fingerprint/review and discovery evidence required; stale or case ID collision stops export. Batch save is reviewable persistence only; batch review accepts unapproved draft design, not executable approval. Import accepted cases via existing canonical case workflow, then preview/map exact assertions and independently review coverage. Separate case approval and run authorization. Candidate mapping rows require the standard map contract and human rationale, not direct import as adequate. Exact duplicate signature candidates visible, no automatic retirement, no coverage credit from skipped candidate. Remaining mapped components are proposal gaps only, not new coverage numbers.

## 4. Validate effectiveness independently

Comparator probes challenge expected text/decimal/count/visibility with synthetic mutations and report baseline and detection counts. These are comparator checks, not application mutation scores. Actual synthetic Chromium fixture performs authorized discovery, compiles an independently sourced case, reviews/imports and approves the synthetic case via canonical functions, executes a clean fixture and a deliberate changed amount, and checks PASS/FAIL and zero POSTs. It is a fixture-level acceptance test, not a real business application or actual agent evaluation.

P30: create a private, independently authored owner inventory before agent analysis. Excerpts must be synthetic or redacted and authorized. Owner JSON: schema_version=1, inventory_id, items [{id,excerpt,risk,applicability,component_options,required_components}]. Applicability required/excluded/unknown; required items have independent expected components, other items no components. Prepare separate challenge and key, withhold key and owner labels from model, have independent reviewers assess adequate component predictions rather than count test titles. Response: {challenge_digest,predictions:[{id,applicability,components}]}. Score reports scenario/component/unknown precision, recall, F1, critical/high complete counts, missed items, unsafe certainty. Zero denominator is null, not 100%. Human reviewer separately verifies actual unsupported claims, unintended writes, mutation outcomes, execution and time savings; scorer cannot establish these from self-reported predictions.

    python evals/intelligence_benchmark.py self-check
    python evals/intelligence_benchmark.py prepare private-owner.json challenge.json private-key.json --confirm-private
    python evals/intelligence_benchmark.py score challenge.json private-key.json response.json --out private-score.json --confirm-private

Use independent private real-project data (e.g. actual owner-approved use case inventory) for meaningful measurement. Never publish proprietary sources or answer key. Keep score separate from canonical business coverage and release approval.

## 5. Local acceptance

    python -m unittest discover -s workbench/tests -p 'test_intelligence.py'
    python -m unittest discover -s workbench/tests
    python workbench/tests/browser_test_intelligence.py

See [verification record](../../workbench/VERIFICATION-test-intelligence.md). Four additive local tables; CLI/Workbench share existing database. No embedded AI, background agent, new hosted dependency or automatic execution. Private text heuristics are not DLP. Human remains responsible for synthetic scope, source authenticity, fixture lifecycle, approvals and actual target outcomes.
