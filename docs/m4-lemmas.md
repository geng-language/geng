# M4 · Lemmas: what Geng's refinements already say, and a hole

A survey, 2026-12-23, on Beelink1, the Windows machine. Gilbert asked what
Dafny's lemmas and proofs (`requires`, `ensures`, `lemma`, an invariant every
operation keeps) would look like in Geng, what a Geng programmer would want
to prove, and to try it. It starts where `m4-refine-next.md` §RX8.4 and
§RX8.5 left `@lemma`, `@reflect` and `@trusted`: proposed, never built.
Decisions are Dbee1 to Dbee29. Section numbers are `LM`. Built since: the
termination check (§LM10, §LM12), `@trusted` (§LM13), loop inference made
to agree with the final walk (§LM14), `Set`'s and `Dict`'s contracts
(§LM15), and three faults in how a refusal is shown (§LM16). §LM17 measures
what `@lemma` would add and proposes it with `@reflect`; §LM18 asks.
§LM19 builds the first part of the answer: a measure of an `Int` that calls
itself, and lemmas about it proved by induction. §LM20 builds `@lemma`
itself, with its answer written `({} where P)`. §LM21 writes the standard
library's first axioms. §LM22 shows a measure's arithmetic at the call
that owes it. §LM23 lets a measure of a custom type call
itself. §LM24 lets a measure take several arguments. §LM25 multiplies a product
of sums out, so that Gauss's formula is proved by induction. §LM26 writes
the axiom that an empty container has no member. §LM27 finds the order
laws hold of every instance a program can use. §LM28 lets a measure's
arm be an `if`. §LM29 lets another module's measure take several arguments. §LM30 reads a
known `Int` beside a written list to the end. §LM31 names a measure's body
by the call that unfolds it. §LM32 leaves out the arms a written value
cannot take. §LM33 shows a pattern's part by the name the pattern gives it. §LM34 shows
a constructor the program wrote as it wrote it, and §LM35 `onError`'s
callback's answer by its place. §LM36 shows one value once,
§LM37 multiplies out products of three and four values, §LM38 records
the simulation gate's JS builds again, §LM39 finds the least value a
product of one value wraps at, §LM40 records the BEAM and native builds
with devbox's toolchain in WSL, §LM41 puts a call's spaced argument in
parentheses, §LM42 proves a fold's invariant by induction over its
turns, §LM43 lets a measure fold an array, §LM44 plans facts about
what an array holds, §LM45 has the solver learn from a failed branch,
§LM46 joins two `Bytes` in a predicate, §LM47 lets a definition give
its questions more tests, `@proofBudget(n)`, §LM48 reads the length
of a sequence a predicate makes, `Bytes.length (runText runs)`, §LM49
proves a count kept beside a fold to be the measure of what it has
visited, §LM50 reads a measure's answer as an integer, exactly, held to
no `Int` range, §LM51 has code's call of a measure owe that its answer
stays within `Int`, a count's held at least 0, and §LM52 has a recursive
measure's body owe what it looks at, or code's call of it is not its value.
§LM53 keeps a branch's sum's range in that branch, §LM54 knows a measure
that adds up sizes is at least 0, and §LM55 has `Bytes` promise its lengths.
§LM56 looks for false proofs with random programs over data.
§LM58 breaks `core`'s proved functions and runs what the checker still proves.
§LM57 calls what is taken without proof: `core`'s promises, and what the
checker knows of each integer type and each container.
§LM59 gives §LM56's programs sets, `BigInt`, `Int64`, recursion and functions
as arguments.

## LM1 · The answer

**A lemma can already be written in Geng, with no new syntax: a function
answering `{}` whose result refinement is a fact about its arguments,
`(r : {} where 0 < b)`. The checker proves its body, and the fact holds after
every call of it (§LM3). What today's lemmas cannot do is prove more than
the checker proves without them: a predicate is linear arithmetic over
arguments and measures, which the solver decides alone, so a lemma only
names a fact. The power Dafny's lemmas have comes from `@reflect`, a
function's definition in the logic, with recursion as induction.**

**And the probes found a hole in what is built (§LM4). Two functions that
call each other forever can promise any fact: a checked build accepts the
promise, the call that would never answer is pure and unused, so the
backend drops it, and the code after it runs unproved. `Array.getProven
1000000` of a three-element array builds, runs and prints `0` on node.** A
self-recursive "lemma" is caught when the checker reads it as a loop and
infers an invariant to ask at its call, but not for every predicate.
Soundness needs termination for any recursion whose result refinement is
trusted at its calls; it is the first thing `@lemma` would need anyway.

## LM2 · The toolchain on Beelink1

Geng builds only on Linux. Beelink1 has a WSL2 Ubuntu 22.04 (16 cores, 14 GB),
with no compiler, no `make`, no Nix, and `sudo` needing a password, so
`devbox` was out. Built without root, all in the WSL user's home:

- a clone of this checkout in `~/prj/geng`, on `proofs`, since the
  compiler is slow on `/mnt/c`;
- micromamba's conda-forge environment `~/geng-env`: `gcc`, `gxx`, `make`,
  GMP, libffi, ncurses, zlib and Node.js 22;
- GHC 9.10.3 and cabal 3.12.1.0 from ghcup, the versions
  `compiler/devbox.json` pins.

One thing stood in the way. GHC's loader, which Template Haskell runs in
the compiler, asks `gcc -print-file-name=libc.so` and opens the libraries
the answer's linker script names. conda's sysroot script names
`/lib64/libc.so.6`, meant inside the sysroot, and Ubuntu has no such file:
every module with a splice failed with `/lib64/libc.so.6: cannot open
shared object file`. A `gcc` wrapper that passes `-B` a directory of two
linker scripts naming Ubuntu's own `libc.so.6` and `libm.so.6`, named in
GHC's `settings` as its C compiler, fixed it. `build_bin.sh` and
`build_front_end.sh` then built both halves, the second bundle agreeing
byte for byte with the first. Erlang, clang and Z3 are not installed, so
the BEAM and native targets and the gates that need them do not run here.

## LM3 · The probes

Each probe is an application of one module built as `harness/refine.py`
builds a `corpus/refine` case, its report read; `hole-checked` and
`hole-mutual` were built as a user's `geng make` is, refinements enforced,
into a program node ran.

| probe | what it holds | the checker |
|---|---|---|
| `unit-form` | `honest : (a : Int where 0 <= a) -> (b : Int where a < b) -> (r : {} where 0 < b)`, body `{}`, then `needsPositive b` after `proof = honest a b` | body proved, the call's facts asked and proved, the fact holds after it |
| | `wrong : (a : Int) -> (r : {} where 0 < a)`, body `{}` | refuted, with `a = 0` |
| | `claim : (n : Int) -> (r : {} where 0 < n)`, `claim n = claim n`, then `needsPositive x` of an `x` nothing is known of | **proved**: the body, and the use |
| `int-form`, `bool-form` | the same, the result `(r : Int where r == 0 && P)` and `(r : Bool where r && P)` | the same reports: the form of the result does not matter, `{}` is the plainest |
| `hole-run` | `claimInRange : (n : Int) -> (r : {} where 0 <= n && n < 3)`, `claimInRange n = claimInRange n`, then `Array.getProven x [ 10, 20, 30 ]` | the body proved, an invariant `0 <= n && n <= 2` inferred, and the call refuted with `x = -1` and `x = 3`: caught |
| `hole-checked` | the same under `(\u -> u) (claimApplied n)` | caught the same way |
| | `claimPing n = claimPong n`, `claimPong n = claimPing n`, then the read | **proved** (§LM4) |
| `docs-model` | the walkthrough's rules over `{ owner : String, readers : Set String }`: `create` answers no readers, `share` a reader, `revoke` not one | `create` proved; `share`, `revoke` and "revoke removes at most one" refuted: `Set.set` and `Set.remove` say nothing of `member` or `count` |

`docs-model` holds readers inside their document, so deleting a document
(`Dict.remove`) takes its readers with it, and the walkthrough's bug, a
reader left behind for a document made again under the same name, cannot be
written: the invariant Dafny needed is a type here (§RX4's "type" rows).

`hole-run`'s library build showed what the backend does with a lemma's
call: `readAt` is

```js
var $app$$Main$readAt = function(x) {
	var $n0 = [ 10, 20, 30 ];
	return _Arr_get($n0, x);
};
```

`proof = claimInRange x` is gone, and `claimInRange` is not emitted at all.
Dropping a pure binding nothing reads is right for Geng's code; it is what
makes a lemma's erasure free, and why an unsound lemma reads where it should
have hung.

## LM4 · The hole

```geng
claimPing : (n : Int) -> (r : {} where 0 <= n && n < 3)
claimPing n =
    claimPong n


claimPong : (n : Int) -> (r : {} where 0 <= n && n < 3)
claimPong n =
    claimPing n


readMutual : Int -> Int
readMutual x =
    let
        proof =
            claimPing x
    in
    Array.getProven x [ 10, 20, 30 ]


main : Task Never {}
main =
    Console.write ("mutual: " ++ String.fromInt (readMutual 1000000) ++ "\n")
```

`geng make Main --output=app` builds it with every refinement checked, and
`node app` prints `mutual: 0` and exits 0. The report:

```
Main.claimPing 14:5 the result of claimPing "0 <= n && n < 3": proved
Main.claimPong 19:5 the result of claimPong "0 <= n && n < 3": proved
Main.readMutual 28:5 getProven's i "0 <= i && i < Array.length array": proved
```

Three things meet:

1. **A call's result refinement is trusted at the call**, which is how the
   checker is modular, and inside a function's own body too, so each of
   `claimPing` and `claimPong` is proved by the other's promise.
2. **Nothing checks that a function answers.** `internal/refine` has no
   termination check (§RX5 item 8). A self-recursive function is read as a
   loop, and its inferred invariant asked at its first call, which is what
   caught `hole-run`, but `unit-form`'s `claim`, `0 < n`, had no invariant
   asked at its call, and two functions calling each other are not read as
   a loop at all.
3. **The backend drops a pure binding nothing reads**, so the call that
   would never have answered is not made.

Before erasure a function that never answers was harmless: the program hung
before it reached the read, and a refinement holds of what is reached. The
first two are what any proof system must hold together; Dafny, Liquid
Haskell and Lean all refuse a lemma they cannot show terminates. Not checked:
whether `getProven` reads past the end the same way on the BEAM and native
targets (no Erlang or C compiler here), and whether a real program has ever
written such a pair. It needs a refined result on a recursion that does not
answer, which an ordinary program does not mean to write; the probe is the
smallest that shows it.

## LM5 · What a lemma looks like in Geng

Dafny's words, against what Geng has:

| Dafny | Geng | |
|---|---|---|
| `requires` / `ensures` | `(i : Int where 0 <= i && i < Array.length a)` on an argument or the result | built (D814) |
| an invariant every operation keeps (`Valid`) | a refined record alias, asked wherever one is built | built |
| a predicate a spec calls | `@measure`: one argument, not recursive, answering `Int` or `Bool` | built |
| `lemma` with `{ }` | a function answering `(r : {} where P)` | works today (§LM3), sound only once §LM4 is closed |
| `assume`, an axiom | `@lemma @trusted` (§RX8.5) | proposed |
| a function in the logic, recursion as induction | `@reflect` and `@lemma` (§RX8.4) | proposed |

Two forms worth settling. `(r : {} where P)` names a result nothing reads:
`{}` has nothing to say of itself, though the checker accepts the name
(`UNUSED NAME` refuses an argument's name nothing reads, as `docs-model`'s
first build showed, but not this). `-> ({} where P)`, with no name, would
say what it is.
And a lemma's use is a `let` binding nothing reads, `proof = lemma a b`;
it reads as a value, where it is a step of a proof.

With `@reflect`, the walkthrough's `RevokeWorks`:

```geng
@reflect
mayRead : String -> String -> Docs -> Bool
mayRead user name docs =
    when Dict.get name docs is
        Just doc ->
            doc.owner == user || Set.member user doc.readers

        Nothing ->
            False


@lemma
revokeWorks :
    (caller : String)
    -> (user : String where user /= caller)
    -> (name : String)
    -> (docs : Docs where ownedBy caller name docs)
    -> ({} where not (mayRead user name (revoke caller user name docs)))
revokeWorks _ _ _ _ =
    {}
```

and an inductive proof, each recursive call the hypothesis:

```geng
@lemma
simplifyKeepsMeaning : (e : Expr) -> ({} where eval (simplify e) == eval e)
simplifyKeepsMeaning e =
    when e is
        Num _ ->
            {}

        Add a b ->
            let
                left =
                    simplifyKeepsMeaning a

                right =
                    simplifyKeepsMeaning b
            in
            {}

        Mul a b ->
            let
                left =
                    simplifyKeepsMeaning a

                right =
                    simplifyKeepsMeaning b
            in
            {}
```

`Int` is 32 bits and wraps, so a reflected `eval` means wrapping arithmetic:
`0 + x == x` and `1 * x == x` hold there, `x + 1 > x` does not, and the
bit-blaster already reads the program's arithmetic that way. The
recursion's ending is the termination check §LM4 needs: structural, on a
pattern's parts, is the smallest.

What a Geng programmer would prove, from this tree's own code, roughly
cheapest first: puritty's grid arithmetic (§RX5 item 1, trusted lemmas);
an application's `update` keeping its `Model`'s rules (built), and what a
message does to it, as the Story Point Saloon's server's TLA+ model
(§MK21) states; `decode (encode x) == Just x` for JSON, protobuf, UTF-8 and
the Core wire format, which the `wire` gate tests against a second codec;
`Dict`'s balance and `member` after `set`, which need recursive measures; a
class instance's laws (`Ord` a total order, `Monoid` associative), each
instance owing its lemmas; the formatter's `fmt (fmt x) == fmt x`, which
the `fmt` gate tests on the corpus.

## LM6 · What it suggests

For Gilbert to decide; nothing is taken.

1. **Close §LM4 first**, apart from any lemma: a function in a recursive
   group whose result carries a refinement either shows it ends, by a
   structural argument or a decreasing `Nat`, or its result is not trusted
   at the calls inside its own group. The second is smaller; how many of
   the corpus's and puritty's recursions it would refuse, where a loop's
   inferred invariant does not already carry the fact, is not measured.
2. **`Set.set`, `Set.remove`, `Dict.set` and `Dict.remove` say what they do
   to `member` and `count`**, as `Array.pushLast` says what it does to
   `length`. `docs-model`'s three refusals become proofs, and it is §RX8.2's
   T2 for the cost of contracts in `core`.
3. **`@lemma` and `@lemma @trusted`** (§RX8.5), with termination from item
   1, and `-> ({} where P)` with no name.
4. **`@reflect`** (§RX8.4) after them, a function's definition unfolded at
   its calls in the logic, measured on `simplifyKeepsMeaning` and one round
   trip.

## LM7 · Questions for Gilbert

1. Close §LM4 by not trusting a refined result inside its own recursive
   group (smaller), or by a termination check (what `@lemma` needs
   anyway)? Leaning: the first now, the second with `@lemma`.
2. §LM4 is in what 0.1 shipped as well as in `proofs`, if 0.1's checker
   trusts results as this one does (not checked). Fix it on `main` and
   `0.1_fixes` rather than here? Leaning: yes; it is in `open-items.md`
   meanwhile.
3. `Set` and `Dict` contracts (§LM6 item 2) before `@lemma`? Leaning: yes,
   they are small and the walkthrough's example needs them.

*Answered 2026-12-23 (Gilbert): 1, the termination check, not the smaller
fix (Dbee4); 2, no, all of it stays on `proofs` (Dbee2); 3, yes (Dbee3).*

- **Dbee2 · Everything this work finds is fixed on `proofs`**, §LM4
  included; Gilbert ports fixes to `main` and `0.1_fixes` later, himself.
- **Dbee3 · `Set` and `Dict` say what `set` and `remove` do to `member` and
  `count` before `@lemma` is built.**
- **Dbee4 · §LM4 is closed by a termination check**, built as `@lemma`
  will need it, and not first by refusing to trust a refined result inside
  its recursive group.

## LM8 · The plan, and what it asks first

**Where the hole is, exactly.** A result refinement that speaks only of the
result, `(r : Int where r < 3)`, is used only by using `r`, and a strict
program that uses `r` makes the call, so a recursion that never answers
hangs before anything unproved runs. What flows without the call is a fact
about something else: an argument, `(r : {} where 0 <= n)`, as §LM4's, or
another value the predicate names. So the obligation is not "every function
ends": it is that **a recursive call at which the checker assumes the
callee's result refinement must be shown to bring the recursion closer to
its end.** A recursion whose functions carry no result refinement owes
nothing, and neither does a call out of its group.

**The steps, each measured before the next:**

1. **A report, not yet a refusal** (built, §LM10, with what it leaves out
   of this). The checker finds each recursive group
   in Core (top-level and `let` functions, a strongly connected component
   of the calls) and, at each call inside its own group where it assumes a
   result refinement, writes a report line saying what decreases there:
   - *structural*: an argument is a part of the matched value, a
     constructor's field or a member of an array field
     (`Array.member x node.children`, which callbacks are already handed);
   - *ranked*: an `Int`, or a linear sum of them such as `n - i`, that the
     path to the call bounds below and the call makes smaller, which is
     the Omega test's question; `Array.length` and `String.count` of an
     argument the same way;
   - *none found*, with the call.
   Run over `core` (`GENG_REFINE_CORE`), every `std` and `internal`
   package, the front end and the corpus, and counted.
2. **Refuse what step 1 cannot show**, with an error naming the call and
   what was tried, once the counts say how much of `std` that is and what
   it needs.
3. **`@trusted`**, as `@measure` and `@candidate` are carried (attribute,
   canonicalization, Core's list, the wire format, both parsers): a
   signature whose refinements are assumed and not proved, listed in the
   report as trusted. Built: §LM13.
4. **`Set` and `Dict` contracts** (Dbee3), trusted, and `docs-model`
   re-run. `Set.set`'s, as a result refinement today's predicates can
   already write:
   ```geng
   set : (x : a) -> (s : Set a) -> (r : Set a where Set.member x r && (Set.member x s && Set.count r == Set.count s || not (Set.member x s) && Set.count r == Set.count s + 1))
   ```
   Built: §LM15, with the mixed `&&` and `||` in parentheses.
5. Then `@lemma`, on top of 1 to 3. Measured and proposed with `@reflect`:
   §LM17, §LM18.

## LM9 · Questions for Gilbert

1. **The obligation as §LM8 states it**: only at a recursive call where a
   result refinement is assumed, not every function total as in Dafny?
   Leaning: yes. Pure code with no refined results is untouched, and a
   lemma always falls inside it.
2. **What decreases is found, not written**, for now: structural and
   ranked as §LM8 step 1 lists, with a written form (a `decreases` clause
   or attribute) designed only if step 1's counts show calls neither
   reaches? Leaning: yes.
3. **A function that loops on purpose** (a parser's or a server's loop)
   and carries a result refinement its recursion relies on: refused until
   the refinement is dropped, or marked as one that does not end, under
   which its result is not trusted inside its group? Leaning: decide on
   step 1's counts.
4. **Who may write `@trusted`**: only the standard packages until
   `@lemma` comes, then anyone, each listed by `geng report proofs` and
   `geng checks`? Leaning: yes.

*Answered 2026-12-23 (Gilbert): all four as leaned.*

- **Dbee5 · A recursive call owes a decrease only where the checker assumes
  a result refinement** of a function of its own group; not every function
  must end.
- **Dbee6 · What decreases is found, not written**: structural and ranked,
  as §LM8 step 1 lists; a written form waits for calls neither reaches.
- **Dbee7 · A function that loops on purpose** and relies on its own
  result refinement waits for step 1's counts.
- **Dbee8 · `@trusted` is the standard packages' only** until `@lemma`,
  then anyone's, each listed by `geng report proofs` and `geng checks`.

## LM10 · The termination report, built (step 1)

`GENG_REFINE_RECURSION` has the checker write a line at each call inside a
recursive group where it assumes a result refinement of the group (Dbee5):
`the recursion through f ends`, proved with what goes down there, or
undecided with the way round on which nothing does. It refuses nothing, and
with the variable unset the checker's goals are the same as before.
`make` and `geng checks` read it; `harness/refine.py` sets it for a case
with a `recursion` file.

**What it does** (`internal/refine` `Check/Recursion.geng`):

- **Groups.** The strongly connected components of the calls among a
  module's top-level functions (a module cannot call into one that calls
  back). A group is followed when a function of it refines its result, and
  then every function of it is walked, signature or not, its parameters
  bound so that its calls can be compared with them.
- **Quantities**, read off each function's parameter types (Dbee6): an
  `Int`; a container's measure (`Array.length a`); the size of a container,
  record or custom value; and, for up to eight `Int` parameters, the
  difference of each two (`n - i`). Differences are compared only at a call
  of the function itself.
- **Arcs.** At each call the walk asks, under the facts there, for each
  caller's quantity `a` and callee's `b`: `0 <= a && b < a` (strict) or
  `b <= a` (weak), with the solver, quietly, and with every sum the question
  reaches held inside its type, as an arithmetic goal's is. A size goes down
  from a value to any part of it: a part's key is its whole's and the path
  to it (`v3.Node.0`, `v3.left`), and every value is finite.
- **Size-change closure** (Lee, Jones and Ben-Amram): the group's graphs
  composed until no new one comes, at most 4,000; the recursion ends when
  each graph from a function to itself that is its own square has a strict
  arc from a quantity to itself.
- **Unseen calls.** A function of the group used as a value, not called
  with all its arguments, is a call with no arcs, and its line names it.
  A call written with `|>` or `<|` is the call it is.

**What step 1 planned and this does not do yet:** a `let` function's own
recursion is not followed (a call inside one to a top-level function of
the group is, compared with the top-level function's parameters); a member
of an array field handed to a callback (`Array.map f node.children`) is not
a part; and a bound written as a number (`i < 1000`) is not a quantity, so
`bounded` in the case is undecided though it ends.

**Measured** (2026-12-23, Beelink1's WSL):

| where | functions refining their result that recurse | lines | proved | undecided |
|---|---|---|---|---|
| `core` (`GENG_REFINE_CORE`) | 11 groups | 14 | 13 | 1 |
| the other 17 `any` and `node` packages, 79 modules (`GENG_REFINE_EVERY_MODULE`) | 0 | 0 | | |
| `internal`, the front end | 0 | 0 | | |
| `corpus/refine`, its 137 cases | 0 (besides `core`) | 0 | | |

Every `std` function outside `core` whose signature refines its result was
read by a scan as well: none names itself, and the front end refines no
result. `core`'s 13 are its loops: `mapHelp`, `keepIfHelp` and the other
index loops by `len - index`, `reverseHelp` by `index`, the merge sort's
`sortPasses`, `mergePass` and `mergeRuns` by `len - width`, `len - lo` and
`hi - out` (its four calls), and `Bytes`'s `continuations` by
`count - taken`. The two last needed the cap on differences at six `Int`
parameters, not four. It is eight since `m4-self-host.md` §SH93, for puritty's
`decodeRun`, which has seven integers. The one undecided is `String.splitHelp`, which goes
on from `Offset (found + sepEnd)`, where `found` is
`primFind string sep start`. It ends because three things hold that nothing
states: `primFind` answers at least `start` or below 0; `sepEnd`, which is
`primEnd sep`, is at least 1, since `split` takes the empty separator
another way; and so `primEnd string - start` goes down, which is not one of
`splitHelp`'s quantities, `start` being inside an `Offset` and the end a
primitive's answer. A `core` build with the report took
7.8 s against 7.0 s without, one run each.

`corpus/refine/termination` is the report's case: an `Int` held at least 0,
`n - i`, a tree's parts, an array that shortens and two functions calling
each other, proved; §LM4's pair, a loop through `|>`, a count with no
bound, a bound written as a number and a function handed as a value,
undecided. `core`'s case has a `recursion` file too, so its 14 lines are
held. §LM4's `hole-mutual` probe is undecided at both calls.

**For Dbee7's question**, what the counts say: no standard package has a
function that loops on purpose and refines its result. The one line step 2
would refuse is `splitHelp`, and it needs a fact about `primFind`, not a
way to mark a loop.

## LM11 · Questions for Gilbert

1. **Step 2 now**: refuse an undecided termination line, as an error naming
   the call and what was compared, since `core` has one and the rest of the
   tree none? `splitHelp` would first need the three facts §LM10
   names: `primFind`'s result refined (`r < 0 || start <= r`, trusted as
   `@prim`s are), `sepEnd` refined at least 1, and its loop counting
   `start` up to the string's end as an `Int`. Leaning: yes, with
   `splitHelp` rewritten that way in the same step.
2. **`let` functions' own recursion** before step 2, or after? A `let`
   function with a refined result inside a top-level one is as unsound as
   §LM4's pair. Leaning: before, since step 2 should not refuse less than
   it means to.
3. **The written form** (Dbee6) for a bound that is a number, as `bounded`'s
   `1000 - i`: add constants of the function's own comparisons as
   quantities (`1000 - i` from `i < 1000`), or wait for a call the corpus
   needs it for? Leaning: wait; none does yet.

*Answered 2026-12-23 (Gilbert): all three as leaned; question 3 is to be
looked into later.*

- **Dbee9 · Step 2 refuses an undecided termination line**, with
  `primFind`'s result refined and `splitHelp` rewritten to show it ends in
  the same step.
- **Dbee10 · A `let` function's own recursion is followed before step 2
  refuses anything**, so that step 2 refuses all it means to.
- **Dbee11 · A bound written as a number waits**: no call in the tree needs
  it yet; it is an open question to come back to, not a no.

## LM12 · Step 2: the termination check refuses (Dbee9, Dbee10)

The termination report is no longer asked for: every checked build follows
each recursive group a result refinement of which is assumed inside it, and
a call the report cannot show ends is refused, `RECURSION MAY NOT END`, with
the reason and what would show it. `GENG_REFINE_RECURSION` is gone, and so is
the `recursion` file of a corpus case. What changed since §LM10:

- **`let` groups are followed** (Dbee10). The strongly connected components
  of each `let`'s functions are groups of their own, keyed by binder
  (`l:name@file:span`), followed when one function of the group has a
  signature that refines its result. Every top-level function with such a
  group in it is walked. The walk keeps the followed functions it is inside,
  the innermost last, and the `let` ones in scope by name; a call's caller is
  the innermost of those in the callee's group, so a `let` function's call of
  the top-level function it is in is compared with that function's
  parameters, as it was.
- **A call inside a function value has no arcs.** §LM10 compared a call in a
  lambda with the parameters of the function the lambda is written in. That
  holds only while that function has not answered, and a closure may be
  called later from anywhere, so size-change on the first-order call graph
  is not known to be sound for it. Before the walk, each followed function's
  body is read for its own group's functions: one used as a value, as before,
  and now one called inside a lambda, or inside a `let` function used as a
  value anywhere it is in scope, is a call with no arcs. A `let` function
  only ever called, and a join point, run while the function they are in has
  not answered. `count`'s `Array.map (\k -> count k) kids` in the corpus case
  is refused for this, though it ends; none of `core`'s 14 calls was in one.
- **Captured values are quantities of a `let` group** (Dbee12): an `Int` or
  a container with a measure that the group's functions read from outside
  the `let`, taken where the `let` is walked, the same on both sides of every
  call inside the group, since its functions are one closure. And a
  container's measure less an `Int` is a quantity, `Array.length items - at`,
  for top-level functions too. Four `let` loops of `std/toml`'s `Toml.Edit`
  count an index up to `Array.length` of an array they capture, and two of
  them were undecided without it.
- **The report names one quantity** that goes down at each call, the first.
- **`String.splitHelp` ends, shown** (Dbee9). `primFind` promises
  `r < 0 || start <= r || String.count sub == 0`, trusted as a `@prim`'s
  refinement is (D847): every backend clamps `start` to the string, finds a
  non-empty needle at or after it, and finds the empty one at the clamped
  offset, which for a `start` past the end is before it (JavaScript's
  `indexOf`, which `geng_prim:str_find` copies, and `geng_prim_str_find` in
  C, read for it). `split` tests `primEnd sep == 0`, which `primEnd`'s
  refinement ties to `String.count sep == 0`, and hands `splitHelp` the
  separator known not empty, its end, the string's end and `start` as `Int`s.
  `splitHelp` also stops at a `start` past the end and at a match that would
  end past it, two tests that never hold for what `split` gives: the first
  shows `end - start` at least 0, the second keeps `found + sepEnd` inside
  `Int`, since no contract says a match ends inside the string. Its line is
  `end - start goes down`. On JavaScript and the BEAM `split` is the host's;
  natively the body runs, and a probe of ten cases (multi-byte separators,
  a separator longer than the string, one at both ends) printed what
  Python's `str.split` gives.

**Measured** (2026-12-23, Beelink1's WSL):

| where | lines | proved | refused |
|---|---|---|---|
| `core` | 14 | 14 | 0 |
| `std/toml` (`let` loops) | 4 | 4 | 0 |
| the other 16 `any` and `node` packages, 79 modules in all | 0 | | |
| the front end, built checked by `build_front_end.sh` | 0 refused | | |
| `corpus/refine`, 138 cases | `termination`'s 18 lines, 8 proved and 10 refused as written | | |

The refine gate passes 138/138; the `core`, `refine` suites pass, 1060 and
318; `toml`'s passes but for the 8 tests that read `vendor/toml-test`, which
the WSL clone has not got. A build that checks `core` took 7.5 s, twice,
against §LM10's 7.0 s without the report and 7.8 s with it.

**Not run here:** the gates that need the BEAM, clang or a browser, which
the WSL toolchain has not got. The `simulation` gate's recordings
(`harness/simulation/backend/recordings/`) hold `core.String`'s staged Core,
which the `split` rewrite changes, so they must be recorded again on a
machine with devbox's toolchain (`harness/simulation/backend/record.sh` for
each, or `check.sh`'s own run), as must any golden file holding `core`'s
`String`.

- **Dbee12 · A `let` group's captured values are quantities**, and so is a
  container's measure less an `Int`. Claude's, taken while doing Dbee10,
  for Gilbert to see: without it, following `let` groups would have refused
  two of `std/toml`'s loops that end, the most common shape of a `let` loop
  (`go i` up to the length of an array the function was given). A captured
  value is the same at every call inside the group, so it is a constant, as
  a number is; Dbee11's bound written as a number is still open.
  *Accepted 2026-12-23 (Gilbert).*

## LM13 · `@trusted`, built (step 3)

`@trusted` before an annotated value of a standard package has the checker
assume what the annotation promises of the result, without showing it.
Every caller relies on the promise, as it relies on any signature's. It is
the axiom §LM5's table wanted, and Dbee3's `Set` and `Dict` contracts are
its first users, which step 4 writes.

```geng
@trusted
indexOfLargest : (xs : Array Int where 1 <= Array.length xs) -> (r : Int where 0 <= r && r < Array.length xs)
```

**Carried as `@candidate` is** (§WR11):
- **Both parsers.** The Haskell parser has `Decl.Trusted`, and
  `std/compiler` a value's `trusted` flag, with `TrustedNotOnValue`.
- **Canonicalization.** `Src.Module` and the canonical module list the
  trusted values. `Canonicalize/Trusted.hs` holds them to their rules.
- **Core.** Core lists them sorted by name as `Module` field 23 of
  `v7.proto`. It is a pure addition, so the version stays 7, and it is
  printed only when there is one. `core-wire` reads and writes it
  (`TrustedNotABinding`), and `Geng.Core.V7` is regenerated.
- **The `wire` gate.** Its unknown-field row moves from 23 to 24, as it
  moved for each field before.
- **The formatter** lays `@trusted` out as it lays out `@candidate`, with an
  `Attributes/TrustedAttribute` fixture. Its random generator writes
  `@trusted` from a stream of its own, so the other streams are unchanged.

**The rules**, each refused with its own error, in this order:
1. The annotation refines something (`TRUSTED PROMISES NOTHING`).
2. The package is a standard one, its name bare, which the front end
   allows only for a package of the toolchain's `std` or of `GENG_STD`'s
   (`TRUSTED OUTSIDE THE STANDARD LIBRARY`, Dbee8).

The attribute anywhere but before an annotated value is `MISPLACED
ATTRIBUTE`, in both parsers. Unlike a candidate, a trusted value may be
exposed and called, since being relied on is its use. Pointing `GENG_STD`
at a directory of one's own lets one's own package write `@trusted`. That
is the same as editing the toolchain, and no other way in exists.

- **Dbee13 · Only the promise is trusted.** Claude's, for Gilbert to see.
  - **Assumed:** what a trusted function's annotation promises of its
    result, and of the result's elements and payloads. It is never asked:
    its `tail` is none.
  - **Still asked of each caller:** what the function requires of its
    arguments.
  - **Still checked:** its body is walked as any definition's is, with the
    argument refinements as facts. So a read, a call's argument and a sum's
    width inside it are each asked and can refuse.
  - **In the report:** the function has one line, `what f promises of its
    result`, `not checked: it is declared @trusted`, which refuses nothing.
    In the JSON it is `about.kind` `trusted`, with `of`.
  - **Not followed by the termination check:** a trusted function's
    recursion. It is trusted to answer, since a promise relied on by a
    call that never answers is §LM4's hole, and trusting the promise
    already trusts that.
  - **Why the body is still checked:** what a standard package's author
    vouches for is a fact that one function's code cannot show. A read
    the author did not think about is a different question.

**The harness.** A refine case with a `std` directory of its own is built
with a standard library in its work directory. That library holds the
case's packages beside symbolic links to the repository's
(`refine.py`'s `standard_library`). So a case can be a standard package
that writes `@trusted`, as nothing else can.

**Held by:**
- `corpus/refine/trusted`, whose package `trusted-probe` has three trusted
  functions:
  - `indexOfLargest`: a fold the checker does not follow into an index,
    whose promise proves `Main.largest`'s read. `indexOfLargest []` is
    refuted at its argument.
  - `careless`: its body's unbounded read is refuted, inside the trusted
    function.
  - `mc91`: McCarthy's 91 function, whose promise proves `Main.atLeast91`,
    and which has no termination line.
- `corpus/reject/trusted-misplaced`, `trusted-outside-standard` and
  `trusted-promises-nothing`.
- The parser suite's three `@trusted` tests and the formatter's fixture.

**Found on the way.** McCarthy's 91 function without the attribute, built
as an application (`~/proofs-lab/mc91-plain`), is refused, but not by the
termination check. Loop inference reads `mc91` as a loop and infers
`n > 100` for it, which the outer call `mc91 (mc91 (n + 11))` cannot keep:
the inner call's result is known only to be at least 91. Both termination
lines there say `n goes down: proved`, at a call whose argument is
`n + 11`. They are proved under the inferred `n > 100`, which contradicts
the path to them (`n <= 100`), so they hold vacuously. The build is
refused for the invariant, so nothing unsound is let through. But the line
reads as if something went down. §LM14 fixes it.

**Measured** (2026-12-23, Beelink1's WSL):

| gate or suite | result |
|---|---|
| `refine` | 139/139, `trusted` the new case |
| suites | `compiler` 555 (552, and the three `@trusted` tests), `format` 407 (406, and `TrustedAttribute`), `refine` 318, `core` 1060 |
| `wire` | passes: 1359 modules round-trip, the unknown-field row at 24 |
| `proto` | `v7.proto` generates `Geng.Core.V7` exactly |
| `core-golden` | 272 items, after recording again `core.String`'s three hash lines, which §LM12's `split` rewrite moved and step 2 did not record |
| `fmt` | passes, after `geng fmt` on `Check.geng`, `Check/Results.geng` and step 2's `Check/Recursion.geng` |
| `docs` | passes, after `corpus/ast`'s two cases gained `"trusted": false` (four lines) and the help page's example was broken under the width |
| `run`, `-k reject`, `geng-hs` | 164 pass and 7 skip of 173. `extern-erlang-not-found` and `extern-erlang-shadows-otp` fail because they run `erlc`, which the WSL toolchain has not got |
| `cabal test -f dev` | 571 examples, 0 failures |

`geng report proofs TrustedProbe`, run in the probe package, counts `1
checks hold … 1 open 3 trusted`, and gives each promise a `trusted` line
that says it is assumed and not checked. `harness/wire/COVERAGE.txt` and
`SIZES.txt` moved by a few nodes and 837 bytes, which is `split` too.

**Not run here:** the gates that need the BEAM, clang or a browser, and the
`simulation`, `own`, `embed`, `cache`, `scaling`, `oracle`, `quad` and
`resolve` gates. §LM12's simulation recordings still need recording again
on a machine with devbox's toolchain.

## LM14 · An invariant no call establishes, and a call no value reaches

§LM13 found McCarthy's 91 function, unattributed, refused by an invariant
the checker had made up, `n > 100`, and its termination lines saying `n goes
down: proved` at a call of `n + 11`. Gilbert asked for the inference side to
be fixed before step 4. The solver's questions (`GENG_REFINE_QUERIES` on
`~/proofs-lab/mc91-plain`) showed two faults.

**1. A loop nothing calls.** Houdini's method keeps a candidate while every
call from outside the loop establishes it. With no such call, every
candidate is kept. Under the candidate `n > 100`, assumed as the body
starts, the `else` branch that holds both recursive calls is a path no value
takes. So every question the probe asked there held, as did the termination
questions, which had `v1 >= 101` and `not (v1 >= 101)` among their facts.
The final walk asked the invariant again at the outer call. That question
was about the inner call's result, and its cone held only that result's
facts, so it was refuted. Now a loop with no call from outside gets no
inferred invariant: its line says `inferred, since nothing calls it from
outside, so no call establishes an invariant` (`Loops.infer`).

**2. A call no value reaches.** The same disagreement comes without fault
1. `mc91` called only with 200 really has the invariant `n > 100`: its
recursive calls never run. The probe kept it, since every fact at the call
was in its question. The final walk refuted it at the outer call, since the
contradiction was outside the cone. So a program that is right was refused.
`Goals.unreachableHere` now asks whether every fact in scope can hold at
once (`F.satisfiable`), not just a cone. When they cannot, nothing reaches
the place:
- an invariant asked at a call there holds, as the probe found;
- a recursive call there is left out of the size-change graphs, since a
  call that never happens is no way round. Its termination line says why,
  in place of a decrease: `never reached, under the invariant 101 <= n
  inferred for the loop` when an inferred invariant is what rules the
  place out, or `never reached, as what is known on the way here cannot
  all hold` otherwise.

It is sound because every fact in scope is one the build holds: argument
refinements and the path are true where the walk is, and an inferred
invariant is asked at every call into the loop. The circle, an invariant
asked at a recursive call under itself, is the induction Houdini's method
already makes. The whole-scope question is asked only where a cone's
question failed and at each recorded recursive call, not at every goal.

- **Dbee14 · No call from outside, no inferred invariant; no value, no way
  round.** Claude's, for Gilbert to see. The other way out of fault 1, to
  ask the probe's questions under the goal's cone the way the final walk
  does, would keep the two in step but would drop true invariants a cone
  cannot see. Answering at the call that nothing reaches it is the question
  both of them were really asking.

**Held by** `corpus/refine/termination`'s two new functions:
- `mcCarthy`, which nothing calls: no invariant, and both calls refused,
  `RECURSION MAY NOT END`, as the bound `101 - n` is Dbee11's;
- `mcCarthyHigh`, called only with 200: `n > 100` inferred, and both lines
  `never reached`, proved, with nothing refused.

**Measured** (2026-12-23, Beelink1's WSL): `refine` 139/139, with only
`termination` moved (its 2 new functions, 13 lines of the report and 2
refusals). No other case's line changed, so no loop in the corpus, `std` or
`internal` was relying on a vacuous invariant. Suites: `refine` 318, `core`
1060.

## LM15 · `Set` and `Dict` contracts, built (step 4)

§LM3's `docs-model` probe, the walkthrough's document-sharing rules, had
three of its four promises refused: nothing said what `Set.set` and
`Set.remove` do to `member` and `count` (Dbee3). Now `core` says it, as
`@trusted` result refinements (§LM13):

```geng
@trusted
set : Ord a => (x : a) -> (s : Set a) -> (r : Set a where Set.member x r && ((Set.member x s && Set.count r == Set.count s) || (not (Set.member x s) && Set.count r == Set.count s + 1)))

@trusted
remove : Ord a => (x : a) -> (s : Set a) -> (r : Set a where not (Set.member x r) && ((Set.member x s && Set.count r + 1 == Set.count s) || (not (Set.member x s) && Set.count r == Set.count s)))
```

`Dict.set key v d` and `Dict.remove key d` say the same of `Dict.member`
and `Dict.count`. A refinement may mix `&&` and `||` only inside
parentheses, and `Set.geng` now imports the operators and `not` from
`Basics`, which it did not need before.

**What the canonicalizer needed.** A refinement in a container's own module
could name its own measure (`Set.count` inside `Set`, §RF27) but not its own
`member`. `Set.member x r` fell through to the last case, `NOT CORE'S IN A
REFINEMENT`, which named the function as `?`. `Canonicalize/Type.hs` now
reads `Array.member`, `Set.member` and `Dict.member` in their own modules as
it reads them imported (§WR47): two names or fields, typed from them, with
their classes cleared.

- **Dbee15 · The contracts assume every `Ord` is a total order.** Claude's,
  for Gilbert to see. `Set` and `Dict` assume it already. Core's own
  instances are total orders: `Ord Float` is `arithmetic.md` A2's, and a
  NaN key is found again. Run on `geng-hs`, `Set.set nan (Set.set nan
  Set.empty)` has `nan` as a member and a count of 1, and the same holds
  for `Dict`. But a hand-written `instance Ord` whose `compare` is not a
  total order makes the four contracts false, and the checker proves what
  follows from them. That is in the register. The way out, a law the
  checker asks of each instance, waits for `@lemma`.

**Measured** on `corpus/refine/set-dict-contracts`, `docs-model` and a
`Dict` probe together:
- `share`, `revoke`, `revokeRemovesOne`, `put`, `drop`, `putTwice` (two sets
  of one key count once) and `dropAbsent` are proved;
- `wrong`, which promises a set always adds one, is refused.

`core`'s own report gains the four `not checked` lines. It also gains six
Dict helpers (`setHelp`, `removeHelp`, `getMin`, `removeMin` and the
transient `removeHelpT` and `removeMinT`), whose invariant `True` is now
inferred, since a refined `set` or `remove` has its body walked.

**Found on the way.**
- `wrong`'s counterexample gives `Dict.count d = 0` together with `member k
  d`: nothing says a member makes a count of at least 1. That is a lemma
  about `member` and `count` alone, for `@lemma`.
- The counterexample names `d` as `v2#keys`, the checker's name for its
  keys, where it should say `Dict.member k d`.
- A wrapped fact line in the error breaks inside a word (`Dict.co` / `unt
  d`).
- The `NOT CORE'S IN A REFINEMENT` fallback still says `?` for any other
  call it cannot read.

All four are in the register.

**The gates** (2026-12-23, Beelink1's WSL):

| gate or suite | result |
|---|---|
| `refine` | 140/140, `set-dict-contracts` the new case. `core` gains its 10 lines and proves again, so `compiler/core-proved` names the new `core`. `element-measures`' refused `setShort` keeps its verdict, with `set`'s promise among its facts and counterexample |
| suites | `compiler` 555, `format` 407, `refine` 318, `core` 1060 |
| `core-golden` | 272 items, after recording `core.Dict`'s and `core.Set`'s hashes, which only they moved (240 and 234 lines over the three files) |
| `fmt` | the same two modules' hashes and nothing else, before they were recorded |
| `wire` | passes; `COVERAGE.txt` and `SIZES.txt` moved with `core`'s two modules |
| `docs` | 64/64, with `refinements.md`'s new example |
| `cabal test -f dev` | 571 examples, 0 failures |

**Not run here:** the same gates as §LM13.

## LM16 · Three faults in how a refusal is shown

§LM15 found three faults in how a refused goal is shown. Gilbert asked for
them fixed before `@lemma`'s design.

**A `Dict`'s keys by their own name.** The checker keeps a dictionary's
keys as a container of their own, its key with `#keys` after (§WR46). A
counterexample or a fact that said one was a member showed it as `member k
v2#keys`. `Show.displayOfAtom` now shows it as the predicate wrote it,
`Dict.member k d`.

**A long part of a fact cut inside a word.** `Error.broken` lays a long
fact out over lines, breaking before its top-level `&&` and `||`. One part
can still be past the 80 columns on its own, `|| (not (Dict.member k d) &&
Dict.count r == Dict.count d + 1)`. The report's layout then cut it at the
width, inside a word (`Dict.cou` / `nt d`). Now such a line is wrapped
between words, one indent deeper (`Error.fitWords`).

**A call no case reads, named `?`.** The canonicalizer's last case for a
predicate threw `NOT CORE'S IN A REFINEMENT` with the name `?`. The parser
builds few forms (D815), and most bad ones it refuses itself, `BAD
REFINEMENT`. So the case was reached by a call of a shape the cases before
it do not read, and once by `Set.member` inside `Set` (§LM15). Now:
- a call with an argument that is not a name or a name's field is `NOT A
  NAME IN A REFINEMENT`, at the argument;
- a call of any other function is `NOT A MEASURE`;
- anything else is `NOT READ IN A REFINEMENT`, which names what it holds:
  a string, a lambda, an `if`.

A fourth fault turned up on the way. A measure called through a prefix no
import gives, `Set.count s` under `import Set as S`, was `NOT A MEASURE:
This refinement calls Set.count, which is not a measure here`, and the list
after it named `Set.count` as one. Now it is `NO SUCH IMPORT IN A
REFINEMENT`, and the reason says to write the name the import gives.
`corpus/reject/refinement-no-such-import` holds it.

The other two new errors have no case: no input I tried reaches them past
the parser, so they stand for a form it may build later, where `?` stood
before.

**Measured** (2026-12-23, Beelink1's WSL): 20 of the refine gate's cases
moved, every line of them one of the two display fixes:
- a fact that was cut inside a word, now wrapped between words;
- `member k v#keys`, now `Dict.member k d`.

No verdict moved. The new reject case passes on `geng-hs`, beside the
same two `erlc` cases as §LM13.

**Still shown by its own name:** a `Result`'s recovered value, `member x
v6#recovered` (`element-rows`). It is in the register.

## LM17 · `@lemma`: what it adds, measured first (step 5)

§LM5 sketched `@lemma` and `@reflect`. Before designing either, I measured
what a lemma written today, a function answering a refined `{}`, already
does (`~/proofs-lab/lemma-today`, 2026-12-23).

```geng
cellInGrid :
    (w : Int where 0 < w && w <= 1000)
    -> (h : Int where 0 < h && h <= 1000)
    -> (x : Int where 0 <= x && x < w)
    -> (y : Int where 0 <= y && y < h)
    -> (r : {} where 0 <= y * w + x && y * w + x < w * h)
cellInGrid w h x y =
    {}
```

**What works today:**
- **It is a lemma already.** Its promise is proved from its arguments' refinements.
- **A caller uses it with `_ = cellInGrid w h x y`.** No name is needed:
  the promise is assumed after the call, and each argument's refinement is
  asked there.
- **It costs nothing at run time.** The call is pure and nothing reads its
  `{}`, so the backend drops it. `readCellUnderscore`'s JavaScript is the
  read and nothing else.
- **A recursive one owes a decrease** wherever its promise is assumed
  (Dbee5, §LM12), so a lemma that recurses must end.

This grid needs no lemma at all. `readCellNoLemma`, the same read with no
lemma, is proved from the products alone (`geng help refinements`, "Products of two values").

**What it cannot do is state a fact about the program's own functions.** A
predicate applies only measures, and a measure takes one argument and does
not recurse (TO14). `2 * sumTo n == n * (n + 1)` cannot be written while
`sumTo` is recursive. Nor can `eval (simplify e) == eval e`, since `simplify
e` is not a name. Every lemma that needs induction is about such a function.
A lemma about measures and arithmetic alone, the only kind writable today,
the checker can mostly prove at the call without the lemma, as it did here.

**So `@lemma` alone adds little; `@reflect` is what lemmas need.** What
`@reflect` could be, as the smallest step from what is built:
- **A measure, widened.** A measure's arms are unfolded where a predicate
  applies it (`Predicate.patternMatch`). A reflected function would be one
  with several arguments, allowed to recurse, and unfolded one level at
  each application a goal or fact holds.
- **Its recursion must end.** The termination check of §LM12 asks this.
  Without it, the unfolding `f n == f n + 1` would hold of a function that
  never answers.
- **Its arguments are names, fields, `Int` sums and other reflected calls.**
  That widens the predicate grammar (D815): today it applies a measure only
  to a name or a field.
- **The first case, by induction:**

```geng
@reflect
sumTo : (n : Int) -> Int
sumTo n =
    if n <= 0 then
        0

    else
        n + sumTo (n - 1)


@lemma
sumToFormula : (n : Int where 0 <= n && n <= 1000) -> ({} where 2 * sumTo n == n * (n + 1))
sumToFormula n =
    if n == 0 then
        {}

    else
        let
            _ =
                sumToFormula (n - 1)
        in
        {}
```

The `else` branch holds once `sumTo n` is unfolded to `n + sumTo (n - 1)`
and the recursive call's promise is assumed about `sumTo (n - 1)`. That
needs the call's atom and the unfolded atom to be one, which the checker's
equal pure calls already do (`call-reads`, `equal-calls`). A reflected
function's arithmetic wraps as the program's does, and `sumTo 1000` is
500,500, within an `Int`.

**What `@lemma` itself would add, on top:**
- the answer is `{}`, written `-> ({} where P)` with no name (§LM5);
- every recursive call owes a decrease, whether or not its promise is used;
- `geng report proofs` lists it as a lemma;
- a call of it in code that is not a `let _ =` is refused, since a lemma's
  answer means nothing.

**For the standard library:** `@lemma @trusted` would be an axiom, under
Dbee8's rule. The first would be §LM15's tie of a member to a count:

```geng
@lemma
@trusted
memberCounts : (x : a) -> (s : Set a where Set.member x s) -> ({} where 1 <= Set.count s)
```

**Not proposed yet:** lemmas a class's instances owe, `Ord`'s order laws
among them (Dbee15). They need a lemma declared on a class and proved by
each instance. That is a step after `@reflect`, in the register meanwhile.

## LM18 · Questions for Gilbert

1. **Build `@reflect` with `@lemma`, as one step?** A lemma without it can
   state only what the checker mostly proves without it (§LM17). Leaning:
   yes. The smallest `@reflect` is a measure widened: several arguments,
   recursion that ends, one level unfolded at each application. It is
   measured on `sumToFormula` first, then on `simplifyKeepsMeaning` (§LM5).
2. **A lemma is used by calling it, `_ = lemma args`**, and is never
   applied by the checker unasked, as Dafny's triggers and Liquid Haskell's
   automatic instantiation are. Leaning: yes. It works today, a proof reads
   in order, and the checker's questions stay as large as the program
   makes them.
3. **`@lemma @trusted` in the standard library, as axioms**, the first being
   `Set.memberCounts` and `Dict.memberCounts`? Leaning: yes, under Dbee8.
4. **`-> ({} where P)`, a refined result with no name, for lemmas only?**
   Leaning: yes. Both parsers and the formatter carry it, and a named `{}`
   stays accepted.

*Answered 2026-12-23 (Gilbert): yes to all four.*

- **Dbee16 · `@reflect` is built with `@lemma`, as one step**: a measure
  widened to several arguments and to recursion that ends, unfolded one
  level at each application, measured on `sumToFormula` first.
- **Dbee17 · A lemma is used by calling it, `_ = lemma args`**, and the
  checker applies none unasked.
- **Dbee18 · The standard library's axioms are `@lemma @trusted`**, under
  Dbee8, the first `Set.memberCounts` and `Dict.memberCounts`.
- **Dbee19 · A lemma's answer may be written `-> ({} where P)`**, with no
  name; a named `{}` stays accepted.

## LM19 · A measure that calls itself, and lemmas by induction (step 5, first part)

Step 5's first part, Dbee16's widened measure, is built. A measure of an
`Int` may call itself, and the checker reads each call of it one level
down. Then a function answering a refined `{}` proves a fact about it by
induction, its own recursive call being the hypothesis:

```geng
@measure
twice : Int -> Int
twice n =
    if n <= 0 then
        0

    else
        2 + twice (n - 1)


twiceIsDouble : (n : Int where 0 <= n && n <= 1000) -> (r : {} where twice n == 2 * n)
twiceIsDouble n =
    if n == 0 then
        {}

    else
        let
            _ =
                twiceIsDouble (n - 1)
        in
        {}
```

- **Dbee20 · The reflected function is a `@measure`; there is no
  `@reflect`.** Claude's, for Gilbert to see. Dbee16 asks for a measure
  widened. Keeping the attribute's name keeps one notion, a function a
  predicate may call, and needs no new attribute carried through both
  parsers, Core, the wire format and the formatter, as §LM13's
  `@trusted` was. `@lemma` (step 5's second part) is still an attribute
  of its own.

**What the canonicalizer allows** (`Canonicalize/Measure.hs`):
- a measure may take an `Int`, which no module declares, so the rule that
  a measure is declared beside the type it measures is waived for it;
- its body may be one `if`, its condition and both answers terms, which
  Core makes a `when` over the condition. An `if` inside a custom type's
  measure is still refused, as `corpus/reject/measure-term` holds;
- a measure of an `Int` may call itself, with any term as the argument,
  `n - 1`;
- one of a custom type still may not. `NOT A MEASURE` now says so, and
  `corpus/reject/measure-recursion` holds the new text.

A predicate may apply a measure of an `Int` to an `Int` name
(`Canonicalize/Type.hs`).

**What the checker does with one.** A call of a recursive measure is the
atom a pure call is (`pureCallAtom`), and two calls with arguments known to
be equal share one (`callLemmas`). The body, one level down, is that atom's
definition, and a recursive call inside the body is left a bare atom, which
stops the unfolding. That holds in both places a measure is read:
- **In a predicate** (`Invariants.recursiveMeasure`): the measure's
  argument may now be a term. A `when` whose subject is a condition, which
  is what Core makes of an `if`, is read arm by arm, as a `when` over a
  constructor was.
- **In code** (`Walk.Call.unfoldOnce`): the call's atom, with the body
  walked as what it is, known everywhere, since it holds of a pure function
  wherever it is called.

A lemma's promise about `twice (n - 1)` is then about the atom that
`twice n`'s unfolding holds.

**Its recursion must end.** A recursive measure's definition is assumed at
each call of it. So the termination check follows its group, as it follows
a function that promises something of its result, and each of its own calls
is a termination line (Dbee5, §LM12). `forever n = 1 + forever n` is
refused, `RECURSION MAY NOT END`. Its definition is a contradiction, under
which `foreverWrong` reads as proved. The build is refused at `forever`,
as it is for a function whose recursion is not shown to end.

**What it showed.** A call of a recursive measure is shown as the call it
is, `twice (n - 1) = 0`, with its arguments as they are known where it is
shown. A product's factors that are sums are now in parentheses, `(n - 1) *
(n - 1)`, where they read `n - 1 * n - 1`.

**Held by** `corpus/refine/recursive-measures`:
- `twiceIsDouble` and `sumToAtLeast` (`n <= sumTo n`) are proved by
  induction;
- `twiceWrong` (`twice n == 2 * n + 1`) is refused at its base case,
  `n = 0`. Its step holds under its hypothesis, as it should;
- `sumToFormula` (`2 * sumTo n == n * (n + 1)`) is undecided. The
  hypothesis holds `(n - 1) * (n - 1)`, and the checker does not expand a
  product of sums, so it cannot relate that to `n * n`. That is in the
  register. It is the checker's arithmetic, not the unfolding. §LM25
  proves it, and finds the cause was elsewhere;
- `forever` is refused.

**Not yet:**
- a recursive measure of a custom type, a tree's size, which needs an atom
  for a call on a constructor's value;
- a measure of several arguments, which the predicate grammar does not
  apply;
- a recursive measure answering a `Bool`, which is not measured;
- `@lemma`, `-> ({} where P)` with no name (Dbee19) and the standard
  library's axioms (Dbee18), which are the next checkpoints.

## LM20 · `@lemma` built (step 5, second part)

`@lemma` is built as §LM17 proposed and Dbee17 to Dbee19 took it. A lemma is
a function answering `{}` whose annotation is a fact it proves. It is used
by calling it as a fact of its own:

```geng
@lemma
twiceIsDouble : (n : Int where 0 <= n && n <= 1000) -> ({} where twice n == 2 * n)
twiceIsDouble n =
    if n == 0 then
        {}

    else
        let
            _ =
                twiceIsDouble (n - 1)
        in
        {}


useIt : (k : Int where 0 <= k && k <= 10) -> (r : Int where r == 2 * k)
useIt k =
    let
        _ =
            twiceIsDouble k
    in
    twice k
```

**Where it is carried.** As `@trusted` was (§LM13):
- both parsers, the Haskell one and `std/compiler`'s;
- canonicalization;
- Core's field 24, `lemmas`, in the schema, both codecs and `core-wire`;
- the formatter.

`@lemma` may be followed by `@trusted` on the next line, which makes it an
axiom (Dbee18). It is the only attribute that may follow, and only in that
order. `@trusted`'s rules still hold of it, so only a standard package may
write one. The formatter keeps the two as two rows, as an extern's rows
are kept.

**A lemma's answer with no name** (Dbee19). `({} where P)` is read by both
parsers as a refined type named `_`, a name no program can write, so
nothing can refer to it. The formatter prints it back with no name, and
`geng doc` lists it as `result: P`. It is allowed only as a lemma's answer.
Anywhere else, a top-level or a local signature, an argument or a lemma's
argument, it is refused, `REFINED TYPE WITH NO NAME`. Two of them in one
signature are that error, not a name clash on `_`. A named `(r : {} where
P)` is still accepted.

**Its rules**, refused at canonicalization:
- it answers `{}`, `A LEMMA ANSWERS {}`;
- it refines something, `LEMMA PROVES NOTHING`, since its annotation is
  what it proves;
- it is on an annotated value, `MISPLACED ATTRIBUTE`, as `@trusted` is.

**In the checker:**
- **A lemma is called as a fact.** A call of one is refused, `A LEMMA'S
  ANSWER IS READ`, unless it is `_ = lemma args`. Lowering makes that
  `when lemma args is _ -> body`, so `Check.Lemmas.misused` allows a lemma's
  call there and nowhere else. A lemma passed on as a value, `Array.map
  twiceIsDouble`, is refused too. The lemmas are read from every module's
  Core, so the same holds of a standard package's axiom.
- **What it proves is reported as a lemma's.** Its result goals read `what
  the lemma twiceIsDouble proves` in the report and `geng report proofs`,
  kind `lemma`. A failed one says `The lemma twiceIsDouble states this:`.
- **Its recursion must end.** It promises something of its result, so
  §LM12's report follows it, as it does every such function (Dbee5).
- **No lemma is applied unasked** (Dbee17). The checker uses one only where
  it is called.

**Held by:**
- `corpus/refine/lemmas`: the lemma proved by induction, `useIt` proved
  with it, and its answer read and the lemma passed as a value, both
  refused;
- `corpus/reject/lemma-not-unit`, `lemma-proves-nothing`,
  `unnamed-outside-lemma` and `lemma-misplaced`;
- the formatter's `LemmaAttribute` files and its fuzzer, which writes
  `@lemma` and `@lemma @trusted`;
- `std/compiler`'s parser tests.

`corpus/refine/recursive-measures` keeps its lemmas as plain functions
answering a named `{}`, which still works and is what §LM19 measured.

**Not yet:** the standard library's axioms, `Set.memberCounts` and
`Dict.memberCounts` (Dbee18), which §LM21 writes.

**Found while measuring it.** Called in code with nothing known of its
argument, a recursive measure's unfolding owes its body's arithmetic where a
goal relies on it. `useIt` without the lemma asks `2 + twice (k - 1)` stays
within `Int` and refutes it. That is sound: `twice k == 2 + twice (k - 1)`
holds only if the sum does not wrap, and one level down nothing bounds
`twice (k - 1)`. Two things in how it is shown are not right yet, and are in
the register:
- the line is attributed to `useIt` at a span inside `twice`'s body;
- the call reads `twice ((k - 1))`.

§LM22 fixes both.

## LM21 · The standard library's first axioms (step 5, third part)

Dbee18's first two axioms are written, in `core`'s `Set` and `Dict`:

```geng
@lemma
@trusted
memberCounts : (x : a) -> (s : Set a where Set.member x s) -> ({} where 1 <= Set.count s)
memberCounts _ _ =
    {}
```

`Dict.memberCounts key d` says the same of a key, `1 <= Dict.count d`.
Each is documented in a `Facts` section of its module's docs.

**What it measured** (`corpus/refine/axioms`):
- with `_ = Set.memberCounts user s`, `1 <= Set.count s` is proved;
- without it, refuted with `Set.count s = 0`, as §LM15's register item
  found;
- the same holds for `Dict`.

Each axiom asks its argument's refinement of the caller, `Set.member x s`,
as any lemma's call does. The checker applies neither unasked (Dbee17), so
a program that needs the fact writes the call.

Its line in `core`'s report is `@trusted`'s, `what memberCounts promises of
its result: not checked: it is declared @trusted`. Like the four contracts
of §LM15, the two hold of every `Ord` that is a total order (Dbee15), and
the register keeps that caveat.

**Recorded again:**
- `corpus/refine/core`: the two axioms' lines, and lines moved;
- `compiler/core-proved`;
- the core-golden hashes of `core.Dict` and `core.Set`;
- the wire gate's `COVERAGE.txt` and `SIZES.txt`, whose counts moved with
  the two modules' Core.

Each module also imports `(<=)` from `Basics`, for the axiom's predicate.

**Not yet:** that no value is a member of an empty container, the other
half of §LM15's item. It is an axiom of the same kind, and none of these
cases needs it. §LM26 writes it.

## LM22 · A measure's arithmetic, shown at the call

§LM20 found two faults in how a measure's unfolding shows the arithmetic it
owes, and they are fixed.

**Owing it stays.** A call of a measure in code is unfolded: its body is
walked with the parameter bound to the argument. A sum done there is owed,
as any sum is, when a goal reaches it. Nothing else owes it:
- the measure's declaration has no refinement of its own to reach it, so
  `twice`'s `2 + twice (n - 1)` and `sides`'s `n + 1` owe nothing there;
- the definition read as exact arithmetic, `twice k == 2 + twice (k - 1)`,
  holds of the code only if the sum does not wrap.

I tried first defining the call by the measure's definition alone, as a
refinement's call is, and not walking the body. That dropped the
obligation, and with it the soundness, and was undone. The same holds of a
measure that does not call itself: `total` returning `sides s` owes
`n + 1`, which was already so (`m4-refine-t1.md` TO14's "nothing in the
body is a goal" is true of goals, not of the sums they reach).

**What changed is how it is shown** (`corpus/refine/measure-arithmetic`):
- A sum an unfolding did is owed at the call, with the call it comes from.
  `Sum` and `Goal.Obligation` have a field `unfolded`, `""` for a sum the
  program writes where it is owed. The report line is `Main.twiceOf 47:5
  the sum 2 + twice (k - 1), in twice k unfolded, stays within Int:
  refuted`, where it was `13:9`, a place in `twice`'s body. The error says
  ``I cannot show that `2 + twice (k - 1)`, which is what `twice k` is by its
  definition, stays inside `Int` here:`` over the call. The report's JSON
  carries the call as `unfolded`, only when there is one.
- The call names its argument as it is known at the call, `twice (k - 1)`,
  and a local of another type by its name, `sides s`. A measure unfolded
  inside another keeps its own call's name and takes the outer call's span.
- A written sum's atom as a call's argument was put in parentheses twice,
  by `renderLin` and again by `callArgShown`: `twice ((k - 1))`. It is put in
  them once. That moved three recordings, each only by a pair of
  parentheses: `bits-between`, `bits-predicates` (`Bitwise.and x (x - 1)`)
  and `power-bases` (`pow 3 (k + 1)`).
- The fact the unfolding adds is `from the definition of `twice``, where it
  named the measure's key, `app:Main.twice`.

**Not yet:** what a refused goal knows still names the body's `if` as `the
case at 37:5`, and its test as `the test on line 37`, places in the
measure's body. They are true, and the reader can find them, but a goal
about `twiceOf` would read better without them.

## LM23 · A measure of a custom type that calls itself

A measure of a custom type may call itself on a name its pattern binds, which
is how a list's length or a tree's size is written:

```geng
@measure
length : Ints -> Int
length xs =
    when xs is
        Nil ->
            0

        Cons { rest } ->
            1 + length rest
```

§LM19's machinery did nearly all of it; what it lacked was an atom for the
call. A call of a recursive measure is an atom keyed by its arguments
(`pureCallAtom`), and a custom type's value had no key there.

**What changed:**
- The canonicalizer accepts a custom measure's call of itself whose argument
  is a name the arm's pattern binds, or a field of one. Anything else is
  still `MeasureRecursion`, `size B` among them, whose text says the rule
  now.
- `measureCallAtom` is `pureCallAtom` that also keys a custom value by its
  key, `c` and the key. Only a recursive measure's call uses it, in a
  predicate and in code, where `pureCall` looks the callee up in
  `measureDefs`.

  Keying a custom value in every pure call was tried first. It moved five
  cases that call `Maybe.withDefault` on a `Maybe` (`bigint-division`,
  `bigint-narrowing`, `element-rows`, `maybe-payloads`, `payload-gaps`), each
  only by naming the call `withDefault 0 m` and adding a "results I do not
  check" note, so it was confined to measures.
- A call on a constructor the program wrote, `Cons { head = x, rest = Nil }`,
  or on a constant, `even 3` inside `even 4`, is unfolded again inside the
  unfolding, so that its length is known to be 1 (`unfoldsFurther`). Such a
  value is finite. The depth is bounded all the same, at 8 levels of one
  measure.
- An arm whose condition is a comparison of constants that is false,
  `0 < 0` at `even 0`, is read no further (`constantValue`). Before this,
  `even 0` unfolded `even (-1)` and on down to the bound.
- `not (...)` in a measure's body was refused, `NOT A MEASURE`, since §LM19:
  the canonicalizer took `not` for a measure it did not know before the
  rule that allows it was reached. The rule is now checked first.
- A recursive measure answering a `Bool`, `allPositive`, defines its call's
  atom as true exactly when the body is. Before this it had an atom and no
  definition, shown raw as `b[app%3AMain%2EallPositive/cv5]`.
- A call shows a value known by a key by that key's name, `length
  xs.Cons.0.rest`, where it showed `length _`, both in a predicate's
  unfolding and in code.

**What it measured** (`corpus/refine/custom-measures`):
- `lengthNonNegative` (`0 <= length xs`) is proved by structural induction.
  `sizePositive` over a tree is proved with a hypothesis for each subtree.
- `notNegativeWrong` (`1 <= length xs`) is refuted at `Nil`.
- `cons`, `single` (`length r == 1 && total r == x`), `append` (`length r ==
  length xs + length ys`, by recursion) and `positives` are proved.
  `consWrong` is refused.
- `counted` (`r == length xs`) is proved. `countedNonNegative` is proved with
  the lemma called. `countedUnasked` is refused without it, and owes `1 +
  length xs.Cons.0.rest` at the call, as §LM22 shows it.
- `loops`, whose arm calls `loops whole` through an alias, is refused by the
  termination check, `RECURSION MAY NOT END`.
- `even : Int -> Bool`, `not (even (n - 1))` above 0: `four` (`even r` of
  4) is proved, reading through to `even 0`, and `three` is refused.

**Not yet:**
- The name of a payload's field reads `xs.Cons.0.rest`, the checker's path,
  where the pattern's `rest` would read better.
- A `Bool` measure's definition is shown `even 1 == (not (even 0))`, with
  its right side in parentheses it does not need.
- A measure of several arguments, which §LM24 builds.
- Nothing states a fact about a code function in a predicate, such as
  `length (append xs ys)`: a predicate may call only measures. Such a fact is
  written as the function's result refinement, as `append`'s is.

## LM24 · Measures of several arguments

A measure may take several arguments, each an `Int` or a type its module
declares:

```geng
@measure
sumFrom : Int -> Int -> Int
sumFrom lo hi =
    if hi <= lo then
        0

    else
        lo + sumFrom (lo + 1) hi
```

**What changed, in the compiler:**
- The measure rules name every argument. The `when` may be over any one of
  them, and the others are read in its arms. `if` is allowed when any
  argument is an `Int`.
- A self-call's arguments must each be a term. `size B` is still refused.
- `corpus/reject/measure-argument` refused `size t n`, which is now a
  measure. It refuses an argument with no name, `size _`, instead.
- A predicate may call a measure of its own module with several arguments,
  and give an `Int` argument any term, `sumFrom (lo + 1) hi`. Before this
  every argument was a path. Both parsers read a call's arguments while a
  name, a literal or `(` follows, each as a remainder's operand is read. In a
  predicate a name followed by one of these was invalid before, so nothing
  that parsed changes meaning.
- Each argument's type is held to the one the measure's annotation names.
  The environment keeps one name per argument (`measuredNames`), where it
  kept the first argument's.
- Another module's measure is still called with one argument.

**What changed, in the checker:**
- `MeasureDef` has `params` and `atomic`. A measure is atomic when it is
  recursive or takes several arguments.
- An atomic measure's call is an atom keyed by all its arguments
  (`measureCallAtom`), defined by its body one level down, in a predicate and
  in code, as §LM19's were. A one-argument measure that does not recurse
  keeps its own path, so no recording moved.
- A code call met inside its own unfolding is unfolded again when every
  argument is a constant or a constructor the program wrote (`reentered`), as
  a predicate's is (§LM23), within the same depth.
- A refusal no longer says it does not check a call's result when the call is
  a measure's that the checker defined, and every call its definition reads
  is defined the same way (`grounded`). `span 2 7 == 5` is that measure's
  value, not a caveat.

**What it measured** (`corpus/refine/multi-measures`):
- `width` (`r == span lo hi`, returning `hi - lo`) is proved, and so is
  `spanNonNegative` (`0 <= span lo hi` given `lo <= hi`).
- `count` (`span 2 7`, 5) is proved, and `countWrong` (6) is refused with
  `span 2 7 == 5` from the measure.
- `sumFromStep` (`sumFrom lo hi == lo + sumFrom (lo + 1) hi` for `lo < hi`)
  is proved. `sumFrom`'s recursion is shown to end by `hi - lo`.
- `sumPlusCons` and `sumPlusOf`, over `sumPlus k xs`, are proved.
- `twoPlusOne` (`sumPlus 1` of a two-element list the program wrote is 6) is
  proved, read through to `Nil`.

**A formatter defect from §LM20**, found by `fmt-fuzz`'s random modules
(seeds 900197 and 900218):
- `--remove-unused-imports` shifts every declaration up by the rows it
  frees, but it did not shift a lemma's `@trusted` (`trustedAt`, Dbee18).
- So a comment between such a value's signature and its definition moved
  the first time and moved back the second, `rui-non-idempotent`.
- `ShiftPositions.shiftValue` now moves it. `format-cli`'s
  `LemmaTrustedShift` holds the fix, and the sweep's 300 seeds pass.

**Not yet:**
- An `if` inside a `when` arm. A measure such as `drop n xs` needs one, and
  is refused, `NOT A MEASURE`.
- Several arguments to another module's measure.
- Names such as `the constructor at 89:64.Cons.0.head` in the lines of a
  call read through a value the program wrote.

## LM25 · A product of sums, multiplied out

§LM19 left `2 * sumTo n == n * (n + 1)` undecided, in both of its cases.
The register blamed a missing expansion. That was half right:
- a predicate's product of sums was already multiplied out
  (`Arith.multiply`). `(n - 1) * (n - 1) == n * n - 2 * n + 1` was
  proved, and so was the step case written as a parameter's refinement;
- the hypothesis came from the recursive call `sumToFormula (n - 1)`,
  where `n - 1` is a sum the code computed, an atom `s` of its own with
  `s == n - 1` its exact value. The result refinement read at that call is
  about `s * s`, which nothing related to `n * n`;
- the base case is a different gap. `n == 0` says nothing of `n * n`,
  which is a value of its own.

**What changed** (`Check/Goals.geng`):
- **A product whose factor is a sum with an exact value is that value
  multiplied out** (`expansionOf`). When a question's cone reaches
  `s * s`, it also holds `s * s == n * n - 2 * n + 1`, and reaches the
  atoms that fact names. It holds wherever the sum's definition does, and
  the cone keeps that definition beside it. A product of more than two
  values is still not multiplied out: `multiply` refuses it, and a
  predicate's `a * b * c` is refused before (`NONLINEAR REFINEMENT`).
- **A product one of whose factors the hypotheses fix is that value times
  the other** (`fixedFactors`, Dbee21). A goal refuted by a model whose
  products are not its factors' products asks, of each factor, whether
  the hypotheses prove it is its value in that model. Each one that is
  proved gives `p == c * other`, which is exact and linear, and the goal is
  asked again with them.

- **Dbee21 · A factor the hypotheses fix proves a product's value, and is
  asked only of a model that breaks a product.** Claude's, for Gilbert to
  see. Before, a model whose products were wrong was only pinned
  (TO19.4, §WR65), which looks for a real counterexample and never proves.
  The new question is one solver call for each factor of each product,
  asked only after a goal is refuted by such a model. A goal proved
  without products, or refuted by a model whose products hold, asks
  nothing new. The fact it adds holds of the integers. No other recording
  moved (`refine` gate).

**What it measured** (`corpus/refine/product-expansion`, and
`corpus/refine/recursive-measures` again):
- `sumToFormula`, here `gauss`, is proved by induction, both cases;
- `gaussWrong` (`2 * sumTo n == n * n`) is refused at `n = 1`;
- `expand` (`(n - 1) * (n + 2) == n * n + n - 2`), `zeroSquare` (after
  `n == 0`, `n * n == 0`) and `fixed` (after `n == 3`, `n * m <= 15` for
  `m <= 5`, and `n * n == 9`) are proved;
- `restated`, the result of `gauss (n - 1)` restated, is proved, where it
  was undecided;
- `fixedProduct` (`(k + 1) * k` in code is `k * k + k`) is proved;
- of the refine gate's 146 cases before it, only `recursive-measures`
  moved, as above.

**The oracle gate**, which holds the solver to Z3, passes: 131 programs
and 16,141 questions, `product-expansion`'s 56 among them.
- `fixedFactors`' own questions, whether the hypotheses fix a factor, are
  written as `fixed` queries, as `productBounds`' are written as `bound`
  ones. So Z3 holds the fact a fixed factor adds, not only the goal asked
  with it: 34 across the gate, 6 proved and 28 refuted.
- Beelink1's devbox has no `z3` (D803). It is Z3 5.5.0 from the
  `z3-solver` wheel, installed into the venv `~/geng-env`, which the
  gates' `PATH` already holds.
- Its first run found a fault from §LM13, not §LM25: `refine/trusted`
  did not build. The oracle built every case with the repository's `std`,
  and that case's `@trusted` is in a `std` of its own.
- `oracle.py` now builds a case with its own `std` as the refine gate
  does, through `refine.standard_library`, and Z3 agrees on its 10
  questions.

**Not yet:**
- A product of three values, `n * n * n`, as a sum of cubes would need.
- A counterexample shows `sumTo (n - 1) = 0` twice: once for the sum code
  computed and once for the predicate's `n - 1`, two atoms with the same
  text.

## LM26 · An empty container has no member

§LM21 left the other half of §LM15's item: that no value is a member of an
empty container. A probe found that the checker knew `Set.count Set.empty`
is 0, but not:
- `not (Set.member x s)` after `Set.count s == 0`, nor of `Set.empty`;
- the count after `Set.isEmpty s` (§WR101's item, for `Set` and `Dict`);
- and under both, that a code call `Set.member x s` answers what a
  refinement says of it. Given `(s where Set.member x s)`, `Set.member x s`
  in code was refuted with `member x s = False`.

**What changed, in `core`:**
- **Two axioms**, `@lemma @trusted` as §LM21's are, and documented in each
  module's `Facts`:

  ```geng
  emptyHasNoMember : (x : a) -> (s : Set a where Set.count s == 0) -> ({} where not (Set.member x s))
  ```

  `Dict.emptyHasNoMember key d` says the same of a key. Each holds whatever
  `Ord` the members have: an empty tree has no member under any order.
- **`isEmpty`'s contract**, `@trusted`: `Set.isEmpty`'s answer is
  `r == (Set.count s == 0)`, and `Dict.isEmpty`'s `r == (Dict.count d == 0)`.

- **Dbee22 · `isEmpty` is a contract, the emptiness an axiom.** Claude's,
  for Gilbert to see. `isEmpty` is a function code calls, and what it
  answers is what it is: a contract, like §LM15's `set` and `remove`, known
  at every call with nothing more written. That no value is in an empty
  container is a fact about two values with no call that computes it, so
  it is an axiom the program calls (Dbee17), as `memberCounts` is.
  `String.isEmpty` is left: its body, `string == ""`, is already read.

**What changed, in the checker** (`Check/Calls.geng`):
- **A code call of `core`'s `member`** on an `Array`, a `Set` or a `Dict`'s
  keys is the membership a predicate's call of it is (`memberCallValue`,
  through §WR47's `memberFormula`), and no longer a pure call's atom of its
  own. So a lemma's or a refinement's `Set.member x s` is what the code's
  `Set.member x s` answers. No other recording moved: refine passed
  147/147 warm with it.

**What it measured** (`corpus/refine/empty-members`):
- `emptyNoMember` and `memberOfEmpty` (of `Set.empty`) are proved with the
  axiom, and `unasked`, without it, is refuted;
- `isEmptyCount` and `isEmptyFalse` are proved in both branches, from
  `isEmpty`'s contract;
- `emptyByTest` (the axiom under `if Set.isEmpty s`) and `removedLast` (the
  axiom after `Set.remove` of the only member) are proved;
- `afterMember` (`Set.memberCounts` under `if Set.member x s`), `given` and
  `givenPositive` are proved: the code's call meets the refinement's
  membership;
- `dictEmpty` and `dictIsEmpty` are proved for `Dict`.

**Recorded again**, as §LM21's were:
- `corpus/refine/core`, with the four new lines, and lines moved;
- `compiler/core-proved`;
- the core-golden hashes of `core.Dict` and `core.Set`, in its three
  manifests;
- the wire gate's `COVERAGE.txt` and `SIZES.txt`, whose counts moved with
  the two modules' Core.

**Gates:** refine 148/148; the oracle 132/132, 16,166 questions, Z3 agreeing
on `empty-members`' 25; docs 64/64; core-golden and wire after recording;
the core suite's 1,060 and the refine suite's 318.

## LM27 · The order laws: no program writes an `Ord`

§LM15's contracts (`Set.set`, `Set.remove`, `Dict.set`, `Dict.remove`) are
`@trusted`, and hold only when the key type's `compare` is a total order
(Dbee15). The register kept that as a caveat: a hand-written `instance Ord`
that breaks the laws makes them false. Of the order-free facts, §LM21's
`memberCounts` and §LM26's `emptyHasNoMember` and `isEmpty` hold under any
`compare`: `member` answers `True` only on finding a node, and an empty tree
has none.

**What was found:**
- **A program cannot write an instance.** Only the packages the toolchain
  ships may declare classes and instances (classes.md §8.3,
  `corpus/reject/instance-third-party`). A program's key type has a derived
  `Ord` or a standard one.
- **The standard library writes 17**, and each is a total order by its
  definition:
  - the integer types, numerically;
  - `Float` and `Float32`, numerically with every NaN equal to every other
    and above every number;
  - `Bool`, `False < True`;
  - `Char`, by code point, and `String`, code point by code point;
  - `Array a`, lexicographically over `a`'s;
  - `Json.Value`, as a derived instance would answer;
  - `os`'s `Path`, by its flags and then its bytes in turn.
- **A derived instance** orders by constructor and then by field, a total
  order over total ones.

So the contracts are sound for every program today, and nothing is built.

- **Dbee23 · When programs may write instances, a written `Ord` withholds
  the callee's promise.** Gilbert's, asked 2026-12-24: of withholding,
  proving the laws, both, or leaving the caveat, he chose withholding.
  - At a call whose `Ord` witness is a program's written instance, at any
    depth (`Ord (Array Key)`), the callee's result refinement is not
    assumed. The call reports why, as a not-checked line naming the type.
  - Core already says which instances are written (`InstanceDecl`'s
    `origin`, `Written` or `Derived`). A witness is named
    `$i$Ord$<type>`, with a `$n` after it only where two types share a
    name (`Canonicalize.Instance.witnessNameOf`).
  - A standard package's instances, and derived ones, stay trusted.
  - A witness that is a generic function's own `Ord k` is taken as lawful,
    as the function assumes. A call of such a function at a written
    instance trusts that assumption, which is a gap to close then.
  - It was written and reverted: no program can reach it, so it could not
    be tested (`corpus/reject/instance-third-party` refuses the probe's
    instance).

## LM28 · An `if` inside a measure's arm

§LM24 left a measure such as `countBelow k xs`, which tests its head in its
`Cons` arm, refused as `NOT A MEASURE`: an arm had to be one term, and only a
measure of an `Int` could be an `if`, and then only one.

**What the canonicalizer allows** (`Canonicalize/Measure.hs`, `armTerm`):
- a `when` arm may be an `if` whose conditions are terms and whose answers
  are terms or `if`s again;
- an `Int` measure's `if` may have an `else if`, `sign n`.

The rule's text says "a refinement's term or an `if` of them".
`corpus/reject/measure-term` refused an `if` in an arm, so it now refuses a
call of `Basics.max`, with the new text.

**What the checker does** (`Invariants.measureValue`, `armCases`):
- an arm whose body is a `when` over a condition, which is what Core makes
  of an `if`, is that arm's cases;
- each case is under the arm's condition, its own branch's, and the
  negation of every earlier branch's;
- the condition's measure calls are unfolded as the arm's are.
- A measure called in code walks its body as code, so its `if` was already
  read there.

**Measured**, in `corpus/refine/measure-arms`:
- `countBelow` (recursive, an `if` in its `Cons` arm), `allPositive` (a
  `Bool`), `sign` (an `else if`) and `clamp` (not recursive) are each
  accepted.
- Proved:
  - `belowNil`;
  - `belowCons` (a head below `k` adds one);
  - `clampWithin`;
  - `positives`;
  - `signOf`;
  - the induction `countBelow k xs <= length xs`;
  - `countBelow 3` of the list `[1, 5]` in code, read to its end, equal
    to 1.
- Refuted: `belowConsWrong` (any head adds one) at `x = 0, k = 0`, and
  `signWrong` at `n = 0`.
- The termination report proves both of `countBelow`'s recursive calls,
  one in each branch.
- No other refine case moved: refine 149/149. The oracle passes 133/133,
  with 16,183 questions, `measure-arms`' 17 among them, and Z3 agrees.
- `corpus/reject/measure-*` 6/6, the compiler's own tests 571/0, the
  refine suite 318/0, docs 64/64, and fmt changed no case.

**Seen, not new:**
- a code call reads a measure's recursion through only when every argument
  is a constant or a constructor the program wrote. `countBelow k` with
  `k == 3` known stops after one level (`Walk.Call.reentered`).
- A parameter the definition writes `_` is shown as `$0`.

## LM29 · Another module's measure of several arguments

§LM24 let a predicate call its own module's measure with several arguments,
and an `Int`'s with any term. Another module's measure still took one name,
`Ints.size xs`.

**What changed, in the compiler:**
- **Both parsers** read a qualified measure's arguments as a bare one's:
  several, each a name and its fields, a literal or a chain in parentheses,
  while one follows (`Parse/Type.hs`, `Compiler/Parse/Type.geng`).
  - Before, a qualified name followed by anything but a name did not
    parse, so nothing that parsed changes meaning.
  - `std/compiler`'s parser test of it brings the suite to 562.
- **The canonicalizer** (`Canonicalize/Type.hs`, `foreignMeasureCall`)
  types another module's measure from its own annotation, which the
  interface carries:
  - it applies to a call written qualified, `Ints.sumFrom lo hi`, or bare
    when the import exposes it, `sumPlus k xs`;
  - it applies when the measure takes more than one argument, or is given
    something other than one path;
  - each argument is a path of the type the annotation names, by that
    type's name, or for an `Int` any term, as §LM24 holds its own module's.
  - A measure of one argument given one path is read as before.
- **A new refusal**, `NOT A MEASURE'S ARGUMENTS`, is given when the count
  or an argument is wrong. It says how many arguments the measure takes:
  - `Ints.span lo` was a type mismatch at the predicate;
  - a term where a list goes, and a list where an `Int` goes, each are
    refused at that argument.
  - `corpus/reject/measure-foreign-arguments` holds `Ints.span lo`.

**The checker** needed nothing: a measure's definition is read from every
module, by its qualified key.

**Measured**, in `corpus/refine/foreign-measures`, a module `Ints` and the
`Main` that imports it:
- Proved:
  - `width` (`r == Ints.span lo hi`);
  - `spanOf` (`Ints.span 2 7`, the constant);
  - the lemmas `Ints.sumFrom lo hi == lo + Ints.sumFrom (lo + 1) hi` and
    `Ints.twice n == 2 + Ints.twice (n - 1)`;
  - `cons`, by `Ints.sumPlus k`, qualified;
  - `exposedSum`, a code call `Ints.sumPlus k xs` against the exposed
    `sumPlus k xs`.
- Refuted: `spanWrong` at `span 2 7 = 5`, and `consWrong` (`k` left out)
  at `k = -1`.
- No other case moved:
  - refine 150/150;
  - the oracle 134/134, with 16,192 questions;
  - the reject cases on geng-hs, 170 pass and 7 skip. The 2 that fail
    are `extern-erlang-not-found` and `extern-erlang-shadows-otp`, which
    failed before this on Beelink1's `erlc`;
  - the compiler's own tests 571/0;
  - the suites `compiler` 562, `refine` 318, `format` 408 and
    `format-cli` 92;
  - docs 64/64;
  - fmt changed no case, and fmt-fuzz's 8 fuzzers pass, since a
    predicate's syntax changed.

## LM30 · A known `Int` beside a written list

§LM28 found that a code call of a recursive measure read through to its end
only when every argument was a constant or a constructor the program wrote.
`countBelow 3` of the list `[1, 5]` was read to the end. `countBelow k` of
it, with `k == 3` known, stopped one level down, at an atom, and so was
refuted.

**What changed** (`Invariants.unfoldsAgain`, used by the predicate's
unfolding and by `Walk.Call.reentered` alike): a recursive measure's call
met inside its own unfolding is unfolded again when:
- every argument unfolds further, as before; or
- one is a value of a custom type whose constructor is known, and each other
  is that or an `Int`, whatever is known of the `Int`.
The known value is finite, since code built it, so the recursion ends within
`unfoldDepth` as before. Without such a value an `Int` must still be a
constant: `twice (n - 1)` with nothing known of `n` would unfold to the depth
for nothing.

**Measured**, three more in `corpus/refine/measure-arms`:
- `belowKnown` (`k == 3`, so `r == 1`) is proved;
- `belowAny` (any `k`, so `0 <= r && r <= 2`) is proved: each level's `if`
  is a case split on `k`;
- `belowKnownWrong` (`r == 2`) is refuted at `k = 3`.
- No other refine case moved: refine 150/150, and the oracle
  134/134 with 16,217 questions, Z3 agreeing on `measure-arms`' 42.

**Seen:** `belowKnownWrong`'s message is right but hard to read. The two
register items it shows are open:
- It names places in the measure's body, `the case at 34:5`, the
  `Nil` arm, and `the case at 39:13`, the `if` (§LM22).
- Its model gives `the case at 34:5` seven times, one per unfolding,
  which differ only in what they are of (§LM25).

## LM31 · A measure's body, named by its call

§LM22 left a refused goal at a measure's call naming places in the measure's
body. §LM30's `belowKnownWrong` showed how much that costs:
- what it knows named `the case at 34:5` and `the case at 39:13`, and said
  `from the case on line 39`, all inside `countBelow`;
- its model gave `the case at 34:5` seven times, one per unfolding, each a
  different value.

**What changed** (`Walk.Call.unfold`, `Cases.caseNamed`, `Walk.Case`): the
state keeps each call being unfolded, as it kept their keys (`unfoldedAs`
beside `unfolding`).
- **Names:** a case met in the body is named by the call and its line,
  `the case on line 39 in countBelow k xs unfolded`, so each unfolding's
  is its own.
- **Where facts come from:** what its branches and its tests say is
  `from the definition of countBelow`, where it was a line of the body.
- **The model:** such a case's value is left out of a counterexample.
  The call's own atom shows what the call is, and the case is the
  definition's intermediate (`isUnfoldedCase`).
- **An argument that is a name** is shown by its value inside another
  unfolding, where the name is the measure's own parameter: `sumPlus 1
  rest` is now `sumPlus 1 the constructor at 89:64`. A sum an unfolding
  does is named by that call too, §LM22's `in ... unfolded`.

**Measured:**
- `belowKnownWrong`'s model went from 21 values to 6:
  - `countBelow k` of each of the three lists;
  - the `Nil`'s unreachable `rest`;
  - `k = 3`;
  - the `Nil`'s unreachable `head`.
- Four recordings moved, each only in names and in where a fact comes
  from, and no verdict: `custom-measures`, `measure-arithmetic`,
  `measure-arms` and `multi-measures`. The report lines were compared
  with the model and the `in ... unfolded` taken out.
- Refine 150/150 and the oracle 134/134, with 16,217 questions, the same
  number as before, since only names changed; the refine suite 318/0.

**Still open:**
- A list the program wrote is still `the constructor at 146:67`
  (§LM24).
- Its arms the value cannot take are still walked, so `the constructor
  at 146:67.Cons.0.head` appears for a `Nil`.
- §LM25's two atoms of one text, a code sum and a predicate's, are
  another matter.

## LM32 · A written value's arms it cannot take

§LM31 left one more kind of noise in a goal at a measure's call: unfolding
`countBelow k` at a `Nil` the program wrote walked its `Cons` arm too. That
arm's facts, and a counterexample's values for them, named parts the
value does not have, `the constructor at 146:67.Cons.0.head`.

**What changed** (`Walk.Case`, `untakeable`, `onlyTaken`):
- In a measure's body unfolded, an arm whose constructor is not the value's
  is not walked. The value's constructor is known when its tag is a
  constant.
  - Only there: nothing in a measure's body is a goal, so not walking an
    arm drops only facts that hold of no value, and the sums such an arm
    does, which cannot run.
  - Elsewhere an arm a known value cannot take still has its goals
    asked, as before.
- The case is the one arm left's value, when arms were left out and no
  fallback stands. The merge would otherwise have made one branch's `Int`
  a fresh value nothing is known of.
  - With exactly one arm left and no fallback, the match is exhaustive,
    so that arm is the one taken.

**Measured:**
- In `belowKnownWrong`:
  - "What I know" went from 8 facts to 5;
  - the model went from 6 values to 4: `countBelow k` of each list, and
    `k = 3`;
  - no fact names a `Nil`'s parts.
- Two recordings moved, `measure-arms` and `multi-measures`. They lost
  only the overflow lines of a `Nil`'s `Cons` arm (`countBelow 3 the
  constructor at 109:67.Cons.0.rest`, and two of `twoPlusOne`'s), and
  that counterexample's two values. No verdict moved.
- Refine: the other 148 cases pass unchanged, and the two moved are
  recorded again.
- The oracle passes 134/134, with 16,199 questions, 18 fewer than
  §LM31's 16,217: the obligations of the arms not walked. Z3 agrees.
- The refine suite passes 318/0.

## LM33 · A pattern's part, by the name the pattern gives it

§LM23 left a payload's field shown by the checker's path: `length
xs.Cons.0.rest`, where the program's pattern `Cons { rest }` names it `rest`.

**What changed** (`Walk.Read.bindPattern`, `namePart`): when a pattern of the
program's own binds a part of a value to a name, that name is the part's
display. A part is a key with a path, such as `m.Just.0`, `s.Loose.0` or a
call's result's `Just.0`.
- Only a part nothing has named yet.
- Only by a name no other part of the same definition has (`partNames`).
  So two `Cons { rest }` over different lists do not show alike; the
  second keeps its path.
- Not in a measure's body unfolded, whose names are the measure's own and
  mean nothing at the call. A predicate's unfolding binds no names, so
  `countBelow k xs.Cons.0.rest` from a refinement stays as it was.

**Measured:** ten recordings moved, and each line's place and outcome are
as before, compared by script:
- `call-reads`, `constructors`, `element-rows`, `field-elements` and
  `if-branch-elements`;
- `invariant-matched`, `record-elements-asked`, `record-elements-read`,
  `refined-payload` and `variant-elements`.

For example:
- `m.Just.0 = -1` is now `i = -1`;
- `get's result at 51:10.Just.0 = -1` is now `v = -1`;
- `s.Loose.0.at` is now `r.at`;
- a sum in `os`'s `Charset`, `p.Path.0.sep - 1`, is now `sep - 1`.

The other gates:
- refine: the other 140 cases pass unchanged;
- the oracle 134/134, with 16,199 questions, the same as §LM32's;
- the refine suite 318/0.
No help page or `corpus/docs` case quotes such a path.

**A trade-off:** a fact that holds outside the arm now names the arm's
binder: `m is not Just || x <= 0`, where it said `m.Just.0`. `x` is what the
program called the `Just`'s payload, so it reads, but it is not in scope
there.

## LM34 · A constructor the program wrote, as it wrote it

§LM24 left a value the program wrote shown by its place: `countBelow k the
constructor at 146:67`, where the program wrote `Nil`.

**What changed** (`Show.writtenShown`, `Walk.Call`'s `ECtor`): a
constructor's value is shown as the program wrote it, from what its parts
are shown as:
- `Nil`;
- `(Cons { head = 5, rest = Nil })`;
- `(Cons { head = x, rest = xs })`;
- `(Ok (-5))`, a negative constant in parentheses.

It is in parentheses when it has a space, so that it reads as a call's
argument. It is shown by its place, as before, in three cases:
- a part has no name to show, a value nothing is known of;
- it is longer than 48 characters (`writtenWidth`). `Cons { head = 1,
  rest = Cons { head = 5, rest = Nil } }` is 55;
- another value of the same definition is shown so (`partNames`, which
  now keeps what owns each name).

A constructor walked twice, as a measure's argument is for the call and for
its unfolding, owns its text at its place, so both walks show it so.

**Measured:** six recordings moved, and each line's place and outcome are
as before, compared by script:
- `custom-measures`, `element-rows` and `foreign-measures`;
- `measure-arms`, `multi-measures` and `payload-merge-written`.

For example, `countBelow k Nil = 0`, `length (Cons { head = x, rest = xs })
= 1`, and `member (an element 10) (Ok (-5))`.

The gates:
- refine 150/150;
- the oracle 134/134, with 16,199 questions, as before;
- the refine suite 318/0.
No help page or `corpus/docs` case quotes such a name.

**Still:** the longest lists keep their place, and §LM31's `belowKnownWrong`
shows the outer one as `the constructor at 146:18`.

## LM35 · What `onError`'s callback answers, by its place

§LM16 left the value `Result.onError`'s callback answers shown by the
checker's own key: `member (an element 10) v6#recovered`.

**What changed** (`Walk.Effects`, `Table.Recovered`): that value is shown
as the callback's answer at the callback's place, `member (an element 10)
the callback's answer at 121:48`. This is in the style of `the call at
121:10`.

`member`'s container is left without parentheses, as a measure's argument
is (`countBelow 3 the constructor at 101:18`).

**Measured:** `element-rows` moved in that name alone, its places and
outcomes compared unchanged.

The gates:
- refine: the other 149 cases pass unchanged;
- the oracle 134/134, with 16,199 questions, as before;
- the refine suite 318/0.

## LM36 · One value shown once

§LM25's `gaussWrong` showed `sumTo (n - 1) = 0` twice. Its two atoms are
two calls of `sumTo`:
- one at the sum code computed for `gaussWrong (n - 1)`;
- one at the predicate's `n - 1`, from unfolding `sumTo n`.

`callLemmas` (Ackermann's reduction) already makes them equal, since the
sum's definition is `s == n - 1`. So they were one value under one text,
listed twice.

**What changed** (`Goals.goalOutcome`, `overflowOf`): a counterexample's
entries with the same text and value are one line. This covers a goal's
counterexample and a product's wrap witness, where a square `n * n`
listed `n = 46341` twice.

Two atoms with the same text and different values still show both. None of
the recordings has one.

## LM37 · Products of three and four values

§LM25 left a product of three values not multiplied out. A sum of cubes'
step needs four: `4 * sumCubes n == n * n * (n + 1) * (n + 1)`, whose
hypothesis holds `(n - 1) * (n - 1) * n * n`.

**What changed:**
- **The compiler** (`Canonicalize.Type.checkShape`) refuses a product of
  more than four values, where it refused more than two. `NONLINEAR
  REFINEMENT` says so, and `corpus/reject/refinement-content` now refuses
  `n * m * n * m * n`. `geng help refinements` says so too, and its
  "Products of two values" section is now "Products".
- **The checker** (`Arith.multiply`) multiplies forms whose atoms are
  themselves products. A product's atom is `monomialKey` of its factors,
  flattened and sorted, nested to the right: `p[n*p[n*n]]`. So `(n * m) *
  n` and `n * (n * m)` are one atom. Each product still has two factors,
  and a product of two has the key `productKey` gave it. `Nothing` past
  four factors (`maxDegree`).
- **A product code computed** whose factor is a sum with an exact value
  (§LM25's `expansionOf`) is multiplied out past two values only for a goal
  that holds such a product, `r == n * n * n`. Everywhere else it grows the
  problem. `checks/products-in-context`'s `bpl * f.mcusY * c.v` expanded to
  three values ran its questions past the budget: three goals that had
  counterexamples, among them a default that can run, became "could not
  decide".
- **A wrap witness** (`overflowOf`), two factors past √2³¹, now needs
  values of the integers. Either it holds once each product and each code
  sum is its factors' value (`repairProducts`, four rounds, inner products
  too), or the two factors share no atom, each then free to take its value
  as before (`bpl = 46341, f.mcusY = 46341`). `(n * n) * n` with `n` up to
  100000 found `n = 46341` and `n * n = 46341`, which no integers give. It
  is now undecided, and the program is still refused at the inner `n * n`.
- **A goal's counterexample** whose products the solver left unequal to
  their factors' products is repaired the same way. It is shown when the
  repaired values still break the goal, and otherwise it stays undecided
  as before.

**Measured** (`corpus/refine/product-degrees`):
- proved:
  - `n * n * n == 8` after `n == 2`;
  - `(n + 1) * (n + 1) * (n + 1)` multiplied out;
  - a cube in code, within `Int` for `n` up to 1000;
  - both regroupings;
  - Nicomachus's theorem by induction, both cases;
- refuted:
  - `n * n * n == 9`;
  - `4 * sumCubes n == n * n * n * n` at `n = 1`;
  - a square past `Int`.

The gates:
- refine 151/151: `product-expansion` moved by that line alone, its places
  and outcomes compared unchanged; `checks/products-in-context` is as
  before;
- reject 170 pass, 7 skip, with the 2 that fail without `erlc`, as before;
- cabal 571/0;
- the oracle 135/135, with 16,312 questions, 113 of them the new case's;
- the refine suite 318/0, on its second and third runs (the first stopped after 12 s,
  and its output was not kept);
- docs 64/64 and fmt. The fmt run also formatted `Cases.geng` (§LM31) and
  `Show.geng`'s exports (§LM34), which went in unformatted.

**Seen, not changed:** a function with no result refinement owes no sum's
range. `n * n` with `n` up to 100000 in `squareOverflow : (n : Int where …)
-> Int` gives no line, before this as after. That is D800: an obligation is
raised only where a refinement depends on the value, and arithmetic that
feeds none wraps as it always has, which `geng help refinements` says.

## LM38 · The simulation gate's JS recordings, recorded again

§LM12 and §LM13 left the `simulation` gate's recordings
(`harness/simulation/backend/recordings/`) stale. Each holds the command
the front end gave the backend, and that command holds `std/core`'s
sources. `proofs` changed those:
- §LM12's `String.split`;
- §LM21's `memberCounts` and `emptyHasNoMember`;
- the `@trusted` contracts of `Dict` and `Set`.

**What changed:** `hello` and `refused`, the two JS builds, are recorded
again on Beelink1 in WSL, with `harness/simulation/backend/record.sh`.
They differ from the old ones only in what `core` changed:
- the command;
- `core.String`'s, `core.Dict`'s and `core.Set`'s staged Core;
- the ownership manifest;
- the build's cache file.

**Measured:** `harness/simulation/check.sh` in WSL passes all but five of
its checks. Those include the two JS recordings, both their replays ("geng
make builds a program", "geng make refuses a call it cannot show"), and "a
recording of another project is refused". The five that fail are
`hello-beam`, `refused-beam` and `hello-native`, and their two front-end
replays. Their recordings are stale for the same reason, and recording
them needs `erlc`, `escript` and `clang`, which this WSL has not got. The
run stopped there (`record.sh`'s `run1/stdout`: no `erlc` ran).

**Still:** the three BEAM and native recordings, to be recorded again on a
machine with devbox's toolchain.

## LM39 · A product of one value past `Int`, by its least value

§LM37 left `(n * n) * n` past `Int` undecided. Its two factors, `n` and the
`n * n` code computed, cannot both pass √2³¹ with values of the integers,
so the wrap witness (`overflowOf`) found none.

**What changed** (`Goals.overflowOf`): when neither box gives a witness and
the product is made of one value, a witness is searched for directly.
`(n * n) * n` is `n` three times, once the sums code computed are followed.
- Either side of 0, the nearest value whose product is past `Int` is found
  by doubling and then halving, with each product and sum its factors'
  value.
- The solver is asked whether the facts allow that value.
- The values it gives, repaired (§LM37), must still hold the facts and put
  the product past `Int`.

`repairProducts` now reads a code sum's product terms from their factors,
where it read them from the model. `p[n*n]` is in no list, and was read as
0.

**Measured** (`corpus/refine/product-degrees`): `cubeOverflow`'s cube is
refuted at `n = 1291`, the least: 1291³ is 2,151,685,171 and 1290³ is
2,146,689,000. A new function, `cubeBelow`, has its cube refuted at `n =
-1291` for `n` from −2000 to 0, its square proved within `Int`. Its result,
`r <= 0`, is undecided: the checker knows that two values at least 0
multiply to one at least 0, but nothing of a negative cube's sign.

The gates:
- refine: the other 150 cases pass unchanged;
- the oracle 135/135, with 16,357 questions;
- the refine suite 318/0;
- fmt.

**The refine suite's failure (§LM37)** did not happen again. Five runs in a
row, their logs kept in WSL's `~/suite-runs/`, each pass 318/0 in 30 s.

## LM40 · The simulation gate's BEAM and native recordings, and devbox in WSL

§LM38 left `hello-beam`, `refused-beam` and `hello-native` stale. Recording
them needs `erlc`, `escript` and `clang`, which Beelink1's WSL had not got.

**What changed:**
- **Devbox in WSL.** Beelink1's WSL now has Nix 2.36.1, single-user, in a
  `/nix` that Gilbert made and gave to `gram`, and devbox 0.22.0 from
  nixpkgs. `devbox install` put `devbox.json`'s pinned packages in
  `.devbox/nix/profile/default`:
  - Erlang 27, with `erlc`, `escript` and `dialyzer`;
  - clang, gcc, Boehm GC and zlib;
  - node 22.23.2 and Z3.
  A stub that was there, one link `bin/node` to `~/geng-env/bin/node`, is
  kept at `~/devbox-profile-stub`.
- **The three recordings** are recorded again with that toolchain,
  `harness/simulation/backend/record.sh`. They differ from the old ones
  as §LM38's did: the command, the staged Core of `core`'s changed
  modules, the ownership manifest and the cache file. They also differ in
  what the tools wrote from those: the `.beam` files, the escript and its
  `.app`, and the native binary.

**Measured:**
- `harness/simulation/check.sh` passes all 74 of its checks;
- `reject/extern-erlang-*`, all 6, pass with `erlc` on the `PATH`. Two of
  them, `not-found` and `shadows-otp`, failed in WSL at every gate run
  since §LM29 for want of it.

## LM41 · A call's argument in parentheses, as code writes it

§LM35 left a measure's argument shown bare when its name has spaces:
`countBelow 3 the constructor at 101:18`, `Array.length range's result at
46:5`, `member (an element 10) the callback's answer at 121:48`.

**What changed** (`Show.asArgument`): an argument whose name has a space is
in parentheses, as code writes an argument, unless it is one parenthesized
group already (`isOneGroup`), `(Cons { head = 5, rest = Nil })`. It applies
in four places:
- a measure's atom, `Array.length (range's result at 46:5)`;
- a call's container argument (`callShown`);
- the name a code unfolding gives its call (`callArgShown`),
  `countBelow 3 (the constructor at 109:18)`;
- `member`'s and `Dict.member`'s container, `member (an element 10) (the
  callback's answer at 121:48)`.

A "with" list is sorted by name, and `(` sorts before a letter, so some
lines also changed places in their list.

**Measured:**
- refine: 29 cases moved, `core` among them, and `ring-buffer`'s
  `report.json` too. Each was recorded again. A script compared every
  goal's place and outcome with the last commit's: none moved;
- `compiler/help/proofs.md` quotes two of `checks/fallbacks`' lines and
  shows the new form;
- docs 64/64; the oracle 135/135, with 16,357 questions; the refine suite
  318/0; fmt.

## LM42 · A fold's invariant by induction over its turns

The register's sequence proof (puritty `docs/tmux-checks.md` TK3.4) asks
what `sendBytesPlain`'s result holds for every byte sequence. Its first
step is a fact about the fold that builds it: each byte makes at most one
run, so the result has no more runs than there are bytes. `core`'s folds
were read as loops (TO27.2, Dnene57), but nothing counted their turns. So
an invariant could not say how far a fold had got, and `sendBytesPlain`'s
step inferred `True`.

**What changed** (Dbee24):
- **The fold counts its turns** (`Calls.foldLoop`). The loop a fold is read
  as takes a second parameter, `the turns`: a `BigInt`, 0 at the start and
  one more each turn. The loop goes on while the turns are below the folded
  value's size: its `Array.length`, `Set.count`, `Dict.count` or
  `String.count`. A `BigInt` owes no range, so the counter adds no goal.
- **At the end, the turns are the size** (`knowAnswer`). When the loop
  answers, the turns are the folded value's measure. So what the
  invariant says of the accumulator against the turns, the result holds
  against the size. An invariant this makes true of itself, `the turns <=
  Array.length the folded value`, is not passed on as a fact
  (`selfEvident`).
- **Candidates against the turns** (`Loops.turnsCandidates`):
  - `c <= the turns` and `c == the turns`, for each container the
    accumulator holds;
  - the same for the sum of those containers, when there are two or more.

  A record accumulator's containers are its fields, one level down
  (`recordFields`). At the recursion, a record is substituted field by
  field (`Calls.substitute`'s record branch). The counter's own facts,
  `0 <= the turns` and `the turns <= Array.length the folded value`, are
  kept but not shown. Neither is a candidate naming the counter or the
  folded value among those a sum's wrap cost the loop: an author cannot
  write either name.
- **The probe walk merges at a loop's arguments** (`State.probeMerges`).
  D850's probe walk merges no branches, for cost. But a fold's step is
  usually a `case`, and with nothing merged its value at the recursion was
  unknown. The walk now merges the branches of an argument to a loop's own
  call, and nowhere else.
- **A named step is walked at the fold's call** (`Let.usesOf`). A `let`'s
  function with no signature, passed as a fold's step, counts as called
  there, with every argument. So it is inlined at the fold, as a direct
  call of it already was (Dnene56). A step let-generalized over a class
  (one with `x > 0` in it) is passed with a witness. It is not inlined,
  and is walked once where it is written, knowing nothing of its
  arguments.
- **An inner `case`'s branches reach its value** (`Cases.leaveBranch`).
  Take `pushLast x (if c then acc.runs else Array.takeFirst 0 acc.runs)`
  in a branch. Its argument is an atom the inner merge defines. The
  branch's facts about `takeFirst`'s result were dropped when the outer
  `case` merged, because they named that result and not the atom. The
  reach from a value now follows a definition to the atoms it reads.
- **`Array.mapAndKeepJust` promises at most one value for each element**,
  `@trusted` (Dbee25). It is `mapAndFlatten` over a callback that answers
  `[ v ]` or `[]`, and the checker does not count the callback's arrays.

- **Dbee24 · A fold counts its turns, and the probe walk merges where a
  loop is called.** Claude's, for Gilbert to see.
  - **Why a counter.** An invariant about how far a fold has got needs a
    name for it. The folded value's own measure is the fold's end, not
    its progress. A `BigInt` counter adds no wrap goal, and the end's
    equation (turns = size) is exact.
  - **Why only at a loop's arguments.** D850 measured 25 s against 3.3 s
    for merging everywhere in the probe walk over `core`. A loop's
    argument is where inference reads a value.
  - Measured over `core`, below.

- **Dbee25 · `mapAndKeepJust`'s length is trusted, not proved.** Claude's,
  for Gilbert to see. Proving it needs the length of `mapAndFlatten`'s
  result as a sum over its callback's answers. That is a measure over the
  elements, which the checker has no form for. The promise is the shape
  of the body, and `@trusted` reports it as not checked (§LM13).

**What it proves** (`corpus/refine/fold-induction`):
- `countUp`: `Array.foldl (\_ n -> n + 1) 0 xs == Array.length xs`, by the
  invariant `n == the turns`. `n + 1` is proved within `Int` too, since
  the turns are below the length. `countWrong`, the same claimed one
  more, is refuted at the empty array.
- `keepSome`: a step that pushes one or none is no longer than the array.
  `doubled`, which pushes two, is refuted, and its invariant `the turns <=
  Array.length acc` is the other way round.
- `atMostOne`: an `if` as the step's value keeps `0 <= n`, which only the
  probe's merge finds.
- `conserved`: a record of two arrays, each element going into one of
  them, keeps `Array.length acc.runs + Array.length acc.text == the
  turns`.
- `nested`: the same with an `if` inside a field, through
  `leaveBranch`'s definitions.
- `splitRuns`: `sendBytesPlain` in small, with its `closed` helper inlined
  at each call.
- `generic`: a step over a class is walked at its definition, and its
  goal is refuted there with `m = -1`.

And in puritty, on its `proofs` branch,
`sendBytesPlain : Int -> (bytes : Bytes) -> (r : Array String where
Array.length r <= Bytes.length bytes)` is proved.

**Other reports that moved:**
- `core`: four invariants are stronger, among them `String.split`'s
  `Array.Transient.length acc == the turns`, and `keepIfHelp`'s and
  `indexedKeepIfHelp`'s `Array.Transient.length acc <= len`. A script
  compared every goal with places removed, and no outcome moved;
- `trusted`: `indexOfLargest`'s fold keeps `the turns <= Array.length
  xs`;
- `checks/fold-step`: `grows`' sum `n + 1` cannot wrap now, so its open
  line is gone (9 checks hold, 0 open);
- a counterexample at a step's goal can list `the turns = 0`, as it
  already lists `Array.length (the folded value)`
  (`checks/products-in-context`);
- puritty's `Caps.fromUsage` keeps `Dict.count d <= the turns`.

**What it does not prove yet.** TK3.4's property itself, `deliver27 out ==
b`, needs a measure of the bytes tmux 2.7 would deliver, over sequences.
This is the step before it.

**Measured** (WSL on Beelink1, with the other gates running beside it
except where it says idle):
- refine 152/152, `fold-induction` new. `core-proved` and core-golden's
  three `deps.sha256` record the new `core`;
- the oracle 136/136, with 19,017 questions, up from 16,357. The programs
  that moved:

  | program | questions | build |
  |---|---|---|
  | `core` | 6,967 → 8,788 | 21.5 → 28.9 s |
  | `refine/core` | 4,603 → 4,758 | 15.0 → 13.6 s |
  | `refine/dict-set-elements` | 72 → 207 | 3.4 → 3.2 s |
  | `refine/array-made` | 76 → 146 | 3.3 → 3.2 s |
  | `refine/array-lengths` | 25 → 63 | 3.2 → 3.1 s |
  | `refine/array-elements` | 54 → 85 | 3.2 → 3.2 s |
  | `refine/named-callbacks` | 47 → 74 | 3.2 → 2.9 s |
  | `refine/nested-aliases` | 37 → 50 | 3.2 → 3.0 s |
  | `refine/trusted` | 10 → 33 | 3.7 → 8.4 s |
  | `refine/fold-induction` | new, 347 | 3.6 s |

- the cost D850 feared is not there. The `core` case was timed with the
  old and new checkers alternating, three runs each: 13.3 to 14.6 s
  before, 12.5 s each time after. `trusted`'s 8.4 s in the oracle was
  load: alternating, 4.8 to 5.1 s before and 4.7 to 5.0 s after;
- the baseline's gates, the commit before (§LM41) in WSL:
  - fail for want of a tool: `suites` (`vendor/` not set up), `embed`
    (no `go`) and `browser` (no Playwright);
  - `resolve`: two cases wrap their path at another column (open items);
  - `simulation`: 73/74. With two refine runs beside it, the search's
    6-second budget covered 473 of `each way a run ends`' 729 paths;
- docs 64/64; fmt, with the formatter's layout kept for `usesOf`'s test
  by naming `stepArity`;
- puritty's `Tmux.Command`: 18 goals, all proved or inferred, in 14 s.

**The suites, after the commit.** `vendor/` was set up in WSL over HTTPS,
since WSL has no SSH key and `vendor.sh`'s `git@` clone waited at the
host-key prompt. `npm ci` was run for `compiler-node-cli` and
`node-websocket`. Then 51/54:
- the refine suite failed its test that the fold's names are the
  checker's: `the turns` made them 10, not 9. Now it holds 10, with a test
  that a program's binder named `the turns` is reported. 319/0 on node,
  BEAM and native;
- `core-integration`'s "large concurrent array of tasks", a million 10 ms
  sleeps in under 2.4 s, took 3.9 s with other suites beside it. Alone it
  passed twice on the new build, and failed once and passed once on the
  old (open items);
- `toml` and `toml-conformance` need `vendor/toml-test`'s files and Go,
  which this WSL lacks.

**The simulation gate, after the commit**, alone: its five backend
recordings hold `std/core`'s sources, so `Array.geng`'s change moved them,
as §LM38's and §LM40's did. `record.sh` recorded them again: the command,
the staged Core of `core.Array` and the modules staged with it, the
ownership manifest, the cache file, and what erlc, escript and clang wrote
from those, 73 files. Then `check.sh` passed all 74 of its checks.

## LM43 · A measure that folds an array

§LM42 counted the runs `sendBytesPlain` makes, but not what they hold. A
claim that the runs send every byte once needs a measure of an array of
runs: the bytes each sends, added up. A measure was a `when` over a custom
type, an `Int`'s arithmetic, or one of `core`'s, and an `Array` is none of
those. So it is now a fourth kind: a fold of `core`'s over the array.

```geng
@measure
size : Array Run -> Int
size runs =
    Array.foldl
        (\r n ->
            if r.control then
                n + 1

            else
                n + Bytes.length r.bytes
        )
        0
        runs
```

**What changed** (Dbee26):
- **The canonicalizer accepts it** (`Canonicalize/Measure.hs`
  `checkFold`). A measure of one `Array` and an `Int` result must be
  `Array.foldl` or `Array.foldr` of a lambda of two names over its
  argument. The fold starts from a term, and the lambda's body is a term
  over its two names, or an `if` of such terms. The step may not call the
  measure (`MeasureRecursion`). Any other body is `NOT A MEASURE`, with
  the new problem `MeasureFold` (`corpus/reject/measure-fold`). A
  predicate may apply the measure to an `Array`, which `measures_` had
  refused, since `Array` is not declared in the measure's module.
- **The checker keeps the fold** (`Check.foldMeasureOf`,
  `MeasureDef.fold`): the step's names and body, the start, which end the
  fold grows at, the element's type, and whether the step is *additive*.
  A step is additive when it adds to what it has made a term of the
  element alone, under conditions of the element alone. `n + x` is, and so
  is `size`'s.
- **A predicate's call is an atom** (`Invariants.foldMeasure`):
  `size r` is the user measure's atom of `r`'s key, `Atom.foldAtom`.
  Nothing defines it there.
- **An element put at an end defines the new array's**
  (`Invariants.foldPushed`, from the `pushLast` and `pushFirst` effects).
  `pushLast` is `foldl`'s step, and `pushFirst` is `foldr`'s. The new
  array's atom is the step's value, read by `measureValue` with the element
  and the old array's atom. An additive step's holds at either end.
- **An empty array's measure is the start.** Of every fold atom a question
  reaches, `Array.length k >= 1 || m k == start` is a lemma, as `callLemmas`
  are (`Goals.gatherFrom`), and the cone opens the atom to the array's
  length (`Atom.foldOperands`).
- **An `if`'s array is each branch's** (`Cases.foldMerged`), where some
  branch's atom is defined.
- **At a loop's call** (`Calls.substitute`), a parameter's fold atoms, and
  a record parameter's fields', are replaced by the argument's.
- **Candidates** (`Loops.turnsCandidates`): each fold atom defined of a
  parameter or of a record parameter's field (by `definedAbout`), against
  the turns. The sums against the turns now take one term of each
  container: `size acc.runs + Array.length acc.text == the turns`, at most
  16 sums.
- **A fold atom is about its array** (`Facts.define`'s `about`,
  `Cases.leaveBranch`'s): a call's result fact in a branch, `closeText`'s
  `size r == size acc.runs + Array.length acc.text`, leaves the branch
  with the array.
- **`Bytes.fromUInt8s` says its length** (Dbee27).

- **Dbee26 · A measure of an `Array` is a fold of it, defined where the
  array is built.** Claude's, for Gilbert to see.
  - **Why a fold and not recursion.** An `Array` has no constructor to
    recur on. A fold is how code walks one, and its step at one end is
    exactly what `pushLast` or `pushFirst` adds, with no induction.
  - **Why the empty array's value is a lemma.** A definition is one per
    atom, and an array's atom is defined by what built it. The start holds
    of any empty array, whatever built it, so it goes with every atom.
  - **What it does not do.** No fact is known of an array the checker does
    not see built: `Array.map`'s result, a slice, a `filter`, an `append`
    (an additive measure would be the two summed, not built).
- **Dbee27 · `Bytes.fromUInt8s` promises its length.** Claude's, for
  Gilbert to see. `primFromArray`, the primitive under it, promises
  `Bytes.length r == Array.length arr`, as `primSlice` promises its, and
  `fromUInt8s` is proved from it. Without it, a run's text has no known
  length.

**What it proves** (`corpus/refine/fold-measures`):
- `pushed`: `total (Array.pushLast 5 xs) == total xs + 5`. `pushedWrong`,
  without the 5, is refuted with `total xs = -5`;
- `none`: `total [] == 0`;
- `merged`: `pushFirst` and an `if`'s array, `total xs + 4`;
- `sizes` and `sizesFirst`: records as elements, the step reading their
  fields;
- `ones`: a fold that pushes 1 each turn keeps `total acc == the turns`;
- `onesRecord`: `total acc.a + Array.length acc.b == the turns`;
- `pack`: bytes as runs, `size r == Array.length us`, by `size acc.runs +
  Array.length acc.text == the turns`, through `closeText`'s call in a
  branch. `packWrong` drops the text at a control byte, and is refuted.
  The claim is false, `[ 65, 1 ]` gives one byte. But the model it shows,
  one byte and an empty result, is one the weaker invariant allows, not
  one that runs.

And in puritty, on its `proofs` branch, `sendBytesPlain`'s runs are made by
`runsOf : (bytes : Bytes) -> (r : Array Run where runBytes r ==
Bytes.length bytes && Array.length r <= Bytes.length bytes)`, proved.
The runs send exactly the bytes there are. The fold is over the range now,
reading `Bytes.get i bytes` in the step, since `mapAndKeepJust`'s result
is only no longer than the range (Dbee25). `Bytes.get`'s promise makes
its `Nothing` branch unreachable.

**Other reports that moved:**
- `core`: `fromUInt8s`'s result, proved. `core-proved`, core-golden and
  the simulation recordings record the new `core`;
- the reject cases `measure-recursion` and `measure-not-own-type`, a
  sentence more each on arrays.

**What it does not prove yet.** TK3.4 asks what tmux 2.7 delivers of the
runs, the bytes in order. That is content, not counts: a fact about each
element, which a sum does not say.

**Measured** (WSL on Beelink1, one gate at a time):
- refine 153/153 in 931 s, `fold-measures` new: 16 lines, 10 goals
  proved, 4 invariants inferred, and `pushedWrong` and `packWrong`
  refuted. `core` is 846 goals, one more, all proved; `core-proved` and
  core-golden's three `deps.sha256` record it;
- the oracle 137/137, with 19,254 questions, up from 19,017: 235 are
  `fold-measures`', and `core` (8,788 → 8,789) and `refine/core`
  (4,758 → 4,759) one more each, `fromUInt8s`';
- no cost found. `timecore.sh`, the §LM42 checker (rebuilt at its commit)
  and this one alternating, three runs each: `core` 7.8 to 9.1 s before
  and 7.8 s each time after, `loops` 7.8 to 7.9 s and 7.8 to 8.0 s,
  `fold-induction` 7.8 to 8.0 s and 7.8 to 7.9 s. All three take the
  same time, so a run's fixed cost hides the checking itself;
- the reject cases `-f measure` on geng-hs 11/11, `measure-fold` new;
  the compiler's tests 571 examples, 0 failures;
- docs 64/64; fmt 272 items, no Core changed, once core-golden recorded
  `core.Bytes`;
- simulation 74/74, with its five backend recordings recorded again.
  `core.Bytes` is in each, and hello-beam's `geng_build` id hashes the
  build, so its `app.app` and `geng_rt.beam` move with it;
- suites 51/54, failing as at §LM42: core-integration's
  `large concurrent array of tasks` under load, and toml and
  toml-conformance without their corpus;
- not run: run, optimize, native, wire, cache, proto, resolve, own,
  quad, browser, beam, embed and scaling;
- puritty: `make` with the checker in 10 s, 867 report lines, 809
  proved, `runsOf` and `sendBytesPlain` among them, no errors; its tmux
  tests 171/171 in 50 s.

## LM44 · Content: what an array or bytes hold, element by element

A plan, 2026-12-26, its first step's solver layer (below, **Built
first**) and its second step, the predicate's side (**Built second**), a fold's
element (**Built third**) and measures that fold to a sequence (**Built
fourth**). §LM42 and §LM43 count: how many
elements, and a sum over them. TK3.4 asks what they are, in order.
`deliver27 (sendBytesPlain b) == b` is a fact about every byte tmux
writes, and a count says nothing about which.

**Asked:** Gilbert chose the checker's own reasoning over calling Z3
(Dbee28): "we have to keep it internal to Geng".

**Where the checker stands.** A predicate holds integers and conditions
(`help/refinements.md` "What a predicate may hold"). An array or `Bytes`
is read only through a measure: its length, `Array.member`, a fold of
§LM43. No predicate says `r == b` of two arrays, or what `r` holds at an
index. The solver is Omega's (§RF9) over linear forms of integer atoms,
with `or` split as the model asks (`Formula.valid`).

**The idea** (Dbee28): sequence facts are reduced to integer ones before
Omega sees them, by instantiating the few index terms a question reaches.
This is Bradley, Manna and Sipma's array property fragment ("What's
decidable about arrays", 2006) read for arrays with a length, in the
checker's own terms:
- **A read is an atom.** `at(s, t)`, sequence `s`'s element at the linear
  term `t`, is an integer atom, named as fold atoms are (§LM43), with `t`
  printed canonically.
- **Reads agree.** Of two reads of one sequence a question reaches,
  `t1 /= t2 || at(s, t1) == at(s, t2)` is a lemma, as the empty array's
  fold value is (§LM43): Ackermann's reduction of the read function.
- **Equality as a goal is proved at a fresh index.** `r == b` is owed as
  `Array.length r == Array.length b` and `at(r, w) == at(b, w)` for a `w`
  of its own with `0 <= w < Array.length r`. Proved for that `w`, it holds
  for every index, with no quantifier given to Omega.
- **Equality as a fact holds at every index read.** `a == b` known gives
  `at(a, t) == at(b, t)` for each `t` read of either, and their lengths.
- **What builds a sequence defines its reads**, recorded where the walk
  sees it, as `foldPushed` records a fold measure's:
  - `pushLast x a`: its length is one more, its read at `t` is `a`'s
    below `Array.length a` and `x` at it;
  - `append a b`: its read at `t` is `a`'s below `Array.length a`, else
    `b`'s at `t - Array.length a`, the `or` split as any is;
  - `slice lo hi a`, a prefix among them: `a`'s at `t + lo`;
  - `Bytes.fromUInt8s`, and `Bytes.toUInt8s`'s if it has one: the same
    reads;
  - `Bytes.get i b` and `Array.get i a` answering `Just v`: `v` is
    `at(b, i)`.
  A read of the built sequence asks reads of what it was built from; a
  read of a part is lifted to the whole as well, so that `a == b` read at
  `w` reaches the pieces either side was made of. The reads a question
  can reach are bounded, by depth, as the cone is (`Formula.cone`), and a
  question past it is undecided, not refuted.
- **Not decided, and why that is safe.** Sequence equations whose
  unknowns are sequences (word equations with lengths) are not known to
  be decidable at all. The checker never solves for a sequence. It reads
  the ones it has at finitely many indices, so a proof is sound. A
  refutation is reported only when every read was reached, since a model
  of fewer reads need not be one of sequences, and what instantiation
  misses is undecided.

**The predicate's side** (Dbee29, as proposed; built in step 2, below,
without `Bytes.append`, which `core` does not have, and with
`Bytes.fromUInt8s`):
- `==` and `/=` between two arrays of integers, or two `Bytes`, of the
  names a predicate may hold already;
- `Bytes.append`, `Array.append`, `Array.pushLast`, `Bytes.slice` and
  `Array.slice` applied to such names, as terms of a sequence;
- `Array.getProven i a` and `Bytes.getProven i b` as integer terms, with
  `i` in range owed as code owes it;
- a measure that folds to a sequence, §LM43's with an append for a step:
  `runText runs = Array.foldl (\r acc -> Bytes.append acc r.bytes)
  Bytes.empty runs`.

**For a fold** (§LM42): the element at turn `t` of a fold over `xs` is
`at(xs, t)`, and of a fold over `Array.range lo hi` is `lo + t`, so that
an invariant can say `acc == Array.slice 0 (the turns) xs`. Houdini's
candidates gain those equalities, of each sequence parameter against a
prefix of what is folded.

**The steps, in order**, each a checkpoint with its corpus case:
1. Reads, their congruence and equality by a fresh index, in the solver's
   layer, with `pushLast`, `append`, `slice`, `fromUInt8s` and `get`:
   `refine/sequence-content`, small functions proved and refuted
   (`pushLast x a`'s last element is `x`; an append's halves).
2. The predicate's side (Dbee29), in the canonicalizer and the checker,
   with reject cases for what stays refused.
3. A fold's element by its turn, and the prefix candidates: a copy by a
   fold proved equal to its input.
4. Measures that fold to a sequence.
5. puritty: `runsOf` keeps the bytes in order, `runText r == bytes`. The
   control run keeps its byte for this.
6. Then `deliver27` of a run against its bytes, which is a parser's
   model over a quoted text: the hardest, and the last.

The oracle checks every step's questions against Z3 as it does now, with
reads as Z3's own arrays, so that the reduction is held to a solver that
does not share it.

**Built first: step 1's solver layer** (`Geng.Refine.Sequence`, called
by the checker since step 2):
- `Def`: `Pushed`, `Appended`, `Sliced`, `Same` and `ReadAs`, each naming
  the sequence it made by its key; `readAtom` names a read,
  `at:<key>@<index>`, the index as `Lin.toString` prints it (since step 2,
  `Atom.seqRead`'s `at[...]`, the index encoded).
- `lemmas length defs asked`: from the reads asked, breadth first, every
  read reached down a definition and up to what a sequence is part of,
  each once by its atom; their lengths, their values, and each two reads
  of one sequence agreeing. `complete` is false when the reads ran past
  `readDepth` (6 definitions) or `readBudget` (96 reads), and a refutation
  then is undecided.
- `equal`: the goal, `length a == length b && (w < 0 || w >= length a ||
  at(a, w) == at(b, w))` for a `w` no fact names. No fact bounds `w`,
  since one would make the goal true of an empty `a` whatever `b` is.
  `differ`: the fact that two differ, at a `w` it asks to exist.
- What instantiation does not close: two appends in crossed orders,
  `a ++ b` against `b ++ a`. A read of each half lifts to both wholes at
  new indices, `w + length b - length a` and on, without end, so the
  question stops at the bounds, undecided.

**Measured** (the refine suite, `Test.Sequence`, 16 tests in 84 ms):
- proved: `pushLast x a` holds `x` at `a`'s length and `a`'s elements
  below; `Bytes.get`'s `Just` is the read through `fromUInt8s`; two appends
  of the same halves are equal; `append` is associative; an append's first
  half is a prefix of it; equal sequences pushed the same value stay
  equal; a prefix one longer is the prefix pushed its next element, the
  step a copying fold will need;
- refuted, every read reached: no element past the end; a different value
  pushed; a sequence against itself pushed; known to differ, one length,
  then differing with one thing appended to each;
- a model found where one exists: known to differ, but equal with
  different things appended;
- undecided: `append` commuted;
- the bounds: a chain of 6 pushes is reached whole, one of 8 is not;
- the suite 335/335 (319 before), on geng-hs, BEAM and native (below).

**Built second: step 2, the predicate's side** (Dbee29), in the
canonicalizer, the checker's reading of a predicate, its walk and its cone:
- **The canonicalizer.** `AST/Predicate.hs`'s `sequenceFunctions` lists
  `Array.append`, `pushLast`, `slice` and `getProven`, and `Bytes.slice`,
  `fromUInt8s` and `getProven`, with their arities. `Canonicalize/Type.hs`
  takes a call of one as a call (`RefinementSequenceArguments`, "SEQUENCE
  FUNCTION'S ARGUMENTS", for other arguments), lets a name of a `Bytes` or
  an `Array` of an integer type be read directly, and refuses a sequence
  anywhere but `==` and `/=` against another (`RefinementSequenceOperand`,
  "SEQUENCE IN ARITHMETIC"). The type checker holds both sides to one
  type, so an `Array Int` against `Bytes` is its `TYPE MISMATCH`, and an
  `Array String` read directly is still `REFINEMENT READS A NON-INTEGER`,
  whose text now says what sequences may do.
- **Names.** `Atom.Seq` is a sequence a predicate names: a key the walk
  knows (`s[a/<key>]`, `s[b/<key>]` for `Bytes`), or `pushLast`, `append`,
  a slice or `fromUInt8s` of others, written out in its name
  (`s[push/<x>/<s>]`), so a made sequence's definitions are read off its
  name with no state, as a call's atom is (`Sequence.defsOfName`). A
  named sequence's length is its measure's atom, `Array.length k`; a made
  one's is `len[<s>]`. A read is `at[<s>/<index>]`, `^UInt8` for `Bytes`.
- **`==` is a `Bool` atom.** `a == b` is `same[<a>/<b>]`, the pair in
  order, so that `b == a` is the same atom. `Sequence.Equal` defines it
  both ways: where it is 1 the lengths agree and every read reached of
  one is the other's; where it is not, the lengths differ or the two
  differ at `w[<atom>]`, an index of its own in range. Both are true of
  any two sequences, so the atom means the same as a goal, a fact, under
  `not` or in a `Bool` result, and no goal is rewritten for it: the goal
  `S == 1` is refuted only where the reads can differ at the witness.
- **The walk** (`Walk.Effects.sequenceMade`) records what `core`'s calls
  make, by the keys of their values: `Pushed` at `Array.pushLast` of an
  integer, `Appended` at `Array.append`, `Sliced` at `Array.slice` and
  `Bytes.slice`, `Same` at `Bytes.fromUInt8s`, and `ReadAs` at
  `getProven`, whose result is the read. A `ReadAs` is asked only once its
  sequence is reached, so a function's every read does not enter every
  question.
- **The cone.** An equality's and a read's atoms open to their sequences'
  lengths and integers, and a fact about an equality is filed under the
  lengths too (`Facts.sameFiledUnder`), so that a question about
  `Array.pushLast x b`, which reaches `Array.length b`, takes in `b == a`.
  `Goals.sequenceLemmas` gives the lemmas of the equalities and reads a
  question holds, through the walk's definitions and the names' own.
- **Bounds.** A refutation whose reads stopped at `readDepth` or
  `readBudget` is undecided, with that reason, as a product's is when the
  model is not one of products: `commuted`, `Array.append a b` against
  `Array.append b a`.
- **A slice in range.** A `Sliced` definition holds only where
  `0 <= lo <= hi <= length`, since `core` clamps a slice past the ends.
- **What is not built.** A predicate's `getProven` does not owe its index
  in range, as the plan had it. A read out of range is an atom no lemma
  constrains, so it proves nothing of the sequence, and as a goal it is
  refuted. `Bytes.get` and `Array.get` answering `Just` are step 3's.
- **Shown.** An equality is shown as code writes it, `xs ==
  Array.pushLast x xs`, in parentheses in a model, `(xs == r) = False`; a
  read as `Array.getProven 0 r`, and a made sequence's length as
  `Array.length (Array.pushLast x b)`.

**Measured, step 2** (`refine/sequence-content`, 14 goals):
- proved: an array the same as itself; a result equal to `pushLast x xs`
  as code made it; an append's halves, the first a slice of the whole; the
  first element read as `getProven 0`; the element a push put last and
  one below; a known `b == a` carried to `pushLast x b`; a `Bytes` equal
  to its whole slice and to `fromUInt8s` of its bytes; `a /= b` as a
  `Bool` from `b /= a`; an array pushed `/=` the array;
- refuted: an array pushed equal to itself; the first element of a push
  being the value pushed;
- undecided: an append against the commuted append;
- the refusals, `reject/refinement-sequence`: an order and arithmetic on
  a sequence, `pushLast` of one argument, an `Array String` compared;
  `reject/refinement-content` and `refinement-fields` re-recorded, the
  second now `SEQUENCE IN ARITHMETIC` for `m.items > 0`;
- the refine suite 342/342, `Test.Sequence` 23 with seven of an
  equality's atom: as a goal, refuted, its negation, a read carried,
  pushed alike, a known difference saying nothing of one read, and a
  predicate's name defining what it names;
- the gates, in the WSL dev copy: refine 154/154 in 961 s (153 and this
  case), its `predicate-grammar` case agreeing; oracle 138/138, 19,271
  questions (19,254 before); docs 64/64, once the help's example was split
  below 80 columns; fmt 272 items, no Core changed; `run` on geng-hs 442
  pass and 57 skip of 499; the compiler's tests 571 examples, 0 failures.
  Not run: suites but refine's, simulation, the other targets' `run`,
  native, beam and browser, none of whose inputs changed but the
  compiler's predicate grammar.

**Built third: step 3, a fold's element by its turn**, and the
accumulator's prefix:
- **The element is a read.** An `Array` fold's element is
  `Walk.Call.foldElementRead`'s `ReadAs`: `foldl`'s at `the turns`,
  `foldr`'s at `Array.length - 1 - the turns`, and an indexed fold's at
  `the index`. Each fold's element has a name of its own in `Table`
  (`an element`, `an element from the end`, `an element at the index`), so
  that a fold inside an indexed one reads at its own turn, never at the
  outer index that is still bound.
- **The candidate.** `Loops.candidates` offers, for each accumulator
  array, `acc == Array.slice 0 (the turns) (the folded value)` in a
  `foldl` and `acc == Array.slice (Array.length (the folded value) - the
  turns) (Array.length (the folded value)) (the folded value)` in a
  `foldr`. Each fold gets one: both assumed together read each other at
  new indices without end, and the step's question was undecided.
- **At a call.** `Calls.substitute`, which carries a candidate to a call's
  arguments, refused any atom naming a parameter inside it; a sequence's
  atom is now rewritten whole (`Atom.seqRewrite`), each key and integer
  inside it the argument's, so `acc`'s prefix at `the turns` is, at the
  recursive call, the pushed array's at `the turns + 1`.
- **`pushFirst`** defines its reads (`Sequence.PushedFirst`): `x` at 0,
  the array's at `t - 1` after.
- **Not built.** An accumulator that starts other than empty, `foldl
  (\x acc -> Array.pushLast x acc) start xs`, would need `acc ==
  Array.append start (Array.slice 0 (the turns) xs)`, a candidate naming
  the entry's argument; it is refuted today, by an invariant too weak, as
  a loop's result is wherever its invariant is. An indexed fold's copy is
  not proved: its index is a fresh value each turn, not the turns.

**Measured, step 3** (`refine/fold-content`, 5 goals):
- proved: a copy by `foldl` and `pushLast`, and by `foldr` and
  `pushFirst`, equal to what it copied; a copy's first and last elements
  the copied array's;
- refuted: a copy of `Array.dropFirst 1 xs` equal to `xs`;
- the refine suite 344/344, two of `pushFirst`'s reads;
- the gates, on the dev copy: refine 155/155 (963 s), oracle 139/139
  with 19,508 questions (485 s), docs 64/64, fmt 272 items with no Core
  changed, run-hs 442 pass and 57 skip of 499, cabal 571 examples with no
  failure; renaming the folds' element names moved no recording. Not run:
  the other gates of `gates.py` (`run` on every target, `native`, `beam`,
  `suites`, `simulation` and the rest), which this step's change to the
  checker alone does not reach.

**Built fourth: step 4, measures that fold to a sequence.** §LM43's
measure of an `Array` may answer a `Bytes` or an `Array` of integers:
- **What is allowed** (`Canonicalize.Measure.checkFold`): a fold from the
  empty sequence, `[]` or `Bytes.empty`, whose step is `Array.append`,
  `Array.pushLast`, `Bytes.fromUInt8s` or `Bytes.flatten` of two, of the
  step's names and their fields. `core` has no `Bytes.append`, and
  `Bytes.flatten [ acc, r.bytes ]` is the one `core` writes. Anything
  else is `NOT A MEASURE`, at the start or the step
  (`reject/measure-fold-sequence`, `reject/measure-step-sequence`), and
  `reject/measure-answer` and `measure-fold` are recorded again for the
  texts that say so.
- **The predicate's side.** The environment keeps each measure's answer as
  a type, not whether it is a `Bool` (`Env._measures`), so a module's own
  measure's call is typed as it answers, and `scopeSequence` takes a call
  of a measure that answers a sequence for one: `flat r ==
  Array.append (flat xss) ys` is a sequence's equality. A measure of such
  a call, `Bytes.length (text r)`, stays refused, as any measure of a call
  is.
- **The atom.** A fold measure's sequence of the array `k` is the named
  sequence `s[a/u:<measure>@k]` (`Values.foldSequence`), whose length is
  the fold atom (`foldKey`), from 0: `foldBase` says an empty array's is
  empty, as §LM43's says its sum is the start.
- **A push** (`Invariants.sequencePushed`) reads the step as a predicate's
  sequence term, the element its value and what the fold has made the old
  array's sequence, and defines the new one `Same` as it. `Bytes.flatten`
  of two is `Atom.SeqAppend`, of `Bytes` when its first part is.
- **The cone** keeps the definitions of atoms that only the sequences'
  lemmas name (`Goals.gatherFrom`'s `sequenceDefined`): the old array's
  measure's length, which the goal does not name and its base fixes.
- **Shown.** A fold measure's key is shown as code writes it, `flat xss`,
  in a model and a sequence (`Show.keyDisplay`).
- **Not built.** A fold to a sequence through a loop's turns: no candidate
  names the measure of an accumulator against a prefix of what is folded,
  which step 5 needs. A step under an `if`. `pushFirst` and `foldr` of
  such a measure.

**Measured, step 4** (`refine/fold-sequence`, 8 goals):
- proved: a push's flattening the old one's and the element appended;
  one pushed onto the empty array, the element; through two calls of the
  first; an empty array's `text` empty; one run's `text` its bytes; of
  two runs, the first's bytes first;
- refuted: a push's flattening the old one's, at `flat xss` empty and
  the new one's of length 1;
- undecided: two runs' `text` the first's bytes, false where the second
  run's are not empty, its reads not ending within the bounds;
- the refine suite 346/346, `Test.Sequence` 27, an append's being `Bytes`
  or not;
- the gates, on the dev copy: refine 156/156 (969 s), oracle 140/140
  with 19,516 questions (495 s), docs 64/64, fmt 272 items with no Core
  changed, run-hs 444 pass and 57 skip of 501 with the two new reject
  cases, cabal 571 examples with no failure; no other recording moved
  beyond `reject/measure-answer` and `reject/measure-fold`, whose rules'
  texts grew. Not run: the other gates of `gates.py` (`run` on the other
  targets, `native`, `beam`, `suites`, `simulation` and the rest). The
  canonicalizer's change reaches only measures, which emit no code, and
  run-hs holds their reject cases.

**Built fifth: step 5, where reads come from, and where it stopped.** The
goal was puritty's `runsOf`, `runText r == bytes`; it is not proved, and
what it needed beyond step 4 is built:
- **`Array.range`** (`Sequence.Ranged`): its element at `t` is `lo + t`.
- **An array written in place** (`Walk.Call`'s `EArray`): each integer
  element a `ReadAs` at its index, `[ u ]` holding `u` at 0.
- **`get`** (`Sequence.Got`): `Bytes.get i b` is `Just` exactly where `0 <=
  i < Bytes.length b`, and `Array.get i a` also where `-length <= i < 0`,
  since a negative index counts from the end, as each one's refinement
  says; the payload is the element at `i` where `i` is not negative. A
  negative index's payload, the element at `i + length`, is not said. It
  is a definition of the sequence, so only a question that reaches its
  elements asks it: stated as two facts at every `get`, it had moved four
  `checks` recordings and left a product in `checks/products-in-context`
  open, and, said only for `0 <= i`, it proved `is-just`'s `wrong`, which
  is wrong, a case the corpus caught.
- **A `case`'s merge keeps content** (`Cases.sequenceMerged`,
  `Sequence.Agree`): where a container measure's or a fold measure's
  branches make it two ways, the value chosen agrees with the branch's
  under its condition. `Agree` has no witness of its own: merges as
  `Equal`s, each read at the other's witness, ran past the reads' bounds.
- **What a branch learned stays** (`Cases.leaveBranch`): a refined call's
  sequence result, and a fold measure's length, are kept under the
  branch's condition when it is left, as a measure's facts were.
- **Through a call** (`Calls.substitute`): a fold measure's sequence of a
  parameter is the argument's, `items acc.runs` the caller's.
- **The loop's candidate** (`Loops.contents`): for an accumulator whose
  fields a measure or a sequence equality names, `items acc.runs ++
  acc.text == Array.slice 0 (the turns) xs`, against each container the
  step reads that has a length measure.
- **The cone** (`Goals.regrow`): a question with sequence atoms takes the
  facts of the sequences its lemmas name, and of the equalities that name
  a sequence it reads, and a fold element's read whose value it reaches.
- **The reads' order** (`Sequence.reach`): what the definitions give, an
  `Equal`'s witnesses, is reached before what the question asks, so that
  the bound on reads is not spent first on the question's own.

**Why `runsOf` stops.** With all of it, the loop's step for the contents
candidate is still undecided. Z3, given the question the checker asks
(`z3q.py`, query 34), says unsat: the facts are there. The checker's
solver splits each disjunction in turn, and the lemmas of appends, slices
and merges are disjunctions: at `branchBudget` 1024 it stops undecided,
and at 65536 it did not prove the probe in 9 minutes. What would decide
it is a solver that learns from a refuted branch which choices made it,
clause learning over the Omega tests, or questions split so each is
small; the first is built in §LM45, which proves it. The `Bytes` form
needs more:
`Bytes.flatten [ a, b ]` in a predicate, and `Bytes.length` of a
measure's call, are refused; the first is built in §LM46, which proves
puritty's.

**Measured, step 5** (`refine/sequence-sources`, 14 lines):
- proved: both branches of `closed`, the runs' items the old ones' and the
  text; `control`, through `closed`'s promise and `[ u ]`; `controlField`,
  the same through a record's fields and a `let`; `literalRead`, an array
  written in place; `rangeRead`, `Array.range`'s third element; `atIndex`,
  `Array.get` in range answering the element, both branches; the branch
  of `closedWrong` that pushes an empty run;
- refuted: `closedWrong` where it drops the text; `runsOf`, its invariant
  only the lengths' (`the turns <= Array.length xs && Array.length
  acc.text <= the turns`, inferred), the contents candidate's step
  undecided;
- moved: `fold-content`, `fold-sequence` and `sequence-content`, each a
  refutation still, with a larger model: the question's cone now holds the
  facts of the sequences its lemmas name, a `case`'s agreement in
  `copiedWrong`, `ys`'s length and `x`'s value in the others;
- the refine suite 351/351, `Test.Sequence` 32, five of `get`'s answer;
- the gates, on the dev copy after main's merge: refine 157/157 (1028 s,
  969 s at step 4); oracle 141/141, 19,581 questions (542 s); docs 71/71;
  fmt 277 items, no Core changed (2216 s), once `geng fmt` had sorted
  `Atom.geng`'s exports and spaced `Effects.geng`; run-hs 454 pass and 60
  skip of 514; cabal 571 examples, 0 failures. Not run: the other gates of `gates.py`, which a change to the
  checker alone does not reach.

- **Dbee28 · Content is the checker's own reasoning, reduced to Omega.**
  Gilbert's, 2026-12-26. Z3 checks it in the oracle gate and is never
  called by the checker. Reads are atoms, instantiated at the index terms
  a question reaches; a goal's equality is proved at a fresh index.
- **Dbee29 · What a predicate may say of content.** Claude's, proposed,
  and Gilbert's "you may proceed", 2026-12-26: sequence `==` and `/=`,
  `Array.append`, `pushLast`, the slices, `Bytes.fromUInt8s` and
  `getProven` in predicates, and measures that fold to a sequence (step
  4). `==` of two sequences is a `Bool` atom of its own, defined both ways
  (step 2, below), so that no goal is rewritten for it.

## LM45 · The solver learns which choices a failed branch failed by

§LM44's step 5 stopped at `runsOf`'s loop step: Z3 found the checker's
question unsat, and the checker's solver did not, at a budget of 1024 tests
or of 65536. `Formula.decide` splits the `or`s the Omega test's values
break, one at a time, each alternative under the ones before, and a branch
that failed said only that it failed. A failure that does not depend on the
last `or` split was found again under each of its alternatives, and under
each alternative of every `or` split before it: the appends', slices' and
merges' lemmas are `or`s, and a question with a dozen of them that its
contradiction does not need walked their combinations.

- **Dbee30 · The solver learns from a failed branch.** Gilbert's,
  2026-12-27, of three ways on: clause learning in the solver, splitting
  the step's question by branch, or step 6. It stays the checker's own,
  inside Geng (Dbee28).

**Built** (`Formula.decide`, `test`, `conflict`, `contradicts`):
- **Which choices.** Each branch knows its path, the alternatives chosen
  above it. When it fails, `conflict` leaves each choice out in turn, from
  the last, and keeps it out where the rest still contradict the start, by
  propagation or one Omega test with no split (`contradicts`). What is left
  is the branch's core. A test the budget does not allow leaves a choice
  in, which is sound: any set of choices that contradicts is one.
- **Backjumping.** When the core of a branch does not hold the alternative
  just tried, every other alternative of that `or` fails by the same
  choices, and the `or` fails at once with that core, untried. When it
  does, the `or`'s core is its alternatives' cores without them. (Not
  always: an `or` a choice brought or cut down fails by that choice too,
  which §LM46 found and fixed.)
- **Learning.** A core of at most `learnedLength`, 6, choices is learned as
  the `or` of their negations, which follows from the start alone; the
  latest `learnedMost`, 64, are kept, and the `or`s split after it are
  tried with them. They go before the problem's own `or`s, so that a split
  takes those first and the search's order is what it was.
- **Propagation reads an inequality** (`knownOf`, `settle`): an alternative
  `l >= 0` that the comparisons hold is true, and one whose negation, `-l -
  1 >= 0`, they hold is false, so a learned clause whose choices are on the
  path settles with no test.

**Measured:**
- `refine/sequence-sources`' `runsOf` is proved: the loop's invariant
  adds the contents candidate, `items acc.runs ++ acc.text ==
  Array.slice 0 (the turns) xs`, inferred, and the result follows, at the
  budget of 1024 tests. The case alone takes 88 s, 25 s before. Its comment
  and recording say so; no other case moved.
- `Test.Formula` gains one: twelve `or`s a contradiction does not need,
  each broken by the first values, put after the one it does, is proved in
  at most 100 tests, where the old search answered undecided. The chain of
  60 names of §WR18 takes 5 tests, not 4, the core's test; its bound is 6.
  The refine suite is 352/352.
- the gates: refine 157/157 in 1160 s (1028 s at step 5); oracle 141/141,
  19,587 questions against Z3, in 596 s; suite-refine 352/352; docs 71/71;
  fmt 277 items with no Core changed; run on geng-hs 454 pass, 60 skip of
  514; the compiler's cabal tests 571 examples, 0 failures. The rest are
  not run here: the change is the checker's solver alone, and no other
  gate reads it.

What it does not do: a core is found by leaving choices out one at a time,
a test each, where an Omega test that named the comparisons it used would
give it at once; and a learned clause is read only by propagation's
syntactic match, not as a comparison the Omega test takes.

## LM46 · `runsOf` on `Bytes`: a predicate joins two by `Bytes.flatten`

§LM45 proved `refine/sequence-sources`' `runsOf`, on an `Array Int`.
puritty's own (`Tmux.Command.runsOf`, `docs/tmux-checks.md` TK3.4) is on
`Bytes`, and §LM44 named what it lacked: a predicate could not say that a
run's bytes follow the ones before, since `core` has no `Bytes.append` and
the join code writes, `Bytes.flatten [ a, b ]`, holds an array, which no
predicate read. Gilbert asked for it on 2026-12-27, after §LM45.

**Built:**
- **The grammar** (`AST/Predicate.hs`, `Parse/Type.hs`,
  `Canonicalize/Type.hs`). `Bytes.flatten` is one of
  `sequenceFunctions`, of one operand, and a measure's argument may be an
  array written in place, each entry a chain (`callOperand`,
  `arrayOperand`). The canonicalizer reads the array only as
  `Bytes.flatten`'s, of exactly two, each a predicate's term: `[ a ]`, a
  name, or three are `SEQUENCE FUNCTION'S ARGUMENTS`
  (`RefinementFlattenArguments`), and an array anywhere else is `NOT READ
  IN A REFINEMENT`, as before (`reject/refinement-sequence` records the
  three). The walks over a predicate (`bareNames`, `throughRecord`,
  `throughField`, `renamePredicate`, `predicateLocals`, `foldExponents`,
  `checkShape`, and the type checker's `renameLocal` and `atInt`) go
  into an array. The formatter's parser (`Compiler.Parse.Type`,
  `arrayOperand`) reads it as a call's argument, and its printer
  (`Formatter.Logical.InsertTypes.predicateNodes`) lays it out as an array
  written on one line.
- **The checker.** `seqTerm` read `Bytes.flatten` of two already, for a
  fold measure's step (§LM44, step 4). `unfoldMeasures`
  (`Check/Invariants.geng`, `rewriteMeasures` and `assumeRead`) now goes
  into an array, so `runText runs` inside one is the measure's sequence; it
  was left a call, and the predicate unread ("not checked"). A join of two
  `Bytes` is shown as code writes it, `Bytes.flatten [ a, b ]`
  (`Show.sequenceShown`), where it was shown `Array.append a b`.
- **Dbee31 · The branch budget is 2048.** Claude's, 2026-12-27, measured.
  With §LM45, `runsOf`'s step on `Bytes` (`refine/sequence-bytes`) is
  proved at 1536 tests and undecided at 1024; Z3 says the question is
  unsat. The read limits are not what stops it: at a read depth of 8 and a
  budget of 384 reads it was still undecided at 1024 tests, and at the
  standard 6 and 96 it is proved at 1536. Each `Bytes` term is one layer
  deeper than an `Array`'s, `Bytes.fromUInt8s` of the text, and §LM45's
  shrinking spends a test for each choice of a failed branch. `branchBudget`
  is 2048, the power of two above what was measured; only a question the
  checker does not decide spends more. Measured first on §LM45's search,
  with the soundness bug below, and again after its fix: the same, undecided
  at 1024 and proved at 1536. `refine/sequence-sources`' `runsOf` is still
  proved at 1024, as §LM45 measured.
- **puritty** (`Tmux.Command`): a control run carries its byte,
  `Bytes.fromUInt8s [ u ]`, where it carried `Bytes.empty`; the measure
  `runText` folds the runs to the bytes they send,
  `Bytes.flatten [ acc, r.bytes ]`, in place of `runBytes`, which counted
  them; and `runsOf` promises `runText r == bytes && Array.length r <=
  Bytes.length bytes`, through two functions with promises of their own,
  `closedRuns` and `controlRun`, as `refine/sequence-sources` has.
  `sendBytesPlain` sends the same commands: a control run is still sent by
  its key's name.
- **A soundness bug in §LM45, fixed** (`Formula.Marked`, `propagateMarked`,
  `test`). The refine suite's random problems (§WR18's, of several `or`s
  of `and`s, each answer held to a search of the box) found, at seed
  952006333, five `or`s answered unsat that `x = 1, y = -1, z = 0`
  solves. §LM45 took an `or` whose alternatives all failed to fail by
  their cores alone, the choice just made taken out. That holds of an `or`
  of the start, or one learned, which hold by the start. It does not hold
  of two others:
  - an `or` a chosen alternative brought, a `/=`'s two sides or an `or`
    inside it, which holds only by that choice;
  - an `or` propagation cut down, an alternative dropped because the
    choices above made it false.
  Either fails by choices its alternatives' cores do not name, and the
  search jumped back past one of them, leaving its other alternatives
  untried: a solution was missed, and an unsat answer is a proof. Each
  `or` of the search now carries what it holds by (`Marked`): `deps`, the
  choice that brought it, and `dropped`, the alternatives propagation took
  out. An `or` whose alternatives all fail fails by their cores, its
  `deps`, and, for each alternative dropped, the choices that make it false,
  found as `conflict` finds a core, leaving each out where the rest with
  the alternative still contradict (`reasonOf`). What the one alternative
  left of an `or` brings, taken into the comparisons, is put down to every
  choice above, as nothing finer is kept. A single alternative's core
  without the choice just made is still a jump back, which is sound of any
  `or`, and the clauses learned are still the negations of cores
  `contradicts` showed. Putting every exhausted `or` down to every choice
  above, the first fix tried, is sound too, and lost both `runsOf` proofs,
  `refine/sequence-sources`' and `refine/sequence-bytes`', at 2048 tests:
  §LM45's proof of the first leaned on the unsound jumps. With the reasons
  found, both are proved again, and puritty's; `sequence-bytes`' probe
  takes 104 s (63 s before the fix), `sequence-sources`' 132 s (88 s), and
  `Tmux.Command` 112 s (87 s). The problem is a known answer
  in `Test.Formula`, answered unsat before the fix and solved after; the
  suite, 353/353, passed seven runs at seven seeds. The oracle had not met
  it: its 142 programs agree with Z3 before the fix and after.

**Measured:**
- puritty's `runsOf` is proved, with the invariant `the turns <=
  Bytes.length bytes && Array.length acc.runs <= the turns &&
  Array.length acc.text <= the turns && Array.length acc.runs +
  Array.length acc.text <= the turns && Bytes.flatten [ runText acc.runs,
  Bytes.fromUInt8s acc.text ] == Bytes.slice 0 (the turns) bytes`,
  inferred; `closedRuns`, `controlRun` and `sendBytesPlain` are proved.
  `Tmux.Command`'s report is 23 lines, 17 proved and the rest inferred, in
  112 s; puritty's tmux tests pass, 171; `geng fmt` leaves the file as it
  is.
- `refine/sequence-bytes`, new: `closed`, `control` and `runsOf` proved,
  `controlDropped`, whose control run sends nothing, refuted.
- Written inline, as one step with no `control` of its own, the same loop is
  still undecided at 2048 tests (measured before the fix below; it can only
  decide less after it): Z3 finds the inline question sat, so what
  it lacks is facts, not search. A step's call with a promise names the
  sequence the step makes; inline, the push of a run onto `closed`'s
  result is two layers the reads do not reach together.
- the gates, after the soundness fix: refine 158/158 in 1337 s (1160 s at
  §LM45, 1222 s at this step before the fix), `sequence-bytes` new and
  `errors` re-recorded, its message naming the budget, 2048; oracle
  142/142, 19,651 questions against Z3, in 754 s; suite-refine 353/353,
  four runs at four seeds after the fix and seven of the coarser fix;
  run on geng-hs 454 pass, 60 skip of 514, with `reject/refinement-fields`
  and `reject/refinement-sequence` re-recorded, the message on a sequence
  naming `Bytes.flatten [ a, b ]`. Before the fix, which changes
  `Formula.geng` alone: docs 71/71 in 793 s; fmt 277 items with no Core
  changed, in 2287 s; the compiler's cabal tests 571 examples, 0 failures.
  The rest are not run: the change is the predicate's grammar, the
  checker and the formatter's reading of a predicate, which no other gate
  reads.

What it does not do: an array in a predicate is read only as
`Bytes.flatten`'s, of two; `Bytes.length` of a measure's call,
`Bytes.length (runText r)`, is still refused, so `runText r == bytes` and
`Bytes.length bytes` are related only through the equality's own length
lemma.

## LM47 · `@proofBudget`: a definition's own budget

Dbee31 made the branch budget 2048, measured on `runsOf`'s proofs. Gilbert
asked on 2026-12-27 whether a user should be able to raise it: a program can
meet a question nobody measured, one past 2048 that more tests would decide.
A number in the compiler cannot be raised from a program, and an environment
variable raises it for every definition of every package in the build, and
for one build only, so a package's proof would hold on one machine and not
on the next.

- **Dbee32 · A definition may give its questions more tests, by
  `@proofBudget(n)`.** Gilbert's, 2026-12-27: the name, and the number a
  count of Omega tests, the unit `GENG_REFINE_PROFILE` already counts in
  (`m4-investigate.md` I1). It is written in the source, so it travels with
  the package and every build checks the same. It is per definition, as a
  question is asked of one; a module's or a package's would raise every
  definition's for the one that needed it. `n` is from 1 to 65536, 32 times
  the default: past that, a question the checker cannot decide could keep a
  build searching for hours, and a function of its own with the fact as its
  refinement is the better way to decide it. It can be lowered as well as
  raised, which a test of a budget needs.

**Built:**
- **The grammar** (`Parse/Declaration.hs`, `chompBudgetArg`). The attribute
  is `@proofBudget(n)`, `n` a whole number, decimal or hex, on a row of its
  own before an annotated value, or before `@candidate` or `@lemma` and
  then one (`Decl.Budgeted`, the declaration it is on). Anything else after
  it is `MISPLACED ATTRIBUTE` (`AttributeProofBudgetNotOnValue`), a fraction
  or no number `UNFINISHED ATTRIBUTE` (`AttributeBudget`).
  `Parse.Module.proofBudgets` collects them, `Src._proofBudgets`.
- **Canonicalization** holds `n` to its range (`Canonicalize.Module.
  proofBudget`, `mostProofBudget`): outside it is `PROOF BUDGET OUT OF
  RANGE`, with the number and the range. `Can._proofBudgets` maps each name
  to its `n`.
- **Core**: `_moduleProofBudgets`, a `ProofBudget` of a name and its tests,
  sorted by name, field 25 of `Module` (`schema/geng/core/v7.proto`,
  `repeated ProofBudget proof_budgets = 25`, a message of `name = 1` and
  `tests = 2`): a pure addition at an unused tag, so the version stays 7,
  and a module with none writes no byte. The reader refuses an entry that
  is not a binding of the module, out of name order, named twice, or out of
  range. `Core.Pretty` prints them as `-- proof budgets`. Owing's cut keeps
  the ones it keeps the bindings of. `internal/core-wire` reads and writes
  it (`Core.ProofBudget`, `proofBudgetOf`, `emitProofBudget`,
  `ProofBudgetNotABinding`, `ProofBudgetOutOfRange`), and `V7.geng` is
  `geng generate protobuf`'s from the schema. `harness/wire.py`'s unknown
  field moves to 26.
- **The checker.** `Formula.validCountedWithin`, `validWithin` and
  `satisfiableWithin` take the budget; `validCounted`, `valid` and
  `satisfiable` are them at `branchBudget`. `State` carries `budget`, the
  one of the definition being walked, set by `Check.walkAll` for each
  top-level definition, and `budgets`, each definition's by name: `solve`
  asks a question with its definition's, and otherwise the walk's, so an
  obligation raised after a definition's walk keeps its definition's.
  Every question of the walk takes it: `solve`'s tries, `productBounds`
  (`productBoundsWithin`), `fixedFactors`, `nearer` (`nearerWithin`), a
  loop's invariant (`Loops.infer`, `minimal`), `unreachableHere`,
  `overflowOf` and `knowOneOf`. Two take the default still: `selfEvident`,
  a formula valid with no hypotheses, and `Semver.implies`, which compares
  two versions' refinements and has no definition's budget to use.
- **The message.** An undecided question's reason, past its budget, names
  the budget it had and says what gives more: "I cannot decide it: the facts
  here need more cases than I try for one question (2048 tests). A test of
  the values it is about just before it, or a function of its own with the
  fact as a refinement, can settle it. Failing those, `@proofBudget` above
  the definition gives each of its questions more tests, up to 65536." It
  was the one reason worded apart (`Error.geng`'s `reason == ""`), and is
  now one of `undecidedReason`'s. `GENG_REFINE_PROFILE`'s header says a
  question's budget is 2048 "or its definition's @proofBudget".
- **The formatter.** `Compiler.Parse.Declaration` reads the attribute
  (`ProofBudget_`, `budgetParser`) and keeps `proofBudget = Just { tests,
  nextAt }` on the value, `tests` as written; `MakeLogical.attributeOf`
  writes it as a row of its own above the rest (`attributesAt`);
  `Compare` and `geng generate ast`'s JSON (`"proofBudget"`, with
  `corpus/ast` re-recorded, the version kept at 1 as §LM13 and §LM20 kept
  it) carry it, and the CLI's `ShiftPositions` moves its `nextAt`. The
  fuzzer's generator (`gen-random.py`, `budget_rng`) writes one above some
  signed values, candidates and lemmas.
- **Help**: `refinements.md`'s "More tests for one definition:
  `@proofBudget`", which says to try a test or a helper's promise first,
  since a budget only lets a question take longer; its error example and
  profile paragraph, which still said 1024, say 2048.

**Measured:**
- `refine/proof-budget`, new: eight values, each an `if` of 0 or 1, summed
  and promised to be at least 0. Seven are proved within the default (2,363
  tests for all seven's questions). Eight are undecided at 2048 (6,737 tests,
  every retry included) and proved under `@proofBudget(3000)` and
  `@proofBudget(4096)` (5,190 tests), and nine under `@proofBudget(16384)`
  (a probe, `pbsum`). The case has seven, eight, and eight under
  `@proofBudget(4096)`; `errors.txt` holds eight's one error, the message
  above.
- `Test.Formula`: the same eight at the formula layer are undecided within
  16 tests, having taken the 16, undecided within 2048, and proved within
  4096, past 2048; `validCounted` takes what `validCountedWithin
  branchBudget` takes.
- A budget lowered can turn a proof into a refutation, not only an
  undecided answer: rt7's `runsOf` (§LM46's probe), under
  `@proofBudget(1024)`, keeps only its loop's length invariant, `the turns
  <= Bytes.length bytes && Array.length acc.text <= the turns`; the
  contents conjunct's step is undecided within 1024 tests, and the result,
  `runText r == bytes`, is then refuted from the facts left, in 45 s. A
  global `branchBudget` of 1024 (`try.sh 6 96 1024`) gives the same lines,
  word for word: §LM46's "undecided at 1024" was the step's, and the result
  was refuted. At 2048, restored, the invariant has all three conjuncts and
  the result is proved, in 104 s. A refutation is only ever of the facts the
  checker kept.
- the gates: wire, against the second codec, its unknown field now 26, in
  889 s; proto 32/32; core-golden 277 items, no Core moved, since a module
  with no budget writes no byte; refine 159/159 in 1370 s, `proof-budget`
  new and `errors` re-recorded; oracle 143/143, 19,674 questions against
  Z3, in 775 s; run on geng-hs 456 pass, 60 skip of 516, with the two new
  reject cases, `reject/proof-budget-misplaced` and
  `reject/proof-budget-range`; the compiler's cabal tests 571 examples, 0
  failures; fmt-fuzz 8 of 8 fuzzers, 0 findings, since the syntax changed.
  docs failed at first on `help/width`: `@proofBudget`'s example signature
  is 91 columns, and the formatter keeps a refinement on one line, so it is
  in `WIDE_SOURCE` with the others; then 71/71 in 640 s. fmt failed at
  first on four sources of this change not formatted; formatted, it is 277
  items with no Core changed, in 2220 s, and suite-refine (357/357) and
  `proof-budget` were run again after. suites: refine 357, compiler 570,
  format 409, format-cli 92, each count moved by the new tests
  (`harness/suites.py`). The rest are not run: the change is the grammar,
  Core's one new field, the checker and the formatter, and no other gate
  reads a budget.

What it does not do: a budget is a definition's, not a question's or a
module's; a `@proofBudget` on a local definition, a type or a port is
refused. It changes how long a question may take, never what is proved:
the same question is proved or not at every budget past the tests it takes.

## LM48 · The length of a sequence a predicate makes

§LM46 left `Bytes.length` of a measure's call refused: a predicate could
say `runText r == bytes` but not how long `runText r` is, so a length
was known only through that equality's own lemma, and a function that
pushes a run could not promise what the push adds. Gilbert asked for it on
2026-12-27, after §LM47.

- **Dbee33 · A length in a predicate may be of a sequence the predicate
  makes.** Claude's, 2026-12-27, asked for by Gilbert. `Array.length` and
  `Bytes.length` take, beside a name or a field, a measure's call that
  answers a sequence, `Bytes.length (runText runs)`, or what `core`'s
  sequence functions make, `Array.length (Array.pushLast x xs)`. It is read
  as the sequence's own length atom, the one its definitions already say
  (§LM44), so nothing new is assumed: a push is one longer, an append as
  long as its parts, a copy as long as what it copies, a slice in range as
  long as its range. A length of something that is no sequence, an element,
  is `NOT A SEQUENCE IN A REFINEMENT`; of a function that is no measure,
  `NOT A MEASURE`, as before.

**Built:**
- **The canonicalizer** (`Canonicalize/Type.hs`, `isCall`). `Array.length`
  or `Bytes.length` of a call, through parentheses, canonicalizes the call
  as a predicate's term and keeps it where `scopeSequence` says it is a
  sequence; otherwise `RefinementLengthNotSequence`, `NOT A SEQUENCE IN A
  REFINEMENT`, which names what a length may be of. It was
  `RefinementArgumentNotName`, `NOT A NAME IN A REFINEMENT`. Neither
  parser changes: both read a call's argument in parentheses already.
- **The checker.** `Check.Predicate.term`, for a `core` length whose
  argument is no name, takes `seqTerm` of it and its `Atom.seqLength`: a
  named sequence's `Bytes.length k`, a made one's `len[`. A fold measure's
  call is a name already when `term` reads it (`unfoldMeasures`), its
  value the fold's sequence.
- **A question about lengths alone reaches their definitions.**
  `Sequence.lemmas` starts from a question's reads and equalities, so one
  that names only lengths had none, and `pushLen` below was refuted.
  `Sequence.lengthReach` starts from each sequence whose length a question
  names (`Atom.lengthSequence`: a `len[`, or a fold measure's sequence,
  `Bytes.length u:…@k`; a plain value's length is not one) and follows each
  definition of a reached sequence to the sequences it is made of, giving
  what each says of lengths: `Pushed`, `PushedFirst`, `Appended`, `Sliced`
  and `Same` theirs, and `Agree` and `Equal` that where they hold the two
  lengths agree; a read's, `get`'s and a range's say nothing of a length.
  It is bounded as reads are, `readDepth` definitions and `readBudget`
  sequences, and a question past the bounds is incomplete, so a refutation
  by it is undecided. `Goals.sequenceReach` adds its lemmas to the reads'.
- **Help**: `refinements.md`'s list of what a predicate may hold names the
  lengths and the new error, and its fold measure section, which said
  `Bytes.length (text r)` is refused, has `textLonger`, a push that never
  shortens the text, proved (checked in a probe; the page's examples are
  not compiled by a gate).

**Measured:**
- `refine/sequence-lengths`, new: `Bytes.length (runText runs)` of the
  bytes the runs are (`sameLen`), of a push (`pushLen`) and of two
  (`pushTwice`); as a precondition at a call, a run of two bytes pushed
  onto any runs being enough for `needsTwo` (`usesLen`); `Array.length` of
  `Array.pushLast` and of `Array.append`, the second against code's own
  append; `Bytes.length` of `Bytes.flatten [ a, b ]` and of a slice in
  range: all proved. `tooLong`, a push promised to lengthen the bytes,
  which an empty run does not, and `missesLen`, a run of one byte where
  two are needed, are refuted: 12 goals, 10 proved, 2 errors.
- `reject/refinement-length`, new: the length of an element, `NOT A
  SEQUENCE IN A REFINEMENT`, and of a function that is no measure, `NOT A
  MEASURE`.
- `Test.Sequence`, a group "lengths alone": a push one longer with no read
  asked, a copy of an append as long as both parts, a slice in range, a
  push not reached from what it was pushed onto, a chain within and past
  `readDepth`, and `Atom.lengthSequence` of a made sequence's `len[` and of
  a plain value's length. Eight.
- No other case moved: the refine corpus is 160/160, the 159 before and
  the new one, with no report re-recorded.
- the gates: refine 160/160 in 1347 s, `sequence-lengths` new and no
  report re-recorded; oracle 144/144, 19,686 questions against Z3, in
  756 s; suite-refine 365/365, eight new (`harness/suites.py`); core-golden
  277 items; docs 71/71; run on geng-hs 457 pass, 60 skip of 517, with
  `reject/refinement-length` new; the compiler's cabal tests 571 examples,
  0 failures. fmt failed at first on `Atom.geng`, the export list out of
  order; formatted, it is 277 items with no Core changed, in 2215 s, and
  suite-refine was run again after. The rest are not run: the change is
  the canonicalizer's reading of a length and the checker, which no other
  gate reads, and not the grammar, so not fmt-fuzz: both parsers read a
  call in parentheses as an argument already.

What it does not do: a count kept beside a fold is not related to the
measure. `Array.foldl (\r n -> n + Bytes.length r.bytes) 0 runs` is not
proved to be `Bytes.length (runText runs)`: the invariant it needs, `n ==
Bytes.length (runText (Array.slice 0 (the turns) runs))`, is none
`Loops.candidates` offers, since its sequence candidates are of an
accumulator that is a sequence, and even offered, a fold measure is defined
of an array built by a push, not of a prefix grown by one. Without it the
step's sum is refuted as wrapping, `n` being unbounded. And a measure called
in code, `Bytes.length (runText (pushLen runs run))` in a body, is walked
as the fold its body is, not read as the measure: the probe's first
`usesLen` was refuted so.

## LM49 · A count kept beside a fold

§LM48 left a count kept beside a fold unrelated to the measure.
`Array.foldl (\r n -> n + Bytes.length r.bytes) 0 runs` was not proved to
be `Bytes.length (runText runs)`, for two reasons:
- `Loops.candidates` offered no invariant that an `Int` accumulator is the
  measure of what the fold has visited;
- a fold measure was defined only of an array built by a push, not of the
  first `the turns` elements of the folded one.

**What changed** (Dbee34, Dbee35):
- **What a fold has visited has a key** (`Values.foldPrefixKey`). It is
  the name of the slice of the folded array, `Array.slice 0 (the turns)
  xs`, or a `foldr`'s `Array.slice (Array.length xs - the turns)
  (Array.length xs) xs`. A fold measure's atom of it is `Atom.foldAtom`'s
  of that key, as of any array. So the turns are inside the atom, and a
  call's argument rewrites them.
- **Each turn defines it** (`Walk.Call.foldPrefixStep`). The step runs
  where the walk reads a fold's element, `an element` for `foldl` and
  `an element from the end` for `foldr`. It runs for each fold measure of
  the elements' type (`foldMeasuresOf`) and makes three definitions:
  - The measure of the first `the turns + 1` elements is the step's value
    of the element and of the first `the turns`, by `foldPushed`, as if
    the element were put onto them. It is a `pushLast` for `foldl` and a
    `pushFirst` for `foldr`, which an additive step allows.
  - Of no elements, the measure is what the fold starts from.
  - Of `Array.length xs` elements, it is the measure of `xs`. That is the
    same name from either end, since a slice from `Array.length xs -
    Array.length xs` is from 0.
- **A call rewrites it** (`Calls.substitute`'s `prefixPlan`). A fold atom
  keyed by a sequence's name, or its sequence's length, has the name
  rewritten by `Atom.seqNameRewrite`. That is `seqRewrite`'s rewrite of
  one name, split out of it. `knowAnswer`'s `the turns`, the folded value's
  length where the fold ends, makes the visited elements all of them.
- **The candidate** (`Loops.candidates`'s `counts`). Each `Int`
  accumulator gets `n == m (Array.slice 0 (the turns) (the folded value))`,
  for each fold measure `m` the turn defined of the visited elements. For
  a sequence measure the candidate is the sequence's length. It is offered
  only in a `foldl`'s or `foldr`'s loop over an `Array`; an indexed fold's
  turn reads its element at the index, not the turns. The measures come
  from what the turn defined, not from the promise: the probe walk has not
  read the promise when the invariant is inferred.
- **Shown as code writes it** (`Show.keyDisplay`): a key that is a
  sequence's name is `sequenceShown`. A counterexample says `Bytes.length
  (runText (Array.slice 0 (the turns) runs)) = 1`.
- **An unchanged accumulator adds nothing** (`Check.additiveStep`, Dbee35).
  `if r.control then n + 1 else n` is additive now: its `n` was not, so a
  `foldr` could not count by a measure written with `foldl`.

- **Dbee34 · A count beside a fold is the measure of what it has visited,
  kept only where its sum stays within `Int`.** Claude's, for Gilbert to
  see.
  - **Why a slice's name as the key.** A loop's invariant is about its
    parameters, and the turns are one. A key with the turns inside it is
    rewritten at each call by what `substitute` already does for a
    sequence's atom, `acc == Array.slice 0 (the turns) xs` (§LM44). No new
    kind of atom is needed.
  - **Why the turn defines it, and not the promise.** The step's value is
    known only where the element is: a record's fields, `r.bytes`, are the
    fresh element's. The two ends are definitions of their own atoms, and
    are made at the turn too, since that is where the folded array's key
    and the measures are both known.
  - **Why the sum still has to stay within `Int`.** D848 keeps an
    inferred candidate only where the sums it reads stay within `Int`, so
    that it holds of the wrapping run. `textLength`'s `n + Bytes.length
    r.bytes` can wrap: two runs may share one `Bytes` as long as the
    largest `Int`, and the text they make is never built. So its count is
    not kept, and it is refuted as before, with the sum named. I tried
    asking the sum's range again where the candidate holds, so that the
    visited text's length was gathered. That proved `textLength`, but only
    by holding that length below the largest `Int` (`atomBounds`). That is
    the hole below, so I removed it.
- **Dbee35 · A step that answers what it has made unchanged is additive.**
  Claude's, for Gilbert to see. It adds 0, a term of the element alone.
  The fold is still its start and the sum of its terms from either end,
  which is what `additive` claims (§LM43).

**Measured:**
- `refine/fold-counts`, new, 10 goals, 8 proved:
  - `controlCount`: a `foldl` counting the control runs is `controls
    runs`. Its invariant is `0 <= n && n <= the turns && n == controls
    (Array.slice 0 (the turns) (the folded value))`, and its `n + 1` stays
    within `Int` by `n <= the turns`.
  - `controlCountRight`: the same from the other end. It is proved since
    Dbee35, and was refuted before it.
  - `miscounted`, which counts the other runs, is refuted.
  - `textLength` is refuted. Its sum can wrap, so its count is not kept.
- The probe's `sizes`, `Array.foldl (\x n -> n + x) 0 xs` against `total
  xs`, is refuted the same way: its sum of `Int`s can wrap.
- `Test.Calls`'s "substitute" group, three tests: a fold measure of the
  visited elements at the next turn, its sequence's length, and a
  `foldr`'s at the folded array's length, which is all of it.
- §LM48's probe, `blen`, is unchanged, line for line.
- the gates: refine 161/161 in 1339 s, `fold-counts` new (12 goals, 2
  errors) and no report re-recorded; oracle 145/145, 19,883 questions
  against Z3, in 754 s, the 197 new ones all `fold-counts`'; suite-refine
  368/368, three new (`harness/suites.py`); core-golden 277 items; docs
  71/71; run on geng-hs 457 pass, 60 skip of 517; fmt 277 items with no
  Core changed, in 2209 s. Not run: the cabal tests and fmt-fuzz, since
  no Haskell and no grammar changed.

**Found, not fixed (§LM50 fixes it): a fold measure's atom is held
within `Int`'s range, and its step is exact.** `atomBounds` holds every atom to its type's range,
and a `Bytes.length` atom to `0 .. 2147483647`. A fold measure's step is
read as a refinement's arithmetic is, exactly (D809). The two disagree once
the exact value passes the range, and then the checker proves what is
false. The probe `bounds`:
- `pushedHigh : Array Int -> Int -> (r : Array Int where total r <=
  2147483647)`, `Array.pushLast x xs`, is proved, though `total
  [2147483647, 1]` is 2147483648.
- `textHigh`, `Bytes.length (runText r) <= 2147483647` of a push, is proved
  the same way.

It is in §LM43's and §LM44's atoms, and §LM49 does not widen it: the
visited elements' atoms are reached only from the candidate, and a sum's
range question does not reach them, so `sizes` and `textLength` stay
refuted. The fix is to hold a fold measure's atom to nothing, or a length
to `0 <=` only. That changes what §LM43 to §LM48 prove, so it is a
decision of its own.

What it does not do:
- A count whose sum can wrap is not proved: `textLength`, and `sizes` over
  `Int`s. Proving one needs a bound the sum can use, and a predicate has
  none for each element (`Array.all` is not one).
- An indexed fold's count is not offered.
- An accumulator that is a record with a count in a field is not offered.

## LM50 · A measure's answer is an integer, exactly

§LM49 found that a fold measure's atom was held within `Int`'s range while
its step was exact. The probe `b50` showed the same fault in two more
places:
- **A fold measure** (§LM43). Its atom, `u:…@k`, was held to `Int`'s range
  by `atomBounds`, since a name with no type is an `Int`'s. Its step, `total
  (Array.pushLast x xs) == total xs + x`, is exact.
- **A recursive measure** (§LM23). Its call atom, `u[…]`, was held to
  `Int`'s range as any call's is. Its unfolding, `size (Node t t) == 2 *
  size t + 1`, is exact.
- **The length of a sequence a predicate or a fold measure makes**
  (§LM44, §LM48). It was held to `0 .. 2147483647` as a length is. Its
  definitions add lengths exactly.

Where the exact value passes the top, the facts contradict each other, and
from them anything is proved:
- `grownWrong`, `size r == 0 - 5` of `Node t t` where `size t ==
  1073741824`, was proved. That is false whichever way `size` is read:
  exactly it is 2147483649, and wrapped it is -2147483647.
- `overTop`, `total r == 0 - 5` of a push of 1 onto an array whose `total`
  is 2147483647, was proved the same way.
- `pushedHigh` (`total r <= 2147483647` of any push), `grown` (`size r <=
  2147483647` of `Node t t`) and `textHigh` (`Bytes.length (runText r) <=
  2147483647` of a push) were proved. Each is true only of a wrapped value.

**What changed** (Dbee36):
- **`atomBounds` holds what only a measure makes to no range**
  (`Predicate.atomBounds`). It takes `exact`, which says of a call atom's
  function whether it is a recursive measure (`Goals.exactMeasure`, a
  `measureDefs` entry that is `atomic`). Then:
  - a user measure's atom (`Atom.UserMeasure`, a fold measure's) has no
    bound;
  - a call atom of a recursive measure has no bound;
  - the length of a made or folded sequence (`Atom.lengthSequence`) is held
    at least 0 and to no top.
  Every other atom keeps its range: a `Bytes` the program has is within
  `Int`, and so is any other call's answer. `Semver.implies` has no
  measure definitions to read, so it passes `\_ -> False`, and a call atom
  keeps its range there. `Check.atomBounds` exposes it for the tests.
- **Code's call of a measure shares the measure's atom, as it did**
  (§LM23). §LM22 already made the sums of its unfolding owe that they stay
  within `Int` wherever a goal needs them. That is unchanged.
- **A refutation says why a value is past `Int`'s range**
  (`Goals.exactNotes`). Where the counterexample gives an exact atom a
  value outside `Int`, the error adds: "`size (Node { left = t, right = t
  })` is outside `Int`'s range here: in a refinement every number is an
  integer, a measure's answer too, and none wraps as code's `Int` does. A
  bound this needs must be given, as a refinement on an argument gives
  one."
- **The help says it once, early** (`compiler/help/refinements.md`). The
  summary's fourth point is the rule: inside `where` every number is an
  integer and nothing wraps, a measure's answer included, and code's `Int`
  wraps where the checker watches it. The paragraph on a predicate's exact
  arithmetic says the same of a measure, with `total [2147483647, 1]`. The
  paragraph on a custom type's measure says a tree's size is not held
  below the largest `Int`. The list of what an error holds names the new
  note. `geng help --llm`'s summary (`llm.md`) carries the rule in one
  sentence.

- **Dbee36 · In a refinement a measure's answer is an integer, exactly, and
  code's call of it shares it.** Gilbert's choice of the exact reading, and
  of sharing the atom once the numbers were in.
  - **Why exact, and not the `Int` the program computes.** A predicate's
    arithmetic is exact (D809). If a measure meant the wrapped value, `x +
    x` in a predicate would be exact and `double x`, whose body is `x + x`,
    would wrap: a writer would have to know which numbers in a `where`
    came from a measure. A product atom is already exact and held to no
    range, with code's product owing its range on its own
    (`m4-refine-t1.md`). A measure is the same now.
  - **Why the step is not guarded instead.** Keeping the range and reading
    each step as "this sum, where it is within `Int`" would also remove the
    contradiction. It changes every place a measure is unfolded, and puts
    a disjunction in each of their questions. It also proves
    `pushedHigh`, which is true only of the wrapped total.
  - **Why code's call shares the atom.** I tried giving code's call a
    value of its own, held to `Int`, equal to the measure's atom where that
    is within `Int`. It is sound, but it cost four proofs: `counted`
    (`r == length xs` of `length xs`), `countedNonNegative`, `exposedSum`
    and `sumPlusOf`. Each needs a list's length below the largest `Int`,
    which nothing gives. Its counterexamples also showed one name twice,
    `length xs = 2147483649, length xs = 0`. Shared, no proof is lost, and
    the probe's claims come out the same.
  - **What sharing leaves.** §LM22's sums are owed only where a goal
    reaches them. `counted` reaches none, so it is proved, though code's
    `length xs` would wrap on a list of more than 2147483647 elements. That
    was so before; it needs a list no program can hold. §LM51 closes it.

**Measured:**
- The probe `b50` (`~/proofs-lab/b50`), before and after:
  - `grownWrong`, `overTop`, `pushedHigh` and `grown`: proved, now refuted.
    Each counterexample gives the exact value past the top, `size (Node {
    left = t, right = t }) = 2147483649` and `total r = 2147483648`.
  - `totalBelow` (`total xs <= 10` gives `total r <= 11`), `codeSize`
    (`size t` in code is at most 2147483647) and `joined` (a `Bytes` from
    `Bytes.flatten` is at most 2147483647 long): proved, still proved.
  - `doubled`, a measure of an `Int` read through: refuted, as before.
- With only the fold measure's atom held to no range, the refine corpus
  moved one case, `fold-measures`: `packWrong` stays refuted, with other
  values.
- `refine/measure-bounds`, new, 11 goals, 5 proved: the probe's claims and
  `textHigh`, which is refuted now. It is §LM49's probe `bounds` and
  `b50` together.
- With all of it, the refine corpus moved three cases, none in what is
  proved: 162/162 pass, `measure-bounds` new.
  - `custom-measures`: `countedUnasked`'s sum, `1 + length xs.Cons.0.rest`,
    refuted as before, with a rest's length past `Int`'s bottom, and the
    new note.
  - `measure-arithmetic`: `twiceOf`'s and `below`'s sums, refuted as
    before, with `twice (k - 1)` past `Int`'s bottom, and the note on each.
  - `fold-measures`: as above.
- `Test.Width`, three tests: a fold measure's atom is held to no range; a
  recursive measure's call is held to no range and another call to
  `Int`'s; a made sequence's length is held at least 0 and to no top, and
  a value's length still to the top.
- the gates: refine 162/162 in 1364 s, `measure-bounds` new (11 goals, 6
  errors) and `custom-measures`, `measure-arithmetic` and `fold-measures`
  re-recorded, in values and notes only; oracle 146/146, 19,892 questions
  against Z3, in 758 s, the 9 new ones all `measure-bounds`'; suite-refine
  371/371, three new (`harness/suites.py`); core-golden 277 items; docs
  71/71, the help pages and the `--llm` budget among them; run on geng-hs
  457 pass, 60 skip of 517; fmt 277 items with no Core changed, in 2233 s.
  Not run: the cabal tests and fmt-fuzz, since no Haskell and no grammar
  changed.

What it does not do:
- A measure's answer is not bounded by anything the program could hold.
  A list's length is not held below the largest `Int`, though no list
  that long fits in memory. A proof that needs it bounded needs a
  refinement that says so.
- §LM22's gap stays, above. §LM51 closes it.

## LM51 · Code's call of a measure owes that its answer stays within `Int`

§LM50 left one gap open. A predicate's `length xs` is exact, and code's call
`length xs` shares its atom (§LM23), so `counted xs = length xs`, promising
`r == length xs`, was proved. On a list of more than 2147483647 elements
code's `length` wraps, and then its answer is not the measure's. §LM22's
sums, `1 + length rest` in `length xs` unfolded, are owed only where a goal
reaches them, and `r == length xs` holds by the shared atom alone, so it
reached none. `codeSize` (`size t` is at most 2147483647) was proved the
same way, though `size (Node { left = t, right = t })` wraps on a shared
tree no larger than memory.

**Why the call owing its answer's range is enough.** A fixed width's `+`,
`-` and `*` are exact modulo its range: code's answer and the measure's
differ by a multiple of 2^32. Where the measure's exact answer is within
`Int`'s range, the two are equal. So code's call may be read as the
measure's atom wherever it owes, as a sum does, that the atom is within
`Int`.

**What changed** (Dbee37):
- **Code's call of a measure that may wrap is a sum's atom**
  (`Calls.measureAnswer`). Its value is a fresh sum, `the call length xs`,
  whose exact value is the measure's atom. As any sum, it is held to its
  type's range, equal to the exact value, and owes that the exact value
  stays within the type where a goal reaches it (D799). It is made in
  `Walk.Call.unfoldOnce`, after the call's definition one level down is
  known, so the owing is asked with it: `countBelow 3` of a list the code
  builds is read through and proved within `Int`. The owing is then proved
  from the definition, and what stays open is the sum the definition does,
  owed as §LM22 owes it: `the sum 1 + length xs.Cons.0.rest, in length xs
  unfolded`, refuted at `length xs.Cons.0.rest = 2147483647`.
- **Which measures may wrap** (`MeasureDef.wraps`, `Check.wrapping`): one
  whose body does `Num`'s arithmetic at a fixed width, or calls a measure
  that may, until no more do. `last xs`, which answers an element, does no
  arithmetic, and its call owes nothing. A call inside a recursive
  measure's unfolding owes nothing of its own: the call that unfolds it
  owes the answer. A call in a measure that is not recursive,
  `sizeOf t = size t`, is code's value itself and owes as code's call.
- **A count is at least 0** (`MeasureDef.nonNegative`, `Check.nonNegatives`,
  `Predicate.atomBounds`). A recursive measure's atom was held to no range
  (§LM50), so the owing could not be met with a bound on one side:
  `length xs <= 100` still allowed `length xs = -2147483649`. A measure
  whose every arm answers a constant at least 0, a call of itself or of
  another such measure, or a sum or product of those, answers at least 0,
  by induction on its argument, which goes down at each call (the
  recursion's own goal, §LM19). Its atom is held to at least 0. `length`
  and `size` are; `total`, a sum of elements, and `last` are not.
  `atomBounds` takes, for a call atom's function, `Nothing` for no
  recursive measure, or whether that measure's answers are at least 0.
- **A refused sum of an unfolding says how to mend it**
  (`Goals.unfoldedNote`): "Code's `length xs` does this sum in `Int`, and
  wraps past its range, though in a refinement `length xs` is exact. A
  refinement on the argument that bounds it, as `length xs <= 1000` would,
  keeps the sum inside."
- **The display.** A call's sum is written as the call is, `1 + length
  rest`, not in parentheses as a written sum is (`Show.isWrittenSum`).

- **Dbee37 · Code's call of a measure owes that the measure's answer stays
  within its type.** Gilbert asked for the gap to be fixed.
  - **Why not a value of its own, held to `Int` and equal to the measure
    where that is within range.** §LM50 measured that one: it cost four
    proofs and named one value twice. A sum's atom is the checker's own
    way of saying "code's value, equal to the exact one, owing its range",
    and shows the owing where it is.
  - **Why the sign.** Without it the owing is met only by bounds on both
    sides, which nobody writes of a length. It is what a lemma like
    `lengthNonNegative` proves by hand, read from the body.
  - **What it costs.** Code that hands a measure's answer of an unbounded
    argument to a refinement is refused, as it should be: the answer may
    wrap. A refinement on the argument, `length xs <= 100`, mends it.

**Measured:**
- The probe `b51` (`~/proofs-lab/b51`), before and after:
  - `counted` (`r == length xs` of `length xs`), `codeSize` (`size t` at
    most 2147483647) and `wrapped` (`sizeOf t`, which is `size t`): proved,
    now refused at the sum the unfolding does, `1 + length
    xs.Cons.0.rest` at `length xs.Cons.0.rest = 2147483647`.
  - `boundedCount`, `counted` with `length xs <= 100` on its argument:
    proved. Before the sign was read it was refused at `length xs =
    -2147483649`.
  - `lastOf` (`r == last xs`): proved, owing nothing.
  - The first cut made the call's sum where `pureCall` answers, before the
    definition one level down was known. `countBelow 3` of a list the code
    builds was then refused at 2147483648; made in `unfoldOnce`, it is
    proved.
- `refine/measure-calls`, new, 15 goals, 3 errors: the probe's claims on
  lists and trees.
- The refine corpus moved seven cases besides; no goal proved before is
  refused but those code's wrapping makes so:
  - `custom-measures`: `counted` and `countedNonNegative` refused at `1 +
    length xs.Cons.0.rest`; `countedUnasked`'s `0 <= r`, refused before,
    proved now by the sign, its sum still refused, at 2147483647 where it
    was -2147483650.
  - `foreign-measures` (`exposedSum`) and `multi-measures` (`sumPlusOf`):
    `sumPlus k xs` of an unbounded list refused at its unfolding's two
    sums. `twoPlusOne`, of a list the code builds, owes and is proved.
  - `measure-bounds`: `codeSize` refused at `size t`'s two sums.
  - `measure-arithmetic`: `twiceOf`'s and `below`'s sums refused as before,
    at 2147483646 where they were -2147483651, `twice` being a count; the
    calls themselves proved.
  - `measure-arms`: each `countBelow` call of a list the code builds owes,
    and is proved. `lemmas`: `useIt`'s `twice k`, bounded, owes and is
    proved, with two sums of its unfolding.
  - Every refused sum of an unfolding has the new note: six cases'
    `errors.txt`.
- `Test.Width`, one more: a counting measure's call is held at least 0
  and to no top; the recursive measure that is not one is held to no
  range at either end.
- the gates: refine 163/163 in 1391 s, `measure-calls` new (15 goals, 3
  errors) and seven measure cases re-recorded, as above; oracle 147/147,
  19,927 questions against Z3, in 763 s: 35 more than §LM50's, 11 of them
  `measure-calls`' and 24 the calls now owed in the seven re-recorded cases
  (`custom-measures` 5, `foreign-measures` 3, `lemmas` 3,
  `measure-arithmetic` 2, `measure-arms` 4, `measure-bounds` 3,
  `multi-measures` 4); suite-refine 372/372, one new (`harness/suites.py`);
  core-golden 277 items; docs 71/71, the help pages and the `--llm` budget
  among them; run on geng-hs 457 pass, 60 skip of 517; fmt 277 items with
  no Core changed, in 2249 s. Not run: the cabal tests and fmt-fuzz,
  since no Haskell and no grammar changed.

What it does not do:
- A list's length is not bounded by memory. A list of 2^31 elements does
  not fit, but a tree of that size does, with its parts shared, so no
  such bound is assumed.
- The argument modulo 2^32 is of `+`, `-` and `*`. A measure whose body
  compares its own recursive answers, `if size l < size r`, may branch
  otherwise than code's where those wrap inside, though the outer answer is
  within `Int`. Each unfolding's sums are owed as §LM22 owes them, which
  holds the answers one level down; deeper ones are not. §LM52 closes it.
- The sign read from a body assumes the recursion ends. One that does not,
  `loops`, is refused at its recursion's goal (`RECURSION MAY NOT END`),
  and its answer at least 0 is then a fact of a measure the build refuses.

## LM52 · What a recursive measure's body looks at stays within `Int`

§LM51 left one gap open. A fixed width's `+`, `-` and `*` are exact modulo
its range, so a measure whose answer is within `Int` answers in code what it
answers exactly, whatever wrapped inside, as long as code takes the branches
the measure takes. A test does not keep to that modulo: one that looks at a
value that wraps in code may take the other branch. Code's call `deep t`,
of

```
deep t =
    when t is
        Leaf -> 0
        Node { left = l, right = r } -> if size l > 1000 then deep r else 1
```

shares the measure's atom (§LM23) and owes that its answer is within `Int`
(§LM51), which 0 and 1 are; on a tree whose left side, shared, has 2^32 + 5
nodes, code's `size l` is 5 and the measure's is past 1000, and code answers
1 where the measure answers `deep r`. One level of it was owed already, for
an `Int` measure: the unfolding of the call, `deep t` one level down, does
its sums as code, and a test there that a goal reaches owes them (§LM22).
What was not owed was every level under it, where the unfolding stops and
the atom `deep r` is the measure's again; and of a `Bool` measure, whose
call §LM51 did not make a sum, not even the first.

**Measured first.** The corpus holds 67 measures (`@measure`, every case in
`corpus/`; no standard package declares one). None compares, divides or
takes the remainder of another measure's answer, the shape §LM51's note
named. The shape that is there is wider: a value the body works out and
then looks at, a test's or a call's argument, which code's next level
branches on. In the corpus that is `n - 1` in `twice (n - 1)`, `sumTo`,
`sumCubes` and `even`, and `lo + 1` in `sumFrom (lo + 1) hi`: each past the
test that keeps it within `Int`, `n <= 0` or `hi <= lo`. A probe (`b52`),
run on §LM51's build (57c38fd6a), had measures that test `size l` (`deep`) and `n + 1`
(`steps`), and one that passes `head + 1` on with no bound
(`ascendingAny`, a `Bool`): `checkedAny`, `r` equal to `ascendingAny 0 xs`,
was proved whole, and so was `checkedFirst`, the same with the first
element below 1000, though on `[0, 2147483647]` code's `head + 1` wraps one
level down and code answers otherwise than the measure. `deepOf` and
`stepsOf` had their results proved, and were refused only at the first
level's sums.

**Why owing what the body looks at is enough.** Code's walk of the measure's
body at any depth takes the measure's branch where each value it tests is
the measure's, and each value it passes on is the measure's argument at the
next level. A value the body works out at a fixed width is the measure's
where it is within the type's range, and a value read from the program's
data, or the parameter itself, is code's. So if each value the body looks
at is shown within its type, under the conditions where it is, for every
argument in the type's range, then by induction on the depth code's
argument at every level is the measure's and so is every branch, and the
answer, put together from those levels by `+`, `-` and `*`, differs from the
measure's by a multiple of 2^32: §LM51's owing at the call makes them equal.
The question is the body's, asked once where the measure is declared, and
not at each call.

**What changed** (Dbee38):
- **A recursive measure's body owes what it looks at**
  (`Walk.measureLooks`). After the walk of the body of a measure whose call
  is an atom (`MeasureDef.atomic`) and that does arithmetic (`wraps`), each
  sum the walk did that is not the answer's own is owed under the facts
  where it was done, as any sum is (D799). The answer's own places
  (`answerSpans`) are the body itself, each arm of a `when`, a `let`'s body,
  and the operands of `+`, `-`, `*` and a negation there. Everything else
  the body looks at: a test, a call's argument, a `let`'s value, a
  comparison or a division's operand. The walk makes a measure's call there
  a sum, `the call size l`, as §LM51 makes code's, so a measure's answer
  that is looked at is owed too, and with it the sums its unfolding does.
- **A new goal, which refuses nothing** (`Goal.MeasureLooksAt`, the report's
  `measure-looks-at`): "the difference n - 1, which twice looks at, stays
  within Int". It is the measure's goal, shown where the measure is
  declared. One not proved does not refuse the measure, which is still
  exact in a refinement (§LM50); it decides what code's call of it is.
- **A measure whose call is not its value** (`MeasureDef.shared`,
  `Check.sharing`): one with a goal of what it looks at not proved, or one
  that calls such a measure, until no more do. The bodies are walked first,
  alone (`Check.checkWith`'s `looksFailed`: each module's recursive measures
  that do arithmetic, checked as a module of those definitions only), so
  that every module's code walk knows. Code's call of one that is not
  answers a value of its own type, an `Int` or a `Bool` held to its type and
  no more (`Calls.measureAnswer`), shown `code's deep t`; in the measure's
  own body (`Env.looking`) the call is the measure's still, so that the
  first walk and the reported one ask the same questions.
- **A goal that reaches such a call says why** (`Goals.unsharedNotes`):
  "Code's `deep t` is not known to be the measure's `deep t`: the body of
  `deep` looks at a value that code works out in `Int` and that may wrap
  where the measure's does not, so code may take another branch.
  `geng report proofs` names the value, among the goals of `deep`. Code's
  answer is then a value of its type and no more. A body whose tests and
  arguments stay within `Int`, under its own conditions, makes code's call
  the measure's again."

- **Dbee38 · A recursive measure's body owes what it looks at, and one that
  cannot show it is not code's call.** Gilbert chose it over refusing the
  measure.
  - **Why not refuse the measure.** `deep` is a sound measure: in a
    refinement `size l > 1000` is exact and means what it says. Only
    code's call of it differs, so only what is said of code's call loses.
  - **Why at the declaration.** A call can bound its arguments, but not the
    values the body looks at levels down, which the call's facts do not
    name; the body's own conditions do, and they are the same at every
    level.
  - **Why the answer's own places owe nothing there.** They wrap where the
    answer does, and the answer is owed at code's call (§LM51); owing them
    in the body would refuse `length`, whose `1 + length rest` has no bound
    there.
  - **What it costs.** Each recursive measure that does arithmetic is walked
    twice, once alone first; the corpus's are a few lines each. And a
    goal on a measure whose test is safe but not provable from its own
    conditions takes code's call from its claims.

**Measured:**
- The probe `b52`, on §LM51's build and on this one
  (`~/proofs-lab/b52-geng`, `b52-geng-dev`):
  - `checkedAny`: proved whole; now refused at its result, with `code's
    ascendingAny 0 xs = True` beside `ascendingAny 0 xs = False`, and at
    the first level's `head + 1`, refuted at 2147483647, which
    `ascendingAny`'s own goal is refuted at too.
  - `checkedFirst`, its first element below 1000: proved whole; now its
    first level's `head + 1` is proved and its result is refused, the gap
    itself.
  - `checked` (a `Bool` measure passing `head + 1` on only below 1000):
    proved, and proved now, its `head + 1` proved.
  - `deepOf` (`r == deep t`): its result proved, refused at the first
    level's sums; now its result is refused too, with `code's deep t = -1`
    beside `deep t = 0`, and `deep`'s goals refuted at `size l`'s two
    sums, `size l.Node.0.left = 2147483648`.
  - `stepsOf` (`steps` testing `n + 1` and recursing on `n - 1`): as
    `deepOf`, its result now refused, `steps`'s `n + 1` refuted at
    2147483647 and its `n - 1` proved.
  - `bumpedOf`, a measure of one argument that is not recursive: as
    before. Its call is its body, walked as code, and the test's sum is
    owed at the call (§LM22).
- `refine/measure-looks`, new, 24 lines, 8 errors: the probe's measures,
  `steps` testing a second argument, `k + 1`, so that the recursion's own
  goal, which reads `n`, is proved. With `n + 1` tested, that goal was
  undecided, its question reaching the sum that may wrap.
- The refine corpus moved seven cases besides, one line each but
  `recursive-measures`, two: each a goal of what a measure looks at, each
  proved, and no other line moved. `custom-measures` (`even`'s `n - 1`),
  `lemmas` (`twice`), `measure-arithmetic` (`twice`), `multi-measures`
  (`sumFrom`'s `lo + 1`), `product-degrees` (`sumCubes`),
  `product-expansion` (`sumTo`), `recursive-measures` (`sumTo`, `twice`).
  `foreign-measures` holds the same measures in a module the corpus does
  not report, and did not move.
- `Test.Report`: the new kind round-trips, with and without `unfolded`.
- the gates: refine 164/164 in 1374 s, `measure-looks` new (24 lines, 8
  errors) and seven measure cases re-recorded, one proved line each and two
  in `recursive-measures`, as above; oracle 148/148, 19,977 questions
  against Z3, in 762 s: 50 more than §LM51's, 34 of them `measure-looks`'
  and 16 the eight goals now owed in the seven re-recorded cases, each
  asked twice, once when the measure is checked alone and once in the
  module (`custom-measures`, `lemmas`, `measure-arithmetic`,
  `multi-measures`, `product-degrees`, `product-expansion` 2 each,
  `recursive-measures` 4); suite-refine 372/372; core-golden 277 items;
  docs 71/71, the help pages and the `--llm` budget among them; run on
  geng-hs 457 pass, 60 skip of 517; fmt 277 items with no Core changed,
  in 2247 s. Not run: the cabal tests and fmt-fuzz, since no Haskell and
  no grammar changed.

What it does not do:
- A measure that is not recursive and has one argument is not asked: its
  call is its body, walked as code at each call, which owes what it does
  there.
- A fold measure (§LM43) is not asked: its step is the answer's own, and
  code's fold is read by its loop.
- The induction assumes the recursion ends, as §LM51's sign does; one that
  may not is refused at its recursion's goal.

## LM53 · A sum's range is known where the sum is done (2026-12-30, on gmktec7)

**The checker proved a falsehood**, on `main` and in Geng 0.1.0. nene's run of
the `fuzz` gate's `sound` part met it (seed 20261229) and reduced it to:

```geng
atLeast : (a : Int) -> (r : Int where a <= r)
atLeast a =
    5 + (if a < 0 then a + 2147483642 else 0)
```

It built, and `atLeast 100` is 5.

**Why.** Code's sum is an atom, `s3`, defined as its exact value, and it owes
that it stays within `Int` under the facts where it is done (D799). Every
question that reaches it then takes that range as known. The `if`'s value is
defined from `s3` under `a < 0`, so the question about `r` reaches `s3`, and
had `s3 == a + 2147483642` beside `s3 <= 2147483647` with no condition on
either. The first is a definition and harmless. The two together say `a <= 5`
of every `a`. A call's promise already left a branch under the branch's
condition (`Cases.leaveBranch`); a sum's range did not.

It did not need that `if`. The same held through a `let`, in a division, of a
product by a constant, in an `else`, under a `when` around the `if`, and of a
sum in a test, `if a < 0 && a + 2147483642 > 3`, in the branch not taken. A
power was never wrong: its atom is code's own value and its lemmas say where
it is exact (§WR45).

- **Dgmk147 · A sum's range is a bound only where the sum is done.**
  - **Each alternative's scope keeps its condition** (`Env.conditions`,
    `Facts.enterWhen`), when the checker states it exactly, as `leaveBranch`
    asks.
  - **A question knows where it is asked** (`ConeIndex.scope`), a loop's
    questions too, which had no scope.
  - **A sum done in a scope the question is not in is `far`**
    (`Goals.gatherFrom`, `Problem.far`). Its range is a hypothesis under the
    conditions of the scopes between them, `not (a < 0) || s3 is in Int`. When
    one of those conditions is not known, its range is not known. It is never
    a bound (`Goals.boundsOf`).
  - **Why not leave it out altogether.** The branch's value has a range of its
    own, so the sum that is the value needs none. A sum inside that sum,
    `(a + 1) + 5`, does.

**Held by** `corpus/refine/branch-sums`: the eight shapes above refused, each
with values that break it, and two true claims about branches with sums in
them still proved.

**What else moved.** One line of the compiler's own open list
(`harness/self/open.txt`): `multiStringBody`'s `pos + 2` was taken to stay
within `Int` where the string has an escape, because the test before it has
the same sum after an `&&`. It is open, for a source of 2 GB, and is recorded.

**What it costs.** `geng report overflow` on the compiler itself: 155.1 s of
CPU before and after, and a peak of 969 MB for 915. Kept in a table of every
alternative's condition the peak was 1448 MB, since a `when` of n
alternatives has n conditions of up to n parts each; a sum carries its own
scopes' instead (`Sum.conditions`), so an alternative that does no sum keeps
none.

**The three programs that found it**, 733 (`f23`), 971 (`f8`) and 1160
(`f22`) of that seed, fail on the compiler before the change with the values
nene saw, and pass on this one. Of their 120 functions 27 were proved before
and 24 are now: the three that were false, and no other. `f8`'s is an
untaken branch's `2147483647 * 10`, whose range contradicted its value. Five
minutes of the `sound` part here, 569 programs with 6 workers, reach none of
the three, so the gate's own time on this machine would not have found it.

## LM54 · A measure that adds up sizes is at least 0 (2026-12-30, on gmktec7)

A survey of puritty for a first use of `@lemma` found one, that its outbox's
count of bytes never goes below 0, and Gilbert asked whether the checker
could not know that itself. It could: §LM51 holds a measure at least 0 whose
every arm is a constant at least 0, a call of itself, or a sum or product of
those. It left out `core`'s sizes, so `1 + length rest` was at least 0 and
`Bytes.length head + total tail` was not.

- **Dgmk148 · A size counts, and so does a fold** (`Check.nonNegatives`).
  - A call of one of `core`'s sizes (`Values.measureTable`) is at least 0.
  - A fold measure (§LM43) is when what it starts from is, and its step is
    whenever what it has made so far is: by induction on the array. Its atom
    is then held to at least 0 (`Predicate.atomBounds`), where it was held to
    nothing.
  - One that adds elements, takes a size away or starts below 0 is still held
    to nothing.

**Held by** `corpus/refine/measure-sizes`: a list's bytes, a sum and product of
four of `core`'s sizes, a fold, and a queue of two lists whose count bounds
each, all with no lemma; and five claims that are not so, refused.
`Test.Width` holds the bound itself. `corpus/refine/fold-measures` refuses
`packWrong` with other values, as `size` is known to be at least 0.

## LM55 · What `Bytes` promises of its lengths (2026-12-30, on gmktec7)

The same survey of puritty found that nothing could be proved about a queue of
bytes, since `core` said nothing of how long a slice, or what `flatten` joins,
is. A `Bytes.slice n (Bytes.length b) b`, the rest of a piece the system took
`n` bytes of, was of any length at all.

- **Dgmk149 · `Bytes.slice`, `Bytes.empty` and `Bytes.flatten` promise their
  lengths.**
  - **`slice from to b`** is no longer than `b`, nor than a `to` of 0 or more,
    and is `to - from` long where `0 <= from <= to <= Bytes.length b`: what
    `Array.slice` promises. Proved from its body. An end counted
    from the end, or past it, is promised only the first: the clamped length
    as a formula has an `if` for each end, and every question about any slice
    would carry them.
  - **`empty`** is 0 long. Proved.
  - **`flatten pieces`** is `Bytes.totalLength pieces` long, a new public
    `@measure` that folds the array. This one is `@trusted`: the body adds the
    lengths in a loop that stops at the largest `Int` and answers -1, which is
    not the fold, and copies in a second loop. Where the total is past an `Int`
    the program ends, so no answer breaks the promise. The core suite holds it
    to the bytes, over random pieces, and `slice`'s with it.
  - **What it asks of programs.** An end that is a sum, `Bytes.slice at (at +
    len) data`, owes that it does not wrap where a goal needs the slice's
    promise, as `Array.slice`'s has. The compiler and the standard packages
    build as they were. puritty has two such, both true: a PNG chunk's length,
    read from the file, and a character's at the end of 2 GB of bytes.
- **An array written out has its fold measures** (`Invariants.foldLiteral`).
  `Bytes.flatten [ header, body ]` is how `flatten` is mostly called, and a
  literal had only its length: §LM43 defined a measure at a push and nowhere
  else. The steps make one sum, `Bytes.length a + Bytes.length b ==
  totalLength (the array at 97:19)`. A step with an `if` names the arrays of
  the elements before it, as a fold's turns are. A `foldr` that is not
  additive is stepped from the last element. Past 64 elements nothing is known.
- **A measure is shown by what it is asked of**, where that is one value. A
  callee's promise showed `totalLength arrayOfBytes`, `flatten`'s own name for
  its argument, and `offOf b == 5` was of `{ b | off = 5 }`. Six projects'
  reports in `corpus/refine/` name their measures so now: `total (pushLast's
  result at 67:5)` for `total r`, `size done.runs` for `size acc.runs`. No goal
  of theirs is judged otherwise.

**Held by** `corpus/refine/bytes-lengths`: 15 definitions whose claims are
proved, and 7 whose claims are refused. One of those is code's own sum of the
lengths, which may wrap; `Bytes.length (Bytes.flatten pieces)` says the same and
is proved.

## LM56 · Random programs over data look for a false proof (2026-12-30, on gmktec7)

**Why.** The last false proof (§LM53) was found by random programs and by no
case anyone wrote. Those programs, `fuzz.py`'s `sound`, have two `Int`s, tests,
arithmetic and a loop. Nothing random reached what is newest in the checker:
measures, lemmas, contents, elements, and one function relying on another's
promise.

**Dgmk151: a fourth part of the `fuzz` gate, `data`** (`harness/fuzz_data.py`).
A function takes an `Int`, an `Array Int`, a list of the program's own, `Bytes`,
a `Dict Int Int` and an array whose elements are promised to be 0 to 99, and
answers one of those or a record with an invariant. Its body matches, folds,
loops, updates records, hands an index to a callback, uses lemmas and calls the
functions before it. What it claims is of lengths, sums, counts, membership or
contents.

- **What is proved is evaluated**, by the generator, on ordinary arguments and
  on the edges of `Int`. An answer its claim refuses is a false proof. So is an
  index, an argument, an element or an invariant that is not what it must be
  where an accepted function reaches it.
- **Claims are fitted to what a function answers**, most of them to edges as
  well, so that a claim is true or is false where few look. Fitted to small
  arguments alone, nine in ten were false and refused, and little was tried.
- **A module is made in four rounds.** What a round proved is kept for the next
  one's functions to call. A function that relies on one refused is not judged.
- `--unchecked` builds with the checker off, and every module then fails.

**Measured.** In 600 s with five jobs, 1,039 programs: 13,319 functions
proved, none of them false, and 40,824 not proved. 38 of the programs were
skipped, for an empty array whose elements' type nothing says, which the
compiler refuses before the checker sees it. With `--unchecked`, 60 s: 307
programs, 4 skipped, and all 303 others fail.

**Not covered**: `Set`, `BigInt`, the narrow and wide widths, recursion that is
not a loop, and a refined function handed as an argument, all since §LM59 but
the narrow widths, which §LM57's `widths` has; and `@trusted`, which §LM57 calls.

## LM57 · What the checker takes on trust is called and held to its word (2026-12-30, on gmktec7)

**Why.** A proof is as good as what it starts from. Three things are taken with
no proof: a primitive's signature and a `@trusted` function's (D847); what the
checker itself knows of arithmetic, bits and conversions at each integer type;
and its table of what `core`'s functions do with elements
(`Check.Table`, `m4-refine-wrap.md` §WR78). `core`'s suite has called 50 of the
first by hand since §WR77, and nothing random reached any of the three.

**Dgmk154: three more parts of the `fuzz` gate.** In each the running program is
the judge, not a model of it written in the harness, which could repeat the
checker's own mistake.

- **`promises`** (`harness/fuzz_promises.py`). A refinement is an expression, so
  each one in `core`'s signatures is read from its source, the function is
  called with arguments made up, and the promise is evaluated beside the
  answer, on node, the BEAM and natively under UBSan. It is built against a copy
  of `core` that exposes everything, so primitives are called themselves. 143
  signatures: every exposed function's, every primitive's and every `@trusted`
  one's. A new one is met with nothing written, and one whose arguments cannot
  be made fails the part. A helper that is neither exposed nor trusted is left
  out: its module's calls can say more than its signature does, as
  `keepIfHelp`'s `len == Array.length array`, which the checker infers.
  A refinement counts in whole numbers, so it is evaluated at `Int64`.
- **`widths`** (`harness/fuzz_widths.py`). Random expressions at the nine
  integer types and `BigInt`, with conversions between them, are run at ordinary
  arguments and at every type's ends. A claim is made of what some of the runs
  answered, and one the checker proves must be so of all of them.
- **`elements`** (`harness/fuzz_elements.py`). The same through `core`'s
  functions on arrays, sets, dictionaries, builders, `Maybe` and `Result`. Each
  argument has numbers no other has, so an answer says where it came from.

**Found.**

1. **`Array.Builder.appendNarrowed` crashed a native program**, in 0.1.0 and
   0.1.1 too. `appendNarrowed 5 -2147483648` took `stop - from` past `int32_t`'s
   end, to a count of two billion, and copied that many. It compares first now.
   §WR77's case for it tried a `stop` before `from`, but only by one.
2. **`String.primOffsetToIndex` promised an index within the string for any
   offset of at least 0.** An offset past the end broke it, and natively would
   have been read past the string's bytes. No caller gives it one. A comment
   said so and the signature did not, and the signature could not: a
   refinement may only call a measure, and a string's end is not one. So the
   promise is made true: each backend takes an offset past the end as the end.

**Measured**, on gmktec7, 300 seconds a part. `promises`: 548,481 calls in 6
programs, each on three backends. `widths`: 4,082 claims proved in 166 programs,
none false, and 3,391 not proved. `elements`: 2,733 proved in 131 programs, none
false, and 3,555 not. `devbox run` sets nixpkgs' hardening list, whose `-fwrapv`
hides a signed overflow from UBSan, so `fuzz.py` empties it (§NA20, D500): the
first runs, made that way, could not have reported one, and these could.
With `--unchecked` every program of `widths` and `elements` fails. Six promises
or bodies of `core`'s broken by hand, one at a time, were each caught by
`promises` in its first program, `start <= r` written `start < r` among them.

**Not covered.** A size above 5,000 where a function allocates that much; an
order or an equality of the program's own, which only the toolchain's packages
may declare today, and which `Dict`'s and `Set`'s promises rest on; other
packages than `core`; and the callbacks' requirements, but where the callback
answers an `Int`.

## LM58 · `core`'s proved functions are broken, and what is still proved is run (2026-12-30, on gmktec7)

**Why.** §LM56 and §LM57 ask the checker about programs made up for it, which
are small. `core` has 851 goals over real code, loops and helpers whose
requirements the checker works out itself, and all of them are proved, so none
of it says what the checker does with such code when it is wrong.

**Dgmk155: a part `mutants` of the `fuzz` gate** (`harness/fuzz_mutants.py`).
Up to 40 functions of ten of `core`'s modules get one change each: `<` for `<=`,
`+ 1` left out, a number moved, `&&` for `||`, `min` for `max`. The checker is
asked for all of `core`'s goals, about three seconds. A change in a function
with a goal refuted or undecided is undone, and it is asked again, until it
proves all that is left. That is run on node, with every primitive that has a
requirement testing it before the call. A promise broken, or a primitive
called outside its requirement, is a false proof. A change may well make a
function wrong in what nobody promised, or endless: a call that does not end
in two seconds, or that ends the program for its size or its stack, is passed
over.

Left as they are: `@trusted` functions, and what `BigInt` functions the checker
reads as arithmetic by their names (`Check.Ops`), `fitsSigned` among them. A
body changed there breaks what is taken on trust. The first try did, and
`BigInt.toInt`'s promise with it. `widths` holds those to what they answer.

**Measured**, on gmktec7, 300 seconds with ten workers: 95 programs; 1,077
changes refused, 2,583 proved, 140 that were not programs. 10,478 calls held,
none broke a promise or a requirement, and 1,170 were passed over. With
`--unchecked`, which undoes nothing, all 12 programs of 40 seconds failed, in
dozens of functions. With nothing changed no call fails.

**Not covered.** The BEAM and native, since what is judged is the proof and
not a backend; a function that no exposed one with arguments the harness can
make reaches; and a change of more than one place in a function.

## LM59 · Sets, wide integers, recursion and given functions, at random too (2026-12-31, on gmktec7)

**Dgmk157: `data` makes what §LM56 left out.** Every function now takes five
arguments more: a `Set Int`, a `BigInt`, an `Int64`, an `Int -> Int` and an
`Int -> (n : Int where 0 <= n && n < 100)`.

- **Sets** are set, removed from, toggled, joined, met, taken away, mapped,
  filtered and folded over. A claim is of a count or of what is a member.
- **`BigInt` and `Int64`** are added, taken away, multiplied, negated, compared
  and turned into each other and `Int`. A claim about one is in its own type,
  and of `BigInt.fromInt` of an `Int` or a length where it is a `BigInt`.
- **Recursion**: one function in five calls itself, along the list or down a
  number, and uses what that answers. Its own promise is what the proof has of
  the inner call.
- **Given functions** are called, mapped with and handed on, or a lambda is made
  and handed on. One that must answer 0 to 99 and is handed one that may not is
  a false proof the first time it is called with such a number.

The generator's own model of these was held to node first: 24 programs with the
checker off, 1,824 calls, each answered as the model says.

**Measured**, on gmktec7. In 1,500 s with eight workers, 2,339 programs: 30,361
functions proved, none of them false, 86,079 not proved, and 122 programs
skipped (§LM56). Of a sample of 1,403 proved in 70 s, 97 answer a set, 88 a
`BigInt`, 38 an `Int64`, and 188 call themselves; as much of what is asked is
proved as before (25%). With `--unchecked`, 40 s: 192 programs, 2 skipped, and
all 190 others fail.

**Not covered**: a function that answers a function, a promise about what a
given function answers for one argument, and recursion between two functions.

## LM60 · A wide value's remainder is small and its quotient is not (2027-01-01, on gmktec7)

`fuzz`'s `widths` proved a claim that is false (seed 20270101):

```
noLess : (b : UInt64) -> (r : UInt64 where r >= b)
noLess b =
    if Bitwise.popCount b <= 9 then 18446744073709551615 else Bitwise.complement (Bitwise.and 1 b)
```

`and 1 b` is `modBy 2 b`, which is an `Int` whatever `b` is (`Bits`). Its lemma is
`b == 2 * q + r`, and `q` was named with the remainder's type, so as an `Int`. The
Omega test is given no range for `q`, and is right. The bit-blaster, which is asked
when a fact holds a bit operation between values or a `popCount`, makes each atom
a word of its type: 32 bits for `q`, which said that `b` is below 2^33. Every claim
that is false only of larger values was then proved. It takes a 64-bit type, a
constant mask under 2^32 (`and`, `or`, `xor`, a field of bits), and a question for
the bit-blaster.

**A quotient is held to its type only where that holds every value of the
dividend's** (`Atom.heldToType`). Any other gets a word as wide as its values, as
the quotient of an exact product does already (review-2026-11-21 R19b).

`corpus/refine/wide-remainder` has the claim at `UInt64` and `Int64`, both refuted
now, and a true one beside them that is still proved. A test of `refine`'s own asks
the bit-blaster for the largest `UInt64` and its remainder.

`oracle` held Z3 to the same mistake, since `oracle_bits.py` gives an atom the range
of its name's type, and so it agreed with the false proof. It has the same
correction, and now agrees with the refutation.

`0.1.0` and `0.1.1` have it.

## LM61 · What is exact is not held to the type it is named for (2027-01-01, on gmktec7)

§LM60's fault was a value of any size held to `Int` because its name says so. Its
places were then looked for by reading, and five more were found, each of which
proved anything at all:

```
bySum : (x : Int where x == 2147483647) -> (a : Int where a == -1) -> (r : {} where modBy (x + x) a == 12)
grown : (xs : Array Int where total xs == 2147483647) -> (b : Int where b <= total xs) -> (r : Array Int where total r == 12)
```

- **What divides** (`Atom.heldToType`). A remainder was held to its type where
  what is divided is one value. `modBy d a` of a negative `a` is as much as `d`,
  which in a refinement may be a sum or a product past `Int`; and by a negative
  `d`, `UInt8`'s is negative. By a divisor that may be 0 it is the dividend, so
  that counts as well.
- **A remainder by what may be 0** had a word as wide as its divisor's
  (`Blast.remainderWord`), and is the dividend, a product past `Int`.
- **The value a model is corrected with** (`Goals.remainderExact`) was wrapped to
  the type, against the lemma, which is exact.
- **`Bitwise` on a product or on such a remainder by a constant** (`Bits.read`)
  took it for a value of the type, so that `Bitwise.shiftRightBy 1 (x * y)` was
  more than any `Int`. It reads the low bits, as the program's does.
- **A measure** is exact (§LM50), and the bit-blaster gave it a word of 32 bits.
  No word holds every integer: a fact that reads a measure is left out of the
  bits, unless the facts bound it within its type. What the others cannot
  satisfy is still proved, and what they can is undecided. `total xs // 1` and
  `modBy d (total xs)` are exact with it (`Atom.heldWith`).

**Dgmk165: `fuzz` has a part `predicates`** (`harness/fuzz_predicates.py`). `sound`
and `widths` make the code random and keep what is claimed of it small, so no
refinement divided by a sum. Here the code is `{}` and the refinement random: sums,
products, divisions and bits at each fixed width, mostly of arguments held to one
value, evaluated in Python at the types' ends. Of the compiler before this it
failed 7 programs in 64, and it found a sixth:

- **`c // -k` in a refinement** was named with no type, its sign in the way of
  `retypeLin`, and so was an `Int`'s, with an `Int64`'s remainder beside it.

`corpus/refine/exact-past-its-type` has one of each, and true ones beside them that
are proved. The other 181 cases' reports are as they were. `oracle_bits.py` has the
same rule. `0.1.0` and `0.1.1` have all of it, and hold a measure to `Int` in every
question, which §LM50 ended on `main`.

## LM62 · A large question may take fewer conflicts (2027-01-01, on gmktec7)

§LM61's fuzzing met a module that took the checker more than five minutes. Its
goal multiplies two values the bits were asked of, `Bitwise.xor b c *
Bitwise.complement b <= 0`, and the budget of 100,000 conflicts (`blastBudget`)
says nothing of what a conflict costs. **The conflicts and the clauses multiplied
stay within a billion now** (`Blast.conflictsWithin`), and at least 1,000
conflicts are always allowed.

| `b` and `c` | clauses | before | now |
|---|---|---|---|
| `Int16` | 9,242 | proved, 80,836 conflicts, 26 s | the same |
| `Int` | 36,562 | undecided, 100,000 conflicts, 100 s | undecided, 27,350, 24 s |
| `Int64` | 145,730 | undecided, 100,000 conflicts, 251 s | undecided, 6,862, 18 s |

One build each. The largest question in the 35 that `corpus/refine` puts to the
bits is 0.03 billion (`clearLowest`), so what they prove is as it was.

## LM63 · A comparison of versions knows what a remainder is (2027-01-01, on gmktec7)

The bug hunt asked `geng package diff` about changes that only hold within `Int`
(§LM61's kind), to see whether it calls one compatible that is not. It did not: a
predicate that names a measure is one it cannot read, and so MAJOR. But of a
requirement added that is true of every value it said

> `x`'s requirement `modBy 4 x < 4` is new, and a caller may not meet it:
> `r[m/4/0;1:p_a0] = 4`

which is MAJOR where nothing changed, for a value there is none of. `Semver.implies`
gave the solver each atom's range and nothing of what a remainder is.

- **It is given `Atom.remainderLemmas` and `Atom.callLemmas` now**, of every atom the
  question reaches, as a goal of the checker is. They are facts of the integers, so a
  change they make compatible is.
- **The values shown are worked out** (`Semver.settled`): a product, a remainder and a
  quotient are what they are of their operands. Where the solver's values then break
  nothing, a product's are tried as itself and 1, and where those do not either the
  answer is that the checker cannot decide, as it is for any other model that fails.
- **Each is written as code writes it**, `modBy 4 (x * y + 1) = 0`, by the checker's own
  functions (`Show.linWritten`, `Show.remainderWritten`), with the values it is of.

The cases are `corpus/refine/semver/arithmetic-holds`, a PATCH that was MAJOR, and
`arithmetic-broken`. A `Bitwise` call with a constant is still shown as the remainders
it is read as. `0.1.0` and `0.1.1` have this.

## LM64 · A recursion may not end by its own promise (2027-01-01, on gmktec7)

**Any lemma could be proved.** The bug hunt wrote some fifty false claims about
recursion and callbacks, and this one built, with what relies on it:

```geng
@lemma
floor : (n : Int) -> ({} where 0 <= n)
floor n =
    let
        _ =
            floor (if n > -2147483648 then n - 1 else n)
    in
    {}
```

A function that needs `0 <= i` was then run with -7. §LM12's check should refuse it,
and its line said `never reached, as what is known on the way here cannot all hold`
of some such claims, and `n goes down` of others. `Walk.Call` recorded the recursive
call after the facts its promise gives were known:

- **A promise that is false rules the call out**, and a call nothing reaches is left
  out of the graphs (§LM14): `n < n`, or `0 == 1`.
- **One about the argument holds it at least 0**, which is half of what shows that it
  goes down.

So the promise was shown by the recursion ending, and the recursion ended by the
promise. **The call is recorded before its own promise is known now**
(`noteRecursion`, in `callRefined` and `callUnknown`). What an earlier call in
the same body promised is known still, since that call has its own line to meet.

`corpus/refine/termination-promise` has five that are refused, a function that is no
lemma among them (the backend drops its call, §LM4), and two that end. `0.1.0` and
`0.1.1` have no termination check and no `@lemma`: §LM4's hole is open there.

## LM65 · Random recursions, each night (2027-01-01, on gmktec7)

§LM64's hole was met by claims written by hand. No part of the `fuzz` gate wrote a
recursion that does not end: `data`'s (§LM56) all count down, and what they promise
is mostly so.

- **Dgmk167 · A part of its own, `recursion`** (`harness/fuzz_recursion.py`). A group is
  one to three functions or lemmas that call themselves and each other: exposed, called
  from one exposed function, so that the loops' invariants are inferred, or local to one.
  What a call gives goes down, up, nowhere or to another argument, and the call is
  written directly, piped, or in a lambda. Half the groups count down to a test, so
  that some are right; most of the other half promise what is false, or something
  of their arguments.

**What the checker takes is followed call by call**, from the ends of `Int` and around
0. Each call reached must end, keep its promise and have its requirements met. A call met
again inside itself with the same arguments never ends, which is known without waiting
for it. More than 2,000 calls are not followed, and say nothing. Arithmetic wraps there,
as it does in a program: a sum no promise relies on is not refused.

**Measured.** On the compiler from before §LM64, 16 of 34 programs fail in 25 seconds,
each for a recursion that never ends. On today's, 852 programs of 40 groups in seven
minutes, 5,155 functions proved and none false. Most functions are refused (57,858),
as most are wrong.

A recursion over an array or a custom type, and a recursive `@measure`, are §LM66's.

## LM66 · Random measures that call themselves (2027-01-01, on gmktec7)

Thirteen false claims about recursive measures (§LM19, §LM23) were tried by hand, and
each was refused. Every other program of `recursion` is now of these
(`harness/fuzz_shapes.py`):

- **A recursive measure or two** of a tree, its arms sums of the parts' measures and
  values, or of an `Int`, a few of which never end; and a lemma or function that
  recurs over the same and promises something of them. Two in five promises are a
  relation that the values seen keep: `m a == 2 * a + 1`, `m a <= n a + 3`.
- **A function over an array**, of its length, whose calls give it with an end taken
  off, reversed, filtered or grown, or what `Array.popFirst` leaves.

A measure in a promise is its definition in whole numbers, and what a function answers
wraps: the checker has the two so, and a promise that holds of one only is a failure.

**Measured.** On the compiler from before §LM64, 11 of 34 programs of these fail in 45
seconds. On today's, 263 programs in seven minutes, 1,395 functions proved and none
false. Most of those seven minutes went to the generator, which now makes a program in
0.2 s: 149 programs in 50 seconds, 726 proved, none false. Of what is proved, a third
promises something of a measure, and most of those recur: inductions over a tree or an
`Int`.

## Dbee1 · Beelink1's work is on `proofs`, its decisions `Dbee<N>`

**Dbee1** — 2026-12-23, Gilbert. Beelink1, the Windows machine, is a third
machine writing decisions (`releasing.md` RL0, Dgmk1). Its decisions are
`Dbee<N>`, counting from 1, and its work on lemmas and proofs is committed
to the branch `proofs`, not `main`.

## LM67 · A failure inside an alternative names the choices that led to it (2027-01-02, on gmktec7)

The `predicates` part of `fuzz` (§LM61) found two false proofs in 1,504 programs of
seed 20270102. Made small, the worse is

```geng
f : (b : Int where b <= 2) -> (r : {} where divFloor (divFloor b 1) 1000 >= -2)
```

For any `b` below 0 the inner quotient is -1, and the outer -1000. The facts were
right: Z3, given the question, answers `sat`. The checker's own search said `unsat`.

**The cause is §LM46's, one level down.** A branch that fails names the choices it
failed by (§LM45), and where the alternative just tried is not among them, its `or`'s
others are not tried. Propagation takes out of an `or` the alternatives the choices
have made false, and §LM46 keeps those, so that when the rest fail the choices that
took them out are named too. But `settle` also takes alternatives out of an `or`
*inside* an alternative. What is left is stronger than what was written, and may fail
where the whole would not; nothing recorded why. A quotient's facts by a divisor that
is not a literal are an `or` for its sign with one in each for the dividend, so two of
them, one dividing by the other, met it.

`Formula.droppedWithin` is those inner alternatives, kept with the ones §LM46 keeps.

**What holds it.**
- The refine suite's random problems were `or`s of `and`s, and never had an `or`
  inside one. They have now, held to the search of the box. The solver before this
  fails that test in each of five seeds at 20,000 problems; this one agreed with the
  box on 60,000, of three shapes. A first version, of sums of three variables, passed
  on the broken solver: a choice seldom made an inner alternative false.
- `corpus/refine/quotient-of-quotient`: the fuzzer's two and the small one, refused.

**0.1 never had it.** Its search learns nothing from a failure: §LM45 is of 0.2.0.

The fuzzer also wrote one program in 3,000 with a product of five values, which a
refinement may not have (§LM37), and called the refusal a failure. It no longer does.
