// The simulated file system keeps no modes (geng-lang m4-simulation.md §SM15).
function make(path, succeed, fail) {
  return _GengSim.at(0, function () { succeed({}); }, "Executable.make");
}
