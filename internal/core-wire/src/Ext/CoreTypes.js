// Core types' table (geng-lang m4-self-host.md §SH26, Dnene195; the
// binary's D743 and D744): a node's key, its shape with its children's ids,
// to the one id it has for the life of the process. Never emptied: its size
// is the build's distinct types. Geng.Core's tVar, tCon, tFun, tRecord and
// tForall are the only callers.

var types = new Map();

function intern(key) {
  var id = types.get(key);
  if (id === undefined) {
    id = types.size + 1;
    types.set(key, id);
  }
  return id;
}
