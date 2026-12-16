# Completed measured noise-aware QAOA revision experiment

This is an independent, retrospective simulator study on 30 graph IDs drawn
from previously studied graph families. It is **not** the separate, sealed
Phase 3C prospective holdout, and it does not replace the submitted paper's
historical results. No values below are simulated placeholders.

## Design and execution

The frozen design comprises 30 graphs (five Erdős–Rényi and five
random-regular graphs at each of 10, 12, and 15 vertices), configurations
C01–C12, conditions N0/N1/N2, and seeds 1000–1002: **3,240 distinct logical
cells**. Every cell was executed successfully in Qiskit Aer; the raw JSONL
contains exactly one record per design key and no out-of-design key. N1 and
N2 were optimized under their respective noise models rather than reusing
N0 angles. There were no outcome-based retries. A SHA-256-derived simulator
seed separates logical cells.

The per-run cap was 20,480 *total executed shots*, including optimization and
final sampling (at most 80 circuits at 256 shots or 40 at 512 shots). The
ledger records optimizer evaluations, circuit executions, shots, circuit
depth, two-qubit gate count, and simulator runtime. All 3,240 cells satisfy
the cap and internal cost identities. These are controlled simulator costs,
not hardware resource or wall-clock estimates for a quantum device.

## Grouped selector evaluation

Three-seed mean quality was computed for each graph/configuration/noise cell.
Five graph-grouped folds repeated three times (split seed 2027) each held out
six *entire* graphs, with zero graph overlap. All methods used only their
fold's training graphs for fitting or selecting a fixed configuration. The
five methods were train-only fixed, family/size rule, five-neighbour,
500-tree Extra Trees, and within-graph pairwise logistic ranking (fixed C=1).
There was no outer-fold tuning. Each graph was held out once per repeat;
the 15 fold means are not 15 independent replications.

| Method | Mean selected quality | Mean regret | Mean selected-run shots |
| --- | ---: | ---: | ---: |
| Fixed | 0.730082 | 0.034895 | 15,015 |
| Rule | 0.731060 | 0.033917 | 16,257 |
| Five-neighbour | 0.730861 | 0.034116 | 15,045 |
| Extra Trees | 0.731730 | 0.033247 | 15,631 |
| Pairwise logistic | 0.730262 | 0.034715 | 14,836 |

Extra Trees exceeded fixed by 0.001648 in graph-paired mean selected quality.
Its descriptive graph-bootstrap 95% interval was [−0.002984, 0.006533].
The differences versus rule and nearest were +0.000670 and +0.000869,
respectively; both descriptive intervals also crossed zero. Pairwise logistic
did not outperform the simpler baselines. No superiority claim is supported.
Selected-run costs omit offline generation of the training corpus. Cost and
seed-sensitivity outputs are retained as machine-readable tables.

## Scope and interpretation

This complete matrix provides a measured noise-aware comparison and repeated
graph-grouped robustness analysis. The 30 graphs come from the original
historical population; they are not a fresh unseen holdout. Repeated use of
previously studied graph IDs and exploratory methodology means intervals are
descriptive, not a prospective confirmatory test. Results must not be pooled
with the original two-seed, N0-angle-reuse 100-graph analysis or the separate
Phase 3C holdout. Any paper revision should explicitly preserve those
distinctions and report the modest observed differences.

## Integrity and reproducibility

- Raw records: `outputs/measured_runs.jsonl` (SHA-256
  `0bec439fd5751a7f2ea90c5eaf174c962bc1357f1a58cfa3b5a98b2b242afcb7`).
- Frozen design: `outputs/design.json` (SHA-256
  `08713edf6ad9260c4f073be1a1f76823ed9251e608f53fc7b891cc31bb4ec930`).
- Source hashes are in the design. QAOA repository source baseline:
  `c09c5deceae4967a5915b6602148135d8ee58c6c`;
  grouped-ML source baseline: `f0deeacdbb68f398514b518881b5cc4d5b10e35c`.
- `measured_analysis/audit.json` states 30 complete graphs, 3,240 cells,
  zero incomplete graphs, and the input hashes. Independent fold audit
  confirmed 3 repeats × 5 folds, exactly six test graphs and 24 train graphs
  per fold, and no train/test graph overlap.
- Test suites passed: grouped-ML 30/30; QAOA repository 21/21. The
  private `historical_cv/case_decisions.csv` is excluded from public handoffs.

Run `python3 real_revision/analyze_measured.py` from the work-area root to
regenerate the analysis tables. See `README.md` for the full instructions.
