# What `Task`'s combinators cost

`src/Tasks.gren` times four shapes inside one program, so node's start-up is not
in the numbers, and prints each shape's answer beside its time. The answer has to
agree between every build. `docs/m1b-source.md` §SO22.4 is where the shapes were
chosen, and §SO23 is where the numbers are read.

| shape | what it isolates |
|---|---|
| `andThen` chain, 3,000,000 | the interpreter's step: one `succeed` and one `andThen` frame per link |
| `concurrent`, 100,000 | one scope spawning, answering and disposing of 100,000 processes |
| `map2` left fold, 300,000 | 300,000 two-child scopes, nested |
| `sequence`, 100,000 | `Task.sequence`'s Geng, which D287 made O(n log n) |

Step 8b moved the scheduler from `core`'s kernel into the backend, and its numbers
are compared with 8a's below, the last ones measured on the kernel.

## Running it

```bash
export PATH=../../.devbox/nix/profile/default/bin:$PATH
export GENG_BIN=../../vendor/gren-lang/compiler/geng
node ../../vendor/gren-lang/compiler/app make Tasks --optimize --output=app
node app
```

## Measured

2026-09-16, `--optimize`, node 22, three runs of each build, alternating. Every
run printed the same answers.

| shape | before 8a, ms | 8a, ms |
|---|---|---|
| `andThen` chain, 3,000,000 | 80, 80, 82 | 79, 79, 80 |
| `concurrent`, 100,000 | 42, 43, 44 | 44, 45, 47 |
| `map2` left fold, 300,000 | 453, 470, 473 | 444, 446, 448 |
| `sequence`, 100,000 | 19,877, 20,329, 20,368 | 36, 38, 39 |

"Before 8a" is `core` at 548a9a7. 8a's process-owned wait (D286) allocates a
token per wait and costs nothing these shapes can see.

### 8a against 8b

2026-09-16, `--optimize`, five runs of each build, alternating. 8a is `core`
6d71113 with compiler ab181571's `geng`, and 8b is §SO24. Medians, with the
range.

| shape | 8a, ms | 8b, ms |
|---|---|---|
| `andThen` chain, 3,000,000 | 81 (79–84) | 80 (79–85) |
| `concurrent`, 100,000 | 45 (43–50) | 45 (43–48) |
| `map2` left fold, 300,000 | 451 (438–509) | 561 (520–586) |
| `sequence`, 100,000 | 41 (37–43) | 38 (38–41) |

The `map2` fold is about a fifth slower on 8b, and closes to the same time on
both with `--max-semi-space-size=64`. `m1b-source.md` §SO24.5 is what was tried.
