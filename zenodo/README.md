# DOI deposit package (Zenodo)

Status at v0.1 (2026-12-07): **package prepared, DOI not yet
minted.** Minting requires an account action only the project
owner can take (below). Everything else is ready.

## What is prepared

- `.zenodo.json` at the repository root — the metadata the
  Zenodo–GitHub integration reads automatically when a GitHub
  release is published (title, description, creator with
  ORCID, license, keywords, related identifiers, version).
- `zenodo/zenodo-metadata.json` — the same metadata in
  deposit-API shape, for a manual deposit instead of the
  GitHub integration.
- The archival archive is the tagged GitHub release's source
  archive (`v0.1`), whose contents are frozen by the release
  tag and the sha256 manifests inside it.

## The remaining step (owner action)

1. Sign in to Zenodo with the owner's account and enable the
   Zenodo–GitHub integration for
   `aag1091-alt/netconfig-stateful-bench`
   (Zenodo → Settings → GitHub), **or** create a manual
   deposit and upload the v0.1 release archive.
2. Publish/refresh the GitHub release; Zenodo archives it and
   mints the DOI.
3. Add the DOI to the repository README and to
   `.zenodo.json` related identifiers in the next version.

No account was created and nothing was paid for this package:
Zenodo deposit is free, but it is bound to the owner's Zenodo
identity, so it cannot be completed by an agent.
