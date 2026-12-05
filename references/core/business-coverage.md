# Business coverage — mandatory skill contract

## Intent and entry points

Use automatically for initial project understanding, new/changed scope, test design and existing-suite review. No extra user prompt or invented command is required. Learn and map even if a PRD is unavailable; mark observations and hypotheses distinctly. Do not navigate without existing authorization, expose secrets, access production, modify target code, or execute tests for a coverage-only request. For a focused task use the relevant slice. Unchanged approved regression keeps its existing deterministic path, with known gaps disclosed.

## Stages and deliverables

| Stage | Required output | Review |
|---|---|---|
| Learn | Scoped source inventory, glossary, actors, entities, permissions, rules, states, data, integrations and unknowns | SME confirms intended behavior; observations are not rules |
| Map | Modules, processes, use cases, scenarios and independently stated atomic obligations | Owner reviews scope, applicability, critical risks and omissions |
| Design | Existing-case mappings with assertion pointers; proposed missing tests if requested | Check setups, datasets, side effects and independent oracles |
| Review | Distinct challenge pass; weak, duplicate, orphan, conflicting, stale, partial and missing findings | Human confirmation; AI self-review is not independence |
| Coverage | Counts and ratios by obligation, scenario, use case, risk and other applicable dimensions | Reviewed scope and denominator; separate design from execution |
| Improve | Risk-ranked gap backlog with owner and required evidence | Re-review affected mappings; no automatic case approval |
| Approve/execute | Human-reviewed scope/gap dispositions, existing exact snapshot and profile approvals, separate run authorization | Keep existing safeguards and evidence rules |

## Model and mapping rules

Assign immutable project-local IDs; retain upstream IDs and revisions. A module contains processes; a process contains use cases; a use case contains scenarios. Cross-process journeys may link multiple use cases. A scenario contains one or more independently testable obligations (expected outcome, rule, permission, state transition, reconciliation or control). Link rule and requirement revisions to obligations, and exact case revision plus assertion/step references to obligations many-to-many. A case can cover multiple obligations; an obligation can need multiple distinct assertion components. No title-only or keyword matching credit. Record the required components and which assertions satisfy each, dataset applicability and oracle provenance. A link can be candidate, adequate, partial, weak, rejected or stale. Adequacy requires a human-reviewed current link, confirmed expected behavior, independent oracle and all required assertion components accounted for. Manual tests use the same mapping standard; evidence requirements are separate. Preserve rejected and superseded links.

Derive the candidate inventory from approved requirements, permitted source inspection, contracts, domain references, observed flows, historical defects, role matrices and configuration. Separate intended behavior from actual observed behavior. For every use case assess happy path, alternate, negative, boundaries, permissions/tenant isolation, state transitions, configuration, data, time, integrations, concurrency, exception, recovery, reversal, audit and end-to-end reconciliation where applicable. Use decision tables, equivalence partitions and state models; avoid indiscriminate cross-products. Record reviewed N/A with reason, not merely lack of observation. Independently challenge omissions using roles, states, critical rules and failure modes. Inaccessible or unknown scope remains a discovery gap; no assertion of exhaustive business coverage.

## Metrics and gates

Freeze the reviewed scope/revision before comparison. For each dimension retain numerator, denominator, exclusions, unresolved and stale counts. Count unique applicable obligations, scenarios and use cases, never raw links or tests. An applicable obligation is design-covered only when all its required components have adequate current mappings. A scenario is complete only when every applicable obligation is design-covered; a use case only when every applicable scenario is complete. A scenario/use case with no applicable reviewed children is unresolved unless explicitly reviewed N/A. Partial means some but not all required coverage; missing means no adequate coverage; unresolved means unconfirmed rule, applicability or mapping; stale means invalidated by changes. Show partial/weak links and status reasons even if some coverage exists. Keep unresolved items visible and out of the covered numerator. Report reviewed applicable scope separately from candidate/unknown scope; no zero-denominator percentage.

- Design coverage: unique adequately mapped obligations / reviewed applicable obligations; include unresolved known-applicable obligations in denominator.
- Automation coverage: unique obligations with adequate current executable coverage for all required components / same reviewed applicable obligations.
- Execution coverage: unique obligations for which every required assertion component was actually exercised with compatible case revision, dataset, profile, build and scope / same denominator.
- Verified coverage: unique obligations whose required compatible current evidence meets every expected outcome / same denominator. Blocked, failed, missing, interrupted and stale evidence are not verified.
- Scenario/use-case rollups follow the all-required-children rule independently for each metric. Show risk/role/rule/configuration/state/integration slices with explicit applicability. No blended quality score.

Propose 100% design coverage of critical and high-risk applicable obligations and no unresolved critical rules; actual thresholds and exclusions are human-owned. Present missing/weak/stale critical obligations and unresolved scope before first full-suite or changed-scope execution. Coverage acceptance is not release approval; partial scoped diagnostic runs may occur with explicit authorization and visible gaps. Existing canonical execution gates remain mandatory. Unchanged approved regression does not require an AI remapping pass.

## Native coverage service and private artifact contract

If the user authorizes project artifact writes, retain the map under a Git-excluded private project directory such as .testhero/coverage/, outside the installed skill; never publish customer information. Reuse existing project IDs and private DB path. Use the native coverage CLI described in [coverage CLI](business-coverage-cli.md) and the current example JSON templates. It appends map revisions, reviews, gap dispositions and snapshots in the existing private SQLite database using additive tables on first coverage access. Case and project records remain canonical. Retain private JSON proposals and review inputs when needed; never overwrite earlier exports. Human approval is explicit, not inferred from model output or written on the user's behalf. Back up the existing database before first use; no historical case or project migration is needed. Native coverage changes have no automatic effect on executable approval or release gates.

The native CLI optionally reads compatible stored run evidence for a selected build and current environment/profile. Multiple adequate links are cumulative required assertions, not cherry-picked alternatives; each listed dataset must meet its obligation. Unselected build means execution/verified coverage not assessed. Evidence is not independent deployment attestation. UI and hard execution/release integration remain planned, and native runtime/agent acceptance is not established. See [architecture](business-coverage-architecture.md).
