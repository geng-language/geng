// Core types' table (geng-lang m4-self-host.md §SH26, §SH43, Dnene195; the
// binary's D743 and D744): a node, its constructor's tag, its names and its
// children's ids, to the one id it has for the life of the process. Never
// emptied: its size is the build's distinct types. Geng.Core's internNode,
// for tVar, tCon, tFun, tRecord and tForall, is the only caller.
//
// The node is joined into one string key here, each name with its length
// and each part counted, so that no two nodes are one key.

var types = new Map();

function internNode(tag, names, ids) {
  var key = tag + ":" + names.length + ":";
  for (var k = 0; k < names.length; k++) key += names[k].length + ":" + names[k];
  return intern(key + ids.length + ":" + ids.join(","));
}

function intern(key) {
  var id = types.get(key);
  if (id === undefined) {
    id = types.size + 1;
    types.set(key, id);
  }
  return id;
}
