# db_value (zero-`core` proved kernel)

Standalone, zero-dependency (`uses_core = False`) Rattle crate proving 15 pure kernel functions that model [`stack/db`](../../db/README.md)'s core invariants, verified end-to-end with `rattle verdict` (**0 `core`, 0 `std`, 0 `alloc`, 0 axioms, 0 `unproved`, 0 holes from root to binary**).

## Proved functions ([`src/lib.rt`](src/lib.rt) ↔ [`specs/Lib.antt`](specs/Lib.antt))

- **ValueModel:** `fits`, `rank`, `of_truth`, `truth_int`
- **Kleene 3-valued logic:** `not_truth`, `and_truth`, `or_truth`, `keeps`
- **Aggregate steps:** `count_step`, `sum_step` (overflow-checked, `NULL`-skipping)
- **Schema & file bounds:** `schema_ok` (`pk => not_null`), `fits_rows` (biconditional `(result ≡ true) ↔ (n * each ≤ left)`)
- **Local equality helpers:** `eq_truth`, `eq_maybe_u8`, `eq_maybe_u64` (using local `MaybeU8`/`MaybeU64` instead of `core::option::Option` / `core::cmp::PartialEq`)

## Layout

- [`src/lib.rt`](src/lib.rt) — zero-`core` library (`db_value`)
- [`specs/Lib.antt`](specs/Lib.antt) — mathematical specs
- [`proofs/Lib.antt`](proofs/Lib.antt) — proof module (zero `Rattle.core` imports)
- [`check/src/main.rt`](check/src/main.rt) — exhaustive statically proved test suite (`ensures { result ≡ 0 }`): 6/6 `fits`, 9/9 `and_truth`, 9/9 `or_truth`, 3/3 `not_truth`/`keeps`/`of_truth`/`rank`, 4/4 `schema_ok`, `truth_int` classes, equality mismatches, and exact `u64::MAX` / `u64::MAX / 27` overflow boundaries
- [`bench/src/main.rt`](bench/src/main.rt) — LCG-driven 10M-iteration (80M kernel calls) `-O3` microbenchmark
- [`prove.sh`](prove.sh) — Docker runner using persistent cache volume `rattle-logic-cache` (`logic.checked` only, **157 MB**, no `core` cache needed) and warm container `rattle-dx`

## Commands

```sh
./stack/db-rt/value-proved/prove.sh check          # interface + contracts + theorem + typing (~9.6 s warm)
./stack/db-rt/value-proved/prove.sh verdict        # full chain -> 78 KB verified x86-64 ELF, exit 0
./stack/db-rt/value-proved/prove.sh try and_truth  # --trial --only and_truth --no-callees (~3.8 s)
./stack/db-rt/value-proved/prove.sh ablation       # verify 3/3 mutations are rejected
./stack/db-rt/value-proved/prove.sh bench          # -O3 10M-iter microbenchmark
./stack/db-rt/value-proved/prove.sh stop           # stop & remove warm container `rattle-dx`
```

## Measured results (Docker `dmitriiz/rattle:latest`, linux/amd64 on Apple M1 Max)

- Cold one-time `rattle logic` (42 libraries incl. SHA-256-verified `RattleCallTable` from `/opt/rattle/x86-model`): **16.26 s** (**157 MB**).
- `db_value`: `contracts` **590 KB**, `theorem` **732 KB**, `typing` **744 KB**; warm check **~9.61 s** (`0.23 + 3.37 + 4.46 + 1.56 s`).
- `db_value_check` + `rattle verdict`: **~9.40 s** → **78 KB** verified x86-64 Linux ELF, executed with exit status **`0`**.
- `prove.sh ablation`: **3/3 caught** (`and_truth`, `fits_rows` `<=` → `<`, `schema_ok` → `true`).
- `prove.sh bench` (`--unproved -O3` harness calling proved `db_value` functions): **0.755 s** compile, **62 KB** ELF, 10M iters (80M kernel calls) in **231.74 ms** (**23.17 ns/iter**, **43.2 M iters/s**).

## Note on Bazel

`BUILD.bazel` and `MODULE.bazel` match the layout of `stack/crypto/`. Verification here ran via `prove.sh` against the prebuilt `rattle` binary in `docker.io/dmitriiz/rattle:latest`; full `bazel build` inside this directory was not run on this machine.
