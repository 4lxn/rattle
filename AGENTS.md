# Working with this repository

Rattle is a Rust-like language whose contracts and proofs are written in AnTT, a proof assistant. Neither is Rust, Lean or Agda, so read the matching skill before you write any.

| To write | Read |
|---|---|
| Rattle code, contracts or proofs (`.rt` files, `specs/`, `proofs/`) | [skills/rattle/SKILL.md](skills/rattle/SKILL.md), then the one below |
| AnTT definitions or proofs (`.antt` files) | [skills/antt/SKILL.md](skills/antt/SKILL.md) |

The compiler has to be [built from source](rattle/README.md#building-from-source) first, which takes hours. Check for `rattle/build/rattle` before you start that.

## Guizo

<!-- Modified by the Guizo project: this section was added. Everything above it is the upstream text, unchanged. -->

This repository is Guizo, an independent fork of Rattle. Before you change anything, read [guizo/AGENTS.md](guizo/AGENTS.md): it has the rules of the fork (what may be edited, how a divergence from upstream is declared, how facts are labelled) and points at the current state in [guizo/docs/STATUS.md](guizo/docs/STATUS.md) and [guizo/docs/SESSION_HANDOFF.md](guizo/docs/SESSION_HANDOFF.md).
