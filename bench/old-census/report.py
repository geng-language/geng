#!/usr/bin/env python3
"""Reads what census.inc wrote, by the Geng line that allocated.

    ./report.py BINARY PREFIX [--base PREFIX0] [--top N] [--by line|function]

BINARY is the census build that wrote PREFIX.sites and PREFIX.samples. With
--base, a run of the same binary on less work (the feeding alone, say) is
taken off site by site, so what is left is the extra work's own.

A site is the address `geng_alloc` returned to; when that is in the runtime
(geng.c, geng_prim.h, geng_rt.c), the address the runtime function returned
to instead, marked `via` the helper. Columns, in MB:

  entered   bytes that went into Boehm: promoted, born large, ANY, old
  died      of the followed objects, those a full collection found dead
  dropped   given back by a drop (D1026, D1031) before that
  alive     still reachable at exit
  gcs       full collections a dead one lived through, the mean

`entered` is exact; the other three are the followed objects (all of 256
bytes or more, one in 16 below, weighed 16) and add up to `entered` within
the sampling.
"""

import argparse
import struct
import subprocess
from collections import defaultdict
from pathlib import Path

SAMPLE = struct.Struct("<IIBBBBII4xQQQ")
CAUSES = ["promoted", "large", "any", "old"]
RUNTIME = ("geng.c", "geng_prim.h", "geng_rt.c", "geng.h")


def read_sites(binary: Path, prefix: str):
    lines = Path(prefix + ".sites").read_text().splitlines()
    meta = {}
    sites = {}
    for line in lines:
        parts = line.split()
        if parts[0] in ("geng_alloc", "gc_no", "minors", "clock"):
            meta[parts[0]] = parts[1]
            continue
        sid = int(parts[0])
        nums = [int(x) for x in parts[7:]]
        sites[sid] = ([int(x, 16) for x in parts[1:7]], nums[0::2], nums[1::2])
    nm = subprocess.run(["nm", str(binary)], capture_output=True, text=True).stdout
    base = next(int(l.split()[0], 16) for l in nm.splitlines() if l.endswith(" geng_alloc"))
    shift = int(meta["geng_alloc"], 16) - base
    addrs = sorted({a - shift for s in sites.values() for a in s[0] if a})
    where = symbolize(binary, addrs)
    named = {}
    for sid, (chain, entered, count) in sites.items():
        frames = [where.get(a - shift, ("?", "?")) for a in chain if a]
        own = [i for i, f in enumerate(frames) if not runtime(f)]
        k = own[0] if own else 0
        via = ",".join(f[0] for f in frames[:k])
        named[sid] = (frames[k][0], frames[k][1], via, entered, count)
    return meta, named


def runtime(frame) -> bool:
    """The runtime's helpers, and the record constructors the backend
    writes into program.c, whose caller says more."""
    fn, loc = frame
    if loc.split(":")[0].endswith(RUNTIME):
        return True
    if fn.startswith("geng_step_"):
        return False
    return fn.startswith("geng_") or fn == "?" or (loc.startswith("program.c") and not fn[:1].isupper())


def symbolize(binary: Path, addrs):
    """address -> (function, file:line) of the innermost inlined frame that
    is not the runtime's, else the innermost, with the path cut to what
    follows src/."""
    if not addrs:
        return {}
    out = subprocess.run(
        ["addr2line", "-f", "-i", "-C", "-e", str(binary), "-a"] + [hex(a) for a in addrs], capture_output=True, text=True
    ).stdout.splitlines()
    frames = {}
    current = None
    i = 0
    while i < len(out):
        if out[i].startswith("0x"):
            current = int(out[i], 16)
            frames[current] = []
            i += 1
            continue
        loc = out[i + 1].split(" (discriminator")[0] if i + 1 < len(out) else "?"
        loc = loc.split("/src/", 1)[1] if "/src/" in loc else loc.rsplit("/", 1)[-1]
        frames[current].append((short(out[i]), loc))
        i += 2
    result = {}
    for a, fs in frames.items():
        own = [f for f in fs if not runtime(f)]
        result[a] = own[0] if own else fs[0]
    return result


def short(fn: str) -> str:
    # g_github_ocom_sgilramir_svisiterm_hvt__Vt_oResize__reflowCols -> Vt.Resize.reflowCols
    if fn.startswith("g_") and "__" in fn:
        parts = fn.split("__")
        return parts[1].replace("_o", ".") + "." + "__".join(parts[2:])
    return fn


def table(binary: Path, prefix: str, by: str):
    meta, named = read_sites(binary, prefix)
    rows = defaultdict(lambda: {"entered": [0] * 4, "died": 0.0, "dropped": 0.0, "alive": 0.0, "gcs": 0.0, "dead_n": 0.0, "via": set(), "fn": ""})

    def key(sid):
        fn, loc, via, _, _ = named.get(sid, ("?", "?", "", None, None))
        return (fn if by == "function" or loc.endswith("?") else loc), fn, via

    for sid, (fn, loc, via, entered, count) in named.items():
        k, f, v = key(sid)
        r = rows[k]
        r["fn"] = f
        if v:
            r["via"].add(v)
        for c in range(4):
            r["entered"][c] += entered[c]
    data = Path(prefix + ".samples").read_bytes()
    for off in range(0, len(data), SAMPLE.size):
        site, size, cause, kind, fate, weight, gb, gd, cb, cd, at = SAMPLE.unpack_from(data, off)
        k = key(site)[0] if site else "(no site)"
        r = rows[k]
        w = size * weight
        if fate == 1:
            r["died"] += w
            r["gcs"] += (gd - gb) * weight
            r["dead_n"] += weight
        elif fate == 2:
            r["dropped"] += w
        else:
            r["alive"] += w
    return meta, rows


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("binary")
    p.add_argument("prefix")
    p.add_argument("--base")
    p.add_argument("--top", type=int, default=25)
    p.add_argument("--by", choices=["line", "function"], default="line")
    p.add_argument("--sort", choices=["died", "entered"], default="died")
    a = p.parse_args()
    meta, rows = table(Path(a.binary), a.prefix, a.by)
    if a.base:
        meta0, rows0 = table(Path(a.binary), a.base, a.by)
        for k, r0 in rows0.items():
            r = rows[k]
            for c in range(4):
                r["entered"][c] -= r0["entered"][c]
            for f in ("died", "dropped", "alive", "gcs", "dead_n"):
                r[f] -= r0[f]
            r["fn"] = r["fn"] or r0["fn"]
        print(f"full collections {int(meta['gc_no']) - int(meta0['gc_no'])}, minors {int(meta['minors']) - int(meta0['minors'])}, "
              f"entered {(int(meta['clock']) - int(meta0['clock'])) / 1e6:.1f} MB (less the base)")
    else:
        print(f"full collections {meta['gc_no']}, minors {meta['minors']}, entered {int(meta['clock']) / 1e6:.1f} MB")
    tot = {f: sum(r[f] for r in rows.values()) for f in ("died", "dropped", "alive")}
    ent = [sum(r["entered"][c] for r in rows.values()) for c in range(4)]
    print("entered by cause: " + ", ".join(f"{CAUSES[c]} {ent[c] / 1e6:.1f}" for c in range(4)))
    print(f"followed: died {tot['died'] / 1e6:.1f}, dropped {tot['dropped'] / 1e6:.1f}, alive {tot['alive'] / 1e6:.1f}")
    order = sorted(rows.items(), key=lambda kv: -(kv[1]["died"] if a.sort == "died" else sum(kv[1]["entered"])))
    print(f"{'died':>8}{'%':>5}{'dropped':>9}{'alive':>8}{'entered':>9}{'prom':>7}{'large':>7}{'gcs':>6}  where")
    for k, r in order[: a.top]:
        e = sum(r["entered"])
        gcs = r["gcs"] / r["dead_n"] if r["dead_n"] > 0 else 0
        via = (" via " + ",".join(sorted(r["via"]))) if r["via"] else ""
        label = k if a.by == "function" else f"{k}  {r['fn']}"
        print(f"{r['died'] / 1e6:>8.2f}{100 * r['died'] / max(tot['died'], 1):>5.0f}{r['dropped'] / 1e6:>9.2f}{r['alive'] / 1e6:>8.2f}"
              f"{e / 1e6:>9.2f}{r['entered'][0] / 1e6:>7.2f}{r['entered'][1] / 1e6:>7.2f}{gcs:>6.1f}  {label}{via}")


if __name__ == "__main__":
    main()
