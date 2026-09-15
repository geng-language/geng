// The identity, at every type a declaration gives it. The implementation is a
// plain script (D198): its declarations are what the program's externs name.

function same(x) {
  return x;
}

// What JavaScript sees of a Bytes: a Uint8Array over the same memory (D202).
function describeBytes(bytes) {
  return (bytes instanceof Uint8Array) + " " + bytes.length + " " + Array.prototype.join.call(bytes, ",");
}

// A handle is any JavaScript value, kept by Geng and given back (D199).
function makeHandle(label) {
  return { label: label, secret: [1, 2, 3] };
}

function handleLabel(handle) {
  return handle.label;
}

// A Geng function arrives as a plain n-ary function (D194).
function applyTwo(f, a, b) {
  return f(a, b);
}
