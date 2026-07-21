# MediAssist AI Entity Schema

**Node labels:**
Disease, Medicine, Symptom, Organ, Test, Procedure, SideEffect, Condition, RiskFactor, Pathogen, Vaccine

**Relationship types (fixed strings, case-sensitive):**
HAS_SYMPTOM, TREATED_BY, DIAGNOSED_BY, CAUSED_BY, AFFECTS, HAS_SIDE_EFFECT, INTERACTS_WITH, CONTRAINDICATED_FOR, HAS_RISK_FACTOR, PREVENTED_BY, COMPLICATION

**Every node carries:**
- canonical_name
- source_doc_ids[]
- first_seen_page

**Entity resolution rule:**
Extracted mentions are normalized to a `canonical_name` via case-folding + a fixed synonym map before a node is created or matched. No new node is created without first checking for an existing canonical match.
Known v1 limitation: case-fold + fixed synonym map will miss unlisted phrasing variants (e.g. 'diabetes mellitus type II' vs 'type 2 diabetes' vs a novel phrasing not in the map) — these will create duplicate nodes rather than resolving to one. This is an accepted v1 limitation, not a bug to chase during build; a future version could add an embedding-similarity-based resolver as a v2 improvement.
