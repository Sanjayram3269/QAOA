# Measured QAOA revision experiment (independent work area)

This directory does not change the submitted experiment or the prospective
holdout. `outputs/design.json` records a predeclared 30-graph subset of the
historical graph population (five per family and size at 10, 12, and 15
vertices). These graphs are **not** a newly unseen holdout. The outcomes in
`outputs/measured_runs.jsonl` are freshly executed Qiskit Aer simulations,
not generated example values.

The 12 registered depth/optimizer/shot configurations are run for each graph,
noise condition N0/N1/N2, and base seed 1000/1001/1002. N1 and N2 each run
their own optimization; neither borrows N0 angles. A SHA-256-derived simulator
seed distinguishes logical cells. The per-run cap is 20,480 total executed
shots including optimizer evaluations and final sampling: at most 80 circuits
at 256 shots or 40 at 512 shots. The record also captures circuit depth,
two-qubit gate count, optimizer evaluations, and measured simulator runtime.
This is a simulator study, not evidence of hardware performance.

The full matrix is complete. To independently regenerate the analysis, run
from this work-area root with the recorded dependencies installed:

```sh
python3 real_revision/analyze_measured.py
```

The frozen runner is `real_revision/run_noise_aware.py`. Do not rerun physical
cells now that all 3,240 are recorded. Its completed-key skip behavior was
used during recovery; the optional `--max-nodes 10` flag was only an
operational scheduling filter. The analysis rejects duplicates, failures,
budget overruns and incomplete seed matrices. Its outputs are under
`measured_analysis/`.

Install `qaoa-revision/requirements.txt` plus the measured environment
versions recorded in the final provenance manifest. The frozen source files
and original graph manifest must remain unchanged for exact reproduction.

The 100-graph historical grouped-CV result in `historical_cv/` uses the
existing two-seed, N0-angle-reuse labels. It is a separate retrospective
robustness analysis, not the new noise-aware experiment. Its case-level
decisions are private. It must not be pooled with the new labels or presented
as independent prospective validation.

Do not present this historical-graph analysis as independent prospective
confirmation. `measured_analysis/audit.json` records complete graphs and the
SHA-256 of the raw input snapshot.
