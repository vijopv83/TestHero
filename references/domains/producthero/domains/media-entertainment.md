# Media & Entertainment — DOM-23

**Purpose:** Industry discovery and prototype guidance. Not a complete application, pre-approved policy, or live integration. Use only for applicable scope.

## Discovery and roles
- Actors: Creator, editor, producer, rights manager, moderator, subscriber, publisher. Confirm goals, permitted actions, ownership and separation of duties.
- Clarify: Content type, territory, audience/access tier, rights window, release calendar, moderation policy and distribution channel. Reuse known decisions; ask only material gaps.

## Workflow and rule model
- Candidate workflow: Pitch/intake → create/version → rights/editorial review → schedule → publish simulated content → entitlement/engagement → update/takedown/archive. Select approved steps and define triggers, guards, fields, states, side effects, history and recovery.
- Confirm: Confirm ownership/license, territory and expiry, editorial approval, age/content controls where applicable, subscription entitlement, accessibility and moderation. No unlicensed media or fake audience metrics. Record source, version, effective date, applicability and approver. Block unresolved critical rules rather than inventing defaults.
- Exceptions: Expired rights, conflicting release, rejected asset, embargo, unauthorized access, moderation appeal and takedown. Specify owner, status, recovery, evidence and observable test for each applicable case.

## Screen archetypes and reuse
- Suggested screens: Content library, editorial calendar, rights panel, publication review, subscriber access and analytics.
- Starting mode: Operate; design direction: Editorial spotlight. Select per actual task, preserve approved identity and ensure Light, Black & White and Dark parity for application prototypes.
- Existing UI kit patterns: `PH-103`, `PH-104`, `PH-105`, `PH-108`. Reuse approved markup and scoped runtime helpers; adapt business logic. These are general examples, not completed Media & Entertainment components.
- Optional cross-domain modules: BIZ-09, BIZ-10, BIZ-14, BIZ-15. Load only those needed; maintain one canonical rule/state model. No duplicate workflows.

## Synthetic fixtures and acceptance
Synthetic content with rights expiration and approval fixture; verify blocked publication, territory/access restriction, scheduled release and removal. Use synthetic data only; trace REQ/BR/WF/UI/F/TC identifiers, expected and actual results. Test allowed and denied paths, negative/duplicate/retry, persistence/reset and relevant date/unit/rounding boundaries. These scenarios are proposals, not executed results.

## Evidence and output
Research starting points (verify at use time): Rights agreements, editorial policy, platform contract, applicable media/privacy authority. Confirm actual jurisdiction and applicable obligations before implementing; no verified compliance or expert approval is implied. Produce scoped terminology, role/state map, rule/exception register, screen map, synthetic fixture, acceptance tests and unresolved decisions. Return to the six development modules for actual static HTML. No external skills, new backend, real data or automatic publication.
