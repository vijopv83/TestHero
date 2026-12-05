# Test design toolbox
- Equivalence partition: valid, invalid and missing classes; boundary values immediately below, at and above each boundary, including precision and date/time cutoffs.
- Decision tables: enumerate conditions and outcomes, eliminate impossible combinations explicitly; test defaults and conflicting rules.
- State transition: valid and forbidden transitions, terminal states, repeated events, rollback, timeout, reopen and history.
- Scenario/use-case: happy path, alternate, exception, resume and end-to-end reconciliation across roles and integrations.
- Pairwise: optimize low-risk combinations; never use it to replace mandatory high-risk combinations. Record factors and constraints.
- Property/metamorphic: invariants, reversibility, conservation, monotonicity, independent arithmetic, permutations where order should not matter.
- White-box: statement/branch coverage when relevant; mutation testing to challenge assertion strength. Coverage is not a release guarantee.
- Exploratory: time-boxed charter, risks, data, notes, evidence, observations vs defects and follow-up charters. Tour roles, state, boundaries, failure and recovery.
- Data: null/empty, duplicate, encoding, precision, negative/zero, large value, invalid foreign key, malformed payload, stale/out-of-order, concurrency and time zone/DST. Use seeded deterministic synthetic data; mask confidential data.
- Oracle hierarchy: approved requirement/contract > applicable authority and owner interpretation > independently calculated model > explicit provisional assumption. When sources conflict raise an open decision. Validate side effects in DB/API/report/audit logs only when authorized and available.

Before writing tests, agree public test boundaries and what each assertion catches or misses. Use testing-discipline.md for independent oracle review, fail-first slices, test quality review and disposable seeded-fault experiments. Tests against existing applications do not authorize implementation changes.

For new or changed scope, start with the reviewed business scenario obligations in [business coverage](business-coverage.md). Inspect existing case assertions before designing missing tests. Review design adequacy separately from actual execution, and never count a title match or generic smoke assertion as full coverage.
