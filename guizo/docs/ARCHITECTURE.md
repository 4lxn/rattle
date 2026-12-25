# Architecture

A map of the repository as it stands. Everything outside `guizo/` and `.github/` is the base, unchanged but for the files that [DIVERGENCES.md](DIVERGENCES.md) lists. The descriptions of the base come from upstream's documents and from the fork's [inventory](inventory/README.md), of which five topics in eight have been reviewed in full.

## The repository

| Path | What it is | Whose |
|---|---|---|
| `rattle/` | The language: compiler, standard library, program logic, bootstrap, build rules, tests and documents. | Base |
| `antt/` | AnTT, the proof assistant in which contracts and proofs are written. Written in Rust. | Base |
| `x86-model/` | A formal model of x86-64 processors and of a process under Linux, written in Lean and mirrored in AnTT. | Base |
| `skills/` | Two guides for AI agents: one for the language, one for AnTT. | Base |
| `guizo/` | The fork's documents, registries, tools and continuous integration scripts. | Fork |
| `.github/` | The fork's workflows and the page shown for the repository. | Fork |

## Inside the language

| Path | What it holds |
|---|---|
| `rattle/compiler/` | The self-hosted compiler: `syntax`, `resolve`, `typeck`, `traits`, `borrowck`, `lower`, `mir`, `proving`, `backend`, `driver`, `cli` and others. |
| `rattle/library/` | The library crates: `core`, `os`, `access`, `heap`, `global`, `alloc`, `std`, `arena`, `bump`, and ported third party code. |
| `rattle/logic/` | The formal core in AnTT: the semantics of MIR and the program logic. |
| `rattle/bootstrap/`, `rattle/bootstrap.sh`, `rattle/reference/` | The chain that builds the compiler from nothing but a Rust toolchain. |
| `rattle/bazel/` | The build rules that run the compiler and the proofs. |
| `rattle/tests/`, `rattle/examples/`, `rattle/tools/`, `rattle/docs/` | Tests, examples, developer tools and documents. |

## How a program becomes trusted

The path below is upstream's design (DOCUMENTED UPSTREAM, `README.md:38`, `rattle/docs/THREAT_MODEL.md`).

```text
source text
   |  front end: parse, resolve, type check, borrow check, lower   (trusted, not verified)
   v
MIR, the only level with a formal semantics
   |  proof obligations from contracts, written and checked in AnTT
   v
verified MIR
   |  backends, each with a proof that it preserves the meaning of MIR
   v
x86-64 Linux executable, related to a model of the processor and of Linux
```

What is trusted along this path is listed in [TRUSTED_COMPUTING_BASE.md](TRUSTED_COMPUTING_BASE.md). What can and cannot be proved is in [SECURITY_PROPERTIES.md](SECURITY_PROPERTIES.md) and [KNOWN_LIMITATIONS.md](KNOWN_LIMITATIONS.md).

## How the compiler itself is built

Upstream documents six stages (INVENTORY, [inventory/03-backend-bootstrap-tcb.md](inventory/03-backend-bootstrap-tcb.md)): Cargo builds AnTT; AnTT builds a first, slow compiler; four self-builds follow; the last two optimized builds must be identical byte for byte. The whole chain is documented at four to six hours on 12 cores with 32 GiB (`rattle/README.md:55`). The fork ran it in 4 hours and 5 minutes on a free hosted machine with 4 logical processors and 15.3 GiB (MEASURED, one run, [BENCHMARKS.md](BENCHMARKS.md#the-bootstrap-of-the-compiler)). A second build, which took two runs, gave the same bytes, and so did those of [other people](TRUSTED_COMPUTING_BASE.md#the-compiler-of-the-base-built-by-other-people). The compiler with the corrections is built from that one, and not from nothing.

## The fork's own parts

| Path | Role |
|---|---|
| `guizo/docs/` | Charter, status, roadmap, decisions, policies, inventory and research. |
| `guizo/registry/policy.toml` | The base commit, the owned paths and every declared divergence. |
| `guizo/registry/upstreams.toml`, `guizo/registry/followed.toml` | The projects the fork follows. Those whose commits are read one by one, with what was read and not taken. |
| `guizo/registry/snapshots/` | What the forge said about those projects at the last review, and how far their commits were read. |
| `guizo/registry/corrections.toml`, `guizo/registry/ports.toml` | Where each correction, and each component from another project, was taken from. |
| `guizo/registry/figures.toml`, `guizo/registry/advisories.toml` | The numbers that pages repeat, with the place that each comes from. The published advisories that fit a package of the tree and do no harm here. |
| `guizo/tools/` | The guards: registries, provenance, leaks, identities, links and numbers of the pages, citations, Windows paths, the files of a checkout, advisories, the upstream watch and the reading list. The programs that read what a run left into a record. The comparisons of a program in Guizo with the one that it replaces. |
| `guizo/ci/` | Scripts the workflows run, each with a test of its own, and the tables of mutations that test those tests. |
| `guizo/programs/`, `guizo/examples/` | Programs with a contract and a proof, and the library that came from another project. |
| `guizo/proofs/` | A proof about a model, with the broken versions that must be refused. |
| `guizo/measurements/` | The record of each run that a page cites. |
| `guizo/site/` | The site, and the checker as WebAssembly that its pages run. |
| `guizo/toolchain/` | The compiler as a download: how it is packed, installed and tried, and the command `guizo`, which proves a program without Bazel. |
| `.github/workflows/` | 23 workflows. On a change of what they are about: `guizo-checks`, on every one, and `antt-build`, `antt-recheck`, `antt-suite`, `async`, `cargo`, `compiler-correction`, `corrections`, `first-pull-request`, `installments`, `programs`, `site`, `small-program`, `stack`, `systems` and `upstream-tests`. Each day or week: `advisories`, `published` and `upstream-watch`. By hand: `bootstrap-probe`, `original-tests` and `toolchain`. [TESTING.md](TESTING.md) says what they check. |

None of the fork's own parts decides whether a proof is accepted. Whoever uses the download also trusts how it was packed, which [its page](../toolchain/README.md#how-it-was-made) tells. See [DECISIONS/0004-tools-in-python-for-now.md](DECISIONS/0004-tools-in-python-for-now.md).

## Where Guizo will differ

Its corrections of defects of the base are all that differs so far, and [DIVERGENCES.md](DIVERGENCES.md#current-divergences) lists them. The first candidates for more are in the [roadmap](ROADMAP.md#candidates-for-phase-4), and each will be a recorded [decision](DECISIONS/README.md) and a declared [divergence](DIVERGENCES.md).
