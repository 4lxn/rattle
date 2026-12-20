# Changelog

Changes of the Guizo fork. The base, Rattle, has no changelog and no release. The format follows "Keep a Changelog", and the project has no release yet, so no version numbers.

## Unreleased

### Added

- The fork itself, on upstream commit `3237c1496bb7566637d2bacf51c67d8c984d4e56`, tagged `rattle-base-3237c149`, with the mirror branch `upstream-main`.
- The fork's rules for people and agents, in `guizo/AGENTS.md`.
- The charter, status, roadmap, known limitations, architecture, threat model, security properties, trusted base, testing, verification and benchmark pages, under `guizo/docs`.
- Policies for divergences, upstreams, ports and licences.
- Five decision records.
- A registry of 41 upstream projects, checked on the forge, with a snapshot.
- Tools: registry check, provenance guard, leak scan, link check and upstream watch, with unit tests.
- Workflows: `guizo-checks`, `antt-build`, `bootstrap-probe` and `upstream-watch`.
- An inventory of the base in eight topics, all written and one reviewed by a second reader.
- The first measurement: the AnTT checker built from source on a free hosted machine in 760 seconds, with its raw record under `guizo/measurements`.
- A smoke test of the built checker that requires a false statement to be refused for the right reason, and a test of that smoke test.
- Community files: contributing guide, security policy and code of conduct.

### Changed

- `AGENTS.md` gained a section that points at the fork's rules. This is the only change to an upstream file.

### Not changed

- The language, the compiler, the libraries, the proofs, the checker and the machine model are exactly as upstream published them.
