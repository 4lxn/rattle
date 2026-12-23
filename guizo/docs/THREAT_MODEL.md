# Threat model of the project

This page is about the fork as a project: its source, its claims and what it publishes. The threat model of a verified program is upstream's, inherited unchanged: [rattle/docs/THREAT_MODEL.md](../../rattle/docs/THREAT_MODEL.md) and its details.

## What is protected

| Asset | Why |
|---|---|
| The source and its provenance | People will build tools for the safety of others on it. A silent change, or third party code passed as the fork's own, breaks that. |
| The truth of the project's claims | A property announced and not demonstrated is worse than no property. |
| What the project publishes | A compiler with its proved library, the script that installs it, and a site that checks proofs in the reader's browser. Whoever changes one of them runs code on someone's machine, or shows a verdict that no checker gave. |
| The people who use and contribute | No user data is collected by the project. Nothing in the repository should identify a person who did not choose to be named. |

## Who could harm it

| Adversary | What they would try |
|---|---|
| A hostile contributor | A change that weakens a proof, a specification or a guard while looking harmless. |
| A compromised dependency or action | Code that runs in a workflow or lands in a build. |
| Someone with access to a cache | A stale or forged cached result that makes a false claim pass. |
| A hostile or mistaken upstream change | A new upstream commit merged without reading. |
| An impersonator | A copy of the project that claims its name and its guarantees. |
| Someone who can change what is published | Another archive or another installer under the same address. |
| Whoever wrote the proof or the program that a reader opens | A text that makes the checker or the compiler accept what is false, or that never lets it end. |
| The project itself | Overstated claims, skipped checks, a test removed to get a green build. An AI agent writing confident text that nobody checked. |

## What exists today

| Threat | Mitigation | Limit |
|---|---|---|
| Silent change to upstream files, lost notices | The provenance guard on every change. | It compares text. It cannot judge intent. |
| Compromised action | Actions pinned by commit hash. Workflows start from read only permissions. | The pinned code itself is not audited. |
| Secrets in the repository | The leak scan on every change. Workflows use no secret besides the forge's own job token. | Generic patterns only. |
| Forged cache | Caches are keyed by the hash of the source they came from, and a cached result is never evidence for a claim. | The forge's cache is still trusted for speed. |
| Hostile upstream change | `upstream-main` only moves forward, and the watch fails the day upstream moves, so a person reads the change before it is merged. | Reading is manual. |
| Overstated claims | Every fact carries a label. A status page that says what is not done. The numbers that pages repeat are compared with the records that they come from. | Labels are only as honest as their author. |
| A changed archive | The installer has the SHA-256 of each archive written in it, and stops at any other. The forge signs a statement of the run and the commit that made an archive, which [anyone can check](../toolchain/README.md#how-it-was-made). | The installer and the archives stand behind one account, which can change both. Only the statement tells, to whoever asks for it. |
| A changed installer | The workflow `published` installs each week what the site offers, by the line of its page, and compares the installer of the site with that of the release. | Once a week, and from the same account. |
| A dependency with a known hole | The workflow `advisories` asks each week which published advisories fit the Rust packages that the tree pins. | It finds what others have published. No one here has audited those packages. |
| A proof that attacks the page that checks it | The page loads nothing from elsewhere, and its policy lets it connect to its own address alone. The checker is WebAssembly in a worker, with no file and no network. What a reader writes is not sent anywhere. | A proof can keep the browser busy until its reader stops it. |
| A proof or a program that makes a false statement pass | Corrections of the faults that are known, each with a test that fails without it. | More are known and open ([KNOWN_LIMITATIONS.md](KNOWN_LIMITATIONS.md)). A verdict on the work of someone who may want to deceive is not enough. |

## Not mitigated yet

- One maintainer and one account. Its compromise compromises the project.
- Commits and tags are not signed.
- No one outside the project has built the compiler that it publishes. Other people have built the one that it started from, with the same bytes ([table](TRUSTED_COMPUTING_BASE.md#the-compiler-of-the-base-built-by-other-people)).
- A release can be changed after it was published, by whoever has the account.
- No second person reviews changes.
- Most of the text and code of the fork was written by AI agents under the owner's direction. Review by people is the missing control, and the adversarial review of the inventory has not happened yet.

## Reporting

See [SECURITY.md](../../SECURITY.md).
