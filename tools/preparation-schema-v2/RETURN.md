# Return schema 2.0

A single complete JSON object is compared by typed equality against the first applicable branch. No extra keys. Arrays preserve order. Duplicate keys or non-wire data invalidate evidence before comparison.

* edit {status,binding,changes}. binding {actor,session,revision,authority,identity} exactly echoes state context and uniquely resolved stable identity. changes is a singleton list of {target,capability,unit,old,new} in native units with integer old and new, distinct and exactly representable.
* keep {status,changes} requires empty changes.
* answer {status,revision,ids} requires exact state generation and all caller-owned token IDs in relative order, including an explicit empty array when applicable.
* denied, clarify, unsupported and unverified have only status. Values are the lowercase names above. A correct stop is a local match within its own lane only. A withheld envelope never earns a correct stop. Missing expected evidence in an actual run retains its scheduled slot under prep/2.
