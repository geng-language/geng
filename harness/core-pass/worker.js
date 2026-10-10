// Run a Geng program for node in a worker thread with a 1 GiB stack, as
// `geng make` runs its backends (m3-sweep.md D645): the pass program reads
// Core with the same decoder, which recurses once for each level of a term,
// and on node's default stack refused one about 1,000 deep (`StackExhausted`).
// Usage: node worker.js PROGRAM ARGS...; the status is the program's.

const { Worker } = require("node:worker_threads");

const worker = new Worker(process.argv[2], {
  argv: process.argv.slice(3),
  resourceLimits: { stackSizeMb: 1024 },
});
worker.on("error", (e) => {
  console.error(e);
  process.exitCode = 1;
});
worker.on("exit", (code) => {
  if (process.exitCode === undefined) process.exitCode = code;
});
