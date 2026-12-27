# Layer 1 probes (`docs/m4-terminal.md` §TU19)

`keys/` is a Geng program that runs puritty's `Vt.Keys.encode` over 2488 key
presses: each of vt's keys with each set of shift, ctrl, alt and super, with
shift only on letters and on keys with no character. It groups the presses by
the bytes they send, in legacy mode, `modifyOtherKeys` 2 and kitty's flags 1
and 15, and prints how many byte strings more than one press sends, with
examples (`k<key>/m<mods>`, the key as `Vt.KeyTables` numbers it). It reaches
puritty's `vt` by a path, `~/prj/puritty/vt`. Build it from `keys/` with this
tree's front end and node:

    node ../../../compiler/app make Main --output=out && node out

(with `GENG_BIN` and `GENG_STD` set as `harness/run.py`'s `geng-hs` sets
them).

`split/driver.py HOST` copies `reader.py` to HOST, runs it there under
`ssh -tt` on a pseudo-terminal, and types into it: 200 arrow keys 20 ms apart,
20,000 SGR mouse reports in 4 KiB writes, and a 1 MiB bracketed paste. The
reader makes its terminal raw and logs each read with its time, and the driver
copies the log back as `log-HOST.json`. `split/analyse.py log-HOST.json` counts
the reads that end inside a sequence and how long the next read took.
