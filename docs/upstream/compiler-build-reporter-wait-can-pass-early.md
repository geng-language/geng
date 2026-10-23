# `gren make` can exit without printing `Success!`: the wait for the build's reporter thread passes when the thread has not started

**Repository:** `gren-lang/compiler`
**Found against:** `main` at `8da05185` (0.6.6), GHC 9.10.3

## Summary

`compiler#304` reported a `gren make` that ended on `Compiling (2)` instead of
`Success!`. `compiler#326` closed it by having `attemptWithStyle` wait with
`readMVar mvar` before it returns. That wait does not wait for a reporter
thread that has not started yet, so the build's last line can still be lost:
`Success! Compiled N modules.` on success, `Detected problems in N modules.`
on failure. Machines under load hit it, because a build whose modules are
cached is over in milliseconds.

## Reproduction

`~/prj/gren-bug-reports/2026-10-23-build-reporter-starts-late`. The thread
starting late is a matter of scheduling, so `delay.patch` makes it start
late every time: `threadDelay 300000` at the start of the thread
`trackBuild` forks, and nothing else. `run.sh` builds a program that does
nothing three times from an empty `.gren` and prints each build's output
with `cat -A`; `GREN_BIN` points the released `gren` command at a compiler
built from source.

| compiler | each of the three builds prints |
|---|---|
| released 0.6.6 | `Compiling ...^MCompiling (1)^MSuccess! Compiled 1 module.` |
| `main` with `delay.patch` | nothing; the exit status is 0 |
| `main` with `delay.patch` and `fix.patch` | `Compiling ...^MCompiling (1)^MSuccess! Compiled 1 module.` |

With a type error added, the released compiler prints the report on stderr
and `Compiling ...^MDetected problems in 1 module.` on stdout. With
`delay.patch`, stdout is empty, and with `fix.patch` as well it is the
released compiler's again.

## The cause

`Reporting.trackBuild` forks a thread that takes `mvar` when it starts, writes
the progress and the final line, and puts `mvar` back.
`attemptWithStyle` and `reportGenerate` wait for the final line with
`readMVar mvar`, which blocks only while the thread holds `mvar`. If the
thread has not run yet, `mvar` is still full, `readMVar` returns at once, and
`main` returns before the thread writes anything. A thread that has started
but not finished is waited for correctly, which is why `#326` fixed most of
what `#304` saw.

## The fix

`trackBuild` waits for its thread to finish before it returns:

```haskell
        chan <- newChan
        finished <- newEmptyMVar

        _ <- forkIO $
          do
            takeMVar mvar
            putStrFlush "Compiling ..."
            buildLoop chan 0
            putMVar mvar ()
            putMVar finished ()

        result <- callback (Key (writeChan chan . Left))
        writeChan chan (Right result)
        takeMVar finished
        return result
```
