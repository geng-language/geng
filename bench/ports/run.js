// The host half of `bench/ports`.
//
// The program under test is a `Platform.worker`, so the bundle exports
// `Gren.Main.init`, and everything a port does crosses here: the two task-port
// handlers are registered at init, the outgoing ports are subscribed to, and
// the incoming ones are each sent one value.
//
// It prints exactly one line and exits, so that every build can be compared
// with `diff`.

const path = require("node:path");

const bundle = require(path.resolve(process.argv[2]));

const lines = [];

const app = bundle.Gren.Main.init({
  flags: {},
  taskPorts: {
    // `shout` has an input: the encoder runs on the way out and the decoder on
    // the way back.
    shout: async (text) => text.toUpperCase(),
    // `ticks` has none, which is the port whose runtime call carries the two
    // `null`s. The handler is called with `null` and must be, or the absence
    // has been lowered as something else.
    ticks: async (input) => {
      lines.push(`ticks input=${JSON.stringify(input)}`);
      return 7;
    },
  },
});

app.ports.toHost.subscribe((value) => {
  lines.push(`toHost ${JSON.stringify(value)}`);

  if (lines.length === 1) {
    // A payload with a `null` in it, so the incoming decoder's `Maybe` branch
    // is the one that answers rather than the one that never runs.
    app.ports.fromHost.send({
      flag: true,
      items: [3.25, null, 2.5],
      name: "world",
      raw: { deep: [1, 2] },
      size: 3,
    });
  } else {
    console.log(lines.join(" | "));
    process.exit(0);
  }
});

// A `Bytes` payload crosses as a DataView rather than through JSON, so it is
// the one port whose value is not JSON-comparable; what is printed is its
// length and its contents.
app.ports.toHostBytes.subscribe((view) => {
  const bytes = Array.from(new Uint8Array(view.buffer, view.byteOffset, view.byteLength));
  lines.push(`toHostBytes ${view.byteLength} [${bytes}]`);
  // [7, 8, 9, 10] as a window onto six bytes, so a port that copies the
  // buffer rather than the window makes `note` "6" instead of "4".
  app.ports.fromHostBytes.send(new DataView(new Uint8Array([0, 7, 8, 9, 10, 0]).buffer, 1, 4));
});
