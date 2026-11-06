// WebSocket's externs (geng-lang docs/browser.md §BR13, D1095). A connection
// is { socket, stopped }: `connect` answers it at once and emits its events
// into the program's Source, and `close`, the listener's removal, stops them
// before it closes the socket, so nothing arrives after a removal.

function connect(url, onOpen, onMessage, onClose, source, succeed, fail) {
  var live = { socket: null, stopped: false };
  function tell(message) {
    if (!live.stopped) {
      source.emit(message);
    }
  }
  try {
    live.socket = new globalThis.WebSocket(url);
  } catch (e) {
    // A URL the browser refuses throws here; the program hears it as a
    // connection that failed, after the listener's handle, as it would for
    // one refused by the network.
    setTimeout(function () {
      tell(onClose(1006, "", false));
    }, 0);
    succeed(live);
    return;
  }
  live.socket.onopen = function () {
    tell(onOpen(live));
  };
  live.socket.onmessage = function (event) {
    if (typeof event.data === "string") {
      tell(onMessage(event.data));
    }
  };
  live.socket.onclose = function (event) {
    tell(onClose(event.code, event.reason, event.wasClean));
  };
  succeed(live);
}

function close(live, succeed, fail) {
  live.stopped = true;
  if (live.socket) {
    live.socket.onopen = null;
    live.socket.onmessage = null;
    live.socket.onclose = null;
    live.socket.close(1000);
  }
  succeed({});
}

function send(live, text, succeed, fail) {
  if (live.socket && live.socket.readyState === 1) {
    live.socket.send(text);
  }
  succeed({});
}
