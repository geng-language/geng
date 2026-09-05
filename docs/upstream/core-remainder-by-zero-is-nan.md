# `remainderBy 0` puts `NaN` in an `Int`, while its sibling `modBy 0` kills the program

**Repository:** `gren-lang/core`
**Found against:** `gren` 0.6.6, `gren-lang/core` 7.4.2, node 22

## Summary

Three functions in `Math` divide, and a zero divisor gets three different
answers:

| expression | result | kind of answer |
|---|---|---|
| `7 // 0` | `0` | a number |
| `Math.remainderBy 0 7` | `NaN` | not an `Int` |
| `Math.modBy 0 7` | *program stops* | a runtime exception, sometimes silent |

`remainderBy` is the one to fix first. Its type is `Int -> Int -> Int`, and it
returns a value that is not an integer, with no error, no `Maybe`, and no note
in its documentation. The `NaN` then propagates: it compares unequal to
everything including itself, it survives `String.fromInt` as the text `"NaN"`,
and it corrupts any `Int` accumulator it reaches.

## Reproduction

One program asks both siblings, in order. The divisor is computed, so neither
is constant-folded:

```gren
module Main exposing (main)

import Init
import Math
import Node
import Stream
import Task exposing (Task)


zero : Int
zero =
    String.count "ab" - String.count "ab"


main : Node.SimpleProgram a
main =
    Node.defineSimpleProgram
        (\env -> Node.endSimpleProgram (emit env))


emit : Node.Environment -> Task Never {}
emit env =
    Stream.writeLineAsBytes
        ("remainderBy 0 7 = " ++ String.fromInt (Math.remainderBy zero 7))
        env.stdout
        |> Task.andThen
            (\out ->
                Stream.writeLineAsBytes
                    ("modBy 0 7 = " ++ String.fromInt (Math.modBy zero 7))
                    out
            )
        |> Task.map (\_ -> {})
        |> Task.onError (\_ -> Task.succeed {})
```

```console
$ gren make Main --output=app
$ node app
remainderBy 0 7 = NaN
$ echo $?
0
```

The first line is the bug this report is about: an `Int`-typed expression
printed as `NaN`. Bind it — `r = Math.remainderBy zero 7` — and it keeps
answering as a float: `r == 0` is `False`, `r == r` is `False`, and `toFloat r`
is `NaN`.

The second line never prints. stderr is empty — zero bytes — and the exit
status is `0`, so the program that died looks exactly like the program that
finished.

## The `modBy` half is quieter than it looks

Put the `modBy 0` in the program's *first* effect instead — the same program,
with `emit` shortened to a single write:

```gren
emit : Node.Environment -> Task Never {}
emit env =
    Stream.writeLineAsBytes
        ("modBy 0 7 = " ++ String.fromInt (Math.modBy zero 7))
        env.stdout
        |> Task.map (\_ -> {})
        |> Task.onError (\_ -> Task.succeed {})
```

and the message does appear, still on exit `0`:

```console
$ node app
Error: Cannot perform mod 0. Division by zero error.
    at _Debug_crash (app:1049:13)
    …
    at _Scheduler_step (app:295:23)
    at _Platform_dispatchEffects (app:1384:5)
$ echo $?
0
```

The difference is where the crash lands. `Generate/Node.hs` wraps the program
in a `try`/`catch` that prints and does not set a status — that is
gren-lang/compiler#385, filed separately — and that `catch` is still on the
stack during the first synchronous `_Platform_dispatchEffects`.

One write later it is not, and `_Stream_write` in
`core/src/Gren/Kernel/Stream.js` catches the exception instead:

```js
      .then(() => {
        callback(__Scheduler_succeed(stream));
      })
      .catch((err) => {
        callback(
          __Scheduler_fail(__Stream_Cancelled(_Stream_cancellationErrorString(err))),
        );
      });
```

The `.then` hands control to the scheduler, the scheduler runs the
continuation, the continuation throws, and the `.catch` on the same chain takes
it — relabels a division-by-zero as a stream cancellation, then calls
`callback` a second time on a binding that has already resolved, where it is
dropped. `Task.onError` does not see it either; the crash stays silent with the
`onError` placed downstream of it.

So `modBy 0` reached from anywhere after a write is not a loud failure at all.
That swallowing is its own defect and worth a separate report, but it changes
what "the sibling crashes" means here: neither function tells you anything.

## Cause

`core/src/Gren/Kernel/Math.js`:

```js
var _Math_remainderBy = F2(function (b, a) {
  return a % b;
});
var _Math_modBy = F2(function (modulus, x) {
  var answer = x % modulus;
  return modulus === 0
    ? __Debug_crash(11)
    : …
});
```

`modBy` guards the zero divisor; `remainderBy` does not. `//` is unguarded too
but survives by accident: `_Basics_idiv` is `Math.trunc(a / b)`, which is
`Infinity`, and the code generator's inline form appends `| 0`, which turns
that into `0`.

## Suggested fix

Whatever answer is chosen, the three should agree on the shape of it. Three
options, in the order I would rank them:

1. **Total, with the division identity preserved.** `remainderBy 0 n == n` and
   `modBy 0 n == n`, matching `n // 0 == 0`, so that
   `n == (n // d) * d + remainderBy d n` still holds at `d == 0`. Lean and Coq
   define division this way for the same reason. This is what Geng does, and
   the value of it is that no arithmetic expression in the language has a
   non-answer.
2. **Both crash.** Consistent with today's `modBy` — but it puts a second
   runtime exception into a language that advertises none, `//` would have to
   join them to be consistent, and as above the crash is not reliably audible.
3. **`Maybe`-returning siblings**, with the plain names doing (1).

What should not stay is the current state, where the sibling functions
disagree about whether a zero divisor is a crash, a `NaN`, or a `0`.

If (1) is taken, `_Math_remainderBy` becomes:

```js
var _Math_remainderBy = F2(function (b, a) {
  return b === 0 ? a : a % b;
});
```

and `_Math_modBy`'s `__Debug_crash(11)` becomes `x`.

## Documentation, either way

`modBy`'s docstring does not mention that a zero modulus terminates the
program. Whatever is decided about the behaviour, the crash — while it exists —
belongs in the documentation of the only two functions in `core` that can end a
program on ordinary numeric input.
