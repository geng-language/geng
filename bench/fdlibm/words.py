# §FD3: Bench.lib.js with highWord, lowWord and withHighWord answered through a
# DataView, which is what a word primitive's JavaScript row would compile to,
# written out as BenchWords.lib.js.
s = open("Bench.lib.js").read()
for old, new in [
    ("var $app$$Fdlibm$highWord = function(x) {",
     "var _W = new DataView(new ArrayBuffer(8));\nvar $app$$Fdlibm$highWord = function(x) { _W.setFloat64(0, x); return _W.getInt32(0);"),
    ("var $app$$Fdlibm$lowWord = function(x) {",
     "var $app$$Fdlibm$lowWord = function(x) { _W.setFloat64(0, x); return _W.getInt32(4);"),
    ("var $app$$Fdlibm$withHighWord$ = function(hi, x) {",
     "var $app$$Fdlibm$withHighWord$ = function(hi, x) { _W.setFloat64(0, x); _W.setInt32(0, hi); return _W.getFloat64(0);"),
]:
    assert old in s, old
    s = s.replace(old, new)
open("BenchWords.lib.js", "w").write(s)
