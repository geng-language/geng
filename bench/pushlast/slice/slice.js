// A Geng Array as a Go-style slice: a view {buf, off, len} over a JS array,
// with D607's claim rule: push writes in place only when the slice ends where
// the buffer's written elements end (buf.length), else it copies.
class Slice { constructor(buf, off, len) { this.buf = buf; this.off = off; this.len = len; } }
function push(x, s) {
  if (s.off + s.len === s.buf.length) { s.buf.push(x); return new Slice(s.buf, s.off, s.len + 1); }
  const b = s.buf.slice(s.off, s.off + s.len); b.push(x); return new Slice(b, 0, s.len + 1);
}
function get(i, s) { return i >= 0 && i < s.len ? s.buf[s.off + i] : undefined; }
const mode = process.argv[2], n = +process.argv[3];
const t0 = process.hrtime.bigint();
let out;
if (mode === "concat") { let a = []; for (let i = 0; i < n; i++) a = a.concat([i * 7]); out = a.length; }
else if (mode === "slice") { let s = new Slice([], 0, 0); for (let i = 0; i < n; i++) s = push(i * 7, s); out = s.len; }
else if (mode === "slice-two") { // two pushes per step onto the same version, the second survives: PL10.1's eager oneOf
  let s = new Slice([], 0, 0); for (let i = 0; i < n; i++) { push(-1, s); s = push(i * 7, s); } out = s.len; }
else if (mode === "read-flat" || mode === "read-slice") {
  // 1,000,000 arrays of 4, read element 2 of each in a random order, 20 times
  const m = 1000000, flat = [], sl = [], order = new Int32Array(m);
  for (let i = 0; i < m; i++) { const a = [i, i + 1, i + 2, i + 3]; flat.push(a); sl.push(new Slice(a, 0, 4)); order[i] = i; }
  for (let i = m - 1; i > 0; i--) { const j = (Math.random() * (i + 1)) | 0; const t = order[i]; order[i] = order[j]; order[j] = t; }
  const t1 = process.hrtime.bigint(); let sum = 0;
  for (let r = 0; r < 20; r++) for (let k = 0; k < m; k++) { const i = order[k];
    if (mode === "read-flat") { const a = flat[i]; sum += 2 < a.length ? a[2] : 0; } else sum += get(2, sl[i]); }
  out = sum; console.log(mode, "read only", Number(process.hrtime.bigint() - t1) / 1e9);
}
else if (mode === "sum-flat" || mode === "sum-slice") { // one big array, summed 100 times
  const a = []; for (let i = 0; i < 1000000; i++) a.push(i); const s = new Slice(a, 0, a.length); let sum = 0;
  const t1 = process.hrtime.bigint();
  for (let r = 0; r < 100; r++) { if (mode === "sum-flat") for (let i = 0; i < a.length; i++) sum += a[i]; else for (let i = 0; i < s.len; i++) sum += s.buf[s.off + i]; }
  out = sum; console.log(mode, "read only", Number(process.hrtime.bigint() - t1) / 1e9);
}
console.log(mode, n, out, Number(process.hrtime.bigint() - t0) / 1e9);
