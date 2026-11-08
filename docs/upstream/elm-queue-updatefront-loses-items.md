# `Queue.updateFront` that drops the front's only item leaves the rest unreachable

**Repository:** `turboMaCk/queue`
**Found against:** `turboMaCk/queue` 1.2.0 (`master` at `c6605fd`), `elm/core` 1.0.5, `elm` 0.19.1, node 22
**Reproduction:** https://github.com/gilramir/gren-bug-reports/tree/main/2026-11-08-elm-queue-updatefront-loses-items
**Filed:** [turboMaCk/queue#8](https://github.com/turboMaCk/queue/issues/8), 2026-11-08.

The Elm original of `gren-lang/test`'s internal `Queue`
(`test-queue-updatefront-loses-items.md`), which has the same defect in its
latest release. `Queue` keeps a front and a rear list, and its functions rely
on the front being empty only when the rear is too: `front` answers
`List.head fl`, and `dequeue` answers `Nothing` when `fl` is `[]`. Every
function that builds a queue goes through the private `queue` function,
which moves the rear to the front when the front is empty, except
`updateFront`:

```elm
case fl of
    h :: t ->
        Queue (update_ (Just h) t) rl

    [] ->
        Queue (update_ Nothing []) rl
```

When its function answers `Nothing` for a front of one item, the result has
an empty front and a non-empty rear:

| on `singleton 3 \|> enqueue 4 \|> updateFront (\_ -> Nothing)` | result | expected |
|---|---|---|
| `toList` | `[4]` | `[4]` |
| `size` | `1` | `1` |
| `front` | `Nothing` | `Just 4` |
| `Tuple.first (dequeue q)` | `Nothing` | `Just 4` |
| `toList (Tuple.second (dequeue q))` | `[]` | `[]` |

`updateFront` is exposed here, so a program calling it can lose items. The
package's own examples of it all start from a queue with an empty rear,
where the defect does not show. It came with `24c6362` ("implement
singleton and updateFront", 2020) and was kept by `e327330` ("fix
updateFront implementation"); nothing about it is in the tracker.

## Fix

Build both results with `queue`:

```elm
case fl of
    h :: t ->
        queue (update_ (Just h) t) rl

    [] ->
        queue (update_ Nothing []) rl
```
