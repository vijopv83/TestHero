# v0.8 verification — 2026-12-04

## Results in the build environment

- 49 Workbench unit/API tests passed (41 baseline, 8 new Codex workflow tests).
- 3 original financial regression tests passed.
- Four real Chromium in-memory scripts passed: DOM extraction, v0.6 reliable actions, v0.7 datasets/evidence, and v0.8 observation-to-compiled-case with two passing repeats and one seeded incorrect amount detected.
- CLI init/list smoke passed using an isolated temporary SQLite database.
- JavaScript syntax and skill structural validation passed.
- Live v0.6 runner and v0.8 authenticated discovery: BLOCKED by Chromium policy (`ERR_BLOCKED_BY_ADMINISTRATOR`/browser policy blocked navigation). Both synthetic portals responded to Python HTTP requests, but browser authorization remained blocked. No policy was changed or bypassed. The v0.8 full chain stopped before proposal creation. Live Workbench browser UI acceptance is not verified.
- Codex executable not found in the build environment. Actual Codex inference and agent evaluations (22 baseline scenarios) not run. Model proposals in tests are synthetic fixtures, not real inference. No customer URLs were accessed.

## Scope and decisions

Codex is the primary semantic planner; no nested model process or extra AI service is required. The local CLI uses the same application database as the optional Workbench. Review and approval remain separate local operator actions. The compiler validates evidence, scope and structural rules; human review establishes independent expectations. It does not prove semantic adequacy. Auto-discovery is limited to bounded links, tabs and optionally explicit expanders, not exhaustive arbitrary SPA exploration. MFA/SSO, independently benchmarked domain understanding, comprehensive financial oracles, and complete seeded-defect benchmarks remain open. Existing 12 domain packs are unchanged. Use `CODEX.md` for local install and acceptance.
