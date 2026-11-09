# bench/compare — variants of a native program, held to the base and measured

`docs/m4-profile.md` T1 (D1001, §PF7). A spec names a program, its inputs and
its variants; `compare.py` builds each variant once, holds its output on every
input to the first variant's, and measures what the surveys measured by hand:
instructions, cycles and the task's clock, least and most of several runs, and
the clock again of a build with loops aligned. Its table shows the change in
cycles beside the change in instructions, and marks with `!` a row where the two
move opposite ways, each by more than the base's own spread: instructions are
not time (a SIMD step, or code compiled without wrapping, counts more and runs
faster; geng-lang `m4-investigate.md` I4).

    systemd-run --user --scope -q -p MemoryMax=12G \
      python3 -I bench/compare/compare.py bench/compare/puritty.toml \
        [--only E2] [--inputs vte-scrolling,ls] [--no-time] \
        [--md] [--json FILE] [--html FILE]

It prints a table (`--md`: the documents' form), writes the measurements as
JSON, and writes a page: the table, and a bar for each variant of
instructions an operation on the spec's `[waterfall]` input, with its
references and budget drawn across. It exits 1 when a variant's output
differs from the base's; that variant is reported and not measured.

## A spec

```toml
[build]
project = "~/prj/puritty/probes/geng/core"   # geng.toml, geng.lock, src/
main = "Hot"
passes = "specialize,...,inplace"            # GENG_CORE_PASSES, or the default
core = "vendor/gren-lang/core"                # the default

[run]
inputs = "../../.harness-work/compare/inputs/puritty"
glob = "*.txt"
strip = " in [0-9]+ ms"      # taken out of the output before it is compared
runs = 5                     # perf stat runs a measurement
repeat = 3                   # with --no-time
ops = { "vte-scrolling" = 2666667 }   # for "a line"
budget = { "vte-scrolling" = 480 }    # drawn on the page

[check]                      # a second build of each variant with this patch,
patch = "puritty-pages.patch"   # held to the base's second build

[[reference]]                # drawn on the page
name = "Alacritty"
input = "vte-scrolling"
value = 431

[[variant]]                  # the first is the base
name = "probe"

[[variant]]
name = "E2"
probe_patch = "../core-survey/variants/e2-probe-get-at.patch"   # -p1, in the project
core_patch = "../core-survey/variants/e2-core-get-at.patch"     # -p1, in a copy of core
env = { GENG_UNCHECKED_REFINEMENTS = "1" }
# check_patch = "..."        # the check build's patch for this variant, when
#                            # the spec's does not apply to its change
# script = "fused.py"        # python3 -I script BUILD_DIR, over the kept C
# cflags = ["-O3"]           # after the build's own
# geng_bin = "...", app = "..."   # another build of the compiler
```

Paths are relative to the spec. A variant's build is
`.harness-work/compare/builds/<key>/`, the key a digest of the program's
sources, core's, both patches, the compiler's binary and bundle, the passes,
the environment, the script and the flags, so an unchanged variant is not
built again and a changed one never reads an old build. A script's edits, the
flags and the aligned build are compiled by the build's own `compile.sh`
(D1002), so every variant's C is compiled the same way.

**Each program runs from its input's directory, by the input's name, in a
fixed environment.** The length of a program's arguments and environment moves
its stack, and what it runs moves with it: the probe's `bottom_region` runs
2,582.6 M instructions given its input by a relative path and 2,548.8 M by the
absolute one (§PF7).

## puritty's inputs

`puritty.toml` reads `.harness-work/compare/inputs/puritty/`, which is not
in the repository: `ls`, `cup` and `gitlog` are puritty's
`probes/throughput/gen.py DIR`, the `vte-*` files its `gen-vtebench.py
BENCHMARKS DIR`, vtebench's benchmarks captured from a pty
(`~/prj/puritty/docs/geng-plan.md`, "Inputs"). `puritty-ops` beside it is
`bench/core-survey/ops.py`'s, for callgrind.

`va27/va27.toml` is `m4-puritty.md` §VA27's: six changes to the probe's own
logic and one to the runtime, alone and together, its patches beside it,
against puritty 51a1ec3's probe.
