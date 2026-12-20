# Threat model of the project

This page is about the fork as a project: its source, its claims and what it will publish. The threat model of a verified program is upstream's, inherited unchanged: [rattle/docs/THREAT_MODEL.md](../../rattle/docs/THREAT_MODEL.md) and its details.

## What is protected

| Asset | Why |
|---|---|
| The source and its provenance | People will build tools for the safety of others on it. A silent change, or third party code passed as the fork's own, breaks that. |
| The truth of the project's claims | A property announced and not demonstrated is worse than no property. |
| What the project publishes | Binaries and proofs, once it publishes any. Today it publishes none. |
| The people who use and contribute | No user data is collected by the project. Nothing in the repository should identify a person who did not choose to be named. |

## Who could harm it

| Adversary | What they would try |
|---|---|
| A hostile contributor | A change that weakens a proof, a specification or a guard while looking harmless. |
| A compromised dependency or action | Code that runs in a workflow or lands in a build. |
| Someone with access to a cache | A stale or forged cached result that makes a false claim pass. |
| A hostile or mistaken upstream change | A new upstream commit merged without reading. |
| An impersonator | A copy of the project that claims its name and its guarantees. |
| The project itself | Overstated claims, skipped checks, a test removed to get a green build. An AI agent writing confident text that nobody checked. |

## What exists today

| Threat | Mitigation | Limit |
|---|---|---|
| Silent change to upstream files, lost notices | The provenance guard on every change. | It compares text. It cannot judge intent. |
| Compromised action | Actions pinned by commit hash. Workflows start from read only permissions. | The pinned code itself is not audited. |
| Secrets in the repository | The leak scan on every change. Workflows use no secret besides the forge's own job token. | Generic patterns only. |
| Forged cache | Caches are keyed by the hash of the source they came from, and a cached result is never evidence for a claim. | The forge's cache is still trusted for speed. |
| Hostile upstream change | `upstream-main` only moves forward, and the watch fails the day upstream moves, so a person reads the change before it is merged. | Reading is manual. |
| Overstated claims | Every fact carries a label. A status page that says what is not done. | Labels are only as honest as their author. |

## Not mitigated yet

- One maintainer and one account. Its compromise compromises the project.
- Commits and tags are not signed.
- No independent machine reproduces what the workflows build.
- No second person reviews changes.
- Most of the text and code of the fork was written by AI agents under the owner's direction. Review by people is the missing control, and the adversarial review of the inventory has not happened yet.

## Reporting

See [SECURITY.md](../../SECURITY.md).
