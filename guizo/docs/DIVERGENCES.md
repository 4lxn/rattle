# Divergences from upstream

Guizo keeps the history, the licence and every notice of Rattle. This page says how the fork differs and how a difference is made. It is an engineering record, not legal advice.

## The model

- **Base.** The fork is built on commit `3237c1496bb7566637d2bacf51c67d8c984d4e56` of `anthropics/rattle`, tagged `rattle-base-3237c149`.
- **Owned paths.** The fork's own material lives in `guizo/`, in `.github/` and in four community files at the root: `CHANGELOG.md`, `CODE_OF_CONDUCT.md`, `CONTRIBUTING.md` and `SECURITY.md`. None of these paths existed upstream.
- **Everything else is upstream's.** A change there is a divergence. It needs an entry in [registry/policy.toml](../registry/policy.toml) with the reason.

The repository page shows `.github/README.md`, so the upstream `README.md` did not have to change.

## What the guard enforces

`python3 guizo/tools/run.py provenance-check` compares the tree with the base and fails when:

| Rule | Why |
|---|---|
| An upstream file changed, appeared or vanished without a declaration. | No silent divergence. |
| A declaration matches no change. | The list stays true. |
| An owned path existed upstream. | An upstream file cannot be relabelled as ours. |
| A modified file lost a copyright or licence line. | Notices are never removed. |
| A modified file lacks the words `Modified by the Guizo project`. | Section 4(b) of Apache-2.0 asks for a prominent notice in changed files. |
| A licence or notice file was deleted, or lost a line. | Such files may only grow. |

## Current divergences

| File | Kind | What changed | Why |
|---|---|---|---|
| `AGENTS.md` | modified | A section `Guizo` was added at the end. | Agents read this file first, so it has to point at the rules of the fork. |
| `antt/crates/antt-elab/src/session/prelude.rs` | modified | A check is refused if the old parts in its folder cannot be removed. The base dropped that error and went on. | Upstream pull request 1440, by Yassir-aykhlf, corrects C125 of upstream's record, a false statement accepted. Taken under [0006](DECISIONS/0006-upstream-corrections.md). |
| `antt/crates/antt-elab/src/session/below.rs` | modified | `remove_the_parts` fails only where old parts may be left. Two tests of it were added. | The same pull request, with a change and a test of the fork. As its author wrote it, the function also fails where no parts lie, if the directory is on a read-only mount or its path is near the longest one, and every check with such a cache would be refused. |
| `antt/crates/antt-elab/src/tests/carried/linked.rs` | modified | A test was added, of a check that cannot remove the old parts. | The same pull request. The test fails without the correction. |
| `rattle/compiler/syntax/expand/src/splice/eager.rt` | modified | `shown` takes the spelling of the token, so `concat!` keeps the digits of a number such as `0007f64` as written. From upstream pull request 21. | A correction of a defect of the base, taken by [record 0006](DECISIONS/0006-upstream-corrections.md) ([issue 54](https://github.com/cfigueiroa/guizo/issues/54)). On 2026-12-22 its test was refused without it and passed with it, and the proof of its crate passed, each time by a compiler built from the sources under test ([run 51145470851](https://github.com/cfigueiroa/guizo/actions/runs/51145470851)). |
| `rattle/tests/dialect/scopes/src/literals.rs` | modified | One assertion of `concat!` with numbers that have a float suffix. From upstream pull request 21. | The test of the correction above. |
| `rattle/compiler/antt-facade/src/positions.rs` | modified | `has_dollar_pattern` also looks inside the patterns that take a value apart, in a `let`, a λ and a `do`. A `$name` there is refused. | A correction of a defect of the base, taken by [record 0006](DECISIONS/0006-upstream-corrections.md): upstream issue 376, by CorsenAI. The base read the `$name` as a new variable that hides the macro's argument, so a contract could lose the argument without a warning. The code is [a commit of the fork of lephus](https://github.com/lephus/rattle/commit/477dbffa4d4d03b9062b3dd8aa5c7e4d5d19f9a3), as its author wrote it. |
| `rattle/compiler/antt-facade/tests/terms.rs` | modified | A test was added, of 9 patterns that are refused and 5 terms that are still accepted. | From the same commit. The test of the correction above. |
| `rattle/compiler/antt-facade/src/product.rs` | modified | `binds_elsewhere` counts the binders of a λ that is another's whole body on from those of the outer λ. | A correction of a defect of the base, taken by [record 0006](DECISIONS/0006-upstream-corrections.md): upstream issue 193, by Aditya-PS-05. AnTT reads `λ a. λ b. t` as `λ a b. t`, and the base counted each λ from 0, so the same binder at the same place got two answers. The code is [a commit of the fork of Abhishekxdg](https://github.com/Abhishekxdg/rattle/commit/aecf08e553f3187bfdb7e59646d06cbf40b303f0), as its author wrote it. Its change to a comment of `rattle/compiler/antt/src/product.rt` was not taken. |
| `rattle/compiler/antt-facade/tests/check.rs` | modified | A test of ten terms was added, and eight assertions to the test that was there. | The tests of the correction above. The new test is of the same commit, and the eight assertions are of [the correction of the same issue in the fork of Himan-D](https://github.com/Himan-D/rattle/commit/f682bbbb9655725099c7d2757d2e73f4165ea27a). Four of them are the answers that the issue expects. |
| `antt/tools/second-reading/fresh.sh` | modified | The script fails when one of the two checks that it compares failed, and shows the end of its log. | A correction of a defect of the base, taken by [record 0006](DECISIONS/0006-upstream-corrections.md): upstream pull request 297. The base looked only at the files that the two checks left, so it passed a folder that AnTT refuses, if both checks left the same files. The code is [its commit](https://github.com/Bhanubathini2002/rattle/commit/ead451b1e57bd47bd0376a178ed61990a723c371), by Bhanu Prakash Bathini, as its author wrote it. `guizo/ci/second-reading-fresh-selftest.sh` runs the two scripts on the same folders. |
| `rattle/bootstrap/recheck/caches.sh` | modified | The script goes on when no logic of the compiler was built, and it lists the typing cache of each crate that is not sliced. | A correction of a defect of the base, taken by [record 0006](DECISIONS/0006-upstream-corrections.md): upstream pull request 327, for upstream issue 133 by arssher. The base stopped after its first line without such a logic, and left out those typing caches of the crates of the library, so most programs could not be checked again with AnTT alone. The code is [its commit](https://github.com/AkhtarXx/rattle/commit/e80a19a13b6f135f738943f7990286f967497202), by AkhtarXx, as its author wrote it. `guizo/ci/recheck-caches-selftest.sh` runs the cases of its test on the two scripts. |
| `antt/crates/antt-formats/src/rows.rs` | modified | `items_named` names the sealed definitions that an interface describes too. A test was added. | A correction of a defect of the base, taken by [record 0006](DECISIONS/0006-upstream-corrections.md): upstream pull request 303. AnTT asks with this function whether an interface describes an item that it holds already, and refuses one that does, because the interface would overwrite what is known of that item. The base passed over the sealed ones. The code and the test are [its commit](https://github.com/Bhanubathini2002/rattle/commit/2b0685ed7d0b85f4aa6f11e5db8e578147a4bb80), by Bhanu Prakash Bathini, as its author wrote them. The case `formats` of `guizo/ci/upstream-tests.sh` runs the test with the correction and without it. |
| `antt/crates/antt-formats/src/archive.rs` | modified | An interface file that has two parts for one module is damaged. A test was added. | A correction of a defect of the base, taken by [record 0006](DECISIONS/0006-upstream-corrections.md): upstream pull request 307. The base kept the last of the parts and dropped the others without a word. The code and the test are [its commit](https://github.com/Bhanubathini2002/rattle/commit/7779ae2466368814b95a38455c4bc1f2f6322e99), by Bhanu Prakash Bathini, as its author wrote them. The case `formats` runs this test too. |
| `antt/crates/antt-elab/src/session/operators.rs` | modified | An operator is written with the module it stands in, and there the keyword `package` and a block named `«package»` are now two things. | A correction of a defect of the base, taken by [record 0006](DECISIONS/0006-upstream-corrections.md): fault E302 of upstream's record. The base read the two alike, so beside such a block an operator of the library took the meaning of the block's operator, and a statement that is false as written could pass. The code is [a commit](https://github.com/openrattleorg/rattle/commit/c357dcf18ccc726ec07a6c9b30ca50d2d86f8eaa) of Open Rattle, another fork on the same base, by manelsen, as its author wrote it. The fork's own part is `may_begin_one`, which the formatter asks: without it, the formatter would take away the parentheses in `a «package».+ (b)`. The case `elab` of the workflow `upstream-tests` runs the tests with the correction, without the fork's part and without the whole. |
| `antt/crates/antt-elab/src/scope/expr.rs` | modified | The part that begins an operator behind a module is kept in the spelling that a message gives the name, with the `«»` that its names need. | The same correction, as its author wrote it. |
| `antt/crates/antt-elab/src/scope/ops.rs` | modified | Whether a name begins an operator is asked in that spelling, and the module of the operator is read from it. | The same correction, as its author wrote it. |
| `antt/crates/antt-elab/src/scope/paths.rs` | modified | The call of the function that `ops.rs` changes. | The same correction, as its author wrote it. |
| `antt/crates/antt-elab/tests/qualified_operators_behind_package.rs` | added | The three tests that the correction brings. | They are part of [the same commit](https://github.com/openrattleorg/rattle/commit/c357dcf18ccc726ec07a6c9b30ca50d2d86f8eaa), as its author wrote them. |
| `antt/crates/antt-elab/tests/qualified_operators_in_one_sequence.rs` | added | Three tests with both spellings in one text. One of them has a false statement that the base admits. | They are [another commit](https://github.com/openrattleorg/rattle/commit/47a81ebe67d320243063b164661f063c02ea6d4b) of Open Rattle, by AlxcBTW, as its author wrote them. What that commit changes in upstream's record of faults is not taken. |
| `antt/crates/antt-elab/tests/parentheses_behind_an_escaped_module.rs` | added | A test of the formatter. | The fork's own test of its own part of the correction. |

The corrections of the registry, which came together by [record 0007](DECISIONS/0007-corrections-in-a-lot.md), are told once each, with all their files. [corrections.toml](../registry/corrections.toml) says where each was taken from and which commit of the fork holds it. The code and the tests are as their author wrote them, but where the row says otherwise.

| Correction | Files | What was wrong, and what changed | Whose work |
|---|---|---|---|
| R89 of upstream's record | `antt/crates/antt-elab/src/scope/decls.rs`; added: `antt/crates/antt-elab/tests/mutual_block_fixities.rs` | A fixity line in a `mutual` block, for an operator that a line of the block had brought, was dropped without a word, so the text read otherwise than it says. It is refused. | manelsen, in Open Rattle |
| E172 of upstream's record | `antt/crates/antt-elab/src/scope/glob.rs`, `antt/crates/antt-elab/src/scope/imports.rs`, `antt/crates/antt-elab/src/scope/layers.rs`, `antt/crates/antt/tests/small_texts/found.txt`; added: `antt/crates/antt-elab/tests/conflicting_import_fixities.rs` | An operator that two lines brought with two fixities took the first line's, so the order of the lines decided what a text means. Two such lines are refused. One of upstream's small texts had two of them in each of two files, and now has one in each. | manelsen, in Open Rattle |
| E291 of upstream's record, a part | `antt/crates/antt-elab/src/interface.rs`, `antt/crates/antt-elab/src/project.rs`, `antt/crates/antt-elab/src/session/prelude.rs`, `antt/crates/antt-elab/src/session/tree.rs`, `antt/crates/antt/tests/cli_interface.rs` | A place that the system cannot look at was taken for an empty one, so an interface that was left there stood for the text, and a proof of a false statement was accepted. Such a check is refused. What else that row tells stays open. | alok-108, in upstream pull request 1616 |
| Upstream issue 223 | `antt/crates/antt-elab/src/project.rs`; added: `antt/crates/antt-elab/tests/control_characters_in_names.rs` | A name in a project file reached the terminal with its control characters, by which it could hide a line of a check or forge one. They are written out. | salch-cred, in upstream pull request 241; reported by Aditya-PS-05. The fork writes out less, because as written the change went against a test of upstream's, does so in two more messages, and added the tests. |
| Upstream issue 1455 | `antt/crates/antt-core/src/files.rs`, `antt/crates/antt-core/tests/core/forged.rs` | The small checker refused an archive that begins with an index of symbols. It passes over one such index at the beginning. | Alan Cervantes, in Open Rattle; reported by movahedi-ca |
| Upstream issue 1457 | `antt/crates/antt-tactics/src/cc/late.rs`, `antt/crates/antt/tests/grind.rs` | The tactic `cc` never compared a pair again when it had more steps to give, and refused a true equation. It does now. | Dr Alex Mitre, in Open Rattle; reported by movahedi-ca |
| Upstream issue 1458 | `antt/crates/antt-tactics/src/matcher/marks.rs`, `antt/crates/antt-tactics/src/omega/lemmas.rs`, `antt/crates/antt/tests/omega.rs` | The tactic `omega` kept a miss that only a clock had caused, and later attempts took it for an answer. It is not kept. | Dr Alex Mitre, in Open Rattle; reported by movahedi-ca |
| Upstream issue 143 | `antt/crates/antt-cli/src/lib.rs`, `antt/crates/antt/tests/cli_interface.rs` | `antt interface` wrote over any file that stood at its places. It writes over nothing but an interface and its record, and replaces a link. | Sazzadur Rahman, in Open Rattle; reported by romannekrasovaillm |

## Upstream's documents that do not hold in the fork

Upstream's documents stay as they are ([0006](DECISIONS/0006-upstream-corrections.md), item 5). Where a divergence makes one of them wrong, this table says so.

| Document | What it says | In the fork |
|---|---|---|
| `antt/docs/soundness-record.md:25` and `antt/docs/soundness-record.md:422` | C125 is open. | Corrected: a check is refused if the old parts in its folder cannot be removed. |
| `antt/docs/soundness-record.md:16`, `antt/docs/soundness-record.md:34` and `antt/docs/overview.md:79` | Eight false statements are known to be open, five of them over the cache. | Seven, four of them over the cache. |
| `antt/docs/packaging.md:807` and `antt/docs/packaging.md:808` | A cache directory that cannot be written changes no verdict and no exit code, and a filled one that is read-only stays quiet while nothing new has to be saved. | Neither holds where old parts in it cannot be removed, or where the system cannot look for them: the check is refused. |
| `antt/docs/soundness-record.md:21` and `antt/docs/soundness-record.md:731` | E302 is open, and ⊥ has been drawn from it. | Corrected: the keyword `package` and a block named `«package»` begin different operators. The class E280, to which it belongs, stays open. |
| `antt/docs/soundness-record.md:21`, `antt/docs/soundness-record.md:203` and `antt/docs/soundness-record.md:607` | R89 and E172 are open, and ⊥ has been drawn from both. | Corrected: a fixity line that would be dropped is refused, and so is an operator that is brought with two fixities. The class E280, to which both belong, stays open. |
| `antt/docs/soundness-record.md:18` and `antt/docs/soundness-record.md:726` | An interface that was left over can stand for a text that is there, where AnTT cannot look at the text. | Corrected where the system cannot look at the place: the check is refused. The rest of E291 stays open, so the count of the open false statements does not change. |
| `antt/docs/tooling.md:306` | `antt interface` refuses to write a file whose name ends in `.antt` or `antt-project.json`. | It also refuses to write over a file that is no interface, or over a record that is none. |
| `antt/docs/core-checker.md:20` | Of an archive, all members are read but for the table of names and what Rattle's driver keeps there. | One index of symbols at the beginning is passed over too. |

## How to make one

1. Ask whether the change can live under an owned path instead. It usually can.
2. Change the file. Keep every copyright and licence line. Add a comment with `Modified by the Guizo project` and what changed.
3. Add a `[[divergence]]` entry to the policy file, and a row to a table above. A correction of a defect of AnTT also needs an entry in [corrections.toml](../registry/corrections.toml), and its commit alone ([0007](DECISIONS/0007-corrections-in-a-lot.md)).
4. Record the decision as an [ADR](DECISIONS/README.md) when it changes the language, the compiler, a proof or the trusted base.
5. Run the guard with `--worktree`.

## Taking changes from upstream

`upstream-main` follows upstream's `main` and only moves forward. A new upstream commit reaches `main` through a pull request that merges `upstream-main`, moves the base tag and `base_commit`, and resolves every conflict with a declared divergence in the open. The fewer divergences, the cheaper this is.
