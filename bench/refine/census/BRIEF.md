# Census brief (shared by every slice)

You are doing one slice of a measured census for a language-design survey. Read-only on the repository: do NOT edit, build, format or commit anything in /home/gram/prj/geng-lang or its vendor checkouts. Do not run the compiler or any builds (memory-limited machine). Only write your output file. Your slice directories and output file are named in your prompt.

## Background
Geng is a fork of the Gren language (Elm-like, pure functional; `when x is` is `case x of`; files are `.geng`). We are surveying adding **refinement types** (Liquid Haskell style: a base type plus a predicate, checked after type inference by a path-sensitive checker, erased afterwards). The headline API is e.g.
`Bytes.getAt : (b : Bytes) -> (i : Int where 0 <= i && i < Bytes.length b) -> UInt8` — no `Maybe`, and a caller proves the index with the test it would write anyway (`if at >= 0 && at < Bytes.length b then ...`), with the checker refusing unproven calls.
Today such reads answer `Maybe`, so code is full of `Nothing` branches its authors know cannot happen, filled with a placeholder (0, "", an empty array, the input unchanged, a default) or a crash, plus clamps. The census asks, for each such site: what fact would make the branch go away, and would a first design reach it?

**The first design** (call it RT1): refinements on function arguments, results and let-bound functions; predicates are linear integer arithmetic (+, -, multiplication by constants, comparisons, &&, ||, not) over Int variables and *measures* — `Array.length`, `Bytes.length`, `String.length` (assume one exists and is sensible), `Dict.count`, `Set.size`; path-sensitive (facts from enclosing `if`/`when` tests and from refined arguments); results can be refined (e.g. `Array.length (Array.pushLast x a) == Array.length a + 1`, `Array.first` on a non-empty array returns a plain value). RT1 has NO set reasoning (no "key is in Dict") and NO abstract refinements (no predicates on a container's elements relating them to another value). Geng's Int is 32-bit and wraps.

**Fact classes**:
- `size`: linear arithmetic over measures/indices (index in bounds, array non-empty, count > 0, offset+n <= length).
- `membership`: a key known to be in a Dict/Set (needs set reasoning: beyond RT1).
- `pairing`: agreement between two collections (e.g. two Dicts with the same keys, a reverse index). Equal counts are size; same key sets are membership; "each value names its own key" needs abstract refinements.
- `structural`: invariants about shape/back-pointers/graph structure, or "this list was built so that it has form X" (e.g. a parser produced a non-empty token run; an AST invariant established elsewhere), beyond refinements.
- `real`: the Nothing / failure branch is genuinely reachable by design (input can end, user data can be missing) and is handled properly — NOT an impossible branch. Record these too, with a short reason, but they are not the point.
Separately mark `restructure` = yes when the cheaper fix is a better type (a non-empty `{ first : a, rest : Array a }`, a custom type that makes the state unbuildable).

**Reachability**: look hardest for "impossible" branches that are actually reachable. Example from the past: an LRU cache's `put` had an "impossible" `Nothing`, reached by `newLRUCache 0 |> put "a" 1` (capacity 0). For any branch you judge reachable-but-treated-as-impossible, give the concrete call/input that reaches it and what wrong answer results. Be careful and concrete; these will be verified by hand.

## What to look for
Exclude test directories (`tests/`, `test/`). Find candidate sites with grep (use `--include='*.geng'`; the shell is zsh, so quote globs) for at least:
- `Array.get`, `Array.first`, `Array.last`, `Array.popFirst`, `Array.popLast`, `Dict.get`, `Set`/`Dict` min/max/first lookups, `Bytes.get`, `String.` operations answering Maybe (`at`, `first`, `last`, `popFirst`, `popLast`, `toInt`, uncons-likes), and any other Maybe-answering lookup used as "known Just" (including the package's own helpers);
- `Maybe.withDefault` (judge whether the default stands for an impossible case or a real default);
- `Debug.todo`, and branches producing a crash or Unreachable-like value;
- comments containing impossible / cannot happen / can't happen / never / unreachable / should not happen;
- clamps: `clamp`, `max 0`, `min (... length ...)`, or index arithmetic silently clamped.
Read enough context for each site to judge it. Group identical idioms in one function if they are the same fact (note the count in the note).

## Output
Write a TSV file to your output path, with a header line and one row per site (or per group of identical sites in one function), columns:
`file	line	call	branch	class	rt1	wrap	restructure	reachable	note`
- file: path relative to /home/gram/prj/geng-lang; line: line number of the call
- call: e.g. `Array.get`, `Dict.get`, `withDefault`, `todo`, `clamp`, `comment`
- branch: what the failing branch does: `placeholder` (answers a made-up value), `crash`, `propagate` (passes Nothing/Err upward properly), `default` (a real, meaningful default), `clamp`
- class: size | membership | pairing | structural | real
- rt1: yes (RT1 would remove the branch, given refinements on the functions involved) | invariant (yes, but only with a refinement the author must write on a loop/recursive function's parameter or a record field) | no
- wrap: yes if the proof needs to know some + or - does not overflow 32 bits, else no
- restructure: yes or no
- reachable: no | yes | unsure
- note: one line: the fact, and for reachable=yes the input that reaches it and the wrong result.

At the end of your final message (not the file) give: total rows, counts by class, by rt1 and by branch, every reachable=yes row in full with its reproduction, and 3–5 representative examples of each class with file:line. Keep the final message under 700 words.
