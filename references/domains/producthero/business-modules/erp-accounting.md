# ERP & Accounting — BIZ-03

**Purpose:** Reusable cross-domain business capability; combine with a relevant industry pack. Not a complete application, pre-approved policy, or live integration.

## Discovery and roles
- Actors: Accountant, controller, finance reviewer, operator. Confirm goals, allowed actions, ownership and separation of duties.
- Clarify: Entity/tenant, system of record, scope, approval owners and relevant policy for ERP & Accounting. Reuse known answers; ask only material gaps.

## Workflow and rule model
- Candidate workflow: Source transaction → validate → post → reconcile → close/reverse. Include only approved steps; define triggers, guards, fields, state, side effects, audit history and recovery.
- Confirm: Chart of accounts, entity/currency, period, balanced entries, rounding, reversal and period lock. Record exact source, version, effective date, applicability and approver. Mark unresolved critical rules blocked; never infer them from the UI.
- Exceptions: Exercise exceptions in the acceptance fixture; define denied, invalid, duplicate and recovery paths for the actual workflow. For each specify permitted actor, visible status, recovery, evidence and test assertion.

## Screen archetypes and reuse
- Suggested screens: Journal register, balance/reconciliation, exception queue, period close.
- Default starting mode: Operate; design direction: Controlled workflow. Choose per actual task, preserve approved tokens and use three application themes with functional parity.
- Existing UI kit patterns: `PH-111`, `PH-108`. Retrieve only needed markup; adapt scoped handlers, namespaced IDs and business logic. These are general/synthetic examples, not finished ERP & Accounting components.

## Synthetic fixtures and acceptance
Unbalanced entry, duplicate posting and locked period; reject according to approved ledger rules. Use invented identifiers and values; trace REQ/BR/WF/UI/F/TC IDs. Verify main and alternate paths, invalid and unauthorized actions, duplicate/retry, state persistence/reset and relevant date/unit/rounding boundaries. Record actual expected/observed evidence; no claimed pass from a proposed scenario.

## Evidence and output
Research starting points (verify at use time): Accounting policy, ledger owner, source contracts and reporting standards. Confirm actual jurisdiction and policy; no claim of verified compliance or expert approval. Produce scoped glossary, rule/exception register, role/state map, screen map, fixture, acceptance tests and unresolved decisions. Return to the six development modules to build runnable static HTML; no new backend, real data, external skills or automatic publication.
