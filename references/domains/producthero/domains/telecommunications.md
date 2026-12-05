# Telecommunications — DOM-18

**Purpose:** Industry discovery and prototype guidance. Not a complete application, pre-approved policy, or live integration. Use only for applicable scope.

## Discovery and roles
- Actors: Subscriber, service agent, provisioning operator, network operations, billing reviewer. Confirm goals, permitted actions, ownership and separation of duties.
- Clarify: Service type, subscriber/account relationship, plan/version, tariff, usage units, provisioning source, billing period/timezone and outage ownership. Reuse known decisions; ask only material gaps.

## Workflow and rule model
- Candidate workflow: Subscriber onboarding → plan/order → provisioning request → activation status → usage/rating → bill/reconcile → support/suspend/terminate. Select approved steps and define triggers, guards, fields, states, side effects, history and recovery.
- Confirm: Confirm service eligibility, plan effectivity, proration, allowance/overage, tax, usage attribution, retries, payment and suspension authority. Simulate provisioning; do not claim live network integration. Record source, version, effective date, applicability and approver. Block unresolved critical rules rather than inventing defaults.
- Exceptions: Failed activation, duplicate usage event, delayed record, disputed charge, plan migration, partial payment, outage. Specify owner, status, recovery, evidence and observable test for each applicable case.

## Screen archetypes and reuse
- Suggested screens: Subscriber workspace, order/provisioning queue, plan comparison, usage breakdown, bill and network incident board.
- Starting mode: Operate; design direction: Signal room. Select per actual task, preserve approved identity and ensure Light, Black & White and Dark parity for application prototypes.
- Existing UI kit patterns: `PH-103`, `PH-104`, `PH-105`, `PH-111`. Reuse approved markup and scoped runtime helpers; adapt business logic. These are general examples, not completed Telecommunications components.
- Optional cross-domain modules: BIZ-01, BIZ-03, BIZ-08, BIZ-12. Load only those needed; maintain one canonical rule/state model. No duplicate workflows.

## Synthetic fixtures and acceptance
Synthetic two plans and metered usage; verify approved plan change date, deduplication, rounding and disputed bill recovery. Use synthetic data only; trace REQ/BR/WF/UI/F/TC identifiers, expected and actual results. Test allowed and denied paths, negative/duplicate/retry, persistence/reset and relevant date/unit/rounding boundaries. These scenarios are proposals, not executed results.

## Evidence and output
Research starting points (verify at use time): Operator tariff/contract, usage schema, billing and provisioning owners, applicable telecom and privacy authority. Confirm actual jurisdiction and applicable obligations before implementing; no verified compliance or expert approval is implied. Produce scoped terminology, role/state map, rule/exception register, screen map, synthetic fixture, acceptance tests and unresolved decisions. Return to the six development modules for actual static HTML. No external skills, new backend, real data or automatic publication.
