# The project's own programs

The code of this project is meant to be written in its own language. Its tools started in Python, because no compiler existed yet ([decision 0004](../docs/DECISIONS/0004-tools-in-python-for-now.md)). This folder holds the ones that have been ported since, each with a contract and a proof, and the first programs of the agent that the project is for. It also holds what other projects wrote and proved: a library and a program for SHA-256, two libraries that read and write bytes and JSON, and one for regular expressions.

| Program | What it does | What it is compared with |
|---|---|---|
| [`check_windows_paths`](check_windows_paths/src/main.rt) | Reads a list of paths and names each one that Windows cannot check out | [windows_paths.py](../tools/guizo_tools/windows_paths.py) |
| [`print_sha256`](print_sha256/src/main.rt) | Prints the SHA-256 of what it reads, in hexadecimal | `hashlib`, which comes with Python |
| [`report_host`](report_host/src/main.rt) | Prints one line of JSON about the machine: memory, processors, load, start and how many processes | [The crate sysinfo](report_host/original/src/main.rs) |
| [`report_usage`](report_usage/src/main.rt) | Reads texts of `/proc/stat` and prints how busy the processors were from each one to the next | [The crate sysinfo](report_host/original/src/main.rs) |
| [`read_to_agent`](read_to_agent/src/main.rt) and [`read_from_agent`](read_from_agent/src/main.rt) | Turn a stream of messages, in the format of Rust's `postcard`, into lines of JSON, and go on after a malformed one | [The crates postcard and serde_json](read_messages/original/src/main.rs) |
| [`write_to_agent`](write_to_agent/src/main.rt) and [`write_from_agent`](write_from_agent/src/main.rt) | Turn lines of JSON into a stream of messages, and go on after a line that is none | [The same crates](read_messages/original/src/back.rs) |
| [`run_with_limit`](run_with_limit/src/main.rt) | Runs a command with a time limit, and with `--alone` keeps out a second copy | [`timeout` and `flock`](../tools/guizo_tools/same_limits.py), which come with Linux |
| [`keep_registry`](keep_registry/src/main.rt) | Keeps what a server knows of its machines in a file, with one line of JSON for each | [The crate serde_json](keep_registry/original/src/main.rs) |
| [`print_matching_lines`](print_matching_lines/src/main.rt) | Prints each line that has a match for a pattern | [`grep -E`](../tools/guizo_tools/same_lines.py), which comes with Linux |

```console
$ printf 'docs/aux.md\0src/main.rs\0' | check_windows_paths
docs/aux.md: reserved device name: Windows cannot check this path out
$ echo $?
2
```

The list comes on the standard input, as `git ls-files -z` writes it.

```console
$ printf abc | print_sha256
ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad
```

`print_sha256` and the library that it uses, [`sha256`](sha256/README.md), are EXPERIMENTAL and not for secrets. They are the ones that another project wrote and proved. [ports.toml](../registry/ports.toml) says which project and at what commit, and the page of the library says what was checked before they came in.

`report_host` and `report_usage` use the library [`host_facts`](host_facts/README.md). Its page says what is proved about them, what is only tested, and how they were compared with sysinfo.

The four programs for messages use the library [`messages`](messages/README.md). Its page has the messages, what is proved about them, what is only compared, and what one more of them costs.

`run_with_limit` uses the library [`time_limit`](time_limit/README.md). It is the one program here that calls C, because the library of the language can't start a program. Its verdict names the three functions that it takes on trust. The page says what is proved around them, and what the proof can't see.

`keep_registry` uses the library [`machines`](machines/README.md). Its page has the file and how to read it with `jq`, what is proved, and what is left when the program is ended while it saves.

`print_matching_lines` uses the library [`coilregex`](coilregex/README.md), which another project wrote and proved. [Its own page](print_matching_lines/README.md) says what is proved, how it was compared with `grep`, and what it can't do yet.

The rest of this page is about the first two programs.

## What is proved

This is the contract of `main` in `check_windows_paths`. The compiler builds the program only when the proof of it is right.

```
always io { Own (OnCourse λ input output. output ≡ rules.report input) io.log }
ensures io {
    Exits (λ input output. (result ≡ rules.status input) × (output ≡ rules.report input))
      (all_calls io.log) result
}
```

| In the contract | In words |
|---|---|
| `output ≡ rules.report input` | What the program prints is the report that the rules give for what it read. No path is missing and none is added. |
| `result ≡ rules.status input` | It exits with 0 when there is nothing to report, and with 2 when there is. |
| `Exits` | Both hold when no read and no write failed. When one failed, the program exits with 1. |
| `always`, `OnCourse` | At every moment, what it has printed is the start of the right report. A run that is cut short has printed nothing false. |
| `#![never_panics]` | It never panics. It may abort when memory runs out. |

The rules are in [Rules.antt](windows_paths/specs/Rules.antt), about a hundred lines. That is the file to read to know what the program promises: each part of a path is looked at by itself, and it is refused for a reserved device name, for a character that Windows refuses, or for a dot or a space at its end.

The contract of `main` in [`print_sha256`](print_sha256/src/main.rt) says this:

| When | What the program does |
|---|---|
| It reads fewer than 2^61 bytes | It prints their SHA-256 as 64 hexadecimal digits and an end of line, and exits with 0. |
| It reads 2^61 bytes or more | It prints nothing, and exits with 2. |
| A read or a write fails | It exits with 1. What it has printed by then is the start of the right answer. |

It never panics either. It keeps the whole message in memory, and may abort when memory runs out. What the contract calls SHA-256 is the specification of the library. [Its page](sha256/README.md#how-the-specification-was-checked) says how that was checked.

## How the rules themselves are checked

A proof says that the program follows the rules. It cannot say that the rules are the right ones. Two checks look at that from outside the proof. [Run 51227814308](https://github.com/cfigueiroa/guizo/actions/runs/51227814308) made both for `check_windows_paths` on 2026-12-22 ([record](../measurements/programs-run-51227814308.json)).

- **The same answers as the Python version.** Both read the same lists, and what they print and their exit status are compared: 939 lists written to reach each rule, 2,000 drawn at random, and the files of this repository. No answer differs (MEASURED).
- **Thirteen mistakes.** Each file in the `mistakes` folders changes one place of the program: a port with two digits is taken for a device, the last path of the list is forgotten, the program reports a path and exits with 0. The compiler has to refuse each one, and its first error has to be the one that the file names. All thirteen were refused (MEASURED).

For `print_sha256` and its library there are three:

- **The same digests as Python.** The program and `hashlib` read the same 3,205 messages: four that are published with their digests, one of them a million bytes long, one of each length from 0 to 200, and 3,000 drawn at random. No digest differs (MEASURED).
- **Sixteen mistakes.** Eleven are in the library and five in the program. All sixteen were refused (MEASURED).
- **The tests that came with the library.** All 22 pass (MEASURED).

[Run 51248747422](https://github.com/cfigueiroa/guizo/actions/runs/51248747422) made them on 2026-12-23 ([record](../measurements/programs-run-51248747422.json)). It took the verdict on the proofs, and on those 22 tests, from [run 51246766775](https://github.com/cfigueiroa/guizo/actions/runs/51246766775) of the same day, because nothing under them had changed. That run checked the proofs and found the same digests. It ended as a failure, because the compiler refused two of the mistakes with other words than their files had.

## What is not proved

- **Two rules of `check_windows_paths` are not here yet.** The Python version also refuses two paths that differ only in case, and a file whose name is also needed as a folder. Until both are ported, this program does not replace the Python version. The two work side by side, as the next part says.
- **That Windows has no other rule.** The rules are the ones that the Python version had.
- **That `print_sha256` is safe with secrets.** Nobody has shown that it takes the same time for every message of one length, and it leaves in memory what it read. [The page of the library](sha256/README.md#what-is-not-proved) says more.
- **The tools under the proof.** The compiler, the checker of proofs, Linux and the machine are trusted. What the project knows about each is in [KNOWN_LIMITATIONS.md](../docs/KNOWN_LIMITATIONS.md).

## Where it is used

The workflow [`guizo-checks`](../../.github/workflows/guizo-checks.yml) runs on every change of this repository. It gives the proved program every path of the tree:

```sh
python3 guizo/tools/run.py windows-paths --program PATH_TO_check_windows_paths
```

The program says what is wrong with the spelling of each path. The rule in Python is asked the same, and the check fails when the two answers differ. The two rules that are not ported yet are asked in Python only.

The check does not prove the program, which would take too long. It takes the one that a run of `programs` proved and kept, under a name made from the compiler, the library, the script and the sources of the programs. When any of them changes, there is no program under the new name until `programs` has proved it. Until then the rule in Python is asked alone, and the run says so.

No check uses `print_sha256` yet. It shows that a program here can use a library that came from another project without a copy of its code.

## Running it

The compiler and the programs that it builds need Linux on x86-64 with AVX2. With a compiler at hand, this proves every program, compares the answers and puts the mistakes in, one at a time:

```sh
guizo/ci/programs.sh prove PATH_TO_COMPILER OUTPUT_FOLDER CACHE_FOLDER
```

The workflow [`programs`](../../.github/workflows/programs.yml) runs the same script when something in this folder or in the library under it changes. The first run also checks the proofs of the standard library, and took 738 seconds. When those results are kept, proving `check_windows_paths` takes 43 seconds, and `print_sha256` with its library 61. Refusing a mistake takes 2 to 5 seconds, and up to 31 in the library of the SHA-256 (MEASURED, on runners with four processors).

## Adding a mistake

A mistake is a file `mistakes/NAME.diff` in the folder of the crate that it changes. Before the diff it says in words what goes wrong, and on a line `Refused with:` a text that the first error of the compiler must have. A mistake that no longer fits the program, or that is refused for another reason, fails the run.
