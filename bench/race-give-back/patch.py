#!/usr/bin/env python3
"""Patch a geng-hs build of `case/` with releasing.md §RL19's prototypes.

    patch.py APP.js OUT.js carry|commit|both

`carry` is option 2: a race answers with its winner's give-back while the
winner did only pure work after its reader's answer. `commit` is option 4
for the enclosing race only: a reader's answer stepped in a race's branch
cancels the branch's siblings, and the race waits for that branch. An answer
a race carries for option 2 gives back but does not commit, so a commit stays
with the race directly around the read. Both are
patches to the scheduler `Generate.CoreJS.Prim` emits, as of geng-lang
723e64a9; the commit's cancellation does not wait for its siblings' release
handlers, which the probe has none of.
"""
import sys


def one(s, old, new):
    assert s.count(old) == 1, old
    return s.replace(old, new)


def carry(s):
    s = one(s, '''      if (proc.root.giveBack) {
        proc.root.giveBack = null;''', '''      if (proc.root.giveBack) {
        proc.held = proc.root.giveBack;
        proc.root.giveBack = null;''')
    s = one(s, '''      var wait = {};
      proc.wait = wait;''', '''      proc.held = null;
      var wait = {};
      proc.wait = wait;''')
    s = one(s, '''        const outcome = answer(i, res);''', '''        const held = _TaskPrim_current.held;
        _TaskPrim_current.held = null;
        const outcome = answer(i, res, held);''')
    s = one(s, '''    return function (i, res) {
      return _TaskPrim_succeed(res);
    };''', '''    return function (i, res, held) {
      var node = _TaskPrim_succeed(res);
      if (held) {
        node.giveBack = held;
        node.carried = true;
      }
      return node;
    };''')
    return s


def commit(s):
    s = one(s, 'proc.root.giveBack = null;\n', 'proc.root.giveBack = null;\n        if (proc.commit && !proc.root.carried) proc.commit(proc);\n')
    s = one(s, '''      const success = _TaskPrim_andThen(onSuccess, task);
      const handled = _TaskPrim_onError(onError, success);
      return _TaskPrim_rawSpawn(handled);''', '''      const success = _TaskPrim_andThen(onSuccess, task);
      const handled = _TaskPrim_onError(onError, success);
      const p = _TaskPrim_rawSpawn(handled);
      if (isRace) p.commit = commit;
      return p;''')
    s = one(s, '''    function settle(outcome) {''', '''    function commit(winner) {
      if (committed || settled || abandoned) return;
      committed = true;
      for (let i = 0; i < procs.length; i++) {
        if (procs[i] !== winner) _TaskPrim_rawKill(procs[i]);
      }
    }
    function settle(outcome) {''')
    s = one(s, '''    let abandoned = false;
''', '''    let abandoned = false;
    let committed = false;
    const isRace = makeAnswer.isRace === true;
''')
    head = "  return _TaskPrim_scope([first].concat(_Arr_flat(rest)), function () {\n"
    start = s.index(head)
    end = s.index("\n  });\n}\n", start)
    s = (s[:start] + "  const mk = function () {\n" + s[start + len(head):end]
         + "\n  };\n  mk.isRace = true;\n  return _TaskPrim_scope([first].concat(_Arr_flat(rest)), mk);\n}\n"
         + s[end + len("\n  });\n}\n"):])
    return s


src, dst, which = sys.argv[1:4]
s = open(src).read()
if which in ("carry", "both"):
    s = carry(s)
if which in ("commit", "both"):
    s = commit(s)
open(dst, "w").write(s)
