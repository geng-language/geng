// The implementation never names a field or a constructor: under --optimize
// both are renamed, from a table no file outside the compiler can know (§H2).
// It calls the functions it is handed instead, and they build the value.

function lookup(makeFile, makeMissing, name) {
  if (name === "here") {
    return makeFile(name, 12n);
  }
  return makeMissing(name);
}

function nowWith(millisToPosix, succeed, fail) {
  succeed(millisToPosix(1757808000000));
}
