# v0.3.0 validation

The release keeps 648 public cases and changes every prompt and identifier. The 300 YANG cases retain prior schema facts. The 148 ordered policies and 96 reconciliation cases are regenerated. Composition keeps 80 change scenarios and derives 24 satisfied counterparts. No sealed data is part of this release.

| Control | Result |
|---|---|
| Reference response through NetConfEval ChainStep and the local text adapter | 648/648 for each path |
| Empty answer | 0/648 pass |
| Appended second object, duplicate key or unexpected field | 0/648 pass for each mutation |
| Unrelated edit on a correct clarification | 0/32 accepted, previously 32/32 |
| Unrelated edit on a correct no-op | 0/32 accepted |
| Redundant write in a satisfied composition | 0/24 accepted |
| Old state-blind action heuristic | 64/96, previously 88/96 |
| Upstream native scripted runner | 10 conflict and 9 translation batches passed |

The heuristic uses missing or contradictory values, then predicts a change for ACLs and access ports. It gets all clarification actions and exactly half of the resolved cases. On the 64 resolved cases, every requirement set has two different correct actions depending on state. No deterministic requirement-only classifier can exceed 32/64. This bound applies to action prediction only. Models can still exploit templates.

The tests independently recompute policy intersections from rendered text with integer interval arithmetic. They check matched transitions, repeat application, invalid targets, omitted edits and consistency between JSONL and Parquet. These are automated tests. The same project built the tasks and the scorer. Fresh evaluation by independent reviewers, distribution shifts and native device experiments remain open.

## Reproduce

From a full Git clone with tag v0.2.0, use Python 3.12 and PyArrow 27.0.0 for generation. Use a clean checkout since the generator replaces the release data.

~~~sh
python tools/build_v03.py
python -m unittest discover -s tests
python run_bench.py verify-baselines
python evaluate.py check
python check_netconfeval.py ../NetConfEval
~~~

See [installation](NETCONFEVAL.md) for the upstream revision and dependencies. The archived baseline command replays only the original 366-case protocol. The earlier audit and model comparisons do not validate the revised prompts.
