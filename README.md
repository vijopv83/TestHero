# TestHero

**Understand the business. Explore the application. Generate effective tests. Measure coverage. Run approved regression without AI.**

TestHero is a standalone Codex skill with a persistent local QA runtime. Start with an authorized URL, requirements, source code, existing tests, a tester's demonstration or a changed release. TestHero independently learns intended behavior, investigates actual behavior, identifies missing business obligations, and helps generate reusable tests with independent expectations.

The default contract is **Learn → Map → Design → Review → Coverage → Improve**. When authorized, continue to **Approve → Execute → Report → Regress**. It is built into [SKILL.md](SKILL.md); no custom master prompt, additional AI API key, Claude, external skill, nested agent, MCP server or hosted reporting service is required. The active Codex conversation supplies reasoning; Python/Playwright and SQLite supply local deterministic execution and evidence. Codex sign-in and usage allowances still apply.

[Complete business journey](#follow-one-application-from-first-test-to-release) · [Try actual executable fixtures](#try-the-executable-synthetic-fixtures) · [Get started](#get-started) · [Full capability map](#full-capability-map) · [Run without AI](#run-without-ai) · [Verification](#verification-and-limits) · [Detailed usage](USAGE-GUIDE.md)

## How TestHero works

~~~mermaid
flowchart TD
    A["Authorized requirements, source, existing tests"] --> L["Learn intended business"]
    B["Discovery / Shadow / Dual learning"] --> L
    L --> M["Independent business map and oracles"]
    M --> C["Review existing assertions and coverage gaps"]
    C --> X["Reviewed Auto Explore and adaptive branches"]
    X --> G["Scenario and constrained data generation"]
    G --> D["Complete draft cases and assertion mappings"]
    D --> Q["Challenge, deduplicate and review"]
    Q --> H{"Human approval and run authorization"}
    H -->|Revise| D
    H -->|Authorized| E["Deterministic execution"]
    E --> R["Evidence, defect triage, release gates"]
    R -->|Unchanged approved scope| E
    R -->|Changed scope or gaps| L
    X -->|Unconfirmed rules| L
~~~

This is an iterative quality lifecycle, not a requirement to run every stage each time. A coverage-only request stays coverage-only. Focused retests remain focused. Unchanged approved regression does not require another AI session.

## Follow one application from first test to release

### The use case: jewellery commerce, fulfilment and refunds

**Aurelia Studio** is the fictional jewellery retailer in the [ProductHero product journey](https://github.com/vijopv83/ProductHero#follow-one-product-from-idea-to-delivery). The same application is used throughout this walkthrough: QA must verify that customers pay the right amount, stock stays accurate, orders progress correctly, refunds are authorized and releases preserve business integrity.

| Application | Actors | Critical workflows |
|---|---|---|
| Storefront | Customer A, Customer B | Browse, variant, cart, checkout, order tracking, refund request |
| Staff portal | Fulfilment operator, refund approver | Order processing, review, approval and reconciliation |
| Authorized test services | Test service accounts | Simulated payment, inventory, ledger, notification and API contracts |

**Evidence boundary:** this is a realistic teaching use case, not an executed integration with a live retailer. All rules, prices, cases, IDs and example coverage below are illustrative. Use the actual approved sources and authorized QA environment for your project. The repository's executable synthetic acceptance fixtures, described later, provide separate measured runtime evidence. No live payments, production access or real customer data.

### 01 — Onboard: establish what can be tested

> **Tester:** Here are two QA URLs and our existing test cases. Can you test the application?
>
> **TestHero:** Which roles, operations and disposable fixtures are authorized? How do we reset them? A URL is not permission to perform transactions.

~~~text
$testhero GUIDED
Configure a persistent QA project for the storefront and staff portal.
Reuse my existing requirements and tests. Start with read-only discovery.
Ask for material missing decisions only.
~~~

TestHero establishes environment, roles, account aliases, credential references, permitted origins, independent sources and fixture scope. Use separate customer accounts for isolation and separate staff roles for maker-checker checks. Operator-completed SSO/MFA can use reviewed local session capture where supported; do not bypass authentication.

**Output:** private project ID, scope, role/account map, preflight and unresolved decisions. [Guided Tester](references/core/guided-tester.md) · [Project context](templates/project-context.md)

### 02 — Discover and classify the application

Bounded authorized browser discovery inventories eligible same-origin links, supported tabs, expanders/dialogs and optionally supported frames. It records observed routes, controls, selectors and role-specific access. The intelligence engine classifies candidate actions.

| Observed control (illustrative) | Candidate business operation | Tests to investigate |
|---|---|---|
| Product variant and quantity | Input / availability | Required fields, variants, stock boundary |
| Add to cart | Create | Duplicate, reservation, capacity |
| Checkout submit | Submit | Validation, idempotency, failure, rollback |
| Staff order queue | View | Customer/role isolation, missing records |
| Approve refund | Approve | Authorization, self-approval, duplicate, reconciliation |

A label, disabled button or accessible route does not prove permission or intended behavior. Heuristic classification can miss actions; pending, inaccessible and unknown scope stays visible.

~~~text
$testhero DISCOVER
Explore authorized screens for each role. Classify candidate actions.
Map navigation and observed controls. Do not submit orders.
~~~

**Output:** current discovery snapshot, evidence-tagged control/relationship graph, candidate scenario dimensions and gaps. [Discovery](references/core/url-discovery.md) · [Intelligence](references/core/test-intelligence.md)

### 03 — Learn from a tester: Shadow and Dual Mode

The operator demonstrates a synthetic checkout and views the same order in the staff portal. Shadow records reviewed static route/control/endpoint aliases in a human-operated headed Chromium session. Only the human starts the recorder and arms it after sign-in. The observer does not retain typed values, passwords, raw DOM, screenshots, cookies or network bodies.

> **TestHero:** Does a failed payment release stock immediately or after a timeout?
>
> **Operator:** The approved payment specification defines the timeout.
>
> **TestHero:** Which revision? Should duplicate callbacks, recovery and ledger reconciliation be separate obligations?

In Dual Mode the active Codex chat is the reasoning partner; the Workbench persists the discussion, explicit checkpoints, candidate rules and review decisions. Passive responds at checkpoints; proactive surfaces questions; guided suggests next review/test-design actions. The local recorder also provides deterministic candidate prompts. There is no embedded or background model.

Compare selected completed sessions and comparable builds. Correlate separate role demonstrations through a human-attested synthetic reference. Not reobserved does not mean removed; observation does not confirm a business rule.

**Output:** alias timeline, persistent conversation, rule candidates/conflicts, next-best tests, cross-role learning and private handoff. [Shadow and continuous learning](references/core/observation-learning.md) · [Dual copilot](references/core/dual-copilot.md) · [Observation plan](templates/observation-plan-example.json)

### 04 — Understand the business and establish independent expectations

Suppose two items cost ₹1,200 each, shipping costs ₹100, and the owner-approved fixture includes no further tax or discount. The independently expected total is **₹2,500**, even if the application shows ₹2,400.

For refunds, assume a fictional approved policy of refunding 50% of the ₹2,400 merchandise value, excluding shipping. The independent percentage-allocation oracle calculates **₹1,200**. These are example policies, not TestHero defaults for merchants.

| Requirement (example revision 1) | Independently reviewed obligation |
|---|---|
| REQ-PRICE | Calculate ₹2,500 for the stated checkout fixture. |
| REQ-STOCK | Never reserve more than available stock. |
| REQ-PAY | Repeated payment success must not duplicate orders or ledger effects. |
| REQ-ISOLATION | Customer A cannot read Customer B's order under approved policy. |
| REQ-FULFIL | Permit only approved role/state transitions. |
| REQ-REFUND | Calculate eligible partial refund independently. |
| REQ-APPROVE | Deny unauthorized and self-approval under the stated policy. |
| REQ-RECON | Reconcile refund amount, order state and ledger without duplicate effects. |

Map **module → process → use case → scenario → atomic obligation**, with source/version, rule, risk, role/state, requirement revision, applicability and required assertion components. REQ-RECON requires actual amount, state, ledger and duplication checks, not a success banner.

TestHero selects relevant domain references, asks for missing policy decisions and supports explicit literal/constraint expectations and 16 existing decimal models. A successful application result is never an independent oracle.

**Output:** canonical business map, rules, source references, role/state relationships and independently reviewed expected outcomes. [Business coverage](references/core/business-coverage.md) · [Domain learning](references/core/domain-learning.md) · [Independent oracles](references/core/test-intelligence.md#2-independent-expected-values-and-constrained-data)

### 05 — Review existing tests and measure coverage

Suppose the current suite adequately asserts checkout price and fulfilment state but checks only a success banner after payment.

| Obligation | Existing assertion coverage (illustrative) |
|---|---|
| Checkout calculation | Adequate |
| Stock limit | Missing |
| Duplicate payment | Weak — success banner only |
| Customer isolation | Missing |
| Fulfilment transition | Adequate |
| Partial refund amount | Missing |
| Refund approval permission | Missing |
| Refund reconciliation | Missing |

If these eight obligations are independently reviewed applicable, two adequate mappings give **2/8 = 25% design coverage**. An additional unknown-applicability obligation stays separately visible. Case titles, draft tests, observations, accepted risks and stale evidence do not create coverage credit.

| Metric | Denominator and meaning |
|---|---|
| Design | Applicable obligations with all adequate required assertion-component mappings |
| Automation | Applicable obligations whose adequate mappings are automated |
| Execution | Applicable obligations with required compatible case/dataset execution evidence for a selected build |
| Verified | Applicable obligations with current compatible passing required assertion evidence and approval |

Execution and verified are not assessed without a build. Zero applicable denominator is not 100%. Trace exact requirement revision, case revision, actual assertion index and dataset. Review every rule, oracle, applicability and mapping before calling it adequate.

~~~text
$testhero REVIEW-CASES
Review actual assertions and datasets against the independent map.
Identify weak, partial, missing, stale and unknown business scope.
Do not run or generate tests unless I ask.
~~~

**Output:** Business map, Traceability, Coverage gaps, Review and History, immutable coverage snapshots and offline reports. [Coverage CLI](references/core/business-coverage-cli.md) · [Synthetic map](templates/business-coverage-example.json) · [Review example](templates/business-coverage-review-example.json)

### 06 — Intelligent Auto Explore: investigate high-risk branches

~~~mermaid
flowchart LR
    A["Customer cart"] --> B{"Checkout outcome"}
    B -->|Failure / timeout| C["Recovery; no unintended order"]
    B -->|Success| D["Confirmed order"]
    D --> E["Staff fulfilment"]
    E --> F["Customer refund request"]
    F --> G["Refund review"]
    G -->|Reject| H["No refund effect"]
    G -->|Approve| I["Refund and reconciliation"]
~~~

This diagram is a candidate business model, not an executable plan. The active skill proposes a finite reviewed state/action graph using independent probes, account aliases, synthetic references, permitted actions and current obligation links. The native scheduler selects among eligible reviewed transitions by risk, missing obligations and observed state.

Adaptive campaigns propose shortest reviewed paths to unvisited transitions. The human independently provisions/resets a fresh isolated fixture, attests cleanup, reviews each exact preview token and starts the native explorer from a human terminal. Any supported synthetic form POST requires separate write consent. Payments/refund transfers, dynamic routes and unsupported actions require separate authorized manual/project-specific fixtures; never use live payment services.

Cross-role handoffs use separate contexts and common synthetic reference probes. Durable intent is stored before action. Stop on ambiguity, mismatch, unexpected requests or stale context. Do not automatically replay an uncertain write. Keep unvisited branches and blocked paths visible.

**Output:** risk-ranked branch queue, planned entity/state graph, fixture lifecycle, attached stopped runs, findings and reviewed private learning handoff. [Auto Explore](references/core/auto-explore.md) · [Plan example](templates/auto-explore-plan-example.json) · [Adaptive campaigns](references/core/test-intelligence.md#1-inspect-and-plan)

### 07 — Generate scenarios and constrained synthetic test data

| Dimension | Approved illustrative levels |
|---|---|
| Quantity (stock = 2) | 0, 1, 2, 3 |
| Payment outcome | Success, failure, timeout, duplicate-event |
| Actor | CustomerA, CustomerB, Fulfilment, Approver |
| Refund percent | 0, 50, 100, 101 |

Four dimensions with four levels each have 256 unrestricted combinations. TestHero enumerates feasible combinations and greedily selects rows covering singleton/pair units. Constraints express fixture feasibility, not necessarily business validity: quantity 3 remains a valid **rejection test input** with stock 2. Separate invalid-data partitions where needed. Report exact feasible denominator, selected rows and uncovered pairs. Pairwise is not exhaustive business coverage.

Native bounds: 12 fields, eight levels per field, 20,000 enumerated combinations, 50 selected rows, 30 scenario contracts and 300 drafts per generation batch. These are implementation bounds, not measured performance.

Generate applicable positive, negative, boundary, permissions, isolation, concurrency, duplicate, integration, rollback, calculation, reconciliation and recovery scenarios. Unsupported ones stay manual or require separately approved adapters.

**Output:** synthetic levels, constraints, dataset IDs, feasible pair coverage, candidate scenarios and unresolved requirements. [Test design](references/core/test-design.md) · [Data matrix](references/core/test-intelligence.md#2-independent-expected-values-and-constrained-data)

### 08 — Automatically generate complete test case drafts

The compiler requires a current independently reviewed map, explicit scenario/state path, confirmed independent oracle and verified linked rules, exact source reference, reviewed data and specific assertion-component bindings.

| Example test | Independent outcome | Generation classification |
|---|---|---|
| TC-PRICE-01: inspect pre-seeded cart | ₹2,500 | Read-only automated if exact route/selector/state observed |
| TC-STOCK-01: request 3 with stock 2 | Reject, no invalid reservation | Manual mutation-path draft |
| TC-PAY-01: repeat synthetic success event | No duplicate order or ledger effect | Manual/separately designed integration fixture |
| TC-ISO-01: attempt another customer's order view | Deny under approved policy | Read-only if exact observed route/probe supported; otherwise manual |
| TC-REFUND-01: inspect pre-seeded refund preview | ₹1,200 | Read-only automated if observed |
| TC-APPROVE-01: unauthorized approval | Deny; no state or ledger change | Manual mutation-path draft |
| TC-RECON-01: inspect pre-seeded refund records | Matching amount, state and one ledger effect | Read-only if independent probes supported |

A complete generated-case illustration:

~~~yaml
# Teaching example only; not an import schema or approved case.
id: TC-REFUND-01
requirement: REQ-REFUND, revision 1
priority: High
actor: refund-approver
precondition: isolated pre-seeded synthetic order
data: merchandise 2400, refund percentage 50
source: independently approved synthetic refund policy, revision 1
oracle: percentage_allocation(base=2400, percentage=50)
expected: 1200.00
steps:
  - verify role and navigate to the exact reviewed refund preview
  - verify route and expected order state
  - assert the observed amount element equals 1200.00
cleanup: human verifies and resets the disposable fixture
mapping: refund obligation / amount component / actual assertion index
status: UNAPPROVED DRAFT
~~~

Native drafts contain stable IDs/revisions, current requirements, priority, roles, preconditions, exact data, steps, expected results, independent sources, cleanup and candidate assertion mappings. Automatically compile supported observed read-only navigation/handoffs and text/value/decimal/count/visibility assertions. Mutating and interactive paths remain complete manual drafts until separately designed canonical automation is reviewed. Existing approved runner mutation support does not mean the new generator automatically compiles writes.

Review exact duplicate signatures, remaining obligations, weak assertions and comparator fault probes. No silent semantic deduplication, retirement or coverage credit. Human batch review accepts **drafts**, then import to the existing catalogue, review mappings and independently approve specific cases.

**Output:** complete unapproved case batch, candidate assertion/component links, duplicates, remaining gaps, reviewed private export. [Generation contract](references/core/test-intelligence.md#3-generate-complete-cases)

### 09 — Extend to UI/UX, API and specialty testing

The same release needs more than functional cases. Select appropriate native checks or reviewed project-specific/manual evidence.

| Area | Apply to Aurelia Studio | Capability / boundary |
|---|---|---|
| API and integrations | Order/refund JSON, timeout, synthetic failure | Supported same-origin API/schema assertions and bounded network fixtures; mock success is not integration acceptance |
| Security/data integrity | Role/tenant isolation, reconciliation, rollback | Reviewed business/API/manual assertions; not a security certification |
| UI/UX and accessibility | Checkout labels, focus, keyboard, errors | 100 preserved audit definitions, applicability, supported checks and manual review; local hash-pinned axe adapter |
| Visual regression | Cart, product cards and order queue | Versioned profile baselines, reviewed masks and private diagnostics; not guaranteed anonymization |
| Browser/device matrix | Mobile-width checkout, desktop staff portal, theme/locale | Explicit reviewed profiles; actual devices, screen readers and true zoom remain separate |
| Performance/reliability | Page budgets, renderer task time, recovery | Optional local Lighthouse, bounded probes, repetitions and shards; not sustained load or field Web Vitals |
| Files/exports | Synthetic order export and file integrity | Bounded synthetic uploads/downloads and size/hash checks |
| Specialty tests | Database, native mobile, unsupported protocols or concurrency | Planning and approved project-specific adapters/manual verification |

Optional scanner and browser runtimes need provisioning and actual target acceptance. Use [Quality execution](references/core/quality-execution.md), [UI/UX audit](references/ui-ux-audit/overview.md), [Specialty coverage](references/core/specialty-coverage.md) and [Specialists](references/core/specialists.md).

### 10 — Approve, execute, triage and retest

The human reviews and approves specific canonical case snapshots, then authorizes the run against the exact target/build/fixture. The local runner executes deterministic steps, independent expectations, datasets and reviewed setup/cleanup. Default execution is sequential; bounded parallelism is limited to approved isolated anonymous read-only cases. Generated read-only cases guard against mutating step kinds and intercepted non-read-only requests. This is not a network sandbox or proof GET has no side effects.

Example: checkout actual ₹2,400, expected ₹2,500. Record the failed assertion, investigate whether shipping is missing, the fixture is wrong or the policy differs. Do not rewrite the expectation to make the test pass. After the fix, run compatible cases and dependencies on QA-002; preserve first failure, review defect closure using actual retest evidence. BLOCKED and NOT RUN are not PASS.

**Output:** exact case/dataset/step outcomes, cleanup, private diagnostics, triage, defect and retest history, offline run report. [Execution](references/core/execution.md) · [Testing discipline](references/core/testing-discipline.md) · [Evidence review](references/core/evidence-review.md)

### 11 — Reuse regression across changes, environments and CI

When shipping changes from ₹100 to ₹150, revise the approved requirement and independent expected total to ₹2,550 for the same fixture. Identify affected calculations, checkout, reporting and related cases; review changed mappings, preserve old results and reapprove affected snapshots. Discovery and locator proposals are suggestions, not silent self-healing.

Keep one functional master catalogue with separately reviewed development/QA/UAT/staging profiles, distinct origins and credential/session references, resolved approvals, visual baselines and build evidence. The canonical anchor coverage map does not automatically apply to all environment-resolved cases. Configure CI separately; approved unchanged regression runs without an AI session.

**Output:** change impact, reviewed case revisions, separate environment runs, comparable history and reusable regression. [Persistent regression](references/core/persistent-regression.md) · [Environment management](references/core/environment-management.md)

### 12 — Release governance, reports and independent evaluation

A passing checkout UI test cannot authorize release when refund permission, duplicate effects or reconciliation remain unresolved. QA Manager freezes release scope, planned cycles, exact case/dataset instances and deployment identity attestation. Mapped releases require current reviewed business coverage binding and compatible exact anchor-cycle plans/attached evidence. A failing design/plan gate blocks full managed-cycle execution; a separately authorized diagnostic subset does not waive readiness. Legacy/unmapped non-opt-in releases and direct approved regression retain their existing paths.

| Management question | Required evidence |
|---|---|
| Have we covered critical business scope? | Current independent map and adequate assertion components |
| Did this build pass the required tests? | Attached compatible actual case/dataset/step results |
| Are defects resolved? | Reviewed defect history and compatible passing later retest |
| Are quality and risk gates met? | Required UI/UX, performance, security, rollback and reviewed risk evidence |
| Can we deploy? | Human decision after blockers and evidence review; no automatic GO or deployment |

Generate local private run/build/audit/release/coverage HTML and appropriate JSON/CSV exports. Public variants are aggregate-only. Keep detailed evidence private. Distinguish design, execution, verified coverage and release readiness.

For independent P30 measurement, prepare a private owner-labelled inventory before agent analysis, withhold the answer key and measure scenario/component precision, recall, critical/high completeness, unknowns and unsafe certainty. Review actual execution, defect detection and effort separately. A scorer self-check is not a measured agent score.

**Output:** coverage snapshot, release and cycle reports, defects, risks, quality gates, human review and independent evaluation. [QA Manager](references/core/qa-management.md) · [Coverage release integration](references/core/business-coverage-workbench.md) · [Report Studio](references/core/report-studio.md) · [Independent benchmark](evals/intelligence_benchmark.py)

## Try the executable synthetic fixtures

The retail walkthrough is illustrative. These repository fixtures are **actual executable examples**, not live customer applications.

| Fixture | Actual capability demonstrated |
|---|---|
| [Prepared two-portal maker/checker demo](workbench/README.md#first-test-synthetic-two-portal-demo) | Inspect, approve and run TC-WEB-001; submit, approve and verify both portals. Reset disposable fixture before rerun. |
| [Auto Explore acceptance](workbench/tests/browser_auto_explore.py) | Four reviewed transitions, two permitted POST attempts, same-reference handoff, mismatch stop, wrong endpoint/redirect protection and Workbench navigation. |
| [Explore-to-test acceptance](workbench/tests/browser_test_intelligence.py) | Actual discovery → reviewed map → generated read-only draft → synthetic human-approval record → canonical runner → clean PASS and seeded numeric FAIL. |

The last fixture independently computes remaining commitment as **100 − 25 = 75**. The clean local application displays 75; the seeded faulty application displays 76. The generated decimal assertion catches the discrepancy. Measured result: baseline PASS, mutant FAIL, zero POSTs. See [actual CI](https://github.com/vijopv83/TestHero/actions/runs/47567723665).

Reproduce from the repository checkout on an authorized machine (macOS/Linux; provision Chromium system dependencies if required):

~~~bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r workbench/requirements.txt httpx==0.28.1
python -m playwright install chromium
python workbench/tests/browser_auto_explore.py
python workbench/tests/browser_test_intelligence.py
~~~

The fixtures start local synthetic services and use temporary data, not your application's database. They prove specific runtime contracts, not broad mutation scores, authenticated customer acceptance or real-project AI reasoning.

## Get started

### 1. Install

Requirements: Git, Python 3.11+, Codex signed in, and authorized access to the target QA environment. Commands below are for macOS/Linux. For reasoning-only work, browser dependencies are unnecessary.

~~~bash
git clone https://github.com/vijopv83/TestHero.git
cd TestHero
python3 scripts/install.py

export TH="$HOME/.agents/skills/testhero"
python3 -m venv "$HOME/.venvs/testhero"
source "$HOME/.venvs/testhero/bin/activate"
python -m pip install -r "$TH/starter/webqa/requirements.txt"
python -m playwright install chromium
~~~

The installer copies the skill to ~/.agents/skills/testhero; it does not install runtime dependencies or invoke an agent. A project-only installation can use --destination /absolute/path/to/project/.agents/skills/testhero (adjust TH accordingly).

### 2. Create a private workspace

~~~bash
mkdir -p "$HOME/qa-workspaces/my-app"
cd "$HOME/qa-workspaces/my-app"
mkdir -p .testhero
chmod 700 .testhero
export TESTHERO_DB="$PWD/.testhero/workbench.sqlite3"
~~~

Exclude .testhero/, private plans, conversation packets, session state, credentials and raw evidence from Git. Use the same TESTHERO_DB in Codex, Workbench and every terminal used for TestHero. Never store project data inside the installed skill.

### 3. Start the skill in Codex

Open Codex from the private workspace with the runtime environment above. In the conversation, enter:

~~~text
$testhero

I have a storefront, staff portal and existing test suite.
Understand the business, map use cases and identify coverage gaps.
Use reviewed exploration and independent expected outcomes.
Propose missing test cases for my review.
Do not execute tests or change the application without authorization.
~~~

For a new application, simply ask: “Start Guided Tester. I have a QA URL.” For an existing project, ask TestHero to resume the same project instead of creating a new one. A URL alone is enough to begin onboarding, not permission to explore or execute everything.

TestHero establishes the authorized non-production environment, roles, synthetic account aliases, permitted actions, independent sources and fixture cleanup. Provide credential reference names, not secrets. See [Guided Tester](references/core/guided-tester.md) and [Codex CLI guide](workbench/CODEX.md).

## Choose a testing task

Natural language is sufficient. Optional labels are skill reasoning routes, not all CLI subcommands. Combine modes only where relevant.

| Task | Example in Codex |
|---|---|
| Onboard or resume | $testhero GUIDED / ONBOARD |
| Review specs and plan | $testhero REVIEW / PLAN |
| Learn domain rules | $testhero DOMAIN-LEARN |
| Discover and explore | $testhero DISCOVER / EXPLORE |
| Learn from operator | $testhero SHADOW / DUAL |
| Compare sessions / link roles | $testhero OBSERVE-LEARN / JOURNEY |
| Explore reviewed workflows | $testhero AUTO-EXPLORE |
| Review existing business coverage | $testhero REVIEW-CASES |
| Design missing cases | $testhero DESIGN — use test intelligence and reviewed obligations |
| Prepare automation | $testhero AUTOMATE |
| Assess baseline or change | $testhero BASELINE / CHANGE |
| Execute/regress/retest | $testhero EXECUTE / RUN / REGRESSION / RETEST |
| Investigate failure | $testhero TRIAGE |
| Assess UI/UX or specialties | $testhero Audit the applicable authorized scope |
| Assess release readiness | $testhero RELEASE |

QA-only work does not change the target. Test-first implementation requires separate authorization, a real failing assertion and subsequent verification.

## Run without AI

Design and review once; repeat eligible approved cases deterministically.

~~~bash
# PID, CASE_ID and RUN_ID must be actual existing IDs.
python "$TH/workbench/codex_cli.py" projects
python "$TH/workbench/codex_cli.py" project "$PID"
# Human checks exact approval, build, target and fixture before authorizing:
python "$TH/workbench/codex_cli.py" run "$PID" --ids "$CASE_ID" --build QA-002 --confirm
python "$TH/workbench/codex_cli.py" runs "$PID"
python "$TH/workbench/codex_cli.py" run-report "$PID" "$RUN_ID" --out summary.html --public
~~~

Omit --ids only to run all eligible approved cases. Case approval, environment/profile review, fixture isolation and run authorization are separate. All confirmation flags require actual human decisions; the skill must not impersonate the reviewer.

### Native command families and Workbench

| CLI family | Purpose |
|---|---|
| projects / project / discover / packet / graph | Scope, discovery, evidence handoff |
| coverage | Map preview/import/review, gaps, impact, history, snapshots and reports |
| observe / dual | Operator learning, checkpoints, reviewed knowledge, test drafts |
| explore | Reviewed Auto Explore plan, human-terminal execution, findings and recovery |
| intelligence | Inventory, campaigns, fixture reservation/disposition, data matrix, oracle, draft batch generation/review/export |
| cases / approve / run / manual-result / runs | Canonical catalogue, approval, execution and evidence |
| env / quality / audit | Profiles, quality matrices, advanced checks and audits |
| manage | Release/cycles, evidence, defects, risks, gates, reports, backup/recovery |

Use each family's --help and exact private JSON contracts. Do not copy fictional IDs or reuse a stale preview token. See [native commands](workbench/CODEX.md) and [end-to-end intelligence examples](USAGE-GUIDE.md#intelligent-auto-explore-and-test-intelligence-p13p30).

~~~bash
python -m pip install -r "$TH/workbench/requirements.txt"
python "$TH/workbench/app.py"
~~~

Open [http://127.0.0.1:8000](http://127.0.0.1:8000). The optional Workbench includes Applications & roles, Discover & understand, Shadow & dual learning, Dual QA copilot, Intelligent auto explore, Test intelligence (Application intelligence, Adaptive campaigns, Oracle & data, Generate & review tests), Business coverage, Requirements, Test cases & review, Execution history, Releases & cycles, Environment manager, Quality & reports, Audit history and AI handoff.

It shares the same private SQLite database as the CLI. Single operator, loopback only; no embedded model, hosted dashboard, enterprise authentication, collaboration or distributed workers. Observation and Auto Explore are human-terminal operations.

[Workbench](workbench/README.md) · [CLI/CI usage](USAGE-GUIDE.md#run-testhero-without-chatgpt-or-codex)

## Full capability map

| Scope | Capabilities and boundaries | Reference |
|---|---|---|
| P0–P4 Business-first foundation | Independent hierarchy, rules, assertion-level coverage, gap review, history, snapshots, release integration and coverage scoring | [Coverage architecture](references/core/business-coverage-architecture.md) |
| P5–P8 Operator learning | Shadow, Dual suggestions, session comparison, cross-role learning | [Observation](references/core/observation-learning.md) |
| P9–P12 Conversational copilot | Checkpoints, persistent knowledge, conflict review, next-best tests, manual draft design | [Dual](references/core/dual-copilot.md) |
| P13–P18 Auto Explore | Reviewed graph, seeded data, state/role handoffs, risk scheduler, durable intent, findings | [Auto Explore](references/core/auto-explore.md) |
| P19–P24 Adaptive intelligence | Candidate action classification, adaptive branch paths, state/entity relationships, independent oracles, finite constrained pairwise data, fixture lifecycle | [Test intelligence](references/core/test-intelligence.md) |
| P25–P30 Generation and evaluation | Candidate scenarios, complete drafts, read-only compilation, exact duplicate detection, synthetic fault checks, independent inventory scorer | [Test intelligence](references/core/test-intelligence.md) |
| Existing engineering | Functional/E2E, API/network fixtures, UI/UX, accessibility, visual, responsive, performance and specialty/manual tests | [Quality](references/core/quality-execution.md) · [UI/UX](references/ui-ux-audit/overview.md) |
| Existing QA operations | Regression, named environments, CI, release cycles, evidence, defects, risks, reports, backup/recovery | [QA Manager](references/core/qa-management.md) |
| Domain intelligence | 88 local reference packs (12 original + 76 extended), 226 proposed focus areas: retail, ERP/CRM, banking, NBFC/gold loans, audit, KYC/AML, payments, PE/HF, healthcare and more | [Domain catalogue](references/domains/index.md) · [Extended QA guide](references/domains/producthero/QA-GUIDE.md) |

The current [capability registry](references/core/capability-registry.md) and executable contracts supersede historical notes. Domain packs are candidate knowledge, not independently approved business/regulatory policies. Select only relevant references.

## Update TestHero

From the original source checkout, verify a clean main branch first:

~~~bash
cd /path/to/TestHero
git status
git branch --show-current
git pull --ff-only origin main
python3 scripts/install.py --upgrade
~~~

For project-only installation, use the original --destination. The installer backs up the old skill; private project databases must remain outside it. Stop local writers and back up the private database before upgrading. Restart Codex if needed. An upgrade does not approve new cases or expectations.

## Verification and limits

**Latest measured acceptance: 6 December 2026 IST.** [CI 47567723665](https://github.com/vijopv83/TestHero/actions/runs/47567723665) passed on commit 4bf8ca2a32ccc37cd8cbff07f2730b98d2f6fc50; [CI 47567908716](https://github.com/vijopv83/TestHero/actions/runs/47567908716) also passed after the documentation-only verification update. [PR #7](https://github.com/vijopv83/TestHero/pull/7) is merged.

| Measured check | Result |
|---|---|
| Complete backend regression | 245/245 passed |
| Business coverage / observation / Dual | 21/21, 12/12, 12/12 |
| Auto Explore / test intelligence | 13/13, 11/11 |
| Actual Chromium acceptance fixtures | 5/5 passed |
| Structural, standalone and UI preservation audits | Passed |
| Independent coverage/intelligence scorer self-checks | Passed |
| Synthetic generated case against clean/seeded faulty target | PASS / FAIL respectively; zero POSTs |
| Planned behavioral agent evaluations | 71 — NOT RUN |
| Independent real-project intelligence evaluation | Not established |

The evidence does not establish full authenticated customer-app acceptance, full headed operator sessions, live conversational AI quality, broad mutation coverage, independent real-project test quality, actual device/AT acceptance, optional axe/Lighthouse execution or sustained load. Auto Explore is plan-bounded; automatic executable case generation is read-only, while mutating/interactive generation remains manual. Fixture reset is operator-attested. No automatic approval, deployment, covert recording or uncontrolled actions. Human confirmation is not enterprise identity/security enforcement.

Maintainer checks (source checkout, provisioned dependencies):

~~~bash
python scripts/validate.py
python scripts/audit_standalone.py
python scripts/audit_ui_preservation.py
python evals/coverage_benchmark.py self-check
python evals/intelligence_benchmark.py self-check
python -m unittest discover -s workbench/tests
python workbench/tests/browser_business_coverage.py
python workbench/tests/browser_observation.py
python workbench/tests/browser_dual_copilot.py
python workbench/tests/browser_auto_explore.py
python workbench/tests/browser_test_intelligence.py
~~~

[Measured verification](workbench/VERIFICATION-test-intelligence.md) · [Auto Explore verification](workbench/VERIFICATION-auto-explore.md) · [Dual verification](workbench/VERIFICATION-dual-copilot.md) · [Coverage evaluation](references/core/business-coverage-evaluation.md)

## Documentation

| Guide | Purpose |
|---|---|
| [SKILL.md](SKILL.md) | Normative operating contract |
| [USAGE-GUIDE.md](USAGE-GUIDE.md) | Detailed business journey and command examples |
| [REFERENCE-GUIDE.md](REFERENCE-GUIDE.md) | Selective reference routes |
| [Codex CLI](workbench/CODEX.md) | Native commands and approval workflow |
| [Workbench](workbench/README.md) | Local UI and demo |
| [Coverage architecture](references/core/business-coverage-architecture.md) | P0–P30 design |
| [Intelligence guide](references/core/test-intelligence.md) | Plan, data, oracle, draft and scoring contracts |
| [Standalone contract](references/core/standalone.md) | Deterministic regression without external inference |

## License

[Apache License 2.0](LICENSE).
