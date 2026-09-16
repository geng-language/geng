// The case signals its own process, and counts the listeners node holds for a
// signal, which is how a row sees that a removed listener is gone without
// sending a signal nothing would catch.
//
// A signal listener does not keep node's event loop alive, so a program whose
// only pending work is waiting for one ends before it arrives (D263 reports
// that). `raise` holds a timer open until the signal has been handled.

function raise(signal, succeed, fail) {
  var keepAlive = setTimeout(function () {}, 5000);
  process.once(signal, function () {
    clearTimeout(keepAlive);
  });
  process.kill(process.pid, signal);
  succeed();
}

function listeners(signal, succeed, fail) {
  succeed(process.listenerCount(signal));
}
