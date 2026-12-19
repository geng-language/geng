# bench/js

The JavaScript backend in Geng against the Haskell's (`docs/m4-self-host.md`
§SH13, §SH14, Dnene188). `./run.py` stages every accept case that builds for
node, has the Haskell emit it from its stage, and compares what the Geng side
makes of the same stage. So far that is the link order (`GENG_DUMP_LINK_ORDER`
against `Geng.Core.Link.linkOrder`). `--stage DIR` checks one stage directory
with an `order.txt` beside it, which is how the front end's own build is
checked.
