#!/usr/bin/env python3
"""Every comparison at Int in a GENG_DUMP_CORE directory, by the shape of its
operands (docs/m4-refine.md §RF8).

    compares.py DIR [DIR ...]          # the table
    compares.py --examples N DIR ...   # and N examples of each shape

The dump writes one node per line and a node's children indented two spaces
under it. A comparison is `app` of `witapp Basics.<op> Basics.$i$Ord$Int`, or
of `Basics.$i$Eq$Int$eq`, to two operands. Each operand is described by what
it is built from:

  - `sum`   it contains an `Int` addition, `Basics.$i$Num$Int$add`
  - `diff`  it contains an `Int` subtraction, `$sub`, and no addition
  - `mul`   a multiplication, alone
  - `atom`  none of those: a variable, a literal, a call, a field

and whether it names a measure: `Array.length`, `Bytes.length`,
`String.length`, `Dict.count`, `Set.size`, `Array.Builder.length`.

`core` writes much of its arithmetic through one-primitive wrappers of its
own (`Bytes.Decode.lt = \\$0, $1 -> prim i32_lt $0 $1`), so a top-level
binding whose body is one primitive applied to its parameters counts as that
primitive wherever it is called, and so does the primitive written directly:
`i32_lt` is a comparison, `i32_add`, `i32_sub` and `i32_mul` arithmetic, and
`arr_length`, `bytes_length`, `str_length` and `tr_length` measures.

A module is counted once however many dumps hold it, by its file name.
"""
import collections
import pathlib
import sys

ORD = {"Basics.lt": "<", "Basics.le": "<=", "Basics.gt": ">", "Basics.ge": ">="}
ADD = "Basics.$i$Num$Int$add"
SUB = "Basics.$i$Num$Int$sub"
MUL = "Basics.$i$Num$Int$mul"
EQ = "Basics.$i$Eq$Int$eq"
MEASURES = {
    "Array.length",
    "Bytes.length",
    "String.length",
    "Dict.count",
    "Set.size",
    "Array.Builder.length",
}


PRIM_ORD = {"i32_lt": "<"}
PRIM_ARITH = {"i32_add": ADD, "i32_sub": SUB, "i32_mul": MUL}
PRIM_MEASURES = {"arr_length", "bytes_length", "str_length", "tr_length"}
WRAPPERS = {}


class Node:
    __slots__ = ("label", "kids")

    def __init__(self, label):
        self.label = label
        self.kids = []


def parse(lines):
    """The dump's lines as a forest, by indentation."""
    root = Node("<root>")
    stack = [(-1, root)]
    for raw in lines:
        if not raw.strip():
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        node = Node(raw.strip())
        while stack[-1][0] >= indent:
            stack.pop()
        stack[-1][1].kids.append(node)
        stack.append((indent, node))
    return root


def walk(node):
    yield node
    for kid in node.kids:
        yield from walk(kid)


def canonical(label):
    """A label with one-primitive wrappers and primitives named as the
    operation they are."""
    prim = WRAPPERS.get(label)
    if prim is None and label.startswith("prim "):
        prim = label[len("prim "):]
    if prim is None:
        return label
    if prim in PRIM_ARITH:
        return PRIM_ARITH[prim]
    if prim in PRIM_MEASURES:
        return "Array.length"
    return label


def labels(node):
    return {canonical(n.label) for n in walk(node)}


def find_wrappers(module, tree):
    """Top-level bindings whose body is `\\params -> prim P params`."""
    for i, node in enumerate(tree.kids):
        if not node.label.endswith(" =") or not node.kids:
            continue
        lam = node.kids[0]
        if not lam.label.startswith("\\") or len(lam.kids) != 1:
            continue
        body = lam.kids[0]
        if body.label.startswith("prim ") and all(not k.kids for k in body.kids):
            WRAPPERS[module + "." + node.label[: -len(" =")]] = body.label[len("prim "):]


def describe(operand):
    names = labels(operand)
    if ADD in names:
        shape = "sum"
    elif SUB in names:
        shape = "diff"
    elif MUL in names:
        shape = "mul"
    else:
        shape = "atom"
    measure = bool(names & MEASURES)
    return shape, measure


def render(node, depth=0):
    """A one-line rendering, prefix style, for examples."""
    label = node.label
    if label == "app" and node.kids:
        fn = node.kids[0]
        if fn.label == "witapp" and fn.kids:
            fn_label = fn.kids[0].label
        else:
            fn_label = render(fn, depth + 1)
        canon = canonical(fn_label)
        short = {ADD: "+", SUB: "-", MUL: "*", EQ: "=="}.get(canon, ORD.get(fn_label, PRIM_ORD.get(WRAPPERS.get(fn_label, ""), fn_label)))
        args = " ".join(render(k, depth + 1) for k in node.kids[1:])
        return f"({short} {args})"
    if node.kids and depth < 6:
        return f"({label} " + " ".join(render(k, depth + 1) for k in node.kids) + ")"
    return label


def comparison(node):
    """The operator and two operands if `node` is an Int comparison."""
    if node.label != "app" or len(node.kids) != 3:
        return None
    fn = node.kids[0]
    if fn.label == "witapp" and len(fn.kids) == 2 and fn.kids[1].label == "Basics.$i$Ord$Int":
        op = ORD.get(fn.kids[0].label)
        if op:
            return op, node.kids[1], node.kids[2]
    if fn.label == EQ:
        return "==", node.kids[1], node.kids[2]
    prim = WRAPPERS.get(fn.label)
    if prim in PRIM_ORD:
        return PRIM_ORD[prim], node.kids[1], node.kids[2]
    return None


def prim_comparison(node):
    if node.label.startswith("prim ") and len(node.kids) == 2:
        op = PRIM_ORD.get(node.label[len("prim "):])
        if op:
            return op, node.kids[0], node.kids[1]
    return None


def main(argv):
    examples = 0
    if argv and argv[0] == "--examples":
        examples = int(argv[1])
        argv = argv[2:]
    seen = {}
    for d in argv:
        for path in sorted(pathlib.Path(d).glob("*.core")):
            seen.setdefault(path.name, path)
    counts = collections.Counter()
    sample = collections.defaultdict(list)
    trees = {}
    for name, path in sorted(seen.items()):
        tree = parse(path.read_text().splitlines())
        module = name[: -len(".core")].split(".", 1)[1]
        trees[name] = tree
        find_wrappers(module, tree)
    for name, tree in sorted(trees.items()):
        for node in walk(tree):
            found = comparison(node) or prim_comparison(node)
            if not found:
                continue
            op, left, right = found
            ls, lm = describe(left)
            rs, rm = describe(right)
            kind = "eq" if op == "==" else "order"
            shapes = "/".join(sorted([ls, rs]))
            key = (kind, shapes, "measure" if (lm or rm) else "-")
            counts[key] += 1
            if len(sample[key]) < examples:
                sample[key].append(f"{name}: ({op} {render(left)} {render(right)})")
    total = sum(counts.values())
    print(f"modules: {len(seen)}, Int comparisons: {total}")
    print(f"{'kind':6} {'operands':12} {'measure':8} {'count':>6}")
    for key, n in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0])):
        print(f"{key[0]:6} {key[1]:12} {key[2]:8} {n:6}")
        for e in sample[key]:
            print(f"         {e[:200]}")


if __name__ == "__main__":
    main(sys.argv[1:])
