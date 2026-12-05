# Local QA Manager — releases, cycles and reviewed evidence

This is a local single-operator extension, not an enterprise ALM service. The canonical project/case store and execution approvals are unchanged. A release can reference the anchor project or its named environment execution projects. Release/cycle records and their history live in the same private SQLite database. No secondary AI, model call, hosted service or automatic installation is required.

## Review sequence

1. Configure the existing project, independently confirm requirements and review functional cases. Create a release with an exact project version, requirement scope, critical requirements, explicit requirement/case exclusions and required gate names. Default gates are UI/UX, performance, rollback and security; changing this set is an explicit human scope decision, not a waiver of applicable requirements.
2. Freeze each cycle (smoke, SIT, regression, UAT, acceptance or other) against an actual target project, build, deployment attestation, selected case IDs, exact case digests and dataset instances. Use separate cycles for different environments or builds. Case ownership is optional; cycle owner is the default. New/stale requirements, unplanned in-scope master cases, changed cases, stale approvals and stale profiles remain blockers. Cases linked to the same requirement are all required within the active frozen cycles. Scope exclusions and case assignments are not security roles.
3. Confirm exact case snapshots and deployment identity before executing. The operator supplies the deployment ID, artifact SHA-256, source, observation time and reviewer from an authoritative deployment manifest. `manage artifact-hash` hashes a local file only; it cannot prove that this artifact is deployed. `manage run-cycle` binds the reviewed release/cycle/version and provenance to the run at execution. Ordinary approved CLI runs and manual results can also be attached with independent human evidence. The manager does not autonomously probe deployment identity. A build string alone is insufficient for attachment.
4. Attach a finalized actual run from the correct target, created after the cycle was frozen, with matching build, case revision/digest, dataset and explicit deployment identity/source. Attach each run once per cycle. The manager hashes the full saved run record and checks it on review. Hashes are local consistency checks, not signatures or tamper-proof storage. Unattached results do not count. Interrupted or stale latest attempts do not revive old passes. Mixed PASS/FAIL attempts require independent investigation of the exact attempt history; a subsequent attempt invalidates the investigation until reviewed again.
5. Log candidate defects from an actual attached assertion failure. Confirm or reject with human rationale, move confirmed defects through IN PROGRESS and READY FOR RETEST, then close only on a later passing compatible case/dataset on the same target and a new reviewed deployment. A later compatible failing retest can reopen. Preserve first failure and all events. Scope-changing fixes require a new reviewed release or case lineage review; automatic cross-revision defect closure is not allowed. Rejection does not convert the underlying failed test into a pass.
6. Record risks with owner/severity/mitigation, evidence gates and optional reviewed effort inputs. No critical/high risk acceptance is supported by this manager; do not downgrade a severity just to pass. Accepted lower risks require an expiry. UI/UX gate pass needs a current independently reviewed audit and its ready verdict; performance pass uses existing required budget observations. Other gate records are named human evidence attestations, not automatic security/rollback verification. Never enter actual secrets or client data in prompts, JSON, evidence or public source control.
7. A new fixed deployment can replace a prior cycle only via explicit `supersede`: same target and cycle type, later creation, different artifact hash, exact prior case definitions and complete passing replacement evidence. Earlier attempts, defects and gates are retained in history. Supersession cannot close a defect or approve a release by itself.
8. Generate private or aggregate-only HTML. The release report exposes requirements, unplanned cases, coverage, cycles, defects, risks, gates, mixed-attempt review and effort observations. Planned pass ratio, executed pass rate and execution coverage have distinct denominators. An effort observation is supplied/reviewed by a human; elapsed time comparison is not staff cost or ROI. The result can be NO-GO, INSUFFICIENT EVIDENCE or READY FOR HUMAN REVIEW. A human can record GO only when blockers are absent; this is a local recommendation, not authenticated deployment approval. Existing independent mandatory audit gates still apply.

## CLI from a private workspace

Use actual IDs/versions from the CLI; no automatic case approval. The same commands work without Codex once the runner and approved data exist. Check `manage --help` and each command's help. JSON below is an example, not a real project or deployment.

```bash
python "$TH/workbench/codex_cli.py" project "$PID"
python "$TH/workbench/codex_cli.py" manage create "$PID" release.json --confirm
python "$TH/workbench/codex_cli.py" manage show "$PID" "$RELEASE"
python "$TH/workbench/codex_cli.py" manage cycle "$PID" "$RELEASE" cycle.json --confirm
python "$TH/workbench/codex_cli.py" manage run-cycle "$PID" "$RELEASE" "$CYCLE" execution.json --confirm
python "$TH/workbench/codex_cli.py" manage attach "$PID" "$RELEASE" "$CYCLE" attachment.json --confirm
python "$TH/workbench/codex_cli.py" manage summary "$PID" "$RELEASE"
python "$TH/workbench/codex_cli.py" manage report "$PID" "$RELEASE" --out release.html
python "$TH/workbench/codex_cli.py" manage report "$PID" "$RELEASE" --out management-summary.html --public
```

`release.json`:

```json
{"project_version":3,"name":"Release 2.4","owner":"QA lead","target_date":"2026-12-20","reviewer":"QA manager","requirements":["REQ-01"],"critical_requirements":["REQ-01"],"exclusions":{},"case_exclusions":{},"required_gates":["ui-ux","performance","security","rollback"]}
```

`cycle.json` (replace IDs, versions and artifact evidence):

```json
{"version":1,"target_project":"PROJECT_ID","target_version":3,"name":"SIT","kind":"sit","owner":"QA lead","reviewer":"QA manager","build":"QA-002","case_ids":["TC-WEB-001"],"assignments":{"TC-WEB-001":"Tester A"},"provenance":{"deployment_id":"DEPLOYMENT_ID","artifact_sha256":"ACTUAL_64_HEX_SHA256","source":"Approved deployment manifest reference","observed_at":"ACTUAL_OBSERVATION_TIME","reviewer":"Environment owner"}}
```

`execution.json`: release `version`, `reviewer`, exact `deployment_id`, `artifact_sha256`; optional `ids` selects a reviewed subset. `synthetic_confirm`, `evidence`, `workers` use the existing runner safeguards. No new automatic approval. The run remains unattached until reviewed. `attachment.json`: current release `version`, `reviewer`, actual `run_id`, exact `deployment_id`, `artifact_sha256`, `source`. Each change requires the current release version, not the project version. For defect, risk, gate, supersession, assessment and reviewed mixed-attempt/effort actions the local Workbench provides JSON templates and human confirmation; the CLI uses the same service contracts.

```bash
python "$TH/workbench/codex_cli.py" manage defect "$PID" "$RELEASE" defect.json --confirm
python "$TH/workbench/codex_cli.py" manage transition "$PID" "$RELEASE" "$DEFECT" transition.json --confirm
python "$TH/workbench/codex_cli.py" manage risk "$PID" "$RELEASE" risk.json --confirm
python "$TH/workbench/codex_cli.py" manage gate "$PID" "$RELEASE" gate.json --confirm
python "$TH/workbench/codex_cli.py" manage supersede "$PID" "$RELEASE" "$OLD_CYCLE" supersession.json --confirm
python "$TH/workbench/codex_cli.py" manage review-instability "$PID" "$RELEASE" investigation.json --confirm
python "$TH/workbench/codex_cli.py" manage effort "$PID" "$RELEASE" effort.json --confirm
python "$TH/workbench/codex_cli.py" manage assess "$PID" "$RELEASE" assessment.json --confirm
python "$TH/workbench/codex_cli.py" manage defects-csv "$PID" "$RELEASE" --out defects.csv --confirm-private
```

Defect input includes `cycle_id`, `case_id`, `dataset` (null for single instance), `run_id`, `title`, `severity`, `owner`, `note`, version and reviewer. Transition input includes `status`, `note` and for closure/reopen an actual `cycle_id` and `run_id`. Risk input includes `title`, `severity`, `owner`, `status`, `mitigation`, optionally existing `id` and expiry for acceptance. Gate input includes `cycle_id`, `gate`, `status`, `source`. Supersession input includes `replacement`, `note`. Investigation requires cycle/case/dataset, a supported reviewed cause, note and source. Effort input has cycle ID, manual baseline minutes, setup minutes, automation wall minutes, maintenance minutes, manual review minutes and source. Assessment input includes `decision` and `rationale`. Every mutation also requires a human reviewer, current release version and confirmation. CSV is private, spreadsheet formula-leading cells are escaped, and external tracker import/synchronization is not implemented.

## Local Workbench

New **Releases & cycles** and **Environment manager** tabs expose scoped summaries and reviewed JSON action dialogs. The Environment manager can create groups and create/update/clone, synchronize and approve profiles; a review token covers the group, master and resolved project versions. It does not replace case approval. Actual GUI browser acceptance remains pending where browser HTTP is blocked. No external user/role authentication is introduced. Existing quality, discovery, baseline and execution commands remain available. CLI remains the authoritative route for cycle execution, backup and cancellation.

## Cooperative cancellation and recovery

```bash
python "$TH/workbench/codex_cli.py" manage cancel "$PID" "$RUN_ID" --reviewer "Human QA" --confirm
python "$TH/workbench/codex_cli.py" recover "$PID" --confirm-stopped
```

Cancellation requests are stored in the run record. The active case(s) finish with their normal cleanup; pending cases are marked blocked before starting. A cancellation request results in an interrupted run, never a passing run. Recovery is only after verifying affected processes have stopped and cleanup has been reviewed. Late worker finalization cannot overwrite recovered state. Rerun the reviewed affected cases as a new attempt. No forced process termination, durable worker queue, automatic restart or distributed execution is implemented.

## Backup and restore drill

Stop every Workbench/runner process and verify no writers or active jobs. Keep backup outside the current private database directory. The operation copies SQLite with its backup API, locally stored evidence/reports/baselines (up to 2 GB), checks integrity and records SHA-256 inventory. It excludes external account/session files; restore to a new directory only, validate all checksums and SQLite integrity, then set `TESTHERO_DB` to the returned path. Backups are sensitive and not encrypted or signed by TestHero. Use protected storage; verify environment and approvals before rerunning. No automatic retention/deletion.

```bash
python "$TH/workbench/codex_cli.py" manage backup /private/backups/testhero-20261205 --confirm-stopped
python "$TH/workbench/codex_cli.py" manage restore /private/backups/testhero-20261205 /private/restored/testhero --confirm
```

## Bounded API response contracts

The existing `api_assert` step accepts an independently reviewed `expected_schema` in addition to exact JSON/status/header expectations. Supported types: object, array, string, integer, number, boolean, null; enum, properties/required/additionalProperties, items/minItems/maxItems, minLength/maxLength, minimum/maximum. Unsupported keywords, refs and executable validators are rejected. Depth <=8, bounded contract size; strict response parsing rejects duplicate keys and nonstandard constants. This is a documented subset, not full JSON Schema/OpenAPI conformance. No body values are disclosed in assertion failure summaries.

```json
{"account":"public:app","action":"api_assert","method":"GET","path":"/status","expected_status":200,"expected_schema":{"type":"object","properties":{"amount":{"type":"number","minimum":0},"currency":{"type":"string","enum":["INR"]}},"required":["amount","currency"],"additionalProperties":false}}
```

## Independent Benchmark Lab

`python evals/benchmark_lab.py self-check` verifies six clean fictional policy models and 12 seeded mutations across commerce, banking, gold loans, fund administration, audit and SaaS. `generate DIRECTORY` creates a private blinded `challenge.json` and separate reviewer key. Give only the challenge to the skill/model under evaluation, in an isolated context without repository/answer-key access. Do not supply source implementation or answer key to the tested model. Capture the actual response unchanged; independently review every case and hash-bind challenge, key and response. `score DIRECTORY RESPONSE REVIEW` requires reviewer, model version, those SHA-256 hashes and a finding row for each case with result, response excerpt (documented omissions may be blank) and reviewer rationale. Detection and clean-control false positives have separate denominators; review extra incorrect findings separately. These are output-policy challenges, not full live business applications or measured agent effectiveness. The existing 32 behavioural evaluations remain separate and require actual Codex execution and independent review.

## Reproducibility and limits

The local runner and Workbench now pin the same tested direct Playwright and Pillow versions, and Workbench pins FastAPI/Uvicorn. This is not a cross-platform full transitive lock. Install only with operator approval, inspect dependencies, run `python -m pip check` and `quality readiness --launch`, then run the existing acceptance scripts. The [current capability registry](capability-registry.md) and [measured verification](../../workbench/VERIFICATION-manager-v21.md) distinguish code, local tests and missing acceptance. No authenticated multi-user RBAC, worker supervisor, physical device farm, production testing, sustained load, live SSO/MFA or external defect tracker integration is asserted.

## CI/CD integration pattern (operator-owned)

A protected non-production pipeline can call the reviewed existing runner without AI. Export the approved bundle privately (`ci-export PID --out bundle.json`), provision the same reviewed runtime and required secret references in the runner, then run the existing deterministic command with the actual build identity and an explicitly approved output folder:

```bash
python "$TH/starter/webqa/ci_run.py" "$PRIVATE_REVIEWED_BUNDLE" --build "$ACTUAL_BUILD" --out "$PRIVATE_NEW_OUTPUT" --confirm
```

Add `--synthetic-confirm` only for specifically reviewed synthetic fixtures. Keep the bundle, output JSON, JUnit and report in protected artifacts, not public pipelines. Verify build/deployment manifest and target authorization in your own CI, preserve nonpassing/blocked exit codes and independent manual release obligations. Do not auto-approve or silently reuse a stale exported bundle after catalogue/profile changes. This is a reusable command pattern, not a deployed Jenkins/Azure DevOps/GitHub Actions configuration or actual CI acceptance.

## Business coverage release binding
New releases on a mapped anchor project require an exact current human-reviewed coverage binding; unmapped projects can opt in with business_coverage_required true. Existing releases are not retroactively gated but may opt in by binding. Use `manage bind-coverage PROJECT RELEASE reviewed.json --confirm` (revision, fingerprint, review_id, release version, reviewer, note). The gate requires current design coverage, applicable release requirements, exact anchor-cycle case/dataset plans and attached compatible assertion evidence. It is additional to existing requirement, cycle, risk, defect and gate checks. See [coverage integration](business-coverage-workbench.md) for managed diagnostic subsets and current environment boundaries. No hard gate for independent direct regression.
