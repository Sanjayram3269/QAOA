# G0101 Permanent Exclusion Record

Date: 2026-12-15  
Protocol: Incident Closure v2 (`INCIDENT_CLOSURE_PROTOCOL_V2.md`)  
Decision: IC2-02 (APPROVED)

## Exclusion statement

`G0101` (familiar Erdős–Rényi, 10 nodes, p = 0.35, graph seed 30000, graph hash `9272b9e70d021c9276c409901ac43e3e626d6ae8063bf78e3f0b3c4467dad560`) is permanently excluded from all confirmatory analysis.

`G0101` is not relabelled as `G0131`. `G0131` is a new replacement graph. The v1 prospective manifest and v1 predictions are preserved unchanged as incident-history artifacts. They must not be used as the confirmatory v2 population.

## Replacement

- Replacement graph: `G0131`.
- Stratum: familiar Erdős–Rényi, 10 nodes, p = 0.35.
- Placement: first manifest row, where `G0101` was.
- Selection rule: first admissible seed from 31000 upward; all rejected seeds recorded.
- Duplicate comparison: all 100 historical graphs and all 30 v1 prospective graphs, including `G0101`.

## Evidence references

- `docs/revision/phase3c/HOLDOUT_INCIDENT_FORENSIC_AUDIT.md`
- `docs/revision/phase3c/incident_closure/evidence_preservation_record.json`
- `docs/revision/phase3c/graphs/prospective_graph_manifest_v2_rejections.csv`
- `docs/revision/phase3c/incident_closure/G0101_EXCLUSION_RECORD.json`

No quality value is reproduced in this record.

## Analysis gate

Analysis code for v2 must reject any input that contains `G0101`. The v2 manifest verifier rejects any v2 manifest that contains `G0101`.
