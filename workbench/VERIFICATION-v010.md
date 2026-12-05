# TestHero v0.10 verification

- Baseline: TestHero-v0.9.zip, 95 files. All retained; all 12 domain packs and domain index byte-identical. File preservation alone is not behavioural equivalence.
- Unit/backend: 65 workbench tests and 3 original financial tests passed (68 total). Six new tests cover component path validation, scope, compiler provenance, new financial models and mocked Codex response capture.
- Structural checks: 0 errors, 12 domain packs, 22 planned agent evaluations. JavaScript syntax: PASS.
- Real Chromium in-memory: all six browser scripts passed. New v0.10 component check verified nested srcdoc frames, open shadow roots, duplicate IDs in top-level and framed contexts, and rejection of an opaque sandbox frame. No real HTTP frame navigations were verified. v0.10 recorded 12 known-good reruns and six seeded financial defects detected. v0.9 retained eight known-good reruns and four detected seeded defects. The combined results cover synthetic numeric assertions, not all defects or business workflows.
- Consolidated acceptance: 9 PASS, 2 BLOCKED, 2 NOT RUN, release_ready=false. Live two-portal HTTP discovery and workbench browser smoke remained blocked by the browser policy. Actual Codex CLI is unavailable; the new batch capture wrapper was tested with a mock subprocess, not a real model. Real identity-provider authentication was not run.
- The batch evaluator is for semantic evaluation in an isolated synthetic account; it copies skill text and reference documents only. It captures response artifacts for independent review, not proof of provenance or a full agent tool-execution benchmark.
- Remaining: independently benchmark discovery against an unfamiliar application; authenticated HTTP, workbench, real Codex and real SSO/MFA acceptance; complex widget/closed-shadow/cross-origin coverage and guided framed exploration. Six financial additions are policy-specific examples, not full accounting or lending models.

Reproduce: `python scripts/acceptance.py --live --out new-acceptance.json`. See `references/core/acceptance-v010.md` for the actual Codex capture and review commands. No customer websites or repositories were accessed or changed.
