# `Array.initialize` and `Array.repeat` crash on a negative count

**Repository:** `gren-lang/core`
**Found against:** `gren-lang/core` 7.4.2 (`src/Gren/Kernel/Array.js`), node 22

## Summary

`Array.repeat -1 x` and `Array.initialize -1 0 fn` raise
`RangeError: Invalid array length` and take the program down. Every other
`Array` function answers an empty array for a size or count that cannot produce
one — `slice 2 1`, `takeFirst -1`, `dropFirst 5` of a three-element array,
`range 6 3` — so these two are the exception, and the exception is a crash
rather than a value.

The cause is the first line of the kernel function:

```js
var _Array_initialize = F3(function (size, offset, func) {
  var result = new Array(size);
  …
```

`new Array(-1)` throws. `Array.gren` documents `initialize` as "an array of `n`
elements" and puts no floor under `n`; `repeat n val` is `initialize n 0` with
the count passed through untouched.

## Reproduction

```gren
Array.repeat 0 1
--> []

Array.repeat -1 1
--> RangeError: Invalid array length
```

The same for `Array.initialize -1 0 identity`. A program that evaluates either
one stops there; depending on where the call sits, the failure can also arrive
as silence and exit status 0, since an exception raised inside the runtime's
own dispatch is swallowed (`core#142`).

## The fix

One line, in either place. In the kernel:

```js
var result = new Array(size < 0 ? 0 : size);
```

or in `Array.gren`, where the intent is easier to read and the fix covers every
backend rather than the JavaScript one:

```gren
initialize len offset fn =
    if len < 1 then
        []

    else
        …
```

The second is what this fork does, since its `Array` is Gren source over
primitives rather than kernel JavaScript, and its `initialize` answers `[]` for
any count below one.

## Not yet filed

No issue is open on it: `gh issue list --repo gren-lang/core` searched for
`initialize`, `repeat` and `Invalid array length` finds nothing, and the closed
`Array` issues are about indexed operations, sorting and the copy-on-write
methods.
