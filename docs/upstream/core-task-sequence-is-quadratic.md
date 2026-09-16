# `Task.sequence` takes time quadratic in the number of tasks

**Repository:** `gren-lang/core`
**Found against:** `gren` 0.6.6, `gren-lang/core` 7.4.2, `gren-lang/node` 6.1.3, node 22
**Reproduction:** in https://github.com/gilramir/gren-bug-reports, `2026-09-16-task-sequence-quadratic`; `./run.sh` prints the
table below.
**Filed:** not yet.

## Summary

`Task.sequence` is a right fold that adds each result to the front of the array
built so far:

```gren
sequence =
    Array.foldr (\task combined -> task |> andThen (\x -> map (Array.pushFirst x) combined)) (succeed [])
```

`Array.pushFirst` copies the array. So each result is copied once for every task
after it, n²/2 element copies for n tasks. 80,000 tasks that each succeed at
once take 11 to 14 seconds. `Task.concurrent` over the same array takes about
25 ms, because the scheduler fills one mutable array.

## Reproduction

The program times `Task.sequence`, `Task.concurrent` and the fix below over
arrays of `Task.succeed`, doubling the length each time. Then it checks that
the fix gives the same results as `Task.sequence` and stops at the same failure.

```
$ node app
  tasks   sequence ms  concurrent ms  by halves ms
  10000          44             3           7
  20000         426             3           8
  40000        3284             8          14
  80000       14495            21          26
same results and same first failure: yes
```

Doubling the tasks multiplies `sequence`'s time by 4 to 12. The times vary
between runs. A first run gave 29, 352, 2606 and 11127 ms.

## The fix

Run the first half, then the second, and append. Each result is copied once per
level, which is O(n log n), and the tasks still run one at a time in order:

```gren
sequence : Array (Task x a) -> Task x (Array a)
sequence tasks =
    when Array.length tasks is
        0 ->
            succeed []

        1 ->
            when Array.first tasks is
                Just task ->
                    map (\x -> [ x ]) task

                Nothing ->
                    succeed []

        n ->
            let
                half =
                    n // 2
            in
            sequence (Array.slice 0 half tasks)
                |> andThen (\first -> map (\second -> first ++ second) (sequence (Array.slice half n tasks)))
```
