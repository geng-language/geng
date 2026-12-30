# FFI and embedding — one type↔host mapping, both directions

Status: **decided.** This is the O4 deliverable from `docs/open-items.md`.
It covers Geng calling **out** (`DESIGN.md` §3.5) and a host calling **in**
(§4.3d) in one document, because they are the same type↔host mapping and
writing them separately is how they diverge.

Governing decisions: **D7** (embedding is AOT, loadable from C / Python / Go;
mandatory handle table), **D15** (v1 exposes synchronous pure entry points
only), **D17** (no target-specific syntax), **D20** (single entry behind a
global lock), **D21** (no exported entry point may abort). Companion:
`representation.md` (R2, the value representations this mapping rests on),
`portable-core.md` (P3, which makes the FFI load-bearing for subscriptions).

---

## F1 · Declaration syntax — **DECIDED**

**A per-language attribute on an ordinary declaration** (D77 amended "per-target": the attribute names the implementation *language*, and a compiler-held table maps languages to targets — see Gating). The binding, its type
signature and its documentation stay exactly where they always were.

```gren
{-| Milliseconds since the Unix epoch. -}
@extern(js,      "geng_time", "now")
@extern(erlang,  "geng_time", "now")
@extern(c,       "geng_time_now")
now : {} -> Task x Posix
```

- One attribute per implementation language. `js` and `erlang` take a module and a name; `c`
  takes a symbol; `java` takes a class and a method (Dnene257, `m6-jvm.md` §JV18).
- **`@extern` implies a `Task` return.** An extern whose declared type is not a
  `Task` is rejected. Claiming purity requires `@externPure`, spelled
  differently on purpose — see `syntax.md` S2. *Amended:* F1 originally said the
  declared type was the contract and the compiler believed it, which left a hole
  that F7 then widened by lifting the `gren`-org restriction. Under R1 a lying
  pure extern is not merely impure; DCE, CSE and inlining may call it zero times
  or hoist it out of a loop, which is a miscompile.
- Attributes are new syntax, which Gren has none of, so the parser, formatter
  and docs tool each grow one construct. That is the accepted cost.
- **This is not target-specific syntax under D17.** D17 forbids language
  constructs that exist only on one target — `receive` in the language. Naming a
  target inside an FFI declaration is the mechanism by which everything else
  stays uniform.

Rejected: a distinct top-level `extern` declaration form (a second declaration
kind covering the same ground, and it moves the signature out of its usual
position); a sibling-file convention with no target named in source (gating
becomes implicit in which files happen to exist, and a misspelled name is a
link failure rather than a compile error).

*Amended by D222 (`m1b-json.md` §O17, §O18).* **A declaration may also have a
Geng body**, an equation of its own name directly under the annotation:

```gren
@externPure(js, "Json", "parseWith")
parseWith : v -> (Bool -> v) -> … -> (v -> r) -> r -> String -> r
parseWith null bool number string array object found notFound text =
    notFound
```

A backend with a row in its language calls the implementation and every other
backend compiles the body. Every rule above still holds of the rows, and the
body is type-checked against the annotation as any definition is. What the body
is for is a declaration that has to build everywhere and is faster, or only
possible, through one host: `Json`'s `decodeString` on JavaScript is the first.
The build setting `GENG_EXTERN_BODIES=1` compiles every body even where a row
exists, which is how the harness holds the two to the same answers (D225).

### Gating — **DECIDED, amended by D77**

**An `@extern` names an implementation *language*, not a codegen target, and
the compiler holds a fixed table from language to the targets it serves:**

| extern language | serves targets | why |
|---|---|---|
| `js` | `js`, **`wasm`** | a WasmGC module in the browser reaches the host through its JS import object, which is exactly an ES module of named functions (below) |
| `erlang` | `beam` | |
| `c` | `native` | |
| `java` | `jvm` | the backend is being built (`m6-jvm.md` §JV17); `any` includes it since 2026-12-29 (Dnene253) |

**The set of `@extern` languages on a module determines its `target`
constraint** through that table. A module with only `@extern(js, …)` is
compatible with `js` and `wasm` builds; a BEAM build that imports it fails at
dependency resolution with a message naming the module and the missing
language. There is no separate field to keep in sync, so the two cannot
drift. A declaration with attributes for every language is `target = "any"`,
and so is a declaration with a Geng body, whatever its rows (D222).

*Why there is no `wasm` extern language (O12, D77).* The first draft named
targets in the attribute, which left D46's WasmGC backend needing either its
own `@extern(wasm, …)` or an unstated rule. A separate language would force
every browser package to ship two identical JS files, one per target, and the
`wasm` backend's runtime is the browser (and, later, node), which are JS
hosts. So the wasm backend honours `js` externs: the `src/Ext/<Name>.js`
module *is* the import object. A WasmGC host with no JS — a future
`runtime` on D24's axis — would need its own extern language, and adding one
is additive. Nothing is reserved.

**Amended 2026-12-29, Dnene263** (`m6-availability.md` §AV5): what decides is a
value and not its module. A program is refused when something its roots reach has
no row for the target, whatever else is in the modules it imports. A declaration
with a Geng body serves, where it has no row, what the body reaches, and not
`"any"` whatever it calls. A package's `target` is what each export with no
`@targets(…)` serves.

### Implementation file convention — **DECIDED**

| target | file | note |
|---|---|---|
| js | `src/Ext/<Name>.js` | an ES module exporting the named functions |
| erlang | `src/Ext/<name>.erl` | an ordinary Erlang module, compiled by `erlc` |
| c | `src/Ext/<name>.c` + `<name>.h` | compiled and linked into the binary or `.so` |
| java | `src/Ext/<package>/<Name>.java` | the class's own path, compiled by `javac` (Dnene257) |

Nothing resembling the kernel splicer: these are ordinary files in their own
languages, compiled by their own compilers, with no preprocessing and no magic
comment header.

*Amended by D387 (`m2-beam.md` §BM19.2), 2026-09-20, when `core` got its ten
`erlang` rows.* The `erl` file's name is the **Erlang module's own atom**,
because `erlc` requires the two to agree, and Erlang's module namespace is
flat and global across a running node. So an `erlang` row's module string is
not a Geng module name's segment as a `js` row's is (D198): it is a globally
unique Erlang module name, and `core`'s are `geng_core_console`,
`geng_core_time`, `geng_core_process`, `geng_core_random` and
`geng_core_bytes`. A build whose reached externs name one module from two
packages is a refusal the BEAM backend owes. The calling convention is D193's
with the language changed: a `Task` extern takes its arguments, then `Succeed`
and `Fail`, and answers a cancel `fun/0` or the atom `none`; a Geng function
argument is a plain n-ary `fun` (D194); a `Source` argument is F4's
`#{emit, close}` handle, and a source a handle is made for is never freed by
the scheduler's pass while it runs, since the implementation may keep the
handle where no count sees it (D570, `m3-memory.md` §MM19); and an
implementation may not block the scheduler's process (D375).

*And by what the BEAM backend emits around one, 2026-09-20 (`m2-beam.md`
§BM19.4).* The `Succeed` and `Fail` an implementation is handed are the
wrapper's and not the scheduler's: each hands the scheduler its answer with
the extern's label, and a second completion ends the tree with
`{geng_extern_twice, Label}` where JavaScript throws from `_Extern_twice`.
*D447 (2026-09-24, `m2-beam-toptier.md` §TT17)*: the scheduler, not a flag of
the extern's, is what sees the second one, so it sees it only until the Geng
process that took the first finishes its next wait; one that comes later is
dropped as any stale answer is. The crash is the tree's, not that of the
process that answered twice. What the implementation *returns* is the cancel
when it is a `fun/0` and nothing to cancel otherwise, so a row need not write
`none` to mean none. And D203 is the wrapper's too: an extern whose success
type is the empty record succeeds with the empty record — `#{}` on the BEAM,
since a record is a map — whatever the implementation passed to `Succeed`.

*And by D411 and D413 (`m2-beam.md` §BM30, §BM32), 2026-09-22, on Gilbert's
decision that a row may call Erlang/OTP directly.* An `erlang` row's module is
**a module of a package's `src/Ext` or a module of Erlang/OTP**:
`@externPure(erlang, "erlang", "phash2")` needs no file. Both names are bare
atoms, the module without `@` (D411, checked by the front end). What a row
names is held to the toolchain once `erlc` has run: each row's function must be
exported at D387's arity by the module a node finds first with the build's
modules on its code path, no `src/Ext` module may have an OTP module's name,
and no two `src/Ext` files in a build may have one name, nor a name of the BEAM
runtime's (D413). A module that is neither the build's nor OTP's — a
third-party Erlang library a release would bring — is refused as not there.

*And by D418 (`m2-interop.md` §EI21.8), 2026-09-22.* A `beam` application's
`erlang-libraries`, directories of OTP applications as `ERL_LIBS` has them,
are on the code path of `erlc`, of D413's check and of `geng run`. So a row, or
a `src/Ext` module's behaviour or `-include_lib`, may name a third-party
library that is there. Geng does not fetch them: `rebar3` does, beside it.

*And by D890–D892 (`m4-puritty.md` §VA2), 2026-10-23.* A `c` row's file may
use a C library its package names in a `[native]` table, as `pkg-config`
modules (`pkg-config = ["xcb"]`); a native application may have the table for
its own `src/Ext` (D891). That package's C is compiled apart with the modules'
`--cflags`, and their `--libs` are linked after every object. Geng does not
fetch the libraries: the machine, or devbox, has them.

*Amended by D198 (`m1b-extern.md` §H13.1, §H14).* The `js` file is a **plain
script**, not an ES module. The program the JS backend writes is one classic
script, and an ES module's `export` is a syntax error inside it (measured on node
22). The compiler places the file's text, unaltered, inside a function of its own
that returns the declarations the rows name. A host module is `require`d on node
and a global in a browser. The row's module string names the file, so it is
written as a Geng module name's part (`"GengTime"`, and `src/Ext/GengTime.js`),
and the function string is a JavaScript identifier (§H15).

*Amended by D192 and D203.* The example above cannot be written as it stands: a
`{}` argument is refused and `Posix` does not cross. It becomes
`@extern(js, "GengTime", "nowWith")` on
`nowWith : (Int64 -> posix) -> Task x posix`, with `now = nowWith millisToPosix`
in Geng. `accept/ffi-constructed` holds that shape.

### How arity and types are checked — **DECIDED**

**Each target's own toolchain does the checking; the compiler generates the
artifact that makes that possible.**

| target | mechanism | when |
|---|---|---|
| c | the compiler emits a header declaring the expected prototype, and the implementation file must include it | compile time, by the C compiler |
| erlang | the compiler emits an `-export` assertion and checks `module_info(exports)` for the declared arity | link time |
| js | the compiler emits a load-time arity assertion (`fn.length`) and a wrapper enforcing the normalization rules of F3 | program start |

C gets a real static check, Erlang gets an arity check, and JS gets the best
available — which is more than the kernel splicer offers today, where nothing is
checked at all.

*Built for C by D893 (`m4-puritty.md` §VA3), 2026-10-23, with one change: the
implementation file does not include the header; the build does, after it.*
The backend writes `geng_rows.h`, the prototype of every `c` row the program
calls, exactly as `program.c` declares it, and each `src/Ext/*.c` is compiled
through a two-line file of the build's that includes it and then the header.
A row defined at another type, or as a plain function where the program calls
a `Task` row, is then a declaration conflicting with its definition, which the
C compiler refuses, naming both. The header comes after the file so that what
the file defines before its own includes, `_GNU_SOURCE` among them, still
comes first; forcing it first with `-include` broke the runtime's own C. Every
pointer the program passes is `void *` in the prototype, so the check is of
arity, scalar types and a row's shape, not of which value a pointer is.

*Platforms, 2026-11-05 (`m4-windows.md` §WN14, D1078, D1082).* A package's C
that differs between platforms is in `src/Ext/linux/*.c` and
`src/Ext/windows/*.c`, and a native build compiles `src/Ext/*.c` and then its
platform's directory, each through the same wrapper. Nothing is compiled
conditionally: a row a platform does not have is missing from its build and
fails to link, naming the row.

*A package's headers, 2026-11-10 (`m4-windows.md` §WN27, Dnene38).* A
package's `src/Ext/include` directory, where it has one, is on the include
path of every C file of a native build, the program's own and every
package's, in the order the packages come and after the runtime's
directories, so no package's header stands in for `geng.h`. It is how one
package gives another's C a function to call: the header there declares it,
the package's own `src/Ext/*.c` defines it, and both are linked into the one
program. `src/Ext/include` holds headers only; no `.c` in it is compiled.

*Amended 2026-09-18 (`warts.md` X20, `m1b-bracket.md` §E18).* **The arity an
implementation is checked against is each language's own.** On JavaScript it
is the declared arguments plus `succeed` and `fail` for a `Task` (D193), since a
`Task` extern is callback-shaped there, and a pure one is just the arguments.
An Erlang `Task` extern need not be callback-shaped at all: it might be a call
that blocks its process, or a message exchange, and which it is belongs to the BEAM survey. So the count
is not a fact about the declaration. It was `Core.Extern.arity`, in the
classifier the frontend and every backend share. It is now
`Generate.CoreJS.Extern.implementationArity`, and a second backend writes its
own beside its `-export` check. `Core.Extern.classify` stays shared, because
which types cross is D192's rule and not a calling convention.

## F2 · Which types cross — **DECIDED**

> **On JS and the BEAM the representation is shared, so marshalling is the
> identity. On C, scalars pass by value and everything else is an opaque
> handle.**

This is not a new design; it falls out of `representation.md` R2. A Geng record
*is* a JS object and *is* an Erlang map. A custom type *is* a tagged tuple. An
`Array` *is* a tuple (`core.md` C7). There is nothing to marshal.

| Geng type | JS | Erlang | C |
|---|---|---|---|
| `Int` | `number` (int32) | `integer()`, masked | `int32_t` |
| `UInt32` | `number`, kept unsigned via `>>> 0` | `integer()`, masked | `uint32_t` |
| `Int8`, `UInt8`, `Int16`, `UInt16` (D342) | `number`, sign- or zero-extended from its width | `integer()`, masked | `int8_t`, `uint8_t`, `int16_t`, `uint16_t` |
| `Int64`, `UInt64` | **`BigInt`**, wrapped with `BigInt.asIntN(64, …)` / `asUintN` (D74, `representation.md` R2) | `integer()`, masked | `int64_t`, `uint64_t` |
| `Float` | `number` | `float() \| 'nan' \| 'infinity' \| 'neg_infinity'` (A1) | `double` |
| `Float32` | `number`, always `Math.fround`ed | as above, 32-bit rounded | `float` |
| `Bool` | `boolean` | `true` / `false` | `bool` |
| `Char` | `number`, a codepoint (C8) | `integer()` | `int32_t` |
| `String` | JS string | UTF-8 `binary()` | handle + `geng_string_to_utf8` |
| `Bytes` | `Uint8Array` | `binary()` | handle + borrowed pointer |
| record | JS object, named properties | `map()`, atom keys | handle + generated accessors |
| custom type | tagged object | tagged tuple, atom head | handle + generated accessors |
| `Array a` | JS array | tuple | handle + indexed accessors |
| `Maybe`, `Result` | tagged object | `{just, X}` / `nothing` | handle, or a generated status shape |
| closure | function (dual-entry, C3) | `fun/N` (dual-entry) | handle + `geng_call` |

*Amended by D192 (`m1b-extern.md` §H2, §H10).* The record and custom type rows
are true of the development build and false under `--optimize`, which renames
every record field and numbers every constructor tag from a table the compiler
builds for the whole program. Measured on the fork and on stock 0.6.6. An
implementation file cannot know that table. So on JS **only JavaScript's own
types cross an extern**: the scalars, `String`, `Bytes`, arrays of those,
opaque handles and functions (the last as plain n-ary functions, D194). A
record or a custom type is built on the Geng side, by a function the
declaration passes to the extern, as the kernel's `Time.now` already takes
`millisToPosix`. The rows above still describe the representation; they no
longer promise an extern may read or build it.

*Amended by D709 and D711 (`m3-pushlast.md` §PL14, 2026-10-13).* On JS an
`Array` is a JS array or a `_Slice` over a growable one, and the boundary
flattens a slice into a JS array wherever the extern's type says `Array`,
however deep. A value at a type variable is passed as it is (D200), so an
array that reaches an implementation through `a` may be a `_Slice`, which is
not a JS array: an implementation must not look inside a value it was handed
at a variable. Natively an `Array` is opaque to a host already (`m3-embed.md`
§EM18), and the BEAM's is a tuple as the row says.

*Amended by D715 (`m3-pushlast.md` §PL21, 2026-10-14).* On the BEAM an
`Array` at least 64 elements long that has been grown, sliced or set is a
persistent tree, `[{Cnt, Start, Shift, Root, Tail}]`, rather than a tuple. The
boundary flattens it into a tuple wherever the extern's type says `Array`,
however deep, as D610 flattens a `String`, and the upgrade path's checks
(`geng_in`) take either form. At a type variable a value is passed as it is
(D200), so, as on JavaScript, an implementation must not look inside a value
it was handed at a variable.

*Amended by D367 and D402 (`m2-beam.md` §BM5.2 and §BM19.4, `m2-interop.md`
§EI3 and §EI10), for the BEAM, where the promise runs the other way.* D192's
narrowing is JavaScript's, and its reason is `--optimize`, which renames every
record field and numbers every constructor tag from a table an implementation
file cannot know. **The BEAM backend renames nothing** — code size is not what
it optimizes and atoms are interned — so D367 promises these shapes to a
`beam`-only package, the same in every build, and an `erlang` implementation
may read and build them. The spelling is this, and **nothing in it is
special-cased**:

| Geng | Erlang |
|---|---|
| a constructor with fields | a tuple headed by its atom: `BigCircle 1.0` is `{bigCircle, 1.0}` |
| a constructor whose one field is a closed record (D443) | **one flat tuple**, the atom and then the record's fields in alphabetical order: `Named { label = "x", by = 5 }` is `{named, 5, <<"x">>}` |
| a nullary constructor | the bare atom: `UnitSquare` is `unitSquare` |
| the atom itself | the constructor's name with **its first letter lowered**, and nothing else changed, so `HTTPError` is `hTTPError` |
| a record | a map keyed by its fields' own names as atoms: `{ by = 1 }` is `#{by => 1}` |

*Amended by D443, 2026-09-24 (`m2-beam-toptier.md` §TT15.5).* The flat
tuple is the one exception to the rows above composing: a record inside a
constructor is not a map there. Gren's constructors take one field, so every
type with several fields is a constructor around a record, and as a tuple
around a map `Dict`'s node took 17 words and 2.2 times as long as a flat one.
The order is Core's, alphabetical, since Core does not keep the declared one.

**The lowering is `A`–`Z` to `a`–`z` and nothing else** (`Erl.ctorAtom`, which
writes the map out rather than calling a general case conversion, so that it is
visibly injective). A module may not declare two constructors with one name, so
no two can meet; and a lowered name cannot collide with another constructor's,
since a constructor starts with an uppercase letter. That letter need not be
ASCII — both frontends accept `type Éa` (`m1b-str.md` §T23.1) — and one that is
not is left as it is, which makes the atom a quoted one with the character
escaped, since `Erl.atom` keeps the emitted file ASCII (`m2-beam.md` §BM20.1).
Built and run to check rather than read off the emitter, 2026-09-22:
`type Shape = Éa Int | Plain` emits
`-type shape() :: {'\x{C9}a', integer()} | plain`. It is still one atom per
constructor.

Read literally the rule gives
**`{ok, V}` and `{err, E}`** for a `Result` — not Erlang's `{error, E}` —
**`{just, V}` and `nothing`** for a `Maybe`, not a bare value or `undefined`,
and `true` and `false` for a `Bool`. `Ok` and the two `Bool` constructors are
the only places where the rule happens to land on Erlang's own spelling, and
that is luck rather than a case in the compiler. A package that wants to hand
an Erlang caller `{ok, V} | {error, E}` converts at its own boundary, which is
one `case`. The alternative, a per-type override, was rejected because it makes
the shape depend on something other than the Geng declaration, which is what
D367 exists to avoid (`m2-interop.md` §EI9 Q4).

Two kinds of value are not their declaration's shape. **A `Dict` and a `Set`
cross as Erlang maps** in both directions (D420, D425), which F3's amendment
below states. And the types whose values are the runtime's — `Task`, `Source`,
`Process.Id`, `Extern.Handle` and the two `Transient`s, each declared with a
constructor the compiler replaces — are the runtime's shapes, so nothing may
be read out of one. An `Extern.Handle` is the Erlang term itself, which is why
a package's own handle type is a one-field constructor around it and crosses by
the rule above: `Beam.Process`'s `Pid` is `{pid, P}` and its `Timer` is
`{timer, Ref}`.

*Amended by Dnene146 (`releasing.md` §RL14.14, 2026-12-10), for C, where
a record now crosses as more than a pointer.* For each record a `c` row
takes or answers, anywhere in its type, `geng_rows.h` defines a maker taking
the fields in alphabetical order and a reader per field, each `static
inline`, named as the embedding API names a record (D628, D630), with every
module but `core`'s: `geng_Shapes_Point_new`, `geng_Shapes_Point_x`, and
`geng_rec2_params_Array_Bytes_sql_Bytes_sql` for a record no alias names.
Those names are the promise. The struct they read is in the header so that a
read is one load, and its name, member order and header word are the
compiler's to change. A `Bool` field is a tag, `geng_true` or `geng_false`,
as at a row. A custom type whose module exposes its constructors has a
constant per constructor, a `_tag` reader, and per constructor a `_new` and
a reader per field, by name for a flat one (D522) and by position otherwise;
an enumeration has only the constants. `accept/c-row-records` holds it.

*Amended again by Dnene147 (`releasing.md` §RL14.15, 2026-12-10), for the
rest of what a `c` row reads and makes.* `geng.h` promises, beside those,
`geng_bytes_length` and `geng_bytes_data` for a `String` or `Bytes`,
`geng_bytes_from`, `geng_string_from_utf8` (checked, NULL when not UTF-8)
and `geng_string_from_utf8_trusted` to make one, `geng_array_length` and
`geng_array_items` for an `Array`, and `geng_array_of_pointers` with
`geng_array_set_pointer`, which applies the write barrier, or
`geng_array_of`, to make one. The `geng_bytes` and `geng_array` structs
stay the runtime's. An `Extern.Handle` a row makes may be a pointer the
collectors did not allocate, which they leave alone; nothing runs when one
is dropped. `accept/c-row-values` holds both.

Rejected: narrow on every host (one rule everywhere, but it throws away the free
identity marshalling R2 hands us, so every DOM call and every OTP interop call
would encode and decode structures already in the host's native shape); wide on
every host including generated C structs (most ergonomic, but a large per-target
specification, and closure lifetime becomes a first-class problem on every
target rather than only where the handle table already solves it).

*The `Int64` row is the one that has been asked about, 2026-09-17.*
`representation.md` R2.1's D329 re-measured what a Geng-private lo/hi pair with
`BigInt` only at the boundary would cost, since R2.1 had rejected it on this
section's identity marshalling. **Nothing here changes** — D74 stands and an
`Int64` crossing to JS is still a `BigInt`. What the amendment records is that
if it ever does change, **this is the section that moves**: the quoted sentence
above becomes "identity except `Int64` and `UInt64` on JS", F3 gains an inbound
conversion row, and the four `accept/ffi-*` cases that pin both are re-recorded.
The twelve 64-bit crossings the shipped libraries declare are all syscalls or
timers, so what the boundary would pay is not what holds the decision; R2.1 says
what does.

*Dnene258 (`m6-jvm.md` §JV20, 2026-12-29).* On the JVM D192's types cross and no
others, as Java's own: a `String` as `String`, `Bytes` as `byte[]`, an `Array` as
a Java array. The runtime's rope and its view of a slice are never shown, except
at a type variable, which is not to be looked into.

## F3 · Inbound normalization — **DECIDED**, and the sharp edge

Shared representation means marshalling is free **outbound**. It does not mean
the boundary is free **inbound**: a host function can return something no Geng
value ever is. Every extern's generated wrapper normalizes its results.

| type | inbound rule |
|---|---|
| `Int` | masked to 32 bits, per D2's wrapping rule |
| `UInt32` | masked to width |
| `Int8`, `UInt8`, `Int16`, `UInt16` | masked to width, and sign-extended for the signed two (D348, `m1b-narrow-int.md` §NI2.4) |
| `Int64`, `UInt64` on JS | a `BigInt` is masked to width; a `number` is accepted **only if it is a safe integer** and is converted, because that is what `Date.now()` and every other JS API hands back; anything else is a boundary crash |
| `Int64`, `UInt64` elsewhere | masked to width |
| `Float` on BEAM | a bare Erlang `float()` is accepted; the A1 sentinels are accepted; anything else is a boundary crash |
| `Float32` | rounded through `fround` / `<<X:32/float>>` |
| `String` | validated as well-formed UTF-8 (BEAM, native) or well-formed UTF-16 with no lone surrogates (JS) |
| `Char` | rejected if a surrogate or above `0x10FFFF` |
| record | required fields present; **extra fields dropped**, since a Geng record is exact |
| custom type | tag must be a declared constructor of the declared type; arity must match |
| `Array` | element normalization applied elementwise |

**This is the sharp edge of F2 and it is stated as one.** Omitting a
normalization is a silent correctness bug rather than a crash — an unmasked
`Int` from JS is a value that no Geng expression can produce and that every
subsequent operation assumes cannot exist. The normalizers are compiler-generated
from the declared type, never hand-written, precisely so that "forgetting" is not
possible.

`corpus/accept/ffi-normalization` covers one violating return per row.

*Amended by D192.* The record and custom type rows no longer apply at an
extern boundary, because neither crosses one (F2's amendment). What the
generated wrapper normalizes is the scalar, `String`, `Char`, `Bytes` and
`Array` rows. A value the Geng side builds from those needs no second check.

*Amended by D199–D203 (`m1b-extern.md` §H14).* Four more rows hold at an extern
boundary on JS. **A type variable crosses unchecked** in both directions, and
this is the second sharp edge: D192's builder has its result at a type variable
(60 of `node`'s 72 in-scope kernel names build a structured value), so what the
implementation returns there is believed. **A handle** is `core`'s one opaque
handle type, any JavaScript value, unnormalized. **`Bytes`** crosses as a view
over the same memory, a `Uint8Array` out and a `DataView` in, and the
implementation mutates neither. **`{}`** is refused as an argument and ignored as
a result. Functions cross in argument position only (D201).
And **a `Task` extern's shape is D193's**: `function (…args, succeed, fail)`,
completing once, possibly synchronously, and optionally returning a function
that cancels, which is the kernel's `_Scheduler_binding` made public rather
than a `Promise`.

*Dnene258 (`m6-jvm.md` §JV20).* On the JVM these rows are JavaScript's, with
Java's static types ruling out most wrong answers. What is left to check is a null,
a surrogate, and a box from a `Task`, a callback or a `Source`.

*Amended by D401 (geng-lang `m2-interop.md` §EI14, 2026-09-21).* **On the
BEAM the normalizer is built**, generated from the declared type, for every
`erlang` extern's way back in (a pure result, `Succeed`, `Fail`, a callback's
arguments, a `Source`'s events) and for every argument of a root an Erlang
program calls (D399). At a root the record and custom type rows apply again,
because D192's narrowing is about what an *implementation file* may build and a
root's caller hands in whatever the type says. Two rows read differently from
JavaScript's, because Erlang keeps integers and floats apart. A float where the
type says `Int` (or any integer width) is a boundary crash rather than
truncated, and an integer where it says `Float` is a crash, as the `Float on
BEAM` row already said. A crash is `{geng_boundary, Where, Given, Says}`.

*Amended by D419–D425 (geng-lang `m2-interop.md` §EI23, 2026-09-22).* **On
the BEAM a type variable no longer crosses unchecked.** D200's rule was that
what an implementation hands back at a variable is believed, and D417's probe
showed what that costs: a wrong term fails wherever Geng first uses it, as a
bare `function_clause` naming neither the extern nor the type. So on an
`erlang` row a variable Erlang hands Geng a value at is one of three things
(D421):

| the variable | what happens |
|---|---|
| one the row's own arguments supply — the argument is the variable, a function the row calls answers it, or it is in a record or an `Array`, `Maybe`, `Result`, `Dict` or `Set` of it (D222's builder) | believed, as D200 said: the value was made by Geng |
| a `Task`'s failure or value that is wholly a variable the row mentions nowhere else | the implementation is handed a continuation that crashes at the boundary if it is ever called, since no term is a value of it |
| anything else | refused, and the row answers an `Extern.Handle` instead |

**The refused kind is what `Inbound` is for** (D419, D422). A row whose value
only Erlang can supply answers a `Handle`, which is never looked inside, and
the Geng function around it carries `Inbound reply =>` and applies
`inbound "where"` to it. The compiler supplies every instance — it is the
check this section already describes, made at whatever type the caller asked
for — so a wrong term is a boundary crash naming that caller. An extern is
never itself constrained: there is no witness a host function could be handed.
On JavaScript nothing is checked, as the rows above have it, and `inbound`
answers the term.

**A `Dict` and a `Set` cross as Erlang maps** (D420, D425), in both
directions: out, a map from each key to its value and a map from each member
to `[]`, which is `sets`' version 2 shape; in, the tree is built from the map
under a comparison generated from the key's type, which is what
`classes.md` §2.2 means by a structural `Ord`. D367's shapes for every other
type are unchanged.

*Amended 2026-09-22 (D427, D428, `m2-interop.md` §EI25).* **Every place a
value leaves Geng converts it, including the two that had no declared type to
convert from.** A `Beam.Server` callback's reply is one: the backend emits the
walk for the reply type beside the root and the runtime applies it, so an
Erlang caller and a Geng one both read a map. The other is a row that takes
anything at all — a cast's message, a call's request, a `send` — where the
declared type is a variable and there is nothing to convert from. That is what
`Outbound` is for, and it is `Inbound` read backwards: the row takes a
`Handle`, the Geng function around it carries `Outbound request =>` and
applies `outbound`, and the compiler supplies every instance as the conversion
it generates for the type. So the rule is whole: **no value crosses in Geng's
own representation**, and a message between two Geng servers is in Erlang's
shapes like any other. On JavaScript `outbound` answers the value, as
`inbound` does.

*Amended by D772, D773 (geng-lang `m3-closeout.md` §CL16, 2026-10-18).*
**Natively the boundary checks a value's shape and nothing below it.** A `c`
row hands the runtime a slot, a value and its shape: one of the integer
widths, the two floats, `{}` or a pointer. Where the runtime knows the shape
the type asks for, it compares: a `Source`'s emit (D772) and an `inbound` of
a `Handle` (D516), each a boundary crash naming both shapes. Below the shape a
row's value is believed, at an emit, an answer, a callback's arguments and a
`Handle` alike. A `Bool` or an enum is an `Int`-shaped tag, and one out of
range is read as a wrong value. A record where a `String` is asked for is a
pointer either way, and the program reads one as the other, which can corrupt
memory. No check can find that safely in C, where looking at a wrong pointer
is the fault, so a native row is held to its declared type as any C is to
its header.

## F4 · Ownership and lifetime — **DECIDED**

**Geng owns all Geng memory. Only handles and copied bytes cross to C.**

On JS and the BEAM this is automatic: a Geng value retained by the host is
retained by the host's own collector, which is the same collector.

On C it is not, and D5 makes it worse rather than better. Boehm is
*conservative*: it finds roots by scanning the C stack and static data. A Geng
pointer held by a Python object on Python's heap, or by a Go value, is invisible
to it and gets collected. So:

```c
typedef uint64_t geng_handle;

void geng_release(geng_handle h);
```

- The host receives an **opaque integer handle**, never a pointer.
- The library keeps a handle table, registered with `GC_add_roots`.
- `geng_release(h)` drops the entry. Releasing an unknown or already-released
  handle returns `GENG_INVALID_HANDLE` rather than crashing.
- Handles are **not** pointers and must not be dereferenced, arithmetic'd or
  compared for ordering. Generation counters in the high bits make
  use-after-release detectable rather than silent.

*Natively, with the nursery (`m3-memory.md` §MM12, D561), 2026-10-02:* a
minor collection finds young objects from the program thread's stack and
registers, the program's own static data and the runtime's `ANY` objects,
and pins what they point at; nothing else. A `c` row may keep a Geng pointer
across an allocation only there: on its C stack, in its static data, or in
an object it allocated with an `ANY` header. Memory from `malloc`, or a root
registered with `GC_add_roots`, is not scanned by a minor collection, so the
handle table above must be one of those three when the embedding ABI is
built.

*Since D565 (`m3-memory.md` §MM14), 2026-10-02:* the runtime has no `ANY`
objects, and no row in the tree hands one in. A row's own object says its
pointers in its header like any other (WORDS, or a `LAYOUT` table, whose
entries may mark a slot), is young, and is copied; every write of a pointer
into it after the allocation that made it, or after any allocation since,
is followed by `geng_write_barrier` (`geng_write_barrier_slot` for a slot),
since it may have been promoted by then. An array of pointers handed to C as
`char **` is a `geng_array`'s items. A row may still hand in `ANY` (old,
scanned whole at every minor collection, conservatively), but an `ANY`
object and a young one that point at each other are never freed (§MM13).

**Go is the hardest of the three hosts and is the one to prove against**, not
the one to reach last. cgo forbids passing Go pointers that C retains, and a Go
process runs two collectors with two notions of the stack. The handle discipline
is exactly what makes it work; if the design survives Go, C and Python are easy.

### Callbacks

A Geng closure handed to the host and retained by it is the one place lifetime
is genuinely bidirectional.

| host | mechanism |
|---|---|
| JS | the closure is a JS function; the JS collector roots it |
| BEAM | the closure is a `fun/N`; the process holding it roots it |
| C | a handle; the host must `geng_release` it, and the runtime cannot know when the host is done |

Closures cross for the embedding case (F5) and for one-shot completions. They
are **not** how subscriptions work — see the next section, which amends the
first draft of this one.

### Subscriptions are pull-based: `Source` — **DECIDED (D71)**

*Amended by D1101 (`source-emit.md` §SE5), 2026-11-05: Geng code pushes into
a source too, with `Source.emit` and `Source.deliver`; the host and Geng push,
Geng pulls.*

`portable-core.md` P3 removed `effect module` and replaced it with "a package
that owns a long-lived subscription registers a source through the FFI." The
first draft of this document sketched that as an extern taking a callback:

```gren
subscribe : (event -> {}) -> Task x Subscription      -- WRONG, withdrawn
```

**That cannot work.** A function of type `event -> {}` is pure and returns
unit, so the runtime invoking it accomplishes nothing. The only way a callback
could act is by returning a `Task`, and a runtime that spawns that task outside
any scope is the unstructured `spawn` D55 forbids, with the error type erased
on top. The push shape is wrong for a pure language with structured
concurrency, and it is replaced by the pull shape:

> **Events are delivered into a mailbox that a `Task` reads.** The host pushes;
> Geng pulls.

```gren
-- in core, alongside Task (portable-core.md P1)
type Source msg                                    -- abstract; one reader

Source.new  : Task x (Source msg)
Source.next : Source msg -> Task x (Maybe msg)     -- blocks the process until
                                                   -- an event arrives; Nothing
                                                   -- once the source is closed
Source.close : Source msg -> Task x {}
```

An extern that wants to deliver events **takes a `Source msg` argument**. On
the host side the runtime hands the implementation a mailbox handle and two
functions, `emit(handle, value)` and `close(handle)`; every emitted value goes
through F3's inbound normalization for `msg` before it is enqueued. Nothing
else is new: the extern is an ordinary `@extern` returning a `Task`, and how it
stops delivering is the package's own business — a second extern that calls
`removeEventListener`, `demonitor`, or whatever the host has.

```gren
@extern(js, "geng_dom", "onEvent")
onEvent : Source msg -> (Event -> msg) -> String -> Element -> Task x Listener

@extern(js, "geng_dom", "removeListener")
removeListener : Listener -> Task x {}
```

**Fan-in is free**, and it is what TEA needs: many externs emit into one
`Source msg`, and the update loop is one process doing `Source.next`. That is
the whole of `Platform.Sub` — a mailbox and a loop — with no `Router`, no
`sendToSelf` and no compiler privilege.

Per runtime:

| runtime | `Source` is |
|---|---|
| JS | a queue owned by the scheduler — `Scheduler.js` until D246, now the helpers the backend emits (`m1b-source.md` §SO24) — read with its `RECEIVE` node; `emit` enqueues and wakes the reader. A task `main` left waiting when node's event loop empties has nothing that could wake it, and is reported and exits 1 (D263, `m1b-source.md` §SO15.2) |
| BEAM | a `make_ref()`; `next` is `receive {geng, Ref, X} -> X end` — the selective receive P3 already describes, and `emit` is `!`. *Corrected by the BEAM survey (`m2-beam.md` §BM5): a `make_ref()` cannot be sent to, and an alias, which can, delivers only to its creator, while a `race` child reading its parent's source is an idiom in the corpus. A `Source` is a process holding §E18.8's mailbox, and `emit` is a send to it. Built 2026-09-20 in `packages/beam-backend/runtime/geng_rt.erl`; what an extern is handed is `#{emit, close}` and not the process (D387)* |
| `os` | a queue in the one-process scheduler (P7). At M3 no host thread can emit, so `next` on an empty source with nothing pending is reported as a Geng-shaped crash, "no event source can deliver", rather than a hang |
| `host` | never executed (D15) |

Rules:

- **One reader.** Two processes calling `next` on the same source are served in
  an unspecified order; the corpus may not assert on it (N7.6).
- **Structured.** A source is a resource: `Task.bracket Source.new Source.close`
  is the idiom, and a `Source` read inside a `scope` (D56) is closed by the
  scope's cancellation running the bracket.
- **Closed is a value.** `next` after `close` returns `Nothing`, never a crash;
  `close` twice is a no-op.
- **A source lasts as long as the tree that made it** (D430, `m2-interop.md`
  §EI28). On the BEAM that is the Erlang process running the outermost tree — a
  server, `main`'s, a worker's, or the Erlang caller of a library root, and a
  `Task.parallel` child is handed its parent's — and the source ends with it,
  open or not. Every Geng reader of it has ended too. It may end sooner, once
  nothing can reach it: the scheduler that made it frees a source that no Geng
  process, message, other process or table holds, and the readers parked on it
  (D567, `m3-memory.md` §MM16), which no program on one node can observe. An implementation's `emit`
  into an ended source is dropped and answers `closed` where it answers `ok`
  otherwise, so an implementation that emits for as long as it is let —
  `Time.every`'s ticker — stops there instead of filling a queue nobody can
  read, which is what a server keeping a timer in its state did before
  (§EI27.2). On JavaScript a program is one tree, so a source ends only when it
  is closed, and `emit` answers the string `'closed'` then and `'ok'` otherwise,
  the BEAM's two atoms (D486, `pre-m3-js.md` §JS10); `Time.every`'s ticker
  clears its interval on `'closed'`.
- **This is not a fifth effect.** `Source.new` allocates and `next` blocks, but
  neither reaches outside the process; they are scheduler primitives, and they
  join `Task.andThen` in `core.md` C13's `task_*` group. Every runtime that
  executes a `Task` has a scheduler, so nothing is asked of a runtime that P1
  did not already ask.

Rejected: a callback returning a `Task` (the erased-error unstructured spawn
above, plus an unspecified interleaving of concurrently delivered callbacks); a
callback returning a `msg` that the runtime delivers to "the" mailbox (works
for TEA and for nothing else, and the mailbox would then have to be
compiler-known); keeping `Sub` (D35's reasons stand).

**The scheduling consequence.** `Source` is needed the day `Cmd` and `Sub`
leave, because the browser and node packages rebuild TEA on it. That is
**M1b**, on the JS runtime, not the unscheduled native scheduler of
`concurrency-native.md` §N6. `Scheduler.js` already had the mailbox and the
`RECEIVE` node (it is backend-emitted helpers since D246), so the M1b cost is the two runtime functions and the extern
argument convention, not a scheduler.

### A process a row starts — **DECIDED (D431)**, BEAM

An `erlang` row may start a process: a port's owner, a connection, a helper a
`Beam.Server` keeps a handle to. Nothing of Geng's owns that process, so **the
row links it**, in Erlang, where the process is visible — `spawn_link`, or
`link/1` from the row's start function, which runs in the process hosting the
tree (D387). Then it ends when that process crashes or is shut down, as an
Erlang author would arrange. Two things the row author should know, both
measured by `corpus/interop/probe-link` (`m2-interop.md` §EI27.4):

- A normal exit does not take a linked process that does not trap exits, so a
  server that stops with `Stop` leaves it running. A process that must end then
  too monitors the process it serves instead.
- The process hosting the tree is the one running the task, which in a
  `Task.parallel` child is the child's, and it ends when the child does.

What a link is for is the time the application runs: when an application
stops, its master kills every process whose group leader is the
application's, and a process a row spawns has the group leader of the process
that ran the row, so it ends then linked or not (`m2-beam-toptier.md` §TT38,
`corpus/interop/probe-app-stop`).

Geng itself has no `link`, and a `Beam.Server` has no deferred reply; each is
held until a program asks (D431). A server or state machine has a release,
`withRelease`, for work on its way out (D464, `m2-beam-toptier.md` §TT39),
and what its state holds when it stops is in `Beam.Server`'s documentation.

## F5 · The embedding ABI — **DECIDED**

Two layers, as `DESIGN.md` §4.3d sets out, now with D21's shape applied.

*Amended by D615–D619 (`m3-embed.md` §EM12.1), 2026-10-08, from prototypes
run under C, Go and Python hosts.* Every call runs on the library's own 1 GiB
stack on the caller's thread, and a callback runs back on the caller's stack
(D615). Each library carries its own single-threaded Boehm (D616). Layer 0
below is prefixed with the library's name, `mypkg_init` and the rest, not
`geng_`, and the runtime's symbols are hidden (D617). A crash inside the
runtime's own code makes every later call answer `GENG_UNUSABLE` (D618).
`string_from_utf8` answers `GENG_BAD_UTF8` for bytes that are not UTF-8
(§EM5). The handle table is forwarded by every minor collection, not
registered with `GC_add_roots` (§EM1). A library is declared by
`runtime = "host"` and exports the values its one module exposes, each of one
type with no `Task`, `Source` or `Process.Id` in it (D619, built as D621–D623,
§EM15). The runtime's side is built (§EM16, D624–D626). `GENG_UNUSABLE` is
the eighth status, after `GENG_BAD_UTF8`, and `release` answers a status.
`shutdown` is not built. A library is linked `-z nodelete`, since the fault
handler and Boehm's roots point into it (§EM11), so what `shutdown` would
free is a question for step 3. `geng make` writes the library and its header
(§EM17, D627–D629): layer 0 and layer 1 as above, an all-nullary type as its
tag, `{}` as nothing, and a host function type, `mypkg_fn1_Int_Int` with its
`_new`, for each function an export takes.

*Amended by D630–D633 (`m3-embed.md` §EM17.5, built as §EM18), 2026-10-08.*
The header below for one record is built as written: a record is named by its
alias (D630), carried into Core for the purpose, and spelled structurally when
no alias names it. A custom type whose module exposes its constructors gets
the same rule for each constructor, `mypkg_Shape_tag`, `mypkg_Shape_Circle_new`
and `mypkg_Shape_Circle_0`, and its tags as constants; a flat constructor's
(D443) fields are read by name; `Maybe` and `Result` are this rule (D631).
Layer 2's `geng_call` over handles is replaced by a typed caller for each
function type that crosses, `mypkg_fn1_Int_Int_call(geng_handle f, int32_t a0,
int32_t *out)`, beside the host function's `_new` (D632). D20 is relaxed for
reads: `release`, `string_to_utf8`, a tag and a field's reader run from inside
a host function, since they allocate nothing that could move what the waiting
call holds; anything that computes or allocates is still `GENG_REENTRANT`
(D633).

### Layer 0 — lifecycle, and D20's global lock

```c
typedef enum {
    GENG_OK = 0,
    GENG_CRASH,             /* Debug.todo, incomplete match, stack exhausted */
    GENG_INVALID_HANDLE,
    GENG_TYPE_ERROR,        /* a handle of the wrong type */
    GENG_NOT_INITIALIZED,
    GENG_REENTRANT          /* D20: a call from inside a call */
} geng_status;

geng_status geng_init(void);
geng_status geng_shutdown(void);
geng_status geng_last_error(const char **msg, size_t *len);
```

**D20 written into the contract:** the v1 embedded runtime is single-entry
behind a global lock, like Lua. Every exported entry point acquires the lock on
entry and releases it on return. A call made from inside a Geng callback returns
`GENG_REENTRANT` rather than deadlocking or corrupting the heap. Boehm scans only
threads it has registered and a Python or Go host will call in from whichever
thread it likes, which is what makes this mandatory rather than a simplification.

*Added by D636 (`m3-embed.md` §EM20), 2026-10-08: a fork waits for the lock
while a call's Geng code runs, so a child is never handed it held by a thread
it has not got. A call suspended in a host function is not waited for, since
that function may be waiting on the forking thread; it is lost to the child,
whose library answers `GENG_UNUSABLE`. A fork from inside a host function is
the call's own, and its child goes on with it.*

### Layer 1 — generated natural signatures, status-returning

**D21: no exported entry point may abort.** `DESIGN.md` §4.3d noted that
`int32_t mypkg_fib(int32_t n)` has nowhere to report a crash. The resolved shape
is an out-parameter with a status return:

```c
/* Geng:  fib : Int -> Int  */
geng_status mypkg_fib(int32_t n, int32_t *out);
```

The runtime `longjmp`s to the boundary on a crash and reports it through the
status; `geng_last_error` carries the message and source span. This works on
Windows, where `longjmp` interacts with structured exception handling —
one more reason D14's trampoline default holds, since MSVC has no `musttail`.

### Layer 2 — the handle API

```c
void        geng_release(geng_handle h);
geng_status geng_call(geng_handle fn, const geng_handle *args, size_t nargs,
                      geng_handle *out);
geng_status geng_string_from_utf8(const uint8_t *p, size_t n, geng_handle *out);
geng_status geng_string_to_utf8(geng_handle s, const uint8_t **p, size_t *n);
geng_status geng_bytes_from(const uint8_t *p, size_t n, geng_handle *out);
```

*Built 2026-10-29 as D1020 (`m3-embed.md` §EM22): `Bytes` is the runtime's
handle type 2, `<lib>_bytes_from` copies any bytes in, and a `String` and a
`Bytes` handed for each other answer `GENG_TYPE_ERROR`. No `bytes_to` yet.*

Pointers returned by `geng_string_to_utf8` are **borrowed** and valid only until
the next call into the library or `geng_release` on that handle, whichever comes
first. A host that needs the bytes longer copies them. This is the Lua rule and
it is the only one that works under a moving-or-collecting heap.

*Amended by D635 (`m3-embed.md` §EM19), 2026-10-08: valid until `release` on
that handle, whatever is called meanwhile. "The next call" is any thread's,
so a host calling from two threads could not keep the rule without a lock of
its own around every borrow and copy; `harness/embed.py`'s Go host, eight
goroutines under `GOGC=1`, read bytes another goroutine's call had moved. A
String whose bytes were lent is pinned, with the block they are in, at every
minor collection until its release.*

*Amended by D639 (`m3-embed.md` §EM21), 2026-10-09: the rule stands, kept
another way. An old String's bytes are lent in place, since nothing moves
them; a young String's, or one over young bytes, are copied once into memory
of `malloc`'s that the handle owns, lent from there on, and freed at its
release. Nothing is pinned. A host that reads after the release reads freed
memory, as the rule always said it might.*

### A generated header — one record

```gren
type alias Point = { x : Int, y : Float }

translate : Point -> Point -> Point
```

Fields are alphabetical per R2 and `classes.md` §2.2, so accessors are ordered:

```c
/* mypkg.h — generated, do not edit */

geng_status mypkg_Point_new(int32_t x, double y, geng_handle *out);
geng_status mypkg_Point_x(geng_handle p, int32_t *out);
geng_status mypkg_Point_y(geng_handle p, double *out);

geng_status mypkg_translate(geng_handle a, geng_handle b, geng_handle *out);
```

`Point` has a direct C representation field-for-field, but it is **not** passed
by value: a struct crossing by value would be a Geng pointer the host retains,
which is exactly what F4 forbids under Boehm. Records cross as handles, always.

### A generated header — one closure

```gren
applyTwice : (Int -> Int) -> Int -> Int
```

```c
/* the callback the host supplies */
typedef geng_status (*mypkg_i32_i32)(void *ctx, int32_t arg, int32_t *out);

geng_status mypkg_fn_of_i32_i32(mypkg_i32_i32 f, void *ctx, geng_handle *out);
geng_status mypkg_applyTwice(geng_handle f, int32_t n, int32_t *out);
```

The host wraps a C function pointer plus a context into a Geng closure handle,
then passes the handle in. The callback returns `geng_status` for the same
reason entry points do: a host callback that fails must be able to say so
without aborting inside Geng code. Releasing the closure handle is the host's
job; the runtime drops its reference to `ctx` at that point and never touches it
again.

### What v1 refuses

Per D15, exported entry points are **synchronous and pure**. There is no
scheduler in the embedded runtime, so no exported function returns a `Task` or
performs I/O — the host acts, Geng computes. `geng_step()`-style host-driven
scheduling is the natural later extension once `portable-core.md` §3.4 is
settled; an embedded runtime owning its own thread stays rejected.

## F6 · `Type/UnionFind.hs` at M4 — **RESOLVED, no new mechanism**

O4 asks whether the self-hosted solver uses a persistent union-find or reaches
mutable storage through this FFI. **Neither.** `core.md` C7's transient is O(1)
`get` and `set` on JS and native, which is exactly union-find's access pattern
including path compression, and it threads linearly through the solver the way a
state-passing solver already threads state.

So the compiler's performance floor is a flat array with in-place update, not a
tree and not an FFI escape. The BEAM's O(log n) transient row does not apply: a
BEAM-hosted compiler is not a goal.

If linear threading through `Type/Solve.hs` turns out to be too invasive in
practice, the fallback is an FFI mutable array on the `os` runtime — but that is
a fallback with a measurement behind it, not the plan.

## F7 · The kernel splicer dies at M1b — **DECIDED**

`Gren/Kernel.hs` is 293 lines of chunk-granularity preprocessing over JS text
(`GrenVar`, `JsVar`, `GrenField`, `JsEnum`, `__Debug_crash`), with no arity or
type checking on any of it, restricted by policy to packages in the `gren`
GitHub organization. It is deleted at **M1b**, when `core` is rewritten anyway
for D2, D8 and the class signatures. Writing that rewrite against the splicer
and then again against the FFI is the one duplication worth refusing.

Rejected: M2 as `DESIGN.md` §3.5 proposed (validates the FFI against two targets
before committing, but rewrites every surviving kernel module twice); M1a
(earliest validation, but puts FFI implementation inside the milestone whose only
job is proving Core is sufficient).

### What `core`'s kernel looks like the day after

`core` has 3,942 lines of kernel JS today. Most of it does not become FFI — it
is **deleted** by decisions already made:

| file | lines | fate |
|---|---|---|
| `Crypto.js` | 905 | leaves `core` for the `geng/crypto` package (P1) |
| `Platform.js` | 615 | roughly two-thirds deleted with effect managers (P3); the rest is the JS runtime's private business. **Deleted 2026-09-16** (`m1b-source.md` §SO24, D285): the export is a helper the backend emits |
| `Json.js` | 431 | candidate to become ordinary portable Geng source. **Deleted 2026-09-15** (`m1b-json.md` §O12, D212–D221): `Json.Decode` and `Json.Encode` are Geng over `Json.Value`'s tree, and `Platform.js` walks host values into and out of it |
| `Debug.js` | 318 | mostly deleted — the `toString` walker dies with D10 |
| `Stream.js` | 290 | leaves `core` for the `geng/stream` package (P1) |
| `String.js` | 275 | **becomes backend intrinsics** behind `core.md` C13's `str_*` primitives (D73), reduced by D8 dropping the `*Units` family |
| `Array.js` | 247 | **becomes backend intrinsics** — the `arr_*` and `tr_*` primitives for `Array` and the C7 transient |
| `Scheduler.js` | 212 | the JS runtime's `Task` interpreter; private, not a language contract. Its mailbox and `RECEIVE` node are what implement `Source` (F4). **Deleted 2026-09-16** (`m1b-source.md` §SO24, D246): the interpreter is helpers the JS backend emits, behind the `task_` primitives |
| `Utils.js` | 182 | deleted — `_Utils_eq` and `cmp` die with the runtime type walk (D10). **Half done**: `_Utils_eq` is gone (D142, `m1b-classes.md` §G40), `_Utils_cmp` is not |
| `Bytes.js` | 175 | **becomes backend intrinsics** behind the `bytes_*` primitives |
| `Regex.js` | 88 | leaves `core` for the `geng/regex` package (P1). **Deleted 2026-09-13** (`m1b-str.md` §T23, D165); the package is not written |
| `Math.js` | 49 | deleted — becomes the fdlibm port in Geng (A9). **Started, 2026-09-10**: `remainderBy` and `modBy` are `Integral`'s methods over `i32_rem` (D145, `m1b-int.md` §I12), and with them went this file's `import Gren.Kernel.Debug` — `modBy` on a zero modulus was the one function in `core` that crashed on ordinary data. **Four more, 2026-09-11** (D152, §I15): `round`, `floor`, `ceiling` and `truncate` are Geng over `f64_floor`/`f64_ceil`/`f64_trunc` and `f64_to_i32_trunc`, with A10's saturation in front of them — they had been one kernel call each, which after D2 meant `Math.round 1.0e30` was a value typed `Int` holding `1e30`. They are the part of this file that was never A9's: a rounding is a conversion and `Core.Prim` has the entries, where `sqrt` and the trigonometry disagree between runtimes in their last bits and have to be ported. `accept/random-is-the-documented-pcg` is the corpus program that called `Math.floor` and the `Math` kernel has left its linked report altogether. What is left here is A9's port, and A9 says it is a *port* rather than a primitive, so the rest of this file shrinks by being rewritten in Geng and not by being replaced. **Six more, 2026-09-18** (D344, `m1b-extern.md` §H18.6): the five constants are `Float` literals and `sqrt` is `f64_sqrt`, which was never A9's since IEEE 754 requires it correctly rounded; the four dead rounding names are deleted. Nine names are left, the transcendentals, all A9's. **Two more, 2026-09-20** (D391, `m2-fdlibm.md` §FD10): `log` and `log10` are fdlibm's `e_log.c` and `e_log10.c` in Geng, in `Math.Fdlibm`, so `Math.logBase` is no kernel call; seven are left. **Four more, 2026-09-21** (§FD11): `atan`, `atan2`, `asin` and `acos`; `cos`, `sin` and `tan` are left. **The file is deleted, 2026-09-21** (§FD12): `sin`, `cos` and `tan` are fdlibm in Geng, and `Math` imports no kernel. `Bitwise.js` is deleted: D345 made `countLeadingZeros` the `i32_clz` primitive |
| `Basics.js` | 48 | mostly deleted — arithmetic becomes Core primitives. **Arithmetic is done bar one, 2026-09-10**: `+`, `-`, `*` and `negate` at D144 (§I11), then `fdiv`, `idiv`, `isNaN` and `isInfinite` at D145 (§I12) — `Fractional`'s and `Integral`'s methods over `f64_div`, `i32_div`, `f64_isnan` and `f64_isinf`, with A3's zero guard in Geng in front of the division. Seven kernel functions deleted between the two, and all seven names have left the linked programs' `missing` list. **`pow` is the one left and is not waiting on D2**: A9 keeps it out of the primitive set because four runtimes disagree in its last bits, so it goes with the fdlibm port. What remains besides it is `Bool`, `toFloat` and the application operators. **`Bool` and `toFloat` went 2026-09-18** (D344): Geng over `when` and `i32_to_f64`, with `&&` and `||` short-circuiting in the lowering rather than in this backend. `pow` is the file. **The file is deleted, 2026-09-21** (`m2-fdlibm.md` §FD13): `pow` is fdlibm's `e_pow.c` in Geng inside `Basics`, which imports nothing now |
| `Time.js` | 44 | **survives as FFI**, small |
| `Bitwise.js` | 33 | deleted — becomes `Bits` primitives in Core (A5). **Done bar `countLeadingZeros`, 2026-09-10**: `and`, `or`, `xor` and `complement` at D143 (§I10), the three shifts at D145 (§I12) once A4's clamp and A10's signed result were decided — the clamp is Geng over `i32_shl`/`i32_shr`/`i32_ushr` and `bitwiseCall`, the JS backend's table for this file, is deleted. Six of seven names have left the `missing` list. **`countLeadingZeros` is the honest remainder**: C13's rule would admit it and `Core.Prim` has no entry, so `Math.clz32` stays as the intrinsics rule working rather than as a gap **Deleted, 2026-09-18** (D345, `m1b-extern.md` §H18.7): `countLeadingZeros` is `i32_clz` |
| `Process.js` | 17 | leaves `core` (P1) |
| `Char.js` | 13 | deleted — a codepoint is an `Int32` (C8) |

Roughly two thousand lines are gone before anyone writes an `extern`.

*Amended 2026-09-14 (`m1b-extern.md` §H1, §H6, D195–D197).* Measured again: `core`
has 15 kernel files and 4,174 lines, and `node`, which this table did not count,
has 9 and 2,165. The splicer's deletion is not one step. `node`'s effects move
to `@extern` first (D197), the primitive groups replace `String`, `Bytes` and
`Array` in D195's order, and `Platform` and `Scheduler` go with `Cmd`, `Sub` and
effect managers in item 4. The splicer is deleted when those do. Core records
externs in a module-level table, and the wire format becomes `v6.proto` (D196).

*Amended by D73.* The first draft had `String`, `Array` and `Bytes` "surviving
as FFI", which under D60 would have meant on the order of 1,500 lines of
`@externPure` inside `core` — and on C, an extern receives a *handle* (F2), so
`Array.get` on the hot path would have gone through the embedding ABI. Those
three are types whose representation the backend owns, so their operations are
**primitives** (`core.md` C13), implemented in each backend's runtime and keyed
by `PrimOp`, not FFI declarations in `core`. What `core` declares with
`@extern` is then only the four mandatory effects (`Time`, entropy, `Console`),
and the count of `@externPure` declarations in `core` is **zero** — which is
what makes S2's published count meaningful for everyone else.

**And the `gren` organization restriction goes with it.** Kernel code is
restricted today because it is unchecked JS text splicing. An `@extern` is
type-checked against a declared signature, gated on the `target` axis, and
normalized at the boundary — so any package may declare one. That is a policy
change, and it is deliberate.

*Amended:* type-checked is not purity-checked, and the restriction existed
partly for that. The gap is closed by `@externPure` (`syntax.md` S2) rather than
by keeping the restriction: purity is claimed in a distinct, greppable spelling
whose count and names are published in the package interface, so it is auditable
by anyone rather than reserved to one GitHub organization.

`syntax.md` S1.1 shows that `isKernel` then has **no remaining users at all** —
its two parse-level uses are `infix` (gone under S1) and `effect module` (gone
under D35), and its three package-level uses are the splicer machinery deleted
here.

## F8 · Corpus and follow-on obligations

- `corpus/accept/ffi-normalization` — one violating host return per F3 row.
- `corpus/accept/ffi-roundtrip` — every F2 row crosses out and back unchanged,
  on every target that supports it.
- `corpus/accept/ffi-arity-mismatch` — a declaration whose implementation has
  the wrong arity is rejected, with the check happening at the point F1 says.
- `corpus/reject/extern-target-gating` — a BEAM build importing a `js`-only
  module fails at resolution, naming the module and the missing target.
  *Built 2026-09-17 (`m1b-manifest.md` §MF9, D320) as the same check made by a
  `js` build of a module with only an `erlang` row, since a BEAM build was
  refused for `core`'s `js`-only externs first;
  `reject/application-target-mismatch` is the BEAM direction at the package
  level. `corpus/reject/extern-target-gating-beam` is this bullet as written,
  added 2026-09-20 (`m2-beam.md` §BM23.5) once `core` had `erlang` rows and a
  BEAM build had a backend: until then a BEAM build was refused whatever the
  module said, so the case would have passed without testing anything.
  Amended 2026-12-29 (Dnene263, `m6-availability.md` §AV7.1): importing the
  module is no refusal, and calling what has no row is. The three
  `extern-target-gating` cases and `application-target-mismatch` call it now,
  and the refusal names the extern and the path from `main`.*
- `corpus/accept/embed-crash` — `Debug.todo` inside an exported entry returns
  `GENG_CRASH` and never aborts the host (D21).
- `corpus/accept/embed-reentrant` — a call made from inside a Geng callback
  returns `GENG_REENTRANT` (D20).
- `corpus/accept/embed-handle-lifetime` — a released handle used again returns
  `GENG_INVALID_HANDLE` rather than crashing.
- `corpus/accept/source-fan-in` — two externs emit into one `Source`, a single
  reader receives every event, and `next` after `close` is `Nothing` (D71).
- `corpus/accept/source-bracket` — a `Source` opened under `Task.bracket` is
  closed when the body fails.
- `corpus/accept/ffi-int64-boundary` — an `Int64` extern on JS returning a
  `number` safe integer, a `BigInt`, and an unsafe `number`; the first two
  normalize, the third is a boundary crash (D74).
- **A Go host** exercising the handle table under `GOGC=1`, per F4. This is the
  proof obligation for the whole embedding design and it belongs early, not at
  the end of M3.

---

## F9 · C++ — **DECIDED (Dgmk70)**

*Asked 2026-12-11:* Gilbert, wrapping a C++ library in Geng to make a native
Linux library, found it "possible, but laborious", and the assistant Gilbert
worked with listed what stood in the way and four changes, most useful first:
`geng.h` and `geng_rows.h` usable from C++; `src/Ext/*.cpp` compiled by the
C++ compiler and the program linked by it; `[native]` setting compile and link
flags without `pkg-config`; and a rule or a helper for a C++ exception. It
asked that the backend's output stay C and that a binding keep a small `extern
"C"` layer, which this keeps.

### F9.1 · What was measured before the change

- `geng.h` included by a one-line `.cpp`: 9 errors under g++ 13.3 (`_Noreturn`
  five times, `void *` to `geng_bytes *` three times, `_Static_assert`), 3
  under clang++ 21, which takes `_Noreturn` and `_Static_assert` as extensions.
  The slot makers are C compound literals with a nested designator, which
  C++ has neither of; nothing in the header used one, so no error showed
  until a `.cpp` called `geng_slot_I4`. No `extern "C"`.
- `geng_rows.h` of `accept/c-row-records`: 9 more, every maker's `geng_alloc`
  assigned to a struct pointer. Its field names are all `f_` and a name, so
  no field is a C++ keyword.
- A package's `.cpp` was not compiled (only `*.c` was listed), so its rows
  were undefined at the link, and nothing linked the C++ runtime.
- `[native]` had `pkg-config`, `libraries` and `subsystem`. An include
  directory, a define, a C++ standard or a prebuilt archive's directory had
  no place but a `.pc` file written for it.

### F9.2 · What a build does now

- **The headers are C++ as well as C.** `geng.h` spells `_Noreturn` and
  `_Static_assert` through `GENG_NORETURN` and `GENG_STATIC_ASSERT`, casts
  where C converts `void *` silently, defines the slot makers as functions of
  the macros' names under C++, and is `extern "C"` throughout; `geng_rows.h`'s
  makers cast, and the header is `extern "C"`. Clean under `-Wall -Wextra
  -pedantic` as C++11, 17 and 20 with g++ 13 and clang++ 21, and as C11.
  The library header was `extern "C"` already.
- **A package's C++ is compiled by the C++ compiler.** `src/Ext/*.cpp`, `*.cc`
  and `*.cxx`, and the platform directory's, are found beside the `*.c`. Each
  is compiled to an object by `GENG_CXX`, else `clang++`
  (`x86_64-w64-mingw32-clang++` for Windows), with the C's flags but
  `-std=c++17` for `-std=c11`, then `GENG_CXXFLAGS`, then the package's
  `cxx-flags`. `GENG_CFLAGS` reach the C++ too, so a gate's UBSan and
  `-Werror` hold it. The row check (D893) is the same: the file through a
  wrapper of its own language that includes it and then `geng_rows.h`. A row
  at the wrong type does not compile, and neither does one defined without
  `extern "C"` in a file that does not include `geng_rows.h` first ("different
  language linkage"); one that does include it first inherits the header's
  linkage, which is right.
- **The link is the C++ compiler's** when any object is C++. The C is still
  compiled by the C compiler, each file to an object, and the objects are
  linked by the C++ one, so its runtime is linked as it links it. The first
  build handed the C to the C++ compiler with `-x c`; measured, g++ 13 and 15
  read only the first file after `-x c` as C and the rest as C++, where
  clang++ reads them all as C, and with mingw a C++ compiler of another family
  would have compiled the runtime. A program with no C++ is compiled and
  linked in one command, as before. `compile.sh` (D1002) holds each command.
- **A library with C++ exports its own names alone.** libstdc++'s headers give
  `std` default visibility, so a `std::vector` the package's C++ instantiates
  was exported past `-fvisibility=hidden` (measured, two weak symbols in a
  probe library). Its link takes a version script, `<name>_*` global and the
  rest local. A library without C++ is linked as before.
- **`[native]` takes flags.** `include-directories` and `library-directories`
  (relative to the manifest, as `-I` and `-L` with the package's directory in
  front; an absolute one is refused when the manifest is read, since a
  package is wherever it was fetched to), and `c-flags`, `cxx-flags` and
  `link-flags`, each element one argument. A package with any of them is
  compiled apart, as one with `pkg-config` modules is (D890), so that its
  flags reach its C and C++ and no other package's. Link flags come after
  every object and every `pkg-config` library, before `libraries`. A flag with
  a relative path in it is relative to where `geng make` runs, which is why
  the directories are keys of their own.

### F9.3 · The rules C++ adds

Written in `geng help native`, *C++*:

- **No exception leaves a row.** Measured: one thrown out of a pure row ends
  the program, `terminate called after throwing an instance of
  'std::runtime_error'`, status 134. A `Task` row answers a caught one with
  `geng_fail`; a pure one with a value its type has room for. No helper is
  added: the `try` is three lines and the right answer is the row's to choose,
  which a helper turning every exception into one failure would hide.
- **No Geng value in a C++ container across making another.** F4: memory from
  `malloc` is not scanned, and a `std::vector<void *>` is that. A row walks its
  library's own structure and makes Geng values straight into a Geng array,
  as `accept/c-row-cxx` does for 200,000 records under `geng-c-gc`'s collection
  every 250 allocations.
- **`geng_cancel{}`** for "nothing to cancel", C's compound literal not being
  C++.

### F9.4 · What holds it

- `corpus/accept/c-row-cxx`: a package whose rows are C++ (records holding
  arrays of records made from a `std::vector` structure, a `std::string`, a
  `Task` row's failure from a caught exception, by its type since `what()` is
  the C++ library's text), its C beside it, and the `[native]` table's
  `include-directories`, `cxx-flags` (`-std=c++20`, checked by
  `__cplusplus`), `c-flags` (each checked to reach its own language alone)
  and `link-flags` (a `--defsym` alias without which the link fails); a
  second package with a `.cc` and no `[native]` table. Passes on `geng-c`,
  `geng-c-gc`, `geng-c-gcc` (g++ 13.3) and `geng-c-windows` under Wine.
- `corpus/reject/native-include-directory-absolute`.
- `harness/embed.py`'s C++ check: a library whose rows are C++, under UBSan
  and with GENG_GC_STRESS, exporting `scan_*` and nothing else, called by a
  C++ host from 4 `std::thread`s.

The harness gives each native target its C++ compiler: `geng-c` the devbox's
`clang++`, `geng-c-gcc` the machine's `g++`, and `geng-c-windows` mingw's
`x86_64-w64-mingw32-g++`. nixpkgs' cross `clang++` has the mingw gcc's C++
headers and links neither its `libstdc++.a` nor the mcfgthread that was built
against, which its g++ does; this is the toolchain's, not Geng's, and a
person building for Windows names their C++ compiler as they name their C one.

### F9.5 · Found by a first user (2026-12-12, on gmktec7)

An LLM wrapping a vendor's C++ library, given the RHEL 9 one-off build
(lib/geng carrying llvm-mingw, whose `bin` is first on the wrapper's `PATH`),
reported four things.

**`GENG_CC=gcc` without `GENG_CXX` failed at the link, and the report blamed
the package's C++.** The C++ compiler was then `clang++`, llvm-mingw's for
the host, which links position-independent; the C, gcc's, was not, and the
link said `relocation R_X86_64_32S ... recompile with -fPIE`. The report
said what is left to refuse is "a C++ file in src/Ext".

**Dgmk73 · Without `GENG_CXX`, the C++ compiler is `GENG_CC`'s family's,
and a C++ link that fails says it was the link.** `Terminal.Native.cxxOf`:
`gcc` gives `g++`, `x86_64-w64-mingw32-gcc-13` gives
`x86_64-w64-mingw32-g++-13`, `clang-21` gives `clang++-21`, `cc` gives `c++`,
a directory before the name kept; a name none of these is in leaves the
default. The link's report names the C compiler, and says that what was
refused may be the package's C++, a `[native]` table's `link-flags`, or
objects two compilers' families disagree on. Measured on `geng-c-gcc`'s
case with `GENG_CXX` unset and a `clang++` that always fails first on
`PATH`: the build ran `g++` and passed; with a C++ compiler that fails at the
link alone, the report is the new one.

**A `[sources]` key with no `/` was told it "comes with the toolchain, in
its standard library".** Dgmk70 changed the message for `[dependencies]`
(`reject/bare-name-not-standard`) and not for `[sources]`, which
`Compiler.Outline` reads before the toolchain's list is known. It now says a
name without a `/` is kept for the standard packages, and that a package
from anywhere else is named by where it lives, as
`github.com/someone/inventory` is. `compiler-node`'s integration tests hold
it (6, one more).

**`geng help native` had no example of a vendor's static archives.** It has
one now: the archives in `link-flags` between `-Wl,--start-group` and
`-Wl,--end-group`. Measured on the same build: `link-flags` are passed as
written, so a GNU ld flag is refused by llvm-mingw's lld (`--defsym`, which
`accept/c-row-cxx` uses, is `-Wl,-Xlink=-alternatename:` there).

The fourth, a path to a vendor's install that differs per machine, is
§F9.6's.

### F9.6 · A `[native]` value names an environment variable (2026-12-12, on gmktec7)

The package's `geng.toml` named the vendor's install six times, as absolute
paths in `cxx-flags` and `link-flags`, since `include-directories` refuses a
directory outside the package and nothing in `[native]` varied by machine.
A second machine, or the vendor's next release, meant editing the package.
Three ways were put to Gilbert: variables in `[native]` values; an
application's `[native]` adding flags to a named dependency; or `pkg-config`,
for which a site writes its own `.pc` file. He chose the first.

**Dgmk74 · `${NAME}` in `include-directories`, `library-directories`,
`c-flags`, `cxx-flags` and `link-flags` is the environment's `NAME`.**

- The manifest is read as before, and the names are replaced by
  `Terminal.Native.expandLinked` when a native build starts, before the
  backend runs, so a variable that is not set (or is empty) is a report
  naming the package, the key, the value and the variable, and nothing is
  compiled. `geng-c`'s report has no path in its heading, since the
  package's directory is the machine's.
- A directory a variable makes absolute is used as it is; one it leaves
  relative is the package's. A literal absolute directory is still refused,
  and the refusal now says a directory outside the package begins with a
  variable.
- `${` not followed by a name (a letter or `_`, then letters, digits and
  `_`) and a `}` is passed as written; nothing else in the manifest reads
  variables. pkg-config already made the environment part of a native
  build (`PKG_CONFIG_PATH`); a native build keeps no objects between runs,
  so no cache is keyed on the flags.

What holds it:

- `corpus/accept/c-native-variables`: an include directory by a variable
  left relative and a define by another, the case's `build-env`, a key the
  harness gains for the variables a build reads. Passes on `geng-c`,
  `geng-c-gc`, `geng-c-gcc` and `geng-c-windows`. With the variable made an
  absolute directory outside the case, by hand: passes on `geng-c` and
  `geng-c-windows`.
- `corpus/reject/native-variable-unset`; `reject/native-include-directory-absolute`
  re-recorded with the new advice.

### F9.7 · What a wrong variable looks like (2026-12-12, on gmktec7)

The same user, with Dgmk74's tarball, reported three things:

1. A variable naming the wrong directory was blamed on the package. Its
   include directory was not there; the C++ compiler said only that a
   header was not found, and the report said what was left was a C++ file
   in `src/Ext` or a defect in the backend. Nothing showed what the
   variable had been.
2. The report of a variable that was not set named one setting, where the
   variable was in `cxx-flags` and `link-flags` both: the expansion
   stopped at the first.
3. The report of a project's `geng.toml` that does not decode cut words in
   half at 80 columns ("kept f / or"): it printed the message as one line
   of text, which the printer breaks at the width, where a package's
   `geng.toml` report printed it as words.

**Dgmk75 · A wrong or missing variable is reported as itself.**

- `expandLinked` reads every value of every table before it answers, and
  the variables not set are one report: each variable, then each package,
  key and value that names it, then an `export` line for each.
- `checkDirectories` checks, after expansion and before the backend runs,
  that each `include-directories` and `library-directories` entry is
  there. One that is not is a report naming the package, the key and the
  directory (as written when it is the package's, "beside its geng.toml"),
  and the variables the table named, with their values. A compiler told
  `-I` of a directory that is not there says nothing.
- A `Linked` keeps the variables its table named and their values, and a
  compiler's refusal, C or C++ or the link, lists them by package after
  the advice it gave before: a variable in `c-flags` or `link-flags`
  naming the wrong place is a header or a library not found, which no
  check before the compiler can see.
- The project's `geng.toml` report prints the decoder's message as words,
  as the package's does; a long value in a report's list is words for the
  same reason.

What holds it:

- `corpus/reject/native-variable-unset` now names one variable in
  `c-flags` and `cxx-flags` and another in `link-flags`, re-recorded.
- `corpus/reject/native-directory-missing`: the include directory a
  variable leaves relative is not there.
- By hand: the variable made an absolute directory that is not there (the
  directory report, without "beside"); the header's directory named by
  `-I${…}` in `c-flags` (the compiler's refusal, listing both variables);
  the `[sources]` key with no `/` (the message wraps between words).

### F9.8 · The reports read as they are copied (2026-12-13, on gmktec7)

The same user, with the tarball built after Dgmk75, reported:

1. `examples/hello` has no `geng.toml`, so `geng make` in it, as the
   README says, is "COULDN'T FIND PROJECT". The one-off's own check wrote
   a `geng.toml` before building it, and `build.sh check` builds only its
   `src`, so neither saw.
2. The report of a variable not set gave a line for each value: a variable
   in ten values was ten lines, whose wrapped halves did not line up under
   their `-`.
3. Some lines of a report were 81 columns, one wider than its title's rule.
4. The tarball's `VERSION` said `0.1.0-dev` and `geng --version` said
   `0.6.6`.
5. An absolute `.a` archive in `link-flags` that is not there is refused
   only by the link, after everything is compiled.
6. After a compiler's refusal, a variable's `NAME=value` line, a long path,
   was cut at the 80th column in the middle of a name, its second half at
   column 0: copied out of the report, the path is broken.
7. `Array.append a b` puts `b` first, the reverse of Elm's, which is
   documented but easy to get backwards; `geng help --llm` could list it
   among the differences from Elm. (It is Gren's order, kept from upstream
   `gren-lang/core` so that `xs |> Array.append ys` ends with `ys`;
   reversing it would turn every call around with no type error.)

**Dgmk76 · A report's lines are what a reader copies.**

- `examples/hello` has a `geng.toml`, a native program with no
  dependencies; `build.sh check` and the one-off's check build it as it is.
- The variables not set are a paragraph each, with a line for each package
  naming it: the keys, each once, with how many of its values name the
  variable when more than one ("include-directories (5 values) and
  link-flags (5 values)"). No line begins with a `-`, so a wrapped one is
  under its indentation.
- `Cli.PrettyPrinter`'s words counted a line's words and the spaces between
  them, but not the space before the word they added: a line could be
  `maxColumns` and one. The cli suite holds it.
- `release/src-tarball.py`'s version is the compiler's `package.json`'s,
  which `geng --version` prints. Everything becomes 0.1.0 for the first
  release.
- `checkDirectories` checks each absolute `link-flags` value ending in `.a`
  too, by the same report ("A FILE IS NOT THERE").
- `PP.unbroken` is a line the printer indents and never splits. A report's
  `NAME=value` lines and the package names above them are unbroken: a path
  running past the 80th column copies whole, where one cut does not.
- `geng help --llm` says `Array.append ys xs` is `xs ++ ys`, as in Gren and
  the reverse of Elm, and that outside a pipeline `++` or `Array.prepend` is
  clearer. `Array.append` is not changed.
- The README says `setup.sh` is needed only by a project that copies
  `sources.toml`'s lines; the standard packages are found without it.

What holds it:

- `corpus/reject/native-variable-unset`, re-recorded in the new shape, with
  one variable in two `c-flags` values ("c-flags (2 values)").
- `corpus/reject/native-pkg-config-not-a-module`, re-recorded: a line of
  its report was 81 columns.
- `corpus/reject/native-archive-missing`: an archive a variable makes
  absolute is not there.
- The cli suite, 80: a line of words at the column, and an unbroken line
  past it.

Its gates were the native cases, the geng-c corpus, docs, fmt and the
suites, and every other recording of a report with a line of 81 columns
went on expecting it. The whole gate set, run for §RL21's fold, found them,
and they are re-recorded: fifteen of `corpus/own`, twenty-four of
`corpus/refine` (twenty-two cases' errors and two checks' reports), nine of
`corpus/reject` whose wording is checked on geng-hs, and six reports of five
`corpus/resolve` cases. Six of them, three rejects' and three resolve
reports, had an indented line cut at the 80th column mid-word (`t` and
`arget`, `works` and `pace`), which now wraps whole under its indentation.
Their words are otherwise the same, and the other recordings changed only
where their lines break.

### F9.9 · Every row's records, called or not (2026-12-13, on gmktec7)

The same user, building a package with two C++ files of rows, found that a
program calling the rows of one file did not compile the other.
`geng_rows.h` declared the makers, readers and constants of only the records
and custom types the rows the program calls take or answer, and every file
in a package's `src/Ext` is compiled. A file for a row the program does not
call refused the makers of its own records, and so did a helper shared by
several rows that made a record only some of them answer. The `os` package
escaped only because its C makes no records through the header.

The user offered three ways: declare every record and custom type any row
uses; a macro per row the program calls, for a file to `#ifdef` around; or
compile only the files of the rows the program calls. The first needs
nothing of a package's author, costs nothing at run time (the makers and
readers are `static inline` and `GENG_UNUSED`), and is the one a shared
helper file needs; the third cannot tell which file holds which row.

**Dgmk77 · `geng_rows.h` declares the records and custom types of every `c`
row of every package, called or not.**

- `Geng.Core.Link`'s program carries `declaredExterns`, every module's
  externs, reached or not, beside `declared` (every data declaration) and
  `aliases`, which were already every module's: every module of every
  package the project resolves is in the stage.
- The C backend's `rowRecords` gathers the records and the custom types
  from `declaredExterns`, where it gathered them from the reached externs.
- The prototypes of the rows stay those the program calls, as it calls them
  (F1, D893): a row the program does not call is not checked against a
  call.
- More types in one header make two names spelled alike likelier; a clash
  is handled as before (the header defines neither and says why), and
  names carry their module.

What holds it:

- `corpus/accept/c-row-records-uncalled`: a package whose program calls one
  row, with a file of two rows it does not call (a custom type's
  constructors, and a record with an enumeration's constant, made by a
  helper the called row's file shares) and a C++ file for a row in a module
  the program does not import. It failed to compile before; it passes on
  `geng-c`, `geng-c-gc`, `geng-c-gcc` and `geng-c-windows`.
