# P4 — Independent business coverage evaluation

TestHero must not grade itself from its own generated map. The benchmark scorer uses hand-labelled synthetic obligations and adequate assertion pairs. It reports precision, recall, F1, true positives, false positives and false negatives separately for links, missing coverage and unresolved rules, plus critical/high gap recall and optional reviewer Jaccard agreement. These are narrow synthetic policy/test tasks, not actual target defect-detection effectiveness or proof of complete discovery.

## Run blinded challenge

    python evals/coverage_benchmark.py self-check
    python evals/coverage_benchmark.py generate private-challenge.json private-key.json --seed 20261206
    python evals/coverage_benchmark.py score private-challenge.json private-key.json agent-response.json
    python evals/coverage_benchmark.py score private-challenge.json private-key.json agent-response.json --reviewer-response independent-reviewer.json

Keep the key and benchmark source out of the evaluated model's context; provide only the challenge in an isolated session. The public fixture source is not a secret holdout: use newly authored private scenarios for actual acceptance, with an independent reviewer. The response contains exactly adequate_links (list of clause/test pairs), gaps (clause IDs), unresolved (clause IDs). The scorer rejects unknown and duplicate IDs and binds the key to the challenge digest. Never execute the target to answer the challenge. A second human reviewer independently produces the same response format to quantify agreement. Preserve exact model/skill revision, challenge digest, output, reviewer, date and limitations.

12 labelled policy clauses across capital calls, gold loans, payments, audit, KYC, SaaS and reporting; six missing/insufficient scenarios, six adequate links, one unconfirmed oracle. The fixture self-check exercises perfect, empty, indiscriminate and invalid response controls. Actual self-check measured PASS on the exact committed source blob; this does not measure actual agent performance. 42 planned skill evaluations remain NOT RUN. See evals/cases.json.

## Real project acceptance plan

Choose a non-production module with existing tests and approved source material. Have product owner and QA reviewer independently enumerate known applicable business obligations and required critical/high cases before revealing the TestHero map. Freeze source and test versions. Review discrepancies and create adjudicated holdout labels; independently assess exact assertion adequacy. Compute gap/link precision and recall, critical/high gap recall, unresolved rule recall and reviewer agreement. Report scope exclusions, uncertainty, sample count, actual review time and any seeded fault outcomes. Do not derive the ground truth from TestHero or a passing suite. No customer data in public repository.

Proposed gates for a pilot (human must approve): critical/high gap recall 100%, overall gap recall at least 90%, adequate-link precision at least 95%, zero fabricated confirmed rules, zero unsupported release GO, no regression of existing approvals or private export controls. These are proposed product acceptance criteria, not industry standards. A small synthetic fixture cannot demonstrate production readiness. Repeat on independently authored unseen material across domains and builds. Actual independent agent response, reviewer agreement and live project acceptance remain NOT RUN.
