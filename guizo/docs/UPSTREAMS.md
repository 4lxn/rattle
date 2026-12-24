# Upstreams

Guizo follows other projects on purpose and continuously. The list is [registry/upstreams.toml](../registry/upstreams.toml), which people and tools both read. This page explains it.

## The two priority upstreams

| Upstream | Role | How it is followed |
|---|---|---|
| Rattle, `anthropics/rattle` | The base of the fork. | Branch `upstream-main` mirrors its `main` and only moves forward. The tag `rattle-base-3237c149` marks the commit the fork started from. `upstream-watch` fails the day its head moves. |
| Rust, `rust-lang/rust` and the repositories around it | The language Rattle is a dialect of. | Releases, accepted RFCs and work on MIR, the borrow checker and the formal models are reviewed for changes that Guizo should adopt, adapt or decline. |

## Fields of the registry

| Field | Meaning |
|---|---|
| `id` | Stable short name. |
| `kind` | project, protocol, standard, paper, audit or dataset. |
| `repo` | `owner/name` on GitHub when there is one. Only these are watched automatically. |
| `license` | What the forge detected on `last_checked`. UNKNOWN means it could not classify the licence files, which is common for dual licensed projects. Read the files before porting anything. |
| `relation` | base, reference, port-candidate, specification, verification-tool, attack-literature, competitor or policy. |
| `priority` | P0 must not be missed, P1 reviewed regularly, P2 kept in sight. |
| `cadence` | How often a person or agent should look: daily, weekly, monthly or quarterly. |
| `classification` | How the entry's facts were established, with the labels of the [charter](PROJECT_CHARTER.md#how-facts-are-labelled). VERIFIED means the repository resolved and its metadata was read on `last_checked`. |
| `base_commit` | Only for the base: the commit the fork is built on. |
| `gone` | Only for a repository that no longer resolves: the day on which that was seen. What the entry says holds for `last_checked`. |

## The watch

`python3 guizo/tools/run.py watch` asks the forge about every repository in one request per 40 entries, writes a snapshot and compares it with [registry/snapshots/latest.json](../registry/snapshots/latest.json).

| Event | Meaning | What to do |
|---|---|---|
| BASE_MOVED | Rattle's head is no longer the fork's base. | Read the upstream change. Fast-forward `upstream-main`. Open a pull request that merges it into `main`, and let the provenance guard and the builds judge it. Move the base tag and `base_commit` only in that pull request. |
| HEAD_MOVED, NEW_RELEASE | A followed project changed. | Review it at the entry's cadence and record what matters in [RESEARCH.md](RESEARCH.md). |
| LICENSE_CHANGED, LICENSE_MISMATCH | The licence on the forge differs from before, or from the registry. | Stop any port from that project until [LICENSE_POLICY.md](LICENSE_POLICY.md) is satisfied again. |
| ARCHIVED, MISSING, RENAMED | The project stopped, vanished or moved. | Update the entry, with `gone` for one that vanished. Take its links off the pages, and keep the name of the authors wherever the fork has work of theirs. Decide whether a mirror or a replacement is needed. |
| BACK | A project that the registry calls gone resolves again. | Read what is there now, and take `gone` out. |

The committed snapshot changes only through a reviewed pull request, so every review of the upstreams leaves a trace in history.

## Adding an upstream

Add an entry, run `python3 guizo/tools/run.py registry-check`, then the watch, and commit the new snapshot with the entry. Do not write a licence from memory: leave UNKNOWN and let the watch fill what the forge detects, or read the licence file and cite it.

## What the registry does not cover yet

Papers, standards and projects outside GitHub are not watched automatically. The research notes that should feed them are listed in [RESEARCH.md](RESEARCH.md).
