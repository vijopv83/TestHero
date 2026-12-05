# Report studio and remaining execution acceptance

TestHero's offline execution report, UI/UX audit and build quality evidence share a common responsive visual system. The original per-case steps, evidence references, result reasons, history, audit checks and audit files remain intact. No model, CDN, external font, hosted viewer or new runtime dependency is needed.

## Report types

- **Run report**: automatic private HTML report per saved run; outcome distribution, planned-instance pass ratio, exact environment/build, case details, search and status filters, expand/collapse, role/profile coverage and optional permitted synthetic screenshots. The old run remains immutable; export a fresh report from a completed saved run if desired.
- **Audit report**: existing `audit report PID BUILD OUTPUT_DIRECTORY`, with shared theme, audit score and conclusive coverage, release gates, detailed check tables, responsive role matrix, heatmap, historical comparison, Lighthouse observations and applicability review. The audit score is not a release authorization.
- **Build quality report**: `quality report PID BUILD --out quality.html`. Uses the current active functional catalogue and approvals, exact build, latest selected attempt for each case, all planned datasets and separate current audit/performance evidence. Missing/stale/unapproved or interrupted attempts remain unresolved. It is a point-in-time view, not a new test run or an approval. Historical attempt counts are not unique coverage; separate functional and audit denominators are intentionally not combined.
- **Aggregate export**: add `--public` to `run-report` or `quality report`; numeric aggregate outcomes and fixed status labels only, no project names, case identifiers, build identifiers, account values, screenshots or raw evidence. Review even aggregate outputs before sharing.

```bash
python "$TH/workbench/codex_cli.py" run-report "$PID" "$RUN_ID" --out run.html
python "$TH/workbench/codex_cli.py" quality report "$PID" QA-002 --out quality.html
python "$TH/workbench/codex_cli.py" quality report "$PID" QA-002 --out summary.html --public
```

Use the optional local Workbench **Quality & reports** tab to select an exact build, download either HTML export, view runtime availability, review page/device budget JSON and export explicit browser matrix drafts. Matrix drafts are not automatically imported or approved. Budgets require the current reviewed discovery plan, named reviewer and explicit confirmation; a concurrent project update rejects stale form submission. Full environment administration, audit setup, actual Lighthouse execution and campaigns still use the existing CLI. UI endpoint tests do not establish live browser UI acceptance.

## Remaining acceptance: operator machine

Use only an authorized isolated non-production environment and an approved local dependency source. The skill never downloads dependencies or invokes an external model itself. On your own machine, provision the existing Playwright runtime and optional locally approved Lighthouse and axe-core. Pin the axe script independently; set `TESTHERO_AXE_JS` and `TESTHERO_AXE_SHA256` to the approved path and digest. Use the installed local Chrome required by Lighthouse. Inspect the exact version and source of packages before installation. Do not bypass browser or network restrictions.

```bash
python "$TH/workbench/codex_cli.py" quality readiness --launch
python "$TH/workbench/tests/browser_matrix_v14.py" --out browser-matrix.json
python "$TH/workbench/tests/browser_axe_v017.py"
python "$TH/workbench/tests/lighthouse_acceptance.py" --out lighthouse-fixture.json
python "$TH/workbench/tests/browser_quality_v19.py"
python "$TH/workbench/tests/browser_live_v08.py"
python "$TH/workbench/tests/browser_reports_v20.py"
```

The readiness command checks installed files and optionally actual in-memory launches. It does not connect to a target, measure Lighthouse or assert a scanner passed. Review each fixture result separately; a blocked engine or unmeasured scanner is not a passing gate. The included loopback fixtures need free ports and local browser navigation permission. They are not actual customer deployment acceptance. After local acceptance, run the approved managed-environment profiles and record actual build-specific results, not just fixture results. Network/HAR and authenticated Lighthouse limits from the [quality execution guide](quality-execution.md) continue to apply.

## Real browser zoom and device verification

Actual browser zoom is distinct from viewport resizing, CSS scale, page-scale/pinch zoom and DPR emulation. No automatic true zoom success is asserted. Add a reviewed manual state obligation using the existing `audit state-obligations` workflow (check `audit --help`) and `verification_context`:

```json
{"kind":"browser-zoom","device":"Approved QA workstation","os":"Actual OS","browser":"Actual browser","version":"Actual installed version","input_method":"Browser zoom UI","zoom_percent":200}
```

The context requires 100–500 integer percent. The operator uses actual browser chrome to set the approved zoom, tests navigation, forms, dialogs, content clipping and reflow against independent expectations, and restores the original zoom. Record the matching actual context and evidence note using the existing human manual-result approval contract. A missing or different context cannot pass. For actual physical devices and assistive technology use the existing `physical-device` / `assistive-technology` context. This is structured manual verification, not a remote device farm or automated zoom engine.

## Bounded continuous-session dwell

The existing `workflow_endurance` probe accepts `closed_dwell_ms` (0–10,000 ms per cycle; total dwell <=45 s; overall existing observation time limit 75 s). With approved reversible synthetic fixture and specific observed controls it keeps a single context open through repeated open/close cycles, waits in the expected closed state, fails on an unexpected reopen/navigation and records renderer counters and elapsed time. The direct runner now enforces explicit synthetic authorization as the Workbench already does. This is limited same-session observation, not long-running soak or concurrent load testing. Extended load or physical-device automation needs a separate authorized local test harness; no real transaction or production test is permitted.
