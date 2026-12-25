# cargo guizo

This runs the tests of a program, times it, shows which lines ran, looks for inputs that crash it, and handles packages of more than one crate. It is `cargo rattle` of [Open Rattle](https://github.com/openrattleorg/rattle), changed to work with an installation of Guizo.

**None of its commands proves anything.** A test tries the inputs that somebody wrote. A proof covers every input, and [`guizo prove`](../toolchain/README.md) is the command that checks one. When a test, a measurement or a build here ends well, the command says that nothing was proved.

| | |
|---|---|
| Origin | [openrattleorg/rattle](https://github.com/openrattleorg/rattle), the folder `stack/cargo-rattle` |
| Commit | `a0582d826dd6f805ca2345c12ac156852eceab3c` |
| Licence | Apache-2.0, in [LICENSE](LICENSE) |
| Level | PORTED. It is a program in Python, and no proof is about it |
| Tests | The ones that came with it, without those [named below](#what-was-left-out), and [`test_guizo.py`](tests/test_guizo.py) |

## Use it

`guizo test`, `guizo bench`, `guizo coverage` and `guizo fuzz` come after v0.1.0-alpha.4 of [the toolchain](../toolchain/README.md), and need Python 3.11 or later. They call `cargo-guizo`, in the same folder `bin`. The others are commands of `cargo-guizo`. If you have Cargo, `cargo guizo` is the same command.

### With v0.1.0-alpha.4

That version does not have these commands, but its compiler can do what they need. Get this repository, go to the folder of your program, and call the command in the checkout:

```sh
git clone --depth 1 https://github.com/cfigueiroa/guizo ~/guizo-checkout
cd change
~/guizo-checkout/guizo/cargo/cargo-guizo test
```

It takes the compiler of `~/.guizo`, or of the folder that `GUIZO_HOME` names. `bench`, `coverage` and `fuzz` work in the same way. The run below tried all four so, in the cases of [`cargo.sh`](../ci/cargo.sh) that begin with `checkout`. Where this page says `guizo test change`, that is `cargo-guizo test` in the folder `change`.

### Tests

What follows is what the commands printed in [run 51832971161](https://github.com/cfigueiroa/guizo/actions/runs/51832971161), with the compiler of v0.1.0-alpha.4. The program is the one that `guizo new change` makes, with two tests at the end of `src/main.rt`:

```rust
#[cfg(test)]
mod tests {
    use super::change;

    #[test]
    fn a_note_of_twenty() {
        assert!(change(1250, 2000) == 750);
    }

    #[test]
    fn the_exact_price() {
        assert!(change(1250, 1250) == 0);
    }
}
```

```text
$ guizo test change
   Compiling change v0.0.0 (/work/change)

running 2 tests of `change`
test change::tests::a_note_of_twenty ... ok
test change::tests::the_exact_price ... ok

test result: ok. 2 passed; 0 failed; 0 ignored; 0 filtered out

note: nothing was proved. A test covers its own inputs and no others. `guizo prove` is what checks the contracts of a program, for every input.
```

When a test fails, the command ends with status 101. Here the second test asks for 1 cent of change after an exact payment:

```text
$ guizo test wrong
   Compiling wrong v0.0.0 (/work/wrong)

running 2 tests of `wrong`
test wrong::tests::a_note_of_twenty ... ok
test wrong::tests::the_exact_price ... FAILED

---- wrong::tests::the_exact_price: panicked ----

test result: FAILED. 1 passed; 1 failed; 0 ignored; 0 filtered out

error: 1 test failed
```

It ends with status 1 if there is no test to run, or if no test has the name that you gave.

### A mistake that the tests miss

This program keeps what is over 10.00 of the change. Both tests above still pass, and `guizo test` prints for it what it printed above.

The proof is about every price, so it finds the mistake. The compiler even names a case, 1001 paid for a price of 0, and the command ends with status 1:

```text
$ guizo prove --name change mistake
error: `change` has goals that its tactic doesn't prove
 --> /work/mistake/src/main.rt:5:1
  |
5 | fn change(price: u64, paid: u64) -> u64
  | ^
[...]
    goal returns-clause-nothing_is_kept, line 9 : ⟦price + result ≡ paid⟧ where price = args.price, paid = args.paid, result = if-paid-gt1000.value
      -- change the statement, or bring in a hypothesis that rules out the values shown — `grind_qf`: the goal does not follow.
[...]
      -- at `known.args.paid` = `1001`, `known.args.price` = `0`, `known.if-paid-gt1000.value` = `1000`, `Prim.Native.Nat.◌-◌ known.args.paid known.args.price` = `1001`
[...]
found 1 error
guizo: change is refused: not every proof holds
```

### What a test cannot see

`change` asks its callers for one thing: the price is no more than what was paid. **No test checks a contract**, and a program that was not proved does not stop at an overflow or a bad index. Here a test breaks that promise, the subtraction goes below zero, and the test passes with a wrong number:

```rust
assert!(change(2000, 1250) > 1000000);
```

```text
$ guizo test forbidden
   Compiling forbidden v0.0.0 (/work/forbidden)

running 2 tests of `forbidden`
test forbidden::tests::a_note_of_twenty ... ok
test forbidden::tests::the_exact_price ... ok

test result: ok. 2 passed; 0 failed; 0 ignored; 0 filtered out

note: nothing was proved. A test covers its own inputs and no others. `guizo prove` is what checks the contracts of a program, for every input.
```

In a file with `#![dialect(Rust)]` an overflow and a bad index do stop the program ([the guide](../../rattle/docs/GUIDE.md)), so a test and the fuzzer see them there. The library below has that line.

### Which lines ran

```text
$ guizo coverage change --test
[...]
File          Lines  Missed      Run  Missed lines
src/main.rt       2       1    50.0%  14
Total             2       1    50.0%
```

A line that ran is not a line that is right. In the program with the mistake, all the lines can run and all the tests can pass.

### How long it takes

Each file in `benches/` is a program with a `main`. The next run compares with this one, and says whether the difference is more than noise.

```text
$ guizo bench --sample-size 10 --warm-up-time 0
     Running benches/many.rt
Benchmarking many: Warming up for 0 s (one run)
Benchmarking many: Collecting 10 samples (one run of the program each)
many                    time:   [358.34 µs 380.71 µs 411.22 µs]
                        noise:  17.77% (this run: 17.77%; at least 2%)
Found 1 outlier among 10 measurements (10.00%)
  1 (10.00%) high mild
note: nothing was proved, so the program comes with no guarantee. `guizo prove` is what checks its contracts.
```

### Inputs that crash it

A target is a program in `fuzz/fuzz_targets/` that reads the file named by its first argument. This one gives the file to a function that reads texts such as `12 stops`. Its test passes. For a text that ends after the number, it looks one place too far:

```text
$ guizo fuzz run number --seed 1 --max-len 24 --max-total-time 300
INFO: Seed: 1
INFO: 0 seed inputs in fuzz/corpus/number
INFO: guided by coverage: 14 marks
#1	NEW	cov: 8	corp: 1	len: 0
[...]
#46	NEW	cov: 10	corp: 2	len: 13
#64	pulse	cov: 10	corp: 2

==== the program panicked ====
panicked at /work/fare/src/lib.rt:25:59:
index out of bounds
Failing input written to fuzz/artifacts/number/crash-ac3478d69a3c81fa62e60f5c3696165a4e5e6ac4

[...]
```

A run that finds no crash is not a proof that there is none.

### Packages

A package is a folder with a manifest, `Rattle.json`, that names its crates and the packages that it uses. `test` runs the `#[test]` functions of its crates, the programs of its `tests/`, and the examples in its comments:

```text
$ guizo test
   Compiling fare v0.1.0 (/work/fare)

running 4 tests of `fare`
test fare::tests::a_short_ride ... ok
test fare::tests::a_long_ride ... ok
test fare::tests::a_number_before_a_word ... ok
test fare::tests::too_many_stops ... ok

test result: ok. 4 passed; 0 failed; 0 ignored; 0 filtered out

   Compiling fare v0.1.0 (/work/fare)
    Finished `dev` profile target(s) in 0.60s
note: nothing was proved, so the program comes with no guarantee. `guizo prove` is what checks its contracts.

running 1 integration test
test tests/prices.rt ... ok

test result: ok. 1 passed; 0 failed

   Doc-tests fare

running 1 doc test
test src/lib.rt - price (line 6) ... ok

test result: ok. 1 passed; 0 failed; 0 ignored; 0 filtered out
note: nothing was proved. A test covers its own inputs and no others. `guizo prove` is what checks the contracts of a program, for every input.
```

`cargo-guizo add` takes one from a folder, a git repository or the address of a `.zip`, writes the SHA-256 of an archive in the manifest, and never runs what it brings.

```text
$ cargo-guizo tree
ride v0.1.0 (/work/ride)
└── fare v0.1.0 (/work/fare)
```

**Guizo has no package index.** No command asks one, or sends anything, unless you name an index yourself, with `--index` or in `.rattle/config.toml`. Open Rattle has one, and `cargo rattle` asks it by default.

## Each command

"Same" means that it works as in Open Rattle. No command needed a change in the compiler: those of `cargo rattle` that use an option which only the compiler of Open Rattle has do it on Windows alone. The last column names the case of [`cargo.sh`](../ci/cargo.sh) that ran it with the published compiler.

| Command | Against `cargo rattle` | Case |
|---|---|---|
| `test` | Changed. There, `#[test]` functions need Bazel | `test`, `test-fails`, `package-test` |
| `coverage` | Same | `coverage`, `coverage-test`, `package-coverage` |
| `bench` | Same | `bench`, `bench-again` |
| `fuzz` | Same | `fuzz`, `fuzz-list` |
| `build`, `run`, `check` | Same, and they take a folder without a manifest | `build`, `run`, `check` |
| `new`, `init`, `clean`, `pack` | Same | `package-new`, `pack`. The other two only in the tests |
| `add`, `remove` | Same for a folder, a git repository and an address. A name needs an index that you name | `add-path`, `add-archive`, `remove`. Git only in the tests |
| `lock`, `vendor`, `tree`, `metadata` | Same | The cases with their names |
| `update`, `search`, `publish`, `yank` | They need an index that you name | `no-index`, and the tests |
| `toolchain` | Changed. It can link another installation of Guizo | `toolchain-link`, `toolchain-which`, `run-with-toolchain` |
| `install`, `proof-status` | Same. They are for a folder with Bazel | Only in the tests |

## What was left out

| What | Why |
|---|---|
| `cargo-rattle.cmd` and `windows/launcher.rs` | There is no compiler of Guizo for Windows |
| `GUIDE.md` | It is about the package index of Open Rattle |
| `README.md` | This page takes its place |
| `tests/test_index_round_trip.py` | It asks the validator of that index, which is not here |
| The class `Package` of `tests/test_real_compiler.py` | It is about how Open Rattle packs its compiler. [`try.sh`](../toolchain/try.sh) asks that of the toolchain of Guizo |
| Two tests, in `test_publish.py` and `test_search.py` | They say which index is asked by default, and here there is none |

The tests for Windows came along, and the run skips them. The files in `tests/fixtures`, and `tests/resolver.json`, came as they were and have no note, because they are data.

## Not done, or not checked

- **Proofs of packages.** `guizo prove` takes one crate. No command here proves a package that has more, or uses another one. That takes Bazel and [a checkout](../programs/README.md).
- **Bazel.** `test` in a Bazel module, `install` and `proof-status` were not tried with a real Bazel.
- **Cargo.** `cargo guizo` was called as Cargo calls it, and not by Cargo.
- **Other systems.** All of it ran on Ubuntu 24.04, on x86-64. There is no compiler of Guizo for macOS or Windows.
- **The words of the commands.** Some still speak of Bazel where nothing here needs it, as `add` does when it says who fetches an archive.

## Follow the origin

[`take.py`](take.py) took the files, renamed the command in them, and wrote in each what changed. It also merges a later commit:

```sh
git fetch https://github.com/openrattleorg/rattle main
python3 guizo/cargo/take.py FETCH_HEAD
```

It keeps what was changed here, and leaves conflicts in the file. The workflow [`cargo`](../../.github/workflows/cargo.yml) then runs the tests.

## Whose work this is

`cargo-guizo` is nearly all the work of the authors of `cargo rattle`: Copyright 2026 Zdgsd, and its tests Copyright 2026 Open Rattle contributors. The history of the folder up to the commit above names AlxcBTW, noler-projects, Farouk Umar, Schnuffel356, x, Dr Alex Mitre, Justin Leitgeb, ravageops and Sujay Jayakar. Open Rattle is not affiliated with Guizo, and has not endorsed this.
