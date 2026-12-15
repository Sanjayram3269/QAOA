# Phase 3C Prospective Holdout Incident Forensic Audit

Date: 2026-12-15  
Scope: Incident involving `test_real_evaluation_interface_no_allowed_seeds`  
Authorization status: **NO-GO. Holdout remains closed.**  
Audit mode: Existing evidence only. No test rerun. No prospective execution. No output modification. No commit. No quality values displayed.

## 1. Incident description

Neha raised a potential holdout incident involving the test
`test_real_evaluation_interface_no_allowed_seeds`.

The test file `tests/test_real_evaluation_interface.py` was introduced in commit
`2cda5c05f148f5b7f278eeabda5c555a1386c346` (`fix: correct noisy evaluation
interface and propagate programming errors`). The test:

- reads the first row of `docs/revision/phase3c/graphs/prospective_graph_manifest.csv`
  (G0101);
- sets `CONFIG_IDS = ["C01"]` and `SEEDS = [1000]`;
- sets `NQCOMP_PROSPECTIVE_EXECUTION_AUTHORIZED=1`;
- calls `run_prospective(..., dry_run=False, ...)`;
- wraps `src.prospective_runner.evaluate_graph` and
  `src.prospective_runner.evaluate_noisy_graph` and calls the real
  `evaluate_graph` and `evaluate_noisy_graph` functions;
- does not mock the QAOA simulator;
- reads `attempts.csv` and `execution_ledger.csv`.

Finding: the test was **executed and invoked the real QAOA simulator**, twice.
Both runs left `tmp_path` artifacts under the local Windows temporary directory.
The runs used final commit `a349f15b5af3a8b8d61763624be6e1d6618a7ef7`.

## 2. Evidence inventory and hashes

### 2.1 Key repository, cache, transcript, and package evidence

| Evidence | Size (bytes) | Local mtime (+05:30) | SHA-256 |
|---|---:|---|---|
| `C:\Users\SANJAYRAM\QAOA-revision-2027\tests\test_real_evaluation_interface.py` | 5463 | 2026-12-15 08:34:33.712 | `f51a950cf331cc77ce7c0b9e7722e11e7df8ec7e8f648351f7eacbee80aeb939` |
| `C:\Users\SANJAYRAM\QAOA-revision-2027\docs\revision\phase3c\FULL_PYTEST_TRANSCRIPT.txt` | 2001 | 2026-12-15 00:00:05.059 | `dcba5bfacb3ca4266c3c3a86cb521750ba6fcacae3424e01d58d68cd53ee0523` |
| `C:\Users\SANJAYRAM\QAOA-revision-2027\.pytest_cache\v\cache\nodeids` | 11263 | 2026-12-15 08:48:03.930 | `e95993b51dd8770a0d9326f6047f9b8cd2c303b6238c6e9cd413eacf548d2deb` |
| `C:\Users\SANJAYRAM\QAOA-revision-2027\.pytest_cache\v\cache\lastfailed` | 2 | 2026-12-15 08:35:10.964 | `44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a` |
| `C:\Users\SANJAYRAM\NQComp_Phase3C_Final_Review_Package_v3\transcripts\FULL_PYTEST_TRANSCRIPT_V3.txt` | 2082 | 2026-12-15 08:57:58.606 | `1775501cdddae398d48420f15f68a27b7e789252e150447b762883811ec721a7` |
| `C:\Users\SANJAYRAM\NQComp_Phase3C_Final_Review_Package_v3\transcripts\INTERFACE_AND_RETRY_TRANSCRIPT.txt` | 113 | 2026-12-15 08:57:58.609 | `25e291f9f881575796db3b27dbccf34ced7d38ba3928947a3bd43f2dab4f086b` |
| `C:\Users\SANJAYRAM\NQComp_Phase3C_Final_Review_Package_v3\transcripts\ADAPTER_TRANSCRIPT.txt` | 101 | 2026-12-15 08:57:58.614 | `407173069c86ccf0a8c1dc5967bbeeece74be9abb9a8eac46c15e367d08298b5` |
| `C:\Users\SANJAYRAM\AppData\Local\Temp\full_pytest.txt` | 2001 | 2026-12-15 00:00:02.214 | `dcba5bfacb3ca4266c3c3a86cb521750ba6fcacae3424e01d58d68cd53ee0523` |
| `C:\Users\SANJAYRAM\NQComp_Phase3C_Final_Review_Package_v3.zip` | 38850463 | 2026-12-15 08:58:15.241 | `99502a22526cb1b7e14cfc9b016a4396039fc2b86dfcabb5aa85bf6295115bb1` |

The test source is tracked at HEAD `a349f15` and matches the copy in the v3
package (`f51a950cf331cc77ce7c0b9e7722e11e7df8ec7e8f648351f7eacbee80aeb939`).

### 2.2 Incident test `tmp_path` outputs: `pytest-105`

Base directory:
`C:\Users\SANJAYRAM\AppData\Local\Temp\pytest-of-SANJAYRAM\pytest-105\test_real_evaluation_interface0`

| Artifact | Size (bytes) | Local mtime (+05:30) | SHA-256 |
|---|---:|---|---|
| `auth.txt` | 2 | 2026-12-15 08:50:17.662 | `a0f949497a74dde0c63a35cd9ab147012ffa007b019557ea5cecb9a243d0c5de` |
| `gm.csv` | 554 | 2026-12-15 08:50:17.662 | `b7338db3cf5239feb50d139a2c7230941fe86536ba911ee1a4cbaeddc44a22d5` |
| `out\attempts.csv` | 628 | 2026-12-15 08:50:20.411 | `e997a8c89ad688a56346f7e92d7e71e38c8dc25ffdbaeda7af036734d2276c1a` |
| `out\execution_ledger.csv` | 26116 | 2026-12-15 08:50:21.044 | `fa581e0948c2cd09d4def4cb3d0795d8d84eaaea7dcba429eb3312ac490e22aa` |
| `out\n0_raw_results.csv` | 709 | 2026-12-15 08:50:20.426 | `77871a9277d6603f9cb1d6295691831c889d474ac4001840f43dbd4ae09f87d6` |
| `out\execution_records.csv` | 36362 | 2026-12-15 08:50:20.970 | `70e4e491a5e90da2829d9f8a4db6fd21f4ac306d339215c157ed557d7b53b6ef` |
| `out\cost_ledger_skeleton.csv` | 10229 | 2026-12-15 08:50:20.974 | `30a392282603150c43c2ff1a8e886847dd4d54867fa26e114608aeadf94672e1` |
| `out\execution_manifest.json` | 3736 | 2026-12-15 08:50:21.468 | `95107692950dce7a1983f73c37da9cd2ba97204281d560cec54dae9dc5f53e9e` |
| `out\provenance_report.json` | 1012 | 2026-12-15 08:50:20.974 | `926adcc42cadcf16b1bfd1f2cff2adb0aab4d06be6a4478f5bfd8719ea8eadf6` |
| `out\graph_verification.json` | 197 | 2026-12-15 08:50:21.046 | `a07d340928438a9a0637afe6612b06577f0ff2cfc272ffaad908c006464dad39` |

### 2.3 Incident test `tmp_path` outputs: `pytest-107`

Base directory:
`C:\Users\SANJAYRAM\AppData\Local\Temp\pytest-of-SANJAYRAM\pytest-107\test_real_evaluation_interface0`

| Artifact | Size (bytes) | Local mtime (+05:30) | SHA-256 |
|---|---:|---|---|
| `auth.txt` | 2 | 2026-12-15 08:57:30.298 | `a0f949497a74dde0c63a35cd9ab147012ffa007b019557ea5cecb9a243d0c5de` |
| `gm.csv` | 554 | 2026-12-15 08:57:30.298 | `b7338db3cf5239feb50d139a2c7230941fe86536ba911ee1a4cbaeddc44a22d5` |
| `out\attempts.csv` | 628 | 2026-12-15 08:57:31.552 | `e997a8c89ad688a56346f7e92d7e71e38c8dc25ffdbaeda7af036734d2276c1a` |
| `out\execution_ledger.csv` | 26123 | 2026-12-15 08:57:31.975 | `0fb6c4367706e18712c99032cbe83c25cb5a491eeb3aec6f23171122dd028e95` |
| `out\n0_raw_results.csv` | 709 | 2026-12-15 08:57:31.553 | `fdad3e06dfd4b1c1655875e74f3e78ba3a4bf33d80a1ebeb88627f259ea0d150` |
| `out\execution_records.csv` | 36362 | 2026-12-15 08:57:31.927 | `2d79630347eb33cf332bd0fd859fa06fd30637a5e55703744a2c8d0852d108f6` |
| `out\cost_ledger_skeleton.csv` | 10229 | 2026-12-15 08:57:31.931 | `30a392282603150c43c2ff1a8e886847dd4d54867fa26e114608aeadf94672e1` |
| `out\execution_manifest.json` | 3736 | 2026-12-15 08:57:32.267 | `8535a1687d2bb8bdf5193583d5f1dc739cf81c6b194cc094c8f629c242e668be` |
| `out\provenance_report.json` | 1012 | 2026-12-15 08:57:31.933 | `926adcc42cadcf16b1bfd1f2cff2adb0aab4d06be6a4478f5bfd8719ea8eadf6` |
| `out\graph_verification.json` | 197 | 2026-12-15 08:57:31.975 | `a07d340928438a9a0637afe6612b06577f0ff2cfc272ffaad908c006464dad39` |

### 2.4 Separate pre-existing temp output: `tmp0x_shs1o`

Base directory:
`C:\Users\SANJAYRAM\AppData\Local\Temp\tmp0x_shs1o`

This run is separate from the incident test. It predates the test file by about
seven hours (created 01:47 local; test file mtime 08:34 local).

| Artifact | Size (bytes) | Local mtime (+05:30) | SHA-256 |
|---|---:|---|---|
| `auth.txt` | 2 | 2026-12-15 01:47:22.144 | `a0f949497a74dde0c63a35cd9ab147012ffa007b019557ea5cecb9a243d0c5de` |
| `gm.csv` | 554 | 2026-12-15 01:47:22.144 | `b7338db3cf5239feb50d139a2c7230941fe86536ba911ee1a4cbaeddc44a22d5` |
| `out\attempts.csv` | 15889 | 2026-12-15 01:47:31.716 | `e5f50ba7e1cce8ab20745504f1f0224a94954fb0907fc6ff1e21e0086e6ad5ef` |
| `out\execution_ledger.csv` | 543 | 2026-12-15 01:47:32.170 | `c7d4df11779e2222214b5e8a803098c7c021d50b2491bb620d83dcb374211864` |
| `out\n0_raw_results.csv` | 3308 | 2026-12-15 01:47:31.716 | `95d251bf5512dd403088dd6e77a59faa955d8251f1fc019bcb5e291183426bbb` |
| `out\execution_records.csv` | 36362 | 2026-12-15 01:47:32.123 | `87c09d94b2bcb376879dbd9d1873dc01a4315ff6b3db13fb93d3b0524e3fa943` |
| `out\cost_ledger_skeleton.csv` | 10229 | 2026-12-15 01:47:32.123 | `30a392282603150c43c2ff1a8e886847dd4d54867fa26e114608aeadf94672e1` |
| `out\execution_manifest.json` | 3596 | 2026-12-15 01:47:32.413 | `c5fcabf75665c2aa21169d29f97e048efe3b9b1ee5b44540040402ebca7ee833` |
| `out\provenance_report.json` | 1032 | 2026-12-15 01:47:32.123 | `24f62378b00171a7a69bc54275c491ebdc14c4259fb94016999602bfc9662e1d` |
| `out\graph_verification.json` | 197 | 2026-12-15 01:47:32.170 | `a07d340928438a9a0637afe6612b06577f0ff2cfc272ffaad908c006464dad39` |

All listed files are owned by `SANJAYRAM-VIVOB\SANJAYRAM`.

## 3. Execution determination

**Determination: the test executed and invoked the real QAOA simulator, twice.**

This is based on direct artifacts, not a test count:

- Pytest created `tmp_path` directories named after the test prefix:
  `pytest-105\test_real_evaluation_interface0` and
  `pytest-107\test_real_evaluation_interface0`. Pytest truncates the test name
  to 30 characters and adds an index; the test prefix is exactly 30 characters.
- Each directory contains `attempts.csv`, `execution_ledger.csv`,
  `n0_raw_results.csv`, and related runner outputs.
- Each `attempts.csv` contains three rows: G0101, C01, seed 1000, noise N0/N1/N2,
  attempt 1, all `success`.
- Each `execution_ledger.csv` contains 33 rows with `code_commit = a349f15...`,
  `backend_name = aer_simulator`, `device = CPU`, and measured optimizer/circuit/
  shot counts. N0 has 31 ledger rows with 930 optimizer evaluations, 961 circuit
  executions, and 246016 total shots. N1 and N2 each have one ledger row with one
  circuit execution and 256 shots.
- Each `n0_raw_results.csv` contains one N0 row with populated quantum-result
  fields.
- The `pytest_cache\v\cache\nodeids` file lists the test, and `lastfailed` is
  empty (`{}`). Collection alone is not used as proof; the `tmp_path` outputs
  establish execution.
- The test source wraps the real engine functions and does not mock the QAOA
  simulator. The N0 run is in statevector mode; N1/N2 use automatic method.
  Parent run IDs for N1/N2 point to the successful N0 run ID.

The test did not fail before QAOA invocation. All three cells in each run
succeeded, and no retry attempt was recorded.

## 4. Exact affected scope

### 4.1 Incident test scope (both runs)

| Field | Value |
|---|---|
| Graph ID | `G0101` |
| Graph metadata | `erdos_renyi`, 10 nodes, graph seed `30000`, split `familiar`, graph hash `9272b9e70d021c9276c409901ac43e3e626d6ae8063bf78e3f0b3c4467dad560` |
| Configuration ID | `C01` |
| Graph seed | `30000` |
| Run seed / QAOA seed | `1000` |
| Replicate index | `0` |
| Noise conditions | `N0`, `N1`, `N2` |
| Attempt number | `1` only |
| Retries | None recorded; all rows `run_status=success`, `success=1` |
| N0 run ID | `PEX-G0101-C01-N0-S1000-R0-A1` (parent empty) |
| N1 run ID | `PEX-G0101-C01-N1-S1000-R0-A1` (parent `PEX-G0101-C01-N0-S1000-R0-A1`) |
| N2 run ID | `PEX-G0101-C01-N2-S1000-R0-A1` (parent `PEX-G0101-C01-N0-S1000-R0-A1`) |
| Code commit | `a349f15b5af3a8b8d61763624be6e1d6618a7ef7` |
| Source tree hash | `aa938b44cf84ecdaa9a6c4e0b6635a0f501a06efaef518608d9e43342e01137d` |
| Backend | `aer_simulator`, statevector for N0, automatic for N1/N2, CPU |

Execution timestamps from the ledger (UTC; local = UTC+05:30):

| Run | N0 start–end | N1 start–end | N2 start–end |
|---|---|---|---|
| `pytest-105` (local 08:50) | 03:20:18.149666–03:20:19.174929 | 03:20:19.280550–03:20:19.806928 | 03:20:19.899606–03:20:20.357198 |
| `pytest-107` (local 08:57) | 03:27:30.530348–03:27:30.885754 | 03:27:30.946540–03:27:31.218384 | 03:27:31.265889–03:27:31.516036 |

### 4.2 Separate `tmp0x_shs1o` scope

| Field | Value |
|---|---|
| Graph ID | `G0101` (same graph seed `30000`) |
| Configuration IDs | `C01` through `C12` |
| Run seeds | `1000`, `1001`, `1002` |
| Noise conditions | `N0`, `N1`, `N2` |
| Attempt number | `1` only |
| Attempt rows | 108 (`1 graph x 12 configs x 3 seeds x 3 noises`), all `success` |
| Retries | None recorded |
| Run ID pattern | `PEX-G0101-Cxx-Ny-S{seed}-R{replicate}-A1` |
| N0 raw rows | 36 |
| Ledger rows | 0 (header only) |
| Code commit / tree | `2200fe2cb970ad2a1e5a3fb1c085a2490d9c9739`, dirty source tree `c6b12d7af9b9de153b65fb8da644890b4a0812fd6870705ae1e10751408d837b` |
| Manifest generated (UTC) | `2026-12-14T20:17:32.413808+00:00` (local 2026-12-15 01:47:32) |
| Backend | `aer_simulator`, CPU |

This run is not the incident test. It is recorded separately because it is a
prospective result output on the same graph G0101 and remains in the local
temporary directory.

## 5. Output and temporary-file locations

### 5.1 Incident test outputs

```text
C:\Users\SANJAYRAM\AppData\Local\Temp\pytest-of-SANJAYRAM\pytest-105\test_real_evaluation_interface0\
  auth.txt
  gm.csv
  out\attempts.csv
  out\execution_ledger.csv
  out\n0_raw_results.csv
  out\execution_records.csv
  out\cost_ledger_skeleton.csv
  out\execution_manifest.json
  out\provenance_report.json
  out\graph_verification.json

C:\Users\SANJAYRAM\AppData\Local\Temp\pytest-of-SANJAYRAM\pytest-107\test_real_evaluation_interface0\
  auth.txt
  gm.csv
  out\attempts.csv
  out\execution_ledger.csv
  out\n0_raw_results.csv
  out\execution_records.csv
  out\cost_ledger_skeleton.csv
  out\execution_manifest.json
  out\provenance_report.json
  out\graph_verification.json
```

Pytest temp root:
`C:\Users\SANJAYRAM\AppData\Local\Temp\pytest-of-SANJAYRAM`

`pytest-105` contains the 11 retry/resume test directories plus the 3
real-evaluation interface test directories (`test_programming_error_propaga0`,
`test_real_evaluation_interface0`, `test_technical_failure_status_0`).
`pytest-107` contains the larger full-suite temp tree. `pytest-103` and
`pytest-106` do not contain `test_real_evaluation_interface0`.

### 5.2 Separate temp outputs

```text
C:\Users\SANJAYRAM\AppData\Local\Temp\tmp0x_shs1o\
  auth.txt
  gm.csv
  out\attempts.csv
  out\execution_ledger.csv
  out\n0_raw_results.csv
  out\execution_records.csv
  out\cost_ledger_skeleton.csv
  out\execution_manifest.json
  out\provenance_report.json
  out\graph_verification.json
```

### 5.3 Transcripts and captured output

No per-test captured stdout/stderr files were found in the test temp
directories. Pytest transcripts contain progress dots and warnings only; no
quality values appear in them.

```text
C:\Users\SANJAYRAM\QAOA-revision-2027\docs\revision\phase3c\FULL_PYTEST_TRANSCRIPT.txt
C:\Users\SANJAYRAM\NQComp_Phase3C_Final_Review_Package_v3\transcripts\FULL_PYTEST_TRANSCRIPT_V3.txt
C:\Users\SANJAYRAM\NQComp_Phase3C_Final_Review_Package_v3\transcripts\INTERFACE_AND_RETRY_TRANSCRIPT.txt
C:\Users\SANJAYRAM\NQComp_Phase3C_Final_Review_Package_v3\transcripts\ADAPTER_TRANSCRIPT.txt
C:\Users\SANJAYRAM\AppData\Local\Temp\full_pytest.txt
```

### 5.4 Backup, recovery, CI, repository, and package locations

- Backup/recovery files near the incident outputs: none found (no `.sha256`,
  `*backup*`, `.bak`, or `.tmp` files in the three output directories).
- Repository output directory: no `outputs\` or `outputs\prospective_execution`
  directory was found under `C:\Users\SANJAYRAM\QAOA-revision-2027`.
- Git-tracked output files: none. `git ls-files` contains no `attempts.csv`,
  `execution_ledger.csv`, `n0_raw`, `tmp0x`, or `pytest-of` path.
- v3 ZIP: 334 entries. It contains the test and transcripts but no
  `attempts.csv`, `execution_ledger.csv`, or `n0_raw_results.csv`.
- v3 bundle: `NQComp_Phase3C_Final_Review_Package_v3.bundle` has one head,
  `a349f15b5af3a8b8d61763624be6e1d6618a7ef7` on
  `refs/heads/feature/phase3c8-cell-specific-retry`. No temp outputs are in Git
  history.
- CI files/logs: workflow file
  `C:\Users\SANJAYRAM\QAOA-revision-2027\.github\workflows\tests.yml` exists;
  no CI logs or artifacts were found locally.

## 6. Quality-value access determination (no values disclosed)

| Question | Finding |
|---|---|
| Generated? | Yes. Each incident test run generated 3 successful `attempts.csv` rows with non-empty `expected_approximation_ratio`, and 1 `n0_raw_results.csv` row with populated `expected_approximation_ratio`, `best_sampled_approximation_ratio`, `expected_cut`, `best_sampled_cut`, `exact_optimum`, and `optimal_parameters`. The separate `tmp0x_shs1o` run generated 108 populated attempts and 36 populated N0 raw rows. |
| Accessed? | Yes, by the runner and test process. `run_prospective` copied the quality column from raw results into `attempts.csv`; `validate_attempts` coerced the quality column to numeric and checked that successful rows are not NaN. The test read the full `attempts.csv` into a pandas DataFrame and passed it to `validate_attempts`. |
| Displayed? | No evidence of display in audited transcripts, reports, or terminal logs. Transcripts contain dots and warnings only; no quality values, DataFrame output, or assertion failure output was found. |
| Exported? | Written to local temporary CSV files only. Not present in Git, the v3 bundle, or the v3 ZIP. The separate `tmp0x_shs1o` CSVs also remain local temp files. |
| Consumed by downstream analysis? | No Stage 2 resolution, aggregation, or downstream analysis outputs were found in the incident test temp directories. The test stops after schema validation. No analysis output was found for `tmp0x_shs1o`. Whether anyone manually opened or copied the CSVs outside the audited commands is unknown. |

## 7. Access and disclosure findings

### 7.1 Local execution identity

- Windows account: `SANJAYRAM-VIVOB\SANJAYRAM` (command `whoami` returned
  `SANJAYRAM`; profile is `C:\Users\SANJAYRAM`).
- Owner of repository test, pytest temp outputs, and `tmp0x_shs1o` outputs:
  `SANJAYRAM-VIVOB\SANJAYRAM`.
- Git author for commits `2cda5c0` and `a349f15`: `Sanjayram
  <sansh3269@gmail.com>`.
- PowerShell history and `.bash_history` contain no matching `pytest`,
  `prospective`, `G0101`, `test_real`, or `run_prospective` command entries for
  these runs. The exact parent process/command line is not recorded in the
  available evidence.
- Confirmed: the files were created and owned by the local account. The exact
  launching process is unknown.

### 7.2 CI

- `.github/workflows/tests.yml` runs `python -m pytest -q` on pushes to
  `main`, `feature/**`, `fix/**`, and on pull requests.
- The local branch `feature/phase3c8-cell-specific-retry` has no upstream
  tracking branch. Local remote refs do not contain `a349f15` or `2cda5c0`.
- No CI logs, artifacts, or workflow run records were found locally.
- Finding: local execution is confirmed; CI execution is not established by
  available evidence. GitHub server-side state was not queried.

### 7.3 Commit, package, archive, and sharing status

- The incident test source is committed and is in the v3 ZIP.
- Temporary outcome files are **not** committed, **not** in the v3 bundle, and
  **not** in the v3 ZIP.
- The local temporary directories are accessible to the local user account and
  local administrators. Whether files were copied, synced, or shared externally
  is unknown.
- The v3 package and bundle disclose the test implementation and transcript
  summaries, but no prospective quality values were found in them.

## 8. Timeline

All times are local `+05:30` unless stated otherwise.

| Time | Event |
|---|---|
| 2026-12-15 00:00:02–00:00:05 | Old 121-pass transcript written to `AppData\Local\Temp\full_pytest.txt` and repository `docs\revision\phase3c\FULL_PYTEST_TRANSCRIPT.txt`. |
| 2026-12-15 01:47:22–01:47:32 | Separate `tmp0x_shs1o` run at dirty commit `2200fe2`: G0101, C01–C12, seeds 1000–1002, N0–N2, 108 successful attempts; ledger header only. |
| 2026-12-15 08:34:33 | `tests\test_real_evaluation_interface.py` mtime. Pytest bytecode created 08:34:39. |
| 2026-12-15 08:48:03 | `.pytest_cache\v\cache\nodeids` mtime. |
| 2026-12-15 08:48:12 | Commit `2cda5c0` adds evaluation fix and `test_real_evaluation_interface.py`. |
| 2026-12-15 08:48:52 | Commit `a349f15` updates reports to reference `2cda5c0`. |
| 2026-12-15 08:49:49–08:49:50 | Working-tree reports updated to reference `a349f15`; edits remain uncommitted. |
| 2026-12-15 08:50:17–08:50:21 | `pytest-105` test run creates incident outputs; simulator times 03:20:18–03:20:20 UTC. |
| 2026-12-15 08:57:30–08:57:32 | `pytest-107` full-suite run creates incident outputs; simulator times 03:27:30–03:27:31 UTC. |
| 2026-12-15 08:57:58 | Transcripts copied into v3 package folder. |
| 2026-12-15 08:58:02–08:58:15 | v3 bundle, package folder, `SHA256SUMS.txt`, and ZIP created. |

## 9. Transcript and report discrepancies

### 9.1 Outdated 121-pass transcript in v3 ZIP

The v3 ZIP contains an outdated transcript at:

`docs\revision\phase3c\FULL_PYTEST_TRANSCRIPT.txt`

It reports `121 passed, 10 warnings in 152.55s` and has SHA-256
`dcba5bfacb3ca4266c3c3a86cb521750ba6fcacae3424e01d58d68cd53ee0523`. The same
old transcript is still in the repository working tree and in
`AppData\Local\Temp\full_pytest.txt`.

The actual transcript corresponding to final HEAD
`a349f15b5af3a8b8d61763624be6e1d6618a7ef7` is:

`C:\Users\SANJAYRAM\NQComp_Phase3C_Final_Review_Package_v3\transcripts\FULL_PYTEST_TRANSCRIPT_V3.txt`

It reports `148 passed, 10 warnings in 283.81s` and has SHA-256
`1775501cdddae398d48420f15f68a27b7e789252e150447b762883811ec721a7`. It exists
in the package folder and ZIP, not in the repository working tree. Its timestamp
matches the `pytest-107` run window.

Additional mismatch: `EXECUTION_PREPARATION_REPORT.md` states `148 passed, 10
warnings, 0 failures (328.02s)`. The available final-HEAD transcript says
`283.81s`, not `328.02s`.

### 9.2 Reports referencing `2cda5c0`

The committed tree at `a349f15` contains reports that reference `2cda5c0`:

- `docs\revision\phase3c\EXECUTION_PREPARATION_REPORT.md` (lines 5, 33, 85);
- `docs\revision\phase3c\FREEZE_EVIDENCE_REGISTER.md` (line 5);
- `docs\revision\phase3c\PHASE3C_FINAL_TECHNICAL_CLOSURE_REPORT.md` (lines 5, 6);
- `docs\revision\phase3c\PROSPECTIVE_EXECUTION_RUNNER_REPORT.md` (lines 5, 66, 67).

The delivered working-tree and v3 package copies of those reports reference
`a349f15` because those edits were made after commit `a349f15` and remain
uncommitted. Therefore:

- the v3 bundle HEAD is `a349f15`, but its committed reports reference
  `2cda5c0`;
- the v3 ZIP contains working-tree reports that reference `a349f15`;
- the package documentation and the bundled Git history disagree about the
  report commit reference.

## 10. Unknowns and evidence gaps

- The exact command line and parent process that launched `pytest-105` and
  `pytest-107` are not recorded in available shell history.
- The reason for the two runs is consistent with a focused 14-test run followed
  by a full suite, but the exact commands are not logged.
- CI execution on GitHub cannot be established from local evidence. The local
  branch has no upstream and no local remote ref contains the commit.
- Whether the temporary CSV files were manually opened, copied, synchronized,
  or shared outside the audited commands is unknown.
- The purpose and authorization status of the earlier `tmp0x_shs1o` run are not
  established. Its manifest records a temporary authorization reference, but
  this audit found no separate governance approval record for that run.
- Pytest transcripts do not list individual test names; execution evidence for
  the incident test comes from the matching `tmp_path` artifact directories and
  their ledger/manifest provenance.

## 11. Recommended containment and protocol actions

1. Keep the holdout closed and keep the current NO-GO status.
2. Preserve the three temp output directories unchanged. Do not clean pytest
   temp storage or rerun affected tests until the evidence is sealed or copied
   with hash verification.
3. Treat the G0101/C01/seed 1000 N0–N2 cells as exposed prospective executions,
   and treat the separate `tmp0x_shs1o` G0101/C01–C12/seed 1000–1002 run as an
   additional exposed prospective execution. Obtain governance direction on
   their disposition before any analysis or replacement decision.
4. After explicit authorization, replace the real-interface test with a
   synthetic or mocked interface test that cannot read the prospective manifest
   or invoke the simulator on prospective graph IDs.
5. Reconcile the stale 121-pass transcript, the missing repository copy of the
   148-pass transcript, the `328.02s` versus `283.81s` discrepancy, and the
   `2cda5c0` versus `a349f15` report references only under an approved
   documentation correction process.
6. Review the earlier `tmp0x_shs1o` run separately and preserve its manifest,
   provenance, and authorization reference.

No existing evidence, tests, implementation, transcripts, reports, freeze
artifacts, or repository history were changed during this audit.
