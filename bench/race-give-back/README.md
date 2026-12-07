# What a race drops, counted

`docs/releasing.md` §RL19. `case/` is a corpus case, kept out of the corpus
because it fails on every target today: it fills three sources with 3,000
items each, closes them, and reads them all through a loop of `Task.race`
in eight shapes, printing how many items of each source arrived.

| shape | each branch |
|---|---|
| `plain` | `Source.next` |
| `map` | `Source.next`, then `Task.map` |
| `emit` | `Source.next`, then a `Source.emit` (a binding), as puritty's read did |
| `nested` | `race (race x [ y ]) [ z ]`, plain reads |
| `nested-emit` | the same, each read followed by an emit |
| `nested-d1` to `-d3` | `nested`, with `z`'s read behind 1 to 3 emits, which moves it to another round |

To run it, copy it into the corpus and run the harness on it:

```bash
cp -r bench/race-give-back/case corpus/accept/zz-race-shapes
./harness/run.py -t geng-hs -t geng-beam -t geng-c -f zz-race-shapes -v
rm -r corpus/accept/zz-race-shapes
```

`patch.py` applies §RL19.3's two prototypes to the JavaScript a `geng-hs`
run leaves in `.harness-work/geng-hs/w0/app`:

```bash
cp .harness-work/geng-hs/w0/app /tmp/app.js
bench/race-give-back/patch.py /tmp/app.js /tmp/both.js both   # or carry, commit
.devbox/nix/profile/default/bin/node /tmp/both.js
```
