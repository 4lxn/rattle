# Upstream defects looked for in the fork

Written on 2026-12-21. [Note 03](03-upstream-tracker.md) listed 34 items of the upstream tracker that report a defect of its first four kinds. This note takes the 12 of the kind `soundness`, the ones that say something false is accepted or an obligation is skipped, and looks for each of them in the fork's tree. The other 22 (`miscompilation`, `memory-or-concurrency` and `security-boundary`) have not been looked for yet.

Labels are those of the [charter](../PROJECT_CHARTER.md#how-facts-are-labelled). Item numbers are those of the upstream tracker.

## What was read

| Source | How | When |
|---|---|---|
| The 12 items | Title, body and comments, from the copy of the tracker that note 03 was read from | Listed on 2026-12-21, read on 2026-12-21 |
| Upstream pull requests 174 and 1440 | Their diffs, from the forge | 2026-12-21 |
| Upstream pull request 370 | Its body only: the forge refuses to give its diff, which touches 410 files | 2026-12-21 |
| The fork's tree | `main` at `64cec75e2` | 2026-12-21 |
| Upstream's own documents, as the fork carries them | `antt/docs/soundness-record.md`, `antt/docs/overview.md`, `rattle/docs/THREAT_MODEL.md` and `rattle/docs/THREAT_MODEL_DETAILS.md` | 2026-12-21 |

Nothing was built and no test was run. VERIFIED below means that the code or the document was read at the line given. It does not mean that the defect was reproduced.

## The fork has the base's code

- `git diff 3237c1496 64cec75e2 -- antt rattle` prints nothing: the checker, the compiler, the library and the examples of the fork are the bytes of the upstream base. MEASURED.
- Upstream's `main` was still at `3237c1496` on 2026-12-21 (`git ls-remote`). No upstream fix of these items has been merged: pull requests 174 and 1440 were open when the tracker was listed, and 370 was closed 54 seconds after it was opened, unmerged. VERIFIED on the forge.

So whatever the base has, the fork has, and the question for each item is whether the base has it.

## The 12 items

Most to least specific: first the items that name a line of code, then those that restate upstream's documents, then the one that names nothing.

| Item | What it says | What the fork has | Where | Label |
|---|---|---|---|---|
| [174](https://github.com/anthropics/rattle/pull/174), pull | The proved kernel's grammar keeps counts in `u32` with unchecked casts, and `PerItem::set` adds 1 with no check. A crafted file past 4 GiB can wrap a count and skip the class check of its far variables. | The unchecked cast and the unchecked add, and the other casts that the pull request replaces. Upstream's record lists the wrapping count as open, for a file of 4 GiB, with nothing false following from it. | `antt/kernels/proved/src/grammar.rs:48`, `:51`, `:552`, `:599`, `:740`, `:820`; `antt/docs/soundness-record.md:91` | VERIFIED, DOCUMENTED UPSTREAM |
| [193](https://github.com/anthropics/rattle/issues/193), issue | `binds_elsewhere` numbers the binders of each λ from 0, so a λ that is another's body starts the count again. A condition that puts a parameter's name at another parameter's place behind a nested λ is not refused, and one with every name in its place can be. | `lambda_binders` numbers the binders of each `Expr::Lam` by themselves, with an `enumerate()` for each λ. The compiler asks it about the place of each parameter, of `result` and of each field. | `rattle/compiler/antt-facade/src/product.rs:103-119`; callers at `rattle/compiler/proving/descriptions/src/clauses.rt:614`, `:619` and `rattle/compiler/proving/descriptions/src/data.rt:676` | VERIFIED for the cause. The four answers that the item shows: HYPOTHESIS, not run here |
| [376](https://github.com/anthropics/rattle/issues/376), issue | `has_dollar_pattern` looks for a macro's `$name` only on the left of `elim` cases. A tuple or record pattern of a `let`, a λ or a `do` binds the name afresh and drops the macro's argument from the contract. | The quick test needs a `↦` in the text, and `patterns_in` collects only the left sides of `Item::Elim`. | `rattle/compiler/antt-facade/src/positions.rs:63-66`, `:178-191` | VERIFIED for the cause. The test that the item gives was not run here |
| [1440](https://github.com/anthropics/rattle/pull/1440), pull | `prelude_over` throws away the error of removing a step's old parts. A check can then go on and write new files beside stale ones, and a check above can accept over the mix: C125 of upstream's record. | The error is dropped: `let _ = below::remove_the_parts(&cache.dir);`. Upstream's record lists C125 as a false statement accepted, open. | `antt/crates/antt-elab/src/session/prelude.rs:147`; `antt/docs/soundness-record.md:25`, `:422` | VERIFIED, DOCUMENTED UPSTREAM |
| [24](https://github.com/anthropics/rattle/issues/24), issue | A contract can be weaker than it reads: a constant's name in a pattern binds a variable, so `Some LIMIT` matches any `Some`. It also asks for tools that show and test what a contract means. | In a pattern, every name that is not a constructor's head binds a new variable. Upstream's threat model lists this among the contracts that the compiler accepts with no warning. The tools are requests, not defects. | `antt/crates/antt-elab/src/scope/expr.rs:1152-1158`; `rattle/docs/THREAT_MODEL_DETAILS.md:112-114` | VERIFIED, DOCUMENTED UPSTREAM |
| [227](https://github.com/anthropics/rattle/issues/227), issue | The same, with the code quoted: names in a pattern become bindings, and the warning is not shown. | The same code. The threat model says that AnTT's warning is not shown for a misspelled constructor in a clause or in `specs/`. Where the warning is dropped was not looked for. | `antt/crates/antt-elab/src/scope/expr.rs:1152-1158`; `rattle/docs/THREAT_MODEL_DETAILS.md:114` | VERIFIED for the binding. DOCUMENTED UPSTREAM for the warning |
| [294](https://github.com/anthropics/rattle/issues/294), issue | A literal with a suffix, such as `1u8`, or `n+1` written without spaces, binds a variable that matches anything in a pattern. | The same code. The threat model lists `Some 1u8`, `Some -1`, `Some 'a'`, `x∷[]` and `n+1`. | `antt/crates/antt-elab/src/scope/expr.rs:1152-1158`; `rattle/docs/THREAT_MODEL_DETAILS.md:116-117` | VERIFIED, DOCUMENTED UPSTREAM |
| [1505](https://github.com/anthropics/rattle/issues/1505), issue | The contract of `equal_bytes` in the zlib example does not say that the count is the largest, so 0 always meets it. | The contract states `result < 8` and that the first `result` bytes are equal, and nothing says that the next byte differs. Its one caller adds the count to a length. Whether the looseness is meant is not said. It is a weak contract in an example, not a fault of the checker. | `rattle/examples/zlib/bytes/src/lib.rt:88-94`, `:170` | VERIFIED for the contract. UNKNOWN whether it is meant |
| [195](https://github.com/anthropics/rattle/issues/195), issue | Among other complaints, repeats from upstream's documents that a stale cache can verify a false statement. | Upstream's threat model says that AnTT has accepted false statements because of stale files, and that upstream used one such fault to verify a false contract. Its record lists cache faults of kind F that are still open. | `rattle/docs/THREAT_MODEL.md:53`; `antt/docs/soundness-record.md:344` (C46), `:402` (C104), `:422` (C125) | DOCUMENTED UPSTREAM |
| [221](https://github.com/anthropics/rattle/issues/221), issue | The proof of the proved kernel is not published, and upstream's record counts 591 wrong acceptances, 31 of them of false statements, 8 open at release. | The fork's copies of the documents say the same: the theorem in Lean about the proved kernel is not published, 591 wrong yeses are known since 31 August, and eight rows of kind F are open. | `antt/docs/overview.md:12`, `:75`; `antt/docs/soundness-record.md:16` | DOCUMENTED UPSTREAM |
| [370](https://github.com/anthropics/rattle/pull/370), pull | A hardening of 410 files: it fixes E291, adds tests for C93, C116, E280 and C125, makes misleading patterns an error and stops verdict runs from using the cache by default. | None of it: the pull request was not merged. The rows it names stand open in the fork's record, as upstream has them. | `antt/docs/soundness-record.md:391` (C93), `:414` (C116), `:422` (C125), `:715` (E280), `:726` (E291) | VERIFIED that it is absent. What it fixes is its author's claim |
| [75](https://github.com/anthropics/rattle/issues/75), issue | The framework does not guarantee soundness. | Nothing to look for: the item names no input, file or rule. | | UNKNOWN |

## What follows for the fork

- Four items point at a line of code and come with a fix proposed upstream: 174, 193, 376 and 1440. Each fix changes an upstream file, so the fork can take one only as a declared divergence ([DIVERGENCES.md](../DIVERGENCES.md)), after the test that the item gives has run in continuous integration before and after the change. None is taken by this note.
- Which to take first is a HYPOTHESIS of this note: 1440, because upstream's own record counts C125 as a false statement accepted; then 376, because it drops an argument from a contract with no warning; then 193; then 174, which needs a crafted file past 4 GiB and, by upstream's record, led to nothing false.
- The pattern items (24, 227 and 294) are one class, which upstream documents as a pitfall for whoever writes a contract. A contract of the fork has to avoid them by the rules of `rattle/docs/THREAT_MODEL_DETAILS.md` until a check refuses them.
- Items 195 and 221 add nothing to what the fork already carries in upstream's documents. What they restate holds for the fork.

## What this note could not determine

- Whether any of these defects can be reached through Rattle's driver as the fork uses it: nothing was built or run.
- The four answers of item 193, the test of item 376 and the tests of pull requests 174 and 1440: none was run.
- Where the warning of a pattern that hides a name is dropped (items 227 and 294).
- Whether the looseness of `equal_bytes` (item 1505) is meant.
- The 22 items of the other three kinds.
