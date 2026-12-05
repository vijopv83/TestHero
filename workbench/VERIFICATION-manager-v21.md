# QA Manager and trust backlog — local measured verification

Base: published TestHero report-studio update `29ba0616452c9d7a2e4e6a9d0bb0ba4669fc753a`. Runtime source modified from the locally tested v0.17–v20 chain; full GitHub tree preservation and changed-file blob comparisons are publication checks, not application acceptance.

| Check | Actual result |
|---|---|
| Backend unittest discovery | 176 passed (158 retained + 18 new) |
| Financial examples | 3 passed |
| Static standalone audit | 41 runtime modules, zero errors |
| 100 UI/UX core definitions | Zero preservation errors |
| Workbench JavaScript syntax | Passed |
| Local backup/restore | SQLite, case approvals, release records, history and report artifacts restored; tampered backup rejected |
| Cooperative cancel/recovery | Cancellation before execution blocked case; late worker could not resurrect recovered state |
| Release management | Requirement drift, stale cases, exact cycle/build/attestation, attached run digest, mixed attempt review, defect closure/supersession, risk/gates and effort tests passed |
| UI/UX audit latest attempt | Later interrupted attempt did not reuse prior PASS |
| Workbench API | Release summary/export, profile stale-review token, local mutation guard tested; live GUI browser acceptance not run |
| Actual Chromium offline report | Private and aggregate release reports: 320, 390, 768, 1440 CSS px each; no page overflow, scoped table headers |
| Actual Playwright APIRequestContext | Valid loopback JSON contract passed; boolean type mismatch, duplicate key and missing required field all failed as expected |
| Benchmark fixture checks | Six clean controls and 12 deliberately faulty policy outputs; blind packet separates reviewer key; no actual model score |
| Actual Codex | Executable unavailable; 32 behavioural evaluations remain NOT RUN |
| Actual Lighthouse/axe/Firefox/WebKit | Runtimes unavailable; readiness blocked; no scores |
| Live authenticated/browser HTTP, network/HAR, physical devices/AT, actual zoom and sustained load | Not run in this update; prior browser navigation policy restriction documented in v20 |

Reproduction: `python -m unittest discover -s workbench/tests -p 'test_*.py'`, `(cd starter/qa && python -m unittest discover -s tests)`, `python scripts/audit_standalone.py`, `python scripts/audit_ui_preservation.py`, `node --check workbench/static/app.js`, `TESTHERO_CHROMIUM=/path/to/approved/chromium python workbench/tests/browser_manager_v21.py`, `python evals/benchmark_lab.py self-check`. `browser-manager-v21.json` records the six actual fixture/report outcomes and `manager-readiness-v21.json` records actual runtime availability. No real customer data used. Run full repository validator from the full checkout (extended domain files are absent in the local runtime-only checkout used to run these tests).

## QA architect / lead / manager backlog disposition

| ID | Status and boundary |
|---|---|
| P0-01 | Pending real authorized authenticated deployment |
| P0-02 | Blind policy-output lab implemented; actual independent agent effectiveness and full app benchmark pending |
| P0-03 | 32 existing cases retained, Codex unavailable, NOT RUN |
| P0-04 | Direct dependencies harmonized/pinned; full transitive cross-platform lock/reinstall acceptance pending |
| P0-05 | Release-scoped requirement and unplanned case coverage implemented, synthetic-tested |
| P0-06 | Release/cycle/owner scope, assignments, evidence and history implemented, synthetic-tested |
| P0-07 | Exact deployment ID/artifact hash attestation bound to managed run; no independent live deployment identity |
| P0-08 | Durable cancellation request, case-boundary stop and explicit recovery verified; supervised durable workers/auto restart pending |
| P0-09 | Evidence-linked local defect transitions, compatible retest/closure and reopen implemented, synthetic-tested |
| P0-10 | Current authoritative routing/registry; old instructions retained as history; actual instruction-following eval pending |
| P0-11 | Actual Lighthouse/axe/Firefox/WebKit blocked by unavailable runtimes; Chromium offline verified |
| P0-12 | Local quiescent backup/restore drill passed; encrypted off-site backup/retention not added |
| P1-01 | Environment Manager reviewed GUI actions/API; live browser acceptance pending |
| P1-02 | Releases & cycles GUI/API; reviewed JSON dialogs, not polished wizard; live browser acceptance pending |
| P1-03 | Existing dataset support; reusable fixture factories pending |
| P1-04 | Existing setup/cleanup and recovery; leased fixture lifecycle pending |
| P1-05 | Cycle/case owner assignments implemented, not authenticated RBAC |
| P1-06 | Same-deployment mixed attempts and independent diagnosis reviews; statistical flaky analytics pending |
| P1-07 | Existing CLI baseline management; dedicated GUI pending |
| P1-08 | Strict bounded JSON schema subset verified with actual loopback APIRequestContext; full OpenAPI/JSON Schema pending |
| P1-09 | Existing cross-environment comparison; historical trend dashboard pending |
| P1-10 | Impact validation against independently seeded indirect dependency mutations pending |
| P1-11 | Authenticated parallel execution pending; keep conservative read-only synthetic restriction |
| P1-12 | Release HTML report implemented and rendered at four widths |
| P2-01 | Multi-user identity/RBAC/collaboration pending separate architecture |
| P2-02 | Distributed workers pending separate architecture |
| P2-03 | Local run digests and backup checksums; enterprise signing, retention and immutable archive pending |
| P2-04 | Physical-device automation pending |
| P2-05 | Sustained load/soak pending |
| P2-06 | Private spreadsheet-safe defect CSV export; external tracker import/sync pending |
| P2-07 | Existing CI bundle runner + documented local command example; project CI provisioning/acceptance pending |
| P2-08 | Reviewed cycle effort observations implemented; not automatic productivity measurement |
| P2-09 | Elapsed-time comparison, not financial ROI dashboard |
| P2-10 | Historical defect-based prioritization pending |

Local acceptance supports a controlled pilot, not production readiness or enterprise certification. Human approvals are local attestations, backups are private but not encrypted/signed by TestHero, artifact hashes do not establish deployed identity, and test counts do not measure model effectiveness. No new mandatory runtime packages introduced.
