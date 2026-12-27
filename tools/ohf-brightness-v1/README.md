# English brightness scorer 1.0

Check the semantic interpretation and rendered response of a lighting adapter against 47 requests in nine groups from the [OHF-Voice intent suite](https://github.com/OHF-Voice/intents/tree/7fa3f7306fd69852612c0e4d5f400bacad5a27ea). The four upstream combinations cover area, context, floor and named targets. The [submission contract](PROTOCOL.md) defines the additional group metrics. These results are separate from the main network configuration benchmark.

## Outside-lab kit 1.0.1

**Outside replication is pending.** The [five-file kit](OHF-lab-1.0.1.zip) pairs the [lighting source](https://huggingface.co/aag1091/edge-lighting-model/tree/fe2457d10e91be9d7b4456974c11b33a3d1e79a6) with this [pinned scorer](https://github.com/aag1091-alt/netconfig-stateful-bench/tree/544298769cfc3bcd940dbb3372e40c27b27d47df/tools/ohf-brightness-v1). Use Windows x64, CPython 3.12.10 and zlib 1.3.1. From a fresh directory containing just the ZIP, verify the download and run the fictional checks in PowerShell.

```powershell
$kit = 'OHF-lab-1.0.1.zip'
if ((Get-FileHash $kit).Hash -ne 'ed4a0b0e2553d3c8a4d9b3d4e1c7f2a4d5cebe3108346e7bc1da3288850b9cbc') { throw 'Kit digest mismatch' }
python -I -m zipfile -e $kit lab
Set-Location lab
python -I -S -B selfcheck.py
```

Expect five fictional attempts, one valid aggregate and 27 rejection checks. This command runs no public cases. Version 1.0.1 keeps the blank report separate from generated output on Windows and checks extracted recipe files against the source archive.

For an actual study, follow the extracted README. Fetch verified inputs online, then disconnect. Register the plan hash externally before capture and seal the first attempt before scoring. Keep the original runtime and dependency notices. Report only aggregates and provenance in a copy of `RESULT-TEMPLATE.json`. Do not export reference answers into the study workspace. A local directory lock cannot establish independence or exclude runs elsewhere. The public panel measures parser behavior only.

## Reproduce the reference check

Use a clean folder on Windows x64 with CPython 3.12. The local reference used 3.12.10. Run the following command from this folder while connected. It retrieves the pinned upstream archive and 13 public wheels and checks each digest without installing packages.

```sh
python -I -S -B explicit.py fetch
```

Disconnect, then run the following commands. Use an empty output path for each export.

```sh
python -I -S -B explicit.py selftest
python -I -S -B explicit.py export requests.jsonl
```

The self-test checks 4 native combinations, 47 aligned outputs, 13 negative controls and 9 group checks. Expected SHA-256 of `selftest.json` on the reference platform is `59ea1a8ec721f4a9fd0410f61625ac7a74b6a1cefa4552cce3185b548a6fcd14`. Generated folders contain extracted sources and dependencies. The network guard is a Python audit hook. For isolation use an offline machine.

## Export a local reference for the score command

The self-test keeps its reference responses in memory. [export_reference.py](export_reference.py) runs that self-test and writes three local diagnostics. It relies on the internal names `ref` and `blob` in [Hub scorer v1.0.0](https://huggingface.co/datasets/aag1091/netconfig-stateful-bench/resolve/b36501346359505498a3d86f1137147ea3131269/OHF-brightness-scorer-v1.0.0.zip). Keep the files local. They use public test answers and cannot measure an adapter or model.

On Windows x64 with Python 3.12.10, save the helper from this directory and the linked ZIP as `scorer.zip` in a fresh folder. Run PowerShell there.

```powershell
if ((Get-FileHash scorer.zip).Hash -ne 'ea198c06f24221398e6ec09f11d31b5bbff7020cbda10ccf9ba22f0f9c948e9c') { throw 'Unexpected scorer ZIP' }
python -I -m zipfile -e scorer.zip scorer
Set-Location scorer
python -I -S -B explicit.py fetch
```

After fetching, the remaining commands work offline. Use a fresh directory on each run. The helper refuses to replace an existing diagnostics folder.

```powershell
python -I -S -B explicit.py export requests.jsonl
python -I -S -B ../export_reference.py
python -I -S -B explicit.py score diagnostics/reference.jsonl
python -I -S -B explicit.py score diagnostics/abstain.jsonl
python -I -S -B explicit.py score diagnostics/missing.jsonl
```

| Diagnostic | Expected exit | Expected result |
| --- | --- | --- |
| Reference | 0 | 47 correct, nine perfect groups |
| All abstain | 0 | 47 unsupported, conditional accuracy undefined |
| Missing last row | 2 | Ineligible, one missing ID |


## Score a new submission

Keep IDs outside the predictor. Pass only the supplied request, area context and inventory. Save the first response for each request and record the adapter and output hashes before scoring.

```sh
python -I -S -B explicit.py score predictions.jsonl
```

Check `eligible` before interpreting any score. Exit code 2 signals invalid input. Abstentions count toward the full denominator. An all-abstain submission has zero overall accuracy and undefined conditional accuracy. Report both the occurrence score and the equal-weight mean across groups.

This is a public regression test. The scorer cannot establish independent authorship, physical effects, hardware safety or a trained model's advantage. It uses the upstream tests to check the reference implementation. It scores external answers against the public YAML and the local contract.

The OHF-Voice contributors provide the upstream resources under [CC BY 4.0](https://github.com/OHF-Voice/intents/blob/7fa3f7306fd69852612c0e4d5f400bacad5a27ea/LICENSE.md). The export reorganizes the public test records and adds routing IDs. HassIL 3.13.1 uses Apache 2.0. See [dependency pins](public-pins.json) for original URLs and hashes. No upstream test records or wheels are included.
