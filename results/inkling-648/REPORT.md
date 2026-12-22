# NetConfig YANG on Stateful Bench v0.2.0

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

† We matched these three names using Tinker timestamps, training order and upload dates. Their weight hashes were not verified.

## How to read the scores

v71 led on YANG. v98 led on exact conflict detection and reconciliation. v143 led on composition. All seven missed every one of the 32 reconciliation cases that required edits.

- YANG includes schema questions, validity checks and state reconstruction. v71 passed 283 of 300.
- Conflicts require the exact verdict and the ordered list of conflicting pairs, winners and overlaps. v98 gave the correct verdict on 90 of 148 and got all details right on 62.
- Reconciliation has 32 cases each for making changes, doing nothing and asking for clarification. v98 passed 32 no-change and 19 clarification cases. Of the 32 required changes, 22 had edits that failed to apply, 4 responses could not be parsed, 5 chose the wrong action and 1 left requirements unmet.
- Composition checks the final state and preservation of unrelated settings. v143 passed 70 of 80 cases requiring changes and 23 of 24 already-satisfied cases.

These are public development results. The 282 additions include no new reconciliation cases requiring edits. Report each track separately. The scores do not establish performance on private cases or device safety.

## Method

We used the [seven rank-32 Inkling 2 Mini adapters](https://huggingface.co/aag1091/netconfig-yang-inkling-2-mini) on Tinker's free tier. The comparison includes the completed v71 run on all 648 cases and six additional runs with the same prompt tokens and settings. The older 366-case baseline predictions were excluded.

The [NetConfEval adapter](https://github.com/aag1091-alt/netconfig-stateful-bench/blob/v0.2.0/NETCONFEVAL.md) used the upstream [Step 1 formatters](https://github.com/RedHatResearch/NetConfEval/tree/24edc15b6f94e1b5805ae904cc05676eca2f02fe) and the [stateful scoring rules](https://github.com/aag1091-alt/netconfig-stateful-bench/blob/v0.2.0/SPEC.md). Native NetConfEval Step 1 uses a different task. Each prompt was a single user message. We used greedy decoding, seed 1234, reasoning effort set to none and a maximum of 768 generated tokens. All 4,536 responses were included. Twelve v71 answers were empty. Four v98 answers and one v371 answer reached the length limit.

We checked v71, v98, v143 and v270 against the [published sampler identifiers](https://github.com/aag1091-alt/netconfig-demo/blob/c512c22/demo.py). Treat the labels for v247-control, v247-blend and v371 as provisional.

## Download and rescore

[Comparison CSV](comparison.csv) · [Evaluation archive](evaluation.zip) · [Hugging Face mirror](https://huggingface.co/datasets/aag1091/netconfig-stateful-bench)

The archive includes one predictions file per checkpoint, scores.json with detailed metrics and settings, comparison.csv with gains and losses against v71, and cases.csv with pass (1) or fail (0) for every case. The original and added columns refer to case versions. Both use this evaluation's answers.

From the benchmark repository root with Python 3.12, run

~~~sh
python -m pip install pyarrow
python -m zipfile -e results/inkling-648/evaluation.zip replay
python evaluate.py score --predictions replay/predictions/v98.jsonl
~~~

Replace v98 with another checkpoint name from the table, omitting the dagger. Rescoring uses saved answers and requires no model access.
