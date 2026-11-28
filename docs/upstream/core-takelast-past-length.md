# `Array.takeLast n` answers the wrong elements when `n` is longer than the array

**Repository:** `gren-lang/core`
**Found against:** `gren` 0.6.6, `gren-lang/core` 7.6.1, `gren-lang/node` 6.2.0, node 22
**Reproduction:** https://github.com/gilramir/gren-bug-reports/tree/main/2026-11-28-takelast-past-length
**Filed:** not yet.

`Array.takeLast n array` is documented to "take the last `n` elements".
When `n` is more than the array's length and less than twice it, it
answers fewer: some of the last elements, not all of them.

## Reproduction

| call | answers | expected |
|---|---|---|
| `Array.takeLast 2 [ 1, 2, 3 ]` | `[ 2, 3 ]` | `[ 2, 3 ]` |
| `Array.takeLast 3 [ 1, 2, 3 ]` | `[ 1, 2, 3 ]` | `[ 1, 2, 3 ]` |
| `Array.takeLast 4 [ 1, 2, 3 ]` | `[ 3 ]` | `[ 1, 2, 3 ]` |
| `Array.takeLast 5 [ 1, 2, 3 ]` | `[ 2, 3 ]` | `[ 1, 2, 3 ]` |
| `Array.takeLast 6 [ 1, 2, 3 ]` | `[ 1, 2, 3 ]` | `[ 1, 2, 3 ]` |
| `Array.takeFirst 5 [ 1, 2, 3 ]` | `[ 1, 2, 3 ]` | `[ 1, 2, 3 ]` |
| `String.takeLast 5 "abc"` | `"abc"` | `"abc"` |

`takeFirst` and `String.takeLast` give the whole input for a count past
its end; `Array.takeLast` does only at exactly the length or from twice
it on.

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
before its first element.

## The fix

Clamp the start at zero: `slice (max 0 (len - n)) len array`.
