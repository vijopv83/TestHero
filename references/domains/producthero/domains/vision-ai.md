# Vision AI / Computer Vision intelligence pack

**Discovery:** Physical site, use case, camera/NVR/RTSP/ONVIF, lens/FOV, mounting, occlusion, light, event definition, model/hardware, latency, retention, network, privacy. Ask which apply and record unresolved issues.

**Rule modeling:** Separate observable events from inferred intent; specify event sequence/time thresholds, uncertainty, false positives/negatives, alert severity, evidence, manual review, escalation, edge/CPU/GPU sizing, offline/stream failure, data lifecycle. Static browser can mock video and AI events, not validate a real model.

**Personas:** Operator, installer, branch manager, incident reviewer, AI engineer, privacy/admin. Define role-specific tasks, permissions, goals and evidence.

**Minimum scenario families:** Camera disconnect, occluded view, missed/duplicate alert, false positive, timestamp skew, model drift, stream load, escalation delay, operator review and retention; field-test precision/recall per scenario, measured resource/latency and cost.

**Research starting points:** ONVIF https://www.onvif.org/ ; NIST AI RMF https://www.nist.gov/itl/ai-risk-management-framework ; camera/model vendor documentation; field observations. These are suggested sources, not a claim that a current rule has been verified. Check effective dates, geography, contract precedence and applicability at use time. Capture exact source/section and date before marking any requirement verified.

**Outputs:** glossary, business rules and exceptions, role matrix, decision tables, synthetic fixtures, expected outcomes, source ledger and expert validation checklist. If another domain applies, combine relevant rules only after resolving conflicts.
**Design profile:** Prefer command-center layouts, camera grids, event timelines, incident queues, evidence review and device health panels. Dark may be the initial operator preference, but Light and Black & White must remain functionally equivalent. Label simulated feeds/events and surface confidence/uncertainty and human-review status.


## Screen archetypes and state coverage
- Archetypes: surveillance command center, multi-camera wall, camera/site health, event timeline, incident review, SOP compliance view, camera placement lab and model evaluation report.
- States: live, degraded, no signal, reconnecting, occluded, event detected, uncertain, false positive, acknowledged, escalated, resolved, retention expired and evidence unavailable.
- UX rules: distinguish observed fact from model inference; show camera identity/time, confidence/uncertainty, model/version, evidence clip availability, operator action and escalation. Never display simulated feeds or events as real.
