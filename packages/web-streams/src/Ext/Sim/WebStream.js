// WebStream's externs in a simulation build (geng-lang m4-simulation.md §SM17).
//
// A web stream answers in promise callbacks. Under `geng simulate` the runner
// fires the engine's events itself, so a promise's callback would run outside
// any event, and its order outside the search. The streams here are the
// engine's own instead: a readable is a queue, a writable is a queue in front
// of a sink, and a transformation joins one to the other, with back-pressure
// by capacity as a web stream's high-water marks give it. Every answer to the
// program is an event, so reads, writes and pipes under way at once interleave
// as the engine chooses.
//
// They keep a web stream's shape where the real extern file reads it: a
// transformation has `readable` and `writable`, which the pure `readableOf`
// and `writableOf` read, and a stream has `locked`. node's simulations build
// their streams from `_GengSim.streams` (§SM17).

function cancellationErrorString(err) {
  if (err instanceof Error) {
    return err.toString();
  }
  if (typeof err === "string") {
    return err;
  }
  return "Unknown error";
}

function toDataView(value) {
  if (value instanceof Uint8Array) {
    return new DataView(value.buffer, value.byteOffset, value.byteLength);
  }
  return value;
}

function toUint8Array(value) {
  if (value instanceof DataView) {
    return new Uint8Array(value.buffer, value.byteOffset, value.byteLength);
  }
  return value;
}

// node's TypeError for a stream in the wrong state, which prints with its code.
function simInvalidState(message) {
  var error = new TypeError(message);
  error.code = "ERR_INVALID_STATE";
  error.toString = function () {
    return "TypeError [ERR_INVALID_STATE]: " + message;
  };
  return error;
}

function simLater(label, f) {
  return _GengSim.at(0, f, label);
}

// A READABLE: what a source pushes, queued until it is taken. `reader` is the
// one read waiting on an empty queue. `capacity` is its high-water mark: it is
// full when that many chunks wait and nobody is reading, and its source then
// waits for `onSpace`.
function SimReadable(capacity) {
  this.queue = [];
  this.state = "open";
  this.reason = undefined;
  this.locked = false;
  this.reader = null;
  this.capacity = capacity;
  this.onSpace = null;
  this.onCancel = null;
}

SimReadable.prototype.full = function () {
  return this.reader === null && this.queue.length >= this.capacity;
};

SimReadable.prototype.push = function (chunk) {
  if (this.state !== "open") return;
  if (this.reader !== null) {
    var reader = this.reader;
    this.reader = null;
    reader.chunk(chunk);
  } else {
    this.queue.push(chunk);
  }
};

SimReadable.prototype.close = function () {
  if (this.state !== "open") return;
  this.state = "closed";
  if (this.reader !== null) {
    var reader = this.reader;
    this.reader = null;
    reader.done();
  }
};

SimReadable.prototype.error = function (reason) {
  if (this.state !== "open") return;
  this.state = "errored";
  this.reason = reason;
  this.queue = [];
  if (this.reader !== null) {
    var reader = this.reader;
    this.reader = null;
    reader.fail(reason);
  }
};

// One read: `reader` is { chunk, done, fail }, one of which is called, at once
// or when the source gives it something.
SimReadable.prototype.take = function (reader) {
  if (this.queue.length > 0) {
    reader.chunk(this.queue.shift());
  } else if (this.state === "closed") {
    reader.done();
    return;
  } else if (this.state === "errored") {
    reader.fail(this.reason);
    return;
  } else {
    this.reader = reader;
  }
  if (this.onSpace !== null) this.onSpace();
};

// A cancel: what waits is dropped, later reads find it closed, and the source
// is told.
SimReadable.prototype.cancel = function (reason) {
  this.queue = [];
  if (this.state === "open") this.state = "closed";
  if (this.onCancel !== null) this.onCancel(reason);
};

// A WRITABLE: writes queue in front of a sink, which takes one at a time:
// `sink.write(chunk, ok, fail)`, `sink.close(ok, fail)`, `sink.abort(reason)`.
// It is ready for a write while fewer than `capacity` wait, the one the sink
// has among them.
function SimWritable(capacity, sink) {
  this.queue = [];
  this.state = "open";
  this.reason = undefined;
  this.locked = false;
  this.capacity = capacity;
  this.sink = sink;
  this.busy = false;
  this.readyWaiters = [];
  this.closing = null;
}

SimWritable.prototype.ready = function (ok, fail) {
  if (this.state === "errored") {
    fail(this.reason);
  } else if (this.state !== "open" || this.queue.length < this.capacity) {
    ok();
  } else {
    this.readyWaiters.push({ ok: ok, fail: fail });
  }
};

SimWritable.prototype.write = function (chunk, ok, fail) {
  if (this.state === "errored") {
    fail(this.reason);
    return;
  }
  if (this.state !== "open") {
    fail(simInvalidState("Invalid state: WritableStream is closed"));
    return;
  }
  this.queue.push({ chunk: chunk, ok: ok, fail: fail });
  this.pump();
};

SimWritable.prototype.pump = function () {
  var self = this;
  if (self.busy || self.state === "errored") return;
  if (self.queue.length === 0) {
    if (self.closing !== null) {
      var closing = self.closing;
      self.closing = null;
      self.busy = true;
      self.sink.close(
        function () {
          self.busy = false;
          if (self.state === "errored") return closing.fail(self.reason);
          self.state = "closed";
          closing.ok();
        },
        function (reason) {
          self.busy = false;
          self.error(reason);
          closing.fail(reason);
        },
      );
    }
    return;
  }
  self.busy = true;
  var item = self.queue[0];
  self.sink.write(
    item.chunk,
    function () {
      self.busy = false;
      self.queue.shift();
      item.ok();
      var waiters = self.readyWaiters;
      self.readyWaiters = [];
      waiters.forEach(function (w) {
        self.ready(w.ok, w.fail);
      });
      self.pump();
    },
    function (reason) {
      self.busy = false;
      self.error(reason);
    },
  );
};

// A close of a stream that has failed is refused as one of a closed stream is,
// not with the failure's reason: a write gets that.
SimWritable.prototype.close = function (ok, fail) {
  if (this.state !== "open") {
    fail(simInvalidState("Invalid state: WritableStream is closed"));
    return;
  }
  this.state = "closing";
  this.closing = { ok: ok, fail: fail };
  this.pump();
};

// The stream fails: every write waiting fails with the reason, as does a close
// asked for and anything waiting to be ready.
SimWritable.prototype.error = function (reason) {
  if (this.state === "errored" || this.state === "closed") return;
  this.state = "errored";
  this.reason = reason;
  var queue = this.queue;
  this.queue = [];
  queue.forEach(function (item) {
    item.fail(reason);
  });
  if (this.closing !== null) {
    var closing = this.closing;
    this.closing = null;
    closing.fail(reason);
  }
  var waiters = this.readyWaiters;
  this.readyWaiters = [];
  waiters.forEach(function (w) {
    w.fail(reason);
  });
};

SimWritable.prototype.abort = function (reason) {
  var wasOpen = this.state === "open" || this.state === "closing";
  this.error(reason);
  if (wasOpen) this.sink.abort(reason);
};

// A TRANSFORMATION: `transformer.transform(chunk, controller)` and, when the
// writable closes, `transformer.flush(controller)`. The controller enqueues on
// the readable, errors both sides, or terminates: the readable closes, the write
// that terminated it succeeds, and the writable fails after it, as node's does.
// A chunk waits to be transformed while the readable is full.
function SimTransform(readCapacity, writeCapacity, transformer) {
  var readable = new SimReadable(readCapacity);
  var writable;
  var blocked = null;
  var terminated = false;
  readable.onSpace = function () {
    if (blocked !== null && !readable.full()) {
      var go = blocked;
      blocked = null;
      go();
    }
  };
  var controller = {
    enqueue: function (chunk) {
      readable.push(chunk);
    },
    error: function (reason) {
      readable.error(reason);
      writable.error(reason);
    },
    terminate: function () {
      terminated = true;
      readable.close();
    },
  };
  writable = new SimWritable(writeCapacity, {
    write: function (chunk, ok, fail) {
      var go = function () {
        transformer.transform(chunk, controller);
        if (writable.state === "errored") {
          fail(writable.reason);
        } else {
          ok();
          if (terminated) writable.error(simInvalidState("Invalid state: TransformStream has been terminated"));
        }
      };
      if (readable.full()) blocked = go;
      else go();
    },
    close: function (ok, fail) {
      if (transformer.flush) transformer.flush(controller);
      readable.close();
      ok();
    },
    abort: function (reason) {
      readable.error(reason);
    },
  });
  readable.onCancel = function (reason) {
    writable.error(reason);
  };
  return { readable: readable, writable: writable };
}

// A pipe: each chunk read from `from` is written to `to` once it is ready.
// When `from` closes, `to` is closed; when it fails, `to` is aborted with the
// reason; when `to` fails, `from` is cancelled. `ended` is told how it ended,
// null for well. Both stay locked.
function simPipe(from, to, ended) {
  from.locked = true;
  to.locked = true;
  var next = function () {
    from.take({
      chunk: function (chunk) {
        simLater("a pipe moves a chunk", function () {
          to.ready(
            function () {
              to.write(chunk, function () {}, function () {});
              next();
            },
            function (reason) {
              from.cancel(reason);
              ended(reason);
            },
          );
        });
      },
      done: function () {
        simLater("a pipe closes its destination", function () {
          to.close(
            function () {
              ended(null);
            },
            function (reason) {
              ended(reason);
            },
          );
        });
      },
      fail: function (reason) {
        simLater("a pipe passes on its source's failure", function () {
          to.abort(reason);
          ended(reason);
        });
      },
    });
  };
  next();
}

_GengSim.streams = {
  Readable: SimReadable,
  Writable: SimWritable,
  Transform: SimTransform,
  pipe: simPipe,
};

// EXTERNS

function read(locked, closed, cancelled, stream, succeed, fail) {
  if (stream.locked) {
    return fail(locked);
  }
  stream.locked = true;
  var answer = function (label, f) {
    simLater(label, function () {
      stream.locked = false;
      f();
    });
  };
  stream.take({
    chunk: function (value) {
      answer("WebStream.read gives a chunk", function () {
        succeed(toDataView(value));
      });
    },
    done: function () {
      answer("WebStream.read finds it closed", function () {
        fail(closed);
      });
    },
    fail: function (reason) {
      answer("WebStream.read finds it failed", function () {
        fail(cancelled(cancellationErrorString(reason)));
      });
    },
  });
}

// The lock is held until the stream is ready for the write, as a writer is
// released once it has issued the write; when the stream fails before then,
// it is never released, as a writer whose `ready` rejects is not.
function write(locked, cancelled, value, stream, succeed, fail) {
  if (stream.locked) {
    return fail(locked);
  }
  value = toUint8Array(value);
  stream.locked = true;
  stream.ready(
    function () {
      simLater("WebStream.write is issued", function () {
        stream.locked = false;
        stream.write(
          value,
          function () {
            simLater("WebStream.write is taken", function () {
              succeed(stream);
            });
          },
          function (reason) {
            simLater("WebStream.write fails", function () {
              fail(cancelled(cancellationErrorString(reason)));
            });
          },
        );
      });
    },
    function (reason) {
      simLater("WebStream.write fails", function () {
        fail(cancelled(cancellationErrorString(reason)));
      });
    },
  );
}

// As the real one: when the stream fails before it is ready, the task never
// ends.
function enqueue(locked, value, stream, succeed, fail) {
  if (stream.locked) {
    return fail(locked);
  }
  value = toUint8Array(value);
  stream.locked = true;
  stream.ready(
    function () {
      simLater("WebStream.enqueue is issued", function () {
        stream.locked = false;
        stream.write(value, function () {}, function () {});
        succeed(stream);
      });
    },
    function () {},
  );
}

function cancelReadable(locked, reason, stream, succeed, fail) {
  if (stream.locked) {
    return fail(locked);
  }
  stream.cancel(reason);
  simLater("WebStream.cancelReadable completes", function () {
    succeed();
  });
}

function cancelWritable(locked, reason, stream, succeed, fail) {
  if (stream.locked) {
    return fail(locked);
  }
  stream.abort(reason);
  simLater("WebStream.cancelWritable completes", function () {
    succeed();
  });
}

function closeWritable(locked, cancelled, stream, succeed, fail) {
  if (stream.locked) {
    return fail(locked);
  }
  stream.locked = true;
  stream.close(
    function () {
      simLater("WebStream.closeWritable completes", function () {
        stream.locked = false;
        succeed();
      });
    },
    function (reason) {
      simLater("WebStream.closeWritable fails", function () {
        stream.locked = false;
        fail(cancelled(cancellationErrorString(reason)));
      });
    },
  );
}

function pipeThrough(locked, transformer, readable, succeed, fail) {
  if (readable.locked || transformer.writable.locked) {
    return fail(locked);
  }
  simPipe(readable, transformer.writable, function () {});
  succeed(transformer.readable);
}

function pipeTo(locked, cancelled, writable, readable, succeed, fail) {
  if (readable.locked || writable.locked) {
    return fail(locked);
  }
  simPipe(readable, writable, function (reason) {
    simLater(reason === null ? "WebStream.pipeTo completes" : "WebStream.pipeTo fails", function () {
      if (reason === null) succeed();
      else fail(cancelled(cancellationErrorString(reason)));
    });
  });
}

function identityTransformation(readCapacity, writeCapacity, succeed, fail) {
  succeed(
    SimTransform(readCapacity, writeCapacity, {
      transform: function (chunk, controller) {
        controller.enqueue(chunk);
      },
    }),
  );
}

// `step` answers a record the implementation cannot read, so it is read through
// the four functions after it.
function customTransformation(
  step,
  ctorOf,
  stateOf,
  sendOf,
  cancelReasonOf,
  initState,
  readCapacity,
  writeCapacity,
  succeed,
  fail,
) {
  var state = initState;
  succeed(
    SimTransform(readCapacity, writeCapacity, {
      transform: function (chunk, controller) {
        var action = step(state, toDataView(chunk));
        switch (ctorOf(action)) {
          case "UpdateState":
            state = stateOf(action);
            break;
          case "Send":
            state = stateOf(action);
            for (let value of sendOf(action)) {
              controller.enqueue(toUint8Array(value));
            }
            break;
          case "Close":
            for (let value of sendOf(action)) {
              controller.enqueue(toUint8Array(value));
            }
            controller.terminate();
            break;
          case "Cancel":
            controller.error(cancelReasonOf(action));
            break;
        }
      },
    }),
  );
}

// TextEncoderStream: a high surrogate at the end of a chunk waits for the next
// one, and an empty chunk sends nothing.
function textEncoder(succeed, fail) {
  var encoder = new TextEncoder();
  var pending = "";
  succeed(
    SimTransform(0, 1, {
      transform: function (chunk, controller) {
        var text = pending + String(chunk);
        pending = "";
        var last = text.charCodeAt(text.length - 1);
        if (last >= 0xd800 && last <= 0xdbff) {
          pending = text.slice(-1);
          text = text.slice(0, -1);
        }
        if (text.length > 0) controller.enqueue(encoder.encode(text));
      },
      flush: function (controller) {
        if (pending.length > 0) controller.enqueue(encoder.encode(pending));
      },
    }),
  );
}

function textDecoder(succeed, fail) {
  var decoder = new TextDecoder();
  succeed(
    SimTransform(0, 1, {
      transform: function (chunk, controller) {
        var text = decoder.decode(toUint8Array(chunk), { stream: true });
        if (text.length > 0) controller.enqueue(text);
      },
      flush: function (controller) {
        var text = decoder.decode();
        if (text.length > 0) controller.enqueue(text);
      },
    }),
  );
}

// Compression keeps what it is given and sends it all, compressed or not, when
// the writable closes: node's zlib, synchronously, as one chunk. A real
// CompressionStream may send it in more, at other times; read to the end, the
// bytes are the same.
function simZlib(algo, compress) {
  var zlib = require("node:zlib");
  var table = compress
    ? { gzip: zlib.gzipSync, deflate: zlib.deflateSync, "deflate-raw": zlib.deflateRawSync }
    : { gzip: zlib.gunzipSync, deflate: zlib.inflateSync, "deflate-raw": zlib.inflateRawSync };
  var run = table[algo];
  var chunks = [];
  return SimTransform(0, 1, {
    transform: function (chunk) {
      chunks.push(Buffer.from(toUint8Array(chunk)));
    },
    flush: function (controller) {
      var out = run(Buffer.concat(chunks));
      controller.enqueue(new Uint8Array(out.buffer, out.byteOffset, out.byteLength));
    },
  });
}

function compressor(algo, succeed, fail) {
  succeed(simZlib(algo, true));
}

function decompressor(algo, succeed, fail) {
  succeed(simZlib(algo, false));
}
