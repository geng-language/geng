#!/usr/bin/env python3
"""Variants of a native program, built, held to the base's output, and
measured: docs/m4-profile.md T1 (D1001, D1002).

    python3 -I bench/compare/compare.py SPEC.toml [--only NAME,...] [--inputs NAME,...]
        [--json FILE] [--html FILE] [--md] [--no-time]

SPEC names the program, its inputs and its variants (bench/compare/README.md).
Each variant is built once, under .harness-work/compare/builds/, keyed by the
content of everything that goes into it: the program's sources after its
patch, core's after its patch, the compiler's binary and bundle, the passes,
the environment, the script run over the C and the flags. A build is
`geng make --debug-info`; a script then edits the C it kept and its
`compile.sh` compiles it again (D1002), as every variant's aligned build is
compiled, with `-falign-loops=64`.

Every variant's output on every input is held to the base's (the first
variant), with what `strip` matches taken out; and, when SPEC has a `[check]`
patch, a second build of each with it applied, held to the base's second. A
variant that differs is reported and not measured.

It measures `instructions:u`, `cycles:u` and the task's clock in ms (perf
stat, `runs` runs, least and most; `repeat` runs with `--no-time`, which
leaves the clock out), and the aligned build's clock. A program runs from its
input's directory in a fixed environment, since its arguments' length moves
what it runs (§PF7). A difference from the base inside the base's own spread
between runs is marked `~`.

Run it under `systemd-run --user --scope -p MemoryMax=...`, as everything that
builds and runs programs here is.
"""
import argparse
import hashlib
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
WORK = REPO / ".harness-work" / "compare"
FORK = REPO / "vendor" / "gren-lang" / "compiler"
DEVBOX = REPO / ".devbox" / "nix" / "profile" / "default" / "bin"


def expand(p, base=REPO):
    p = Path(os.path.expanduser(str(p)))
    return p if p.is_absolute() else base / p


def sha(*parts):
    h = hashlib.sha256()
    for part in parts:
        h.update(part if isinstance(part, bytes) else str(part).encode())
        h.update(b"\0")
    return h.hexdigest()[:16]


def tree_digest(root, skip=(".git", ".gren", ".devbox", "node_modules")):
    h = hashlib.sha256()
    for path in sorted(root.rglob("*")):
        if any(s in path.parts for s in skip) or not path.is_file():
            continue
        h.update(str(path.relative_to(root)).encode() + b"\0" + path.read_bytes())
    return h.hexdigest()


def run(cmd, **kw):
    proc = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if proc.returncode != 0:
        raise SystemExit(f"failed: {' '.join(map(str, cmd))}\n{proc.stdout}{proc.stderr}")
    return proc.stdout


class Spec:
    def __init__(self, path):
        self.path = Path(path).resolve()
        d = tomllib.loads(self.path.read_text())
        here = self.path.parent
        b = d["build"]
        self.project = expand(b["project"], here)
        self.main = b["main"]
        self.passes = b.get("passes", "")
        self.core = expand(b.get("core", REPO / "vendor/gren-lang/core"), here)
        r = d["run"]
        self.inputs = sorted(expand(r["inputs"], here).glob(r.get("glob", "*.txt")))
        self.strip = re.compile(r.get("strip", r"$^"))
        self.ops = r.get("ops", {})
        self.repeat = r.get("repeat", 3)
        self.runs = r.get("runs", 5)
        self.budget = r.get("budget", {})
        self.check = expand(d["check"]["patch"], here) if "check" in d else None
        self.references = d.get("reference", [])
        self.variants = [dict(v) for v in d["variant"]]
        for v in self.variants:
            for k in ("probe_patch", "core_patch", "script", "check_patch"):
                if k in v:
                    v[k] = expand(v[k], here)
        self.waterfall = d.get("waterfall", {})


def binaries(v):
    geng = expand(v.get("geng_bin", FORK / "geng"))
    app = expand(v.get("app", FORK / "app"))
    return geng, app


def key(spec, v, check):
    geng, app = binaries(v)
    parts = [
        tree_digest(spec.project / "src"),
        (spec.project / "geng.toml").read_bytes(),
        spec.main,
        spec.passes,
        tree_digest(spec.core / "src"),
        geng.read_bytes(),
        app.read_bytes(),
        json.dumps(v.get("env", {}), sort_keys=True),
        " ".join(v.get("cflags", [])),
    ]
    for k in ("probe_patch", "core_patch", "script"):
        parts.append(v[k].read_bytes() if k in v else b"")
    parts.append(check_patch(spec, v).read_bytes() if check else b"")
    return sha(*parts)


def check_patch(spec, v):
    """The check build's patch: the variant's own, for a variant whose change
    the spec's patch does not apply to, or the spec's."""
    return v.get("check_patch", spec.check)


def build(spec, v, check=False):
    """The variant's program, its aligned build beside it: built once."""
    k = key(spec, v, check)
    out = WORK / "builds" / k
    prog, aligned = out / "prog", out / "prog-aligned"
    if prog.exists() and aligned.exists():
        return prog, aligned, k
    shutil.rmtree(out, ignore_errors=True)
    project = out / "project"
    project.mkdir(parents=True)
    for name in ("geng.toml", "geng.lock"):
        if (spec.project / name).exists():
            shutil.copy(spec.project / name, project / name)
    shutil.copytree(spec.project / "src", project / "src")
    # The project's own relative paths (a source directory, a [sources]
    # path) still have to resolve: they are made absolute.
    toml = (project / "geng.toml").read_text()
    toml = re.sub(r'path = "(\.[^"]*)"', lambda m: f'path = "{(spec.project / m.group(1)).resolve()}"', toml)
    (project / "geng.toml").write_text(toml)
    for patch in [v.get("probe_patch")] + ([check_patch(spec, v)] if check else []):
        if patch:
            run(["patch", "-s", "-p1", "-i", str(patch)], cwd=project)
    core = spec.core
    if "core_patch" in v:
        core = out / "core"
        shutil.copytree(spec.core, core, ignore=shutil.ignore_patterns(".git", ".gren", ".devbox", "node_modules"))
        run(["patch", "-s", "-p1", "-i", str(v["core_patch"])], cwd=core)
    geng, app = binaries(v)
    env = dict(os.environ)
    env.update({
        "PATH": f"{DEVBOX}:{env.get('PATH', '')}",
        "GENG_BIN": str(geng),
        "GENG_CORE": str(core),
        "GENG_CC": str(DEVBOX / "clang"),
        "NIX_HARDENING_ENABLE": "",
    })
    if spec.passes:
        env["GENG_CORE_PASSES"] = spec.passes
    env.update(v.get("env", {}))
    run(["node", str(app), "make", spec.main, "--debug-info", f"--output={prog}"], cwd=project, env=env)
    kept = out / "prog.native-build"
    if "script" in v:
        run([sys.executable, "-I", str(v["script"]), str(kept)])
    if "script" in v or v.get("cflags"):
        run(["sh", str(kept / "compile.sh"), str(prog), *v.get("cflags", [])])
    run(["sh", str(kept / "compile.sh"), str(aligned), *v.get("cflags", []), "-falign-loops=64"])
    return prog, aligned, k


# A program is run from its input's directory, by the input's name, in a
# fixed environment: the length of its arguments and environment moves its
# stack, and the instructions it runs move with it. The probe's
# bottom_region ran 2,582.6 M instructions given a relative path and 2,548.8 M
# given the absolute one (m4-profile.md §PF7). Every build's path is as long as
# every other's (builds/<16 hex>/prog).
FIXED_ENV = {"LANG": "C", "PATH": "/usr/bin:/bin"}


def invoke(prog, i):
    return dict(args=[str(prog), i.name], cwd=i.parent, env=FIXED_ENV)


def outputs(spec, prog, inputs):
    got = {}
    for i in inputs:
        c = invoke(prog, i)
        text = run(c["args"], cwd=c["cwd"], env=c["env"])
        got[i.stem] = spec.strip.sub("", text).strip()
    return got


def perf(prog, i, repeat):
    """Instructions, cycles and the task's clock in ms, least and most of
    `repeat` runs."""
    seen = {"instructions:u": [], "cycles:u": [], "task-clock:u": []}
    c = invoke(prog, i)
    for _ in range(repeat):
        p = subprocess.run(["perf", "stat", "-x,", "-e", "instructions:u,cycles:u,task-clock:u", *c["args"]],
                           capture_output=True, text=True, cwd=c["cwd"], env=c["env"])
        for r in p.stderr.strip().split("\n"):
            f = r.split(",")
            if len(f) > 3 and f[2] in seen:
                seen[f[2]].append(float(f[0]))
    if not all(seen.values()):
        raise SystemExit(f"perf stat read nothing for {prog} {i}:\n{p.stderr}")
    span = lambda xs: [min(xs), max(xs)]
    return {"instructions": span([int(x) for x in seen["instructions:u"]]), "cycles": span([int(x) for x in seen["cycles:u"]]),
            "ms": span(seen["task-clock:u"])}


def measure(spec, only, inputs, timed):
    base = spec.variants[0]["name"]
    results = {"spec": str(spec.path), "variants": [], "inputs": [i.stem for i in inputs], "base": base}
    expect = check_expect = None
    for v in spec.variants:
        if only and v["name"] not in only and v["name"] != base:
            continue
        print(f"== {v['name']}", file=sys.stderr)
        prog, aligned, k = build(spec, v)
        row = {"name": v["name"], "key": k, "note": v.get("note", ""), "same": True, "differs": [], "inputs": {}}
        got = outputs(spec, prog, inputs)
        if expect is None:
            expect = got
        row["differs"] = [n for n in got if got[n] != expect[n]]
        if spec.check:
            cprog, _, _ = build(spec, v, check=True)
            cgot = outputs(spec, cprog, inputs)
            if check_expect is None:
                check_expect = cgot
            row["differs"] += [f"{n} (check)" for n in cgot if cgot[n] != check_expect[n]]
        row["same"] = not row["differs"]
        if row["same"]:
            for i in inputs:
                m = perf(prog, i, spec.runs if timed else spec.repeat)
                if timed:
                    m["ms_aligned"] = perf(aligned, i, spec.runs)["ms"]
                else:
                    del m["ms"]
                row["inputs"][i.stem] = m
        results["variants"].append(row)
    return results


# REPORTS

def fmt_range(r, scale=1.0, digits=0):
    a, b = r[0] / scale, r[1] / scale
    return f"{a:,.{digits}f}" if round(a, digits) == round(b, digits) else f"{a:,.{digits}f}–{b:,.{digits}f}"


def rows(results, spec):
    """(variant, input, instructions M, per op, change, cycles' change, ms,
    aligned) for every measured pair. A `!` after the cycles' change marks
    the two moving opposite ways, each by more than the base's own spread:
    a SIMD step, or code compiled without wrapping, counts more
    instructions and takes less time (geng-lang `m4-investigate.md` I4)."""
    base = results["variants"][0]
    out = []
    for v in results["variants"]:
        for name in results["inputs"]:
            m = v["inputs"].get(name)
            if not m:
                continue
            b = base["inputs"].get(name)
            ins = m["instructions"][0]
            change = ""
            cycles = ""
            if b and v is not base:
                spread = (b["instructions"][1] - b["instructions"][0]) / b["instructions"][0]
                d = (ins - b["instructions"][0]) / b["instructions"][0]
                change = (f"{d * 100:+.1f}%".replace("-0.0%", "+0.0%")) + (" ~" if abs(d) <= spread else "")
                if b.get("cycles") and m.get("cycles"):
                    cspread = (b["cycles"][1] - b["cycles"][0]) / b["cycles"][0]
                    dc = (m["cycles"][0] - b["cycles"][0]) / b["cycles"][0]
                    apart = abs(d) > spread and abs(dc) > cspread and (d > 0) != (dc > 0)
                    cycles = (f"{dc * 100:+.1f}%".replace("-0.0%", "+0.0%")) + (" ~" if abs(dc) <= cspread else "") + (" !" if apart else "")
            per = f"{ins / spec.ops[name]:,.0f}" if name in spec.ops else ""
            out.append((v["name"], name, f"{ins / 1e6:,.0f}", per, change, cycles,
                        fmt_range(m["ms"]) if "ms" in m else "", fmt_range(m["ms_aligned"]) if "ms_aligned" in m else ""))
    return out


HEAD = ("variant", "input", "instructions, M", "a line", "change", "cycles", "ms", "aligned, ms")


def kept(table):
    """The columns some row fills, so that `--no-time` and a spec with no
    `ops` print no empty ones."""
    keep = [c for c in range(len(HEAD)) if any(r[c] for r in table)]
    return [HEAD[c] for c in keep], [[r[c] for c in keep] for r in table]


def text_report(results, spec):
    lines = []
    for v in results["variants"]:
        if not v["same"]:
            lines.append(f"{v['name']}: output differs from {results['base']} on {', '.join(v['differs'])}; not measured")
    head, body = kept(rows(results, spec))
    table = [head] + body
    widths = [max(len(r[c]) for r in table) for c in range(len(head))]
    for r in table:
        lines.append("  ".join(cell.rjust(w) if c >= 2 else cell.ljust(w) for c, (cell, w) in enumerate(zip(r, widths))))
    lines.append("~: inside the base's own spread between runs; !: instructions and cycles moved opposite ways")
    return "\n".join(lines)


def md_report(results, spec):
    head, body = kept(rows(results, spec))
    out = ["| " + " | ".join(head) + " |", "|" + "|".join(["---"] * 2 + ["---:"] * (len(head) - 2)) + "|"]
    for r in body:
        out.append("| " + " | ".join(r) + " |")
    for v in results["variants"]:
        if not v["same"]:
            out.append(f"\n{v['name']}: its output differs from {results['base']}'s on {', '.join(v['differs'])}, so it was not measured.")
    return "\n".join(out)


def waterfall_svg(results, spec):
    """Instructions an operation of one input, a bar a variant, with the
    references and the budget drawn across."""
    name = spec.waterfall.get("input") or results["inputs"][0]
    bars = [(v["name"], v["inputs"][name]["instructions"][0] / spec.ops.get(name, 1))
            for v in results["variants"] if name in v["inputs"]]
    if not bars:
        return ""
    lines_ = [(r["name"], r["value"], "#d0544a") for r in spec.references if r.get("input", name) == name]
    if name in spec.budget:
        lines_.append(("budget", spec.budget[name], "#c98a16"))
    top = max([b for _, b in bars] + [v for _, v, _ in lines_]) * 1.1
    # Ticks at a round step: 1, 2 or 5 times a power of ten, four to eight of them.
    mag = 10 ** max(0, len(str(int(top))) - 2)
    tick = next(s * mag for s in (1, 2, 5, 10, 20, 50, 100) if top / (s * mag) <= 8)
    w, h, left, right, bottom = 720, 360, 70, 150, 60
    plot = w - left - right
    bw = min(80, plot / len(bars) * 0.6)
    step = plot / len(bars)
    y = lambda val: h - bottom - (h - bottom - 20) * val / top
    unit = "a line" if name in spec.ops else "in all"
    svg = [f'<svg viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg" role="img" '
           f'aria-label="{html.escape(name)}: instructions {unit}, by variant" font-family="system-ui, sans-serif" font-size="12">']
    svg.append(f'<line x1="{left}" y1="{y(0)}" x2="{left + plot}" y2="{y(0)}" stroke="currentColor" stroke-opacity="0.4"/>')
    for k in range(int(top // tick) + 1):
        val = k * tick
        svg.append(f'<text x="{left - 8}" y="{y(val) + 4:.1f}" text-anchor="end" fill="currentColor" fill-opacity="0.7">{val:,.0f}</text>')
    prev = None
    for n, (label, val) in enumerate(bars):
        x = left + step * n + (step - bw) / 2
        tip = f"{label}: {val:,.0f} instructions {unit}" + (f", {100 * (val - prev) / prev:+.1f}% on the bar before" if prev else "")
        svg.append(f'<g><title>{html.escape(tip)}</title><rect x="{x:.1f}" y="{y(val):.1f}" width="{bw:.1f}" '
                   f'height="{y(0) - y(val):.1f}" fill="#4a7bd0" rx="2"/></g>')
        svg.append(f'<text x="{x + bw / 2:.1f}" y="{y(val) - 6:.1f}" text-anchor="middle" fill="currentColor">{val:,.0f}</text>')
        svg.append(f'<text x="{x + bw / 2:.1f}" y="{h - bottom + 18}" text-anchor="middle" fill="currentColor">{html.escape(label)}</text>')
        prev = val
    # The references' labels in the margin to the right, moved apart when
    # two would overlap.
    placed = []
    for label, val, colour in sorted(lines_, key=lambda lv: -lv[1]):
        ly = y(val) + 4
        while any(abs(ly - p) < 14 for p in placed):
            ly += 14
        placed.append(ly)
        svg.append(f'<g><title>{html.escape(label)}: {val:,.0f}</title><line x1="{left}" y1="{y(val):.1f}" x2="{left + plot}" '
                   f'y2="{y(val):.1f}" stroke="{colour}" stroke-dasharray="5 4"/>'
                   f'<text x="{left + plot + 8}" y="{ly:.1f}" fill="{colour}">{html.escape(label)} {val:,.0f}</text></g>')
    svg.append(f'<text x="{left}" y="{h - 12}" fill="currentColor" fill-opacity="0.7">{html.escape(name)}: instructions {unit}</text>')
    svg.append("</svg>")
    return "\n".join(svg)


def html_report(results, spec):
    title = spec.waterfall.get("title", spec.path.stem)
    head, body = kept(rows(results, spec))
    table = "<tr>" + "".join(f"<th>{html.escape(c)}</th>" for c in head) + "</tr>" + "".join(
        "<tr>" + "".join(f"<td>{html.escape(c)}</td>" for c in r) + "</tr>" for r in body)
    differs = "".join(
        f"<p class=bad>{html.escape(v['name'])}: output differs on {html.escape(', '.join(v['differs']))}; not measured</p>"
        for v in results["variants"] if not v["same"])
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<style>
:root {{ --bg: #fff; --fg: #1d2430; --rule: #d9dde4; }}
@media (prefers-color-scheme: dark) {{ :root {{ --bg: #15181e; --fg: #e3e7ee; --rule: #333a46; }} }}
body {{ background: var(--bg); color: var(--fg); font: 15px/1.5 system-ui, sans-serif; margin: 0 auto; max-width: 960px; padding: 24px 16px; }}
svg {{ width: 100%; height: auto; color: var(--fg); }}
table {{ border-collapse: collapse; font-variant-numeric: tabular-nums; width: 100%; overflow-x: auto; display: block; }}
td, th {{ padding: 4px 10px; border-bottom: 1px solid var(--rule); text-align: right; white-space: nowrap; }}
td:nth-child(-n+2), th:nth-child(-n+2) {{ text-align: left; }}
.bad {{ color: #d0544a; }}
</style></head><body>
<h1>{html.escape(title)}</h1>
<p>{html.escape(spec.waterfall.get("note", ""))}</p>
{differs}
{waterfall_svg(results, spec)}
<table>{table}</table>
<p>A change marked ~ is inside the base's own spread between runs.</p>
</body></html>
"""


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("spec")
    ap.add_argument("--only", default="", help="variants to measure besides the base, by name")
    ap.add_argument("--inputs", default="", help="inputs to run, by name; every one by default")
    ap.add_argument("--json")
    ap.add_argument("--html")
    ap.add_argument("--md", action="store_true", help="print the table as the documents write it")
    ap.add_argument("--no-time", action="store_true", help="instructions and cycles only")
    a = ap.parse_args()
    spec = Spec(a.spec)
    inputs = [i for i in spec.inputs if not a.inputs or i.stem in a.inputs.split(",")]
    results = measure(spec, set(filter(None, a.only.split(","))), inputs, not a.no_time)
    print(md_report(results, spec) if a.md else text_report(results, spec))
    if a.json:
        Path(a.json).write_text(json.dumps(results, indent=1))
    if a.html:
        Path(a.html).write_text(html_report(results, spec))
    return 0 if all(v["same"] for v in results["variants"]) else 1


if __name__ == "__main__":
    sys.exit(main())
