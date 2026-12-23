# Two small programs

In Rattle a program comes with a contract, which says what the program does, and with a proof that it does so. The build fails unless the proof holds. This page shows that on two small programs, in runs of 2026-12-22 that anyone can open:

- `cat`, a program of upstream that copies its input to its output, in [run 51049929291](https://github.com/cfigueiroa/guizo/actions/runs/51049929291). Most of this page is about it.
- [A program of this project's own](#a-program-of-this-projects-own), which splits a price into installments, in [run 51109164552](https://github.com/cfigueiroa/guizo/actions/runs/51109164552).

This is what the first of the two runs gave:

| What the run asked for | What it got |
|---|---|
| A program that copies its input to its output, with its proof | The proof was accepted, and the program ran |
| The same program with one mistake | It was refused, with an error in the proof |
| The program with the mistake, built without a proof | It copies a small file well. When the system took only a part of a write, it lost the rest and reported success |

Every verdict and figure about `cat` is of that one run and is MEASURED, with its [raw data](../measurements/small-program-run-51049929291.json), unless it says otherwise. [Run 51068803482](https://github.com/cfigueiroa/guizo/actions/runs/51068803482), of the same day and on other machines, gave the same verdicts and the same first error (MEASURED). Its raw output stays at the forge until 2027-03-22 and is not copied here. The program, its contract, its proof and the mistake are upstream's. The [workflow](../../.github/workflows/small-program.yml) and the [script](../ci/small-program.sh) that run them are this project's.

## The program and what it promises

The program is [cat](../../rattle/tests/programs/cat/src/main.rt), of 50 lines with its contract. The definitions that the contract uses take 51 lines more, and the proof 301. It reads its input into a buffer of 4,096 bytes and writes the buffer out, until the input ends. This is the part that writes (`rattle/tests/programs/cat/src/main.rt:13-24`):

```rust
/// A write may take only some of the bytes.
fn write_all(mut bytes: &[u8]) -> Result<(), Errno>
    requires io { specs.Behind io.old bytes.now × (length bytes.now ≤ 4096) }
    always io { specs.Own specs.Copying io.log }
    ensures io { elim result [ Ok _ ↦ specs.Behind io.new [] | Err _ ↦ specs.HasFailed io.new ] }
{
    while bytes.len() > 0 {
        let written = io::write(OUTPUT, bytes)?;
        bytes = bytes.split_at(written).1;
    }
    Ok(())
}
```

`requires`, `always` and `ensures` begin the contract of this function. That of the whole program is at `rattle/tests/programs/cat/src/main.rt:41-44`, in terms that `rattle/tests/programs/cat/specs/Lib.antt:17-51` defines. In words:

- After each system call, what the program has written is the beginning of what it has read, at most 4,096 bytes behind, and it has made no call but those reads and writes.
- If it ends with status 0, the input has ended, the output is all of it, and no call failed.
- If it ends with status 1, its last call failed.
- It never panics.

The contract does not say that the program ends, since its input may never end. It speaks of the system calls that the program makes, and not of what ends up on a disk (`rattle/docs/THREAT_MODEL.md:17`).

The run gave the program the text `hello`, which it printed. Then it had the program copy a file of 111,869,920 bytes, and the copy was the same byte for byte.

## The mistake

The system may take only a part of a write, and it says how much it took. With this change the program does not listen, and takes all of its buffer for written:

```diff
     while bytes.len() > 0 {
         let written = io::write(OUTPUT, bytes)?;
-        bytes = bytes.split_at(written).1;
+        bytes = bytes.split_at(bytes.len()).1;
     }
```

The mistake does not show as long as the system takes every byte. Built without a proof, this version copied a file of 3,000 bytes well. Then it had to copy the same file to one that may hold only 1,024 bytes, so that the system took 1,024 bytes of the first write and no more. This version lost the other 1,976 and ended with status 0, which means success. The proved program, in the same place, tried to write the rest, could not, and ended with status 1.

Asked for a proof of this version, the compiler refused it. This is its first error, cut where a list of 26 equations begins:

```text
error: list the missing equation with its arguments, or rewrite by `rw` or `simp`
  --> tests/programs/guizo_cat_refused/proofs/Lib.antt:34:77
   |
34 |         let same : drop count waiting ≡ known.split_at-bytes.result.1.now = cc in
   |                                                                             ^^
      `cc`: the equations do not join `drop count known.loop-bytes.bytes.now` to `known.split_at-bytes.result.1.now`, by congruence, computation and the laws of constructors; ...
```

The message is about the proof, and not about the mistake. The line that fails, `rattle/tests/programs/cat/proofs/Lib.antt:34`, says that what was waiting to be written, less the `count` bytes that the system took, is what the program keeps for its next turn. With the mistake that no longer follows, and `cc`, the tactic that should show it, says so. A reader has to get from there to the program.

A refusal says little if every change of that line is refused. So the run also changed the line without changing what it does, and that version was accepted:

```diff
-        bytes = bytes.split_at(written).1;
+        let _all = bytes.len(); bytes = bytes.split_at(written).1;
```

## Nine changes

Upstream has a test that makes nine changes to this program and to its sibling `cat/vectored` (`rattle/tests/programs/variants.sh:459-486`). It ran on a second machine, for these two programs alone. Each change was accepted or refused as the test asks, and each refusal was for the reason that the test names:

| Program | Change | Verdict |
|---|---|---|
| `cat` | A smaller buffer | Accepted |
| `cat` | Stopping at an empty read | Refused |
| `cat` | Holding back more than 4,096 bytes | Refused |
| `cat` | Reading the slice's length again | Accepted |
| `cat` | Ignoring a short write | Refused |
| `cat` | Aborting after an error | Refused |
| `cat/vectored` | Ignoring a short write | Refused |
| `cat/vectored` | Listing the wrong buffer | Refused |
| `cat/vectored` | Holding back more than 8,192 bytes | Refused |

## What else was proved on the way

A proved build needs the proofs of all that is below the program. So the first step also checked Rattle's logic and proved seven of the nine crates of the library, the ones that the program stands on: `access`, `alloc`, `core`, `global`, `heap`, `os` and `std`. Left out are the crates `arena` and `bump`, which the program does not need, and the modules that the library's own rules mark as `unproved`, which the theorem of a crate leaves out (`rattle/docs/REFERENCE.md:72`).

Nearly all of the time went there. The theorem of the program itself took 4 of the 645 seconds, and its verdict 3.

| Step | Seconds | Least memory available |
|---|---|---|
| Proves the program, with the logic and the library below it, and runs it | 645 | 6.0 GiB |
| Proves the version with the harmless change | 5 | 13.2 GiB |
| Refuses the version with the mistake | 3 | 13.5 GiB |
| Builds the version with the mistake without a proof | 3 | 13.6 GiB |
| Runs the test of nine changes, on the second machine, with the library to prove again | 761 | 7.0 GiB |

Both machines were free hosted runners with 4 logical processors and 15.6 GiB of memory, one with an Intel Xeon Platinum 8573C and the second with an AMD EPYC 7763. One run is an anecdote and not a timing: in the second run the first step took 509 seconds, on an Intel Xeon 6975P-C. Upstream gives about 5 minutes on 12 cores for the logic and the library (DOCUMENTED UPSTREAM, `rattle/README.md:38`).

## A program of this project's own

To see what the proof of `cat` is worth, a reader has to know what a short write is. The promises of [installments](../examples/installments/README.md) can be judged without that. It splits a price into installments, and 100.00 in three gives 33.34, 33.33 and 33.33. Its contract says that the installments add up to the price, that there are as many as were asked for, that none is more than a cent above another, and that the function that splits ends without a panic. The proof is about that function, and not about `main`, which reads the two numbers and prints the amounts.

| What the run asked for | What it got |
|---|---|
| The program, with its proof | The proof was accepted, and the program ran |
| The same program, with `least + 1` written `1 + least` and the same proof | It was accepted |
| The same program with one mistake | It was refused, with an error that names the promise that breaks |
| The program with the mistake, built without a proof | It splits 100.00 in four as the proved program does. In three it gives 33.33 three times, and a cent is lost |

The mistake takes the price to divide exactly, and forgets the cents that are left:

```diff
     let least = total / count;
-    let left = total % count;
+    let left = 0;
```

This is the error. Where the dots are stands the list of what the proof may use, and the advice at its end is left out:

```text
error: `split` has goals that its tactic doesn't prove
  --> installments_refused/src/main.rt:13:1
   |
13 | fn split(total: u64, count: u64) -> Vec<u64>
   | ^
...
    goal returns-clause-nothing_is_lost, line 26 : ⟦specs.sum result ≡ total⟧ where total = args.total, result = loop-i.parts
```

`nothing_is_lost` is the name that the contract gives to the promise that the installments add up to the price, and line 26 is where the function gives its result.

| Step | Seconds |
|---|---|
| Proves the program, with the logic and the library below it, and runs it | 769 |
| Proves the version with the harmless change | 8 |
| Refuses the version with the mistake | 3 |
| Builds the version with the mistake without a proof | 3 |

The verdicts and figures of this section are of [run 51109164552](https://github.com/cfigueiroa/guizo/actions/runs/51109164552) and are MEASURED, with their [raw data](../measurements/installments-run-51109164552.json). The machine was a free hosted runner with 4 logical processors and 15.6 GiB of memory, with an AMD EPYC 7763.

## What this does not show

- **That the compiler is right.** It is the one that this project built from the base in [run 50671801586](https://github.com/cfigueiroa/guizo/actions/runs/50671801586), and a second build, a resumed one, gave the same bytes ([BENCHMARKS.md](BENCHMARKS.md#the-resumed-second-build)). That compiler is itself not verified, as upstream says of every build of it (`rattle/README.md:21`): it links AnTT, and it is built without checking proofs. Of the tests that upstream has, only the one of the nine changes has run with it here.
- **That the executable does what was proved.** Proofs are about the compiler's intermediate code, and that this code says what the source says is trusted (`rattle/docs/THREAT_MODEL.md:22`). Upstream has a theorem that carries the proofs down to the executable, for programs without foreign code (DOCUMENTED UPSTREAM, `rattle/README.md:10`). No run of this project has checked that theorem.
- **Anything about a correction in this repository.** The checker is the one inside that compiler, from the sources of the base. A change of `antt/` reaches a verdict only after a new compiler is built.
- **That the programs end, or how much time and memory they take.** Of the second it is proved that the function that splits ends, and not that `main` does. Both can also still be stopped, as when they run out of stack (`rattle/docs/THREAT_MODEL.md:15`).
- **A formal proof by this project's own rule.** The label FORMALLY PROVEN asks for a checker that was built from source in the same run ([VERIFICATION.md](VERIFICATION.md)). This one came from an earlier run, so the label is MEASURED.

What has to be trusted for a verdict to mean what it says is on [TRUSTED_COMPUTING_BASE.md](TRUSTED_COMPUTING_BASE.md).

## To see it again

The page of each run shows the change and the error. Their files stay until 2027-03-22, and the raw data of both stays here. Each workflow runs when it, its script or, for the second, the program changes, and can be started by hand. Both take the compiler from the files of [run 50748933656](https://github.com/cfigueiroa/guizo/actions/runs/50748933656), which kept what the first build had made. The forge deletes those files on 2027-03-21, and after that the workflows need the compiler of a later build.

With a compiler of your own, `cat` is the first example of upstream's manual (`rattle/README.md:34`). In the folder `rattle/`:

```sh
echo hello | bazel run //tests/programs/cat
```

[The page of `installments`](../examples/installments/README.md#running-it) says how to run the other.
