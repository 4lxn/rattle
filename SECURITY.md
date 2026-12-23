# Security policy

## Read this first

Guizo is not ready to protect anyone. Its base is published by upstream as a research preview that is not security audited and has known holes, and the fork has built the base's compiler from nothing twice, with the same bytes but the second time in two runs, and has run upstream's own tests of it once, with one list still without an answer. See [known limitations](guizo/docs/KNOWN_LIMITATIONS.md). Do not deploy it, and do not use it to verify code you do not trust.

## Reporting a vulnerability

Report privately through the forge: open the **Security** tab of this repository and choose **Report a vulnerability**. Please do not open a public issue or pull request for a vulnerability.

Include what you can of:

- What is affected: a file, a proof, a workflow, a document that claims too much.
- How to reproduce it, with the commit.
- What an attacker gains.
- Whether it is already public.

The project has one maintainer. There is no guaranteed response time yet, and saying otherwise would be a promise the project cannot keep. Reports are read, and a fix or an honest "known, not fixed" will follow.

## What counts

| In scope | Examples |
|---|---|
| A way to make a false statement pass as proved | A hole in the checker, the program logic or a build rule. |
| A wrong claim in the fork's documents | A property listed as demonstrated that is not. |
| A defect in the fork's guards | A change to an upstream file that the provenance guard misses. A secret that the leak scan misses. |
| A weakness in the workflows | A way for a pull request to gain write access or to poison a cache. |
| Secrets or personal data in the repository | |

## Vulnerabilities in the base

Upstream lists known holes in its own [threat model](rattle/docs/THREAT_MODEL.md). They are known and inherited. A new finding in the base is welcome here, because upstream is not maintained and accepts no contributions, so it will be fixed in the fork or not at all.

## Disclosure

A report stays private until a fix or a mitigation exists, or until 90 days have passed, whichever comes first, unless the reporter and the maintainer agree otherwise. Credit is given to reporters who want it.
