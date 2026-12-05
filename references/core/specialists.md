# Selective specialist testing
| Area | Test focus | Reference/tool candidates |
|---|---|---|
| Web/mobile | browser/device, responsive, navigation, permissions, offline, storage, accessibility | Playwright, Appium, native frameworks |
| API/contract | schema, auth, errors, idempotency, pagination, versioning, webhooks, replay | existing stack, OpenAPI, Pact |
| Data/ETL | lineage, control totals, duplicate/loss, incremental loads, late data, schema drift, replay | SQL, reconciliation scripts, data checks |
| Security | authentication, authorization, tenant isolation, session, logging, input validation, secrets, business logic abuse | OWASP ASVS/WSTG; authorized scope only |
| Performance | workload profile, latency percentiles, throughput, error budget, saturation, endurance, memory, recovery | k6/JMeter or existing tool; approved test environment |
| Accessibility | keyboard, focus, name/role/value, contrast, errors, zoom, screen reader | WCAG 2.2; axe plus human checks |
| Reliability | retry, timeout, circuit breaking, failover, DR, backup restore, queue order, observability | existing infra test harness; approved fault injection |
| AI/LLM | curated holdout, task success, grounding, injection defense, privacy, refusals, variance, drift, cost/latency | ISTQB CT-AI; task-specific evals; human rubric |
| Computer vision | event precision/recall, false alerts per camera-hour, occlusion, lighting, angle, stream outage, latency, privacy | annotated holdout across sites; ground truth and confidence intervals |
| Usability/visual | role task completion, consistent states, layout, responsive, visual diffs, meaningful errors | approved baselines and human walkthrough |
| Localization | language, date, currency, time zone, RTL, text expansion | locale matrix and approved formats |
