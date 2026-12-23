# The formal x86 processor and Linux process model

- Baseline commit: `3237c1496bb7566637d2bacf51c67d8c984d4e56` (fork of `anthropics/rattle`, fork name Guizo)
- Inventory date: 2026-12-20
- Scope: everything under `x86-model/` (`x86`, `x86-user`, `x86-run`, `x86-demo`, `x86-examples`, `third_party`, and the top-level build files)
- Method: read-only audit of documentation, directory listings and key source files. Nothing was built, type-checked or executed. "Proved" below means that a proof term exists in the source and that the build is designed to reject gaps; the proofs were not re-checked for this inventory.
- Labels: VERIFIED (the code, proof or test that shows it was read), DOCUMENTED UPSTREAM (stated by upstream documentation, not independently checked), UNKNOWN (could not be determined), ABSENT (searched for and not found; the search is stated).
- Abbreviation used in evidence: `MAPS/` stands for `x86-model/third_party/xed/x86/lean/X86/Decode/Map/` (the decode tables; the files of the same names under `x86-model/x86/lean/X86/Decode/Map/` are symbolic links to them).

## Summary

1. `x86-model/` holds a formal small-step semantics of x86-64 machines (`x86`) and of a process under Linux 6.18 (`x86-user`), each written twice: in Lean 4 (the source of truth, also used by the runner) and in AnTT (a hand-mirrored twin). No tool checks that the two versions mean the same.
2. Instruction coverage is broad: legacy code, SSE to SSE4.2, AVX, AVX2, FMA, BMI, ADX, AVX-512, AVX10.2, APX, AMX, AES-NI and VAES, SHA-1/SHA-256/SHA-512, SM3/SM4, PCLMULQDQ, GFNI, RDRAND/RDSEED, CET, VMX and SVM. Starting a transaction (TSX) and using Key Locker or MPX leave user code stuck; retired extensions are omitted.
3. Memory is a per-agent store-buffer model that allows behaviours plain x86-TSO does not, through named choices; theorems relate it to the reference models Ex86 and x86-TSO. The machine has `n` processors; Linux threads each get their own store buffer.
4. Eighteen metatheorems are stated in Lean (12 machine, 6 process) with no `sorry`, no extra axioms and a build-time gate. None says what a particular instruction does.
5. That real chips and real Linux behave as the model says is "tested, not proved", under 44 chip assumptions (A1 to A49), 20 Linux assumptions (L1, L3 to L21) and 11 classes of undefined acts. The test suites are not in the repository.
6. The Linux model names 320 system calls: 45 have a case in the kernel model and no world row (mmap, clone, futex and so on; some of those cases still ask the world, as `execve` and `shmat` do) and 275 have typed rows through which a "world" answers (sockets, epoll, clocks, getrandom, files).
7. Networking: socket calls exist as world rows for six address families, but the network is not modelled. A proof must bring its own `World`. No socket world, no proof about a socket program and no program logic beyond one thread with `write` and `exit_group` exists under `x86-model/`.
8. `x86-run` executes Linux binaries on the model (about 250,000 instructions per second upstream figure) and boots Linux; it proves only that each state it holds is reachable in the model, not the output.
9. `x86-demo` is a verified compiler of arithmetic expressions to ELF, proved in Lean only.
10. Build needs Lean 4.33.1 (no Mathlib), the AnTT checker from this repository, and a C compiler plus x86-64 Linux for the runner.

## Inventory table

| Capability | Status | Classification | Evidence | Notes |
|---|---|---|---|---|
| Machine semantics in Lean (`x86 cfg` as a labelled transition system) | exists | VERIFIED | `x86-model/x86/lean/X86/Model.lean`; 415 Lean files under `x86-model/x86/lean` (414 under `X86/` and the root `X86.lean`) | Source of truth (`x86-model/x86/README.md:3`) |
| Machine semantics in AnTT | exists | VERIFIED | 459 `.antt` files under `x86-model/x86/antt`; `x86-model/x86/antt/antt-project.json` | Files read, not checked with `antt` here |
| Mechanical check that Lean and AnTT definitions agree | missing | DOCUMENTED UPSTREAM | `x86-model/x86/antt/README.md:30` | Mirroring is manual |
| SSE to SSE4.2, AVX, AVX2, FMA, BMI, ADX | exists | VERIFIED | `MAPS/Map0F.lean:446`, `MAPS/Map0F38.lean:36,249-251,736,867,889-895` | One table line often covers the SSE, VEX and EVEX forms |
| AVX-512 (F, VL, BW, VNNI and others) | exists | VERIFIED | `x86-model/x86/lean/X86/Decode/Line.lean:162-188`; `MAPS/Map0F38.lean:370,451`; `MAPS/Map0F3A.lean:172` | Lines built with `evexAt` require AVX-512F; the builders `evexWhen`, `vexOrApx` and `map4` do not add it (`x86-model/x86/lean/X86/Decode/Line.lean:111-117,158-164,172-173`) |
| AVX10.2, APX, AMX | exists | VERIFIED | `x86-model/x86/lean/X86/Config/Feature.lean:143,178-179`; `MAPS/Map4.lean:299`; `MAPS/Map0F38.lean:348` | Upstream ran no chip on APX, AVX10.2 or the newer AMX instructions (`x86-model/x86/docs/CLAIM.md:86`) |
| AES-NI and VAES | exists | VERIFIED | `MAPS/Map0F38.lean:831-852`; `x86-model/x86/lean/X86/Insn/Simd/Crypto.lean` | 128, 256 and 512 bit forms |
| SHA-1 and SHA-256 instructions | exists | VERIFIED | `MAPS/Map0F38.lean:772-793`; `MAPS/Map0F3A.lean:414` | |
| SHA-512, SM3, SM4 instructions | exists | VERIFIED | `MAPS/Map0F38.lean:784-795,821-830` | Never run on a chip by upstream (`x86-model/x86/docs/CLAIM.md:83-89`) |
| PCLMULQDQ, VPCLMULQDQ, GFNI | exists | VERIFIED | `MAPS/Map0F3A.lean:265-270`; `MAPS/Map0F38.lean:796` | |
| RDRAND and RDSEED | exists | VERIFIED | `MAPS/Map0F.lean:969-974`; `x86-model/x86/lean/X86/Insn/System/SystemInstr.lean:142-143`; `x86-model/x86/lean/X86/Machine/Step.lean:139` | Any 64-bit value or failure; no entropy statement |
| RDTSC and RDTSCP | exists | VERIFIED | `MAPS/Map0F.lean:133,334` | Value comes from the platform or world |
| Transactions (TSX) | partial | DOCUMENTED UPSTREAM | `x86-model/x86/docs/COVERAGE.md:18-28`; decode line at `MAPS/OneByte.lean:287` | Decoded, but starting a transaction is stuck |
| Key Locker, MPX | partial | DOCUMENTED UPSTREAM | `x86-model/x86/docs/COVERAGE.md:18-28`; `MAPS/Map0F38.lean:813-851` | Decoded, stuck for user code |
| Retired extensions (XOP, LWP, FMA4, TBM, 3DNow!, Xeon Phi AVX-512 subsets) | missing | VERIFIED | `x86-model/x86/lean/X86/Decode/Unmodelled.lean` | Bytes that the decoder rejects become `.unmodelled` when the processor may give the opcode a meaning that the model omits (lines 28-41 of that file; `x86-model/x86/lean/X86/Decode/Decoder.lean:156`) |
| Store-buffer memory model, with behaviours beyond plain x86-TSO | exists | VERIFIED | `x86-model/x86/lean/X86/Machine/Memory.lean`; `x86-model/x86/docs/MEMORY.md:9-60` | Each way of differing from plain TSO is covered by a `Choice`, a fixed rule, an assumption or a stuck state (`x86-model/x86/docs/MEMORY.md:3`) |
| A theorem that runs of the machine are x86-TSO | missing | DOCUMENTED UPSTREAM | `x86-model/x86/docs/THEOREMS.md:17` | Parts exist (`RunsAreEx86`, `Ex86IsTso`); combining them is left to the client |
| Multiprocessor machine (`n` processors) | exists | VERIFIED | `x86-model/x86/lean/X86/Machine/Machine.lean`; `x86-model/x86/example/X86Example/StoreBuffering.lean` | |
| Paging, interrupts, x2APIC, CET, VMX, SVM | exists | DOCUMENTED UPSTREAM | `x86-model/x86/docs/COVERAGE.md:7-12` | Not read in depth for this inventory |
| Encoder with round-trip theorems | exists | VERIFIED | `x86-model/x86/lean/X86/Theory/Theorems.lean`; `x86-model/x86/lean/X86/Proofs/Encode/RoundTrip.lean:97-115` | Limits in `x86-model/x86/docs/THEOREMS.md:21-27` |
| Executable interpreter proved exact against the relation | exists | VERIFIED | `x86-model/x86/lean/X86/Proofs/Interp.lean:301`; `x86-model/x86-user/lean/X86User/Proofs/Interp.lean:307` | |
| Proof that an instruction matches hardware | missing | DOCUMENTED UPSTREAM | `x86-model/x86/docs/THEOREMS.md:5`; `x86-model/x86/docs/CLAIM.md:16-27` | Tested, not proved |
| Hardware and Linux test suites in the repository | missing | ABSENT | Search described in section 12 | Upstream says it of the chip tests (`x86-model/x86/docs/CLAIM.md:16`); it describes its Linux tests without saying where they are (`x86-model/x86-user/docs/CLAIM.md:331`) |
| Linux process model (kernel as a parameter, world as an automaton) | exists | VERIFIED | `x86-model/x86-user/lean/X86User/Linux/Kernel.lean:159-175`; `x86-model/x86-user/lean/X86User/Machine/World.lean` | Linux 6.18 |
| System call table (320 names) | exists | VERIFIED | `x86-model/x86-user/lean/X86User/Abi/Sysno.lean` | 46 of Linux's 366 have no entry (`x86-model/x86-user/docs/COVERAGE.md:31-39`) |
| Socket system calls | partial | VERIFIED | `x86-model/x86-user/lean/X86User/Linux/External/Rows.lean:408-466`; `x86-model/x86-user/lean/X86User/Linux/External/Signature.lean:315` | World rows, behind a family check and marshalling in the kernel model (`x86-model/x86-user/lean/X86User/Linux/Syscalls.lean:167-175`); six families; no network model |
| epoll | partial | VERIFIED | `x86-model/x86-user/lean/X86User/Linux/External/Rows.lean:339-350` | World rows; the three wait calls may be cut with EINTR (lines 344-350), and `epoll_wait` may fail with it though no handler ran (`x86-model/x86-user/docs/COVERAGE.md:171`) |
| clock_gettime and other clocks | partial | VERIFIED | `x86-model/x86-user/lean/X86User/Linux/External/Rows.lean:508-519`; `x86-model/x86-user/lean/X86User/Abi/Vdso.lean` | Monotonicity is not promised (`x86-model/x86-user/docs/COVERAGE.md:170`) |
| getrandom | partial | VERIFIED | `x86-model/x86-user/lean/X86User/Linux/External/Rows.lean:51-54`; `x86-model/x86-user/lean/X86User/Linux/Vdso.lean` | Bytes are whatever the world gives |
| futex | exists | VERIFIED | `x86-model/x86-user/lean/X86User/Linux/Syscalls.lean:102-103`; `x86-model/x86-user/lean/X86User/Linux/Futex.lean` | Modelled in the kernel; some operations excluded |
| mmap, mprotect, munmap, brk, mremap, madvise | exists | VERIFIED | `x86-model/x86-user/lean/X86User/Linux/Syscalls.lean:47-70` | Modelled in the kernel |
| clone, clone3, fork, threads | exists | VERIFIED | `x86-model/x86-user/lean/X86User/Linux/Syscalls.lean:85-91`; `x86-model/x86-user/lean/X86User/Linux/Fork.lean:24-28` | Threads need the full thread flag set |
| Timers (timerfd, POSIX timers, nanosleep) | partial | VERIFIED | `x86-model/x86-user/lean/X86User/Linux/External/Rows.lean:360-364,492-500,521-532` | A wait may end before its time |
| io_uring, ptrace, bpf, perf_event_open, userfaultfd | missing | ABSENT | Search described in section 9; `x86-model/x86-user/docs/COVERAGE.md:31-39` | |
| TUN and TAP devices | missing | ABSENT | Search described in section 9 | A descriptor of an unlisted kind is an undefined act (U1) |
| Model of the network itself (TCP/IP, peers, packets) | missing | ABSENT | Search described in section 15 | Supplied by the client as a `World` |
| Statement form for program correctness (`Correct`) | exists | VERIFIED | `x86-model/x86-user/lean/X86User/Correct.lean` | Parametrised by host, allocator, scope and world |
| Program logic for process proofs | partial | DOCUMENTED UPSTREAM | `x86-model/x86-demo/README.md` | One thread, integer registers, `write`, `exit_group` |
| Proof about a program that uses sockets | missing | ABSENT | Search described in section 15 | |
| Theorem relating `x86-user` steps to `x86` machine steps | missing | DOCUMENTED UPSTREAM | `x86-model/x86-user/README.md:5` | |
| Proof that an operating system matches the interface | missing | DOCUMENTED UPSTREAM | `x86-model/x86-user/README.md:11` | |
| Runner for Linux binaries (`x86-run`) | exists | VERIFIED | `x86-model/x86-run/lakefile.lean`; `x86-model/x86-run/X86Run/Run/Host/Outside.lean:16-70` | Speed figure is DOCUMENTED UPSTREAM |
| Booting Linux on the model | exists | DOCUMENTED UPSTREAM | `x86-model/x86-run/docs/BOOT.md` | Not run here |
| Verified compiler demo | exists | VERIFIED | `x86-model/x86-demo/X86Demo/Compiler.lean`; `x86-model/x86-demo/X86Demo/Proofs/Correct.lean:221` | Lean only |
| Example runs (nginx, gcc, python and others) | exists | DOCUMENTED UPSTREAM | `x86-model/x86-examples/README.md` | Scripts; "weak tests" by upstream's own words |
| Statements about side channels or constant time | missing | DOCUMENTED UPSTREAM | `x86-model/x86/docs/CLAIM.md:16-27` | The model is silent on side channels |
| Build files (Lake, toolchain pin, scripts) | exists | VERIFIED | `x86-model/lakefile.lean`; `x86-model/lean-toolchain`; `x86-model/build_all.sh`; `x86-model/env.sh` | |
| Licences of third party parts | exists | VERIFIED | `x86-model/third_party/*/LICENSE`; `x86-model/x86/NOTICE`; `x86-model/x86-user/NOTICE`; `x86-model/x86-run/NOTICE` | Apache-2.0 for XED and Lean 4 and a public-domain dedication for SplitMix64; Cephes has a readme and no licence file (section 3) |

## Details per topic

### 1. Structure of `x86-model/`

- VERIFIED. File counts from the git index at the baseline commit: `x86` 894, `x86-user` 244, `x86-run` 52, `x86-demo` 35, `x86-examples` 50, `third_party` 102. By extension over the whole subsystem: 639 `.lean`, 633 `.antt`, 26 `.md`, 14 `.sh`, 6 `.c`, 3 `.h`, 3 `.S`.
- DOCUMENTED UPSTREAM. Roles (`x86-model/README.md:5-11`): `x86` is the machine (decoder, encoder, instructions, memory order, paging, interrupts, virtual machines) in Lean and AnTT; `x86-user` is "Processes under Linux" on top of the machine, in Lean and AnTT; `x86-run` runs binaries and boots Linux on the model, Lean only; `x86-examples` are scripts; `x86-demo` is a small verified compiler, Lean only.
- VERIFIED. 98 entries under `x86-model/` are symbolic links (git mode 120000). They point into `x86-model/third_party/`: the nine decode maps `x86-model/x86/{lean,antt}/X86/Decode/Map/*`, the 34 encode maps `x86-model/x86/{lean,antt}/X86/Encode/Map/*`, the AnTT `X86/Init*` and `X86/Std/*` files, and `x86-model/x86-run/X86Run/Fast/SplitMix64.lean`. On a checkout without symlink support these appear as one-line text files holding the target path.
- VERIFIED. Approximate sizes in the working tree (linked files counted once, under `third_party`): machine Lean 53,487 lines, machine AnTT 96,851 lines, process Lean 18,475 lines, process AnTT 30,404 lines, XED-derived Lean tables 7,460 lines, runner Lean 6,049 lines, demo 4,484 lines.

### 2. Build requirements

- VERIFIED. Lean toolchain pin is `leanprover/lean4:v4.33.1` in all five `lean-toolchain` files (`x86-model/lean-toolchain:1`, `x86-model/x86/lean/lean-toolchain`, `x86-model/x86-user/lean/lean-toolchain`, `x86-model/x86-run/lean-toolchain`, `x86-model/x86-demo/lean-toolchain`).
- VERIFIED. No external Lean dependency: the root `lakefile.lean` only `require`s the four local packages by path (`x86-model/lakefile.lean:9-12`), `lake-manifest.json` lists only `type: "path"` packages (`x86-model/lake-manifest.json:4-31`), and the per-package lakefiles require only each other (`x86-model/x86-user/lean/lakefile.toml:6-8`, `x86-model/x86-demo/lakefile.toml:6-12`, `x86-model/x86-run/lakefile.lean:8`). Mathlib is not a dependency of this subsystem.
- VERIFIED. The root default target builds `@x86`, `@x86-user`, `@x86-demo`, and `@x86-run` only when the platform string starts with `x86_64` and contains `linux` (`x86-model/lakefile.lean:15-22`).
- VERIFIED. `build_all.sh` runs `lake build` in `x86/lean`, `x86-user/lean`, `x86-run` (only if `uname -sm` is `Linux x86_64`) and `x86-demo`, then `antt check x86/antt/X86` and `antt check x86-user/antt/X86User` (`x86-model/build_all.sh:7-12`).
- VERIFIED. `env.sh` must be run as a command (it refuses to be sourced, `x86-model/env.sh:7`), when `ANTT_HOME` is set requires it to be an absolute path with `lib/native` and either `bin/antt` or `target/release/antt`, prepends that to `PATH`, and creates the symlink `x86-model/antt.lib -> $ANTT_HOME/lib` (`x86-model/env.sh:11-18`); when it is unset, `antt` comes from `PATH` and the script only warns, if the link is missing, that `antt` will not find its libraries (`x86-model/env.sh:19-21`; `x86-model/README.md:21`). The AnTT projects mount `std` and `native` through that link (`x86-model/x86/antt/antt-project.json`, `x86-model/x86-user/antt/antt-project.json`).
- VERIFIED. `x86-run` compiles four C files (`host.c`, `confine.c`, `maps.c`, `timers.c`) with `cc -O2 -fPIC -Wall -Wextra -Werror` and links them into the `x86-run` executable (`x86-model/x86-run/lakefile.lean:12-37`). It is the only lakefile under `x86-model/` that names `cc`, and upstream lists a C compiler among the needs of `x86-run` (`x86-model/README.md:27`).
- DOCUMENTED UPSTREAM. "`x86-run` needs x86-64 Linux and a C compiler, and Linux 6.7 or later to run processes" (`x86-model/README.md:27`). `lake env leanchecker X86` re-checks every proof and "takes about 2.5 GB of memory for each thread" (`x86-model/x86/README.md:83`).
- UNKNOWN. Wall-clock time and memory of a full `lake build` plus `antt check` of this subsystem: not stated in the files read and not measured (no build was run).

### 3. Licenses of third party parts

- VERIFIED. `x86-model/third_party/xed/LICENSE` is the Apache License 2.0 text; `x86-model/x86/NOTICE` states the opcode maps in `X86/Decode/Map` and `X86/Encode/Map` "were adapted from the data files of Intel XED v2024.05.20 ... licensed under the Apache License, Version 2.0" and are modified (filtered, regrouped, extended, rewritten in Lean and AnTT), plus one fact from XED v2026.07.15. The folder holds 43 Lean and 43 AnTT files (9 decode maps and 34 encode maps each).
- VERIFIED. `x86-model/third_party/lean4/LICENSE` is Apache 2.0; `x86-model/x86/NOTICE` states the AnTT `X86/Init` and `X86/Std` "restate definitions of the core library of Lean 4.33.1" (11 AnTT files).
- VERIFIED. `x86-model/third_party/splitmix64/LICENSE` is a public-domain dedication by Sebastiano Vigna plus a permissive no-warranty grant; `x86-model/x86-run/NOTICE` attributes the runner's random numbers to SplitMix64.
- VERIFIED. `x86-model/third_party/cephes/readme` is the Cephes author's note ("may be used freely but it comes with no support or guarantee"); `x86-model/x86/NOTICE` says only "Some formula shapes in X86/Chip/AmdFunctions follow the Cephes Mathematical Library" and that the constants were fitted to chip outputs. No Cephes source file is vendored (the folder holds the readme only).
- VERIFIED. `x86-model/x86-user/NOTICE` states that `X86User/Abi` and `X86User/Linux` use the names and numbers of the Linux system-call interface (headers are GPL-2.0 WITH Linux-syscall-note) and about 25 other Linux constants, and that "No file of Linux is included."
- VERIFIED. `x86-model/x86/NOTICE` also says facts about chips, errata and hypervisor assumptions were taken from the sources of Linux/KVM, Xen, kvm-unit-tests (GPL-2.0), VirtualBox (GPL-3.0), illumos (CDDL), FreeBSD, NetBSD and OpenBSD. This is a statement about facts, not about copied code.
- VERIFIED. First-party source files carry `Copyright 2026 Anthropic PBC` and `SPDX-License-Identifier: Apache-2.0` headers (for example `x86-model/build_all.sh:2-3`, `x86-model/x86-user/lean/X86User/Abi/Sysno.lean:1-2`). A search of the baseline tree found no `.lean`, `.antt`, `.sh`, `.c`, `.h` or `.S` file outside `third_party` that lacks either line; the Markdown files carry no SPDX line.

### 4. The Lean side, the AnTT side, and how they are kept in agreement

- DOCUMENTED UPSTREAM. The machine is "written twice: in Lean (`lean/`, the source of truth) and in AnTT" (`x86-model/x86/README.md:3`).
- VERIFIED. File sets: machine 414 Lean files under `X86/` against 459 AnTT files; process model 107 Lean files under `X86User/` against 117 AnTT files (each Lean package also has a root file, `X86.lean` or `X86User.lean`). AnTT-only files are index files named `Lib`, the restated Lean core (`Init`, `Std`), `Proofs/Unfold`, the 23 files of the machine's `Proofs/Encode/Terms` and, for the process model, `Proofs/Basics`. Lean-only files include `Base/Trie`, `Proofs/Encode/Forms/*`, `Proofs/Encode/Lines/*`, `Proofs/Instances`, `X86User/Exec/Compiled` and `X86User/Proofs/Tactic`.
- DOCUMENTED UPSTREAM. The agreement is maintained by hand: "Each file mirrors the Lean file of the same name. ... To change one, change the Lean file and make the same change here. No check here shows that a definition means the same as its Lean twin, and the runner uses the Lean." (`x86-model/x86/antt/README.md:30`).
- VERIFIED. What the build does check is each side separately: `lake build` for the Lean packages and `antt check` for the two AnTT projects (`x86-model/build_all.sh:7-12`). Neither command compares the two.
- VERIFIED. Lean hygiene: a search of every `.lean` file under `x86-model/` for `sorry`, a top-level `axiom` declaration, `native_decide` and `implemented_by` found no match. The only `@[extern]` declarations are the host shim in `x86-model/x86-run/X86Run/Run/Host/Outside.lean:16-70`.
- VERIFIED. A build-time gate exists: `checkProved` fails the build unless every statement in `Theorems` has a public proof that depends only on the axioms `propext`, `Classical.choice` and `Quot.sound`, and every file is imported; its own comment says "This catches slips, not hostile code." (`x86-model/x86/lean/X86/Proofs/Proved.lean`). It is invoked for `X86`, `X86User`, `X86Demo` and `X86Run` (`x86-model/x86-user/lean/X86User/Proofs/Proved.lean`, `x86-model/x86-demo/X86Demo/Proofs/Proved.lean`, `x86-model/x86-run/X86Run/Run/Proofs/Proved.lean`).
- VERIFIED. The AnTT project files list no axioms (`x86-model/x86/antt/antt-project.json`, `x86-model/x86-user/antt/antt-project.json`).
- DOCUMENTED UPSTREAM. "AnTT refuses holes, and axioms that `antt-project.json` does not list; it lists none. AnTT trusts its native arithmetic on numerals." The AnTT version is untruncated and constructive where the Lean version uses propositions and classical logic (`x86-model/x86/antt/README.md`).
- DOCUMENTED UPSTREAM. "Only Lean checks that each system call has a number." (`x86-model/x86-user/antt/README.md`).

### 5. Instruction coverage

- DOCUMENTED UPSTREAM. Modelled: 64-bit, compatibility, protected, virtual-8086 and real modes (real mode without A20 masking); write-back memory with all paging modes, protection keys, LAM/UAI, LASS; x2APIC, FRED, user interrupts; "User instructions: through AVX10.2, APX and AMX (with XFD)"; CET; debugging; VMX and SVM (`x86-model/x86/docs/COVERAGE.md:7-12`). Not modelled: device memory (so xAPIC and I/O APIC), memory types, machine checks, system management mode (`x86-model/x86/README.md:5`).
- VERIFIED. The decoder is table driven. The nine decode maps total 3,962 lines and carry 1,739 lines with a mnemonic comment covering 1,320 distinct mnemonics (counted by text search of `MAPS/*.lean`). One line usually covers the legacy, VEX and EVEX encodings of an instruction and is commented with the legacy mnemonic.
- VERIFIED. How extensions are gated: `sse needs` is the legacy 128-bit form; `vexInt` means "AVX at 128 bits, AVX2 at 256"; `evexAt` adds AVX-512F to a line's own features, and `evex` and `evex256Up` also ask for AVX-512VL at vector lengths below 512; the other EVEX builders (`evexWhen`, `vexOrApx`, and `map4` for APX) carry their own conditions and do not add AVX-512F (`x86-model/x86/lean/X86/Decode/Line.lean:100-204`, in particular `:111-117`, `:152-153`, `:158-164`, `:170-179`). Feature bits are CPUID positions (`x86-model/x86/lean/X86/Config/Feature.lean`).

| Extension | Classification | Evidence | Notes |
|---|---|---|---|
| SSE, SSE2 | VERIFIED | `MAPS/Map0F.lean:446` (ADDPD with `sse [.sse2]`, VEX and EVEX forms), `MAPS/Map0F.lean:1113` (PADDD) | |
| SSSE3, SSE4.2 | VERIFIED | `MAPS/Map0F38.lean:36` (PSHUFB), `MAPS/Map0F38.lean:867` (CRC32) | |
| AVX, AVX2, FMA | VERIFIED | `MAPS/Map0F38.lean:251` (VPERMD with `vex256 [.avx2]`; lines 247-249 are EVEX forms of VPERMD and VPERMQ), `MAPS/Map0F38.lean:736` (VFMADD231PD) | |
| AVX-512 | VERIFIED | `MAPS/Map0F3A.lean:172` (VPTERNLOGD), `MAPS/Map0F38.lean:370` (VPDPBUSD, VNNI), `MAPS/Map0F38.lean:451` (VP2INTERSECTD) | Feature bits `avx512f`, `avx512bw`, `avx512vl` at `x86-model/x86/lean/X86/Config/Feature.lean:93,105-106` |
| AVX10, APX, AMX | VERIFIED | `x86-model/x86/lean/X86/Config/Feature.lean:143,178-179`; `MAPS/Map4.lean:299` (PUSH2); `MAPS/Map0F38.lean:348` (TILELOADD) | Upstream ran no chip on APX, AVX10.2 or the newer AMX instructions (`x86-model/x86/docs/CLAIM.md:86`) |
| AES-NI, VAES | VERIFIED | `MAPS/Map0F38.lean:831` (AESIMC), `:837-839` (AESENC: `sse [.aes]`, `vex128 [.aes, .avx]`, `vex256 [.vaes]`, `evex [.vaes]`), `:842` (AESENCLAST), `:847` (AESDEC), `:852` (AESDECLAST); semantics in `x86-model/x86/lean/X86/Insn/Simd/Crypto.lean` | Also AESKEYGENASSIST in `Crypto.lean` |
| SHA-1, SHA-256 (SHA-NI) | VERIFIED | `MAPS/Map0F38.lean:772-793` (SHA1NEXTE, SHA1MSG1/2, SHA256RNDS2, SHA256MSG1/2 with `sse [.sha]`), `MAPS/Map0F3A.lean:414` (SHA1RNDS4) | |
| SHA-512, SM3, SM4 | VERIFIED | `MAPS/Map0F38.lean:784-795` (VSHA512RNDS2/MSG1/MSG2), `:821-830` (VSM3MSG1/2, VSM4KEY4/RNDS4) | Never run on a chip by upstream |
| PCLMULQDQ, VPCLMULQDQ | VERIFIED | `MAPS/Map0F3A.lean:265-270` | |
| GFNI | VERIFIED | `MAPS/Map0F38.lean:796` (GF2P8MULB); `x86-model/x86/lean/X86/Insn/Simd/Crypto.lean` (`gf2p8mulb`, `gf2p8affine`) | |
| ADX, BMI2 (big-number arithmetic) | VERIFIED | `MAPS/Map0F38.lean:889-892` (ADCX, ADOX), `:895` (MULX) | POPCNT, LZCNT, TZCNT, PEXT, PDEP, ANDN, RORX, SARX, BZHI, MOVBE also found by mnemonic search |
| RDRAND, RDSEED | VERIFIED | `MAPS/Map0F.lean:969-970` and `:973-974`; `x86-model/x86/lean/X86/Insn/System/SystemInstr.lean:142-143` asks the platform; `x86-model/x86/lean/X86/Machine/Step.lean:139` lets the answer be any value or none | |
| RDTSC, RDTSCP, CPUID, XGETBV | VERIFIED | `MAPS/Map0F.lean:334`, `:133`, `:816`, `:91` | |
| SYSCALL, FS/GS base, fences, CMPXCHG16B | VERIFIED | `MAPS/Map0F.lean:161-162`, `:861-865`, `:869-879`, `:953` | |
| TSX | DOCUMENTED UPSTREAM | `MAPS/OneByte.lean:287` (XBEGIN decodes); `x86-model/x86/docs/COVERAGE.md:18-28` ("starting a transaction" is stuck) | |
| Key Locker | VERIFIED | `MAPS/Map0F38.lean:813-820,833-836,840-841,845-846,850-851,918-921` decode to `.confidential (.keyLocker ...)`; stuck by `x86-model/x86/docs/COVERAGE.md:18-28` | |
| XOP, LWP, FMA4, TBM, 3DNow!, AVX-512 PF/ER/4VNNIW/4FMAPS | VERIFIED | `x86-model/x86/lean/X86/Decode/Unmodelled.lean` (`retiredFeatures`, `xeonPhiFeatures`) | Omitted on purpose |

- DOCUMENTED UPSTREAM. Stuck for user code: memory that is not write-back RAM, changed code without synchronisation, starting a transaction, calling a hypervisor outside the model, Key Locker, MPX, remote atomics, bytes that may belong to an omitted extension, and more (`x86-model/x86/docs/COVERAGE.md:18-28`). The same file also lists where the model is looser than a manual (from line 77) and numbers the cases where it is narrower, N1 to N80 (lines 139-293).
- DOCUMENTED UPSTREAM. Extensions that upstream never ran on a chip include APX, AVX10.2, SHA512, SM3, SM4, AVX-IFMA, AVX-VNNI-INT8/16, AVX-NE-CONVERT, CMPccXADD, MOVRS, newer AMX, FRED, LKGS and LASS (`x86-model/x86/docs/CLAIM.md:83-89`). No run on a chip stands behind their semantics.
- DOCUMENTED UPSTREAM. No theorem "says what a particular instruction does, nor that floating-point rounding is IEEE 754's" (`x86-model/x86/docs/THEOREMS.md:5`). An instruction's meaning is a definition; upstream compared it with chips by testing, except for the extensions of the previous bullet.

### 6. The memory model (x86-TSO)

- VERIFIED. `x86-model/x86/lean/X86/Machine/Memory.lean` defines shared memory "with one buffer of pending stores per agent". An agent is a processor or a device. Stores are plain, non-temporal or string stores; read-modify-writes are locked or implicit; fences are SFENCE, MFENCE, end-of-string, LFENCE, drain and two discard forms; events cover load, store, read-modify-write, fence, fetch, prefetch and page-walk reads and updates.
- DOCUMENTED UPSTREAM. `x86-model/x86/docs/MEMORY.md:9-16` describes plain x86-TSO, and its summary table (from line 32) lists ways in which processors may behave differently from it; the last column names what covers each entry in the machine: a `Choice`, a fixed rule, an assumption or a stuck state (`:3`). Examples: partial store forwarding, reordering of non-temporal stores, tearing within a cache line, MFENCE ordering data only. The model therefore allows behaviours that plain x86-TSO does not, through choices that upstream describes as often weaker ordering than x86-TSO (`x86-model/x86/README.md:125`); it is not looser in every respect (`Profile.strict` is tighter than a bytewise TSO where it waits for the drain, `x86-model/x86/docs/MEMORY.md:123`).
- VERIFIED. Three theorem statements tie the model to the published reference models: `RunsAreEx86`, `MemoryIsEx86` and `Ex86IsTso` (`x86-model/x86/lean/X86/Theory/Theorems.lean`), with proofs at `x86-model/x86/lean/X86/Proofs/Early.lean:554`, `x86-model/x86/lean/X86/Proofs/Ex86.lean:517` and `x86-model/x86/lean/X86/Proofs/Tso.lean:277`. The reference models are `Theory/Tso` (after Sewell et al.) and `Theory/Ex86` (after Raad et al.).
- DOCUMENTED UPSTREAM. "Nothing here states that runs of `x86` are x86-TSO; deriving it from `RunsAreEx86` and `Ex86IsTso` is left to the client. No outcome of a program is proved forbidden." (`x86-model/x86/docs/THEOREMS.md:17`).
- VERIFIED. A two-processor store-buffering example exists in both languages: `x86-model/x86/example/X86Example/StoreBuffering.lean` (both processors may load 0) and its `.antt` twin.

### 7. Multiprocessor support

- VERIFIED. The machine is indexed by the number of processors: `structure Machine (n : Nat) (Mem : Type)` holds `processors : Table (Fin n) Processor`, one shared `mem` and a `platform`, and `X86Machine n` instantiates it with `Memory (Fin n)` (`x86-model/x86/lean/X86/Machine/Machine.lean`). `x86 cfg` is a labelled transition system over `X86Machine n` (`x86-model/x86/lean/X86/Model.lean`).
- VERIFIED. In the process model each thread is a memory agent with its own store buffer (`x86-model/x86-user/lean/X86User/Machine/UserMachine.lean`, `abbrev X86.Agent.thread`).
- DOCUMENTED UPSTREAM. "No theorem says that the machine has a fair run." (`x86-model/x86/docs/THEOREMS.md:31`). The process model does state and prove `FairRunExists` (`x86-model/x86-user/lean/X86User/Theorems.lean`, proof at `x86-model/x86-user/lean/X86User/Proofs/Fair.lean:417`).
- DOCUMENTED UPSTREAM. The runner is weaker than the model here: in process mode it uses one processor and stores go straight to memory (`x86-model/x86-run/docs/DETAILS.md`); in boot mode "Processors take turns of up to 200 instructions, and stores leave their buffer by the end of a turn" (`x86-model/x86-run/docs/BOOT.md`). "No example exercises memory order" (`x86-model/x86-examples/README.md`).

### 8. What is proved

- VERIFIED. Machine statements (`x86-model/x86/lean/X86/Theory/Theorems.lean`) and their Lean proofs:

| Statement | Proof |
|---|---|
| `RunsAreEx86` | `x86-model/x86/lean/X86/Proofs/Early.lean:554` |
| `MemoryIsEx86` | `x86-model/x86/lean/X86/Proofs/Ex86.lean:517` |
| `Ex86IsTso` | `x86-model/x86/lean/X86/Proofs/Tso.lean:277` |
| `ProfileMonotone` | `x86-model/x86/lean/X86/Proofs/Monotone.lean:107` |
| `SubsetMonotone` | `x86-model/x86/lean/X86/Proofs/Subset.lean:388` |
| `InterpreterExact` | `x86-model/x86/lean/X86/Proofs/Interp.lean:301` |
| `EncodingsDecode`, `EncodeDecodes`, `EncodeComplete`, `PortableEncodingsDecode`, `EncodePortablyDecodes`, `EncodePortablyComplete` | `x86-model/x86/lean/X86/Proofs/Encode/RoundTrip.lean:97-115` |

- VERIFIED. Process statements (`x86-model/x86-user/lean/X86User/Theorems.lean`): `ValidHostExists` (`x86-model/x86-user/lean/X86User/Proofs/ValidHost.lean:56`), `FairRunExists` (`x86-model/x86-user/lean/X86User/Proofs/Fair.lean:417`), `UserInterpreterExact` (`x86-model/x86-user/lean/X86User/Proofs/Interp.lean:307`), `StartExists` (`x86-model/x86-user/lean/X86User/Proofs/Load.lean:1350`), `SubsetSuffices` (`x86-model/x86-user/lean/X86User/Proofs/Subset.lean:329`), and `AnswerExists` (`Linux.answerExists`, `x86-model/x86-user/lean/X86User/Proofs/Fair.lean:102`).
- VERIFIED. Demo and runner: `compilerCorrect` (`x86-model/x86-demo/X86Demo/Proofs/Correct.lean:221`) and `quickKernel_eq` (`x86-model/x86-run/X86Run/Run/Engine/Pick.lean:15`).
- DOCUMENTED UPSTREAM. Stated limits of the theorems (`x86-model/x86/docs/THEOREMS.md`): none says what a particular instruction does; that steps keep `Regs.consistent` is tested, not proved (line 5); no outcome of a program is proved forbidden (line 17); the encoder theorems have listed limits (lines 21-27); no example proves `Defined` of the machine (line 31); `Fair` does not promise, for instance, that a loop retrying RDRAND ends (lines 43-59).
- VERIFIED. The AnTT side proves the same statements: `x86-model/x86/antt/X86/Proofs/Proved.antt:4-26` imports the proofs of the twelve machine statements (from `Proofs/Early`, `Encode/RoundTrip`, `Ex86`, `Interp`, `Monotone`, `Subset` and `Tso`), and `x86-model/x86-user/antt/X86User/Proofs/Proved.antt:4-17` those of the six process statements (from `Proofs/Fair`, `Interp`, `Load`, `Subset` and `ValidHost`). Read, not run: nothing was built.

### 9. The Linux process model in `x86-user`

Architecture

- DOCUMENTED UPSTREAM. "A small-step semantics for a process under Linux 6.18" (`x86-model/x86-user/README.md:3`). "It is not the `Step` of `../x86`: no theorem here relates the two" (`:5`). "This is an interface. Programs are proved against it, and an operating system has to be shown separately to match it. Nothing here proves that of any system." (`:11`). "It is tested on Linux, not proved." (`:95`).
- VERIFIED. The kernel is a parameter of the process machine: `def kernel : Kernel interface State` (`x86-model/x86-user/lean/X86User/Linux/Kernel.lean:159-172`), with `abbrev linux := Linux.kernel .any .alone` (`:175`). `dispatch` special-cases `rt_sigreturn`, `arch_prctl`, `execve`, `execveat` and `rseq` and answers unknown numbers with ENOSYS only if unassigned (`:29-39`); `fault` turns most exceptions into signals, sends page faults and XFD faults to handlers of their own and treats the rest as unmodelled (`:121-138`).
- VERIFIED. A `World` is an input/output automaton supplied by whoever states a theorem: it has initial states, decides which replies it will give to requests (`Replies`, `willReply`), which samples it gives (`Samples`) and which acts it performs on its own (`Moves`, `willMove`) (`x86-model/x86-user/lean/X86User/Machine/World.lean`). Samples are the time-stamp counter and hardware random numbers (`x86-model/x86-user/lean/X86User/Machine/Interface.lean`, `SampleSource`). World acts include signals, timers, expiry, paging errors and stack growth (`x86-model/x86-user/lean/X86User/Linux/Interface.lean`, `WorldAction`).
- VERIFIED. The statement of program correctness is (`x86-model/x86-user/lean/X86User/Correct.lean`):

```lean
def Correct (isa : Isa) (h : Host) (A : Allocator) (scope : Scope) (W : World interface ω)
    (f : File) (launch : Launch) (post : ω → List (Event interface) → ExitStatus → Prop) : Prop :=
  (∃ s, Start h W f launch s) ∧
    ∀ s, Start h W f launch s → Total isa h.config (kernel A scope) W s post
```

- VERIFIED. `Defined`, `Partial`, `Total` and `Fair` are defined in `x86-model/x86-user/lean/X86User/Machine/Properties.lean`.
- DOCUMENTED UPSTREAM. "A world covers only runs with the acts, replies and values that it can give, so a proof says nothing of code for an error, short count or signal that the world never gives." (`x86-model/x86-user/README.md:47`).

System calls

- VERIFIED. `x86-model/x86-user/lean/X86User/Abi/Sysno.lean` names 320 numbered calls. A script-free cross-reading of that list against `Rows.lean` and `Syscalls.lean` gives: 275 names have at least one world row, 45 have none and have a case in the kernel model instead (some of those cases still ask the world, for example `execve` at `x86-model/x86-user/lean/X86User/Linux/Execve/Call.lean:71` and `shmat` at `x86-model/x86-user/lean/X86User/Linux/Mm/Mmap.lean:247-256`), and no name is left without either. The 45 are: `arch_prctl brk clone clone3 execve execveat exit exit_group fork futex futex_waitv get_robust_list getpid gettid madvise mbind membarrier mincore mlock mlock2 mlockall mmap mprotect mremap mseal munlock munlockall munmap pause restart_syscall rseq rt_sigaction rt_sigpending rt_sigprocmask rt_sigreturn rt_sigsuspend rt_sigtimedwait sched_yield set_mempolicy_home_node set_robust_list set_tid_address shmat shmdt sigaltstack vfork`.
- DOCUMENTED UPSTREAM. "Of the 366 calls that Linux 6.18 implements, 46 have no entry at all." Missing examples: `ptrace`, `io_setup`, `io_uring`, `perf_event_open`, `bpf`, `userfaultfd`, `vmsplice`, `futex_wait`, `futex_wake`, `futex_requeue`, and "most of `ioctl`" (`x86-model/x86-user/docs/COVERAGE.md:31-39`). 366 minus 46 equals the 320 counted above.
- VERIFIED. A world row is a `Signature` (call, result, parameters, locks, raised signals, descriptor use) built from a small vocabulary (`Extent`, `Shape`, `FdNeed`, `Check`, `Param`, `Result`, `Raise` and others) in `x86-model/x86-user/lean/X86User/Linux/External/Signature.lean`. All rows are concatenated in `Signature.external` (`x86-model/x86-user/lean/X86User/Linux/External/Rows.lean:835-839`). The file has about 569 row lines.

| Calls | How modelled | Classification | Evidence |
|---|---|---|---|
| `socket`, `socketpair` | World rows; only for families in `socketFamilies` = AF_UNIX, AF_INET, AF_INET6, AF_NETLINK, AF_PACKET, AF_VSOCK; other families may only fail | VERIFIED | `Rows.lean:409-411`; `Signature.lean:315`; `x86-model/x86-user/lean/X86User/Linux/Syscalls.lean:167-168` |
| `bind`, `listen`, `accept`, `accept4`, `connect`, `shutdown`, `getsockname`, `getpeername` | World rows | VERIFIED | `Rows.lean:412-421` |
| `sendto`, `recvfrom`, `sendmsg`, `recvmsg`, `sendmmsg`, `recvmmsg` | World rows plus marshalling of `msghdr` and buffers into world requests | VERIFIED | `Rows.lean:432-458`; `x86-model/x86-user/lean/X86User/Linux/External/Sockets.lean` |
| `setsockopt`, `getsockopt` | World rows limited to `socketOptions`: ranges with exclusions for SOL_SOCKET, SOL_IP, SOL_IPV6, SOL_TCP (TCP_REPAIR and others are left out) and SOL_PACKET; only `MPTCP_INFO` for SOL_MPTCP; any option number for SOL_UDP, SOL_UDPLITE, SOL_RAW, SOL_ICMPV6, SOL_NETLINK and AF_VSOCK. `SO_PEERPIDFD` and setting `SO_ATTACH_FILTER` have rows of their own | VERIFIED | `Rows.lean:459-487` |
| Socket `ioctl`s (interface lists, ethtool) | World rows | VERIFIED | `Rows.lean:384-391,422-431` |
| `epoll_create`, `epoll_create1`, `epoll_ctl`, `epoll_wait`, `epoll_pwait`, `epoll_pwait2` | World rows; `epoll_wait` may be cut with EINTR | VERIFIED | `Rows.lean:339-350`; wrappers at `x86-model/x86-user/lean/X86User/Linux/Syscalls.lean:122-128` |
| `poll`, `ppoll`, `select` | World rows | VERIFIED | `Rows.lean:533-539` |
| `eventfd`, `timerfd_create`, `timerfd_settime`, `timerfd_gettime` | World rows | VERIFIED | `Rows.lean:78-79,360-364` |
| `clock_gettime`, `clock_getres`, `gettimeofday`, `time` | World rows; `clock_gettime` cannot fail for clocks 0 to 7; also reachable through the vDSO | VERIFIED | `Rows.lean:509-519`; `x86-model/x86-user/lean/X86User/Abi/Vdso.lean` |
| `nanosleep`, `clock_nanosleep`, POSIX timers | World rows | VERIFIED | `Rows.lean:492-500,521-532` |
| `getrandom` | World rows; the vDSO version keeps a 144-byte seed and refills it through the world | VERIFIED | `Rows.lean:51-54`; `x86-model/x86-user/lean/X86User/Linux/Vdso.lean` |
| `futex`, `futex_waitv` | Kernel model (wait, wake, bitset forms, requeue, wake-op, priority-inheritance lock, unlock and trylock are named) | VERIFIED | `x86-model/x86-user/lean/X86User/Linux/Syscalls.lean:102-103`; `x86-model/x86-user/lean/X86User/Linux/Futex.lean` (553 lines, searched not read in full) |
| `mmap`, `mprotect`, `munmap`, `brk`, `mremap`, `madvise`, `mlock` | Kernel model | VERIFIED | `x86-model/x86-user/lean/X86User/Linux/Syscalls.lean:47-50` and following |
| `clone`, `clone3`, `fork`, `vfork`, `exit`, `wait4` | Kernel model (`wait4` goes through `waitFor`, which asks the world); a thread needs CLONE_VM, CLONE_FS, CLONE_FILES, CLONE_SIGHAND and CLONE_THREAD | VERIFIED | `x86-model/x86-user/lean/X86User/Linux/Syscalls.lean:85-94`; `x86-model/x86-user/lean/X86User/Linux/Fork.lean:24-28` |
| Every call with no case of its own in `Syscalls.lean` | Passed to the world unchanged by the default case. Some calls with a case are still passed on with changes: `accept4` and `sendto` drop an argument, and `select`, `pselect6`, `ppoll`, `epoll_pwait` and `epoll_pwait2` are wrapped | VERIFIED | `x86-model/x86-user/lean/X86User/Linux/Syscalls.lean:122-128,156-157,176` |

In the table, `Rows.lean` and `Signature.lean` are the files under `x86-model/x86-user/lean/X86User/Linux/External/`.

- ABSENT. A text search of `x86-model/x86-user/lean/X86User` for `ptrace`, `io_uring`, `io_setup`, `perf_event_open`, `userfaultfd`, `vmsplice`, `TUNSETIFF`, `tun`, `/dev/net`, `AF_XDP`, `AF_ALG`, `AF_BLUETOOTH` found none of them (the names `sendfile` and `splice`, which are other calls, do occur). A case-insensitive search of the same folder for `tap`, made for the review of 2026-12-21, found only `demandLimitApart` (`x86-model/x86-user/lean/X86User/Linux/External/Sockets.lean:64,77`). Individual option names such as `TCP_NODELAY`, `SO_REUSEPORT` or `UDP_SEGMENT` are also not named; options are admitted by number: a range with exclusions, or any number at six levels (`Rows.lean:468-483`).
- DOCUMENTED UPSTREAM. Not covered for sockets: "getting a socket outside `socketFamilies`, options outside `socketOptions` (but for `SO_PEERPIDFD` and setting `SO_ATTACH_FILTER`), `recvmmsg` with `MSG_OOB`, receiving with `MSG_SOCK_DEVMEM`, sending with `MSG_ZEROCOPY` or `MSG_PROBE`" (`x86-model/x86-user/docs/COVERAGE.md:35`). Sockets with a ring of packets or under repair are outside the listed descriptor kinds (`x86-model/x86-user/docs/CLAIM.md:230-235`).
- DOCUMENTED UPSTREAM. Weak promises that matter to network code (`x86-model/x86-user/docs/COVERAGE.md:149-235`): "Clocks are up to the world: even `CLOCK_MONOTONIC` may go back, and a wait may end before its time." (`:170`); "`epoll_wait` and `semop` may fail with EINTR though no handler ran." (`:171`); "`sendmmsg` may stop after any message" (`:169`); "Under `Allocator.any` every call that asks it may be refused, even `clone` or an `munmap`" (`:179`); the world "may give any error where neither the row nor its rules bar it" (`:213`); "It cannot tell RDRAND from RDSEED" (`:215`); no choice left to Linux is fair (`:151`).
- DOCUMENTED UPSTREAM. "No C library's start-up is claimed to be `Defined`." (`x86-model/x86-user/docs/COVERAGE.md:3`). Not loadable: 32-bit programs and others (`:9-12`). Futex operations `FUTEX_WAIT_REQUEUE_PI` and `FUTEX_CMP_REQUEUE_PI` are not covered (`:124-133`). The vDSO `getrandom` state must live in one writable `MAP_DROPPABLE` page (`:147`).

### 10. Assumptions of `x86-model/x86/docs/CLAIM.md` (chips)

DOCUMENTED UPSTREAM for the whole section: these are upstream's stated assumptions, summarised here one by one. They were read, not tested. The upstream numbering has gaps (no A24, A33, A36, A39, A47), so there are 44 rows.

Main limits stated before the list (`x86-model/x86/docs/CLAIM.md:16-27`): the claim is tested, not proved; tests ran on server parts only and "are not part of this repository, whose checks miss most wrong results of instructions"; the claim is one-sided (the model allows at least what chips do); it is silent on side channels; it starts from a state that no program can read; it ends where a processor is stuck or an assumption fails (if only user code is stuck, the rest goes on under A42 and A43, which upstream marks as not tested); it is "Not enough for stock Linux" and "Not enough to confine a guest".

| ID | Summary |
|---|---|
| A1 | Each push and each operand is one memory access. Exceptions: a far pointer, a table register, a bounds pair and an 80-bit number take two; save areas and masked vectors are accessed in pieces. |
| A2 | Loads and stores are visibly repeated only in the listed cases. |
| A3 | On AMD, no race with other agents shows an order that the model lacks among the reads outside the virtual APIC that one delivery, far transfer, IRET, segment load or query, INS, OUTS or shadow-stack instruction makes or causes. |
| A4 | A repeated string instruction that starts with the resume flag set counts at least one element before an interrupt or trap stops it; a masked store that starts with the flag set does not start over by a new fetch (upstream marks this second part as not tested). |
| A5 | Only adjacent stores merge. |
| A6 | No translation of an unselected (masked-off) vector lane, cached or not, leads to a page that is not RAM, for the machine or for a guest; outside guests this binds only write-back pages. |
| A7 | Non-temporal stores never pass older loads, are atomic if they fit in an aligned 8 bytes and never land inside a locked instruction; on Intel MOVNTDQA is ordered as a plain load. |
| A8 | A locked instruction drains the store buffer before a later APIC write; a shadow-stack token update drains; OUT waits for older stores. |
| A9 | A block copy whose source and destination alias misbehaves only on bytes that it both reads and writes, 1 to 63 bytes apart, with no interrupt, fault or change of mapping between. |
| A10 | Later loads do not pass MONITOR. |
| A11 | An unlocked read-modify-write loads through a translation that permits the write, except in ARPL and the header of XSAVE, which the model translates apart. |
| A12 | A write through an old clean translation completes only if it marked an entry for the same page that permits it; no mark passes a store to its entry across MFENCE. Upstream adds two rules about elided locks and marks them as not tested. |
| A13 | A data access does not fault on a missing or malformed paging entry that was read before the access (except a top entry of PAE paging). |
| A14 | Intel: a load comes after the page walks of older accesses. |
| A15 | AMD: a load comes after the dirty flags that older stores set in the first table, and other processors see the accessed flags that older loads set before it; listed sub-rules follow. |
| A16 | Memory types: in a guest, a walk made without an access finds tables only in write-back RAM; the row defines what counts as RAM; a large page over several memory types gives each byte its own type. |
| A17 | The cache-control bits of CR3 do not change how the PAE top table is read. |
| A18 | A task switch checks the PAE top entries with ordinary loads. |
| A19 | INVLPGB: unless it runs in another context or guest than the one named, a processor ends its part between instructions, before any later load; if an INVLPGB flushes a second table, no present entry that it covers changes until its TLBSYNC ends, except by the issuer's older stores or a walk's flags. |
| A20 | With paging or a second table on, AMD fetches code only through an executable translation, cached or not. |
| A21 | Changing code: old and new bytes are never mixed within an aligned 8 bytes (an AMD promise); AMD never runs code older than code it already ran; after a taken branch, call or return and similar events, Intel runs what the processor itself wrote, except for non-temporal stores. |
| A22 | Reads of model-specific registers and clocks change nothing else and happen in program order (two exceptions); no race shows an unknown order of an APIC or CR8 write against later accesses. |
| A23 | A write of the time-stamp counter sets all 64 bits and affects one logical processor; TSC_ADJUST behaves as the manual says. |
| A25 | Start state: no tracing or sampling to memory, MPX off, and similar conditions. |
| A26 | Encrypted memory: on AMD no counted entry, CR3 or address given to SVM sets the bit for encrypted memory or the address bits given up for it (with SME and one key a nested entry may set those address bits, and then faults); on Intel no counted entry or CR3 sets the address bits kept for the keys of trust domains, unless the address is guest-physical under EPT; the table of page owners (RMP) and the pages it assigns are not counted as RAM. |
| A27 | What happened before the start and broke a row, or is stuck in the model, later shows only in the start, the configuration, values that the model leaves free, and what devices and stuck code do. Upstream marks this as not tested. |
| A28 | Devices access RAM coherently with the caches. |
| A29 | The APIC starts enabled, at its default address, with the identifier that CPUID reports. |
| A30 | A message from another processor reaches a processor in xAPIC mode exactly if it would in x2APIC mode. |
| A31 | The configuration stays true: no reset, suspend, power-off or A20 masking. |
| A32 | A port read that firmware turns into a wait acts as a read; no MWAIT with a timer. |
| A34 | No machine check happens. |
| A35 | System-management firmware acts on RAM as a device does; the interrupt that starts it, its port accesses and the loads that serve no call are left out of the run. |
| A37 | A hypervisor shows only as a device, in disabled or emulated features, and in CPUID. |
| A38 | What a hypervisor emulates acts as on the chip. Upstream lists corners where KVM breaks this. |
| A40 | Instructions follow the sizes and options reported in the listed CPUID leaves, except that linear addresses follow `la57` and physical addresses may be wider, which the guest does not use. |
| A41 | If the hypervisor, or AMD's table of page owners, refuses an access for a time, this shows only as the resume flag that A38 allows; a sub-rule adds that whenever every processor is stopped, RAM is as it could be without the refusal. Upstream lists KVM cases that broke both. |
| A42 | Stuck user code uses no port or APIC page, writes no MSR, leaves MPX off, gets no service from a hypervisor or an enclave, can use only gates that lead to the kernel, runs only under page tables in write-back RAM, and uses no RAM that is mapped other than write-back nor a page mapped with two types (other conditions are listed). |
| A43 | Stuck user code writes only bytes it may write and raises only faults that a modelled instruction could raise. |
| A44 | Published errata that depend on timing, prediction or power states do not occur. |
| A45 | Errata that have a workaround in firmware or system software do not occur either, which needs the fixes to be applied; no departure from the model comes from microcode that is older than the vendor's of December 2026, not released by the vendor, or not loaded as the vendor asks. |
| A46 | Parts are sound and within their ratings, and memory keeps its data (Rowhammer is excluded). |
| A48 | Four more published errata do not occur (SKX35/BDF21/ICL046, SPR59, HSE115, AMD 1540). |
| A49 | No other chip defect shows unless the model allows it. |

- DOCUMENTED UPSTREAM. A map in the same file (`x86-model/x86/docs/CLAIM.md:35-45`) marks which rows software can break and which rows `x86-user` relies on. Upstream also states: "No valid profile lets stock Linux be proved correct" (`:189`).
- DOCUMENTED UPSTREAM. Further assumption lists exist for guests, G1 and following (`x86-model/x86/docs/GUESTS.md`), together with the statement that the model "does not support proofs that a host confines an untrusted guest. No theorem is specific to guests." A table of errata left out because a workaround exists is in `x86-model/x86/docs/ERRATA.md`.

### 11. Assumptions of `x86-model/x86-user/docs/CLAIM.md` (Linux)

DOCUMENTED UPSTREAM for the whole section. The claim is a simulation of whole runs (`x86-model/x86-user/docs/CLAIM.md:3`). Upstream also says: "`Linux.kernel .any` models what Linux 6.18 intends. No release is claimed to match" (`x86-model/x86-user/docs/CLAIM.md:27`). There is no L2.

| ID | Summary |
|---|---|
| L1 | While a processor runs code of the process, the host's configuration and what A25 says of the start are true of it, the fixed MSR bits hold their values and the pages of the process are write-back; the running kernel booted on this model of chip; no process has written an MSR in `Regs` through `/dev/cpu`. |
| L3 | A `Defined` process cannot tell that, on AMD, a load may run before the page walk of an older access: before it reuses a frame that a processor could read, Linux interrupts or flushes that processor, or waits for its thread. |
| L4 | A write check marks the page as written. |
| L5 | Code fetched early through one mapping of a file, or of the page of zeros, is not run through another unless both are shared. |
| L6 | Once Linux has finished unmapping a page, or making it non-executable or read-only, no thread runs code that was fetched through that mapping before, as far as it can tell. Upstream notes three cases assumed and not promised or tested (INVLPGB, flushes by a hypervisor, and a call that removes write access but changes no entry, so that Linux flushes nothing), and adds a rule on stores through a translation that INVLPGB names. |
| L7 | A thread that resumes on another processor runs only code it could have run on the one it left. |
| L8 | A hypervisor is outside the model and hides its scheduling and paging as Linux must; the virtual machine has no key of its own (SEV, TDX), is not stopped for good or copied, and since the running kernel began to boot moves only between machines and cores that the same `UserConfig` describes. |
| L9 | Code of the process runs under `UserMode`, so FRED is off; the kernel runs at level 0; with `linuxGdt`, descriptors 5 and 6 of its GDT are those of Linux 6.18 for user data and 64-bit user code. |
| L10 | Saving and restoring a thread's registers keeps those that `clobber` keeps. |
| L11 | `Host.vdsoFile` is the vDSO as mapped, or none if none is mapped: Linux's code for the listed calls, with bounded stack and data use and conditions on its clock call and on the caller's values. |
| L12 | The kernel has restartable sequences (rseq) with debug checks off and POSIX timers, is built with support for the vendor of the chip and without `COMPAT_BRK` or `CONTEXT_TRACKING_USER_FORCE`, booted without `setcpuid` or `clearcpuid`, its fault injection has failed nothing since, and `Host.settings` is true of it throughout. |
| L13 | Launch conditions hold: default actions spare the first process of a PID namespace; the process does not start marked as stopped; the first program does not start dying, unless of a signal that is due and not ignored; the stack is within its limit; no STICKY_TIMEOUTS; nothing mapped below 4096; and others. |
| L14 | `Launch.seccomp` gives what seccomp does with calls that it does not pass, and the errors of calls and commands that the kernel was built without and that fail before using memory, with stated limits. |
| L15 | A security module or BPF program, other than a seccomp filter, changes no memory, mapping or register of the process outside its calls or in the `execve` that starts it, and keeps world calls within their rows; it may deny capabilities and fail a listed set of calls. |
| L16 | The file is the one that Linux loads, after scripts and `binfmt_misc`, as a 64-bit file whose header it read whole; neither it nor the interpreter, if used, is on hugetlbfs or such a cramfs, and they did not change during `execve`. `Launch.fixedLayout` is set only under stated layout and randomisation conditions, `Launch.descriptors` are those open at the start, and any `Launch.fdLimit` is the soft limit then. |
| L17 | Small allocations inside Linux fail only harmlessly or, with nothing else changed, as an error, refusal or act that is left to the world or the allocator; limits in `/proc/sys/vm` are not lowered during a call on memory. |
| L18 | A page that Linux touches for the process, unless it `mustFault` or is `pastEof`, can be brought in and, if promised or given up by `MADV_FREE`, written, or else the process is killed from outside; listed exceptions follow. |
| L19 | A34 and A44 to A49 hold. Upstream adds: "No program can ensure all of them". |
| L20 | Rules for the program: no patching of code to INT3, INT 3 or a 64-bit IRET where another thread may still run, from old or mixed bytes, another instruction that reads a gate or descriptor; no byte of a lock that inherits priorities is run; no non-temporal store that may reach memory while its bytes are executable for another model thread that runs them, unless that thread runs them only after a `barrier` with `syncCore`; code that signals stop goes on in reverse order; no masked access with an address-size prefix, unless that is harmless; no ENTER with nesting; no instruction that stores over its own bytes; no instruction that a hypervisor disables but the chip refuses first, such as VMRUN; no instruction that CR4.TSD forbids, such as RDTSC, under strict seccomp; a thread whose right comes from another's call or fault cannot tell that a later load ran before that; no own `restart_syscall`; "No two threads use one state of `getrandom` at the same time". |
| L21 | Platform: these are harmless, even from before the start: what devices, firmware and debuggers do unasked by Linux; what foreign modules do, and raw access by processes that are no part of the system; settings that turn off what Linux needs; false reports to Linux about the machine. |

Undefined acts (`x86-model/x86-user/docs/CLAIM.md:184-228`; a process is not `Defined` if its world can make one in a reachable state; the numbering has gaps):

| ID | Summary |
|---|---|
| U1 | Having a descriptor of a kind that is not listed (inherited, opened, received or shared), or a call that tries to open such a file or drops one sent to the process, when that is not harmless. Listed kinds (`x86-model/x86-user/docs/CLAIM.md:230-235`): pipes; sockets of `socketFamilies` with no ring of packets and not under repair; timers; descriptors of processes (not of threads); signal, event, message and inotify queues; Landlock rule sets; filesystem contexts (this first group only of the sorts that `clone` and rows create); folders, files that store data, regular files that a server makes up, named pipes, terminals, block devices, namespaces, O_PATH; `/dev/null`, `zero`, `full`, `random`, `urandom`, `kmsg`; files in `/proc` and `/sys` outside debugfs and tracefs. |
| U2 | Having a `mem` file of its own address space open for writing, reaching that space by `process_vm_writev` with a number other than its own, writing or changing a file in `/proc` or `/sys` (listed exceptions), writing or changing a block device or file that holds a mounted file system, serves as swap or backs another device in use, and setting up, changing or removing devices through a socket when that is not harmless. |
| U3 | Mapping a file in `/proc` or `/sys`, on hugetlbfs, on a cramfs read in place, or one that is not a regular file that stores data (`/dev/zero` and the SELinux `status` file may be mapped); two more cases cover a file that grows under an executable mapping and an `mmap` that a file system asks to start again. |
| U4 | The loaded file or its interpreter gets other bytes or another size, or loses private copies of a page through the file; or bytes other than zero past its end are used. |
| U5 | A transfer that outlasts its call, or a mapped file, other than on tmpfs, written with O_DIRECT; or a direct transfer that reaches, for a mapping, a page that the file has dropped meanwhile. |
| U6 | Timers that send SIGCONT or stop signals, and PID 1 cases. |
| U7 | Linux begins to set a uprobe; a tracer is attached or a kernel debugger is entered; an outside process changes the private memory (other than for a buffer of a call of the process), registers, stack limit or descriptors; a breakpoint on a whole processor, precise sampling or processor tracing is in use, or a model thread has a breakpoint; a mapping is split from outside; swap gives back other bytes; an image of the system is restored and this is not harmless. |
| U9 | A server, daemon or device (not its driver) makes a call act outside its row or reply other than the model allows; three more cases are listed. |
| U11 | Fork racing with direct transfers, and PID reuse cases. |
| U12 | A thread is told to end before or while Linux handles a page fault or looks up a futex for it, and this loses a store or wake or brings a signal that is not harmless; similar cases are listed. |
| U13 | Linux or a device visibly misses or overtakes an effect of a world call or `sigaction` that has returned, before its stores reach memory; cases about pages given up by MADV_FREE or being discarded by MADV_DONTNEED; `futexLockPi` failing with EDEADLK though the word does not name the caller. |

- DOCUMENTED UPSTREAM. The same file lists fairness premises (`x86-model/x86-user/docs/CLAIM.md:299-314`) and the duties of whoever claims that a system matches (`:316-323`).

### 12. How the model was validated against real hardware and Linux

- DOCUMENTED UPSTREAM. Method: "heavy red-teaming by Claude, as well as large amounts of fuzz testing on real hardware. That real systems behave as the model says is tested, not proved" (`x86-model/README.md:57`).
- VERIFIED. The model names the tested chip families as data: `inductive Chip` with Skylake, Cascade Lake, Ice Lake, Sapphire Rapids, Emerald Rapids, Granite Rapids (Xeon Scalable) and Zen 1 to Zen 5 (EPYC), (`x86-model/x86/lean/X86/Chip/Chip.lean:13-18`), with CPUID signatures (`:33-44`). Evidence levels are a type: `inductive Evidence | manual | measured (family : Chip)` (`x86-model/x86/lean/X86/Chip/Claim.lean`), whose comment restates that the claim is tested, not proved.
- DOCUMENTED UPSTREAM. Scope: Intel from Haswell (small cores from Gracemont) and AMD from Zen; only the server parts above and a few like them were tested; Haswell, Broadwell, small cores and client parts were never tested (`x86-model/x86/docs/CLAIM.md:83-89`).
- DOCUMENTED UPSTREAM. Numbers (`x86-model/x86/docs/CLAIM.md:93-116`): a sample of 104 million instructions from Ubuntu packages has more than one allowed result for 9% of instructions under the `manual` level and for at most 0.011% on a named family; 56 million memory instructions were used for the state after faults; tests ran on one to three parts per family, in KVM guests and, for nine families, on bare metal; a fixed result counts as settled for a family on 20 distinct cases and none against, unless no case can reach it, and a race on 10,000 rounds; the `measured` level takes the settled entries to hold for the vendor's microcode that was current in December 2026 or later, and some tests ran on older microcode.
- DOCUMENTED UPSTREAM. Linux: the model "was read from the stable releases 6.18.63 to 6.18.66"; "We tested loading, single calls, mapped files, threads and processes against builds of 6.18.63 and 6.18.66, often on an emulated processor. A round compares at least 50,000 calls and 90 to 350 cases of each other kind. It skips what is not `Defined` or too large to search, which is about half of the programs with threads."; "gVisor does not match"; a few bugs are known or suspected (`x86-model/x86-user/docs/CLAIM.md:325-331`).
- ABSENT. The fuzzing and comparison harnesses were not found under `x86-model/`. A listing of all tracked files under `x86-model/` for names containing `test`, `fuzz`, `bench` or CI configuration found none; the only executable checks are `x86-model/x86-run/check.sh` and the `run.sh` scripts of the examples. Upstream says of the tests on chips that they "are not part of this repository" (`x86-model/x86/docs/CLAIM.md:16-27`); for the comparison with Linux it describes the tests without saying where they are (`x86-model/x86-user/docs/CLAIM.md:331`).
- DOCUMENTED UPSTREAM. The examples are "weak tests of the model's rules ... We ran every example but `lean` on copies of the model with rules broken on purpose, and many runs still passed. None noticed when arithmetic never set the parity flag." (`x86-model/x86-examples/README.md`).

### 13. The executable model and its speed

- VERIFIED. Both semantics have an executable interpreter proved to agree exactly with the relational definition: `InterpreterExact` states `machine isa cfg s l t ↔ ∃ a, Interp.next isa cfg s a = some (l, t)` (`x86-model/x86/lean/X86/Theory/Theorems.lean`, proof at `x86-model/x86/lean/X86/Proofs/Interp.lean:301`), and `UserInterpreterExact` is the process counterpart (`x86-model/x86-user/lean/X86User/Proofs/Interp.lean:307`).
- VERIFIED. `x86-run` is a Lean program with a C host shim (`host.c`, `confine.c`, `maps.c`, `timers.c`) reached only through the `@[extern]` declarations of `x86-model/x86-run/X86Run/Run/Host/Outside.lean:16-70`. Its fast kernel is proved equal to the model's (`quickKernel_eq`, `x86-model/x86-run/X86Run/Run/Engine/Pick.lean:15`).
- DOCUMENTED UPSTREAM. Speed: "about a quarter of a million instructions a second on a Sapphire Rapids server"; needs a Haswell, Gracemont, Zen or later processor, over 1 GB of memory, a limit of at least 16 open files and by default 9 GiB of address space, or 14 GiB to start a child (`x86-model/x86-run/README.md:11`). Boot mode with `--interpreter` "is over 10 times slower" (`x86-model/x86-run/docs/BOOT.md:26`).
- DOCUMENTED UPSTREAM. What is proved about a run: every state held is reachable by steps of the model (`Reached`), but "`Reached` does not say what the host is asked or what it answers, so output and status are not proved." (`x86-model/x86-run/README.md:23`). The C shim, Lean's compiler and runtime are trusted (`:31-34`). "Confinement is best effort" (`:38-42`), and the runner "is not a security sandbox" (`x86-model/README.md:35`).
- DOCUMENTED UPSTREAM. Simplifications of process mode (`x86-model/x86-run/docs/DETAILS.md`): whole instructions run at once and stores go straight to memory; one processor; "RDTSC counts the steps of the run, and RDRAND and `AT_RANDOM` draw from the seed. RDRAND never fails." (`x86-model/x86-run/docs/DETAILS.md:10`); eighteen calls fail with ENOSYS. The list is `refusedCalls` in `x86-model/x86-run/X86Run/Run/Main.lean:425-431` (VERIFIED: shmget, shmat, shmctl, shmdt, semget, msgget, io_setup, mq_open, add_key, request_key, keyctl, perf_event_open, fanotify_init, bpf, userfaultfd, pkey_alloc, io_uring_setup, memfd_secret).
- DOCUMENTED UPSTREAM. Boot mode (`x86-model/x86-run/docs/BOOT.md`): `--boot KERNEL`; Linux 7.0 is tested, 6.12 and 7.2 boot, 5.10 does not; the board is a subset of Sapphire Rapids with VMX or of Zen 4 with SVM, with 8259, 8254 and 16550 devices; "No real system has just this configuration."
- VERIFIED. `x86-model/x86-run/check.sh` (read, not run) builds with `lake build --wfail`, searches the sources for `sorry`, `axiom`, `native_decide`, `unsafe` and `implemented_by`, and then, unless `BUILD_ONLY` is set, boots a tiny kernel three times (once with `--cores 4`, once with `--amd` and once with `--interpreter`) and, unless `BOOT_ONLY` is set, compares `hello`, `echo`, `threads`, `ls -l /usr`, `sha256sum` and a shell pipeline with native runs.

### 14. The demos and examples

- VERIFIED. `x86-demo` is a compiler from arithmetic expressions to a static ELF program that prints the value. The statement is `def CompilerCorrect : Prop := ∀ e, fits (compile e).size → PrintsWhenRun (compile e) s!"{e.eval}\n"`, where `PrintsWhenRun` is `Correct x86Isa h .any .alone world file launch` with a postcondition that the output is the text (`x86-model/x86-demo/X86Demo/Compiler.lean`). The proof is `compilerCorrect` (`x86-model/x86-demo/X86Demo/Proofs/Correct.lean:221`) and is pinned by `example : X86.Demo.CompilerCorrect := X86.Demo.compilerCorrect` (`x86-model/x86-demo/X86Demo/Proofs/Proved.lean`).
- VERIFIED. The demo's hypotheses are collected in `structure Ready`: valid settings, valid launch, seccomp passes `write` and `exit_group`, descriptor 1 open, and `writesSucceed : world = .reliableOutput 1#64` (`x86-model/x86-demo/X86Demo/Compiler.lean`). `World.reliableOutput` is built from `World.ofReplies`, "A world that never acts", over the calls `write` and `writev` (`x86-model/x86-demo/X86Demo/Output.lean`).
- DOCUMENTED UPSTREAM. The proof "uses the program logic for one thread, integer registers, `write` and `exit_group` in `X86Demo/ProofInfra`"; the theorem is "in Lean only, not antt"; `Main.lean` "is trusted, as is Lean's compiler" (`x86-model/x86-demo/README.md`).
- VERIFIED. Small examples of the machine: `x86-model/x86/example/X86Example/Add.lean` (an ADD encodes to `48 01 C8` and decodes back) and `StoreBuffering.lean`, each with an AnTT twin.
- VERIFIED. Process examples in assembly with prebuilt binaries: `x86-model/x86-user/examples/hello.S`, `echo.S`, `threads.S` (clone with thread flags, futex wait and wake, `lock inc`), and `Steps.lean`, which runs `hello` up to its first system call with the interpreter.
- DOCUMENTED UPSTREAM. `x86-examples` runs real software on the runner (`x86-model/x86-examples/README.md`): a Linux boot (52 million steps), KVM (48 million), Doom (250 million), gcc (230 million), Java (150 million), Lean (720 million), nginx (43 million), Python (340 million), each taking between 3 and 50 minutes. "A run shows that the model can run the program, not that the program is correct or `Defined`". In the process examples (all but `linux` and `kvm`, which run on the whole machine) "your computer answers calls about files, sockets and time".
- DOCUMENTED UPSTREAM. The nginx example serves TLS 1.3 and exercises OpenSSL assembly for elliptic curves, AES-GCM and SHA-2 (and ML-KEM if the client offers it), threads, "Sockets, `epoll` and signals"; "Not on the model: The client, and the kernel's TCP and files, which `x86-run` reaches on the host." (`x86-model/x86-examples/nginx/README.md`).

### 15. Key question: can a verified program be proved correct when it uses networking system calls, according to the model that exists today?

Short answer: the statement can be written, but nothing under `x86-model/` proves one, and the proof would be relative to a network description that the prover invents.

- VERIFIED. What exists. `Correct` takes the world as a parameter and a postcondition over the world state, the event trace and the exit status (`x86-model/x86-user/lean/X86User/Correct.lean`). Socket, epoll, clock and random calls are numbered (`x86-model/x86-user/lean/X86User/Abi/Sysno.lean`), reach the world through the kernel model, by a case of their own for some socket calls or by the default case (`x86-model/x86-user/lean/X86User/Linux/Syscalls.lean:167-176`) and have rows that fix the shape of arguments, results, errors and descriptor use (`x86-model/x86-user/lean/X86User/Linux/External/Rows.lean:51-54,339-350,408-466,508-519`). So a theorem of the form "for every world in which `recvfrom` delivers these datagrams, the program sends those replies" is expressible for AF_INET and AF_INET6 sockets.
- VERIFIED. What the model does not contain. The Linux model has no TCP/IP stack, no peers and no packets: it marshals the call and hands it to the world, with some checks of its own on the way (for `recvfrom`, that the buffer and the place of the address length are apart and not shared, `x86-model/x86-user/lean/X86User/Linux/External/Sockets.lean:13-17`). The content of the network lives entirely in the `World` chosen by the theorem's author.
- ABSENT. A world that describes sockets, and any proof about a program that calls a socket function. A text search for `socket` and `epoll` in `x86-model/x86-demo/` found nothing; the only world constructors defined under `x86-model/` for proofs are `World.ofReplies`, which is generic over the replies and over the requests that are due, and `World.reliableOutput`, which specialises it to the calls of `writeCalls` on one descriptor (`x86-model/x86-demo/X86Demo/Output.lean:69-86`).
- DOCUMENTED UPSTREAM. The only program logic covers "one thread, integer registers, `write` and `exit_group`" (`x86-model/x86-demo/README.md`). A network program needs more calls and usually threads or readiness loops, which have no proof infrastructure here; the demo's infrastructure does have buffers and grants (`Buffer` and `View.Grants`, in its file `ProofInfra/Wp`; the Review section gives the lines).
- DOCUMENTED UPSTREAM. Even with such a world, the result is bounded by the model's weak promises: the proof covers only the errors and short counts that the world gives (`x86-model/x86-user/README.md:47`), clocks may go back (`x86-model/x86-user/docs/COVERAGE.md:170`), no C library start-up is claimed `Defined` (`:3`), and the link between the model and real chips and real Linux is tested, not proved, under the assumptions of sections 10 and 11.
- DOCUMENTED UPSTREAM. Running a network program is not proving it: nginx runs on `x86-run`, but the kernel's TCP is reached on the host and "A run shows that the model can run the program, not that the program is correct" (`x86-model/x86-examples/nginx/README.md`, `x86-model/x86-examples/README.md`).
- UNKNOWN. Whether proofs elsewhere in the repository build such a world. Files outside this subsystem refer to the process model (a text search for `X86User`, `x86-model`, `x86-user` and `x86Isa` outside `x86-model/` found 2,595 occurrences in 285 files at the baseline commit, counted again for the review of 2026-12-21, for example under `rattle/compiler/backend/refinement/linux/lemmas/`), and socket call names such as `Sysno.setsockopt`, `Sysno.getsockopt`, `Sysno.accept4` and `Sysno.recvfrom` occur in `.antt` files under `rattle/`. What those proofs establish belongs to the inventories of the compiler backend and of the library; it was not determined here.

## Limitations and known holes relevant to this subsystem

1. DOCUMENTED UPSTREAM. The central claim is tested, not proved, for chips (`x86-model/x86/docs/CLAIM.md:16-27`) and for Linux (`x86-model/x86-user/README.md:95`).
2. ABSENT. The chip tests behind that claim are not in the repository, by upstream's own statement, and no Linux test harness was found under `x86-model/` (section 12), so the claim cannot be re-run or audited from this tree.
3. DOCUMENTED UPSTREAM. No check in the AnTT copy shows that a definition means the same as its Lean twin (`x86-model/x86/antt/README.md:30`). Proofs made in AnTT against the AnTT model (as the compiler's are) therefore rest on a hand-made copy, while the runner and the hardware tests use the Lean version.
4. DOCUMENTED UPSTREAM. No theorem in the process model relates its step to the machine's step (`x86-model/x86-user/README.md:5`), and nothing there proves that any operating system matches the process interface (`:11`).
5. DOCUMENTED UPSTREAM. None of the listed machine theorems says what a particular instruction does or that rounding is IEEE 754, and that steps keep registers consistent is tested, not proved (`x86-model/x86/docs/THEOREMS.md:5`); nothing there states that machine runs are x86-TSO, and deriving it is left to the client (`:17`); no fair run is proved for the machine (`:31`).
6. DOCUMENTED UPSTREAM. Only server chips were tested; several modelled extensions were never run on any chip (`x86-model/x86/docs/CLAIM.md:83-89`).
7. DOCUMENTED UPSTREAM. The model is silent on side channels (`x86-model/x86/docs/CLAIM.md:16-27`), so it gives no constant-time or leakage guarantee about hardware by itself.
8. DOCUMENTED UPSTREAM. Stock Linux cannot be proved correct on the machine model (`x86-model/x86/docs/CLAIM.md:189`) and the claim does not support a proof that a host confines an untrusted guest (`x86-model/x86/docs/GUESTS.md:7`).
9. DOCUMENTED UPSTREAM. 46 of Linux 6.18's 366 calls have no entry at all; upstream's examples of what is missing in whole or part include `io_uring`, `ptrace`, `bpf`, `perf_event_open` and most of `ioctl` (`x86-model/x86-user/docs/COVERAGE.md:31-39`).
10. DOCUMENTED UPSTREAM. No C library start-up is claimed to be `Defined` (`x86-model/x86-user/docs/COVERAGE.md:3`), so a proof about a whole program linked with a normal libc cannot lean on upstream for its start-up.
11. DOCUMENTED UPSTREAM. The world may give any error that neither the row nor its rules bar, clocks may go back, and no choice left to Linux or the allocator is fair, apart from `boundedChance` (`x86-model/x86-user/docs/COVERAGE.md:149-235`). Liveness proofs that depend on such choices need extra premises.
12. ABSENT. No socket world and no socket proof; the only program logic covers one thread, integer registers, `write` and `exit_group` (section 15).
13. DOCUMENTED UPSTREAM. The demo theorem is Lean only (`x86-model/x86-demo/README.md`).
14. DOCUMENTED UPSTREAM. The runner proves reachability of states, not output; its C shim is trusted; it is not a sandbox (`x86-model/x86-run/README.md:23-42`, `x86-model/README.md:35`). The examples are weak tests and none exercises memory order (`x86-model/x86-examples/README.md`).
15. VERIFIED. The runner and the default build of it need x86-64 Linux (`x86-model/lakefile.lean:15-22`, `x86-model/build_all.sh:7-12`); on other platforms the default build leaves `x86-run` out and still builds `x86`, `x86-user` and `x86-demo`.

## Relevance to Aegis

Aegis is a privacy network that will be written in this language; it needs UDP/TCP sockets, timers and monotonic clocks, randomness, threads or async I/O, cryptography, serialization, bounded parsers and state machines, and later TUN devices.

| Need | Usable today | What blocks it |
|---|---|---|
| UDP and TCP sockets | VERIFIED: rows for `socket`, `bind`, `connect`, `listen`, `accept4`, `sendto`, `recvfrom`, `sendmsg`, `recvmsg`, `sendmmsg`, `recvmmsg`, `setsockopt` for AF_INET and AF_INET6 (`x86-model/x86-user/lean/X86User/Linux/External/Rows.lean:408-487`) | ABSENT: a network world and any socket proof. The world may return any error the row allows; `sendmmsg` may stop after any message; zero-copy sends are not covered (`x86-model/x86-user/docs/COVERAGE.md:35,169,213`) |
| Timers and monotonic clocks | VERIFIED: `clock_gettime` (infallible for clocks 0 to 7), `clock_nanosleep`, `timerfd_*`, POSIX timers as world rows; vDSO entry points named (`Rows.lean:360-364,492-532`; `x86-model/x86-user/lean/X86User/Abi/Vdso.lean`) | DOCUMENTED UPSTREAM: "even `CLOCK_MONOTONIC` may go back, and a wait may end before its time" (`x86-model/x86-user/docs/COVERAGE.md:170`). Monotonicity and timeout accuracy must be assumed in the world |
| Randomness | VERIFIED: `getrandom` rows and vDSO path, `/dev/urandom` as a listed descriptor kind, RDRAND and RDSEED instructions | VERIFIED: values are arbitrary answers of the world or platform (`x86-model/x86/lean/X86/Machine/Step.lean:139`); nothing states unpredictability or distribution. RDRAND may fail forever under `Fair` (`x86-model/x86/docs/THEOREMS.md:43-59`). L20 forbids two threads using one `getrandom` state at the same time |
| Threads | VERIFIED: `clone` with thread flags, `futex`, per-thread store buffers in the kernel model | DOCUMENTED UPSTREAM: program logic is single-threaded (`x86-model/x86-demo/README.md`); under `Allocator.any` `clone` may be refused; Linux's choices are not fair (`x86-model/x86-user/docs/COVERAGE.md:151,179`) |
| Async I/O | VERIFIED: `epoll_*`, `poll`, `ppoll`, `select`, `eventfd` as world rows | ABSENT: `io_uring` and Linux AIO (`io_setup`). `epoll_wait` may fail with EINTR at any time (`x86-model/x86-user/docs/COVERAGE.md:171`) |
| Cryptography | VERIFIED: semantics for AES-NI, VAES, SHA-NI, SHA-512, PCLMULQDQ, GFNI, ADX and BMI2 instructions, so functional correctness of accelerated code is statable | DOCUMENTED UPSTREAM: no side-channel or timing statement at all; instruction meanings are tested, not proved; SHA-512, SM3 and SM4 instructions were never run on a chip |
| Serialization, bounded parsers, state machines | Nothing specific: this subsystem is a machine and operating-system model. Its parsers are the instruction decoder, the ELF loader and those of the runner (`Kernel.parse` for a kernel image, `Options.parse` for the command line) | Out of scope here; these depend on the language and library inventories |
| TUN devices | Nothing | ABSENT: no TUN ioctl, no `/dev/net/tun`; a descriptor of an unlisted kind is undefined act U1 and most of `ioctl` has no entry |

What is usable today, in one sentence: a precise and executable definition of what an x86-64 Linux process may do, including the argument and result shapes of the socket, epoll, clock and random calls, against which correctness statements can be written.

What blocks Aegis, in order of weight: (1) no network world and no socket-level proof infrastructure; (2) no proof support for multi-threaded or event-driven programs; (3) clocks and randomness carry few guarantees: `clock_gettime` cannot fail for clocks 0 to 7, but no clock need be monotonic and nothing says that random values are unpredictable; (4) no side-channel model for cryptographic code; (5) TUN devices and `io_uring` are outside the model; (6) every result is conditional on tested, unproved assumptions about chips and Linux 6.18 and, for AnTT proofs, on a hand-mirrored copy of the model.

## Open questions (UNKNOWN items)

1. VERIFIED (was UNKNOWN; answered by the review of 2026-12-21). `AnswerExists` is proved on the Lean side by `Linux.answerExists` (`x86-model/x86-user/lean/X86User/Proofs/Fair.lean:102`); the statement is in `x86-model/x86-user/lean/X86User/Theorems.lean`.
2. VERIFIED (was UNKNOWN; answered by the review of 2026-12-21). The AnTT proofs of the eighteen statements are imported by `x86-model/x86/antt/X86/Proofs/Proved.antt:4-26` (twelve) and `x86-model/x86-user/antt/X86User/Proofs/Proved.antt:4-17` (six).
3. UNKNOWN. Whether `antt check` and `lake build` succeed at the baseline commit and how long they take (nothing was built).
4. UNKNOWN. How the compiler's AnTT proofs outside this subsystem instantiate `World` (one of them quantifies over any world, `rattle/compiler/backend/refinement/linux/lemmas/AnyWorld.antt:76`), and whether any of them covers a socket call end to end (pointer in section 15).
5. UNKNOWN. The full content and the location of the chip and Linux test suites; the documentation describes their scope only (`x86-model/x86/docs/CLAIM.md:83-116`, `x86-model/x86-user/docs/CLAIM.md:325-331`).
6. UNKNOWN. The number of quirks per vendor; it was not counted. For named choices upstream gives 341 on an Intel family and 382 on an AMD one (`x86-model/x86/docs/CLAIM.md:100`).
7. UNKNOWN. Details of the parts of the documentation that were only sampled: most of `x86-model/x86/docs/MEMORY.md`, `x86-model/x86/docs/GUESTS.md` and `x86-model/x86/docs/ERRATA.md`, and the row groups of `Rows.lean` for files, processes and signals.
8. UNKNOWN. Whether the 2,595 references to the process model from outside `x86-model/` use the Lean or only the AnTT version (the sampled ones are `.antt` files).

## Review

- Date: 2026-12-21
- Reviewer: second reader, adversarial, a model of another family than the one that wrote this file. Read-only: nothing was built or executed. The reader was asked seventeen times, once for each range of lines, and each time it opened the baseline commit's files by repo-relative path and line and ran its own searches and counts.
- Scope: the whole file as it was, lines 1 to 421. Each of its 301 bullets and table rows, and each of eight paragraphs that state facts, came back at least once.
- Claims checked: 493
- Verdicts: CONFIRMED 333, IMPRECISE 123, WRONG 10, UNCHECKABLE 27
- Each of the 133 claims marked IMPRECISE or WRONG was compared with its source at the baseline commit before this file was changed. 132 of them led to the 105 corrections below, which changed 122 lines; one row covers a fact that the file stated in several places. One objection was not accepted, and it is given after the table. Three more lines were changed after the check of citations, as told below. The new wording is this file's own and says no more than the source. No line was added or removed above this section, so its line numbers are those that the reader saw.

Corrections made in this file:

| Claim | Was | Now | Evidence |
|---|---|---|---|
| Extensions that leave user code stuck (Summary 2) | Transactions, Key Locker and MPX are stuck | Starting a transaction, and using Key Locker or MPX | `x86-model/x86/docs/COVERAGE.md:23-24` |
| Memory against x86-TSO (Summary 3, table row, section 6) | Deliberately looser than x86-TSO; each departure tied to a named choice; the summary table from line 17 | It allows behaviours that plain TSO does not; an entry is covered by a `Choice`, a fixed rule, an assumption or a stuck state; `Profile.strict` is tighter than a bytewise TSO in one place; the table starts at line 32 | `x86-model/x86/docs/MEMORY.md:3,32,123`, `x86-model/x86/README.md:125` |
| The 45 calls with no world row (Summary 6, section 9) | Modelled inside the kernel model and handled entirely by it | They have a case in the kernel model; some of those cases still ask the world, as `execve` and `shmat` do | `x86-model/x86-user/lean/X86User/Linux/Execve/Call.lean:71`, `x86-model/x86-user/lean/X86User/Linux/Mm/Mmap.lean:247-256` |
| Counts of files (table rows, section 4) | 414 Lean files under `x86-model/x86/lean`; 459 files under `x86-model/x86/antt` | 415 Lean files, 414 of them under `X86/`; 459 `.antt` files; the process model has a root file too | A count of the paths of the baseline tree |
| Files that exist only in AnTT (section 4) | Indexes, `Init`, `Std`, `Proofs/Unfold` and `Proofs/Basics` | Also the 23 files of the machine's `Proofs/Encode/Terms` | A count of the paths of the baseline tree |
| EVEX lines and AVX-512F (table row, section 5) | Every EVEX line needs AVX-512F, and lengths below 512 need AVX-512VL | `evexAt` adds AVX-512F, and `evex` and `evex256Up` also ask for AVX-512VL; `evexWhen`, `vexOrApx` and `map4` do not add AVX-512F | `x86-model/x86/lean/X86/Decode/Line.lean:111-117,158-164,170-179` |
| Extensions never run on a chip (table row, section 5) | AVX10, APX and AMX | APX, AVX10.2 and the newer AMX instructions | `x86-model/x86/docs/CLAIM.md:86` |
| Where the meaning of those extensions comes from (section 5) | From the manuals only; every meaning was compared with chips by testing | No run on a chip stands behind them, and the comparison by testing leaves them out | `x86-model/x86/docs/CLAIM.md:86` |
| Omitted extensions (table row) | Their opcodes decode to `.unmodelled` | Bytes that the decoder rejects become `.unmodelled` when the processor may give the opcode a meaning that the model omits | `x86-model/x86/lean/X86/Decode/Unmodelled.lean:28-41`, `x86-model/x86/lean/X86/Decode/Decoder.lean:156` |
| Where the tests are (table row, section 12, Limitations 2, Open question 5) | Upstream says that the hardware and Linux tests are not part of the repository | It says so of the tests on chips; it describes the Linux tests without saying where they are, and none was found under `x86-model/` | `x86-model/x86/docs/CLAIM.md:16`, `x86-model/x86-user/docs/CLAIM.md:331` |
| Socket calls (table row, section 15) | World rows only; the model only marshals a call and hands it to the world | Behind a family check and marshalling in the kernel model, which also checks the buffers of `recvfrom` | `x86-model/x86-user/lean/X86User/Linux/Syscalls.lean:167-175`, `x86-model/x86-user/lean/X86User/Linux/External/Sockets.lean:13-17` |
| `epoll` and EINTR (table row) | EINTR may come at any time | The three wait calls may be cut with EINTR, and `epoll_wait` may fail with it though no handler ran | `x86-model/x86-user/lean/X86User/Linux/External/Rows.lean:344-350`, `x86-model/x86-user/docs/COVERAGE.md:171` |
| Lines of the memory calls (table row) | Lines 47 to 50, which hold only `mmap` | Lines 47 to 70 | `x86-model/x86-user/lean/X86User/Linux/Syscalls.lean:47-70` |
| Lines of the process calls (table row, section 9) | Lines 85 to 89 for six calls, all in the kernel model | Lines 85 to 91 for the table row and 85 to 94 for the six; `wait4` goes through `waitFor`, which asks the world | `x86-model/x86-user/lean/X86User/Linux/Syscalls.lean:85-94` |
| Third-party licences (table row) | Apache-2.0 and public domain | Apache-2.0 for XED and Lean 4, a public-domain dedication for SplitMix64, and a readme with no licence file for Cephes | `x86-model/third_party/cephes/readme` and the three `LICENSE` paths of the baseline tree |
| `env.sh` and `ANTT_HOME` (section 2) | Requires `ANTT_HOME` to be an absolute path | Only when it is set; when it is unset `antt` comes from `PATH` and the script only warns | `x86-model/env.sh:12-21`, `x86-model/README.md:21` |
| C compiler (section 2) | Required for the runner only | The runner's is the only lakefile that names `cc`, and upstream lists a C compiler among the needs of `x86-run` | `x86-model/x86-run/lakefile.lean:13,19`, `x86-model/README.md:27` |
| Quotation from the notice (section 3) | Began with a lower-case letter | As written in the notice | `x86-model/x86/NOTICE:12` |
| Licence headers (section 3) | First-party files carry them | First-party source files do; the Markdown files carry no SPDX line | A search of the baseline tree |
| Modes (section 5) | Real mode | Real mode without A20 masking | `x86-model/x86/docs/COVERAGE.md:7` |
| AVX2 example (section 5) | Lines 249 to 251 as VPERMQ and VPERMD in 256-bit AVX2 form | Line 251 is VPERMD with `vex256 [.avx2]`; lines 247 to 249 are EVEX forms | `x86-model/third_party/xed/x86/lean/X86/Decode/Map/Map0F38.lean:247-251` |
| Entry of CPUID (section 5) | Three lines cited for four instructions | Line 816 is cited too | `x86-model/third_party/xed/x86/lean/X86/Decode/Map/Map0F.lean:816` |
| Key Locker entries (section 5) | One range, lines 813 to 851 | Six ranges, since other instructions sit between them | `x86-model/third_party/xed/x86/lean/X86/Decode/Map/Map0F38.lean:813-921` |
| Stuck user code, and looser or narrower than a manual (section 5) | Hypervisor calls and bytes of omitted extensions; looser and narrower in the cases N1 to N80 | Calling a hypervisor outside the model, and bytes that may belong to an omitted extension; the looser cases are a list of their own and N1 to N80 number the narrower ones | `x86-model/x86/docs/COVERAGE.md:23-25,77,139-293` |
| Proof of `AnswerExists` (section 8, Open question 1) | Not located | `Linux.answerExists` | `x86-model/x86-user/lean/X86User/Proofs/Fair.lean:102` |
| AnTT proofs of the eighteen statements (section 8, Open question 2) | Not located | Two files import them, twelve and six | `x86-model/x86/antt/X86/Proofs/Proved.antt:4-26`, `x86-model/x86-user/antt/X86User/Proofs/Proved.antt:4-17` |
| Faults (section 9) | Faults become signals | Most exceptions do; page faults and XFD faults have handlers of their own and the rest is unmodelled | `x86-model/x86-user/lean/X86User/Linux/Kernel.lean:121-138` |
| Socket options (section 9) | Option ranges with exclusions; admitted by numeric range | Ranges with exclusions at five levels, one option at SOL_MPTCP, any number at six levels, and two options with rows of their own | `x86-model/x86-user/lean/X86User/Linux/External/Rows.lean:459-487` |
| Calls passed to the world (section 9) | Everything else in the table, unchanged | Every call with no case of its own; some calls with a case are passed on with changes | `x86-model/x86-user/lean/X86User/Linux/Syscalls.lean:122-128,156-157,176` |
| Search of section 9 (section 9, and the table row on TUN and TAP devices) | Unrelated hits for `sendfile` and `splice`; no search for `tap` | Those two names are other calls; a search for `tap` that ignores case found only `demandLimitApart` | `x86-model/x86-user/lean/X86User/Linux/External/Sockets.lean:64,77` |
| Where the chip claim ends (section 10) | Where the model is stuck | Where a processor is stuck; if only user code is stuck the rest goes on | `x86-model/x86/docs/CLAIM.md:21` |
| A3 (section 10) | The reads of a delivery, far transfer or IRET | The reads outside the virtual APIC, in a race with other agents, for seven kinds of operation | `x86-model/x86/docs/CLAIM.md:199` |
| A4 (section 10) | With the resume flag set, before an interrupt | That starts with the flag set, before an interrupt or trap; a second rule on masked stores | `x86-model/x86/docs/CLAIM.md:200` |
| A6 (section 10) | Memory that is not RAM | A page that is not RAM, cached or not, for the machine or a guest; outside guests only write-back pages are bound | `x86-model/x86/docs/CLAIM.md:202` |
| A7 (section 10) | Atomic within an aligned 8 bytes; MOVNTDQA acts as a plain load | Atomic if they fit in an aligned 8 bytes; MOVNTDQA is ordered as a plain load | `x86-model/x86/docs/CLAIM.md:203` |
| A9 (section 10) | Overlapping bytes 1 to 63 apart | Bytes that it both reads and writes, with no interrupt, fault or change of mapping between | `x86-model/x86/docs/CLAIM.md:205` |
| A11 (section 10) | No exception | Except in ARPL and the header of XSAVE | `x86-model/x86/docs/CLAIM.md:210` |
| A12 (section 10) | It marked the entry; no mark lets a store pass MFENCE | It marked an entry for the same page that permits it; no mark passes a store to its entry across MFENCE | `x86-model/x86/docs/CLAIM.md:211` |
| A13 (section 10) | A paging entry | A missing or malformed one | `x86-model/x86/docs/CLAIM.md:212` |
| A15 (section 10) | The dirty-flag updates of older stores | Those set in the first table; other processors see the accessed flags of older loads before it | `x86-model/x86/docs/CLAIM.md:214` |
| A16 (section 10) | Walks find tables only in write-back RAM; a large page over several memory types is excluded | In a guest, a walk made without an access; each byte of such a page has its own type | `x86-model/x86/docs/CLAIM.md:223-225` |
| A19 (section 10) | It ends between instructions; no covered entry changes until TLBSYNC ends | Unless the processor runs in another context or guest; the second rule holds if a second table is flushed, with two exceptions | `x86-model/x86/docs/CLAIM.md:228-229` |
| A20 (section 10) | Always | With paging or a second table on | `x86-model/x86/docs/CLAIM.md:233` |
| A21 (section 10) | Intel runs what the processor itself wrote | Except for non-temporal stores | `x86-model/x86/docs/CLAIM.md:238` |
| A26 (section 10) | Encryption bits are not set and the RMP table is not RAM | Which entries count, the exceptions for SME and for guest-physical addresses under EPT, and the pages that the table assigns | `x86-model/x86/docs/CLAIM.md:249-254` |
| A27 (section 10) | Whatever happened before the start | What broke a row or is stuck in the model; stuck code is one of the places where it shows | `x86-model/x86/docs/CLAIM.md:258` |
| A30 (section 10) | Delivery is the same in both modes | A message from another processor reaches a processor in xAPIC mode exactly if it would in x2APIC mode | `x86-model/x86/docs/CLAIM.md:285` |
| A35 (section 10) | It leaves no other trace | Its interrupt, its port accesses and the loads that serve no call are left out of the run | `x86-model/x86/docs/CLAIM.md:289` |
| A40 (section 10) | What CPUID reports | In the listed leaves, with exceptions for linear and physical addresses | `x86-model/x86/docs/CLAIM.md:310` |
| A41 (section 10) | An access refused for a time | Refused by the hypervisor or by AMD's table of page owners; a rule for a stopped machine | `x86-model/x86/docs/CLAIM.md:311-312` |
| A42 (section 10) | It touches only write-back RAM | It runs under page tables in write-back RAM and uses no RAM that is mapped otherwise or with two types | `x86-model/x86/docs/CLAIM.md:322-323` |
| A44 (section 10) | Timing, prediction and power errata | Published ones | `x86-model/x86/docs/CLAIM.md:335` |
| A45 (section 10) | Microcode is at least the vendor's of December 2026 | No departure comes from microcode that is older, not released by the vendor or not loaded as it asks | `x86-model/x86/docs/CLAIM.md:336` |
| Simulation of whole runs (section 11) | Cited to line 27 | Line 3 says it | `x86-model/x86-user/docs/CLAIM.md:3` |
| L1 (section 11) | While the process runs; every processor is the model that booted | While a processor runs code of the process; the pages of the process are write-back; the kernel booted on this model of chip; an MSR in `Regs` | `x86-model/x86-user/docs/CLAIM.md:241-243` |
| L3 (section 11) | Linux flushes before it reuses a frame | It interrupts or flushes the processor, or waits for its thread | `x86-model/x86-user/docs/CLAIM.md:244` |
| L5 (section 11) | Any mapping | A mapping of a file or of the page of zeros | `x86-model/x86-user/docs/CLAIM.md:246` |
| L6 (section 11) | Cases where no entry changes | A call that removes write access but changes no entry; a rule on stores that INVLPGB names | `x86-model/x86-user/docs/CLAIM.md:247-250` |
| L7 (section 11) | Code it could have run | On the processor it left | `x86-model/x86-user/docs/CLAIM.md:251` |
| L8 (section 11) | It uses no SEV or TDX; the same user configuration | The virtual machine has no key of its own, is not stopped for good or copied, and since the kernel began to boot moves only between machines and cores of one `UserConfig` | `x86-model/x86-user/docs/CLAIM.md:252-255` |
| L9 (section 11) | The descriptor-table entries of Linux 6.18 | With `linuxGdt`, descriptors 5 and 6 of the GDT | `x86-model/x86-user/docs/CLAIM.md:256` |
| L11 (section 11) | The vDSO as mapped | Or none if none is mapped; conditions on the clock call and on the caller's values | `x86-model/x86-user/docs/CLAIM.md:258` |
| L12 (section 11) | Without fault injection | Fault injection has failed nothing since boot; rseq debug checks are off; no `CONTEXT_TRACKING_USER_FORCE` | `x86-model/x86-user/docs/CLAIM.md:259-261` |
| L13 (section 11) | PID 1 spared, not stopped or dying | The first process of a PID namespace; the first program may start dying of a signal that is due and not ignored | `x86-model/x86-user/docs/CLAIM.md:262-263` |
| L14 (section 11) | What seccomp filters and missing features do | What seccomp does with calls that it does not pass, and the errors of calls and commands that the kernel was built without and that fail before using memory | `x86-model/x86-user/docs/CLAIM.md:269` |
| L15 (section 11) | Security modules and BPF programs | Other than a seccomp filter; the `execve` that starts the process; what they may deny or fail | `x86-model/x86-user/docs/CLAIM.md:272-274` |
| L16 (section 11) | `fixedLayout`, `descriptors` and `fdLimit` are true | `fixedLayout` is set only under conditions and the other two describe the start; the file is the one loaded after scripts and `binfmt_misc` | `x86-model/x86-user/docs/CLAIM.md:276-278` |
| L17 (section 11) | They fail only harmlessly | Or as an error, refusal or act left to the world or the allocator; limits in `/proc/sys/vm` | `x86-model/x86-user/docs/CLAIM.md:279` |
| L18 (section 11) | Pages that Linux touches can be brought in and written | Unless the page `mustFault` or is `pastEof`; written if promised or given up by `MADV_FREE` | `x86-model/x86-user/docs/CLAIM.md:280` |
| L20 (section 11) | Nine rules, four of them without their conditions | Twelve rules, with the conditions of those on patching, non-temporal stores, masked accesses and disabled instructions | `x86-model/x86-user/docs/CLAIM.md:282-290` |
| L21 (section 11) | Unrequested activity; raw access | Unasked by Linux; raw access by processes that are no part of the system; settings that turn off what Linux needs | `x86-model/x86-user/docs/CLAIM.md:291-295` |
| When an undefined act counts (section 11) | A run that performs one is outside the claim | A process is not `Defined` if its world can make one in a reachable state | `x86-model/x86-user/docs/CLAIM.md:184` |
| U1 (section 11) | Using such a descriptor; pidfds; regular files | Having one, or a call that tries to open or drops one; descriptors of processes and not of threads; files that store data and regular files that a server makes up | `x86-model/x86-user/docs/CLAIM.md:186-187,232-233` |
| U2 (section 11) | Writing its own `mem`; `process_vm_writev` to others; writing mounted block devices | Having that file open for writing; reaching its own space with another number; a device or file that holds a mounted file system, serves as swap or backs a device in use; device changes that are not harmless | `x86-model/x86-user/docs/CLAIM.md:188-190` |
| U3 (section 11) | hugetlbfs or non-regular files | Also a cramfs read in place and files that do not store data; `/dev/zero` and the SELinux `status` file may be mapped | `x86-model/x86-user/docs/CLAIM.md:191-193` |
| U4 (section 11) | The file or its interpreter changes | Other bytes or another size, lost private copies, or bytes past its end | `x86-model/x86-user/docs/CLAIM.md:194` |
| U5 (section 11) | O_DIRECT on a mapped file | Other than on tmpfs; a direct transfer that reaches a dropped page | `x86-model/x86-user/docs/CLAIM.md:195` |
| U7 (section 11) | Outside changes to private memory; breakpoints; image restore | Other than for a buffer of a call; a breakpoint on a whole processor or in a model thread; a restore that is not harmless | `x86-model/x86-user/docs/CLAIM.md:198-204` |
| U9 (section 11) | A server, daemon or device | Not its driver; a reply other than the model allows | `x86-model/x86-user/docs/CLAIM.md:205` |
| U12 (section 11) | A thread told to end while faults or futex lookups are pending | When that loses a store or wake or brings a signal that is not harmless | `x86-model/x86-user/docs/CLAIM.md:213` |
| U13 (section 11) | Effects before stores reach memory; `futexLockPi` returning EDEADLK | Effects of a world call or `sigaction` that has returned; EDEADLK though the word does not name the caller | `x86-model/x86-user/docs/CLAIM.md:219,228` |
| Tested chip families (section 12) | The lines of the signatures cited for the list of families | The inductive type is cited too | `x86-model/x86/lean/X86/Chip/Chip.lean:13-18` |
| Parts that were tested (section 12) | Only the server parts above | And a few like them | `x86-model/x86/docs/CLAIM.md:84` |
| Numbers of the tests (section 12) | Undefined behaviour settled on at least 20 cases; microcode current as of December 2026 | A fixed result counts as settled for a family on 20 distinct cases and none against; `measured` covers microcode current in December 2026 or later, and some tests ran on older | `x86-model/x86/docs/CLAIM.md:112-113` |
| Needs of the runner (section 13) | Over 1 GB of memory and 9 GiB of address space | Also at least 16 open files, and 14 GiB to start a child | `x86-model/x86-run/README.md:11` |
| `check.sh` (section 13) | Boots a tiny kernel with three options | Three boots, one option each; `BUILD_ONLY` skips them and `BOOT_ONLY` skips the comparisons | `x86-model/x86-run/check.sh:14,31-34` |
| Who answers the calls of the examples (section 14) | In these runs | In the process examples; `linux` and `kvm` run on the whole machine | `x86-model/x86-examples/README.md:18-19` |
| nginx and ML-KEM (section 14) | Exercised | If the client offers it | `x86-model/x86-examples/nginx/README.md:16` |
| Rows of `getrandom` (section 15) | Outside the cited ranges | Lines 51 to 54 are cited | `x86-model/x86-user/lean/X86User/Linux/External/Rows.lean:51-54` |
| Worlds of the demo (section 15) | Two worlds that answer `write` and `writev` only | `World.ofReplies` is generic; `World.reliableOutput` specialises it to the calls of `writeCalls` on one descriptor | `x86-model/x86-demo/X86Demo/Output.lean:69-86` |
| Proof infrastructure for buffers (section 15) | None | The demo's has buffers and grants | `x86-model/x86-demo/X86Demo/ProofInfra/Wp.lean:102-106` |
| References from outside `x86-model/` (section 15, Open question 8) | 2,472 occurrences in 288 files | 2,595 in 285 files | Counted again with `git grep` at the baseline commit |
| Reach of upstream's negative statements (Limitations 3, 4 and 5) | No check, no theorem, nothing proves | Said of the AnTT copy, of the process model and of the listed machine theorems; register consistency is tested, not proved; deriving TSO is left to the client | `x86-model/x86/antt/README.md:30`, `x86-model/x86-user/README.md:5,11`, `x86-model/x86/docs/THEOREMS.md:5,17` |
| Side channels (Limitations 7) | Constant-time or leakage claims cannot be made with it | It gives no such guarantee about hardware by itself | `x86-model/x86/docs/CLAIM.md:19` |
| Guests (Limitations 8) | They cannot be proved confined | The claim does not support a proof that a host confines an untrusted guest | `x86-model/x86/docs/GUESTS.md:7` |
| Calls with no entry (Limitations 9) | The four named calls and most of `ioctl` have no entry | They are upstream's examples of what is missing in whole or part | `x86-model/x86-user/docs/COVERAGE.md:31-34` |
| C library start-up (Limitations 10) | Programs linked with a normal libc are outside what can be proved | A proof about such a whole program cannot lean on upstream for its start-up | `x86-model/x86-user/docs/COVERAGE.md:3` |
| Freedom of the world and fairness (Limitations 11) | The world may refuse or cut most calls; no choice left to Linux is fair | It may give any error that neither the row nor its rules bar; no choice left to Linux or the allocator is fair, apart from `boundedChance` | `x86-model/x86-user/docs/COVERAGE.md:151,213` |
| Program logic (Limitations 12) | No general program logic | The only one covers one thread, integer registers, `write` and `exit_group` | `x86-model/x86-demo/README.md` |
| Other platforms (Limitations 15) | Only the proofs build | The default build leaves `x86-run` out and still builds the other three packages | `x86-model/lakefile.lean:18-20` |
| State of `getrandom` (Relevance) | Two threads sharing one state | Using one state at the same time | `x86-model/x86-user/docs/CLAIM.md:290` |
| Parsers (Relevance) | Only the instruction decoder and the ELF loader | The runner has its own for a kernel image and for the command line | `x86-model/x86-run/X86Run/Boot/Image.lean:55`, `x86-model/x86-run/X86Run/Boot/Main.lean:30` |
| Clocks and randomness (Relevance) | No guarantees beyond their shape | Few: `clock_gettime` cannot fail for clocks 0 to 7, and no clock need be monotonic | `x86-model/x86-user/lean/X86User/Linux/External/Rows.lean:509`, `x86-model/x86-user/docs/COVERAGE.md:170` |
| Worlds in the compiler's proofs (Open question 4) | Unknown how they instantiate `World` | One of them quantifies over any world; the rest of the question stands | `rattle/compiler/backend/refinement/linux/lemmas/AnyWorld.antt:76` |
| Named choices (Open question 6) | Not counted | Upstream gives 341 on an Intel family and 382 on an AMD one; quirks are still not counted | `x86-model/x86/docs/CLAIM.md:100` |

The objection that was not accepted says that the open question about documentation that was only sampled (line 420) should name details of those files. The item states what this inventory did not read in full, and the reader's examples are a sample as well.

One objection was met in another line than the one it names: the table row on TUN and TAP devices (line 61) stands, and the search of section 9 that it relies on (line 227) now covers `tap`.

Two details in the reader's objections were wrong and were not copied. It explained the count of 415 Lean files by a lakefile, and the extra file is the root `X86.lean`. It placed `madvise` at line 69 of `Syscalls.lean`, which holds `mincore`; `madvise` is at line 70.

Added by this review: a count by script of the calls at the baseline commit, which the reader had not repeated. `Abi/Sysno.lean` names 320 calls, 275 of them occur as the name of a row in `Rows.lean` and 45 do not, and those 45 are the names that section 9 lists. Five of the 45 have no case in `Syscalls.lean`: four are in `dispatch`, and `restart_syscall` is handled at `x86-model/x86-user/lean/X86User/Linux/Kernel.lean:56`. Also added are the search for `tap` in section 9 and the answers to the first two open questions.

The check of citations listed five quoted texts of this file that were not, as written, in the lines cited beside them. Three were changed after the reader's pass, in lines that it had not objected to: the quotation of line 81 now has the capital letter of its source (`x86-model/README.md:8`), and two phrases of this file's own lost their quotation marks (lines 43 and 228). Two remain, and neither is a wrong quotation: one is in the cited file once markup is ignored (line 120), and one is an example sentence of this file's own (line 367).

Confirmed by the reader and read again here: the cases of the memory and process calls in `Syscalls.lean`; the `epoll` rows and `socketOptions` in `Rows.lean`; the builders of `Line.lean`; the limits stated before the list of chip assumptions; the paragraphs of every assumption and undefined act whose row changed; the kinds of descriptor listed for U1; the families of `inductive Chip`; the default target of `x86-model/lakefile.lean`; the steps of `check.sh`.

Confirmed by the reader and not compared again here: the rest of the 333 claims. Among them are the structure of `x86-model/` and the roles of its folders; the multiprocessor section; the statements of the eighteen theorems and the places of their Lean proofs, apart from `AnswerExists`; the rows A1, A2, A5, A8, A10, A14, A17, A18, A22, A23, A25, A28, A29, A31, A32, A34, A37, A38, A43, A46, A48 and A49, L4, L10 and L19, and U6 and U11; the proofs about the runner and its list of refused calls; boot mode; the demo compiler and its theorem; the step counts of the examples.

Not reviewed:

- No proof was checked and nothing was built. A theorem marked VERIFIED still means that its statement and the place of its proof were read.
- The 27 claims marked UNCHECKABLE. They are statements about what the first reader did, absences across the whole subsystem, counts that the reader could not repeat, and open questions. Two of the counts are settled by the count by script above (lines 17 and 51).
- In a line with several statements, a statement that the reader did not list was not checked.
- The reader named 18 points that it had not checked, among them the entries of each named extension (line 13), the per-thread store buffers of the kernel model (line 402), the meaning of each listed cryptographic instruction (line 404) and the count of 366 calls of Linux 6.18 (line 385). Four of them are settled by the counts of this review (lines 17, 51, 203 and 421); the other fourteen stand.
- Where the reader cited more source lines than were opened here, the new wording cites only what was opened. The batches of `recvmmsg` and `sendmmsg` in `Sockets.lean`, the concrete world used by the compiler's proofs and the rest of the demo's proof infrastructure were not read (lines 368, 417 and 370).
