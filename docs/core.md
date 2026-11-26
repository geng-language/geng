# The Core IR

*The ownership mark is written `taken` here; it was `moved` until 2026-11-07
(Dnene18, `open-items.md`), and commit messages before then use that word.*

Status: **decided.** This is the O1 deliverable from `docs/open-items.md`.
A reader should be able to write a backend from this.

Governing decisions: **D1** (Core first, self-hosting gated on byte-identical
Core), **D9** (monomorphization terminates), **D10/D11** (witnesses in Core,
single-parameter classes), **D12** (constraint provenance), **D16**
(`inspect`), **D17** (Core is uniform across targets), **D22** (M1a/M1b split).
Companion documents: `arithmetic.md` (O2), `portable-core.md` (O3),
`int64-migration.md` (O5), `representation.md` (O6).

**A note on `Opt.*`, `Optimize.*` and `AST.Optimized`.** They appear throughout
this document, and they no longer exist: `m1a-js-on-core.md` §J18 retired the
pipeline they belonged to, and Core is the compiler's only IR. The references
stay because most of them are the argument — nearly every decision here was taken
by comparison with what that pipeline did, and "the same thing, differently" is
what makes a choice reviewable. Read them in the past tense.

---

## C1 · Shape and position

Core is a **typed, explicit-datatype IR** lowered from `Canonical` plus the
solved type annotations — GHC Core / OCaml Lambda shaped, not STG shaped. Every
binder and every node carries a type and a source span. Datatype declarations
and patterns are preserved.

```
source ─▶ parse ─▶ canonicalize ─▶ typecheck ─▶ CORE ─▶ passes ─▶ CORE' ─▶ backends
                                                 ▲                   ▲
                                    golden test compares this    backends read this
```

## C2 · Grammar

Notation: `[X]` is an ordered sequence. Every `Expr` node carries `{ type : Type,
span : Span }`; every `Binder` carries `{ name : Name, type : Type, span : Span }`.

### Types

```
Type ::= TVar    Name
       | TCon    QualName [Type]              -- Int, Array a, Dict k v, MyType a b
       | TFun    [Type] Type                  -- n-ary; see C3
       | TRecord [(Field, Type)] (Maybe Name) -- closed, or open with a row variable
       | TForall [Name] [Constraint] Type     -- quantification and its constraints

Constraint ::= CClass QualName Type           -- single-parameter only (D11)
```

`TRecord`'s optional trailing `Name` is the row variable: `{ x : Int }` is
`TRecord [("x", Int)] Nothing`; `{ r | x : Int }` is
`TRecord [("x", Int)] (Just "r")`. Fields are stored **alphabetically**, which
matches `classes.md` §2.2's derived `Ord` and is what makes structural record
types compare canonically.

### Declarations

```
DataDecl ::= { name         : QualName
             , params       : [Name]
             , transparency : Transparent | Abstract      -- classes.md §2.5
             , ctors        : [{ name : QualName, tag : Int, fields : [Type] }]
             , classes      : [QualName]                  -- the published class set
             , affine       : Bool                        -- `@affine`, D921
             }

ClassDecl    ::= { name : QualName, param : Name, openness : Open | Closed
                 , methods : [(Name, Type)] }
InstanceDecl ::= { class : QualName, head : Type, origin : Derived | Written
                 , methods : [(Name, Expr)] }
```

`transparency` and `classes` are preserved because backends need layout and
because the class set is a published, semver-relevant property
(`classes.md` §2.4). `transparency` is `Abstract` when the module exposes
the type without its constructors and `Transparent` otherwise, a type the
module does not expose included (`Can.isAbstract`); until D631 every
declaration was written `Transparent`, and a native library's header reads it
to decide whether a host may look inside a value (`m3-embed.md` §EM18).
`affine` is whether the type is declared `@affine` (`m4-own.md` D921, §OW21),
wire field 6: a value of it is used at most once. No pass reads it; the
ownership checker does.

```
Alias ::= { name : QualName, params : [Name], type : Type, invariant : Maybe Named, elements : [FieldElement] }   -- D630, TO17, Dgmk28
FieldElement ::= { field : Name, record : Name, named : Named }   -- §WR32
```

A module also carries the type aliases it declares whose body is a closed
record with a field, sorted by name (`Module.aliases`, wire field 17). Every
type in Core has its aliases expanded and no pass reads these: they are there
so that a native library's header can name a record that crosses into C by the
name its author gave it (`m3-embed.md` D630). A refined record alias's `invariant` (`Alias.invariant`, wire field 4, `m4-refine-t1.md` TO17, Dnene22) is its predicate, a `Named` of its record at `[StepArg 0]`, only on an alias with no parameters: the refinement checker asks it of every record of the alias's shape built or updated, and knows it of every one it meets. Its `elements` (`Alias.elements`, wire field 5, `m4-refine-wrap.md` §WR32, Dgmk28) are the elements its record's fields name, `cells : Array (c : Int where 0 <= c && c < 256)`: each a `FieldElement` of the field, the name its predicate reads the record by, and the element, a `Named` at `[StepArg 0, StepElement]`, also only on an alias with no parameters; the checker owes each of the field's array where it asks the invariant and knows it where it knows the invariant. `openness` distinguishes `Eq`/`Ord`/`Inspect` from the
closed `Num`/`Integral`/`Fractional`/`Bits`, whose membership is a table lookup.

```
Signature ::= { binder : Binder, named : [Named] }                -- D824
Named     ::= { path : [Arg Int | Result | Field Name | Element | Key], binder : Binder
              , predicate : Expr?, source : Text, moved : Bool }    -- moved: D920; Element: Dgmk26, Dgmk29; Key: Dgmk35; Field: Dgmk40
```

And every signature that names an argument or its result (D814), top-level
and `let` alike, sorted by where its definition's binder starts
(`Module.signatures`, wire field 18): the refinement checker's input
(`m4-refine.md` §RF18). A signature is found by its binder, which is the one
its definition's `Bind` has. Each name's binder is the name, the type it names
and the name's span; its predicate is a `Bool` expression over the signature's
names, or in a `let` an argument of a signature around it (D823), lowered as a
body is, operators applied to their witnesses; and its source is the predicate
as written (D812). `taken` is whether `taken` is written before the name
(`m4-own.md` D920, §OW21), wire field 5: the function takes the argument's
value. Only an argument of the signature's own arrows is moved (D943), and a
moved name may have no predicate, so a signature can be here for its marks
alone; the refinement checker is asked nothing of one (§OW21). A path's last
step may be `Element` (`m4-refine-wrap.md` §WR30, Dgmk26): the name is each
element of the `Array`, `Array.Builder` or `Set` at the rest of the path, the
payload of the `Maybe` there, an array of at most one (§WR33, Dgmk29), or each
value of the `Dict` there (§WR46), its binder typed as the element, and on
the wire the path is the position's and `Named.element`, field 6, is true. It
may instead be `Key` (§WR46, Dgmk35): each key of the `Dict` there, on the
wire `Named.key`, field 7; never both. Before it may come `Field` steps
(§WR61, Dgmk40), the element or key of a field of the record at the
position, outermost field first: `[Arg 0, Field cells, Element]` is each
element of the first argument's `cells`; on the wire the path is the
position's and `Named.fields`, field 8, the field names, each a string
index. No pass reads them, and a backend drops
them with the module, which is the erasure D797 asks for.

```
typed : [Binder]                                                  -- D964
```

And the binder of every definition written with a type signature, top-level
and `let` alike, whether or not the signature names anything, exactly as its
`Bind` has it, sorted by where it starts (`Module.typed`, wire field 19,
`m4-own.md` D964, §OW28). `signatures` cannot say which definitions have a
signature: it holds only those that name something, and an entry naming
nothing would be a contract the refinement checker stops inferring for. The
ownership checker holds a definition listed here to its `taken` marks, and
infers the facts of the rest. No pass reads it, and the refinement stage's
Core leaves it empty.

```
measures : [QualName]                                             -- TO14
```

And the bindings declared `@measure`, sorted by name, each a binding in
`defs` (`Module.measures`, wire field 20, `m4-refine-t1.md` TO14): functions
a refinement's predicate may call, which the refinement checker unfolds
where one is called. No pass reads them. Printed Core shows them as a
`measures` section only when a module has one.

A `Ctor` also carries its variant's doc comment, trimmed (`Ctor.doc`, wire
field 5, an index into `strings`, 0 for none; `m4-refine-t1.md` TO24): the
words a `meant`'s reason shows in the checks report, which the refinement
checker reads and nothing else does. Printed Core shows it after the
constructor as `{-| ... -}`.

A `Ctor` whose one argument is a closed record a field of which names its
elements carries those names (`Ctor.elements`, wire field 6, each a `Named`
at `[Arg 0]` and its field steps, with `element` or `key`;
`m4-refine-wrap.md` §WR62, Dgmk40): part of the constructor's contract,
which the refinement checker asks where the constructor is applied and
knows where a pattern matches it. Printed Core shows each on its own line
under the constructor, as `field.name where "..."`.

```
marks : [Meant]                                                   -- TO23
Meant = { reason : QualName, span : Span }
```

And each `meant` the module writes, sorted by where it starts
(`Module.marks`, wire field 21, `m4-refine-t1.md` TO23, Dnene55): its reason,
a constructor with no arguments, and the span of the whole `meant Reason
expr`, which is the span its expression has in `defs`, where the expression
is as if no `meant` were written. The refinement checker holds each to being
a fallback's value and classes that fallback as meant. No pass and no
backend reads them; printed Core shows them as a `meant` section only when a
module has one.

An `InstanceDecl`'s methods are **references, not bodies** — each `Expr` is an
`EGlobal` naming a binding in `defs` (`m1b-classes.md` D123). The grammar is
unchanged and so is the wire format; what changed is that a resolved call has
to name the code it calls, so the code is a definition like any other and every
pass, the linker and each backend already know what to do with it. The name is
the instance's own, published on the interface, and holds a `$` so that nothing
written can collide with it.

**An instance's method table is a binding too** (`m1b-classes.md` D125), under
that same published name without a method appended. A witness for `C t` is a
record with one field per method of `C`, at `t`; the table is that record, and
an instance with a context is an `EWitLam` over it whose fields are its own
methods applied to the parameters. So `EWitLam` and `EWitApp` are a lambda and a
call, `EAccess` is how a method comes out of a witness, and no backend needs a
representation for an instance — the four specialization nodes stay separate
from `ELam`/`EApp` because the pass erases exactly them, not because they behave
differently. `InstanceDecl` is unchanged: nothing reads it, and a witness is
found through the interface's instance table rather than through Core's.

### Expressions

```
Expr ::= EVar     Name                    -- local
       | EGlobal  QualName                -- top-level or imported
       | ELit     Literal
       | ELam     [Binder] Expr           -- n-ary
       | EApp     Expr [Expr]             -- n-ary
       | ELet     [Bind] Expr
       | ELetRec  [Bind] Expr
       | ECase    Expr [Alt] (Maybe Expr) -- patterns preserved; fallback is the
                                          --   incomplete-match crash
       | ECtor    QualName Int [Expr]     -- saturated; Int is the tag
       | ERecord  [(Field, Expr)]         -- fields alphabetical; evaluated as written (C14, D934)
       | EUpdate  Expr [(Field, Expr)] Write  -- Copy, or InPlace where nothing
                                          --   reads the record again (D984)
       | EAccess  Expr Field
       | EArray   [Expr]                  -- Array literal; primitive, see C7
       | EPrim    PrimOp [Expr]           -- saturated
       | EJoin    [Bind] Expr             -- join points; see C15 ⎫ built by the
       | EJump    Name [Expr]             -- tail position only   ⎭ passes, not
                                          --                        the frontend
       | ETyLam   [Name] Expr             -- type abstraction     ⎫ erased by
       | ETyApp   Expr [Type]             -- type application     ⎬ specialization
       | EWitLam  [Binder] Expr           -- witness abstraction  ⎪ (R1)
       | EWitApp  Expr [Expr]             -- witness application  ⎭
       | ECrash   CrashKind               -- see C5

Alt     ::= { pattern : Pattern, body : Expr }
Bind    ::= { binder : Binder, value : Expr }
Pattern ::= PVar Binder | PWild | PLit Literal
          | PCtor QualName Int [Pattern]
          | PRecord [(Field, Pattern)]
          | PArray [Pattern] (Maybe Binder)   -- optional tail binder
          | PAs Binder Pattern

Literal ::= LInt Int32 | LInt64 Int64 | LUInt32 UInt32 | LUInt64 UInt64
          | LFloat Float64 | LFloat32 Float32
          | LChar Int32                       -- a codepoint, see C8
          | LString Bytes                     -- UTF-8 in the wire format
```

Type and witness abstraction/application are **separate nodes**, not folded into
`ELam`/`EApp`, because R1's specialization pass erases exactly these four and
nothing else.

*Amended, 2026-09-08 — `m1b-classes.md` §G27.* Two things this used to say
loosely. **`ETyLam` and `ETyApp` have no producer**: `Core.Lower.Expression`
emits neither, deliberately and since M1a, and nothing else does either. So the
specializer written at M1b erases the two *witness* nodes (D126), and the two
type nodes are a shape the IR can express and no frontend builds yet. And "after
specialization a well-formed Core **module** contains none of them" is the wrong
scale: a module legitimately holds a witness-abstracted binding whose only
instantiations are in another module, which is what an exported constrained
function is. `Core.AST.isSpecialized` is therefore an *expression* predicate, and
the claim about reach belongs to a linked program — `Core.Program.unspecialized`
is where it is made, and `GENG_SPECIALIZE_STRICT=1` is where it is enforced
(D127).

`EJoin` and `EJump` are C15's: a body reached from more than one place, and the
jump to it. They are the only nodes with a well-formedness rule beyond their
types — a jump is in tail position inside the join that binds it — and the only
ones no *frontend* produces: the decision-tree pass of C4 and the tail-call pass
of C9 are what build them, so a module straight out of the lowering has
neither.

*Amended 2026-10-27 — `m4-puritty.md` §VA17, D984, D985.* An update says
what it does to the record it is given: `Copy` makes a new one, which is what
an update means, and `InPlace` writes the fields into the one it is given.
Only `Core.Pass.InPlace`, the last pass, writes `InPlace`, and only where it
has proved that nothing reads that record again; every update a frontend
makes is `Copy`, and a backend that cannot write a record (the BEAM's tuples)
copies either way. On the wire it is `EUpdate`'s field 3, `in_place`, left out
when false. The fields' values are made before the record is written, so a
field may read the record as it was.

`EPrim`'s `PrimOp` is enumerated in C13. `Debug.log` (`syntax.md` S8) is the
primitive `debug_log`, and it is the one primitive with a pass-visible
property: it is a barrier no Core→Core pass may eliminate, duplicate, hoist or
reorder against another `debug_log` or a `task_*` boundary.

*Amended 2026-11-01 — `m4-free.md` §FR11, D1026.* `tr_drop` is the other
primitive that must stay where it is: it frees what nothing may read after
it. No pass meets one, since the native `drop` pass makes them after every
other pass, and a backend runs one where it is written, never earlier, as it
does `debug_log` (the C backend's `Low.ordered`). *Amended 2026-11-01 —
`m4-owned-pages.md` §OP13, D1031, D1032:* so is `bo_drop`, its twin for owned
bytes, and the loop the pass writes to drop a container's elements is built of
these after the binding's value, in a `let`, which every backend evaluates in
order.

*Amended 2026-10-23 — `m3-floatin.md` §FI11, D880, D884.* What the barrier
means for a `let` binding: Core's `let` is strict, so a binding is evaluated
whether or not it is read, but a pass may evaluate a **pure** one later, in
the one branch that reads it, or not at all when nothing does. A binding is
pure in this sense when evaluating it can reach no `debug_log`: it is a
lambda, or it contains none, names no global from which one is reachable, and
reads no local value whose type can hold a function. One that can reach a
`debug_log` stays where it is. A pure binding that would crash, by
`Debug.todo` or by running out of stack or memory, crashes only on a path
that reads it, and the crash it shows may be another one first; a program
that finishes answers the same either way. The rule that a program answers
the same with and without the passes (C4, C12, `Core.Pass`) is about
programs that finish.

*Amended 2026-11-25 — review-2026-11-21 P5.* A lambda runs none of its body,
and neither does a global given fewer arguments than **its definition's
lambda** takes; its type's count of parameters is not that. `pick a = if
Debug.log "picked" a == 1 then \b -> b else \b -> a + b` has two parameters
in its type and one in its lambda, so `pick 1` runs the body and logs.
`Core.Pass.Inline` read the type, and moved `let g = pick n` into the branch
that applies `g`, and dropped such an application from a record it took one
field of; on the other branch the log was gone, on 18 of the corpus's 21
targets (`accept/partial-application-log`). It reads each global's lambda
arity now (`runsNothing`), an extern's from its type, a definition that
names a global or applies one to values from that global's less the
arguments given (`andMap = map2 (|>)` takes two), and an unknown global's
as none. `Core.Pass.FloatIn` already kept such a binding where it was, by
the globals that reach a `debug_log`.

## C3 · Arity is explicit; lambdas and applications are n-ary — **DECIDED**

GHC Core is unary and recovers arity by analysis. Core is **n-ary**, because
every one of our backends has fixed-arity functions: Erlang funs are `fun/N`, C
functions have a fixed parameter list, and JS is happier with them.
`gren-beam/prototype.md` §6.2 found compiler-absorbed arity to be the
highest-leverage decision for the BEAM backend, and it generalizes.

Consequences, following `gren-beam/docs/openQuestions.md` §1.1's currying row
and the three precedents it cites:

- A known function of arity *n* applied to *n* arguments is one `EApp` and
  compiles to a direct `f/N` call.
- Partial application is explicit in Core — an `ELam` closing over the supplied
  arguments — so it is visible rather than inferred.
  *Not so in lowered Core, found 2026-10-21 (`m4-refine.md` §RF21): `Array.map
  (getAt 0) rows` lowers to `app Main.getAt 0i32`, an `EApp` with fewer
  arguments than `getAt`'s arity. A reader of pre-pass Core cannot take an
  `EApp` to be saturated.*
- Backends emit the **dual-entry scheme**: a direct `name/N` entry holding the
  body, plus a curried entry synthesized from it. This is Elchemy's scheme
  arrived at from the Elm side, and it is what buys Caramel's free
  higher-order OTP interop without Caramel's cliff — `lists:foldl/3` gets the
  `name/3` entry it wants, and a partially applied function still has a
  representation. Hamler's arity-1-everywhere is the counter-example: a closure
  per argument even on saturated calls, which is what makes it uncallable from
  Erlang.

## C4 · Patterns are preserved; decision trees are an optional pass — **DECIDED**

`ECase` carries real patterns, not `Decider`/`Choice`. `Opt.Expr`
(`compiler/src/AST/Optimized.hs`) lowers to decision trees before the backend
sees anything, which is why `gren-beam/prototype.md` §12 lists "pattern
reconstruction from `Canonical`" as deferred work.

Decision-tree construction is a **Core→Core pass**:

| backend | runs it | why |
|---|---|---|
| JS | yes | no native multi-clause dispatch |
| C / native | yes | same |
| BEAM | **no** | emits real `case … of` clauses and multi-clause function heads |

The pass's output is still Core — a nested `ECase` on scrutinee subterms — so
there is no second IR and backends that skip it lose nothing.

*Written, 2026-09-05: `Core.Pass.Case`, behind `GENG_CORE_PASSES=case`.* It is
`Optimize.DecisionTree` ported onto `Core.Pattern`, with the same heuristics and
the same paper behind them. Its tests are one level deep and its leaves rebind
the branch's own variables from the scrutinee; a body reached from more than one
leaf becomes C15's join point. The corpus runs with it and without it — the
`geng-hs` and `geng-hs-passes` targets — which is C12's obligation on
`accept/pattern-shapes` and the reason the switch exists. They were
`geng-core-js` and `geng-core-js-passes` until §J18 retired the old pipeline and
six targets became three.

Exhaustiveness is checked in the frontend. `ECase`'s optional fallback carries
`ECrash IncompleteMatch` when the frontend could not prove exhaustiveness of a
literal or array pattern set.

## C5 · Spans, and crashes — **DECIDED**

**Every node carries a span**, not only the ones that can fail. Spans feed error
messages, D12's constraint provenance, `Debug.todo`, D19's stack-exhaustion
report and future debug info. In the wire format a span is a `(fileId, start,
end)` triple with `fileId` indexing an interned table, so the cost is three
varints per node.

*Priced, 2026-09-06: `docs/m1a-wire.md` §B23. "Three varints per node" was the
right order of magnitude and the wrong shape — as five absolute numbers in a
submessage it came to __11.65 bytes__ per node and 43.4% of the encoded corpus,
which is what made spans the last thing the wire format had to answer for. D95
is the answer, and the surprise is that it is not a table: 86.7% of spans are
distinct, so interning them costs 9.4% __more__ than writing them out. What a
span is near is predictable even when the span is not, so each coordinate is
written against whatever predicts it best — and which that is turns out to
differ per coordinate, rows being predicted by the span's own start and columns
by where the enclosing span ends — while the `Span` message is deleted so that
its framing goes too. __3.99 bytes per node__, and C5's "every node carries one"
survives the measurement it invited.*

```
CrashKind ::= Todo Text Expr | IncompleteMatch | StackExhausted | Unreachable
```

*Amended 2026-09-17 by D335 (`m1a-lowering.md` §L4): `Todo` was `Todo Text`,
and the text could not hold a message computed at run time, which `Debug.todo`
accepts. The text is where it was written, in stock's words; the expression is
the message, evaluated and then reported. It is the one crash with a child.*

`ECrash` is a node rather than a call so that backends can emit their own crash
path — D19's guard-page handler on native, an Erlang `error/1` on the BEAM —
and so type checking of the surrounding expression is unaffected.

## C6 · Naming discipline — **DECIDED**

**Ordered renumbering, not de Bruijn.** A binder keeps its source name where one
exists, plus a deterministic disambiguating index assigned in a fixed traversal
order. Fresh binders and fresh type variables are numbered in the same
traversal.

De Bruijn indices would make alpha-equivalence free, and are rejected anyway:
Core is dumped for debugging, feeds error messages, and carries D12's provenance
and D19's crash reporting — all materially worse with indices. Byte-determinism
comes from fixing traversal order, which every `Map` walk in the Haskell
frontend has to do regardless.

**The frontend obligation:** every `Map`/`Set` traversal that can affect Core
output is replaced by an ordered traversal. This is a real audit of
`compiler/src/`, not a note, and it is part of M1a.

*Done, 2026-09-05: `docs/m1a-determinism.md`.* Every traversal is inventoried
there, and the property is measured rather than asserted —
`harness/core-golden.py` pins the Core of the corpus and of three probes written
for the audit. Two things the obligation did not anticipate: `Data.Map` is an
ordered tree, so the traversals were already ordered and the real question is
whether each order is *specified* (C10's gate, not this one); and the order of a
module's definitions was inherited from `Data.Graph.stronglyConnComp`, which is
deterministic but unwritten (§T2) — decided since, as C14.

## C7 · `Array` is a Core primitive — **DECIDED**

`EArray` and `PArray` are primitive because array literals and array patterns
are surface syntax.

### Contract

`Array` is **flat and dense**. Published complexity, on every backend:

| operation | complexity |
|---|---|
| `get`, `length` | O(1) |
| iteration (`foldl`, `map`, …) | O(n), contiguous |
| `set`, `insert`, `remove`, `pushLast`, `pushFirst`, splice | **O(n)** |
| `slice` | O(n) — copies |

***Corrected 2026-10-16** (D751, `m3-cost.md` §CO5): the table above is what
C7 published and no longer what any backend does. JavaScript and native
share a design since D703 and D709: an array is flat or a view into a buffer
with room at either end. The BEAM's is a tuple until it is 64 long and grown,
sliced or set, and then a persistent 32-way tree (D715). Now:*

| operation | JavaScript, native | BEAM |
|---|---|---|
| `get`, `length` | O(1) | O(1) on a tuple, O(log₃₂ n) on a tree |
| iteration | O(n) | O(n), times O(log₃₂ n) a read on a tree |
| `set` | **O(n)**, a copy | O(n) once to make a long tuple a tree, then O(log₃₂ n) |
| `insert`, `remove` | O(1) amortized at either end (D752), **O(n)** between | O(n) on a tuple; O(log₃₂ n) at an end of a tree |
| `pushLast`, `pushFirst` | O(1) amortized onto the latest version of a buffer, O(n) onto an older one | O(log₃₂ n) |
| `slice` | O(1), a view, while it keeps a quarter of its buffer; else a copy of what it keeps | a copy below 64; a view of a tree, or pops |
| `++` | in place onto the latest version, else O(n + m) | the shorter pushed onto the longer, or two comparable tuples joined (D752) |

*Every exposed function of `core` states its cost in its own documentation
since D751, and `Array.Builder.set`, the transient `set` below, is published
(D753).*

Gren publishes no complexity contract at all today (`Array.gren` has none), so
this is a free choice rather than a break. The implementation it describes was
Gren's existing one — `Gren/Kernel/Array.js` used `.with()` and `.toSpliced()` —
and is now the `arr_` primitives' own JavaScript, which uses the same two
methods (§AR14).

### The transient

Efficient construction is a **separate transient type** — today's
`Array.Builder` (`core/src/Array/Builder.gren`) extended with `set`, `get` and
`length`, and renamed accordingly, since it is no longer only a builder.

Gren's existing mechanism is already a transient and a good one: a `Builder`
holds a real mutable array plus a `finalized` flag, mutates in place on first
use and copies on any later use of the same value
(`Gren/Kernel/Array.js:199-247`, until §AR15 deleted that file). Linear use is
O(1) amortized; non-linear use stays correct; nothing observable is impure. It
is Clojure's transient idiom arrived at independently, done dynamically rather
than with uniqueness types.

***As built** (D240, `m1b-arr-prim.md` §AR11), 2026-09-15: the extension
happened and the rename did not. The type and the five operations that do not
mention `Array` are `Array.Transient`, which `core` does not expose, and every
loop in `Array` builds into one. `Array.Builder` keeps its name, its five
exposed functions and its documentation, with `Builder a` a `type alias` for the
transient — so the `set`, `get` and `length` this section asks for are reachable
inside `core` and not yet published. Renaming the public type is a published API
change, and it waits for close-out item 4's package shape. The copy-on-non-linear-use
rule stayed inside the primitive, where the kernel had it.*

Extending it with `set` closes the one real gap: `Array.set` in a loop is
O(n²) today with no escape hatch anywhere in the language, which is every
sieve, DP table, grid and sort scratch buffer.

| transient operation | JS | native | BEAM |
|---|---|---|---|
| `pushLast` | O(1) amortized | O(1) amortized | O(1) |
| `set` | O(1) | O(1) | **O(log n)** |
| `get` | O(1) | O(1) | O(log n) |
| `toArray` | O(1) | O(1) | **O(n)** |
| `fromArray` | O(1) | O(1) | O(n) |

**The BEAM rows are unavoidable, not a defect.** Erlang terms cannot be mutated
and there is no per-term mutable slot, so the transient sits on a tree
internally and is flattened once at `toArray`. Every mutation-based mechanism in
the design space has this property; it is not specific to this one.

### Per-backend representation

| backend | `Array` | note |
|---|---|---|
| JS | dense JS array | unchanged; since D709 also a `_Slice` over a growable one (`m3-pushlast.md` §PL14) |
| native | flat heap block, header + elements | monomorphized element type, so unboxed where the element is; since D703 a slice: the block, or a view into a growable buffer (`m3-pushlast.md` §PL13) |
| BEAM | **plain tuple** | `element/2` O(1), `setelement/3` O(n); since D715 a tuple, or a persistent 32-way tree once one at least 64 long is grown, sliced or set (`m3-pushlast.md` §PL20, §PL21) |

`gren-beam/docs/openQuestions.md` §1.1 calls the BEAM representation "the single
biggest open question", on the grounds that a tuple cannot be told apart from a
constructor at runtime. **That dissolves.** Under R2 constructors are tagged
tuples with an atom head and records are maps; under D10 and R1 nothing walks
values at runtime, because `Eq`, `Ord` and `inspect` are monomorphized. Nothing
ever needs to discriminate an `Array` from a constructor, so no wrapper tag is
needed. `DESIGN.md` §3.3 predicted this and it holds.

A flat `Array` also means BEAM `Array` **is** an Erlang tuple, readable by OTP
code with no marshalling — which matters more under `portable-core.md` §P3,
where FFI is how every BEAM capability is reached. *Since D715 a tree is
flattened to a tuple on its way to Erlang, as D610 flattens a `String`
(`ffi.md` F2), so OTP code still reads a tuple.*

### Rejected

- **RRB persistent vector** (Elm, Clojure, Scala): O(log₃₂ n) `get` and `set`
  uniformly on every backend, no transient needed, no per-backend table. Costs
  tree-walk constants on *every* traversal on *every* backend, reverses Gren's
  deliberate move off Elm's tree, and makes BEAM `Array` a Geng-private
  structure no Erlang library can read.
  *D715 (`m3-pushlast.md` §PL21, 2026-10-14) took one on the BEAM alone, for
  arrays that grow, beside the tuple: reads there cost within 3% of a
  tuple's, and the extern boundary flattens it, so no Erlang library sees
  it.*
- **Refcount reuse analysis** (Roc, Lean, Perceus): the most elegant surface —
  `Array.set` is simply O(1) when uniquely owned, with no transient type and no
  new API. Reopens D5 (Boehm → refcounting, `DESIGN.md` §4.3c's most-work row)
  and delivers nothing on JS or BEAM, so `set` would be O(1) on native and O(n)
  on the heritage platform. The worst divergence of any option considered.
- **`ST`-style scoped mutation** (`runSTArray`): **foreclosed by an existing
  decision.** It needs rank-2 polymorphism, and `DESIGN.md` §3.3 names the
  absence of higher-rank types as one of the three properties that make
  monomorphization decidable under D9. Recorded because it is the first thing a
  Haskell reader reaches for.
- **Uniqueness or linear types**: the principled answer for a pure language, but
  a large type-system feature landing exactly where D11 constrained the design
  to a tractable subset, and it buys nothing on the BEAM.

### Worth taking regardless

A **static last-use analysis** as a Core→Core pass: under R1 everything is
whole-program monomorphized and there is no higher-rank polymorphism, so proving
"this array is dead after the `set`" is tractable for the shapes that matter — a
fold accumulator, a local rebound in a loop. Free where it fires, no API and no
GC change, helps JS and native. It cannot be *relied* on, so it does not
substitute for the transient.

## C8 · `Char` is a codepoint — **DECIDED, and built on every backend**

`Char` is a Unicode scalar value, `Int32`-sized, in Core and on every backend.
Gren never specified it; JS represented it as a one- or two-unit string
(`gren-beam/docs/openQuestions.md` §1.1 asks the question and leaves it open).

*__Done on JS 2026-09-12__ (`m1b-str.md` §T12, D159), which was the last backend
without it: `Core.AST`'s `LChar` and `Generate.LowC`'s `INT32_C` had said this
since M1a. A `Char` is a number in both build modes, `Gren/Kernel/Char.js` is
deleted, `Char.toCode` is the `char_to_i32` primitive of C13's table and
`Char.fromCode : Int -> Maybe Char` is the `Maybe` the second consequence below
asks for. Two things came with it that this section does not claim: `Ord Char`
became codepoint order, because a codepoint is a number
(`accept/char-compare-codepoint-order`), and the kernel's untyped printer can no
longer tell a `Char` from an `Int`, so the REPL prints `120 : Char` until it
prints with `inspect` (§G45.6).*

Consequences:

- **On JS, `Char` becomes a number**, not a string. `String.toArray` /
  `fromArray`, `String.foldl` and every `Char` predicate change shape in the JS
  backend. This is a real cost on the heritage platform and is accepted: a
  `Char` that is sometimes one and sometimes two UTF-16 units is a
  representation leak D8 already removed from `String`.
- Surrogate code points are **not** valid `Char` values. `Char.fromCode` on a
  surrogate returns `Nothing`.
- It falls out of D8: `String` is opaque with a codepoint API, so `Char` being a
  codepoint is the only consistent choice.

## C9 · What `Opt.Expr` concepts do not survive — **DECIDED**

| `Opt.Expr` concept | In Core |
|---|---|
| `Opt.Case` + `Decider` / `Choice` | **dropped from Core**; becomes the optional pass of C4 |
| `_g_fields` record-field frequency table | **dropped entirely.** It exists only to shorten JS property names. Under R2 records are JS objects, Erlang maps or monomorphized structs, so field-name shortening is a JS-backend-local minification decision, not an IR concept |
| `Opt.TailCall` / `Opt.TailDef` | **become a pass, not a node.** Core has ordinary recursive calls. A Core→Core pass identifies self tail calls and rewrites them to a loop form; JS and C run it, the BEAM skips it and relies on native TCO. Mutual and general tail calls are D14's trampoline, in `Low`. *The loop form is C15's join point (D82): a function whose body is a join over its own parameters, entered once with them. `Core.Pass.TailCall`, 2026-09-05* |
| `Opt.GlobalGraph` pre-DCE | **not inherited.** DCE is a Core→Core pass over the whole program, after specialization |
| `Kernel [K.Chunk]` / `VarKernel` | **not inherited, and not carried beside Core either** (C16). Kernel JavaScript stays in the build system, where `Gren.Kernel` already splices it and where `ffi.md`'s splicer lives; a Core-based JS emitter reads Gren code from Core and chunks from the same graph the builder assembles. `ffi.md` F7 deletes them at M1b |
| `Box` / `Enum` constructor optimizations | **backend-local.** Core keeps `ECtor` with its tag; unwrapping a single-constructor single-field type and integer-encoding a nullary-only type are `Low`/backend decisions, since they depend on the target's representation |
| `Manager` / `$fx$` and its `Link`s | **a declaration, not a node and not an expression** (C17). `command` and `subscription` are ordinary bindings — `Platform.leaf "<module>"` — and `_moduleManager` names the kind and the five functions a runtime assembles. Registering one is a load-time effect on the runtime's own dictionary, which is not a value Core has any business writing. `portable-core.md` P3 deletes the construct at M1b |
| `Opt.Main` (`StaticString` / `StaticVDom` / `Dynamic`) | **a declaration** (C19). A `main` is an ordinary binding; what a runtime does with it is chosen by its type, which the emitted code no longer has, so `_moduleMain` records the choice and — for a `Program` — the flags decoder as ordinary Core. Which runtime function each kind is handed to is the backend's, as it is for a port. This one outlives M1b |
| `PortIncoming` / `PortOutgoing` / `PortTask` | **a declaration, with the converter as ordinary Core** (C18). `Optimize/Port.hs`'s encoder and decoder are ordinary applications of `Json.Encode`, `Json.Decode` and `Maybe`, so Core carries them — `Core.Lower.Port`. Assembling the runtime's port constructor around one is not a value: it is a raw uncurried kernel function and, for an input-less task port, a JavaScript `null`. `_modulePorts` names the pieces and each backend builds the call. `portable-core.md` P3 rebuilds the mechanism on `ffi.md` F4 at M1b |

## C10 · Wire format — **DECIDED**

**A versioned `.proto` schema, plus a pinned canonical encoding profile.**

*`docs/m1a-wire.md` is the brief that executes this, and it is built. It reopens
nothing here; what it adds is the two things this section does not say — who
writes the encoder (§B4/D88: not a library, because rule 6 below contradicts the
proto3 specification) and what the message graph looks like (§B6, D92–D94: three
sorted tables — strings, qualified names and types — each ordered by a property
of the content and never by a traversal). `schema/geng/core/v5.proto` is the
schema, `Core.Wire` is the codec, and `harness/wire.py` is a second codec driven
by the schema alone.*

*Two of the seven rules below turned out to say more than they look like they
say. **Rule 6 is why no library can be used at all** (D88): preserving unknown
fields is required proto3 behaviour, so "a hard error on read" is not a setting.
And **rule 3 was vacuous until D92** — nothing in version 1 was a repeated
numeric scalar — which is worth knowing before someone concludes it is tested.*

The `.proto` gives schema, version stamping and a single definition serving the
Haskell frontend, the Geng passes and backends, and any later Rust component. It
also makes Core the first customer of the protobuf support SEED.md wants. The
version stamp is a direct lesson from `gren-beam`'s note about Hamler's
unstamped `.info` sidecars.

**The hazard, which the checklist did not name: protobuf is not deterministic by
specification.** Field ordering, packed-encoding choices, non-minimal varints
and unknown-field handling all vary by implementation, and the Haskell and Geng
frontends would use different libraries. "Byte-identical Core" is the gate for
the entire self-hosting plan (D1, M4), so the encoding is pinned:

1. Fields serialized in ascending tag order.
2. Minimal varint encoding; no redundant leading continuation bytes.
3. `repeated` scalar fields always packed.
4. **No `map` fields.** Maps are `repeated` key-value messages sorted by key.
5. Optional fields absent, never present-with-default.
6. Unknown fields are a hard error on read, not preserved.
7. No `Any`, no extensions.

**A conformance test asserts that the Haskell and Geng serializers produce
byte-identical output for the whole corpus.** That test is the real guarantee;
the profile is how it is achieved.

Rejected: a purpose-built binary format (trivially deterministic and ~200 lines
per language, but hand-builds version stamping, schema evolution and every
cross-language reader, and gives up the protobuf exercise); comparing structure
rather than bytes (removes the hazard but weakens the gate, retires
`DESIGN.md`'s "byte-identical Core", and makes a serializer bug invisible to the
golden test).

## C11 · Which Core the golden test compares, and where the passes live — **DECIDED**

**The golden test compares pre-pass Core** — the direct lowering of `Canonical`
plus solved types, before any Core→Core pass. That is the artifact the two
frontends must agree on, and it is the narrowest possible gate.

**The passes live in Haskell through M1b, then move to a standalone Geng program
at M2.** *Their output is pinned too, since D343 (`m1a-wire.md` §B25): post-pass
Core goes through the wire under `GENG_WIRE=1`, and `harness/core-golden/passed/`
is what the Geng port is held to.*

| milestone | passes | language |
|---|---|---|
| M1a | **none by default**; the decision-tree and tail-call passes exist behind `GENG_CORE_PASSES`, because C4's pass needs a producer for C15's nodes and because §J3 item 4's crash needed closing | Haskell |
| M1b | specialization, DCE, decision trees, tail-call rewrite | Haskell, in the frontend |
| M2 | the same passes, as a standalone program consuming and producing serialized Core, shared by the JS and BEAM backends | **Geng** |
| M4 | unchanged | Geng |

*Written, 2026-09-08 — `m1b-classes.md` §G27.* Specialization is behind the same
switch as the other two, `GENG_CORE_PASSES=specialize`, and it is the first pass
that is **not a function of a single module**: `Core.Pass.run` hands it every
module's Core because that is what it takes to know which instantiations a
program asks for, and it writes new bindings into the module that declared the
generic one. It runs before the other two, so a copy is a definition they see
like any other.

*Written, 2026-09-23 — `m2-beam-toptier.md` §TT11, D442.* Inlining is the fourth
pass, `GENG_CORE_PASSES=inline`, and the second whole-program one: it runs
after specialization, whose copies are the monomorphic chains it collapses, and
before decision trees and tail calls, which then see cases of primitives where
there were calls. It inlines small non-recursive bindings across modules and
folds the cases that leaves known. An inlined node's span keeps its own module,
so a module's file table can now hold more than itself (C5).

*Amended, 2026-09-28 — `m3-native.md` §NA30, D514.* Except where the call was:
the root of a copy from another file has the call's span, and a case that
case-of-case rebuilds has the outer case's. Otherwise `if n <= 0` in `Main` had
no code on its row after the passes, only `Basics`' comparison, and a debugger,
a profiler and a source map could not find it. The nodes under the root keep
their own module's spans.

*Written, 2026-09-26 — `pre-m3-js.md` §JS7, D483.* Floating is the sixth,
`GENG_CORE_PASSES=float`, per module, between inlining and `mutual`: a `let`
in a `let`'s right-hand side or in a `case`'s scrutinee moves out to sit before
it, when every binder it moves is bound once in its top-level definition. The
inliner makes that shape, and a backend without `let` expressions (JavaScript,
C) can only compile it as a function called where it stands.

*Written, 2026-10-23 — `m3-floatin.md` §FI11, D879–D884.* Floating in is the
seventh, `GENG_CORE_PASSES=floatin`, after `float` and before `mutual`, on
every target: a binding of a non-recursive `let` moves into the one
alternative of a `case` that reads it, through a nested `let`'s body, a
scrutinee and the operands evaluated exactly once (a call's, a constructor's,
a record's, an update's, an access's, an array literal's and a primitive's),
never into a lambda, a recursive group or a join; a binding nothing reads
goes. Only C2's pure bindings move. It takes `performance.md`'s fork, two
pushes onto one version with one kept by an `if`, from quadratic to linear.

M1b's specialization is entangled with the elaborator, which is Haskell, so
writing it in Geng first would mean bootstrapping a Geng-hosted pass program
during M1a — the riskiest milestone — in the pre-M1b language.

**Cost, accepted: specialization is written once in Haskell and once in Geng.**
It is bounded, and the byte-identical-Core gate covers the port the same way it
covers the frontend.

It is no longer the only one. **D86 accepts a second**: Geng parses its own
syntax twice, in `compiler/src/Parse` (Haskell) and
`compiler-common/src/Compiler/Parse` (Gren), because `geng fmt` needs comments
and layout that `Src` discards. The two are not alike in shape — this one is
*not* time-boxed, since it ends at M2's self-hosting or not at all, and it is
affordable only because `harness/fmt.py` makes a disagreement fail a run.
`m1a-fmt.md` §F5 is the argument and §F8 is the divergence it found on its first
run.

Rejected: a standalone Geng pass program from M1a (a much stronger M1a gate —
Haskell writes Core, Geng transforms it, the Haskell JS backend reads it back —
but it front-loads bootstrapping onto the riskiest milestone); Haskell passes
permanently (no duplication, but a permanent Haskell dependency in the middle of
the pipeline, which is the thing SEED.md wants gone).

## C13 · The primitive set — **DECIDED (D73)**

C1 promises that a backend can be written from this document. Without this
section it could not: `EPrim PrimOp [Expr]` named a set nobody had written
down, and `ffi.md` F7 had `String`, `Array` and `Bytes` "surviving as FFI",
which on C would have put `Array.get` behind the embedding ABI's handles.

### The rule

> **A primitive exists for an operation on a type whose representation the
> backend owns** — the six numeric types, `Char`, `String`, `Bytes`, `Array`
> and its transient — **and for the `Task` and `Source` nodes the scheduler
> owns.** Everything else in `core` is Geng source.

*Amended by D582 (`m3-fold.md` §FL10), 2026-10-05: and for a `Dict` node's
owner, which D579's transient keeps where the backend chooses (D576). The four
`dict_` primitives make, edit and stamp a node; the tree's algorithms, the
twins of `set` and the rest, are still Geng.*

Three corollaries:

1. **Semantics live in Geng wherever they can.** A primitive is the *raw*
   operation — wrapping add, IEEE compare, truncating divide with a non-zero
   divisor. A2's totalized `Eq Float`, A3's zero-divisor rule, A4's shift
   clamping, A6's `checked*` family, A10's saturating conversions and A11's
   `divFloor`/`modBy` are all Geng source over the raw primitives. One
   implementation, and the four backends audit it rather than each
   reimplementing it.

   **All of those except A6's and A10's are written, 2026-09-10**
   (`m1b-int.md` §I12): A3's guard and A11's correction in `Basics`, A4's clamp
   in `Bitwise`, each once, each in front of a primitive that does not know
   about it. The corollary earned its keep in a way worth recording — **the
   three JavaScript tables that had been saying the same things a second time
   are deleted**, `bitwiseCall` and `mathCall` entirely, and A7's `^` is written
   Geng at both members because truncating a fraction toward zero is not a
   machine instruction at either. The C kernel's last suffixed arithmetic name
   went with them (`harness/spike/kernel`): a `core` function becoming a
   primitive deletes its C entry on the same day, because X5 lets the kernel
   implement only names the linker reports as missing.
2. **Preconditions are the frontend's problem, not the backend's.** Some
   primitives have them: an in-range index, a non-zero divisor, a shift count
   in `[0, width)`. User code cannot reach a primitive directly — only `core`
   names them (below) — and `core`'s wrappers guard every precondition. A
   backend may treat a violation as unreachable.
3. **The intrinsics rule.** A backend may replace any `core` function that is
   Geng source with a native implementation, provided the corpus cannot tell
   the difference. `String.split` via JS `split` is the motivating case. Geng
   source is the specification; an intrinsic is an optimization, and a
   disagreement is a backend bug. **Switched off** for the Unicode-table
   functions of `unicode.md` U2, where the host's tables are the divergence.

### How `core` names a primitive

```gren
@prim("i32_add")
addInt : Int -> Int -> Int
```

`@prim` is accepted only in `core`, the one toolchain-distributed package
(`packaging.md` K7). This is not a
package capability of the kind D59 removes — a primitive *is* the language,
and unlike `@extern` both sides are compiler-known: the compiler checks the
declared type against its own table and rejects a mismatch. The class
instances in `Basics` are then ordinary Geng: `instance Num Int` binds `+` to
`addInt`.

**Built 2026-09-09** (`m1b-int.md` §I10), and three things about the
declaration are worth writing down because the shape decided them:

- **There is no equation.** `@prim("i32_add")` names the body, so writing
  `addInt = …` under the annotation would be writing the thing the attribute
  already said. A primitive declaration is an attribute, a name, a colon and a
  type.
- **A primitive is never constrained.** The annotation is a type expression and
  not a qualified one, so `@prim("i32_add") add : Num a => a -> a -> a` is not
  a type error to be caught later — it is a sentence the grammar does not have.
- **The name is a string literal.** `i32_add` is not spelled like a Gren name,
  and a second lexical class for the inside of one attribute would be worse
  than quoting it.

`@inline` (D545, `m3-bytes-access.md` §BA13) is `core`-only for the same
reason as `@prim`, and bare: it stands above an annotated value and makes
`Core.Pass.Inline` open every call to it whatever its size. It reaches the
inliner as `Module.inline`, the names sorted, tag 16 of the wire format.

#### D143 · The type check is inference against a partial table

Two decisions, and the second is the one that will look odd later.

**The check is unification, not a comparison.** The declaration's body node
carries the table's type as its annotation, so `core`'s declared type is
checked against it the way every published signature is checked at a use.
Writing a second comparison by hand would be writing a type equality the
compiler already has, and it would report "these two types differ" where the
solver reports *where* they differ:

```
-- TYPE MISMATCH ---------------------------------------------- src/Bitwise.gren

Something is off with the body of the `and` definition:

34| @prim("i32_and")
          ^^^^^^^^^
This `i32_and` value is a:

    Int -> Int -> Int

But the type annotation on `and` says it should be:

    Int -> Int -> Int -> Int

Hint: It looks like it takes too few arguments. I was expecting 1 more.
```

One consequence: a declared type that *instantiates* the table's is accepted,
because that is what unification means. No primitive with an entry today is
polymorphic, so nothing exercises it; when the `arr_*` group lands,
`@prim("arr_get") getInt : Array Int -> Int -> Int` will be legal and will be
sound. That is a feature and not a hole — it is a specialization of the
primitive, not a disagreement with it.

**The table is partial, and a primitive with no entry is refused.** Every entry
that exists is mechanical: an integer primitive's type is read off its width
and its shape, a conversion's off the two widths in its name. Nothing in that
is a judgement call, so nothing in it is a guess. The `str_`, `bytes_`, `arr_`,
`tr_`, `bt_` and `task_` groups are not like that — the table below says what
`str_cmp` *does* and not what it returns, and `Transient` and `Source` are
types `core` does not have. An entry invented for one of those would be
speculation compiled into the compiler and checked by nothing, so those
primitives have no entry and a `@prim` naming one is `PRIMITIVE NOT AVAILABLE
YET`. Each entry lands with the Geng type it names.

~~The four widths are the exception that costs nothing: `i64_add` has an entry
saying `Int64 -> Int64 -> Int64` even though `Basics.Int64` does not exist yet,
because a declaration cannot mention a type `core` has not declared and the
entry is therefore unreachable rather than wrong.~~ ***They exist as of
2026-09-10*** (`m1b-int.md` §I13), so those entries are reached, `core` declares
a binding at every one of them, and `Generate.CoreJS.Prim` has the JavaScript.
What is still a hole is the four `*_bits` conversions: nothing declares them,
because taking a float apart is A9's requirement and `m1b-ryu.md` §Y7's port is
what will need it.

#### A saturated call to a primitive binding *is* the primitive

Added 2026-09-10 with D144 (`m1b-int.md` §I11.3). A `@prim` declaration lowers to
a binding whose whole body is `\a b -> EPrim op a b`, so a backend that
recognizes that shape can emit the operator at the call site instead of a call
to the binding. `Generate.CoreJS` does, which is why `x + 1` at an `Int` is
`(x + 1) | 0` inside `instance Num Int`'s `add` rather than two nested calls,
and why `Bitwise.and a b` is `a & b` without the backend holding a table of
`core`'s names. Two primitives are excluded because they would evaluate an
argument twice — `f64_isnan` is `a !== a` and `f64_isinf` compares to both
infinities — and stay ordinary calls.

The rule is the backend's and not Core's: Core says what the binding is and any
backend may or may not take it. `Core.Low`, the C spike, does not — it emits
`geng_prim_i32_add(a, b)` and lets C's own inliner decide.

### The table

Names are `<type>_<op>`. Integer types are `i32`, `i64`, `u32`, `u64`; float
types are `f64` and `f32`. About 150 primitives in total. *170 codes as built, 162 of them live and 8 retired with their codes kept (2026-09-18; `m1b-int.md` §I21 lists the eight live ones no program outside `core` can reach). 171 and 163 since D345 appended `i32_clz`, and 179 and 171 since D348 appended the eight conversions of D342's narrow types (`m1b-narrow-int.md` §NI3). 182 and 174 since D391 appended fdlibm's three word primitives (`m2-fdlibm.md` §FD9), and 183 and 175 since D398 appended `task_parallel`, D373's `Task.parallel` (`m2-beam.md` §BM29). 185 and 177 since D449 appended `task_context` and `task_with_context`, a Geng process's context (`m2-beam-toptier.md` §TT21), and 186 and 178 since D477 appended `task_map`, `Task.map` as a node of its own (`m2-beam-toptier.md` §TT47). 190 and 182 since D582 appended the four `dict_` primitives of D579's `Dict` transient (`m3-fold.md` §FL10). 224 codes since geng-lang Dgmk14 appended `popcnt` at four widths (§WR14 of `m4-refine-wrap.md`), and 240 since Dgmk30 appended `BigInt`'s sixteen (§WR35), which `tests/Core/PrimSpec.hs` pins.*

| group | primitives | notes |
|---|---|---|
| **integer arithmetic**, each of the four | `add sub mul neg` | wrapping (A6) |
| | `div rem` | truncating; precondition: divisor ≠ 0 and not (`minT`, −1). A3's zero rule and the `minInt // -1` wrap are in the Geng wrapper |
| | `eq lt` | `compare`, `<=`, `max`, `min` are Geng |
| | `and or xor not shl shr ushr` | precondition: count in `[0, width)`; A4's clamp is Geng. `shr` (arithmetic) is provided for signed types only — `Bits` on `u32`/`u64` binds both shifts to `ushr` (A11) |
| | `clz`, **`i32` only** | leading zero bits, 32 at zero. D345: `Bitwise.countLeadingZeros` is the one caller, so one width, appended with the last code |
| | `popcnt`, every width | one bits of the pattern at the width, a value of that width. ***Added by Dgmk14*** (geng-lang `m4-refine-wrap.md` §WR14), 2026-11-15, appended as codes 220–223 (`i32`, `i64`, `u32`, `u64`), after Dnene32's 219: `Bitwise.popCount` at every integer type, converted to an `Int` in `core`, the narrow types through `i32_popcnt` on the widened value. JavaScript is a helper (32 bits by halving sums, 64 by the two halves), C `__builtin_popcount`, the BEAM a loop clearing the lowest one bit |
| **`BigInt`**, an integer of any size | `big_add big_sub big_mul big_neg big_quot big_rem big_eq big_lt big_and big_or big_xor big_shl big_shr i32_to_big i64_to_big big_to_i64` | nothing wraps. `quot` and `rem` truncate with a non-zero divisor as a precondition, A3's zero rule Geng's; `and`, `or`, `xor` read a negative value as two's complement of unbounded width and `shr` floors, with a count of 0 or more as a precondition; `big_to_i64` is the low 64 bits. Parsing, printing, `maskTo` and the rest of the `BigInt` module are Geng. ***Added by Dgmk30*** (geng-lang `m4-refine-wrap.md` §WR35), 2026-11-18, codes 224–239: JavaScript's own `BigInt`, an Erlang integer, and natively a RAW object of 32-bit limbs in `geng_prim.h` |
| **float arithmetic**, `f64` and `f32` | `add sub mul div neg abs sqrt floor ceil trunc` | IEEE correctly rounded; `f32` through `fround` (A8). `round` is Geng over `floor` (half away from zero); `pow` and every transcendental are the fdlibm port (A9) |
| | `eq lt` | **IEEE**: NaN is unequal and unordered. A2's lawful `Eq`/`Ord` are Geng over these plus `isnan` |
| | `isnan isinf` | per-backend by necessity (A1's sentinels on BEAM) |
| **conversions** | `i32_to_i64 u32_to_i64 u32_to_u64 i64_to_i32 u64_to_u32` | sign-extend, zero-extend, low bits. Saturating and checked forms are Geng |
| | `i32_as_u32 u32_as_i32 i64_as_u64 u64_as_i64` | same-width reinterpretation; identity on native and BEAM |
| | `i32_to_f64 i64_to_f64 u64_to_f64` | exact; round-to-nearest-even above 2^53 (A10) |
| | `f64_to_i32_trunc f64_to_i64_trunc` | precondition: finite and in range; A10's saturation and `NaN → 0` are Geng. Both exist so the common `Int` case on JS is `\|0`, not a `BigInt` round trip |
| | `f32_to_f64 f64_to_f32` | exact; `fround` |
| | `f64_high_word f64_low_word f64_from_words` | ***Added by D391*** (`m2-fdlibm.md` §FD9, §FD10), 2026-09-20, appended as codes 179–181: fdlibm's `__HI` and `__LO`, each a signed `Int`, and the double two such words make, high word first — the one conversion with two arguments. The same bits `f64_bits` reads, without its `UInt64`, which is a `BigInt` on JavaScript and was half of what an fdlibm routine cost there (§FD3). `core` declares them only in `Math.Fdlibm`, which it does not expose |
| | `f64_bits f64_from_bits f32_bits f32_from_bits` | A9's requirement. ***Built 2026-09-18 as D340, and not as a code in this table** (`m1b-ryu.md` §Y16.8): the shortest digits are `String.shortestDigits`, an `@externPure` answering `15e-7` whose JavaScript row is `toExponential()` and whose Geng body is Ryu, which is how "a backend with no host shortest printer uses `String.Ryu.decimal`" is said without a backend naming a Geng function. What follows is D328 as first written.* ***`f64_shortest_digits` joins this neighbourhood by D328*** (`m1b-ryu.md` §Y16.6), 2026-09-17: the shortest round-trip digits and the decimal exponent of a finite non-zero `Float`, so `String.fromFloat` costs 385 ns on JavaScript rather than 2,713. Its **signature is not settled** — a record, two primitives, or one normalized string Geng splits — which is §Y16.7's first step; a backend with no host shortest printer answers it with `String.Ryu.decimal`, which is why the port is kept. `Float32` has no such primitive and keeps Ryu on every backend (§Y16.4) |
| | `char_to_i32 i32_to_char` | identity; precondition: a scalar value, guarded by `Char.fromCode`. **Live since `m1b-str.md` §T12** (2026-09-12): `Char.toCode` *is* `char_to_i32` — the exposed declaration, not a wrapper around it — and `Char.fromCode` is the `Maybe` guard over `i32_to_char`. The first two primitives `core` produces that are not arithmetic or bitwise |
| **`str_`** | `length append slice eq cmp` | codepoint length and indices (D8); `cmp` is codepoint order. Precondition on `slice`: `0 ≤ i ≤ j ≤ length`. ***Amended by D206–D211** (`m1b-str-prim.md` §Z9), 2026-09-15: a codepoint index made every Geng search O(n) per call on JavaScript and on UTF-8 (§Z2 measured a minute for 500 KB of Greek), so `slice`, `index_of` (now `find`, with `find_last`) take an opaque `String.Offset`, `offset_to_index`, `end`, `next` and `char_at` are added, `to_codepoints` is dropped, `cmp` answers an `Int`, and `f64_from_decimal` is added for `toFloat`. §Z3 is the table this row now defers to.* |
| | `foldl foldr` | codepoint iteration; the only higher-order primitives, and what keeps every traversal O(n) on UTF-8 |
| | `to_codepoints from_codepoints` | `String ↔ Array Char` |
| | `index_of` | substring search from an index; `-1` when absent, wrapped to `Maybe` in Geng |
| | `to_utf8 from_utf8 utf8_valid` | D8's one encoding leak; `from_utf8` has `utf8_valid` as precondition |
| **`bytes_`** | `length get_u8 slice append eq cmp to_array from_array` | precondition: in-range index; `from_array` elements in `0..255`. Multi-byte and float accessors are Geng over `get_u8` and `*_from_bits`, with the intrinsics rule covering `DataView`. ***Amended by D232 and D233** (`m1b-bytes-prim.md` §BY9), 2026-09-15: every width and byte order is Geng with no intrinsic, and `append`, `cmp`, `to_array` and `from_array` are retired, keeping their codes with no type — `flatten` is `bt_set_bytes` a piece, `Bytes` has no `Ord`, and `toArray` is a Geng loop. The group has types and JavaScript as of §BY12.* ***Amended by D1018** (`m4-puritty.md` §VA48), 2026-10-29: `from_array` has a type again, `Array UInt8 -> Bytes`, one copy, and is `core`'s `Bytes.fromUInt8s`; three stay retired.* |
| | `bt_new bt_set_u8 bt_to_bytes` | a bytes transient for `Bytes.Encode`, same linear-use semantics as `tr_*`. ***`bt_set_bytes` is added by D233**, appended after every other code, and the transient's linear use is not checked. Its type is `Bytes.Transient.Transient`, in a module `core` does not expose.* |
| | `bo_from_builder bo_length bo_get_u8 bo_append_to bo_take_first bo_to_bytes bo_drop` | ***Added by D1031*** (`m4-owned-pages.md` §OP13), 2026-11-01, appended as codes 199–205: `Bytes.Owned.Owned`, an affine bytes value `core` exposes, made once from an `Array.Transient.Transient UInt8` (`from_builder`, which takes it), then only read: `get_u8`'s index in range, `append_to t o from to` pushing `o`'s bytes from `from` up to `to` onto `t`, `take_first o n` shortening the `o` it takes, and `to_bytes` a `Bytes` of the same bytes. No `Bytes` view of one is made. JavaScript and the BEAM lay it out as `Bytes` (a `DataView`, a binary), where `to_bytes` answers it as it is; natively it is a `geng_bytes` whose bytes are a block of their own, which `to_bytes` copies. `bo_drop o v` is `tr_drop`'s twin, made only by the `drop` pass (D1032): natively it gives the block back when it is old and the start of its block, and empties the value, so a second drop does nothing and a read finds no bytes. |
| **`arr_`** | `length get set slice append insert remove` | C7's contract; precondition: in-range index. `pushLast`, `pushFirst`, `map`, `foldl` and the rest are Geng, intrinsics permitted. Literals are `EArray`. ***Confirmed by D236–D239** (`m1b-arr-prim.md` §AR11), 2026-09-15: the seven are exactly what the port needed — nothing added and nothing retired, the first group of which that is true — and no traversal, constructor or sort is a primitive or an intrinsic. The public index rules (a negative index, an index past either end, crossed slice bounds) are Geng around the precondition, pinned by `accept/array-edges`. Built as of §AR15* |
| **`tr_`** | `new from_array push set get length to_array` | C7's transient, with the copy-on-non-linear-use rule and N7.1's owning-thread check. ***Its type is `Array.Transient.Transient`** (D240), parameterized by the element and in a module `core` does not expose, with `from_array` and `to_array` declared privately where they are used, as `bt_`'s are.* ***Amended by D903** (`m4-puritty.md` §VA10), 2026-10-24: the rule covered a write through an older handle and not a read, which saw the newer write once D753 published `set`; a transient is now a persistent array, an older handle holding the record of what the write through it replaced, so that a read, a write or `to_array` through any handle answers what that handle held.* ***Amended by D976** (`m4-own.md` §OW35), 2026-10-26: the ownership checker refuses every program that uses a transient after giving it up (D963), and nothing builds one it refuses (D977), so a transient is one handle on a buffer, written in place with no record, its first write after `from_array` or `to_array` copying; natively a buffer of pointers of at most 1 MiB a collection has seen is copied young once (D975). The passes after the checker hold to it (`FloatIn`, `ArrayTransient`)* ***Amended by D1026** (`m4-free.md` §FR11), 2026-11-01: `drop` is appended (code 198). `tr_drop t v` answers `v`, and natively gives `t`'s buffer back to the allocator once `v` is made; only the `drop` pass makes one, after every other pass, and no source names it. JavaScript and the BEAM answer `v`. The C runtime frees the buffer only when the handle owns it on this thread, the buffer holds no pointers, is old and is the start of its block, and freezes the handle on an empty array, so a second drop does nothing.* ***Amended by Dnene5** (`m4-refine.md` §RF41), 2026-11-06: `new_or_crash` is appended (code 215), after D1100's `source_deliver`. `tr_new_or_crash n` is `tr_new n`, except that a count below 0 stands for one past 2^31 − 1 and ends the program with `Array: the result is longer than 2^31 - 1 elements` on every backend, as `bt_new` does for bytes: `Array.range` over a span no array can hold.* |
| **`task_`** | `succeed fail and_then on_error concurrent race bracket finally` | the reified `Task` tree the runtime steps; `map`, `sequence` and friends are Geng. ***Amended by D282 and D283** (`m1b-source.md` §SO22.9), 2026-09-16: `map2` cannot be Geng, since its two tasks have different result types and `concurrent` takes one array, so `task_map2` is appended; so are `task_spawn` and `task_kill`, for `Process`'s two functions until D56's package replaces them; `task_race` takes `Task.race`'s own non-empty shape; and `finally` is retired, since it is Geng over `bracket` (D103). Types and JavaScript are built as of §SO24, where the scheduler became helpers the JS backend emits. **Amended by D398** (`m2-beam.md` §BM29), 2026-09-21: `task_parallel` is appended, `Task.parallel` (D373): `concurrent`'s type and contract, each child in a scheduler of its own where a backend has cores to give, and emitted as `concurrent` where it has not. **Amended by D449** (`m2-beam-toptier.md` §TT21), 2026-09-24: `task_context : Task x (Array { key : String, value : String })` and `task_with_context : Array { key, value }, Task x a -> Task x a` are appended, a Geng process's context, which a process it starts inherits; `Task.Context` is Geng over them.* |
| | `source_new source_next source_close` | D71's mailbox (`ffi.md` F4). ***Amended by D1100** (`source-emit.md` §SE5), 2026-11-05: `source_emit : Source a, a -> Task x {}` and `source_deliver : Source a, a -> Task x Bool` are appended (codes 213, 214), Geng code pushing into a source through the emitter an extern's handle is; `emit` drops what a closed source will not take, `deliver` answers whether it took it, and `Source.deliver` makes `False` its `Closed` failure in Geng. Natively both are named by the event's shape, as `source_new` is by its element's; on the BEAM only `deliver` waits for the source's process.* |
| **`dict_`** | `owner node edit edit_value` | ***Added by D582*** (`m3-fold.md` §FL10), 2026-10-05, appended as codes 186–189: D579's `Dict` transient, which writes in place the nodes of a `Dict` a loop threads and keeps no old version of. `owner` is a fresh number per entry to such a loop, never handed out twice; `node` makes a node carrying one; `edit` and `edit_value` answer a node with its colour and children, or its value, replaced — the node itself, written, when it carries the owner, and otherwise a copy that does. Each answers the node it made or wrote and `core`'s twins of `set`, `update`, `updateWithDefault` and `remove` use only that answer, so a backend that writes nothing in place gives them their plain meaning. This widens the membership rule to a `Dict` node, whose owner is backend-local: natively the colour field's spare bits, every other read of a colour masked; on JavaScript a property only a transient's nodes carry (D576). `core` declares them only in `Dict`, unexposed, and only `Core.Pass.Transient` calls the twins. The BEAM writes nothing in place (D518) and the pass is not among its defaults, so there they are their plain meaning: owner 0, and every edit a node built anew |
| **`debug_log`** | | the barrier; dev builds only (S8). **Its first argument is the finished line** — `Debug.log` carries `Inspect a =>` and renders with `inspect` in Gren (D158, `m1b-classes.md` §G46), so implementing this is a write and never a walk. *Built 2026-10-09 (D640, `m3-sweep.md` §SW24): `core`'s `Debug.log` binds it as `String -> a -> a`, and every backend writes the line on standard error* |

Not primitives, and worth saying so:

- **The four mandatory effects** are `@extern` declarations in `core`
  (`time_now`, `time_monotonic`, `entropy_seed`, `console_write`,
  `console_write_err`), because they *do* reach outside the process and each
  runtime supplies them the way it supplies any other extern.
  *Amended by D339 (2026-09-18, `portable-core.md` P1): what `core` declares is
  ten `@extern`s — `Time`'s `now`, `here`, `every`, `cancel` and
  `getZoneName`, `Process.sleep`, `Random`'s `entropy`,
  `Bytes.hostEndianness`, `Console.write` and `writeErr` — and no monotonic
  clock. `Time.monotonic` is registered work, not a claim.*
- **`@externPure`s, each with a Geng body (D338).** D73 said `core` has
  none. It has `Json.Value.parseWith` (D222), JavaScript's `JSON.parse` fast
  path; `Bytes.Decode.guard` (D231), which turns V8's stack exhaustion into
  a decode error; and, since D340, `String.shortestDigits`, the host's
  shortest float digits over Ryu, which `Json.Value` declares a second time
  to reach the same row without `String` exposing it (D341). Each has a Geng body, so a backend with no `js` row compiles
  the body and loses only the speed or the guard. That is the rule now: **an
  `@externPure` in `core` must carry a Geng body that every backend compiles**,
  so `core` stays portable by construction, which is what "zero" was for.
- **`inspect`** on every scalar: `String.fromInt` is a digit loop, floats are
  the Ryu port (R5), strings escape in Geng.
- **`Bool`**: `&&` and `||` are `ECase`; `not` is Geng; equality is structural
  derivation over two constructors.
- **Hashing, `Dict`, `Set`, `Json`, `Random`, `Math`**: Geng source, all of
  it.

### What this closes

`ffi.md` F7 is amended: `String.js`, `Array.js` and `Bytes.js` become backend
intrinsics behind these primitives, so `core` contains **no `@externPure`
declarations at all**. That is what makes `syntax.md` S2's published count
meaningful — the only package that could have needed hundreds of them has
zero.

The frontend obligation is the `@prim` type table, one entry per row above,
checked against `core` at M1b. The M1a Core → C spike (D22) is where the
`arr_*`, `str_*` and numeric groups are first exercised.

## C14 · The order of a list of bindings — **DECIDED (D79)**

Core has three lists of bindings — a module's definitions, a `let` run's
bindings, and a linked program's — and until now none of them had a stated
order. They have one, and it is the same sentence for all three:

> Bindings are grouped into strongly connected components. The groups are
> emitted in dependency order; where more than one group is ready, the one with
> the **least name** goes first; and a group's own members are in codepoint
> order of their names.

Two halves, and only the second is a decision. The **grouping** is canonical
however it is computed — a partition into mutually recursive components is a
property of the graph — so `Data.Graph.stronglyConnComp` still computes it. The
**order of the groups** is what a library's depth-first search leaves
unspecified, and what this pins: Kahn's algorithm, taking the least name at
each step.

**What it is for.** `m1a-determinism.md` §T2 found that Core's definition order
was inherited from `stronglyConnComp` — deterministic, reproducible only by
reimplementing `containers`' DFS, and predicted by nobody: five definitions
written `c, b, a, isEven, isOdd` came out `isOdd, isEven, a, b, c`. C10's gate
is that a frontend written in Gren produces byte-identical Core, so an order
that cannot be written down is an order that gate cannot survive. This one is
reproducible from the sentence above, in any language, with no reference to
Haskell.

It also buys the property a strict backend wants for free: **a definition
follows everything it uses**. That is why the flat list is worth ordering at
all rather than sorting by name and letting each backend recompute the
dependency order (the option §T2 called cheaper and defensible): the
information is already there, computing it once is a topological sort over
references the lowering has in hand, and "least-name-first topological order"
is a decision where "sorted by name" is the absence of one.

**The dependency relation is every reference in a value**, from inside a lambda
as much as beside it — which is the linker's relation, not `Canonical`'s.
`Canonicalize.Module` gives a definition that takes arguments no edges at all,
because a function body does not run when the definition is elaborated; that is
the right relation for deciding *evaluation* order and the wrong one for a
specified *emission* order, and it is why two mutually recursive top-level
functions are one group in Core and were two separate declarations in
`Canonical`. Using the linker's relation everywhere is also what makes linking
a single module reproduce the order that module already has.

**A destructuring `let` is an item like any other.** It binds a pattern rather
than a name and becomes an `ECase` in Core, so the temptation is to leave it
where the frontend put it and reorder around it — but where the frontend put it
is the same unspecified choice, so that would leave the order half decided. It
is ordered by the least name its pattern binds. One that binds no name at all —
`_ = Debug.log "here" x` — has nothing but its source position to be known by,
so that is what orders it against other nameless ones, and it sorts ahead of
named items that are equally ready, which is where a reader writes it.

**A module's export list is sorted by name** for the same reason. Under
`exposing (..)` it was the declaration order, and an explicit `exposing` list is
ascending by *exposed* name, which is a different list as soon as an operator
exports a differently named function.

**What this changes about `Debug.log`.** Reordering bindings reorders the logs
in them. That was already true — `stronglyConnComp` was already not source
order — and what changes is that the order is now a consequence of a written
rule rather than of a library's traversal. C2's barrier rule is unaffected: it
forbids a *pass* from moving a `debug_log`, and the lowering is not a pass; it
fixes the order once, in the only place that ever chooses it.

**Rejected.** *Pin the algorithm* — write "the order is
`Data.Graph.stronglyConnComp`'s" into the specification — makes a language
specification depend on a Haskell library's DFS, which is the dependency C10
exists to remove. *Drop the order* — sort by name and let every backend
recompute dependency order — throws away information the frontend has and every
backend then wants. *Source order* is reproducible and was considered: it
preserves the author's sequence, and it is rejected because a program's
bindings span modules with no common source position, so the tie-break would
have to be the name anyway at the program level, and one rule at three levels is
worth more than the author's sequence in a list a backend re-sorts.

**Inside a group, the strict relation decides** — added 2026-09-06,
`m1a-js-on-core.md` §J15. The sentence above orders the *groups*; within one it
says "codepoint order of their names", which is a tie-break and not a rule,
because inside a cycle every member refers to every other. For a backend that
evaluates a definition when it emits it, the choice is not free: `Array.length`
*was* the kernel `_Array_length` and nothing else, it was in a cycle with the
kernel module that defined that name, and emitted first its right-hand side read
an undefined. That is the case that found the rule; the rule outlived it, since
§AR15 made `Array.length` a primitive and deleted the kernel module.

So a group's own order is the same algorithm run again over the **strict**
relation: the globals an expression names *outside any lambda*. The two
relations differ only there, which is the point — "refers to" says what must
exist and is the right relation for emission; "reads now" says what must already
have a value and is the right one for evaluation. One specification applied
twice, and codepoint order remains the tie-break where the strict relation says
nothing, which is every group whose members are all functions.

This is a refinement of D79 and not a new decision: it makes a sentence that
said "in codepoint order" say what it always had to mean for a strict backend,
and it changes no order outside a cycle.

**What a call reads is read now** — added 2026-11-22, review-2026-11-21 P3.
A value made by calling a function runs that function's body, so it reads
what the body reads. Within a group, a definition's strict relation now takes
in the strict relation of each of the group's functions it calls with all
their arguments outside a lambda (`|>` and `<|` included), and through the
functions those bodies call in turn (`Core.Program.settle`, `calledIn`). A
function only named, such as `P.loop [] arrayStep`, is not followed: `loop`
holds it and calls it later. `accept/value-after-what-its-calls-read` is the
case: `aStart = step 1`, `step n = n + zHolder.base`, and `zHolder` names
`aStart` inside a lambda, so the three are a group. `aStart` read `step` and
nothing else, so it was ready before `zHolder` and, the lesser name, came
first, and its call read a `zHolder` not yet made.

A real cycle through a call is refused before Core exists: canonicalization's
second phase (stock's "direct" dependencies, which were the values a value
names outside a lambda, and none at all for a function) now gives each
definition of a cyclic group the values it names outside a lambda and the
functions of the group it calls with all their arguments, and a component
that holds a value is `CYCLIC DEFINITION`; a component of functions alone is
recursion (`Canonicalize.Module.throughCalls`). `a = f {}` with
`f _ = a + 1` was accepted and printed 0 (`reject/value-through-a-function`).
Stock Gren stops the same program when it loads, with a check its JavaScript
generator writes and the Core backends do not. The edge set changes only
which cyclic groups are refused: a group that passes keeps the order the old
edges gave it (`asBefore`), since that order is what a `main` in a cycle is
reported in and what the witnesses are numbered by, and no Core in the
goldens moved.

**A `let` run's tie-break is where a binding is written** — amended
2026-10-25, D941 (`m4-own.md` §OW18, §OW19, `m4-own-let-order.md`). At the
other two levels the sentence above stands; in a `let` run, where more than
one group is ready, the one **written first** goes first, a group known by its
earliest item and a destructuring by where its pattern is written. The
rejection of source order above was for the level where it cannot work: a
linked program's bindings have no common source position. A `let` run is all
in one file and no two of its bindings are written in one place (D63), so its
order is as reproducible as the names', and it is the order a reader sees.
The ownership checker needs that: a read of a builder in one binding and its
push in another were judged by whether the read's name sorted first, so
renaming a variable could refuse a program. Stock Gren runs a plain `let` as
written too. A nameless `_ =` binding is no longer a case of its own; it is
ordered by its position like every other item. **A record's fields** are
the same question in a different list (D934, `m4-own.md` §OW15): `ERecord`
and `EUpdate` keep their fields alphabetically, and where the fields that
compute are written out of that order, lowering binds each of them first, in
written order, by a `let` of its own, and builds the record from the
binders. A binder is `$f` and the field's name, with `$` and the depth after it
when the record sits in a field of another (`$fzebra`, `$fyak$1`), so that no
binder shadows another and formatting a file does not change its Core. A
literal or a global stays in place, and an update's record, always a name,
is taken after its fields as before. `corpus/accept/evaluation-order-as-written` holds both on
every target, and `probe/let-order` and `probe/record-field-order` pin the
Core.

`Core.Order` is the implementation, and the only one: the lowering and the
linker both call it. `harness/core-golden/probe/definition-order` and
`probe/let-order` pin the clauses — a chain, a tie, a recursive group, a
destructuring, and two nameless `_ =` bindings.

## C15 · Join points — **DECIDED (D80)**

Core gets two nodes, for the shape a decision tree needs and nothing else has:

```
Expr ::= …
       | EJoin   [Bind] Expr        -- see C15: join points
       | EJump   Name [Expr]
```

**Well-formedness.** An `EJump j args` appears only in **tail position** inside
the body of the `EJoin` that binds `j`, and `args` matches the arity of `j`. A
join with parameters holds an `ELam` and is entered with that many arguments; a
join with none holds its body directly and is entered by `EJump j []`. A join
binding is not a value: it cannot be referred to except by `EJump`, cannot
escape, and is not a closure.

**Why a node.** `Optimize.Case` counts how often each branch body is a target;
a body reached from more than one place becomes a jump, which the JS backend
emits as a labelled block and a `break`. Core is an expression language with no
labels, so the pass that builds decision trees (C4, `m1a-js-on-core.md` §J3
item 2) has four ways to express that and three of them are worse:

| | what it costs |
|---|---|
| **duplicate the body** | the classic exponential cliff. Measured, and the bill is small — the compiler's own front end uses 4 join points with 10 jumps, a 1201-module program none at all — but the cliff is still there, and a note in this document saying "a pathological `when` can blow up" is a worse specification than a node |
| **bind a closure and call it** | expressible today with no change: `ELet [Bind j (ELam [dummy] body)]`. It turns a jump into an allocation and a call unless every backend recognizes the pattern — the IR says "closure" where it means "jump", and each backend has to un-say it. That is the shape of thing C2 exists to avoid |
| **compile patterns inside each backend** | gives up C4's "the pass's output is still Core": the BEAM backend redoes analysis it does not need, and the corpus can no longer run one program with and without the pass |
| **a join point in Core** | every backend has the construct already: JS a labelled block and `break`, the BEAM a tail call to a local function, C a `goto` |

It is GHC's answer for GHC's reason: a join point you can *guarantee* compiles
to a jump is worth more than one you hope an optimizer will recognize. And a
node is a wire-format change (C10), so M1a — where the wire format is still
being written — is when it is cheapest, and it gets more expensive from here.

**Two producers, both landed 2026-09-05.** `Core.Pass.Case` builds a join for a
branch body its decision tree reaches from more than one leaf — the case this
section was written for. `Core.Pass.TailCall` builds one for a different reason
and it is the same construct: a function whose body is a join over its own
parameters, entered once with them, is a loop, which is how C9's "rewrites them
to a loop form" turned out not to need a node of its own (D82).

**What the JS backend does with one.** `Opt.DefineTailFunc`/`Opt.TailCall` label
a `while (true)` with the function's own name, so the entry join of a tail-
recursive function maps onto them exactly, `continue` and all. Every other join
becomes a function and every jump to it a call: `Opt.Case` ties its own join
points to a case (`Opt.Case Name Name (Decider Choice) [(Int, Expr)]`, with
`Opt.Jump` reachable only inside a decider), so there is no general labelled
block to land a general `EJoin` on. That costs one closure where a labelled
block would cost nothing, and it is the `Opt` hop's limit rather than Core's —
`m1a-js-on-core.md` §J3's last item is where it goes away.

**M1a does not need any of it.** `Generate.FromCore` compiles patterns naively —
alternatives tested in source order, a shared test repeated, **no branch body
ever duplicated** — so the corpus passes with the passes off. Whichever way this
decision went, it was an optimization question and never a correctness one.

## C16 · Kernel code is not Core's — **DECIDED (D81)**

`core`'s JavaScript is spliced in by `Gren.Kernel` as chunks with `VarKernel`
references, and a kernel module has no Gren source, so it has no Core: **298 of
the 308 names a link over `core`, `node` and `url` cannot resolve are kernel
functions** (`m1a-js-on-core.md` §J7). The question that shape raises is where
those chunks live while `core` still has them.

**They live in the build system, per backend — not in Core, and not in a
sidecar the IR carries.** A Core-based emitter reads Gren code from Core and
kernel chunks from the builder, which is where `Gren.Kernel` already parses them
and where `ffi.md`'s splicer already lives. *This first said the emitter reads
them from the `Opt.GlobalGraph` the builder assembles, which was true and was
incidental: the graph was the only structure that reached `Generate`.
`Gren.Details` keeps them itself now — `Details.Kernels`, beside `Details.Cores`
— so that the last thing the Core-native path took from the old pipeline is not
its kernel JavaScript. `m1a-js-on-core.md` §J16, 2026-09-06*

**Rejected: carry kernel chunks alongside Core as an opaque per-backend blob.**
It is the fastest route and it puts JavaScript inside the IR's program
representation, where a second frontend and every non-JS backend would have to
carry a payload they cannot read. Core is the compiler's waist; a backend's
source language is not part of it.

**Not rejected, but not this milestone: finish C13's `@prim` table.** That is
the real answer — it is how `core` stops having a kernel at all — and it is
M1b's work either way, because 82 of `core`'s 239 kernel names (`Json`,
`Crypto`, `Math`) become Geng source under C13 and need no primitive at all.
Bringing it forward would mean rewriting `core` during M1a, which is not what
M1a is for.

So the decision is about *timing and layering*, and it removes item 3 from
M1a's critical path rather than answering it early: **Core stays clean, `core`
stays untouched, and the `@prim` table stays M1b's.** What is left is
`portable-core.md` and `ffi.md` F7's business — F7 already retires the splicer
at M1b, and this says nothing in Core has to change when it does.

Two obligations follow, both measured in §J7 and both the emitter's rather than
the IR's. **Both are paid** — §J13, and they turned out to be the linker's
rather than the emitter's:

- **Kernel JavaScript calls back into Gren**, so the linker's roots must include
  what it calls: 123 distinct `__Module_name` references across `core` and
  `node`'s 26 kernel files, of which 18 are Gren globals. `Opt.Kernel` already
  carries them as its dependency set.
- **Kernel JavaScript names 113 record fields**, so `--optimize`'s field
  shortening reads them off the chunks. `Core.Program`'s field set is Gren's
  half only.

`Core.Program.link` now takes one `Kernel` per kernel module — the Gren names its
JavaScript calls, the kernel modules it splices, the record fields it names —
built by the builder from the chunks it already holds. **Names cross and code
does not**, which is what "the kernel is the build system's" has to mean if it
means anything: the linker gains the edges without gaining a second source
language. A kernel module is a node in the graph, reached as a whole and ordered
with the bindings, and telling a constructor from a binding among those 18 is
the linker's job because that is a fact about Core.

## C17 · An effect manager is a declaration, not an expression — **DECIDED (D83)**

> **Retired 2026-09-16** (`m1b-source.md` §SO19, D274). Effect managers left with
> `Platform`, `Cmd` and `Sub`. `Core.Manager` is deleted, and `Module.manager`'s
> tag 12 is reserved. What follows is the record of what it was.

An `effect module` is the one construct M1a met that Core could not represent as
code, and it is the reason a linked program had ten dangling names
(`m1a-js-on-core.md` §J7 counts them, §J11 closes them).

**Core carries a manager as a module-level declaration** — the kind (`cmd`,
`sub`, `fx`), the entry bindings, and the four or five functions a runtime is
assembled from — **and `command` and `subscription` as ordinary bindings.**

The two halves are split that way because they are different kinds of thing:

- **`command` is a value**, and it is `Platform.leaf "<module>"`. The kernel
  function closes over the module name and reads nothing else, so writing it as
  an ordinary application is not a re-encoding, it is what the value is.
- **Registering the manager is not a value.** It is an assignment into a
  runtime's own dictionary, performed once at load, and the record it stores has
  that runtime's field names rather than Gren's — `_Platform_createManager`
  returns `{__init: …}` with the kernel preprocessor's names on it. Writing that
  record in Core would be Core asserting a JavaScript layout. So Core *names*
  the five functions and each backend assembles what its runtime wants.

**Reaching an entry binding is what makes a manager live**, which is the same
rule the old pipeline gets from its `Opt.Link` to `$fx$`, and the linker
implements it as edges from each entry to the five functions rather than as a
separate root set. An edge is the stronger statement: a runtime registers a
manager at load time by reading those five names, so they have to be emitted
*before* the entry, and an edge is what says so.

**Rejected: `$fx$` as a Core binding holding a record of the five functions.**
That was §J3 item 5's own suggestion, and it does not work in either direction.
Nothing refers to `$fx$`, so DCE drops it — Core has no way to say "evaluate
this for its effect" and should not gain one — and the record it would hold is
not the record the runtime stores. What the parenthetical was right about is
that a manager is *made of* ordinary things; what it missed is that assembling
them is the runtime's business.

**Ports were left unlowered here, and are lowered at C18 (D84).** The argument
for leaving them was that no package M1a builds against declares one — eleven
`effect module`s across `core` and `node`, and not a single `port` — so a
lowering would be written with nothing to exercise it. What changed is that
`bench/ports` exercises it: the thing that was missing was a program, not a
reason. The split C18 arrives at is this section's, with the halves in different
places — a port's converter *is* ordinary Core, and only the call around it is
the runtime's.

**All of this is scaffolding with a deletion date.** P3 takes `Cmd`, `Sub` and
`effect module` out of the language, and `_moduleManager` goes with them. It is
here because M1a's gate is a *linked* program and today's `core` cannot produce
one without it.

## C18 · A port is a declaration; its converter is Core — **DECIDED (D84)**

> **Retired 2026-09-16** (`m1b-source.md` §SO19, D272, D274). Ports left with effect
> managers, and `Core.Port`, `PortFlow` and `Converter` with them. `Module.ports`'
> tag 13 is reserved. `compiler#387`'s ordering property is held for an
> argument-less extern now.

A `port` was the last thing M1a's Core could not express. C17 left it
deliberately — nothing declared one, and P3 deletes the construct at M1b — and
building it settled a question C17 had only half-answered: *which* half of an
effect is a value.

**A port is a declaration that defines a name.** `Core.AST.Port` carries the
binder, the direction, the bytes flag, and the converters:

```
port out toHost : { count : Int, label : String, ok : Bool } -> Cmd msg
  encoder =
    \$ -> Json.Encode.object [ { key = "count", value = Json.Encode.int $.count }, … ]
```

### The converter is ordinary Core, and that is most of the work

`Optimize/Port.hs` derives a JSON encoder or decoder from the payload type, and
every line of it is an ordinary application of an ordinary `core` function —
`Json.Encode.object`, `Json.Decode.andThen`, `Maybe.destruct`. Nothing about it
is JavaScript, so Core carries it and `Core.Lower.Port` is that file written
against `Core.AST`. C10's second frontend has to produce the same expression,
byte for byte, which it could not do if the converter were a per-backend blob.

One thing changed in the port. `Optimize/Port.hs` builds a `Maybe` decoder as
`oneOf [ null Nothing, map Just d ]`; the Core lowering writes
`Json.Decode.nullable d`, which is how `core` defines `nullable` — the same
expression, named instead of re-derived. The reason is not economy: a module
being lowered sees its own declarations and not `core`'s, so it has no way to
know `Maybe`'s constructor *tags*, and `Core.AST.ECtor` needs one. Naming the
function is what keeps a per-module lowering from needing a program-wide table.

### Assembling the port is not a value, for a reason C17 did not have

C17 refused to write `_Platform_createManager`'s record in Core because its
fields are the runtime's. A port's refusal is sharper and is a fact about the
generated code rather than a matter of taste:

- **The runtime's port constructors are raw, uncurried JavaScript functions.**
  `_Platform_incomingPort(name, converter, isBytes)` has no `F3` wrapper, so the
  `A3` that `Opt.Call` would emit falls through to `f(a)(b)(c)` and crashes.
  There is no application in Core that compiles to the call the runtime needs;
  the dedicated `Opt` node exists precisely because there is not.
- **An input-less task port passes a JavaScript `null`, twice.** `port ticks :
  Task Value Int` becomes
  `_Platform_taskPort('ticks', null, decoder, false, false)(null)`. Neither
  `null` is a Gren value — one says "there is no encoder", the other "there is no
  input" — and giving Core a way to write either would be giving it a way to
  write JavaScript. `PortTask (Maybe Converter) Converter` carries the *absence*
  and each backend spells it.

So Core names the pieces and the backend assembles, exactly as for a manager.

### Where a port differs from a manager: it is reached

The rule that keeps a manager alive is an edge, because nothing refers to
`$fx$`. **A port needs no rule at all.** A program refers to a port by name, and
the declaration defines that name, so `Core.Program` links it the way it links a
binding: the port's dependencies are what its converters refer to, and a port
that nothing reaches is dropped like anything else. Ports are ordered *with* the
bindings rather than after them, so a backend emitting one has already emitted
the converter's dependencies.

The consequence is that `_progMissing` has no `value` line left for any reason,
and `Core.Lower.Module.unloweredEffects` — the function that reported what a
module declared and Core dropped — is deleted, because the answer is now always
empty.

**Rejected: three new primitives.** C13's table is for operations on types whose
representation a backend owns. A port is a subsystem, not an operation, and it
has a deletion date; adding to a table that is meant to be permanent and short
would have been the wrong kind of debt.

**Rejected: naming the converters as generated top-level bindings** — the way a
manager names `init` and the other four. That would put invented names such as
`toHost$encoder` into the linked namespace and into every golden, to buy nothing:
a manager names functions that the *user* wrote, and these are generated, so the
declaration may as well hold them.

**This is scaffolding with a deletion date**, like C17's. P3 takes ports out of
the language and `Core.Lower.Port` goes with them. It is here because M1a's gate
is a linked program and a linked program with a port in it did not exist.

## C19 · A module's `main` is a declaration — **DECIDED (D85)**

> **Amended 2026-09-16** (`m1b-source.md` §SO19, D273, D274). One kind is left,
> `MainTask`. `String`, `Html` and `Program` mains left with `Platform`, and with
> them the flags converter. The enum's values 1 and 2 and `Main.flags` are
> reserved, and 0 is `MAIN_KIND_UNSPECIFIED`, which a reader refuses.

The last thing a module could say that Core could not carry, and the smallest.

`main` is an ordinary binding and stays one. What is not a value is the thing a
runtime does with it, and that is chosen by the binding's **type**: a
`main : String` is printed, a `main : Html msg` goes to the virtual DOM, and a
`main : Program flags model msg` is applied to a decoder derived from `flags`.
The emitted code no longer has the type. So the choice is **recorded beside the
binding**, exactly as C17 records a manager's and C18 a port's:

    data Main
      = MainString
      | MainHtml
      | MainProgram !Converter

The `Converter` is the flags decoder as ordinary Core, and it is the same
function a port's payload gets: `Optimize.Port.toFlagsDecoder` was *defined* as
`toDecoder`, so `Core.Lower.Port.decoder` is both. Nothing new was written for
this — which is the argument for taking it now rather than later.

**Which runtime function a `main` is handed to stays out of Core**, as C16 and
C18 require: `MainString` and `MainHtml` carry nothing but their own name, and
the JS backend supplies the kernel module each enters through. The linker adds
edges from the `main` binding to whatever the decoder names, for the reason C17
gives about managers — a decoder is needed exactly when the `main` it decodes
for is emitted, so an edge says it and a root set does not.

**Rejected: leaving the decoder to the backend, as it is today.** That is what
`Optimize.Module` does — it hangs the decoder off the `main` node as `mainDeps`
— and it is why `Generate.FromCore` had a `keepDeps` that unioned the old
pipeline's dependency set into the Core one for `main`. A union is a superset, so
the corpus could not tell a complete Core walk from an incomplete one
(`m1a-js-on-core.md` §J10). Deleting `keepDeps` is what this decision buys, and
`harness/deps-gap.py` now checks `main` like every other definition instead of
excusing it.

**Unlike C17 and C18, this one has no deletion date.** A manager and a port both
go at M1b; a program still has an entry point afterwards, and a runtime still
has to be told which kind it is.

***Amended by D72 and D255** (`m1b-source.md` §SO12), 2026-09-16: a fourth kind,
`MainTask`, for `main : Task Never {}` on the `node` platform, carrying nothing,
and `MAIN_KIND_TASK = 3` appended to the schema's enum, still version 5. The
JS backend hands it to `core`'s `_Scheduler_runMain` rather than to anything in
`node`, since a program whose `main` is a task need not depend on `node`. P8
makes every executing `main` a task, so the other three kinds are item 4's to
remove, and `MainTask` is the kind a program has afterwards.*

## C12 · Corpus and follow-on obligations

- **Golden Core** for every corpus entry, byte-compared (`DESIGN.md` §8 item 2).
  *Done: `harness/core-golden.py`, one file per module per case plus a digest per
  dependency module.*
- **Serializer conformance**: Haskell and Geng produce byte-identical Core for
  the whole corpus (C10). *Half of it exists: the goldens above are what the
  second frontend will be compared against, `--geng-bin` is how, and
  `docs/m1a-determinism.md` §T2 and §T4 are the two orders that have to be
  specified first.*
- `corpus/accept/array-transient-set` — index-wise construction through the
  transient produces the same array on all four backends.
- `corpus/accept/array-aliasing` — a transient used non-linearly copies rather
  than mutating, and both resulting arrays are correct.
- `corpus/accept/char-astral` — a `Char` above the BMP round-trips through
  `String`, and `Char.fromCode` on a surrogate is `Nothing`. *Done, as two
  cases: `char-astral` passes everywhere, and the `fromCode` half is
  `char-fromcode-invalid`, which needs C8's `Maybe` return and so names
  `char-fromcode-maybe` in its `requires`. It was skipped by every compiler from
  the day the corpus was seeded until `m1b-str.md` §T12 (2026-09-12), and the
  geng targets pass it now; `stock-gren` still skips it and always will. The
  round trip moved into it at the same time, because writing one needs the
  `Maybe`. A third case joined them — `char-compare-codepoint-order`, §T12.7 —
  which C12 did not ask for because nobody had noticed that `Ord Char` was
  UTF-16 order.*
- `corpus/accept/pattern-shapes` — every `Pattern` form, on all four backends,
  with and without the decision-tree pass. *Done: 29 rows, one per surface
  pattern form in a position where it matches and one where it does not, each
  nested inside another pattern at least once. The two-ways half is the
  `geng-hs` and `geng-hs-passes` targets, which answer every case identically.*
- `corpus/accept/partial-application` — a partially applied function of each
  arity crosses a module boundary and is called. *Done: arities two to five,
  split at every point, plus held in a binding, a record field, an array, a
  composition and a higher-order argument. It also found the answer to a question
  C3 leaves open — a Gren variant takes **at most one** parameter, so a
  constructor is a function of arity one and there is no such thing as a
  partially applied one.*
- **Frontend audit**: every `Map`/`Set` traversal in `compiler/src/` that can
  affect Core output becomes an ordered traversal (C6). Part of M1a. *Done:
  `docs/m1a-determinism.md`, with `harness/core-golden.py` as its regression
  net.*
- `corpus/accept/prim-coverage` — one program per C13 group, so a new backend
  that has not implemented a group fails here before it fails anywhere subtle.
  *Done 2026-09-17 as one program for every group (D337, `m1b-int.md` §I21):
  `core-golden` holds it to every live primitive in the compiler's table
  through `GENG_DUMP_PRIMS`, less eight that no program outside `core` can
  reach. Since 2026-09-20 it does a second job (`m2-beam.md` §BM19.4): the
  table is written out in Geng as `Geng.Core.Prim`, because a backend outside
  the Haskell binary needs the name behind an `EPrim`'s number, and
  `harness/beam.py` compares the names this case reaches through that table
  with the names the compiler wrote from `allPrims`. 168 of the 183 are pinned
  to their exact codes by that one comparison; the rest are held by the
  table's length, which the wire already refuses a code past.*
- `corpus/reject/prim-outside-core` — `@prim` in any package other than
  `core` is rejected. *Done, 2026-09-09.* The second half of this line — a
  `@prim` whose declared type disagrees with the table — **cannot be a corpus
  case**, and for the reason `classes.md` §8.3 already gives for `instance`:
  every corpus case is third-party, so the only `@prim` a corpus source may
  contain is one that is refused for who wrote it. The table lives in
  `tests/Canonicalize/PrimSpec.hs` and the mismatch report is recorded in C13
  above.
- `corpus/accept/intrinsic-agreement` — every `core` function a backend
  replaces with an intrinsic is exercised against its Geng-source result on a
  backend that does not replace it (C13, corollary 3).
