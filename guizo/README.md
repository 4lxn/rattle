# The Guizo part of this repository

Everything the fork adds lives here, in `.github/`, and in the community files at the root. The rest of the tree is Rattle as published.

| Path | What it holds |
|---|---|
| [AGENTS.md](AGENTS.md) | Rules for anyone, human or agent, who changes this repository |
| [docs/](docs/PROJECT_CHARTER.md) | Charter, status, roadmap, decisions, policies |
| [docs/GUARANTEES.md](docs/GUARANTEES.md) | What is proved, tested, taken on trust and known to be false, on one page |
| [docs/inventory/](docs/inventory/README.md) | Evidence based inventory of the base language |
| [docs/research/](docs/RESEARCH.md) | Research notes on other projects |
| [registry/upstreams.toml](registry/upstreams.toml) | Machine readable list of the projects that Guizo follows |
| [registry/policy.toml](registry/policy.toml) | The upstream base and every declared divergence from it |
| [registry/snapshots/latest.json](registry/snapshots/latest.json) | State of every tracked repository at the last review |
| [tools/](tools/run.py) | Checks: registry, provenance guard, leak scan, links, upstream watch, reading list |
| [ci/](ci/antt-build.sh) | Scripts that continuous integration runs: AnTT build, smoke test, bootstrap probe |
| [examples/](examples/installments/README.md) | A program of the fork's own, with its contract, its proof and a version with a mistake |
| [programs/](programs/README.md) | The project's tools in its own language, each with its contract, its proof and versions with a mistake |
| [site/](site/README.md) | The pages at <https://guizo-lang.org/>, with the checker of the fork and that of the base in the reader's browser |

Start with [docs/STATUS.md](docs/STATUS.md).
