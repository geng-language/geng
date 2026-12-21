// Time's externs in a simulation build (geng-lang m4-simulation.md §SM12).
// The clock is the engine's: `now` is its start plus the virtual time, and
// `monotonic` the virtual time. The zone is UTC, with no eras, so that a run
// does not depend on the machine's.

function now(build, succeed, fail) {
  succeed(build(BigInt(_GengSim.start + _GengSim.now())));
}

function monotonic(build, succeed, fail) {
  succeed(build(BigInt(Math.floor(_GengSim.now()))));
}

function here(build, succeed, fail) {
  succeed(build(new TextEncoder().encode("0\nbase 0")));
}

function getZoneName(name, offset, succeed, fail) {
  succeed(name("UTC"));
}

// Each tick is a timer of its own, so that each may be late by a choice, and
// the next is set from when this one fired, as `setInterval`'s drift is.
function every(interval, ticks, build, succeed, fail) {
  var handle = { stopped: false, cancel: null };
  var tick = function () {
    if (handle.stopped) return;
    if (ticks.emit(build(BigInt(_GengSim.start + _GengSim.now()))) === "closed") return;
    handle.cancel = _GengSim.timer(interval, tick, "Time.every " + interval + " ms ticks");
  };
  handle.cancel = _GengSim.timer(interval, tick, "Time.every " + interval + " ms ticks");
  succeed(handle);
}

function cancel(handle, succeed, fail) {
  handle.stopped = true;
  if (handle.cancel) handle.cancel();
  succeed();
}
