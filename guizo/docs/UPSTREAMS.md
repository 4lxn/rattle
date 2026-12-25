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

## The reading list

The watch says that a project moved. `python3 guizo/tools/run.py follow` says which of its commits nobody has read yet. [registry/followed.toml](../registry/followed.toml) names what it covers: the community projects that mend the same base, every fork of the base that moved, the new issues and pull requests of the base, the new repositories of two organisations, and the new projects of a public index.

A correction goes from fork to fork under new commits. The list knows it by the number of its patch, that of `git patch-id --stable`, which stays the same wherever the patch is applied. What can be told without a person leaves the list and is only counted:

| State | Meaning |
|---|---|
| taken | A file of `taken_in` names the commit or its patch, or a commit of this fork makes the same patch. |
| left | It was read and not taken. A `[[left]]` entry says why. |
| undone | A later commit of the same project took it back. What a commit says about one of another project counts for nothing. |
| same | It makes the same patch as another commit of the list, or as one that was read before. |
| quiet | It only touches files that `quiet` names, such as texts. |
| apart | It only touches files that this fork does not have. |
| merge | It joins two lines of history and has no patch of its own. |

The rest is to be read. Each line says how the change stands to the files here: it still fits, it differs, it only adds, or its lines stand here already. That is a hint from comparing lines, and no proof that a fault is or is not here.

After reading:

1. What is taken goes into a pull request of its own, and [registry/corrections.toml](../registry/corrections.toml) names the commit it came from.
2. What is not taken gets a `[[left]]` entry with the reason. `later` keeps it in sight, `declined` does not.
3. `python3 guizo/tools/run.py follow --mark` moves the marks in [registry/snapshots/followed.json](../registry/snapshots/followed.json). Commit them with the registry. The next list begins there.

What could not be read keeps its old mark, so it comes again. The command fails when something could not be read, when a commit that was taken here was taken back by its authors, and when the list waits longer than `read_within_days`. The workflow `upstream-watch` runs it every day.

A project or an owner that is gone from the forge gets `gone` with the day, as in the registry of upstreams. That is then no failure: the entry keeps its mark, and the list says when it is back. `registry-check` holds the two registries to the same day.

A run asks the forge once, and once more for each further page of a list. The commits come over git into a scratch repository, so nothing of another project enters this one. With `--objects` that repository is kept, and the next run only fetches what is new.

The list never writes an address of another project's item, nor a number sign or a name that the forge would turn into a link, because each one leaves a notice in their tracker. What others wrote is text there and nothing else: a title cannot pass for another commit, and the characters that a terminal obeys are left out. An answer of the index of more than 64 MiB is refused.

## Adding an upstream

Add an entry, run `python3 guizo/tools/run.py registry-check`, then the watch, and commit the new snapshot with the entry. Do not write a licence from memory: leave UNKNOWN and let the watch fill what the forge detects, or read the licence file and cite it.

## What the registry does not cover yet

Papers, standards and projects outside GitHub are not watched automatically. The research notes that should feed them are listed in [RESEARCH.md](RESEARCH.md).
