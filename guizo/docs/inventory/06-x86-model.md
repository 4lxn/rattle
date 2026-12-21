# The formal x86 processor and Linux process model

- Baseline commit: `3237c1496bb7566637d2bacf51c67d8c984d4e56` (fork of `anthropics/rattle`, fork name Guizo)
- Inventory date: 2026-12-20
- Scope: everything under `x86-model/` (`x86`, `x86-user`, `x86-run`, `x86-demo`, `x86-examples`, `third_party`, and the top-level build files)
- Method: read-only audit of documentation, directory listings and key source files. Nothing was built, type-checked or executed. "Proved" below means that a proof term exists in the source and that the build is designed to reject gaps; the proofs were not re-checked for this inventory.
- Labels: VERIFIED (the code, proof or test that shows it was read), DOCUMENTED UPSTREAM (stated by upstream documentation, not independently checked), UNKNOWN (could not be determined), ABSENT (searched for and not found; the search is stated).
- Abbreviation used in evidence: `MAPS/` stands for `x86-model/third_party/xed/x86/lean/X86/Decode/Map/` (the decode tables; the files of the same names under `x86-model/x86/lean/X86/Decode/Map/` are symbolic links to them).

## Summary

1. `x86-model/` holds a formal small-step semantics of x86-64 machines (`x86`) and of a process under Linux 6.18 (`x86-user`), each written twice: in Lean 4 (the source of truth, also used by the runner) and in AnTT (a hand-mirrored twin). No tool checks that the two versions mean the same.
2. Instruction coverage is broad: legacy code, SSE to SSE4.2, AVX, AVX2, FMA, BMI, ADX, AVX-512, AVX10.2, APX, AMX, AES-NI and VAES, SHA-1/SHA-256/SHA-512, SM3/SM4, PCLMULQDQ, GFNI, RDRAND/RDSEED, CET, VMX and SVM. Transactions (TSX), Key Locker and MPX are stuck; retired extensions are omitted.
3. Memory is a per-agent store-buffer model that is deliberately looser than x86-TSO; theorems relate it to the reference models Ex86 and x86-TSO. The machine has `n` processors; Linux threads each get their own store buffer.
4. Eighteen metatheorems are stated in Lean (12 machine, 6 process) with no `sorry`, no extra axioms and a build-time gate. None says what a particular instruction does.
5. That real chips and real Linux behave as the model says is "tested, not proved", under 44 chip assumptions (A1 to A49), 20 Linux assumptions (L1, L3 to L21) and 11 classes of undefined acts. The test suites are not in the repository.
6. The Linux model names 320 system calls: 45 are modelled inside the kernel model (mmap, clone, futex and so on) and 275 are answered by a "world" through typed rows (sockets, epoll, clocks, getrandom, files).
7. Networking: socket calls exist as world rows for six address families, but the network is not modelled. A proof must bring its own `World`. No socket world, no proof about a socket program and no program logic beyond one thread with `write` and `exit_group` exists under `x86-model/`.
8. `x86-run` executes Linux binaries on the model (about 250,000 instructions per second upstream figure) and boots Linux; it proves only that each state it holds is reachable in the model, not the output.
9. `x86-demo` is a verified compiler of arithmetic expressions to ELF, proved in Lean only.
10. Build needs Lean 4.33.1 (no Mathlib), the AnTT checker from this repository, and a C compiler plus x86-64 Linux for the runner.

## Inventory table

| Capability | Status | Classification | Evidence | Notes |
|---|---|---|---|---|
| Machine semantics in Lean (`x86 cfg` as a labelled transition system) | exists | VERIFIED | `x86-model/x86/lean/X86/Model.lean`; 414 Lean files under `x86-model/x86/lean` | Source of truth (`x86-model/x86/README.md:3`) |
| Machine semantics in AnTT | exists | VERIFIED | 459 files under `x86-model/x86/antt`; `x86-model/x86/antt/antt-project.json` | Files read, not checked with `antt` here |
| Mechanical check that Lean and AnTT definitions agree | missing | DOCUMENTED UPSTREAM | `x86-model/x86/antt/README.md:30` | Mirroring is manual |
| SSE to SSE4.2, AVX, AVX2, FMA, BMI, ADX | exists | VERIFIED | `MAPS/Map0F.lean:446`, `MAPS/Map0F38.lean:36,249-251,736,867,889-895` | One table line often covers the SSE, VEX and EVEX forms |
| AVX-512 (F, VL, BW, VNNI and others) | exists | VERIFIED | `x86-model/x86/lean/X86/Decode/Line.lean:162-188`; `MAPS/Map0F38.lean:370,451`; `MAPS/Map0F3A.lean:172` | EVEX lines require AVX-512F |
| AVX10.2, APX, AMX | exists | VERIFIED | `x86-model/x86/lean/X86/Config/Feature.lean:143,178-179`; `MAPS/Map4.lean:299`; `MAPS/Map0F38.lean:348` | Never run on a chip by upstream (`x86-model/x86/docs/CLAIM.md:83-89`) |
| AES-NI and VAES | exists | VERIFIED | `MAPS/Map0F38.lean:831-852`; `x86-model/x86/lean/X86/Insn/Simd/Crypto.lean` | 128, 256 and 512 bit forms |
| SHA-1 and SHA-256 instructions | exists | VERIFIED | `MAPS/Map0F38.lean:772-793`; `MAPS/Map0F3A.lean:414` | |
| SHA-512, SM3, SM4 instructions | exists | VERIFIED | `MAPS/Map0F38.lean:784-795,821-830` | Never run on a chip by upstream (`x86-model/x86/docs/CLAIM.md:83-89`) |
| PCLMULQDQ, VPCLMULQDQ, GFNI | exists | VERIFIED | `MAPS/Map0F3A.lean:265-270`; `MAPS/Map0F38.lean:796` | |
| RDRAND and RDSEED | exists | VERIFIED | `MAPS/Map0F.lean:969-974`; `x86-model/x86/lean/X86/Insn/System/SystemInstr.lean:142-143`; `x86-model/x86/lean/X86/Machine/Step.lean:139` | Any 64-bit value or failure; no entropy statement |
| RDTSC and RDTSCP | exists | VERIFIED | `MAPS/Map0F.lean:133,334` | Value comes from the platform or world |
| Transactions (TSX) | partial | DOCUMENTED UPSTREAM | `x86-model/x86/docs/COVERAGE.md:18-28`; decode line at `MAPS/OneByte.lean:287` | Decoded, but starting a transaction is stuck |
| Key Locker, MPX | partial | DOCUMENTED UPSTREAM | `x86-model/x86/docs/COVERAGE.md:18-28`; `MAPS/Map0F38.lean:813-851` | Decoded, stuck for user code |
| Retired extensions (XOP, LWP, FMA4, TBM, 3DNow!, Xeon Phi AVX-512 subsets) | missing | VERIFIED | `x86-model/x86/lean/X86/Decode/Unmodelled.lean` | Opcodes decode to `.unmodelled` |
| Store-buffer memory model, looser than x86-TSO | exists | VERIFIED | `x86-model/x86/lean/X86/Machine/Memory.lean`; `x86-model/x86/docs/MEMORY.md:9-60` | Departures from TSO are named choices |
| Theorem "runs of the machine are x86-TSO" | missing | DOCUMENTED UPSTREAM | `x86-model/x86/docs/THEOREMS.md:17` | Parts exist (`RunsAreEx86`, `Ex86IsTso`); combining them is left to the client |
| Multiprocessor machine (`n` processors) | exists | VERIFIED | `x86-model/x86/lean/X86/Machine/Machine.lean`; `x86-model/x86/example/X86Example/StoreBuffering.lean` | |
| Paging, interrupts, x2APIC, CET, VMX, SVM | exists | DOCUMENTED UPSTREAM | `x86-model/x86/docs/COVERAGE.md:7-12` | Not read in depth for this inventory |
| Encoder with round-trip theorems | exists | VERIFIED | `x86-model/x86/lean/X86/Theory/Theorems.lean`; `x86-model/x86/lean/X86/Proofs/Encode/RoundTrip.lean:97-115` | Limits in `x86-model/x86/docs/THEOREMS.md:21-27` |
| Executable interpreter proved exact against the relation | exists | VERIFIED | `x86-model/x86/lean/X86/Proofs/Interp.lean:301`; `x86-model/x86-user/lean/X86User/Proofs/Interp.lean:307` | |
| Proof that an instruction matches hardware | missing | DOCUMENTED UPSTREAM | `x86-model/x86/docs/THEOREMS.md:5`; `x86-model/x86/docs/CLAIM.md:16-27` | Tested, not proved |
| Hardware and Linux test suites in the repository | missing | ABSENT | Search described in section 12 | Upstream says they are not part of the repository |
| Linux process model (kernel as a parameter, world as an automaton) | exists | VERIFIED | `x86-model/x86-user/lean/X86User/Linux/Kernel.lean:159-175`; `x86-model/x86-user/lean/X86User/Machine/World.lean` | Linux 6.18 |
| System call table (320 names) | exists | VERIFIED | `x86-model/x86-user/lean/X86User/Abi/Sysno.lean` | 46 of Linux's 366 have no entry (`x86-model/x86-user/docs/COVERAGE.md:31-39`) |
| Socket system calls | partial | VERIFIED | `x86-model/x86-user/lean/X86User/Linux/External/Rows.lean:408-466`; `x86-model/x86-user/lean/X86User/Linux/External/Signature.lean:315` | World rows only; six families; no network model |
| epoll | partial | VERIFIED | `x86-model/x86-user/lean/X86User/Linux/External/Rows.lean:339-350` | World rows; EINTR may come at any time |
| clock_gettime and other clocks | partial | VERIFIED | `x86-model/x86-user/lean/X86User/Linux/External/Rows.lean:508-519`; `x86-model/x86-user/lean/X86User/Abi/Vdso.lean` | Monotonicity is not promised (`x86-model/x86-user/docs/COVERAGE.md:170`) |
| getrandom | partial | VERIFIED | `x86-model/x86-user/lean/X86User/Linux/External/Rows.lean:51-54`; `x86-model/x86-user/lean/X86User/Linux/Vdso.lean` | Bytes are whatever the world gives |
| futex | exists | VERIFIED | `x86-model/x86-user/lean/X86User/Linux/Syscalls.lean:102-103`; `x86-model/x86-user/lean/X86User/Linux/Futex.lean` | Modelled in the kernel; some operations excluded |
| mmap, mprotect, munmap, brk, mremap, madvise | exists | VERIFIED | `x86-model/x86-user/lean/X86User/Linux/Syscalls.lean:47-50` | Modelled in the kernel |
| clone, clone3, fork, threads | exists | VERIFIED | `x86-model/x86-user/lean/X86User/Linux/Syscalls.lean:85-89`; `x86-model/x86-user/lean/X86User/Linux/Fork.lean:24-28` | Threads need the full thread flag set |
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
| Licences of third party parts | exists | VERIFIED | `x86-model/third_party/*/LICENSE`; `x86-model/x86/NOTICE`; `x86-model/x86-user/NOTICE`; `x86-model/x86-run/NOTICE` | Apache-2.0 and public domain |

## Details per topic

### 1. Structure of `x86-model/`

- VERIFIED. File counts from the git index at the baseline commit: `x86` 894, `x86-user` 244, `x86-run` 52, `x86-demo` 35, `x86-examples` 50, `third_party` 102. By extension over the whole subsystem: 639 `.lean`, 633 `.antt`, 26 `.md`, 14 `.sh`, 6 `.c`, 3 `.h`, 3 `.S`.
- DOCUMENTED UPSTREAM. Roles (`x86-model/README.md:5-11`): `x86` is the machine (decoder, encoder, instructions, memory order, paging, interrupts, virtual machines) in Lean and AnTT; `x86-user` is "processes under Linux" on top of the machine, in Lean and AnTT; `x86-run` runs binaries and boots Linux on the model, Lean only; `x86-examples` are scripts; `x86-demo` is a small verified compiler, Lean only.
- VERIFIED. 98 entries under `x86-model/` are symbolic links (git mode 120000). They point into `x86-model/third_party/`: the nine decode maps `x86-model/x86/{lean,antt}/X86/Decode/Map/*`, the 34 encode maps `x86-model/x86/{lean,antt}/X86/Encode/Map/*`, the AnTT `X86/Init*` and `X86/Std/*` files, and `x86-model/x86-run/X86Run/Fast/SplitMix64.lean`. On a checkout without symlink support these appear as one-line text files holding the target path.
- VERIFIED. Approximate sizes in the working tree (linked files counted once, under `third_party`): machine Lean 53,487 lines, machine AnTT 96,851 lines, process Lean 18,475 lines, process AnTT 30,404 lines, XED-derived Lean tables 7,460 lines, runner Lean 6,049 lines, demo 4,484 lines.

### 2. Build requirements

- VERIFIED. Lean toolchain pin is `leanprover/lean4:v4.33.1` in all five `lean-toolchain` files (`x86-model/lean-toolchain:1`, `x86-model/x86/lean/lean-toolchain`, `x86-model/x86-user/lean/lean-toolchain`, `x86-model/x86-run/lean-toolchain`, `x86-model/x86-demo/lean-toolchain`).
- VERIFIED. No external Lean dependency: the root `lakefile.lean` only `require`s the four local packages by path (`x86-model/lakefile.lean:9-12`), `lake-manifest.json` lists only `type: "path"` packages (`x86-model/lake-manifest.json:4-31`), and the per-package lakefiles require only each other (`x86-model/x86-user/lean/lakefile.toml:6-8`, `x86-model/x86-demo/lakefile.toml:6-12`, `x86-model/x86-run/lakefile.lean:8`). Mathlib is not a dependency of this subsystem.
- VERIFIED. The root default target builds `@x86`, `@x86-user`, `@x86-demo`, and `@x86-run` only when the platform string starts with `x86_64` and contains `linux` (`x86-model/lakefile.lean:15-22`).
- VERIFIED. `build_all.sh` runs `lake build` in `x86/lean`, `x86-user/lean`, `x86-run` (only if `uname -sm` is `Linux x86_64`) and `x86-demo`, then `antt check x86/antt/X86` and `antt check x86-user/antt/X86User` (`x86-model/build_all.sh:7-12`).
- VERIFIED. `env.sh` must be run as a command (it refuses to be sourced, `x86-model/env.sh:7`), requires `ANTT_HOME` to be an absolute path with `lib/native` and either `bin/antt` or `target/release/antt`, prepends that to `PATH`, and creates the symlink `x86-model/antt.lib -> $ANTT_HOME/lib` (`x86-model/env.sh:11-21`). The AnTT projects mount `std` and `native` through that link (`x86-model/x86/antt/antt-project.json`, `x86-model/x86-user/antt/antt-project.json`).
- VERIFIED. `x86-run` compiles four C files (`host.c`, `confine.c`, `maps.c`, `timers.c`) with `cc -O2 -fPIC -Wall -Wextra -Werror` and links them into the `x86-run` executable (`x86-model/x86-run/lakefile.lean:12-37`). A C compiler is therefore required for the runner only.
- DOCUMENTED UPSTREAM. "`x86-run` needs x86-64 Linux and a C compiler, and Linux 6.7 or later to run processes" (`x86-model/README.md:27`). `lake env leanchecker X86` re-checks every proof and "takes about 2.5 GB of memory for each thread" (`x86-model/x86/README.md:83`).
- UNKNOWN. Wall-clock time and memory of a full `lake build` plus `antt check` of this subsystem: not stated in the files read and not measured (no build was run).

### 3. Licenses of third party parts

- VERIFIED. `x86-model/third_party/xed/LICENSE` is the Apache License 2.0 text; `x86-model/x86/NOTICE` states the opcode maps in `X86/Decode/Map` and `X86/Encode/Map` "were adapted from the data files of Intel XED v2024.05.20 ... licensed under the Apache License, Version 2.0" and are modified (filtered, regrouped, extended, rewritten in Lean and AnTT), plus one fact from XED v2026.07.15. The folder holds 43 Lean and 43 AnTT files (9 decode maps and 34 encode maps each).
- VERIFIED. `x86-model/third_party/lean4/LICENSE` is Apache 2.0; `x86-model/x86/NOTICE` states the AnTT `X86/Init` and `X86/Std` "restate definitions of the core library of Lean 4.33.1" (11 AnTT files).
- VERIFIED. `x86-model/third_party/splitmix64/LICENSE` is a public-domain dedication by Sebastiano Vigna plus a permissive no-warranty grant; `x86-model/x86-run/NOTICE` attributes the runner's random numbers to SplitMix64.
- VERIFIED. `x86-model/third_party/cephes/readme` is the Cephes author's note ("may be used freely but it comes with no support or guarantee"); `x86-model/x86/NOTICE` says only "some formula shapes in X86/Chip/AmdFunctions follow the Cephes Mathematical Library" and that the constants were fitted to chip outputs. No Cephes source file is vendored (the folder holds the readme only).
- VERIFIED. `x86-model/x86-user/NOTICE` states that `X86User/Abi` and `X86User/Linux` use the names and numbers of the Linux system-call interface (headers are GPL-2.0 WITH Linux-syscall-note) and about 25 other Linux constants, and that "No file of Linux is included."
- VERIFIED. `x86-model/x86/NOTICE` also says facts about chips, errata and hypervisor assumptions were taken from the sources of Linux/KVM, Xen, kvm-unit-tests (GPL-2.0), VirtualBox (GPL-3.0), illumos (CDDL), FreeBSD, NetBSD and OpenBSD. This is a statement about facts, not about copied code.
- VERIFIED. First-party files carry `Copyright 2026 Anthropic PBC` and `SPDX-License-Identifier: Apache-2.0` headers (for example `x86-model/build_all.sh:2-3`, `x86-model/x86-user/lean/X86User/Abi/Sysno.lean:1-2`).

### 4. The Lean side, the AnTT side, and how they are kept in agreement

- DOCUMENTED UPSTREAM. The machine is "written twice: in Lean (`lean/`, the source of truth) and in AnTT" (`x86-model/x86/README.md:3`).
- VERIFIED. File sets: machine 414 Lean files against 459 AnTT files; process model 107 Lean files against 117 AnTT files. AnTT-only files are index files named `Lib`, the restated Lean core (`Init`, `Std`), `Proofs/Unfold` and, for the process model, `Proofs/Basics`. Lean-only files include `Base/Trie`, `Proofs/Encode/Forms/*`, `Proofs/Encode/Lines/*`, `Proofs/Instances`, `X86User/Exec/Compiled` and `X86User/Proofs/Tactic`.
- DOCUMENTED UPSTREAM. The agreement is maintained by hand: "Each file mirrors the Lean file of the same name. ... To change one, change the Lean file and make the same change here. No check here shows that a definition means the same as its Lean twin, and the runner uses the Lean." (`x86-model/x86/antt/README.md:30`).
- VERIFIED. What the build does check is each side separately: `lake build` for the Lean packages and `antt check` for the two AnTT projects (`x86-model/build_all.sh:7-12`). Neither command compares the two.
- VERIFIED. Lean hygiene: a search of every `.lean` file under `x86-model/` for `sorry`, a top-level `axiom` declaration, `native_decide` and `implemented_by` found no match. The only `@[extern]` declarations are the host shim in `x86-model/x86-run/X86Run/Run/Host/Outside.lean:16-70`.
- VERIFIED. A build-time gate exists: `checkProved` fails the build unless every statement in `Theorems` has a public proof that depends only on the axioms `propext`, `Classical.choice` and `Quot.sound`, and every file is imported; its own comment says "This catches slips, not hostile code." (`x86-model/x86/lean/X86/Proofs/Proved.lean`). It is invoked for `X86`, `X86User`, `X86Demo` and `X86Run` (`x86-model/x86-user/lean/X86User/Proofs/Proved.lean`, `x86-model/x86-demo/X86Demo/Proofs/Proved.lean`, `x86-model/x86-run/X86Run/Run/Proofs/Proved.lean`).
- VERIFIED. The AnTT project files list no axioms (`x86-model/x86/antt/antt-project.json`, `x86-model/x86-user/antt/antt-project.json`).
- DOCUMENTED UPSTREAM. "AnTT refuses holes, and axioms that `antt-project.json` does not list; it lists none. AnTT trusts its native arithmetic on numerals." The AnTT version is untruncated and constructive where the Lean version uses propositions and classical logic (`x86-model/x86/antt/README.md`).
- DOCUMENTED UPSTREAM. "Only Lean checks that each system call has a number." (`x86-model/x86-user/antt/README.md`).

### 5. Instruction coverage

- DOCUMENTED UPSTREAM. Modelled: 64-bit, compatibility, protected, virtual-8086 and real modes; write-back memory with all paging modes, protection keys, LAM/UAI, LASS; x2APIC, FRED, user interrupts; "User instructions: through AVX10.2, APX and AMX (with XFD)"; CET; debugging; VMX and SVM (`x86-model/x86/docs/COVERAGE.md:7-12`). Not modelled: device memory (so xAPIC and I/O APIC), memory types, machine checks, system management mode (`x86-model/x86/README.md:5`).
- VERIFIED. The decoder is table driven. The nine decode maps total 3,962 lines and carry 1,739 lines with a mnemonic comment covering 1,320 distinct mnemonics (counted by text search of `MAPS/*.lean`). One line usually covers the legacy, VEX and EVEX encodings of an instruction and is commented with the legacy mnemonic.
- VERIFIED. How extensions are gated: `sse needs` is the legacy 128-bit form; `vexInt` means "AVX at 128 bits, AVX2 at 256"; every EVEX line needs AVX-512F in addition to its own features, and vector lengths below 512 need AVX-512VL (`x86-model/x86/lean/X86/Decode/Line.lean:100-204`, in particular `:152-153`, `:162-164`, `:170`). Feature bits are CPUID positions (`x86-model/x86/lean/X86/Config/Feature.lean`).

| Extension | Classification | Evidence | Notes |
|---|---|---|---|
| SSE, SSE2 | VERIFIED | `MAPS/Map0F.lean:446` (ADDPD with `sse [.sse2]`, VEX and EVEX forms), `MAPS/Map0F.lean:1113` (PADDD) | |
| SSSE3, SSE4.2 | VERIFIED | `MAPS/Map0F38.lean:36` (PSHUFB), `MAPS/Map0F38.lean:867` (CRC32) | |
| AVX, AVX2, FMA | VERIFIED | `MAPS/Map0F38.lean:249-251` (VPERMQ, VPERMD, 256-bit AVX2), `MAPS/Map0F38.lean:736` (VFMADD231PD) | |
| AVX-512 | VERIFIED | `MAPS/Map0F3A.lean:172` (VPTERNLOGD), `MAPS/Map0F38.lean:370` (VPDPBUSD, VNNI), `MAPS/Map0F38.lean:451` (VP2INTERSECTD) | Feature bits `avx512f`, `avx512bw`, `avx512vl` at `x86-model/x86/lean/X86/Config/Feature.lean:93,105-106` |
| AVX10, APX, AMX | VERIFIED | `x86-model/x86/lean/X86/Config/Feature.lean:143,178-179`; `MAPS/Map4.lean:299` (PUSH2); `MAPS/Map0F38.lean:348` (TILELOADD) | Upstream lists these among extensions never run on a chip |
| AES-NI, VAES | VERIFIED | `MAPS/Map0F38.lean:831` (AESIMC), `:837-839` (AESENC: `sse [.aes]`, `vex128 [.aes, .avx]`, `vex256 [.vaes]`, `evex [.vaes]`), `:842` (AESENCLAST), `:847` (AESDEC), `:852` (AESDECLAST); semantics in `x86-model/x86/lean/X86/Insn/Simd/Crypto.lean` | Also AESKEYGENASSIST in `Crypto.lean` |
| SHA-1, SHA-256 (SHA-NI) | VERIFIED | `MAPS/Map0F38.lean:772-793` (SHA1NEXTE, SHA1MSG1/2, SHA256RNDS2, SHA256MSG1/2 with `sse [.sha]`), `MAPS/Map0F3A.lean:414` (SHA1RNDS4) | |
| SHA-512, SM3, SM4 | VERIFIED | `MAPS/Map0F38.lean:784-795` (VSHA512RNDS2/MSG1/MSG2), `:821-830` (VSM3MSG1/2, VSM4KEY4/RNDS4) | Never run on a chip by upstream |
| PCLMULQDQ, VPCLMULQDQ | VERIFIED | `MAPS/Map0F3A.lean:265-270` | |
| GFNI | VERIFIED | `MAPS/Map0F38.lean:796` (GF2P8MULB); `x86-model/x86/lean/X86/Insn/Simd/Crypto.lean` (`gf2p8mulb`, `gf2p8affine`) | |
| ADX, BMI2 (big-number arithmetic) | VERIFIED | `MAPS/Map0F38.lean:889-892` (ADCX, ADOX), `:895` (MULX) | POPCNT, LZCNT, TZCNT, PEXT, PDEP, ANDN, RORX, SARX, BZHI, MOVBE also found by mnemonic search |
| RDRAND, RDSEED | VERIFIED | `MAPS/Map0F.lean:969-970` and `:973-974`; `x86-model/x86/lean/X86/Insn/System/SystemInstr.lean:142-143` asks the platform; `x86-model/x86/lean/X86/Machine/Step.lean:139` lets the answer be any value or none | |
| RDTSC, RDTSCP, CPUID, XGETBV | VERIFIED | `MAPS/Map0F.lean:334`, `:133`, `:91` | |
| SYSCALL, FS/GS base, fences, CMPXCHG16B | VERIFIED | `MAPS/Map0F.lean:161-162`, `:861-865`, `:869-879`, `:953` | |
| TSX | DOCUMENTED UPSTREAM | `MAPS/OneByte.lean:287` (XBEGIN decodes); `x86-model/x86/docs/COVERAGE.md:18-28` ("starting a transaction" is stuck) | |
| Key Locker | VERIFIED | `MAPS/Map0F38.lean:813-851` decode to `.confidential (.keyLocker ...)`; stuck by `x86-model/x86/docs/COVERAGE.md:18-28` | |
| XOP, LWP, FMA4, TBM, 3DNow!, AVX-512 PF/ER/4VNNIW/4FMAPS | VERIFIED | `x86-model/x86/lean/X86/Decode/Unmodelled.lean` (`retiredFeatures`, `xeonPhiFeatures`) | Omitted on purpose |

- DOCUMENTED UPSTREAM. Stuck for user code: memory that is not write-back RAM, changed code without synchronisation, starting a transaction, hypervisor calls, Key Locker, MPX, remote atomics, bytes of omitted extensions, and more (`x86-model/x86/docs/COVERAGE.md:18-28`). The model is also "looser" and "narrower" than the manuals in the numbered cases N1 to N80 of the same file.
- DOCUMENTED UPSTREAM. Extensions that upstream never ran on a chip include APX, AVX10.2, SHA512, SM3, SM4, AVX-IFMA, AVX-VNNI-INT8/16, AVX-NE-CONVERT, CMPccXADD, MOVRS, newer AMX, FRED, LKGS and LASS (`x86-model/x86/docs/CLAIM.md:83-89`). Their semantics come from the manuals only.
- DOCUMENTED UPSTREAM. No theorem "says what a particular instruction does, nor that floating-point rounding is IEEE 754's" (`x86-model/x86/docs/THEOREMS.md:5`). An instruction's meaning is a definition, compared with chips by testing.

### 6. The memory model (x86-TSO)

- VERIFIED. `x86-model/x86/lean/X86/Machine/Memory.lean` defines shared memory "with one buffer of pending stores per agent". An agent is a processor or a device. Stores are plain, non-temporal or string stores; read-modify-writes are locked or implicit; fences are SFENCE, MFENCE, end-of-string, LFENCE, drain and two discard forms; events cover load, store, read-modify-write, fence, fetch, prefetch and page-walk reads and updates.
- DOCUMENTED UPSTREAM. `x86-model/x86/docs/MEMORY.md:9-16` describes plain x86-TSO, and its summary table (from line 17) lists the ways in which the model departs from it, each tied to a named choice (for example partial store forwarding, reordering of non-temporal stores, tearing within a cache line, MFENCE ordering data only). The model is therefore looser than x86-TSO on purpose: it allows more behaviours.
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

- VERIFIED. Process statements (`x86-model/x86-user/lean/X86User/Theorems.lean`): `ValidHostExists` (`x86-model/x86-user/lean/X86User/Proofs/ValidHost.lean:56`), `FairRunExists` (`x86-model/x86-user/lean/X86User/Proofs/Fair.lean:417`), `UserInterpreterExact` (`x86-model/x86-user/lean/X86User/Proofs/Interp.lean:307`), `StartExists` (`x86-model/x86-user/lean/X86User/Proofs/Load.lean:1350`), `SubsetSuffices` (`x86-model/x86-user/lean/X86User/Proofs/Subset.lean:329`), and `AnswerExists`.
- VERIFIED. Demo and runner: `compilerCorrect` (`x86-model/x86-demo/X86Demo/Proofs/Correct.lean:221`) and `quickKernel_eq` (`x86-model/x86-run/X86Run/Run/Engine/Pick.lean:15`).
- DOCUMENTED UPSTREAM. Stated limits of the theorems (`x86-model/x86/docs/THEOREMS.md`): none says what a particular instruction does; that steps keep `Regs.consistent` is tested, not proved (line 5); no outcome of a program is proved forbidden (line 17); the encoder theorems have listed limits (lines 21-27); no example proves `Defined` of the machine (line 31); `Fair` does not promise, for instance, that a loop retrying RDRAND ends (lines 43-59).
- DOCUMENTED UPSTREAM. The AnTT side proves the same statements; the per-theorem AnTT proof files were not located for this inventory (see Open questions).

### 9. The Linux process model in `x86-user`

Architecture

- DOCUMENTED UPSTREAM. "A small-step semantics for a process under Linux 6.18" (`x86-model/x86-user/README.md:3`). "It is not the `Step` of `../x86`: no theorem here relates the two" (`:5`). "This is an interface. Programs are proved against it, and an operating system has to be shown separately to match it. Nothing here proves that of any system." (`:11`). "It is tested on Linux, not proved." (`:95`).
- VERIFIED. The kernel is a parameter of the process machine: `def kernel : Kernel interface State` (`x86-model/x86-user/lean/X86User/Linux/Kernel.lean:159-172`), with `abbrev linux := Linux.kernel .any .alone` (`:175`). `dispatch` special-cases `rt_sigreturn`, `arch_prctl`, `execve`, `execveat` and `rseq` and answers unknown numbers with ENOSYS only if unassigned (`:29-39`); faults become signals (`:121-138`).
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

- VERIFIED. `x86-model/x86-user/lean/X86User/Abi/Sysno.lean` names 320 numbered calls. A script-free cross-reading of that list against `Rows.lean` and `Syscalls.lean` gives: 275 names have at least one world row, 45 have none and are handled entirely by the kernel model, and no name is left without either. The 45 are: `arch_prctl brk clone clone3 execve execveat exit exit_group fork futex futex_waitv get_robust_list getpid gettid madvise mbind membarrier mincore mlock mlock2 mlockall mmap mprotect mremap mseal munlock munlockall munmap pause restart_syscall rseq rt_sigaction rt_sigpending rt_sigprocmask rt_sigreturn rt_sigsuspend rt_sigtimedwait sched_yield set_mempolicy_home_node set_robust_list set_tid_address shmat shmdt sigaltstack vfork`.
- DOCUMENTED UPSTREAM. "Of the 366 calls that Linux 6.18 implements, 46 have no entry at all." Missing examples: `ptrace`, `io_setup`, `io_uring`, `perf_event_open`, `bpf`, `userfaultfd`, `vmsplice`, `futex_wait`, `futex_wake`, `futex_requeue`, and "most of `ioctl`" (`x86-model/x86-user/docs/COVERAGE.md:31-39`). 366 minus 46 equals the 320 counted above.
- VERIFIED. A world row is a `Signature` (call, result, parameters, locks, raised signals, descriptor use) built from a small vocabulary (`Extent`, `Shape`, `FdNeed`, `Check`, `Param`, `Result`, `Raise` and others) in `x86-model/x86-user/lean/X86User/Linux/External/Signature.lean`. All rows are concatenated in `Signature.external` (`x86-model/x86-user/lean/X86User/Linux/External/Rows.lean:835-839`). The file has about 569 row lines.

| Calls | How modelled | Classification | Evidence |
|---|---|---|---|
| `socket`, `socketpair` | World rows; only for families in `socketFamilies` = AF_UNIX, AF_INET, AF_INET6, AF_NETLINK, AF_PACKET, AF_VSOCK; other families may only fail | VERIFIED | `Rows.lean:409-411`; `Signature.lean:315`; `x86-model/x86-user/lean/X86User/Linux/Syscalls.lean:167-168` |
| `bind`, `listen`, `accept`, `accept4`, `connect`, `shutdown`, `getsockname`, `getpeername` | World rows | VERIFIED | `Rows.lean:412-421` |
| `sendto`, `recvfrom`, `sendmsg`, `recvmsg`, `sendmmsg`, `recvmmsg` | World rows plus marshalling of `msghdr` and buffers into world requests | VERIFIED | `Rows.lean:432-458`; `x86-model/x86-user/lean/X86User/Linux/External/Sockets.lean` |
| `setsockopt`, `getsockopt` | World rows limited to the option ranges in `socketOptions` (SOL_SOCKET, SOL_IP, SOL_IPV6, SOL_TCP, SOL_UDP, SOL_PACKET, SOL_NETLINK and others, with exclusions such as TCP_REPAIR) | VERIFIED | `Rows.lean:459-487` |
| Socket `ioctl`s (interface lists, ethtool) | World rows | VERIFIED | `Rows.lean:384-391,422-431` |
| `epoll_create`, `epoll_create1`, `epoll_ctl`, `epoll_wait`, `epoll_pwait`, `epoll_pwait2` | World rows; `epoll_wait` may be cut with EINTR | VERIFIED | `Rows.lean:339-350`; wrappers at `x86-model/x86-user/lean/X86User/Linux/Syscalls.lean:122-128` |
| `poll`, `ppoll`, `select` | World rows | VERIFIED | `Rows.lean:533-539` |
| `eventfd`, `timerfd_create`, `timerfd_settime`, `timerfd_gettime` | World rows | VERIFIED | `Rows.lean:78-79,360-364` |
| `clock_gettime`, `clock_getres`, `gettimeofday`, `time` | World rows; `clock_gettime` cannot fail for clocks 0 to 7; also reachable through the vDSO | VERIFIED | `Rows.lean:509-519`; `x86-model/x86-user/lean/X86User/Abi/Vdso.lean` |
| `nanosleep`, `clock_nanosleep`, POSIX timers | World rows | VERIFIED | `Rows.lean:492-500,521-532` |
| `getrandom` | World rows; the vDSO version keeps a 144-byte seed and refills it through the world | VERIFIED | `Rows.lean:51-54`; `x86-model/x86-user/lean/X86User/Linux/Vdso.lean` |
| `futex`, `futex_waitv` | Kernel model (wait, wake, bitset forms, requeue, wake-op, priority-inheritance lock, unlock and trylock are named) | VERIFIED | `x86-model/x86-user/lean/X86User/Linux/Syscalls.lean:102-103`; `x86-model/x86-user/lean/X86User/Linux/Futex.lean` (553 lines, searched not read in full) |
| `mmap`, `mprotect`, `munmap`, `brk`, `mremap`, `madvise`, `mlock` | Kernel model | VERIFIED | `x86-model/x86-user/lean/X86User/Linux/Syscalls.lean:47-50` and following |
| `clone`, `clone3`, `fork`, `vfork`, `exit`, `wait4` | Kernel model; a thread needs CLONE_VM, CLONE_FS, CLONE_FILES, CLONE_SIGHAND and CLONE_THREAD | VERIFIED | `x86-model/x86-user/lean/X86User/Linux/Syscalls.lean:85-89`; `x86-model/x86-user/lean/X86User/Linux/Fork.lean:24-28` |
| Everything else in the table | Passed to the world unchanged (`| _ => world`) | VERIFIED | `x86-model/x86-user/lean/X86User/Linux/Syscalls.lean:176` |

In the table, `Rows.lean` and `Signature.lean` are the files under `x86-model/x86-user/lean/X86User/Linux/External/`.

- ABSENT. A text search of `x86-model/x86-user/lean/X86User` for `ptrace`, `io_uring`, `io_setup`, `perf_event_open`, `userfaultfd`, `vmsplice`, `TUNSETIFF`, `tun`, `/dev/net`, `AF_XDP`, `AF_ALG`, `AF_BLUETOOTH` found none of them (only unrelated `sendfile` and `splice` hits). Individual option names such as `TCP_NODELAY`, `SO_REUSEPORT` or `UDP_SEGMENT` are also not named; options are admitted by numeric range.
- DOCUMENTED UPSTREAM. Not covered for sockets: "getting a socket outside `socketFamilies`, options outside `socketOptions` (but for `SO_PEERPIDFD` and setting `SO_ATTACH_FILTER`), `recvmmsg` with `MSG_OOB`, receiving with `MSG_SOCK_DEVMEM`, sending with `MSG_ZEROCOPY` or `MSG_PROBE`" (`x86-model/x86-user/docs/COVERAGE.md:35`). Sockets "with a ring of packets" or under repair are outside the listed descriptor kinds (`x86-model/x86-user/docs/CLAIM.md:230-235`).
- DOCUMENTED UPSTREAM. Weak promises that matter to network code (`x86-model/x86-user/docs/COVERAGE.md:149-235`): "Clocks are up to the world: even `CLOCK_MONOTONIC` may go back, and a wait may end before its time." (`:170`); "`epoll_wait` and `semop` may fail with EINTR though no handler ran." (`:171`); "`sendmmsg` may stop after any message" (`:169`); "Under `Allocator.any` every call that asks it may be refused, even `clone` or an `munmap`" (`:179`); the world "may give any error where neither the row nor its rules bar it" (`:213`); "It cannot tell RDRAND from RDSEED" (`:215`); no choice left to Linux is fair (`:151`).
- DOCUMENTED UPSTREAM. "No C library's start-up is claimed to be `Defined`." (`x86-model/x86-user/docs/COVERAGE.md:3`). Not loadable: 32-bit programs and others (`:9-12`). Futex operations `FUTEX_WAIT_REQUEUE_PI` and `FUTEX_CMP_REQUEUE_PI` are not covered (`:124-133`). The vDSO `getrandom` state must live in one writable `MAP_DROPPABLE` page (`:147`).

### 10. Assumptions of `x86-model/x86/docs/CLAIM.md` (chips)

DOCUMENTED UPSTREAM for the whole section: these are upstream's stated assumptions, summarised here one by one. They were read, not tested. The upstream numbering has gaps (no A24, A33, A36, A39, A47), so there are 44 rows.

Main limits stated before the list (`x86-model/x86/docs/CLAIM.md:16-27`): the claim is tested, not proved; tests ran on server parts only and "are not part of this repository, whose checks miss most wrong results of instructions"; the claim is one-sided (the model allows at least what chips do); it is silent on side channels; it starts from a state that no program can read; it ends where the model is stuck or an assumption fails; it is "Not enough for stock Linux" and "Not enough to confine a guest".

| ID | Summary |
|---|---|
| A1 | Each push and each operand is one memory access. Exceptions: a far pointer, a table register, a bounds pair and an 80-bit number take two; save areas and masked vectors are accessed in pieces. |
| A2 | Loads and stores are visibly repeated only in the listed cases. |
| A3 | On AMD, no race shows an order among the reads of an interrupt delivery, far transfer or IRET that the model lacks. |
| A4 | A repeated string instruction with the resume flag set completes at least one element before an interrupt. |
| A5 | Only adjacent stores merge. |
| A6 | No translation of an unselected (masked-off) vector lane leads to memory that is not RAM. |
| A7 | Non-temporal stores never pass older loads, are atomic within an aligned 8 bytes and never land inside a locked instruction; on Intel MOVNTDQA acts as a plain load. |
| A8 | A locked instruction drains the store buffer before a later APIC write; a shadow-stack token update drains; OUT waits for older stores. |
| A9 | A block copy whose source and destination alias misbehaves only on overlapping bytes 1 to 63 apart. |
| A10 | Later loads do not pass MONITOR. |
| A11 | An unlocked read-modify-write loads through a translation that permits the write. |
| A12 | A write through an old clean translation completes only if it marked the entry; no such mark lets a store pass MFENCE. |
| A13 | A data access does not fault on a paging entry it read before the access (except the PAE top entry). |
| A14 | Intel: a load comes after the page walks of older accesses. |
| A15 | AMD: a load comes after the dirty-flag updates of older stores, with listed sub-rules. |
| A16 | Memory types: page walks find tables only in write-back RAM; the row defines what counts as RAM and excludes a large page spanning several memory types. |
| A17 | The cache-control bits of CR3 do not change how the PAE top table is read. |
| A18 | A task switch checks the PAE top entries with ordinary loads. |
| A19 | INVLPGB: its effect ends between instructions, and no present covered entry changes until TLBSYNC ends. |
| A20 | AMD fetches code only through an executable translation. |
| A21 | Changing code: old and new bytes are never mixed within an aligned 8 bytes (an AMD promise); AMD never runs code older than code it already ran; Intel runs what the processor itself wrote after a taken branch and similar events. |
| A22 | Reads of model-specific registers and clocks change nothing else and happen in program order (two exceptions); no race shows an unknown order of an APIC or CR8 write against later accesses. |
| A23 | A write of the time-stamp counter sets all 64 bits and affects one logical processor; TSC_ADJUST behaves as the manual says. |
| A25 | Start state: no tracing or sampling to memory, MPX off, and similar conditions. |
| A26 | Memory-encryption bits are not set (SME, TDX keys) and the RMP table is not RAM. |
| A27 | Whatever happened before the start shows only in the start state, the configuration, free values and devices. Upstream marks this as not tested. |
| A28 | Devices access RAM coherently with the caches. |
| A29 | The APIC starts enabled, at its default address, with the identifier that CPUID reports. |
| A30 | xAPIC message delivery is the same as x2APIC delivery. |
| A31 | The configuration stays true: no reset, suspend, power-off or A20 masking. |
| A32 | A port read that firmware turns into a wait acts as a read; no MWAIT with a timer. |
| A34 | No machine check happens. |
| A35 | System-management firmware acts on RAM as a device would and leaves no other trace. |
| A37 | A hypervisor shows only as a device, in disabled or emulated features, and in CPUID. |
| A38 | What a hypervisor emulates acts as on the chip. Upstream lists corners where KVM breaks this. |
| A40 | Instructions follow the sizes and options that CPUID reports. |
| A41 | An access that is refused for a time shows only as the resume flag. |
| A42 | Stuck user code uses no port, APIC page or MSR write, runs with MPX off, calls no hypervisor or enclave service, enters the kernel only through its gates and touches only write-back RAM. |
| A43 | Stuck user code writes only bytes it may write and raises only faults that a modelled instruction could raise. |
| A44 | Timing, prediction and power errata do not occur. |
| A45 | Errata that have a firmware or software workaround do not occur (the fixes are applied; microcode is at least the vendor's of December 2026). |
| A46 | Parts are sound and within their ratings, and memory keeps its data (Rowhammer is excluded). |
| A48 | Four more published errata do not occur (SKX35/BDF21/ICL046, SPR59, HSE115, AMD 1540). |
| A49 | No other chip defect shows unless the model allows it. |

- DOCUMENTED UPSTREAM. A map in the same file (`x86-model/x86/docs/CLAIM.md:35-45`) marks which rows software can break and which rows `x86-user` relies on. Upstream also states: "No valid profile lets stock Linux be proved correct" (`:189`).
- DOCUMENTED UPSTREAM. Further assumption lists exist for guests, G1 and following (`x86-model/x86/docs/GUESTS.md`), together with the statement that the model "does not support proofs that a host confines an untrusted guest. No theorem is specific to guests." A table of errata left out because a workaround exists is in `x86-model/x86/docs/ERRATA.md`.

### 11. Assumptions of `x86-model/x86-user/docs/CLAIM.md` (Linux)

DOCUMENTED UPSTREAM for the whole section. The claim is a simulation of whole runs: "`Linux.kernel .any` models what Linux 6.18 intends. No release is claimed to match" (`x86-model/x86-user/docs/CLAIM.md:27`). There is no L2.

| ID | Summary |
|---|---|
| L1 | The chip configuration, A25 and the fixed MSR values stay true while the process runs; every processor is the model that booted; nobody writes MSRs through `/dev/cpu`. |
| L3 | A `Defined` process cannot observe AMD's load-before-walk order, because Linux flushes before it reuses a frame. |
| L4 | A write check marks the page as written. |
| L5 | Code fetched early through one mapping is not run through another unless both are shared. |
| L6 | After unmapping or protecting, no thread runs code fetched through the old mapping. Upstream notes cases assumed and not tested (INVLPGB, hypervisor flushes, cases where no entry changes). |
| L7 | A thread that resumes on another processor runs only code it could have run. |
| L8 | A hypervisor outside the model hides scheduling and paging, uses no SEV or TDX, and moves the guest only between machines with the same user configuration. |
| L9 | The process runs in user mode with FRED off, the kernel at ring 0, with the descriptor-table entries of Linux 6.18. |
| L10 | Saving and restoring a thread's registers keeps those that `clobber` keeps. |
| L11 | `Host.vdsoFile` is the vDSO as mapped: Linux's code for the listed calls, with bounded stack and data use. |
| L12 | The kernel has rseq and POSIX timers, is built for the vendor, without COMPAT_BRK, without `setcpuid`/`clearcpuid`, without fault injection, and `Host.settings` is true. |
| L13 | Launch conditions hold (PID 1 spared, not stopped or dying, stack within its limit, no STICKY_TIMEOUTS, nothing mapped below 4096, and others). |
| L14 | `Launch.seccomp` describes what seccomp filters and missing features do. |
| L15 | Security modules and BPF programs change no memory, mapping or register outside calls, and keep world calls within their rows. |
| L16 | The file is the one Linux loads as a 64-bit program, not on hugetlbfs or cramfs, unchanged during `execve`; `fixedLayout`, `descriptors` and `fdLimit` are true. |
| L17 | Small kernel allocations fail only harmlessly. |
| L18 | Pages that Linux touches for the process can be brought in and written; otherwise the process is killed from outside. |
| L19 | A34 and A44 to A49 hold. Upstream adds: "No program can ensure all of them". |
| L20 | Rules for the program: no patching of code to INT3 or IRET under another thread; no non-temporal store to executable bytes without a barrier; no masked access with an address-size prefix; no ENTER with nesting; no instruction that stores over its own bytes; no VMRUN-like instructions; no RDTSC under strict seccomp; no own `restart_syscall`; "No two threads use one state of `getrandom` at the same time". |
| L21 | Platform: unrequested device, firmware or debugger activity, foreign modules, raw access and false reports are harmless. |

Undefined acts (`x86-model/x86-user/docs/CLAIM.md:184-228`; a run that performs one is outside the claim; the numbering has gaps):

| ID | Summary |
|---|---|
| U1 | Using a descriptor of a kind that is not listed. Listed kinds (`x86-model/x86-user/docs/CLAIM.md:230-235`): pipes; sockets of `socketFamilies` with no ring of packets and not under repair; timers; pidfds; signal, event, message and inotify queues; Landlock; filesystem contexts; folders, regular files, named pipes, terminals, block devices, namespaces, O_PATH; `/dev/null`, `zero`, `full`, `random`, `urandom`, `kmsg`; files in `/proc` and `/sys` outside debugfs and tracefs. |
| U2 | Writing the process's own `/proc/.../mem`, `process_vm_writev` to others, writing `/proc` or `/sys` (listed exceptions), writing mounted block devices, changing devices through a socket. |
| U3 | Mapping `/proc`, `/sys`, hugetlbfs or non-regular files. |
| U4 | The loaded file or its interpreter changes. |
| U5 | A transfer that outlasts its call, or O_DIRECT on a mapped file. |
| U6 | Timers that send SIGCONT or stop signals, and PID 1 cases. |
| U7 | Uprobes, tracers, the kernel debugger, outside changes to private memory or registers, breakpoints, swap corruption, image restore. |
| U9 | A server, daemon or device makes a call act outside its row. |
| U11 | Fork racing with direct transfers, and PID reuse cases. |
| U12 | A thread told to end while faults or futex lookups are pending, and similar. |
| U13 | Linux or a device visibly misses or overtakes effects before stores reach memory; MADV_FREE and MADV_DONTNEED races; `futexLockPi` returning EDEADLK. |

- DOCUMENTED UPSTREAM. The same file lists fairness premises (`x86-model/x86-user/docs/CLAIM.md:299-314`) and the duties of whoever claims that a system matches (`:316-323`).

### 12. How the model was validated against real hardware and Linux

- DOCUMENTED UPSTREAM. Method: "heavy red-teaming by Claude, as well as large amounts of fuzz testing on real hardware. That real systems behave as the model says is tested, not proved" (`x86-model/README.md:57`).
- VERIFIED. The model names the tested chip families as data: `inductive Chip` with Skylake, Cascade Lake, Ice Lake, Sapphire Rapids, Emerald Rapids, Granite Rapids (Xeon Scalable) and Zen 1 to Zen 5 (EPYC), with CPUID signatures (`x86-model/x86/lean/X86/Chip/Chip.lean:33-44`). Evidence levels are a type: `inductive Evidence | manual | measured (family : Chip)` (`x86-model/x86/lean/X86/Chip/Claim.lean`), whose comment restates that the claim is tested, not proved.
- DOCUMENTED UPSTREAM. Scope: Intel from Haswell (small cores from Gracemont) and AMD from Zen; only the server parts above were tested; Haswell, Broadwell, small cores and client parts were never tested (`x86-model/x86/docs/CLAIM.md:83-89`).
- DOCUMENTED UPSTREAM. Numbers (`x86-model/x86/docs/CLAIM.md:93-116`): a sample of 104 million instructions from Ubuntu packages has more than one allowed result for 9% of instructions under the `manual` level and for at most 0.011% on a named family; 56 million memory instructions were used for the state after faults; tests ran on one to three parts per family, in KVM guests and, for nine families, on bare metal; undefined behaviour was settled on at least 20 distinct cases with none against; races were run for 10,000 rounds; microcode was current as of December 2026.
- DOCUMENTED UPSTREAM. Linux: the model "was read from the stable releases 6.18.63 to 6.18.66"; "We tested loading, single calls, mapped files, threads and processes against builds of 6.18.63 and 6.18.66, often on an emulated processor. A round compares at least 50,000 calls and 90 to 350 cases of each other kind. It skips what is not `Defined` or too large to search, which is about half of the programs with threads."; "gVisor does not match"; a few bugs are known or suspected (`x86-model/x86-user/docs/CLAIM.md:325-331`).
- ABSENT. The fuzzing and comparison harnesses are not in the repository. A listing of all tracked files under `x86-model/` for names containing `test`, `fuzz`, `bench` or CI configuration found none; the only executable checks are `x86-model/x86-run/check.sh` and the `run.sh` scripts of the examples. This agrees with upstream's own statement that the tests "are not part of this repository" (`x86-model/x86/docs/CLAIM.md:16-27`).
- DOCUMENTED UPSTREAM. The examples are "weak tests of the model's rules ... We ran every example but `lean` on copies of the model with rules broken on purpose, and many runs still passed. None noticed when arithmetic never set the parity flag." (`x86-model/x86-examples/README.md`).

### 13. The executable model and its speed

- VERIFIED. Both semantics have an executable interpreter proved to agree exactly with the relational definition: `InterpreterExact` states `machine isa cfg s l t ↔ ∃ a, Interp.next isa cfg s a = some (l, t)` (`x86-model/x86/lean/X86/Theory/Theorems.lean`, proof at `x86-model/x86/lean/X86/Proofs/Interp.lean:301`), and `UserInterpreterExact` is the process counterpart (`x86-model/x86-user/lean/X86User/Proofs/Interp.lean:307`).
- VERIFIED. `x86-run` is a Lean program with a C host shim (`host.c`, `confine.c`, `maps.c`, `timers.c`) reached only through the `@[extern]` declarations of `x86-model/x86-run/X86Run/Run/Host/Outside.lean:16-70`. Its fast kernel is proved equal to the model's (`quickKernel_eq`, `x86-model/x86-run/X86Run/Run/Engine/Pick.lean:15`).
- DOCUMENTED UPSTREAM. Speed: "about a quarter of a million instructions a second on a Sapphire Rapids server"; needs a Haswell, Gracemont, Zen or later processor, over 1 GB of memory and 9 GiB of address space (`x86-model/x86-run/README.md:11`). Boot mode with `--interpreter` "is over 10 times slower" (`x86-model/x86-run/docs/BOOT.md:26`).
- DOCUMENTED UPSTREAM. What is proved about a run: every state held is reachable by steps of the model (`Reached`), but "`Reached` does not say what the host is asked or what it answers, so output and status are not proved." (`x86-model/x86-run/README.md:23`). The C shim, Lean's compiler and runtime are trusted (`:31-34`). "Confinement is best effort" (`:38-42`), and the runner "is not a security sandbox" (`x86-model/README.md:35`).
- DOCUMENTED UPSTREAM. Simplifications of process mode (`x86-model/x86-run/docs/DETAILS.md`): whole instructions run at once and stores go straight to memory; one processor; "RDTSC counts the steps of the run, and RDRAND and `AT_RANDOM` draw from the seed. RDRAND never fails." (`x86-model/x86-run/docs/DETAILS.md:10`); eighteen calls fail with ENOSYS. The list is `refusedCalls` in `x86-model/x86-run/X86Run/Run/Main.lean:425-431` (VERIFIED: shmget, shmat, shmctl, shmdt, semget, msgget, io_setup, mq_open, add_key, request_key, keyctl, perf_event_open, fanotify_init, bpf, userfaultfd, pkey_alloc, io_uring_setup, memfd_secret).
- DOCUMENTED UPSTREAM. Boot mode (`x86-model/x86-run/docs/BOOT.md`): `--boot KERNEL`; Linux 7.0 is tested, 6.12 and 7.2 boot, 5.10 does not; the board is a subset of Sapphire Rapids with VMX or of Zen 4 with SVM, with 8259, 8254 and 16550 devices; "No real system has just this configuration."
- VERIFIED. `x86-model/x86-run/check.sh` (read, not run) builds with `lake build --wfail`, searches the sources for `sorry`, `axiom`, `native_decide`, `unsafe` and `implemented_by`, boots a tiny kernel with `--cores 4`, `--amd` and `--interpreter`, and compares `hello`, `echo`, `threads`, `ls -l /usr`, `sha256sum` and a shell pipeline with native runs.

### 14. The demos and examples

- VERIFIED. `x86-demo` is a compiler from arithmetic expressions to a static ELF program that prints the value. The statement is `def CompilerCorrect : Prop := ∀ e, fits (compile e).size → PrintsWhenRun (compile e) s!"{e.eval}\n"`, where `PrintsWhenRun` is `Correct x86Isa h .any .alone world file launch` with a postcondition that the output is the text (`x86-model/x86-demo/X86Demo/Compiler.lean`). The proof is `compilerCorrect` (`x86-model/x86-demo/X86Demo/Proofs/Correct.lean:221`) and is pinned by `example : X86.Demo.CompilerCorrect := X86.Demo.compilerCorrect` (`x86-model/x86-demo/X86Demo/Proofs/Proved.lean`).
- VERIFIED. The demo's hypotheses are collected in `structure Ready`: valid settings, valid launch, seccomp passes `write` and `exit_group`, descriptor 1 open, and `writesSucceed : world = .reliableOutput 1#64` (`x86-model/x86-demo/X86Demo/Compiler.lean`). `World.reliableOutput` is built from `World.ofReplies`, "A world that never acts", over the calls `write` and `writev` (`x86-model/x86-demo/X86Demo/Output.lean`).
- DOCUMENTED UPSTREAM. The proof "uses the program logic for one thread, integer registers, `write` and `exit_group` in `X86Demo/ProofInfra`"; the theorem is "in Lean only, not antt"; `Main.lean` "is trusted, as is Lean's compiler" (`x86-model/x86-demo/README.md`).
- VERIFIED. Small examples of the machine: `x86-model/x86/example/X86Example/Add.lean` (an ADD encodes to `48 01 C8` and decodes back) and `StoreBuffering.lean`, each with an AnTT twin.
- VERIFIED. Process examples in assembly with prebuilt binaries: `x86-model/x86-user/examples/hello.S`, `echo.S`, `threads.S` (clone with thread flags, futex wait and wake, `lock inc`), and `Steps.lean`, which runs `hello` up to its first system call with the interpreter.
- DOCUMENTED UPSTREAM. `x86-examples` runs real software on the runner (`x86-model/x86-examples/README.md`): a Linux boot (52 million steps), KVM (48 million), Doom (250 million), gcc (230 million), Java (150 million), Lean (720 million), nginx (43 million), Python (340 million), each taking between 3 and 50 minutes. "A run shows that the model can run the program, not that the program is correct or `Defined`". In these runs "your computer answers calls about files, sockets and time".
- DOCUMENTED UPSTREAM. The nginx example serves TLS 1.3 and exercises OpenSSL assembly for elliptic curves, AES-GCM, SHA-2 and ML-KEM, threads, "Sockets, `epoll` and signals"; "Not on the model: The client, and the kernel's TCP and files, which `x86-run` reaches on the host." (`x86-model/x86-examples/nginx/README.md`).

### 15. Key question: can a verified program be proved correct when it uses networking system calls, according to the model that exists today?

Short answer: the statement can be written, but nothing under `x86-model/` proves one, and the proof would be relative to a network description that the prover invents.

- VERIFIED. What exists. `Correct` takes the world as a parameter and a postcondition over the world state, the event trace and the exit status (`x86-model/x86-user/lean/X86User/Correct.lean`). Socket, epoll, clock and random calls are numbered (`x86-model/x86-user/lean/X86User/Abi/Sysno.lean`), are forwarded by the kernel model to the world (`x86-model/x86-user/lean/X86User/Linux/Syscalls.lean:167-176`) and have rows that fix the shape of arguments, results, errors and descriptor use (`x86-model/x86-user/lean/X86User/Linux/External/Rows.lean:339-350,408-466,508-519`). So a theorem of the form "for every world in which `recvfrom` delivers these datagrams, the program sends those replies" is expressible for AF_INET and AF_INET6 sockets.
- VERIFIED. What the model does not contain. The Linux model has no TCP/IP stack, no peers and no packets: it only marshals the call and hands it to the world (`x86-model/x86-user/lean/X86User/Linux/External/Sockets.lean`). The content of the network lives entirely in the `World` chosen by the theorem's author.
- ABSENT. A world that describes sockets, and any proof about a program that calls a socket function. A text search for `socket` and `epoll` in `x86-model/x86-demo/` found nothing; the only worlds defined under `x86-model/` for proofs are `World.ofReplies` and `World.reliableOutput` (`x86-model/x86-demo/X86Demo/Output.lean`), which answer `write` and `writev` only.
- DOCUMENTED UPSTREAM. The only program logic covers "one thread, integer registers, `write` and `exit_group`" (`x86-model/x86-demo/README.md`). A network program needs more calls, memory buffers, and usually threads or readiness loops, none of which has proof infrastructure here.
- DOCUMENTED UPSTREAM. Even with such a world, the result is bounded by the model's weak promises: the proof covers only the errors and short counts that the world gives (`x86-model/x86-user/README.md:47`), clocks may go back (`x86-model/x86-user/docs/COVERAGE.md:170`), no C library start-up is claimed `Defined` (`:3`), and the link between the model and real chips and real Linux is tested, not proved, under the assumptions of sections 10 and 11.
- DOCUMENTED UPSTREAM. Running a network program is not proving it: nginx runs on `x86-run`, but the kernel's TCP is reached on the host and "A run shows that the model can run the program, not that the program is correct" (`x86-model/x86-examples/nginx/README.md`, `x86-model/x86-examples/README.md`).
- UNKNOWN. Whether proofs elsewhere in the repository build such a world. Files outside this subsystem refer to the process model (a text search for `X86User`, `x86-model`, `x86-user` and `x86Isa` outside `x86-model/` found 2,472 occurrences in 288 files, for example under `rattle/compiler/backend/refinement/linux/lemmas/`), and socket call names such as `Sysno.setsockopt`, `Sysno.getsockopt`, `Sysno.accept4` and `Sysno.recvfrom` occur in `.antt` files under `rattle/`. What those proofs establish belongs to the inventories of the compiler backend and of the library; it was not determined here.

## Limitations and known holes relevant to this subsystem

1. DOCUMENTED UPSTREAM. The central claim is tested, not proved, for chips (`x86-model/x86/docs/CLAIM.md:16-27`) and for Linux (`x86-model/x86-user/README.md:95`).
2. ABSENT. The tests behind that claim are not in the repository (section 12), so the claim cannot be re-run or audited from this tree.
3. DOCUMENTED UPSTREAM. No check shows that an AnTT definition means the same as its Lean twin (`x86-model/x86/antt/README.md:30`). Proofs made in AnTT against the AnTT model (as the compiler's are) therefore rest on a hand-made copy, while the runner and the hardware tests use the Lean version.
4. DOCUMENTED UPSTREAM. No theorem relates the process model's step to the machine's step (`x86-model/x86-user/README.md:5`), and nothing proves that any operating system matches the process interface (`:11`).
5. DOCUMENTED UPSTREAM. No theorem says what an instruction does, that rounding is IEEE 754, or that steps keep registers consistent (`x86-model/x86/docs/THEOREMS.md:5`); no theorem states that machine runs are x86-TSO (`:17`); no fair run is proved for the machine (`:31`).
6. DOCUMENTED UPSTREAM. Only server chips were tested; several modelled extensions were never run on any chip (`x86-model/x86/docs/CLAIM.md:83-89`).
7. DOCUMENTED UPSTREAM. The model is silent on side channels (`x86-model/x86/docs/CLAIM.md:16-27`), so constant-time or leakage claims cannot be made with it.
8. DOCUMENTED UPSTREAM. Stock Linux cannot be proved correct on the machine model (`x86-model/x86/docs/CLAIM.md:189`) and guests cannot be proved confined (`x86-model/x86/docs/GUESTS.md`).
9. DOCUMENTED UPSTREAM. 46 of Linux 6.18's 366 calls have no entry, including `io_uring`, `ptrace`, `bpf` and `perf_event_open`, as does most of `ioctl` (`x86-model/x86-user/docs/COVERAGE.md:31-39`).
10. DOCUMENTED UPSTREAM. No C library start-up is claimed to be `Defined` (`x86-model/x86-user/docs/COVERAGE.md:3`), so programs linked with a normal libc are outside what can be proved today.
11. DOCUMENTED UPSTREAM. The world is free to refuse or cut most calls, clocks may go back, and no choice left to Linux is fair (`x86-model/x86-user/docs/COVERAGE.md:149-235`). Liveness proofs need extra premises.
12. ABSENT. No socket world, no socket proof and no general program logic (section 15).
13. DOCUMENTED UPSTREAM. The demo theorem is Lean only (`x86-model/x86-demo/README.md`).
14. DOCUMENTED UPSTREAM. The runner proves reachability of states, not output; its C shim is trusted; it is not a sandbox (`x86-model/x86-run/README.md:23-42`, `x86-model/README.md:35`). The examples are weak tests and none exercises memory order (`x86-model/x86-examples/README.md`).
15. VERIFIED. The runner and the default build of it need x86-64 Linux (`x86-model/lakefile.lean:15-22`, `x86-model/build_all.sh:7-12`); on other platforms only the proofs build.

## Relevance to Aegis

Aegis is a privacy network that will be written in this language; it needs UDP/TCP sockets, timers and monotonic clocks, randomness, threads or async I/O, cryptography, serialization, bounded parsers and state machines, and later TUN devices.

| Need | Usable today | What blocks it |
|---|---|---|
| UDP and TCP sockets | VERIFIED: rows for `socket`, `bind`, `connect`, `listen`, `accept4`, `sendto`, `recvfrom`, `sendmsg`, `recvmsg`, `sendmmsg`, `recvmmsg`, `setsockopt` for AF_INET and AF_INET6 (`x86-model/x86-user/lean/X86User/Linux/External/Rows.lean:408-487`) | ABSENT: a network world and any socket proof. The world may return any error the row allows; `sendmmsg` may stop after any message; zero-copy sends are not covered (`x86-model/x86-user/docs/COVERAGE.md:35,169,213`) |
| Timers and monotonic clocks | VERIFIED: `clock_gettime` (infallible for clocks 0 to 7), `clock_nanosleep`, `timerfd_*`, POSIX timers as world rows; vDSO entry points named (`Rows.lean:360-364,492-532`; `x86-model/x86-user/lean/X86User/Abi/Vdso.lean`) | DOCUMENTED UPSTREAM: "even `CLOCK_MONOTONIC` may go back, and a wait may end before its time" (`x86-model/x86-user/docs/COVERAGE.md:170`). Monotonicity and timeout accuracy must be assumed in the world |
| Randomness | VERIFIED: `getrandom` rows and vDSO path, `/dev/urandom` as a listed descriptor kind, RDRAND and RDSEED instructions | VERIFIED: values are arbitrary answers of the world or platform (`x86-model/x86/lean/X86/Machine/Step.lean:139`); nothing states unpredictability or distribution. RDRAND may fail forever under `Fair` (`x86-model/x86/docs/THEOREMS.md:43-59`). L20 forbids two threads sharing one `getrandom` state |
| Threads | VERIFIED: `clone` with thread flags, `futex`, per-thread store buffers in the kernel model | DOCUMENTED UPSTREAM: program logic is single-threaded (`x86-model/x86-demo/README.md`); under `Allocator.any` `clone` may be refused; Linux's choices are not fair (`x86-model/x86-user/docs/COVERAGE.md:151,179`) |
| Async I/O | VERIFIED: `epoll_*`, `poll`, `ppoll`, `select`, `eventfd` as world rows | ABSENT: `io_uring` and Linux AIO (`io_setup`). `epoll_wait` may fail with EINTR at any time (`x86-model/x86-user/docs/COVERAGE.md:171`) |
| Cryptography | VERIFIED: semantics for AES-NI, VAES, SHA-NI, SHA-512, PCLMULQDQ, GFNI, ADX and BMI2 instructions, so functional correctness of accelerated code is statable | DOCUMENTED UPSTREAM: no side-channel or timing statement at all; instruction meanings are tested, not proved; SHA-512, SM3 and SM4 instructions were never run on a chip |
| Serialization, bounded parsers, state machines | Nothing specific: this subsystem is a machine and operating-system model. Its only parsers are the instruction decoder and the ELF loader | Out of scope here; these depend on the language and library inventories |
| TUN devices | Nothing | ABSENT: no TUN ioctl, no `/dev/net/tun`; a descriptor of an unlisted kind is undefined act U1 and most of `ioctl` has no entry |

What is usable today, in one sentence: a precise and executable definition of what an x86-64 Linux process may do, including the argument and result shapes of the socket, epoll, clock and random calls, against which correctness statements can be written.

What blocks Aegis, in order of weight: (1) no network world and no socket-level proof infrastructure; (2) no proof support for multi-threaded or event-driven programs; (3) clocks and randomness carry no guarantees beyond their shape; (4) no side-channel model for cryptographic code; (5) TUN devices and `io_uring` are outside the model; (6) every result is conditional on tested, unproved assumptions about chips and Linux 6.18 and, for AnTT proofs, on a hand-mirrored copy of the model.

## Open questions (UNKNOWN items)

1. UNKNOWN. Where `AnswerExists` is proved on the Lean side (the statement is in `x86-model/x86-user/lean/X86User/Theorems.lean`; the search used for the other five process theorems did not find its proof).
2. UNKNOWN. The AnTT proof file for each of the eighteen statements (only the Lean proofs were located).
3. UNKNOWN. Whether `antt check` and `lake build` succeed at the baseline commit and how long they take (nothing was built).
4. UNKNOWN. How the compiler's AnTT proofs outside this subsystem instantiate `World`, and whether any of them covers a socket call end to end (pointer in section 15).
5. UNKNOWN. The content and location of the chip and Linux test suites, which are not in the repository.
6. UNKNOWN. The exact number of named choices and quirks per vendor; it was not counted.
7. UNKNOWN. Details of the parts of the documentation that were only sampled: most of `x86-model/x86/docs/MEMORY.md`, `x86-model/x86/docs/GUESTS.md` and `x86-model/x86/docs/ERRATA.md`, and the row groups of `Rows.lean` for files, processes and signals.
8. UNKNOWN. Whether the 2,472 references to the process model from outside `x86-model/` use the Lean or only the AnTT version (the sampled ones are `.antt` files).
