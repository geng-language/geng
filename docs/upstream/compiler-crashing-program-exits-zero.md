# A node program that crashes exits with status 0

**Repository:** `gren-lang/compiler`
**Found against:** `gren` 0.6.6, node 22

## Summary

`Generate.Node.sandwich` wraps the whole generated program in a `try` that
catches everything and calls `console.error(e)`. It never sets an exit status,
so a program that died reports success:

```console
$ node app
Error: Cannot perform mod 0. Division by zero error.
    at _Debug_crash (…)
    …
$ echo $?
0
```

Anything that decides whether a run worked by looking at the exit status — a
shell script, `make`, CI, a supervisor, a test harness, `&&` — is told the
program succeeded. A crash in production is invisible to the thing whose job is
to notice it.

## Reproduction

```gren
module Main exposing (main)

import Init
import Math
import Node
import Stream
import Task exposing (Task)


main : Node.SimpleProgram a
main =
    Node.defineSimpleProgram
        (\env -> Node.endSimpleProgram (emit env))


emit : Node.Environment -> Task Never {}
emit env =
    Stream.writeLineAsBytes (String.fromInt (Math.modBy 0 7)) env.stdout
        |> Task.map (\_ -> {})
        |> Task.onError (\_ -> Task.succeed {})
```

```console
$ gren make Main --output=app
$ node app > /dev/null 2>&1 ; echo $?
0
```

Any other crash reaches the same place: `Debug.todo`, a failed `Debug.log` on a
cyclic value, a `RangeError` from deep non-tail recursion.

## Cause

`compiler/src/Generate/Node.hs`:

```haskell
sandwich :: Name.Name -> B.Builder -> B.Builder
sandwich moduleName javascript =
  let name = Name.toBuilder moduleName
   in [r|#!/usr/bin/env node

try {
|]
        <> javascript
        <> …
        <> [r|.init({});
}
catch (e)
{
console.error(e);
}
|]
```

The `catch` is what turns an uncaught exception — which node would otherwise
report and exit `1` for — into a printed message and a clean exit.

## Suggested fix

Set a failing status in the handler:

```js
catch (e)
{
console.error(e);
process.exitCode = 1;
}
```

`process.exitCode` rather than `process.exit(1)`, so that anything already
queued on the event loop still drains, which is the behaviour node gives an
uncaught exception anyway.

`Generate/Html.hs` has the same `try`/`catch`, and there the swallowing is
arguably right — a browser page has no exit status and an uncaught exception
there is reported by the browser. The suggestion applies to `Node.hs` only.

## A related question

It is worth asking separately whether the `try` should be there at all. Node's
default handling of an uncaught exception already prints the error and exits
non-zero; the wrapper's only added value is the message format, and its cost is
that the failure looks like a success. Removing it would also restore
`unhandledRejection` and `uncaughtException` behaviour for embedders.
