<!-- Written by `python3 guizo/tools/run.py refresh` from guizo/site/pages/repository.txt. A change by hand goes there. -->

<p align="center">
<a href="https://guizo-lang.org/"><picture>
<source media="(prefers-color-scheme: dark)" srcset="banner-dark.svg">
<img src="banner.svg" width="100%" alt="Guizo. It rattles before the bug bites. A woodcut of a coiled rattlesnake with its rattle up.">
</picture></a>
</p>

**Guizo is a language close to Rust in which a program carries its own proof, checked down to the machine code.** It is an independent fork of [Rattle](https://github.com/anthropics/rattle), which Anthropic published as a research preview and does not maintain. Guizo does: 61 faults corrected so far, and a compiler that installs with one command.

<p>
<a href="https://guizo-lang.org/#statement"><picture><source media="(prefers-color-scheme: dark)" srcset="try-dark.svg"><img src="try.svg" height="42" alt="Try it in your browser"></picture></a>
<a href="#prove-a-program-in-seconds"><picture><source media="(prefers-color-scheme: dark)" srcset="install-dark.svg"><img src="install.svg" height="42" alt="Install it"></picture></a>
</p>

## A false statement walks into two checkers

<p align="center">
<a href="https://guizo-lang.org/#statement"><picture>
<source media="(prefers-color-scheme: dark)" srcset="verdicts-dark.svg">
<img src="verdicts.svg" width="100%" alt="The statement: 5 equals 4. Rattle, as published: accepted. Guizo: rejected.">
</picture></a>
</p>

A proof is worth what its checker is worth. Here two plus signs look alike, and the statement says that 5 equals 4. Rattle's checker accepts it. Guizo's does not. **[Ask both of them in your browser](https://guizo-lang.org/#statement)**, or [paste a proof of your own](https://guizo-lang.org/check/).

## Prove a program in seconds

You write what a function must do beside its code. The compiler writes the program only if a proof shows that it does.

```sh
curl -fsSL https://guizo-lang.org/install.sh | sh
export PATH="$HOME/.guizo/bin:$PATH"
guizo run --proved ~/.guizo/examples/installments 10000 3
```

For Linux on x86-64, with AVX2: 314 MB to download, 3.4 GB on disk, no password. [About the install](https://guizo-lang.org/install/)

The example splits 100.00 in three: 33.34, 33.33 and 33.33. Proving it, writing the program and running it took 3 to 5 seconds on four systems. Its promises hold for every price, and not only for those that a test tried:

```rust
#[total]
fn split(total: u64, count: u64) -> Vec<u64>
    requires { 0 < count }
    ensures nothing_is_lost { specs.sum result ≡ total }
    ensures as_many_as_asked { length result ≡ count }
    ensures fair { specs.Fair result }
```

> [!WARNING]
> This is an [alpha](https://github.com/cfigueiroa/guizo/releases). No person has audited it, and its checker [can still be fooled](../guizo/docs/KNOWN_LIMITATIONS.md) in seven known ways. Do not use it to protect anyone.

## Now break it

```sh
cp -r ~/.guizo/examples/installments .
sed -i 's/total % count/0/' installments/src/main.rt
guizo prove installments
```

This forgets the cents that are left over. A test with 100.00 in four parts sees nothing wrong. Guizo writes no program, and names the promise that breaks:

```text
error: `split` has goals that its tactic doesn't prove
...
    goal returns-clause-nothing_is_lost, line 26 : ⟦specs.sum result ≡ total⟧ ...
```

## Then write your own

```sh
guizo new change
guizo run --proved change
```

This makes a small program that gives change, with a promise and its proof, for you to edit. It proves the program and prints 750. While you work, `guizo check change` names what is not proved yet, in 1 to 2 seconds.

## What works today

A row counts as working only when a test in this repository uses it and passed in a public run. Most of it came with Rattle. [The whole list](../guizo/docs/FEATURES.md) has 134 rows, and says for each what shows it and who wrote it.

| | Works today | Not there | Rows that work |
|---|---|---|---|
| [**The language**](../guizo/docs/FEATURES.md#the-language) | `match`, `?`, `const fn`, macros, raw pointers, files in `.rs` | Procedural macros, `union`, inline `asm!` | 15 of 19 |
| [**Types and traits**](../guizo/docs/FEATURES.md#types-and-traits) | Generics, trait objects, `impl Trait`, destructors, and values that must be used up | A check, while it builds, of types that grow without end | 10 of 11 |
| [**Async**](../guizo/docs/FEATURES.md#async) | `async fn`, `.await`, futures that you can cancel | A runtime with timers and sockets | 5 of 7 |
| [**Collections, text and numbers**](../guizo/docs/FEATURES.md#collections-text-and-numbers) | `Vec`, maps, sets, strings, formatting, SIMD | Contracts for most of it | 16 of 18 |
| [**Files, time and threads**](../guizo/docs/FEATURES.md#files-time-and-threads) | Files, pipes, clocks, signals, threads, locks, channels | Starting another program | 14 of 16 |
| [**Networking**](../guizo/docs/FEATURES.md#networking) | Addresses, and HTTP without its sockets. TCP and UDP are there, but no run of ours has tried them yet | TLS, QUIC | 2 of 7 |
| [**C and Rust**](../guizo/docs/FEATURES.md#c-and-rust) | Calls in both directions | A proof of the program that mixes them | 6 of 8 |
| [**Proofs**](../guizo/docs/FEATURES.md#proofs) | What a function returns, what a program reads and writes, and that it ends | A proof for every safe program, and time | 6 of 8 |
| [**The command `guizo`**](../guizo/docs/FEATURES.md#the-command-guizo) | `new`, `check`, `prove` and `run`. The version after `v0.1.0-alpha.4` has `test` too | Crates from crates.io | 7 of 8 |
| [**Tools**](../guizo/docs/FEATURES.md#tools) | Errors that point at the line, a formatter, an interpreter | Line numbers in a debugger | 8 of 10 |
| [**Libraries for programs**](../guizo/docs/FEATURES.md#libraries-for-programs) | JSON, CSV, TOML, dates, gzip, a small database, regular expressions, SHA-256 | A web server, an interface on a screen | 13 of 17 |
| [**Systems**](../guizo/docs/FEATURES.md#systems) | Linux on x86-64 with AVX2 | macOS, Windows, ARM64 | 1 of 5 |

## Why not plain Rattle?

| | Rattle, as published | Guizo |
|---|---|---|
| **The compiler** | [Build it yourself](../rattle/README.md#building-from-source), in four to six hours | [One command](#prove-a-program-in-seconds) |
| **A borrow in safe code** | Can last longer than what it borrows | [Refused](https://guizo-lang.org/faults/#named-impl-lifetimes) |
| **`x as u16`, built without a proof** | Can keep the bits that should go | [Drops them](https://guizo-lang.org/faults/#lossy-casts), as Rust does |
| **An axiom behind a module that is passed on** | The verdict can say nothing of it | [It is listed](https://guizo-lang.org/faults/#axiom-nobody-saw), but for one case |
| **A folder that the checker refuses twice** | `fresh.sh` can call it a pass | [It fails](https://guizo-lang.org/faults/#passed-when-refused), and shows the log |
| **A clone on Windows** | It stops, and leaves an empty folder | [Every file comes out](https://guizo-lang.org/faults/#names-that-windows-refuses) |
| **The next fault that you find** | ["Not maintained and not accepting contributions"](../README.md) | [It is read](../SECURITY.md), then corrected or listed as open |

[Every correction](https://guizo-lang.org/faults/) has a test that fails without it, and the name of who wrote it. By Rattle's own record, seven of the faults let a false statement pass.

## Do not take our word for it

- **The same bytes, twice.** Two machines built the compiler that you download, and it came out equal. [Both runs, and what they began with](https://guizo-lang.org/install/#before)
- **None failed.** The compiler that you download passed all 4,490 of Rattle's own tests, in [a public run](../guizo/docs/TESTING.md#what-runs-when-someone-asks-for-the-original-tests). The checker has 9,841 more, and passed them too.
- **It guards itself.** [A tool proved in Guizo](../guizo/programs/README.md) checks every change made to Guizo.
- **Every claim has a receipt.** [The status](../guizo/docs/STATUS.md) gives its evidence and a label, down to "unknown".

Right now: [![guizo-checks](https://github.com/cfigueiroa/guizo/actions/workflows/guizo-checks.yml/badge.svg?branch=main)](https://github.com/cfigueiroa/guizo/actions/workflows/guizo-checks.yml) The compiler to install is [v0.1.0-alpha.4](https://github.com/cfigueiroa/guizo/releases/tag/v0.1.0-alpha.4), of 25 December 2026, with all 61 corrections. The last correction came in on 25 December 2026.

## Fair questions

**What does a proof cover?** The promises, down to a model of Linux on x86-64. [Not time, and not the hardware itself](../guizo/toolchain/README.md#what-a-verdict-says).

**Who wrote the corrections?** Other people did, first, but for two. Guizo tests their work, brings it together, and [names each one](https://guizo-lang.org/faults/).

**I know Rust. Where do I start?** [The guide](../rattle/docs/GUIDE.md), then [the primer](../antt/docs/primer.md) on proofs. For an AI agent there are [skills](../skills).

**What is it for?** Aegis, a privacy network that people at risk may rely on one day. Tests are not enough for that. [Charter](../guizo/docs/PROJECT_CHARTER.md) and [roadmap](../guizo/docs/ROADMAP.md)

## Add a segment

<p align="center">
<a href="https://guizo-lang.org/faults/"><picture>
<source media="(prefers-color-scheme: dark)" srcset="tail-dark.svg">
<img src="tail.svg" width="100%" alt="The rattle, lying down, with one segment for every five faults corrected. Bring the next one.">
</picture></a>
</p>

A rattlesnake gains a segment each time it sheds its skin. This one, for every five faults corrected.

[Open an issue](https://github.com/cfigueiroa/guizo/issues) with a text that shows a fault, or with a link to your correction. Your name goes with it. A new way to make a false statement pass goes [in private](../SECURITY.md) first.

## Your first pull request

Most of what is open needs no compiler, only Python. One command, `python3 guizo/tools/run.py check`, runs every check of a change and says what to do about each one that fails. [The five steps](../CONTRIBUTING.md#your-first-pull-request) go from the clone to the pull request.

| You know | Start with |
|---|---|
| Python, shell, HTML or how to write | [A good first issue](https://github.com/cfigueiroa/guizo/labels/good%20first%20issue): each one says which files to change, and how to see that it is done |
| Rust | [One more small program](../guizo/programs/README.md) with a promise and its proof |
| Proofs | [The ways in which the checker can still be fooled](../guizo/docs/KNOWN_LIMITATIONS.md) |
| None of this, but you have an AI agent | Give it [the rules](../guizo/AGENTS.md) and [the skills](../skills). The checks are the same for you and for it |

---

<sub>**Guizo**, said *GHEE-zoo*, is Portuguese for the rattle of a snake. Not affiliated with or endorsed by Anthropic. "Rattle" and "AnTT" name the upstream projects. Apache-2.0, as upstream: [licence](../LICENSE), [notices](../NOTICE), and [Rattle's own description](../README.md), unchanged.</sub>
