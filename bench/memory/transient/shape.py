#!/usr/bin/env python3
"""D582's transient against the persistent `Dict`, node for node, on node
(docs/m3-fold.md §FL10), and D584's `Set` the same way (§FL11).

    ./transient/shape.py

Builds `transient/shape/src` with the fork for node, in dev mode, so that a
`Dict` node is `{ $, color, key, left, right, value }` and every function of
`Check` keeps its name, and runs the JavaScript with a walker spliced in before
the program's closing line. For each of `Check.runs`' rows it holds the tree
the transient loop answered (`t`) to the one the same work answered where the
pass does not fire (`p`):

  * node for node the same: colour, key, value and shape, which the twins
    promise by being `core`'s functions case for case;
  * a red-black tree: the root black, no red node with a red child, every
    path the same number of black nodes, the keys in order;
  * every node a transient made carries `$o`, and no persistent one does.

Then it takes `Check.base {}`, snapshots it, hands it to the transient loop
`Check.extendT` and to the persistent `Check.extendP`, and holds the snapshot
to the base again, object for object: a loop must copy what it did not make.
`Check.setRuns` and `Check.setBase` are the same again for a `Set`, whose
`Dict` the walker takes out of its `Set_gren_builtin`; a `Set` row whose
transient made no node in place fails too. It exits 0 when all of that holds.
"""

import importlib.util
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("memrun", HERE.parent / "run.py")
mem = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mem)

WALKER = r"""
function shapeOf(d) {
  if (d.$ !== 'RBNode_gren_builtin') return null;
  return [d.color.$, d.key, d.value, shapeOf(d.left), shapeOf(d.right)];
}
function check(d, problems, name) {
  var owned = 0, plain = 0;
  function walk(n, lo, hi) {
    if (n.$ !== 'RBNode_gren_builtin') return 1;
    if ('$o' in n) owned++; else plain++;
    if ((lo !== null && n.key <= lo) || (hi !== null && n.key >= hi)) problems.push(name + ': keys out of order at ' + n.key);
    var red = n.color.$ === 'Red';
    if (red && ((n.left.$ === 'RBNode_gren_builtin' && n.left.color.$ === 'Red') || (n.right.$ === 'RBNode_gren_builtin' && n.right.color.$ === 'Red')))
      problems.push(name + ': a red node with a red child at ' + n.key);
    var l = walk(n.left, lo, n.key), r = walk(n.right, n.key, hi);
    if (l !== r) problems.push(name + ': black heights ' + l + ' and ' + r + ' at ' + n.key);
    return l + (red ? 0 : 1);
  }
  if (d.$ === 'RBNode_gren_builtin' && d.color.$ !== 'Black') problems.push(name + ': a red root');
  walk(d, null, null);
  return { owned: owned, plain: plain };
}
var problems = [];
var rows = $app$$Check$runs({});
for (var i = 0; i < rows.length; i++) {
  var row = rows[i];
  var t = check(row.t, problems, row.name + ' (transient)');
  var p = check(row.p, problems, row.name + ' (persistent)');
  if (JSON.stringify(shapeOf(row.t)) !== JSON.stringify(shapeOf(row.p))) problems.push(row.name + ': the two trees differ');
  if (p.owned !== 0) problems.push(row.name + ': ' + p.owned + ' persistent nodes carry an owner');
  console.log(row.name + ': ' + (t.owned + t.plain) + ' nodes, ' + t.owned + ' made in place');
}
var base = $app$$Check$base({});
var nodes = [];
(function collect(n) { if (n.$ === 'RBNode_gren_builtin') { nodes.push([n, n.color, n.key, n.value, n.left, n.right]); collect(n.left); collect(n.right); } })(base);
var before = JSON.stringify(shapeOf(base));
var et = $app$$Check$extendT(base), ep = $app$$Check$extendP(base);
if (JSON.stringify(shapeOf(base)) !== before) problems.push('the base changed shape');
for (var j = 0; j < nodes.length; j++) {
  var s = nodes[j], n = s[0];
  if (n.color !== s[1] || n.key !== s[2] || n.value !== s[3] || n.left !== s[4] || n.right !== s[5]) { problems.push('a node of the base was written'); break; }
}
check(et, problems, 'extendT');
if (JSON.stringify(shapeOf(et)) !== JSON.stringify(shapeOf(ep))) problems.push('extendT and extendP differ');
console.log('base: ' + nodes.length + ' nodes, unchanged by both loops');
// D584: a Set is its Dict, wrapped.
function inner(s) {
  if (s.$ !== 'Set_gren_builtin') { problems.push('a Set is not Set_gren_builtin'); return s; }
  return s.a;
}
var srows = $app$$Check$setRuns({});
for (var i = 0; i < srows.length; i++) {
  var row = srows[i], td = inner(row.t), pd = inner(row.p);
  var t = check(td, problems, row.name + ' (transient)');
  var p = check(pd, problems, row.name + ' (persistent)');
  if (JSON.stringify(shapeOf(td)) !== JSON.stringify(shapeOf(pd))) problems.push(row.name + ': the two trees differ');
  if (p.owned !== 0) problems.push(row.name + ': ' + p.owned + ' persistent nodes carry an owner');
  if (t.owned === 0) problems.push(row.name + ': no node was made in place');
  console.log(row.name + ': ' + (t.owned + t.plain) + ' nodes, ' + t.owned + ' made in place');
}
var sbase = $app$$Check$setBase({});
var snodes = [];
(function collect(n) { if (n.$ === 'RBNode_gren_builtin') { snodes.push([n, n.color, n.key, n.value, n.left, n.right]); collect(n.left); collect(n.right); } })(inner(sbase));
var sbefore = JSON.stringify(shapeOf(inner(sbase)));
var st = $app$$Check$setExtendT(sbase), sp = $app$$Check$setExtendP(sbase);
if (JSON.stringify(shapeOf(inner(sbase))) !== sbefore) problems.push('the Set base changed shape');
for (var j = 0; j < snodes.length; j++) {
  var s = snodes[j], n = s[0];
  if (n.color !== s[1] || n.key !== s[2] || n.value !== s[3] || n.left !== s[4] || n.right !== s[5]) { problems.push('a node of the Set base was written'); break; }
}
check(inner(st), problems, 'setExtendT');
if (JSON.stringify(shapeOf(inner(st))) !== JSON.stringify(shapeOf(inner(sp)))) problems.push('setExtendT and setExtendP differ');
console.log('Set base: ' + snodes.length + ' nodes, unchanged by both loops');
if (problems.length) { console.log('FAIL\n  ' + problems.slice(0, 20).join('\n  ')); process.exit(1); }
console.log('ok');
"""


def main() -> int:
    js = mem.run.TARGETS["geng-hs"]
    where = mem.WORK / "transient-shape"
    shutil.rmtree(where, ignore_errors=True)
    shutil.copytree(HERE / "shape" / "src", where / "src")
    js.write_manifest(where)
    mem.sh(js.gren() + ["make", "Main", "--output=program.js"], where, js.env())
    text = (where / "program.js").read_text()
    end = "}(this.module ? this.module.exports : this));"
    if end not in text:
        print("FAIL: the program's closing line is not where it was")
        return 1
    (where / "walk.js").write_text(text.replace(end, WALKER + end))
    node = str(mem.run.devbox_bin() / "node")
    got = subprocess.run([node, str(where / "walk.js")], capture_output=True, text=True, timeout=600)
    print(got.stdout, end="")
    print(got.stderr, end="", file=sys.stderr)
    return got.returncode


if __name__ == "__main__":
    sys.exit(main())
