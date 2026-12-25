# Trusted computing base

What has to be right for a claim to hold. There are two different kinds of claim in this repository, and each has its own base.

## For a claim about a verified program

Inherited from the base. Upstream lists what it trusts (DOCUMENTED UPSTREAM, `rattle/docs/THREAT_MODEL.md:19-41`, `README.md:68-77`):

| Trusted part | Why it is trusted | Upstream's own caveat |
|---|---|---|
| AnTT: kernel, elaborator, cache and the interface to them | It decides whether a proof is accepted. | The kernel and elaborator are new, and no person has read the kernel line by line. |
| The front end | Proofs are about MIR, so a bug in lowering source to MIR or in reading a contract means the wrong program or statement is verified. | Best effort. It silently miscompiles some programs (`rattle/docs/THREAT_MODEL.md:63`). |
| The definitions | The semantics of MIR, the program logic's definitions and the statements of the theorems, the backend's included. | A statement can say less than it seems to. |
| The standard library's contracts | They are what rule out heap overflows, use after free and double frees. | |
| The machine model | The models of x86 and Linux. | The Lean version is tested, often on an emulated processor, and not proven to match real systems. The AnTT version is assumed to be equivalent. |
| The driver | It invokes AnTT, acts on its answer and writes the executable. | |
| The `rattle` executable | The backend's source is verified, but the executable that runs is not. | It links AnTT and musl, and its bootstrap is trusted. |
| The build | Bazel, the build rules, their caches and SHA-256. | A forged or stale cache can make a false claim pass. |
| Each foreign function's contract | It becomes an axiom. | One false axiom voids every guarantee. |
| The machine at run time | An x86-64-v3 processor that the model covers, a kernel that behaves as Linux 6.18 intends, no debugger, no writes to the program's memory from outside. | Nothing checks these assumptions at run time. |

Not trusted, according to upstream: the borrow checker and the proof generator, because AnTT checks their output (`rattle/docs/THREAT_MODEL.md:29`).

### How large it is

The lines of code of the parts above, counted in this tree, without comments and empty lines. A part that is not trusted is there for comparison: a mistake in it makes a proof fail, and lets no false one pass.

<!-- Written by `python3 guizo/tools/run.py refresh` from guizo/registry/trusted-base.toml. -->
| Part | Trusted | Files | Lines of code |
|---|---|---|---|
| AnTT: the kernel that decides | Yes | 31 | 17,552 |
| AnTT: what reads the text of a statement, and the tactics | Yes | 692 | 434,766 |
| The front end, from source to MIR | Yes | 808 | 202,428 |
| What makes a statement of a contract | Yes | 182 | 48,187 |
| The driver, the command line and the interface to AnTT | Yes | 186 | 36,885 |
| What MIR means | Yes | 54 | 4,360 |
| What a verdict claims, and how Linux's calls are described | Yes | 35 | 4,884 |
| The contracts of the library | Yes | 393 | 29,280 |
| The model of x86-64 and Linux | Yes | 492 | 71,736 |
| The rules of the build | Yes | 21 | 1,454 |
| The borrow checker | No | 82 | 25,216 |
| What writes the proofs | No | 487 | 109,114 |
| The backend, which has a theorem | No | 1,663 | 347,469 |
| All that is trusted here | | 2,894 | 851,532 |
<!-- End of what is written. -->

Read the sum with care:

- It is a count of what is in the tree, and leaves out what comes from elsewhere: Bazel, the Rust compiler that builds AnTT, musl, the library of Rust, and the compiler that built this one.
- It leaves out the definitions of the program logic and those of [the backend's statement](../../rattle/compiler/backend/refinement/DETAILS.md#reading-order), which stand between proofs in the same files.
- It counts more than each verdict needs. One program uses a few of the contracts, and the tactics write terms that the kernel checks. But the same crates read the text of a statement, and nothing checks that they read it right.
- AnTT's own page has slightly lower figures for its two parts, because its tool also leaves out what stands in a file for its tests (`antt/tools/front-page/counts.py`).
- Lines are no measure of risk.

So the part that decides a proof is small, and the part that decides what the proof is about is not. The next steps for this base follow from that: [a check of what the front end makes of the source](https://github.com/cfigueiroa/guizo/issues/117), [a search for texts that AnTT reads in two ways](https://github.com/cfigueiroa/guizo/issues/118) and [a check of a verdict apart from the compiler](https://github.com/cfigueiroa/guizo/issues/120).

The fork has not reduced this base. It has checked proofs of the base again: AnTT's library on 2026-12-21, by a second checker, and on 2026-12-23 Rattle's logic, the nine crates of its library and the compiler's own programs, by the compiler that is published ([TESTING.md](TESTING.md#what-runs-when-someone-asks-for-the-original-tests)). That tests the base, and takes nothing out of it. Reducing it is the purpose of the project, and each reduction will be recorded here with its evidence.

### The compiler of the base, built by other people

The compiler that the fork publishes was built with one that the fork had built from nothing, out of the sources of the base. Its SHA-256 is `f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0`. Five projects of other people say that they built the same commit of the base from nothing too, and publish the same SHA-256:

| Project, at the commit that was read | What it says of its build |
|---|---|
| [Decryptu/rattle-prebuilt](https://github.com/Decryptu/rattle-prebuilt/blob/055b735aa813/README.md) | Ubuntu 26.04, upstream's script as it is |
| [CS21B043/rattle-bench](https://github.com/CS21B043/rattle-bench/blob/54d74d4a19c0/README.md) | A free hosted machine with 4 processors, in 3 hours and 59 minutes. It says that at least six more builds came out the same |
| rattleup, at commit `4a52a8fb6d66`. Its repository is gone since 2026-12-24 | A rented machine with an AMD EPYC 7B13, in 3 hours and 35 minutes |
| [doxa-labs/rattle-coffee-bench](https://github.com/doxa-labs/rattle-coffee-bench/blob/96ae894abc97/README.md) | A rented machine with 96 processors, in 81 minutes |
| [martinshane/rattle-toolchain](https://github.com/martinshane/rattle-toolchain/blob/bc2e80fbd911/README.md) | In a container |

VERIFIED on 2026-12-23 that their pages say so. The fork saw none of these builds. What they give is that the bytes come from the sources of the base, unless all of those machines were wrong in the same way. They do not give that the compiler is right. No one outside the project has built the compiler that it publishes, with the corrections in it.

## For a claim about the fork itself

Claims such as "no upstream notice was removed" or "the build of AnTT took this long" rest on a different base:

| Trusted part | For which claim | State |
|---|---|---|
| The fork's tools in `guizo/tools` | Provenance, registry, leak scan, links. | Unit tested. Written in Python. Not reviewed by a second person. |
| Git and the forge | That the base tag names upstream's commit, and that history was not rewritten. | Commits and tags are not signed yet. |
| The hosted machines that run the workflows | Every measured number and every green check. | Trusted. Of what they built, only the compiler of the base was [built by others too](#the-compiler-of-the-base-built-by-other-people). |
| The pinned actions | That a job does what the workflow says. | Pinned by commit hash. Their code has not been audited by the fork. |
| The forge's licence detection | The licence column of the registry. | A pointer only. See [LICENSE_POLICY.md](LICENSE_POLICY.md). |
| The maintainer's account | Everything. | One account. Its compromise is not mitigated. |

## Rules

1. A change that adds to either base needs a [decision record](DECISIONS/README.md).
2. Nothing is called verified because its origin was verified. A proof does not travel with a translation.
3. A cached binary or proof is never the evidence for a claim. See [DECISIONS/0005-continuous-integration-without-cost.md](DECISIONS/0005-continuous-integration-without-cost.md).
