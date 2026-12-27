import { test } from "node:test";
import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { fileURLToPath } from "node:url";

const app = fileURLToPath(new URL("../bin/app", import.meta.url));

// The program's end, once `reading` has done what it does with its output.
function run(reading) {
  return new Promise((resolve) => {
    const child = spawn(process.execPath, [app]);
    let errors = "";
    child.stderr.on("data", (chunk) => (errors += chunk));
    const read = reading(child.stdout);
    child.on("close", (status, signal) =>
      resolve({ status, signal, errors, read: read() }),
    );
  });
}

test("a reader that reads everything gets every byte", async () => {
  const ended = await run((output) => {
    let size = 0;
    output.on("data", (chunk) => (size += chunk.length));
    return () => size;
  });
  assert.deepEqual(ended, { status: 0, signal: null, errors: "finished\n", read: 4000200 });
});

test("a slow reader gets every byte", async () => {
  const ended = await run((output) => {
    let size = 0;
    setTimeout(() => output.on("data", (chunk) => (size += chunk.length)), 300);
    return () => size;
  });
  assert.deepEqual(ended, { status: 0, signal: null, errors: "finished\n", read: 4000200 });
});

test("a reader that goes away does not stop the program, or show it an error", async () => {
  const ended = await run((output) => {
    output.once("data", () => output.destroy());
    return () => 0;
  });
  assert.deepEqual(ended, { status: 0, signal: null, errors: "finished\n", read: 0 });
});
