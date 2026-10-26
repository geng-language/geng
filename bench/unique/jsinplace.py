# MEASUREMENT ONLY (m4-own.md §OW34): a built program's JS transient made
# the in-place one piece 7 would emit: one handle, written in place, no record.
import sys
OVERRIDE = r'''
function _ArrayPrim_trOwn(t) {
  if (t.state !== 0) { t.link = t.link.slice(0, t.live); t.state = 0; }
  return t.link;
}
function _ArrayPrim_trPush(t, value) {
  var a = _ArrayPrim_trOwn(t);
  if (t.live < a.length) { a[t.live] = value; } else { a.push(value); }
  t.live++;
  return t;
}
function _ArrayPrim_trSet(t, index, value) { _ArrayPrim_trOwn(t)[index] = value; return t; }
function _ArrayPrim_trGet(t, index) { return t.link[index]; }
function _ArrayPrim_trRun(t, index, count, write) {
  var a = _ArrayPrim_trOwn(t);
  write(a, index);
  if (index + count > t.live) t.live = index + count;
  return t;
}
function _ArrayPrim_trGenerate(t, first, count, f) {
  if (count <= 0) return t;
  var a = _ArrayPrim_trOwn(t);
  var live = t.live;
  for (var k = 0; k < count; k++) {
    var v = f((first + k) | 0);
    if (live + k < a.length) { a[live + k] = v; } else { a.push(v); }
  }
  t.live = live + count;
  return t;
}
function _ArrayPrim_trToArray(t) {
  var a = t.link;
  if (t.state === 0) { t.state = 1; a.length = t.live; return a; }
  return a.slice(0, t.live);
}
'''
src, dst = sys.argv[1], sys.argv[2]
s = open(src).read()
marker = "function _ArrayPrim_trToArray(t) {"
i = s.index(marker)
j = s.index("\n}\n", i) + 3
s = s[:j] + OVERRIDE + s[j:]
open(dst, "w").write(s)
