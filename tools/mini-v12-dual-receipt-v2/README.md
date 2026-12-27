# Mini v12 fresh receipt 2 | 500K and 5M | 2026-12-27

Only the checker, synthetic self-test, instructions and public digests belong to this kit. CPython 3.12.10, standard library. No inference or application imports. Keep the four tool files together. Run the self-test first. Expect two synthetic positives and 46 rejections, including selector swaps. Run the layout and receipt commands only after staging the corresponding files below.

    python -I -S -B selftest.py
    python -I -S -B check.py DIRECTORY 500K --layout-only
    python -I -S -B check.py DIRECTORY 500K BEFORE_SHA256 SEAL_SHA256 CAPTURE_SHA256

Use 5M in place of 500K with a separate directory and independently retained commitments. Never infer build from score. Only exit zero with receipt-consistent passes the structural receipt check. Layout-only establishes staged bytes only. No synthetic override exists in the CLI.

## Staging

Use the pinned [public release](https://huggingface.co/aag1091/NetConfig-Mini-1M/tree/527d83c1497ff7d3b3a850b72f15998b44358fa2). In DIRECTORY place the exact mini-500K-v12.zip or mini-5M-v12.zip as model.zip and mini-runner-v12.zip as runner.zip. Use the hashes in check.py before extracting. Place their complete combined contents alone under DIRECTORY/runner. Keep the other build and all caches outside it. public-layout.json records verified public metadata for both. Only regular files. All listed runtime hashes, current selector, selected model.json, key, base and six skill files must agree. No scripts from the staged tree are executed by this tool.

## Witnessed run

Also stage raw run.py, score.py and suite.py at [Mini Tasks v2](https://github.com/aag1091-alt/netconfig-slm/tree/d08a0fcdbb3f96ed6b0c0d4820e9ccfc34f7e3af/mini-tasks/v2) and unchanged default seed 1 requests.jsonl. All JSON documents are UTF-8 with unique keys. Each commitment is a separately retained lowercase SHA-256 of the exact file bytes.

1. Before execution freeze before.json with exactly run (unique 16 to 128 ASCII alphanumeric, underscore or hyphen), selector (500K or 5M), and keys model.zip, runner.zip, requests.jsonl, run.py, score.py, suite.py whose values are their raw hashes. Both runs must use distinct run IDs and the fixed same request digest.
2. An independent operator observes the actual run.py invocation, selector passed to Engine, resolved key and files actually used. Seal first predictions.jsonl before scoring. seal.json has exactly before (before.json hash), predictions (raw predictions hash), observed (exact keys selector, key, engine, model, base). Last three fields are SHA-256 of loaded engine.py, selected model.json and loaded base.safetensors. Do not copy these from the expected layout to simulate observation. Withhold if unavailable.
3. Capture the unchanged scorer's default seed score action over that exact sealed file. capture.json contains exactly seal (seal.json hash), stdout and stderr (raw stdout.bin and stderr.bin hashes), exit (actual integer process status). Require exit 0, empty stderr and errors exactly {}, 512 unique matching IDs, 256 pairs, consistent counts and header. Never discard extra rows.

The operator must independently establish first-attempt custody, actual executable, interpreter, dependencies, absence of conflicting imports or modified memory, which adapters were loaded and authenticity of all receipts. A fabricated evidence chain or swapped prediction file before dishonest sealing cannot be detected from plausible scores or matching declarations alone. No semantic recount, historical certification or independent model result.

Check each directory separately. The operator must compare the two run IDs for uniqueness. The checker cannot establish which build produced an answer from its score. This tool supplies no predictions or model files.
