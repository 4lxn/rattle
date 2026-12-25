# print_matching_lines

This program prints each line that has a match for a pattern, as `grep -E` does. The search is that of the library [`coilregex`](../coilregex/README.md), which another project wrote and proved.

```console
$ printf 'at 23:59\nat noon\nat 07:30' | print_matching_lines '[0-9]+:[0-5][0-9]'
at 23:59
at 07:30
$ echo $?
0
```

| Status | When |
|---|---|
| 0 | It printed a line. |
| 1 | No line has a match. |
| 2 | It was not given one pattern, or the text it was given is no pattern, or a read or a write failed. It says which on standard error. |

## What is proved

The contract of `main` is in [specs/Lib.antt](specs/Lib.antt), about a hundred lines. That is the file to read to know what the program promises.

- **Each line that has a match is printed, once and in the order of the text, and nothing else is.** What a match is, and which expression a pattern stands for, is said in the [`specs`](../coilregex/specs) of the library.
- **A text that is no pattern is refused.** The program then ends with 2, and has read and printed nothing.
- **It ends with 0 or 1 only when no read and no write failed.** Then it has read the whole text and printed the whole answer.
- **A run that is cut short has printed nothing false.** At every moment, what it has printed is the start of the right answer.
- **It never panics.**

## What is not proved

- **That a pattern means what it means to `grep`.** The comparison below looks at that.
- **What the program says on standard error.** The proof says that it writes there once and stops, and not what.
- **How much memory it needs.** It reads the whole text before it prints, so it can't follow a file that grows, and it may abort when memory runs out.

## What it can't do yet

`^`, `$` and counts like `{2,5}` are refused, and there is no option. It knows `\d`, which `grep -E` does not.

It is also slower than `grep`. For a text of 9.8 MB it took 0.11 to 0.57 seconds with three patterns, and `grep` took 0.01 to 0.03 (MEASURED once each, in [run 51727620099](https://github.com/cfigueiroa/guizo/actions/runs/51727620099)).

## How it was compared with grep

[Run 51729082800](https://github.com/cfigueiroa/guizo/actions/runs/51729082800) did all of this on 2026-12-25 ([record](../../measurements/programs-run-51729082800.json)).

- **The same lines as `grep -E`.** Both got the same patterns and texts, byte by byte (`LC_ALL=C`): 17 written by hand and 3,000 drawn at random. What they print and their status never differed. Ten texts that are no pattern of this program were refused (MEASURED). The patterns are of the kinds that both know, and no text has a byte 0, which `grep` treats in a way of its own.
- **Seven mistakes.** Each file in [`mistakes`](mistakes) changes one place of the program: the last line is lost, two lines run together, a write that failed ends well. The compiler refused each one, with the error that the file names (MEASURED).

`python3 guizo/tools/run.py same-lines PROGRAM` makes the comparison.
