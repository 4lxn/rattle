# Contributing to Open Rattles

Open Rattles is a community fork of Anthropic's Rattle that accepts contributions. Upstream does not, so this fork is where that work can land.

## Quick rules

| Rule | Why |
|---|---|
| Open an issue before any large change | Saves wasted work |
| One topic per PR, with tests | Keeps review possible |
| Say if an LLM helped (the PR template asks) | Reviewers know what to look for |
| You are responsible for every line, whoever or whatever wrote it | You must be able to explain your PR |
| Trusted-base changes need a maintainer's approval | One bug there can make false proofs pass |
| Licensed under Apache 2.0, like upstream | By opening a PR you agree to license it that way |

## LLM-assisted contributions

These are welcome: code, proofs, tests and docs written with Claude, Codex or another model. The repo ships [skills](skills) and [AGENTS.md](AGENTS.md) for that purpose.

- Tick the disclosure box in the PR template and name the model.
- Run the checks yourself before you open the PR. Don't make a reviewer find out that it doesn't build.
- Don't send large batches of unreviewed generated PRs. They will be closed.
- Proofs are checked by AnTT, so a generated proof that passes is fine. A generated change to what counts as a proof is not fine without careful human review.

## The trusted base

[THREAT_MODEL.md](rattle/docs/THREAT_MODEL.md) and [AnTT's README](antt/README.md#trusted-base) say what is trusted. Changes to these paths need a maintainer's approval (see [CODEOWNERS](.github/CODEOWNERS)), and the PR must explain why the change is sound:

- AnTT's kernels, core, elaborator, terms, formats and native extensions
- Rattle's program logic, standard library contracts, compiler front end and driver, bootstrap and Bazel rules
- The x86 and Linux models
- All `third_party` folders, build scripts and CI

## Building

See [rattle/README.md](rattle/README.md#building-from-source). A full build takes hours, and it runs only on x86-64 Linux.

## Syncing with upstream

Maintainers merge `anthropics/rattle` into `main` regularly. If upstream starts accepting contributions again, we will help send good changes back.
