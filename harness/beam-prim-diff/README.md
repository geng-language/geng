# `beam-prim-diff` — `geng_prim` against the JavaScript, primitive by primitive

`docs/m2-beam.md` §BM19.5. `harness/beam.py` runs this.

`packages/beam-backend/runtime/geng_prim_rules.erl` states the *edges* of C13's
primitive table in a form a reader can check by eye. This is the other half:
every primitive of a group, at every combination of a list of values chosen to
sit on the boundaries, against **the JavaScript the JavaScript backend emits
for the same primitive**, run by `node`.

It is two programs and a file between them.

    gen.js       the JS backend's expression for each primitive, run over the
                 value lists, printed as `name <TAB> args <TAB> result`
    check.erl    the same rows through `geng_prim`, compared

Nothing is committed between them: the table is generated on every run, so a
change to `Generate/CoreJS/Prim.hs` that this file has not followed shows up as
a disagreement rather than as a golden nobody re-blessed.

**What makes it a test and not a tautology** is that `gen.js` is a
transcription of `compiler/src/Generate/CoreJS/Prim.hs` and `geng_prim.erl` is
an independent implementation of the same specification on a runtime with
different integers, different strings and no non-finite floats.
`harness/wire-codec` is the same shape of claim: a second codec, written from
the schema, against the first.

So the one thing this cannot catch is a primitive both backends get wrong, and
the thing that catches *that* is `corpus/accept/prim-coverage` through
`harness/run.py`, which compares observable output on values a Geng program
actually produces.

## The encoding

A value is tagged by its first character, so that a row is a line of text and
the two sides cannot disagree about how to print a number:

| tag | value |
|---|---|
| `i` | an integer, in decimal, at any of the four widths |
| `b` | `b1` or `b0`, a `Bool` |

The tags the later groups need (`f` for a `Float`'s bit pattern, `s` for a
`String`'s UTF-8 bytes, `y` for `Bytes`, `A` for an `Array`) arrive with their
group, for the reason §BM17.8 gives: a group lands with its rows.
