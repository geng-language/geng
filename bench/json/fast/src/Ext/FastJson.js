// A prototype of D215's fast path (docs/m1b-json.md §O16): JSON.parse, then a
// walk handing each value to the Geng builder for its constructor. The walk
// gives up, and the caller runs the Geng parser, where JSON.parse's answer is
// not the Geng parser's: an object whose first key is an array index, since
// JavaScript puts every such key first, and any failure, since the message is
// the Geng parser's. A lone surrogate becomes U+FFFD (D209).
//
// `checked` and `loose` are the same walk. They differ only in the declared
// types of their builders' parameters, and so in what the generated wrapper
// checks on every call (F3): a String's well-formedness and an Array's copy.

var GAVE_UP = {};

function isIndex(key) {
  if (key.length === 0) return false;
  var c = key.charCodeAt(0);
  if (c < 48 || c > 57) return false;
  if (key === "0") return true;
  if (c === 48 || key.length > 10) return false;
  for (var i = 1; i < key.length; i++) {
    var d = key.charCodeAt(i);
    if (d < 48 || d > 57) return false;
  }
  return Number(key) < 4294967295;
}

function walk(b, v) {
  if (v === null) return b.nul;
  switch (typeof v) {
    case "boolean":
      return b.bool(v);
    case "number":
      return b.number(v);
    case "string":
      return b.string(v.isWellFormed() ? v : v.toWellFormed());
  }
  if (Array.isArray(v)) {
    var out = new Array(v.length);
    for (var i = 0; i < v.length; i++) {
      var x = walk(b, v[i]);
      if (x === GAVE_UP) return GAVE_UP;
      out[i] = x;
    }
    return b.array(out);
  }
  var keys = [];
  var values = [];
  for (var key in v) {
    if (keys.length === 0 && b.checkIndex && isIndex(key)) return GAVE_UP;
    var y = walk(b, v[key]);
    if (y === GAVE_UP) return GAVE_UP;
    keys.push(key.isWellFormed() ? key : key.toWellFormed());
    values.push(y);
  }
  return b.object(keys, values);
}

function run(b, found, notFound, text) {
  var parsed;
  try {
    parsed = JSON.parse(text);
  } catch (e) {
    return notFound;
  }
  try {
    var tree = walk(b, parsed);
    return tree === GAVE_UP ? notFound : found(tree);
  } catch (e) {
    // A RangeError from a walk deeper than the stack.
    return notFound;
  }
}

function checked(nul, bool, number, string, array, object, checkIndex, found, notFound, text) {
  return run({ nul: nul, bool: bool, number: number, string: string, array: array, object: object, checkIndex: checkIndex }, found, notFound, text);
}

function loose(nul, bool, number, string, array, object, checkIndex, found, notFound, text) {
  return run({ nul: nul, bool: bool, number: number, string: string, array: array, object: object, checkIndex: checkIndex }, found, notFound, text);
}

function parseOnly(text) {
  try {
    JSON.parse(text);
    return true;
  } catch (e) {
    return false;
  }
}
