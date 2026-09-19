// The host side of the case. Each function settles or emits in one host
// callback, so the scheduler sees both in the same batch, which is the only
// way the order of the two can matter on JavaScript.

function burst(events, value, succeed, fail) {
  events.emit(value);
  succeed({});
}

function shut(events, succeed, fail) {
  events.close();
  succeed({});
}

// The deadline's fiber is woken first and the reader second, so the deadline
// settles the race while the reader holds an answer it has not read.
function failThenEmit(events, value, succeed, fail) {
  fail("deadline");
  events.emit(value);
}

// The reader is woken first and reads the event before the deadline settles.
function emitThenFail(events, value, succeed, fail) {
  events.emit(value);
  fail("deadline");
}
