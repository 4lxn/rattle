@AGENTS.md

## How changes land (maintainers and agents)

This repository works the way the Linux kernel does: every change goes through a pull request, and `main` moves only by merges.

- Make each change on a short topic branch named for what it does (`security-md`, `ci-serial-lanes`), in this repository or in a fork.
- Open a pull request into `main`. CI must pass.
- A maintainer merges it with a merge commit (`gh pr merge --merge --delete-branch`), which also deletes the branch. Nobody commits directly to `main`.
- Keep one checkout. Switch branches in it; don't make worktrees or extra clones.

This is an exemption from the owner's usual rule of working only on `main`, and applies to this repository alone.
