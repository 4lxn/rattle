# The Guizo toolchain

The compiler of Guizo with its library, proved and compiled, for x86-64 Linux. It proves and builds a small program in seconds. Without it you would build the compiler first, which takes hours from nothing, and use Bazel.

Guizo is an independent fork of [Rattle](https://github.com/anthropics/rattle), which Anthropic wrote. This is not made or endorsed by Anthropic. It is experimental: no person has audited it, and there are [known limitations](https://github.com/cfigueiroa/guizo/blob/main/guizo/docs/KNOWN_LIMITATIONS.md), among them false statements that the proof checker is known to accept. Do not rely on it for anyone's safety.

## Install

```sh
curl -fsSL https://guizo-lang.org/install.sh | sh
```

It needs a processor of the level x86-64-v3, which has AVX2, and `bash`, `tar`, `sha256sum` and either `zstd` or `gzip`, which nearly every distribution has. Everything goes in `~/.guizo`, or in the folder that `GUIZO_HOME` names, and nothing asks for a password. To remove it, delete that folder, and `~/.cache/guizo`, where programs are built.

The script has the SHA-256 of the archive written in it, and stops before it unpacks an archive with another one. It is short, so you can read it first. You can also do by hand what it does: get `guizo-x86_64-linux.tar.zst` from [the release](https://github.com/cfigueiroa/guizo/releases), compare its SHA-256 with the one in `SHA256SUMS` there, unpack it, and move the folder to `~/.guizo`.

### Check it before it runs

With [the command of the forge](https://cli.github.com/), signed in, nothing has to run before you know where it comes from. Put the version that you want in place of `VERSION`:

```sh
gh release download VERSION --repo cfigueiroa/guizo --pattern guizo-x86_64-linux.tar.zst --pattern install.sh
gh attestation verify guizo-x86_64-linux.tar.zst --repo cfigueiroa/guizo --signer-workflow cfigueiroa/guizo/.github/workflows/toolchain.yml
GUIZO_ARCHIVE=$PWD/guizo-x86_64-linux.tar.zst sh install.sh
```

The second command checks a statement that the forge signed: which workflow made the archive, in which run and from which commit. The third is the same script as above, with the archive that you have.

The compiler runs on x86-64 Linux and makes programs for it. On Windows, use it inside WSL 2. It has not been tried there, nor in an emulator on another processor.

## Use

```sh
export PATH="$HOME/.guizo/bin:$PATH"
guizo run --proved ~/.guizo/examples/installments 10000 3
```

The example splits a price into parts, and promises for every price that the parts add up to it. This proves that, writes the program, and splits 10,000 cents in three: 33.34, 33.33 and 33.33.

| Command | What it does |
|---|---|
| `guizo new FOLDER` | Makes a folder with a small program, a promise and its proof, for you to change |
| `guizo check PROGRAM` | Names what is not proved, and writes no program. The next time it only checks what changed. With `--only NAME`, it checks the functions whose names begin so, and those that they use |
| `guizo prove PROGRAM` | Checks the proofs, and writes the program only if every one of them holds |
| `guizo build PROGRAM` | Writes the program and checks no proof, and says so |
| `guizo run PROGRAM [ARGUMENT]...` | Builds the program and runs it. With `--proved`, proves it first |
| `guizo test [FOLDER]` | After v0.1.0-alpha.4. Runs the functions marked with `#[test]`. It proves nothing |
| `guizo bench [FOLDER]` | After v0.1.0-alpha.4. Times the programs in `benches/` |
| `guizo coverage [FOLDER]` | After v0.1.0-alpha.4. Runs the program, or with `--test` the tests, and shows which lines ran |
| `guizo fuzz run TARGET` | After v0.1.0-alpha.4. Gives a program in `fuzz/fuzz_targets/` inputs that it makes up, until one crashes it |
| `guizo bazel CHECKOUT` | Prepares a checkout of Guizo, so that Bazel there neither builds the compiler nor proves the library again. It downloads the recorded proofs, a file of its own |
| `guizo version` | Says which build this is |

`PROGRAM` is a source file, or a folder with `src/main.rt` and, where it has them, `specs/`, `lemmas/` and `proofs/`. `guizo --help` lists the options. The compiler itself is `~/.guizo/bin/rattle`. `~/.guizo/examples/hello.rt` is a program without a contract.

A crate has the name of its file or folder, and its proofs import what they are about by that name. When you copy a program to a folder with another name, give `guizo` the name that the proofs use, with `--name`.

`new`, `check`, `prove`, `build` and `run` handle one crate that uses the standard library. To prove more than one, use Bazel in a checkout.

`test`, `bench`, `coverage` and `fuzz` need Python 3.11 or later. They come after v0.1.0-alpha.4: that version does not have them, and [this is how to use them with it](https://github.com/cfigueiroa/guizo/blob/main/guizo/cargo/README.md#with-v010-alpha4). They call `cargo-guizo`, a second command in the same folder, which also takes packages with more than one crate. [Its page](https://github.com/cfigueiroa/guizo/blob/main/guizo/cargo/README.md) shows what each of them prints. A test tries the inputs that you wrote, and a proof covers all of them: only `check` and `prove` ask for a proof.

## See a proof fail

This puts a common mistake in a copy of the example. It forgets what is left when a price does not divide evenly:

```sh
cp -r ~/.guizo/examples/installments .
sed -i 's/total % count/0/' installments/src/main.rt
guizo prove installments
```

The compiler refuses it, names the promise that breaks, `nothing_is_lost`, and writes no program. `guizo run installments 10000 3` builds it without its proofs, and it loses a cent.

## Write your own

```sh
guizo new change
guizo run --proved change
```

This makes a folder with a program that gives change, proves it, and prints 750. Its promise is that nothing is kept: the price and the change add up to what was paid.

- Take the line with `requires` out of `change/src/main.rt`. `guizo check change` then names the subtraction, because it can go below zero.
- Put the line back, and pay 1000 in `main` and not 2000. Now it names the call, because `main` has to show that enough was paid.

`check` names every goal that is open, and says how to answer one in `proofs/`. It is quicker than `prove`, which gives the verdict. The words that a contract uses go in `specs/`: `~/.guizo/examples/installments` has some. These teach the rest:

- [The guide](https://github.com/cfigueiroa/guizo/blob/main/rattle/docs/GUIDE.md) to the language, and [the reference](https://github.com/cfigueiroa/guizo/blob/main/rattle/docs/REFERENCE.md) with its details.
- [The primer](https://github.com/cfigueiroa/guizo/blob/main/antt/docs/primer.md) on AnTT, the proof assistant that contracts and proofs are written in.
- [The skills](https://github.com/cfigueiroa/guizo/tree/main/skills), for an AI agent that writes them.

## What a verdict says

`guizo prove` ends well only when the compiler gave the program a verdict: its contracts were proved, for the source that you wrote. The proofs were checked by the compiler itself. AnTT's own checker, asked apart from the compiler, would say more, and that takes [a checkout](https://github.com/cfigueiroa/guizo/blob/main/rattle/README.md). What a verdict does not cover, such as time, the operating system and the hardware, is in Rattle's [THREAT_MODEL.md](https://github.com/cfigueiroa/guizo/blob/main/rattle/docs/THREAT_MODEL.md).

A program without a contract, such as `hello.rt`, can have a verdict too. It then says that the program is safe, and nothing about what it prints.

## What is in it

| Path | What it is |
|---|---|
| `bin/rattle` | The compiler |
| `bin/guizo` | The command above |
| `bin/cargo-guizo` | The command that tests, measures and handles packages, in Python. It comes after v0.1.0-alpha.4 |
| `toolchain/root` | The logic, and the library in compiled form with its contracts and theorems |
| `toolchain/steps` | The three commands of a proof, as Bazel runs them, with blanks for the program |
| `examples/` | A program of Rattle's tests, and one of the fork |
| `new/` | What `guizo new` copies |
| `notices/`, `LICENSE`, `NOTICE` | The licenses, and whose work each part is |
| `SBOM.cdx.json` | What the compiler is made of, each part with its version and license, in the form of [CycloneDX](https://cyclonedx.org/). `guizo-x86_64-linux.cdx.json` of the release is the same file |
| `BUILD-INFO` | The commit, the run that built the compiler, the run that packed all this, and the checksums |
| `SHA256SUMS` | The checksum of each file |

## How it was made

1. The workflow [compiler-correction](https://github.com/cfigueiroa/guizo/blob/main/.github/workflows/compiler-correction.yml) built the compiler from the sources of the fork, with a compiler that the fork had built from nothing out of the sources of the base. It built itself again and came out equal, byte for byte. It has not been built from nothing itself.
2. The workflow [toolchain](https://github.com/cfigueiroa/guizo/blob/main/.github/workflows/toolchain.yml) took that compiler, and only because the folders of sources were the ones that it was built from. It proved the logic and the library with it, compiled the library, and packed the files that a proof and a build read.
3. The same workflow installed the archive on three other systems, Debian, Fedora and an older Ubuntu, and asked it there for what this page says: [try.sh](https://github.com/cfigueiroa/guizo/blob/main/guizo/toolchain/try.sh) has the questions.

`BUILD-INFO` has the addresses of both runs. The forge signs a statement of the run and the commit that made an archive, and `gh` checks it:

```sh
gh attestation verify guizo-x86_64-linux.tar.zst --repo cfigueiroa/guizo --signer-workflow cfigueiroa/guizo/.github/workflows/toolchain.yml
```

It signs `SBOM.cdx.json` for the archive too. With `--predicate-type https://cyclonedx.org/bom` the same command checks that one.

## Whose work this is

The compiler, the library and nearly all of what is here are Rattle's. The corrections of the fork are the work of many people, and [the list](https://github.com/cfigueiroa/guizo/blob/main/guizo/docs/DIVERGENCES.md#current-divergences) names them.

rattleup, a project that is no longer on GitHub, packed Rattle in this way first. How to prove a program without Bazel, the layout of the folder and the order of the packing are its authors' work, under the Apache License 2.0. The fork's part is the command `guizo`, the tests, and packing its own compiler.

`cargo-guizo` is `cargo rattle` of [Open Rattle](https://github.com/openrattleorg/rattle), changed to work with this compiler, under the same license. [Its page](https://github.com/cfigueiroa/guizo/blob/main/guizo/cargo/README.md#whose-work-this-is) names its authors.
