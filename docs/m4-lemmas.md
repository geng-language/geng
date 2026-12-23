# M4 · Lemmas: what Geng's refinements already say, and a hole

A survey, 2026-12-23, on Beelink1, the Windows machine. Gilbert asked what
Dafny's lemmas and proofs (`requires`, `ensures`, `lemma`, an invariant every
operation keeps) would look like in Geng, what a Geng programmer would want
to prove, and to try it. It starts where `m4-refine-next.md` §RX8.4 and
§RX8.5 left `@lemma`, `@reflect` and `@trusted`: proposed, never built.
Nothing in it is decided but Dbee1. Section numbers are `LM`.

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

## Dbee1 · Beelink1's work is on `proofs`, its decisions `Dbee<N>`

**Dbee1** — 2026-12-23, Gilbert. Beelink1, the Windows machine, is a third
machine writing decisions (`releasing.md` RL0, Dgmk1). Its decisions are
`Dbee<N>`, counting from 1, and its work on lemmas and proofs is committed
to the branch `proofs`, not `main`.
