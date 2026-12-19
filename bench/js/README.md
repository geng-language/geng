# bench/js

The JavaScript backend in Geng against the Haskell's (`docs/m4-self-host.md`
§SH13 to §SH15, Dnene188). `./run.py` stages every accept case that builds for
node, has the Haskell emit it from its stage, and compares what the Geng side
makes of the same stage: the link order (`GENG_DUMP_LINK_ORDER` against
`Geng.Core.Link.linkOrder`) and the JavaScript itself (`out.js` against
`Geng.Js.Program`, with the extern files `GENG_DUMP_EXTERN_FILES` wrote), byte
for byte. `--optimize` does the same for `--optimize` builds. `--stage DIR`
checks one stage directory with an `order.txt` and an `externs/` beside it,
which is how the front end's own build is checked.
