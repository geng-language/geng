# `beam-prim-diff` — `geng_prim` against the JavaScript, primitive by primitive

`docs/m2-beam.md` §BM19.5. `harness/beam.py` runs this.

`internal/beam-backend/runtime/geng_prim_rules.erl` states the *edges* of C13's
primitive table in a form a reader can check by eye. This is the other half:
every primitive of a group, at every combination of a list of values chosen to
sit on the boundaries, against **the JavaScript the JavaScript backend emits
for the same primitive**, run by `node`.

It is two programs and a file between them, and a file the compiler writes.

    prim-js.tsv  the JS backend's expression for each numeric primitive, as
                 `GENG_DUMP_PRIM_JS` writes it from a build of
                 `accept/prim-coverage`, and the helpers those call
    gen.js       each row's primitive run over the value lists, printed as
                 `name <TAB> args <TAB> result`
    check.erl    the same rows through `geng_prim`, compared

Nothing is committed between them: the table is generated on every run. The
numeric groups (the integers at four widths, `BigInt`, both floats and the
conversions, 141 primitives, every one with a row) are not transcribed:
`gen.js` evaluates the expression `Generate/CoreJS/Prim.hs` emits, so a
change there is what the BEAM is held to (geng-lang review-2026-11-21 §8.4;
it was a transcription, which a regression the transcription did not follow
would have passed). The string, bytes and array groups' rows state the
answer the specification gives, and a numeric row naming a primitive the
compiler did not write fails.

**What makes it a test and not a tautology** is that `gen.js` runs the
JavaScript `compiler/src/Generate/CoreJS/Prim.hs` emits and `geng_prim.erl`
is an independent implementation of the same specification on a runtime with
different integers, different strings and no non-finite floats.
`harness/wire-codec` is the same shape of claim: a second codec, written from
the schema, against the first.

So the one thing this cannot catch is a primitive both backends get wrong, and
the thing that catches *that* is `corpus/accept/prim-coverage` through
`harness/run.py`, which compares observable output on values a Geng program
actually produces.

## The shapes a value grows into

An array past `geng_limits:arr_tree_from()` may be a tree on the BEAM
(`m3-pushlast.md` §PL20), and a string past `str_parts_from()` two parts
(D609); the JavaScript has one shape for each. So `gen.js` has two long
arrays (70 and 130 elements, their indices sampled at the ends and at the
tree's 32-wide boundaries) and two long strings (90 and 120 bytes), and
`check.erl` runs every `arr_` row with a long array, and every `str_` row
that takes a string with a long one, a second time with the argument grown:
the array made a tree by a short append, the string made two parts. Both
answers are held to the JavaScript's, and an answer that is a tree or two
parts is read flat. The summary line counts the rows run again, and a run
that grew none fails (review-2026-11-21 E6).

## What has no row, and why

Of `Core.Prim`'s 240 codes, 207 are in a row: 171 by name, and the rest
inside a composition (a `_run`, `_frozen`, `_build` or `_fields` row: a
transient pushed from empty or made from an array, or a `Dict` node made,
then read back) since a transient or a node cannot travel as a row. The
other 33 have none on purpose (review-2026-11-21 §8.4):

- **retired codes**: `str_to_codepoints`, `str_index_of`, `bytes_append`,
  `bytes_cmp` and `bytes_to_array` keep their codes with no type, so nothing
  can call them;
- **the eight `str_` offsets** (`str_end`, `str_slice`, `str_find`,
  `str_find_last`, `str_offset_to_index`, `str_next`, `str_prev`,
  `str_char_at`): a UTF-16 unit on JavaScript, a UTF-8 byte here, by design
  (§Z3); `geng_prim_rules` and the string corpus cases hold them;
- **`task_`, `source_` and `debug_log`**: a scheduler's node, a channel and
  a write to standard error, none a value a row can state; the corpus holds
  them through `run.py`;

`dict_owner` is in the `dict_` rows, but only what it is handed to is
compared: an owner is opaque.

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
