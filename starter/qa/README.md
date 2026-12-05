# Demonstration: persistent test repository
This is a synthetic, standard-library example, not a test suite for your application. Adapt the layout, import your existing cases and use the existing project runner. For web apps map IDs to Playwright test titles; for other layers map to the existing runner. The baseline rules are invented for demonstration, not regulatory or fund-specific requirements.

From this directory (`cd starter/qa`):
```sh
python qa_tool.py validate
python -m unittest discover -v
python -m unittest tests.test_demo.TestCall.test_TC_001 -v
python qa_tool.py impact --current requirements/changed.json
python qa_tool.py validate --current requirements/changed.json
```
The final command intentionally fails: REQ-001 mapping is stale and REQ-004 has no coverage. The impact tool identifies TC-001 and TC-002 for review, retains TC-003. It does not modify anything. Review and approve new expectations, implement changes and tests, then validate and rerun. No AI needed to run saved tests. The starter does not implement automatic CI, browser execution, historical run storage, automatic test discovery reconciliation or semantic impact analysis; the skill instructs the agent to implement those in the target project. Store run metadata and evidence privately; record app/test/requirement commits, environment, data seed, status per case and artifact pointers.
