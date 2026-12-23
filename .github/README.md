# Guizo

Guizo is a systems programming language for software whose security properties are proved, not announced. It is an independent fork of [Rattle](https://github.com/anthropics/rattle), a Rust-like language whose contracts are proved in the AnTT proof assistant and whose compiler is verified down to x86-64 Linux executables.

**<https://cfigueiroa.github.io/guizo/>** shows a false statement that Rattle's proof checker accepts and Guizo's refuses, with both of them running in your browser. It takes your own proofs too.

**Status: early, and measured.** This is what stands today, and [STATUS.md](../guizo/docs/STATUS.md) has the evidence for each line:

- This project built the compiler from nothing on free machines, twice, the second time in two runs, and got the same bytes. The tests that Rattle came with ran on it: 4,392 passed, none failed, and three did not build for a known reason. It accepted the proofs of the compiler's own programs too. Of the proof checker's own tests, 9,791 passed and none failed.
- Seventeen defects of the base are corrected, twelve of them in the proof checker, and by Rattle's own record five of those twelve let it accept a false statement. Each correction has a test that fails without it, and [the list](../guizo/docs/DIVERGENCES.md) says whose work it is.
- Three programs are proved and run: one that [splits a price](../guizo/examples/installments/README.md) into installments, one that names the paths that Windows cannot check out, and one that prints a SHA-256, which [another project](https://github.com/martinshane/rattle-sha256) wrote and proved. Each is refused when it is given a mistake. The second [checks every change](../guizo/programs/README.md#where-it-is-used) made to this repository.

Guizo inherits every limit of Rattle, which its publisher describes as a research preview that is not security audited and has known holes. Do not use it to protect anyone.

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
