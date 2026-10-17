// docs/m3-cost.md §CO4: toSpliced removing the first element vs inserting one, and slice(1), on arrays of n, n times; node 22 alone.
for (const n of [16000, 64000]) {
  let a = Array.from({length: n}, (_, i) => i);
  let t = process.hrtime.bigint();
  let b = a; while (b.length) b = b.toSpliced(0, 1);
  const rem = Number(process.hrtime.bigint() - t) / 1e9;
  t = process.hrtime.bigint();
  let c = []; for (let i = 0; i < n; i++) c = c.toSpliced(0, 0, i);
  const ins = Number(process.hrtime.bigint() - t) / 1e9;
  t = process.hrtime.bigint();
  let d = a; while (d.length) d = d.slice(1);
  const sl = Number(process.hrtime.bigint() - t) / 1e9;
  console.log(n, "remove", rem.toFixed(2), "insert", ins.toFixed(2), "slice(1)", sl.toFixed(2));
}
