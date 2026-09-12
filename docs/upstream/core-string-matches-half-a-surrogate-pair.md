# `contains`, `startsWith`, `endsWith` and the three index functions match half a surrogate pair

**Repository:** `gren-lang/core`
**Found against:** `gren` 0.6.6, `gren-lang/core` 7.4.2, node 22
**Reproduction:** `2026-09-12-string-half-surrogate`; `./run.sh` prints the
figure below.
**Filed:** not yet.

## Summary

`String`'s module header says "Unless otherwise noted, all functions in this
module deal with code points", and `contains`, `startsWith`, `endsWith`,
`firstIndexOf`, `lastIndexOf` and `indices` are not noted. All six are
`String.prototype.indexOf` and `lastIndexOf`, which match **UTF-16 code units**,
so half of a surrogate pair is found inside the character it is half of.

`"𝄞ab"` has three characters: U+1D11E, `a`, `b`. On JavaScript U+1D11E is stored
as the two code units 0xD834 and 0xDD1E, and neither of those is one of the
string's characters. But:

```gren
clef = "𝄞ab"

trailHalf = String.sliceUnits 1 2 clef      -- the second unit of 𝄞, alone

String.contains trailHalf clef              -- True
String.firstIndexOf trailHalf clef          -- Just 1
```

The `Just 1` is the part with no way forward for the caller. `String.slice`
counts codepoints, so index 1 of `"𝄞ab"` is `"a"` — there is no index that
`slice` could be handed to recover what was matched, because what was matched is
not a codepoint of the string. This is **not** the same as
[#148](https://github.com/gren-lang/core/issues/148), where the answer is in the
wrong unit and converting it is the fix: here there is no right answer to
convert it to.

`String.sliceUnits` is how the needles above are made, so nothing here depends on
being able to write an escape for a lone surrogate. A program that slices
units — which is what that function is for — can produce one, and so can reading
a truncated UTF-16 buffer.

## Reproduction

```
the string is "𝄞ab": three codepoints (U+1D11E, a, b), four UTF-16 units
the needles are its first and second code unit, cut out with sliceUnits

count                            = 3
unitLength                       = 4
count of the trail half          = 1   (one codepoint, on its own)

-- half a character is reported as present
contains the trail half          = True   (should be False)
startsWith the lead half         = True   (should be False)
endsWith the trail half of "𝄞"   = True   (should be False)

-- and the index functions hand back an offset inside one codepoint
firstIndexOf the trail half      = Just 1   (should be Nothing)
firstIndexOf the lead half       = Just 0   (should be Nothing)
lastIndexOf the trail half       = Just 1   (should be Nothing)
indices of the trail half        = 1        (should be empty)

-- the controls: a whole character, and ASCII
contains the whole character     = True   (correct)
firstIndexOf the whole character = Just 0 (correct)

-- and a half on its own IS a codepoint, found in a string of itself
firstIndexOf the trail half in itself = Just 0 (correct)
```

The last line is why the rule has to be about the match and not about the
needle. An unpaired surrogate **is** a codepoint — not a scalar value, but
`String.count` of it is 1 — so a `String` holding one on its own really does
contain it, and refusing every needle with a surrogate in it would be wrong.

## The fix

A match counts only if it lands on codepoint boundaries at both ends. Whether a
UTF-16 offset falls between the halves of a pair is two `charCodeAt`s and no
scan:

```js
function _String_splitsPair(str, i) {
  if (i <= 0 || i >= str.length) return false;
  var lead = str.charCodeAt(i - 1);
  if (lead < 0xd800 || lead > 0xdbff) return false;
  var trail = str.charCodeAt(i);
  return trail >= 0xdc00 && trail <= 0xdfff;
}

function _String_aligned(sub, str, i) {
  return !_String_splitsPair(str, i) && !_String_splitsPair(str, i + sub.length);
}
```

`_String_contains` and the three index functions then skip a match that is not
aligned and search on from `i + 1`; `_String_startsWith` checks the far end
(offset 0 cannot split a pair, but the end of the needle can) and
`_String_endsWith` the near one.

**Both ends have to be checked**, which is the part worth stating, because
checking only the start is the natural mistake and it passes every test with a
trail-surrogate needle in it: the *lead* half of `𝄞` matches at offset 0, which
is aligned at the start and runs out in the middle. Geng made exactly that
mistake and a corpus case caught it (`m1b-str.md` §T15.4).

The cost is two `charCodeAt`s per candidate match, and a candidate match that
fails the test essentially never happens, so it is two comparisons on the
successful path.

## What Geng did with it

`corpus/accept/string-index-surrogate-half`, whose `divergence.txt` records
stock's answers for all nine rows. The fork answers the "should be" column as of
2026-09-12, under D160 — a match that does not land on codepoint boundaries at
both ends is not a match — which went in with D8's step 3, the step that makes an
index a codepoint index (`docs/m1b-str.md` §T15). The two are separable upstream
and were not separable here: converting a unit offset to a codepoint offset is
what forces the question of what to do when there is no codepoint offset to
convert to.
