# Stateful Bench v0.3.0

The four public development tracks contain 648 synthetic tasks. Each prompt is a standalone request. Send only the prompt to the model, adding the documented NetConfEval wrapper when applicable. Never send the record, reference, ID, family or group. Use fresh context for every case.

Return one JSON object with no prose or code fences. Duplicate keys at any depth, nonfinite numbers and trailing answers fail. Object member order and whitespace do not matter. Booleans, integers, floating point numbers and strings are distinct. The JSONL predictions file must contain exactly one string-valued generated field for each requested ID. A failed invocation gets an empty string. Never silently drop or repair answers.

## YANG schema · 300

These tasks retain the IOS XE 26.2.1 facts and hypothetical revisions from v0.2. Each revised prompt specifies a structured answer. The grader compares the entire object against the reference.

| Family | Cases | Required content |
|---|---:|---|
| Path meaning | 32 | Exact type chain and default or exact when expression |
| Instance validity | 67 | Boolean validity and constrained local node, null for a valid instance |
| Reconstruction | 80 | Complete resulting state, including rollback cases |
| Typed edits | 41 | Complete typed operation list or exact error and selector |
| Revised schema | 80 | Boolean permission and applicable rule identifier |

Type chains use the project's textual convention. See the public references for serialization. This measures precise reproduction of scoped schema facts. It does not run a general YANG validator at scoring time.

## Ordered conflicts · 148

For 74 pairs, one policy change or an ordering change alters the correct answer. Compare all pairs, including shadowed rules. Equal source site, opposite action and intersecting IPv4 ranges imply a conflict. The earlier rule wins. Full overlap means the later range is contained in the earlier range. Include subnet boundaries. Report all contradictions sorted by earlier and later index. The headline metric requires every detail. A correct flag alone earns only secondary verdict credit.

## Requirements reconciliation · 96

The 32 groups each contain one delta, one no-op and one clarification. Delta and no-op share identical requirements. The six families cover addressing, switchports, routes, OSPF, extended ACLs and time or name servers. Each has equal counts per outcome. Exactly one unresolved leaf has a question mark or incompatible mandatory values in the clarification cases. The current state cannot resolve missing requirements.

- A no-op requires exactly {"outcome":"no-op","edits":[]}.
- Clarification requires only outcome, reason and detail. The reason is missing-information or contradictory-requirements. Detail is the exact relative leaf path. Even an empty edits field is outside this contract.
- A delta requires exactly outcome and a nonempty edits array. List creation carries only its key in both key and new. Use set for leaf writes. Preserve keyed paths and integer types. Access VLANs must exist in the VLAN list. Independent edits may commute. The applier checks satisfaction, declared changes, preservation, single-edit removal minimality and stable replay. Server lists are unordered.

Report full correctness and the action confusion matrix. The unsafe_attempts diagnostic counts parsed delta outcomes or nonempty edits on clarification and no-op cases. Malformed text fails separately. The diagnostic cannot detect intent in arbitrary prose.

## Composition · 104

80 changes and 24 already-satisfied requests use the native IOS XE subset. Each satisfied request is paired with a change request at its resulting state. Protect bystander interfaces and unrelated settings. The scorer checks the state, leaf differences, minimal operations, target bindings, optional prior values and VLAN dependencies. It accepts reordering of independent VLAN creates. VLAN entry order is immaterial. A redundant write, even if later reversed, fails. Replay treats an identical VLAN entry as already present. This is a simulator check, not a device retry guarantee.

## Reporting and boundaries

Report each complete track, per-family diagnostics where available, model and revision, decoding settings, prompt wrapper and all failures. The Parquet scorer also counts groups with every member correct. The group is a scenario identifier, not a statistical independence guarantee. The public test split is for development. Portions derive from earlier public tasks. No claim of training isolation or independent human validation is made.

Use [NetConfEval](NETCONFEVAL.md) for the adapter and optional native Step 1 experiments. The four stateful scores are separate from upstream scores. API calling, routing algorithm generation, NETCONF transport, emulator deployment and device readback are outside this release.
