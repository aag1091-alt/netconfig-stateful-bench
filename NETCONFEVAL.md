# Run Stateful Bench with NetConfEval

Version 0.3.0 includes all 648 public cases from [Hugging Face](https://huggingface.co/datasets/aag1091/netconfig-stateful-bench). The adapter uses [NetConfEval](https://github.com/RedHatResearch/NetConfEval)'s Step 1 input formatter, ChainStep and conflict output formatter. The stateful graders evaluate raw answer text. The separate native Step 1 exercise at the end uses different data and metrics.

## 1. Install

Use Git and Python 3.12. Clone both projects as siblings. Run the remaining commands from the stateful benchmark root.

```sh
git clone --branch v0.3.0 https://github.com/aag1091-alt/netconfig-stateful-bench.git
git clone https://github.com/RedHatResearch/NetConfEval.git
git -C NetConfEval checkout 24edc15b6f94e1b5805ae904cc05676eca2f02fe
cd netconfig-stateful-bench
python -m venv .venv
```

Activate with `source .venv/bin/activate` in Bash or `.\.venv\Scripts\Activate.ps1` in Windows PowerShell. Install the pinned integration dependencies in this environment.

```sh
python -m pip install -r requirements-netconfeval.txt
```

## 2. Verify the installation without a model

```sh
python -m unittest discover -s tests
python evaluate.py check
python check_netconfeval.py ../NetConfEval
```

The tests compare every JSONL case to the corresponding Parquet record. Reference answers should pass 300 YANG, 148 conflict, 96 reconciliation and 104 composition cases. Empty answers should pass zero. The integration check replays references through ChainStep and runs the upstream Step 1 conflict runner on 10 batches and the translation runner on 9 batches with scripted responses. This checks wiring and scoring. It gives no model accuracy estimate. After installation these checks run offline without a GPU, API key or network device.

## 3. Evaluate a local model

For the example below, install [Ollama](https://ollama.com/), start the local service and make sure you have the memory and disk space for the model. The pull downloads weights. The pinned NetConfEval configuration named `llama3.1-4bit-ollama` requests `llama3.1:latest`. Record the actual model ID from `ollama list` because the latest tag can change.

```sh
ollama pull llama3.1:latest
ollama list
python run_netconfeval.py --netconfeval ../NetConfEval --model llama3.1-4bit-ollama --track composition --out composition.jsonl
```

The command prints the score and saves one raw answer per ID. Use a fresh output path each time. Each request contains only the formatted prompt. No chat history or gold fields are sent. The adapter wraps raw text in the envelope required by ChainStep, so the model should follow the case prompt directly. A transport failure stops the run and leaves the completed rows on disk.

For all 648 cases, omit the track selector. The second command below independently rescores the saved responses.

```sh
python run_netconfeval.py --netconfeval ../NetConfEval --model llama3.1-4bit-ollama --out predictions.jsonl
python evaluate.py score --netconfeval ../NetConfEval --predictions predictions.jsonl
```

Other Ollama configuration IDs are listed in the pinned checkout's `netconfeval/common/model_configs.py`. To use a different inference service, export the formatted prompts instead.

## 4. Bring your own responses

```sh
python evaluate.py inputs --netconfeval ../NetConfEval --track composition > inputs.jsonl
```

Use Bash or PowerShell 7.4+ for UTF-8 redirection. Keep the ID in your harness and send only the prompt string. Return UTF-8 JSONL with exactly one object per selected ID. Use the original ID and the model's raw text, including JSON as a string. Use an empty string for a failed response. For example, the shape of a no-edit response is

```json
{"id":"<copy the input ID>","generated":"{\"edits\":[]}"}
```

```sh
python evaluate.py score --netconfeval ../NetConfEval --track composition --predictions composition.jsonl
python run_bench.py score --task composition --generations composition.jsonl --out detailed.json
```

Valid tracks are `yang_schema`, `conflict_order`, `requirements_reconciliation` and `composition`. Omit --track on both evaluate.py commands for a single file covering all four. The standard-library run_bench.py command expects a separate file per track. For unwrapped prompts omit --netconfeval on both evaluate.py commands.

Report each track separately with model revision, adapter, decoding settings and case version. Report tuning on these public cases as development work. The historical verify-baselines command covers only the original 366 cases.

## Optional native Step 1 experiments

The upstream runner generates unordered reachability conflicts from policies.csv. This file contains 92 distinct positive site/prefix policies retained from v0.2 for historical comparison. Projection drops first-match ordering and negative statements. Run from the same directory with the model installed.

```sh
python ../NetConfEval/netconfeval/step_1_formal_spec_translation.py --model llama3.1-4bit-ollama --policy_file policies.csv --policy_types reachability --batch_size 8 64 --n_runs 1 --results_path native-translation
python ../NetConfEval/netconfeval/step_1_formal_spec_conflict_detection.py --model llama3.1-4bit-ollama --policy_file policies.csv --policy_types reachability --batch_size 8 64 --n_runs 1 --results_path native-results
```

The upstream runner writes a CSV and logs under native-results. Keep these results separate from the four stateful tracks. See the [NetConfEval paper](https://doi.org/10.1145/3656296) for the original evaluation tasks.
