# T1: the next rung of refinements

Status: **begun 2026-11-06 on nene, at Gilbert's word ("Begin the refinement
work in the order you wish").** TO1 chooses the order (Dnene12); TO2 surveys
the first step, refined records, and TO3 is its plan. Nothing is built yet.

`m4-refine-next.md` is the survey this follows: its ladder (RX2), the 182 rows
it filed at T1 (RX3), and RX7's suggested order, which put T1 first. RX8's
proposed syntax is the starting point for every form here, and stays a
proposal where this document does not decide it.

---

## TO1 · The order of T1's pieces

T1 is six features, not one. To order them, each of the 182 T1 rows was
tagged with every feature it needs before it can be proved
(`bench/refine/t1/features.tsv`; an agent read each row's note and, where it
was unclear, the source, and a sample was checked by hand).
`bench/refine/t1/tally.py` counts the file:

| feature | what | rows that need it | rows that need only it |
|---|---|---:|---:|
| `field` | a refinement on a record, naming its fields | 85 | 30 |
| `measure` | a package's own measure (a tree's size, a `Builder`'s length to user code) | 53 | 13 |
| `typearg` | a refinement inside `Maybe`, `Result`, a `Task`'s result, an array's elements | 50 | 14 |
| `ctor` | which constructor matched, and a measure's value per constructor | 40 | 5 |
| `prim` | a primitive's or `core` function's contract as a result refinement | 37 | 1 |
| `divmod` | `modBy`, `remainderBy`, bitwise operations by a constant | 33 | 8 |
| `toplevel` | a fact about a top-level constant (a table's length) | 10 | 1 |
| `other` | outside T1: termination, `UInt32`/`UInt64`, products of two values | 18 | |

Rows fully provable after each step, of all 24 orders of four steps the best
and the one that starts with the cheapest:

| order | after 1 | after 2 | after 3 | after 4 |
|---|---:|---:|---:|---:|
| **records; measures and constructors; contracts, `modBy` and constants; type arguments** | **30** | **84** | **116** | **164** |
| contracts, `modBy` and constants first, then the same | 17 | 55 | 116 | 164 |

18 rows stay out of reach, each one of RX5's items outside the ladder.

### Dnene12 · T1 is built records first, then measures with constructors, then contracts with `modBy` and constants, then type arguments

Records reach the most alone, and measures with constructors reach the most
once records are there (54 more, many rows needing both: a `Term`'s
`Builder` whose length is a field's). Contracts and `modBy` are the
cheapest piece, a table and a solver rule with no syntax, but alone they
reach 17 rows, and they reach their full 32 only once the first two are
built; taken third they cost no row. Type arguments come last: they need
variance, which §RF11's published interfaces must then carry, and reach 48.

## TO2 · Survey: refined records

### TO2.1 · What the rows need

The 85 rows that need a refined record are of three shapes:

- **A record's invariant over its own fields**, kept by every function that
  takes and gives one: visiterm's `Term` (the cursor below the width at five
  `min (cols - 1)` sites, `Term.geng:264`; its palette of 16, `Palette.geng:45`),
  `Resize`'s `Flow`, `gren-format`'s `ScanState` (two arrays kept the same
  length, `RemoveUnusedImports.geng:569`), the BEAM backend's non-empty
  `packages` (`Terminal/Beam.geng:959`).
- **A record built in one place and read in another**, the reader trusting
  what the builder established: an index beside the array it indexes.
- **A field read twice**: the first read tested, the second used, which needs
  the two reads to be one value.

### TO2.2 · What Core and the checker have today, measured

- **Core's types are structural.** A record value's type is
  `TRecord { fields, row }`; its alias's name is not on it. D630 keeps closed
  record aliases in a module's `aliases`, for a native header to name a struct
  by, and no pass reads them. So **a refinement cannot follow a record value**;
  it can follow only the signatures that name the alias, as D867's refined
  aliases already do for `Nat`.
- **A refined alias over a record is already the right place for one.**
  D867 refines an alias as the whole of its body, `(name : Type where
  predicate)`, and D872 expands it at each signature position that names it.
  A record's invariant is then

  ```gren
  type alias Move =
      (m : { items : Array Item, index : Int } where 0 <= m.index && m.index < Array.length m.items)
  ```

  and every function whose signature takes or answers a `Move` is held to it
  and knows it.
- **But a predicate cannot read a field.** D808's grammar has names,
  literals, measures and operators. The probe above, built with today's fork,
  stops at `m.index` with `UNFINISHED PARENTHESES`: both parsers' predicate
  operand (§RF16.1, `operand`) has no field access.
- **And the checker does not see into a record.** `ERecord` and `EUpdate`
  answer a value it knows nothing about, and each `EAccess` a fresh atom
  (`Check.geng:1372`–`1383`). Two reads of `move.index` are two unrelated
  values, and a record built with `index = 3` says nothing of its `index`.

### TO2.3 · The design

1. **A predicate may read a field of a value it names**, to any depth
   (`m.cursor.x`), and apply a measure to one (`Array.length m.items`). That
   widens D808 by one node. A published refinement then names a field too,
   and §RF11's entailment compares two versions exactly as before, since a
   field read is an atom like a measure.
2. **The checker reads a record as its fields.** A record built in place is a
   value that maps each field to the value written there; an update is its
   base with the fields written replaced; a record that came from an argument,
   a call or a field is read lazily, each field read an atom keyed by the
   record's atom and the field's name, so two reads of `m.index` are the same
   value. A record's fields are values of any kind: an `Int`'s atom, a
   container whose measures are atoms of their own, another record.
3. **A refined record alias goes where D869 lets any refined alias go:** an
   argument or a result of a top-level or `let` signature, a callback's
   included. Inside a type argument, another record's field or a variant it
   is still refused, with D869's message, until TO1's last step. A `Term`
   held in a `Model`'s field is then checked only where a function takes or
   gives the `Term` itself.
4. **RX8.1's per-field form is sugar for 1–3, later.** `index : Int where
   0 <= index && index < Array.length items` on a field would be the alias's
   predicate with each field name read as `m.field`. It is the form a reader
   expects, and the one RX8 proposed; it is a grammar change in a record type,
   which the whole-alias form does not need. So the whole-alias form is
   built first, and the per-field form when the first is held by the corpus,
   as its own decision.

### TO2.4 · What it touches

| piece | where |
|---|---|
| a field read in a predicate | both parsers (`Parse/Type.hs`, `compiler-common`'s `Compiler.Parse.Type`), `gren-format-lib`'s printer, `harness/fmt.py`'s two-parser check |
| its scope and type | canonicalization: the record's name must be a named value; the type checker types the read as it would in an expression |
| the interface | D871's encoding of an alias's predicate gains the node |
| into Core | nothing: a predicate is lowered as an expression, and `EAccess` is already a Core node |
| the checker | record values, field atoms and measures of a field (TO2.3 item 2), and substituting a call's record argument into a callee's predicate |
| semver | nothing new beyond reading the node: entailment over atoms |
| the guide | `docs/user/refinements.md` gains refined records |

## TO3 · The plan for refined records

Each piece a checkpoint held to the gates:

1. **The checker first, on what it can already be given.** Record values and
   field atoms change what the checker proves of code with no refinement on
   a field: a field tested and then used (`if 0 <= move.index && move.index <
   Array.length move.items then Array.getAt move.index move.items`) is proved, where today
   the second read is a fresh atom. That is held by `corpus/refine`, and it
   needs no syntax.
2. **A field read in a predicate**: both parsers, the formatter, scope,
   type, D871's encoding. A refined record alias is then accepted and
   checked, by D872's expansion and piece 1.
3. **The corpus and the guide**: `corpus/refine/records` with each shape of
   TO2.1, accept and reject cases on every target, the per-shape rows of the
   survey re-judged with the checker's report, and the guide's section.
4. **The per-field form**, as TO2.3 item 4 says, when 1–3 hold.
