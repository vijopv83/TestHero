# LegalTech — DOM-20

**Purpose:** Industry discovery and prototype guidance. Not a complete application, pre-approved policy, or live integration. Use only for applicable scope.

## Discovery and roles
- Actors: Client, legal assistant, authorized lawyer, contract owner, reviewer, records administrator. Confirm goals, permitted actions, ownership and separation of duties.
- Clarify: Jurisdiction, matter/contract type, parties, conflicts checks, confidentiality, privilege, deadlines and responsible qualified reviewer. Reuse known decisions; ask only material gaps.

## Workflow and rule model
- Candidate workflow: Matter intake → conflict review → engagement → document/draft → review → approved filing or execution handoff → obligations/deadlines → close/archive. Select approved steps and define triggers, guards, fields, states, side effects, history and recovery.
- Confirm: Confirm conflict policy, authority, document versions, deadline calculation and calendaring, access boundaries, retention and legal hold. No generated legal conclusion or live filing. Record source, version, effective date, applicability and approver. Block unresolved critical rules rather than inventing defaults.
- Exceptions: Conflict discovered, expired deadline, stale draft approval, unauthorized matter access, amendment, legal hold and reopened matter. Specify owner, status, recovery, evidence and observable test for each applicable case.

## Screen archetypes and reuse
- Suggested screens: Matter register, contract lifecycle, document review, obligations calendar and restricted evidence detail.
- Starting mode: Operate; design direction: Evidence notebook. Select per actual task, preserve approved identity and ensure Light, Black & White and Dark parity for application prototypes.
- Existing UI kit patterns: `PH-104`, `PH-105`, `PH-108`, `PH-109`. Reuse approved markup and scoped runtime helpers; adapt business logic. These are general examples, not completed LegalTech components.
- Optional cross-domain modules: BIZ-09, BIZ-10, BIZ-06, BIZ-16. Load only those needed; maintain one canonical rule/state model. No duplicate workflows.

## Synthetic fixtures and acceptance
Synthetic two confidential matters; verify role isolation, version-specific approval, date boundary and blocked disposal under approved hold. Use synthetic data only; trace REQ/BR/WF/UI/F/TC identifiers, expected and actual results. Test allowed and denied paths, negative/duplicate/retry, persistence/reset and relevant date/unit/rounding boundaries. These scenarios are proposals, not executed results.

## Evidence and output
Research starting points (verify at use time): Client engagement terms, applicable procedural rules, authorized legal counsel, records and confidentiality policy. Confirm actual jurisdiction and applicable obligations before implementing; no verified compliance or expert approval is implied. Produce scoped terminology, role/state map, rule/exception register, screen map, synthetic fixture, acceptance tests and unresolved decisions. Return to the six development modules for actual static HTML. No external skills, new backend, real data or automatic publication.
