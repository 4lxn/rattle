# 0005. Continuous integration without cost, with pinned actions and least permissions

- Status: Accepted. [0008](0008-a-compiler-to-download.md) limits the last words of item 6 to releases that are not pre-releases.
- Date: 2026-12-20

## Context

- Upstream has no continuous integration (INVENTORY, [inventory/07-build-test-tooling.md](../inventory/07-build-test-tooling.md)).
- The owner asked for minimal central cost, and for no paid service without authorization.
- Upstream warns that caches are trusted: a stale or forged cache can make a false claim pass (`README.md:75`, `rattle/docs/THREAT_MODEL.md:53`).
- A full bootstrap is documented at four to six hours on 12 cores with 32 GiB (`rattle/README.md:55`), more than a free hosted machine offers.

## Decision

1. Workflows run on the forge's free hosted machines for public repositories. The machine label comes from a repository variable with a hosted default, so another machine can be used without editing a workflow.
2. Every action is pinned to a full commit hash, with the version in a comment.
3. Every workflow starts from read only permissions and adds only what a job needs.
4. Cheap checks gate every change: the tools' tests, the registry, the provenance guard, the leak scan, links and shell syntax.
5. The build of AnTT runs on every change that touches it and records time and peak memory, so the numbers in the documents are measured, not quoted.
6. The bootstrap of the compiler is a manual, experimental probe. It is not a gate, and nothing it produces is a release.
7. A cache may speed up a job. A cached binary or proof is never the evidence for a claim: evidence comes from a job that built from source in that run, or from two independent builds that agree.

## Consequences

- Every pull request gets the guards for free.
- The baseline of the compiler still needs a bigger machine or a successful probe. See [STATUS.md](../STATUS.md#blocked).
- Pinned actions need updating by hand or by a bot. That cost is accepted for the protection it gives.

## Alternatives

- Larger hosted machines. Rejected for now: they cost money, which needs the owner's authorization.
- Trusting a cached compiler across runs as a baseline. Rejected: upstream's own warning about caches.
