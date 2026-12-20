# bench/js

The JavaScript backend in Geng against the Haskell's (`docs/m4-self-host.md`
§SH13 to §SH18, Dnene188). Since the cut (§SH17) the binary writes its own
JavaScript only under `GENG_JS_BACKEND=binary`, which the bench sets, and
`harness/js.py` runs it as the `js` gate. `./run.py` stages every accept case that builds for
node, has the Haskell emit it from its stage, and compares what the Geng side
makes of the same stage: the link order (`GENG_DUMP_LINK_ORDER` against
`Geng.Core.Link.linkOrder`) and each file a build writes, byte for byte: the
bare `.js`, a Node script with a source map, a simulation, and
`corpus/browser`'s page and script, each emitted from the stage with its
request dumped (`GENG_DUMP_JS_REQUEST`) and written again by
`Geng.Js.Program.emit`. `--optimize` does the same for `--optimize` builds.
`--stage DIR` checks one stage directory with an `order.txt` and variant
directories beside it, which is how the front end's own build is checked.
`--driver` is `node` (`node/Main.geng`, the default), `native`
(`native/Main.geng`, built under clang) or `both`.
`time.py` measures (§SH18): the front end's stage emitted by the binary
and by both drivers, each printing its phases (`JS_TIMES`), and a build of
`compiler/` with the hand-off and without, warm and cold.
`check-map.js` reads a Node script's map and counts the top-level
definitions it puts at their name.
