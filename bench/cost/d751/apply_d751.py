"""Apply D751's drafted cost sentences to core's doc comments.

Each `### Module.name` sentence becomes the last paragraph of the doc comment
right above `name :`; each `### header` paragraph a `## Costs` section before
the module doc's first `@docs`. What has no doc comment to go in is listed.
"""
import re, sys, textwrap, pathlib

CORE = pathlib.Path("/home/gram/prj/geng-lang/vendor/gren-lang/core/src")
drafts = sys.argv[1:]

entries = {}   # module -> list of (name, text)
for d in drafts:
    module = None
    key = None
    buf = []
    def flush():
        if module and key is not None:
            text = " ".join(l.strip() for l in buf if l.strip())
            entries.setdefault(module, []).append((key, text))
    for line in open(d).read().splitlines():
        if line.startswith("## Doubts"):
            flush(); module = None; key = None; buf = []
            continue
        m = re.match(r"^## Module: (\S+)", line)
        if m:
            flush(); module = m.group(1); key = None; buf = []
            continue
        m = re.match(r"^### (.+)$", line)
        if m and module:
            flush(); key = m.group(1).strip(); buf = []
            continue
        if module and key is not None:
            buf.append(line)
    flush()

def wrap(text, indent=""):
    return "\n".join(textwrap.wrap(text, width=79, initial_indent=indent, subsequent_indent=indent, break_on_hyphens=False, break_long_words=False))

missing = []
done = 0
for module, items in entries.items():
    path = CORE / (module.replace(".", "/") + ".geng")
    if not path.exists():
        missing.append(f"{module}: no file"); continue
    lines = path.read_text().split("\n")
    for key, text in items:
        if key == "header":
            if text.strip().lower() == "none" or not text.strip():
                continue
            # module doc: first {-| ... -} after the module line
            start = next(i for i, l in enumerate(lines) if l.startswith("{-|"))
            end = next(i for i in range(start, len(lines)) if "-}" in lines[i])
            docs = next((i for i in range(start, end + 1) if lines[i].startswith("@docs")), end)
            block = ["## Costs", ""] + wrap(text).split("\n") + [""]
            lines[docs:docs] = block
            done += 1
            continue
        name = key.split(".")[-1] if not key.startswith(module + ".") else key[len(module) + 1:]
        if name.startswith("(") or not re.match(r"^[a-z][A-Za-z0-9_]*$", name):
            pat = re.compile(r"^\(?" + re.escape(name.strip("()")) + r"\)? :")
        else:
            pat = re.compile(r"^" + re.escape(name) + r" :")
        defs = [i for i, l in enumerate(lines) if pat.match(l)]
        if not defs:
            missing.append(f"{key}: no top-level `{name} :`"); continue
        i = defs[0] - 1
        while i >= 0 and lines[i].startswith("@"):
            i -= 1
        if i < 0 or not lines[i].rstrip().endswith("-}"):
            missing.append(f"{key}: no doc comment above"); continue
        close = i
        open_ = close
        while open_ >= 0 and not lines[open_].lstrip().startswith("{-|"):
            open_ -= 1
        if open_ < 0:
            missing.append(f"{key}: doc comment not found"); continue
        if lines[close].strip() == "-}":
            lines[close:close] = ([""] if lines[close - 1].strip() else []) + wrap(text).split("\n") + [""]
        else:
            body = lines[close].rstrip()[:-2].rstrip()
            lines[close:close + 1] = [body, ""] + wrap(text).split("\n") + ["", "-}"]
        done += 1
    path.write_text("\n".join(lines))
print("applied", done)
print("\n".join(missing))
