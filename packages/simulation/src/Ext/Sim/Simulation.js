// Simulation's externs in a simulation build (geng-lang m4-simulation.md
// §SM14): `geng simulate`'s runner says which simulation a run is of, in the
// engine's settings, and is told how it ended. Without a runner, as when a
// `--simulate` build is run by node on its own, every simulation runs once.

function start(names, succeed, fail) {
  var config = _GengSim.config;
  if (config.names) config.names(names.slice());
  succeed(config.name !== undefined ? config.name : "*");
}

function report(name, ok, message, succeed, fail) {
  var config = _GengSim.config;
  if (config.report) config.report(name, ok, message);
  succeed({});
}
