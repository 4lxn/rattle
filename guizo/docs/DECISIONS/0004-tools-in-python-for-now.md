# 0004. Repository tools are written in Python for now

- Status: Accepted, temporary
- Date: 2026-12-20

## Context

- The owner decided that the project's code is written in Guizo.
- No Guizo compiler binary exists yet: upstream publishes none, and the bootstrap takes four to six hours on a machine the project has not been assigned (DOCUMENTED UPSTREAM, `rattle/README.md:55`; see [STATUS.md](../STATUS.md#blocked)).
- The fork needs its guards on day one: provenance, registry, leak scan, link check and upstream watch.

## Decision

The repository tools in `guizo/tools` are written in Python 3.11 or later with the standard library only, with unit tests. They are tools around the project. They are never part of a compiler, a proof or a shipped program.

The decision ends when a Guizo compiler runs in continuous integration. Then the tools are ported to Guizo, one at a time, each port checked against the Python version on the same inputs before the Python version is removed.

## Consequences

- The guards exist today and run anywhere in seconds, with no dependency to install.
- The project's first code is not in its own language. This is a declared debt, listed in [KNOWN_LIMITATIONS.md](../KNOWN_LIMITATIONS.md).
- Nothing in the trusted base of a proof depends on these tools.

## Alternatives

- Waiting for a compiler before writing any guard. Rejected: the fork would have no check on provenance while its first changes land.
- Shell scripts. Rejected: the checks need a TOML parser and tests, and shell would make both worse.
- Rust. Rejected: it adds a toolchain and a dependency tree to answer questions that the standard library of Python already answers.

## Update, 2026-12-22

A compiler runs in continuous integration, so the ports have started. The first tool is `windows-paths`. Its port, [check_windows_paths](../../programs/README.md), was proved in [run 51227814308](https://github.com/cfigueiroa/guizo/actions/runs/51227814308) and gave the same answers as the Python version (MEASURED).

- The port has the rules that look at one path. The two that compare paths with each other are still to come. The Python version is removed after they are here, and not before.
- The comparison that this record asks for is a command, `same-answers`, and a run of it guards the port.
- Since 2026-12-23 the port is used on every change. `windows-paths --program` asks it what is wrong with the spelling of each path, asks the rule in Python the same, and fails when the two answers differ.
- A proved program cannot start `git`. The list of paths comes to it on the standard input.
