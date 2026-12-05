# Internal audit and GRC

**Actors/entities:** Auditor, lead, reviewer, auditee, HIA, compliance; risk, control, finding, evidence, remediation, retest.

**Lifecycle hypothesis:** Plan → conduct → review/publish → response → verify/close.

**Candidate invariants:** Approved template versions frozen per audit; findings trace to evidence; closure needs authorized verification; role restrictions apply to confidential notes.

**High-value scenarios:** Risk-based scope, surprise/new branch, duplicate schedule, independent review, priority matrix override, spot rectification, SLA clock, overdue escalation, reopening, evidence immutability and confidential notes.

**Source discovery:** IIA (https://www.theiia.org/), RBI where applicable, approved audit charter and procedures. Confirm internal rules rather than treating every suggested workflow as mandate.

## Required project output
Create rule records with source/section/effective date, owner, applicability, approved expected outcome, risk, test IDs and evidence. Create a state model and decision table for critical rules. For each scenario test normal, invalid, boundary, authorization and recovery behavior as relevant. Mark any unresolved oracle BLOCKED. The scenarios above are general starter hypotheses, not verified project requirements or legal conclusions.
