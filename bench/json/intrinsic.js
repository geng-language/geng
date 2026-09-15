// §J4's third column: what `JSON.parse` costs if its answer is then walked into
// the tree a Geng `Json.Encode.Value` would be, which is what an intrinsic for
// `Json.Decode.decodeString` would have to do on JavaScript. The tree has the
// shape a custom type has under --optimize: `{ $: tag, a: field }`.
//
//   node bench/json/intrinsic.js
//
// Same three inputs as src/Bench.gren, same 20 rounds.

const records = JSON.stringify(
  Array.from({ length: 20000 }, (_, k) => {
    const i = k + 1;
    return { id: i, name: "user number " + i, score: i * 1.37, active: i % 3 === 0, tags: ["alpha", "beta", "gamma"] };
  }),
);
const numbers = JSON.stringify(Array.from({ length: 200000 }, (_, k) => (k + 1) / 7));
const text = JSON.stringify(Array.from({ length: 20000 }, (_, k) => 'Καλημέρα κόσμε 😀 "quoted"\n' + (k + 1)));

function toTree(v) {
  if (v === null) return { $: 0 };
  switch (typeof v) {
    case "boolean":
      return { $: 1, a: v };
    case "number":
      return { $: 2, a: v };
    case "string":
      return { $: 3, a: v };
  }
  if (Array.isArray(v)) {
    const out = new Array(v.length);
    for (let i = 0; i < v.length; i++) out[i] = toTree(v[i]);
    return { $: 4, a: out };
  }
  const members = [];
  for (const key in v) members.push({ key, value: toTree(v[key]) });
  return { $: 5, a: members };
}

function fromTree(t) {
  switch (t.$) {
    case 0: return null;
    case 1: case 2: case 3: return t.a;
    case 4: return t.a.map(fromTree);
    case 5: {
      const o = {};
      for (const m of t.a) o[m.key] = fromTree(m.value);
      return o;
    }
  }
}

function time(name, f) {
  const start = performance.now();
  let check = 0;
  for (let r = 0; r < 20; r++) check = f();
  console.log(name, check, Math.round(performance.now() - start), "ms");
}

for (const [kind, s] of [["records", records], ["numbers", numbers], ["text", text]]) {
  const tree = toTree(JSON.parse(s));
  time(`parse ${kind} JSON.parse`, () => (JSON.parse(s) ? 1 : 0));
  time(`parse ${kind} JSON.parse+tree`, () => (toTree(JSON.parse(s)) ? 1 : 0));
  time(`encode ${kind} tree+JSON.stringify`, () => JSON.stringify(fromTree(tree)).length);
}
