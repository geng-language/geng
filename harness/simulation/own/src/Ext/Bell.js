function ring(name, succeed, fail) {
  var id = setTimeout(function () { succeed(name + " rang for real"); }, 1);
  return function () { clearTimeout(id); };
}
