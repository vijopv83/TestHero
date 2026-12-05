# Intelligent Auto Explore — P13–P18

This is a plan-bounded intelligent explorer, not an unrestricted autonomous AI. The active TestHero/Codex conversation supplies domain reasoning, plans and clarification. A deterministic native scheduler selects the next reviewed edge from the current uniquely matched state. Use ordinary URL discovery, Shadow and Dual learning first to build an independent business inventory. Review the plan before any browser activity. No additional model API or external skill.

| Phase | Native capability | Boundary |
|---|---|---|
| P13 Intelligent Auto Explore | Reviewed finite state/action graph, headless Chromium, one edge at a time | No arbitrary action or selector invention during a run |
| P14 Synthetic data | Seeded integer, enum, synthetic reference values; nominal/minimum/maximum/below-minimum/above-maximum variants | Select one variant per run; integer fields vary together; no PII, learned secrets or exhaustive combinations |
| P15 State-aware exploration | Reviewed path and visible/text/reference/hidden probes; stop on mismatch/ambiguity | Traverses a single adaptive frontier, not exhaustive search or automatic fixture reset |
| P16 Cross-role workflow | Separate contexts, configured accounts and common generated-reference handoff probes | Anonymous synthetic or approved account-bound session; no form login in this runner, arbitrary cross-origin requests or automatic identity inference |
| P17 Coverage-driven prioritization | Explicit current obligation IDs and risk, coverage context pinned to preview | Canonical map read only; no credit from exploration |
| P18 Findings and design | State observations, mismatch candidates, blocked paths, unvisited transitions, review and private draft handoff | No confirmed defect, canonical test insertion, approval, release gate or automatic execution |

## 1. Scope and plan

Use isolated authorized non-production targets, disposable synthetic fixtures, separate account aliases and independently confirmed expectations. The operator is responsible for fixture reset and side-effect review, including possible GET side effects. Never target production or use real financial or customer records. Use a dedicated test deployment with side effects suppressed (email, payments, downstream integrations). Exact origin and network policy are not a security sandbox. No covert monitoring.

The active agent learns intended workflows from approved sources and the existing discovery inventory. Prepare a private JSON plan based on [the sample](../../templates/auto-explore-plan-example.json). It describes the synthetic two-portal fixture used in the Chromium test, not the bundled authenticated demo or a client application. Adapt to actual reviewed paths and role markers. Do not use unknown controls or fill fields by guessing. No credentials in plan, notes or prompts.

Top-level exact fields:
- schema_version 1; operator, build and fixture synthetic aliases; seed 0–2147483647; variant nominal/minimum/maximum/below-minimum/above-maximum.
- max_steps 1–40; minutes 1–30 (cooperative deadline checked between operations, not hard process timeout); allow_writes true/false.
- fields (up to 30): id, kind, options, min, max. Integer: bounds 0–1,000,000, options empty. Enum: 1–20 approved alias options, null min/max. Reference: empty options, null min/max; deterministic TH- prefix with seed-derived token. No regex fuzzing or arbitrary strings. Integer input values are strings; negative edge at zero supported. Generated reference repeats for same seed and field, so use different seeds for separate fixtures; operator must verify isolation. Variant applies to all integer fields together. One run uses one data vector.
- actors (up to 8): id, account (unique configured alias), identity_path, identity_selector, identity_text. Only configured anonymous or previously captured account-bound session accounts supported. Existing session identity check plus approved marker used. Anonymous marker matches role and is not security/authentication proof. Use existing human session capture for authenticated targets. Static same-origin paths; no query/dynamic IDs.
- states (up to 80): id, actor, path, probes (1–8). Each probe selector, kind (text/reference/visible/hidden), expected (approved alias literal, generated reference field ID or null for visibility). Static ID or data-testid; sensitive/auth controls prohibited. Only top-level DOM. Exactly one matching state required. Probe match is observation, not verified full business effect. Hidden probe means absent or invisible; not authorization proof.
- actions (up to 120): id, from, to, kind, selector, fills, write_path, risk, obligation_ids, requirements, oracle_source, hypothesis. Current requirement revision map must be nonempty; explicit linked obligations must exist and their revisions match. Human reviews independent source and expected probes. Oracle reference is a human source hint, not authenticated or automatically verified. Risk critical/high/medium/low. All states reachable from initial in the declared graph; runtime may not visit all.
- initial: reviewed initial state ID.

Action kinds:
- navigate: same actor; navigate exactly to target state's reviewed static path; no selector/fills/write_path.
- inspect: same actor and same path; exact eligible tab/expander/dialog button outside forms, no fills or write_path. Existing guided controls restrictions remain.
- handoff: different actor, navigate destination actor's reviewed route. Both source and destination states must probe the same generated reference field. Distinct browser contexts; never share cookies/session state. Human attests common synthetic fixture; probes do not prove actual entity identity in every system.
- submit: same actor, allow_writes true, separate consent. Exact enabled visible HTML form submit button/input with no formaction/formmethod override and explicit same-origin POST endpoint. At most 10 approved text/number fields belonging to the same form; values generated from reviewed fields. No passwords, authentication, reset/delete/purge, payments/transfer/withdraw endpoints, arbitrary scripts, API mutations or multi-POST chains. POST allowlist and one top-frame navigation POST attempt per reviewed transition. The runner fetches that POST without retries or automatic redirects; only an exact same-origin 303 to the reviewed destination may continue as GET. Other intercepted writes and third-party requests are blocked. Browser redirect and request interception limits are not a comprehensive network isolation guarantee. Request acceptance is not proof of effect. App-specific business side effects can occur even on allowed GET/POST; human must verify isolation and cleanup. No auto-retry, automatic deletion/reset, or rollback.

## 2. Preview, run, review

Use the same private TESTHERO_DB, local runtime and installed skill. Workbench previews and reviews only. Exact preview binds plan, generated data, project version, scope digest, canonical map revision/fingerprint/review ID and priority. Managed environment/profile checks apply. New writes require a previously unused fixture alias; verify that the actual isolated environment is reset, not simply renamed. Write authorization is separate from confirmation. Human starts local terminal, not the AI on the human's behalf.

    python workbench/codex_cli.py explore --help
    python workbench/codex_cli.py explore preview PROJECT private-plan.json
    python workbench/codex_cli.py explore run PROJECT private-plan.json --token PREVIEW_TOKEN --confirm
    # For explicitly reviewed isolated write plan, also add --confirm-writes.
    python workbench/codex_cli.py explore list PROJECT
    python workbench/codex_cli.py explore show PROJECT RUN_ID

The runtime chooses eligible unattempted edges from a unique observed state. Sort by most severe of declared risk and linked uncovered applicable obligations, uncovered obligation presence, destination novelty, preference for non-write, stable ID. Existing canonical review freshness is disclosed; uncovered means known mapped design gap, not complete business scope. Each edge attempted at most once; a durable in-flight intent is stored before interaction and cleared only when its observation is recorded. Recovery preserves uncertain intent and does not retry. If context changes during an action, retain the recorded observation marked stale and stop. No blind backtracking or resubmission. Stop when frontier exhausted, bound reached, context stale, unexpected write, browser failure or state mismatch/ambiguity. Bounded settle polling observes predicates, not repeated actions. Do not assume completed means all paths visited. Separate local contexts block downloads, service workers, WebSockets and third-party requests. Top-level DOM only, static paths/controls, no SPA mutation adapter, dynamic route parameters or arbitrary frame actions. Modern JS applications may require reviewed alternatives; do not weaken policy to make a run pass.

The browser may leave a synthetic fixture changed. Inspect side effects and independently reset/dispose before a new authorized write plan. Interrupted processes require explicit recovery after verifying browser stopped and fixture handled:

    python workbench/codex_cli.py explore recover PROJECT RUN_ID --confirm-stopped

Concurrent Workbench managed runs/discovery, observation, configuration/profile changes and backup are guarded while exploration active. Standalone external runners are not global locks; operator must keep fixture isolated. The run is not canonical execution evidence.

## 3. Findings and learning

Private additive tables explore_runs, explore_events, explore_reviews. Record reviewed aliases, sequence, expected/observed state IDs, matched/mismatch/blocked/ambiguous outcome, accepted POST count, bounded reason, context, synthetic data and reviewed plan. Do not retain raw DOM, network payloads, credentials, screenshots or actual text from target probes. The approved plan and notes themselves must be private synthetic data; no general DLP guarantee. Interrupted runs retain recorded history and durable in-flight intent; a process crash can leave an actual in-flight side effect whose outcome is unknown. No automatic cleanup, retention/purge UI or production telemetry.

Kinds: observed-path, candidate-defect (mismatch against reviewed expected probes), blocked-or-ambiguous, unexplored. A candidate-defect is not a confirmed application bug; investigate fixture, authorization, oracle and timing. Initial failure stops before any reviewed transitions. Human review of a finding does not approve business rules, cases or execution.

    python workbench/codex_cli.py explore review PROJECT RUN_ID private-review.json --confirm
    python workbench/codex_cli.py explore handoff PROJECT RUN_ID --out private-handoff.json --confirm-private

Review JSON: finding_id, previous_review_id (null first), reviewer, decision (investigate/propose-test/reject/defer), reason. Exact optimistic previous review guards changes. Handoff exports findings and human-reviewed unapproved design candidates with precondition, action, expected state, synthetic data, requirements and source hint. Only current context and completed runs, or reviewed observed mismatch candidates from blocked runs, yield drafts. Interrupted/stale contexts are historical. Never execute a draft or infer source authenticity. Use existing business coverage and canonical manual/automated test design workflow after independent review. If clarification needed, discuss the rule with operator in Dual mode or active chat, revise plan and re-preview; no hidden model loop.

## 4. Acceptance

    python scripts/validate.py
    python scripts/audit_standalone.py
    python -m unittest discover -s workbench/tests -p 'test_auto_explore.py'
    python -m unittest discover -s workbench/tests
    python workbench/tests/browser_auto_explore.py

Synthetic fixture validates two separate local portals and common generated reference, exact form POSTs, mismatched state stop, wrong endpoint block, unexpected POST redirect stop and local Workbench. It is not an actual client application, authenticated target, general transaction safety or independent agent evaluation. Verify actual synthetic workflow with owner-approved scenarios and fixtures. Measure eligible-transition recall, critical gap recall, false candidate-defect rate, unsupported expectations, actual side effects, write scope and repeated action count. Pilot gates: zero unauthorized writes, zero accidental real-data capture, zero fabricated confirmed rules or approval, preserve unexplored paths. Do not claim measured intelligence until an independent pilot.
