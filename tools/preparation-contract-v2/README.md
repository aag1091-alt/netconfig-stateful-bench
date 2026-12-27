# Preparation verifier 2.0 | prep/2

Compare complete direct and shared outputs against independently frozen expectations. This standalone tool reads JSON files and never invokes either producer. The shared source must match [Typed Planning 1.0.0](https://github.com/aag1091-alt/edge-model-training/blob/f76e8df8ac3c2de467ddbb54327c25298c3b3928/planning/v1/planning.py). The separate prep/1 verifier is unchanged.

## Run offline

Use CPython 3.12.10 and the standard library. From this directory run

    python -I -S -B selftest.py

The 29 synthetic checks cover one exact match, two mismatches and 26 withheld inputs. The generated files are temporary. A self-test cannot authenticate a witness.

For an existing evidence directory, supply four independently retained SHA-256 digests in the order shown.

    python -I -S -B verify.py DIRECTORY MANIFEST_SHA256 PROVENANCE_SHA256 WITNESS_SHA256 REGISTRATION_SHA256

The first three digests cover manifest.json, provenance.json and witness.json. The final digest must match the registration commitment independently established before the comparison. Never derive this trusted value from the submitted provenance. Record the exact digest of this public verify.py in the verifier field of pins. Missing or invalid commitments withhold the result.

Exit 0 means structurally consistent exact agreement. Exit 1 means the supplied records show a mismatch. Exit 2 means evidence was withheld or invalid. Treat other exits as failure. Retain the full scheduled denominator even on failure. The verifier cannot establish whether an observer was independent or whether unrecorded calls took place.

## Pre-call

All files are UTF-8 JSON. No duplicate keys, floats or nonfinite numbers. File pins hash exact bytes. Object pins use sorted keys, compact separators, ASCII escaping, UTF-8 and unchanged array order. Digests are lowercase SHA-256 hex. Freeze every field and all source expectations before either arm. Do not provide provenance, expectations or other returns to a producer.

* manifest.json has version prep/2, framework sha256:2fc568aa19e819f783508049248d51fc16926b7e1ff16d040ee5f82347e8279b and switch and printer objects. Each has count, source_sha256 and ordered roster with id, input_sha256, expected_sha256. Expectation is the independent complete plan hash.
* For each DEVICE in switch and printer, DEVICE.source.json retains ordered rows with device, id and input. Input contains exactly intent, capabilities, state and permission objects in the registered typed schema. Preserve all state, including foreign rows.
* provenance.json contains registration (registration digest), manifest (file digest), run (fresh identifier), pins, switch, printer. Each device has an ordered array with id, group and original boolean. One original per group, device-local. Mirrors and duplicates get distinct IDs but share the group. Exact duplicate originals are rejected. Independent review establishes semantic lineage. Coverage requires separate original denied and permitted returns per device. The switch anchor requires a grid-valid change. The personal read anchor requires a foreign owner and at least two distinct caller IDs out of ascending order. All rows count for agreement.
* pins has exactly verifier, environment, policy, input_schema, return_schema, direct_identity, shared_identity, direct_source, shared_source, adapter, collector. Supply hash of verify.py itself and independently frozen artifact or identity commitments for the rest. Preserve artifacts separately. An external operator must verify actual identities, environments, complete typed schemas, source truth, independent oracle and completeness before use. The verifier tests structural consistency and selected coverage predicates. It cannot validate all semantics from hashes.

## Witness and exported arrays

Each DEVICE.direct.json and DEVICE.shared.json is an ordered array of device, id, input_sha256 and plan. Retain the complete plan including precedence-specific status, full binding, ordered changes or ordered IDs, without repairs.

witness.json has provenance (file digest), run, switch, printer. Each device contains direct and shared objects with export_sha256 and calls. Each calls array is the complete ordered trace, exactly one receipt per presentation, no retries or suppressed invocations. Each receipt has exactly device, position (zero based), id, source_sha256 (whole device source), loaded (observed function source digest), function (plan), args (ordered deep snapshots of intent, capabilities, state, permission at actual function entry) and raw (deep snapshot of the full return before adapter control resumes). Require the direct producer to expose the same four-argument plan boundary separately. Preserve ingress and raw snapshots outside both producers. Independently seal trace and streams before comparing them. Reject unbound, hidden or uninstrumented calls.

Count exact direct and shared expectations separately and count both_wrong when identical exports miss the oracle. No partial credit for altered traces. Denied coverage uses the independent expected status digest. Other coverage anchors use selected input facts and complete expected digest. Neither plausible pins nor a consistent trace demonstrates the function was loaded, no extra calls were hidden, the direct arm was independent, or the collector saw all changes. An outside witness must establish these facts, retain separate pre-call pins, prevent trace editing and verify case custody. No language, safety, effect or timing inference.
