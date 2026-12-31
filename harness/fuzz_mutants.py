"""`fuzz.py`'s part `mutants`: `core`'s proved functions broken, and the
checker's word on what is left held to what running it shows.

The other parts ask the checker about programs made up here, which are small.
This one asks about real proofs, `core`'s own: a few tokens of its functions'
bodies are changed, `<` for `<=`, `+ 1` left out, an index one along, and the
checker is asked for every goal of `core` again. A change in a function it now
refuses is undone, until it proves all of what is left. That is then run, with
every primitive that has a requirement testing it first: a promise broken, or a
primitive called outside its requirement, is a proof of something false.

A changed function may be wrong in what nobody promised, and may never end:
neither is the checker's to say, and a call that does not end, or runs out of
stack, is passed over."""

from __future__ import annotations

import random
import re
import shutil
import subprocess
import time
from pathlib import Path

import fuzz_promises as promises

# The modules whose goals are the checker's to prove. `Dict` and `Set` state
# theirs of `@trusted` functions, whose promises no proof is behind.
MODULES = ["Array", "Array.Builder", "BigInt", "Bytes", "Bytes.Builder", "Bytes.Decode", "Bytes.Encode", "Bytes.Owned", "Char", "String"]

# What the program that runs them prints with.
PRINTS = ["String.fromInt"]

# What the checker reads as arithmetic by its name, whatever its body says
# (`Check.Ops`'s `bigIntOperation`, `Width.bitsArity`): a body changed there
# breaks what is taken on trust, which is `widths`' to try, and no proof.
KNOWN = [f"BigInt.{n}" for n in "add mul subBy negate abs min max fromInt fromInt64 isZero isNegative isEven isOdd fitsSigned fitsUnsigned and or xor complement shiftLeftBy shiftRightBy maskTo toSigned".split()]

# Numbers a built program has once each, which `patched` writes over.
STOP, START = 123454321, 987654321

CHANGES: list[tuple[str, list[str]]] = [
    (r"(?<= )<=(?= )", ["<", "==", ">="]),
    (r"(?<= )>=(?= )", [">", "==", "<="]),
    (r"(?<= )<(?= )", ["<=", ">"]),
    (r"(?<= )>(?= )", [">=", "<"]),
    (r"(?<= )==(?= )", ["<=", ">="]),
    (r"(?<= )\+(?= )", ["-"]),
    (r"(?<= )-(?= )", ["+"]),
    (r"(?<= )&&(?= )", ["||"]),
    (r"(?<= )\|\|(?= )", ["&&"]),
    (r" [+-] 1\b(?!\.)", ["", " + 2", " - 2"]),
    (r"(?<![\w.\"'#-])0(?![\w.\"'])", ["1", "-1"]),
    (r"(?<![\w.\"'#-])1(?![\w.\"'])", ["0", "2"]),
    (r"(?<![\w.\"'#-])[2-9]\d*(?![\w.\"'])", ["0", "1", "255"]),
    (r"(?<![\w.])min(?= )", ["max"]),
    (r"(?<![\w.])max(?= )", ["min"]),
]


class Definition:
    def __init__(self, module: str, name: str, first: int, last: int, at: int, body: str, marks: str) -> None:
        self.module, self.name, self.first, self.last, self.at, self.body, self.marks = module, name, first, last, at, body, marks

    @property
    def whole(self) -> str:
        return f"{self.module}.{self.name}"


class Source:
    """One of `core`'s modules, and where its functions are."""

    def __init__(self, name: str, path: Path) -> None:
        self.name, self.path, self.text = name, path, path.read_text()
        self.module = promises.Module(name, self.text)
        self.definitions: dict[str, Definition] = {}
        marks: dict[str, str] = {}
        for m in re.finditer(r"^((?:@.*\n)+)([a-z]\w*) :", self.text, re.M):
            marks[m[2]] = m[1]
        for m in re.finditer(r"^([a-z]\w*)(?: [^\n=:]*)? =\n((?:(?:[ \t]+.*)?\n)*)", self.text, re.M):
            first = self.text.count("\n", 0, m.start()) + 1
            self.definitions[m[1]] = Definition(name, m[1], first, first + m[0].rstrip().count("\n"), m.start(2), m[2], marks.get(m[1], ""))

    def at_row(self, row: int) -> str:
        """The function whose body or signature ROW is in."""
        for d in self.definitions.values():
            if row <= d.last:
                return d.whole
        return ""


def read(core: Path) -> dict[str, Source]:
    out = {}
    for f in sorted((core / "src").rglob("*.geng")):
        name = ".".join(f.relative_to(core / "src").with_suffix("").parts)
        out[name] = Source(name, f)
    return out


class Calls:
    """Which of `core`'s functions each one reaches."""

    def __init__(self, sources: dict[str, Source]) -> None:
        self.next: dict[str, set[str]] = {}
        self.marks: dict[str, str] = {}
        for s in sources.values():
            for d in s.definitions.values():
                words = set(re.findall(r"(?<![\w.])(?:[A-Z]\w*\.)*[a-z]\w*", promises.uncommented(d.body)))
                self.next[d.whole] = {s.module.full(w) for w in words}
                self.marks[d.whole] = d.marks
        self.kept: dict[str, set[str]] = {}

    def of(self, name: str) -> set[str]:
        if name not in self.kept:
            seen, todo = {name}, [name]
            while todo:
                for n in self.next.get(todo.pop(), ()):
                    if n not in seen and n in self.next:
                        seen.add(n)
                        todo.append(n)
            self.kept[name] = seen
        return self.kept[name]


class Change:
    def __init__(self, d: Definition, at: int, end: int, new: str, line: str) -> None:
        self.d, self.at, self.end, self.new = d, at, end, new
        self.line = line

    def __str__(self) -> str:
        return f"{self.d.whole}: {self.line}"


def sites(d: Definition) -> list[tuple[int, int, str]]:
    """The places in a body a change can be made, its comments and its texts
    left alone."""
    plain = re.sub(r"\{-.*?-\}|--[^\n]*|\"(?:[^\"\\\n]|\\.)*\"|'(?:[^'\\\n]|\\.)+'", lambda m: re.sub(r"[^\n]", "\0", m[0]), d.body, flags=re.S)
    return [(m.start(), m.end(), new) for pattern, news in CHANGES for m in re.finditer(pattern, plain) for new in news]


def changes(r: random.Random, sources: dict[str, Source], calls: Calls, many: int) -> list[Change]:
    """MANY changes, each in a function of its own."""
    kept = set().union(*(calls.of(p) for p in PRINTS + KNOWN))
    found = [d for m in MODULES for d in sources[m].definitions.values() if d.whole not in kept and "@trusted" not in d.marks and sites(d)]
    # a function is as likely as it has places, up to a dozen
    out: list[Change] = []
    weights = [min(12, len(sites(d))) for d in found]
    while len(out) < many and found:
        d = r.choices(found, weights)[0]
        i = found.index(d)
        del found[i], weights[i]
        at, end, new = r.choice(sites(d))
        lines = (d.body[:at] + "«" + d.body[at:end] + "» → «" + new + "»" + d.body[end:]).split("\n")
        out.append(Change(d, at, end, new, next(x for x in lines if "«" in x).strip()))
    return out


def written(sources: dict[str, Source], made: list[Change], core: Path) -> None:
    """MADE, and nothing else, changed in the copy of `core` at CORE."""
    for m in MODULES:
        s = sources[m]
        text = s.text
        for c in sorted((c for c in made if c.d.module == m), key=lambda c: -c.d.at):
            text = text[: c.d.at + c.at] + c.new + text[c.d.at + c.end :]
        (core / "src" / (m.replace(".", "/") + ".geng")).write_text(text)


def copied(std: Path, to: Path) -> None:
    """The standard packages at TO, `core` a copy to change."""
    shutil.rmtree(to, ignore_errors=True)
    to.mkdir(parents=True)
    for package in std.iterdir():
        if package.name == "core":
            shutil.copytree(package, to / "core", ignore=shutil.ignore_patterns("tests", "*_tests", ".*"))
        else:
            (to / package.name).symlink_to(package)


# --------------------------------------------------------------- running them


def guarded(core: Path) -> int:
    """Each primitive with a requirement made to test it, in the copy of `core`
    at CORE, and how many were."""
    done = 0
    for f in sorted((core / "src").rglob("*.geng")):
        text = f.read_text()
        here = ".".join(f.relative_to(core / "src").with_suffix("").parts)
        out, last = [], 0
        for m in re.finditer(r"^((?:@prim\(.*\n)(?:@.*\n)*)([a-z]\w*) : (.*)\n", text, re.M):
            toks = promises.tokens(m[3])
            if "where" not in toks and "Nat" not in toks or "=>" in toks:
                continue
            t = promises.Reader(toks).function()
            if t[0] != "fn":
                continue
            names, needs = [], []
            for i, a in enumerate(t[1]):
                name = f"a{i}"
                while a[0] == "named":
                    name = a[1] or name
                    if a[3]:
                        needs.append(" ".join(a[3]))
                    a = a[2]
                if a == ("app", "Nat", []):
                    needs.append(f"0 <= {name}")
                names.append(name)
            if not needs:
                continue
            given = " ".join(names)
            test = " && ".join(f"({n})" for n in needs).replace("== - 1", "== -1")
            # a signature may name its own module's measures in full
            test = re.sub(rf"(?<![\w.]){re.escape(here)}\.(?=[a-z])", "", test)
            call = f"unguarded_{m[2]} {given}"
            out += [text[last : m.start()], f"{m[1]}unguarded_{m[2]} : {m[3]}\n\n\n{m[2]} : {m[3]}\n{m[2]} {given} =\n"]
            out.append(f"    if {test} then\n        {call}\n\n    else if Refused.stop 0 then\n        {call}\n\n    else\n        {call}\n")
            last, done = m.end(), done + 1
        if out:
            text = "".join([*out, text[last:]])
            at = re.search(r"^import ", text, re.M)
            assert at, f
            f.write_text(text[: at.start()] + "import Refused\n" + text[at.start() :])
    (core / "src" / "Refused.geng").write_text(f"module Refused exposing (stop)\n\nimport Basics exposing ((+), (<=), Bool(..), Int)\n\n\nstop : Int -> Bool\nstop n =\n    if {STOP} <= n then\n        True\n\n    else\n        stop (n + 1)\n")
    manifest = core / "geng.toml"
    manifest.write_text(manifest.read_text().rstrip("\n") + '\n"Guards" = [\n    "Refused",\n]\n')
    return done


# Types whose values the caller does not make. Each test is of a function of the
# turn, and says which of `core`'s functions it calls.
BYTES = "(Bytes.fromUInt8s (Array.initialize (Basics.modBy 11 turn) turn (\\i -> UInt8.fromInt (Basics.modBy 256 (i * {n})))))"
DECODERS = [
    "Bytes.Decode.map (\\_ -> 0) Bytes.Decode.signedInt8",
    "Bytes.Decode.map (\\_ -> 0) Bytes.Decode.unsignedInt8",
    *(f"Bytes.Decode.map (\\_ -> 0) (Bytes.Decode.{one} Bytes.{end})" for one in ("signedInt16", "signedInt32", "unsignedInt16", "unsignedInt32", "float32", "float64") for end in ("LE", "BE")),
    "Bytes.Decode.map Bytes.length (Bytes.Decode.bytes {n})",
    "Bytes.Decode.map String.count (Bytes.Decode.string {n})",
    "Bytes.Decode.map2 (\\a _ -> UInt8.toInt a) Bytes.Decode.unsignedInt8 (Bytes.Decode.bytes {n})",
    "Bytes.Decode.map3 (\\a _ _ -> a) (Bytes.Decode.signedInt32 Bytes.BE) (Bytes.Decode.string {n}) Bytes.Decode.signedInt8",
    "Bytes.Decode.andThen (\\a -> Bytes.Decode.map Bytes.length (Bytes.Decode.bytes (UInt8.toInt a - 1))) Bytes.Decode.unsignedInt8",
    "Bytes.Decode.loop 0 (\\n -> if n >= 4 then Bytes.Decode.succeed (Bytes.Decode.Done n) else Bytes.Decode.map (\\_ -> Bytes.Decode.Loop (n + 1)) (Bytes.Decode.unsignedInt16 Bytes.LE))",
]
ENCODERS = [
    "Bytes.Encode.signedInt8 (Int8.fromInt turn)",
    "Bytes.Encode.unsignedInt8 (UInt8.fromInt turn)",
    *(f"Bytes.Encode.{one} Bytes.{end} {of}" for end in ("LE", "BE") for one, of in (("signedInt16", "(Int16.fromInt turn)"), ("signedInt32", "turn"), ("unsignedInt16", "(UInt16.fromInt turn)"), ("unsignedInt32", "(UInt32.fromInt turn)"), ("float32", "1.5"), ("float64", "2.5"))),
    f"Bytes.Encode.bytes {BYTES}",
]
BUILDS = ["Bytes.Builder.pushLast turn", "Bytes.Builder.pushCodePoint {n}", "Bytes.Builder.pushCodePoint (turn * 1000)", f"Bytes.Builder.append {BYTES}"]


def handmade(r: random.Random, wanted) -> list[tuple[str, str]]:
    """Tests of what takes a decoder, an encoder or a builder of bytes."""

    def some(few: list[str]) -> str:
        return r.choice(few).replace("{n}", str(r.choice([-1, 0, 1, 2, 3, 5, 8, 97, 233, 0x7FF, 0x800, 0xD800, 0xFFFF, 0x10FFFF, 0x110000])).replace("-1", "(-1)"))

    out = []
    for module, few in (("Bytes.Decode", DECODERS), ("Bytes.Encode", ENCODERS), ("Bytes.Builder", BUILDS)):
        for _ in range(12):
            if module == "Bytes.Decode":
                body = f"when Bytes.Decode.decodeWithReason ({some(few)}) {some([BYTES])} is\n        Ok n ->\n            if n == {promises.SENTINEL} then 2 else 0\n\n        Err _ ->\n            0"
            elif module == "Bytes.Encode":
                body = f"if Bytes.length (Bytes.Encode.encode (Bytes.Encode.sequence [ {', '.join(some(few) for _ in range(r.randrange(4)))} ])) < 0 then\n        2\n\n    else\n        0"
            else:
                steps = "".join(f"\n                |> {some(few)}" for _ in range(r.randrange(1, 9)))
                body = f"let\n        made =\n            Bytes.Builder.toBytes\n                (Bytes.Builder.empty {r.choice(['0', '1', '4', 'turn'])}{steps})\n    in\n    if Bytes.length made < 0 then\n        2\n\n    else\n        0"
            called = {f"{m}.{n}" for m, n in re.findall(r"(?<![\w.])((?:[A-Z]\w*\.)*[A-Z]\w*)\.([a-z]\w*)", body)}
            if any(wanted(c) for c in called):
                out.append((" ".join(sorted(called)), body))
    return out


class Everything(promises.Module):
    """A module whose exposed functions are all called, one that promises
    nothing too: it may call a primitive outside its requirement."""

    def __init__(self, name: str, text: str) -> None:
        super().__init__(name, text)
        self.promising = set(self.signatures)
        plain = promises.uncommented(text)
        head = re.search(r"^module [\w.]+ exposing\s*\((?:[^()]|\([^()]*\))*\)", plain, re.M)
        exposed = set(re.findall(r"\w+", head[0].split("exposing", 1)[1])) if head else set()
        for d in re.finditer(r"^([a-z]\w*) :((?:.*\n)(?:[ \t]+.*\n)*)", plain, re.M):
            if d[1] in exposed and d[1] not in self.signatures:
                self.signatures[d[1]] = promises.tokens(d[2])


class Caller(promises.Maker):
    """The program that calls what reaches a change."""

    def __init__(self, r: random.Random, found: list[promises.Module], wanted) -> None:
        super().__init__(r, found)
        self.wanted = wanted

    def calling(self, each: int, dropped: set[str]) -> tuple[str, list[tuple[str, str]]]:
        """The program, and of each of its tests what it calls and its text."""
        text, _ = self.program(0)
        made: list[tuple[str, str]] = []
        for m in self.found:
            for name in m.signatures:
                whole = f"{m.name}.{name}"
                if whole in dropped or whole in promises.SKIPPED or not self.wanted(whole):
                    continue
                for _ in range(each):
                    try:
                        made.append((whole, self.call(m, name, f"t{len(made)}")))
                    except (promises.Unmade, KeyError, SyntaxError, AssertionError):
                        dropped.add(whole)
                        break
        for called, body in handmade(self.r, self.wanted):
            turn = "turn" if re.search(r"\bturn\b", body) else "_"
            made.append((called, f"t{len(made)} : Int -> Int\nt{len(made)} {turn} =\n    {body}\n"))
        # the helpers `program` writes are kept, and what prints is not
        head, rest = text.split("main : Task Never {}\n", 1)
        have = set(re.findall(r"^import ([\w.]+)", head, re.M))
        more = ["Array.Transient", "Bytes.Builder", "Bytes.Decode", "Bytes.Encode", "Bytes.Owned", "Bytes.Transient", "Int8", "Int16", "UInt16", "UInt32", "Result"]
        head = head.replace("import ", "".join(f"import {m}{' exposing (Result(..))' if m == 'Result' else ''}\n" for m in more if m not in have) + "import ", 1)
        helpers = rest[rest.index("choose : ") :]
        picks = "\n\n".join(f"        {i} ->\n            turns {promises.TURNS} t{i}" for i in range(len(made)))
        main = f"""main : Task Never {{}}
main =
    from 0


from : Int -> Task Never {{}}
from i =
    if i >= {len(made)} then
        Task.succeed {{}}

    else if i < {START} then
        from (i + 1)

    else
        Console.write (String.fromInt i ++ ":")
            |> Task.andThen (\\_ -> Console.write (pick i ++ "\\n"))
            |> Task.andThen (\\_ -> from (i + 1))


pick : Int -> String
pick i =
    when i is
{picks}

        _ ->
            ""


{{-| The first turn that broke its promise, or none. -}}
turns : Int -> (Int -> Int) -> String
turns left call =
    if left <= 0 then
        "held"

    else if call (left - 1) == 2 then
        "broke at " ++ String.fromInt (left - 1)

    else
        turns (left - 1) call


"""
        return head + main + helpers + "\n\n".join(t for _, t in made), made


def patched(js: str, start: int) -> str:
    """The built program from its test START, a guard's refusal an error."""
    assert str(STOP) in js and str(START) in js, "the numbers to write over are not in the program"
    return js.replace(str(STOP), '(()=>{throw new Error("REFUSED")})()').replace(str(START), str(start))


def outcomes(command: list[str], where: Path, made: list[tuple[str, str]], e: dict[str, str], patience: float) -> dict[int, str]:
    """How each test of the program built at WHERE/app ended: `held`, `broke at
    N`, `outside a requirement` with where, `endless` or `stopped` with why. One that ends the
    program is passed over and the rest run after it."""
    js, said, start = (where / "app").read_text(), {}, 0
    while start < len(made):
        (where / "from").write_text(patched(js, start))
        with open(where / "printed", "wb") as printed, open(where / "errors", "wb") as errors:
            p = subprocess.Popen([*command, "from"], cwd=where, env=e, stdout=printed, stderr=errors)
            size, since = -1, time.time()
            while p.poll() is None:
                time.sleep(0.02)
                now = (where / "printed").stat().st_size
                if now != size:
                    size, since = now, time.time()
                elif time.time() - since > patience:
                    p.kill()
                    p.wait()
                    break
        last = start - 1
        for line in (where / "printed").read_text("utf-8", "replace").split("\n"):
            at, colon, how = line.partition(":")
            if colon:
                last = int(at)
                said[last] = how
        if last == len(made) - 1 and said.get(last):
            break
        why = (where / "errors").read_text("utf-8", "replace")
        if last < start:
            raise RuntimeError(f"the program printed nothing: {why[-2000:]}")
        if p.returncode is not None and p.returncode < 0 and not why:
            said[last] = "endless"
        elif "REFUSED" in why:
            stack = re.findall(r"at \$core\$\$([\w$]+)", why)
            said[last] = f"outside a requirement: {' < '.join(stack[:4])}"
        else:
            said[last] = "stopped: " + (re.findall(r"^\w*Error.*", why, re.M) or [why[-300:] or f"exit {p.returncode}"])[0]
        start = last + 1
    return said
