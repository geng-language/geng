// spawn.c's measurement on node: child_process.spawn, as ChildProcess.spawn's
// extern calls it, and spawnSync, with HEAP_MB megabytes held first (m3-os.md §OS5).
const cp = require("child_process");
const [mb, n] = process.argv.slice(2).map(Number);
const heap = Buffer.alloc(mb << 20, 1);
const now = () => Number(process.hrtime.bigint()) / 1e9;
(async () => {
  let a = now();
  for (let i = 0; i < n; i++) await new Promise((r) => cp.spawn("/bin/true").on("exit", r));
  console.log(`spawn\theap ${mb} MB\t${((now() - a) / n * 1e6).toFixed(1)} us/child`);
  a = now();
  for (let i = 0; i < n; i++) cp.spawnSync("/bin/true");
  console.log(`spawnSync\theap ${mb} MB\t${((now() - a) / n * 1e6).toFixed(1)} us/child`);
  return heap[5];
})();
