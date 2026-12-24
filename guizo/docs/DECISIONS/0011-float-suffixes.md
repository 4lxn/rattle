# 0011. A decimal number with a float's suffix is read as a float

- Status: Accepted
- Date: 2026-12-24

## Context

- In Rust `1f32` is a float: one integer token "which has a suffix and no radix indicator" may be a float literal expression ([Rust Reference](https://doc.rust-lang.org/reference/expressions/literal-expr.html#r-expr.literal.float.intro)). The bound of 128 bits holds for integers alone.
- The base reads it as an integer with the suffix `f32`, on purpose. Its reader of numbers, `rattle/compiler/syntax/src/literal.rt`, says so in a comment, and the specification of that reader says the same (VERIFIED, read at the base commit).
- Every later step then has to find out that the number is a float. Two of them did not. `concat!` refused `0007f64`, and a number of 2^128 or more was refused as too large, though a float has room for it. xWuWux found and described both in [issue 54](https://github.com/cfigueiroa/guizo/issues/54), with what rustc prints for 21 such numbers.
- [Record 0006](0006-upstream-corrections.md) took upstream pull request 21, which has `concat!` look at the text of the token again. That mends the first of the two and not the second. It also rests on something that no contract said: that the text is that of the token.
- The issue asked for a decision, because either way to mend the second one changes a specification and a proof:
  - (a) keep the integer and skip the bound of 128 bits where the suffix is a float's;
  - (b) read such a number as a float from the start.

## Decision

Option (b), as xWuWux proposed it.

1. In the reader of numbers, an `f` right behind the decimal digits begins the suffix of a float. That is rustc's rule: it takes `1foo` for a float with a wrong suffix too.
2. The specification of the reader, `decimal_value` in `rattle/compiler/syntax/specs/Literals.antt`, says the same, and the proof follows it. No axiom and no unproved part is added.
3. The change of upstream pull request 21 to `rattle/compiler/syntax/expand/src/splice/eager.rt` is taken back, so that file is as in the base. The test of that pull request stays, and holds.

## Consequences

- One place decides what a number is. A later step that asks for a float gets one, and what asks for an integer, such as the length of an array, refuses `1f32`, as rustc does.
- No number below 2^128 changes its value. What changes for them is which of the two kinds a macro or a message sees.
- With a prefix nothing changes. `0x1f32` is an integer, since `f` is a digit there, and `0b1f32` is refused.
- The base has three places that take an integer with a float's suffix, in `rattle/compiler/typeck/src/checker/literals.rt`, `rattle/compiler/resolve/src/constant.rt` and `rattle/compiler/resolve/src/attributes.rt`. No decimal number reaches them now. They stay, because a divergence that changes nothing isn't worth its cost.
- The compiler takes some programs that it refused, and refuses none that it took, but for those that use such a number where an integer has to stand.

## What would change this

- A new upstream version that reads these numbers in another way. Then the fork takes upstream's way and drops its own.
- `f16` or `f128` as types of the language. The rule holds for them as it is, and the later steps would have to know them.

## Alternatives

- **Option (a).** It is the smaller change of the code. It leaves a number that says of itself that it is an integer, with a value that means nothing.
- **Nothing beyond pull request 21.** A program that is right in Rust stays refused, with a message that names a bound which does not apply.
