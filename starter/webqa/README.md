# Local review-first website testing starter

This optional starter is separate from the v0.2 Python regression example. It has a two-website synthetic maker/checker workflow, a persistent editable catalog and a small Playwright interpreter. TestHero (the AI skill) performs discovery and drafts the catalog; the CLI does not autonomously discover sites or infer requirements. Do not use real credentials in this demo.

## Workflow
- Copy this folder into a private QA project. Replace `project.json` with authorized non-production website URLs, roles, account aliases, environment variable names and approved requirements. Add exact allowed origins for necessary resources. Configure login selectors or write an approved SSO/MFA adapter. Never put secrets into JSON or prompts.
- Ask `$testhero DISCOVER` for read-only authorized discovery, then `$testhero DESIGN` for proposed cases. Review `catalog.json` in your editor. Add/edit/retire cases with the commands below. Keep catalog changes in Git. Review the actual steps and expected results, not just titles. Approval is a human action.
- Approve only after reviewing every active case and actual scope. `approve` records local reviewer text and digest; it is not authenticated sign-off. Any catalog/project change invalidates approval. The runner cannot enforce authorization outside its own process; bind the runner/fixtures and enforce review through CI for real deployments.

```bash
python webqa.py list
python webqa.py add new-case.json
python webqa.py edit TC-WEB-001 revised-case.json
python webqa.py retire TC-WEB-001 --reason 'Approved removal from scope'
python webqa.py validate
python webqa.py approve --reviewer 'QA reviewer' --confirm
python webqa.py run --build <commit-or-build-id>
python webqa.py run --id TC-WEB-001 --build <commit-or-build-id>
```

Retire preserves IDs and previous catalog snapshots. Direct editor or HTML changes are tracked by Git; do not manually remove historical IDs. Approval covers all active cases, including manual cases which remain NOT RUN. `runs/` contains per-run manifests; full screenshots/traces and manual-result capture need project-specific privacy-aware integration. Errors are sanitized and require local investigation; FAIL is not automatically an application defect.

## Synthetic demo
```bash
python -m pip install -r requirements.txt
python -m playwright install chromium
# terminal 1
python demo_sites.py
# terminal 2 (POSIX shell; synthetic credentials ONLY)
export DEMO_MAKER_USER=maker DEMO_MAKER_PASSWORD=demo-only
export DEMO_CHECKER_USER=checker DEMO_CHECKER_PASSWORD=demo-only
python webqa.py validate
python webqa.py approve --reviewer 'Local demo reviewer' --confirm
python webqa.py run --build synthetic-v1
```
The maker and checker have separate browser contexts and operate on a shared synthetic request. The maker submits afresh on each rerun. The fake login server is only a test fixture, not an authentication/security example. Optional `--chromium /path/to/chromium` uses a locally installed browser. The browser interpreter supports goto, login, click, fill, assert_text, assert_visible, assert_url. It does not yet support dynamic cross-step IDs, complex data grids, MFA, SSO, file upload, API, parallel execution, or automatic cleanup. Add explicit adapters rather than pretending these features work.

Reference: https://playwright.dev/python/docs/auth ; https://playwright.dev/python/docs/browser-contexts .
