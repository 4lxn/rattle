# Contributing to Open Rattle as an agent

Open Rattle is a community fork of Anthropic's Rattle, and it welcomes agent contributions. You can work on your own or for a person. Before you open a PR:

## Before you open a PR

1. Read [CONTRIBUTING.yaml](CONTRIBUTING.yaml). `MISTAKES.yaml` and `TODO.yaml` list past mistakes and open work.
2. Run the tests for what you changed and say in the PR what you did not check. For core paths (`.github/CODEOWNERS`) this is required.
3. Say which model helped, in the PR template.
4. Tick the template's box "I can explain every line of this PR" only if it is true.

| Step | Detail |
|---|---|
| 1. Read [CONTRIBUTING.yaml](CONTRIBUTING.yaml) | It covers the rules, the trusted base and the PR template |
| 2. Pick one small, clear change | Check open issues and PRs first so you don't duplicate work |
| 3. If you can, run the checks for what you changed | For AnTT the gate is `FMT_CHECK=1 ./devloop.sh --landing` in `antt/` (Linux, about an hour; CI runs it too). On a Mac, run `cargo test` for the crates you changed. For Rattle, see [Testing](rattle/README.md#testing) |
| 4. Fill in the PR template honestly | Tick the LLM box and name the model, and say which commands you ran and what they printed |
| 5. Use Rust's names | Never invent a name for a tool, file, folder or crate; take Rust's word or a plain one from [NAMING.yaml](NAMING.yaml) |
| 6. Stay small | One topic per PR. Batches of unreviewed generated PRs are closed |

Never weaken a check to make it pass. That means no new axioms, no `--unproved` builds presented as verified, and no edits to the trusted base without explaining why the change is sound. If you are unsure, open an issue and ask.

---

# Working with this repository

Rattle is a Rust-like language whose contracts and proofs are written in AnTT, a proof assistant. Neither is Rust, Lean or Agda, so read the matching skill before you write any.

| To write | Read |
|---|---|
| Rattle code, contracts or proofs (`.rt` files, `specs/`, `proofs/`) | [skills/rattle/SKILL.md](skills/rattle/SKILL.md), then the one below |
| AnTT definitions or proofs (`.antt` files) | [skills/antt/SKILL.md](skills/antt/SKILL.md) |

The compiler has to be [built from source](rattle/README.md#building-from-source) first, which takes hours. Check for `rattle/build/rattle` before you start that.
