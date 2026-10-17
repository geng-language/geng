// A case's own rows handed a Geng function (D757): `Int64` crosses as a
// `BigInt`, and a function of two arguments is called with both at once.
function seven(build, succeed, fail) {
  succeed(build(7n));
}

function pair(build, succeed, fail) {
  succeed(build(3n, 4n));
}
