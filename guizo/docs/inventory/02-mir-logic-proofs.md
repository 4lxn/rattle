# MIR semantics, program logic and proofs

- Baseline commit: `3237c1496bb7566637d2bacf51c67d8c984d4e56` (fork of `anthropics/rattle`, fork name Guizo)
- Inventory date: 2026-12-20
- Short names: `Guarantee.antt` is `rattle/logic/guarantees/src/Guarantee.antt`.
- Scope: the formal core of Rattle. MIR and where its semantics are defined (`rattle/logic/semantics`), the program logic (the other libraries of `rattle/logic`), contracts, how proof obligations are generated (`rattle/compiler/proving`) and discharged (automation versus handwritten proofs), what is proved versus assumed, and how the proofs connect to the x86 model (`rattle/compiler/backend/refinement`, `rattle/compiler/backend/codegen/specs`, `rattle/logic/linux`).
- Method: read-only audit. Nothing was built, checked or executed. "Proved" below means that the repository contains a statement or a proof term that upstream says AnTT checks. This inventory did not re-check any proof.
- Labels: VERIFIED (the code, proof or test was read, or a search or count was run for this file), DOCUMENTED UPSTREAM (stated by upstream docs, not independently checked), UNKNOWN (could not determine), ABSENT (searched and not found, with the search stated).

## Summary

1. The formal core is 2,021 AnTT files in 24 libraries under `rattle/logic`. MIR, the compiler's intermediate representation, is the only level with a formal semantics. The surface language has none, so the front end is trusted.
2. A function denotes a choice tree (return, fault, choice, operation). One machine interleaves the threads' trees over a byte memory with provenance and a view-based acquire/release history. A fault is undefined behavior, and a data race is a fault.
3. The whole-program statement `IsVerified` is type-checked MIR plus `IsCorrect`: no fault on any run, `main`'s `always` and `ensures`, optional panic freedom, termination of fair runs (only if the claim is `total`), every thread returns (only if the claim is `total` and does not detach, `Guarantee.antt:127-132`), and an optional limit on system calls. It is stated with MIR's semantics only.
4. Every other contract is stated in a concurrent separation logic of the Iris and RustBelt family: triples, ghost state, lifetimes and borrows, invariants, measures for termination, and lock levels with obligations for deadlock freedom.
5. Ownership reasoning for safe code is generated from the borrow checker's answer and validated by a checker that is proved once. What is left are named goals about values, answered by the author, optionally through a `grind`-based default tactic. Raw-pointer code and some safe code are proved by hand (1,926 `-by_hand` declarations in `rattle/library`).
6. Searches of `rattle/logic` found no axiom declaration, no `sorry`, `admit` or `postulate`, no proof hole and 2 TODO comments. What is assumed sits in trusted definitions and tools, not in admitted lemmas.
7. `IsBuiltFrom` carries `IsVerified` down to the executable's bytes on the AnTT model of x86-64 and Linux, through a per-function simulation and one theorem for threads on a machine with store buffers (x86-TSO). The model's match with real hardware is tested, not proved.
8. Not covered: side channels and constant time, bounds on time, memory or stack, liveness beyond termination, verified foreign code, signal handlers, a `Relaxed` ordering. Contracts about IO are a placeholder design.
9. Upstream labels the whole project a research preview with known soundness holes, mostly around AnTT's cache, contract wording and the front end.

## Inventory table

| Capability | Status | Classification | Evidence | Notes |
|---|---|---|---|---|
| Formal syntax of MIR | exists | VERIFIED | `rattle/logic/semantics/language/src/Syntax.antt:41-150` | Expressions do not nest and control flow is structured (`Syntax.antt:6`). |
| Formal semantics of the surface language | missing | DOCUMENTED UPSTREAM | `README.md:38`, `rattle/docs/THREAT_MODEL_DETAILS.md:7` | Lowering source to MIR is trusted and has known silent miscompilations (`rattle/docs/THREAT_MODEL.md:63`). |
| Denotation of a function as a choice tree | exists | VERIFIED | `rattle/logic/semantics/trees/src/Node.antt:28-32`, `rattle/logic/semantics/denotation/src/Operations.antt:67-91` | Nodes are `ret`, `fault`, `choose`, `op`. A call is an open operation. |
| Small-step machine for a whole program | exists | VERIFIED | `rattle/logic/semantics/machine/src/Machine.antt:79-165` | Scheduler picks any awake thread. Spurious wake-ups and idle steps are steps. |
| Undefined behavior as an explicit outcome, excluded by the program theorem | exists | VERIFIED | `Machine.antt:39-43`, `rattle/logic/guarantees/src/Guarantee.antt:72` | `MayEndAs _ faulted _` is the empty type. |
| Memory model: locals are values, memory is bytes with provenance, access only inside the pointer's block | exists | DOCUMENTED UPSTREAM | `rattle/logic/semantics/README.md:7`, `:15`, `:69` | `Memory.antt` is a link into `rattle/third_party/minirust`. It was not read for this file. |
| Aliasing model (Stacked or Tree Borrows style) | missing | DOCUMENTED UPSTREAM | `rattle/logic/semantics/README.md:68` | "References are just pointers that aren't null." |
| Weak memory: views, acquire/release messages, one global view for `SeqCst` | exists | VERIFIED | `rattle/logic/semantics/machine/src/History.antt:23-24`, `:58-70`, `:86-92`, `:134-145` | Follows RustBelt Meets Relaxed Memory (`rattle/RELATED_WORK.md:78`). |
| `Relaxed` ordering in MIR | missing | VERIFIED | `Syntax.antt:143-144` | Only `acquire_release` and `seq_cst`. Library `Relaxed` behaves as acquire or release (`rattle/docs/GUIDE.md:252`). |
| Data race freedom | exists | VERIFIED | `History.antt:107-118`, `Machine.antt:94-100`, `Guarantee.antt:72` | A racing access makes the step `undefined`, the machine halts as `faulted`, and `IsCorrect` forbids that outcome. |
| x86-TSO | exists, on the backend side only | VERIFIED | `rattle/compiler/backend/refinement/threads/src/Buffers.antt:4`, `threads/src/Machine.antt:4` | MIR's own semantics is not TSO. The store-buffer machine sits between MIR's machine and the x86 model. |
| Whole-program statement (`IsVerified`, `IsCorrect`) | exists | VERIFIED | `rattle/logic/guarantees/src/Verified.antt:50-58`, `Guarantee.antt:116-133` | Covers only `main`'s contract. |
| Separation-logic triple | exists | VERIFIED | `rattle/logic/triples/src/Triple.antt:48-50` | A triple is a derivation. There is no weakest precondition (`rattle/logic/README.md:192`). |
| Contracts (`requires`, `ensures`, starred clauses, `spec` rows) | exists | VERIFIED | `rattle/tests/programs/cat/src/main.rt:14-17`, `rattle/docs/BY_HAND.md:36` | Clauses are AnTT terms. |
| Loop invariants and measures | exists | VERIFIED | `rattle/tests/programs/cat/proofs/Lib.antt:23`, `:31`, `rattle/compiler/proving/derivation/README.md:39-41` | The author supplies them in `proofs/Invariants.antt`. No tactic finds them. |
| Type invariants and custom ownership (`impl Owns`) | exists | DOCUMENTED UPSTREAM | `rattle/docs/BY_HAND.md:352-386` | "No law constrains how one decodes a value" (`rattle/logic/README.md:71`). |
| Ghost state | exists | DOCUMENTED UPSTREAM | `rattle/logic/README.md:35-37`, `:53` | Ghost names for `&mut` instead of prophecies. Stored formulas instead of step indexing. |
| Termination (`#[total]`) | exists | VERIFIED | `rattle/logic/semantics/machine/src/Fairness.antt:78-100`, `Guarantee.antt:127-128` | Fair runs only. An abort counts as ending. Total code does no IO. |
| Deadlock freedom | partial | VERIFIED | `Machine.antt:209-216`, `Guarantee.antt:102-110`, `:129-132` | Only under a total `main`, with leveled locks. Many limits (`rattle/logic/README.md:137-158`). |
| Liveness beyond termination | missing | DOCUMENTED UPSTREAM | `README.md:84`, `rattle/logic/semantics/README.md:111` | No statement sees one stuck thread while others run. |
| Effects: which system calls may be made | partial | VERIFIED | `rattle/logic/guarantees/src/Limit.antt:45-62`, `Guarantee.antt:48-49` | Covers system calls, panics and the heap's abort, not mapping, spawns or waits (`Limit.antt:6-7`). No unified effect system (`README.md:81`). |
| Panic freedom | exists | VERIFIED | `Guarantee.antt:44`, `:68`, `rattle/tests/programs/cat/src/main.rt:6` | `#[never_panics]`, `panics_only_if`. |
| Abort freedom for stack, tables and oversized types | missing | VERIFIED | `Guarantee.antt:69-71`, `Machine.antt:57-64` | Any such abort meets any claim. Only the heap's abort can be banned (`Limit.antt:52-54`). |
| Generated proofs for safe code | exists | DOCUMENTED UPSTREAM | `rattle/compiler/proving/derivation/README.md:3`, `:203`, `rattle/logic/checker/README.md:3` | Completeness is "tested, and not proved". |
| Tactic automation | exists | VERIFIED | `rattle/tests/programs/cat/proofs/Lib.antt:24-36`, `rattle/compiler/proving/derivation/README.md:61`, `:76` | `grind`, `grind_qf`, `omega`, `cc`. No tactic runs unless `proofs/` asks. |
| Handwritten separation-logic proofs | exists | VERIFIED | `rattle/tests/programs/operations/proofs/Lib.antt:34-52` | Needed for raw pointers and a list of unsupported cases. |
| Memory safety of safe and `unsafe` code | exists | DOCUMENTED UPSTREAM | `rattle/README.md:8`, `rattle/docs/THREAT_MODEL.md:11` | Only for proved builds without foreign code. |
| Temporal safety of the heap (use after free, double free) | partial | DOCUMENTED UPSTREAM | `rattle/docs/THREAT_MODEL_DETAILS.md:19`, `rattle/logic/README.md:132` | Not undefined in MIR. Ruled out by the library's contracts and the logic, which are trusted definitions. |
| Side channels and constant time | missing | DOCUMENTED UPSTREAM | `rattle/docs/THREAT_MODEL.md:17`, `rattle/docs/THREAT_MODEL_DETAILS.md:260`, `rattle/logic/assembly/README.md:77` | A search of the sources found no definition either (see section 13). |
| Axioms inside the logic | none | ABSENT | Search of `rattle/logic` (section 14) | Upstream agrees (`rattle/logic/README.md:84`). |
| Opt-in classical axioms for user crates | exists | DOCUMENTED UPSTREAM | `rattle/docs/REFERENCE.md:383-395` | Excluded middle and choice. Printed in the verdict. |
| Foreign code | partial | DOCUMENTED UPSTREAM | `rattle/logic/foreign/README.md:3-9`, `rattle/docs/THREAT_MODEL.md:45` | Each contract is an axiom. No theorem covers the executable. |
| Theorem from MIR to the x86-64 Linux executable | exists | VERIFIED | `rattle/compiler/backend/codegen/specs/Program.antt:78-88`, `rattle/compiler/backend/refinement/linux/specs/Executable.antt:4`, `:35-69` | Statement read. Its proof was not read. |
| Machine code inside a program (`asm fn`) | exists | DOCUMENTED UPSTREAM | `rattle/logic/assembly/README.md:3`, `:20-23`, `rattle/logic/routines/README.md:3-11` | Pure computation on its arguments only. |
| Async functions and coroutines | exists | DOCUMENTED UPSTREAM | `rattle/logic/README.md:16`, `rattle/logic/checker/README.md:38-46` | No contract says that a future ever becomes ready (`rattle/logic/README.md:187`). |
| Contracts about IO | partial | DOCUMENTED UPSTREAM | `rattle/logic/README.md:122` | "A placeholder for a design that is still to come." |
| Signal handlers, shared mappings, device memory, interrupts | missing | DOCUMENTED UPSTREAM | `rattle/logic/semantics/README.md:110`, `:113` | Signals are read from a descriptor instead (`rattle/logic/linux/calls/src/Calls.antt:561-565`). |
| Bounds on time, memory and stack | missing | DOCUMENTED UPSTREAM | `rattle/docs/THREAT_MODEL_DETAILS.md:257`, `README.md:83` | |
| Targets other than x86-64 Linux | missing | DOCUMENTED UPSTREAM | `rattle/logic/semantics/README.md:10`, `rattle/README.md:25` | The target is a parameter of the semantics (`rattle/logic/semantics/README.md:10`). How many `Target` values exist in the tree (tests and backend lemmas define some locally) was not counted. (UNKNOWN) |

## Details per topic

### 1. Layout of the formal core

- `rattle/logic` holds 2,021 `.antt` files in 24 libraries (the 24 folders of `rattle/logic`, beside its `README.md`), counted from the git index at the baseline commit. 707 are under a `tests/` folder, 359 under a `Proofs/` folder and 955 elsewhere. (VERIFIED)
- `.antt` files per library: `contracts` 593, `checker` 223, `sep` 190, `statements` 147, `semantics` 145, `typing` 101, `generated` 89, `types` 66, `descriptions` 60, `specs` 54, `floats` 52, `guarantees` 47, `linux` 47, `ownership` 44, `assembly` 35, `glue` 29, `triples` 24, `swapping` 20, `reordering` 15, `coroutines` 12, `futures` 10, `assertions` 8, `foreign` 6, `routines` 4 (sum 2,021). Counting every tracked file instead (BUILD files, READMEs and scripts included) gives `contracts` 599, `checker` 228, `sep` 192, `semantics` 172, `statements` 152, `typing` 106, `generated` 93, `types` 68, `linux` 65, `descriptions` 62, `guarantees` 57, `specs` 56, `floats` 54, `ownership` 46, `assembly` 40, `glue` 31, `triples` 26, `swapping` 24, `reordering` 20, `coroutines` 15, `futures` 13, `foreign` 11, `assertions` 10, `routines` 7 (sum 2,147). (VERIFIED, `git ls-files rattle/logic` at the baseline)
- What each library holds is tabulated in `rattle/logic/README.md:5-23`: `semantics` (what a MIR program does), `guarantees` (what is proved of a whole program), `assertions`, `triples`, `ownership`, `specs`, `descriptions`, `generated` (the definitions that a crate's theorem is stated in), `sep` (rules of the separation logic and its adequacy), `types` (lifetimes, borrows, ownership), `contracts` (calls, witnesses, linking), `statements` (goals and the theorems that join their proofs), `glue`, `typing` (rules that prove safe code), `coroutines`, `futures`, `checker`, `reordering`, `floats`, `assembly`, `routines`, `swapping`, `foreign`, `linux`. (DOCUMENTED UPSTREAM)
- Trust is marked per library in a header comment of its `src/Lib.antt` for six libraries. Five say "This library is trusted" (`rattle/logic/assertions/src/Lib.antt:4`, `generated/src/Lib.antt:4`, `ownership/src/Lib.antt:4`, `specs/src/Lib.antt:4`, `triples/src/Lib.antt:4`) and `descriptions` says it "is trusted" in a two-line comment (`descriptions/src/Lib.antt:4-5`). Other libraries, such as `semantics`, are declared trusted in their README instead (next bullet), and their `Proofs` modules say "Lemmas that a definition of this library is built from. They aren't trusted" (for example `rattle/logic/specs/src/Proofs/SepScript.antt:4`). (VERIFIED)
- In the semantics, "the definitions in `src/` are trusted, and AnTT checks `src/Proofs/` and `tests/`" (`rattle/logic/semantics/README.md:3`). A test target, `//logic/generated:trusted_test`, is said to list the files that a trusted definition may be built from (`rattle/logic/README.md:61`). (DOCUMENTED UPSTREAM)
- 37 entries under `rattle/logic` are symbolic links (git mode 120000) into `rattle/third_party`: `iris` 9, `rust` 8, `nola` 7, `lambda-rust` 4, `minirust` 4, `gpfsl` 2, `interaction-trees` 2, `lean4` 1. By library: `semantics` 11, `types` 7, `contracts` 6, `specs` 5, `ownership` 4, `sep` 2, `assertions` 1, `checker` 1. Core trusted definitions are among them, for example `rattle/logic/assertions/src/Assertion.antt` (target under `rattle/third_party/iris`) and `rattle/logic/semantics/memory/src/Memory.antt` (target under `rattle/third_party/minirust`). (VERIFIED)
- Upstream says each such link is trusted and hashed as the file at the link's place, and that the source must be unpacked with a tool that keeps links (`rattle/docs/THREAT_MODEL_DETAILS.md:222`). (DOCUMENTED UPSTREAM)
- "All of the logic beyond the choice tree, its folds and the form of a spec may still change" (`rattle/logic/README.md:25`). (DOCUMENTED UPSTREAM)

### 2. Intermediate representations and where semantics are defined

- There is one formally defined representation: MIR. Its syntax is `rattle/logic/semantics/language/src/Syntax.antt`: types (`Ty`, lines 45-54, including `maybe_nan`, `simd`, `maybe_uninit` and `generic`), generic terms and witnesses (lines 58-68), operands and places (lines 74-88), function references (lines 98-103), arithmetic modes `strict`, `wrapping`, `saturating`, `any_nan` (lines 106-109), and atomic orderings (lines 143-144). (VERIFIED)
- The reading order of the semantics is `integers`, `ieee`, `language`, `trees`, `denotation`, `memory`, `machine` (`rattle/logic/semantics/README.md:22-30`). `.antt` file counts: `language` 53, `machine` 40, `denotation` 21, `ieee` 10, `trees` 8, `memory` 8, `integers` 5 (all tracked files: 57, 44, 25, 14, 12, 12, 7). (VERIFIED for the counts, DOCUMENTED UPSTREAM for the order)
- The surface language has no formal semantics. "Because the surface language does not currently have defined semantics, the frontend's compilation of Rattle source to MIR is trusted" (`README.md:38`). (DOCUMENTED UPSTREAM)
- MIR also has a trusted type checker, `rattle/logic/guarantees/typecheck`, which `IsVerified` names. No theorem is proved about it, and code that passes it can still abort with `type_overflow` (`rattle/logic/guarantees/typecheck/README.md:7`, `:15`). (DOCUMENTED UPSTREAM)
- Generic code is not monomorphized in the semantics. It takes types, constants and witnesses as arguments, and a witness table is a run-time value (`rattle/logic/semantics/README.md:8`, `Syntax.antt:90-96`). (VERIFIED)
- The backend has its own lower levels (instances, per-function simulation, a store-buffer machine, an x86 instruction layer). They are proof devices of `rattle/compiler/backend/refinement` and are described in section 15. (DOCUMENTED UPSTREAM)

### 3. Execution semantics

- A function means a tree whose nodes are `ret`, `fault` ("undefined behavior"), `choose` (finite or countable choice) and `op` (`rattle/logic/semantics/trees/src/Node.antt:19-32`). (VERIFIED)
- Operations are `abort`, `on_world` (memory, atomics, fence, futex `wait` and `wake`, thread locals, `await_reply`), `reserve` (stack or table room), `spawn` and `system_call` (`rattle/logic/semantics/denotation/src/Operations.antt:37-47`, `:67-74`). (VERIFIED)
- The machine state is `running threads world` or `halted outcome trace`. Outcomes are `returned`, `stopped`, `aborted kind` and `faulted` (`Machine.antt:39-48`). (VERIFIED)
- One step of a thread either moves inside its tree, halts the program, performs a request on the shared world, faults when the request is undefined, starts a system call (a request, with the reply as a later step), runs out of room, cleans up a thread local, or spawns (`Machine.antt:79-150`). (VERIFIED)
- A system call is two steps, so other threads may run between the request and the reply. The call's meaning comes from a platform table, `program.system_calls name` (`Machine.antt:101-114`). (VERIFIED)
- Only `reserve`, stack allocation and a thread local's first use can run out of room. They may always abort, and "when there is enough is for a backend to promise" (`Machine.antt:57-64`). (VERIFIED)
- There are five kinds of abort: a panic (`user_abort`) and one each for the stack, the heap, types and tables (`rattle/logic/semantics/README.md:79`). (DOCUMENTED UPSTREAM)
- An integer overflow, a division by zero and a cast that changes the number are undefined unless the mode asks for wrapping or saturation (`rattle/logic/semantics/README.md:53`, `Syntax.antt:106-109`). (VERIFIED)
- Endless runs are functions from time to states, with a step at each time (`Fairness.antt:26-28`). (VERIFIED)

### 4. Memory model and concurrency

- A local is a value and has no address. Memory is bytes, a layout converts between the two, and each byte of a pointer carries its provenance (`rattle/logic/semantics/README.md:7`, `Syntax.antt:80`). (DOCUMENTED UPSTREAM)
- The machine picks addresses, so a proof covers every placement, and a pointer reaches only the block that it came from (`rattle/logic/semantics/README.md:15`). An integer-to-pointer cast picks its provenance at once, as the exposed block that the address is inside (`rattle/logic/semantics/README.md:69`). (DOCUMENTED UPSTREAM)
- There is no aliasing model (`rattle/logic/semantics/README.md:68`). (DOCUMENTED UPSTREAM)
- The heap is library code. An allocator's boxes share one block, so MIR itself does not make an overflow between two boxes or a use after free undefined (`rattle/logic/semantics/README.md:71`). (DOCUMENTED UPSTREAM)
- Threads: one machine interleaves the threads' trees, and thread 0 is `main` (`Machine.antt:45-48`, `:153-165`). A new thread starts with its parent's view (`Machine.antt:134-143`). (VERIFIED)
- Weak memory: every access gets a number, a thread's view is the set of accesses it has seen, an atomic write is a message that carries a view, and a reader may pass over newer messages that it has not seen (`History.antt:4-7`, `:23-24`, `:58-62`, `:132-137`). (VERIFIED)
- A data race is defined and is a fault. Two overlapping accesses conflict if one writes, unless both are atomic on the same bytes (`History.antt:50-55`). An access whose thread has not seen every earlier conflicting access fails a `require` (`History.antt:107-112`), the request is then `undefined`, and the machine halts as `faulted` (`Machine.antt:94-100`). (VERIFIED)
- Atomic orderings in MIR are `acquire_release` and `seq_cst` only (`Syntax.antt:143-144`). "Every atomic read acquires, and every atomic write releases" (`Operations.antt:21`). `SeqCst` accesses and fences share one global view, `fenced` (`History.antt:69`, `:86-92`). (VERIFIED)
- Futexes are built in: `wait` may return spuriously, and must if it has a timeout (`Operations.antt:43-46`, `Machine.antt:160-163`). (VERIFIED)
- Atomics of different sizes on the same bytes race unless they are ordered. A `fetch` other than add or subtract is a compare-exchange loop on targets without the instruction, and need never end (`rattle/logic/semantics/README.md:72-74`). (DOCUMENTED UPSTREAM)
- "No theorem says that `SeqCst` accesses are sequentially consistent, or that x86's usual mapping stays within the machine. Both are only tested on small programs" (`rattle/logic/README.md:211`). (DOCUMENTED UPSTREAM)
- The weak-memory semantics has teeth in the tests: `rattle/tests/programs/dekker` must not prove "Dekker's lock with only acquire and release" (`rattle/tests/programs/README.md:12`). (DOCUMENTED UPSTREAM)
- x86-TSO is not MIR's model. It appears only in the backend's proof, as "memory with a store buffer for each thread, as in x86-TSO" (`rattle/compiler/backend/refinement/threads/src/Buffers.antt:4`). (VERIFIED)
- Not modeled: volatile accesses, a weak compare-exchange, load-linked and store-conditional loops, guard pages, signal handlers, shared mappings, device memory and interrupts (`rattle/logic/semantics/README.md:98-99`, `:104`, `:110`, `:113`). (DOCUMENTED UPSTREAM)

### 5. What is proved of a whole program

- `IsVerified target limits system_calls loader crates main claim` has three fields: the crates pass MIR's type checker (`typed`), the program's statics load without pointing into the loader's (`loads`), and `IsCorrect` holds for every input that the loader may give (`correct`) (`rattle/logic/guarantees/src/Verified.antt:50-58`). (VERIFIED)
- A `Claim` has `always` (a predicate on the trace of system-call events at every moment), `ensures` (on the exit status and the trace), `may_panic`, `total` (optional assumptions), `detaches` and `limit` (`Guarantee.antt:39-49`). (VERIFIED)
- `IsCorrect` says: a start exists, every reachable trace meets `always`, every ending is allowed by `MayEndAs`, the program terminates under the claim's assumptions if `total`, every thread returns unless `detaches`, and the run keeps within the limit (`Guarantee.antt:116-133`). (VERIFIED)
- `MayEndAs`: a return or an exit must meet `ensures`, a panic needs `may_panic`, any other abort is always allowed, and `faulted` is impossible (`Guarantee.antt:59-72`). (VERIFIED)
- The statement uses only MIR's semantics, "so a mistake in the logic, or in any other contract, can't make it false, unless `main`'s clauses cite it" (`rattle/logic/guarantees/README.md:3`). (DOCUMENTED UPSTREAM)
- Only `main` has a claim at this level. Every other function's contract is stated in the logic and trusts the logic's definitions (`rattle/logic/guarantees/README.md:42`, `rattle/docs/THREAT_MODEL_DETAILS.md:228`). (DOCUMENTED UPSTREAM)
- A program can spell out its claim and prove by `refl` that the compiler's reading equals it. `rattle/tests/programs/operations/proofs/Guarantee.antt:14-22` does so: `always = NoIo`, `ensures = λ status _. status ≡ 7`, `may_panic = false`, `total = some usual_assumptions`, `detaches = false`, `limit = none`. (VERIFIED)
- The adequacy lemma that ties the logic's triple to the machine exists as `IsAdequate` (`rattle/logic/contracts/src/Main.antt:189`, with `verified_correct` at `:483`), and the second theorem for returning calls as `AlwaysReturns` (`rattle/logic/contracts/src/Returning.antt:143-144`, `:196`). Only these declarations were located. Their proofs were not read. (VERIFIED)
- Twelve handwritten "tests of the hard parts" are said to conclude the same `IsCorrect` on a toy Linux, in `rattle/logic/contracts/tests/src/HardParts.antt` (`rattle/logic/README.md:80`). (DOCUMENTED UPSTREAM)

### 6. The program logic

- Lineage: Iris (resource algebras, invariants, ghost updates), the Iris proof mode (named hypotheses), RustBelt (lifetime logic, ownership and sharing predicates, delayed sharing), RustBelt Meets Relaxed Memory (assertions and lifetime tokens that depend on a view), Relaxed Separation Logic (atomics whose messages carry resources), Nola (borrows and invariants that hold formulas, with no later modality), RefinedRust (ghost names for `&mut`), TaDA (logical atomicity) (`rattle/RELATED_WORK.md:98-114`). (DOCUMENTED UPSTREAM)
- A `Triple c pre t post` says that from `pre`, the tree `t` leads to a return that meets `post`. Only partial code may repeat: `MayRepeat = ¬ (IsTotal c.fold)` (`rattle/logic/triples/src/Triple.antt:27-35`, `:48-50`). (VERIFIED)
- A triple is a derivation, so there is no weakest precondition and a triple cannot appear inside an assertion (`rattle/logic/README.md:192`). (DOCUMENTED UPSTREAM)
- Basic assertions seen by proofs: `room c p`, `points c q p v`, `raw_bytes p n`, `own T m v`, `place T m p`, `shared T κ m p`, `alive τ`, `observed λ π. P` (`rattle/docs/BY_HAND.md:25-34`). Shares split only in halves (`rattle/logic/README.md:193`). (DOCUMENTED UPSTREAM)
- "Assertions depend on what a thread has seen. So memory changes hands only through a release and an acquire, even at the end of a lifetime" (`rattle/logic/README.md:34`). (DOCUMENTED UPSTREAM)
- A function's contract is a spec, "any predicate on its run". `requires` and `ensures` are sugar for `partial`, and each triple read off a spec is a row that callers may pick. Generic code is proved once for `partial` and `total` alike (`rattle/logic/README.md:29`, `rattle/logic/statements/README.md:8`). (DOCUMENTED UPSTREAM)
- A proof sees its callees' contracts and never their bodies, and one theorem links the crates (`rattle/logic/README.md:39`). Every side condition of the link is proved by `refl` (`rattle/logic/statements/README.md:3`). (DOCUMENTED UPSTREAM)
- The logic is generic in a universe level, and all crates link at one level (`rattle/logic/README.md:43`). The level parameter is visible in real proofs as `{𝓁}` (`rattle/tests/programs/operations/proofs/Lib.antt:5`). (VERIFIED)

### 7. Contracts, invariants and ghost state

- Clause forms seen in code: plain `requires { .. }` and `ensures { .. }` (`README.md:29-36`), and the IO forms `requires io`, `always io`, `ensures io` over a log of calls (`rattle/tests/programs/cat/src/main.rt:14-17`, `:42-44`). The specification vocabulary of a crate lives in `specs/` (`rattle/tests/programs/cat/specs/Lib.antt:17-51`). (VERIFIED)
- Starred clauses (`requires*`, `ensures*`) carry separation-logic formulas, such as `requires* { specs.bytes_at target (specs.size_of T-name) }` (`rattle/docs/BY_HAND.md:36`). (DOCUMENTED UPSTREAM)
- A `&mut` in a clause has `.old` and `.new`. `ensures lends` and `ensures writes_back` describe a returned loan (`rattle/docs/BY_HAND.md:253`, `:291-299`). (DOCUMENTED UPSTREAM)
- Marks: nothing (no undefined behavior, no IO of its own, may panic or never return), `#[never_panics]`, `#[total]`, `#[unconfined]`, and crate-level `#![total]` and `#![never_panics]` (`rattle/docs/REFERENCE.md:128-143`). (DOCUMENTED UPSTREAM)
- Loop invariants and measures are written by the author in `proofs/Invariants.antt`. A total recursive function needs a size, `f-size` (`rattle/compiler/proving/derivation/README.md:35-42`). The `cat` proof shows the generated goal names `loop-bytes-init` and `loop-bytes-preserved` (`rattle/tests/programs/cat/proofs/Lib.antt:23`, `:31`). (VERIFIED)
- Type invariants are asked "as late as possible", as goals named `invariant_of-x` (`rattle/compiler/proving/derivation/README.md:51`). A type that owns raw memory states its ownership in `unsafe impl Owns` with `owned`, `lent` and `pinned` formulas (`rattle/docs/BY_HAND.md:352-386`). Atomics get invariants through `AtomicInvariant` (`rattle/docs/BY_HAND.md:424-458`). (DOCUMENTED UPSTREAM)
- Ghost state. A `&mut` has a ghost name that tracks its value, "with no prophecy" (`rattle/logic/README.md:37`). Borrows and invariants store formulas, "so a type can recur through a lock or a `dyn`, with no step index" (`rattle/logic/README.md:35`). The log of system calls is ghost state owned by an invariant and shared out among sessions (`rattle/logic/README.md:30-31`). A thread's debts and shares form its account, and credits are numbered ghost tokens (`rattle/logic/README.md:29`, `:151`). (DOCUMENTED UPSTREAM)
- The files `rattle/logic/assertions/src/Ghost.antt` (71 lines), `Algebra.antt` (58), `Shares.antt` (31) and `Views.antt` (20) exist. Their content was not read. (VERIFIED)
- A `prove!` in a body is a hint for the generated proof and "no part of any theorem" (`rattle/docs/THREAT_MODEL_DETAILS.md:254`). (DOCUMENTED UPSTREAM)

### 8. Termination and deadlock freedom

- `Terminates program main Assumed` says that no run that starts the program and meets `Assumed` goes on forever. "An abort or a fault counts as ending, so safety is a separate claim" (`Fairness.antt:95-100`). (VERIFIED)
- Fairness has two parts: no thread stays runnable without moving, and from some time on no write made by now is passed over. "A fair run may still have endless spurious wake-ups, and a wake may pick any sleeper. So a thread can lose the race for a lock forever" (`Fairness.antt:76-88`). (VERIFIED)
- A claim's assumptions say which system calls return and which answers happen only finitely often. The compiler's usual assumptions assume nothing of any call (`Guarantee.antt:32-36`, `:138-139`). (VERIFIED)
- Because any system call may block, total code does no IO, except to print a panic (`rattle/docs/THREAT_MODEL_DETAILS.md:17`) or through a foreign function whose axiom says that it returns (`rattle/docs/REFERENCE.md:134`, see also `rattle/docs/THREAT_MODEL.md:13`). (DOCUMENTED UPSTREAM)
- Mechanism: no contract names a measure. The link ranks each function above its callees, functions in a cycle share a rank and give a size that falls, and each loop of a total function except a `for` needs a measure (in a partial function, only a loop under a leveled lock does) (`rattle/logic/statements/README.md:17`, `rattle/compiler/proving/derivation/README.md:39-41`). (DOCUMENTED UPSTREAM)
- Deadlock is defined on states: `main` is blocked and so is every other thread that has not ended (`Machine.antt:209-216`). The program theorem states the stronger `ThreadsReturn`: on a fair run that never halts, no thread stays unreturned forever (`Guarantee.antt:102-110`, `:129-132`). (VERIFIED)
- Mechanism: obligations with levels (after Leino, Müller and Smans), ghost signals for busy waiting, and shares of a `running` token for threads that may never end (`rattle/RELATED_WORK.md:109-112`, `rattle/logic/README.md:40-41`). In source this is a `Mutex<T, Leveled>` with numeric levels taken from highest to lowest (`rattle/docs/GUIDE.md:250`). (DOCUMENTED UPSTREAM)
- "Rattle only proves a program free of deadlocks if its `main` is `#[total]`, which means that it can't read or write" (`rattle/docs/GUIDE.md:250`). A plain `Mutex` needs no proofs but may deadlock. (DOCUMENTED UPSTREAM)
- For a program that is not proved total, nothing says that it is ever woken. "We know of no such bug, but one that we planted in the lock passed std's proofs" (`rattle/docs/THREAT_MODEL_DETAILS.md:256`). (DOCUMENTED UPSTREAM)
- A program that always runs out of memory meets any `ensures`, even as `#[total]` (`rattle/docs/THREAT_MODEL_DETAILS.md:27`, `rattle/logic/guarantees/README.md:34`). (DOCUMENTED UPSTREAM)
- Further limits are listed in `rattle/logic/README.md:137-158`: no total channel with several senders or receivers, no bounded timeouts, a server is "a partial loop round total calls" and nothing says that it answers its input or never deadlocks. (DOCUMENTED UPSTREAM)

### 9. Effects and panic freedom

- At the program level, a claim's `limit` is a predicate on operations. `DoesOnly` requires that every request in every reachable trace is allowed, that a panic is allowed if one happens, and that the heap's abort is allowed if it happens (`rattle/logic/guarantees/src/Limit.antt:45-54`). `KeepsWithin` states this for every decidable test that passes all that the limit allows (`Limit.antt:56-62`). (VERIFIED)
- The limit "says nothing of mappings, spawns or waits, nor of the calls that a runtime makes for those, at startup, or once `main` has returned" (`Limit.antt:6-7`). (VERIFIED)
- At the function level, a triple's `allows` is a predicate on the operation that also reads the arguments. A caller picks the operations that it lets the call do. `panics_only_if` is the `allows` that limits only panics (`rattle/logic/statements/README.md:9`). (DOCUMENTED UPSTREAM)
- Operations that need a triple's permission: panics, running out of heap, spawns, system calls, mapping, remapping and unmapping pages, waits and wakes. By default a triple permits them all (`rattle/logic/README.md:33`). (DOCUMENTED UPSTREAM)
- In source, a function with no mark "does no IO of its own". Only an `#[unconfined]` function may exit or do IO that no clause describes. A module's limit goes in `specs/Allows.antt` and `main` takes a `limited_to` (`rattle/docs/REFERENCE.md:130-137`, `rattle/docs/THREAT_MODEL_DETAILS.md:137`). (DOCUMENTED UPSTREAM)
- A crate states the system calls that it makes, and the link checks them against the host's table (`rattle/logic/README.md:30`). "The logic knows no system call by name, but for a panic's `report`". (DOCUMENTED UPSTREAM)
- Upstream's own open question: "each statement has its own mechanism. Can we unify these with an effect system in the surface language?" (`README.md:81`). (DOCUMENTED UPSTREAM)
- A limit goes by a call's name and numeric arguments. A ban on `write` leaves `writev` and `pwrite64`, so the allowed calls should be listed instead (`rattle/docs/THREAT_MODEL_DETAILS.md:25`). (DOCUMENTED UPSTREAM)
- Panic freedom: a panic is the abort `user_abort`, and `MayEndAs` allows it only if `claim.may_panic` (`Guarantee.antt:68`). There is no unwinding. A panic kills the process with `SIGILL` and a stack overflow with `SIGTRAP` (`rattle/docs/GUIDE.md:236`). (VERIFIED)
- Operators create proof obligations instead of run-time checks: no overflow for `+ - *`, nonzero divisor, shift in range, index in bounds, cast fits, no NaN from float arithmetic (`rattle/docs/GUIDE.md:197-211`). (DOCUMENTED UPSTREAM)

### 10. How proof obligations are generated and discharged

The pipeline, as documented:

1. The front end lowers source to MIR and the borrow checker accepts the body. Neither the borrow checker nor the proof generator is trusted, "since AnTT checks their output" (`rattle/docs/THREAT_MODEL.md:29`). (DOCUMENTED UPSTREAM)
2. `rattle/compiler/proving/derivation` chooses a derivation, a list of typing rules, from the borrow checker's answer. "Rules handle ownership, and authors handle values. A derivation never mentions a value or a clause" (`rattle/compiler/proving/derivation/README.md:3-7`). (DOCUMENTED UPSTREAM)
3. `rattle/compiler/proving/proof-terms` turns the derivation into goals (`NAME-needs`), what the author states (`NAME-given`) and the function's theorem (`NAME-lemma`) (`rattle/compiler/proving/proof-terms/README.md:3-16`). (DOCUMENTED UPSTREAM)
4. `rattle/logic/checker` "accepts the derivation by computing, which settles ownership". It is proved once from the lemmas of `rattle/logic/typing`, so a function's theorem is an ordinary triple that does not mention it (`rattle/compiler/proving/proof-terms/README.md:22`, `rattle/logic/checker/README.md:3`, `:97`). (DOCUMENTED UPSTREAM)
5. The author answers the remaining goals in `proofs/`. AnTT checks everything, and the build gives an executable only if the program's MIR meets `main`'s claim (`rattle/tests/programs/README.md:5`). (DOCUMENTED UPSTREAM)

What is automatic:

- Ownership, borrowing and lifetime reasoning for safe code. "Everything else that passes the borrow check has a derivation, found with no search. That is tested, and not proved" (`rattle/compiler/proving/derivation/README.md:203`). (DOCUMENTED UPSTREAM)
- Some goals never arise: unsigned division by a nonzero literal, a literal shift below the width, a literal index below a literal length, clauses that are `⊤` (`rattle/compiler/proving/derivation/README.md:46-50`). (DOCUMENTED UPSTREAM)
- Tactics, only on request. "No tactic runs unless `proofs/` asks for one." A crate may export `auto` as `default_tactic`. It calls `grind_qf` and then `grind` with a rule set. It "doesn't find a loop's invariant, unfold an `unfoldable` spec or prove an impl's law" (`rattle/compiler/proving/derivation/README.md:61`, `:68`, `:76`). (DOCUMENTED UPSTREAM)

What the author writes:

- Value goals, each a field of a record: operator goals such as `overflow_add-sum`, call preconditions, `returns`, loop goals `-init`, `-preserved`, `-smaller` (`rattle/compiler/proving/derivation/README.md:26-29`, `:44`, `:49`). (DOCUMENTED UPSTREAM)
- Invariants, measures and sizes (section 7). (DOCUMENTED UPSTREAM)
- A whole proof in the separation logic, as `f-by_hand`, for code that follows a raw pointer, enters a type that defines its own ownership, has a starred clause, or hits one of the unsupported cases (`rattle/compiler/proving/derivation/README.md:183-201`). The unsupported list spans 16 subsections, from bounds and closures to picks (`rattle/compiler/proving/proof-terms/README.md:104-372`). (DOCUMENTED UPSTREAM)
- "For some valid functions it generates a proof that doesn't check. Very large functions and crates can also exceed AnTT's step limit" (`rattle/docs/GUIDE.md:281`). (DOCUMENTED UPSTREAM)

Measured sizes of the proof corpus (`.antt` files, from the git index):

| Area | Under `proofs/` | Under `specs/` | Under `lemmas/` |
|---|---|---|---|
| `rattle/library` | 1,502 | 656 | 0 |
| `rattle/compiler` | 6,314 | 3,362 | 4,344 |
| `rattle/examples` | 331 | 190 | 64 |
| `rattle/tests` | 471 | 154 | 0 |

(VERIFIED)

- Handwritten whole-function proofs in the standard library: the pattern `-by_hand :` occurs 1,926 times in 306 `.antt` files under `rattle/library`. 581 of them are in `rattle/library/std/proofs/System/Linux/Wrappers.antt`. (VERIFIED)
- The share of library functions that are proved by generated proofs versus by hand cannot be read from the tree, because generated proofs are build outputs. (UNKNOWN)
- For the logic's own tests, "most proofs are by hand" (`rattle/logic/README.md:233`). (DOCUMENTED UPSTREAM)

### 11. What a real proof looks like

A handwritten proof, `rattle/tests/programs/operations`:

- The program writes a byte through one pointer and reads it through another, with `ensures { result ≡ 7 }` (`rattle/docs/BY_HAND.md:7-18`). (DOCUMENTED UPSTREAM)
- The proof is one definition, `main-by_hand : goals.main`. It enters the body with `implementing src.main`, then runs a script of 13 steps: `reserving`, `learn`, `storing`, `addressing`, `past_copies`, `assigning`, `past_copies`, `assigning`, `storing`, `past_copies`, `loading`, `releasing`, `returning`, and ends with `leaving`, whose `λ _. refl` shows that 7 is 7 (`rattle/tests/programs/operations/proofs/Lib.antt:34-52`). (VERIFIED)
- The steps come from the logic's libraries, for example `RattleSep.Statements.Accesses` and `RattleContracts.Steps` (`rattle/tests/programs/operations/proofs/Lib.antt:12-28`). (VERIFIED)
- The claim is pinned by `its_claim = refl` (`rattle/tests/programs/operations/proofs/Guarantee.antt:14-22`). (VERIFIED)

A generated proof with author-answered goals, `rattle/tests/programs/cat`:

- Source: three functions with IO clauses, under `#![never_panics]` (`rattle/tests/programs/cat/src/main.rt:6-50`). (VERIFIED)
- Specification: 51 lines that define `Copying`, `Behind`, `HasFailed`, `IsDone` and `Exits` over the list of completed system calls (`rattle/tests/programs/cat/specs/Lib.antt:17-51`). (VERIFIED)
- Proof: one record per function (`write_all-needs`, `copy-needs`, `main-needs`), one field per goal. The goals are answered with `omega`, `grind`, `cc`, `rw`, `subst`, case analysis by `elim`, and lemmas from `proofs/Events.antt` (`rattle/tests/programs/cat/proofs/Lib.antt:21-80`). (VERIFIED)
- The resulting claim has `total = none` and `detaches = true`, so nothing is claimed about progress (`rattle/tests/programs/cat/proofs/Guarantee.antt:19-27`). Upstream confirms that `cat` is not proved to make progress (`rattle/tests/programs/README.md:103`). (VERIFIED)
- The simplest documented case is one goal answered by `grind_qf` in each branch (`rattle/docs/GUIDE.md:149-158`). (DOCUMENTED UPSTREAM)

### 12. Memory safety and temporal safety

- Every run of a verified executable "has no undefined behavior, for any input and any thread schedule", given a correct trusted base (`rattle/docs/THREAT_MODEL.md:11`). The formal counterpart is `MayEndAs _ faulted _ = ⊥` (`Guarantee.antt:72`). (VERIFIED)
- `unsafe` blocks are verified with everything else (`rattle/README.md:8`). (DOCUMENTED UPSTREAM)
- "Undefined behavior here is MIR's, which has no aliasing rules and treats the heap as ordinary library code. So an access past the end of a heap allocation, a use after free or a double free is ruled out by the contracts of `core`, `alloc`, `heap`, `global` and `std`, and not by this list" (`rattle/docs/THREAT_MODEL_DETAILS.md:19`). Those contracts are part of the trusted base (`rattle/docs/THREAT_MODEL.md:23`). (DOCUMENTED UPSTREAM)
- The logic goes by who owns the bytes, "so a raw pointer to a freed block may be used again by whoever gets those bytes next. Nothing rules out a leak" (`rattle/logic/README.md:132`). (DOCUMENTED UPSTREAM)
- Sending uninitialized bytes to a system call is defined, "so no fault rules out that leak" (`rattle/logic/semantics/README.md:67`). (DOCUMENTED UPSTREAM)
- A build without proofs guarantees nothing, "and even safe code can corrupt memory" (`rattle/README.md:42`). (DOCUMENTED UPSTREAM)
- A library that builds may still have a false contract. Only a program's verdict checks everything that it links (`rattle/docs/THREAT_MODEL_DETAILS.md:266`). (DOCUMENTED UPSTREAM)

### 13. Side channels and constant time

- "We make no claims about time, memory usage or side channels" (`rattle/docs/THREAT_MODEL.md:17`). "Anything about side channels, such as timing" is under "What isn't claimed" (`rattle/docs/THREAT_MODEL_DETAILS.md:260`). (DOCUMENTED UPSTREAM)
- "We can prove termination but can't show liveness or security properties around timing or side channels" (`README.md:84`). (DOCUMENTED UPSTREAM)
- For machine code: "Nothing defines constant time yet" (`rattle/logic/assembly/README.md:77`). (DOCUMENTED UPSTREAM)
- A case-insensitive search for `constant[_-]?time`, `ConstantTime`, `side[_-]?channel` and `SideChannel` in `*.antt`, `*.rt` and `*.rs` under `rattle/` matched two files, `rattle/logic/contracts/tests/src/Threads/Servers/App.antt` and `Whole.antt`, where `side_channel` names a file permission in a test. No definition of constant time or of a secrecy property was found. (ABSENT)
- Old bytes are not secret: "a proved program can read what memory held for its last owner" (`rattle/docs/THREAT_MODEL_DETAILS.md:261`). (DOCUMENTED UPSTREAM)
- The backend is free to reorder, merge, split and drop memory accesses between synchronization points (`rattle/compiler/backend/refinement/function/README.md:8`), and its theorem preserves only system calls, their order and how runs end (`rattle/compiler/backend/refinement/README.md:7`). So the theorem itself gives no reason to expect that source-level constant-time discipline survives compilation. (DOCUMENTED UPSTREAM)

### 14. Proved versus assumed

Searches run over `rattle/logic` (all file types unless noted):

| Words | Matches | Examples |
|---|---|---|
| `axiom` (case-insensitive) | 8 in 4 files, none of them an axiom declaration | `rattle/logic/README.md:84` ("with no axiom"), `rattle/logic/foreign/src/Linking.antt:142-143` (a parameter named `Axioms`), `rattle/logic/foreign/src/Verified.antt:6`, `:8`, `:61` (comments) |
| `sorry`, `admit`, `admitted`, `Admitted`, `postulate` (whole words) | 0 | |
| `TODO`, `FIXME`, `XXX`, `HACK` (whole words) | 2 | `rattle/logic/contracts/src/Objects.antt:92`, `rattle/logic/generated/src/Linking.antt:128` |
| `trusted` (case-insensitive) | 49 matching lines in 42 files, 36 of those lines in 35 `.antt` files (the other 13 are in READMEs, `rattle/logic/generated/BUILD.bazel` and `rattle/logic/linux/generate.sh`) | 7 lines mark trusted definitions (section 1 and `rattle/logic/generated/src/Source.antt:4`), 28 lines mark `Proofs` modules as not trusted, 1 is a caveat in `Source.antt:7` |
| Proof holes in `.antt`: `{!`, a line that is only `?`, the word `hole` (whole word, case-sensitive) | 0 holes | 10 matches of the word "hole", all about memory ranges or type patterns. Case-insensitive, 29 lines match, the extra ones being an assertion variable named `Hole` in `rattle/logic/types/src/Builtin/Nested.antt` (`rattle/logic/sep/src/State/Allocating.antt:378`, `rattle/logic/descriptions/src/Variance.antt:4`) |

(VERIFIED for every row)

- These searches read the git index of `rattle/logic`, which holds the 37 symbolic links as link files, not their targets. The same searches over the 37 link targets under `rattle/third_party` found no `axiom`, `sorry`, `admit`, `postulate`, `{!`, `TODO`, `FIXME`, `XXX` or `HACK`. (VERIFIED)
- The words `assume`, `assumed` and `require` in the semantics are combinators of the `Result` monad (prune an impossible execution, or fault), not proof assumptions (`History.antt:14`, `:112`, `:136`). (VERIFIED)
- "AnTT checks the rest, with no axiom and with its native numbers and strings" (`rattle/logic/README.md:84`). "Our logic, standard library and compiler don't opt into any [axiom]" (`rattle/docs/THREAT_MODEL.md:49`). (DOCUMENTED UPSTREAM)
- A search for `axioms =` in the Bazel files under `rattle/` found uses only in rule definitions, in tests (`rattle/tests/prover/axioms`, `rattle/tests/ffi`, `rattle/tests/programs/assuming`, `rattle/tests/rules`) and for the foreign AnTT library that the compiler itself links (`rattle/compiler/cli/rattle/BUILD.bazel:14`, `rattle/compiler/proving/quote/tests/BUILD.bazel:29`, `rattle/compiler/proving/statements/tests/check/BUILD.bazel:43`). No library crate lists an axiom. (VERIFIED)
- The `rattle` compiler's own verdict is the weaker foreign-code one. It lists the contracts of AnTT's functions "as about 140 axioms" (`rattle/docs/THREAT_MODEL_DETAILS.md:52`). (DOCUMENTED UPSTREAM)
- A proof cannot use a hole, declare an axiom or use one that the build does not list, and no spec or exported clause can name anything in `proofs/` (`rattle/docs/THREAT_MODEL_DETAILS.md:91`). (DOCUMENTED UPSTREAM)

What is assumed instead (the trusted base), from `rattle/docs/THREAT_MODEL.md:19-29` and `rattle/docs/THREAT_MODEL_DETAILS.md:204-220`:

- AnTT's kernel, elaborator and cache, and the compiler's interface to them. "No person has read the kernel line by line." (DOCUMENTED UPSTREAM)
- The front end, including macros, constants and dialects. A bug there proves a different program. (DOCUMENTED UPSTREAM)
- The definitions: MIR's semantics, the program logic's definitions, the statements of the theorems including the backend's, and the standard library's contracts. (DOCUMENTED UPSTREAM)
- How the compiler reads a contract, and the prover's steps and command line. (DOCUMENTED UPSTREAM)
- The model of x86-64 and Linux, and the description of Linux's system calls. (DOCUMENTED UPSTREAM)
- The `rattle` executable itself, which is built with no verdict and links AnTT and musl, plus Bazel, its rules and caches. (DOCUMENTED UPSTREAM)
- With an `asm fn`: what `rattle/logic/assembly` says of each instruction and its bytes. With foreign code: every foreign contract, the linker, libc and everything else in the image. (DOCUMENTED UPSTREAM)

One claim rests on opacity instead of a theorem: the compiler's front end "panics only inside a call of AnTT", where `AnttMayPanic` "is true, but its definition is hidden from every proof" (`rattle/docs/THREAT_MODEL_DETAILS.md:50`). (DOCUMENTED UPSTREAM)

### 15. How the proofs connect to the x86 model

- `IsBuiltFrom limits config crates main bytes` has two fields. `meets`: for every claim in `Type 0`, `IsVerified` of the MIR implies `MeetsClaim` of the executable file built from `bytes`. `is_compiled`: if the program is closed, `IsCompiledFrom` holds (`rattle/compiler/backend/codegen/specs/Program.antt:78-88`). (VERIFIED)
- `IsCompiledFrom` is stated directly against the model's own definitions. `Executable.antt` imports `X86.Chip.Claim`, `X86.Isa`, `X86User.Linux.Kernel`, `X86User.Machine.Properties` (`Defined`, `Reachable`, `Run`, `Run-Fair`) and the model's system-call numbers (`rattle/compiler/backend/refinement/linux/specs/Executable.antt:35-69`). (VERIFIED)
- It maps each MIR operation to the Linux calls that may carry it out: mapping to `mmap` or `madvise`, waits and wakes to `futex` (or `sched_yield` for a timed wait), a spawn to `mmap`, `clone`, `munmap`, `exit`, and a named system call to the call of that name (`Executable.antt:99-114`). (VERIFIED)
- Meaning: "Every fair run of the executable corresponds to a fair run of its MIR, unless the process is killed. Each thread makes the same system calls (apart from the runtime's own for memory, threads, and waiting), requests and replies come in the same order, and both runs end the same way" (`rattle/compiler/backend/refinement/README.md:7`). (DOCUMENTED UPSTREAM)
- It applies only to programs whose MIR cannot fault, and not to programs with foreign code (`rattle/compiler/backend/refinement/README.md:9`). (DOCUMENTED UPSTREAM)
- Proof structure (`rattle/compiler/backend/refinement/DETAILS.md:125-135`): `instances` (MIR's machine where a call may run a specialized function), `function` (`Implements`, what a backend proves of one function), `threads` (if every function is implemented, so is the program, on a machine with store buffers), `model` (lemmas about the x86 and Linux model), `x86` (that machine follows the model's instructions), `assembly` (the small machine of an `asm fn`), `linux` (it follows the model's kernel too). "None of this is trusted, except `x86`'s `Subset`." (DOCUMENTED UPSTREAM)
- The per-function proof "never sees a store buffer, a view, Linux or a callee's code". It runs MIR and the code side by side on one thread, and the two memories agree where the thread synchronizes: at each call, atomic, fence, thread local and integer-to-pointer cast (`rattle/compiler/backend/refinement/function/README.md:7-10`). (DOCUMENTED UPSTREAM)
- The thread theorem is `ThreadsAreCorrect`: for every processor, host, source and start, if every region `IsLinked` and the source `IsSafe`, then the process `FollowsSource`. `IsLinked` requires that the target is `x86_64` (`rattle/compiler/backend/refinement/threads/src/Theorem.antt:25-53`). (VERIFIED)
- The model is mounted into the proofs as the libraries `X86` and `X86User`, with a lock file of SHA-256 hashes of the model's AnTT files (`rattle/compiler/backend/refinement/model/README.md:15`, `rattle/compiler/backend/refinement/model/source/model.lock`). (VERIFIED)
- The table of system calls is shared: `rattle/logic/linux/calls` is the table that the backend's theorem uses, `rattle/logic/linux/signatures` repeats it for crates, and the rows come from `rattle/logic/linux/table`, "which the build takes from the model of x86-64 and Linux" (`rattle/logic/README.md:213`). (DOCUMENTED UPSTREAM)
- Assumed, not proved: the model is right, its Lean twin is what is tested and "the two are taken to be equal" (`rattle/compiler/backend/refinement/DETAILS.md:40`). The step from two proved facts about new memory to the model's condition L20 is "an argument that isn't checked" (`DETAILS.md:39`). The vDSO's `clock_gettime` "isn't proved" (`DETAILS.md:46`). (DOCUMENTED UPSTREAM)
- "The theorem holds of what the compiler writes. That it writes anything is tested, and not proved" (`DETAILS.md:80`). (DOCUMENTED UPSTREAM)
- The executable may not use `rdtsc`, `rdrand` or change the float control register (`rattle/compiler/backend/refinement/x86/README.md:24`). (DOCUMENTED UPSTREAM)
- The `rattle` binary that a user runs is not itself covered. The backend's proof is of its source, the binary is built with no verdict, and upstream offers a recheck of the backend's proofs with AnTT alone (`rattle/docs/THREAT_MODEL_DETAILS.md:8`, `rattle/README.md:21`). (DOCUMENTED UPSTREAM)

## Limitations and known holes relevant to this subsystem

- Research preview, "not maintained and not accepting contributions", "not security audited", with known holes in both AnTT and Rattle (`README.md:3-6`, `:72`). (DOCUMENTED UPSTREAM)
- Vacuous satisfaction. A program that always runs out of stack, heap, table room or type depth meets any contract, and the backend's theorem allows a stack overflow at any call. "A verdict doesn't show that a program gets anywhere before it runs out of memory or stack" (`rattle/docs/THREAT_MODEL_DETAILS.md:21-27`). At O3 "some short programs overflow at a recursion depth of about 100" (`:23`). (DOCUMENTED UPSTREAM)
- There is no way to state or prove a program's stack requirements (`rattle/docs/THREAT_MODEL_DETAILS.md:21`). (DOCUMENTED UPSTREAM)
- The front end is trusted and has known silent miscompilations, for example a call that picks another method than expected (`rattle/docs/THREAT_MODEL_DETAILS.md:285-306`). A verdict is about the MIR that the front end produced. (DOCUMENTED UPSTREAM)
- Contracts can say less than they read. `Some LIMIT` in a pattern binds a new variable and matches any `Some`, a clause sees nothing inside a `Cell`, `Mutex` or atomic, and the list of such cases is long and declared incomplete (`rattle/docs/THREAT_MODEL_DETAILS.md:110-200`). (DOCUMENTED UPSTREAM)
- AnTT's cache has accepted false statements through stale files, and a contrived custom axiom has verified a false contract, including under Bazel (`rattle/docs/THREAT_MODEL.md:53-54`). (DOCUMENTED UPSTREAM)
- AnTT's kernel and elaborator are new, written by AI agents in December 2026 by AnTT's own report, with "at least five wrong answers from the kernel after it landed, at least four of them proofs of false", said to be fixed (`rattle/docs/THREAT_MODEL_DETAILS.md:385-386`). (DOCUMENTED UPSTREAM)
- A library's theorem alone is weak. It can be empty or false around `dyn`, closures, bounds that source meets and the logic does not, and unproved modules. Only a whole program's verdict closes those (`rattle/docs/THREAT_MODEL_DETAILS.md:266-273`). (DOCUMENTED UPSTREAM)
- Termination holds only on fair runs, any system call may hang, timed waits are assumed to expire, and real-time scheduling policies can starve a thread so that even a total program hangs (`rattle/compiler/backend/refinement/DETAILS.md:44`, `:60`). (DOCUMENTED UPSTREAM)
- The executable-level `ends` is weaker than the logic's termination claim: "It drops `threads_return`" (`rattle/compiler/backend/refinement/DETAILS.md:117`). (DOCUMENTED UPSTREAM)
- Machine assumptions that nothing checks at run time: no debugger, descriptors 0 to 2 open, no special file opened (such as the process's own memory in `/proc` or most devices), only certain signals, Linux 6.18 behavior, x86-64-v3 (`rattle/docs/THREAT_MODEL.md:33-41`). Opening `/proc/self/mem` loses even memory safety (`rattle/compiler/backend/refinement/DETAILS.md:62`). (DOCUMENTED UPSTREAM)
- The model "is known to miss some rare executions, and our theorems say nothing about those" (`rattle/docs/THREAT_MODEL.md:41`). (DOCUMENTED UPSTREAM)
- `SeqCst` is not proved sequentially consistent in the logic (`rattle/logic/README.md:211`), and there is no `Relaxed` (`Syntax.antt:143-144`). (VERIFIED for the second half)
- IO contracts: only one thread at a time can use the `io` clauses, and a claim about one session says nothing of the rest (`rattle/logic/README.md:122`). (DOCUMENTED UPSTREAM)
- Proof generation is incomplete, and generated proofs can fail to check or exceed AnTT's step limit (`rattle/docs/GUIDE.md:281`). (DOCUMENTED UPSTREAM)
- Testing record: AI agents attacked and audited nearly all of the tree except AnTT and the x86 model. Without foreign code "they found no verdict that is false of its MIR, and no miscompilation in a proved build's backend", but about 40 front-end bugs, about ten in foreign code support, and over a dozen more ways for a contract to mislead. "Some of those are still open" (`rattle/docs/THREAT_MODEL_DETAILS.md:392`). (DOCUMENTED UPSTREAM)

## Relevance to Aegis

What is usable today:

- Bounded parsers, serialization and state machines. These are functional properties of pure or memory-local code, which is what the logic states best: contracts over AnTT values, type and loop invariants, `#[total]`, `#[never_panics]`, and operator obligations for overflow, bounds and casts (`rattle/docs/GUIDE.md:197-211`, `rattle/docs/REFERENCE.md:128-135`). For the compiler's own `encoding` crate, the related-work list names EverParse and the idea taken from it, "an encoder and a decoder that are both proved against one reference parser" (`rattle/RELATED_WORK.md:3`, `:12-15`). That is a statement of design lineage, not a description of what the crate's proofs state, which this inventory did not read. (DOCUMENTED UPSTREAM)
- Memory safety and data race freedom of all Aegis code, including `unsafe`, on every schedule, provided the whole program gets a verdict and links no foreign code (sections 4 and 12). (DOCUMENTED UPSTREAM)
- Threads, atomics, locks and futex waits are in the semantics (`Operations.antt:37-47`, `:73`). Async functions have proof support (`rattle/logic/checker/README.md:38-46`). (VERIFIED for the first sentence)
- UDP and TCP at the system-call level. The shared table has rows for `sendto`, `recvfrom`, `epoll_pwait` and `timerfd_create` (`rattle/logic/linux/calls/src/Rows.antt:154`, `:184-186`, `:440`), and the Linux model accepts the socket families `AF_UNIX`, `AF_INET`, `AF_INET6`, `AF_NETLINK`, `AF_PACKET` and `AF_VSOCK` (`x86-model/x86-user/antt/X86User/Linux/External/Signature.antt:372-373`). Test programs use raw socket calls over the loopback (`rattle/tests/programs/README.md:28-30`). (VERIFIED)
- Clocks and randomness at the system-call level. Rows exist for `clock_gettime` and `getrandom` (`rattle/logic/linux/calls/src/Rows.antt:193-195`), and `/dev/random` and `/dev/urandom` are descriptor kinds that the model allows (`x86-model/x86-user/docs/CLAIM.md:234`). (VERIFIED)
- A limit on `main` can pin the set of system calls that the program's own code may request, which is a useful sandboxing statement for a network daemon (section 9). (VERIFIED)
- Functional correctness of hand-written machine code through `asm fn` has been done upstream for a non-cryptographic case: the zlib example's inline AVX-512 assembly "is proved" (`README.md:47`). (DOCUMENTED UPSTREAM) That this extends to cryptographic primitives is this inventory's inference, not an upstream statement, and `asm fn` has no AES, SHA or ADX instructions (`rattle/logic/assembly/README.md:71`). (DOCUMENTED UPSTREAM for the instruction limit)

What blocks it:

- No side-channel or constant-time notion anywhere (section 13). Secrecy of keys, constant-time comparison and zeroization cannot be stated, and uninitialized or stale bytes may legally reach a system call (`rattle/docs/THREAT_MODEL_DETAILS.md:261`). (DOCUMENTED UPSTREAM)
- `asm fn` has no AES, SHA or ADX instructions, no `push`, `pop` or integer division, and cannot be generic (`rattle/logic/assembly/README.md:64`, `:71`). (DOCUMENTED UPSTREAM)
- A program that does IO cannot be total, so a network daemon gets no termination, deadlock-freedom or liveness theorem. "No spec can claim that a server never deadlocks" (`rattle/logic/statements/README.md:51`, `rattle/docs/GUIDE.md:250`). (DOCUMENTED UPSTREAM)
- Contracts about IO describe which calls are made, in which order, not what the network or a file ends up holding, and the `io` clauses are single-threaded placeholders (`rattle/logic/README.md:122`, `rattle/compiler/backend/refinement/README.md:16`). (DOCUMENTED UPSTREAM)
- Clocks carry no meaning in proofs. "A sleep may end at any time, and a clock may give any bytes", nothing bounds time, and the vDSO clock path is assumed (`rattle/compiler/backend/refinement/DETAILS.md:86`, `:102`, `:46`). Monotonicity is therefore not available as a fact. (DOCUMENTED UPSTREAM)
- Signal-driven timers are excluded from the table (`alarm`, `setitimer`, `timer_create` and others, `rattle/logic/linux/calls/src/Calls.antt:558-560`), and signal handlers are not modeled. Timers must be `timerfd` or sleep based. (VERIFIED)
- Randomness has no specification. A call "may fill a buffer with any bytes" (`rattle/compiler/backend/refinement/DETAILS.md:96`), so unpredictability is an assumption outside the proofs, and `rdrand` is not allowed in executables (`rattle/compiler/backend/refinement/x86/README.md:24`). (DOCUMENTED UPSTREAM)
- `sendmmsg` and `recvmmsg` are excluded: "These make several requests, and MIR's calls make one" (`rattle/logic/linux/calls/src/Calls.antt:568-569`). `io_uring` does not appear in `rattle/logic/linux` (search for `io_uring_setup`, no file), and `os::linux` has no `mmap` or `io_uring` (`rattle/docs/GUIDE.md:278`). (VERIFIED)
- TUN devices. A search of the whole repository for `TUNSETIFF`, `IFF_TUN`, `/dev/net/tun` and `tuntap` in `*.antt`, `*.rt`, `*.rs`, `*.lean` and `*.md` found nothing. The table's `ioctl` commands are six (`tcgets`, `tiocgwinsz`, `fionread`, `tiocoutq`, `fionbio`, `ficlone`, in `rattle/logic/linux/calls/src/Calls.antt`). (ABSENT)
- More fundamentally for TUN: holding a descriptor of a kind outside a fixed list is an undefined act of the world in the Linux model (U1), and the list names no TUN device: its device entries are terminals, block devices and `/dev/null`, `zero`, `full`, `random`, `urandom` and `kmsg`, besides pipes, sockets of the allowed families, files and some `/proc` and `/sys` files (`x86-model/x86-user/docs/CLAIM.md:186`, `:230-235`). So a process with a TUN descriptor is outside every theorem, memory safety included. (DOCUMENTED UPSTREAM)
- Linking an existing C or Rust cryptography or networking library makes every foreign contract an axiom and removes the executable-level theorem (`rattle/docs/THREAT_MODEL.md:45`). (DOCUMENTED UPSTREAM)
- No bound on stack, memory or time, so denial-of-service resistance and "never aborts under load" cannot be proved (section 8 and the limitations above). (DOCUMENTED UPSTREAM)
- x86-64 Linux only, a trusted front end with known miscompilations, and a toolchain that upstream says should not be used for production (`rattle/README.md:25`, `README.md:72`). (DOCUMENTED UPSTREAM)

## Open questions (UNKNOWN items)

- Whether every proof in the tree checks at the baseline commit. Nothing was built or checked for this inventory. (UNKNOWN)
- The share of standard-library functions proved by generated proofs versus by hand. Generated proofs are build outputs and are not in the tree. (UNKNOWN)
- The exact content of the memory and provenance definitions in `Memory.antt` and of the assertion type in `Assertion.antt`. Both are links into `rattle/third_party` and were not read. (UNKNOWN)
- The exact statement and proof of the adequacy lemma (`IsAdequate`) and of the checker's soundness theorem (`Proofs/Soundness`). Only their declarations or mentions were located. (UNKNOWN)
- Whether the AnTT copy of the x86 and Linux model equals the tested Lean twin. Upstream assumes it. (UNKNOWN)
- How large the trusted definitions are in lines, and the exact file list of `//logic/generated:trusted_test` and `//bazel:stated_logic`. Not measured. (UNKNOWN)
- Whether a TUN-style character device could be added to the model's allowed descriptor kinds and to the `ioctl` table without touching the proofs of unrelated calls. Not investigated. (UNKNOWN)
- Whether the library's `Relaxed` ordering lowers to `acquire_release` in every case. Only the guide's sentence was read, not the lowering. (UNKNOWN)

## Review

- Date: 2026-12-20
- Reviewer: second reader, adversarial. Read-only: nothing was built, checked or executed. Every claim below was checked against the baseline commit's files (or `git show HEAD:` for link targets), by repo-relative path and line.
- Claims checked: 74
- Verdicts: CONFIRMED 60, WRONG 3, IMPRECISE 10, UNCHECKABLE 1

Corrections made in this file:

| Claim | Was | Now | Evidence |
|---|---|---|---|
| Number of libraries under `rattle/logic` (Summary 1, section 1) | 25 libraries | 24 libraries | `git ls-files rattle/logic`: 24 folders plus `README.md` |
| Files per library (section 1) | Counts presented as `.antt` counts (sum 2,147, not 2,021) | `.antt` counts (`contracts` 593 ... `routines` 4, sum 2,021), with the all-file counts kept and labelled as such | `git ls-files rattle/logic`, filtered on `.antt` |
| File counts per semantics sub-library (section 2) | `language` 57, `machine` 44, `denotation` 25, `ieee` 14, `trees` 12, `memory` 12, `integers` 7 as file counts | `.antt`: 53, 40, 21, 10, 8, 8, 5; the old figures are all tracked files | `git ls-files rattle/logic/semantics` |
| Trust headers (section 1) | Six libraries say "This library is trusted" | Five say that phrase; `descriptions` says "and is trusted"; `semantics` declares trust in its README | `rattle/logic/descriptions/src/Lib.antt:4-5`, the five `src/Lib.antt:4` |
| `IsCorrect` contents (Summary 3) | "every thread returns" unconditionally | Termination only if `total`; thread return only if `total` and not `detaches` | `rattle/logic/guarantees/src/Guarantee.antt:127-132` |
| Search for `trusted` (section 14) | 46 in 42 files, 36 in `.antt` | 49 matching lines in 42 files; 36 lines in 35 `.antt` files | `git grep -i -c trusted` over `rattle/logic` |
| Search for `hole` (section 14) | "10 matches of the word" (case unstated) | 10 case-sensitive; 29 lines case-insensitive, extras are a variable `Hole` | `rattle/logic/types/src/Builtin/Nested.antt:61-204` |
| Script of `main-by_hand` (section 11) | 10 steps, "one per MIR statement" | The 13 steps as written, repeats included; the per-statement claim dropped | `rattle/tests/programs/operations/proofs/Lib.antt:39-52` |
| Total code and IO (section 8) | "except to print a panic" cited to `REFERENCE.md:134` and `THREAT_MODEL.md:13` | That phrase cited to `THREAT_MODEL_DETAILS.md:17`; the foreign-function exception stays on `REFERENCE.md:134` | `rattle/docs/THREAT_MODEL_DETAILS.md:17`, `rattle/docs/REFERENCE.md:134` |
| Loop measures (section 8) | Each loop of a total function needs a measure | Each loop but a `for`; in partial code only loops under a leveled lock | `rattle/compiler/proving/derivation/README.md:39` |
| `encoding` crate (Relevance) | "described as an encoder and a decoder both proved against one reference parser" | A related-work entry naming EverParse and the idea taken; the crate's proofs were not read | `rattle/RELATED_WORK.md:3`, `:15` |
| Cryptography via `asm fn` (Relevance) | Crypto correctness expressible "as the zlib example shows" | zlib is non-cryptographic; extension to crypto marked as inference; no AES, SHA or ADX in `asm fn` | `README.md:47`, `rattle/logic/assembly/README.md:71` |
| Descriptor kinds for U1 (Relevance, TUN) | "no character device except" six named ones | The list also has terminals and block devices; still no TUN device | `x86-model/x86-user/docs/CLAIM.md:232-235` |
| Targets (inventory table) | "with one instance" | Parameter confirmed; number of `Target` values not counted (UNKNOWN) | `rattle/logic/semantics/README.md:10`; several local `Target` values under `rattle/compiler/backend` |

Added by this review: the section 14 searches were repeated over the 37 link targets under `rattle/third_party`, with no axiom, hole or TODO found (section 14).

Confirmed without change, among others: the 2,021 `.antt` total and the 707/359/955 split; the 37 links and their split; `Node.antt:28-32`; `Machine.antt:39-48`, `:57-64`, `:79-165`, `:209-216`; `History.antt` (all cited ranges); `Operations.antt:21`, `:37-47`, `:67-74`; `Syntax.antt:41-150` incl. `Ordering` at `:143-144`; `Guarantee.antt:32-49`, `:59-72`, `:102-139`; `Verified.antt:50-58`; `Limit.antt:6-7`, `:45-62`; `Fairness.antt:26-28`, `:76-100`; `Triple.antt:27-35`, `:48-50`; the `axiom`, `sorry` and `TODO` searches; the corpus table; 1,926 `-by_hand :` in 306 files with 581 in `Wrappers.antt`; `IsAdequate` and `AlwaysReturns` locations; both `its_claim` records; `Program.antt:78-88`; `Executable.antt:35-69`, `:99-114`; `threads/src/Theorem.antt:25-53`; `Buffers.antt:4`; SHA-256 in `model.lock` (algorithm stated in `rattle/logic/linux/table/model.bzl:49`, `:65`); socket families; syscall rows; excluded timers and `sendmmsg`; six `ioctl` commands; the TUN, `io_uring` and constant-time searches; and the cited lines of the root README, `THREAT_MODEL.md`, `THREAT_MODEL_DETAILS.md`, `rattle/logic/README.md`, `rattle/logic/semantics/README.md`, `refinement/DETAILS.md`, `GUIDE.md`, `REFERENCE.md`, `BY_HAND.md`, `RELATED_WORK.md` and the proving, checker, statements, guarantees, typecheck, assembly, foreign, routines and refinement READMEs that the table and sections cite.

Not reviewed:

- Any proof. Whether the tree checks at the baseline is still UNKNOWN; this review only read statements, comments and docs.
- The content of the linked trusted definitions (`Memory.antt`, `Assertion.antt` and the other link targets), beyond the keyword searches above.
- Several DOCUMENTED UPSTREAM bullets were not re-read word by word: parts of sections 6, 7, 9 and 10 (for example `rattle/compiler/proving/proof-terms/README.md:3-16`, `rattle/docs/REFERENCE.md:383-395` beyond its heading), the ranges `rattle/docs/THREAT_MODEL_DETAILS.md:110-200`, `:204-220` and `:285-306` beyond their first and last lines, and the "Open questions" section.
- The x86 and Linux model (`x86-model/`) beyond the lines cited here.
