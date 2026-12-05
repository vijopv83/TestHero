# AI agents, LLM and RAG

**Actors/entities:** User, agent, tool, reviewer; prompt, retrieval corpus, trace, decision, action.

**Lifecycle hypothesis:** Request → retrieve/plan → tool/response → approval if needed → result/evaluation.

**Candidate invariants:** Respect authority boundaries, ground claims in evidence, never claim unperformed action, keep tenant/private context isolated.

**High-value scenarios:** Prompt injection in documents, conflicting instructions, tool failure, hallucination, unsupported citation, multi-turn drift, unauthorized tool call, retries, refusal quality, cost and latency; compare repeated runs on holdout.

**Source discovery:** ISTQB CT-AI, NIST AI RMF (https://www.nist.gov/itl/ai-risk-management-framework), product policy, tool contracts; define task-specific rubric and thresholds.

## Required project output
Create rule records with source/section/effective date, owner, applicability, approved expected outcome, risk, test IDs and evidence. Create a state model and decision table for critical rules. For each scenario test normal, invalid, boundary, authorization and recovery behavior as relevant. Mark any unresolved oracle BLOCKED. The scenarios above are general starter hypotheses, not verified project requirements or legal conclusions.
