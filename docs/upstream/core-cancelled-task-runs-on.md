# A cancelled task keeps running once the operation it was waiting on finishes

**Repository:** `gren-lang/core`
**Found against:** `gren` 0.6.6, `gren-lang/core` 7.4.2, `gren-lang/node` 6.1.3, node 22
**Reproduction:** in https://github.com/gilramir/gren-bug-reports, `2026-09-16-cancelled-task-runs-on`; `./run.sh` prints the
transcript below.
**Filed:** not yet.

## Summary

`Process.kill` stops a process by calling the cancel function of the operation
it is waiting on, if there is one, and setting the process's task to `null`.
`Task.concurrent` cancels its other tasks the same way when one of them fails.
Most operations have no cancel function. `FileSystem.readFile` is one of them.
When such an operation finishes, its callback runs anyway. The callback sets
the process's task again and puts the process back on the queue, so the
cancelled process carries on from where it was stopped:

```js
} else if (rootTag === __1_BINDING) {
  proc.__root.__kill = proc.__root.__callback(function (newRoot) {
    proc.__root = newRoot;          // runs even after rawKill set __root to null
    _Scheduler_enqueue(proc);
  });
  return;
}
```

So cancelling a task does not stop it doing whatever comes next. A process that
was killed while reading a file goes on to act on what it read. A task in a
`Task.concurrent` whose sibling failed goes on after the `concurrent` has
already failed and its caller has handled the error.

## Reproduction

The program cancels a task twice while it waits on `FileSystem.readFile`. The
first time it uses `Process.kill`. The second time it fails the other task in a
`Task.concurrent`. After each, the cancelled task prints a line. Neither line
should appear.

```
$ node app
1. Process.kill
   killed
   the killed process ran on
2. Task.concurrent
   concurrent failed: the other task failed
   the cancelled sibling ran on
done
```

| cancelled by | prints after cancellation | expected |
|---|---|---|
| `Process.kill` | `the killed process ran on` | nothing |
| `Task.concurrent`, sibling failed | `the cancelled sibling ran on` | nothing |

## The fix

Ignore a callback for a binding the process is no longer waiting on:

```js
} else if (rootTag === __1_BINDING) {
  var binding = proc.__root;
  binding.__kill = binding.__callback(function (newRoot) {
    if (proc.__root !== binding) {
      return;
    }
    proc.__root = newRoot;
    _Scheduler_enqueue(proc);
  });
  return;
}
```

With that patched into the built program, neither line was printed.
