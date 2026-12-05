# Automotive — DOM-22

**Purpose:** Industry discovery and prototype guidance. Not a complete application, pre-approved policy, or live integration. Use only for applicable scope.

## Discovery and roles
- Actors: Customer, sales adviser, service adviser, technician, parts/store officer, warranty reviewer. Confirm goals, permitted actions, ownership and separation of duties.
- Clarify: Vehicle identity, make/model, dealer/service location, warranty policy, work order, parts availability, labour rate and owner authorization. Reuse known decisions; ask only material gaps.

## Workflow and rule model
- Candidate workflow: Vehicle/customer intake → appointment → inspection/estimate → authorization → service/parts issue → quality check → invoice/handover → follow-up. Select approved steps and define triggers, guards, fields, states, side effects, history and recovery.
- Confirm: Confirm VIN uniqueness, mileage/date, estimate revisions, customer consent, parts/labour pricing, warranty eligibility, recall referral and approval. No real vehicle actuation or safety certification. Record source, version, effective date, applicability and approver. Block unresolved critical rules rather than inventing defaults.
- Exceptions: Duplicate vehicle, unavailable part, additional repair without approval, failed quality check, disputed warranty, overdue service. Specify owner, status, recovery, evidence and observable test for each applicable case.

## Screen archetypes and reuse
- Suggested screens: Vehicle register, service booking, job card, estimate review, parts status and handover.
- Starting mode: Operate; design direction: Branch desk. Select per actual task, preserve approved identity and ensure Light, Black & White and Dark parity for application prototypes.
- Existing UI kit patterns: `PH-104`, `PH-105`, `PH-108`, `PH-111`. Reuse approved markup and scoped runtime helpers; adapt business logic. These are general examples, not completed Automotive components.
- Optional cross-domain modules: BIZ-01, BIZ-05, BIZ-12, BIZ-15. Load only those needed; maintain one canonical rule/state model. No duplicate workflows.

## Synthetic fixtures and acceptance
Synthetic vehicle and work order; verify revised estimate requires approval, part reservation and warranty exception without inventing coverage. Use synthetic data only; trace REQ/BR/WF/UI/F/TC identifiers, expected and actual results. Test allowed and denied paths, negative/duplicate/retry, persistence/reset and relevant date/unit/rounding boundaries. These scenarios are proposals, not executed results.

## Evidence and output
Research starting points (verify at use time): Manufacturer service/warranty policy, approved repair SOP, dealer pricing and service owner, applicable transport/consumer authority. Confirm actual jurisdiction and applicable obligations before implementing; no verified compliance or expert approval is implied. Produce scoped terminology, role/state map, rule/exception register, screen map, synthetic fixture, acceptance tests and unresolved decisions. Return to the six development modules for actual static HTML. No external skills, new backend, real data or automatic publication.
