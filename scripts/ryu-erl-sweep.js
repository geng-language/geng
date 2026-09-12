// One half of `scripts/ryu-erl-sweep.py`: Geng's digits and JavaScript's, over
// the driver's vectors. `docs/m1b-ryu.md` §Y15.
//
//   node ryu-erl-sweep.js <lib> <vectors.bin> <out.txt>
//
// `lib` is the compiled Gren with `render : Float -> String` exported, which the
// driver builds -- so what runs is the real compiled `core`, the way
// `scripts/ryu-f32-sweep.js` does, and not a transcription of it.
//
// Each output line is `<geng>\t<js>`: `String.fromFloat` and
// `Number.prototype.toString` at the same value. Nothing is compared here. The
// normalising and the counting are the driver's, because the whole point of the
// exercise is that three renderings are stripped of their layout by one piece of
// code rather than by three.
const fs = require("fs");

const [, , libPath, inPath, outPath] = process.argv;
const { render } = require(libPath);

const bytes = fs.readFileSync(inPath);
const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
const n = bytes.byteLength / 8;

const fd = fs.openSync(outPath, "w");
const BATCH = 65536;
let lines = [];
for (let i = 0; i < n; i++) {
  const f = view.getFloat64(i * 8, false); // big-endian, as the escript reads it
  lines.push(render(f) + "\t" + String(f));
  if (lines.length === BATCH) {
    fs.writeSync(fd, lines.join("\n") + "\n");
    lines = [];
  }
}
if (lines.length > 0) fs.writeSync(fd, lines.join("\n") + "\n");
fs.closeSync(fd);
