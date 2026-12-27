# NetConfig Stateful Bench

Can a model make the requested network change and leave the rest alone? Version 0.3.0 tests this on **648 public cases**. The scorer works offline and never connects to a switch.

[Run with NetConfEval](NETCONFEVAL.md) · [Get the dataset](https://huggingface.co/datasets/aag1091/netconfig-stateful-bench) · [Scoring rules](SPEC.md)

## What does each track test?

For the separate smart lighting experiment, see the [OHF brightness scorer](tools/ohf-brightness-v1/README.md). It is a standalone tool and leaves the four v0.3.0 tracks, denominators and public cases unchanged.

| Track | Cases | Question |
|---|---:|---|
| yang_schema | 300 | Can the model read a schema, check a value or reconstruct a configuration? |
| conflict_order | 148 | Which rules conflict, which wins and where do they overlap? |
| requirements_reconciliation | 96 | Should the model make a minimal edit, leave the state alone or ask for details? |
| composition | 104 | Do the edits reach the requested state and preserve everything else? |

## What changed in v0.3?

Every case has a new prompt and ID. The scorer requires one JSON object. Clarifications cannot include edits, and already-correct configurations need an empty edit list. Matched cases test whether the model notices a different rule order or starting state.

**Run models again for v0.3.** Older answers and scores belong to their original release. Report the four tracks separately. The public cases are development data.

## Try it without a model

Use Python 3.10 or newer. These checks need no packages or API key.

```sh
git clone https://github.com/aag1091-alt/netconfig-stateful-bench.git
cd netconfig-stateful-bench
python -m unittest discover -s tests
python run_bench.py verify-baselines
```

The tests check the graders against reference answers. The baseline command reproduces [historical scores](baselines/REPRODUCTION.md) for the original 366 cases. It does not run inference.

## Score your model

Send only the prompt from each [case](cases/) to your model. Save one JSON object per line with the original `id` and the raw answer as a string in `generated`. Use an empty string for a failed answer. For example, to score all 104 composition answers, run

```sh
python run_bench.py score --task composition --generations my_gens.jsonl --out scores.json
```

The [NetConfEval guide](NETCONFEVAL.md) covers prompt export, local Ollama inference and scoring all four tracks. The Parquet files in [data](data/) and the JSONL files in [cases](cases/) contain the same records. Installing PyArrow enables the cross-check in the test suite.

## Interpret the results

Report each track separately. Answers are public, so label tuning results as development scores. The [original audit](AUDIT.md) covers 366 cases. The [v0.3 validation report](VALIDATION.md) covers all four tracks. No private holdouts are included. This benchmark does not validate rendered CLI or read back device state.

## Historical Inkling 2 Mini comparison · v0.2.0

Each NetConfig YANG adapter answered the same 648 public cases in Stateful Bench v0.2.0. Each column shows the percentage of cases passed. **Bold** marks the best score in that column.

| Checkpoint | YANG (300) | Conflicts (148) | Reconciliation (96) | Composition (104) |
|---|---:|---:|---:|---:|
| v71 | **94.3%** | 11.5% | 33.3% | 46.2% |
| v98 | 86.0% | **41.9%** | **53.1%** | 83.7% |
| v143 | 89.3% | 3.4% | 49.0% | **89.4%** |
| v247-control† | 92.7% | 18.9% | 16.7% | 20.2% |
| v247-blend† | 91.0% | 13.5% | 0.0% | 23.1% |
| v270 | 83.3% | 7.4% | 7.3% | 72.1% |
| v371† | 83.7% | 6.8% | 40.6% | 70.2% |

† The project sampler registry confirmed the three previously inferred identifiers. The weights were not independently hash-verified.

v71 led on YANG. v98 led on exact conflict detection and reconciliation. v143 led on composition. All seven missed every one of the 32 reconciliation cases that required edits.

[Results and method](https://github.com/aag1091-alt/netconfig-stateful-bench/blob/main/results/inkling-648/REPORT.md) · [Score table CSV](https://github.com/aag1091-alt/netconfig-stateful-bench/blob/main/results/inkling-648/comparison.csv)

[Manifest](cases/MANIFEST.json) · [Changes](CHANGELOG.md) · [Report a defect](MAINTENANCE.md) · [Apache 2.0](LICENSE)

For the original v0.1.1 archive, cite Avinash Ashok Gosavi, [NetConfig Stateful Bench](https://doi.org/10.5281/zenodo.24982529), Zenodo, 2026.

[NetConfig research](https://www.avinashgosavi.com/netconfig/) by [Avinash Gosavi](https://www.avinashgosavi.com/about/) ([aag1091](https://huggingface.co/aag1091)) · [Read the recovery analysis](https://www.avinashgosavi.com/post/netconfig-recovery-verification/) · [Share your agent results](https://github.com/aag1091-alt/netconfig-openenv/issues/1)
