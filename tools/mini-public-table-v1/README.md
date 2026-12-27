# NetConfig Mini public aggregate check

Compare seven published Mini Tasks v2 builds in fixed source order. This tool checks the consistency of development results. It does not rank the builds.

## Reproduce

Keep table.py and pins.json together. From this directory run the following with CPython 3.12 and internet access to public GitHub and Hugging Face files. No packages, credentials or model downloads are needed.

    python -I -S -B table.py

Require exit 0, status `aggregate-only`, 56 family rows and seven build objects. A download failure or disagreement stops the check. The script writes JSON to standard output only.

For each build, eight families of 64 requests must match the published per-family exact counts. Their exact and complete-pair counts must sum to the corresponding system totals. The v12 systems are also checked against their skills summary. Each entry reports exact drafts out of 512, complete pairs out of 256, unwanted edits on 96 stop requests and missing or null answers out of 512.

[Public source tables](https://github.com/aag1091-alt/netconfig-slm/tree/d08a0fcdbb3f96ed6b0c0d4820e9ccfc34f7e3af/mini-tasks) and [Hub file metadata](https://huggingface.co/aag1091/NetConfig-Mini-1M/tree/527d83c1497ff7d3b3a850b72f15998b44358fa2) are fixed by revision. The request digest is the published seed-1 declaration. The checker compares checkpoint and runner metadata with the manifest, checksum list and pinned values. It does not download the weights. The v10 selector is checked against its earlier manifest too.

## Limits

The original predictions are unavailable to this check. It cannot recount answers, establish which bytes ran or verify the original scorer revision, exit code or errors. No inference or independent scoring takes place. The suite was used during development, and preprocessing and training changed between versions. Differences cannot be attributed to weights alone. Stop-request counts do not establish operational safety.
