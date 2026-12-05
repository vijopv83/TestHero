# Environmental & ESG — DOM-25

**Purpose:** Industry discovery and prototype guidance. Not a complete application, pre-approved policy, or live integration. Use only for applicable scope.

## Discovery and roles
- Actors: Sustainability analyst, facility data owner, finance, verifier, compliance reviewer. Confirm goals, permitted actions, ownership and separation of duties.
- Clarify: Reporting boundary, organization/site, reporting period, metric definitions, source quality, units, approved methodology and disclosure audience. Reuse known decisions; ask only material gaps.

## Workflow and rule model
- Candidate workflow: Define inventory/metric → collect data → validate → calculate under approved methodology → reconcile → review → report/restatement. Select approved steps and define triggers, guards, fields, states, side effects, history and recovery.
- Confirm: Confirm organizational boundary, scopes/categories as applicable, factor source/version, unit conversion, estimation, attribution, materiality and assurance scope. No invented factors or verified environmental claims. Record source, version, effective date, applicability and approver. Block unresolved critical rules rather than inventing defaults.
- Exceptions: Missing factor, inconsistent unit, duplicate source, changed reporting boundary, unsupported estimate, restated disclosure. Specify owner, status, recovery, evidence and observable test for each applicable case.

## Screen archetypes and reuse
- Suggested screens: Metric dictionary, facility data intake, emissions/consumption breakdown, source evidence, review and reporting.
- Starting mode: Operate; design direction: Portfolio lens. Select per actual task, preserve approved identity and ensure Light, Black & White and Dark parity for application prototypes.
- Existing UI kit patterns: `PH-103`, `PH-104`, `PH-108`, `PH-111`. Reuse approved markup and scoped runtime helpers; adapt business logic. These are general examples, not completed Environmental & ESG components.
- Optional cross-domain modules: BIZ-07, BIZ-11, BIZ-09, BIZ-12. Load only those needed; maintain one canonical rule/state model. No duplicate workflows.

## Synthetic fixtures and acceptance
Synthetic activity data and owner-provided factor; verify unit conversion, missing factor blocked, source lineage and corrected report. Use synthetic data only; trace REQ/BR/WF/UI/F/TC identifiers, expected and actual results. Test allowed and denied paths, negative/duplicate/retry, persistence/reset and relevant date/unit/rounding boundaries. These scenarios are proposals, not executed results.

## Evidence and output
Research starting points (verify at use time): Approved reporting methodology, GHG Protocol or applicable disclosure frameworks as research starting points, actual factor source and responsible reviewer. Confirm actual jurisdiction and applicable obligations before implementing; no verified compliance or expert approval is implied. Produce scoped terminology, role/state map, rule/exception register, screen map, synthetic fixture, acceptance tests and unresolved decisions. Return to the six development modules for actual static HTML. No external skills, new backend, real data or automatic publication.
