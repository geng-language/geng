// Random's extern in a simulation build (geng-lang m4-simulation.md §SM12):
// entropy is the engine's, from the seed, so a seeded run draws the same
// numbers each time.

function entropy(build, succeed, fail) {
  var words = _GengSim.entropy();
  succeed(build(words[0], words[1]));
}
