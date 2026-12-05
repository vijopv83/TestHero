# E-commerce and logistics

**Actors/entities:** Buyer, seller, warehouse, carrier; SKU, cart, order, inventory, shipment, refund.

**Lifecycle hypothesis:** Browse → cart → pay → fulfill → deliver → return/refund.

**Candidate invariants:** Stock and order states reconcile; price/tax/discount follow approved policy; refunds bounded by eligible captured amount.

**High-value scenarios:** Overselling, promo stacking, payment timeout, split fulfillment, lost shipment, returns, inventory race, tax/rounding, duplicate webhook.

**Source discovery:** Merchant policy, payment/carrier contracts and applicable consumer/tax authorities.

## Required project output
Create rule records with source/section/effective date, owner, applicability, approved expected outcome, risk, test IDs and evidence. Create a state model and decision table for critical rules. For each scenario test normal, invalid, boundary, authorization and recovery behavior as relevant. Mark any unresolved oracle BLOCKED. The scenarios above are general starter hypotheses, not verified project requirements or legal conclusions.
