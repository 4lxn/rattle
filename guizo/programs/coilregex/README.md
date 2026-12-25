# coilregex

This library finds the first match of a regular expression in a text, and its longest end. It was written and proved in Rattle by another project. It is here as it was there, and [`print_matching_lines`](../print_matching_lines/README.md) uses it.

| | |
|---|---|
| Origin | [iluebbe/coilregex](https://github.com/iluebbe/coilregex) |
| Commit | `5699f986b129d503f6bdb610dc2fe2850ac99053` |
| Licence | Apache-2.0, with the origin's own [LICENSE](LICENSE). Its NOTICE says: Copyright 2026 the coilregex authors. |
| What was taken | The whole folder `coilregex` of the origin: `src`, `specs`, `proofs` and `BUILD.bazel`. Its command line program, its scripts and its other tests were left there. |
| What was changed | Each file starts with a note that says where it came from. Without the note, each one has the bytes of the origin (VERIFIED, by a script that compared all 24 files). |
| What was added | This page |

## What is proved

| Function | What the proof says |
|---|---|
| `Regex::new` | It takes the patterns that [specs/Syntax.antt](specs/Syntax.antt) describes, and gives `None` for every other text. |
| `matches` | It says whether the expression stands for the whole text, by [specs/Meaning.antt](specs/Meaning.antt). |
| `find` | It gives where the first match starts, and the last place where a match from there ends. It gives `None` only if no part of the text matches. |

Every function is `#[total]`: it does not panic, and it ends.

[Run 51729082800](https://github.com/cfigueiroa/guizo/actions/runs/51729082800) checked these proofs on 2026-12-25 with the published compiler of this project, and ran the tests that came with the library ([record](../../measurements/programs-run-51729082800.json)). The proofs were accepted and the tests pass (MEASURED).

## Patterns

| Pattern | Stands for |
|---|---|
| `a` | This byte, if it is no sign with a meaning of its own |
| `.` | Any byte but the end of a line |
| `\d` `\w` `\s` | A digit, a letter, digit or `_`, and a space. `\D` `\W` `\S` stand for any other byte |
| `\n` `\r` `\t` `\.` | The end of a line, a carriage return, a tab, and the sign itself |
| `[a-z_]` `[^a-z_]` | One of these bytes, or any other |
| `ab` `a\|b` `(a)` | One after the other, one of the two, a group |
| `a*` `a+` `a?` | Any number, at least one, at most one |

It works on bytes, so `.` takes one byte of a longer UTF-8 character. Groups may nest 100 deep. **`^`, `$` and counts like `{2,5}` are not there yet.** A pattern that has one is refused, and not taken to mean something else.

## What was not checked here

- **Its speed, as a proof.** The code visits each part of the expression once for each byte of the text, so a pattern like `(a*)*b` can't make it slow. This follows from how it is built, and no proof says it.
- **That a pattern means what it means to others.** The origin compares its program with a slow search in Python and with Python's `re`. This project did not run that comparison. It compared only the lines that `print_matching_lines` prints with those of `grep -E` ([how](../print_matching_lines/README.md#how-it-was-compared-with-grep)).

## Using it

```python
deps = ["//coilregex"],  # in the BUILD.bazel of the program
```

```rust
let time = coilregex::Regex::new(br"([01]\d|2[0-3]):[0-5]\d")?;
time.find(b"at 07:30, 12")  // Some((3, 8))
```
