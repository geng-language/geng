# The C6 traversal audit: what byte-determinism actually rests on

Status: **an audit; its one open decision is taken.** Written 2026-09-05,
closing `core.md` C6's "real audit of `compiler/src/`, not a note" and
`m1a-lowering.md` §L9's last unchecked obligation. Two of its findings are
closed by evidence, one needed a decision that was not the audit's to make — now
`core.md` C14 (D79) — and one turned out to be a bug in `core` rather than in
the frontend.

---

## T1 · C6 names a hazard the Haskell frontend does not have

C6's obligation reads:

> every `Map`/`Set` traversal that can affect Core output is replaced by an
> ordered traversal.

and `m1a-lowering.md` §L9 explains why it was still open: two cold runs already
produced byte-identical dumps, "which is evidence and not a proof: the audit is
what makes it a property rather than a coincidence of how `Map` happened to
iterate."

`Map` does not happen to iterate. `Data.Map` and `Data.Set` from `containers`
are ordered balanced trees, and every traversal they offer — `toList`, `elems`,
`keys`, `foldr`, `traverse`, `traverseWithKey` — visits in ascending key order,
by construction and by documented contract. There is no unordered container
anywhere in `compiler/src`: no `HashMap`, nothing from `hashable`, no
`StableName`, no pointer equality, no clock, no randomness. The only three
`unsafePerformIO` sites are `Compile.hs`'s two environment-variable reads and
its call into the type checker, which is per module.

So the sentence C6 wrote is already true, and it was true before the audit
started. That is worth stating plainly rather than quietly claiming credit for a
property that came from a library's choice of data structure.

What C6 was *reaching for* survives, and it is the harder half of the same
thought. Determinism across two runs of one compiler is not the property M1a
needs; **C10's gate is that two different frontends — one Haskell, one written
in Gren — produce byte-identical Core.** For that, an order being deterministic
is not enough. It has to be *specified*, because two ordered containers keyed on
the same names iterate differently the moment their `Ord` differs, and because
an order inherited from a library algorithm is not reproducible by anybody who
does not reimplement that algorithm.

The audit is therefore an inventory of every order that reaches Core bytes,
asking of each: *what order is it, and could a second frontend arrive at it on
purpose?*

## T2 · The definition order was inherited from `Data.Graph.stronglyConnComp` — **DECIDED (D79)**

`Canonicalize.Module.canonicalizeValues` builds one graph node per top-level
value and hands the list to `Data.Graph.stronglyConnComp`; the result is
`Can._decls`, which `Core.Lower.Module` used to lower in the order it arrived.
`Canonicalize.Expression` does the same for the bindings of a `let`, and Core's
`ELet` chain followed. Both orders are now the lowering's own (C14); Canonical
keeps the one it had, since it is a valid dependency order and the frontend's
own passes read it.

The order was deterministic — `stronglyConnComp` is a pure function of the input
list and its edges, the input list is source order, and the edge lists are
`Map.keys freeLocals`, which is alphabetical. But it was not an order anybody
wrote down, and not one a reader would predict.
`harness/core-golden/probe/definition-order` is the evidence. Source order is

    c, b, a, isEven, isOdd

and Core's was

    isOdd, isEven, a, b, c

The mutually recursive group came first and its two members came out in reverse
source order. `probe/record-field-order` showed the same thing for two
definitions with no dependency between them at all — `ascii` then `astral` in
the source, `astral` then `ascii` in Core. Nothing about that is meaningful; it
is the shape of a depth-first search falling out of a library.

**Why it matters.** A frontend written in Gren has to produce those five
definitions in that order, for every module, or C10's gate fails on every file.
That means reimplementing `containers`' SCC — not the concept, the
implementation, including which end of the list its DFS starts from. Byte-level
agreement would then depend on an unwritten property of a Haskell library, which
is exactly the kind of dependency C10 exists to remove.

**Taken, as `core.md` C14 (D79): specify the sort.** Definitions appear in
dependency order; among groups whose dependencies are all already emitted, the
least-named group first; a group's members in codepoint order. That is Kahn's
algorithm with the least name chosen at each step, it is reproducible in any
language from that sentence, and it keeps the property a backend wants, which is
that a definition follows the ones it uses. Two alternatives were rejected in
C14: sorting by name and letting every backend recompute the dependency order —
cheaper, and it throws away information the frontend already has — and pinning
`Data.Graph.stronglyConnComp` into the specification, which is the dependency
C10 exists to remove.

The rule turned out to reach further than this section had noticed, and C14
covers all of it: the same sentence orders a `let` run (`Canonicalize.Expression`
has the same SCC), a linked program (`Core.Program` already had this rule, from
§J5), and a module's export list under `exposing (..)`. `Core.Order` is the one
implementation. What the goldens promised is what happened: `--update` moved
every module's definitions and nothing else, and the probe now reads

    a, b, c, isEven, isOdd

with the recursive group last on its name and its members in name order.
`probe/let-order` grew the four shapes that distinguish the rule one scope
down — a chain, a tie, a destructuring, and two nameless `_ =` bindings.
Since D941 (`core.md` C14, amended) a `let` run's tie is broken by where a
binding is written, and the probe says so.

## T3 · A type variable's name depends on three unwritten rules

Core carries the type of every binder, and an inferred type's variables are
named, not numbered. Those names come out of `Type/Type.hs`, and the rule has
three parts, none of them written down anywhere:

1. `Type.Solve.run` zonks the module's **top-level annotations first**
   (`traverse Type.toAnnotation env`, so in alphabetical order of definition
   name) and the **node types second** (`Type.toNodeTypes nodes`).
2. `variableToCanType` writes the name it picks **back into the union-find**
   (`FlexVar (Just name)`), so a variable that two definitions share is named
   once, by whichever pass reached it first.
3. `toAnnotation` uses a fresh `NameState` per definition, so every annotated
   definition numbers its own variables from `a`; `toNodeTypes` uses **one
   shared `NameState` for the whole module**, walking `Map Can.NodeId Type` in
   ascending node-id order, and `getFreshVarName` hands out `a`, `b`, `c`, …
   from a counter as it goes.

Every part of that is deterministic, and part 3's comment explains why the state
is shared: a lambda's binder type and its body's occurrence of the same variable
have to come out with the same name. But the *result* is that a Core `TVar`'s
name is a function of the node numbering, of the alphabetical order of the
enclosing module's definitions, and of the order the two zonking passes run in.
A second frontend reproduces that by doing all three the same way, and nothing
tells it to.

Two things make this less alarming than it sounds. `Canonicalize.NodeId` already
fixes the numbering in one function, on purpose, and says so. And L2's
elaborator — `ETyLam`/`ETyApp` with quantified binder types — is going to
rewrite how Core names type variables anyway, at which point the rule is worth
writing down once rather than twice. **Obligation, not a finding:** whichever
form survives L2, the naming scheme goes in `core.md` next to C6, because it is
as much a part of the output as the traversal order is.

## T4 · "Alphabetical" means codepoint order, and Gren will not give it for free

Core sorts a record's fields by field name — `Core/Lower/Type.hs` for the type,
`Core/Lower/Expression.hs` for the literal — and `docs/classes.md` §2.2 says why
that is the only deterministic choice for a structural record. The audit's
question is what "by field name" means when the two frontends disagree about it.

The Haskell frontend sorts by `Data.Utf8`'s `Ord`, which compares the UTF-8
encodings byte by byte. UTF-8 byte order **is** codepoint order — that is a
design property of the encoding — so the Haskell frontend gives codepoint order
for free, which is also what D8 specifies for `String` and what `core.md` C13's
`str_ cmp` specifies for the primitive.

Stock Gren does not. `_Utils_cmp` compares strings with JavaScript `<`, which
orders UTF-16 code units, and a lead surrogate (0xD800–0xDBFF) sorts below
everything in U+E000–U+FFFF. So a frontend written in Gren that reached for the
obvious `Dict String` would emit those fields in a different order — not for exotic
input, but for any field name containing an astral letter, which
`Parse/Variable.hs` accepts: it admits any multi-byte UTF-8 sequence whose
codepoint is a letter, four-byte sequences included.

Demonstrated both ways. `harness/core-golden/probe/record-field-order` has a
record whose fields are U+FF41 FULLWIDTH LATIN SMALL LETTER A and U+1D41A
MATHEMATICAL BOLD SMALL A; the golden shows U+FF41 first, which is codepoint
order. And in stock Gren, `compare "\u{FF41}" "\u{1D41A}"` answers `GT`, and a
`Dict` with both keys iterates U+1D41A first — the opposite order, from the same
two names.

That second half is a `core` bug rather than a frontend one, so it left the
audit and became `corpus/accept/string-compare-codepoint-order` and
`docs/upstream/core-string-compare-is-utf16-order.md`, which is also the corpus
entry `DESIGN.md` §3.2 asked for and had never had. What stays here is the
obligation it leaves behind: **the Gren frontend may not use `Dict String` or
`Array.sort` for anything whose order reaches Core** until `compare` is
codepoint-ordered, and after that it may, which is one more reason M1b's D8 work
is upstream of the self-hosted frontend rather than beside it.

**That obligation is discharged, 2026-09-12** (D8 step 2, `m1b-str.md` §T14).
`Ord String` in the fork's `core` is `Gren.Kernel.String.compare` and that is
codepoint order, so a frontend written in Gren may use `Dict String` and
`Array.sort` for field names and will agree with the Haskell one. It is
discharged for the fork alone — `compare` at a `String` under stock is still
`<`, which is why `core#143` stays open and why
`corpus/accept/string-compare-codepoint-order` still names `stock-gren` — and
that is the right shape, because a Gren frontend is built by the fork in any
case.

## T5 · What the earlier evidence was worth, and what replaced it

The lowering commit's evidence was "two runs from separate cold caches produce
byte-identical dumps." That was measured with the fork's dev build, and the dev
build is **not `-threaded`**: `gren.cabal` puts `-threaded
"-with-rtsopts=-N"` only in the release branch of the `dev` flag. The compiler
forks a green thread per module either way, but on a single-capability RTS the
interleaving is far more repeatable than under real parallelism. So the evidence
was real and much weaker than it looked.

Now measured, over the nine corpus accept cases, three probes and the 46
dependency modules of `gren-lang/core`, `node` and `url` — every module's Core
compared byte for byte:

| build | RTS | result |
|---|---|---|
| dev (`-O0`, not threaded) | one capability | the goldens |
| release (`-O2 -threaded`) | `-N` = 16 capabilities | identical, ×4 runs |
| release (`-O2 -threaded`) | `GHCRTS=-N1` | identical |

Three schedulings, two optimization levels, two binaries, same bytes. Together
with T1 — no unordered container, no clock, no hash — that is a property rather
than a coincidence, which is what §L9 asked for.

Two smaller results fell out of the same runs. Core output does not depend on
where the project sits: `_moduleFiles` names modules rather than paths (§L1), so
compiling the same sources in two different directories gives identical bytes,
which the golden tool checks on every item by using two workspaces. And the
release build compiles clean under `-Werror`, which the dev build does not check.

## T6 · The inventory

Every `Map`/`Set` traversal on the path from source to Core bytes. Keys are
`Data.Name` or `A.Located Data.Name` unless noted; `A.Located`'s `Ord` compares
the value and ignores the region, so a field map is ordered by field name and
not by source position. "Order" is what the traversal produces today.

| site | what | order | specified? |
|---|---|---|---|
| `Core/Lower/Module.hs:55` | datatypes (`_unions`) | `toAscList` — name | yes, C6 |
| `Core/Lower/Module.hs:111` | binops, under `exposing (..)` | `elems` — symbol | implicit |
| `Core/Lower/Module.hs:118` | exports (`Export` entries) | `toAscList` — name | yes, C6 |
| `Core/Lower/Module.hs:131` | unlowered ports, dump comment only | `keys` — name | n/a |
| `Core/Lower/Expression.hs:191,194` | record literal and update fields | `toAscList` — name | yes, C2 |
| `Core/Lower/Type.hs:58` | record type fields | `toAscList` — name | yes, C2 |
| `Core/Lower/Type.hs:72` | `TForall` quantifiers (`freeVars`) | `keys` — name | implicit |
| `Core/Pretty.hs:58` | the file table | `toList` — `FileId`, numeric | n/a (one entry) |
| `Canonicalize/NodeId.hs:214` | node numbering through a field map | `traverseWithKey` — name | yes, C6 |
| `Canonicalize/Module.hs:142,162` | SCC edge lists (`freeLocals`) | `keys` — name | yes, C14 |
| `Canonicalize/Module.hs:169` | direct-dependency edges | `foldrWithKey` — name | yes, C14 |
| `Canonicalize/Expression.hs:293,309,329` | SCC edge lists for `let` | `keys` — name | yes, C14 |
| `Type/Solve.hs:41` | annotation zonking | `traverse` over `env` — name | **T3** |
| `Type/Type.hs:268` | node-type zonking | `traverse` — node id | **T3** |
| `Type/Type.hs:267,281,589` | collecting user type-variable names | `elems` — name / node id | **T3** |
| `Type/Constrain/Module.hs:63,69,75` | rigid variables for an annotation | `traverseWithKey` — name | **T3** |
| `Type/Constrain/Expression.hs:390,410,420,483,566` | record fields and rigids in constraints | `traverseWithKey`, `foldr` — name | **T3** |
| `Type/Solve.hs:467` | flex variables into a rank's pool | `traverseWithKey` — name | **T3** |

Not on the path, and checked to be sure: `Type/Error.hs`, `Reporting/*` and
`Canonicalize/Environment*` order error messages and suggestions;
`Canonicalize/Environment/Dups.hs` orders duplicate reports;
`Canonicalize/Environment/Local.hs:155-179` orders unused-variable warnings;
`AST/Canonical.hs:248`'s `fieldsToList` sorts by the `Word16` source-order index
and is used only by type rendering and `gren docs`, never by the lowering — the
lowering drops that index on purpose (`Core/Lower/Type.hs`). `Optimize/*` and
`Nitpick/*` use `Data.Set`, and neither reaches Core.

The three rows marked "implicit" are `Map.keys`/`Map.elems` where the neighbouring
code says `toAscList` and means the same thing. They are not defects — the order
is identical — but C6 asked for traversals that say their order out loud, and
these do not. Left alone deliberately: changing them is churn with no behaviour
attached, and the golden test now catches anything that would make them differ.

## T7 · The golden test

`harness/core-golden.py`. What it holds and why is in its docstring; what it is
*for* is that everything above stops being a claim and becomes a diff.

    ./harness/core-golden.py            # check
    ./harness/core-golden.py --update   # re-record

It pins the Core of every corpus accept case and of three probes written for
this audit, holds the 46 dependency modules as digests rather than as two
megabytes of checked-in text, compiles every item twice in two separate
workspaces and fails if the two disagree, and fails if the dependency Core is
not identical across items. The goldens are **recordings**, the second exception
to D68 after a reject case's error text, and for the same reason: Core's printed
form is not specified anywhere, so an authored expectation would be a fiction.

When the Gren frontend exists, C10's gate is this tool with a different
`--geng-bin` (`--gren-bin` until D174).

## T8 · Obligations

- [x] The audit itself: every `Map`/`Set` traversal that can reach Core,
      inventoried with its order (§T6).
- [x] Byte-determinism as a property rather than a coincidence — no unordered
      container, no hash, no clock (§T1), checked under three RTS schedulings and
      two optimization levels (§T5).
- [x] A golden test over the corpus, plus probes for the orders no corpus case
      distinguishes (§T7).
- [x] **Decide the definition order** (§T2): least-name-first topological order,
      taken as `core.md` C14 (D79) and implemented in `Core.Order`, which the
      lowering and the linker both call.
- [ ] Write down the type-variable naming scheme (§T3), once L2's elaborator has
      settled what it is.
- [ ] The Gren frontend keeps away from `Dict String` and `Array.sort` for
      anything whose order reaches Core until `core`'s `compare` is codepoint
      order (§T4).
