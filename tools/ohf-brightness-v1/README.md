# English brightness scorer 1.0

Check the semantic interpretation and rendered response of a lighting adapter against 47 requests in nine groups from the [OHF-Voice intent suite](https://github.com/OHF-Voice/intents/tree/7fa3f7306fd69852612c0e4d5f400bacad5a27ea). The four upstream combinations cover area, context, floor and named targets. The [submission contract](PROTOCOL.md) defines the additional group metrics. These results are separate from the main network configuration benchmark.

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

## Score a new submission

Keep IDs outside the predictor. Pass only the supplied request, area context and inventory. Save the first response for each request and record the adapter and output hashes before scoring.

```sh
python -I -S -B explicit.py score predictions.jsonl
```

Check `eligible` before interpreting any score. Exit code 2 signals invalid input. Abstentions count toward the full denominator. An all-abstain submission has zero overall accuracy and undefined conditional accuracy. Report both the occurrence score and the equal-weight mean across groups.

This is a public regression test. The scorer cannot establish independent authorship, physical effects, hardware safety or a trained model's advantage. It uses the upstream tests to check the reference implementation. It scores external answers against the public YAML and the local contract.

The OHF-Voice contributors provide the upstream resources under [CC BY 4.0](https://github.com/OHF-Voice/intents/blob/7fa3f7306fd69852612c0e4d5f400bacad5a27ea/LICENSE.md). The export reorganizes the public test records and adds routing IDs. HassIL 3.13.1 uses Apache 2.0. See [dependency pins](public-pins.json) for original URLs and hashes. No upstream test records or wheels are included.
