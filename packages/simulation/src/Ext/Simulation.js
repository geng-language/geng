// Simulation's externs in a real build (geng-lang m4-simulation.md §SM14):
// every simulation is run once, for real, and nothing reports to a runner.

function start(names, succeed, fail) {
  succeed("*");
}

function report(name, ok, message, succeed, fail) {
  succeed({});
}

function programs(names, takesInput, isTask, run, exitCode, output, errors, milliseconds, requests, request, succeed, fail) {
  succeed(false);
}

function answer(id, ok, problem, exitCode, output, errors, milliseconds, succeed, fail) {
  succeed({});
}

function faults(n, succeed, fail) {
  succeed({});
}
