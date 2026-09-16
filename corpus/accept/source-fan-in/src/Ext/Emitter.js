// The host side of D71's mailbox: an implementation is handed `{ emit, close }`
// and never the source itself (`ffi.md` F4), so the only two things it can do
// are the two the design gives it.

function burst(events, label, count, succeed, fail) {
  for (var i = 0; i < count; i++) {
    events.emit(label + i);
  }
  succeed({});
}

// Emits after the reader has already parked on `next`, which is the path every
// real subscription takes.
function later(events, value, succeed, fail) {
  setTimeout(function () {
    events.emit(value);
  }, 1);
  succeed({});
}

function shut(events, succeed, fail) {
  events.close();
  succeed({});
}

// Two things that must not reach the program: a value of the wrong type, and an
// event emitted after the source was closed.
function wrongType(events, succeed, fail) {
  try {
    events.emit(42);
    succeed("emit accepted a number");
  } catch (e) {
    succeed(String(e.message));
  }
}

function afterClose(events, succeed, fail) {
  events.close();
  events.emit("ignored");
  succeed({});
}
