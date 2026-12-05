# Insurance

**Actors/entities:** Applicant, agent, underwriter, claims handler; policy, premium, endorsement, claim.

**Lifecycle hypothesis:** Quote → underwriting → issue → renew/endorse → claim → settlement/closure.

**Candidate invariants:** Coverage, exclusions, waiting periods and benefit limits follow actual policy; claim payment reconciles to authorization.

**High-value scenarios:** Boundary age/date, lapsed coverage, duplicate claim, partial payout, cancellation, premium changes, exclusions, document rejection, fraudulent duplicate, approval separation.

**Source discovery:** Executed policy wording and regulator (India: https://irdai.gov.in/); verify product and jurisdiction.

## Required project output
Create rule records with source/section/effective date, owner, applicability, approved expected outcome, risk, test IDs and evidence. Create a state model and decision table for critical rules. For each scenario test normal, invalid, boundary, authorization and recovery behavior as relevant. Mark any unresolved oracle BLOCKED. The scenarios above are general starter hypotheses, not verified project requirements or legal conclusions.
