# TestHero v0.7 verification — 2026-12-04

Baseline: TestHero-v0.6.zip. Existing files and 12 domain packs preserved. Existing v0.6 local acceptance script updated to copy the new runner helper.

| Check | Result |
|---|---|
| Prior synthetic financial regression | 3/3 passed |
| Workbench, discovery, runner and v0.7 API/helper tests | 41/41 passed (25 retained, 16 new) |
| Existing real Chromium DOM extraction | PASS, in-memory |
| Existing real Chromium execution v0.6 | PASS, in-memory isolated contexts, repeatability, decimal defect, cleanup |
| New real Chromium execution v0.7 | PASS, two datasets (correct and seeded incorrect), tab candidate, screenshot/trace creation, in-memory |
| JavaScript syntax | PASS |
| Structural validation | 12 packs, 22 planned evaluations, 0 errors |
| Live authenticated two-portal HTTP execution | BLOCKED at setup/login: browser navigation policy (`ERR_BLOCKED_BY_ADMINISTRATOR` in runner classification) |
| Integrated visual workbench browser interaction | Not independently verified in live HTTP environment |
| Local model | Mock protocol and validation tests passed; real model inference NOT RUN |
| CI | Export integrity and JUnit output tested; actual CI deployment NOT RUN |
| AI skill behavioural evaluations | 22 NOT RUN |

Backend discovery tests use synthetic observation reports. Browser in-memory checks prove element actions and evidence primitives, not live site discovery, integrated evidence delivery or end-to-end workbench UI. Triage labels are provisional. Screenshot/trace collection is opt-in for synthetic data and may contain sensitive information; no automatic redaction guarantee. No customer sites were accessed, no external service installed, no GitHub publication. Optional local model adapter may require separately installed Ollama and model. Semantic model quality, broad interactive state coverage, complex automatic workflow synthesis, and complete domain-specific calculation libraries remain unverified/partial. Full local acceptance must succeed before calling this production-ready.

Reproduce (from workbench):

```sh
python -m unittest discover -s tests -p 'test_*.py' -v
python tests/browser_dom.py
python tests/browser_execution_v6.py
python tests/browser_v07.py
python tests/browser_live_v6.py
python tests/browser_smoke.py
```

For system Chromium optionally set `TESTHERO_CHROMIUM` to an installed executable. Run HTTP tests only against included synthetic fixture or explicitly approved disposable QA environments. Do not circumvent browser security policy. Run prior financial tests from `starter/qa` using `python -m unittest discover -s tests -v`. Run structural validation from root via `python scripts/validate.py`.
