# A crash in the task that continues `HttpClient.send` is lost

**Repository:** `gren-lang/node`
**Found against:** `gren` 0.6.6, `gren-lang/core` 7.6.0, `gren-lang/node` 6.2.0
(and `main` at `982f87c`), node 22
**Filed:** 2026-10-17 as
[node#76](https://github.com/gren-lang/node/issues/76). It is the shape core 7.6.0's `047b54a` fixed in `Crypto`
and `Stream` ([core#169](https://github.com/gren-lang/core/issues/169)), in
`HttpClient.js`. [node#71](https://github.com/gren-lang/node/issues/71) met it
as a side effect: a throw after the task succeeded stopped the program with
nothing on stderr.

## Summary

`_HttpClient_request` answers the scheduler from inside `fetch`'s promise
chain, and the chain ends in a `.catch` that turns an error into a failed
request:

```js
fetch(...)
  .then((res) => { ... return callback(__Scheduler_succeed(...)); })
  .catch((e) => { ... return callback(__Scheduler_fail(...)); });
```

`callback` steps the process there and then, so the task that continues the
response runs inside the `.then`. A crash there, a `Debug.todo` or a throw from
kernel code, is caught by the `.catch` as though the request had failed. The
second `callback` finds the binding already answered, and the crash is gone:
the program ends with nothing on stderr.

| task after `send` | prints | should print |
|---|---|---|
| `Task.andThen (\_ -> Debug.todo "after the response")` | nothing | `Error: TODO in module \`Main\` on line 19` |
| the same, after `Task.succeed {}` in place of the request | `Error: TODO in module \`Main\` on line 19` | the same |

## Reproduction

`~/prj/gren-bug-reports/2026-10-12-httpclient-crash-after-response`: `./run.sh`
builds and runs `src/Main.gren` under `devbox`, which provides `gren` 0.6.6 and
node 22:

```gren
main : Node.SimpleProgram a
main =
    Node.defineSimpleProgram <| \env ->
        Init.await HttpClient.initialize <| \http ->
            Node.endSimpleProgram
                (HttpClient.get "data:text/plain,hello"
                    |> HttpClient.expectString
                    |> HttpClient.send http
                    |> Task.andThen (\_ -> Debug.todo "after the response")
                    |> Task.onError (\_ -> Stream.writeLineAsBytes "the request failed" env.stdout |> Task.map (\_ -> {}) |> Task.onError (\_ -> Task.succeed {}))
                )
```

It prints nothing. Replacing the three `HttpClient` lines with `Task.succeed {}`
prints the `TODO`.

## Fix

Call `callback` outside the chain's `.catch`. Each step answers how to settle
rather than settling, `return () => callback(__Scheduler_succeed(...))`, the
`.catch` answers the same for a failure, and one last `.then((settle) =>
settle())` after the `.catch` settles. The `JSON` case still parses inside the
chain, so a body that is not JSON still fails the request.
