# Multi-environment regression — local only

One functional master catalogue, multiple named non-production execution profiles. All operations use the same private Workbench SQLite database. Each profile has its own execution project, current resolved case snapshots, approvals, discovery, runs, audit records and private visual baselines. Master case IDs and revisions are retained across profiles. The resolved snapshots are not independent master catalogues.

## Safety and scope
- Use `development`, `qa`, `uat`, `staging`, or `demo` as environment type. Profile names are lowercase IDs, e.g. `qa`, `uat-east`, `staging`. Production is not allowed. Confirm actual environment authorization; a label does not prove a target is non-production.
- Configure the original master project normally, with logical application/account IDs, approved expectations and relative routes. The master is an existing ordinary project; its past approvals, tests and history remain unchanged. Each application must have an explicit account (including anonymous/public). Managed profiles must have the same logical application IDs, roles and account aliases. Their URL, authentication and fixture settings may differ. Absolute environment-bound navigation paths in master cases must be revised first; no automatic rewrite.
- Profiles within a group must use distinct application and allowed origins and distinct credential/session environment reference names. Shared-origin deployment paths and common allowed IdP origins are intentionally not supported by this isolation rule. Session reuse remains bound to the exact origin/account/role and explicit identity check; reject shared resolved session-file paths among profiles when those references are present in the current process. Never store actual secrets in configuration. Operator-supplied references must point to isolated accounts and disposable fixtures; code cannot independently prove data isolation, environment ownership or separate actual credentials.
- Master changes block stale profiles before normal execution, discovery, approval and CI export. Explicitly sync a profile from master; exact unchanged case approvals remain valid, changed snapshots need review. A profile configuration change invalidates its profile approval; sync, approve the profile and review affected cases. Direct local functional draft edits are detected as drift; export/review them and promote desired changes to the master, then explicitly authorize discarding the local draft before synchronization. Historical versions remain in project history. Audit cases and baseline IDs are local to each profile and are not copied into the master catalogue.
- The environment owner reviews the profile, then a human reviews the exact resolved case snapshots with the existing Workbench/CLI. These are local human attestations, not enterprise identity controls. No AI may approve its own proposals. No action changes runtime dependencies or calls another model.

## Set up a group

Use the same `TESTHERO_DB` as the existing project. In commands below, `MASTER`, `GROUP`, `QA_PID`, `UAT_PID`, `CASE_ID` are actual IDs from the tool output; set them yourself. Use a private project directory for configuration files, never public source control. `qa-profile.json` and `uat-profile.json` are reviewed files, not shipped real credentials. First run `python "$TH/workbench/codex_cli.py" env --help`.

```bash
python "$TH/workbench/codex_cli.py" projects
python "$TH/workbench/codex_cli.py" env create "$MASTER" --reviewer "Human QA" --confirm
python "$TH/workbench/codex_cli.py" env set "$GROUP" qa qa-profile.json --reviewer "Human QA" --confirm
python "$TH/workbench/codex_cli.py" env set "$GROUP" uat uat-profile.json --reviewer "Human QA" --confirm
python "$TH/workbench/codex_cli.py" env status "$GROUP"
```

The profile file is `{ "configuration": { ... }, "overrides": {} }`. Copy the master project configuration **without its requirements array** and supply the correct environment type, URLs, accounts and authentication references for that profile. Preserve the logical IDs and roles. For the single-public-portal example below the master must already contain exactly those logical aliases (otherwise adapt it):

```json
{
  "configuration": {
    "environment": "qa",
    "applications": [{"id":"staff","url":"https://qa-staff.example.com/","roles":["Public"]}],
    "accounts": [{"id":"public:staff","application":"staff","role":"Public","anonymous":true}]
  },
  "overrides": {}
}
```

Replace the illustrative URLs; these are not real deployments. Keep full form/session auth mapping when required. Supply different allowed origins and distinct references for the other profiles. The manager validates the full effective configuration and case inventory using the existing runner contract.

### Approve and execute without AI

```bash
python "$TH/workbench/codex_cli.py" env approve-profile "$GROUP" qa --reviewer "Environment owner" --confirm
python "$TH/workbench/codex_cli.py" project "$QA_PID"
python "$TH/workbench/codex_cli.py" approve "$QA_PID" "$CASE_ID" --reviewer "Human QA" --confirm
python "$TH/workbench/codex_cli.py" env run "$GROUP" qa --build QA-002 --ids "$CASE_ID" --confirm
```

Repeat review and case approval separately for UAT and other profiles. `env run` without `--ids` selects all active functional master cases, **not only the approved subset**; it refuses if any are not currently approved in that environment. Use explicit IDs for smoke or selected-case campaigns; manual cases are not executed automatically. The existing Workbench project selector lists managed projects as `Master name [profile]`; its banner shows profile readiness/drift, and the execution dialog shows target URLs. Select the correct project and approve/run using the existing UI. Profile creation, configuration review, synchronization and campaign administration are CLI-first; there is no separate graphical environment editor. Existing `run` and `audit run` commands target the selected environment project ID and retain their original evidence/synthetic controls. No model call is required.

## Change, clone and compare profiles

- `env profile GROUP NAME` shows the private reviewed definition (no credential values); `env status GROUP` lists configuration readiness and current approved case IDs. Configuration readiness is not a live browser/authentication preflight.
- `env set GROUP NAME file --reviewer ... --confirm` creates a new profile or updates a reviewed definition. For a changed existing profile, run `env sync GROUP NAME --reviewer ... --confirm`, then `env approve-profile ...` and review changed cases. A master case change requires `env sync` in each profile before that profile can execute. `--discard-local` on sync is separately explicit and only for reviewed local functional drafts that were exported/promoted or intentionally abandoned; history is retained. Never edit the generated child catalogue as the source of truth.
- `env clone GROUP SOURCE DEST file --reviewer ... --confirm` creates a new child; provide a complete new configuration. If overrides are omitted, it proposes the source's overrides for review; supply `{}` to omit them. No approvals, session files, evidence or baselines are cloned.
- `env compare-profiles GROUP LEFT RIGHT` reports differing configuration sections and override case IDs without emitting data values. Drift checks compare the canonical source snapshot, resolved project and profile definition; they do not scan actual remote infrastructure or detect unreported application deployments.

## Environment-specific datasets and policy

Keep shared steps and assertions parameterized with declared case variables. The `overrides` mapping keys are active master case IDs. Allow only `variables`, `datasets`, and `policy` (independent source, expected outcome, reason). Any changed variable or dataset requires a reviewed policy/fixture explanation. An override cannot add new variables, actions, selectors, requirements or arbitrary code. Existing variable and dataset validation applies; no arbitrary formula engine. Use actual parameter references in the shared steps and independently validate that the overridden inputs affect the executable assertion. Example (illustrative only):

```json
{
  "TC-001": {
    "variables": {"expected_status":"Approved"},
    "datasets": [{"id":"uat_fixture_1","variables":{"expected_status":"Approved"}}],
    "policy": {"source":"Approved synthetic fixture specification v2, section 4","expected":"Approved status","reason":"UAT fixture uses its own test dataset"}
  }
}
```

These overrides produce an exact resolved case digest, even when master revision remains the same. Changing actual policy/oracle logic beyond parameterized inputs requires an approved master change or a separate case. Do not use overrides to make tests match actual output. No secrets/customer data in variables/datasets. Review full resolved steps before approving.

## UI/UX and visual baselines

Use existing audit commands with the managed execution project's actual ID (`audit guided`, `audit generate`, `audit baseline-import`, `audit baseline-approve`, `audit baseline-draft`, `audit run`, `audit report`). Baselines and audit records remain in that project's private folder/DB. A baseline record is additionally bound to the approved profile digest; a changed profile requires a new reviewed baseline even if the environment type has not changed. Never reuse QA imagery as UAT evidence. Master synchronization retains local audit cases and prior evidence; re-review stale cases, plans, and gates, not silently delete them. Manual WCAG/device and live Lighthouse checks are separate.

## History, comparison, CI and campaigns

```bash
python "$TH/workbench/codex_cli.py" env history "$GROUP" qa
python "$TH/workbench/codex_cli.py" env compare-runs "$GROUP" selected-runs.json
python "$TH/workbench/codex_cli.py" env campaign "$GROUP" builds.json --ids "$CASE_ID" --confirm
python "$TH/workbench/codex_cli.py" env campaign-history "$GROUP"
```

`selected-runs.json` maps names to exact historical run IDs, e.g. `{"qa":"<qa-run-id>","uat":"<uat-run-id>"}`. Comparison aligns case/dataset IDs, retains actual build and profile digests, and marks missing/not-selected outcomes; only identical resolved case definitions are labelled same-definition. That does not prove build, fixture or environment equivalence. `builds.json` maps names to exact build IDs, e.g. `{"qa":"QA-002","uat":"UAT-014"}`. Campaigns preflight all profiles and pin their versions before running sequentially, checkpoint each outcome, and retain blocked/unexecuted entries. Failures do not become passes; interruption leaves an incomplete campaign, with no auto-resume. Inspect core run history, confirm processes stopped and use existing recovery before a new authorized run. Profile status and history can be inspected without running browsers. Environment names/builds appear in private HTML reports; public summaries remain aggregate-only.

CI may invoke `env run GROUP NAME --build ... --confirm` after explicit human-reviewed environment/case setup in a protected runner. Keep the private DB, approved configuration, credentials and runtime available; do not share or copy sessions between profiles. Existing `ci-export PROFILE_PROJECT_ID` can export an explicitly approved resolved snapshot (frozen; re-export/review after changes). It is not a live group-synchronization mechanism. No configured Jenkins/Azure DevOps/GitHub Actions pipeline is automatically generated. No background agent, scheduled task, parallel campaign or production deployment is introduced.

## Verification and limits

`python -m unittest discover -s workbench/tests -p test_environments.py -v` exercises synthetic local persistence, approval gates, profile drift, session reference collision, policy overrides, baseline scope, actual CLI and report comparison. The campaign regression intentionally uses a failing subprocess fixture to verify blocked outcomes, not a successful live application. Run actual authorized multi-environment browser acceptance on the intended deployment before relying on the system for release decisions. Back up the private SQLite database when stopped before upgrading. Existing non-managed projects remain usable without migration to a group.
