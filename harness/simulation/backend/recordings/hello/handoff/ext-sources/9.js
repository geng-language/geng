// Console's externs in a simulation build (geng-lang m4-simulation.md §SM12).
// The text goes out at once, and the write completes as an event, as it does
// on node, where it completes in the stream's callback: so a write interleaves
// with the program's other work as a real one does.

function write(text, succeed, fail) {
  _GengSim.output("stdout", text);
  return _GengSim.at(0, function () {
    succeed({});
  }, "Console.write " + JSON.stringify(text.length > 40 ? text.slice(0, 40) + "..." : text) + " completes");
}

function writeErr(text, succeed, fail) {
  _GengSim.output("stderr", text);
  return _GengSim.at(0, function () {
    succeed({});
  }, "Console.writeErr " + JSON.stringify(text.length > 40 ? text.slice(0, 40) + "..." : text) + " completes");
}
