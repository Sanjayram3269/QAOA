# Phase 3C.7 Scientific Clarification

## Record counts

- 216 records = non-holdout interface smoke test (2 graphs x 12 configs x 3
  noises x 3 seeds x 1 attempt). These are writer-generated validation
  records. They are NOT QAOA outcomes.
- 3240 records = writer-generated validation records for all 30 prospective
  graphs (30 x 12 x 3 x 3 x 1). These are NOT QAOA outcomes.
- Neither count represents actual QAOA experiment results.

## What was NOT done

- No prospective QAOA experiment was executed.
- No holdout data was accessed or opened.
- No historical results were modified.
- No PR #10 changes were made.
- No scientific decisions were invented.

## What the writer produces

The writer produces planned execution identity records: run IDs, attempt
identities, retry slots, noise lineage (N0 parent for N1/N2), and provenance.
Measured quality values, approximation ratios, and oracle data are absent.
Records are marked execution_status = "planned".

## Phase 3C.6 adapter compatibility

The writer's records align with Phase 3C.6 input contracts:
- Graph IDs G0101..G0130 match the prospective graph manifest.
- Seeds 1000/1001/1002 match the seed manifest and REPLICATE_INDEX mapping.
- Noise conditions N0/N1/N2 with N0 as parent.
- Config IDs from src/configurations.py (12 configs).
- No forbidden outcome columns present.