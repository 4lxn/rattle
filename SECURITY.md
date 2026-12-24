# Security policy

## Read this first

Guizo is not ready to protect anyone. Its base is published by upstream as a research preview that is not security audited and has known holes. The fork corrects some of them, and more are known and open. Its compiler passes the tests that upstream has for it, and no person has audited it. See [known limitations](guizo/docs/KNOWN_LIMITATIONS.md). Do not deploy it, and do not use it to verify code you do not trust.

## Which versions get fixes

| Version | Fixes |
|---|---|
| The latest [pre-release](https://github.com/cfigueiroa/guizo/releases) | Yes, in the next one. No version is changed after it was published. |
| An earlier pre-release | No. Install the latest one. |
| What you build yourself | On `main`, and nowhere else. |

`guizo version` says which one you have.

## Reporting a vulnerability

Report privately, in one of two ways: open the **Security** tab of this repository and choose **Report a vulnerability**, or write to <security@guizo-lang.org>. Please do not open a public issue or pull request for a vulnerability.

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
| A defect in what the project publishes | An archive, an installer or a page of the site that is not what a workflow of this repository made. An installer that writes outside its folder. |
| A verdict that no checker gave | The command `guizo`, or the page that checks proofs, saying that something is proved after the checker refused it or did not answer. |

## Vulnerabilities in the base

Upstream lists known holes in its own [threat model](rattle/docs/THREAT_MODEL.md). They are known and inherited. A new finding in the base is welcome here, because upstream is not maintained and accepts no contributions, so it will be fixed in the fork or not at all.

## When a published version turns out to be bad

1. A [security advisory](https://github.com/cfigueiroa/guizo/security/advisories) says which versions have the defect, what goes wrong with them and what to do.
2. The notes of the release begin with that advisory, and the site stops offering the version.
3. The next pre-release has the fix, with a test that fails without it.

The files of a bad version stay where they are, so that whoever has them can compare, unless the harm is in having them.

## Disclosure

A report stays private until a fix or a mitigation exists, or until 90 days have passed, whichever comes first, unless the reporter and the maintainer agree otherwise. Credit is given to reporters who want it.
