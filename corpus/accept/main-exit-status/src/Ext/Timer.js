// A host resource the program opens and never closes. Left alone, node's event
// loop would keep the process alive for as long as it exists.
function leave(succeed, fail) {
  setInterval(function () {}, 1000);
  succeed({});
}
