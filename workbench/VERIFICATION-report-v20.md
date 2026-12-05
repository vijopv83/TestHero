# Report studio and quality acceptance — measured verification

Base: TestHero published quality execution upgrade `5e99e6c99d331b5d3dcf3193ffdfca739995c63d`. Existing runner, environments, case history, 88 knowledge packs and 100 core audit checks retained. No external AI calls or new runtime dependencies.

| Gate | Actual result |
|---|---|
| Backend regression | 158 passed (150 existing + 8 new) |
| Financial examples | 3 passed |
| Standalone dependency audit | 37 runtime modules, zero errors |
| UI/UX preservation | 100 definitions, zero errors |
| Workbench JavaScript syntax | Passed |
| Run report | Chromium synthetic 9-instance fixture: 4 passed, 3 deliberately seeded failures, 1 blocked scanner, 1 manual not run; search/filter/expand/collapse and responsive checks passed |
| Build, aggregate and run report reflow | All 3 rendered at 320, 390, 768, 1440 CSS px without page overflow; scoped table headers verified |
| Bounded same-session closed-state dwell | Good fixture passed; deliberately unexpected panel reopen detected |
| Prior advanced browser/API fixture regression | 17 outcomes matched expected; actual loopback APIRequestContext and in-memory Chromium |
| Browser matrix | 10 Chromium good/bad outcomes matched; Firefox/WebKit blocked (executables unavailable) |
| Synthetic authenticated live fixture | BLOCKED: browser policy prevented both portal navigations |
| Integrated browser HTTP / network / HAR | Navigation BLOCKED; actual network/HAR not run |
| Actual Lighthouse mobile and desktop | BLOCKED: local CLI unavailable; no scores |
| Actual axe | BLOCKED: approved local hash-pinned bundle unavailable |
| True browser zoom | BLOCKED in attempted isolated Chromium extension fixture (service worker did not start); structured manual zoom context validation passed; no automation claim |
| Physical devices / real assistive technology | NOT RUN |
| Full continuous soak/load | NOT RUN; bounded dwell is not sustained load |
| Workbench quality report endpoint | Synthetic local FastAPI test passed; no live GUI browser acceptance |

Report build tests cover exact build, stale approval, interrupted latest attempt, aggregate privacy, private export permissions, UI download endpoint, audit theme preservation, structured zoom context and bounded dwell validation. Actual browser fixture evidence in `browser-reports-v20.json`; local availability and rerun summaries in `acceptance-report-v20.json`.

The Workbench Quality & reports tab supports exact build HTML download (private or aggregate), runtime inventory, reviewed performance-budget JSON and explicit matrix draft export. Full graphical environment administration, automated real zoom, physical-device automation, integrated live network and actual target CI remain open. The build report evaluates current catalogue/approvals; it never replaces historical snapshots or approval gates. Private reports may contain business information; aggregate exports use fixed labels and counts only.

Reproduce with the [report studio guide](../references/core/report-studio.md). Do not represent a synthetic fixture, blocked runtime, manual attestation schema or report generation as release approval.
