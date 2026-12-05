# KYC, AML and privacy

**Actors/entities:** Applicant, KYC operator, compliance reviewer, MLRO, data principal, processor; identity, screening hit, consent, alert, case.

**Lifecycle hypothesis:** Collect → verify → screen → review → approve/reject → monitor → refresh; consent and retention lifecycle separately.

**Candidate invariants:** No bypass of mandatory approvals; decisions reproducible with source/version; access, disclosure and deletion follow verified policy.

**High-value scenarios:** Duplicate identity, transliteration, false match, sanctions refresh, stale KYC, outage, consent purpose/version/withdrawal, masking, audit trail, maker-checker, retention/legal hold conflict.

**Source discovery:** RBI, FIU-IND (https://fiuindia.gov.in/), FATF (https://www.fatf-gafi.org/), CERSAI (https://www.cersai.org.in/), MeitY (https://www.meity.gov.in/), applicable law and policy. Verify dates and jurisdiction.

## Required project output
Create rule records with source/section/effective date, owner, applicability, approved expected outcome, risk, test IDs and evidence. Create a state model and decision table for critical rules. For each scenario test normal, invalid, boundary, authorization and recovery behavior as relevant. Mark any unresolved oracle BLOCKED. The scenarios above are general starter hypotheses, not verified project requirements or legal conclusions.
