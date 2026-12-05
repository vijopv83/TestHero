# P3/P4 verification

P3 source added: Business coverage Workbench tab and five views, native API routes, explicit preview/import/review/gap/snapshot actions, private and aggregate reports, QA Manager exact release binding, managed full-cycle design/plan gate and attached assertion-evidence gate. Legacy/direct regression unchanged. Environment-specific resolved cases cannot be assumed equivalent to anchor mapping: exact anchor cycle evidence required. No global standalone runner gate.

P4 source added: independent labelled synthetic benchmark/scorer, 21 coverage unit/API test methods in total (16 P1/P2 + five P3), opt-in Chromium Workbench navigation fixture and five additional agent prompts (42 total planned).

Measured: locally executed python coverage_benchmark.py self-check, result PASS: 12 clauses, six gaps, six adequate links, one unresolved, five control checks; actual agent evaluation NOT RUN. Local Git blob SHA afc315530b789f2e40ce160384a95e304084afe6 matches the exact committed benchmark source. This is scorer/fixture verification only. Source and JSON read-back checks are not runtime tests.

Blocked: GitHub clone failed DNS resolution in available container, so focused/full backend tests, Chromium Workbench navigation, actual Codex behavior, independent reviewer/real-project acceptance NOT RUN. Do not merge on the self-check alone. Run structural validation, focused/full unit tests and Chromium fixture in intended pinned runtime, investigate any failures, then evaluate an isolated unseen challenge and real project pilot. No live application or release approval claimed.
