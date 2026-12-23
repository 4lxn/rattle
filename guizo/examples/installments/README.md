# Installments

`installments` splits a price into installments and prints one on each line. It takes the price in cents:

```console
$ bazel run //installments -- 10000 3
33.34
33.33
33.33
```

100.00 does not divide by three: three times 33.33 is 99.99. The cent that is left goes to the first installment.

## What is proved

The function that splits the price comes with a contract, in [src/main.rt](src/main.rt), and the build fails unless a proof shows that the function keeps it:

```rust
#[total]
fn split(total: u64, count: u64) -> Vec<u64>
    requires { 0 < count }
    ensures nothing_is_lost { specs.sum result ≡ total }
    ensures as_many_as_asked { length result ≡ count }
    ensures fair { specs.Fair result }
```

| Promise | In words |
|---|---|
| `nothing_is_lost` | The installments add up to the price, to the cent |
| `as_many_as_asked` | There are as many installments as were asked for |
| `fair` | No installment is more than one cent above another |
| `#[total]` | The function ends, and it does not panic |

The promises hold for every price and every count above zero that fit in 64 bits, and not only for those that a test tried. Together they leave one thing open: which installments get the cent more.

Whoever reviews this program reads the contract and the definitions of `sum` and `Fair`, in [specs/Lib.antt](specs/Lib.antt). The proof, in [proofs](proofs), is for the compiler to check.

## The same program with a mistake

[mistake.diff](mistake.diff) takes the price to divide exactly, and forgets the cents that are left:

```diff
     let least = total / count;
-    let left = total % count;
+    let left = 0;
     let mut parts = Vec::new();
```

A test with 100.00 in four does not see the mistake, since both programs print 25.00 four times. The compiler refuses the program, and its error names the promise that it could not prove:

```text
error: `split` has goals that its tactic doesn't prove
...
    goal returns-clause-nothing_is_lost, line 26 : ⟦specs.sum result ≡ total⟧ where total = args.total, result = loop-i.parts
```

[harmless.diff](harmless.diff) is there to compare. It writes the same sum the other way around, and the compiler accepts that program with the same proof.

What continuous integration did with the three programs, and what that shows, is on [the page about small programs](../../docs/SMALL_PROGRAM.md).

## Running it

It needs Linux on x86-64, Bazel, and the Rattle compiler at `rattle/build/rattle`, which takes [hours to build](../../../rattle/README.md#building-from-source). In the folder `guizo/examples`:

```sh
bazel run //installments -- 10000 3
```

The first time, this proves the parts of Rattle's library that the program stands on too, which takes some minutes. To see the refusal, put the mistake in, build, and take it out again:

```sh
patch -p1 -d installments < installments/mistake.diff
bazel build //installments
patch -R -p1 -d installments < installments/mistake.diff
```

[guizo/ci/installments.sh](../../ci/installments.sh) does all that this page describes, and [a workflow](../../../.github/workflows/installments.yml) runs it.

## What is not proved

- **What `main` does.** It reads the two numbers and prints the amounts, and that is only tested.
- **That there is enough memory.** Someone who asks for billions of installments can use all of it, and the program is then stopped. Upstream says so of every verified program (`rattle/README.md:27`).
- **That the compiler is right.** Its executable is not verified (`rattle/README.md:21`).
