#!/usr/bin/env python3
"""What a native target could run of the corpus (M3 survey, census 1).

For every `corpus/accept` and `corpus/interop` case: its `requires`, its shape,
the modules it imports sorted by the package that provides them, and the host
effects it reaches by name. The effect scan is lexical: a qualified use
(`Time.every`, or through an `as` alias) or an unqualified use of a name the
import exposes. It reads the case's own sources only; the generated
`Harness.Runner` adds `Console.write` to every accept case on a `task-main`
target, which is counted separately.

    ./bench/native-survey/census/corpus.py            # summary
    ./bench/native-survey/census/corpus.py --cases    # one line per case
    ./bench/native-survey/census/corpus.py --json     # everything
"""
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
CORPUS = REPO / "corpus"
# `harness/core-golden.py`'s link summaries: what `geng-hs` links for each
# accept case, after the passes. The externs listed there are the linker's
# answer, not a lexical guess.
LINK = REPO / "harness/core-golden/link"
# `core`'s externs with no Geng body: what a runtime must supply (externs.py).
CORE_HOST = {
    "Console.write", "Console.writeErr", "Process.sleep", "Random.entropyWith",
    "Time.nowWith", "Time.monotonicWith", "Time.hereWith", "Time.everyWith", "Time.cancelWith",
    "Time.getZoneNameWith", "Bytes.hostEndianness",
    "Inbound.check", "Migrate.check", "Outbound.out",
}


def linked_externs(name: str) -> list[str]:
    f = LINK / f"{name}.txt"
    if not f.exists():
        return []
    text = f.read_text().split("== as emitted\n")[-1]
    out, on = [], False
    for line in text.splitlines():
        if line.startswith("externs"):
            on = True
        elif on and line.startswith("  "):
            out.append(line.strip())
        elif on:
            break
    return out

PACKAGE_ROOTS = {
    "core": REPO / "vendor/gren-lang/core/src",
    "node": REPO / "vendor/gren-lang/node/src",
    "web-streams": REPO / "packages/web-streams/src",
    "crypto": REPO / "packages/crypto/src",
    "url": REPO / "packages/url/src",
    "log": REPO / "packages/log/src",
    "protobuf": REPO / "packages/protobuf/src",
    "beam": REPO / "packages/beam/src",
}


def modules_of(root: Path) -> set[str]:
    return {
        str(f.relative_to(root)).rsplit(".", 1)[0].replace("/", ".")
        for f in root.rglob("*")
        if f.suffix in (".geng", ".gren")
    }


MODULE_PACKAGE = {m: p for p, r in PACKAGE_ROOTS.items() for m in modules_of(r)}

# The host effects in `core`, by the name a program calls. Each maps to the
# `@extern` (or scheduler primitive) behind it.
CORE_EFFECTS = {
    ("Console", "write"): "Console.write",
    ("Console", "writeErr"): "Console.writeErr",
    ("Time", "now"): "Time.now",
    ("Time", "here"): "Time.here",
    ("Time", "every"): "Time.every",
    ("Time", "cancel"): "Time.cancel",
    ("Time", "getZoneName"): "Time.getZoneName",
    ("Process", "sleep"): "Process.sleep",
    ("Process", "spawn"): "Process.spawn",
    ("Process", "kill"): "Process.kill",
    ("Random", "generate"): "Random.entropy",
    ("Random", "seedFromEntropy"): "Random.entropy",
    ("Source", "new"): "Source.new",
    ("Source", "next"): "Source.next",
    ("Source", "close"): "Source.close",
    ("Task", "race"): "Task.race",
    ("Task", "bracket"): "Task.bracket",
    ("Task", "finally"): "Task.finally",
    ("Task", "concurrent"): "Task.concurrent",
    ("Task", "parallel"): "Task.parallel",
    ("Bytes", "getHostEndianness"): "Bytes.hostEndianness",
}
# Modules whose every use is an effect or a fork-only scheduler feature.
EFFECT_MODULES = {"Task.Context", "Inbound", "Outbound", "Migrate", "Extern", "Log"}

IMPORT = re.compile(
    r"^import\s+([A-Z][\w.]*)(?:\s+as\s+([A-Z]\w*))?(?:\s+exposing\s*\(([^)]*)\))?",
    re.M,
)


def scan_case(case: Path) -> dict:
    meta = json.loads((case / "case.json").read_text())
    srcs = sorted((case / "src").rglob("*.geng")) if (case / "src").is_dir() else []
    local = {str(f.relative_to(case / "src")).removesuffix(".geng").replace("/", ".") for f in srcs}
    host_files = sorted(
        str(f.relative_to(case)) for f in (case / "src").rglob("*")
        if f.is_file() and f.suffix in (".js", ".erl", ".hrl", ".c")
    ) if (case / "src").is_dir() else []
    imports: dict[str, str] = {}
    effects: set[str] = set()
    for f in srcs:
        text = f.read_text()
        # Strip comments crudely so a doc comment's example does not count.
        body = re.sub(r"\{-.*?-\}", "", text, flags=re.S)
        body = re.sub(r"--[^\n]*", "", body)
        for m in IMPORT.finditer(body):
            mod, alias, exposing = m.group(1), m.group(2), m.group(3)
            if mod in local:
                continue
            pkg = MODULE_PACKAGE.get(mod, "?")
            imports[mod] = pkg
            names = {alias or mod, mod}
            for (emod, name), effect in CORE_EFFECTS.items():
                if emod != mod:
                    continue
                for q in names:
                    if re.search(rf"(?<![\w.]){re.escape(q)}\.{name}\b", body):
                        effects.add(effect)
                if exposing:
                    exposed = {n.strip() for n in exposing.split(",")}
                    if name in exposed or ".." in exposed:
                        if re.search(rf"(?<![\w.]){name}\b", body[m.end():]):
                            effects.add(effect)
            if mod in EFFECT_MODULES:
                effects.add(mod + ".*")
    kind = case.parent.name
    shape = meta.get("shape", "main" if kind == "interop" else "pure")
    return {
        "case": f"{kind}/{case.name}",
        "kind": kind,
        "shape": shape,
        "requires": meta.get("requires", []),
        "permission": meta.get("permission"),
        "imports": imports,
        "packages": sorted(set(imports.values()) - {"core"}),
        "effects": sorted(effects),
        "host_files": host_files,
    }


# Features the harness's `geng-beam` drops as JavaScript-only (run.py:1037).
JS_ONLY = {"extern-js", "node", "web-streams", "crypto", "crypto-unreleased", "filehandle-metadata"}


def own_externs(case: Path) -> list[tuple[str, list[str], bool]]:
    """The case's own extern declarations: name, row languages, has a body."""
    out = []
    row = re.compile(r"^@(?:extern|externPure)\(\s*(\w+)")
    for f in sorted((case / "src").rglob("*.geng")):
        lines = f.read_text().splitlines()
        i = 0
        while i < len(lines):
            if not row.match(lines[i]):
                i += 1
                continue
            langs = []
            while i < len(lines) and row.match(lines[i]):
                langs.append(row.match(lines[i]).group(1))
                i += 1
            name = lines[i].split(":")[0].strip() if i < len(lines) else "?"
            body = i + 1 < len(lines) and lines[i + 1].startswith(name + " ")
            out.append((name, langs, body))
    return out


# Packages whose externs have rows for js and erlang and none for c.
HOST_ROW_PACKAGES = {"log", "url"}


def classify(row: dict) -> str:
    """The first of: BEAM-only; a JavaScript-only feature (what `geng-beam`
    drops); an extern of the case's own with no body and no `c` row; a package
    whose externs have no `c` row; portable."""
    pk = set(row["packages"])
    if row["kind"] == "interop" or "beam" in pk:
        return "beam-only"
    if set(row["requires"]) & JS_ONLY or pk & {"node", "web-streams", "crypto"}:
        return "js-only"
    if any(not body and "c" not in langs for _, langs, body in row["externs"]):
        return "own-extern-no-c"
    if pk & HOST_ROW_PACKAGES:
        return "package-no-c"
    return "portable"


def main() -> None:
    rows = []
    for kind in ("accept", "interop"):
        for case in sorted((CORPUS / kind).iterdir()):
            if (case / "case.json").exists():
                rows.append(scan_case(case))
    for r in rows:
        r["externs"] = own_externs(CORPUS / r["case"])
        r["linked"] = linked_externs(r["case"].split("/")[1]) if r["kind"] == "accept" else []
        r["class"] = classify(r)

    if "--json" in sys.argv:
        json.dump(rows, sys.stdout, indent=1)
        return
    if "--cases" in sys.argv:
        for r in rows:
            print(f"{r['case']:48} {r['class']:14} {r['shape']:5} "
                  f"pk={','.join(r['packages']) or '-'} "
                  f"req={','.join(r['requires']) or '-'} "
                  f"eff={','.join(r['effects']) or '-'} "
                  f"perm={r['permission'] or '-'}")
        return

    for kind in ("accept", "interop"):
        sel = [r for r in rows if r["kind"] == kind]
        print(f"== {kind}: {len(sel)} cases")
        for cls, n in Counter(r["class"] for r in sel).most_common():
            print(f"  {n:4}  {cls}")
    acc = [r for r in rows if r["kind"] == "accept"]
    print("\n== accept: non-core packages imported (cases)")
    c = Counter(p for r in acc for p in r["packages"])
    for p, n in c.most_common():
        print(f"  {n:4}  {p}")
    print("\n== accept: node/stream/crypto modules imported (cases)")
    c = Counter(m for r in acc for m, p in r["imports"].items() if p in ("node", "web-streams", "crypto"))
    for m, n in c.most_common():
        print(f"  {n:4}  {m}")
    print("\n== accept: node-package permissions (case.json `permission`)")
    c = Counter(r["permission"] for r in acc if r["permission"])
    for m, n in c.most_common():
        print(f"  {n:4}  {m}")
    print("\n== accept: core effects reached by name, by class (cases)")
    by = defaultdict(Counter)
    for r in acc:
        for e in r["effects"]:
            by[e][r["class"]] += 1
    for e in sorted(by):
        print(f"  {sum(by[e].values()):4}  {e:24} " + ", ".join(f"{k} {v}" for k, v in sorted(by[e].items())))
    print("\n== accept: core host externs linked (geng-hs link goldens), by class (cases)")
    by = defaultdict(Counter)
    for r in acc:
        for e in r["linked"]:
            if e in CORE_HOST:
                by[e][r["class"]] += 1
    for e in sorted(by):
        print(f"  {sum(by[e].values()):4}  {e:24} " + ", ".join(f"{k} {v}" for k, v in sorted(by[e].items())))
    port = [r for r in acc if r["class"] == "portable"]
    only = [r for r in port if set(r["linked"]) & CORE_HOST <= {"Console.write"}]
    print(f"\n== portable accept cases linking no core host extern but Console.write: {len(only)}")
    print(f"\n== portable accept cases by shape: {dict(Counter(r['shape'] for r in port))}")
    print(f"   of them reaching no core effect but the runner's Console.write: "
          f"{sum(1 for r in port if not r['effects'])}")


if __name__ == "__main__":
    main()
