# v0.9 verification

Actual checks performed against the extracted v0.8 baseline and v0.9 extension:

- 3 original financial unit tests and 59 workbench unit/backend tests: PASS (62 total; 10 additional tests).
- Structural validation: 12 domain packs, 22 planned agent evaluations, zero errors.
- JavaScript syntax: PASS.
- All 85 baseline files retained; all domain reference files byte-identical. File preservation does not prove behavioural equivalence.
- Real Chromium in-memory checks: original DOM extraction, execution v6, v07, v08, v09: all PASS. v09 exercises 8 known-good financial reruns, 4 seeded incorrect values, and a three-level nested tab path. The route metadata for nested DOM testing is synthetic; no live navigation.
- New unit checks cover local account binding, session expiry, file permissions, origin storage filtering, identity mismatch, session error classification, independent oracle inputs and parameterized computations, and discovery bounds/configuration digests. Real identity-provider login not tested.
- Evaluation review utility: all 22 unrun cases remain NOT RUN; a proposed PASS with missing response rejected. These checks do not constitute agent evaluation.
- Consolidated acceptance runner: 8 PASS gates, 2 BLOCKED gates (live two-portal HTTP and Workbench UI navigation), 2 NOT RUN gates (actual Codex behaviour and real SSO/MFA). Overall release_ready=false.
- Live Chromium attempts returned `ERR_BLOCKED_BY_ADMINISTRATOR` / Browser policy blocked navigation. Both synthetic role sessions blocked during discovery; no live end-to-end PASS. Codex executable unavailable in build environment. No real customer sites or IdP accounts tested.

Reproduce with `python scripts/acceptance.py --live --out acceptance-new.json` and independently evaluate the actual Codex skill with `evals/review.py`. Existing reports remain in the package. The new oracle library contains policy-specific examples, not comprehensive domain or regulatory coverage. No unrestricted crawling, production deployment, or repository publishing was performed.
