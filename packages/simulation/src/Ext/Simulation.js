// Simulation's externs in a real build (geng-lang m4-simulation.md §SM14):
// every simulation is run once, for real, and nothing reports to a runner.

function start(names, succeed, fail) {
  succeed("*");
}

function report(name, ok, message, succeed, fail) {
  succeed({});
}

function programs(names, takesInput, kinds, run, exitCode, output, errors, milliseconds, requests, request, succeed, fail) {
  succeed(false);
}

function answer(id, ok, problem, exitCode, output, errors, milliseconds, succeed, fail) {
  succeed({});
}

function faults(n, succeed, fail) {
  succeed({});
}

function files(host, simulated, succeed, fail) {
  succeed({});
}

function environment(keys, values, succeed, fail) {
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
