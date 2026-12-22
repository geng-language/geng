// Terminal's externs (m1b-extern.md §H8 step 5; the resize listener,
// m1b-source.md §SO15).

var process = require("node:process");
var fs = require("node:fs");

// The kernel put `undefined` into `isTTY : Bool` when stdout was not a
// terminal, from `&&`, and into `columns` and `rows : Int`. A wrapper checks
// those types now, so the values are made what the types say.
function init(build, succeed, fail) {
  succeed(
    build(
      Boolean(process.stdout.isTTY && process.stdin.isTTY),
      process.stdout.getColorDepth ? process.stdout.getColorDepth() : 0,
      process.stdout.columns ?? 0,
      process.stdout.rows ?? 0,
    ),
  );
}

function setStdInRawMode(toggle, succeed, fail) {
  process.stdin.setRawMode(toggle);
  if (toggle && !raw) handleEndings();
  if (!toggle && raw) unhandleEndings();
  raw = toggle;
  succeed();
}

// THE RESTORE (geng-lang m4-terminal.md §TU13, §TU15, Dgmk116)
//
// The bytes the program last set are written to standard output however it
// ends: at `process.exit`, which `main`'s end, `exitWithCode` and a crash all
// come to, from an "exit" listener; and while stdin is raw, at `SIGTERM`,
// `SIGHUP`, `SIGINT` and `SIGQUIT` the program does not listen for, from a
// listener of this file's own that writes them, puts stdin back and sends
// the signal again with no listener left, so that it ends the program as it
// would have. libuv puts the terminal's modes back at an exit by itself; the
// signals' listener does it with `setRawMode(false)`. Unlike `os`'s, these
// cannot leave a signal the process was started with ignored as it was:
// node gives every signal but SIGPIPE and SIGXFSZ its default as it starts
// (measured, §TU15), so the program never sees the ignore. `SIGTSTP` while raw and unlistened puts
// the terminal back, stops the process, and makes stdin raw again once it is
// continued, as `suspend` does.

var raw = false;
var restoreBytes = null;
var exitRegistered = false;
var ENDING = ["SIGTERM", "SIGHUP", "SIGINT", "SIGQUIT"];
var handlers = null;

function writeRestore() {
  if (restoreBytes === null || restoreBytes.length === 0) return;
  try {
    fs.writeSync(1, restoreBytes);
  } catch (e) {
    // a closed or full standard output: nothing more can be done
  }
}

function registerExit() {
  if (exitRegistered) return;
  exitRegistered = true;
  process.on("exit", writeRestore);
}

function ending(signal) {
  return function () {
    // the program's own listener has it
    if (process.listenerCount(signal) > 1) return;
    writeRestore();
    process.stdin.setRawMode(false);
    raw = false;
    unhandleEndings();
    process.kill(process.pid, signal);
  };
}

function stopping() {
  if (process.listenerCount("SIGTSTP") > 1) return;
  suspendNow();
}

function handleEndings() {
  handlers = [];
  ENDING.forEach(function (signal) {
    var listener = ending(signal);
    process.on(signal, listener);
    handlers.push({ signal: signal, listener: listener });
  });
  process.on("SIGTSTP", stopping);
  handlers.push({ signal: "SIGTSTP", listener: stopping });
  registerExit();
}

function unhandleEndings() {
  if (handlers === null) return;
  handlers.forEach(function (h) {
    process.off(h.signal, h.listener);
  });
  handlers = null;
}

// Stopped by `SIGSTOP`, which a process sent itself takes before `kill`
// returns, so this goes on only once it is continued.
function suspendNow() {
  writeRestore();
  var wasRaw = raw;
  if (wasRaw) process.stdin.setRawMode(false);
  process.kill(process.pid, "SIGSTOP");
  if (wasRaw) process.stdin.setRawMode(true);
}

function setRestoreBytes(bytes, succeed, fail) {
  restoreBytes = Buffer.from(new Uint8Array(bytes.buffer, bytes.byteOffset, bytes.byteLength));
  registerExit();
  succeed();
}

function suspend(succeed, fail) {
  suspendNow();
  succeed();
}

function setProcessTitle(title, succeed, fail) {
  process.title = title;
  succeed();
}

// LISTENING

// Each resize emits the new size into the caller's source (D71), built by the
// Geng function it is handed. Removing it pauses stdout, as the kernel's did.
function onResize(events, build, succeed, fail) {
  var listener = function () {
    events.emit(build(process.stdout.columns ?? 0, process.stdout.rows ?? 0));
  };
  process.stdout.on("resize", listener);
  succeed(listener);
}

function removeListener(listener, succeed, fail) {
  process.stdout.off("resize", listener);
  process.stdout.pause();
  succeed();
}
