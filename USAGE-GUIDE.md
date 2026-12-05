# TestHero — Detailed usage guide

For the current product overview, business-first workflow, installation and verified acceptance results, see [README.md](README.md). This guide preserves the extended worked example and operational reference.

**From a website URL to a regression suite you can trust, repeat and maintain.**

Most testing assignments do not begin with a complete specification. They begin with a website, a new feature, a screenshot, a reported bug or a message like: "The next release is ready. Can you test it?"

TestHero helps you understand the application, discover its business rules, design meaningful tests, review the expected results, execute approved cases and retain the evidence for the next release.

One standalone AI skill. Designed for Codex with local execution. No external AI skills, separate AI API keys, MCP servers or hosted reporting services required.

**Discover → Learn → Map → Design → Review → Coverage → Improve → Approve → Execute → Report → Regress**

[Get started](#get-started) · [Run without AI](#run-testhero-without-chatgpt-or-codex) · [Advanced quality execution](#advanced-local-quality-execution) · [Offline reports](#beautiful-offline-reports) · [QA Manager](#manage-the-qa-lifecycle-not-just-the-test-run) · [Multiple environments](#one-catalogue-multiple-environments) · [Follow the testing journey](#follow-one-application-from-first-test-to-release) · [Try the local demo](#try-the-local-demo) · [Choose a testing task](#choose-your-testing-task) · [Domain knowledge](#domain-knowledge) · [Technical guide](workbench/CODEX.md)

## Design once. Test repeatedly. No AI required for reruns.

Use Codex (or a compatible AI-assisted workflow) to understand your application, establish independent expectations and prepare reusable test cases. After human review and approval, those automated cases become a persistent local QA asset.

**Close ChatGPT. Exit Codex. Open a terminal or the local Workbench and run the same approved tests again.**

```mermaid
flowchart TD
    A[AI-assisted discovery and test design] --> B[Human review and approval]
    B --> C[Private local test repository]
    C --> D[Deterministic local execution]
    D --> E[HTML reports and run history]
    E -->|Next build with valid approvals| D
    E -->|Changed requirements or test maintenance| B
```

| Activity | AI needed? |
|---|---|
| AI-assisted business discovery and test design | Yes |
| Execute saved approved automated cases | No |
| Repeat regression on the next build | No |
| Run selected approved cases | No |
| Calculate supported independent expected values | No |
| Compare screenshots and generate HTML reports | No |
| Review history or manually maintain test cases | No |
| Analyse changed requirements and complex failures | Optional |

For example, 100 eligible approved automated cases executed in 100 regression runs would represent 10,000 planned case executions and **zero required AI inference calls during deterministic execution**, assuming one instance per case per run. This is an illustrative calculation, not a measured benchmark. AI-assisted setup and maintenance are separate.

Choose [terminal execution, the local Workbench or project-specific CI/CD integration](#run-testhero-without-chatgpt-or-codex). Local runtime, target access, valid account references, current approvals and authorized fixtures are still required.

## Get started

### 1. Install TestHero

You need Git, Python 3.11 or newer, Codex signed in with your existing account, and a machine that can access your authorized QA application. The following terminal commands are for macOS/Linux.

```bash
git clone https://github.com/vijopv83/TestHero.git
cd TestHero
python3 scripts/install.py
```

The installer copies the complete skill into `~/.agents/skills/testhero`. Provision the local browser runtime separately:

```bash
export TH="$HOME/.agents/skills/testhero"
python3 -m venv "$HOME/.venvs/testhero"
source "$HOME/.venvs/testhero/bin/activate"
python -m pip install -r "$TH/starter/webqa/requirements.txt"
python -m playwright install chromium
```

For planning or document review without execution, the browser runtime is not needed. For project-only installation, use `python3 scripts/install.py --destination /absolute/path/to/project/.agents/skills/testhero` instead and adjust `TH`.

### 2. Open your first QA workspace

Keep application-specific data separate from the public TestHero repository. Create a private local workspace, for example:

```bash
mkdir -p "$HOME/qa-workspaces/my-app"
cd "$HOME/qa-workspaces/my-app"
mkdir -p .testhero
chmod 700 .testhero
export TESTHERO_DB="$PWD/.testhero/workbench.sqlite3"
```

If this workspace is a Git repository, exclude `.testhero/`, credentials, session state and private test evidence before creating project data. Keep the same database path when resuming. Open this workspace in Codex; if using the CLI, start `codex` from this terminal. Ensure the execution process inherits the runtime and database settings above.

### 3. Start a conversation

Send the following **in the Codex conversation**, not the terminal:

```text
$testhero

I have an application to test. Start Guided Tester.

Ask me for the website URLs, permitted environment, roles and
critical workflows. Reuse any documents and decisions I already have.
Ask one material question at a time and explain why it matters.

Discover the application within my approved scope. Understand the
business, identify risks and propose independent expected results.
Create reusable test cases for my review. Do not approve them yourself.
Run only the cases I have approved and authorized.
Generate a detailed offline HTML test report and retain the test
repository for future regression.
```

You can start with a URL alone. Requirements, screenshots and source code are helpful but optional. The first session should establish what is known, what requires discovery and what needs your decision. It should not invent missing requirements or execute transactions simply because a website is accessible.

Use only authorized non-production environments. Provide credential **reference names**, never actual passwords or session tokens in the conversation. Form login and operator-completed SSO/MFA have different setup requirements; see [Guided Tester](references/core/guided-tester.md).

## Follow one application from first test to release

### Meet the tester: a jewellery store is preparing to launch

Imagine **Aurelia Studio**, the fictional jewellery retailer in [ProductHero's product journey](https://github.com/vijopv83/ProductHero#follow-one-product-from-idea-to-delivery). The product team has built a storefront and a staff order workbench. The QA team now needs to establish whether customers can buy the right products, stock stays accurate, payments reconcile and staff can fulfil orders safely.

This is a worked teaching example, not an executed TestHero integration with ProductHero. All URLs, roles, prices, rules, cases and results in the story are illustrative proposals unless explicitly confirmed by the fictional owner. Substitute your own authorized test application. No live orders, real payments or production data are involved.

### 01 — Onboard: "Here is the website. Can you test it?"

> **Tester:** I have a customer storefront and a staff portal. There is no complete test specification yet.
>
> **TestHero:** Which environment may I access? Which users should be tested, and am I allowed to create synthetic orders? How can we clean them up?

A URL identifies a starting point, not permission to test everything. TestHero establishes the project context before navigating.

| Question | Example answer |
|---|---|
| Application | Aurelia Studio |
| Environment | Isolated QA deployment |
| URLs | Customer storefront and staff portal; provide actual QA addresses |
| Roles | Customer, fulfilment operator, refund approver |
| Accounts | Separate synthetic account references for each role |
| Critical journeys | Browse, cart, checkout, order fulfilment and refund |
| Allowed operations | Initially passive discovery; approved synthetic orders only later |
| Data and cleanup | Disposable fixtures and an owner-approved reset procedure |
| Prohibited | Live payments, real customer data, external messages and production access |

If there are several accounts with the same role, identify whether they represent separate customers or tenants. That distinction changes the isolation tests.

```text
$testhero GUIDED

Set up a persistent QA project for my storefront and staff portal.
Confirm scope, roles, test-account references and allowed operations.
Do not run transactional tests yet. Reuse this project next time.
```

**Deliverables:** reviewed scope, local project ID, account mappings, execution preflight and unresolved access questions.

[Guided Tester](references/core/guided-tester.md) · [Project context](templates/project-context.md)

### 02 — Discover: understand the application before writing tests

> **Tester:** Can we generate all the tests from the URL?
>
> **TestHero:** I can observe the accessible screens and controls, but the interface alone cannot establish every business rule. What happens when two customers try to buy the last item?

With permission, TestHero explores the actual rendered application using the configured accounts. It records observed screens, navigation, controls, states and role-specific differences. It uses local domain knowledge to propose workflows and identify material gaps.

| Area | What to investigate |
|---|---|
| Catalogue | Search, filters, product information and availability |
| Product detail | Variant, price and stock |
| Cart | Quantity, totals, validation and recovery |
| Checkout | Address, shipping, simulated payment and order confirmation |
| Staff portal | Order queues, transitions and permissions |
| Returns | Eligibility, refund decisions and stock reconciliation |

A proposed workflow to confirm:

```mermaid
flowchart LR
    A[Browse products] --> B[Select available variant]
    B --> C[Cart and checkout]
    C --> D{Payment outcome}
    D -->|Failure or timeout| E[Recover or resolve]
    D -->|Verified success| F[Confirmed order]
    F --> G[Staff fulfilment]
    G --> H[Delivered]
    H --> I[Reviewed return or refund]
```

The diagram is a business hypothesis until the actual workflow and exception policies are confirmed. Inaccessible pages, missing selectors, unobserved states and unsupported widgets remain visible as coverage gaps. A static HTML prototype can demonstrate a workflow but cannot establish real backend authorization.

```text
$testhero DISCOVER

Inspect the authorized screens for each configured role.
Build a screen inventory, glossary, workflow and permission map.
Use relevant commerce, payment and inventory domain references.
Separate observed behaviour from inferred rules and unknowns.
Do not submit orders during passive discovery.
```

**Deliverables:** discovery snapshot, native knowledge graph, screen/control inventory, proposed workflows, risks and open decisions.

[URL discovery](references/core/url-discovery.md) · [Domain learning](references/core/domain-learning.md)

### 03 — Understand: decide what correct behaviour means

> **Tester:** The cart displays ₹2,500. Should the test assert that amount?
>
> **TestHero:** Not just because the screen says so. What are the approved unit price, quantity, shipping, tax, discounts and rounding rules?

For an illustrative synthetic fixture, suppose the owner approves an all-inclusive unit price of ₹1,200, quantity 2, a ₹100 shipping charge and no discount or additional tax. The independent expected total is ₹2,500. If the actual application shows ₹2,400, the test can detect the missing shipping charge.

| Rule candidate | Proposed expectation to confirm |
|---|---|
| Price and quantity | Total matches the approved independent example |
| Inventory | The last available unit cannot be allocated twice |
| Payment | A repeated success event cannot create duplicate orders or ledger effects |
| Fulfilment | Only authorized staff can perform permitted state transitions |
| Customer isolation | One customer cannot access another customer's order |
| Refund | Only the approved role may perform eligible refunds under the confirmed policy |

Unknown payment, refund and stock rules are decisions for the owner, not defaults for the AI to invent. TestHero's existing arithmetic oracles cover selected financial models; other calculations can use independently reviewed examples or the project's approved runner.

```text
$testhero DOMAIN-LEARN

Identify the rules behind pricing, stock, checkout, order states and
refunds. Ask me to confirm ambiguous policies. Record the source,
version and independent expectation for each applicable rule.
Do not derive expected results solely from the current application.
```

**Deliverables:** rule catalogue, independent test expectations, role/state matrix and owner decisions.

[Test design](references/core/test-design.md) · [Domain catalogue](references/domains/index.md)

### 04 — Design: turn risks into reusable test cases

> **Tester:** Do we need a test for every button?
>
> **TestHero:** Start with business outcomes and risk. A checkout that looks correct but creates two orders is a more serious problem than a minor spacing issue.

TestHero proposes cases at the cheapest reliable testing boundary: calculation, interface, integration or end-to-end browser flow. It covers positive, negative, boundary, role, exception and recovery paths where applicable.

| Example case ID | Test | Expected outcome |
|---|---|---|
| TC-001 | Valid cart with two items | ₹2,500 under the approved example |
| TC-002 | Quantity above available stock | Rejected without an invalid reservation |
| TC-003 | Competing purchases of last unit | At most one successful allocation |
| TC-004 | Duplicate payment event | No duplicate business effect |
| TC-005 | Customer attempts another customer's order | Access denied under approved policy |
| TC-006 | Staff attempts an invalid transition | No unauthorized state change |
| TC-007 | Refund request with insufficient permission | Denied; no refund issued |
| TC-008 | Mobile checkout and keyboard navigation | Applicable layout and focus expectations met |

These IDs are illustrative, not IDs in the installed repository. The actual project assigns stable IDs linked to requirement revisions and observed controls. Concurrency, API contracts and payment fault injection need suitable authorized fixtures and runners; unsupported checks remain manual or unresolved.

```text
$testhero DESIGN

Create a risk-ranked test catalogue from the confirmed rules and
discovery evidence. Include independent expected results, test data,
roles, preconditions, setup, steps and cleanup. Identify which tests
are executable with the current runner and which need manual review.
Show me coverage gaps and draft cases before execution.
```

**Deliverables:** persistent draft cases, requirements-to-test traceability, datasets, automation mapping and proposed smoke/core/extended selections.

[Test design](references/core/test-design.md) · [Testing discipline](references/core/testing-discipline.md)

### 05 — Review and approve: you remain in control

> **Tester:** I need to add a refund boundary case and correct the shipping expectation before the run.
>
> **TestHero:** Review and revise the drafts first. A confirmed business rule does not automatically approve the executable test.

Inspect the case intent, role, data, observed selector, expected result, side effects and cleanup. Add missing cases, edit incorrect ones and propose retirement of obsolete cases without deleting their history. Cases with changed requirements or locators need the applicable review again.

```text
$testhero REVIEW-CASES

Show the draft cases and rule-to-test coverage. Check for weak or
tautological assertions, missing negative paths, ambiguous locators
and unsafe side effects. Incorporate my decisions and prepare the
exact case snapshots for human approval. Do not approve or run them.
```

Use the CLI or optional local Workbench to review and approve the exact snapshot yourself. Approval is a human local attestation, not enterprise identity verification. See the [Codex review contract](workbench/CODEX.md#terminal-workflow) for the proposal preview, reviewed decisions and approval steps.

**Deliverables:** reviewed case catalogue, versioned expectations, selected human-approved snapshots and remaining manual obligations.

[Review-first testing](references/core/review-first-web-testing.md) · [Governance](references/core/governance.md)

### 06 — Execute: verify the approved business outcomes

> **Tester:** We have approved the checkout and staff scenarios. Run them against the QA build.
>
> **TestHero:** I will use the saved approved cases, check the environment and record actual results for each dataset. I will keep failures and cleanup outcomes visible.

Execution is deterministic: the local Python/Playwright runner uses the reviewed cases, accounts and assertions. It does not ask a second AI to decide whether each step passed. Only authorize mutations on isolated test data with an approved cleanup strategy.

```text
$testhero RUN

Prepare execution of the selected approved cases for build QA-001.
Check runtime, account references, target readiness and fixture cleanup.
Wait for my execution confirmation. Preserve first failures, dataset
results and private evidence under the approved evidence policy.
Generate the detailed HTML execution report.
```

For an existing approved project, the human operator can run the same cases directly from the terminal. Set `PID` to the actual project ID and `CASE_ID` to the selected approved case ID:

```bash
python "$TH/workbench/codex_cli.py" projects
python "$TH/workbench/codex_cli.py" run "$PID" --ids "$CASE_ID" --build QA-001 --confirm
```

Omit `--ids` only when you intend to execute all eligible approved cases. `--confirm` authorizes execution; it cannot replace missing case approval. Keep the same private database and runtime environment.

**Deliverables:** saved run ID, build, actual test and dataset results, assertion details, failure classification, cleanup outcomes and execution report.

[Execution](references/core/execution.md) · [CLI guide](workbench/CODEX.md)

### 07 — Read the report: turn results into decisions

> **Tester:** The suite has failures. Are they all application bugs?
>
> **TestHero:** An assertion mismatch is a candidate defect. A missing browser, expired session or invalid fixture may be a blocked scenario. I will preserve the evidence and separate the causes.

The runner generates a private standalone HTML execution report. It includes selected and executed instances, searchable case results, execution steps, expected versus actual where recorded, durations, datasets, browser/profile details, failure triage and permitted evidence.

| Example result | Meaning |
|---|---|
| PASS | The approved scenario was exercised and met its assertions |
| FAIL | An observed assertion mismatch; investigate before confirming a defect |
| BLOCKED | The intended verification could not complete |
| NOT RUN | An applicable scenario was not exercised |

The following is an **illustrative** report summary, not an actual run: 12 planned instances, 8 pass, 2 fail, 1 blocked and 1 not run. The unresolved cases remain in the denominator. A required blocked case prevents a complete release recommendation even if every executed assertion passes.

By default, a completed run's report is stored beside the private database:

```text
.testhero/
  workbench.sqlite3
  reports/
    RUN-ID/
      report.html
```

Use the actual `html_report` path returned by the CLI. Open the HTML locally in your browser; no Workbench server is required. For an existing completed run, set `RUN_ID` to the actual run ID and choose a new export filename:

```bash
python "$TH/workbench/codex_cli.py" runs "$PID"
python "$TH/workbench/codex_cli.py" run-report "$PID" "$RUN_ID" --out summary.html --public
```

The `--public` option generates an aggregate-only report for sharing. A detailed private report may contain business information and permitted screenshot evidence. Heuristic masking is not a guarantee of anonymization; never share raw evidence without appropriate review.

```text
$testhero TRIAGE

Review this saved run. Distinguish confirmed application defects,
harness issues, environmental blockers and unknown causes.
Show expected vs actual, reproduction, business impact and affected
cases. Preserve the original failures and propose targeted retests.
Do not change assertions to make the suite pass.
```

**Deliverables:** offline HTML report, failure investigation, confirmed defect records where justified, retest plan and unresolved coverage.

[Acceptance evidence](references/core/evidence-review.md) · [Workbench](workbench/README.md)

### 08 — Audit UI/UX: the application must also be usable

> **Tester:** Checkout works, but can customers use it on a mobile screen? Are errors understandable? Is keyboard navigation reliable?
>
> **TestHero:** These are distinct quality checks. A passing functional test is not proof of usability or accessibility.

TestHero's 100-point UI/UX framework spans UI, UX and QA categories. It combines reviewed manual checks with supported automated probes and approved screenshot baselines.

| Audit area | Example |
|---|---|
| Visual and design | Consistent components, readable text and reviewed visual differences |
| Responsive | Mobile and desktop viewport layout and overflow |
| Accessibility | Labels, keyboard/focus, local axe-core when provisioned, manual assistive technology |
| Workflow | Interaction efficiency, error handling and required states |
| Performance | Local Lighthouse observations and bounded workflow endurance |
| Release quality | Required evidence, applicability, defects and human-reviewed gates |

```text
$testhero

Configure a comprehensive UI/UX audit for this existing project.
Include required screens, roles, components, states and viewport profiles.
Propose accessibility, visual, responsive and workflow checks.
Use local Lighthouse and axe-core only if provisioned and authorized.
Present the audit cases and baselines for human review.
Generate the build-wide audit dashboard after approved execution.
```

Lighthouse and axe-core are optional local runtimes, not bundled scanners or external API calls. Real-device, screen-reader and full accessibility acceptance require separate verification. No score substitutes for mandatory evidence.

**Deliverables:** reviewed audit plan, applicability matrix, audit cases, visual comparisons, separate build-wide HTML assessment and unresolved release gates.

[UI/UX audit guide](references/ui-ux-audit/overview.md) · [Specialty coverage](references/core/specialty-coverage.md)

### 09 — Return next week: a new build changes the rules

> **Tester:** The store now offers free shipping above an approved threshold. Do I need to recreate all my tests?
>
> **TestHero:** No. Keep the previous cases and evidence. Review the changed pricing rule, its boundaries and dependent workflows, then update only the affected expectations.

The new policy could affect cart totals, checkout, order confirmation, reports and refunds. Confirm its exact threshold, eligibility and rounding. Test immediately below, at and above the boundary. Unchanged cases remain reusable; affected cases need revised expectations and approval.

```text
$testhero CHANGE

Compare the new approved requirements and application discovery with
the previous baseline. Identify affected rules, screens and cases.
Propose ADD, UPDATE, RETAIN, REVIEW or RETIRE-PROPOSED decisions.
Keep case IDs and execution history. Ask for approval of changed cases
and plan the required regression for QA-002.
```

When the approved suite is still valid and no changes require review, a human can rerun it directly:

```bash
python "$TH/workbench/codex_cli.py" run "$PID" --build QA-002 --confirm
```

No new AI inference is required for that deterministic CLI run. Codex-assisted analysis, test generation or interpretation still uses the host's AI usage allowance.

**Deliverables:** impact analysis, reviewed revisions, regression results, defect retests and comparable history.

[Persistent regression](references/core/persistent-regression.md)

### 10 — Release: what can we actually conclude?

> **Tester:** Can we release?
>
> **TestHero:** I can present the evidence, the applicable requirements, open defects and unresolved gates. The final decision belongs to the authorized reviewer.

A release assessment considers actual coverage, expected outcomes, current approvals, build comparability, required evidence, open defects and relevant manual obligations. Missing tests and unavailable environments are not passing evidence. Where a critical requirement remains unverified, the recommendation must reflect that gap.

```text
$testhero RELEASE

Assess this build using the approved requirements, execution history,
UI/UX audit, confirmed defects and evidence. Identify every mandatory
gate that remains unresolved. Recommend GO, CONDITIONAL GO, NO-GO or
INSUFFICIENT EVIDENCE with reasons. Do not approve deployment.
```

**Deliverables:** release assessment, unresolved gates, reviewer decisions, follow-up work and preserved evidence for future testing.

[Release governance](references/core/governance.md) · [Acceptance evidence](references/core/evidence-review.md)

---

## Run TestHero without ChatGPT or Codex

> **Tester:** We created and approved our test suite yesterday. Today a new QA build is ready. Do I need to open Codex again?
>
> **TestHero:** No. If the approved requirements, cases and execution configuration remain valid, reopen the same private test repository and run the existing suite directly.

You can use the CLI or the optional local browser-based Workbench without a signed-in AI session. Both use the same SQLite database and deterministic execution engine. Your application and its supporting services must still be available; standalone means independent of AI, not necessarily disconnected from the application network.

### Option A — Run from the terminal

Install the local runtime once using [Get started](#get-started). In a new terminal, restore the same private workspace, installed skill location and Python environment. The paths below follow the earlier example; substitute your actual paths:

```bash
cd "$HOME/qa-workspaces/my-app"
export TH="$HOME/.agents/skills/testhero"
source "$HOME/.venvs/testhero/bin/activate"
export TESTHERO_DB="$PWD/.testhero/workbench.sqlite3"
```

Supply any required test-account environment references through your approved local secret mechanism before execution. Do not paste passwords or session tokens into commands saved in shell history, prompts or reports. Renew expired authorized sessions through the normal human login process.

Find your existing project:

```bash
python "$TH/workbench/codex_cli.py" projects
```

Set `PID` to the actual project ID and inspect its configuration and cases:

```bash
python "$TH/workbench/codex_cli.py" project "$PID"
```

After checking the intended build, approved cases, target and cleanup, run all eligible approved cases:

```bash
python "$TH/workbench/codex_cli.py" run "$PID" --build QA-002 --confirm
```

Or set `CASE_ID` to an actual approved case ID and run only that case:

```bash
python "$TH/workbench/codex_cli.py" run "$PID" --ids "$CASE_ID" --build QA-002 --confirm
```

These are human-operated commands. Use the actual build identifier; `--confirm` records explicit execution authorization, not case approval. The runner rejects stale or missing approvals. Manual obligations still require their own evidence; executing the automated subset does not establish complete release coverage.

### Option B — Use the standalone local Workbench

Prefer a visual interface? With the same runtime and `TESTHERO_DB` configured, provision the optional Workbench dependencies once:

```bash
python -m pip install -r "$TH/workbench/requirements.txt"
```

Start the local application:

```bash
python "$TH/workbench/app.py"
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000) in your browser. Select your existing project, review the saved cases and approvals, select tests, enter the build identifier and confirm execution. View run history and results from the same private repository. You can also edit cases manually and review/approve the resulting snapshot, subject to the existing workflow. No model endpoint is required for these local operations.

Use only one local Workbench instance and avoid concurrent runs against the same store. Keep it bound to the local machine; this is a single-operator QA application, not a hosted multi-user service.

[Workbench documentation](workbench/README.md) · [CLI and approval guide](workbench/CODEX.md)

### Option C — Integrate with your CI/CD pipeline

The same deterministic runner can be integrated into an existing Jenkins, Azure DevOps or GitHub Actions pipeline without invoking an AI model.

Project-specific setup is required: use an authorized isolated test environment, the approved project and case snapshot, a private database and artifact strategy, provisioned runtime/browser, protected credential references, deterministic fixtures and cleanup, build-specific identifiers and explicit pipeline execution authorization. Prevent overlapping runs and preserve historical evidence. Use actual scenario results and mandatory manual/release gates rather than treating process exit status as complete acceptance.

Do not automatically approve new cases in CI. Do not upload private databases, browser sessions or detailed evidence to public artifacts. TestHero does not create a configured pipeline for your application merely by installing the skill.

### Read the results without AI

After a run, inspect the returned `html_report` path and open the private HTML report in a normal browser. The report is generated by the local runner, not an AI. List historical runs and optionally export an aggregate-only summary of a completed run:

```bash
python "$TH/workbench/codex_cli.py" runs "$PID"
python "$TH/workbench/codex_cli.py" run-report "$PID" "$RUN_ID" --out summary.html --public
```

Set `RUN_ID` to the actual completed run ID and choose a new output filename. Report regeneration does not rerun the application.

### When should you return to Codex?

Return for AI-assisted discovery of a new module, changed requirements, complex defect analysis, new scenarios or substantial test maintenance. For straightforward edits, use the existing manual review and approval workflow. Preserve previous case IDs and run history. Re-review affected expectations and approvals before running changed cases.

Routine regression remains a local execution task. No ChatGPT session, Codex session, secondary AI API key or AI inference call is required for rerunning eligible approved automated cases.

[Standalone contract](references/core/standalone.md) · [Persistent regression](references/core/persistent-regression.md) · [Acceptance evidence](references/core/evidence-review.md)

## One catalogue, multiple environments

> **Tester:** Our QA build passed. Can I reuse those same tests in UAT and staging?
>
> **TestHero:** Yes. Keep one functional master catalogue, and configure a named execution profile for each authorized non-production environment. Review the environment and its resolved cases independently before running.

```mermaid
flowchart TD
    A[Master requirements and functional test cases] --> B[Named environment profiles]
    B --> C[Development]
    B --> D[QA]
    B --> E[UAT]
    B --> F[Staging]
    C --> G[Local deterministic runner]
    D --> G
    E --> G
    F --> G
    G --> H[Environment-specific runs and HTML evidence]
    H --> I[Compare selected historical runs]
```

| Shared across profiles | Reviewed independently per profile |
|---|---|
| Logical applications, roles and account aliases | Actual URLs and authentication references |
| Master case IDs, revisions and test intent | Declared dataset and policy overrides |
| Approved business rules and parameterized assertions | Environment and resolved-case approvals |
| Local deterministic execution engine | Discovery, audit cases, visual baselines and run history |

The original Workbench project acts as the master. Managed execution projects retain exact resolved snapshots with the same functional case IDs. Master changes require synchronization; profile changes require separate profile review. Neither operation automatically approves changed tests. Production remains unsupported.

Once your master project has reviewed requirements and cases, use its actual project ID (`MASTER`) to create an environment group. Prepare a reviewed profile JSON file as described in the [multi-environment guide](references/core/environment-management.md). Set `GROUP` to the returned group ID, and `QA_PID` to the returned QA execution project ID.

```bash
python "$TH/workbench/codex_cli.py" env create "$MASTER" --reviewer "Human QA" --confirm
python "$TH/workbench/codex_cli.py" env set "$GROUP" qa qa-profile.json --reviewer "Environment owner" --confirm
python "$TH/workbench/codex_cli.py" env approve-profile "$GROUP" qa --reviewer "Environment owner" --confirm
python "$TH/workbench/codex_cli.py" project "$QA_PID"
```

After the human reviews and approves the exact resolved cases in that project, execute the selected profile without an AI session:

```bash
python "$TH/workbench/codex_cli.py" env run "$GROUP" qa --build QA-002 --confirm
```

Repeat configuration and approval for UAT using distinct URLs, account references and fixtures. Use `env status` to see synchronization and approval gaps, `env sync` to update the resolved catalogue, `env compare-profiles` to inspect differing configuration sections, `env compare-runs` to align exact historical case/dataset results, and `env campaign` to execute a reviewed list of environments sequentially. Specify actual build IDs and authorized selections. CI can use the same local commands.

The optional Workbench lists managed projects as `Master name [profile]`, displays environment readiness, and shows the target profile and URLs before execution. The environment manager is CLI-first; there is not a separate graphical profile editor. Baselines and audit cases stay in the individual environment projects. A stale master or profile blocks execution and review through both the existing core paths and the environment CLI.

**Isolation boundary:** profiles in a group must have distinct application/allowed origins and distinct credential/session reference names. Shared-origin deployments are not supported by this version. Actual infrastructure and data isolation require operator verification. Environment-specific business policy differences must use reviewed declared variables/datasets and an independent source, or a revised master case. No arbitrary new assertion code is injected by an override.

[Complete environment setup, approval, cloning, drift detection, CI and campaign guide](references/core/environment-management.md) · [Implementation verification](workbench/VERIFICATION-environments.md)

## Advanced local quality execution

> **Tester:** Our functional tests pass, but what about mobile screens, slow networks, API contracts and performance?
>
> **TestHero:** Select risk-based execution profiles, retain the same independently reviewed expectations and collect evidence for each required check. Reuse the approved cases across builds without an AI session.

```mermaid
flowchart TD
    A[Approved test catalogue] --> B[Explicit environment and browser profiles]
    B --> C[Functional and API checks]
    B --> D[Responsive and visual checks]
    B --> E[Local Lighthouse and axe adapters]
    C --> F[Private run evidence]
    D --> F
    E --> F
    F --> G[Human-reviewed quality gates]
```

| Capability | Available local implementation |
|---|---|
| Parallel execution | 1–4 workers for reviewed isolated anonymous read-only synthetic cases; other cases stay sequential |
| Browser/device matrix | Explicit case/profile drafts with source fingerprints and separate approvals |
| Responsive and accessibility | Viewport, containment, reflow, text-fit, orientation, touch, locale and emulated preferences; existing visual and axe probes |
| API and network | Scoped APIRequestContext assertions, network response observations, approved JSON mocks, abort/delay and Chromium throttling |
| Performance | Reviewed page/device Lighthouse budgets, scoped build comparison, renderer task timing and existing heap/DOM probes |
| Browser workflows | Synthetic file upload/download checks, popup handling, console checks, permission assertions |
| Diagnostics | Private local trace viewer, restricted verified synthetic GET JSON HAR fixtures |
| Larger suites | Deterministic case sharding and bounded fresh-context repetitions |

Once cases and environment profiles are configured and approved, execute a selected isolated synthetic case with two workers:

```bash
python "$TH/workbench/codex_cli.py" env run "$GROUP" qa --build QA-002 --ids "$CASE_ID" --workers 2 --synthetic-confirm --confirm
```

Configure explicit performance budgets against observed pages, then measure with locally installed Lighthouse and compare reviewed builds:

```bash
python "$TH/workbench/codex_cli.py" quality budgets "$PID" budgets.json --reviewer "Human QA" --confirm
python "$TH/workbench/codex_cli.py" audit lighthouse "$PID" "$SCREEN" QA-002 mobile --confirm
python "$TH/workbench/codex_cli.py" quality performance "$PID" QA-002
python "$TH/workbench/codex_cli.py" quality compare-performance "$PID" QA-001 QA-002
```

The [quality execution guide](references/core/quality-execution.md) explains the JSON inputs, limits, matrix approval, CI sharding and authorization requirements. These are local execution commands, not AI tools.

**Acceptance status:** 150 backend tests and three financial tests passed; 17 actual Chromium/API fixture outcomes matched their expectations, including six seeded faults. Actual browser HTTP navigation was blocked, preventing integrated network and HAR observations. Real Lighthouse/axe runtimes, Firefox/WebKit, authenticated targets and physical devices require further acceptance. Authenticated Lighthouse remains operator report import with review required, not automatic authenticated measurement. Physical-device automation, true browser zoom automation and full continuous soak/load testing are not implemented. See the [measured verification record](workbench/VERIFICATION-quality-v19.md). Do not infer production readiness from synthetic tests.

## Beautiful offline reports

> **Tester:** How can I share the results with a product owner who does not use Codex?
>
> **TestHero:** Open the standalone HTML report. It contains the actual run evidence and clearly distinguishes passing, failed, blocked and unexecuted tests.

TestHero generates responsive, searchable, offline HTML reports with a consistent visual system, status distribution, planned-instance pass ratio, navigation, scoped tables and print styling. Detailed run reports retain individual steps, datasets, failure reasons and permitted private synthetic evidence. The UI/UX audit report retains all 100 core check definitions, applicability, release gates, responsive matrices, performance observations and historical assessments.

| Report | Use it for |
|---|---|
| Run report | Investigate one saved run with exact case revisions, steps and evidence |
| Build quality report | Review current functional catalogue, exact build, approvals, latest attempts, UI/UX and reviewed performance budgets |
| UI/UX audit | Review the separately calculated audit score, coverage, heatmaps and mandatory gates |
| Aggregate-only summary | Share numeric status counts without project names, case IDs, build IDs, screenshots or raw private evidence |

Open the optional Workbench **Quality & reports** tab to download build reports, inspect local runtime availability, review performance budget JSON or export explicit browser matrix drafts. Drafts still require import and human approval.

```bash
python "$TH/workbench/codex_cli.py" run-report "$PID" "$RUN_ID" --out run.html
python "$TH/workbench/codex_cli.py" quality report "$PID" QA-002 --out quality.html
python "$TH/workbench/codex_cli.py" quality report "$PID" QA-002 --out summary.html --public
python "$TH/workbench/codex_cli.py" quality readiness --launch
```

Reports do not rerun the target or use AI. A new build quality view preserves stale, missing and interrupted outcomes rather than reusing incompatible passes. It never invents a combined release score. Actual release approval remains with the authorized reviewer.

**Measured verification:** 158 backend tests and three financial tests passed. The redesigned reports were rendered in actual Chromium at 320, 390, 768 and 1440 CSS pixels; the synthetic run report's filters and case expansion passed. Bounded same-session closed-state dwell detects unexpected reopening. The structured browser-zoom manual context requires actual operator attestation. Actual automated true zoom, live authenticated browser execution, Lighthouse, axe-core, Firefox/WebKit, physical devices and sustained load remain blocked or not run where the local prerequisites are unavailable. No synthetic result is represented as live application acceptance.

[Report studio and acceptance guide](references/core/report-studio.md) · [Measured verification](workbench/VERIFICATION-report-v20.md)

## Manage the QA lifecycle, not just the test run

> **QA manager:** Which requirements and critical business risks remain unverified for this release? What is the evidence for closing each defect?
>
> **TestHero:** Freeze the release and test-cycle scope, bind reviewed runs to the actual deployment evidence and preserve every unresolved obligation.

```mermaid
flowchart TD
    P[Canonical project and requirements] --> R[Reviewed release scope]
    R --> C[Test cycles and case assignments]
    C --> E[Approved environment and deployment evidence]
    E --> T[Standalone execution and actual run attachment]
    T --> D[Defect investigation, retest and risk review]
    D --> Q[Release coverage, gates and reviewed assessment]
```

Open the local **Releases & cycles** and **Environment manager** tabs, or use the deterministic CLI. The manager is still a single-operator local Workbench, not an enterprise multi-user ALM platform.

| QA leadership capability | Current implementation |
|---|---|
| Release planning | Frozen requirements, critical scope, explicit exclusions, unplanned case coverage and required gates |
| Test cycles | Smoke, SIT, regression, UAT and acceptance with target profile, exact reviewed cases/datasets, build and owner |
| Build provenance | Operator-attested deployment ID and artifact SHA-256 bound to managed execution; actual deployed identity needs independent verification |
| Defects and risks | Evidence-linked defect lifecycle, compatible retest, reviewed supersession and risk records |
| Management evidence | Distinct execution coverage, executed pass rate, planned pass ratio, verified requirements, unresolved obligations, effort observations and mixed-attempt investigation |
| Environment management | Reviewed profile creation/update/clone, sync and approval via local Workbench and CLI |
| API contracts | Existing APIRequestContext checks plus bounded independently reviewed JSON schema subset |
| Reliability | Cooperative case-boundary cancellation, explicit recovery, private backup and restore with checksums |

```bash
python "$TH/workbench/codex_cli.py" manage --help
python "$TH/workbench/codex_cli.py" manage create "$PID" release.json --confirm
python "$TH/workbench/codex_cli.py" manage cycle "$PID" "$RELEASE" cycle.json --confirm
python "$TH/workbench/codex_cli.py" manage summary "$PID" "$RELEASE"
python "$TH/workbench/codex_cli.py" manage report "$PID" "$RELEASE" --out release.html
```

Use actual reviewed IDs, versions and configuration; the [QA Manager guide](references/core/qa-management.md) includes the JSON contracts, execution, attachment, defect workflow, backup and restore. Release reports never grant deployment permission. Missing, stale, blocked and interrupted evidence stays unresolved; later interrupted audit attempts cannot reuse earlier passes. A complete passing selected cycle does not establish coverage outside its scope.

### Benchmark Lab: prove test quality independently

Run the fixture contract self-check, then generate a blinded challenge across commerce, banking, gold loans, fund administration, internal audit and SaaS:

```bash
python evals/benchmark_lab.py self-check
python evals/benchmark_lab.py generate /private/new-benchmark
```

The lab contains 12 seeded faulty policy outputs and six clean controls. Supply only the challenge to the skill/model being evaluated in a separate isolated context; retain the reviewer key privately. Actual response and independent scoring are required. This is a synthetic output-policy benchmark, not six full browser applications or measured agent defect-detection effectiveness.

**Measured local verification:** 176 backend tests, three financial tests, both release report variants at four viewport widths and four actual loopback API contract outcomes. All 100 core audit definitions are preserved. The 32 original Codex evaluations remain NOT RUN because Codex was unavailable; ten additional business-coverage, six observation-learning and seven conversational Dual evaluations are also NOT RUN. Actual authenticated browser acceptance, Firefox/WebKit, Lighthouse, axe-core, device/AT/zoom and sustained load are not established here. Runtime requirements use consistent pinned direct versions; cross-platform transitive lock and installation acceptance remain separate. The [capability registry](references/core/capability-registry.md) replaces outdated capability assumptions in historical instructions. See the [QA leadership backlog disposition and measured evidence](workbench/VERIFICATION-manager-v21.md) for explicit P0–P2 implementation and acceptance boundaries.

## Try the local demo

Want to learn the flow without using a customer application? The repository includes a disposable two-portal maker/checker fixture with a prepared test scenario. It is separate from the fictional jewellery story.

Follow the [synthetic two-portal demo instructions](workbench/README.md#first-test-synthetic-two-portal-demo). Start the fixture and optional Workbench in your private workspace, inspect the two configured roles, approve the prepared case yourself and run it. The fixture exercises submission and approval across two local sites and supports a reset. It is not a production authentication or security example.

For the terminal-only journey, see the [Codex guide](workbench/CODEX.md). Actual browser access and installed dependencies are required; a blocked demo must be reported as blocked.

## Business-first coverage: no special prompt required

Invoke `$testhero` for a new project, or ask naturally to review existing tests, map a module or identify what is missing. The skill learns the business, maps use cases and required scenarios independently of the existing suite, maps actual assertions to scenario obligations, performs a separate review pass, reports coverage gaps and proposes improvements before execution. Unknown business rules and inaccessible areas are explicit. Reviewed scope and coverage are separate from executable-case approval and run authorization. Unchanged approved regression remains deterministic without AI.

The [business coverage contract](references/core/business-coverage.md) defines the metrics and review workflow. The [native coverage CLI](references/core/business-coverage-cli.md) implements preview, import, review, status, gap dispositions, impact, immutable snapshots, private HTML/JSON/CSV and aggregate-only HTML/JSON reports in the existing local database. The [enhanced architecture](references/core/business-coverage-architecture.md) now includes P3 [Business coverage Workbench and release integration](references/core/business-coverage-workbench.md): interactive business tree, assertion traceability, gap review, snapshots, and exact reviewed release binding. New mapped releases require a design/plan gate plus attached assertion evidence; legacy and direct regression remain unchanged. P4 adds a [blinded coverage benchmark](references/core/business-coverage-evaluation.md). The benchmark self-check passed (exact committed file hash verified); the final P1–P12 CI run passed the coverage suite and synthetic Chromium coverage fixture; actual agent scoring and real-project acceptance remain unestablished. See the [current acceptance record](workbench/VERIFICATION-dual-copilot.md). Use the actual existing project ID and an operator-confirmed private map.

## Choose your testing task

You do not need to repeat the whole journey every time.

| If you want to... | Say to Codex |
|---|---|
| Start with only a URL | `$testhero GUIDED` |
| Review a PRD or existing specification | `$testhero REVIEW` |
| Design a test strategy | `$testhero PLAN` |
| Learn an unfamiliar business | `$testhero DOMAIN-LEARN` |
| Write test cases | `$testhero DESIGN` |
| Inspect the quality of existing tests | `$testhero REVIEW-CASES` |
| Implement an authorized fix test-first | `$testhero AUTOMATE` — explicitly authorize implementation |
| Explore a reported defect | `$testhero TRIAGE` |
| Retest a correction | `$testhero RETEST` |
| Execute approved regression | `$testhero RUN` |
| Check UI/UX and visual regression | `$testhero` — request a UI/UX audit |
| Review a new build or requirement | `$testhero CHANGE` |
| Assess release readiness | `$testhero RELEASE` |

For a test-first implementation, confirm the public behavior, run a relevant failing assertion, make only the authorized minimal change, and verify the same assertion. For QA-only work, do not modify the target. [Testing discipline](references/core/testing-discipline.md) also covers flaky tests, reviewable locator repairs, seeded-fault experiments and suite curation.

## Domain knowledge

The 88 bundled knowledge references are available locally. Select only the applicable packs, rather than loading the entire library.

| Family | Count | Examples |
|---|---:|---|
| Original QA packs | 12 | Banking, payments, audit, KYC/AML, accounting, vision AI |
| Industry references | 28 | Retail, healthcare, insurance, education, logistics, manufacturing, PE/HF |
| BFSI specializations | 12 | Retail banking, NBFC lending, gold loans, microfinance, treasury |
| Fund administration | 20 | Investor onboarding, closings, capital calls, equalization, NAV, distributions |
| Business modules | 16 | CRM, HRMS, ERP, procurement, inventory, access, analytics |
| **Total** | **88** | Select relevant references |

The [extended QA domain catalogue](references/domains/producthero/QA-GUIDE.md) includes 226 proposed testing focus areas. For example, a gold-loan project can combine BFSI, NBFC lending, gold loans and audit references; a fund administration project can combine PE/HF, commitments, capital calls and equalization. These are knowledge inputs, not pre-executed tests or approved regulatory rules. ProductHero installation is not required.

## What TestHero can and cannot do

| Capability | Scope |
|---|---|
| Business analysis and test design | Native skill guidance with human-confirmed expectations |
| Persistent browser tests, visual regression and offline reports | Existing deterministic local runner |
| UI/UX audit | 100 core checks with manual and supported automated verification |
| Financial expectations | Selected independent arithmetic models and approved fixtures |
| API, database, native mobile, load and other specialty testing | Planning and review guidance; execution through an existing authorized compatible project runner where available |
| Lighthouse and axe-core | Optional local runtime provisioning required |
| Actual device and assistive technology testing | Human/device verification required |
| ChatGPT reasoning-only use | Provide the skill files and approved project context; host execution support varies |

**No separate token purchase:** the public repository can be cloned without a GitHub personal access token. TestHero does not require a secondary AI API key or external model. Codex sign-in and usage allowances still apply to AI-assisted work. Your target application may require credentials, provided through authorized local references. Python, Playwright, SQLite and Pillow remain local execution dependencies; optional Workbench uses FastAPI/Uvicorn.

Use an existing saved suite for repeated regression instead of asking an AI to regenerate it every time. Load only relevant local references for analysis. If you ask for reasoning without execution, TestHero should leave actual test outcomes NOT RUN.

## Update TestHero

If you cloned the repository as above, return to that checkout. Check for local changes and confirm you are on main before updating:

```bash
cd /path/to/TestHero
git status
git branch --show-current
git pull --ff-only origin main
python3 scripts/install.py --upgrade
```

Use the original installation destination for project-only installations. The installer backs up the existing skill and preserves the separate project database; do not keep project data inside the skill directory. Restart Codex if needed. An upgrade does not automatically approve new test expectations.

## Verification and documentation

The repository contains synthetic regression evidence and planned agent evaluations. Full live authenticated application, actual Codex behavior, local Lighthouse/axe-core, cross-browser/device and assistive-technology acceptance must still be verified in the intended environment. No unexecuted test is a pass.

For maintainer checks from the source checkout, with the appropriate runtime active:

```bash
python scripts/validate.py
python scripts/audit_standalone.py
python scripts/audit_ui_preservation.py
python scripts/acceptance.py --live --out acceptance-local.json
```

Keep private databases, session files, credentials, client documents and raw evidence outside the public skill repository. Review and share aggregate-only reports by default.

[Skill](SKILL.md) · [Technical CLI guide](workbench/CODEX.md) · [Reference guide](REFERENCE-GUIDE.md) · [Test discipline](references/core/testing-discipline.md) · [Specialty coverage](references/core/specialty-coverage.md) · [Research provenance](references/core/testing-references.md)

## License

[Apache License 2.0](LICENSE).

## Operator-led learning — Shadow, Dual, continuous and cross-role (P5–P8)

Use TestHero to learn from an authorized human-operated synthetic browser session, not only from crawling and requirements. A reviewed static plan defines allowed route, control and optional endpoint aliases; the observer records only those aliases, event types, status-code buckets and bounded sequence metadata. No typed values, text, credentials or network payloads. The operator arms the fresh headed browser after sign-in; the optional Workbench only previews plans and reviews observations, never starts recording remotely.

Shadow is passive. Dual prints deterministic contextual candidate checks during the human session. Learn and compare completed comparable sessions, review candidates, export a private handoff for existing LEARN/MAP/DESIGN, and explicitly link chronological synthetic cross-role sessions. No unattended AI, automatic replay, automatic coverage credit, complete discovery or production monitoring. See the [operator learning guide](references/core/observation-learning.md). P5–P8 focused unit/API tests and the synthetic Chromium event-capture fixture passed in final CI; full headed operator and real-project acceptance remain pending.

## Conversational Dual QA copilot (P9–P12)

A persistent session-linked discussion in the active TestHero/Codex conversation, with a local Workbench transcript/checkpoint bridge, human-reviewed rule candidates, deterministic risk-first recommendations and incremental manual draft test preview/export. The Workbench does not invoke a model. A human starts the observation and authorizes private context handoff; the active model reasons at explicit checkpoints and records assistant drafts. Candidate review is not canonical rule confirmation, test approval or execution authority. See the [Dual copilot guide](references/core/dual-copilot.md). P9–P12 focused tests and synthetic Chromium Dual UI acceptance passed in final CI; actual model reasoning and real-project acceptance remain pending. See [verification](workbench/VERIFICATION-dual-copilot.md).

## Intelligent Auto Explore and test intelligence (P13–P30)

The root [README business journey](README.md#follow-one-application-from-first-test-to-release) extends Aurelia Studio through P30. The retailer is a teaching example, not an executed integration. Reproduce actual repository behavior using [the synthetic fixtures](README.md#try-the-executable-synthetic-fixtures).

Continue the same private project, current discovery, independently reviewed business map and authorized fixture. Prepare exact private JSON contracts from [Auto Explore](references/core/auto-explore.md) and [Test intelligence](references/core/test-intelligence.md); use actual returned IDs/tokens and new output files. The active skill proposes contracts; native logic validates them. Human confirmation flags must reflect explicit decisions.

~~~bash
python "$TH/workbench/codex_cli.py" intelligence inspect "$PID" "$RID" --confirm-private --out inventory.json
python "$TH/workbench/codex_cli.py" intelligence campaign-preview "$PID" campaign.json
python "$TH/workbench/codex_cli.py" intelligence campaign-save "$PID" campaign.json --token "$CAMPAIGN_TOKEN" --confirm
python "$TH/workbench/codex_cli.py" intelligence campaign-show "$PID" "$CAMPAIGN"
python "$TH/workbench/codex_cli.py" intelligence reserve-branch "$PID" "$CAMPAIGN" reservation.json --confirm
~~~

Independently provision/reset the actual fixture (not merely rename it), save the returned exact plan privately, and launch from a human terminal. Supported synthetic writes require separate --confirm-writes authorization and must comply with the exact explorer write policy; no live payments or refund transfers. After actual fixture disposition, attach the exact stopped run.

~~~bash
python "$TH/workbench/codex_cli.py" explore run "$PID" branch-plan.json --token "$BRANCH_TOKEN" --confirm
python "$TH/workbench/codex_cli.py" intelligence resolve-branch "$PID" "$CAMPAIGN" "$FIXTURE" disposition.json --confirm
~~~

Prepare reviewed data levels, independent source-linked expectations and explicit scenario assertion contracts. Preview, review and export complete unapproved drafts:

~~~bash
python "$TH/workbench/codex_cli.py" intelligence matrix matrix.json --out matrix-result.json
python "$TH/workbench/codex_cli.py" intelligence oracle oracle.json
python "$TH/workbench/codex_cli.py" intelligence generate-preview "$PID" generation.json --out generation-preview.json
python "$TH/workbench/codex_cli.py" intelligence generate-save "$PID" generation.json --token "$GENERATION_TOKEN" --confirm
python "$TH/workbench/codex_cli.py" intelligence batch-show "$PID" "$BATCH"
python "$TH/workbench/codex_cli.py" intelligence batch-review "$PID" "$BATCH" batch-review.json --confirm
python "$TH/workbench/codex_cli.py" intelligence export "$PID" "$BATCH" --confirm-private --out reviewed-drafts.json
python "$TH/workbench/codex_cli.py" cases "$PID" reviewed-drafts.json --confirm
~~~

Review source correctness, preconditions, synthetic data, manual steps and cleanup independently. Import persists unapproved cases, not coverage or execution approval. Update and review the canonical business map with exact imported case revisions, assertions and datasets. Approve executable snapshots separately and authorize each run. Mutation/interactive generation stays manual; only supported observed read-only paths compile automatically.

For P30, keep the owner key separate from the tested agent context. See [benchmark contract](references/core/test-intelligence.md#4-validate-effectiveness-independently) and [measured verification](workbench/VERIFICATION-test-intelligence.md). The 71 planned behavioral evaluations remain NOT RUN. Runtime fixture acceptance is not measured AI reasoning or real-project test quality.

