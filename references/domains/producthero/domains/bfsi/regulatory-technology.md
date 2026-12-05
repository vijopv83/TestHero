# Regulatory technology — BFSI-09

**Purpose:** Specialist BFSI overlay; load with the parent BFSI pack. Not a complete application, pre-approved policy, or live integration.

## Discovery and roles
- Actors: Customer, KYC analyst, AML analyst, consent/privacy officer, compliance reviewer. Confirm goals, allowed actions, ownership and separation of duties.
- Clarify: Institution type, product, jurisdiction, effective policy, source system, approved scope for Regulatory technology. Reuse known answers; ask only material gaps.

## Workflow and rule model
- Candidate workflow: Identify → verify → risk/review → monitor/renew; consent grant/withdraw; report if approved. Include only approved steps; define triggers, guards, fields, state, side effects, audit history and recovery.
- Confirm: Applicable KYC/AML/consent obligations, screening rules, evidence, retention, reporting, purpose and access; no assumed statutory thresholds. Record exact source, version, effective date, applicability and approver. Mark unresolved critical rules blocked; never infer them from the UI.
- Exceptions: Exercise the specialist exceptions below and confirm their guard, owner, recovery and evidence. For each specify permitted actor, visible status, recovery, evidence and test assertion.

## Screen archetypes and reuse
- Suggested screens: KYC checklist, case queue, evidence, consent history, reporting review.
- Default starting mode: Operate; design direction: Controlled workflow. Choose per actual task, preserve approved tokens and use three application themes with functional parity.
- Existing UI kit patterns: `PH-104`, `PH-108`, `PH-109`. Retrieve only needed markup; adapt scoped handlers, namespaced IDs and business logic. These are general/synthetic examples, not finished Regulatory technology components.

## Synthetic fixtures and acceptance
Missing document, uncertain match, expired KYC, withdrawn consent, rejected review. Use invented identifiers and values; trace REQ/BR/WF/UI/F/TC IDs. Verify main and alternate paths, invalid and unauthorized actions, duplicate/retry, state persistence/reset and relevant date/unit/rounding boundaries. Record actual expected/observed evidence; no claimed pass from a proposed scenario.

## Evidence and output
Research starting points (verify at use time): Actual institution policy, applicable authoritative regulator/authority and source register. Confirm actual jurisdiction and policy; no claim of verified compliance or expert approval. Produce scoped glossary, rule/exception register, role/state map, screen map, fixture, acceptance tests and unresolved decisions. Return to the six development modules to build runnable static HTML; no new backend, real data, external skills or automatic publication.

Parent: [BFSI](../bfsi.md). Inherit common financial controls; this overlay specializes only the applicable requirements.
