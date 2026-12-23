# The project's own programs

The code of this project is meant to be written in its own language. Its tools started in Python, because no compiler existed yet ([decision 0004](../docs/DECISIONS/0004-tools-in-python-for-now.md)). This folder holds the ones that have been ported since, each with a contract and a proof.

| Program | What it does | The Python version |
|---|---|---|
| [`check_windows_paths`](check_windows_paths/src/main.rt) | Reads a list of paths and names each one that Windows cannot check out | [windows_paths.py](../tools/guizo_tools/windows_paths.py) |

```console
$ printf 'docs/aux.md\0src/main.rs\0' | check_windows_paths
docs/aux.md: reserved device name: Windows cannot check this path out
$ echo $?
2
```

The list comes on the standard input, as `git ls-files -z` writes it.

## What is proved

This is the contract of `main`. The compiler builds the program only when the proof of it is right.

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

## How the rules themselves are checked

A proof says that the program follows the rules. It cannot say that the rules are the right ones. Two checks look at that from outside the proof. [Run 51227814308](https://github.com/cfigueiroa/guizo/actions/runs/51227814308) made both on 2026-12-22 ([record](../measurements/programs-run-51227814308.json)).

- **The same answers as the Python version.** Both read the same lists, and what they print and their exit status are compared: 939 lists written to reach each rule, 2,000 drawn at random, and the files of this repository. No answer differs (MEASURED).
- **Thirteen mistakes.** Each file in the `mistakes` folders changes one place of the program: a port with two digits is taken for a device, the last path of the list is forgotten, the program reports a path and exits with 0. The compiler has to refuse each one, and its first error has to be the one that the file names. All thirteen were refused (MEASURED).

## What is not proved

- **Two rules are not here yet.** The Python version also refuses two paths that differ only in case, and a file whose name is also needed as a folder. Until both are ported, this program does not replace the Python version. The two work side by side, as the next part says.
- **That Windows has no other rule.** The rules are the ones that the Python version had.
- **The tools under the proof.** The compiler, the checker of proofs, Linux and the machine are trusted. What the project knows about each is in [KNOWN_LIMITATIONS.md](../docs/KNOWN_LIMITATIONS.md).

## Where it is used

The workflow [`guizo-checks`](../../.github/workflows/guizo-checks.yml) runs on every change of this repository. It gives the proved program every path of the tree:

```sh
python3 guizo/tools/run.py windows-paths --program PATH_TO_check_windows_paths
```

The program says what is wrong with the spelling of each path. The rule in Python is asked the same, and the check fails when the two answers differ. The two rules that are not ported yet are asked in Python only.

The check does not prove the program, which would take too long. It takes the one that a run of `programs` proved and kept, under a name made from the compiler, the library, the script and the sources of the programs. When any of them changes, there is no program under the new name until `programs` has proved it. Until then the rule in Python is asked alone, and the run says so.

## Running it

The compiler and the programs that it builds need Linux on x86-64 with AVX2. With a compiler at hand, this proves every program, compares the answers and puts the mistakes in, one at a time:

```sh
guizo/ci/programs.sh prove PATH_TO_COMPILER OUTPUT_FOLDER CACHE_FOLDER
```

The workflow [`programs`](../../.github/workflows/programs.yml) runs the same script when something in this folder or in the library under it changes. The first run also checks the proofs of the standard library, and took 738 seconds. When those results are kept, proving the program takes 43 seconds and refusing a mistake 2 to 4 (MEASURED, on runners with four processors).

## Adding a mistake

A mistake is a file `mistakes/NAME.diff` in the folder of the crate that it changes. Before the diff it says in words what goes wrong, and on a line `Refused with:` a text that the first error of the compiler must have. A mistake that no longer fits the program, or that is refused for another reason, fails the run.
