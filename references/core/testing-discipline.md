# Native testing discipline

Use this guide for authoring tests, reviewing existing tests, reproducing bugs, maintaining regression suites and interpreting execution evidence. It is an internal reference loaded by the active TestHero session, never an invoked skill or separate agent. The project owns its existing code and canonical test assets. Follow the standalone contract, authorization and human approval gates.

## Choose the task

| User goal | Method |
|---|---|
| Implement a feature or fix a bug test-first | Agree behavior and public test boundary; fail-first vertical slice; minimal implementation; separate refactoring review |
| Test an existing app without changing its code | Observe authorized behavior, establish an independent oracle, draft and review; execute approved cases only |
| Review a test suite | Inspect assertion strength, isolation, diagnostic value, reliability and risk coverage |
| Diagnose a failed or flaky run | Preserve first failure, identify cause, propose bounded retest or separately reviewed repair |
| Reduce regression time | Propose smoke/core/extended tiers; use impact plus risk, not line coverage alone |
| Verify delivery | Review requirement-linked evidence from the actual target; keep unresolved outcomes visible |

## 1. Agree what is being tested

Read the existing private project context, glossary, architecture decisions, requirements and test conventions when available. Do not ask questions that these artifacts answer. Use approved business terminology in test names. A seam is an observable public boundary such as a browser workflow, API, exported report, public service interface or pure calculation contract. Record the boundary, business intent, inputs/outputs, what the test can detect, what it cannot detect and independent source of expected behavior in the test-seams template. Obtain human confirmation of new boundaries and executable expectations under the existing approval workflow; do not ask again for an unchanged approved scope.

Choose the cheapest reliable layer. Test independent business arithmetic at the calculation boundary; test integration contracts and persistent outcomes at the appropriate public interface; use full browser journeys for meaningful cross-role and cross-system behavior. Do not require source or database access for URL-only work. Where authorized, independently reconcile durable effects through the agreed API, report or read-only data boundary. Do not assert private implementation details or use a database as a substitute for a public contract.

## 2. Test-first engineering (only when authorized to modify the target)

Keep QA-only tasks separate from implementation. An actual existing bug may be characterized by a failing approved test; a QA-only request never authorizes fixing it. For an explicitly authorized implementation change, work one small behavior at a time:

1. Define an independently sourced expectation at an agreed seam. Identify the precise target fault.
2. Write one focused test and run it on the original behavior. Record the exact command, selected/collected tests, build, failure and reason. RED means the relevant assertion failed for the intended behavior. Missing runtime, syntax error, no tests collected or wrong fixture is BLOCKED, not RED.
3. Make the smallest authorized change that satisfies the behavior; keep the approved assertion unchanged. Run the same test against the changed build. GREEN means the expected scenario was actually exercised and passed.
4. Run the affected suite plus required risk-based regression; report anything not run. Review refactoring separately after behavior is established; rerun affected behavior after structural changes.

If the original already passes, investigate whether the defect is reproducible and the assertion is sensitive. Do not create a fake failing test or modify the expected output to manufacture RED. Do not write a large speculative batch before learning from the first slice. Do not automatically edit the application or approve your own test.

## 3. Test quality review

Review existing tests before generating redundant ones. Use templates/test-quality-review.csv for findings. Every finding needs a location or case ID, observable risk, rationale, and concrete recommendation. A smell is a candidate until evidence establishes a problem.

| Dimension | Look for | Stronger alternative |
|---|---|---|
| Intent/readability | Unclear behavior, irrelevant setup, unexplained constants | Named business outcome, minimal fixture, explicit units and context |
| Oracle strength | Truthiness only, tautology, copied app formula, snapshot updated to actual | Independent literals/worked example, boundary and side-effect assertions |
| Reliability | Fixed sleeps, ambiguous selectors, ordering and shared data assumptions | Observable readiness, unique semantic target, isolated deterministic fixtures |
| Diagnostics | Generic exception, hidden retry, swallowed error, missing expected/actual | Scoped assertions, first failure, reproducible context, safe evidence |
| Design | Private method or exact internal call coupling, excessive mocks | Approved public boundary, real integration where feasible, double external dependencies only |
| Coverage | Happy paths only, duplicate coverage without extra assertion, absent negative permission | Risk-based partitions, invalid transitions, limits, isolation and recovery |
| Generated-test integrity | Invented locators, no actual assertion, uncollected test, simulated outcome presented as real | Observed selectors, actual execution evidence, explicit unsupported checks |

Test the tests: when authorized and feasible, use a disposable synthetic fixture with a known-good control and a deliberately wrong implementation or fixture of the same contract. Pin expectations and execution conditions. Run unchanged tests against both; a good control must pass and the seeded defect must fail the relevant assertion. Retain unexpected failures and missed defects. Count detected faults / deliberately exercised faults; report unevaluable and equivalent mutations separately. Never seed faults in a live customer environment. A fixture benchmark is not product coverage, and a mutation test is not automatically available just because a playbook mentions it.

Examples for review: a submit-button visibility test does not prove the backend prevents an unauthorized transaction; a successful HTTP status alone does not prove persisted data; an independent rounding example can distinguish two tests with identical statement coverage. If a mutated fixture cannot be executed, label the proposed benchmark NOT RUN.

## 4. Failure and selector maintenance

Reproduce under the same build, account role, tenant, data and browser when feasible. Preserve the first failure and compare setup, target availability, assertion, fixture, time, locator, dependency and cleanup. Distinguish application defect, harness issue, environmental block, data problem, ambiguous requirement and unexplained intermittent behavior. A passing rerun does not erase an earlier failure. If no stable reproduction, record observed attempts rather than invent root cause. Default to at most two diagnostic reruns in the same session unless an owner authorizes a larger experiment; this is a workflow budget, not a hidden runner retry.

When a selector changes, compare approved route, account, frame/state, accessible identity, unique attributes and surrounding context with fresh observed evidence. If multiple matches, unobserved state, changed control semantics or a changed business expectation: stop and request review. A candidate locator repair is an unapproved revision. Never silently execute a changed selector, click a fallback by position, alter an expected result to match the UI, or use self-healing to turn a failure into a pass. Report a locator-only repair separately from a product defect. Existing runner commands and approval digests remain authoritative.

Quarantine proposals must have original case ID, reason, impact, owner, review deadline, compensating coverage and restoration/retest criteria. Do not silently skip, delete or hide quarantined mandatory cases; a relevant unresolved critical obligation still blocks release. Use the existing human-reviewed retirement mechanism only after approval, keeping history and replacement links. Quarantine/tier records in this guide are planning metadata, not new executable case statuses.

## 5. Suite curation and coverage

Review the entire requirement-to-test map before pruning. Same lines or same screen does not establish redundant assertions. Compare business intent, role, state, data boundary, independent oracle, downstream effect and historical defect detection. Propose KEEP, REVISE, REVIEW, RETIRE-PROPOSED with rationale and successor. Retire only after human review and reversible retention. No automatic deletion.

Propose smoke (critical liveness and business paths), core (important rules and exceptions) and extended (broader combinations and specialty checks) using actual project priorities. Do not invent tags or CLI flags: keep case ID lists in the private plan and use existing selected-case execution. An unknown dependency requires broader regression. Retain full release-required coverage regardless of time budget.

Report collected vs selected vs actually executed instances (case × dataset × required profile). Count unique planned instances with outcomes; missing instances are NOT RUN, not excluded. Keep retries separate. Show rule coverage as approved mapped applicable rules / applicable approved rules; report unapproved rules, unknown applicability, uncovered cases, and manual obligations separately. Never equate coverage percentage with defect detection or release readiness.

## 6. Browser readiness

For an authorized static HTML prototype, inspect markup when available, then verify rendered DOM and behavior; do not assume server enforcement from localStorage. For dynamic apps, verify the target is running and the intended page/state is ready using a bounded application-owned readiness condition, such as a visible role-specific heading, completed initialization or expected route plus visible control. Persistent polling/WebSocket traffic can prevent network idle; use it only where appropriate, not as a universal gate. On timeout report readiness evidence; do not add arbitrary delays. Discover and verify locators from the rendered state, with screenshots only under the existing privacy policy. Reuse the installed local runner; inspect its help and contract before generating actions. Do not introduce a server manager, download browser dependencies automatically or run unapproved project commands. If an operator needs to start a local server, give the documented command and wait for actual readiness before claiming execution. Close browser contexts and restore fixtures in the existing cleanup path. 
