# P3 — Business coverage Workbench and release integration

Source implemented; actual application/browser and full runtime acceptance pending. Use the existing local Workbench startup instructions and private TESTHERO_DB. The same P1/P2 service calculates CLI and UI metrics; the browser never invents a numerator.

## Business coverage workspace

- Business map: expand module, process, use case and scenario to view expected outcomes and obligation states. Dimension table uses canonical metrics.
- Traceability: filter by case, scenario, obligation or status; exact case revision, test assertion, dataset, review decision, staleness and evidence.
- Gaps: risk-ranked gap list, owner and disposition; explicit human review. Accepting risk never fills a missing obligation.
- Review: preview a complete JSON map, explicitly confirm import of exact preview token, then review applicability, rule confirmation, independent oracles, mapping adequacy and exclusions. A draft is never automatically approved. Review dialogs use JSON and human confirmation; they are not a visual drag-and-drop editor.
- History: map/review/gap history and immutable snapshots. Select an exact build for execution/verified metrics; no build means not assessed. Private downloads require confirmation; aggregate report omits identifiers.

The API is served by the existing loopback-only, mutation-token-protected FastAPI Workbench. UI data is escaped; no external services, model calls or remote scripts. No authenticated multi-user workflow, visual drag-and-drop editing or independent deployment identity is implied. JSON edits are versioned and validated by the canonical service.

## QA Manager release gate

When a release is created on a project with a business map, business_coverage_required becomes true regardless of a false flag. An unmapped new release can explicitly opt in. Pre-existing releases and unmapped non-opt-in releases retain legacy behavior and report NOT ASSESSED, never business completeness. Binding a legacy release opts it in.

Review the business map, resolve unknown scope and critical/high design gaps and ensure each frozen release requirement is represented by an applicable obligation; critical release requirements require complete design even if their scenarios have lower risk. Then bind the exact current review:

    python workbench/codex_cli.py coverage status PROJECT
    python workbench/codex_cli.py manage bind-coverage PROJECT RELEASE binding.json --confirm
    python workbench/codex_cli.py manage summary PROJECT RELEASE

binding.json: release version, coverage revision, fingerprint, review_id, reviewer, note. Use current values and real human review; no automatic confirmation. In Releases & cycles, Record reviewed action → bind-coverage pre-fills identifiers only. The frozen release record retains the complete design snapshot and hash. A new map/review or case/requirement fingerprint drift requires explicit re-review and binding. No silent downgrade.

The design/plan gate is conservative: the entire anchor map must be reviewed and ready within its declared scope; required in-release critical/high obligations (also critical release requirement obligations, including lower-risk ones) and unlinked critical/high obligations must have all adequate assertion cases/datasets planned in active exact anchor cycles. A release-level exclusion cannot erase an applicable mapped obligation. Do not assume environment-specific resolved case equivalence: this version requires exact anchor-project cycles for business assertion evidence. Multi-profile equivalence or per-profile coverage binding is future work. Existing environment-specific QA Manager execution remains available under its prior controls, but such a cycle alone cannot satisfy a gated anchor map.

For a gated release, a managed full cycle cannot start while the design/plan gate is unresolved. A diagnostic strict subset of the planned cases may execute with explicit existing run authorization plus coverage_diagnostic true and a diagnostic_reason; it never waives release readiness. For example, include those fields and explicit ids in the documented manage run-cycle JSON. The actual run records this diagnostic status. Independent direct runner and previously approved unchanged standalone regression retain their prior approval paths; the skill-level coverage review applies to new/changed scope. This is not a global standalone runner hard gate.

Release readiness also checks the mapped assertion evidence in latest explicitly attached, compatible cycle runs, using the P1 evidence evaluator. PASS without the mapped assertion step, stale snapshots, interrupted runs, wrong dataset/build/profile, missing results and unattached runs do not satisfy this gate. All planned matching anchor cycle evidence for required links must meet the expectation. Manual evidence requires a reviewed current manual case and actual note. If no critical/high or critical-requirement obligations apply, assertion-evidence gate is NOT APPLICABLE, not PASS. Existing requirement, cycle, deployment attestation, defect, risk and quality gates remain mandatory; no automatic GO or release authorization. The release report includes gate status and private missing plans/assertions; aggregate output keeps identifiers private.

## Acceptance

Run focused coverage unit/API fixtures and full Workbench regressions, then actual Chromium synthetic Workbench navigation:

    python scripts/validate.py
    python -m unittest discover -s workbench/tests -p 'test_business_coverage.py'
    python -m unittest discover -s workbench/tests
    python workbench/tests/browser_business_coverage.py

The opt-in browser fixture routes browser requests to the in-process FastAPI TestClient, so it checks actual rendered local Workbench navigation, not external network or authenticated target application acceptance. Test on the intended local deployment as well. See the [verification record](../../workbench/VERIFICATION-business-coverage-p3-p4.md).
