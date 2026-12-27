// The Geng backends on a stack of their own (geng-lang m3-sweep.md D645).
//
// The C and BEAM backends are Geng in this bundle, and they recurse once for
// each level of the Core they read, lower and print: node's default stack,
// about 1 MB, held a Core term about 1,000 deep (§SW30 item 1). Node takes no
// larger stack for its main thread without a flag and an operating-system stack
// to match, but a worker thread's is what `resourceLimits.stackSizeMb` asks for.
// So the backend runs in a worker started on this same file, which `main` sees
// as a request (`request`) and answers once (`answer`); the command line, its
// terminal and its reports stay on the main thread. `geng fmt` formats its
// files on one too, for the same reason (geng-lang m3-closeout.md D786).

var worker_threads = require("node:worker_threads");
var os = require("node:os");

// The worker's heap is three quarters of the memory the process may use: the
// machine's, or its control group's limit when that is less. Since the cut
// the Core passes run here (geng-lang m4-self-host.md §SH25, Dnene194), and
// they hold the whole program's Core, which the compiler binary held with no
// limit but the machine's: V8's default, about 4 GiB on a 64-bit machine, ran
// `type-depth` at 4,096 out of heap where the binary had built it. A limit of
// the machine's whole memory let the heap grow lazily past a control group's
// cap (`records` at 4,000: 4.27 GB resident under a 4G cap, 3.17 GB with
// V8's default); the quarter left is the main thread's heap and the process's
// own.
function heapMb() {
  var total = os.totalmem();
  var limit = typeof process.constrainedMemory === "function" ? process.constrainedMemory() : 0;
  var usable = limit > 0 && limit < total ? limit : total;
  return Math.floor((usable * 3) / 4 / (1024 * 1024));
}

// The request this thread was started with, or "" on the main thread.
function request(succeed, fail) {
  var data = worker_threads.workerData;
  succeed(
    !worker_threads.isMainThread && data && typeof data.gengBackend === "string"
      ? data.gengBackend
      : "",
  );
}

// The answer, to the thread that started this one.
function answer(text, succeed, fail) {
  worker_threads.parentPort.postMessage({ answer: text });
  succeed({});
}

// Something said before the answer: the same port, so it arrives before it.
function tell(text, succeed, fail) {
  worker_threads.parentPort.postMessage({ told: text });
  succeed({});
}

// A worker on this file with a stack of `stackMb` MiB, handed `text`; the task
// succeeds with its answer, and fails with why when it ends without one: a
// crash, which it has written on standard error, or a worker node could not
// start. What it says before that is emitted into `said`.
function run(stackMb, text, said, succeed, fail) {
  var worker;
  try {
    worker = new worker_threads.Worker(module.filename, {
      workerData: { gengBackend: text },
      resourceLimits: { stackSizeMb: stackMb, maxOldGenerationSizeMb: heapMb() },
    });
  } catch (e) {
    fail(String((e && e.message) || e));
    return;
  }
  var done = false;
  worker.on("message", function (message) {
    if (done) return;
    if (message.told !== undefined) {
      said.emit(message.told);
      return;
    }
    done = true;
    succeed(String(message.answer));
  });
  worker.on("error", function (e) {
    if (!done) {
      done = true;
      fail(String((e && e.message) || e));
    }
  });
  worker.on("exit", function (code) {
    if (!done) {
      done = true;
      fail("it ended with status " + code + " and no answer");
    }
  });
  return function () {
    if (!done) {
      done = true;
      worker.terminate();
    }
  };
}

// In a real build a worker serves each request (geng-lang m4-simulation.md
// §SM23): nothing is served on this thread.
function inProcess(requests, make, succeed, fail) {
  succeed(false);
}

function servedAnswer(id, text, succeed, fail) {
  succeed({});
}

function servedTell(id, text, succeed, fail) {
  succeed({});
}
