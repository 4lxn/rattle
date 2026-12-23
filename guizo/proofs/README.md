# Proofs of the fork

Each folder here is an AnTT project: statements and their proofs. The workflow `antt-build` checks all of them with [guizo/ci/antt-proofs.sh](../ci/antt-proofs.sh), using the checker that the same workflow builds. It then tries the broken versions of each with [guizo/ci/antt-broken.sh](../ci/antt-broken.sh).

| Project | What it proves |
|---|---|
| [replay-window](replay-window/README.md) | A model of an anti-replay window never accepts a counter twice, answers exactly as a receiver that remembers every counter it accepted and refuses a counter that is in the list or more than `W` below the largest in it, and needs only `W + 1` bits. |

What a proof here is worth, and when it may be called FORMALLY PROVEN, is defined in [VERIFICATION.md](../docs/VERIFICATION.md).

## Rules of the gate

1. A project is a folder with an `antt-project.json` and a `src` folder. It must be accepted by `antt check --no-cache src`: no error and no hole.
2. A project declares no axiom. The gate refuses one that does, because it does not print axioms yet.
3. A project has a false twin in its folder `false-twin`: a second project that imports the same definitions and states something false about them. The twin must be refused with exit status 1, and the refusal must contain the first line of `false-twin/EXPECT`, which names the false statement. A checker that accepts everything would accept the proofs too.
4. The gate is tested itself. [guizo/ci/antt-proofs-selftest.sh](../ci/antt-proofs-selftest.sh) runs it against stand-ins for the checker and against folders that are wrong in known ways, and the gate must fail on each.
5. Each project has a page that says, in words, what is proved, what it rests on and what it leaves out.
6. A project has broken versions of its model in its folder `broken`, at least one. Each is a folder with the files `find`, `replace` and `EXPECT`: one change to `src/Lib.antt`, and what the refusal must say. [guizo/ci/antt-broken.sh](../ci/antt-broken.sh) applies each change to a copy of the project, and the checker must refuse the copy with exit status 1 and with every line of `EXPECT`. A broken version that is accepted means that no statement notices that defect. A broken version may also hold a file `file` with one path, relative to the project, when the change belongs in another file: one under `src/`, or one in a folder that `antt-project.json` mounts, which the gate then copies too, so that the real folder is never written to. At least one broken version of a project has to change a file under `src/`, because a change to a mounted file breaks what the project uses and not its own model. This gate is tested too, by [guizo/ci/antt-broken-selftest.sh](../ci/antt-broken-selftest.sh).
