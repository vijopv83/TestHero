# Advanced local quality execution

This extends the existing approved-case runner; it does not introduce an AI service, external skill, or a competing test catalogue. Configure the target, accounts and fixtures through the existing private project or named environment. All sample identifiers below are placeholders. Confirm the exact scope and review the case snapshot before execution. Never use real payments, customer files or production targets.

## Select a risk-based matrix

Choose explicit functional case/profile pairs rather than expanding every combination. Example `matrix.json` (replace the case ID):

```json
{"selections":[{"case_id":"TC-001","profile":{"browser":"chromium","width":390,"height":844,"theme":"light"}},{"case_id":"TC-001","profile":{"browser":"chromium","width":1440,"height":900,"theme":"dark"}}]}
```

```bash
python "$TH/workbench/codex_cli.py" quality matrix "$MASTER" matrix.json --out matrix-drafts.json
python "$TH/workbench/codex_cli.py" cases "$MASTER" matrix-drafts.json --confirm
```

Review the generated cases; they have stable derived IDs and source fingerprints. Source changes invalidate stale derived approvals. For named environments, sync the master and independently review the resolved cases. The command accepts at most 100 explicit pairs. Keep profile-specific visual baseline assertions in separate cases. Use approved profiles to cover width, height, browser, colour preference, touch/mobile emulation, locale, contrast and other supported settings. A viewport reflow test is not browser zoom or actual-device acceptance. True zoom, actual screen readers and physical devices remain manual obligations. WebKit emulation is not device Safari.

## Execution, sharding and repetitions

Default execution remains sequential. Only explicitly reviewed, anonymous, read-only synthetic cases with isolated fixtures can run with up to four workers. Transactional and authenticated cases stay sequential. `--synthetic-confirm` is separate from human case approval and does not grant authorization for an unsafe target. Do not assume independent browser contexts isolate a shared server database.

```bash
python "$TH/workbench/codex_cli.py" env run "$GROUP" qa --build QA-002 --ids "$CASE_ID" --workers 2 --synthetic-confirm --confirm
python "$TH/workbench/codex_cli.py" quality shard "$PID" --build QA-002 --index 1 --count 3 --ids "$CASE_ID" --confirm
python "$TH/workbench/codex_cli.py" quality repeat "$PID" --build QA-002 --ids "$CASE_ID" --cycles 5 --synthetic-confirm --confirm
```

Sharding partitions a pinned, sorted case selection (1–32 shards). Use the same explicit IDs/revisions for every shard; the CLI does not provide a distributed scheduler or consolidated shard merge. Each run retains its own results. Repeat uses 2–20 fresh-context runs and stops on nonpass or a changed snapshot. Existing bounded same-page endurance probes complement it; neither is a full load/soak test. CI integration requires explicit project-specific configuration. Avoid overlapping runs against the same store.

## API, browser and network assertions

Use the canonical approved step format and consult `starter/webqa/quality_actions.py` for exact action fields and limits. New actions cover API status/JSON/header assertions, observed network responses, console errors, bounded containment/reflow/orientation/text-fit and locale checks, touch interactions, popup handling, synthetic uploads, download size/hash, permission state and Chromium renderer task time. Renderer task time is not host CPU utilization. Existing visual, heap/DOM and accessibility probes remain available.

API requests use the account context, scoped same-origin paths, no redirect following, bounded responses and independently approved expected values. Mutating API methods require explicit synthetic isolation and cleanup; no automatic real transaction. Approved network rules support exact method/path JSON fixtures, abort and bounded delay; Chromium network emulation supports bounded latency/throughput. These are controlled tests, not unrestricted network interception. Mock success is not integration acceptance. Never use these features on real customer traffic.

Private synthetic diagnostics require explicit permission. Upload only bounded synthetic fixtures; downloads are checked locally. Preserve first failures and do not change expected values to match actual results. Trace capture remains private and can contain sensitive content. Open an existing recorded trace locally with `quality trace PROJECT RUN TRACE_NAME --confirm-private`; do not upload traces to a hosted viewer. HAR export is restricted to independently verified anonymous synthetic GET JSON fixtures, not raw recording of sessions, credentials, headers or real timings. Use `quality har-export --help` and `quality har-import --help` for exact arguments; imported rules are drafts and require review. Never import real browsing captures.

## Lighthouse and performance budgets

Use existing `audit` setup and observed base screen IDs. Provision the approved local Lighthouse executable and browser separately; missing runtimes remain BLOCKED. The existing axe-core adapter similarly requires the locally provisioned hash-pinned script. No automatic downloads or hosted performance service. Example `budgets.json` (illustrative policy, not a measured result):

```json
[{"screen_id":"OBSERVED_SCREEN_ID","device":"mobile","min_scores":{"performance":90},"max_metrics":{"largest-contentful-paint":2500,"cumulative-layout-shift":0.1},"source":"Approved project lab budget, revision 1","required":true}]
```

```bash
python "$TH/workbench/codex_cli.py" quality budgets "$PID" budgets.json --reviewer "Human QA" --confirm
python "$TH/workbench/codex_cli.py" audit lighthouse "$PID" "$SCREEN" QA-002 mobile --confirm
python "$TH/workbench/codex_cli.py" quality performance "$PID" QA-002
python "$TH/workbench/codex_cli.py" quality compare-performance "$PID" QA-001 QA-002
```

Lab duration metrics are milliseconds; CLS is dimensionless. Desktop and mobile budgets are separate. Required missing/failing measurements block the applicable release gate. The comparison reports numeric deltas only for matching scope, version, complete measurement settings and source. Lab variability remains. Existing `audit lighthouse --report` accepts operator-collected reports after human login and validates the route; provenance is not independently established. Imported observations cannot automatically pass a required budget; the implementation does not provide an automatic authenticated Chrome session handoff. Use an independent human review and preserve unresolved gates. No lab score proves field Core Web Vitals or full accessibility.

## Acceptance boundaries

See [verification](../../workbench/VERIFICATION-quality-v19.md) for actual checks and blocked work. Physical-device automation integration, true browser zoom automation and extended continuous-session soak/load testing are not implemented. Live HTTP navigation was blocked in the development sandbox, so integrated network interception, HAR recording/replay, popup, permission and throttling paths require target acceptance. Live Lighthouse/axe, Firefox/WebKit and authenticated applications require the installed runtimes and an authorized environment. Manual evidence is not automatic device coverage. All execution remains deterministic and independent of ChatGPT/Codex after approval.
