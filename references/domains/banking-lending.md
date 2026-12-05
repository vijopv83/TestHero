# Banking, NBFC and lending

**Actors/entities:** Borrower, branch, maker, checker, credit, collections, collateral custodian; application, loan, collateral, repayment, ledger.

**Lifecycle hypothesis:** Lead → KYC → underwriting → sanction → disbursement → servicing → closure/recovery.

**Candidate invariants:** Principal/interest/fees reconcile; no unauthorized disbursement or collateral release; balances and dates follow approved policy.

**High-value scenarios:** LTV boundaries, net vs gross weight, purity and deductions, sealed packet stock vs appraisal, renewals, overdue allocation, partial payments, duplicate disbursement, reversal, custody and reconciliation.

**Source discovery:** RBI (https://www.rbi.org.in/), institution product policy, approved CBS contracts. Confirm applicable entity, loan type and circular version.

## Required project output
Create rule records with source/section/effective date, owner, applicability, approved expected outcome, risk, test IDs and evidence. Create a state model and decision table for critical rules. For each scenario test normal, invalid, boundary, authorization and recovery behavior as relevant. Mark any unresolved oracle BLOCKED. The scenarios above are general starter hypotheses, not verified project requirements or legal conclusions.
