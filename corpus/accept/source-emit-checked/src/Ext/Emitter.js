// A value of the wrong type, which must not reach the program.
function wrongType(events, succeed, fail) {
  try {
    events.emit(42);
    succeed("emit accepted a number");
  } catch (e) {
    succeed(String(e.message));
  }
}
