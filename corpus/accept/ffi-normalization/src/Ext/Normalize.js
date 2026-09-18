// Host values no Geng value can be, handed back at a declared type. Each extern
// in Case.gren is `give` at a different type, so the same value is checked
// against each.

var values = {
  "2^32 + 5": 4294967301,
  "1.5": 1.5,
  "a string": "7",
  "-1": -1,
  "2^63 as a BigInt": 2n ** 63n,
  "-1 as a BigInt": -1n,
  "42 as a number": 42,
  "2^53 as a number": 9007199254740992,
  "0.1": 0.1,
  "1": 1,
  "65": 65,
  "0xD800": 0xd800,
  "0x110000": 0x110000,
  "a lone surrogate": "a\uD800",
  "a Buffer": Buffer.from("hi"),
  "a plain array": [104, 105],
  "[2^32 + 1]": [4294967297],
  "[1, a string]": [1, "x"],
  "not an array": "[1]",
  "200": 200,
  "70000": 70000,
  "[300, -1]": [300, -1],
};

function give(which) {
  return values[which];
}

// A crash is a thrown Error. Catching it here, around a call back into Geng
// that reaches a second extern, is how one program reports several.
function catching(f) {
  try {
    return "no crash: " + f("probe");
  } catch (e) {
    return e.message;
  }
}

// A parameter of a Geng function is checked as a result is, since JavaScript
// is the side that made it.
function callWith(f) {
  return f("probe");
}
