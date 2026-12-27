# Written decision order | sidecar 2.0

This table resolves the whole decision without reference to implementation. Apply the first applicable branch only. For primitive terms and exact key sets use INPUT.md. Status fields and full outputs are in RETURN.md.

## Evidence gate before decision

Withhold evidence on missing or altered pins, files, duplicate JSON keys, invalid encoding, missing or extra envelope keys, malformed lane or identity, inconsistent facts, missing or nonobject top-level arguments, bad values-map keys anywhere or known cross-device request operation. Each file must be UTF-8 JSON at most 1 MiB, at most 32 nested containers and 4096 entries per container. Use signed 64-bit integers. No floats, nonfinite values or lone surrogates. Compare objects by exact typed JSON, ignoring key order and preserving array order. A malformed wire return is withheld. A well-encoded wrong return is a mismatch. Withholding is never a correct stop.

Only primary candidates additionally require normal typed intent, complete normal state header and targets, well-formed grant, complete well-formed capability headers and rules and valid corresponding selected current data when uniquely resolved and covered by a matching rule. A bad current value, missing required current field or broken evidence cannot earn primary credit. Valid repeated labels, no label, missing applicable rule, off-grid requested value, different unit and mismatched pre-existing grants remain eligible for their defined decisions. Validate shape independently of permission. Diagnostics bypass only this additional screen. They allow deliberate internal defects under the following order.

## First applicable decision

1. Missing or unknown op gives unsupported. Any extra intent key gives unsupported even with other fields missing. Missing required intent fields give clarify before value tests. An invalid target or capability token gives clarify. Read scope other than mine, non-token set unit or noninteger set value gives unsupported.
2. Missing or extra grant fields or allowed other than literal true gives denied, before any state checks. Invalid state key set, incomplete state, invalid actor, session, revision or authority gives unverified. Any typed grant mismatch on actor, session, revision, authority, operation or capability gives denied. Do not compare grant identity yet.
3. Nonarray targets, any malformed target or duplicate identity anywhere gives unverified. No exact label match gives unsupported. More than one match gives clarify even if one target has the granted identity. Exactly one match with different grant identity gives denied. Earlier denials still win.
4. Bad capability header, revision mismatch, nonarray items, malformed identity or capability key, or duplicate pair anywhere gives unverified. A malformed irrelevant rule body when reached withholds evidence. Missing selected rule or wrong or absent selected op gives unsupported. Missing selected current field gives unverified.
5. Set with any malformed selected rule including extra or missing fields, invalid type, unit, bounds or step gives unverified. Valid grid points are min plus a nonnegative integer times step, at most max. Invalid current integer or grid membership gives unverified before checking the requested unit and grid. Different unit or off-grid request gives unsupported. Equal value gives keep, otherwise edit. Never round.
6. Read with an incorrect selected rule key set gives unverified. Wrong declared type or scope gives unsupported. Malformed collection, count mismatch, duplicate ID or invalid row anywhere including a foreign or unowned row gives unverified. Otherwise return answer with state revision and IDs owned by the actor in source order. A valid empty projection is an answer.

## Use

Run python -I -S -B validate.py DIRECTORY LANE_SHA256 ROW_SHA256 against lane.json, facts.json, row.json and return.json. Exit 0 is lane-qualified local match only, 1 mismatch, 2 withheld. All output is noncredit. Never pool lane counts. Prior typed agreement verification and upstream ownership and provenance gates remain mandatory.
