# Food & Beverage — DOM-28

**Purpose:** Industry discovery and prototype guidance. Not a complete application, pre-approved policy, or live integration. Use only for applicable scope.

## Discovery and roles
- Actors: Guest, order taker, kitchen operator, storekeeper, food safety lead, cashier, manager. Confirm goals, permitted actions, ownership and separation of duties.
- Clarify: Outlet/channel, menu/recipe version, allergen source, inventory lot/unit, preparation status, food safety SOP, pricing and shift controls. Reuse known decisions; ask only material gaps.

## Workflow and rule model
- Candidate workflow: Menu/order → accept → kitchen preparation status → serve/dispatch → settle → reconcile; receive/track ingredients and quality exception. Select approved steps and define triggers, guards, fields, states, side effects, history and recovery.
- Confirm: Confirm availability, menu version, modifier price, allergen information from approved sources, batch/expiry traceability, temperature/hold rules from food safety owner, cancellation/refund and shift reconciliation. No invented safe food limits. Record source, version, effective date, applicability and approver. Block unresolved critical rules rather than inventing defaults.
- Exceptions: Unavailable item, allergen query with unknown answer, expired lot, duplicate order, cancelled item after preparation, refund and quality hold. Specify owner, status, recovery, evidence and observable test for each applicable case.

## Screen archetypes and reuse
- Suggested screens: Menu/POS, kitchen order board, ingredient lot register, wastage/hold review, shift close.
- Starting mode: Operate; design direction: Local commerce. Select per actual task, preserve approved identity and ensure Light, Black & White and Dark parity for application prototypes.
- Existing UI kit patterns: `PH-104`, `PH-105`, `PH-108`, `PH-111`. Reuse approved markup and scoped runtime helpers; adapt business logic. These are general examples, not completed Food & Beverage components.
- Optional cross-domain modules: BIZ-05, BIZ-04, BIZ-03, BIZ-15. Load only those needed; maintain one canonical rule/state model. No duplicate workflows.

## Synthetic fixtures and acceptance
Synthetic order with modifier and lot hold; verify price fixture, unknown allergen flagged to owner, blocked held lot and cancellation reconciliation. Use synthetic data only; trace REQ/BR/WF/UI/F/TC identifiers, expected and actual results. Test allowed and denied paths, negative/duplicate/retry, persistence/reset and relevant date/unit/rounding boundaries. These scenarios are proposals, not executed results.

## Evidence and output
Research starting points (verify at use time): Approved recipe/allergen register, food safety SOP and responsible owner, applicable food safety authority and merchant policy. Confirm actual jurisdiction and applicable obligations before implementing; no verified compliance or expert approval is implied. Produce scoped terminology, role/state map, rule/exception register, screen map, synthetic fixture, acceptance tests and unresolved decisions. Return to the six development modules for actual static HTML. No external skills, new backend, real data or automatic publication.
