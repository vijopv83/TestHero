# TestHero

A standalone, Codex-first QA skill for application discovery, business-domain analysis, test design, automated execution, regression and evidence-based release assessment.

**One skill. Local test execution. No separate AI API keys.**

```bash
git clone https://github.com/vijopv83/TestHero.git
cd TestHero
python3 scripts/install.py
```

TestHero supports:

- Guided URL-first discovery, multi-application and role-based testing
- Risk-based test planning, test-first engineering and test quality review
- Persistent test cases, human approval, independent business expectations and change impact
- Playwright browser automation, regression, visual comparison and failure investigation
- 100-point UI/UX auditing, accessibility, responsive checks and local Lighthouse observations
- 88 domain knowledge references, including BFSI, fund administration and business modules
- Offline HTML execution reports, defect history and release quality gates

[![License: Apache-2.0](https://img.shields.io/badge/License-Apache--2.0-blue.svg)](LICENSE) [![Codex-first](https://img.shields.io/badge/Codex-first-111111.svg)](#quick-start) [![Local runner](https://img.shields.io/badge/Runner-local-green.svg)](#execution-and-reports)

---

## Quick start

### Option 1: Install for Codex

Clone the repository and run the installer from its root as shown above. Use `python3 scripts/install.py --upgrade` for an existing installation; keep project databases outside the skill directory.

Prepare the local Python runtime (macOS/Linux):

```bash
export TH="$HOME/.agents/skills/testhero"
python3 -m venv "$HOME/.venvs/testhero"
source "$HOME/.venvs/testhero/bin/activate"
python -m pip install -r "$TH/starter/webqa/requirements.txt"
python -m playwright install chromium
```

Open Codex in a private QA project directory, using your existing Codex account, and type:

```text
$testhero
```

The Guided Tester collects missing scope, URLs and authorized test-account references, discovers available screens, proposes expectations and cases, and asks for human approval before executing approved cases. Source code and requirements are optional starting inputs.

### Option 2: Project-local installation

```bash
python3 scripts/install.py --destination /absolute/path/to/project/.agents/skills/testhero
```

Set `TH` to that installation path and provision the same runtime. Start Codex in the project.

### Option 3: Reasoning only

Use [SKILL.md](SKILL.md) and selected local reference files in a compatible agent or provide them to ChatGPT with the project material. Ask for review, planning or test design without execution. Do not assume that standard ChatGPT chat can install the skill or access a local browser/database. Actual execution requires a supported environment and local runner.

---

## Usage

Describe the job in natural language after `$testhero`. All routes use the same skill and local references; these are not separately installed agents or external tools.

| You say | TestHero workflow |
|---|---|
| Discover my QA website and understand its business | Guided Tester / DISCOVER |
| Review this PRD before development | REVIEW |
| Build a risk-based test strategy | PLAN |
| Generate cases for capital calls and rebalancing | DOMAIN-LEARN / DESIGN |
| Reproduce this defect and review the failing test | TRIAGE / RETEST |
| Implement this approved change test-first | AUTOMATE with separate implementation authorization |
| Review my suite for weak assertions and flaky tests | REVIEW-CASES |
| Audit accessibility and responsive layout | UI/UX audit |
| Execute existing approved regression tests | RUN |
| Compare this build with the previous one | CHANGE |
| Generate a detailed HTML report from this run | Report export |
| Assess release readiness | RELEASE |

## Capability catalogue

| Category | Native guidance and execution |
|---|---|
| Foundation | [Guided Tester](references/core/guided-tester.md), [workflow](references/core/workflow.md), [project context](templates/project-context.md) |
| Strategy and design | [Test design](references/core/test-design.md), risk-based planning, exploratory charters, [test discipline](references/core/testing-discipline.md) |
| Domain intelligence | [Domain routing](references/domains/index.md), [extended domain catalogue](references/domains/producthero/QA-GUIDE.md), independently reviewed rules and calculation oracles |
| Browser automation | [URL discovery](references/core/url-discovery.md), [review-first testing](references/core/review-first-web-testing.md), [execution](references/core/execution.md), [Playwright starter](starter/webqa/) |
| Specialist testing | [API, data, mobile, security, AI, performance and CI coverage guide](references/core/specialty-coverage.md); use available approved local project runners or record manual/blocked coverage |
| UI/UX quality | [100-point audit](references/ui-ux-audit/overview.md), visual baselines, responsive profiles, keyboard/state tests, local axe-core and Lighthouse adapters |
| Reliability and regression | [Persistent regression](references/core/persistent-regression.md), selector repair proposals, fail-first defect reproduction, suite curation, history and [knowledge graph](references/core/url-discovery.md) |
| Test and evidence review | [Testing discipline](references/core/testing-discipline.md), [acceptance evidence](references/core/evidence-review.md), human-controlled sign-off |
| Reports and release | [Workbench and CLI](workbench/CODEX.md), detailed static execution report, UI/UX report, defect/retest tracking and [release governance](references/core/governance.md) |

## Domain packs

| Family | Count | Examples |
|---|---:|---|
| Original QA packs | 12 | Banking, audit, KYC/AML, payments, vision AI, healthcare, insurance |
| Industry references | 28 | BFSI, PE, HF, retail, logistics, education, manufacturing, cybersecurity |
| BFSI specializations | 12 | Retail banking, NBFC lending, gold loans, microfinance, treasury, financial audit |
| Fund administration | 20 | Investor onboarding, closings, capital calls, equalization, NAV, distributions, reconciliation |
| Business modules | 16 | CRM, HRMS, ERP, procurement, inventory, audit, identity, analytics |
| **Total** | **88** | Select only relevant local packs |

The [QA domain guide](references/domains/producthero/QA-GUIDE.md) contains 226 proposed testing focus areas. Domain guidance is not approved regulation or a pre-executed test suite. Confirm jurisdiction, policies, contract terms and independent expected outcomes.

---

## Execution and reports

```text
Scope → Discover → Draft → Human review → Approve → Execute → Report → Maintain
```

The optional [Workbench](workbench/README.md) and [CLI](workbench/CODEX.md) share a private local SQLite repository. Reuse saved approved cases without a model call for ordinary regression. After configuration and human approval, the local operator may run:

```bash
python "$TH/workbench/codex_cli.py" --help
python "$TH/workbench/codex_cli.py" run "$PID" --build QA-001 --confirm
```

Set `PID` to the actual project ID and authorize the intended execution scope before using confirmation flags. Never have the agent simulate a human approval. See CLI help and the Codex guide for selection, review, history and report export.

Reports include planned and executed instances, individual results, test steps, datasets, expected/actual where recorded, timings, failure investigation, private evidence when permitted, and unresolved coverage. The execution report and the build-wide UI/UX quality assessment are separate. Regenerate an old report from saved results rather than rerunning the app merely to reformat it.

Lighthouse and axe-core need separately provisioned local runtimes; the skill never installs them automatically. Physical-device and assistive-technology testing needs actual human/device verification. Specialty coverage guidance does not imply that a scanner or framework is bundled.

## Standalone operation

- No external skills, MCP servers, secondary AI APIs, nested agents or ProductHero runtime.
- No separate API key or personal access token for normal local execution; Codex sign-in and usage allowances still apply to AI reasoning.
- Python, SQLite, Playwright and Pillow are local runtime dependencies. Optional Workbench uses FastAPI/Uvicorn.
- Target application credentials may be required; use environment references or authorized local session files, never passwords or tokens in prompts.
- Do not automatically install tools, access an unapproved target, run real transactions or publish private data.
- The active agent can reason from supplied material without running tools; actual testing uses approved local execution when requested.

## Verification and safety

```bash
python scripts/validate.py
python scripts/audit_standalone.py
python scripts/audit_ui_preservation.py
python scripts/acceptance.py --live --out acceptance-local.json
```

These commands require the appropriate local runtime and browser access. The repository includes synthetic regression evidence; actual Codex behavior, live authenticated applications, Lighthouse, axe-core, cross-browser/device and assistive-technology acceptance must be verified in the intended environment. Missing evidence is not a pass. Human review and mandatory release gates remain in control.

Keep private databases, test accounts, raw traces, screenshots, baselines and client requirements out of the public skill repository. Use aggregate-only exports for sharing.

## Documentation

[Skill instructions](SKILL.md) · [Codex guide](workbench/CODEX.md) · [Domain catalogue](references/domains/index.md) · [QA discipline](references/core/testing-discipline.md) · [Acceptance evidence](references/core/evidence-review.md) · [Reference guide](REFERENCE-GUIDE.md) · [Research provenance](references/core/testing-references.md)

## License

[Apache License 2.0](LICENSE).
