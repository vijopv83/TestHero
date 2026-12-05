# TestHero

**Business-first QA intelligence. Learn what to test, measure coverage, and run approved tests repeatedly.**

TestHero is a standalone AI skill for Codex with a persistent, local quality engineering runtime. Start with a URL, a specification, an existing test suite, an authorized demonstration or a new release. TestHero learns the intended business independently, challenges the existing tests, exposes gaps, and helps you design reusable tests with independent expected outcomes.

No separate AI API key, external skill, nested agent, MCP server or hosted reporting service is required. The active Codex conversation supplies reasoning; the local runtime supplies deterministic execution and evidence. Codex sign-in and usage allowances still apply.

[Get started](#get-started) · [Business coverage](#business-first-coverage) · [Shadow and Dual Mode](#shadow-and-dual-mode) · [Choose a task](#choose-a-testing-task) · [Run without AI](#run-without-ai) · [Release governance](#release-governance) · [Verification](#verification-and-limits) · [Detailed usage guide](USAGE-GUIDE.md)

## Why TestHero?

| Question | TestHero's approach |
|---|---|
| What should we test? | Independently map business use cases, rules, actors, states and exceptions. |
| Are existing tests sufficient? | Review actual assertions and datasets against business obligations, not test titles or case counts. |
| Can TestHero learn from a tester? | Observe a controlled synthetic session, discuss behaviour, and preserve candidate knowledge. |
| What should we test next? | Rank confirmed coverage gaps and unconfirmed hypotheses separately, by risk. |
| Can we reuse the suite? | Persist approved case revisions, independent expectations and run evidence locally. |
| Can we release? | Review frozen scope, current plans, attached evidence, defects, risks and quality gates; humans retain release authority. |

## How the skill works

The default for new or changed scope and existing-suite coverage review is already baked into [SKILL.md](SKILL.md). You do not need a custom master prompt.

**Learn → Map → Design → Review → Coverage → Improve**

Only when authorized, continue to **Approve → Execute → Report → Regress**.

~~~mermaid
flowchart TD
    A["Requirements, code, existing tests, domain knowledge"] --> L[Learn intended business]
    B["Authorized discovery and human demonstrations"] --> L
    L --> M[Map use cases and obligations]
    M --> D[Design or inspect existing tests]
    D --> R[Challenge expected outcomes and assertions]
    R --> C[Calculate coverage and identify gaps]
    C --> I[Propose improvements]
    I --> H[Human scope and case review]
    H --> E[Authorized deterministic execution]
    E --> P[Reports and release evidence]
    P -->|Unchanged approved regression| E
    P -->|Changed scope| L
~~~

An existing-suite coverage review does not generate or execute tests unless requested. A focused retest, triage or audit remains focused. Unchanged approved regression does not require rediscovery or another AI session.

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

I have an application and an existing test suite.
Understand the business, map the use cases and identify coverage gaps.
Do not execute tests or change the application.
~~~

For a new application, simply ask: “Start Guided Tester. I have a QA URL.” For an existing project, ask TestHero to resume the same project instead of creating a new one. A URL alone is enough to begin onboarding, not permission to explore or execute everything.

TestHero establishes the authorized non-production environment, roles, synthetic account aliases, permitted actions, independent sources and fixture cleanup. Provide credential reference names, not secrets. See [Guided Tester](references/core/guided-tester.md) and [Codex CLI guide](workbench/CODEX.md).

## Business-first coverage

The business map is independent of the existing tests:

~~~text
Module
  Process
    Use case
      Scenario
        Atomic expected outcome / obligation
          Case revision + specific assertion + dataset
~~~

Cross-link business-rule and requirement revisions, actors, permissions, states, configurations, integrations, risks and source evidence. An adequate mapping requires an applicable scenario, reviewed independent expectation and actual current assertion—not a matching title.

Example (illustrative, not verified coverage): a capital call submission may require an independent calculation, remaining commitment validation, authorization, duplicate prevention and no unintended ledger or notice side effects. A single passing UI test that checks a success banner does not establish these obligations.

| Coverage measure | What it means |
|---|---|
| Design | Reviewed applicable obligations with adequate assertion mappings. |
| Automation | Applicable obligations covered by adequate automated assertions. |
| Execution | Required mapped cases/datasets executed with compatible evidence for a selected build. |
| Verified | Required mapped assertions supported by current compatible passing evidence and approval. |

TestHero reports counts and denominators independently. Unknown applicability, inaccessible scope, weak mappings, stale evidence and reviewed exclusions remain visible. No selected build means execution/verified coverage is not assessed. A zero applicable denominator is not 100%. Accepted risk never creates coverage credit.

Use the **Business coverage** Workbench views: Business map, Traceability, Coverage gaps, Review and History. Native preview/import/review, gap disposition, impact and immutable snapshot commands share the canonical SQLite database.

~~~bash
# Set PID to the actual existing project ID.
python "$TH/workbench/codex_cli.py" projects
python "$TH/workbench/codex_cli.py" coverage status "$PID"
python "$TH/workbench/codex_cli.py" coverage gaps "$PID"
python "$TH/workbench/codex_cli.py" coverage impact "$PID"
python "$TH/workbench/codex_cli.py" coverage report "$PID" \
  --out aggregate.html --public
~~~

The private map must first be prepared, previewed and explicitly imported and reviewed by a human. Use the [coverage contract](references/core/business-coverage.md), [native CLI guide](references/core/business-coverage-cli.md), [map example](templates/business-coverage-example.json) and [release integration guide](references/core/business-coverage-workbench.md). Do not import the synthetic example as real client coverage.

## Shadow and Dual Mode

Learn from a human demonstrating the actual application, instead of relying only on requirements or bounded URL discovery.

| Mode | Behaviour |
|---|---|
| Shadow | Passive recording of approved route/control/endpoint aliases in a human-operated headed Chromium session. |
| Dual — passive | Same observation; conversational agent responds to operator questions at explicit checkpoints. |
| Dual — proactive | Surface contextual candidate questions during analysis checkpoints; the recorder also prints deterministic suggestions. |
| Dual — guided | Recommend the next business rule, coverage gap or test-design action at a checkpoint. |

### Start an operator-led session

Ask in Codex: “$testhero Shadow Mode. Learn this authorized synthetic workflow while I demonstrate it.” Or: “$testhero Dual Mode. Discuss the business rules with me as I test.”

Prepare an explicitly reviewed static capture plan from [the observation template](templates/observation-plan-example.json). The human operator launches and arms the recorder in a separate terminal using the same private database.

~~~bash
python "$TH/workbench/codex_cli.py" observe preview "$PID" private-plan.json
# Human reviews exact scope and preview token before running:
python "$TH/workbench/codex_cli.py" observe record "$PID" private-plan.json \
  --token "$PREVIEW_TOKEN" --confirm
~~~

Complete sign-in while observation is off, then type ARM only after confirming the synthetic role and scope. Maximum armed session: 60 minutes, 5,000 events, four tracked tabs. Scope is the exact configured app origin; only reviewed static paths/selectors are captured. Third-party requests and WebSockets are blocked. No typed values, raw DOM text, credentials, screenshots, network bodies or cookies are recorded by this observer. These restrictions do not constitute a complete network sandbox or DLP guarantee.

### Have a QA conversation

The **active TestHero/Codex chat is the reasoning agent**. The optional Dual QA copilot Workbench preserves conversation history and provides an explicit checkpoint/reply bridge; it does not invoke or stream a separate AI model.

> **TestHero:** What happens if a submitted request exceeds the available limit?  
> **Operator:** It should be rejected without creating a second record.  
> **TestHero:** What independent source confirms that rule? Should we also check the ledger, approval queue and notification side effects?

The discussion is illustrative. A spoken explanation, a UI result or a successful HTTP response does not verify an intended rule. Candidate knowledge remains proposed until independently reviewed. Conflicting statements require resolution; a candidate's acceptance for design is distinct from canonical business-rule approval.

Use the Workbench's Conversation, Business knowledge, Next best tests and Draft tests views or the native Dual CLI:

~~~bash
python "$TH/workbench/codex_cli.py" dual --help
python "$TH/workbench/codex_cli.py" dual threads "$PID"
python "$TH/workbench/codex_cli.py" dual show "$PID" "$THREAD"
~~~

The conversation supports actual operator statements, checkpoint references, assistant drafts, scoped knowledge, human source attestations, risk-first recommendations and manual draft previews/exports. The skill manages the checkpoint workflow in the active conversation; no automatic model dispatch, browser replay, test approval or execution occurs.

### Learn across sessions and roles

- Aggregate selected completed sessions, compare comparable builds and distinguish newly observed from not reobserved. Not reobserved never means removed.
- Review candidate checks and export a private learning handoff for the existing business map and draft case workflow.
- Link chronological sessions across roles or portals using human-attested synthetic correlation (e.g. Maker → Checker → Maker). This proposes cross-role authorization, duplication, interruption and reconciliation tests; it is not automatic entity correlation or executed E2E evidence.

[Operator-led learning](references/core/observation-learning.md) · [Conversational Dual guide](references/core/dual-copilot.md)

## Intelligent Auto Explore

For state-aware exploration beyond ordinary URL discovery, ask TestHero to **AUTO-EXPLORE** an independently reviewed workflow. The active conversation proposes a finite state/action graph with synthetic data, explicit account and role transitions, independent expected probes, requirement/obligation links and permitted actions. The native runtime chooses the next eligible reviewed action based on risk, uncovered obligations and observed state, records durable intent, stops on mismatch/ambiguity or stale context and preserves unexplored paths.

The **Intelligent auto explore** Workbench supports preview, history, state journey, reviewable findings and private draft handoff. Execution remains human-terminal only; read-only by default in a proposed plan, with separate explicit authorization for isolated synthetic form writes. No arbitrary agent action discovery, automatic retries, fixture reset, coverage credit, case approval or confirmed defect. See [Auto Explore guide](references/core/auto-explore.md) and [verification](workbench/VERIFICATION-auto-explore.md). This capability is separate from the existing bounded tab/URL discovery.

## Explore-to-test intelligence

The **Test intelligence** Workbench connects completed discovery, independently reviewed business scope, Auto Explore plans and draft tests. It classifies candidate controls, builds an evidence-tagged business/state graph, proposes risk-ranked branches, computes independent arithmetic expectations and generates finite constraint-aware singleton/pairwise matrices.

Generate complete unapproved cases with explicit obligation/component assertions, source, synthetic data, preconditions, steps and cleanup. Exact observed read-only paths compile to native automated cases; mutation or unsupported paths remain manual drafts. Duplicate signatures and missing components are visible. The human reviews exact previews and batches, then imports accepted drafts through the existing catalogue; coverage mapping, case approval and run authorization remain separate. No second model or automatic target actions.

See [Test intelligence guide](references/core/test-intelligence.md) and [verification](workbench/VERIFICATION-test-intelligence.md). For real-project measurement, the owner prepares a private independently labelled inventory and keeps its answer key separate from the agent.

## Choose a testing task

Natural-language intent is sufficient. Optional mode labels are reasoning routes, not all native CLI commands.

| What you want | Example in Codex |
|---|---|
| Onboard a URL | $testhero GUIDED |
| Review a specification | $testhero REVIEW |
| Learn business rules | $testhero DOMAIN-LEARN |
| Generate test drafts from reviewed business obligations and exploration | $testhero Generate tests from my reviewed business map and discovery using test intelligence. |
| Explore reviewed business states autonomously | $testhero AUTO-EXPLORE |
| Explore authorized screens | $testhero DISCOVER |
| Map business coverage | $testhero Map this module independently and review coverage. |
| Review existing tests | $testhero REVIEW-CASES |
| Design missing tests | $testhero DESIGN |
| Observe a demonstration | $testhero SHADOW |
| Discuss while testing | $testhero DUAL |
| Compare learned workflows | $testhero OBSERVE-LEARN |
| Link roles and portals | $testhero JOURNEY |
| Investigate a failure | $testhero TRIAGE |
| Retest a fix | $testhero RETEST |
| Review changed scope | $testhero CHANGE |
| Run approved cases | $testhero RUN |
| Assess UI/UX | $testhero Audit the authorized UI and accessibility scope. |
| Assess release readiness | $testhero RELEASE |

For QA-only work, do not modify the target. Test-first implementation requires separate authorization, a real failing assertion and subsequent verification. [Testing discipline](references/core/testing-discipline.md).

## Run without AI

Design and review once; repeat unchanged, approved tests deterministically.

~~~bash
python "$TH/workbench/codex_cli.py" projects
python "$TH/workbench/codex_cli.py" project "$PID"
python "$TH/workbench/codex_cli.py" run "$PID" \
  --ids "$CASE_ID" --build QA-002 --confirm
python "$TH/workbench/codex_cli.py" runs "$PID"
~~~

Omit --ids only if you intend to run all eligible approved cases. Human case approval, environment/profile approval where applicable, actual run authorization, valid account references and isolated fixtures are separate prerequisites. Advanced or mutating actions have additional synthetic isolation and cleanup gates. Do not use confirmation flags on a human's behalf.

| AI-assisted work | Deterministic local work |
|---|---|
| Business discovery and deeper discussion | Execute saved approved cases |
| Scenario design and assertion challenge | Calculate coverage from reviewed mappings |
| Complex failure analysis and change review | Run selected regression cases and record evidence |
| Independent business-rule elicitation | Generate offline reports and retain history |

### Optional local Workbench

~~~bash
python -m pip install -r "$TH/workbench/requirements.txt"
python "$TH/workbench/app.py"
~~~

Open [http://127.0.0.1:8000](http://127.0.0.1:8000). The Workbench shares the same database and local runner as the CLI. It is a single-operator application, not a multi-tenant SaaS, enterprise identity service or background AI agent.

Navigation includes Applications & roles, Discover & understand, Intelligent auto explore, Requirements, Shadow & dual learning, Dual QA copilot, Business coverage, Test cases & review, Execution history, Releases & cycles, Environment manager, Quality & reports, Audit history and AI handoff.

### CI/CD and multiple environments

Reuse approved snapshots with the supported local CI runner. The environment manager supports named profiles, a functional master catalogue, environment-specific execution evidence and drift/approval guards. Distinct origins and credentials/session references are required. Environment-resolved cases are not automatically equivalent to the anchor business map.

[Environment management](references/core/environment-management.md) · [CLI and CI workflow](workbench/CODEX.md) · [Detailed operational examples](USAGE-GUIDE.md#run-testhero-without-chatgpt-or-codex)

## Release governance

QA Manager freezes release requirements and planned cycle instances. New releases on mapped projects require explicit business coverage binding. The design/plan gate requires current reviewed scope and exact critical/high assertion case/dataset plans in active anchor cycles. Release assessment also requires attached compatible assertion evidence, not unrelated passing runs.

An unresolved coverage gate blocks full managed-cycle execution; an explicitly authorized strict diagnostic subset may run without waiving release readiness. Pre-existing legacy/unmapped non-opt-in releases and direct approved regression retain their existing paths, without a business completeness claim.

Requirements, run compatibility, defects, risk review, quality gates and human deployment attestation remain separate checks. No automatic GO or deployment authority. See [QA management](references/core/qa-management.md) and [business coverage release integration](references/core/business-coverage-workbench.md).

~~~bash
python "$TH/workbench/codex_cli.py" manage --help
python "$TH/workbench/codex_cli.py" manage summary "$PID" "$RELEASE"
python "$TH/workbench/codex_cli.py" manage report "$PID" "$RELEASE" \
  --out release-summary.html --public
~~~

## Quality engineering and reports

| Capability | Scope |
|---|---|
| Functional and E2E | Browser assertions, approved account mappings, datasets, setup/cleanup, manual obligations. |
| Advanced local quality | Supported API/schema assertions, bounded network simulation, synthetic HAR fixtures, approved isolated parallel execution. |
| UI/UX and accessibility | 100 preserved core audit definitions, applicability reviews, supported automated checks and manual verification. |
| Visual and performance | Versioned baselines, bounded masking/diagnostics, local budgets and optional scanner adapters. |
| Specialty tests | Domain guidance and approved project-specific execution for unsupported API, database, mobile, load or other checks. |
| Offline reports | Run, build, audit, release and coverage HTML; coverage traceability JSON/CSV. Default private; share aggregate-only when appropriate. |

Optional local axe-core/Lighthouse provisioning and actual device, assistive technology, true zoom, cross-browser and sustained-load verification are separate. Emulation/lab results are not certification or production performance evidence.

[Advanced execution](references/core/quality-execution.md) · [UI/UX audit](references/ui-ux-audit/overview.md) · [Report studio](references/core/report-studio.md) · [Detailed quality examples](USAGE-GUIDE.md#advanced-local-quality-execution)

## Domain intelligence

88 local reference packs include 12 original QA packs and 76 extended packs, with 226 proposed testing focus areas. They cover banking, payments, NBFC and gold lending, audit, KYC/AML, private equity and hedge funds, capital calls, equalization, NAV, distributions, retail, healthcare, ERP/CRM and other business modules.

Select only relevant packs. They are candidate knowledge, not approved policies, regulatory opinions, or pre-executed tests. No ProductHero installation is needed.

[Domain catalogue](references/domains/index.md) · [Extended QA guide](references/domains/producthero/QA-GUIDE.md)

## Try the local demo

The [synthetic two-portal maker/checker demo](workbench/README.md#first-test-synthetic-two-portal-demo) includes a prepared cross-role scenario. It is useful for learning the persistent case approval and execution workflow. Reset disposable fixture state before repeating. It is not a production security or authentication example.

For a longer business walkthrough, follow [Aurelia Studio: from first test to release](USAGE-GUIDE.md#follow-one-application-from-first-test-to-release). The jewellery-store example is fictional and clearly distinguishes proposed expectations from actual evidence.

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

**Latest verified implementation baseline: 6 December 2026 (IST).** [PR #2](https://github.com/vijopv83/TestHero/pull/2) merged P1–P12. [CI run 47562552775](https://github.com/vijopv83/TestHero/actions/runs/47562552775), tested commit 521710cfd7da14e54b050a0c81b6a848213585c1 (merged tree identical), completed successfully.

| Measured check | Result |
|---|---|
| Full Workbench backend regression | 221/221 passed (includes focused tests below) |
| Coverage unit/API | 21/21 passed |
| Observation unit/API | 12/12 passed |
| Dual copilot unit/API | 12/12 passed |
| Chromium Business coverage UI | Passed: five views, four viewport widths |
| Chromium observation event fixture | Passed: synthetic trusted events and raw-value exclusion |
| Chromium Dual discussion UI | Passed: four views, four viewport widths, authored synthetic reply |
| Structural, standalone and UI preservation audits | Passed |
| Coverage benchmark scorer self-check | Passed |
| 55 planned behavioural agent evaluations in the P1–P12 baseline | NOT RUN |

P13–P18 final [CI run 47565658943](https://github.com/vijopv83/TestHero/actions/runs/47565658943) passed before PR #5 merged. P19–P30 extends that baseline with the explore-to-test intelligence contracts, new backend and Chromium fixtures and an independent inventory scorer. The current total is 71 planned behavioural evaluations (not run). Final [P19–P30 CI run 47567723665](https://github.com/vijopv83/TestHero/actions/runs/47567723665) passed on commit `4bf8ca2a32ccc37cd8cbff07f2730b98d2f6fc50`: 245 backend tests (including 11 intelligence tests), five Chromium fixtures and both independent scorer self-checks. One generated read-only case passed the synthetic baseline and detected a seeded numeric fault; zero POSTs. [Verification](workbench/VERIFICATION-test-intelligence.md) records exact evidence and limitations; no real-project or agent score claimed.

Synthetic acceptance is not live customer-application acceptance. Full headed operator sessions, actual conversational model effectiveness, independent real-project coverage accuracy, full authenticated application validation, real-device/AT acceptance and optional scanner execution are not established by these checks. The blinded benchmark scorer self-check is not an agent score.

Review [the verification record](workbench/VERIFICATION-dual-copilot.md), [capability registry](references/core/capability-registry.md), and [coverage evaluation method](references/core/business-coverage-evaluation.md). Run an independently reviewed real-project pilot before relying on intelligence or release outcomes.

Maintainer checks from the source checkout (with provisioned dependencies):

~~~bash
python scripts/validate.py
python scripts/audit_standalone.py
python scripts/audit_ui_preservation.py
python evals/coverage_benchmark.py self-check
python -m unittest discover -s workbench/tests
python workbench/tests/browser_business_coverage.py
python workbench/tests/browser_observation.py
python workbench/tests/browser_dual_copilot.py
~~~

No production/covert recording, no ordinary-browser attachment, no unattended AI, no automatic approval or deployment. Preserve private data and review exports. Observations are as-is evidence, not business rules or test passes.

## Documentation

| Guide | Purpose |
|---|---|
| [SKILL.md](SKILL.md) | Normative current skill and operating rules |
| [Detailed usage guide](USAGE-GUIDE.md) | Worked business journey and extended operational examples |
| [Reference guide](REFERENCE-GUIDE.md) | Selective reference routes |
| [Codex CLI](workbench/CODEX.md) | Native commands and private workspace |
| [Workbench](workbench/README.md) | Local UI and demo |
| [Coverage architecture](references/core/business-coverage-architecture.md) | P0–P12 design and capability boundaries |
| [Standalone contract](references/core/standalone.md) | No external inference dependencies |

## License

[Apache License 2.0](LICENSE).
