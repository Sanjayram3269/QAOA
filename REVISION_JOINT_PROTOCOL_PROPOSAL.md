# NQComp 2027 major revision: protocol proposal for joint sign-off

**Status: proposal, not a frozen protocol.** Sanjay and Neha should agree on the
items marked *decision required* before a prospective outcome is inspected or
a final ML model is fitted. PR #10 remains a draft; no merge or new ranking
result is authorized by this document. The existing 5-fold × 3-repeat run is
retrospective robustness evidence only.

## 1. Prospective holdout and freeze boundary

Sanjay's proposal of 30 entirely new graphs is sensible. Recommend 20 from
the original two families and five sizes (two per family–size cell), and 10
with predeclared shifted generation settings **within those two families**.
This tests a shift without adding an unsupported third generator at the same
time. If a third family is scientifically important, include it only after the
generator, feature extraction, and feasibility are implemented and frozen.

Before running QAOA on the new graphs, record graph IDs, family, size,
generator parameters, graph-generation seed, edge-list/adjacency checksum,
split label (20 familiar/10 shifted), and a manifest hash. Before anyone opens
their QAOA outcomes, lock the candidate registry, feature code, trained
selector and baseline definitions, evaluation script, metrics, statistical
analysis, and cost formula. No selection or refit may use holdout outcomes.
The 30 graphs supply 30 independent graph units and 180
graph × noise × budget decision cases; the 180 are not independent samples.

**Critical handoff dependency:** `build_enhanced_graph_features` currently
reconstructs every ER graph with probability 0.35 and every regular graph with
degree 4. It also supports only these two families. This is invalid for
shifted settings or a new family, even if some edge counts happen to match.
Sanjay should hand over the actual new edge lists or a complete graph manifest
with generator parameters and checksums. Neha will adapt feature extraction
and verify one feature vector per graph against that manifest, using only
pre-execution graph information. A shifted-family category unknown during
training must be handled by a frozen encoding rule, not by inspecting its
outcomes. *Decision required:* exact shifted settings/family and the graph
representation/handoff format.

## 2. Seed expansion and workload

Sanjay owns QAOA run seeds 1002–1005, parameter-initialization/RNG audit,
raw validation and seed manifest; graph-generation seeds remain separate.
Neha will aggregate labels by the prespecified mean over valid independent
QAOA seeds, retain per-seed outcomes, and evaluate seed sensitivity after the
handoff. The seed manifest must say which RNG controls initialization,
optimizer and simulator, and whether N1/N2 reuse N0 angles at the same seed.

Full six-seed coverage for the old 100 and new 30 graphs implies
130 × 12 × 3 × 6 = **28,080 raw graph/configuration/noise/seed rows**:
7,200 existing, 14,400 additional old-graph rows and 6,480 new-graph rows.
This is 20,880 new rows and may be expensive; the count is a planning
calculation, not a claim about completed runs or wall-clock time. If full
coverage is infeasible, agree on a smaller *fixed* design before looking at
results, publish coverage and use any incomplete subset only as a labelled
sensitivity study. *Decision required:* actual compute ceiling and six-seed
coverage for the old 100 versus the new 30.

## 3. Proposed pairwise learning-to-rank baseline — do not implement yet

Recommend a simple, auditable **pairwise logistic utility model** rather than
a complex ranking library. One training context is `(graph, noise)` with 12
candidate configurations. For each unordered candidate pair `(a, b)`, compare
its mean expected approximation ratios over training QAOA seeds. Exclude
exact ties, use label 1 if `a` wins and 0 otherwise, and add the reverse
feature difference with the complementary label so arbitrary config-ID
ordering cannot drive the classifier. Every pair, including its reverse, stays
with its source graph in the same training fold. Do not count pairs as
independent graphs when calculating uncertainty.

Encode each candidate **before execution** with its configuration ID, depth,
optimizer, shots and known noise condition; interact configuration descriptors
with graph structural features **and** noise-condition indicators so the
model can actually change rankings by graph and noise. Standardize numerical
graph features on training graphs only, fit
categorical encoders on training data with a prespecified unknown-category
rule, and construct pair differences of the resulting vectors. Without the
interactions, graph-only features cancel out of a linear pair difference and
the baseline cannot be graph-aware. Use L2 logistic regression with fixed
`C=1`, deterministic settings and a fixed iteration cap; do not tune it on
outer-fold or prospective-holdout outcomes.

At inference, compute a learned utility for each of the 12 candidates using
only graph/context/configuration descriptors. Choose highest utility among
configurations feasible under B256 or B512, breaking exact ties by lowest
configuration ID. The quality target and feasible oracle are used only to
score that choice afterward. Training uses old graphs only; prospective graph
outcomes are never features or training labels.

**Scale:** 12 choose 2 = 66 unordered pairs per graph/noise context.
With 80 training graphs in one 5-fold outer split, 3 noise conditions and
reverse-pair augmentation, up to 80 × 3 × 66 × 2 = **31,680 labelled pair
rows per fit**. Fifteen retrospective fits imply up to 475,200 pair-row
presentations, not 475,200 independent observations. Final fit on all 100 old
graphs uses up to 39,600 pair rows; the 30-graph holdout needs only 1,080
candidate utility scores before budget filtering. Exact ties reduce training
counts. Sparse encoding and per-fold pair generation should keep memory
manageable; actual laptop runtime needs a small dry run and should be logged.
This baseline is feasible in principle but adds one new model and QA burden.
If it exceeds the agreed runtime cap or behaves unstably across seeds, report
that transparently rather than replacing it with a tuned winner.

*Decision required:* approve this pairwise specification and a runtime cap
before any ranking code or result is added to PR #10.

## 4. Final ML evaluation and resource comparison

Keep fixed, family/size rule, five-neighbour and original ExtraTrees protocols
unchanged; add the pairwise model only if the above design is approved.
The retrospective 100-graph repeated folds remain separately labelled,
including the competitive rule/nearest results. After the six-seed old-graph
dataset is complete and the protocol is locked, fit final policies on old
graphs only, then open the 30-graph holdout once for all methods. If old labels
change from two to six seeds, any new retrospective analysis is another
exploratory version, not a replacement for the already observed run.

Prespecify primary reporting as mean selected quality and feasible-oracle
regret on 30 graphs; compare ExtraTrees with the **nearest-neighbour baseline**
as the strongest current retrospective challenger, while also reporting
fixed, rule, and pairwise (if implemented). Report paired quality differences
and descriptive graph-bootstrap intervals by resampling 30 graph IDs (not
180 cases or all pair rows). Show familiar-setting and shifted-setting
subgroups as descriptive analyses with their actual graph counts. Preserve
negative or null differences. Report seed-specific selector quality and
label/choice stability with six seeds, not just a pooled mean.

Sanjay provides a validated cost ledger with objective evaluations, circuit
executions, shots per circuit, final sampling, depth and two-qubit gate counts,
plus clear units, provenance and the N0/N1/N2 optimization distinction. Neha
will join it by graph/configuration/noise/seed and compare realized quality
against total measured shots and a separately labelled gate-weighted proxy.
B256/B512 remain *per-circuit feasibility limits*; they must not be renamed
total-execution budgets. No cost-aware selector is implied by an ex-post
quality–cost plot. *Decision required:* cost formula, allocation of shared
N0 optimization cost to noisy resampling, and whether costs are per seed or
aggregated before method comparison.

## 5. Required handoff and next actions

1. **Joint sign-off:** agree in writing on shifted settings, the 30 frozen
   graph IDs/manifest, full or reduced six-seed coverage, graph edge-list
   format, cost formula, pairwise model/runtime cap, and the holdout-opening
   rule. Record a commit/hash and do not revise these after viewing outcomes.
2. **Sanjay:** generate and validate the new data and cost ledger in his
   separate revision branch; keep QAOA raw files and the submitted snapshot
   immutable. Provide completeness, duplicate-key and seed-provenance checks.
3. **Neha:** only after sign-off, implement the approved ranking baseline and
   generalized graph-feature ingestion on PR #10; test fold isolation,
   training-only transformations, unknown-family behavior, budget feasibility
   and joins. Run a dry run on old data, report runtime, then freeze ML code.
4. **Both:** reconcile branch histories and hashes before merging anything.
   PR #10 currently targets `experiment/config-id-ablation`, while Sanjay's
   `revision/nqcomp-2027` is reported to be local. Do not assume his local
   branch or a prospective dataset is already available on GitHub.

This proposal does not claim new experimental data, ranking results or
cost-aware results exist yet.
