# IOS pair review 1.0 | input contract frozen 2026-12-27

This tool evaluates the declared interface subset of one fictional IOS switch offline. Supply two complete snapshot files, an independently prepared change authorization and its separately retained SHA-256. Do not generate the roster or permissions from the proposed after file. The reviewer must independently bind both files to the same device and establish the authoritative complete roster. The pinned before digest binds the exact initial bytes. A digest does not authenticate a signer, device or readback.

Authorization is one UTF-8 JSON object with exactly five keys. Duplicate keys and type coercion are forbidden.

* version is the string ios-pair/1.
* device is a nonempty opaque ASCII token containing letters, digits, underscore, period or hyphen.
* before_sha256 is the lowercase hexadecimal SHA-256 of the before bytes.
* interfaces is a nonempty array of distinct full interface names.
* changes is an array of exact assignments. Each object has exactly interface, field and value. Authorize at most one assignment per interface and field. The interface must be on the roster. Access fields are access and voice. Trunk fields are native and allowed. The first three take one integer VLAN, allowed takes a nonempty array of distinct integer VLANs. VLANs are 1 through 4094. The array replaces the complete allowed set. For an addition, the author must expressly preserve all existing members. An empty changes array authorizes no state changes. A requested value already present is permitted. Do not infer permission from a requested end state supplied by the candidate.

Snapshots are ASCII, LF or CRLF. One or more distinct interface blocks, optional blank lines and standalone ! separators between blocks. Each block starts with interface followed by one space and GigabitEthernet plus three slash-separated nonnegative decimal components, no leading zeroes. Child lines start with one space. No trailing spaces. Require each of these exact declarations once in every block, in any order.

* switchport mode access or switchport mode trunk
* description followed by a space and nonempty printable ASCII text without surrounding whitespace
* shutdown or no shutdown
* switchport protected or no switchport protected
* Access requires switchport access vlan and switchport voice vlan, each followed by a space and one decimal VLAN.
* Trunk requires switchport trunk native vlan followed by one decimal VLAN and switchport trunk allowed vlan followed by the full comma-separated list of individual VLANs or inclusive increasing ranges. No internal spaces, leading zeros, repeated or overlapping values.

The protected flag is an observed configuration field, distinct from the authorization policy. Mode, description, administrative setting and protected flag are always immutable. Every unlisted field on every interface must be unchanged. Compare membership as sets, all other values exactly. No omission-based defaults, abbreviations, incremental lists, negated VLAN commands, inherited settings, global statements or unrecognized syntax. Never strip unsupported lines to obtain a pass.

Exit 0 pass requires full roster equality with both snapshots, all required values observed and the complete post-state exactly equal to the independently authorized projection. Exit 1 fail means complete comparable states with a discrepancy. Exit 2 unverified covers missing or extra ports, incomplete or conflicting evidence, unknown syntax, invalid authority or dependency mismatch. Only exit 0 with a pass result earns credit. Neither transient writes nor runtime forwarding, hardware behavior, command minimality, privileges or snapshot authenticity are observable here.
