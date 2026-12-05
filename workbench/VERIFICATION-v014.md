# TestHero v0.14 — implementation and acceptance report

**Verdict: partial implementation across P0–P3; not release certified.** This release extends v0.13 without a separate skill, external AI service, competing test repository or replacement execution engine. Lighthouse remains an optional, explicitly authorized, operator-installed local CLI. No customer target was supplied or accessed.

## Actual verification

- Backend: 100/100 tests passed (89 retained + 11 new). Financial: 3/3 passed. Total unit/backend: 103/103.
- New browser audit fixture: 10 valid reruns, 3 seeded policy mismatches detected, 2 ambiguous accessibility observations correctly unresolved. These are synthetic in-memory Chromium results, not application-wide defect detection rates.
- Separate viewport benchmark: 10/10 expected outcomes (five valid and five seeded overflow fixtures), Chromium widths 320, 390, 768, 1440 and 1920 px. Firefox/WebKit launch unavailable; blocked, not passed. No real-device verification.
- Mobile and desktop Lighthouse: BLOCKED. The CLI is absent, and npm registry DNS lookup failed with EAI_AGAIN. No performance, accessibility, best-practices, SEO or Web Vitals scores were measured. LHR parser and scope guard tested with fixtures/mocked CLI; not actual Lighthouse execution. Direct adapter currently anonymous QA routes only; authenticated measurement requires independent operator handling and manual review, not automatic session transfer.
- Existing live authenticated HTTP and Workbench UI gates blocked by browser policy. Real Codex and SSO/MFA not run. No full release readiness claim.

## P0–P3 implementation and limitations

| Priority | Delivered | Remaining / verification |
|---|---|---|
| P0 | Component-level manual drafts for supported categories; stable IDs, preserved canonical lifecycle; aggregate-only sharing; explicit reviewed rectangular screenshot redaction; human-reviewed nonmandatory exceptions with expiry; mandatory gate vetoes retained. | Partial: all components/states not automatically expanded; no automated PII or trace redaction; live URL-to-approved-audit execution blocked; exceptions do not waive mandatory/legal gates. |
| P1 | Targeted approved computed-style and dimension assertions, bounded control-name and focus-style observations, component draft generation; optional reviewed viewport masks (max 10, 5% area), raw diff and luminance advisory; browser viewport probes. | Partial: no full WCAG or axe-core, screen readers, full keyboard journeys, arbitrary component matching, app theme/density/language adapters, full semantic perceptual comparison. Firefox/WebKit unavailable. |
| P2 | Workflow-derived canonical audit drafts with source revision/digest invalidation; step metrics; buffered lab layout-shift budget; local Lighthouse CLI/import adapter with allowlisted numeric results; same-scope missing/changed control candidates. | Partial: workflow execution on live applications unverified, advanced domain-specific UX, human efficiency research, field Web Vitals, memory/endurance and backend authorization remain incomplete. Lighthouse absent. |
| P3 | Confirmed findings register, dedup by case/title, occurrence history, reviewed complete retest closure and reopening; comparable historical snapshots; coverage matrices and locally filterable HTML tables; private reports plus aggregate export. | Partial: full dashboard/heatmaps/screenshots, cross-case defect dedup, complete remediation and exception lifecycle, dashboard accessibility and production approval not verified. |

## AC-01 through AC-30 status

The v0.13 acceptance report remains the baseline. These updated classifications reflect the limited scope of v0.14, not a claim that all 38 specification sections are complete.

| AC | Classification | Evidence / limitation |
|---|---|---|
| 01 | Blocked | browser_live_v08 HTTP policy. |
| 02 | Partially implemented | Existing discovery plus component expansion; incomplete state inventory. |
| 03 | Blocked | Live role login and SSO unavailable. |
| 04 | Partially implemented | 100 stable checks plus component drafts, not exhaustive atomic expansion. |
| 05 | Implemented and verified | Canonical SQLite persistence, existing and new unit tests. |
| 06 | Implemented and verified | Existing human case review/versioning. |
| 07 | Implemented but not fully verified | Shared runner and in-memory assertions; live URL blocked. |
| 08 | Partially implemented | Metrics and approved image evidence; no automatic trace redaction. |
| 09 | Implemented but not fully verified | browser-matrix-v014.json Chromium pass; other engines blocked. |
| 10 | Partially implemented | Native probes, not complete WCAG. |
| 11 | Partially implemented | Existing manual parent checks; incomplete criterion mapping. |
| 12 | Partially implemented | Explicit approved component style assertions; no full design-system inference. |
| 13 | Implemented and verified | Existing immutable baseline approval with optional reviewed mask policy. |
| 14 | Implemented and verified | Existing pixel comparison, mask math tests; bounded in-memory scope only. |
| 15 | Partially implemented | feature-compare flags observations, not proof of feature removal. |
| 16 | Partially implemented | Workflow-derived drafts, step measurements, no full live journey. |
| 17 | Partially implemented | Scoped role cases, live role acceptance blocked. |
| 18 | Implemented and verified | Existing scoring and new release overlay tests. |
| 19 | Implemented but not fully verified | Nonmandatory exception records and expiry, critical/high finding veto; no regulatory waiver or full live acceptance. |
| 20 | Partially implemented | Human-confirmed deduplicated findings and retests; full lifecycle pending. |
| 21 | Implemented but not fully verified | HTML/JSON with local filtering and matrices; dashboard accessibility not audited. |
| 22 | Implemented and verified | Existing runs/baselines plus comparable release snapshots. |
| 23 | Implemented but not fully verified | Existing regression and in-memory reruns; live URLs blocked. |
| 24 | Implemented and verified | Existing requirement changes and new workflow source revision invalidation. |
| 25 | Partially implemented | Existing impacted selection, feature candidates; no live impacted run. |
| 26 | Implemented and verified | All 138 prior package files retained, 12 domain packs unchanged, prior tests pass. |
| 27 | Partially implemented | Explicit blocked/mismatch distinction, human-confirmed findings. |
| 28 | Partially implemented | Credential references, aggregate export, manual image redaction; raw trace risks remain. |
| 29 | Implemented but not fully verified | Existing guided setup; actual Codex session unavailable. |
| 30 | Partially implemented | README, SKILL, v014.md, this report and actual test logs. |

## Release gate counts

- BLOCKED: 3
- NOT RUN: 2
- PASS: 15

Separate browser matrix and Lighthouse mobile/desktop artifacts are supplied. Review `acceptance-v014.json`, `browser-matrix-v014.json`, `lighthouse-v014.json`, and `references/ui-ux-audit/v014.md`. All 100 core audit definitions retain stable IDs; all 16 prior financial models and 12 domain packs retained. Verification covers synthetic fixtures, not arbitrary customer applications or real field data. External reference: Chrome Lighthouse overview, W3C WCAG 2.2 and Google Web Vitals (links in v014.md). Decisions: no automatic npm installs, no external AI, no hosted scanning, no automatic regulatory or mandatory release waiver, no auto-pass for Lighthouse. Further implementation is required before claiming P0–P3 complete.
