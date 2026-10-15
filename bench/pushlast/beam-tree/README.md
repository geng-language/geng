# An `Array` that grows on the BEAM: the prototype (`m3-pushlast.md` §PL20)

`beam-tree.patch`, against this repository at `c6876cd2`, makes a Geng `Array`
on the BEAM a tuple or, once it is at least `geng_limits:arr_tree_from()` long
and has been grown, sliced or set, a persistent 32-way vector with a start
offset. It was surveyed as a patch, as §PL13's native slice was before D703,
and landed as it is on 2026-10-14 as D715 (§PL21); the patch is kept as the
record of what §PL20 measured, and no longer applies.

The patch touches `geng_prim.erl`'s array section (and the five places it
turned an array into a list), `geng_in.erl`'s two checks on the upgrade path,
`Emit.geng` (`treeFrom`, written into `geng_limits`), `Inbound.geng` (an
`Array` goes out flattened) and `Spec.geng` (`geng_prim:arr()`), and
`harness/beam.py`'s `geng_limits` for the rules.

`arrmodel.erl` holds the primitives to a list by random operations. The
stand-alone measurements of the forms are in `bench/beam-array/`.
