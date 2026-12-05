# P5–P8 — Operator-led workflow learning

Implementation source committed; Python/Chromium/real operator acceptance pending. This is a local, single-operator, authorized synthetic QA tool. It is not employee monitoring, production analytics, a general browser recorder, a network security boundary or an AI agent that continuously operates unattended.

## Architecture and phases

| Phase | Native implementation | Boundary |
|---|---|---|
| P5 Shadow | Operator-only fresh headed Chromium, exact app origin and reviewed static alias vocabulary, bounded event ledger | No existing browser attachment, production, login recording, raw text/value capture, frame/closed shadow root coverage, screenshot/trace/HAR or replay |
| P6 Dual | Same recorder plus immediate deterministic semantic prompts in terminal, candidate review and private handoff | Not continuous live AI; suggestions are local rules, model reasoning only in explicit user-led checkpoints |
| P7 Continuous learning | Selected completed session aggregation, stable scoped candidate IDs, evidence deduplication, comparison and review history | No background capture, automatic retraining, scheduling, automatic map/case edits or deletion |
| P8 Cross-role | Ordered completed sessions from distinct configured roles, same project/profile/build/configuration, explicit synthetic handoff attestations and candidate checks | Not automatic entity correlation, state verification or cross-system E2E execution |

All four phases use the same private TESTHERO_DB. Four additive tables store obs_sessions, obs_events, obs_reviews and obs_journeys. Session metadata includes build/account/role/app, configuration/vocabulary digest, limits, plan, identity evidence, status and diagnostic counts. Events store only sequence, bounded tab number, approved aliases and event/bucket type. Reviews and journeys are append-only. No existing case approval or coverage snapshot is changed by observing.

## Operator setup

Use an isolated non-production synthetic target and a human who has agreed to the recording. Do not use real customer data, production, unrelated websites, third-party user sessions or covert capture. Back up the private DB before first use. Keep DB, plan, session file, review notes and exports Git-excluded. Set TESTHERO_DB to the existing project database. Configure explicit app/account aliases and approve/synchronize managed profile as required. The human retains authority for actions, fixtures, cleanup and stop. Never enter credentials into chat, plan JSON, review notes or logs.

Create a private plan using templates/observation-plan-example.json; the sample references the bundled synthetic maker role. Replace with actual approved synthetic route/control vocabulary.

- schema_version: 1; account, build, operator: synthetic semantic aliases, not identity data. ID pattern starts with a letter and contains only letters/digits/underscore/hyphen, maximum 64 characters.
- mode: shadow or dual; minutes: 1–60 of armed capture; max_events: 1–5000; at most four tracked tabs. Sign-in preparation precedes the armed timer.
- routes: [{id,path}]. Exact explicitly approved static paths only; no absolute URL, numeric/dynamic ID segments, query or fragment. Root is supported; alphabetic/underscore/hyphen segments are supported. Unknown route is counted without recording its path. Scope is the exact configured application origin.
- controls: [{id,route,selector,semantic,event}]. Only static reviewed ID or data-testid selectors, no sensitive/auth selector patterns. event is click/change/submit. semantic is one of view/create/edit/submit/approve/reject/cancel/delete/search/export/calculate/integrate/schedule/reopen.
- endpoints: optional list of {id,path,method}; exact same-origin reviewed static path and method. Records only endpoint alias and HTTP status class. No URL query, request/response bodies, header or token. No authentication endpoints.
- No implicit discovery of unknown DOM or controls. Review aliases/selectors/routes to ensure they do not contain customer identifiers or sensitive names. Free-text operator rationale must also be synthetic and data-minimized. This is structural minimization, not a general-purpose DLP or anonymization guarantee.

## P5/P6 — Preview, record, arm

    python workbench/codex_cli.py observe --help
    python workbench/codex_cli.py observe preview PROJECT private-plan.json
    python workbench/codex_cli.py observe record PROJECT private-plan.json --token PREVIEW_TOKEN --confirm

Preview does not navigate or write a session. Token binds project version, exact plan, account/app configuration and scope. Record requires an actual human TTY, explicit consent and current token. The human signs in in the fresh headed browser while observation is OFF; existing approved session authentication may be reused through its account-specific check (no storage export), form sign-in is operator-attested rather than machine-verified. If SSO requires external origins, use the existing approved account-bound session path; this recorder blocks all cross-origin requests and all WebSockets, so some apps will not work. Do not weaken that restriction automatically.

Human types ARM after confirming correct synthetic role/scope, then manually operates the app. No automated click/form submit, additional transaction or replay. Chromium context blocks downloads, service workers, cross-origin requests and WebSockets; this is a bounded observation context, not a comprehensive network sandbox. Only top-frame approved control aliases and responses are supported; same-origin unlisted routes are unrecorded, not an operator navigation authorization. On page movement the recorder samples route aliases; fast or hidden transitions may be missed. Binding input is untrusted; aliases are validated but malicious target code may fabricate observations. Never infer action success or intended behaviour. The observer installs trusted-event handlers only after arm, ignores password/OTP/username/hidden/contenteditable targets, never reads or persists DOM text, typed values, arbitrary labels, keystrokes, screenshots, HTML, headers, payloads, cookies or raw URLs. Response status classes alone do not establish success.

Shadow prints only lifecycle messages. Dual prints deterministic candidate questions for semantic control actions (e.g. approve → self-approval, unauthorized role, duplicate and transition checks). It never directs a transaction, runs tests or calls an AI endpoint. Use the [conversational Dual copilot](dual-copilot.md) in the active TestHero/Codex chat at explicit live or completed session checkpoints for deeper reasoning. The Workbench stores the conversation and supports an explicit reply bridge; it does not run a model itself. Close browser or Ctrl+C to stop, or use the automatic armed time/event limit. Batches persist to SQLite while recording; interrupted sessions stay excluded from learning. A completed session means capture stopped normally, not that all workflows were observed. Unknown route/control counts, blocked origins and dropped events indicate limits. No concurrent managed local discovery/run or second observer; configuration/managed environment changes and backup are blocked while observation active. After a crash verify observer and browser stopped before explicit recovery:

    python workbench/codex_cli.py observe sessions PROJECT
    python workbench/codex_cli.py observe show PROJECT SESSION
    python workbench/codex_cli.py observe recover PROJECT SESSION --confirm-stopped

No web API starts/stops capture or accepts arbitrary events. Workbench previews and reviews only. Operator must provision existing local browser; no automatic install/model service. Retain only necessary private synthetic observations; remove/dispose the entire private workspace according to organizational retention policy and backup lifecycle. No per-session purge command in this version.

## P7 — Learn, compare and handoff

    python workbench/codex_cli.py observe learn PROJECT SESSION_A SESSION_B
    python workbench/codex_cli.py observe compare PROJECT SESSION_A SESSION_B
    python workbench/codex_cli.py observe handoff PROJECT SESSION_A SESSION_B --out private-learning.json --confirm-private
    python workbench/codex_cli.py observe review PROJECT private-decision.json --confirm

Learn accepts 1–50 unique sessions, max 25000 events, excludes incomplete/empty captures. Candidate IDs scope application, role, account, profile, environment, configuration and vocabulary, control and semantic check. Multiple observations add provenance and distinct session count, not independent verification. Compare requires same account, app, role, profile, environment, configuration and capture vocabulary; different builds are allowed. Counts and ordered per-tab adjacent activity transitions are not causal state or execution proof. Report newly observed, shared and not reobserved (never removed). Do not retire tests for an absent observation.

Review JSON: session_ids, candidate_id, evidence_digest, map_revision (null if no map), previous_review_id (null first), reviewer, decision, reason, scenario_id (null except link-existing). Decisions: link-existing (must point to current scenario), propose-new, reject, defer. Exact evidence digest and map revision guard review; changed selected evidence requires new review. Candidate review is observation provenance only, no approved business rule or case. The handoff packet lists existing scenarios, candidate gap IDs, evidence, review status and reviewed cross-role journeys whose complete session set is selected; use existing coverage preview/import/review and draft case design with independent policy/expected outcome confirmation. No automatic insertion, coverage credit, test generation or execution. Gap candidates are not measured coverage gaps until canonical review.

## P8 — Cross-role workflow

Record each configured role/application separately with the same synthetic build/environment/profile/configuration. Explicitly confirm each role/account and manually link the same synthetic journey; no actual entity IDs are collected. Example: Maker submits → Checker approves → Maker checks status.

    python workbench/codex_cli.py observe journey PROJECT private-journey.json --confirm
    python workbench/codex_cli.py observe journeys PROJECT

Journey JSON: alias, session_ids (2–12 unique chronological completed nonempty sessions, at least two configured roles), reviewer, handoffs. Each adjacent handoff: from_session, to_session, synthetic_correlation_confirmed true, outcome observed/unresolved, reason. Require chronological non-overlap, same project/environment/profile/build/configuration, explicit correlation and rationale. The record proposes uniquely identified unauthorized handoff, duplicate, interrupted handoff, reconciliation and tenant isolation checks. Select all linked sessions in the private learning handoff to include those candidate checks for canonical scenario design. It is not an executed E2E test or machine-verified correlation. Use existing draft design and authorized multi-account tests for actual state/side-effect assertions.

## Workbench

Shadow & dual learning menu: preview plan, sessions, timeline and diagnostics, selected-session learning, review candidate, compare, private learning packet, cross-role journey and history. The user must start/arm in local terminal. All mutations use existing token-protected local API and explicit review. No remote start, append or recovery endpoint. UI shows data from native service; no AI service in background. A local operator can see project-sensitive aliases and notes. Private packets are not for public GitHub or unrestricted AI context.

## Acceptance

    python scripts/validate.py
    python scripts/audit_standalone.py
    python -m unittest discover -s workbench/tests -p 'test_observation.py'
    python -m unittest discover -s workbench/tests
    python workbench/tests/browser_observation.py

Browser fixture checks actual Chromium trusted-event alias capture and raw value exclusion in a synthetic DOM; it is not full headed recorder acceptance. Manually validate with local synthetic app: confirm no events during sign-in; test arm/stop, same-origin aliases, blocked third-party requests and socket behavior, unknown controls, multiple tabs, crash/recovery, exact limits, backup/restore, review/compare and maker-checker journey. Check DB contains no seeded sensitive sentinel, validate no autonomous transactions, verify old regression and coverage metrics unchanged. Measure privacy violations, capture recall for explicitly mapped controls, dropped events, candidate precision and critical/high recall against independent owner-reviewed scenarios. Proposed pilot gates: zero raw sensitive values, zero autonomous actions, zero unapproved coverage credit, all tested configured controls captured or explicitly reported unsupported; actual counts must be measured. See workbench/VERIFICATION-observation.md. No actual runtime or independent agent acceptance claimed.
