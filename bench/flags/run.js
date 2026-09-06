// The host half of `bench/flags`.
//
// The program under test is a `Platform.worker`, so the bundle exports
// `Gren.Main.init` and the flags go in as the `flags` field. What comes back
// out of the `echo` port is what the *decoder* produced, so comparing the two
// is the test: a field decoded into the wrong shape is a diff rather than a
// silent success.
//
// It prints exactly one line and exits, so that every build can be compared
// with `diff`.

const path = require("node:path");

const bundle = require(path.resolve(process.argv[2]));

// One value per branch of the decoder. `missing` is null on purpose and `note`
// is not: `Maybe` is the branch where the two lowerings differ (the Core one
// names `Json.Decode.nullable`, stock inlines its body), so both sides of it
// have to be taken by something that runs.
const flags = {
  count: 42,
  inner: { deep: 7, tag: "in" },
  label: "hello",
  missing: null,
  note: "here",
  ok: true,
  ratio: 1.5,
  raw: { anything: [1, "two", null] },
  rows: [
    { deep: 1, tag: "a" },
    { deep: 2, tag: "b" },
  ],
  tags: ["x", "y"],
};

const app = bundle.Gren.Main.init({ flags });

// Key order is not part of what is being tested — a record's fields come back
// in the order the decoder rebuilt them — so both sides are canonicalised the
// same way, at every depth. `JSON.stringify`'s replacer-array argument does not
// do this: it filters nested keys against the top-level list too, which quietly
// empties `inner`, `rows` and `raw` on both sides and calls them equal.
const canonical = (value) => {
  if (Array.isArray(value)) return value.map(canonical);
  if (value !== null && typeof value === "object") {
    const out = {};
    for (const key of Object.keys(value).sort()) out[key] = canonical(value[key]);
    return out;
  }
  return value;
};

app.ports.echo.subscribe((decoded) => {
  const sent = JSON.stringify(canonical(flags));
  const back = JSON.stringify(canonical(decoded));
  console.log(back === sent ? `same ${back}` : `DIFFERENT\n  sent ${sent}\n  back ${back}`);
  process.exit(back === sent ? 0 : 1);
});
