# Core workflow

For initial and changed business scope, use the mandatory scenario-first lifecycle in [Business coverage](business-coverage.md): learn, map, design, review, measure, improve, approve, then execute if authorized. Existing approved regression and focused diagnostic work retain their bounded paths. Keep coverage review separate from case approval and run permission.

- Intake: product, goal, deployment stage (prototype/staging/production), scope, domain/jurisdiction, roles, tenant model, stack, integrations, test data, acceptance criteria, quality thresholds, authority and execution permissions.
- Inventory: actors, screens, APIs, states, events, calculations, rules, controls, data stores, dependencies, reports. Assign stable IDs. Build a map from requirements to risks, tests and evidence. Do not mark unspecified behavior defective unless a violated invariant is evidenced.
- Review: look for contradictions, missing transitions, unclear permissions, inconsistent terminology, rounding, dates, exception handling, accessibility, privacy and recovery. Prioritize business impact and ask for owner decisions.
- Risk: score impact and likelihood 1–5, product 1–25, label as proposed rubric; high impact security/financial/regulatory issues can override ranking. Record rationale and confidence. Distinguish severity (impact) from priority (urgency).
- Design: identify oracle, preconditions, test data, steps, expected outcome and side effects. Trace each test to a requirement/risk. Use minimum sufficient representative coverage; expand high-risk paths.
- Execute: preflight, isolated fixtures, reproducible commands, evidence, result classification. Explore beyond scripted cases without confusing exploration with full acceptance coverage.
- Report: show numerator and denominator for each metric. State unknowns and excluded areas. Preserve original results when rerunning; link retest and regression.
- Output modes: REVIEW findings; PLAN scope and strategy; DESIGN tests and traceability; EXPLORE charter and session notes; EXECUTE results/evidence; AUTOMATE code and run log; TRIAGE classifications; REGRESSION change-impact map; RELEASE gate assessment; DOMAIN-LEARN rules and open decisions.

For test-first implementation, test quality review, reproduction, flaky tests or suite curation, use the native testing-discipline.md guide. Define required acceptance evidence before execution and review it using evidence-review.md. Preserve canonical approvals and do not equate a report, a proposed test or reused evidence with a new verified run.

When authorized human demonstrations are available, optionally use [operator-led learning](observation-learning.md) to observe bounded synthetic sessions, compare comparable sessions and identify candidate gaps. Feed reviewed evidence into the existing business map and independent expected outcomes. Never start capture without operator confirmation or treat observed behavior as intended behavior.
