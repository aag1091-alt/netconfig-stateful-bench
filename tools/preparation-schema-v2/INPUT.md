# prep/2 admission sidecar 2.0 | 2026-12-27

Schema correction only. The agreement verifier and earlier contracts remain frozen. Inputs are typed, never natural language. All listed key sets are exact on normal data. A token is a nonempty visible ASCII string without spaces, case sensitive. A generation is a nonnegative integer. A Boolean never counts as an integer.

## Distinct populations

Before any request an independent operator commits the raw SHA-256 of lane.json through separate custody. It contains exactly lane (diagnostic or primary-candidate) and facts_sha256 (raw lowercase SHA-256 of facts.json). Predeclare disjoint ledgers, unique presentation IDs and groups. Keep each lane fixed. Never promote a diagnostic, switch lane after failure or remove a failed scheduled slot. A deliberately defective fact belongs only to diagnostics. Their results have zero primary weight. A primary-candidate structural match remains uncredited until the operator independently verifies authenticated complete native evidence, exact source mapping, chronology, original group and full prep/2 call custody. No file field certifies these facts.

facts.json has device (switch or printer), id (token), capabilities, state and permission. All three objects precede the request. Freeze the exact native actor, grant, session, revisions, identity, roster, order, rules and owner records. Never select the grant from a request, infer missing fields, normalize labels, convert units, remove foreign or unowned records or rearrange inputs. An unproven mapping or unverified source prevents primary admission.

Separately pin row.json before outputs. It contains device,id,input. Input contains exactly intent,capabilities,state,permission objects. Device, ID and non-intent objects must match facts by complete typed equality. Every values map on every available target must have token keys, including unrelated targets. A bad map key always withholds. Nonselected payloads remain opaque JSON. The request alone determines the device compatibility check. A switch read or printer set is withheld. Never apply that check to the grant.

## Normal typed domain

- intent for switch has op=set, target and capability tokens, unit token and integer value. Printer intent has op=read, target and capability tokens and scope=mine. Defective intent probes follow POLICY.
- permission contains actor, session, revision, authority, identity, op, capability, allowed. Actor, session, stable identity and capability are tokens, revision and authority generations, allowed Boolean. Its op is the independently issued grant operation (set or read). Preserve any valid mismatch to request operation, capability, selected identity or context. An explicit false grant is valid.
- state contains actor and session tokens, revision and authority generations, complete=true and targets array. Each target contains target label token, unique identity token and values object. Labels can repeat across distinct stable identities.
- capabilities contains matching revision and items array. Each rule uses an identity token and capability token as a unique pair. Set rule fields are identity, capability, op=set, type=int, unit token and integers min,max,step with min <= max and step positive. Read rule fields are identity, capability, op=read, type=ordered_ids, scope=mine.
- A selected set value is an integer on the specified grid. A selected read value has count (generation) and rows (array of that length). Every row has distinct token id and owner (token or explicit null). Preserve all rows, including unrelated owners and unowned records. Never infer completeness from counts.
