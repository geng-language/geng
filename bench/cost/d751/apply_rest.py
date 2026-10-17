import re, sys, textwrap, pathlib
CORE = pathlib.Path("/home/gram/prj/geng-lang/vendor/gren-lang/core/src")
want = {
 "String": ["String.String"], "Inspect": ["Inspect.Inspect"],
 "Basics": ["Basics.(+)","Basics.(-)","Basics.(*)","Basics.(/)","Basics.(//)","Basics.(^)","Basics.negate","Basics.divFloor","Basics.remainderBy","Basics.modBy","Basics.isNaN","Basics.isInfinite","Basics.(==)","Basics.(/=)","Basics.compare","Basics.(<)","Basics.(>)","Basics.(<=)","Basics.(>=)","Basics.(&&)","Basics.(||)","Basics.(++)","Basics.(<|)","Basics.(|>)","Basics.(<<)","Basics.(>>)"],
 "Bitwise": ["Bitwise.and","Bitwise.or","Bitwise.xor","Bitwise.complement","Bitwise.shiftLeftBy","Bitwise.shiftRightBy","Bitwise.shiftRightZfBy"],
 "Inbound": ["Inbound.inbound"], "Outbound": ["Outbound.outbound"], "Migrate": ["Migrate.migrate"],
}
texts = {}
for d in sys.argv[1:]:
    module=None; key=None; buf=[]
    def flush():
        if key: texts[key]=" ".join(l.strip() for l in buf if l.strip())
    for line in open(d).read().splitlines():
        if line.startswith("## "):
            flush(); key=None; buf=[]; continue
        m=re.match(r"^### (.+)$", line)
        if m: flush(); key=m.group(1).strip(); buf=[]; continue
        if key: buf.append(line)
    flush()
def wrap(t, first="- ", rest="  "):
    return textwrap.wrap(t, width=79, initial_indent=first, subsequent_indent=rest, break_on_hyphens=False, break_long_words=False)
for module, keys in want.items():
    path = CORE / (module.replace(".","/") + ".geng"); lines = path.read_text().split("\n")
    start = next(i for i,l in enumerate(lines) if l.startswith("{-|"))
    end = next(i for i in range(start, len(lines)) if "-}" in lines[i])
    costs = next((i for i in range(start, end) if lines[i] == "## Costs"), None)
    block = []
    for k in keys:
        name = k[len(module)+1:]
        block += wrap(f"`{name}`: {texts[k]}")
    if costs is None:
        docs = next((i for i in range(start, end + 1) if lines[i].startswith("@docs")), end)
        lines[docs:docs] = ["## Costs", ""] + block + [""]
    else:
        # after the Costs paragraph: the first blank line after it
        j = costs + 2
        while j < len(lines) and lines[j].strip(): j += 1
        lines[j:j] = [""] + block
    path.write_text("\n".join(lines))
    print(module, len(keys))
# sequence in the two parser modules
for module, key in [("String.Parser","String.Parser.sequence"),("String.Parser.Advanced","String.Parser.Advanced.sequence")]:
    path = CORE / (module.replace(".","/") + ".geng"); lines = path.read_text().split("\n")
    i = next(n for n,l in enumerate(lines) if l == "sequence")
    k = i - 1
    while lines[k].startswith("@"): k -= 1
    assert lines[k].strip() == "-}", lines[k]
    lines[k:k] = ([""] if lines[k-1].strip() else []) + textwrap.wrap(texts[key], width=79, break_on_hyphens=False, break_long_words=False) + [""]
    path.write_text("\n".join(lines)); print(key)
