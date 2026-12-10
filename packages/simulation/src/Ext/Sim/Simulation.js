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

// The stand-ins `ChildProcess`'s simulation runs (§SM16), by name: each a
// function from the arguments and input to how it ended, read into a plain
// object, and marked when it reads its input. The
// last of a name wins. Set before each simulation's task, so that one
// simulation's stand-ins are never another's.
function programs(names, takesInput, run, exitCode, output, errors, milliseconds, succeed, fail) {
  var table = new Map();
  names.forEach(function (name, index) {
    var answer = function (args, input) {
      var ran = run(index, args, input);
      return {
        exitCode: exitCode(ran),
        output: output(ran),
        errors: errors(ran),
        milliseconds: milliseconds(ran),
      };
    };
    answer.takesInput = takesInput[index];
    table.set(name, answer);
  });
  _GengSim.programs = table;
  succeed({});
}
