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
