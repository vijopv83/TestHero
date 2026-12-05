# Build verification — v0.4
- Structural validation: 12 domain packs, 22 planned agent evaluations, zero errors.
- Original deterministic Python regression: 3/3 passed.
- Workbench backend test suite: 7/7 passed, including approval enforcement, edit invalidation, stale mapping and requirement revision enforcement, retirement, request token and optimistic locking, persisted manual NOT RUN and simulated runner BLOCKED outcomes, static asset serving.
- JavaScript syntax validation: passed (`node --check`).
- Chromium process and in-memory page rendered; localhost UI navigation blocked by `ERR_BLOCKED_BY_ADMINISTRATOR`. Browser smoke test did not execute the workflow. Actual website execution is not verified. Browser smoke script included for authorized local execution.
- No live user websites or credentials used. No GitHub publication attempted. No agent evaluation scenarios executed.

## v0.5 verification — 2026-12-04
- 13/13 backend/unit tests passed, including six new discovery/approval/validator checks. Discovery lifecycle tests use mocked observation reports, not live navigation.
- 3/3 original financial regression tests passed.
- Real Chromium in-memory DOM extraction check passed, including required fields and exclusion of hidden/input values. This does not establish live navigation or execution success.
- Attempted authenticated discovery of both synthetic portals: zero screens, both blocked. Direct Chromium navigation to http://127.0.0.1:8765/ returned `net::ERR_BLOCKED_BY_ADMINISTRATOR`. Existing live two-portal browser smoke test remains unverified in this environment.
- Structural validation: 0 errors; all 57 baseline files retained; all 12 domain packs plus index byte-identical. JavaScript syntax check passed.
- 22 agent evaluations remain NOT RUN. No competitive benchmarks, real-customer website exploration, SSO, autonomous business inference, or production release certification performed.
- The weak assertion guard is a heuristic and cannot establish semantic coverage. New execution actions and step-level records were checked structurally but not exercised against a live site here.
