# Insurance — DOM-06

**Purpose:** Industry discovery and prototype guidance. Not a complete application, pre-approved policy, or live integration.

## Discovery and roles
- Actors: Policyholder, agent, underwriter, claims assessor, reviewer, finance. Confirm goals, allowed actions, ownership and separation of duties.
- Clarify: Insurer, product/coverage, jurisdiction, policy wording, premium schedule, distribution, claims evidence and delegated authority. Reuse known answers; ask only material gaps.

## Workflow and rule model
- Candidate workflow: Quote → application → underwriting → issue → endorsement/renewal; claim intake → assessment → decision → settlement/reopen. Include only approved steps; define triggers, guards, fields, state, side effects, audit history and recovery.
- Confirm: Confirm coverage, exclusions, waiting periods, deductibles, limits, premium/tax rounding, effective dates, authority and cancellation/refund from approved policy. Record exact source, version, effective date, applicability and approver. Mark unresolved critical rules blocked; never infer them from the UI.
- Exceptions: Duplicate claim; missing evidence; lapsed or disputed cover; partial settlement; declined claim; failed payment. For each specify permitted actor, visible status, recovery, evidence and test assertion.

## Screen archetypes and reuse
- Suggested screens: Policy register, quote wizard, underwriting queue, claim detail/evidence and settlement reconciliation.
- Default starting mode: Operate; design direction: Controlled workflow. Choose per actual task, preserve approved tokens and use three application themes with functional parity.
- Existing UI kit patterns: `PH-104`, `PH-105`, `PH-108`. Retrieve only needed markup; adapt scoped handlers, namespaced IDs and business logic. These are general/synthetic examples, not finished Insurance components.

## Synthetic fixtures and acceptance
Synthetic policy P-001 and claim C-001 with coverage decision supplied by SME; test permitted transition, denied action, reason and duplicate handling. Use invented identifiers and values; trace REQ/BR/WF/UI/F/TC IDs. Verify main and alternate paths, invalid and unauthorized actions, duplicate/retry, state persistence/reset and relevant date/unit/rounding boundaries. Record actual expected/observed evidence; no claimed pass from a proposed scenario.

## Evidence and output
Research starting points (verify at use time): Policy wording, insurer product/claims owner, applicable regulator and accounting policy. Confirm actual jurisdiction and policy; no claim of verified compliance or expert approval. Produce scoped glossary, rule/exception register, role/state map, screen map, fixture, acceptance tests and unresolved decisions. Return to the six development modules to build runnable static HTML; no new backend, real data, external skills or automatic publication.
