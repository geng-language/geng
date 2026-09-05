# Representation policy per backend

Status: **decided.** This is the O6 deliverable from `docs/open-items.md`.
It is the input to the M1a Core → C spike, which is what will actually test it.

Governing decisions: **D3/D4** (C backend via `Low`), **D5** (Boehm), **D7**
(embedding as a `.so` with a handle table), **D9** (monomorphization
terminates), **D10/D11** (typeclasses, witnesses in Core), **D16** (`inspect`
pinned per version).

---

## R1 · The specialization rule — **DECIDED**

> **Every backend monomorphizes whole-program by default. Witness passing
> exists in Core and in every backend as the semantics, and is on no default
> path.**

`DESIGN.md` §3.3 proposed "full monomorphization for native, selective
specialization with witness fallback for JS." **That is amended.** The reason is
that specialization is not a semantic choice: D9 guarantees it terminates, so
every program compiles either way and behaves identically. It is a code-size
knob, and a code-size knob can be revisited in any later version with zero
breakage.

Spending M0 on a specialization heuristic and a code-size budget therefore buys
nothing that measurements at M1b will not buy better, and it means M1a's real
question — *is Core sufficient to rebuild the JS backend?* — is answered through
one mechanism rather than two.

Witness passing is not optional to *implement*. Witnesses are what the
elaborator inserts (D10) and what specialization is defined as optimizing away,
so Core carries them and every backend must be able to emit them. Nothing is
expected to reach that path at M1b.

**Open, deliberately: the JS bundle-size number.** It is unmeasured until M1b
ships and may need a fast follow. That is an accepted risk rather than an
oversight — the alternative was designing the mitigation before knowing whether
there is a problem.

## R2 · Value representation per backend — **DECIDED**

| | JS | BEAM | native |
|---|---|---|---|
| record | JS object, named properties | **Erlang map** | monomorphized struct, fields alphabetical |
| custom type | tagged object (`$`) | tagged tuple, `{just, X}` | tagged union, layout computed |
| uniform boxed representation | free — values self-describe | free — terms are tagged | **none; monomorphization is mandatory** |
| `.so` exports (D7) | — | — | monomorphic entry points only |

**Records are Erlang maps on the BEAM.** Gren records are *structural*, and an
Erlang map is a structural record — update, field access and row polymorphism
need no computed layout, and `Eq`, `Ord` and `inspect` follow the map directly.
Decisively, maps are what OTP libraries and Elixir structs speak, and OTP
interop is the whole reason SEED.md wants the BEAM: a record crossing the FFI
crosses with no marshalling.

Cost, accepted: a map is larger in memory than a tuple (keys stored per value)
and field access is slower than `element/2` at a constant index. The BEAM is not
where anyone goes for that kind of speed.

Rejected: tagged tuples with an alphabetical computed layout (faster and more
compact, but every FFI record needs hand-marshalling to whatever the Erlang side
expects, and `inspect` needs the type threaded to it); a hybrid using tuples
where the layout is known and maps elsewhere (two representations for one type,
which every primitive, FFI signature and derived instance would then have to
handle — `prototype.md` §3.3's ambiguity reintroduced on purpose).

Custom-type constructors are tagged tuples on the BEAM regardless. That is
idiomatic Erlang and only records were ever in question.

## R3 · Extensible records under specialization — **DECIDED**

Row polymorphism works on every backend, and there is no choice left in it once
R1 and R2 are fixed:

- **JS and BEAM** have a uniform representation for free, so `{ r | x : Int }`
  needs nothing special.
- **native** monomorphizes, so each instantiation of the row variable gets a
  concrete struct and `.x` compiles to a fixed offset.

A row-polymorphic function that cannot be monomorphized is a **native-only
compile error**. Under whole-program monomorphization from a monomorphic root it
is unreachable — `.so` entry points are monomorphic by D7 — but the error must
exist and say which row variable escaped.

**Corpus obligation.** D9's evidence is about *term-level* polymorphic recursion.
Nobody has checked that Gren's typechecker rejects the row-level analogue, and
if it does not, monomorphization diverges. A `corpus/reject/` entry alongside
`polymorphic-recursion` establishes it.

## R4 · Precompiled polymorphic libraries — **DECIDED**

**Specialization happens at final link.** `DESIGN.md` §7 already commits the
package artifact to carrying serialized Core per module, so "witnesses retained
in the artifact" versus "specialization at final link" was not a real fork: the
artifact *is* Core. Witness retention would matter only at a `.so` boundary,
which D7 restricts to monomorphic entry points.

Cost, accepted: link time scales with program size, and there is no
separately-compiled binary artifact for a Geng library consumed by Geng. Both
are already true of Gren's whole-program JS path.

## R5 · The pinned `inspect` format — **DECIDED**

D16 makes the format unstable *across* versions and pinned *within* one, so
`DESIGN.md` §8 item 11 can compare it byte-for-byte across backends. That
requires writing it down. Version 1:

### Layout

**Single-line, always.** One value, one line; `, ` between elements. This is
what `Debug.toString` does today, it is trivially byte-identical across
backends, and it greps, diffs and fits in a log line. A deeply nested value
produces one long line; that is the accepted cost, and an indenting
`inspectPretty` can be added later without disturbing this format.

Rejected: width-triggered indentation — the wrapping algorithm would become part
of the pinned format and would have to be reimplemented identically four times,
and multi-line values are worse in exactly the places `inspect` output lands.

### Scalars

| type | rendering | notes |
|---|---|---|
| `Int` | `42`, `-42` | bare |
| `Int64` | `42i64` | |
| `UInt32` | `42u32` | |
| `UInt64` | `42u64` | |
| `Float` | `1.5`, `1.0`, `-0.0` | bare; always a decimal point |
| `Float32` | `1.5f32` | |
| `Bool` | `True` / `False` | |
| `Char` | `'a'`, `'\n'`, `'\u{1F600}'` | single quotes, same escapes as `String` |
| `String` | `"hi\nthere"` | double quotes; escapes `\\`, `\"`, `\n`, `\r`, `\t`, and any other non-printable as `\u{XXXX}` with uppercase hex and no leading zeros |

**Suffixes on the non-default numeric types only.** `Int` and `Float` print
bare; the four others are suffixed. Debug output stays readable in the common
case, and a widened value is never mistaken for a narrow one — which matters
most during the D2 migration itself, the single most likely early debugging
session in the language.

Rejected: no suffixes anywhere (the tool built for debugging would give no help
with the width bugs D2 introduces); suffixes on every numeric type (three extra
characters on the overwhelming majority of numbers, whose type was never in
doubt).

### Non-finite floats

Per A1 these exist on every backend, so they must render identically:
`nan`, `infinity`, `-infinity`. `-0.0` renders as `-0.0`, distinct from `0.0`,
even though A2 makes them compare equal.

### Float formatting — **shortest round-trip, implemented in Geng**

`inspect` and `String.fromFloat` share one portable **Ryu** implementation, for
the same reason A9 ports fdlibm. This is required, not preferred:

- Fixed precision is not an option — `%.17g` renders `0.1` as
  `0.10000000000000001`.
- C has no shortest-round-trip formatter in its standard library.
- JS (`Number.prototype.toString`) and Erlang (`float_to_list/2` with `short`,
  OTP 24+) both have one, but they disagree on exponent rendering (`1e+21`
  versus `1.0e21`), so delegating guarantees divergence in exactly the edge
  cases the differential harness exists to catch.

Pinned form: shortest decimal that round-trips; always at least one digit each
side of the point; scientific notation as `1.0e21` / `1.0e-7`, chosen when the
decimal exponent is below −5 or above 20.

### Composites

| shape | rendering |
|---|---|
| record | `{ x = 1, y = "hi" }` — fields **alphabetical by name**, matching §2.2's derived `Ord`, because Gren records are structural and declaration order is not a property of the type |
| constructor, no payload | `Nothing` |
| constructor, with payload | `Just 1`, `Cons 1 Nil` |
| nested constructor | parenthesized: `Just (Just 1)` |
| `Array` | `[1, 2, 3]`, `[]` |
| abstract type | whatever its module's instance produces (`classes.md` §2.5); `Dict` renders `Dict { "a" = 1 }` and `Set` renders `Set [1, 2]`, replacing the `Gren/Kernel/Debug.js:90-107` special case with an ordinary instance |
| function | **no instance** — `inspect` on a function is a compile error |

## R6 · Corpus obligations

- `corpus/reject/row-polymorphic-recursion` — the row-level analogue of D9's
  evidence (§R3).
- `corpus/accept/inspect-all-shapes` — one value of every shape in §R5,
  byte-identical on all four backends.
- `corpus/accept/inspect-floats` — shortest round-trip over a vector set
  including subnormals, `1e21`, `1e-7`, `nan`, both infinities and `-0.0`.
- `corpus/accept/record-field-order` — the same structural record written with
  fields in two different orders inspects and compares identically.
- `corpus/accept/dict-insertion-order` — two `Dict`s with equal contents built
  in different orders inspect identically (`classes.md` §7).
