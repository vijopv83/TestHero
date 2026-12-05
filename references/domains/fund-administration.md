# Fund administration: PE and hedge funds

**Actors/entities:** GP, LP, fund manager, administrator, reviewer, accountant; fund, investor, commitment, closing, call, distribution, NAV.

**Lifecycle hypothesis:** Prospect → subscription/KYC → approval → admission → capital activity → reporting; HF dealing/NAV separate.

**Candidate invariants:** Called capital does not exceed remaining commitment unless an explicitly authorized adjustment changes it; allocations reconcile to notice and ledger; balances scoped to fund and investor.

**High-value scenarios:** Initial/subsequent/rolling closing, catch-up principal vs interest, equalization/rebalancing, GP/LP eligibility and opt-out, overcommitment redistribution, rounding residual, waterfall, NAV and FX, late data, approval/reversal.

**Source discovery:** Executed LPA/PPM, fund policy, accounting rules and provider contracts; ILPA (https://ilpa.org/) as guidance, applicable regulator. Never assume a single catch-up method.

## Required project output
Create rule records with source/section/effective date, owner, applicability, approved expected outcome, risk, test IDs and evidence. Create a state model and decision table for critical rules. For each scenario test normal, invalid, boundary, authorization and recovery behavior as relevant. Mark any unresolved oracle BLOCKED. The scenarios above are general starter hypotheses, not verified project requirements or legal conclusions.
