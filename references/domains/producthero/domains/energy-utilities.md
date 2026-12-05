# Energy & Utilities — DOM-19

**Purpose:** Industry discovery and prototype guidance. Not a complete application, pre-approved policy, or live integration. Use only for applicable scope.

## Discovery and roles
- Actors: Account holder, meter reader, field technician, billing officer, grid/service operator, reviewer. Confirm goals, permitted actions, ownership and separation of duties.
- Clarify: Commodity, premise/service point, meter identity, reading units and interval, tariff version, estimated reading policy, billing cycle and outage SLA. Reuse known decisions; ask only material gaps.

## Workflow and rule model
- Candidate workflow: Register service point → connect/meter → capture reading → validate → bill → collect/reconcile → service exception/disconnect under approved authority. Select approved steps and define triggers, guards, fields, states, side effects, history and recovery.
- Confirm: Confirm meter multiplier, unit conversion, rollover, estimation, tariff slabs/time bands, subsidy/tax and adjustment rules. No actual grid control or disconnect commands. Record source, version, effective date, applicability and approver. Block unresolved critical rules rather than inventing defaults.
- Exceptions: Missing reading, meter replacement, negative consumption, duplicate reading, tariff boundary, disputed bill and outage. Specify owner, status, recovery, evidence and observable test for each applicable case.

## Screen archetypes and reuse
- Suggested screens: Service point register, reading exception queue, consumption chart, bill breakdown and field service board.
- Starting mode: Operate; design direction: Signal room. Select per actual task, preserve approved identity and ensure Light, Black & White and Dark parity for application prototypes.
- Existing UI kit patterns: `PH-103`, `PH-104`, `PH-105`, `PH-111`. Reuse approved markup and scoped runtime helpers; adapt business logic. These are general examples, not completed Energy & Utilities components.
- Optional cross-domain modules: BIZ-03, BIZ-08, BIZ-12, BIZ-11. Load only those needed; maintain one canonical rule/state model. No duplicate workflows.

## Synthetic fixtures and acceptance
Synthetic meter readings across tariff change; verify approved units, corrected reading, bill reconciliation and blocked unauthorized disconnect. Use synthetic data only; trace REQ/BR/WF/UI/F/TC identifiers, expected and actual results. Test allowed and denied paths, negative/duplicate/retry, persistence/reset and relevant date/unit/rounding boundaries. These scenarios are proposals, not executed results.

## Evidence and output
Research starting points (verify at use time): Approved tariff orders, utility service agreements, metering specification, applicable energy/water regulator and billing owner. Confirm actual jurisdiction and applicable obligations before implementing; no verified compliance or expert approval is implied. Produce scoped terminology, role/state map, rule/exception register, screen map, synthetic fixture, acceptance tests and unresolved decisions. Return to the six development modules for actual static HTML. No external skills, new backend, real data or automatic publication.
