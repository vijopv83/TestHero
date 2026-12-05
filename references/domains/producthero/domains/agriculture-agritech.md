# Agriculture & AgriTech — DOM-13

**Purpose:** Industry discovery and prototype guidance. Not a complete application, pre-approved policy, or live integration.

## Discovery and roles
- Actors: Farmer/member, FPO staff, buyer, warehouse officer, field worker, accountant. Confirm goals, allowed actions, ownership and separation of duties.
- Clarify: Crop/season, member identity, aggregation point, grade, weight/unit, price, procurement, inventory, connectivity. Reuse known answers; ask only material gaps.

## Workflow and rule model
- Candidate workflow: Member onboarding → produce intake → grading/weighing → procurement → storage/sale → settlement; field tasks as needed. Include only approved steps; define triggers, guards, fields, state, side effects, audit history and recovery.
- Confirm: Confirm grading, tare/moisture adjustments, unit conversion, price effectivity, deductions, ownership, member entitlements and settlement rounding. Record exact source, version, effective date, applicability and approver. Mark unresolved critical rules blocked; never infer them from the UI.
- Exceptions: Rejected grade; weight discrepancy; duplicate intake; spoilage; partial settlement; offline resync. For each specify permitted actor, visible status, recovery, evidence and test assertion.

## Screen archetypes and reuse
- Suggested screens: Member register, intake/weight form, stock lots, procurement queue and member settlement.
- Default starting mode: Operate; design direction: Branch desk. Choose per actual task, preserve approved tokens and use three application themes with functional parity.
- Existing UI kit patterns: `PH-104`, `PH-105`, `PH-111`. Retrieve only needed markup; adapt scoped handlers, namespaced IDs and business logic. These are general/synthetic examples, not finished Agriculture & AgriTech components.

## Synthetic fixtures and acceptance
Synthetic lot with gross/tare/net values supplied by approved fixture; test duplicate intake and partial settlement. Use invented identifiers and values; trace REQ/BR/WF/UI/F/TC IDs. Verify main and alternate paths, invalid and unauthorized actions, duplicate/retry, state persistence/reset and relevant date/unit/rounding boundaries. Record actual expected/observed evidence; no claimed pass from a proposed scenario.

## Evidence and output
Research starting points (verify at use time): FPO bylaws, buyer contracts, approved grading/weighing policy, agriculture/food safety authorities. Confirm actual jurisdiction and policy; no claim of verified compliance or expert approval. Produce scoped glossary, rule/exception register, role/state map, screen map, fixture, acceptance tests and unresolved decisions. Return to the six development modules to build runnable static HTML; no new backend, real data, external skills or automatic publication.
