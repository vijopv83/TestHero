# Healthcare systems

**Actors/entities:** Patient, clinician, pharmacist, billing operator; encounter, order, result, prescription, claim.

**Lifecycle hypothesis:** Registration → encounter → order/result → treatment → billing/follow-up.

**Candidate invariants:** Correct patient identity, authorized access, result provenance; clinical decision and dosing oracles must be approved by clinicians.

**High-value scenarios:** Duplicate patient, wrong-patient link, unit conversion, critical result acknowledgment, allergies, downtime, access restrictions, consent and data retention.

**Source discovery:** Approved clinical protocols, HL7/FHIR (https://hl7.org/fhir/), applicable health/privacy authority; no invented clinical thresholds.

## Required project output
Create rule records with source/section/effective date, owner, applicability, approved expected outcome, risk, test IDs and evidence. Create a state model and decision table for critical rules. For each scenario test normal, invalid, boundary, authorization and recovery behavior as relevant. Mark any unresolved oracle BLOCKED. The scenarios above are general starter hypotheses, not verified project requirements or legal conclusions.
