# Retail & E-commerce — DOM-07

**Purpose:** Industry discovery and prototype guidance. Not a complete application, pre-approved policy, or live integration.

## Discovery and roles
- Actors: Shopper, store associate, fulfilment staff, support, finance, supervisor. Confirm goals, allowed actions, ownership and separation of duties.
- Clarify: Channels, SKU/variant, availability source, location, payment method, tax, fulfilment and return policy. Reuse known answers; ask only material gaps.

## Workflow and rule model
- Candidate workflow: Catalogue → cart → checkout → order → fulfilment → return/refund; POS sale and shift reconciliation if in scope. Include only approved steps; define triggers, guards, fields, state, side effects, audit history and recovery.
- Confirm: Confirm stock reservation, promotion stacking, price snapshots, tax, currency, partial shipments, cancellation and refund policy. Record exact source, version, effective date, applicability and approver. Mark unresolved critical rules blocked; never infer them from the UI.
- Exceptions: Out of stock; stale price; duplicate checkout; payment pending; partial fulfilment; return outside approved window. For each specify permitted actor, visible status, recovery, evidence and test assertion.

## Screen archetypes and reuse
- Suggested screens: Catalogue, cart, order queue, fulfilment detail, returns and POS reconciliation.
- Default starting mode: Operate; design direction: Local commerce. Choose per actual task, preserve approved tokens and use three application themes with functional parity.
- Existing UI kit patterns: `PH-103`, `PH-104`, `PH-105`. Retrieve only needed markup; adapt scoped handlers, namespaced IDs and business logic. These are general/synthetic examples, not finished Retail & E-commerce components.

## Synthetic fixtures and acceptance
Two synthetic variants with one reserved unit; test checkout conflict, idempotent order and partial return using approved rules. Use invented identifiers and values; trace REQ/BR/WF/UI/F/TC IDs. Verify main and alternate paths, invalid and unauthorized actions, duplicate/retry, state persistence/reset and relevant date/unit/rounding boundaries. Record actual expected/observed evidence; no claimed pass from a proposed scenario.

## Evidence and output
Research starting points (verify at use time): Merchant product/price master, order/stock owner, payment provider contracts, applicable consumer/tax rules. Confirm actual jurisdiction and policy; no claim of verified compliance or expert approval. Produce scoped glossary, rule/exception register, role/state map, screen map, fixture, acceptance tests and unresolved decisions. Return to the six development modules to build runnable static HTML; no new backend, real data, external skills or automatic publication.
