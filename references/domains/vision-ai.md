# Vision AI and surveillance

**Actors/entities:** Branch operator, reviewer, admin, camera, stream, event, clip, alert.

**Lifecycle hypothesis:** Ingest → detect → track → classify → alert → review → retain/purge.

**Candidate invariants:** Event identity and timestamps traceable; measured performance uses independent annotated ground truth; missing feed is not a negative detection.

**High-value scenarios:** Occlusion, low light, glare, camera shift, overlapping actors, dropped frames, reconnect, duplicates, delayed alert, false negative, site drift, access, retention and privacy; report precision/recall and false alarms per camera-hour.

**Source discovery:** Approved SOP, camera/RTSP docs, annotated site holdout, ISTQB CT-AI, applicable privacy rules. Do not infer assay/purity from video alone.

## Required project output
Create rule records with source/section/effective date, owner, applicability, approved expected outcome, risk, test IDs and evidence. Create a state model and decision table for critical rules. For each scenario test normal, invalid, boundary, authorization and recovery behavior as relevant. Mark any unresolved oracle BLOCKED. The scenarios above are general starter hypotheses, not verified project requirements or legal conclusions.
