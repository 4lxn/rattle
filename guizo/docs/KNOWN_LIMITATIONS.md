# Known limitations

Guizo inherits every limit of its base and adds a few of its own. This page lists what is known. It is not complete: upstream publishes the base as a research preview that is not security audited and has known holes (`README.md:3`, `README.md:6`, `README.md:72`), and only five of the eight topics of the fork's own inventory of the base have been reviewed in full.

## Inherited from the base

Lines marked DOCUMENTED UPSTREAM quote or paraphrase upstream's own text at the cited place. Lines marked INVENTORY come from the fork's [inventory](inventory/README.md), whose readers cite file and line. A second reader has reviewed topics 02, 03, 04, 05 and 06 in full and topic 08 in part; the other topics have not been reviewed yet.

| Limitation | Label | Source |
|---|---|---|
| The surface language has no defined semantics. Proofs are about MIR, so the front end that produces MIR is trusted, and a bug there means the wrong program is verified. | DOCUMENTED UPSTREAM | `README.md:38`, `rattle/docs/THREAT_MODEL.md:22` |
| The front end is best effort and silently miscompiles some programs. | DOCUMENTED UPSTREAM | `rattle/docs/THREAT_MODEL.md:63` |
| No claim is made about time, memory use or side channels. Liveness and constant time cannot be proved. | DOCUMENTED UPSTREAM | `rattle/docs/THREAT_MODEL.md:17`, `README.md:84` |
| A verified program can still abort by running out of stack, heap or threads, and the backend's theorem allows a stack overflow at any call. A program that overflows its stack at once satisfies any contract. | DOCUMENTED UPSTREAM | `rattle/docs/THREAT_MODEL.md:15` |
| A contract about input and output describes the program's system calls, not what ends up on disk. A total program does no input or output. | DOCUMENTED UPSTREAM | `rattle/docs/THREAT_MODEL.md:13`, `rattle/docs/THREAT_MODEL.md:17` |
| Each foreign function's contract becomes an axiom, and one false axiom voids every guarantee, memory safety included. Programs with foreign code are verified only down to MIR. | DOCUMENTED UPSTREAM | `rattle/docs/THREAT_MODEL.md:45` |
| The `rattle` executable is not verified: it links AnTT and musl, and AnTT is built by the Rust toolchain. Theorems about the compiler's source do not strictly carry over to it. | DOCUMENTED UPSTREAM | `README.md:73`, `rattle/docs/THREAT_MODEL.md:26` |
| The trusted base is large: AnTT's kernel, elaborator and cache, the front end, the definitions and theorem statements, the standard library's contracts, the machine model, the driver, Bazel and the build rules. No person has read AnTT's kernel line by line. | DOCUMENTED UPSTREAM | `rattle/docs/THREAT_MODEL.md:19-27` |
| Caches are trusted. AnTT has accepted false statements because of stale files, and a check does not defend against hostile build files or forged caches. | DOCUMENTED UPSTREAM | `rattle/docs/THREAT_MODEL.md:53`, `README.md:75` |
| The proofs end at a model of x86 and Linux whose match with real systems is tested, not proved. The tests run on the Lean version of the model, and the AnTT version used by the proofs is assumed to be equivalent. | DOCUMENTED UPSTREAM | `README.md:74`, `rattle/docs/THREAT_MODEL.md:24`, `rattle/docs/THREAT_MODEL.md:41` |
| The model assumes an x86-64-v3 processor and a kernel that behaves as Linux 6.18 intends. Nothing checks these assumptions at run time. | DOCUMENTED UPSTREAM | `rattle/docs/THREAT_MODEL.md:33` |
| Five kinds of known holes are listed, with more in the details: stale caches, custom axioms, editing during a build, contracts that mislead, and libraries that are not linked into a verified program. | DOCUMENTED UPSTREAM | `rattle/docs/THREAT_MODEL.md:51-59` |
| An audit by AI agents found dozens of bugs in the front end, foreign code support and contracts. Some are open and unlisted, and upstream says to expect more. | DOCUMENTED UPSTREAM | `rattle/docs/THREAT_MODEL.md:67` |
| A program built without proofs has no guarantee at all. | DOCUMENTED UPSTREAM | `README.md:76` |
| Upstream is not maintained and accepts no contributions, so a defect found there is fixed here or not at all. | DOCUMENTED UPSTREAM | `README.md:3` |
| The only target is x86-64 Linux. Without foreign code the executable is static and has no C library. | INVENTORY | [inventory/03-backend-bootstrap-tcb.md](inventory/03-backend-bootstrap-tcb.md) |
| The machine model takes the answer of a socket system call from a world that a proof has to bring, after a few checks and marshalling of its own. The network is not modelled, and under `x86-model/` no world that describes sockets and no proof about a program that uses them was found. | INVENTORY | [inventory/06-x86-model.md](inventory/06-x86-model.md) |
| Neither the compiler nor hand written assembly (`asm fn`) has AES, SHA or ADX instructions. | INVENTORY | [inventory/03-backend-bootstrap-tcb.md](inventory/03-backend-bootstrap-tcb.md) |
| There is no package registry, and upstream publishes no compiler binary. | INVENTORY | [inventory/07-build-test-tooling.md](inventory/07-build-test-tooling.md) |
| Performance evidence is thin: one benchmark suite with results labelled preliminary and no committed raw timings. | INVENTORY | [inventory/03-backend-bootstrap-tcb.md](inventory/03-backend-bootstrap-tcb.md) |
| The repository has no continuous integration of its own. | INVENTORY | [inventory/07-build-test-tooling.md](inventory/07-build-test-tooling.md) |
| The library has no cryptography. The hashing code found in it is SipHash-1-3 and a fold hasher, and the only source of randomness that it offers is the kernel's `getrandom` call. | INVENTORY | [inventory/04-library-runtime-os.md](inventory/04-library-runtime-os.md) |
| The system calls a program may make are a closed list of 301 names. Raw, packet and netlink sockets, `io_uring`, batched send and receive, and every control call for virtual network devices are outside it. | INVENTORY | [inventory/04-library-runtime-os.md](inventory/04-library-runtime-os.md) |
| A system call's contract says which call was made and with which arguments, for a caller that states which calls its program makes; any other caller learns only that such a call could give the result. Sockets, clocks and `sleep` need an unconfined function, and no claim about input and output covers a socket operation. | INVENTORY | [inventory/04-library-runtime-os.md](inventory/04-library-runtime-os.md) |
| The library has no event loop, executor or reactor. `async` and the future traits exist, and the only executor found is a test program. | INVENTORY | [inventory/04-library-runtime-os.md](inventory/04-library-runtime-os.md) |
| A panic aborts the process and nothing unwinds. In code written in the Rust dialect, an overflow or a bad index on untrusted input therefore stops the program. | INVENTORY | [inventory/01-language-surface.md](inventory/01-language-surface.md) |
| There is no package manager, no build scripts and no procedural macros. | INVENTORY | [inventory/01-language-surface.md](inventory/01-language-surface.md) |
| AnTT's deciding kernel is unproved, and upstream's soundness record has 260 open rows. Eight of them are of the kind that upstream names a false statement admitted as checked, which also counts an axiom left unlisted. One of the eight, C125, is corrected in the fork, and so are a part of E291 and three members of the class E280, which are E302, R89 and E172 ([DIVERGENCES.md](DIVERGENCES.md)). The class and the rest of E291 stay open. | INVENTORY | [inventory/05-antt.md](inventory/05-antt.md) |
| Upstream says its lists of ported and followed code are not known to be complete. | INVENTORY | [inventory/08-licensing-provenance.md](inventory/08-licensing-provenance.md) |

## Of the fork

| Limitation | State |
|---|---|
| A baseline that rests on tests. The original compiler was built twice by this project, with the same bytes. It has proved two small programs ([SMALL_PROGRAM.md](SMALL_PROGRAM.md)). Of the tests that upstream has for it, 4,392 passed on 2026-12-23 and none failed. Three did not build, for a reason that is known, and the proofs of its own three programs were accepted whole ([TESTING.md](TESTING.md#what-runs-when-someone-asks-for-the-original-tests)). The second build is a resumed one: the uninterrupted attempt ran out of time in stage 2. No theorem covers it. | See [STATUS.md](STATUS.md#blocked) |
| The compiler to download is an early one. It runs on x86-64 Linux alone, on a processor with AVX2, and was tried on four systems. The compiler of the base built its first stage, so whoever uses it trusts that one too. Nobody has audited either, and no theorem covers them. The commands that come with it handle one crate at a time. | [its page](../toolchain/README.md), [DECISIONS/0008](DECISIONS/0008-a-compiler-to-download.md) |
| The bootstrap from nothing was measured for time only. Its peak memory and its use of swap are not known, on a machine with less memory than upstream documents for one of its steps. The script records them since 2026-12-21. Three builds of 2026-12-22, with a compiler that was already built for stage 1, left at least 7.9 GiB of 15.6 available and used no swap. Stage 1 from nothing, where that step is, has not been measured so. | [BENCHMARKS.md](BENCHMARKS.md#what-the-workflows-measure) |
| The bootstrap does not always fit one run of a free machine. One run finished in 14,682 seconds. Another was stopped in stage 2 by its limit of 320 minutes, after a stage 1 that took 49 percent more time. Whether a build finishes without interruption depends on which machine the forge hands out. A run can now give up after a slow stage 0 and start again, which is a HYPOTHESIS about stage 0 resting on four samples: 793 seconds on the machine that finished, 918 on the one that did not, and 805 and 799 on two that built only part of the stages. | [BENCHMARKS.md](BENCHMARKS.md#the-second-run-which-did-not-finish) |
| The tree does not check out on Windows, and a checkout without symbolic links is not a faithful copy. | Open |
| The fork's tools are written in Python, not in Guizo. The decision ends when a Guizo compiler runs in continuous integration. One has run there since 2026-12-22. The first tool, `check_windows_paths`, is [ported and proved](../programs/README.md), but for two of its rules. The check of every change asks it about the spelling of each path, next to the Python version, which stays until those two are ported. A change that alters the program or the library under it is checked by the Python version alone, until a run of `programs` has proved the program again. The other tools are still to be ported. | [DECISIONS/0004-tools-in-python-for-now.md](DECISIONS/0004-tools-in-python-for-now.md) |
| The leak scan uses generic patterns. It does not replace review. | Open |
| The provenance guard checks notices line by line. It cannot judge whether a rewritten file still honours its licence. | Open |
| Licence data in the registry is what the forge detects. It is a pointer, not a legal review. | [LICENSE_POLICY.md](LICENSE_POLICY.md) |
| Three of the eight inventory topics have not had a full review by a second reader, and one of the three has had a partial one. In the five full reviews, between about one claim in six and more than one claim in four needed a correction. | [inventory/README.md](inventory/README.md) |

## What this means

Nothing built with Guizo today should be relied on for the safety of a person. The purpose of the project is to earn that trust with proofs and measurements, and this page will say when it has.
