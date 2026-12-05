# Acceptance evidence and reporting

Use for RELEASE, RETEST, change-impact reviews and evidence/report requests. This is a local, single-session workflow; no external reviewers, hosted report publishers, subagents or automatic model calls. A human reviewer remains responsible for sign-off. TestHero must not approve its own executable plan or release.

## Plan outcomes before execution
Use templates/acceptance-evidence.csv as a private review ledger, not a second execution database. Link each item to its approved requirement revision and canonical case ID (or clearly labelled manual obligation). Define the expected business outcome, role/state, fixture, required observation and evidence medium. Examples: exact calculation and independent reference; denied action and verified absence of side effect; successful transition and persistent record; responsive layout and actual viewport; approved visual baseline and actual comparison. A screenshot of a button alone cannot prove authorization or a financial calculation. A log alone may not establish a visual outcome.

For each required evidence item record original run ID, build, test revision, scope, environment, account/role reference, dataset/profile, capture date, private artifact pointer, inspected finding, result and reviewer. Store no raw secrets in the ledger. Use the canonical runner for actual outcomes; a ledger cannot change a run result. A missing required artifact or insufficient observation leaves that acceptance obligation unresolved; report it as BLOCKED/NOT RUN according to actual cause, not as a passing statement. Evidence metadata is not proof the artifact exists; a qualified reviewer must inspect it.

## Reuse evidence without inventing a new run

| Situation | Action |
|---|---|
| Documentation-only change | Preserve prior product results with original provenance; review changed documentation/skill separately |
| Request to regenerate an HTML report | Use saved results and permitted evidence; do not rerun the application merely to reformat |
| Same behavior, relevant build/config/fixture/contract unchanged | Human reviews whether evidence remains applicable; link the original run |
| Behavior or expectation changed, evidence missing, stale or failed | Execute the missing/affected approved cases, retain unaffected original evidence |
| Unknown impact, stale approval or release scope changed | Require re-review and broader regression; do not infer equivalence |

Do not change original run timestamps, approval hashes, build IDs or case results to make historic evidence appear current. Reuse is a reviewer decision about supporting material, not an automatic override of existing build/revision eligibility gates. A new build may still require fresh execution even if prior evidence is useful. If the user requests a fresh run, honor the normal authorization and approval requirements. A report-only request does not authorize a product mutation or external publication.

## Separate builder and reviewer responsibilities
The active session may draft expectations, execute authorized tests and prepare a report, but cannot serve as independent human sign-off. Present the requirement/case-to-evidence matrix, exceptions, conflicting observations, exact failures and unresolved items for reviewer inspection. Avoid duplicated analysis: load only the current project facts and necessary local references. Do not call a second model or agent to simulate independence.

## Final report
Use the existing automatic standalone HTML run report and the separate build-wide UI/UX audit report where applicable. Report the actual case/dataset/profile denominators, first failure and retests, planned vs executed, expected vs observed, defect vs harness vs environment, evidence availability, scope gaps, remaining mandatory gates and recommended decision. Report generation or successful upload is not proof of product acceptance. Reuse run-report for existing runs (check CLI help); share aggregate-only by default. Human evidence review and full WCAG, regulatory, real device or live authenticated acceptance remain distinct from synthetic regression.

## Finish criteria
The release recommendation is GO, CONDITIONAL GO, NO-GO or INSUFFICIENT EVIDENCE under the existing governance rules. No numerical score substitutes for missing mandatory coverage, approved expectations or independent closure. The final decision is the authorized human's.
