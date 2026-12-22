# Inventory of the base

What Rattle really is at the commit the fork started from, `3237c1496bb7566637d2bacf51c67d8c984d4e56`, read from its documents and source. Nothing was built or run for these files: they say what the repository contains, not what a machine did.

## State

| File | Topic | Written | Reviewed by a second reader |
|---|---|---|---|
| [01-language-surface.md](01-language-surface.md) | Surface language and front end | Yes | No |
| [02-mir-logic-proofs.md](02-mir-logic-proofs.md) | MIR semantics, program logic and proofs | Yes | Yes, on 2026-12-20 |
| [03-backend-bootstrap-tcb.md](03-backend-bootstrap-tcb.md) | Backends, bootstrap and trusted base | Yes | Yes, on 2026-12-21: 380 claims |
| [04-library-runtime-os.md](04-library-runtime-os.md) | Standard library, runtime and system interface | Yes | Yes, on 2026-12-21: 351 claims |
| [05-antt.md](05-antt.md) | AnTT, the proof assistant | Yes | Yes, on 2026-12-21: 456 claims |
| [06-x86-model.md](06-x86-model.md) | The model of x86 and Linux | Yes | Yes, on 2026-12-21: 493 claims |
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

About one claim in six needed a correction. Most were counts and line references, and one overstated what a statement guarantees. Expect that share or more in the two files that have not been reviewed and in the part of topic 08 that its review did not reach, since the review of topic 06 found more than one claim in four: treat their VERIFIED as "verified by one reader", and go to the cited line before you build on it.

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

## What the review of topic 06 found

The second reader of topic 06 was asked seventeen times, once for each range of lines: 493 claims over 301 bullets and table rows and eight paragraphs. The result, recorded in that file's `Review` section:

| Verdict | Claims |
|---|---|
| Confirmed | 333 |
| Wrong | 10 |
| Imprecise | 123 |
| Could not be checked | 27 |

Each of the 133 wrong or imprecise claims was compared with its source. 132 led to 105 corrections in 122 lines, and one objection was not accepted, on how much an open question should say about files that were only sampled. So more than one claim in four needed a correction, the largest share of the five full reviews. Nearly half of the corrections, 48 of 105, are in the rows of upstream's assumptions about chips and Linux and of its undefined acts: the file gave each as a short phrase, and most of these corrections put back a condition or an exception that the source states. The others repair a line reference or a count, cut a word such as "only" or "every", or separate what upstream says from what the first reader inferred. Seven change what a page built on this topic would say:

- The kernel model is not a plain channel between a program and the world. For socket calls it checks the address family when a socket is made, marshals some calls and checks the buffers of `recvfrom` before the world answers. Some of the 45 calls that have a case in the kernel model and no world row still ask the world, as `execve` and `shmat` do. The file said that socket calls were world rows only and that the 45 were handled entirely by the kernel model.
- The demo's proof infrastructure has buffers and grants, and its constructor of worlds, `World.ofReplies`, is generic. The file said that memory buffers had no proof infrastructure and that both of the demo's worlds answer `write` and `writev` only.
- Upstream says only of its tests on chips that they are not in the repository. It describes its Linux tests without saying where they are, and the search found none under `x86-model/`.
- Three of upstream's limits were read as wider than its words. The model gives no guarantee about side channels on hardware by itself, the claim does not support a proof that a host confines an untrusted guest, and a proof about a program linked with a normal C library cannot lean on upstream for its start-up. The file said that no constant time claim can be made with the model, that guests cannot be proved confined and that such programs are outside what can be proved.
- The memory model is not looser than x86-TSO in every respect. It allows behaviours that plain x86-TSO does not, and one of its profiles is tighter than a bytewise TSO in one place.
- On other platforms the default build leaves only the runner out. The file said that only the proofs build there.
- Two of the file's open questions are answered: the proof of `AnswerExists` is `Linux.answerExists`, and the AnTT proofs of the eighteen statements are imported by two files, twelve and six.

The claims that could not be checked are absences across the whole subsystem, among them that of a model of the network, statements about what the first reader did, counts that the reader could not repeat and the open questions. A count by script made for this review settles two of those counts.

## What the review of topic 05 found

The second reader of topic 05 was asked twenty times, once for each of eighteen ranges of lines and once more for two of them: 456 claims over 228 bullets and table rows and twelve paragraphs. The result, recorded in that file's `Review` section:

| Verdict | Claims |
|---|---|
| Confirmed | 345 |
| Wrong | 2 |
| Imprecise | 85 |
| Could not be checked | 24 |

Each of the 87 wrong or imprecise claims was compared with its source. 86 led to 70 corrections in 80 lines, and one objection was not accepted, on whether lines that describe the file itself need a label. The review made two more corrections of its own. Two readers of the family that wrote the file then compared the 96 changed lines and the table with the sources once more. All of their 31 objections were accepted, and 18 of the lines were changed again. So about one claim in five needed a correction, close to the share of topic 04. Most corrections put back a condition that the source states, cut a word such as "only" or "every", or repair a line reference. Six change what a page built on this topic would say:

- Exit status 3 is for the four verdicts that meet a limit. A tactic that passes its own count, or lacks an instance that met a limit, refuses with status 1, so 1 does not always say that a statement is wrong. The file said that a limit ends with 3, not 1.
- The checks of duties 3 and 9 of a native extension are the old kernel's alone, which is not published. The main kernel is trusted to keep the duties. The file said that both are checked for each call.
- The theorem about the proved kernel is about a set of definitions that holds all that its items mention, with nothing taken on trust, and it is stated for definitions that are not sealed. The file gave it for any set that the kernel accepts.
- Six of the eight open rows on false statements had lost a condition that upstream states. Two tables of the record have more rows than the file said: the cache has 30 open of 119, not of 114, and the elaborator 122 of 301, not of 299. The total of 260 open rows stands.
- Nine counts of lines came from a checkout in which symbolic links are files of one line and one file is absent. With links followed, `antt-elab` has 649,872 lines of Rust, not 647,240.
- The library has laws of `bit_and`, `bit_or` and `bit_xor` and bounds of `log2`; those of the two shifts are in the native module `Prim.Native.Nat`. An axiom about the outside world is exposed to three of the open rows only where the conditions of those rows are met. The file said that the laws covered six operations and that every proof on such an axiom inherits the rows.

The claims that could not be checked are statements about what the first reader did, the definitions of the labels, absences across the tree and the open questions. Two of them are settled by searches made for this review.

## What is missing

- The review of topics 01 and 07, and of the part of topic 08 that its first pass did not reach.
- A registry of the third party components inside the tree, generated by a tool from the folders that topic 08 lists.
- A proof of the base checked by this project. No reader ran the checker, so every "proved" in these files means that upstream says so and that the statement was found. The only proofs the project has checked are those of its own smoke test ([TESTING.md](../TESTING.md)).
