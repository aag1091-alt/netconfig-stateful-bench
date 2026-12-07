# Baseline reproduction — v71 (default) and v98 (candidate)

The two published checkpoints of the NetConfig SLM project:

| Arm | Checkpoint | Published as |
|---|---|---|
| v71 | LoRA adapter, full-corpus run (105,406 records, 3,294 steps) | `aag1091/netconfig-yang-inkling-2-mini` (HF, commit `dbd18fe`) — the recommended default |
| v98 | LoRA adapter, v98 snapshot (118,325 records, 3,697 steps) | `aag1091/netconfig-yang-inkling-2-mini-v98` (HF, revision `240389b1`) — experimental |

Both are LoRA adapters on `thinkingmachines/Inkling-2-Mini`;
this benchmark is model-neutral and neither checkpoint is
required to use it.

## What was re-run vs carried over

- **Re-run here (offline, this package):** all scoring. The
  recorded generations in `baselines/generations/` were scored
  with this package's scorer during the build
  (`tools/build_baselines.py`) and are re-scored on every
  `python3 run_bench.py verify-baselines` run, including the
  clean-checkout reproduction below.
- **Carried over (not re-run):** the generations themselves.
  They were sampled 2026-12-05/06 on the Tinker free tier
  (greedy, seed 1234, tml_v0 renderer, max_tokens 768) and are
  redistributed verbatim from the source project's run files.
  Re-sampling would need the Tinker service and is out of
  scope for an offline package; the generation files are the
  evidence, and their scores are fully re-derivable offline.
- **Cross-checked:** every headline figure below was compared
  against the source project's own recorded score files at
  build time; all cross-checks pass exactly (see AUDIT.md §4).

## Recorded baseline scores (public cases)

### yang_schema (206 public items)

| Arm | Overall (206) |
|---|---|
| v71 | **199/206 (96.6%)** |
| v98 | **199/206 (96.6%)** |

Per-family figures on the public subset (path_meaning 32,
instance_validity 67, state_reconstruction 40, typed_edit 42,
revised_schema 26) are in `baselines/expected_scores.json`.

The headline tie is exact on the public subset, matching the
source project's recorded `benchmark_only` aggregate for both
arms. (The source's bench214 total, 203/214 = 94.9% for both,
adds the sealed 8-item slice at 4/8 for both arms; that slice
is not in this package.) Per-family figures in
`expected_scores.json` are computed by this package's scorer on
the public subset; the source's per-family table covers all
214 items and is therefore not reproducible from public data.

### conflict_order dev (52)

| Arm | Envelope | Verdict acc | Full exact |
|---|---|---|---|
| v71 | 52/52 | 31/52 (59.6%) | 10/52 (19.2%) |
| v98 | 51/52 | 44/52 (84.6%) | 30/52 (57.7%) |

### requirements_reconciliation dev (52)

| Arm | Class acc | Full correctness | delta full (of 32) |
|---|---|---|---|
| v71 | 38/52 (73.1%) | 8/52 (15.4%) | 0/32 |
| v98 | 43/52 (82.7%) | 20/52 (38.5%) | 0/32 |

### composition dev (56, semantic state application)

| Arm | Semantic pass | Intended achieved | Preservation ok | invalid_edit |
|---|---|---|---|---|
| v71 | 18/56 (32.1%) | 18 | 18 | 25 |
| v98 | **56/56 (100%)** | 56 | 56 | 0 |

## Clean-checkout reproduction

From a fresh clone, offline:

```bash
git clone https://github.com/aag1091-alt/netconfig-stateful-bench
cd netconfig-stateful-bench
python3 -m unittest discover -s tests      # scorer regression tests
python3 run_bench.py verify-baselines      # re-scores all baselines
```

`verify-baselines` exits 0 only if every arm/task summary
matches `baselines/expected_scores.json` exactly. The v0.1
release was verified this way from a clean clone before
tagging; the run output is quoted in the release notes.
