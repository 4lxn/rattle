# Inventory of the base

What Rattle really is at the commit the fork started from, `3237c1496bb7566637d2bacf51c67d8c984d4e56`, read from its documents and source. Nothing was built or run for these files: they say what the repository contains, not what a machine did.

## State

| File | Topic | Written | Reviewed by a second reader |
|---|---|---|---|
| [01-language-surface.md](01-language-surface.md) | Surface language and front end | Yes | No |
| [02-mir-logic-proofs.md](02-mir-logic-proofs.md) | MIR semantics, program logic and proofs | Yes | Yes, on 2026-12-20 |
| [03-backend-bootstrap-tcb.md](03-backend-bootstrap-tcb.md) | Backends, bootstrap and trusted base | Yes | Yes, on 2026-12-21: 380 claims |
| [04-library-runtime-os.md](04-library-runtime-os.md) | Standard library, runtime and system interface | Yes | Yes, on 2026-12-21: 351 claims |
| [05-antt.md](05-antt.md) | AnTT, the proof assistant | Yes | No |
| [06-x86-model.md](06-x86-model.md) | The model of x86 and Linux | Yes | No |
| [07-build-test-tooling.md](07-build-test-tooling.md) | Build, tests, tools and dependencies | Yes | No |
| [08-licensing-provenance.md](08-licensing-provenance.md) | Licences and provenance | Yes | Partly, on 2026-12-21: 31 claims |

## How to read a finding

Every finding carries a label and a place.

| Label | Meaning here |
|---|---|
| VERIFIED | One reader read the code, proof statement, script or test at the cited place. On a theorem it means the statement was read. Whether the checker accepts the proof was not tested. |
| DOCUMENTED UPSTREAM | Upstream's text says so. Not independently checked. |
| UNKNOWN | Could not be determined from the repository. |
| ABSENT | Searched for and not found. The search is named. |

## What the first review found

The second reader of topic 02 tried to refute 74 claims against the cited lines. The result, recorded in that file's `Review` section:

| Verdict | Claims |
|---|---|
| Confirmed | 60 |
| Wrong, corrected | 3 |
| Imprecise, corrected | 10 |
| Could not be checked | 1 |

About one claim in six needed a correction. Most were counts and line references, and one overstated what a statement guarantees. Expect a similar share in the four files that have not been reviewed and in the part of topic 08 that its review did not reach: treat their VERIFIED as "verified by one reader", and go to the cited line before you build on it.

## What the partial review of topic 08 found

The second reader of topic 08 returned 31 of the file's claims, not all of them. The result, recorded in that file's `Review` section:

| Verdict | Claims |
|---|---|
| Confirmed | 19 |
| Wrong, corrected | 6 |
| Imprecise, corrected | 6 |

Twelve of the 31 needed a correction. The reader chose which claims to return, so this share does not compare with that of topic 02. Most corrections cut a word the source does not support, such as "every", "only" or "exactly", and three read the licence's obligations as stricter than its clauses.

## What the review of topic 04 found

The second reader of topic 04 was asked nine times, once for each range of lines, so that every bullet and table row came back: 351 claims over 211 lines. The result, recorded in that file's `Review` section:

| Verdict | Claims |
|---|---|
| Confirmed | 235 |
| Wrong | 13 |
| Imprecise | 62 |
| Could not be checked | 41 |

Each of the 75 wrong or imprecise claims was compared with its source. 68 led to 51 corrections, and seven objections, six on the punctuation of quotations and one on a count, were not accepted. So about one claim in five needed a correction, close to the share of topic 02. Most corrections cut a word that the source does not support, such as "all", "only" or "every", repair a line reference, or separate what the source says from what the first reader inferred. Four change what a page built on this topic would say:

- `io::send_message` and `io::receive_message` have contracts. The file said that none was stated.
- Cryptography written in the language needs no change to the system call policy. The file said that each of its three gaps needed such a change or foreign code.
- The search of file names for cryptography was not empty. Among its hits, the machine model defines AES for the processor's instructions.
- A test program is a proved executor of boxed futures. That the base has no executor holds of its library only.

The claims that could not be checked are absences that a search by name cannot settle, and statements about what the first reader did.

## What the review of topic 03 found

The second reader of topic 03 was asked eleven times, once for each range of lines: 380 claims over 244 bullets and table rows. The result, recorded in that file's `Review` section:

| Verdict | Claims |
|---|---|
| Confirmed | 279 |
| Wrong | 6 |
| Imprecise | 75 |
| Could not be checked | 20 |

Each of the 81 wrong or imprecise claims was compared with its source. 66 led to 46 corrections, and 15 objections were not accepted: five on quotations that mark an omission with an ellipsis, seven that say a search for names cannot prove an absence, which is what the label ABSENT already states, and three that the file or upstream's own words answer. Two of the six claims marked wrong were about files that the fork added, which the baseline does not have. So about one claim in six needed a correction, the share of topic 02. Most corrections repair a line reference, cut a word such as "only" or "each", or put back a condition that the source states. Four change what a page built on this topic would say:

- Hand written assembly has no AES, SHA or ADX instruction either. Three pages of the fork said that an `asm fn` was the way to those instructions; without foreign code there is none.
- The recheck with AnTT alone is not limited to the compiler. Its script takes any program that has a claim file, at the lowest claim level and with no `async` code, `asm fn` or foreign function. Of the compiler it covers only `verified`.
- The audit that found no false verdict and no miscompilation left out foreign code and did not read AnTT or the machine model.
- A program linked with foreign code is not the static executable without a C library that the summary described: its image may be dynamic, and libc starts it.

The claims that could not be checked are the open questions, which need a build or a measurement, and statements about what the first reader did.

## What is missing

- The review of topics 01 and 05 to 07, and of the part of topic 08 that its first pass did not reach.
- A registry of the third party components inside the tree, generated by a tool from the folders that topic 08 lists.
- A proof of the base checked by this project. No reader ran the checker, so every "proved" in these files means that upstream says so and that the statement was found. The only proofs the project has checked are those of its own smoke test ([TESTING.md](../TESTING.md)).
