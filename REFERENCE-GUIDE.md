# TestHero v0.17 — Standalone Guided Tester & Test Reports
A standalone, selectively loaded agent skill for requirements review, risk-based test design, execution, automation, domain modelling and release assessment. No other agent skill is required. Actual test execution depends on available tools and authorization.

## Extended domain knowledge

The original 12 QA domain packs remain intact. TestHero also includes **76 local ProductHero-derived domain references**: 28 industries, 12 BFSI specializations, 20 Fund Administration specializations and 16 cross-domain business modules. See [domain routing](references/domains/index.md) and [QA-focused extended catalogue](references/domains/producthero/QA-GUIDE.md). The reference snapshot is pinned to an upstream commit and checked by the local validator. Select relevant packs only, turn their business rules and workflows into proposed positive/negative/boundary and role/state cases, verify independent expectations and obtain human approval before execution. These are knowledge references, not 76 pre-executed automation suites or regulatory certification. No ProductHero dependency, external skill, API token or runtime network lookup is introduced.

## Quick start — first-time Guided Tester

1. From the cloned repository root run `python3 scripts/install.py` (or from an extracted ZIP parent run `python3 testhero/scripts/install.py`) (use `--upgrade` only for an existing installation; backup is automatic, but move any legacy DB/evidence outside the skill first). The installer copies files only; it does not install libraries or invoke models.
2. Prepare a local Python environment:

```bash
export TH="$HOME/.agents/skills/testhero"
python3 -m venv "$HOME/.venvs/testhero"
source "$HOME/.venvs/testhero/bin/activate"
python -m pip install -r "$TH/starter/webqa/requirements.txt"
python -m playwright install chromium
```

3. Start Codex in a private QA project folder, excluding `.testhero/` from Git. Invoke `$testhero`. It should ask only for missing scope, URLs and authorized account references, then discover, review and maintain tests with explicit human approval. The local SQLite database is retained between sessions. For older projects point `TESTHERO_DB` to the original database; no migration is needed.
4. Optional visual Workbench: install `python -m pip install -r "$TH/workbench/requirements.txt"`, set the same `TESTHERO_DB` from your QA folder and run `python "$TH/workbench/app.py"`. Use the loopback URL only. Terminal operation needs neither FastAPI nor Uvicorn.

### Standalone contract

No external skill, MCP, AI endpoint, hosted testing or graph integration is called. Semantic reasoning happens in the active Codex session. The native knowledge engine builds versioned graphs from SQLite discovery and requirement snapshots. CLI `graph` exports relationships; `impact` reports explicitly linked active cases and unmapped coverage. Ordinary authorized target-site network requests remain necessary for browser tests. Use approved local domain references; do not invoke external research tools. Runtime libraries are installed by the operator, not called as skills. The optional operator-run batch evaluator is only for independent evaluation, not normal TestHero use.

`python scripts/audit_standalone.py` checks declared runtime paths. `python scripts/acceptance.py --live --out acceptance-local.json` runs synthetic acceptance gates. See `workbench/VERIFICATION-v012.md` for measured results.

## Install in Codex (project scope)
Copy the entire `testhero` directory into `.agents/skills/testhero/` in your project. For user-wide Codex usage, copy into `~/.agents/skills/testhero/`. Open a new session if required by the host. Use `$testhero` or ask naturally; do not assume a custom `/test` command exists. For other compatible agents use their documented skills directory or import mechanism. See https://agentskills.io/specification and https://developers.openai.com/plugins/concepts/skills.

## Example prompts
- `$testhero Review this PRD; identify conflicting requirements and domain decisions before generating tests.`
- `$testhero Inspect this HTML prototype and test every role, screen, workflow, exception and regression. Classify harness and app failures separately.`
- `$testhero Build a PE capital call oracle using the approved LPA and independent decimal calculations; test rolling admission and allocation caps.`
- `$testhero Build a private NBFC domain rule catalog with applicable official sources and effective dates.`
- `$testhero Execute the existing Playwright suite in staging; preserve traces and report only evidenced results.`
- `$testhero Compare the current build with baseline and assess release gates.`

Use the project-context template in a private project and populate domain rules from approved sources. Never publish client requirements, credentials, screenshots, test evidence or project data with this skill.

## Architecture
`SKILL.md` is the routing contract; `references/core/` is the method library; `references/domains/` contains 12 selective starter domain packs; `templates/` holds reusable output structures; `evals/` defines behavior checks; `scripts/validate.py` runs static checks. Domain packs require project sources and SME review; they do not claim regulatory certification.

## Research and design references
- https://github.com/petrkindlmann/qa-skills — broad QA lifecycle patterns
- https://github.com/jaktestowac/awesome-agents-for-quality — role and workflow orchestration
- https://github.com/mejbaurbahar/software-tester-skills — broad coverage categories
- https://github.com/anthropics/skills/tree/main/skills/webapp-testing — web execution approach
- https://playwright.dev/docs/test-agents and https://playwright.dev/docs/best-practices — planning, generation, maintenance and reliable execution
- https://github.com/mattpocock/skills — TDD and domain discovery
- https://github.com/oumaimah-QA/QIOS — modular routing
- https://istqb.org/certifications/ — testing knowledge baseline including finance and AI
- https://owasp.org/projects/ASVS/ and https://wstg.owasp.org/ — security verification
- https://www.w3.org/TR/WCAG22/ — accessibility
- https://developers.openai.com/blog/eval-skills — evaluation approach

This package contains original instructions, not copied upstream skill implementations. Source lists are discovery starting points; verify current versions and legal applicability. Static validation does not establish runtime compatibility or effectiveness. See `evals/` for planned evaluation.

## Persistent regression (v0.2)
Use `$testhero BASELINE inspect and initialize the permanent test repository`, `$testhero CHANGE compare the approved requirement revisions and maintain the existing tests`, or `$testhero RUN execute the existing suite without changing assertions`. These are natural-language modes, not custom CLI commands. The project owns the test assets. Copy/adapt `starter/qa` only for a new project without an equivalent structure.

The starter includes a synthetic financial rule demonstration, a Python standard-library catalog validator and dependency-impact report, and executable unit tests. See `starter/qa/README.md` for commands. It is not an application integration or a production domain oracle. Use the real project's runner for browser/API tests; no AI is required for ordinary reruns.

References: https://playwright.dev/docs/test-agents ; https://playwright.dev/docs/ci-intro ; https://cucumber.io/docs/gherkin/reference/ .

## Review-first website testing (v0.3)
`$testhero ONBOARD` captures authorized sites, roles and credential references; `$testhero DISCOVER` inspects approved scope; `$testhero DESIGN` drafts tests; `$testhero REVIEW-CASES` supports human review; `$testhero RUN` runs only an approved snapshot. See `starter/webqa/README.md` and `references/core/review-first-web-testing.md`. The starter is optional and preserves the prior regression starter. No client credentials or data are included. The local CLI has a deliberately limited interpreter and is not a production test management platform.

## TestHero Workbench v0.4
A functional local FastAPI + SQLite application is now included in `workbench/`. Configure multiple sites and role-specific accounts, maintain requirements, import AI-generated drafts, edit/retire cases, approve a versioned snapshot and execute selected/all approved cases. Review historical runs and export JSON. See [Workbench setup and verification](workbench/README.md). The skill and prior starters/domain packs remain independent and available. AI discovery/design runs in Codex or another compatible agent; the workbench does not embed an AI API.

## URL-first discovery and execution workflow (v0.5)

Install and start the Workbench as described below/in `workbench/README.md`. Create a QA/UAT project, add a URL in Applications & roles, and supply test-account mappings when login is required. Choose **Discover & understand**, authorize the bounded discovery run, inspect its snapshot and export the graph or AI handoff. Use **Review & create draft** to record a human-confirmed expectation and source; choose a specific observed selector for a simple exact-text automation, or create a manual case. For business workflows, use the TestHero skill to analyse the export, research applicable domain rules and propose additional requirements and cases for human review. Then approve the executable catalog and run selected or all approved cases. Rediscover and compare structural changes on each build; update only affected tests and retain historical IDs. Existing deterministic execution does not need AI.

This release adds a real bounded browser crawler, not a complete autonomous SPA explorer. It follows query-free same-origin links; it does not infer business rules automatically inside the UI, click arbitrary controls, or support SSO/MFA automatically. All generated business expectations need independent confirmation. Browser test verification is documented in `workbench/VERIFICATION.md`. The 12 domain packs and previous CLI paths are retained. See `references/core/url-discovery.md` for constraints and guidance.

## Reliable execution and guided application discovery

- Configure project URLs and account references in the workbench. Discover & understand supports optional guided discovery plans for approved same-route tabs/expanders/dialog controls. Passive crawling remains the default. Guided discovery is not exhaustive or guaranteed side-effect-free; use disposable QA data.
- Case editor and JSON import support case-local `variables`, `setup_steps`, `cleanup_steps` and `fixture_isolation_reason`. New actions: `capture_text`, `capture_value`, `assert_decimal`. Use `${RUN_ID}` for unique fixture references and `${name}` to pass values across roles. Decimal expectations must be independent of captured application output.
- Review and approve the full changed snapshot before running. Setup failure blocks the main test; cleanup is attempted even after failure. A cleanup failure prevents PASS. Run results record execution phases without raw captured values.
- The bundled `starter/webqa/catalog.v06-example.json` is a draft example for the synthetic demo project, demonstrating reference propagation, independent decimal verification and cleanup. Import via Test cases & review, then approve. Do not use this fixture against a real customer system.
- Business understanding remains AI-assisted via the discovery handoff and human SME review. Live browser execution is a separate acceptance gate. See `workbench/VERIFICATION-v06.md` and `references/core/reliable-execution.md`.

## Previous release — v0.7 execution gap closure
The workbench now supports bounded automatic tab discovery (opt-in), structural hypotheses, Codex-authored hypothesis import, independently confirmed rule-to-draft generation, reviewed cross-role workflow import, main-step visual editing, individual approvals, parameterized datasets, manual execution records, local opt-in sensitive screenshots/traces, provisional failure classification, reviewed locator-only repair proposals and full reviewed CI export with JUnit. Three sample decimal calculation oracles are provided. No external AI integration is available. See [current instructions](workbench/README.md) and [verification](workbench/VERIFICATION-v07.md). Prior version sections describe historical functionality, not current limitations where superseded.

## Codex-first testing foundation (v0.8)
Use Codex directly as the business analyst and test planner. The integrated local CLI and optional workbench share a persistent test database. Review minimized discovery packets, validate structured cross-role workflow proposals against observed routes and controls, independently confirm business rules, create unapproved cases, then review and approve the executable snapshot. Run unchanged cases without AI. See [Codex setup and commands](workbench/CODEX.md) and [verification](workbench/VERIFICATION-v08.md).

## v0.9 — execution and acceptance

Adds account-bound session reuse for human-completed SSO/MFA, configurable bounded nested discovery, executable fixture-derived decimal oracles, four additional arithmetic models, a synthetic seeded-defect benchmark and independent Codex evaluation review tooling. See [execution instructions](workbench/EXECUTION-v09.md) and [verification](workbench/VERIFICATION-v09.md). Run `python scripts/acceptance.py --live --out acceptance-001.json` on an authorized local workstation. Existing Codex commands and domain packs are retained. Actual Codex inference, real IdP login and live HTTP browser acceptance remain verification gates.

## v0.10 — advanced component execution and acceptance

Supports open shadow-root inventory and bounded same-origin iframe targeting via `frame_path`, six additional independent financial models, and an optional batch evaluator for real Codex responses. Existing deterministic execution and human approval rules remain unchanged. See [advanced execution and acceptance](references/core/acceptance-v010.md) for syntax, limitations and commands. See [verification](workbench/VERIFICATION-v010.md) for actual checks and blockers. The model evaluator must run in an isolated synthetic account and requires explicit authorization. It captures responses for independent review; it does not assign PASS.

## Guided Tester — first Codex invocation (v0.11)

Start Codex in your QA project directory and enter `$testhero GUIDED` (or simply `$testhero`). Answer the guided questions about project, test environment, websites, roles, authentication and authorized business flows. No source code or requirements are mandatory. Do not paste credentials into Codex. The optional direct terminal wizard is `python workbench/guided.py start --workspace /path/to/qa-workspace` from the skill directory. Exclude `.testhero/` from version control before setup; keep it private. Use `TESTHERO_DB` to point all commands at that same project DB. Run `guided.py preflight PROJECT_ID --check-browser` or `guided.py status PROJECT_ID` from the workbench directory. The wizard does not approve or run tests. Review scope, inferred rules and executable tests independently before executing. See `references/core/guided-tester.md` and `workbench/CODEX.md`.

v0.11 adds opt-in framed tab discovery, three policy-specific independent oracles and four synthetic UI defect checks. These are not production validation. Live HTTP, actual Codex model and real identity-provider acceptance remain separate gates.

## UI/UX Audit (v0.13)

Use `$testhero — Guided UI/UX audit` in Codex. The internal terminal flow reuses the existing project database. See [audit guide](references/ui-ux-audit/overview.md) and [100 checks](references/ui-ux-audit/checks.json). The audit is a partial implementation of the full specification: all 100 definitions, manual cases, bounded browser probes, approved PNG comparisons and conservative scoring/release gates. It does not provide full WCAG, advanced autonomous UX or complete visual-regression automation.

From the QA workspace, after installing declared runtime dependencies:

```bash
TH="$HOME/.agents/skills/testhero"
CLI="$TH/workbench/codex_cli.py"
python "$CLI" projects
# Existing Guided Tester configures P (project ID). Discover authorized URLs.
python "$CLI" discover "$P" --max-pages 20 --confirm
python "$CLI" audit init "$P" "$TH/references/ui-ux-audit/example-config.json" --confirm
# Or use `python "$CLI" audit guided "$P"` in an interactive terminal.
# D = discovery ID from discovery output; review the scope before creating drafts.
python "$CLI" audit generate "$P" "$D" --confirm
python "$CLI" audit review "$P"
# Review case details and use existing cases/retire commands to edit. Human approval only.
python "$CLI" approve "$P" "$CASE_ID" --reviewer "Authorized reviewer" --confirm
python "$CLI" audit run "$P" build-001 --confirm
# Use existing manual-result command for approved manual cases; supply evidence in JSON.
python "$CLI" manual-result "$P" manual-result.json --confirm
python "$CLI" audit report "$P" build-001 audit-build-001
```

`manual-result.json`: `{"id":"<manual case ID>","status":"PASS","note":"<actual evidence and steps>","reviewer":"<tester>","build":"build-001"}`. Audit manual statuses additionally support PARTIAL, INCONCLUSIVE and REVIEW REQUIRED. Approve only after actual human review. For manual/automated edits use `cases` with the canonical case JSON and new revision; existing `approve`/`run` and CI continue to work.

For authenticated enterprise, banking or interconnected portals, use the existing isolated role/account configuration and login/session mapping. For a local HTML prototype, serve the synthetic fixture via an operator-controlled localhost HTTP server and use its URL. For screenshot-only or design exports, use Codex/manual review; runtime assertions cannot be verified from screenshots. For visual comparisons, copy `example-baseline.json`, fill real scope, and use:

```bash
python "$CLI" audit baseline-import "$P" reviewed.png baseline.json --confirm
python "$CLI" audit baseline-approve "$P" "$B" "Reviewer" "Approved synthetic baseline" --confirm
python "$CLI" audit baseline-compare "$P" "$B" actual.png actual-metadata.json --confirm
python "$CLI" audit baselines "$P"
# After matching approved baseline to visual audit plan (QA-05-02):
python "$CLI" audit baseline-draft "$P" "$B" --confirm
# Review and approve new case, then use audit run; optional --evidence --synthetic-confirm.
```

The PNG files and diff are private local artifacts. Confirm consent and sanitize before import; automatic browser capture is supported for a matching approved baseline via `audit baseline-draft`, but automatic redaction is not. For imported PNG comparisons record reviewed visual evidence with the canonical manual-result command. Release gates require explicit evidence-backed `audit gate` decisions (see `audit --help` and audit guide); exclusions require `audit exclude`. Never use the score alone for production approval. On a changed build rerun discovery, compare existing knowledge, regenerate only missing audit drafts, review stale cases and execute previously approved tests where unchanged.

## UI/UX audit execution extensions (v0.14)

See [v0.14 usage and boundaries](references/ui-ux-audit/v014.md). Includes optional local Lighthouse mobile/desktop lab audit, component policy assertions, explicit reviewed visual masks, aggregate privacy-safe exports, nonmandatory exception records, workflow-derived cases, defect retest lifecycle and comparable historical reports. Run `python workbench/codex_cli.py audit --help` for the actual commands. Lighthouse is not installed automatically and is not required for normal TestHero use. See `workbench/VERIFICATION-v014.md` for measured outcomes and remaining gaps.

## UI/UX audit v0.15 execution extensions

See [v0.15 usage and limitations](references/ui-ux-audit/v015.md). Includes reviewed required-state obligations, supplemental keyboard/order, component equivalence, state attribute, page language and bounded DOM growth probes, workflow-derived preference checks, private heatmaps, aggregate trace summaries and default-deny screenshot sharing. Local authenticated Lighthouse reports may be imported after human login; direct CLI still anonymous-only. No new external AI dependency. Run `python workbench/codex_cli.py audit --help` for supported commands. Verification: `workbench/VERIFICATION-v015.md`.


## Detailed execution reports (v0.16)

Every completed project run (including manual results and explicit interrupted-run recovery) saves a private standalone report at `.testhero/reports/<RUN_ID>/report.html` (relative to the selected SQLite database directory). It contains status counts, missing planned datasets, per-case requirements and approved expectations, planned/executed setup/test/cleanup steps, timings, role/profile matrix, triage and optional synthetic screenshot gallery. It is HTML/CSS/JS only, with no CDN or network fetch. Use Workbench **Execution history → HTML report** to download it, or read the returned `html_report.relative_path` from the terminal. Old completed runs can be exported from their original snapshots. CI writes `report.html` beside JSON/JUnit; the standalone webqa runner writes `runs/<RUN_ID>/report.html`. A report error does not change a recorded test outcome; the project run records `html_report.status=ERROR`.

```bash
python "$TH/workbench/codex_cli.py" run PROJECT_ID --build QA-001 --confirm
python "$TH/workbench/codex_cli.py" run-report PROJECT_ID RUN_ID --out detail.html
python "$TH/workbench/codex_cli.py" run-report PROJECT_ID RUN_ID --out shareable.html --public
```

The public report is aggregate-only; private reports may include business expectations, tester notes and opted-in synthetic image evidence. Raw field values/URLs are not captured in step logs. Do not share private reports without review. The safe aggregate does not claim automatic recognition of every sensitive value. Full UI/UX scores, release blockers and audit history remain separate build-wide reports (`audit report`; `audit run` also attempts an automatic build report); a passing execution run never approves release.

For an actual synthetic HTML report demo, run `python "$TH/workbench/tests/browser_report_v16.py" --out sample.html`. Requires local Chromium. The fixture intentionally detects defects, blocks the missing axe scanner, and leaves a manual check not run; it does not connect to a customer website.

New audit probes: `control_state`, `dialog_focus`, `heap_growth_budget`, and `axe_scan` (optional trusted, hash-pinned local axe-core JavaScript bundle). No external AI calls or automatic downloads. See `references/ui-ux-audit/v016.md` for local scanner setup, report safety and the `coverage-gaps` and `preference-candidates` commands.

## v0.17 — Applicability, endurance and report accessibility

For comprehensive and release audits, review the discovered component/profile/state matrix with `audit applicability` and `audit applicability-review`. Required states must map to existing manual obligations. New comprehensive/release plans cannot become eligible with an incomplete matrix. See [v0.17 guide](references/ui-ux-audit/v017.md) for reviewed platform/assistive technology cases, local real axe acceptance, diagnostic screenshot limitations, approved reversible synthetic endurance tests, and domain workflow contracts. The detailed offline execution report remains generated automatically. Review actual evidence before making any release or privacy claim.
