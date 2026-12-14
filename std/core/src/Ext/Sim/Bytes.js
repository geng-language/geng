// Bytes's one Task extern in a simulation build (geng-lang m4-simulation.md
// §SM12). The machine's byte order is not an effect that varies between runs,
// so the simulation answers what the real one does.

function hostEndianness(le, be, succeed, fail) {
  succeed(new Uint8Array(new Uint32Array([1]).buffer)[0] === 1 ? le : be);
}
