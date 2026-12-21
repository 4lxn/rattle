# Changelog

Changes of the Guizo fork. The base, Rattle, has no changelog and no release. The format follows "Keep a Changelog", and the project has no release yet, so no version numbers.

## Unreleased

### Added

- The fork itself, on upstream commit `3237c1496bb7566637d2bacf51c67d8c984d4e56`, tagged `rattle-base-3237c149`, with the mirror branch `upstream-main`.
- The fork's rules for people and agents, in `guizo/AGENTS.md`.
- The charter, status, roadmap, known limitations, architecture, threat model, security properties, trusted base, testing, verification and benchmark pages, under `guizo/docs`.
- Policies for divergences, upstreams, ports and licences.
- Five decision records.
- A registry of 41 upstream projects, checked on the forge, with a snapshot.
- Tools: registry check, provenance guard, leak scan, link check and upstream watch, with unit tests.
- Workflows: `guizo-checks`, `antt-build`, `bootstrap-probe` and `upstream-watch`.
- An inventory of the base in eight topics, all written and one reviewed by a second reader.
- The first measurement: the AnTT checker built from source on a free hosted machine in 760 seconds, with its raw record under `guizo/measurements`.
- A smoke test of the built checker that requires a false statement to be refused for the right reason, and a test of that smoke test.
- Community files: contributing guide, security policy and code of conduct.
- The first proof of the fork, under `guizo/proofs/replay-window`: a model of an anti-replay window in AnTT. It never accepts a counter twice, answers every counter as a receiver that remembers all it accepted and refuses a counter that is in the list or more than `W` below the largest in it, and needs only its top and `W + 1` bits. It is a proof about a model: no program follows it yet. A run that built the checker from source accepted it, which makes its statements FORMALLY PROVEN by the project's definition. The evidence is in `guizo/docs/VERIFICATION.md`.
- A gate for proofs in the workflow `antt-build`: every project of `guizo/proofs` must be accepted without the cache, declare no axiom, and carry a false twin that the checker refuses for the right reason. A test of that gate runs in `guizo-checks`.
- Two more measured builds of the checker, 759 and 749 seconds, with their raw records. The three binaries differ in their bytes.
- A fourth measured build of the checker, 939 seconds, in the run that first gave the proof and its eight broken versions to a checker built in the same run. Its binary differs from the other three in its bytes.
- The first complete bootstrap of the compiler by the project: one run on a free hosted machine with 4 logical processors and 15.3 GiB of memory, from nothing and without interruption, in 14,682 seconds, with stages 4 and 5 equal. Its raw record is under `guizo/measurements`. The binary is not confirmed: nobody has run it outside the run that built it, no second build exists yet to compare its checksum with, and peak memory was not recorded.
- An input `clean` for the workflow `bootstrap-probe`, which starts a run from nothing. Without it a run takes the state of the last one, and after a complete run it builds nothing. The record of a run now lists the checksum of every file the stages wrote.
- The record of a second run of the bootstrap from nothing, which did not finish: its limit of 320 minutes ran out in stage 2, on a machine where stage 1 took 16,432 seconds against 11,061 in the first run. It built no compiler, so no second build confirms the first yet. A run that goes on from its saved state was started.
- The record of a second build of the compiler, resumed from the state of the run that did not finish: stages 2 to 5, built again on a third processor model, gave a compiler with the SHA-256 of the first, and the lists of checksums of the two builds agree on all 3,147 files. The list of the first build was written by a run that restored its saved state and built none of stages 1 to 5. The record of the 280 steps of stage 1 in the two runs from nothing, side by side.
- The script of the bootstrap records the memory and the swap of each stage in `memory.tsv`, does not begin one of stages 2 to 5 without 1.5 times the seconds that stage took in the first run, and can give up after a slow stage 0 without saving its state. The workflow `bootstrap-probe` gained the inputs `stage0_limit_seconds` and `retry_runs`, and prints the key of the state it restored. A test of the script, with a stand-in for the upstream schedule, runs in `guizo-checks`.
- A read of all 516 issues and pull requests of the upstream tracker, listed on 2026-12-21, by language models against written criteria: what each item is and what the fork does with it. The note, the criteria and one line per item are under `guizo/docs/research`, and the data, with every correction and its reason, under `guizo/measurements`.
- A note on which of the 12 upstream items of kind `soundness` the fork's tree has, found by reading the code and upstream's own documents, with the line for each, in `guizo/docs/research/04-upstream-defects-in-the-fork.md`. Nothing was reproduced, and no fix was taken.
- The same note for the 22 upstream items of kinds `miscompilation`, `memory-or-concurrency` and `security-boundary`.
- A check of commit identities, `identity-check`, in `guizo-checks`: it fails when a commit made after the upstream base has an author or committer address outside the domains the policy allows, and it names the commit, never the address.
- A gate for broken versions of a model, in the workflow `antt-build`: `guizo/ci/antt-broken.sh` applies each change kept in the folder `broken` of a proof project to a copy of the project, and the checker must refuse the copy for the reason its file names. The first proof has eight broken versions. A test of that gate runs in `guizo-checks`.
- A command, `bootstrap-record`, that drafts the fields of the record of a run of `bootstrap-probe` that come from the run, from its log, its artifact and the JSON of the run, and checks a written record against them. The four records so far were made by scripts outside the repository, and the drafts of all four agree with them.

- A workflow, `upstream-tests`, that runs the tests of four upstream items on a copy of the base's sources, with a pull request's changes applied to the copy and never to the tree, and a command, `upstream-tests`, that reads what it left into one record. Its first run, recorded under `guizo/measurements`, reproduced the reports of items 193, 376 and 1440, and showed that the test of pull request 174 cannot fail on the base.
- A check, `windows-paths`, in `guizo-checks`: it refuses a tracked path that Git for Windows cannot check out, and knows the four that the base has. Its rules are translated from the check of Open Rattle, a community fork of Rattle, which joins the registry of upstreams.
- A leak scan of each commit after the base, `leak-scan --commits`, in `guizo-checks`: it reads every line that a commit added, so a secret that a later commit removed is still found. One finding that the public history already holds, an address of a reserved test domain, is known by its commit. The idea comes from Open Rattle.
- A workflow, `antt-recheck`, that checks AnTT's standard library into an empty cache and then has the proved kernel check every item of it again, with a control that must fail. Its steps are translated from Open Rattle.
- The workflow `antt-recheck` runs on Linux on ARM64 too, where it builds the checker, checks the library and checks it again with the proved kernel. The lane comes from Open Rattle.
- The evidence for the proofs of AnTT's library: two runs of `antt-recheck` that built the checker themselves, on x86-64 and on ARM64, with their raw records. They add a fifth build of the checker on x86-64, 976 seconds, and the first on ARM64, 563 seconds, to the benchmarks.
- A check of the citations of the project's pages, `citation-check`, in `guizo-checks`: each cited file must exist and hold the cited lines, and a quoted text beside a citation is looked for in those lines. It found 12 defects in the inventory, each checked against its source and fixed, and two citations of a temporary copy in a research note.
- A tool, `recheck-record`, that drafts the record of a job of `antt-recheck` from its log, its artifact and the JSON of its run, reads in the log where the binaries came from, and with `--compare` says where a written record disagrees.
- A second build of the checker on ARM64, 603 seconds on a Neoverse-V3, by the ARM64 lane of `antt-recheck`, with its record. It gave a binary of the same size as the first on ARM64 and other bytes.

### Changed

- `AGENTS.md` gained a section that points at the fork's rules. This is the only change to an upstream file.
- The history of `main` was rewritten once, on 2026-12-20: four commits were recreated with the same trees, to correct the author field of one merge commit. The records of the runs keep the identifiers of the commits as they were, and `guizo/docs/VERIFICATION.md` maps them to the new ones.
- The statements of the first proof were read a second time, by an AI agent that wrote none of them and tried to refute them. It found no false statement. It corrected three sentences on the page of the proof and the one-line description of its third theorem on four other pages, and it added two limits to the page: a tolerance that changes, and what a caller gives away when it offers a counter that it has not authenticated. No person has read the statements yet.
- Two records of the bootstrap were corrected in the field `conclusion`: the first lacked it, and the second had a sentence in it, now in `conclusion_is`.
- Two citations in topic 06 of the inventory ran one line past the end of `x86-model/x86-user/docs/COVERAGE.md`. They now end at its last line, 235.
- `guizo/ci/machine-facts.sh` names the processor on Linux on ARM64 too, through `lscpu`, and prints the machine's architecture. It no longer prints an answer about AVX2 on a machine that is not x86-64. `antt-recheck` also runs when a script it calls changes.
- The record of the ARM64 lane of run 50809549345 of `antt-recheck` said that the input `clean` had been given. The run was for a pull request, looked in the cache and found nothing, and the record now says so. The record of run 50807141488 gained the lane, the job and the machine, which its log holds.
- Topic 08 of the inventory, on licences and provenance, was read in part by a second, adversarial reader of another model family. Of the 31 claims it returned, 12 were wrong or imprecise. Each was checked at its source and corrected, and the file ends with a `Review` section that lists them and what was not reviewed.
- Topic 04 of the inventory, on the standard library, the runtime and the system interface, was read in full by a second, adversarial reader of another model family, asked by ranges of lines. It returned 351 claims: 235 confirmed, 62 imprecise, 13 wrong and 41 that it could not check. Each of the 75 wrong or imprecise ones was checked at its source, and 68 led to 51 corrections in 78 lines. The file ends with a `Review` section that lists them, the seven objections that were not accepted and what was not reviewed. `guizo/docs/KNOWN_LIMITATIONS.md` and `guizo/docs/ROADMAP.md` repeated some of the corrected facts and were corrected with it.
- Topic 03 of the inventory, on the backends, the bootstrap and the trusted base, was read in full by a reader of the same kind, asked by ranges of lines. It returned 380 claims: 279 confirmed, 75 imprecise, 6 wrong and 20 that it could not check. Each of the 81 wrong or imprecise ones was checked at its source, and 66 led to 46 corrections in 61 lines. The file ends with a `Review` section that lists them, the fifteen objections that were not accepted and what was not reviewed, and it is no longer marked as a draft. `guizo/docs/STATUS.md`, `guizo/docs/KNOWN_LIMITATIONS.md` and `guizo/docs/ROADMAP.md` said that hand written assembly could use AES, SHA or ADX instructions, which the source denies, and were corrected.

### Not changed

- The language, the compiler, the libraries, the proofs, the checker and the machine model are exactly as upstream published them.
