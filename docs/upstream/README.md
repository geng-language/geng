# Upstream bug reports

Defects in stock Gren found while building Geng, written up as they would be
filed. Each file is one report, ready to post to the repository named in its
header; nothing here has been posted yet.

They are kept in this repository rather than only in an issue tracker because
several of them are also entries in `corpus/`: the corpus records what the
current compiler does in a `divergence.txt`, and the report explains why that
behaviour is wrong rather than merely different. When one is fixed upstream, the
corpus entry changes colour on its own.

| File | Repository | Corpus entry |
|---|---|---|
| `core-compare-float-is-not-an-order.md` | `gren-lang/core` | `accept/float-eq-total` |
| `compiler-crashing-program-exits-zero.md` | `gren-lang/compiler` | `accept/int-mod-by-zero` |
| `core-remainder-by-zero-is-nan.md` | `gren-lang/core` | `accept/int-remainder-by-zero` |
| `core-pow-negative-exponent.md` | `gren-lang/core` | `accept/pow-negative-exponent` |

All four were found against **stock `gren` 0.6.6**, `gren-lang/core` 7.4.2,
`gren-lang/node` 6.1.3, node 22.
