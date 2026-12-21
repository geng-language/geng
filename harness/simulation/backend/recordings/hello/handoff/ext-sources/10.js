// Process's externs in a simulation build (geng-lang m4-simulation.md §SM12):
// a sleep is a timer on the engine's virtual clock, which may fire late by a
// choice.
//
// `work` is the real one's CPU time, the one simulated value that is not the
// same from run to run. It is for measuring how a function's work grows, and
// the virtual clock does not move while the program computes, so a simulated
// count would not grow at all; and it answers at once, so it does not change
// the order of anything.

function sleep(time, succeed, fail) {
  return _GengSim.timer(time, function () {
    succeed();
  }, "Process.sleep " + time + " ms ends");
}

function work(build, succeed, fail) {
  var micros;
  if (typeof process !== "undefined" && typeof process.cpuUsage === "function") {
    var used = process.cpuUsage();
    micros = used.user + used.system;
  } else {
    micros = Math.round(performance.now() * 1000);
  }
  succeed(build(BigInt(micros)));
}
