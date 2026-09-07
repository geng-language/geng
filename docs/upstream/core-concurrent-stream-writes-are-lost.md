# Two processes writing to one `Stream` lose output, and the documented remedy has no primitive behind it

**Repository:** `gren-lang/core`
**Found against:** `gren` 0.6.6, `gren-lang/core` 7.4.2, `gren-lang/node` 6.1.3, node 22
**Already open as:** [core#114](https://github.com/gren-lang/core/issues/114),
as a one-line feature request. Nothing here has been filed; this file is the
explanation the request does not carry.

## Summary

`Task.concurrent [ write "one", write "two", write "three" ]` to `env.stdout`
prints **one** line. The other two fail with `Stream.Locked`, and if the failure
handler reports the error on `env.stderr` it hits the same wall, so one of the
two error messages is lost as well.

Three things make this worse than a documented error:

1. **It is not backpressure.** `_Stream_write` calls `stream.getWriter()`,
   which locks the stream synchronously, and releases the lock inside
   `writer.ready.then(...)`. `writer.ready` on an idle stream still resolves in
   a microtask, so the exclusive writer is held across an `await` that had
   nothing to wait for. Any two writes issued in the same tick collide — and
   two processes stepped in the same `_Scheduler_enqueue` round *are* the same
   tick.
2. **The documented remedy cannot be written.** `Stream.Error`'s doc comment
   says of `Locked`: "The stream is already being read or written to. You might
   have to retry the operation." There is no way to wait for the unlock, so a
   retry is a `Process.sleep` busy-loop with no bound on how long it spins and
   no guarantee it ever wins. That is what core#114 is asking for.
3. **The escape hatch has the same check.** `enqueue` is documented as the
   function to "reach for if you experience problems" with `write`, and its
   kernel opens with the identical `if (stream.locked)` failure.

`Task.concurrent` is `core`'s own way to do two things at once, and writing a
line is the most ordinary effect a program has. The two do not compose.

## Reproduction

```gren
module Main exposing (main)

import Init
import Node
import Process
import Stream
import Task exposing (Task)


main : Node.SimpleProgram a
main =
    Node.defineSimpleProgram (\env -> Node.endSimpleProgram (run env))


run : Node.Environment -> Task Never {}
run env =
    let
        report text =
            Stream.writeLineAsBytes text env.stdout
                |> Task.map (\_ -> {})
                |> Task.onError
                    (\error ->
                        Stream.writeLineAsBytes
                            (text ++ ": " ++ Stream.errorToString error)
                            env.stderr
                            |> Task.map (\_ -> {})
                            |> Task.onError (\_ -> Task.succeed {})
                    )
    in
    Task.concurrent [ report "one", report "two", report "three" ]
        |> Task.map (\_ -> {})
        |> Task.andThen (\_ -> Process.sleep 100 |> Task.onError (\_ -> Task.succeed {}))
```

```console
$ gren make Main --output=app
$ node app 2>/dev/null
one
$ node app 2>&1 >/dev/null
two: Locked
```

`three` produces neither a line nor an error: its report went to `env.stderr`
at the same moment as `two`'s, and lost the same race.

## What the fix looks like

Serialize writes per stream instead of refusing them. The kernel already has
the stream object to hang state on, so `_Stream_write` can chain onto a promise
kept there — take the writer when the previous write has settled, rather than
taking it immediately and failing everyone who arrives during the microtask.
That removes `Locked` from `write` and `enqueue` entirely for the
one-stream-many-writers case, which is what core#114 asks for, and leaves
`Locked` meaning what it should: someone else holds a *reader*.

A smaller fix that would not be enough: releasing the lock earlier. The window
would shrink but two writes in one tick would still collide, and that is the
case that matters, because it is what `Task.concurrent` produces.
