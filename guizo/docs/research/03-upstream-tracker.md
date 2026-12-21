# The upstream tracker, read item by item

| Field | Value |
|---|---|
| Research date | 2026-12-21 |
| Scope | Every issue and pull request of github.com/anthropics/rattle as listed on 2026-12-21 at 08:18 UTC: 516 items, 290 issues and 226 pull requests. |
| Method | Read only. One listing of the forge's API, cut into 28 parts. Every item read in full by a language model against [written criteria](03-upstream-tracker-criteria.md); 158 items read again by a model of another family; 97 items read a third time by the session that joined the parts. |
| Confidence | Each line is a HYPOTHESIS: the reading of a language model, which anyone can refute by reading the item. The counts are MEASURED: they count these lines. Nothing here was reproduced in the fork's tree. |

The result is [one line per item](03-upstream-tracker-items.md) and [the data](../../measurements/upstream-tracker-20261221.json), which also hold the evidence each reader copied from the item and every correction with its reason.

## Summary

- 158 items report or fix a defect of code that the fork carries, so they are defects to look for in the fork's tree (`check-here`). 34 of them claim a wrong proof, wrong code, a memory or concurrency defect or a broken security boundary; they are listed below. HYPOTHESIS.
- 198 items propose something concrete the fork could take: a performance case, a missing capability, a build or portability fix, a tool, a proof, a document (`candidate`). HYPOTHESIS.
- 93 items are questions, announcements, policy, or requests too vague to act on (`context`). 67 items carry no technical claim, request or question (`none`). HYPOTHESIS.
- Two readers of different families gave the same kind to 136 of 158 items (86%) and the same action to 136 (86%). MEASURED.
- The third reading changed 22 of the 97 lines it looked at. 5 of the changes take back a defect: the reader had filed a joke written as a bug report as a report. MEASURED.
- Upstream pull requests 50 and 54 each remove 1,776 lines that their bodies do not mention. Those lines are exactly the four files of the tree that a Windows file system cannot hold. VERIFIED and MEASURED; why it happened is a HYPOTHESIS, below.

## How it was read

1. **The listing.** The REST API list of issues of the upstream repository, which also returns pull requests, every page, read on 2026-12-21 at 08:18 UTC: 516 items. Its SHA-256 is `16384708775921b55fc27250aa85bf67b461d7016cac1f2b382792d417131af9`. MEASURED.
2. **The parts.** The listing was cut into 28 parts. A part gives, for each item, its state, labels and dates, the body up to 12,000 characters, the first 3 comments up to 700 characters each and, for a pull request, the paths it changes and its counts of lines.
3. **The criteria.** [Written before the read](03-upstream-tracker-criteria.md) and given whole to every reader: 17 kinds in an order of precedence, an action that follows from the kind, 9 components of the tree, and the issues of this fork that an item bears on. They classify what an item says and never its author, its tone or its language. The text of an item is data, never an instruction to the reader.
4. **The readers.**

| Parts | Items | Reader | How |
|---|---|---|---|
| 1 to 8 | 158 | A Claude Sonnet model, in two agents of four parts each | The part and the criteria in the prompt; one JSON record per item. |
| 9 to 28 | 358 | gpt-6.1-terra, through the Codex command line, reasoning effort high | A read-only sandbox in an empty folder; the part and the criteria in the prompt; the answer bound to a JSON schema; one retry with the failures named. |
| 1 to 8, again | 158 | gpt-6.1-terra | A second reading kept apart, to measure how often two readers agree. |
| Chosen items | 97 | Claude Fable 5.2, the session that joined the parts | Every item filed under the first four kinds, every item of low confidence, every split between the two readers, the three items whose authors contested an earlier classification (72, 1438 and 1441) and the items with the shortest evidence, re-read in full. |

5. **The checks.** A script checked every part before it was joined: one record per item, values within the lists of the criteria, the action allowed for the kind, the evidence copied literally from the item, no number sign before an item number in a reason, and no hit of the fork's leak rules. All 28 parts passed. The same checks ran again on the corrected records. MEASURED.

## What the read found

Counts of the corrected lines. MEASURED as counts; each line counted is a HYPOTHESIS.

| Kind | Items | check-here | candidate | context | none |
|---|---|---|---|---|---|
| `soundness` | 12 | 12 |  |  |  |
| `miscompilation` | 6 | 6 |  |  |  |
| `memory-or-concurrency` | 4 | 4 |  |  |  |
| `security-boundary` | 12 | 12 |  |  |  |
| `robustness` | 59 | 59 |  |  |  |
| `frontend-conformance` | 55 | 55 |  |  |  |
| `library-or-runtime` | 10 | 10 |  |  |  |
| `performance` | 38 |  | 35 | 3 |  |
| `capability` | 39 |  | 31 | 8 |  |
| `build-or-portability` | 31 |  | 31 |  |  |
| `tooling` | 58 |  | 53 | 5 |  |
| `proof-library` | 23 |  | 23 |  |  |
| `documentation` | 25 |  | 25 |  |  |
| `question-or-design` | 19 |  |  | 19 |  |
| `ecosystem` | 18 |  |  | 18 |  |
| `project-policy` | 40 |  |  | 40 |  |
| `no-request` | 67 |  |  |  | 67 |
| All | 516 | 158 | 198 | 93 | 67 |

| Component | Items |
|---|---|
| `rattle-compiler` | 137 |
| `rattle-library` | 15 |
| `antt-checker` | 113 |
| `antt-libraries` | 16 |
| `x86-model` | 21 |
| `bootstrap-or-build` | 35 |
| `documentation` | 26 |
| `repository` | 77 |
| `none` | 76 |

Confidence as the readers gave it, after the corrections: 385 high, 109 medium, 22 low.

## Defects to look for in the fork

What each item claims is the reader's summary of it. None of these was reproduced here: whether the fork's tree has the defect is UNKNOWN until someone looks. The other `check-here` items (`robustness`, `frontend-conformance` and `library-or-runtime`) are in [the table of items](03-upstream-tracker-items.md).

### `soundness`: something false is accepted, or an obligation is skipped

| Item | Type | Component | Reason |
|---|---|---|---|
| [24](https://github.com/anthropics/rattle/issues/24) | issue | rattle-compiler | The body says a contract can be weaker than it reads, as when a clause that names a constant in a pattern accepts any value, and asks for tools that show and test what a contract means. |
| [75](https://github.com/anthropics/rattle/issues/75) | issue | antt-libraries | The body claims the framework does not guarantee soundness because functions without formal semantics let any inadequate proof pass, but gives no concrete case. |
| [174](https://github.com/anthropics/rattle/pull/174) | pull | antt-checker | Unchecked kernel counts can wrap and skip far-variable class checking, weakening a proof check. |
| [193](https://github.com/anthropics/rattle/issues/193) | issue | rattle-compiler | Nested lambda binders can evade the position check, allowing a contract condition to bind a parameter to the wrong value. |
| [195](https://github.com/anthropics/rattle/issues/195) | issue | antt-checker | Among complaints about the cost of the bootstrap, the single platform and missing features, the body repeats from the project's own documents that an expired cache can verify a false statement. |
| [221](https://github.com/anthropics/rattle/issues/221) | issue | antt-checker | The body says the proof of the proved kernel is not published and cites the project's own record: 591 wrong acceptances by the checker, 31 of them of false statements, 8 still open at release. |
| [227](https://github.com/anthropics/rattle/issues/227) | issue | rattle-compiler | The report claims contracts can be weaker than they appear because pattern names become bindings and warnings are suppressed. |
| [294](https://github.com/anthropics/rattle/issues/294) | issue | antt-checker | The visible report claims that a numeric-looking pattern silently becomes a catch-all binding, weakening the intended proof. |
| [370](https://github.com/anthropics/rattle/pull/370) | pull | antt-checker | The change fixes a false-statement fault and hardens checker verdicts and axiom handling. |
| [376](https://github.com/anthropics/rattle/issues/376) | issue | rattle-compiler | Destructuring patterns can silently bind a macro argument afresh and drop it from a contract. |
| [1440](https://github.com/anthropics/rattle/pull/1440) | pull | antt-checker | The change prevents checks from proceeding with a mixture of stale and newly checked files. |
| [1505](https://github.com/anthropics/rattle/issues/1505) | issue | rattle-compiler | The body shows that the contract of equal_bytes in the zlib example does not promise that the count is the largest, so a result of 0 always satisfies it, and asks whether that is intended. |

### `miscompilation`: a valid program gets the wrong behaviour

| Item | Type | Component | Reason |
|---|---|---|---|
| [88](https://github.com/anthropics/rattle/issues/88) | issue | rattle-compiler | The body says the const-evaluation interpreter never registers the address range of lazy statics, so a new allocation can overlap a live static and an exposed-address cast can resolve to the wrong block. |
| [235](https://github.com/anthropics/rattle/pull/235) | pull | rattle-compiler | The body is empty; the title says the change fixes the overlap of lazy statics in memory, the defect that item 88 reports, inside a change of 267 files whose list the read saw only in part. |
| [250](https://github.com/anthropics/rattle/issues/250) | issue | rattle-compiler | Stage0 compiles valid discriminant calls into calls to an aborting stub, causing programs to terminate incorrectly. |
| [281](https://github.com/anthropics/rattle/issues/281) | issue | rattle-compiler | The report claims optimized unproved code drops operand narrowing and produces incorrect comparison results; comments qualify the reproduction. |
| [328](https://github.com/anthropics/rattle/pull/328) | pull | rattle-compiler | The reference elaborator compiled discriminant calls to an aborting body instead of expanding them. |
| [340](https://github.com/anthropics/rattle/pull/340) | pull | rattle-compiler | The change adds a regression test for optimized inlined integer operations that produce incorrect results. |

### `memory-or-concurrency`

| Item | Type | Component | Reason |
|---|---|---|---|
| [9](https://github.com/anthropics/rattle/issues/9) | issue | x86-model | The body reports a data race on a shared field, timer state leaked to the child runner and a fork inside a threaded process, all in the fork paths of the runner. |
| [102](https://github.com/anthropics/rattle/pull/102) | pull | x86-model | The change makes shared->signal atomic to end a data race between the runner and its watch thread, and clears timer state that a forked runner inherited from its parent. |
| [238](https://github.com/anthropics/rattle/pull/238) | pull | x86-model | The title identifies a host concurrency fix, but the supplied text does not describe the defect or its location. |
| [363](https://github.com/anthropics/rattle/pull/363) | pull | x86-model | The change handles a child lifecycle race that can cause indefinite waits and signals to a reused PID. |

### `security-boundary`: a boundary meant to hold does not

| Item | Type | Component | Reason |
|---|---|---|---|
| [149](https://github.com/anthropics/rattle/issues/149) | issue | antt-checker | The body reports three published RUSTSEC advisories against the serde_json version pinned in antt/Cargo.lock, with reachability checked and a lockfile bump as the fix. |
| [151](https://github.com/anthropics/rattle/issues/151) | issue | x86-model | The body shows that host scripts of the x86 examples kill a PID and pass file names that a confined guest wrote, so a malicious guest can make the host kill a process or move a file elsewhere. |
| [152](https://github.com/anthropics/rattle/issues/152) | issue | x86-model | The body shows that the runner's terminal ioctl denylist lacks TIOCSTI and the guest keeps the user's controlling terminal, so a confined guest can push keystrokes into the user's shell. |
| [153](https://github.com/anthropics/rattle/pull/153) | pull | antt-checker | The change bumps serde_json in antt/Cargo.lock to 1.0.157, which fixes three published RUSTSEC advisories against the pinned version. |
| [211](https://github.com/anthropics/rattle/pull/211) | pull | x86-model | The change prevents guest-controlled files from directing host process signals and file moves outside the output box. |
| [223](https://github.com/anthropics/rattle/issues/223) | issue | antt-checker | A dependency's project file can send unescaped control sequences to the terminal through checker diagnostics. |
| [241](https://github.com/anthropics/rattle/pull/241) | pull | antt-checker | The change escapes untrusted control characters in diagnostics before they reach the terminal. |
| [274](https://github.com/anthropics/rattle/pull/274) | pull | x86-model | The change hardens the guest confinement boundary by adding a terminal input injection ioctl to the deny list. |
| [301](https://github.com/anthropics/rattle/pull/301) | pull | x86-model | The change prevents a guest from supplying an internal signal encoding reserved for the confinement runner. |
| [364](https://github.com/anthropics/rattle/pull/364) | pull | x86-model | The change hardens guest control message parsing that enforces network confinement. |
| [1375](https://github.com/anthropics/rattle/issues/1375) | issue | repository | A joking request to prove that one pull request is the most correct change; its comparison table repeats that the pinned dependencies carry three open advisories, the claim of item 149. |
| [1517](https://github.com/anthropics/rattle/issues/1517) | issue | antt-checker | A submitted project can use a module symlink to make checker diagnostics reveal host files to the submitter. |

## The issues of this fork that the items bear on

The readers named, for each item, the issues of this fork it bears on. HYPOTHESIS.

| Fork issue | What it is about | Items that bear on it |
|---|---|---|
| 19 | Port a Rust system to the fork (the first port) | [118](https://github.com/anthropics/rattle/issues/118), [168](https://github.com/anthropics/rattle/pull/168), [265](https://github.com/anthropics/rattle/issues/265), [335](https://github.com/anthropics/rattle/issues/335), [342](https://github.com/anthropics/rattle/pull/342), [347](https://github.com/anthropics/rattle/issues/347), [1447](https://github.com/anthropics/rattle/issues/1447), [1448](https://github.com/anthropics/rattle/issues/1448), [1449](https://github.com/anthropics/rattle/issues/1449) |
| 20 | Executor, reactor and async I/O in the standard library | [56](https://github.com/anthropics/rattle/issues/56), [264](https://github.com/anthropics/rattle/issues/264), [431](https://github.com/anthropics/rattle/issues/431) |
| 21 | Cryptographic primitives in the library | [348](https://github.com/anthropics/rattle/issues/348), [1447](https://github.com/anthropics/rattle/issues/1447), [1448](https://github.com/anthropics/rattle/issues/1448), [1449](https://github.com/anthropics/rattle/issues/1449) |
| 22 | TLS 1.3 and QUIC for the network stack | none |
| 23 | Serialization: binary framing and JSON | none |
| 24 | Procedural macros (or a macro system) | [99](https://github.com/anthropics/rattle/issues/99), [100](https://github.com/anthropics/rattle/issues/100), [101](https://github.com/anthropics/rattle/issues/101), [117](https://github.com/anthropics/rattle/pull/117), [195](https://github.com/anthropics/rattle/issues/195), [282](https://github.com/anthropics/rattle/issues/282), [310](https://github.com/anthropics/rattle/pull/310), [312](https://github.com/anthropics/rattle/pull/312), [314](https://github.com/anthropics/rattle/issues/314), [315](https://github.com/anthropics/rattle/issues/315), [325](https://github.com/anthropics/rattle/issues/325), [376](https://github.com/anthropics/rattle/issues/376) |
| 25 | Process control: fork, execve and Command | [9](https://github.com/anthropics/rattle/issues/9), [102](https://github.com/anthropics/rattle/pull/102), [224](https://github.com/anthropics/rattle/issues/224), [232](https://github.com/anthropics/rattle/pull/232), [263](https://github.com/anthropics/rattle/pull/263), [264](https://github.com/anthropics/rattle/issues/264) |
| 26 | Host facts: reading /proc without a helper crate | [330](https://github.com/anthropics/rattle/pull/330) |
| 27 | aarch64 target | [3](https://github.com/anthropics/rattle/pull/3), [48](https://github.com/anthropics/rattle/issues/48), [120](https://github.com/anthropics/rattle/issues/120), [212](https://github.com/anthropics/rattle/issues/212), [228](https://github.com/anthropics/rattle/pull/228), [267](https://github.com/anthropics/rattle/issues/267), [317](https://github.com/anthropics/rattle/pull/317), [336](https://github.com/anthropics/rattle/issues/336), [1338](https://github.com/anthropics/rattle/issues/1338) |
| 28 | Package registry and dependency consumption | [56](https://github.com/anthropics/rattle/issues/56), [90](https://github.com/anthropics/rattle/issues/90), [160](https://github.com/anthropics/rattle/pull/160), [185](https://github.com/anthropics/rattle/pull/185), [195](https://github.com/anthropics/rattle/issues/195), [214](https://github.com/anthropics/rattle/issues/214), [223](https://github.com/anthropics/rattle/issues/223), [240](https://github.com/anthropics/rattle/issues/240) |
| 29 | Differential validation: run two builds side by side and compare what they do | [228](https://github.com/anthropics/rattle/pull/228), [335](https://github.com/anthropics/rattle/issues/335), [346](https://github.com/anthropics/rattle/pull/346), [390](https://github.com/anthropics/rattle/pull/390), [391](https://github.com/anthropics/rattle/pull/391), [1165](https://github.com/anthropics/rattle/pull/1165), [1441](https://github.com/anthropics/rattle/issues/1441), [1480](https://github.com/anthropics/rattle/issues/1480) |
| 30 | Baseline: build and test the compiler as published | [13](https://github.com/anthropics/rattle/issues/13), [43](https://github.com/anthropics/rattle/issues/43), [76](https://github.com/anthropics/rattle/issues/76), [116](https://github.com/anthropics/rattle/pull/116), [123](https://github.com/anthropics/rattle/pull/123), [133](https://github.com/anthropics/rattle/issues/133), [195](https://github.com/anthropics/rattle/issues/195), [225](https://github.com/anthropics/rattle/issues/225), [239](https://github.com/anthropics/rattle/issues/239), [250](https://github.com/anthropics/rattle/issues/250), [327](https://github.com/anthropics/rattle/pull/327), [328](https://github.com/anthropics/rattle/pull/328), [336](https://github.com/anthropics/rattle/issues/336), [341](https://github.com/anthropics/rattle/pull/341), [360](https://github.com/anthropics/rattle/pull/360), [361](https://github.com/anthropics/rattle/pull/361), [370](https://github.com/anthropics/rattle/pull/370), [382](https://github.com/anthropics/rattle/pull/382), [385](https://github.com/anthropics/rattle/issues/385), [386](https://github.com/anthropics/rattle/pull/386), [395](https://github.com/anthropics/rattle/pull/395), [443](https://github.com/anthropics/rattle/pull/443), [556](https://github.com/anthropics/rattle/pull/556), [1099](https://github.com/anthropics/rattle/issues/1099), [1337](https://github.com/anthropics/rattle/pull/1337), [1459](https://github.com/anthropics/rattle/pull/1459), [1508](https://github.com/anthropics/rattle/issues/1508), [1511](https://github.com/anthropics/rattle/pull/1511) |
| 31 | Panic handling: unwind or catch_unwind | none |

## Two readers on the same items

The 158 items of parts 1 to 8 were read by a Claude Sonnet model and again by gpt-6.1-terra. They gave the same kind to 136 and the same action to 136. MEASURED. Most of the 22 splits sit between kinds that touch: `tooling` against `frontend-conformance` for fixes of the reader of proof terms, `question-or-design` against `capability` or `documentation`, `ecosystem` or `no-request` for items that only point elsewhere, `no-request` or `build-or-portability` for changes that delete the whole tree. The third reading settled each one by the rule of precedence of the criteria and recorded its reason.

## What the third reading changed

| Item | The reader filed | Now | Why |
|---|---|---|---|
| [50](https://github.com/anthropics/rattle/pull/50) | same kind and action; reason rewritten | `ecosystem`, `context` | The 1776 lines are the whole of the four files that a Windows checkout cannot hold; see the section on pull requests 50 and 54. |
| [54](https://github.com/anthropics/rattle/pull/54) | same kind and action; reason rewritten | `capability`, `context` | The 1776 lines are the whole of the four files that a Windows checkout cannot hold; see the section on pull requests 50 and 54. |
| [62](https://github.com/anthropics/rattle/issues/62) | kind `tooling` | kind `build-or-portability` | The two readers split between tooling and build-or-portability; rule 6 takes the kind that comes first. |
| [72](https://github.com/anthropics/rattle/issues/72) | action `context` | action `candidate` | Contested item. The first reader could not open the link and filed the item as too vague to act on. The session opened the link on 2026-12-21 and read the description of the index; the table of results is drawn by a script and was not read. |
| [76](https://github.com/anthropics/rattle/issues/76) | kind `ecosystem`, component `none` | kind `performance`, component `bootstrap-or-build` | The first reader gave ecosystem, the second performance. The time of the bootstrap is a technical claim (rule 2) and performance comes first (rule 6); it repeats what upstream documents, so the action is context. |
| [113](https://github.com/anthropics/rattle/issues/113) | kind `question-or-design`, action `context` | kind `performance`, action `candidate` | The first reader gave question-or-design. The body carries measurements, and performance comes first in the order of kinds (rule 6). |
| [195](https://github.com/anthropics/rattle/issues/195) | same kind and action; reason and confidence rewritten | `soundness`, `check-here` | The claim restates the project's own record and shows no new case. |
| [199](https://github.com/anthropics/rattle/pull/199) | kind `tooling`, action `candidate`, component `repository` | kind `no-request`, action `none`, component `none` | The first reader gave tooling from a comment. Nothing in the item says what the change does. |
| [221](https://github.com/anthropics/rattle/issues/221) | same kind and action; reason rewritten | `soundness`, `check-here` | The reason now gives the counts from the project's own record that the body cites. |
| [225](https://github.com/anthropics/rattle/issues/225) | same kind and action; evidence rewritten | `ecosystem`, `context` | The evidence was a placeholder character of the empty body; it now comes from the comment that the reason describes. |
| [235](https://github.com/anthropics/rattle/pull/235) | kind `memory-or-concurrency` | kind `miscompilation` | The first reader gave memory-or-concurrency from the title. Item 88, which reports the defect, is read as miscompilation, and a fix takes the kind of what it fixes. |
| [280](https://github.com/anthropics/rattle/issues/280) | same kind and action; evidence rewritten | `project-policy`, `context` | The body only says 'as in the title'; the evidence comes from the title. |
| [352](https://github.com/anthropics/rattle/issues/352) | kind `miscompilation`, action `check-here`, component `rattle-compiler` | kind `no-request`, action `none`, component `none` | The first reader gave miscompilation, taking the joke as a report. |
| [357](https://github.com/anthropics/rattle/issues/357) | kind `soundness`, action `check-here`, component `antt-checker` | kind `no-request`, action `none`, component `none` | The first reader gave soundness, taking the joke as a report. |
| [397](https://github.com/anthropics/rattle/issues/397) | kind `memory-or-concurrency`, action `check-here`, component `rattle-compiler` | kind `no-request`, action `none`, component `none` | The first reader gave memory-or-concurrency, taking the joke as a report. |
| [506](https://github.com/anthropics/rattle/issues/506) | kind `soundness`, action `check-here`, component `rattle-compiler` | kind `no-request`, action `none`, component `none` | The first reader gave soundness, taking the parody as a report. |
| [1375](https://github.com/anthropics/rattle/issues/1375) | same kind and action; reason and confidence rewritten | `security-boundary`, `check-here` | Kept as security-boundary because the body repeats a claim that can be checked (rule 2); item 149 is the report itself. |
| [1474](https://github.com/anthropics/rattle/issues/1474) | kind `capability`, action `context`, component `rattle-library` | kind `no-request`, action `none`, component `none` | The first reader gave capability. |
| [1488](https://github.com/anthropics/rattle/pull/1488) | kind `project-policy`, action `context`, component `repository` | kind `no-request`, action `none`, component `none` | The first reader gave project-policy. Changes that delete the whole tree with no technical content are read as no-request, as items 126 and 137. |
| [1497](https://github.com/anthropics/rattle/issues/1497) | kind `capability`, action `context` | kind `no-request`, action `none` | The first reader gave capability. |
| [1505](https://github.com/anthropics/rattle/issues/1505) | same kind and action; reason and confidence rewritten | `soundness`, `check-here` | A question about a contract that promises less than the name of the function suggests; soundness comes first in the order of kinds. |
| [1510](https://github.com/anthropics/rattle/issues/1510) | kind `miscompilation`, action `check-here`, component `rattle-compiler` | kind `no-request`, action `none`, component `none` | The first reader gave miscompilation, taking the joke as a report. |

## Upstream pull requests 50 and 54

- Pull request 50 adds 411 lines and removes 1,776 in 11 files; pull request 54 adds 779 and removes 1,776 in 17 files. Besides example code of their own, both remove the same four files, and neither body mentions it. VERIFIED on the forge's API, 2026-12-21.
- The four files hold exactly 1,776 lines in this fork's tree at commit `64f9a69c4`. MEASURED.

| Path | Lines in this fork | Why Windows cannot hold it |
|---|---|---|
| `antt/crates/antt-refiner/src/con.rs` | 1,486 | CON is a reserved device name |
| `antt/mathlib/third_party/mathlib/src/Names/Con.antt` | 97 | CON is a reserved device name |
| `antt/port/cubical/overrides/Cubical.Hits.Pushout.Properties/pushout_iso*.antt` | 1 | `*` is not allowed in a file name; the file is a symbolic link |
| `antt/third_party/cubical/overrides/Cubical.Hits.Pushout.Properties/pushout_iso*.antt` | 192 | `*` is not allowed in a file name |

- These are the four paths of the tree that a Windows file system cannot hold. A checkout on Windows leaves them out of the working tree, and a commit made from the whole tree there records them as deleted. This fork's own checkouts on Windows meet the same four paths. VERIFIED.
- HYPOTHESIS: both changes were committed from a Windows checkout, and the removal is an accident of the file system. It explains a removal that matches the four files to the line and that neither body mentions; nothing in the items says what the authors meant. The read files both changes by what they add.
- Pull requests 49, 57, 1459 and 1509 each touch one of the four paths. VERIFIED, with one limit: the listing cut the file lists of 34 pull requests, so others may touch them too.

## What this note could not determine

- Whether any defect filed `check-here` exists in this fork's tree. The read says where to look. UNKNOWN.
- How right the lines are that only one model read: 304 of the 516 lines had no second or third reading. The agreement of the two readers on parts 1 to 8 (86% on the kind) is the only measure of it, and the third reader is a language model too.
- What 6 bodies say past 12,000 characters (items 98, 221, 227, 294, 1480, 1495), what 274 items say in comments the readers did not see, and the whole list of files of 34 pull requests.
- What the linked pages say. Links were not followed, except the one of item 72, opened on 2026-12-21; its table of results is drawn by a script and was not read.
- Items opened after 2026-12-21 at 08:18 UTC.

A line that is wrong can be corrected: open an issue in this repository with the item number, written without a number sign, and what the item says. A correction goes into the data with its reason, as the corrections above did.
