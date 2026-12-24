# Roadmap

Phases are ordered by dependency. Each has an exit criterion that can be checked. Dates are not promised.

| Phase | Goal | Exit criterion | State |
|---|---|---|---|
| 0. Foundation | The fork exists, is honest about its provenance and checks itself. | `guizo-checks` green on `main`; `antt-build` has measured one build. | Done on 2026-12-20 |
| 1. Baseline | The original compiler is built and tested as published, before any change. | One uninterrupted bootstrap with its checksum recorded; the two documented test commands run, with results recorded as they are. | The bootstrap is done and recorded. The two test commands ran on 2026-12-23, whole, and are recorded as they ended: no test failed. What is left is an uninterrupted second bootstrap, see [STATUS.md](STATUS.md#blocked) |
| 2. Inventory | The real capabilities of the base are known and reviewed. | Eight inventory topics complete; every top finding survived an adversarial review or was corrected. | 8 of 8 written, 5 of 8 reviewed in full |
| 3. Self sufficient builds | Anyone can get a compiler without a day of work. | A compiler artifact built by continuous integration, with a checksum that a second independent build reproduces. | Anyone can download one since 2026-12-23. The newest is the pre-release `v0.1.0-alpha.2`, of 2026-12-24, which two runs built with the same bytes ([page](../toolchain/README.md)). It started from the compiler of the base, not from nothing. That one was built from nothing, a second build, done in two runs, gave the same checksum on 2026-12-21, and so did three builds that had it for stage 1. Five projects of other people publish the same checksum for builds of their own ([table](TRUSTED_COMPUTING_BASE.md#the-compiler-of-the-base-built-by-other-people)). Nobody outside the project has built the published one yet |
| 4. First divergences | Guizo starts to differ from Rattle, one recorded decision at a time. | Each change has an ADR, a declared divergence and tests. | Started on 2026-12-22. 49 corrections of defects of the base are in, each with a test ([DIVERGENCES.md](DIVERGENCES.md)) |
| 5. What Aegis needs | The language can express and prove a network component. | See the table below. | Started on 2026-12-23 with four parts that need no network: [the facts of a machine](../programs/host_facts/README.md), [the messages between a server and its agents](../programs/messages/README.md), [a command that has a time limit](../programs/time_limit/README.md), and [the registry of the machines](../programs/machines/README.md) |
| 6. Port, prove, validate | Verified components from other projects exist in Guizo. | First ported primitive with a proof against its specification and a differential test against the original. | Started on 2026-12-23, with a SHA-256 that came already written and proved in Rattle. Its level is VALIDATED ([page](../programs/sha256/README.md)). No component has been ported from another language yet |

## Candidates for phase 4

Each is a HYPOTHESIS until its ADR is accepted.

| Candidate | Why |
|---|---|
| AnTT on Windows and on macOS | The tree checks out on Windows since 2026-12-23. Open Rattle builds and tests AnTT on both, and its changes can be taken as corrections are. For macOS the fork needs a machine first: on that day the forge had none to give. |
| Proofs of the library in continuous integration | Upstream's build rules say the library is to be proved in 8 GB (`rattle/bazel/proofs.bzl:57`), which a small machine has. Seven of its nine crates were proved on 2026-12-22, below a small program, in a step of 645 seconds on 4 logical processors ([SMALL_PROGRAM.md](SMALL_PROGRAM.md)). On 2026-12-23 the run that packed the compiler to download proved all nine, and a small program, in 657 seconds. What is missing is a workflow that does it when the library changes. |
| A published compiler binary | Upstream publishes none, so every user pays the bootstrap. Accepted in [DECISIONS/0008](DECISIONS/0008-a-compiler-to-download.md), and done since 2026-12-23. |
| The corrections of upstream's defects that the fork can test | Upstream merges none. [DECISIONS/0006](DECISIONS/0006-upstream-corrections.md), accepted, says which, in what order and with what proof. The four of its table, items 1440, 21, 376 and 193, are in, and so are others that its rules admit, eight and then thirty of them together by [DECISIONS/0007](DECISIONS/0007-corrections-in-a-lot.md): [DIVERGENCES.md](DIVERGENCES.md#current-divergences) has them all. The others wait for what that record asks of each. |

## What Aegis needs from the language

From the inventory. Each line is a gap between what a privacy network needs and what the base can prove today.

| Need | State in the base | Source |
|---|---|---|
| Constant time cryptography | Not provable. | [inventory/02-mir-logic-proofs.md](inventory/02-mir-logic-proofs.md) |
| AES, SHA and carry-less arithmetic instructions | Not emitted by the compiler. Hand written assembly (`asm fn`) has no AES, SHA or ADX, and the search found no carry-less instruction in its logic, so only foreign code has them. | [inventory/03-backend-bootstrap-tcb.md](inventory/03-backend-bootstrap-tcb.md) |
| Contracts about network input and output | A placeholder design. The network is not modelled. | [inventory/02-mir-logic-proofs.md](inventory/02-mir-logic-proofs.md), [inventory/06-x86-model.md](inventory/06-x86-model.md) |
| Virtual network devices | Outside the proved model. | [inventory/03-backend-bootstrap-tcb.md](inventory/03-backend-bootstrap-tcb.md) |
| Availability and bounds on time and memory | Not provable. A stack overflow is allowed at any call. | [inventory/03-backend-bootstrap-tcb.md](inventory/03-backend-bootstrap-tcb.md) |
| Targets other than x86-64 Linux | None. | [inventory/03-backend-bootstrap-tcb.md](inventory/03-backend-bootstrap-tcb.md) |
| A package registry | None. Projects consume a full checkout through Bazel. | [inventory/07-build-test-tooling.md](inventory/07-build-test-tooling.md) |
| Cryptographic primitives | None in the library. Writing them in the language gives no constant time guarantee, and linking them as foreign code turns their contracts into axioms. | [inventory/04-library-runtime-os.md](inventory/04-library-runtime-os.md) |
| Fast packet input and output | Sockets, blocking by default, and raw readiness calls exist. Batched calls are refused by the system call policy, `io_uring` is not among the calls it allows, and the library has no event loop. | [inventory/04-library-runtime-os.md](inventory/04-library-runtime-os.md) |
| Functional contracts on sockets | A system call's contract says which call was made, for a caller that states which calls its program makes; any other caller learns only that such a call could give the result. Of a stream's reads and writes, only a bound on the count is stated. | [inventory/04-library-runtime-os.md](inventory/04-library-runtime-os.md) |
| Dependencies | No package manager, build scripts or procedural macros. Each dependency is ported by hand. | [inventory/01-language-surface.md](inventory/01-language-surface.md) |

Only topics 02, 03, 04, 05 and 06 of the inventory have been reviewed in full, so every line of this table that cites another topic still rests on one reader.

## Standing work

- Follow the upstreams in [UPSTREAMS.md](UPSTREAMS.md). The workflow `upstream-watch` reports daily.
- Keep [STATUS.md](STATUS.md) true.
