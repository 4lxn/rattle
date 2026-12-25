# 05: An outside reading, and what came of it

On 2026-12-25 somebody read the site and the repository as a judge of the state of the art would, and wrote ten criticisms and ten changes to make first. This note answers each one: whether it holds, by what evidence, and what was done. Where it says "was there already", the reader had not found it, which is a fault of the pages too.

Before anything was written, the work of others was read for something to take. The last table has what was looked at.

## The criticisms

| Criticism | Verdict | Evidence, and what was done |
|---|---|---|
| 1. Correcting single faults of the checker does not show that it accepts no false statement. The whole class has to be searched. | Holds in part | Upstream searched the kernel, and keeps a [record](../../../antt/docs/soundness-record.md) of what it found. What was missing here is a search that goes on. Both kernels are now asked about changed terms each week, with a new seed. In the first run they agreed on 91,474 ([TESTING.md](../TESTING.md#what-runs-each-week-from-the-tests-of-other-projects)). That search does not reach the reading of names, where E302 was: [issue 118](https://github.com/cfigueiroa/guizo/issues/118) is about it. |
| 2. The front end is trusted, so what is proved may not be what was written. | Holds | The pages said so already. What was missing is how often it happens. Of 67 documented faults with a program, 43 showed in the compiler of the base and 29 show in the one that Guizo publishes. A check of the translation itself is [issue 117](https://github.com/cfigueiroa/guizo/issues/117). |
| 3. The trusted base must be listed, measured and made smaller. | Holds in part | The [list](../TRUSTED_COMPUTING_BASE.md) was there, with a reason for each part. Its size was not, and is now [counted](../TRUSTED_COMPUTING_BASE.md#how-large-it-is) again at each `refresh`. It has not become smaller. A check of a verdict apart from the compiler is [issue 120](https://github.com/cfigueiroa/guizo/issues/120). |
| 4. Surviving `kill -9` is not surviving a loss of power, and a proved decision is not a proved system. | Holds for the first page | The [page of that program](../../programs/machines/README.md) said that Linux and the disk are trusted. The first page of the site did not, and does now. |
| 5. Memory safety is only the beginning: data races, protocols, secrets and faults matter too. | Holds in part | A proof already covers data races, since undefined behaviour is excluded for any schedule of threads (DOCUMENTED UPSTREAM, `rattle/docs/THREAT_MODEL.md:9-17`), and a contract can say what a program does, as those of [twelve programs](../SECURITY_PROPERTIES.md#about-programs) do. Time and secrets can't be stated: [issue 121](https://github.com/cfigueiroa/guizo/issues/121). |
| 6. Nobody has shown independently that it is fast. | Holds | It is measured now, with the programs of another project, and [Guizo is slower in most rows](../BENCHMARKS.md#the-programs-that-it-makes-next-to-those-of-rust-and-c). The site had never said that upstream's goals were met here. |
| 7. Linux on x86-64 alone is not enough. | Holds, and was known | [Issue 27](https://github.com/cfigueiroa/guizo/issues/27) is about ARM64. The checker runs there already, and the compiler has one target. A second one needs a second model and a second proof of the backend, so it is not work of weeks. |
| 8. Proofs cost people too much. | Holds in part | `guizo check` names each open goal and says where its answer goes, and the compiler finds easy proofs by itself. Its words are still hard, and it gives no counterexample: [issue 119](https://github.com/cfigueiroa/guizo/issues/119). |
| 9. `curl \| sh` should not be the only way that is shown. Releases need checksums, provenance, pinned dependencies and a bill of materials. | Holds in part | The checksums, the signed provenance and the pinned actions were there, and `published` checks the first two each week. The bill of materials was not. From the next release it is one of its files. The page for installing now shows how to check the archive before anything of it runs. |
| 10. Correcting Rattle is no identity. | Refuted as a defect, kept as a warning | The [charter](../PROJECT_CHARTER.md) says what the project is for, and the [roadmap](../ROADMAP.md) what a privacy network needs from the language. Corrections come first because a proof is worth what its checker is worth. |

## The changes

| Change | Verdict |
|---|---|
| 1. One page of guarantees | Done: [GUARANTEES.md](../GUARANTEES.md). What it says stood on four pages before. |
| 2. A lasting test for each known fault | Was there already for each corrected fault: [corrections.toml](../../registry/corrections.toml) names the tests, and `corrections` shows that they fail without the correction. New: the programs for faults that are not corrected, asked each week, so that one that is gone can't come back unseen. |
| 3. A strict mode that fails closed | Was there already, and it is what `guizo prove` does. It writes no program when a goal is open or an axiom was not allowed. `guizo build` checks nothing, and says so. |
| 4. A laboratory of benchmarks | Begun: each week, on a free machine, with the raw times kept. The time of builds and of memory in it is not there yet. |
| 5. A distribution that can be checked | Done but for one part: nobody outside the project has built the published compiler. |
| 6. Fuzzing that goes on | Begun with the kernels. The elaborator is [issue 118](https://github.com/cfigueiroa/guizo/issues/118). |
| 7. Better messages | [Issue 119](https://github.com/cfigueiroa/guizo/issues/119) |
| 8. A watch over the upstreams | Was there already: `upstream-watch` runs daily over [the registry](../UPSTREAMS.md), and [followed.toml](../../registry/followed.toml) has what was decided about each fork. |
| 9. A library with contracts | Under way as issues [20](https://github.com/cfigueiroa/guizo/issues/20), [21](https://github.com/cfigueiroa/guizo/issues/21) and [22](https://github.com/cfigueiroa/guizo/issues/22). |
| 10. A formal front end | [Issue 117](https://github.com/cfigueiroa/guizo/issues/117), as a check of each translation first. A semantics of the whole language is work of years, and is not promised. |

## What was looked at before writing

| Project, at the commit that was read | License | What was done with it |
|---|---|---|
| [SuarezPM/RATTLEd](https://github.com/SuarezPM/RATTLEd/tree/216b618d90c4), its TwinRattle | Apache-2.0 | Its programs are run as they are, and three functions were adapted |
| [Mukkandi-Sridhar/rattle-specgap](https://github.com/Mukkandi-Sridhar/rattle-specgap/tree/ca9ef6f6a202) | Apache-2.0 | Run as it is |
| [CS21B043/rattle-bench](https://github.com/CS21B043/rattle-bench/tree/c7b12ae7dd47) | Apache-2.0 | Run as it is |
| `antt/tools/front-page/counts.py` of the base | Apache-2.0 | Its rule for a line of code |
| `.github/scripts/trusted_base.py` of [Open Rattle](https://github.com/openrattleorg/rattle) | Apache-2.0 | Not taken. It asks for a reason when a trusted file changes, and [policy.toml](../../registry/policy.toml) asks for one for each file of the base |
| `rattle/bootstrap/notices.sh` of the base | Apache-2.0 | The bill of materials is made from its list |
| cargo-cyclonedx and syft | Apache-2.0 | Not taken. They read what Cargo builds, and Cargo does not build this compiler: they would miss musl, the library of Rust and the base itself |
| [actions/attest](https://github.com/actions/attest) | MIT | Signs the bill of materials |

## What this note could not determine

- Whether the faults that are gone are gone for every program, and not only for the one that asks about each.
- How the compiler does with programs that other people did not choose as a benchmark.
- What a person who audits the kernel would find.
