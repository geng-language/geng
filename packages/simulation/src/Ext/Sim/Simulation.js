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
// function from the arguments, the input, what to call with how it ended (a
// plain object), the directory, the environment and the stand-in's streams;
// marked when it reads its input, and when it talks (§SM23). The last of a
// name wins. Set before each simulation's task, so that one simulation's
// stand-ins are never another's.
//
// A plain stand-in (kind 0) answers at once. A task (1, §SM20, Dgmk65) or
// one that talks (2, §SM23, Dgmk67) is a request emitted into the source
// `Simulation` serves, as an event of its own, and answers when `answer` is
// called with its number; one that fails fails the simulation, and the child
// never ends.
var simAnswers = new Map();
var simRequests = 0;

function simRan(exitCode, output, errors, milliseconds) {
  return { exitCode: exitCode, output: output, errors: errors, milliseconds: milliseconds };
}

function programs(names, takesInput, kinds, run, exitCode, output, errors, milliseconds, requests, request, succeed, fail) {
  var table = new Map();
  simAnswers = new Map();
  names.forEach(function (name, index) {
    var answer = kinds[index] !== 0
      ? function (args, input, done, directory, environment, io) {
          var id = ++simRequests;
          var keys = Object.keys(environment).sort();
          simAnswers.set(id, { name: name, done: done });
          _GengSim.at(0, function () {
            requests.emit(request(id, index, args, input, directory, keys, keys.map(function (k) { return environment[k]; }), io && io.input, io && io.output, io && io.errors));
          }, "the stand-in for " + JSON.stringify(name) + " starts");
        }
      : function (args, input, done) {
          var ran = run(index, args, input);
          done(simRan(exitCode(ran), output(ran), errors(ran), milliseconds(ran)));
        };
    answer.takesInput = takesInput[index];
    answer.talks = kinds[index] === 2;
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

// A host directory's files put in a simulated one before the task (§SM23):
// node's FileSystem simulation does it, when the program has one.
function files(host, simulated, succeed, fail) {
  if (typeof _GengSim.seedFiles !== "function") return succeed({});
  var problem = _GengSim.seedFiles(host, simulated);
  if (problem === null) succeed({});
  else fail(problem);
}

// Variables added to the simulated process's environment (§SM23).
function environment(keys, values, succeed, fail) {
  var added = {};
  keys.forEach(function (k, i) { added[k] = values[i]; });
  _GengSim.addEnvironment(added);
  succeed({});
}

// Every file under a host directory, by its path from it, in order (§SM23):
// a stand-in's data, read outside the simulated world. Read once in the
// process, as the runner runs many runs in one.
function hostFiles(directory, make, succeed, fail) {
  var fs = require("node:fs");
  var path = require("node:path");
  var cache = globalThis.__gengSimHostFiles || (globalThis.__gengSimHostFiles = new Map());
  var root = path.resolve(directory);
  var found = cache.get(root);
  if (found === undefined) {
    try {
      found = [];
      var walk = function (dir, prefix) {
        fs.readdirSync(dir).sort().forEach(function (name) {
          var full = path.join(dir, name);
          var st = fs.statSync(full);
          if (st.isDirectory()) walk(full, prefix + name + "/");
          else if (st.isFile()) found.push({ path: prefix + name, bytes: fs.readFileSync(full) });
        });
      };
      walk(root, "");
    } catch (e) {
      return fail("the files of " + directory + " could not be read: " + ((e && e.message) || e));
    }
    cache.set(root, found);
  }
  succeed(found.map(function (f) {
    return make(f.path, new Uint8Array(f.bytes.buffer, f.bytes.byteOffset, f.bytes.byteLength));
  }));
}
