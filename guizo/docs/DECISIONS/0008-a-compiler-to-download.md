# 0008. The compiler can be downloaded, as a pre-release that says what it is

- Status: Accepted. It limits the words "nothing it produces is a release" of [0005](0005-continuous-integration-without-cost.md), item 6, to releases that are not pre-releases.
- Date: 2026-12-23

## Context

- To try the language one has to build the compiler first. Upstream says that this takes four to six hours on 12 cores with 32 GiB (DOCUMENTED UPSTREAM, `rattle/README.md:55`). After that, a program is built and proved with Bazel.
- rattleup, a project whose repository is gone since 2026-12-24, showed that it need not be so: it publishes the compiler of the base with the library, proved and compiled, and proves a small program in seconds without Bazel (VERIFIED on 2026-12-23, by its sources and its releases). That compiler is the one of the base. It has none of the corrections of this fork, and among those are five by which AnTT no longer accepts a false statement.
- The fork builds its own compiler in less than an hour on a free machine, when it is given a compiler for stage 1 (MEASURED, [run 51362889221](https://github.com/cfigueiroa/guizo/actions/runs/51362889221), [record](../../measurements/compiler-correction-run-51362889221.json)). The one given is the fork's own build of the base, which was made from nothing. A build from nothing of the sources with the corrections has not been done. It takes a bigger machine, or many runs of a free one.
- What a run leaves on the forge expires after 90 days, and one has to be signed in to fetch it.

## Decision

1. The compiler is published on the releases of this repository, each marked as a pre-release, with a version such as `v0.1.0-alpha.1`.
2. What is published says what it is, on its page and in its file `BUILD-INFO`: the commit, the run that built the compiler, the run that packed it, the checksums, and that the compiler was not built from nothing.
3. Only the workflow `toolchain` publishes. It takes a compiler from an earlier run, and stops unless the three folders of sources, `rattle`, `antt` and `x86-model`, are the very ones that this compiler was built from. It proves the logic and the library with it, and packs them.
4. Nothing is published unless the archive, installed on systems other than the one that packed it, proved a program there, ran it, and refused it with a mistake in it by the name of the promise that the mistake breaks.
5. A release that is not a pre-release needs a compiler that was built from nothing, out of the sources that it is released with. That is what stays of item 6 of record 0005.
6. A published compiler is no evidence for a statement of this project. Evidence comes from a run that built from source, as item 7 of record 0005 says.

## Consequences

- Whoever wants to try the fork needs a minute and about 4 GB of disk, and no account.
- A verdict of the downloaded compiler rests on that compiler, on the machine that packed it and on the forge. The signed statement of the forge says which run made an archive, and from which commit. It does not say that the run was honest.
- A change in `rattle`, `antt` or `x86-model` makes the next pre-release wait for a compiler of its own. The workflow `compiler-correction` builds it.
- What is published stays. A bad one is replaced by one with a higher number, and its page says why.
- What the page of the toolchain says is tried before it is published: `try.sh` takes the commands out of the page and runs them.

## Alternatives

- Wait for a build from nothing. Rejected for pre-releases: until then nobody could try the corrections, and the page says what is missing.
- Send people to the package of rattleup. Rejected: it has the compiler of the base. Its way of packing is taken over here, with its authors named.
- A container image. Not now: the archive works in the containers of three systems, and an image would be a second thing to keep in step.
- Packages for each distribution. Rejected for now: each asks for its own form, and the archive needs nothing that they do not all have.
