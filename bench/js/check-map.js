// m4-self-host.md SH16: whether a source map puts each top-level definition
// of a Node script at its name. node check-map.js <script>

const fs = require("fs");
const { SourceMap } = require("node:module");
const text = fs.readFileSync(process.argv[2], "utf8");
const json = JSON.parse(Buffer.from(text.split("base64,").pop().trim(), "base64").toString("utf8"));
const map = new SourceMap(json);
const lines = text.split("\n");
let checked = 0, good = 0, bad = [];
const re = /^var \$app\$\$([A-Za-z.$]+?)\$([a-z][A-Za-z0-9_]*) = /;
for (let i = 0; i < lines.length; i++) {
  const m = re.exec(lines[i]);
  if (!m) continue;
  const name = m[2];
  const entry = map.findEntry(i, 4);
  if (!entry || entry.originalSource === undefined) continue;
  const src = json.sourcesContent[json.sources.indexOf(entry.originalSource)];
  if (src == null) continue;
  checked++;
  const at = src.split("\n")[entry.originalLine];
  if (at !== undefined && at.slice(entry.originalColumn).startsWith(name)) good++;
  else if (bad.length < 5) bad.push([name, entry.originalSource, entry.originalLine, at]);
}
console.log(`sources ${json.sources.length}, definitions checked ${checked}, at their name ${good}`);
for (const b of bad) console.log("  off:", JSON.stringify(b));
