// fsops.c's two measurements on node (m3-os.md §OS4): its callback API, which
// runs each call on libuv's thread pool, and its Sync API, which runs in place.
// This is what node's FileSystem externs call (vendor/gren-lang/node/src/Ext/FileSystem.js).
const fs = require("fs");
const [mode, target, count] = process.argv.slice(2);
const now = () => Number(process.hrtime.bigint()) / 1e9;

function statSync(n) { for (let i = 0; i < n; i++) fs.statSync(target); }
function statAsync(n) {
  return new Promise((resolve) => {
    let i = 0;
    const next = () => (i++ < n ? fs.stat(target, next) : resolve());
    next();
  });
}

function walkSync(dir, acc) {
  acc.dirs++;
  for (const name of fs.readdirSync(dir)) {
    if (name[0] === ".") continue;
    const path = dir + "/" + name;
    const st = fs.statSync(path);
    if (st.isDirectory()) walkSync(path, acc);
    else if (st.isFile()) { acc.files++; acc.bytes += fs.readFileSync(path).length; }
  }
}
function walkAsync(dir, acc) {
  return new Promise((resolve) => {
    acc.dirs++;
    fs.readdir(dir, async (err, names) => {
      for (const name of names) {
        if (name[0] === ".") continue;
        const path = dir + "/" + name;
        const st = await new Promise((r) => fs.stat(path, (e, s) => r(s)));
        if (st.isDirectory()) await walkAsync(path, acc);
        else if (st.isFile()) {
          const data = await new Promise((r) => fs.readFile(path, (e, d) => r(d)));
          acc.files++; acc.bytes += data.length;
        }
      }
      resolve();
    });
  });
}

(async () => {
  for (const [label, sync] of [["in place (Sync)", true], ["thread pool (callback)", false]]) {
    let best = 1e9, acc;
    for (let round = 0; round < 5; round++) {
      acc = { dirs: 0, files: 0, bytes: 0 };
      const a = now();
      if (mode === "stat") sync ? statSync(+count) : await statAsync(+count);
      else sync ? walkSync(target, acc) : await walkAsync(target, acc);
      best = Math.min(best, now() - a);
    }
    if (mode === "stat") console.log(`stat\t${label}\t${(best / +count * 1e6).toFixed(3)} us/op`);
    else console.log(`walk\t${label}\t${acc.dirs} dirs\t${acc.files} files\t${(acc.bytes / 1e6).toFixed(1)} MB\t${(best * 1e3).toFixed(1)} ms`);
  }
})();
