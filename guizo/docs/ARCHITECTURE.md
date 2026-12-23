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

Upstream documents six stages (INVENTORY, [inventory/03-backend-bootstrap-tcb.md](inventory/03-backend-bootstrap-tcb.md)): Cargo builds AnTT; AnTT builds a first, slow compiler; four self-builds follow; the last two optimized builds must be identical byte for byte. The whole chain is documented at four to six hours on 12 cores with 32 GiB (`rattle/README.md:55`). The fork ran it once, in 4 hours and 5 minutes on a free hosted machine with 4 logical processors and 15.3 GiB (MEASURED, one run, [BENCHMARKS.md](BENCHMARKS.md#the-bootstrap-of-the-compiler)). No second build has confirmed the compiler that came out.

## The fork's own parts

| Path | Role |
|---|---|
| `guizo/docs/` | Charter, status, roadmap, decisions, policies, inventory and research. |
| `guizo/registry/policy.toml` | The base commit, the owned paths and every declared divergence. |
| `guizo/registry/upstreams.toml` | The projects the fork follows. |
| `guizo/registry/snapshots/` | What the forge said about those projects at the last review. |
| `guizo/tools/` | The guards: registry check, provenance guard, leak scan, identity check, link check, check of Windows paths, upstream watch. The check of citations, and the readers of the runs of `bootstrap-probe`, `upstream-tests` and `antt-recheck`. |
| `guizo/ci/` | Scripts the workflows run: build and measure AnTT, smoke test it, probe the bootstrap. |
| `guizo/toolchain/` | The compiler as a download: how it is packed, installed and tried, and the command `guizo`, which proves a program without Bazel. |
| `.github/workflows/` | `guizo-checks`, `antt-build`, `bootstrap-probe`, `upstream-watch`, `upstream-tests`, `antt-recheck`. |

None of the fork's parts is in the trusted base of a proof. See [DECISIONS/0004-tools-in-python-for-now.md](DECISIONS/0004-tools-in-python-for-now.md).

## Where Guizo will differ

Its corrections of defects of the base are all that differs so far, and [DIVERGENCES.md](DIVERGENCES.md#current-divergences) lists them. The first candidates for more are in the [roadmap](ROADMAP.md#candidates-for-phase-4), and each will be a recorded [decision](DECISIONS/README.md) and a declared [divergence](DIVERGENCES.md).
