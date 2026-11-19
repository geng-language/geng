# corpus/quad

The quadratic shapes report (`GENG_QUAD_REPORT`, `docs/m4-quadratic.md`
§QD12, D1070), one case a directory. Each `<case>/src/` is an application's
sources, `Main` its root, and `<case>/expected.txt` is the report's lines for
the application's own modules, the package column left out, sorted.
`harness/quad.py` builds each case on node and compares.

A check's case (`rewalk`, `rewalk-fold`, `accwalk`, `forked`) has functions the
report must name and controls it must not. A refinement's case
(`refine-path`, `refine-field-type`, `refine-descent`, `refine-along`,
`refine-wrapper`, `refine-once`, `refine-fields`: §QD3's seven, in order,
and `refine-in-place`, `m4-refine-wrap.md` §WR41's eighth) is
the false positive the refinement took away, and its `expected.txt` is empty.
Each case's module comment says which function is which. The lines were
recorded from the report and read against that comment before they were kept.
