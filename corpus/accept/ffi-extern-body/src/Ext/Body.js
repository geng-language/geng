// The implementations of the externs in Case.gren that have a js row. Each but
// `path` answers what its Geng body does (D222).

function double(n) {
  return n * 2;
}

function twice(n) {
  return n * 4;
}

function later(s, succeed, fail) {
  succeed(s);
}

function path(n) {
  return "js";
}
