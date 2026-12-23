# Upstream defects looked for in the fork

Written on 2026-12-21. [Note 03](03-upstream-tracker.md) listed 34 items of the upstream tracker that report a defect of its first four kinds. This note looks for each of them in the fork's tree: first the 12 of the kind `soundness`, the ones that say something false is accepted or an obligation is skipped, then the 22 of the kinds `miscompilation`, `memory-or-concurrency` and `security-boundary`.

Labels are those of the [charter](../PROJECT_CHARTER.md#how-facts-are-labelled). Item numbers are those of the upstream tracker.

Later the same day, the tests that four of the items give ran in continuous integration on a copy of the base's sources. [Four items tested](#four-items-tested) says what each did.

On 2026-12-22 the fork took the correction of item 1440, with a change of its own ([0006](../DECISIONS/0006-upstream-corrections.md)), and [the correction of item 1440](#the-correction-of-item-1440) says what was measured. What this note says of the fork's code is as it was on 2026-12-21, when that code was the base's, except where a line gives another date.

## What was read

| Source | How | When |
|---|---|---|
| The 12 items of kind `soundness` | Title, body and comments, from the copy of the tracker that note 03 was read from | Listed on 2026-12-21, read on 2026-12-21 |
| The 22 items of the other three kinds | Title and body from the same copy; for upstream pull requests 235 and 238, whose bodies are empty, the list of their files | Listed on 2026-12-21, read on 2026-12-21 |
| Upstream pull requests 174 and 1440 | Their diffs, from the forge | 2026-12-21 |
| The tests of items 193 and 376 and of pull requests 174 and 1440 | Run by the workflow `upstream-tests` on a copy of the base's sources, in [run 50800908227](https://github.com/cfigueiroa/guizo/actions/runs/50800908227) | 2026-12-21 |
| Upstream pull request 370 | Its body only: the forge refuses to give its diff, which touches 410 files | 2026-12-21 |
| The fork's tree | `main` at `64cec75e2` | 2026-12-21 |
| Upstream's own documents, as the fork carries them | `antt/docs/soundness-record.md`, `antt/docs/overview.md`, `rattle/docs/THREAT_MODEL.md` and `rattle/docs/THREAT_MODEL_DETAILS.md` | 2026-12-21 |

For the two tables below nothing was built and no test was run. VERIFIED in them means that the code or the document was read at the line given. It does not mean that the defect was reproduced: the four items that were tested afterwards say so in their label.

## The fork has the base's code

- `git diff 3237c1496 64cec75e2 -- antt rattle` prints nothing: at `64cec75e2`, on 2026-12-21, the checker, the compiler, the library and the examples of the fork were the bytes of the upstream base. MEASURED.
- Upstream's `main` was still at `3237c1496` on 2026-12-21 (`git ls-remote`). No upstream fix of these items has been merged: pull requests 174 and 1440 were open when the tracker was listed, and 370 was closed 54 seconds after it was opened, unmerged. VERIFIED on the forge.

So whatever the base has, the fork had on that day, and the question for each item is whether the base has it.

## The 12 items

Most to least specific: first the items that name a line of code, then those that restate upstream's documents, then the one that names nothing.

| Item | What it says | What the fork has | Where | Label |
|---|---|---|---|---|
| [174](https://github.com/anthropics/rattle/pull/174), pull | The proved kernel's grammar keeps counts in `u32` with unchecked casts, and `PerItem::set` adds 1 with no check. A crafted file past 4 GiB can wrap a count and skip the class check of its far variables. | The unchecked cast and the unchecked add, and the other casts that the pull request replaces. Upstream's record lists the wrapping count as open, for a file of 4 GiB, with nothing false following from it. | `antt/kernels/proved/src/grammar.rs:48`, `:51`, `:552`, `:599`, `:740`, `:820`; `antt/docs/soundness-record.md:91` | VERIFIED, DOCUMENTED UPSTREAM. Its test: MEASURED, it cannot fail on the base ([below](#four-items-tested)) |
| [193](https://github.com/anthropics/rattle/issues/193), issue | `binds_elsewhere` numbers the binders of each λ from 0, so a λ that is another's body starts the count again. A condition that puts a parameter's name at another parameter's place behind a nested λ is not refused, and one with every name in its place can be. | `lambda_binders` numbers the binders of each `Expr::Lam` by themselves, with an `enumerate()` for each λ. The compiler asks it about the place of each parameter, of `result` and of each field. | `rattle/compiler/antt-facade/src/product.rs:103-119`; callers at `rattle/compiler/proving/descriptions/src/clauses.rt:614`, `:619` and `rattle/compiler/proving/descriptions/src/data.rt:676` | VERIFIED for the cause. The four answers that the item shows: MEASURED, the same ([below](#four-items-tested)) |
| [376](https://github.com/anthropics/rattle/issues/376), issue | `has_dollar_pattern` looks for a macro's `$name` only on the left of `elim` cases. A tuple or record pattern of a `let`, a λ or a `do` binds the name afresh and drops the macro's argument from the contract. | The quick test needs a `↦` in the text, and `patterns_in` collects only the left sides of `Item::Elim`. | `rattle/compiler/antt-facade/src/positions.rs:63-66`, `:178-191` | VERIFIED for the cause. The item's four terms: MEASURED, the answers that the item shows ([below](#four-items-tested)) |
| [1440](https://github.com/anthropics/rattle/pull/1440), pull | `prelude_over` throws away the error of removing a step's old parts. A check can then go on and write new files beside stale ones, and a check above can accept over the mix: C125 of upstream's record. | On the base the error is dropped: `let _ = below::remove_the_parts(&cache.dir);`. Since 2026-12-22 the fork refuses the check ([below](#the-correction-of-item-1440)). Upstream's record lists C125 as a false statement accepted, open. | `antt/crates/antt-elab/src/session/prelude.rs:149`, line 147 in the base; `antt/docs/soundness-record.md:25`, `:422` | VERIFIED, DOCUMENTED UPSTREAM. Its tests: MEASURED, the check is not refused on the base ([below](#four-items-tested)) |
| [24](https://github.com/anthropics/rattle/issues/24), issue | A contract can be weaker than it reads: a constant's name in a pattern binds a variable, so `Some LIMIT` matches any `Some`. It also asks for tools that show and test what a contract means. | In a pattern, every name that is not a constructor's head binds a new variable. Upstream's threat model lists this among the contracts that the compiler accepts with no warning. The tools are requests, not defects. | `antt/crates/antt-elab/src/scope/expr.rs:1152-1158`; `rattle/docs/THREAT_MODEL_DETAILS.md:112-114` | VERIFIED, DOCUMENTED UPSTREAM |
| [227](https://github.com/anthropics/rattle/issues/227), issue | The same, with the code quoted: names in a pattern become bindings, and the warning is not shown. | The same code. The threat model says that AnTT's warning is not shown for a misspelled constructor in a clause or in `specs/`. Where the warning is dropped was not looked for. | `antt/crates/antt-elab/src/scope/expr.rs:1152-1158`; `rattle/docs/THREAT_MODEL_DETAILS.md:114` | VERIFIED for the binding. DOCUMENTED UPSTREAM for the warning |
| [294](https://github.com/anthropics/rattle/issues/294), issue | A literal with a suffix, such as `1u8`, or `n+1` written without spaces, binds a variable that matches anything in a pattern. | The same code. The threat model lists `Some 1u8`, `Some -1`, `Some 'a'`, `x∷[]` and `n+1`. | `antt/crates/antt-elab/src/scope/expr.rs:1152-1158`; `rattle/docs/THREAT_MODEL_DETAILS.md:116-117` | VERIFIED, DOCUMENTED UPSTREAM |
| [1505](https://github.com/anthropics/rattle/issues/1505), issue | The contract of `equal_bytes` in the zlib example does not say that the count is the largest, so 0 always meets it. | The contract states `result < 8` and that the first `result` bytes are equal, and nothing says that the next byte differs. Its one caller adds the count to a length. Whether the looseness is meant is not said. It is a weak contract in an example, not a fault of the checker. | `rattle/examples/zlib/bytes/src/lib.rt:88-94`, `:170` | VERIFIED for the contract. UNKNOWN whether it is meant |
| [195](https://github.com/anthropics/rattle/issues/195), issue | Among other complaints, repeats from upstream's documents that a stale cache can verify a false statement. | Upstream's threat model says that AnTT has accepted false statements because of stale files, and that upstream used one such fault to verify a false contract. Its record lists cache faults of kind F that are still open. | `rattle/docs/THREAT_MODEL.md:53`; `antt/docs/soundness-record.md:344` (C46), `:402` (C104), `:422` (C125) | DOCUMENTED UPSTREAM |
| [221](https://github.com/anthropics/rattle/issues/221), issue | The proof of the proved kernel is not published, and upstream's record counts 591 wrong acceptances, 31 of them of false statements, 8 open at release. | The fork's copies of the documents say the same: the theorem in Lean about the proved kernel is not published, 591 wrong yeses are known since 31 August, and eight rows of kind F are open. | `antt/docs/overview.md:12`, `:75`; `antt/docs/soundness-record.md:16` | DOCUMENTED UPSTREAM |
| [370](https://github.com/anthropics/rattle/pull/370), pull | A hardening of 410 files: it fixes E291, adds tests for C93, C116, E280 and C125, makes misleading patterns an error and stops verdict runs from using the cache by default. | None of it: the pull request was not merged. The rows it names stand open in the fork's copy of the record, as upstream has them. C125 is corrected in the fork since 2026-12-22. | `antt/docs/soundness-record.md:391` (C93), `:414` (C116), `:422` (C125), `:715` (E280), `:726` (E291) | VERIFIED that it is absent. What it fixes is its author's claim |
| [75](https://github.com/anthropics/rattle/issues/75), issue | The framework does not guarantee soundness. | Nothing to look for: the item names no input, file or rule. | | UNKNOWN |

## The 22 items of the other three kinds

Eight of them are upstream pull requests that fix a defect reported by another item here. None was merged upstream, so none is in the fork, and the row says only that. VERIFIED by the sameness of the trees above.

### `miscompilation`: a valid program gets the wrong behaviour

| Item | What it says | What the fork has | Where | Label |
|---|---|---|---|---|
| [88](https://github.com/anthropics/rattle/issues/88), issue | The interpreter of constant evaluation never registers the addresses of a lazy static, so an allocation can overlap a live static, and a cast from an exposed address can resolve to the wrong block. | `fill_static` keeps a static's block with no entry in `by_address`. Only `allocate` makes such an entry, and `overlapping` and `find_exposed` look only there. | `rattle/compiler/interpreter/src/machine/memory.rt:184`, `:238`, `:297`, `:396` | VERIFIED for the cause |
| [235](https://github.com/anthropics/rattle/pull/235), pull | Titled as the fix of 88, with an empty body. | Absent. Its 267 files include workflow scripts that the base does not have, so it is more than one fix. | | VERIFIED that it is absent |
| [250](https://github.com/anthropics/rattle/issues/250), issue | stage0 compiles a call of `core::mem::discriminant` as an ordinary call, and the body of that function in `core` is `abort()`, so a program built by stage0 that calls it dies with status 132. | stage0's elaboration of calls has no case for it (the word does not occur in the file), and the body in `core` is `abort()`. | `rattle/reference/src/Elaboration/Calls.antt`; `rattle/library/core/src/mem/discriminant.rt:15-20` | VERIFIED for the cause. Which programs of the fork it touches was not looked for |
| [328](https://github.com/anthropics/rattle/pull/328), pull | The fix of 250. | Absent. | | VERIFIED that it is absent |
| [281](https://github.com/anthropics/rattle/issues/281), issue | The specialiser inlines `core`'s narrow-width functions without the `movzwl` that narrows their operands, so `u16` `max`, `min`, `midpoint` and `abs_diff` give wrong answers at the default level of optimisation, in code without proofs. | The item shows the machine code, not the place in the compiler, and the place was not found here. | | HYPOTHESIS |
| [340](https://github.com/anthropics/rattle/pull/340), pull | Adds a regression test for 281. | Absent. | | VERIFIED that it is absent |

### `memory-or-concurrency`

| Item | What it says | What the fork has | Where | Label |
|---|---|---|---|---|
| [9](https://github.com/anthropics/rattle/issues/9), issue | In the fork path of the runner, the parent's timer state leaks into the child runner, `shared->signal` is a plain field written while another thread reads it, and the runner forks inside a process with threads. | `timers.c` keeps `count` and `withdrawn` as statics that nothing resets in a forked runner, and `signal` is a plain `int`, written at one place and read at another. | `x86-model/x86-run/timers.c:17-18`; `x86-model/x86-run/host.c:55`, `:82`, `:480` | VERIFIED for the first two causes. The third was not looked at |
| [102](https://github.com/anthropics/rattle/pull/102), pull | The fix of the first two points of 9. | Absent: the function it adds, `forget_timers`, does not exist in the fork. | | VERIFIED that it is absent |
| [238](https://github.com/anthropics/rattle/pull/238), pull | Titled as a fix of concurrency in the host, with an empty body. | Absent. Its 268 files include workflow scripts that the base does not have, and nothing in the item says which defect it fixes. | | UNKNOWN |
| [363](https://github.com/anthropics/rattle/pull/363), pull | When `pidfd_open` fails for a child that died early, `ended(-1)` reports the child alive, so waits never end and a signal can reach a reused process number. | `ended` polls the descriptor with no check for -1, and the descriptor of a new child is taken with no check. | `x86-model/x86-run/host.c:347`, `:369` | VERIFIED for the cause |

### `security-boundary`: a boundary meant to hold does not

| Item | What it says | What the fork has | Where | Label |
|---|---|---|---|---|
| [149](https://github.com/anthropics/rattle/issues/149), issue | AnTT's lock file pins `serde_json` 1.0.151, which has three published RUSTSEC advisories. The item finds them unreachable with the features in use. | The same version. | `antt/Cargo.lock:375-376` | VERIFIED for the version. The advisories and their reach are the item's claim, not checked here |
| [153](https://github.com/anthropics/rattle/pull/153), pull | The fix of 149: `serde_json` 1.0.157. | Absent. | | VERIFIED that it is absent |
| [1375](https://github.com/anthropics/rattle/issues/1375), issue | A joke whose table repeats the claim of 149. | As 149. | | As 149 |
| [151](https://github.com/anthropics/rattle/issues/151), issue | The host scripts of two x86 examples kill a process number that the guest wrote, and hand file names that the guest made to `mv`. | Both lines, as the item quotes them. | `x86-model/x86-examples/nginx/run.sh:18-19`; `x86-model/x86-examples/doom/run.sh:51` | VERIFIED |
| [211](https://github.com/anthropics/rattle/pull/211), pull | The fix of 151. | Absent. | | VERIFIED that it is absent |
| [152](https://github.com/anthropics/rattle/issues/152), issue | `TIOCSTI` is missing from the ioctls that the runner bars, and the stand-in never calls `setsid()`, so a guest could push keystrokes into the user's shell where the kernel allows `TIOCSTI`. | `TIOCSTI` is not in `barred[]`, and the runner's C code calls no `setsid()`. | `x86-model/x86-run/confine.c:400-402` | VERIFIED for the cause. Pull request 274 says that no guest can reach it today, because the model covers no `TIOCSTI`: its author's claim |
| [274](https://github.com/anthropics/rattle/pull/274), pull | Adds `TIOCSTI` to the list. | Absent. | | VERIFIED that it is absent |
| [301](https://github.com/anthropics/rattle/pull/301), pull | A guest can forge the internal signal code `AIMED` (-8) through `rt_sigqueueinfo` or `rt_tgsigqueueinfo`. | `aim` copies the guest's signal information over its own, code included, and `rt_sigqueueinfo` passes after the checks of `SIGSTOP` and of `stranger` alone. | `x86-model/x86-run/confine.h:37`; `x86-model/x86-run/confine.c:470-475`, `:663-664`, `:670` | VERIFIED for the cause |
| [364](https://github.com/anthropics/rattle/pull/364), pull | `stays`, which enforces the confinement of the network on `sendmsg`, walks the guest's control messages with the C library's `CMSG_NXTHDR`, which glibc 2.35 and older and musl do not guard against overflow. | The walk uses `CMSG_FIRSTHDR` and `CMSG_NXTHDR`. | `x86-model/x86-run/confine.c:507-509` | VERIFIED for the cause. The effect depends on the host's C library: the item's claim |
| [223](https://github.com/anthropics/rattle/issues/223), issue | A project file's `"name"`, or a key of its `"mounts"`, with control characters reaches the terminal as it is in a refusal, also from a dependency's project file. | `check_segment` puts the name into its messages as it is, though the same file has `written_out`, which writes such characters out. | `antt/crates/antt-elab/src/project.rs:154-166`, `:201` | VERIFIED for the cause |
| [241](https://github.com/anthropics/rattle/pull/241), pull | The fix of 223. | Absent. | | VERIFIED that it is absent |
| [1517](https://github.com/anthropics/rattle/issues/1517), issue | A module that is a symbolic link to any file makes `antt check` and `antt report` quote the start of that file, private keys included. | The parser quotes the start of a text that is neither a signature nor a definition, and upstream's page on packaging says how a link is taken as a module. The road from a link to the quote was not followed here. | `antt/crates/antt-elab/src/parse.rs:1652-1654`; `antt/docs/packaging.md:366` | VERIFIED for the quote. The rest is the item's claim |

## Four items tested

The workflow `upstream-tests` ([its file](../../../.github/workflows/upstream-tests.yml), [its script](../../ci/upstream-tests.sh)) takes the folders `antt` and `rattle/compiler/antt-facade` out of the commit into a temporary folder, applies a test or a pull request to that copy, and runs Cargo there with the toolchain that `antt/rust-toolchain.toml` pins. No file of the fork's tree changes. Upstream builds the facade with Bazel alone, so the script gives the copy a `Cargo.toml` for it as a member of AnTT's workspace, which adds 12 lines to the copy's `Cargo.lock` and changes none of the others.

[Run 50800908227](https://github.com/cfigueiroa/guizo/actions/runs/50800908227), on 2026-12-21, ran the three cases below on free hosted machines of the image `ubuntu-24.04`, with `rustc 1.99.0-nightly (d453bdd8f 2026-08-14)`. The commit it checked out was the forge's trial merge of the branch, `42a49c5de`, and in each case the copied trees were those of the base: `antt` is the tree `622e065c0` and the facade the tree `f8350bf6a`, as at the tag `rattle-base-3237c149`. Each pull request was fetched by its commit and checked by its patch id before it was applied. The raw record is [measurements/upstream-tests-run-50800908227.json](../../measurements/upstream-tests-run-50800908227.json).

| Item | What ran | What it did | Label |
|---|---|---|---|
| 193 | The item's four calls of `antt_facade::binds_elsewhere`, by a probe of the fork that prints each answer and asserts nothing ([probe_193.rs](https://github.com/cfigueiroa/guizo/blob/4fa7d2f6ed36c2640a4b620ce25e922f60c7b25e/guizo/ci/upstream-tests/probe_193.rs)) | `true`, `false`, `false`, `true`: the answers that the item shows. The item says they should be `true`, `true`, `false`, `false`, because AnTT reads `λ a. λ b. t` as `λ a b. t`. The same binder at the same place gets two answers, by how the λ is spelled. | MEASURED |
| 376 | The four terms of the item's table, each checked by the facade with `$n` bound to 1 around it, as a macro's argument is, by a probe laid after the facade's own `tests/terms.rs` ([probe_376.rs](https://github.com/cfigueiroa/guizo/blob/4fa7d2f6ed36c2640a4b620ce25e922f60c7b25e/guizo/ci/upstream-tests/probe_376.rs)) | The `elim` case is refused: "a `$name` would match anything in a pattern; compare with it instead". The tuple pattern of a `let` and that of a λ are accepted, and so is the plain `let`. That is the item's column of what happens. The item expects the two tuple patterns to be refused. | MEASURED |
| 174 | The tests of the crate `antt-proved`, three times: on the base, with only the test that the pull request adds, and with the whole pull request | On the base, 21 tests pass. The test alone does not compile: it calls `fit_u32`, `list_u32`, `value_u32` and `count_u32`, which the pull request adds (14 errors E0425). With the whole pull request, 22 pass, the new one among them. The test checks the new conversions at their bounds, and its comment says why: reaching them through the kernel would need a frame of over 4 GiB or 2^31 distinct values. So it cannot fail on the base, and the wrap that the pull request guards against was not reproduced. | MEASURED |
| 1440 | The tests of two modules of `antt-elab`, `session::below` and `tests::carried::linked`, twice: with only the two tests that the pull request adds, and with the whole pull request | With the tests alone, 8 pass and both new ones fail. The end-to-end one puts a plain file where a step keeps its old parts, which then cannot be removed, and checks the step again: on the base the check is not refused, and it ends without an error (line 237 of the copy's `linked.rs`). The other expects `remove_the_parts` to answer that nothing is left for a cache that lies under a plain file, and the base answers an error (line 1242 of the copy's `below.rs`): that is the pull request's second change, which keeps the tests of an unwritable cache passing once the error is no longer dropped. With the whole pull request, all 10 pass. | MEASURED |

What the tests do not show:

- Whether any of the four reaches a contract or a proof of a real program: the tests call the facade's functions and the crates' internals, not Rattle's driver.
- For 1440, whether the check that goes on accepts anything false: the test asserts only the refusal.
- For 174, any effect of the wrap.
- What the patch that item 376 carries and the fix that item 193 suggests in words would do: neither was applied in that run. Corrections of both were run later ([376](#the-correction-of-item-376), [193](#the-correction-of-item-193)).
- Whether the answers hold elsewhere: this is one run. The workflow runs again on every change to `antt`, to the facade or to its own files, and prints the answers in its summary, and since 2026-12-22 it compares them with a record ([TESTING.md](../TESTING.md#what-runs-when-antt-or-the-facade-changes)).

## The correction of item 1440

On 2026-12-22 the fork took the code and the two tests of pull request 1440, by Yassir-aykhlf, under [0006](../DECISIONS/0006-upstream-corrections.md). The error of removing the old parts is no longer dropped: the check is refused, and the message names the folder and the system's reason (`antt/crates/antt-elab/src/session/prelude.rs:149`). The function that removes them, `remove_the_parts`, also answers that nothing is left for a cache that lies under a plain file (`antt/crates/antt-elab/src/session/below.rs:740`).

The fork changed one thing in that function. It takes the folder of parts, `carried`, out of the cache directory by a rename to a longer name beside it, and then deletes it. As its author wrote it, an error of the rename is an error of the function unless it says that the folder is not there or that the cache lies under a plain file. But a rename can fail before the system looks for the folder, and then its error says nothing about old parts. A script renamed such a folder in four kinds of place, on Linux 6.18:

| The cache directory | No folder of parts in it | A folder of parts in it |
|---|---|---|
| Has the permissions 0555 | `ENOENT` | `EACCES` |
| Is on a mount that is read-only | `EROFS` | `EROFS` |
| Does not exist, on a mount that is read-only | `ENOENT` | |
| Has a path of 4,080 bytes, so that the folder's name fits and the longer one does not | `ENAMETOOLONG` | `ENAMETOOLONG` |

MEASURED once, at the level of the system call; the script is not in the repository. In the second and the fourth place the author's version answers an error with no old parts there. Every check that has a cache directory calls the function before it writes, not only the steps that leave parts (`antt/crates/antt-elab/src/session/checks.rs:1645`, `antt/crates/antt-elab/src/session/checks.rs:2257`, `antt/crates/antt-elab/src/session/entry.rs:1166`), so each of them would be refused there. VERIFIED in the code, not by a whole check. Upstream's manual says otherwise: "A directory that cannot be written (read-only, full, a file in the way) changes no verdict and no exit code" (`antt/docs/packaging.md:807`), and a path that comes near 4,096 bytes "is reported like any failed write" (`antt/docs/packaging.md:785`).

So in the fork an error of the rename counts only where old parts may be left. When the rename fails, the function looks for the folder itself, and if the folder is not there it answers that nothing is left. A path too long for the folder's own name counts as not there. Nothing new can come to lie beside old parts in such a place, because every file of the cache is first written under a longer name (`antt/crates/antt-elab/src/atomic_write.rs:11`). VERIFIED in the code.

[Run 51037008601](https://github.com/cfigueiroa/guizo/actions/runs/51037008601), on 2026-12-22, ran the tests of the same two modules three times:

| The copy | What its tests did |
|---|---|
| The tree as it is | All 11 pass. |
| The tree with the correction taken out and its tests kept | 8 pass and 3 fail: the two of the pull request and the fork's own. |
| The tree with the correction as its author wrote it | 10 pass and 1 fails: the fork's own, `a_rename_that_never_looked_is_an_error_only_over_old_parts`, which uses a path of 4,080 bytes. |

MEASURED. The raw record is [measurements/upstream-tests-run-51037008601.json](../../measurements/upstream-tests-run-51037008601.json). The job of this case ended as failed, as it should: it compared what the tests did with the record of the base, which has neither the new test nor the third copy. The jobs of the other two cases did what that record says, and passed.

What this leaves open:

- No whole check ran over a cache on a read-only mount, before or after the fork's change.
- A cache that cannot be written and holds a step's parts serves no check any more: each one is refused, by the author's version and by the fork's. The correction asks for that.
- A check is also refused where the system cannot look for the folder: a directory that may not be searched, a loop of links, a fault of the disk. That is the safe side.
- Where the folder was renamed but not deleted, that one check is refused, and the next finds no old parts and goes on. The author's version does the same.
- One call still drops the error (`antt/crates/antt-elab/src/session/checks.rs:1959`): a check that is refused at its end takes back the parts that it has just written, and they can stay. The next check over that directory meets them and is refused if it cannot remove them. Whether a check above can read them before that is UNKNOWN.
- The other 6,371 tests of the library of `antt-elab` did not run.

## The correction of item 376

The fork took a correction of item 376 under [0006](../DECISIONS/0006-upstream-corrections.md). The report, with a patch, is by CorsenAI. The code and the test are [a commit of the fork of lephus](https://github.com/lephus/rattle/commit/477dbffa4d4d03b9062b3dd8aa5c7e4d5d19f9a3), taken as their author wrote them, with a note at the top of each file that says that the fork changed it. The report's patch does the same. That commit was preferred because its test covers more: records' patterns, patterns inside patterns, and `do`.

`has_dollar_pattern` now also reads the parts of a tuple's or a record's pattern in a `let`, a λ or a `do` (`rattle/compiler/antt-facade/src/positions.rs:70`). A `$name` in one of them is refused with the message that the `elim` case already had: "a `$name` would match anything in a pattern; compare with it instead". A binder that is only a name, as in `let $n : ℕ = 2 in $n`, is no pattern and is accepted as before: there the reader sees the name hidden.

[Run 51228996437](https://github.com/cfigueiroa/guizo/actions/runs/51228996437) ran the facade's file of tests `terms` twice:

| The copy | What its tests did |
|---|---|
| The tree as it is | All 17 pass. |
| The tree with `positions.rs` of the base and the tests kept | 16 pass and 1 fails: `a_macros_variable_is_refused_where_a_value_is_taken_apart`, at the first of the nine terms that it wants refused. |

MEASURED, one run. The raw record is [measurements/upstream-tests-run-51228996437.json](../../measurements/upstream-tests-run-51228996437.json). The job of this case ended as failed, as it should: it compared what the tests did with the record of before the correction, which has neither of the two and has the four answers of the probe of item 376, taken out since. The jobs of the other two cases did what that record says, and passed.

What this leaves open:

- [Run 51238764848](https://github.com/cfigueiroa/guizo/actions/runs/51238764848) has since built a compiler with this correction, whose stages 4 and 5 came out equal ([record](../../measurements/compiler-correction-run-51238764848.json)), but no contract was written that the base accepts and the fork refuses. The effect on a contract is the report's claim.
- That compiler built the contracts of seven crates of the library and of five of the compiler, and refused none. Whether a contract of the rest of the repository has a macro's variable in such a pattern is UNKNOWN. A build of the whole library with that compiler would tell.
- The facade's other files of tests did not run with the correction.

## The correction of item 193

The fork took a correction of item 193 under [0006](../DECISIONS/0006-upstream-corrections.md). The report, by Aditya-PS-05, gives it in words: go on counting when a λ is the body of another. The code is [a commit of the fork of Abhishekxdg](https://github.com/Abhishekxdg/rattle/commit/aecf08e553f3187bfdb7e59646d06cbf40b303f0), without its change to a comment in `rattle/compiler/antt/src/product.rt`. The tests are that commit's and eight assertions of [a commit of the fork of Himan-D](https://github.com/Himan-D/rattle/commit/f682bbbb9655725099c7d2757d2e73f4165ea27a), which corrects the same function in another way. Four of the eight are the four answers that the report expects.

`lambda_binders` now walks the terms from the outermost in, and a λ that is the whole body of another starts at the place after the outer one's last binder (`rattle/compiler/antt-facade/src/product.rs:113`). Parentheses around the inner λ do not count as anything between the two. So `λ a. λ b. t`, `λ a. (λ b. t)` and `λ a b. t` get the same answers.

[Run 51232764282](https://github.com/cfigueiroa/guizo/actions/runs/51232764282) ran the facade's files of tests `check` and `terms` twice:

| The copy | What its tests did |
|---|---|
| The tree as it is | All 53 pass. |
| The tree with `product.rs` and `positions.rs` of the base and the tests kept | 50 pass and 3 fail: `finds_a_binder_out_of_place` and `counts_on_through_a_lambda_that_is_a_whole_body`, which are those of this correction, and `a_macros_variable_is_refused_where_a_value_is_taken_apart`, which is that of item 376. |

MEASURED, one run. The raw record is [measurements/upstream-tests-run-51232764282.json](../../measurements/upstream-tests-run-51232764282.json). As with item 376, the job of this case ended as failed, because it compared what the tests did with the record of before the correction.

What this leaves open:

- A λ that is not the whole body of another still starts from 0. In `λ a. let x = e in λ b. t` or behind a `do`, the binders of the inner λ are counted as before. The report does not ask for these.
- [Run 51238764848](https://github.com/cfigueiroa/guizo/actions/runs/51238764848) has since built a compiler with this correction, whose stages 4 and 5 came out equal ([record](../../measurements/compiler-correction-run-51238764848.json)). It built the contracts of seven crates of the library and of five of the compiler, and refused none. Whether a condition of the rest of the repository was accepted only because of the defect is UNKNOWN, and a build of the whole library with that compiler would tell.
- The facade's other files of tests did not run with the correction.

## What follows for the fork

- Four items point at a line of code and come with a fix proposed upstream: 174, 193, 376 and 1440. Each fix changes an upstream file, so the fork can take one only as a declared divergence ([DIVERGENCES.md](../DIVERGENCES.md)), after the test that the item gives has run in continuous integration before and after the change. The tests have now run on the base: 193, 376 and 1440 behave there as their reports say, and the test of 174 cannot fail there. The two pull requests were also tested with their change, and their tests pass. Which fix to take is left to a decision record, [0006](../DECISIONS/0006-upstream-corrections.md). None is taken by this note. The first, that of 1440, was taken on 2026-12-22, and those of 376 and 193 after it.
- Which to take first is a HYPOTHESIS of this note: 1440, because upstream's own record counts C125 as a false statement accepted; then 376, because it drops an argument from a contract with no warning; then 193; then 174, which needs a crafted file past 4 GiB and, by upstream's record, led to nothing false. The tests leave this order as it was: the reports of 1440, 376 and 193 were reproduced, and that of 174 was not.
- The pattern items (24, 227 and 294) are one class, which upstream documents as a pitfall for whoever writes a contract. A contract of the fork has to avoid them by the rules of `rattle/docs/THREAT_MODEL_DETAILS.md` until a check refuses them.
- Items 195 and 221 add nothing to what the fork already carries in upstream's documents. What they restate holds for the fork.
- The runner that confines a guest, `x86-model/x86-run`, has the causes of six reports in the fork's code: items 9, 152, 301, 363 and 364, and the host scripts of item 151. The fork runs no guest yet. They matter when it runs upstream's test suites, which upstream says to run in a sandbox, and each fix is then a divergence with its test run before and after.
- The lock file's `serde_json` (item 149) is a change of two lines in `antt/Cargo.lock`, a divergence too. The item itself finds the advisories unreachable with the features in use.
- The three reports against the compiler (items 88, 250 and 281) have not been looked for in what the fork has compiled, which is one program of upstream's, one of its own and changed copies of both ([SMALL_PROGRAM.md](../SMALL_PROGRAM.md)).

## What this note could not determine

- Whether any of these defects can be reached through Rattle's driver as the fork uses it: the four tests call the crates directly, and nothing else was built or run.
- Whether the wrap of pull request 174 can happen in a file that the checker reads, and whether the check that goes on over old parts (1440) can accept something false: the tests do not reach that far.
- Where the warning of a pattern that hides a name is dropped (items 227 and 294).
- Whether the looseness of `equal_bytes` (item 1505) is meant.
- Where in the compiler the defect of item 281 lies, and what pull request 238 fixes.
- Whether a guest can reach the runner's defects through the model today (items 152 and 301), and whether the advisories of item 149 can be reached: the items' claims, not checked.
- The third point of item 9, a fork inside a process with threads.
