# 0002. Owned paths and declared divergences

- Status: Accepted
- Date: 2026-12-20

## Context

- A fork that edits upstream files freely cannot later say what it changed or why, and every merge from upstream becomes a puzzle.
- The licence asks for a prominent notice in each changed file, and the owner asked that no third party code ever be presented as the fork's own.
- The base has about 44,000 files with licence headers (INVENTORY, [inventory/08-licensing-provenance.md](../inventory/08-licensing-provenance.md)). Nobody can review a claim about them by hand.

## Decision

1. The fork's own material lives in owned paths: `guizo/`, `.github/` and four community files at the root. The list is in [registry/policy.toml](../../registry/policy.toml).
2. Every other path belongs to upstream. A change there is a divergence, and it must be declared in the policy file with its reason and carry the words `Modified by the Guizo project`.
3. A tool, not a promise, enforces this on every change: `python3 guizo/tools/run.py provenance-check`.
4. The repository page shows `.github/README.md`, so the upstream `README.md` stays as published.

## Consequences

- The list of divergences is always complete, because the build fails when it is not.
- Changing the language means declaring each touched file. That friction is intended: it keeps divergences few and explained.
- The guard compares text. It cannot tell a good change from a bad one, and it does not replace review.

## Alternatives

- Moving upstream's folders under a new root. Rejected: it would touch every file and make every future merge a conflict.
- Tracking divergences in a document only. Rejected: documents drift, and the owner asked for no silent divergence.
