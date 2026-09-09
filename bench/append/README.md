# What `++` costs, before and after D138

`docs/m1b-classes.md` §G34.6 step 6 asks for this number: D138 replaced the
runtime `typeof` inside `Gren.Kernel.Utils.append` with a class method and two
instances, and *whether the direct kernel call beats the test it replaces* is a
measurement rather than an argument.

It turned out to be two questions, because the change touched two paths and
only one of them was the `typeof`:

| shape | before D138 | after D138 |
|---|---|---|
| `"{-" ++ text ++ "-}"` — a literal in the chain | one JavaScript `+` chain, because `Generate.CoreJS.Expression` flattened a run of `Basics.append` | two calls to `String.$i$Appendable$String$append`, which is `_String_append` |
| `a ++ b` — no literal | `A2(_Utils_append, a, b)`, and `_Utils_ap` asks `typeof xs === "string"` | the same instance method, no test |
| `xs ++ ys` at `Array a` | the same `_Utils_ap`, falling through to `.concat` | `Array.$i$Appendable$Array$append`, which is `_Array_append` |

The literal-folding special case was keyed on the **name** `Basics.append`,
which D138 deletes, so it stopped firing. It was not restored: doing so means
writing an instance binding's mangled name into the backend, and the measurement
below says it is worth about 2%.

## Running it

Three modules, one per shape, because what is timed is a whole process and the
shapes have to be timed apart. From this directory, with the fork built
(`devbox run build` in `vendor/gren-lang/compiler`):

```bash
export GREN_BIN=../../vendor/gren-lang/compiler/gren
APP=../../vendor/gren-lang/compiler/app

for m in Wrapped Joined Stacked; do
    GENG_CORE_PASSES=case,tailcall node $APP make $m --output=app-$m
done

for m in Wrapped Joined Stacked; do time node app-$m; done
```

The tail-call pass is not optional here: the loops recurse 2,000,000 deep and
overflow the stack without it. The output has to be extensionless, as
`bench/deep-tail-recursion` explains.

## What it said, 2026-09-08

Node 22, best of seven, wall clock for the whole process — so roughly 35 ms of
that is startup, in every row.

| | before D138 | after D138 |
|---|---|---|
| `Wrapped` — `"{-" ++ t ++ "-}"`, 2M | 322 ms | 328 ms |
| `Joined` — `a ++ b` at `String`, 2M | 331 ms | 340 ms |
| `Stacked` — `a ++ b` at `Array Int`, 2M | 215 ms | 215 ms |

"Before" is the two repositories at the commit before D138 landed, rebuilt:
the compiler has to be the old one too, because the new one has no closed
`Appendable` for the old `core` to be checked against.

The three rows are within a few percent and two of them are inside the noise the
loop's own work makes. So the honest summary is **`++` costs what it cost**, and
the interesting number is not here — it is what the two JavaScript shapes cost
with nothing else around them:

| ten million appends, nothing else in the loop | |
|---|---|
| `"{-" + t + "-}"` inline | 70 ms |
| `A2(_Utils_append, …)` twice — the `typeof` | 105 ms |
| `A2(_String_append, …)` twice — the instance | 74 ms |

Measured with a plain Node script over 1,024 distinct inputs, because a constant
operand lets V8 fold the whole loop away and the inline row then reads 9 ms.

**So the direct kernel call does beat the `typeof`** — about 30% on the
operation itself — and it loses about 5% to the literal folding it replaced.
Which of those two you meet depends on the chain: 36% of the corpus measurement's
532 chains have three or more operands (§G34.2), and those are the ones that had
a literal in them.

Neither number is visible in a real program, which is the row above that says
215 ms both ways.
