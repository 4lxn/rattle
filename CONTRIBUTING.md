# Contributing to Guizo

Guizo is a young fork of Rattle. [One command](https://cfigueiroa.github.io/guizo/install/) installs its compiler, and `guizo bazel` puts it in a checkout, so nobody has to build it first. Read [the status](guizo/docs/STATUS.md) before you plan anything: it says what exists, what was only documented and what nobody has tried.

## Before you start

- [guizo/AGENTS.md](guizo/AGENTS.md) has the rules of the fork. They apply to people and to AI agents alike.
- [The charter](guizo/docs/PROJECT_CHARTER.md) says what the project is for and what it will not claim.
- [The roadmap](guizo/docs/ROADMAP.md) says what is wanted next.

## Where a change goes

| You want to change | Rule |
|---|---|
| The fork's documents, registries, tools or workflows, under `guizo/` and `.github/` | Open a pull request. |
| Anything else, which is upstream's code | It is a divergence. Declare it as [DIVERGENCES.md](guizo/docs/DIVERGENCES.md) says, and record the decision when it touches the language, the compiler, a proof or the trusted base. |
| Something that brings code from another project | Follow the [porting policy](guizo/docs/PORTING_POLICY.md) and the [licence policy](guizo/docs/LICENSE_POLICY.md). |

Upstream accepts no contributions. Do not send it pull requests or issues on behalf of this project.

## What a pull request needs

1. The checks pass. Run them first:

   ```sh
   python3 -W error -m unittest discover -s guizo/tools/tests
   python3 guizo/tools/run.py registry-check
   python3 guizo/tools/run.py provenance-check --worktree
   python3 guizo/tools/run.py leak-scan --worktree
   python3 guizo/tools/run.py leak-scan --commits
   python3 guizo/tools/run.py identity-check
   python3 guizo/tools/run.py docs-check --worktree
   python3 guizo/tools/run.py windows-paths --worktree
   python3 guizo/tools/run.py citation-check --worktree
   ```

   A page that repeats a number, a table or a picture of a registry or a record is written by `python3 guizo/tools/run.py refresh`. Run it after you change one of those, and commit what it wrote: `docs-check` fails when a page is behind.

2. Every fact you add carries a [label](guizo/docs/PROJECT_CHARTER.md#how-facts-are-labelled) and a source. A number without a command and a machine is not a measurement.
3. A fix comes with a test that fails without it.
4. Nothing is weakened to pass: no removed test, no relaxed specification, no new axiom without a decision record.
5. No secrets, no personal data, no paths or names of your own machine. That holds for the commits too: author and committer carry an address of a domain the policy allows, which today means a noreply address of the forge. A pushed address cannot be taken back.

## Licence of contributions

Guizo is under Apache-2.0. As section 5 of the licence says, a contribution you submit is under the same licence unless you state otherwise in writing. Only submit what you have the right to submit, and keep the notices of anything you did not write.

## Conduct

See the [code of conduct](CODE_OF_CONDUCT.md).

## Security

Do not open a public issue for a vulnerability. See [SECURITY.md](SECURITY.md).
