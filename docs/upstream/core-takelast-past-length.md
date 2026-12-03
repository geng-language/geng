# `Array.takeLast n` and `Array.dropLast n` answer the wrong elements when `n` is longer than the array

**Repository:** `gren-lang/core`
**Found against:** `gren` 0.6.6, `gren-lang/core` 7.6.1, `gren-lang/node` 6.2.0, node 22
**Reproduction:** https://github.com/gilramir/gren-bug-reports/tree/main/2026-11-28-takelast-past-length
**Filed:** [core#179](https://github.com/gren-lang/core/issues/179), 2026-12-03.

`Array.takeLast n array` is documented to "take the last `n` elements",
and `Array.dropLast n array` to "remove the last `n` elements". When `n`
is more than the array's length and less than twice it, `takeLast`
answers only some of the last elements, not all of them, and `dropLast`
keeps some of the first, rather than none.

## Reproduction

| call | answers | expected |
|---|---|---|
| `Array.takeLast 2 [ 1, 2, 3 ]` | `[ 2, 3 ]` | `[ 2, 3 ]` |
| `Array.takeLast 3 [ 1, 2, 3 ]` | `[ 1, 2, 3 ]` | `[ 1, 2, 3 ]` |
| `Array.takeLast 4 [ 1, 2, 3 ]` | `[ 3 ]` | `[ 1, 2, 3 ]` |
| `Array.takeLast 5 [ 1, 2, 3 ]` | `[ 2, 3 ]` | `[ 1, 2, 3 ]` |
| `Array.takeLast 6 [ 1, 2, 3 ]` | `[ 1, 2, 3 ]` | `[ 1, 2, 3 ]` |
| `Array.dropLast 4 [ 1, 2, 3 ]` | `[ 1, 2 ]` | `[]` |
| `Array.dropLast 5 [ 1, 2, 3 ]` | `[ 1 ]` | `[]` |
| `Array.dropFirst 5 [ 1, 2, 3 ]` | `[]` | `[]` |
| `Array.takeFirst 5 [ 1, 2, 3 ]` | `[ 1, 2, 3 ]` | `[ 1, 2, 3 ]` |
| `String.takeLast 5 "abc"` | `"abc"` | `"abc"` |

`takeFirst` and `String.takeLast` give the whole input for a count past
its end, and `dropFirst` none of it; `Array.takeLast` and `dropLast` do
only at exactly the length or from twice it on.

### A negative count

`takeFirst` and `dropFirst` read a negative count from the end, by the
same rule, where the other count functions take it as none:

| call | answers | expected |
|---|---|---|
| `Array.takeFirst -1 [ 1, 2, 3 ]` | `[ 1, 2 ]` | `[]` |
| `Array.dropFirst -1 [ 1, 2, 3 ]` | `[ 3 ]` | `[ 1, 2, 3 ]` |
| `Array.takeLast -1 [ 1, 2, 3 ]` | `[]` | `[]` |
| `Array.dropLast -1 [ 1, 2, 3 ]` | `[ 1, 2, 3 ]` | `[ 1, 2, 3 ]` |
| `String.takeFirst -1 "abc"` | `""` | `""` |
| `String.dropFirst -1 "abc"` | `"abc"` | `"abc"` |

`String.takeFirst` and `dropFirst` test `n < 1` before their `slice`;
`Array`'s are `slice 0 n` and `slice n (length array)`. A count that
comes out negative by arithmetic, `Array.takeFirst (room - 1)` with
`room` 0, keeps all but the last element.

It was found as a split that kept the last three words of a line:
`String.split " " "sh =" |> Array.takeLast 3` is `[ "=" ]`.

## Why

```gren
takeLast n array =
    let
        len =
            length array
    in
    slice (len - n) len array
```

For `n > len`, the start `len - n` is negative, and `slice` reads a
negative index from the end: `-1` is the last element. So the start
lands inside the array, `n - len` elements from its end, rather than
before its first element. `dropLast n` is `slice 0 (length array - n)`,
and its end lands inside the array the same way.

## The fix

Clamp the bound at zero: `slice (max 0 (len - n)) len array` in
`takeLast`, and `slice 0 (max 0 (length array - n)) array` in
`dropLast`. For a negative count, `takeFirst` and `dropFirst` can test
`n < 1` first, as `String`'s do, and answer `[]` and the array. Geng's
`core` answers the array and the empty array for `n > len` before the
`slice`, and for a negative count the same as `String`.
