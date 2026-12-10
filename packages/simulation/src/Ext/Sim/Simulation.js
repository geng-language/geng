// Simulation's externs in a simulation build (geng-lang m4-simulation.md
// §SM14): `geng simulate`'s runner says which simulation a run is of, in the
// engine's settings, and is told how it ended. Without a runner, as when a
// `--simulate` build is run by node on its own, every simulation runs once.

function start(names, succeed, fail) {
  var config = _GengSim.config;
  if (config.names) config.names(names.slice());
  succeed(config.name !== undefined ? config.name : "*");
}

// A stand-in that failed has said how the run ended already.
function report(name, ok, message, succeed, fail) {
  var config = _GengSim.config;
  if (config.report && !_GengSim.standInFailed) config.report(name, ok, message);
  succeed({});
}

// The stand-ins `ChildProcess`'s simulation runs (§SM16), by name: each a
// function from the arguments, the input and what to call with how it ended,
// a plain object, and marked when it reads its input. The last of a name
// wins. Set before each simulation's task, so that one simulation's stand-ins
// are never another's.
//
// A plain stand-in answers at once. A task (§SM20, Dgmk65) is a request
// emitted into the source `Simulation` serves, as an event of its own, and
// answers when `answer` is called with its number; one that fails fails the
// simulation, and the child never ends.
var simAnswers = new Map();
var simRequests = 0;

function simRan(exitCode, output, errors, milliseconds) {
  return { exitCode: exitCode, output: output, errors: errors, milliseconds: milliseconds };
}

function programs(names, takesInput, isTask, run, exitCode, output, errors, milliseconds, requests, request, succeed, fail) {
  var table = new Map();
  simAnswers = new Map();
  names.forEach(function (name, index) {
    var answer = isTask[index]
      ? function (args, input, done, directory) {
          var id = ++simRequests;
          simAnswers.set(id, { name: name, done: done });
          _GengSim.at(0, function () {
            requests.emit(request(id, index, args, input, directory));
          }, "the stand-in for " + JSON.stringify(name) + " starts");
        }
      : function (args, input, done) {
          var ran = run(index, args, input);
          done(simRan(exitCode(ran), output(ran), errors(ran), milliseconds(ran)));
        };
    answer.takesInput = takesInput[index];
    table.set(name, answer);
  });
  _GengSim.programs = table;
  succeed(true);
}

function answer(id, ok, problem, exitCode, output, errors, milliseconds, succeed, fail) {
  var waiting = simAnswers.get(id);
  if (waiting !== undefined) {
    simAnswers.delete(id);
    if (ok) {
      waiting.done(simRan(exitCode, output, errors, milliseconds));
    } else {
      _GengSim.standInFailed = true;
      var config = _GengSim.config;
      if (config.report) config.report(config.name, false, "the stand-in for " + JSON.stringify(waiting.name) + " failed: " + problem);
    }
  }
  succeed({});
}

// How many faults the simulation about to run may have (§SM21), set before
// its task starts, so that its stand-ins' operations may fail too.
function faults(n, succeed, fail) {
  _GengSim.allowFaults(n);
  succeed({});
}
