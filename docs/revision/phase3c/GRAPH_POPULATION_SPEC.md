# Phase 3C — Prospective Graph Population Specification

Status: **PROPOSED**. Not frozen. Do not treat any part of this document as
approved until the sign-off block in `PHASE3C_JOINT_PROTOCOL.md` is complete.

Scope: this document defines the 30 prospective graphs only. It does not
define or contain QAOA outcomes. No QAOA execution was performed for Phase 3C.

Source revision: `b89cc98` (branch `revision/nqcomp-2027`).
Frozen baseline: `44c26ad`. The baseline 100-graph population is immutable.

---

## 1. Why the population changes

The submitted experiment uses 100 graphs, G0001–G0100, with two families and
five sizes: Erdős–Rényi (ER) with p = 0.35, and random-regular (RR) with
degree 4. Two graphs are drawn per family–size cell, ten per cell across the
population, and fifty per family.

The revision needs graphs that were **never used** for any submitted result, so
that a prospective confirmation is possible. It also needs a mild distribution
shift, so that the selector is tested outside the exact generator settings it
was fitted on. A third graph family would add a generator, a feasibility
question and a feature-extraction question at the same time, so it is not
proposed here.

## 2. Proposed composition — 20 familiar + 10 shifted

| Split | Family | 10 | 12 | 15 | 18 | 20 | Total |
|---|---|---:|---:|---:|---:|---:|---:|
| familiar | erdos_renyi (p = 0.35) | 2 | 2 | 2 | 2 | 2 | 10 |
| familiar | random_regular (d = 4) | 2 | 2 | 2 | 2 | 2 | 10 |
| shifted | erdos_renyi (p = 0.50) | 1 | 1 | 1 | 1 | 1 | 5 |
| shifted | random_regular (d = 6) | 1 | 1 | 1 | 1 | 1 | 5 |
| **total** | | 6 | 6 | 6 | 6 | 6 | **30** |

Arithmetic checks:

- familiar = 2 families × 5 sizes × 2 = 20.
- shifted = 2 families × 5 sizes × 1 = 10.
- total = 30.
- every size has 6 graphs; every family has 15.

The 20 familiar graphs are **new instances**, not reuses of G0001–G0100. They
share the original generator settings, and nothing else. They test whether the
frozen selector generalises to unseen graphs from the known distribution. The 10 shifted graphs test a controlled change of density. This is a denser-settings stress test, not a broad distribution-shift generalisation claim.

Shifted settings are one-sided on purpose. ER p is raised from 0.35 to 0.50 and
RR degree from 4 to 6. Both changes make graphs denser, which raises the edge
count and the two-qubit gate count. An alternative two-sided shift
(p = 0.20 and d = 3) is recorded as an OPEN option in `DECISION_REGISTER.md`.
The choice must be made before the outcomes are generated, not after.

Valid degree values: `n × d` must be even. All five sizes with d = 6 satisfy
this (10×6 = 60, 12×6 = 72, 15×6 = 90, 18×6 = 108, 20×6 = 120). Degree 6 is
below every node count, so the generator is valid.

## 3. Graph IDs

| IDs | Meaning |
|---|---|
| G0101–G0110 | familiar ER, sizes 10, 10, 12, 12, 15, 15, 18, 18, 20, 20 |
| G0111–G0120 | familiar RR, same size order |
| G0121–G0125 | shifted ER, sizes 10, 12, 15, 18, 20 |
| G0126–G0130 | shifted RR, sizes 10, 12, 15, 18, 20 |

IDs continue the historical series and never reuse G0001–G0100. The `graph_id`
is a label only. It must never be used as a feature.

## 4. Manifest schema

The frozen manifest is `graphs/prospective_graph_manifest.csv`. The
machine-readable schema is `schemas/graph_manifest.schema.json`.

Required fields, one row per graph:

| Field | Type | Description |
|---|---|---|
| `graph_id` | string | `G0101`–`G0130`, unique |
| `split` | string | `familiar` or `shifted` |
| `family` | string | `erdos_renyi` or `random_regular` |
| `num_nodes` | integer | 10, 12, 15, 18, 20 |
| `num_edges` | integer | derived from the edge list |
| `probability` | number or null | 0.35 (familiar ER), 0.50 (shifted ER), null for RR |
| `degree` | integer or null | 4 (familiar RR), 6 (shifted RR), null for ER |
| `graph_seed` | integer | generation seed, from block 30000 |
| `generator` | string | `nqcomp2027.generate_graph` |
| `generator_version` | string | `networkx-<version>` |
| `hash_scheme` | string | `nqcomp2027-maxcut-graph-v1` |
| `graph_hash` | string | 64 hex characters, unique |
| `edge_list` | string | `u-v;u-v;...`, ascending, 0-based nodes |
| `is_connected` | boolean | must be true |
| `duplicate_edges` | integer | must be 0 |
| `degree_min`, `degree_max`, `degree_mean` | number | structural summary |
| `density` | number | `2m / (n(n-1))` |
| `population_version` | string | `phase3c-prospective-30-v1` |
| `manifest_status` | string | `PROPOSED` until sign-off |

The edge list is authoritative. The generation seed is provenance only. A graph
must be reproducible from `(family, num_nodes, settings, graph_seed)`, and the
edge list must match that reconstruction. If the two ever disagree, the
manifest is invalid; do not "fix" it by regenerating.

## 5. Graph hash

```
graph_hash = sha256("nqcomp2027-maxcut-graph-v1|n=<n>|edges=<edge_list>")
```

Properties:

- It hashes structure only. Family, seed, split and file line endings do not
  change it.
- Node labels are 0-based and sorted. Edges are sorted by `(u, v)` with
  `u < v`. Duplicate edges are not allowed.
- Two graphs with the same `graph_hash` are the same graph, whatever their ID.
- The hash is independent of the Python and networkx versions. Those versions
  are recorded separately in `generator_version`.

## 6. Generation seed rule

Graph seeds are separate from QAOA run seeds. The historical graph block is
10000–10099. The prospective block starts at 30000, which cannot collide with
either the graph block or the historical QAOA seeds 1000, 1001 and 20000–20004.

Rule, applied in ID order:

1. Start at `30000 + offset`, where `offset` is the number of the graph in the
   manifest (G0101 has offset 0).
2. Generate the graph with the declared family, size and settings.
3. Accept the seed only if the graph is connected and its `graph_hash` is new
   with respect to G0001–G0100 and to all earlier rows of this manifest.
4. Otherwise try the next integer seed. Stop after 1000 tries and fail loudly.

The used seed is written into the manifest, so the rule is replayable even when
a seed is skipped. The generator implements this rule and reports any skip.

## 7. Required validation (all must pass before the manifest is frozen)

1. Row count is exactly 30.
2. `graph_id` values are exactly G0101–G0130, no gaps, no duplicates.
3. `split` counts are exactly 20 familiar and 10 shifted.
4. Each family–size–split cell has the agreed count (2 familiar, 1 shifted).
5. `num_nodes` is one of 10, 12, 15, 18, 20.
6. ER graphs: `probability` is the declared value and `degree` is null.
7. RR graphs: every degree equals the declared degree; `probability` is null.
8. Every graph is connected.
9. `num_edges` equals the length of the parsed edge list.
10. Every edge has `0 <= u < v < n` and appears once.
11. `graph_hash` is unique inside the manifest and differs from all 100
    historical graph hashes.
12. Reconstructing each graph from its seed reproduces its edge list exactly.
13. The manifest file hash in `graphs/prospective_graph_manifest.sha256`
    matches the file.

Check 12 needs the exact networkx version used for generation. If the version
changes, the manifest stays authoritative and the reconstruction is reported as
a version mismatch, not silently regenerated.

## 8. Feature extraction requirements

The current extractor is not acceptable for this population. Two problems:

- `src/ml_selector.build_enhanced_graph_features` reconstructs each graph from
  its manifest seed with p = 0.35 and d = 4. On a shifted graph this returns a
  different graph, not the graph that was executed.
- `scripts/run_experiment.py` falls back to `probability = 0.35` and
  `degree = 3` when the manifest column is absent. These defaults hide errors.

Frozen requirement: feature extraction must consume the **actual edge list**
from the frozen manifest. It must not reconstruct from generator parameters.

Required behaviour:

1. Read `edge_list` (or a validated adjacency file) and build the graph.
2. Recompute `num_edges`, degrees, density and triangle count from that graph.
3. Assert that the recomputed `graph_hash` equals the manifest hash. Abort on
   mismatch.
4. The declared `family` from the validated manifest is authoritative. Do not
   infer the ER/RR generator label from structural features; the structural
   descriptors are generator-agnostic and may not be used to relabel a graph.
5. The shifted category is a separate declared field (`split`), not an inferred
   family. Its encoding is frozen before the holdout is opened. Prefer omitting
   any shifted indicator from predictive features; if one is retained it must be
   exactly 0 in both training and prediction. The familiar/shifted classification
   is kept separately for reporting and subgroup analysis. The unknown-family rule
   in PR #10 (zero family indicators, structural features active) is the basis
   for this.
6. Do not add `graph_seed` as a predictive feature. It is provenance.
7. Do not use the exact optimum, QAOA outcomes, runtime or any post-execution
   value.

Feature list for the prospective run (frozen candidate set, all pre-execution):

`num_nodes, num_edges, density, average_degree, degree_std, min_degree,
max_degree, triangle_count` and the extended structural block already used by
the frozen selector (clustering, transitivity, connectivity, spectral radius).

The exact ordered list and its code hash must be recorded in the holdout record
before outcomes are generated. Any change after that point is a protocol
change.

## 9. Duplicate and cross-population check

The generator hashes all 100 historical graphs (reconstructing them from
`data/graphs/master_graph_manifest.csv`, read-only) and rejects any prospective
graph with a known hash. It also rejects duplicates inside the prospective set.

This check is structural. Two different seeds can produce the same graph, and
the edge count alone cannot reveal it. A manifest that fails this check is not
valid, even if the IDs look right.

## 10. Status and open items

| Item | Status |
|---|---|
| 30-graph composition (20 + 10) | PROPOSED |
| One-sided shifted settings (p = 0.50, d = 6) | PROPOSED |
| Graph IDs G0101–G0130 | PROPOSED |
| Graph-seed block 30000 | PROPOSED |
| Hash scheme v1 | PROPOSED |
| Connectivity and duplicate rejection | PROPOSED |
| Third graph family | OPEN — not proposed |
| Two-sided shift option | OPEN — rejected by default |

No part of this population may be described as approved, frozen or used until
the joint sign-off is recorded.
