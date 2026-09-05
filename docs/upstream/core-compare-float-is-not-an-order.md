# `compare` on floats is not an order, and a NaN key makes `Dict` lose entries it still lists

**Repository:** `gren-lang/core`
**Found against:** `gren` 0.6.6, `gren-lang/core` 7.4.2, node 22

## Summary

`_Utils_cmp` answers `GT` for every comparison involving `NaN`, in both
directions and against itself. So `compare` on `Float` is neither antisymmetric
nor consistent with `==`:

```gren
nan = 0 / 0

nan == nan          --> False
compare nan nan     --> GT      -- but == said they are not equal
compare 1.0 nan     --> GT
compare nan 1.0     --> GT      -- and so did the other direction
```

`Dict` and `Set` are ordered structures built on `compare` alone. An
intransitive `compare` does not raise there — it silently puts a key where
lookups will not find it, and takes existing keys down with it.

## Reproduction

```gren
module Case exposing (results)

import Dict


nan : Float
nan =
    0 / 0


d0 : Dict.Dict Float String
d0 =
    Dict.empty
        |> Dict.set 1.0 "one"
        |> Dict.set 2.0 "two"
        |> Dict.set 3.0 "three"


d1 : Dict.Dict Float String
d1 =
    Dict.set nan "nan" d0
```

| expression | result | expected |
|---|---|---|
| `Dict.count d1` | `4` | 4 |
| `Dict.keys d1` | `1,2,3,NaN` | `1,2,3,NaN` |
| `Dict.get 1.0 d1` | `Just "one"` | `Just "one"` |
| `Dict.get 2.0 d1` | `Just "two"` | `Just "two"` |
| **`Dict.get 3.0 d1`** | **`Nothing`** | `Just "three"` |
| `Dict.get nan d1` | `Nothing` | `Just "nan"` |

`3.0` was inserted before the NaN, is still in `keys`, is still counted, and can
no longer be retrieved. Nothing raises and nothing warns. The dictionary
reports a size that does not match the number of keys you can reach.

## Cause

`core/src/Gren/Kernel/Utils.js`:

```js
function _Utils_cmp(x, y) {
  if (typeof x !== "object") {
    return x === y ? /*EQ*/ 0 : x < y ? /*LT*/ -1 : /*GT*/ 1;
  }
  ...
```

For `NaN`, `x === y` is `false` and `x < y` is `false`, so the expression falls
through to `GT` — whichever operand the NaN is, and even when both are. The
final `else` is standing in for "greater than" when what actually happened is
"unordered", a case IEEE 754 has and this encoding does not.

`Dict.set` then walks the red-black tree comparing against the NaN node, where
every branch decision is `GT` regardless of the key being searched for, so a
whole subtree becomes unreachable.

## Why it is worth fixing rather than documenting

A NaN does not have to be typed in to arrive. `0 / 0`, `sqrt -1`,
`toFloat x / toFloat y` on empty data, and a `Float` decoded from JSON all
produce one, and the value flows into a `Dict` key or a `Array.sort` at some
distance from where it was made. The failure then shows up as missing data, not
as an error, at a point in the program with no float arithmetic in sight.

`Array.sortBy` on floats has the same root cause: with a comparison that is not
a weak order the sort's output is unspecified, not merely "NaN goes last".

## Suggested fix

Totalize the comparison — put all NaNs in one equivalence class and sort them
after `Infinity` — so that `Eq Float` is an equivalence relation and
`Ord Float` a total order, with `a == b` exactly when `compare a b == EQ`:

```js
function _Utils_cmp(x, y) {
  if (typeof x !== "object") {
    if (x === y) return /*EQ*/ 0;
    if (x < y) return /*LT*/ -1;
    if (x > y) return /*GT*/ 1;
    // Unordered: at least one operand is NaN. Order all NaNs equal to each
    // other and greater than every number, so that `compare` is a total order.
    var xn = x !== x, yn = y !== y;
    if (xn && yn) return /*EQ*/ 0;
    return xn ? /*GT*/ 1 : /*LT*/ -1;
  }
  ...
```

with the matching change in `_Utils_eq` so that `nan == nan` is `True` and the
`Eq`/`Ord` agreement holds. That gives up IEEE's `nan /= nan`, which is a real
trade: the `x /= x` idiom for NaN-testing stops working and `isNaN` becomes the
only way to ask. The alternative — keeping IEEE equality and totalizing only
`compare` — leaves `a == b ⟺ compare a b == EQ` permanently false on floats,
which every derived comparison on a record containing a float then inherits.

If the trade is unwanted, the narrower fix is to make the unordered case
consistent at least (`compare 1.0 nan` and `compare nan 1.0` disagreeing is
what corrupts the tree), but a `Dict` whose keys go missing is the symptom to
target either way.
