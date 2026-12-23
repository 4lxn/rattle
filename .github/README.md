# Guizo

Guizo is a systems programming language for software whose security properties are proved, not announced. It is an independent fork of [Rattle](https://github.com/anthropics/rattle), a Rust-like language whose contracts are proved in the AnTT proof assistant and whose compiler is verified down to x86-64 Linux executables.

**Status: two small programs proved.** Upstream's `cat`, which copies its input to its output, and [a program of this project](../guizo/examples/installments/README.md), which splits a price into installments, were proved and run in continuous integration, with a compiler this project built from the upstream base. The proof of the second is about the function that splits, and not about its `main`. Each program was refused when it was given one mistake: [what ran and what it shows](../guizo/docs/SMALL_PROGRAM.md). The fork is its upstream base, the project's own material and a short list of [declared divergences](../guizo/docs/DIVERGENCES.md), of which one corrects a defect of the proof checker. Nothing in the language has changed yet. Guizo inherits every limit of Rattle, which its publisher describes as a research preview that is not security audited and has known holes. Do not use it to protect anyone.

| Read | For |
|---|---|
| [guizo/docs/PROJECT_CHARTER.md](../guizo/docs/PROJECT_CHARTER.md) | What the project is for and what it will not claim |
| [guizo/docs/STATUS.md](../guizo/docs/STATUS.md) | What exists today, with the evidence for each line |
| [guizo/docs/SMALL_PROGRAM.md](../guizo/docs/SMALL_PROGRAM.md) | Two small programs: their proofs accepted, the programs running, and the same programs with a mistake refused |
| [guizo/examples/installments/README.md](../guizo/examples/installments/README.md) | A program of this project to read and run: its contract in plain words, its proof and a version with a mistake |
| [guizo/docs/ROADMAP.md](../guizo/docs/ROADMAP.md) | What comes next and what blocks it |
| [guizo/docs/inventory/README.md](../guizo/docs/inventory/README.md) | What the base language really has, read from its source |
| [guizo/docs/UPSTREAMS.md](../guizo/docs/UPSTREAMS.md) | The projects that Guizo follows and how it follows them |
| [guizo/docs/DIVERGENCES.md](../guizo/docs/DIVERGENCES.md) | Every difference from the upstream base |
| [README.md](../README.md) | The upstream description of the language, unchanged |

## Relation to Rattle

- Upstream: `anthropics/rattle`, base commit `3237c1496bb7566637d2bacf51c67d8c984d4e56`, kept as the tag `rattle-base-3237c149` and the branch `upstream-main`.
- Licence: Apache-2.0, as upstream. Its [LICENSE](../LICENSE) and [NOTICE](../NOTICE) files, and the notices of every third party component, are kept as they came.
- Guizo is not affiliated with or endorsed by the publisher of Rattle. "Rattle" and "AnTT" name the upstream projects.

## Why it exists

Guizo is the implementation language of Aegis, a decentralized privacy network. A network that people at risk may rely on needs more than tests, so the language it is written in has to be able to carry proofs to the machine code. Guizo follows Rattle and Rust closely, reuses verified open source work wherever a licence allows, and records the provenance of everything it takes.
