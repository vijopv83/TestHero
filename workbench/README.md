> **v0.12:** The UI is optional; `core.py` owns the database and execution. CLI and UI use the same `TESTHERO_DB`. No model endpoint is called. See `CODEX.md` for terminal-only use. The legacy model control and API path have been retired; existing imported hypotheses are preserved.

# TestHero Workbench v0.6

A local single-operator quality engineering application. It integrates the existing TestHero skill and deterministic `starter/webqa` runner. No hosted AI service is included: the AI discovery/design step is performed in Codex or another compatible agent, using the exported baseline and importing draft cases.

## Install and start

Python 3.11+ recommended. From the extracted `testhero/workbench` directory:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m playwright install chromium
python app.py
```

Windows PowerShell: activate with `.venv\Scripts\Activate.ps1`, then use the same Python commands. Browse to **http://127.0.0.1:8000**. `TESTHERO_PORT` can override the port. By default, project data is in `data/workbench.sqlite3`; `TESTHERO_DB` overrides it. Back up the database when the app is stopped. Do not put the database, exports containing confidential data, or credentials into public repositories.

## First test: synthetic two-portal demo

In another terminal, from `testhero/workbench`, run `python ../starter/webqa/demo_sites.py`. In the terminal that will start `app.py`, set these **synthetic fixture credentials only** before launching:

```bash
export DEMO_MAKER_USER=maker
export DEMO_MAKER_PASSWORD=demo-only
export DEMO_CHECKER_USER=checker
export DEMO_CHECKER_PASSWORD=demo-only
python app.py
```

PowerShell equivalents: `$env:DEMO_MAKER_USER='maker'`, `$env:DEMO_MAKER_PASSWORD='demo-only'`, `$env:DEMO_CHECKER_USER='checker'`, `$env:DEMO_CHECKER_PASSWORD='demo-only'`. Create a project with **Load synthetic maker-checker demo** checked. Inspect the two URLs and roles, read TC-WEB-001, approve the exact snapshot and run it. The test submits on the first site, approves on the second, and checks final state on both. Stop/restart the demo service to reset state before a clean run. This fixture is not an authentication/security example.

## Real project workflow

1. Create a project and select QA/UAT/staging/development. Only explicitly authorized test websites and synthetic accounts are permitted. Enter base URLs, roles and account aliases. Use HTTPS except localhost. Configure login selectors. Account aliases may represent multiple users with the same role. Store secrets outside the workbench; export environment variables from an approved local secret source **before** starting the server. Restart the server when credentials change. Do not paste passwords into JSON, test steps, prompts or screenshots.
2. Add approved requirements with stable IDs, revisions and source references. The workbench detects direct stale mappings and uncovered requirements; indirect dependencies require TestHero analysis.
3. In AI handoff, export the baseline and copy the prompt to your installed TestHero skill. Grant only approved discovery access to test sites. Have the agent return draft JSON compatible with the existing runner (see `../starter/webqa/catalog.json`). Import it. Existing IDs become revisions; unrelated cases are retained. Read-only discovery is the default; any mutating investigation must be authorized separately. For real sites with complex SSO/MFA, supply a project-specific login adapter rather than disabling security controls.
4. Review all cases, edit or add cases, and retire obsolete cases with reasons. Approve the exact executable snapshot with a reviewer name and explicit confirmation. This is a **local operator attestation**, not enterprise identity verification or separation of duties. Approval blocks stale requirement mappings and uncovered requirements, but mapping does not prove adequate test coverage.
5. Run selected or all approved cases, enter the build/release identifier and authorize execution. Cases run sequentially with isolated account browser contexts. Run history stores the exact project and catalog snapshot, approval, selected IDs, build, timestamp, outcome and failed step where available. Manual cases report NOT RUN. Runner/credential/action failures are BLOCKED, assertion mismatches FAIL; investigate before filing defects. A blocked run is not a pass. No credentials are included in run manifests; do not put sensitive values in catalog data.
6. After requirement change increment its revision, export the baseline, use `$testhero CHANGE` to perform impact analysis, import affected revisions/new cases and retire superseded cases if needed. Reapprove the snapshot before executing. The previous approved state and runs remain in history. Unchanged snapshots rerun without invoking AI.
7. For deterministic CLI reruns/CI, export `project.json` and `catalog.json`, place them next to a copy of `starter/webqa/webqa.py`, run `python webqa.py validate`, then obtain a human approval using `python webqa.py approve --reviewer NAME --confirm`, then `python webqa.py run --build BUILD_ID`. Use `--id TC-...` for individual cases. Do not publish secrets or private snapshots.

## Validation

```bash
python -m pip install httpx
python -m unittest discover -s tests -v
python tests/browser_smoke.py
```

The smoke test starts isolated synthetic servers on ports 8765, 8766 and 8870, creates a temporary database, uses Chromium to exercise the UI, and requires access to localhost. Stop other services on those ports first. If using a compatible existing Chromium binary, set `TESTHERO_CHROMIUM` to its absolute path; otherwise the installed Playwright Chromium is used. A browser-policy or environment failure is not evidence of a product defect. Do not bypass organization browser policies.

## Current scope and limits

- Local single operator, loopback-bound service, SQLite, static CSS/JS, FastAPI. No external CDN, no compiled daisyUI assets in this version. Not designed for shared/network deployment. Do not expose via reverse proxy or tunnel. Local token/Host check is defense in depth, not production authentication. Trusted local users can access local data and modify files.
- Review and approval cover the full snapshot; any config/case change requires reapproval. Approval and runner checks are not an independent security boundary. The environment label is not proof a URL is non-production. Use only authorized targets; review origin allowlists and actual environment routing. Restrict test infrastructure egress if needed.
- Supports basic login, navigation, click, fill, visible/text/URL assertions and role/account switching. No automated AI discovery engine inside the UI, no arbitrary script execution from the UI, no complex SSO/MFA, no API/performance adapter in the workbench yet. Existing skill retains those planning capabilities.
- No screenshot/video/trace capture yet (privacy and storage controls need design), no manual result entry, no automatic fixture reset for real apps, no CI scheduler, no multi-user auth, no enterprise maker-checker sign-off, no automatic dependency inference. JSON result and historical snapshot exports are available. Tests requiring unique data must be designed with setup/cleanup in the target project.
- Browser smoke test was attempted in the build environment, but Chromium reported `ERR_BLOCKED_BY_ADMINISTRATOR` for the loopback navigation. Seven backend unit/integration tests passed. Browser execution and UI interaction must be validated on the authorized local machine. Agent domain evaluations have not been run.

## New in v0.5: URL-first discovery

1. Create a new project and add an authorized non-production URL. For a public site, leave accounts empty (the discovery engine creates an anonymous mapping). For a login site, configure role, environment-variable names and login selectors. Restart the server after setting environment variables.
2. Open Discover & understand, Start discovery. Set 1–20 pages **per account**. Enable visible-label collection only with synthetic data and approved storage. Confirm authorization. A completed scan may be partial; inspect pending and issues. GET requests can cause side effects on some sites; do not use sites with unsafe navigation. Same-origin routing and blocked non-GET requests outside login are best-effort restrictions, not an isolation/security boundary. No general-purpose SSRF, DNS-rebinding or browser sandbox hardening is claimed.
3. Inspect a snapshot; export observations/graph or AI handoff. Review and redact paths, selectors and labels before sharing. No raw field values, cookies, response bodies or screenshots are collected by discovery. Labels are disabled by default; even without labels, URLs/IDs can be sensitive. Keep database and exports private.
4. Review & create draft on a screen. Enter a requirement title, intended result, independent source or SME decision; confirm. For a simple exact text assertion, enter one of the listed unique selectors and select automation. Otherwise create a manual case. Complex workflows must be designed with TestHero/Codex using the exported handoff and reviewed requirement revisions; import JSON via Test cases & review. Include `screen_ids` in cases for rediscovery mapping.
5. Review and approve the full executable snapshot. Run selected/all approved tests. Step metadata is stored with results, without raw observed values. The workbench retains the existing CLI runner for no-AI reruns. Manual cases remain NOT RUN, not passed.
6. Rediscover after application changes. Compare added, changed, not reobserved screens and mapped potential impact. Unmapped cases are explicit. A failed or partial crawl does not prove screens were removed. Rediscovery reports changes without automatically modifying approval; use existing approved tests to detect regression, then update/approve changed test cases as needed.

Known limits: same-origin link crawling only, one screen identity per account and URL; no click-driven SPA state exploration, automated business inference, interactive visual graph, independent calculation engines, automatic test data reset, screenshot/trace evidence or embedded AI API in this build. Login mappings are explicit; SSO/MFA and cross-origin asset/API dependencies may block discovery. Per-case review via editing is supported; approval remains catalog-wide. Local single-user operator, not an enterprise approval system. Review changes to credentials and scope before executing. Do not publish private discovery artifacts.

Verify locally:
```sh
cd workbench
python -m unittest discover -s tests -p 'test_*.py' -v
python tests/browser_dom.py
python tests/browser_smoke.py
```

## Reliable execution extension

In Discover & understand, use **Edit guided discovery plans** to add approved paths and unique ID selectors for same-URL states. Example for a configured account: `[{"account":"maker","path":"/dashboard","selectors":["#detailsTab"]}]`. This is guided, not autonomous interaction; GET routes can still have side effects. In Test cases & review, add variables, setup and cleanup using the case editor, or import the sample `../starter/webqa/catalog.v06-example.json` into the synthetic demo project. Reapprove the snapshot. Phase-level step results are stored in the execution history. If a process is interrupted, manually verify fixture cleanup.

Verification commands (from workbench):

```sh
python -m unittest discover -s tests -p 'test_*.py' -v
python tests/browser_dom.py
python tests/browser_execution_v6.py
python tests/browser_smoke.py
```

Set `TESTHERO_CHROMIUM` to an approved local Chromium executable path if necessary. The in-memory browser check is not a substitute for the live smoke test.

For two real authenticated reruns against the synthetic v0.6 fixture, also run `python tests/browser_live_v6.py` with ports 8765 and 8766 free. The acceptance script uses temporary local configuration and removes it when finished. It does not exercise customer websites.

## v0.7 — previous workflow (supersedes prior limitations where noted)

1. Start the local workbench as above. Use an existing project database only after making a backup; valid legacy full approvals are expanded into per-case records when loaded. No table migration is needed. Configure authorized QA URLs, roles and account login selectors.
2. In **Discover & understand**, optionally enable bounded automatic tab exploration on disposable QA systems. This attempts only unique ID tabs outside forms with GET-only request policy after login; GET itself can cause side effects. No arbitrary button exploration or exhaustive SPA discovery. Existing guided plans remain supported. Capture labels only with synthetic data.
3. Inspect a discovery snapshot. Structural hypotheses are inferred. Use **Import agent hypotheses** to import reviewed Codex-authored JSON with exact observed screen IDs and selectors. Output remains unapproved; no model endpoint is called.
4. Review each hypothesis against independent approved requirements or SME decisions. Create an unapproved simple automation or manual case. **Import reviewed workflow draft** accepts `{"rule":{"title":"...","source":"approved policy reference"},"case":{"id":"TC-NEW","title":"...","expected":"...","automation":"automated","screen_ids":["observed ID"],"steps":[...]}}`. The selected screens must contain the account/selector pairs used in steps. For more complex steps, edit the draft separately. Semantic hypotheses default to manual until converted into independently reviewed executable workflows. Use the installed TestHero agent for deep domain analysis and domain research; the workbench does not autonomously confirm business requirements.
5. **Test cases & review:** visual main-step editor supports add/reorder/remove, account/action/selector/expected fields; setup, cleanup and dataset definitions retain JSON editing. A dataset is an override of declared variables, e.g. `[{"id":"zero","variables":{"amount":"0"}},{"id":"boundary","variables":{"amount":"100"}}]`. Each dataset is executed separately; existing cases without datasets run once. Select cases and approve selected, or approve full catalog. Editing a case or linked requirement invalidates its approval; config changes invalidate all affected scope. The independent calculator has example gross-minus-deduction, commitment-minus-called and percentage allocation (half-up cents) only; confirm policy and rounding first.
6. Run selected or all currently approved cases. Each dataset gets isolated account contexts and variables. Workbench runs have a 120-second per-case subprocess timeout including datasets; reduce dataset size if necessary. Optional evidence requires explicit synthetic-data consent and stores sensitive PNG/trace ZIP files privately under `data/evidence/<run_id>` (or relative to custom database parent). Trace may contain credentials/session data: do not upload or commit; no automatic redaction guarantee. Failure classifications are suggestions. Record manual results independently with a tester, build and evidence note.
7. Rediscover to compare observations. Inspect locator repair proposals; save a draft patch only after reviewing the exact match. The old assertion is preserved and reapproval required. No automatic repair or healing on failed assertions.
8. **Export CI bundle** is available only when all active cases are approved and all requirements mapped. Export to a private project directory. From the extracted package run:

```bash
python starter/webqa/ci_run.py /path/to/testhero-ci.json --build BUILD_ID --out /path/to/private-results --confirm
```

Produces `results.json` and `junit.xml`; non-PASS (including manual NOT RUN) returns nonzero. Set required credentials via the environment. Example GitHub Actions workflow: `starter/webqa/ci/github-actions.yml`; copy into the target private repo and adapt paths/credentials/network. Do not commit sensitive evidence or private configuration to a public repo. CI sample is not deployed.

Current verification and blockers: `VERIFICATION-v07.md`. Fully autonomous discovery beyond bounded tabs, semantic-model quality, comprehensive domain oracles and live cross-portal execution still require validation. Local browser policy may prevent navigation even when a synthetic HTTP fixture is reachable by Python.

## v0.8 — Codex-first workflow
See [CODEX.md](CODEX.md) for terminal-only and shared workbench setup. Discovery detail includes Codex packet export, workflow preview, human rule decisions, unapproved batch draft creation and business graph export. All previous capabilities remain available.

## Business coverage
Select **Business coverage** for the hierarchy, traceability, gaps, review and history. Preview/import private maps and confirm explicit decisions, select an exact evidence build, save immutable snapshots and export private or aggregate reports. The local release manager requires reviewed business coverage for new mapped releases, including exact plans and attached assertion evidence. See [guide](../references/core/business-coverage-workbench.md). Actual browser and backend acceptance of this extension is pending.

## Shadow & dual learning
The new review view lists observation sessions, alias timelines, candidate checks, comparisons, reviewed cross-role journeys and private learning packets. Recording starts only via an explicitly authorized human terminal using the same private TESTHERO_DB; the Workbench has no capture-start or arbitrary event-ingestion API. See [operator guide](../references/core/observation-learning.md). The observer is bounded and synthetic-only; actual Python/browser acceptance is pending.

## Dual QA copilot
New menu: Conversation, Business knowledge, Next best tests, Draft tests. Select a Dual observation, start a private thread, record operator messages, prepare the latest private checkpoint, discuss it in the active TestHero/Codex conversation, and import its structured assistant reply. The Workbench is not an embedded model or automatic dispatch service. Review candidate statements and independent source, resolve possible conflicts, preview/save/export manual unapproved drafts. See [guide](../references/core/dual-copilot.md). The existing Test cases & review editor preserves and exposes manual procedure data for these drafts.

## Intelligent auto explore
The new menu previews exact plans and displays exploration history, state journey, findings, review decisions and private handoff. Native CLI runs a reviewed finite exploration graph from a human terminal; the Workbench never launches the browser or accepts arbitrary events. See [guide](../references/core/auto-explore.md). The previous Discover & understand workflow remains unchanged.

## Test intelligence
The Test intelligence menu offers Application intelligence, Adaptive campaigns, Oracle & data, and Generate & review tests. It uses current stored discovery and reviewed canonical business scope. Preview/save campaigns and batches, attest fixtures, review exact drafts and export private candidates. No target launch or model call here; use human-terminal Auto Explore for each reviewed branch and canonical import/approval for tests. [Guide](../references/core/test-intelligence.md).
