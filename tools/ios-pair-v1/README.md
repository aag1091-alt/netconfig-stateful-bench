# IOS pair review 1.0

Supply your own complete fictional state and independently authorized target. No cases or expected outputs included. Read the [input contract](CONTRACT.md) first. Windows x64 CPython 3.12.10 verified. Obtain the unmodified pure Python wheel separately from [PyPI](https://pypi.org/project/netutils/1.19.3/#files) using the [pinned wheel](https://files.pythonhosted.org/packages/c5/68/0135d816e2a1e9b7407007c431e63aec2a8e3cba569e822bdd1adffac89e/netutils-1.19.3-py3-none-any.whl). Verify its SHA-256 against the digest below, then disconnect. Run from this directory. Do not install it. No third-party code is included here.

    python -I -S -B check.py netutils-1.19.3-py3-none-any.whl before.txt after.txt authorization.json AUTHORIZATION_SHA256

Replace the last argument with the independently retained lowercase digest, never a hash selected by the submitter. Require exit 0 and verdict pass. Exit 1 means a discrepancy. Exit 2 or missing output withholds credit. Counts are discrepancies against expected fields. A mode change also invalidates mode-specific fields. Do not feed raw device commands, incremental snippets or partial exports. No execution or rollback capability. The Python audit hook is not a sandbox.

## Dependency attribution

Network to Code, LLC, Netutils 1.19.3, Apache-2.0 per wheel METADATA. The wheel includes netutils-1.19.3.dist-info/LICENSE. Retain applicable notices if separately redistributing it. No license for this wrapper is granted by the upstream license.

- Wheel SHA-256 f907ab4a286a99f21aae7eb1111eee995fab47674e571b45976d97233c19fca3
- License SHA-256 975f4bc501997d0afa1d87c38e5724d833597251a6614ecf745112e1a1ad0d9e
- [Upstream license](https://github.com/networktocode/netutils/blob/3408fac84c0c290fc2296cd7d4892b97ce258a56/LICENSE)

## Scope

Netutils supplies IOSConfigParser.build_config_relationship and vlanconfig_to_list. Local code checks raw-line multiplicity against parser output, recognizes the limited field syntax, cross-checks VLAN expansion, overlays authorized assignments, and compares complete normalized state. This is not a native semantic simulator or independent lab result.

This version is separate from the network benchmark tracks. It supplies no cases or expected results. The reviewer must establish snapshot authenticity, roster completeness and authority independently. Neither a device nor a third party validated this comparison.

For a local smoke check, create two complete fictional snapshots under the contract. First authorize no changes and compare identical snapshots. Then alter only a protected description in the proposed state. Finally omit an interface from that state. Expect pass, fail and unverified respectively. Keep the trusted before bytes and authorization fixed throughout.
