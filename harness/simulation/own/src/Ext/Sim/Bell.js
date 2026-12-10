function ring(name, succeed, fail) {
  return _GengSim.timer(1000, function () { succeed(name + " rang at " + _GengSim.now() + " ms"); });
}
