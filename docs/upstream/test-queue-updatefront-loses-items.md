# `Queue.updateFront` that drops the front's only item leaves the rest unreachable

**Repository:** `gren-lang/test`
**Found against:** `gren` 0.6.6, `gren-lang/test` 5.0.0 (`main` at `1366507`), `gren-lang/core` 7.4.2, `gren-lang/node` 6.1.3, node 22
**Reproduction:** https://github.com/gilramir/gren-bug-reports/tree/main/2026-11-07-queue-updatefront-loses-items
**Filed:** [gren-lang/test#5](https://github.com/gren-lang/test/issues/5), 2026-11-08.

`Queue` (internal to the package, vendored from turboMaCk/queue 1.1.0) keeps
a front and a rear array, and its functions rely on the front being empty
only when the rear is too: `front` answers `Array.first q.front`, and
`dequeue` answers `Nothing` when the front has nothing to pop. Every function
that builds a queue goes through the private `queue` pseudo-constructor,
which moves the rear to the front when the front is empty, except
`updateFront`:

```gren
when Array.popFirst q.front is
    Just { first = h, rest = t } ->
        Queue { front = (update_ (Just h) t), rear = q.rear }

    Nothing ->
        Queue { front = (update_ Nothing []), rear = q.rear }
```

When its function answers `Nothing` for a front of one item, the result has
an empty front and a non-empty rear:

| on `singleton 3 \|> enqueue 4 \|> updateFront (\_ -> Nothing)` | result | expected |
|---|---|---|
| `toArray` | `[4]` | `[4]` |
| `size` | `1` | `1` |
| `front` | `Nothing` | `Just 4` |
| `(dequeue q).first` | `Nothing` | `Just 4` |
| `toArray (dequeue q).rest` | `[]` | `[]` |

`Queue` is not exposed and nothing in the package calls `updateFront`, so the
defect is latent.

## Fix

Build both results with the pseudo-constructor:

```gren
when Array.popFirst q.front is
    Just { first = h, rest = t } ->
        queue (update_ (Just h) t) q.rear

    Nothing ->
        queue (update_ Nothing []) q.rear
```

(Found by the refinement checker: the queue's invariant written as a refined
alias over its record is refuted at `updateFront`'s result, `m4-refine-t1.md`
TO7.)
