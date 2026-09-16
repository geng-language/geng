# `FileSystem.Lock` reports `UnexpectedError ENOENT` when the lock is released while it checks it

**Repository:** `gren-lang/compiler-node`
**Found against:** `gren` 0.6.6, `gren-lang/compiler-node` 5.0.0, `gren-lang/core` 7.4.2, `gren-lang/node` 6.1.3, node 22
**Reproduction:** in https://github.com/gilramir/gren-bug-reports, `2026-09-16-lock-vanishes-during-metadata`; `./run.sh` prints the table
below.
**Filed:** not yet.

## Summary

Taking a lock that another process holds only briefly often fails with
`UnexpectedError`, when it should end with the lock taken or `AlreadyLocked`.

`aquire` creates the lock directory. If that fails because the directory exists,
it reads the directory's metadata, to see whether the lock is stale. If the
other process removes the lock between those two steps, `metadata` fails with
`ENOENT`, and that failure is handled here:

```gren
LockMetaCheck { path, attempt, result = Err fsErr } ->
    if FileSystem.errorIsFileExists fsErr then
        -- Lock might have been removed while we asked for metadata
        update fsPerm (Lock { path = fromLockPath path, attempt = attempt + 1 }) model

    else
        UnexpectedError { path = fromLockPath path, error = fsErr }
```

The comment describes the right recovery, which is to try to take the lock
again. But the test is for `EEXIST`, which reading a directory's metadata never
fails with, so a lock that has been removed takes the `else` branch.

## Reproduction

`churn.js` creates and removes `.lock` in a tight loop, standing in for another
process that holds the lock very briefly. The program tries to take the lock
2000 times, without retries, releasing it whenever it gets it, and counts how
each attempt ended.

```
$ node app
outcome                      count
UnexpectedError ENOENT         929
already locked                 232
lock acquired                  839
```

The counts vary from run to run, since they depend on timing. A second run gave
1235 `UnexpectedError ENOENT`. With the fix below, the same program gave:

```
outcome                      count
already locked                 325
lock acquired                 1675
```

## The fix

Test for the error that a missing directory gives:

```gren
if FileSystem.errorIsNoSuchFileOrDirectory fsErr then
```
