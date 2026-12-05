# Nonprofit & NGO — DOM-26

**Purpose:** Industry discovery and prototype guidance. Not a complete application, pre-approved policy, or live integration. Use only for applicable scope.

## Discovery and roles
- Actors: Donor, programme manager, beneficiary liaison, grants officer, finance reviewer, safeguarding lead. Confirm goals, permitted actions, ownership and separation of duties.
- Clarify: Entity/mission, fund restrictions, grant terms, beneficiary eligibility, consent/privacy, programme budget and reporting outcomes. Reuse known decisions; ask only material gaps.

## Workflow and rule model
- Candidate workflow: Donor/grant intake → eligibility/restriction review → programme budget → approve expenditure/activity → deliver/record outcome → reconcile/report → close. Select approved steps and define triggers, guards, fields, states, side effects, history and recovery.
- Confirm: Confirm restricted/unrestricted allocation, grant period, disbursement authority, beneficiary criteria, safeguarding, outcome definitions and confidentiality. Avoid invented impact metrics or real beneficiary data. Record source, version, effective date, applicability and approver. Block unresolved critical rules rather than inventing defaults.
- Exceptions: Restricted-fund misuse, duplicate donation, expired grant, missing receipt, ineligible expenditure, beneficiary privacy request. Specify owner, status, recovery, evidence and observable test for each applicable case.

## Screen archetypes and reuse
- Suggested screens: Donor/grant register, programme dashboard, budget/expense review, beneficiary case and impact report.
- Starting mode: Operate; design direction: Controlled workflow. Select per actual task, preserve approved identity and ensure Light, Black & White and Dark parity for application prototypes.
- Existing UI kit patterns: `PH-103`, `PH-104`, `PH-105`, `PH-111`. Reuse approved markup and scoped runtime helpers; adapt business logic. These are general examples, not completed Nonprofit & NGO components.
- Optional cross-domain modules: BIZ-01, BIZ-03, BIZ-07, BIZ-06. Load only those needed; maintain one canonical rule/state model. No duplicate workflows.

## Synthetic fixtures and acceptance
Synthetic restricted grant and expenditure; verify approved restriction, date eligibility, masked beneficiary and reconciliation. Use synthetic data only; trace REQ/BR/WF/UI/F/TC identifiers, expected and actual results. Test allowed and denied paths, negative/duplicate/retry, persistence/reset and relevant date/unit/rounding boundaries. These scenarios are proposals, not executed results.

## Evidence and output
Research starting points (verify at use time): Grant agreement, donor terms, governing documents, safeguarding/finance policy and applicable nonprofit authority. Confirm actual jurisdiction and applicable obligations before implementing; no verified compliance or expert approval is implied. Produce scoped terminology, role/state map, rule/exception register, screen map, synthetic fixture, acceptance tests and unresolved decisions. Return to the six development modules for actual static HTML. No external skills, new backend, real data or automatic publication.
