# Mini v12 500K and matched lexical rules

This companion to the [public aggregate checker](https://github.com/aag1091-alt/netconfig-stateful-bench/tree/94480789317bfe676474a03c5bd974355f59e021/tools/mini-public-table-v1) uses the 12-500K and lexical rows with matched preprocessing. Run from this directory with CPython 3.12, the standard library and public GitHub access.

    python -I -S -B bounds.py

The script verifies SHA-256 for [systems.csv and families.csv](https://github.com/aag1091-alt/netconfig-slm/tree/d08a0fcdbb3f96ed6b0c0d4820e9ccfc34f7e3af/mini-tasks/skills-v12), checks all eight family totals and prints JSON. Discard output on a nonzero exit.

Of 512 drafts, both systems were correct on 500. Only 500K was correct on eight, split evenly between cancellation and clarification. Only the lexical rules were correct on four, all in clarification. The published totals show eight fewer unwanted edits and four more missed edits for 500K.

## Pair bounds

A pair passes when both drafts are correct. Of 256 pairs, the rules failed eight and 500K failed four. Let k be the number both failed. The counts allow k from zero through four. Relative to the rules, 500K therefore gained 8 minus k pairs and lost 4 minus k. Gains range from 4 to 8, losses from 0 to 4, always a net gain of four. The two ranges are linked.

These are bounds from published development aggregates. They do not identify individual predictions or observed pair transitions. The script performs no inference, recount or independent evaluation.
