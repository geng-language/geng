"""A `refine` or `own` case as a package: `geng package validate` refuses
exactly when `geng make` does, and with the same errors (`docs/m4-test-gaps.md`
§TG6.11, P10).

A case is an application's `src/`, `Main` its root. As a package, `Main` is
its one exposed module, and it reaches the others. Three things are changed,
since a package's rules ask for them, and none of them moves what a checker
reads:

- `main` is a `Task`, which a package may not expose, so it is renamed
  `program`, on the lines it was on;
- the module comment gains an `@docs` line naming what `Main` exposes, a
  type without its `(..)`, or `Main` gains a comment holding one;
- an exposed value or type with no comment of its own is given one, above
  the attributes it has (`@measure`, `@lemma`), which nothing may separate
  from its definition.

A case with a standard library of its own (`refine.py`'s
`standard_library`, `trusted`) is built with it, as the gate builds it.

The package also gets a README, a LICENSE and a git repository with its 1.0.0
tagged and published, as `refine.py`'s package cases have. Then:

- `geng make` in the package must refuse exactly when the case's `errors.txt`
  is not empty, with the same errors' headers in the same numbers;
- `geng package validate` must print the same errors as `geng make`. Both
  build the same copy, so their errors are compared whole.

A case that uses `Debug` is skipped and says so: a package may not, and
`validate` refuses it for that before anything else.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from pathlib import Path

PACKAGE = """[package]
name = "example.com/as-package"
version = "1.0.0"
summary = "A case of the gate, as a package"
license = "BSD-3-Clause"
geng = "0.1.0 <= v"

[platform]
runtime = "RUNTIME"

[modules]
exposed = ["Main"]
"""

NODE_MODULES = re.compile(r"(?m)^import (Node|Stream|FileSystem|ChildProcess|HttpServer|HttpClient|Terminal)\b")


def headers(text: str) -> list[str]:
    return sorted(re.findall(r"(?m)^-- ([A-Z][A-Z ,'-]+?) -+", text))


def errors(text: str) -> str:
    """The error blocks: from the first `-- HEADER` line on."""
    found = re.search(r"(?m)^-- [A-Z]", text)
    return text[found.start() :].strip() + "\n" if found else ""


def as_package_main(text: str) -> str:
    """`Main`'s source as a package's: `main` renamed, and documented."""
    text = re.sub(r"\bmain\b(?!\.)", "program", text)
    header, rest = text.split("\n", 1)
    # `@docs` names a type without its constructors, `Rose` for `Rose(..)`
    names = re.match(r"module Main exposing \((.*)\)$", header).group(1).replace("(..)", "")
    if rest.lstrip("\n").startswith("{-|"):
        end = rest.index("-}")
        text = header + "\n" + rest[:end].rstrip() + "\n\n@docs " + names + "\n" + rest[end:]
    else:
        text = header + "\n\n{-| A case of the gate, as a package.\n\n@docs " + names + "\n-}\n" + rest
    lines = text.split("\n")
    for name in (n.strip() for n in names.split(",")):
        for i, line in enumerate(lines):
            # its annotation, or its definition when it has none, or the
            # type or alias it names
            if re.match(r"^" + re.escape(name) + r"(\s*:|(\s+[a-z_][A-Za-z0-9_]*)*\s*=)", line) or re.match(
                r"^type (alias )?" + re.escape(name) + r"\b", line
            ):
                # above its attributes, `@measure`, `@lemma`, `@trusted`,
                # `@proofBudget(4096)`, which nothing may come between and
                # the definition
                while i > 0 and re.match(r"^@[a-zA-Z]+(\(.*\))?\s*$", lines[i - 1]):
                    i -= 1
                before = next((lines[j] for j in range(i - 1, -1, -1) if lines[j].strip()), "")
                if not before.rstrip().endswith("-}"):
                    lines.insert(i, "{-| A value of the case. -}")
                break
    return "\n".join(lines)


def agrees(case: Path, work: Path, fork: Path, environment: dict[str, str]) -> tuple[str, str]:
    """("ok", what), ("skip", why) or ("FAIL", why) for the case, built in
    `work` with `environment`, which must not let a refused build through."""
    sources = sorted((case / "src").rglob("*.geng"))
    if any(re.search(r"\bDebug\.", p.read_text()) for p in sources):
        return "skip", "uses Debug, which a package may not"
    shutil.rmtree(work, ignore_errors=True)
    repo = work / "repo"
    shutil.copytree(case / "src", repo / "src")
    main = repo / "src" / "Main.geng"
    main.write_text(as_package_main(main.read_text()))
    runtime = "node" if any(NODE_MODULES.search(p.read_text()) for p in sources) else "any"
    (repo / "geng.toml").write_text(PACKAGE.replace("RUNTIME", runtime))
    (repo / ".gitignore").write_text(".geng/\ngeng.lock\n")
    (repo / "README.md").write_text("# As a package\n\n" + "A case of the gate, as a package. " * 10 + "\n")
    (repo / "LICENSE").write_text("BSD-3-Clause\n")
    e = dict(environment)
    e["NO_COLOR"] = "1"
    e["XDG_CACHE_HOME"] = str(work / "cache")
    e["GIT_CONFIG_GLOBAL"] = str(work / "gitconfig")
    e["GIT_CONFIG_NOSYSTEM"] = "1"
    for name in list(e):
        # nor a home of the gate's: the package's cache is its own
        if name.startswith(("GENG_REFINE", "GENG_OWN")) or name in ("GENG_UNCHECKED_REFINEMENTS", "GENG_HOME"):
            del e[name]
    (work / "gitconfig").write_text(
        f'[url "file://{work / "published.git"}"]\n\tinsteadOf = https://example.com/as-package\n'
        "[user]\n\tname = as_package.py\n\temail = as_package.py@example.com\n"
    )
    try:
        for git in (["init", "-q"], ["add", "-A"], ["commit", "-qm", "1.0.0"], ["tag", "v1.0.0"]):
            subprocess.run(["git", *git], cwd=repo, env=e, check=True, capture_output=True)
        subprocess.run(["git", "clone", "-q", "--bare", str(repo), str(work / "published.git")], env=e, check=True, capture_output=True)

        def geng(*command: str) -> tuple[int, str]:
            proc = subprocess.run(
                ["node", str(fork / "app"), *command], cwd=repo, env=e, stdin=subprocess.DEVNULL, capture_output=True, timeout=900
            )
            text = (proc.stdout + proc.stderr).decode("utf-8", "replace")
            return proc.returncode, "\n".join(line.split("\r")[-1].rstrip() for line in text.split("\n"))

        made, made_text = geng("make")
        validated, validated_text = geng("package", "validate")
    except (subprocess.SubprocessError, OSError) as failed:
        return "FAIL", str(failed)
    want = (case / "errors.txt").read_text() if (case / "errors.txt").exists() else ""
    problems = []
    if (made != 0) != (want != ""):
        problems.append(f"make {'refuses' if made else 'accepts'} the package, where the case is {'refused' if want else 'accepted'}")
    if headers(errors(made_text)) != headers(want):
        problems.append(f"make's errors are {headers(errors(made_text))}, the case's {headers(want)}")
    if (validated != 0) != (made != 0):
        problems.append(f"validate {'refuses' if validated else 'accepts'} where make {'refuses' if made else 'accepts'}")
    if errors(validated_text) != errors(made_text):
        problems.append("validate's errors are not make's")
    if problems:
        return "FAIL", "; ".join(problems) + "\n--- make\n" + errors(made_text) + "--- validate\n" + errors(validated_text)
    return "ok", f"{'refused' if made else 'accepted'}, by make and validate alike"
