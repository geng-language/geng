(function(scope){
'use strict';
if (typeof String.prototype.isWellFormed !== 'function') throw new Error('This program was built with Geng and needs Node.js 20.12 or later, or Chrome 111, Firefox 119, Safari 16.4 or later. This JavaScript runtime is older: it has no String.prototype.isWellFormed.');


/* @__NO_SIDE_EFFECTS__ */
function F2(fun) {
  var wrapper = function(a) { return function(b) { return fun(a,b); }; };
  wrapper.a2 = fun;
  return wrapper;
}
/* @__NO_SIDE_EFFECTS__ */
function F3(fun) {
  var wrapper = function(a) {
    return function(b) { return function(c) { return fun(a, b, c); }; };
  };
  wrapper.a3 = fun;
  return wrapper;
}
/* @__NO_SIDE_EFFECTS__ */
function F4(fun) {
  var wrapper = function(a) { return function(b) { return function(c) {
    return function(d) { return fun(a, b, c, d); }; }; };
  };
  wrapper.a4 = fun;
  return wrapper;
}
/* @__NO_SIDE_EFFECTS__ */
function F5(fun) {
  var wrapper = function(a) { return function(b) { return function(c) {
    return function(d) { return function(e) { return fun(a, b, c, d, e); }; }; }; };
  };
  wrapper.a5 = fun;
  return wrapper;
}
/* @__NO_SIDE_EFFECTS__ */
function F6(fun) {
  var wrapper = function(a) { return function(b) { return function(c) {
    return function(d) { return function(e) { return function(f) {
    return fun(a, b, c, d, e, f); }; }; }; }; };
  };
  wrapper.a6 = fun;
  return wrapper;
}
/* @__NO_SIDE_EFFECTS__ */
function F7(fun) {
  var wrapper = function(a) { return function(b) { return function(c) {
    return function(d) { return function(e) { return function(f) {
    return function(g) { return fun(a, b, c, d, e, f, g); }; }; }; }; }; };
  };
  wrapper.a7 = fun;
  return wrapper;
}
/* @__NO_SIDE_EFFECTS__ */
function F8(fun) {
  var wrapper = function(a) { return function(b) { return function(c) {
    return function(d) { return function(e) { return function(f) {
    return function(g) { return function(h) {
    return fun(a, b, c, d, e, f, g, h); }; }; }; }; }; }; };
  };
  wrapper.a8 = fun;
  return wrapper;
}
/* @__NO_SIDE_EFFECTS__ */
function F9(fun) {
  var wrapper = function(a) { return function(b) { return function(c) {
    return function(d) { return function(e) { return function(f) {
    return function(g) { return function(h) { return function(i) {
    return fun(a, b, c, d, e, f, g, h, i); }; }; }; }; }; }; }; };
  };
  wrapper.a9 = fun;
  return wrapper;
}

/* @__NO_SIDE_EFFECTS__ */
function A2(fun, a, b) {
  return fun.a2 ? fun.a2(a, b) : fun(a)(b);
}
/* @__NO_SIDE_EFFECTS__ */
function A3(fun, a, b, c) {
  return fun.a3 ? fun.a3(a, b, c) : fun(a)(b)(c);
}
/* @__NO_SIDE_EFFECTS__ */
function A4(fun, a, b, c, d) {
  return fun.a4 ? fun.a4(a, b, c, d) : fun(a)(b)(c)(d);
}
/* @__NO_SIDE_EFFECTS__ */
function A5(fun, a, b, c, d, e) {
  return fun.a5 ? fun.a5(a, b, c, d, e) : fun(a)(b)(c)(d)(e);
}
/* @__NO_SIDE_EFFECTS__ */
function A6(fun, a, b, c, d, e, f) {
  return fun.a6 ? fun.a6(a, b, c, d, e, f) : fun(a)(b)(c)(d)(e)(f);
}
/* @__NO_SIDE_EFFECTS__ */
function A7(fun, a, b, c, d, e, f, g) {
  return fun.a7 ? fun.a7(a, b, c, d, e, f, g) : fun(a)(b)(c)(d)(e)(f)(g);
}
/* @__NO_SIDE_EFFECTS__ */
function A8(fun, a, b, c, d, e, f, g, h) {
  return fun.a8 ? fun.a8(a, b, c, d, e, f, g, h) : fun(a)(b)(c)(d)(e)(f)(g)(h);
}
/* @__NO_SIDE_EFFECTS__ */
function A9(fun, a, b, c, d, e, f, g, h, i) {
  return fun.a9 ? fun.a9(a, b, c, d, e, f, g, h, i) : fun(a)(b)(c)(d)(e)(f)(g)(h)(i);
}

var $core$$Basics$JustOneMore = function (a) {
	return { $: 'JustOneMore', a: a };
};
var $core$$Inspect$Proxy = { $: 'Proxy' };
var $core$$Maybe$Just = function (a) {
	return { $: 'Just', a: a };
};
var $core$$Maybe$Nothing = { $: 'Nothing' };
var $core$$String$Offset = function (a) {
	return { $: 'Offset', a: a };
};

// TASKS
//
// A task is a tree of nodes, and `$` is the kind of node:
//
//   0 SUCCEED   { value }
//   1 FAIL      { value }
//   2 BINDING   { callback }               a wait, begun by calling callback
//   3 AND_THEN  { callback, task }
//   4 ON_ERROR  { callback, task }
//   5 BRACKET   { release, use, task }     `task` acquires
//   7 CONTEXT   {}                         the process's context (D449)
//   8 WITH      { context, task }          `task`, under `context`
//
// A process's stack holds frames of kind 0 and 1, which continue a success or a
// failure, 5 ACQUIRING { release, use }, whose task is acquiring what they take,
// 6 RELEASE { release }, 7 RESTORE { context }, which puts back the context a
// WITH replaced when its task ends either way, and 9 RELEASING { outcome,
// context }, whose release handler is running and which goes on with `outcome`. The tags are numbers because the REPL's
// printer showed any object whose `$` was a number as `<internals>`; D410
// deleted the REPL, and nothing reads the tags but the scheduler.

function _TaskPrim_succeed(value) {
  return {
    $: 0,
    value: value,
  };
}

function _TaskPrim_fail(error) {
  return {
    $: 1,
    value: error,
  };
}

// A binding node holds only what to run. The wait it starts, and the function
// that cancels that wait, belong to the process that runs it (D286), because a
// node is a value: an extern with no arguments is one node for the whole
// program, and two processes may be waiting on it at once.
function _TaskPrim_binding(callback) {
  return {
    $: 2,
    callback: callback,
  };
}

// D449 (geng-lang m2-beam-toptier.md §TT21). A process's context is an array
// of `{ key, value }` strings; a process starts with its spawner's, which is
// the process being stepped when it is made, and the empty array otherwise.
var _TaskPrim_context = { $: 7 };

function _TaskPrim_withContext(context, task) {
  return {
    $: 8,
    context: context,
    task: task,
  };
}

function _TaskPrim_andThen(callback, task) {
  return {
    $: 3,
    callback: callback,
    task: task,
  };
}

function _TaskPrim_onError(callback, task) {
  return {
    $: 4,
    callback: callback,
    task: task,
  };
}

// `bracket` cannot be written on `andThen` and `onError`, because those two
// only see a task that finished. A cancelled task does not finish: `rawKill`
// below drops the process's stack, and with it every release handler a library
// implementation would have parked there. So the release handler is a third
// kind of stack frame, which the interpreter answers to on success, on failure
// and on cancellation alike.
//
// The frame is there from before the acquisition, as ACQUIRING, because a kill
// can come when the acquisition has been answered and the process has not run
// since: `rawKill` has to find what to release then as well (Dnene251).
function _TaskPrim_bracket(acquire, release, use) {
  return {
    $: 5,
    release: release,
    use: use,
    task: acquire,
  };
}

// CANCELLATION IS SOMETHING TO WAIT FOR
//
// Cancelling a task is not instantaneous: what it leaves to do is the release
// handlers of every `bracket` it interrupted. So `rawKill` hands back a task —
// null if there is nothing left — and each of its callers waits for it rather
// than merely starting it. That is what lets `concurrent` keep the promise
// `portable-core.md` P2 makes for it, and what orders an outer release handler
// after the inner ones when both are cancelled at once.
//
// A release handler that has begun runs to its end, and is waited for as one the
// kill itself runs is (Dnene252): the process goes on until its RELEASING frame
// is reached.
//
// The steps are thunks, because a release handler builds its task when it runs.

function _TaskPrim_inOrder(steps) {
  if (steps.length === 0) {
    return null;
  }

  var chain = steps[0]();
  for (var i = 1; i < steps.length; i++) {
    chain = _TaskPrim_andThen(_TaskPrim_thenRun(steps[i]), chain);
  }

  return chain;
}

function _TaskPrim_thenRun(step) {
  return function (_) {
    return step();
  };
}

function _TaskPrim_always(task) {
  return function () {
    return task;
  };
}

// A scope with a fixed child set. `concurrent` and `race` are both one, and
// they differ in a single question: what a child *succeeding* means. Failure is
// the same for both — §N9.3's first failure cancels the siblings and fails the
// scope — and so is everything below it, which is why this is one function.
//
// `makeAnswer` is called once per run, not once per task value: a `Task` is a
// value and may be run twice, so the counting a `concurrent` does cannot live
// out here.
//
// `isRace` makes each child able to commit the scope (Dnene122, geng-lang
// releasing.md §RL19): a child that steps a reader's own answer has taken
// something, and its siblings are cancelled then, so that none is killed
// later holding what it took. What their cancellations leave to do, release
// handlers, waits for the settle, which is when it ran before.
function _TaskPrim_scope(tasks, makeAnswer, isRace) {
  return _TaskPrim_binding(function (callback) {
    const answer = makeAnswer();
    let procs;
    // An outcome has been chosen; and, separately, nobody is listening for one
    // any more because this task was itself cancelled.
    let settled = false;
    let abandoned = false;
    // A child has taken something, and its siblings are cancelled; `left`
    // is what their cancellations left to do.
    let committed = false;
    let left = [];

    // Cancel every task and hand back what those cancellations have left to
    // do. Killing a process that already finished takes nothing and returns
    // nothing, so this is also how the successful siblings are disposed of.
    function cancelAll() {
      const steps = left;
      left = [];
      for (let i = 0; i < procs.length; i++) {
        const pending = _TaskPrim_rawKill(procs[i]);
        if (pending) {
          steps.push(_TaskPrim_always(pending));
        }
      }
      return _TaskPrim_inOrder(steps);
    }

    function commit(winner) {
      if (committed || settled || abandoned) {
        return;
      }
      committed = true;
      for (let i = 0; i < procs.length; i++) {
        if (procs[i] !== winner) {
          const pending = _TaskPrim_rawKill(procs[i]);
          if (pending) {
            left.push(_TaskPrim_always(pending));
          }
        }
      }
    }

    // The first failure cancels the siblings — and this task does not answer
    // until they are finished, release handlers included. `concurrent` is
    // specified as a scope with a fixed child set (`portable-core.md` P2), and
    // a scope does not complete before its children do
    // (`concurrency-native.md` §N9.3).
    function settle(outcome) {
      if (settled || abandoned) {
        return;
      }
      settled = true;

      const pending = cancelAll();
      if (!pending) {
        callback(outcome);
        return;
      }

      _TaskPrim_rawSpawn(
        _TaskPrim_andThen(function (_) {
            if (!abandoned) {
              callback(outcome);
            } else if (outcome.giveBack) {
              // Nobody takes the answer, so what it carries goes back.
              outcome.giveBack();
            }
            return _TaskPrim_succeed({});
          },
          pending
        )
      );
    }

    procs = tasks.map((task, i) => {
      function onSuccess(res) {
        // What the child holds of a reader's answer it did only pure work
        // after, which a race's answer carries on (Dnene122).
        const held = _TaskPrim_current.held;
        _TaskPrim_current.held = null;
        // Null means "not yet": a `concurrent` still waiting on a sibling.
        const outcome = answer(i, res, held);
        if (outcome) {
          settle(outcome);
        }
      }
      function onError(e) {
        settle(_TaskPrim_fail(e));
      }
      const success = _TaskPrim_andThen(onSuccess, task);
      const handled = _TaskPrim_onError(onError, success);
      const proc = _TaskPrim_rawSpawn(handled);
      if (isRace) {
        proc.commit = commit;
      }
      return proc;
    });

    // Cancelled from outside: no answer is owed any more, but the children
    // still have to be finished with, and whoever did the killing waits.
    return function () {
      abandoned = true;
      return cancelAll();
    };
  });
}

function _TaskPrim_concurrent(tasks) {
  tasks = _Arr_flat(tasks);
  if (tasks.length === 0) return _TaskPrim_succeed([]);

  return _TaskPrim_scope(tasks, function () {
    const results = new Array(tasks.length);
    let count = 0;

    return function (i, res) {
      results[i] = res;
      count++;
      return count === tasks.length ? _TaskPrim_succeed(results) : null;
    };
  });
}

// The first child to *settle* is the answer, and settling means succeeding or
// failing: the branch that wins a `race [ work, timeout ]` is the one that
// fails, so a `race` that waited for a success could never time out. The first
// task is apart from the rest, as in `Task.race` (D110), so there is always at
// least one and this always has an answer to give.
//
// Dnene122: a child that steps a reader's answer commits the race (see
// `_TaskPrim_scope`), and a child that answers with only pure work after a
// reader's answer has its give-back carried on in the race's answer, so a race
// killed before its answer is stepped hands the item back too. A carried
// answer gives back but does not commit the race around it: a commit is the
// race's directly around the read.
function _TaskPrim_race(first, rest) {
  return _TaskPrim_scope([first].concat(_Arr_flat(rest)), function () {
    return function (i, res, held) {
      var node = _TaskPrim_succeed(res);
      if (held) {
        node.giveBack = held;
        node.carried = true;
      }
      return node;
    };
  }, true);
}

// D477 (geng-lang m2-beam-toptier.md §TT46): `Task.map` is a primitive, which
// this scheduler builds as `core`'s Geng did, over `andThen` and `succeed`.
function _TaskPrim_map(callback, task) {
  return _TaskPrim_andThen(function (value) {
    return _TaskPrim_succeed(callback(value));
  }, task);
}

// D606 (geng-lang m3-sweep.md §SW15): an argument that is already settled
// needs no scope. A `succeed` on either side makes this a `map` of the other,
// run in this process, and a `fail` first is that failure, since the scope
// cancelled the second before it ran. A `fail` second keeps the scope: there
// the first runs until it waits, and what it does by then is observable.
function _TaskPrim_map2(callback, taskA, taskB) {
  if (taskA.$ === 0) {
    return _TaskPrim_map(function (resB) {
      return A2(callback, taskA.value, resB);
    }, taskB);
  }
  if (taskA.$ === 1) {
    return taskA;
  }
  if (taskB.$ === 0) {
    return _TaskPrim_map(function (resA) {
      return A2(callback, resA, taskB.value);
    }, taskA);
  }
  function combine([resA, resB]) {
    return _TaskPrim_succeed(A2(callback, resA, resB));
  }
  return _TaskPrim_andThen(combine, _TaskPrim_concurrent([taskA, taskB]));
}

// PROCESSES

var _TaskPrim_guid = 0;

// The process being stepped, whose context a process it makes inherits.
var _TaskPrim_current = null;

function _TaskPrim_rawSpawn(task) {
  var proc = {
    $: 0,
    id: _TaskPrim_guid++,
    root: task,
    stack: null,
    wait: null,
    cancel: null,
    context: _TaskPrim_current ? _TaskPrim_current.context : [],
    // The give-back of the reader's answer this process last stepped, until
    // it next waits (Dnene122), and the race it is a branch of, to commit.
    held: null,
    commit: null,
  };

  _TaskPrim_enqueue(proc);

  return proc;
}

function _TaskPrim_spawn(task) {
  return _TaskPrim_binding(function (callback) {
    callback(_TaskPrim_succeed(_TaskPrim_rawSpawn(task)));
  });
}

// MAIN

// A `main : Task Never {}` (D72; geng-lang m1b-source.md §SO12). What the
// export's `init` is: a function, as a `Program`'s is, which runs the task in a
// process of its own. The type says the task cannot fail, so the program ends in
// one of two ways, and each ends the process (D257):
//
// - `main` completes, and the status is `process.exitCode`, which is 0 unless
//   the program chose one with `Node.setExitCode`.
// - something throws, in the first slice of the task, which runs inside this
//   call, or in any later one, which runs from a host callback. Both are
//   reported the same way, the error on standard error and status 1, where
//   left to node the first would be caught by the output's `try` and exit 0
//   (compiler#385) and the second would print a source line before the error.
function _TaskPrim_runMain(task) {
  return function (args) {
    var host = typeof process !== "undefined" && process.stdout && process.stderr;
    if (host) {
      process.on("uncaughtException", _TaskPrim_mainCrashed);
      process.once("beforeExit", _TaskPrim_mainStalled);
    }
    try {
      _TaskPrim_rawSpawn(
        _TaskPrim_andThen(function (value) {
          if (host) {
            _TaskPrim_mainEnd();
          }
          return _TaskPrim_succeed(value);
        }, task),
      );
    } catch (e) {
      if (!host) {
        throw e;
      }
      _TaskPrim_mainCrashed(e);
    }
  };
}

function _TaskPrim_mainCrashed(e) {
  console.error(e);
  process.exitCode = 1;
  _TaskPrim_mainEnd();
}

// Node's event loop has emptied while `main` is still waiting, so nothing is
// left that could wake it and it can never complete. Ending with status 0 would
// say it did; this is `ffi.md` F4's rule for a source nothing can deliver to,
// on JavaScript (D263). A completed `main` never gets here, since
// `process.exit` does not emit `beforeExit`.
function _TaskPrim_mainStalled() {
  console.error(
    "main cannot complete: it is waiting for an event that nothing still running can deliver",
  );
  process.exitCode = 1;
  _TaskPrim_mainEnd();
}

// The program ends when `main` does (D72), even if a host resource it opened
// and did not close would keep node's event loop alive: nothing can be
// listening to it, since only `main` could have been. Standard output and error
// are written through first, because a write to a pipe is asynchronous on POSIX
// and `process.exit` drops what is still queued (§SO12 measured 64 KiB of 8 MiB
// arriving). `process.exit()` takes `process.exitCode`.
function _TaskPrim_mainEnd() {
  process.stdout.write("", function () {
    process.stderr.write("", function () {
      process.exit();
    });
  });
}

function _TaskPrim_kill(proc) {
  return _TaskPrim_binding(function (callback) {
    var pending = _TaskPrim_rawKill(proc);

    if (!pending) {
      callback(_TaskPrim_succeed({}));
      return;
    }

    // A release handler that kills its own process: it cannot wait for its own
    // end, so the kill takes effect when it gets there.
    if (proc === _TaskPrim_current) {
      _TaskPrim_rawSpawn(pending);
      callback(_TaskPrim_succeed({}));
      return;
    }

    // `kill` answers when the cancellation is finished rather than when it is
    // started, which is the difference between a release handler being a
    // guarantee and being a hope.
    _TaskPrim_rawSpawn(
      _TaskPrim_andThen(function (_) {
        callback(_TaskPrim_succeed({}));
        return _TaskPrim_succeed({});
      }, pending),
    );
  });
}

// Returns what this cancellation has left to do, or null if it is finished.
// The caller waits for it: `_TaskPrim_kill` and `concurrent`'s `cancelAll`
// are the two, and neither may merely start it.
function _TaskPrim_rawKill(proc) {
  var steps = [];

  // Inside a release handler, the outermost if one is inside another: the
  // process runs on to its end, wait and all, with nothing after it. What was
  // after it is done from here, from the outcome the handler was run on.
  var handler = null;
  for (var above = proc.stack; above; above = above.rest) {
    if (above.$ === 9) {
      handler = above;
    }
  }
  if (handler) {
    var below = handler.rest;
    handler.rest = null;
    steps.push(_TaskPrim_endOf(handler));
    _TaskPrim_acquired(handler.outcome, below, handler.context, steps);
    _TaskPrim_releases(below, steps);
    return _TaskPrim_inOrder(steps);
  }

  // Answered by a source and not yet stepped: the event was never read, so it
  // goes back rather than out with the process (D377). Only a `Source` answer
  // carries `giveBack`; see `_SourcePrim_answer`.
  if (proc.root && proc.root.giveBack && !proc.wait) {
    proc.root.giveBack();
  } else if (proc.root && !proc.wait) {
    _TaskPrim_acquired(proc.root, proc.stack, proc.context, steps);
  }

  // A process that is waiting stops waiting here, whether or not the wait can
  // be cancelled: clearing `wait` is what makes the operation's callback do
  // nothing when it comes, and most operations have no cancel function.
  if (proc.wait) {
    var cancel = proc.cancel;
    proc.wait = null;
    proc.cancel = null;
    // A cancel function returns nothing, or the task its *own* cancellation
    // has left to do. `concurrent`'s scope is the only one that returns
    // anything. It is sequenced first, so an inner scope is finished with
    // before this process's own handlers run: innermost-first holds across a
    // `concurrent` as well as within one.
    var pending = typeof cancel === "function" ? cancel() : null;
    if (pending) {
      steps.push(_TaskPrim_always(pending));
    }
  }

  // Everything the process was going to do next is abandoned — except its
  // release handlers, which are exactly what cancellation must still run. They
  // live in the process's own state rather than in the interpreter's call
  // stack, which is what makes reaching them here possible at all, and the
  // frames are already in innermost-first order. Each is taken as it is found,
  // so that killing an already-killed process releases nothing twice.
  _TaskPrim_releases(proc.stack, steps);

  // `root` is the only field a kill may clear. `rawKill` is reachable from
  // inside a callback that `_TaskPrim_step` is part-way through running — a
  // task of a `concurrent` fails, and the failure handler kills its siblings
  // and itself — and that callback's caller still reads `stack` afterwards.
  proc.root = null;

  return _TaskPrim_inOrder(steps);
}

function _TaskPrim_releases(stack, steps) {
  for (var frame = stack; frame; frame = frame.rest) {
    if (frame.$ === 6 && frame.release) {
      steps.push(frame.release);
      frame.release = null;
    }
  }
}

// A task that ends when the release handler of a RELEASING frame has.
function _TaskPrim_endOf(handler) {
  return _TaskPrim_always(
    _TaskPrim_binding(function (callback) {
      if (handler.ended) {
        callback(_TaskPrim_succeed({}));
      } else {
        handler.waiting.push(callback);
      }
    }),
  );
}

// Dnene251 (geng-lang m1b-bracket.md §E19). A process answered and not stepped
// since may have acquired what a `bracket` is to release. If it is acquiring,
// this runs what is pure between the answer and the resource, and adds the
// resource's release to the steps. A wait is not begun: what needs one had not
// acquired. The release handlers it passes are innermost, so they go first.
function _TaskPrim_acquired(root, stack, context, steps) {
  var acquiring = 0;
  for (var above = stack; above; above = above.rest) {
    acquiring += above.$ === 5 ? 1 : 0;
  }

  while (acquiring > 0) {
    var tag = root.$;
    if (tag === 0 || tag === 1) {
      var frame = stack;
      stack = frame.rest;
      if (frame.$ === tag) {
        root = frame.callback(root.value);
      } else if (frame.$ === 5) {
        if (tag === 0) {
          steps.push(_TaskPrim_releaseOf(frame.release, root.value));
          return;
        }
        acquiring--;
      } else if (frame.$ === 6 && frame.release) {
        steps.push(frame.release);
        frame.release = null;
      } else if (frame.$ === 7) {
        context = frame.context;
      }
    } else if (tag === 3 || tag === 4) {
      stack = { $: tag === 3 ? 0 : 1, callback: root.callback, rest: stack };
      root = root.task;
    } else if (tag === 7) {
      root = _TaskPrim_succeed(context);
    } else if (tag === 8) {
      stack = { $: 7, context: context, rest: stack };
      context = root.context;
      root = root.task;
    } else {
      return;
    }
  }
}

function _TaskPrim_releaseOf(release, resource) {
  return function () {
    return release(resource);
  };
}

/* STEP PROCESSES

type alias Process =
  { $ : tag
  , id : unique_id
  , root : Task
  , stack : null | { $: SUCCEED | FAIL, callback, rest: stack }
                 | { $: ACQUIRING, release, use, rest: stack }
                 | { $: RELEASE, release: () -> Task Never {}, rest: stack }
                 | { $: RELEASING, outcome, context, ended, waiting, rest: stack }
  , wait : null | {}               the token of the wait in progress
  , cancel : null | () -> ?Task    that wait's cancel function
  , context : Array { key, value } D449
  }

*/

var _TaskPrim_working = false;
var _TaskPrim_queue = [];

// A throw out of a step ends the program, on every host (Dnene130; geng-lang
// gren-open-issues.md §GI6, §GI7). On node the throw reaches D257's handler,
// which exits. A browser has no such end, so the program ends here: no
// process is stepped again, and the console says so beside the error. Before,
// `_TaskPrim_working` stayed set by accident, which stopped every process as
// well, but without a word, and a page that looked alive did nothing.
var _TaskPrim_ended = false;

function _TaskPrim_enqueue(proc) {
  if (_TaskPrim_ended) {
    return;
  }
  _TaskPrim_queue.push(proc);
  if (_TaskPrim_working) {
    return;
  }
  _TaskPrim_working = true;
  try {
    // Make sure tasks created during _step are run
    while (_TaskPrim_queue.length > 0) {
      const activeProcs = _TaskPrim_queue;
      _TaskPrim_queue = [];

      for (const proc of activeProcs) {
        _TaskPrim_step(proc);
      }
    }
  } catch (e) {
    _TaskPrim_ended = true;
    _TaskPrim_queue = [];
    if (!(typeof process !== "undefined" && process.stdout && process.stderr)) {
      console.error(
        "The program has stopped: a task threw, so no task runs again.",
      );
    }
    throw e;
  } finally {
    _TaskPrim_working = false;
  }
}

function _TaskPrim_step(proc) {
  var outer = _TaskPrim_current;
  _TaskPrim_current = proc;
  try {
    _TaskPrim_stepIn(proc);
  } finally {
    _TaskPrim_current = outer;
  }
}

function _TaskPrim_stepIn(proc) {
  stepping: while (proc.root) {
    var rootTag = proc.root.$;
    if (rootTag === 0 || rootTag === 1) {
      // A `Source` answer is read from here on, so a kill from inside the
      // continuation below, which a race's reader reaches by winning, must not
      // give it back as well (D377). The process holds it instead, for a race
      // to carry while only pure work follows, and a reader's own answer
      // commits the race this process is a branch of (Dnene122).
      if (proc.root.giveBack) {
        proc.held = proc.root.giveBack;
        proc.root.giveBack = null;
        if (proc.commit && !proc.root.carried) {
          proc.commit(proc);
        }
      }
      while (proc.stack && proc.stack.$ !== rootTag) {
        // A release frame matches neither tag, so it is reached on both, which
        // is the whole of what `bracket` promises about success and failure.
        if (proc.stack.$ === 6) {
          var release = proc.stack.release;
          proc.stack = {
            $: 9,
            outcome: proc.root,
            context: proc.context,
            ended: false,
            waiting: [],
            rest: proc.stack.rest,
          };
          proc.root = release();
          continue stepping;
        }
        // The handler is a `Task Never {}`, so the outcome cannot be lost to a
        // second failure on the way out.
        if (proc.stack.$ === 9) {
          var handler = proc.stack;
          proc.root = handler.outcome;
          proc.context = handler.context;
          proc.stack = handler.rest;
          handler.ended = true;
          for (const waiter of handler.waiting) {
            waiter(_TaskPrim_succeed({}));
          }
          continue stepping;
        }
        // Acquired: the release handler is in place from here on. A failed
        // acquisition passes the frame, with nothing to release.
        if (proc.stack.$ === 5 && rootTag === 0) {
          var acquiring = proc.stack;
          var resource = proc.root.value;
          proc.root = acquiring.use(resource);
          proc.stack = {
            $: 6,
            release: _TaskPrim_releaseOf(acquiring.release, resource),
            rest: acquiring.rest,
          };
          continue stepping;
        }
        if (proc.stack.$ === 7) {
          proc.context = proc.stack.context;
        }
        proc.stack = proc.stack.rest;
      }
      if (!proc.stack) {
        return;
      }
      proc.root = proc.stack.callback(proc.root.value);
      proc.stack = proc.stack.rest;
    } else if (rootTag === 2) {
      // Each wait is a fresh token (D286). The callback answers only the wait
      // that is still current: one that comes after a kill, or a second one
      // for the same wait, finds a different token or none and does nothing.
      // Without that, a killed process ran on once an operation with no
      // cancel function finished, and unwound into release frames its kill
      // had already emptied (m1b-source.md §SO22.3).
      proc.held = null;
      var wait = {};
      proc.wait = wait;
      proc.cancel = null;
      var cancel = proc.root.callback(function (newRoot) {
        if (proc.wait !== wait) {
          return;
        }
        proc.wait = null;
        proc.cancel = null;
        proc.root = newRoot;
        _TaskPrim_enqueue(proc);
      });
      // A callback that answered before returning has already ended the
      // wait, and its cancel function has nothing left to cancel.
      if (proc.wait === wait) {
        proc.cancel = cancel;
      }
      return;
    } else if (rootTag === 5) {
      proc.stack = {
        $: 5,
        release: proc.root.release,
        use: proc.root.use,
        rest: proc.stack,
      };
      proc.root = proc.root.task;
    } else if (rootTag === 7) {
      proc.root = _TaskPrim_succeed(proc.context);
    } else if (rootTag === 8) {
      proc.stack = {
        $: 7,
        context: proc.context,
        rest: proc.stack,
      };
      proc.context = proc.root.context;
      proc.root = proc.root.task;
    } // if (rootTag === 3 || rootTag === 4)
    else {
      proc.stack = {
        $: rootTag === 3 ? 0 : 1,
        callback: proc.root.callback,
        rest: proc.stack,
      };
      proc.root = proc.root.task;
    }
  }
}

function _Record_assign(record, updatedFields) {
  for (var key in updatedFields) {
    record[key] = updatedFields[key];
  }

  return record;
}

function _Crash_todo(place, message) {
  throw new Error(place + "\n\n" + message);
}

function _Debug_log(line, value) {
  console.error(line);
  return value;
}

function _Program_export(exports) {
  scope["Geng"]
    ? _Program_mergeExports("Geng", scope["Geng"], exports)
    : (scope["Geng"] = exports);
}

function _Program_mergeExports(moduleName, obj, exports) {
  for (var name in exports) {
    name in obj
      ? name == "init"
        ? _Program_duplicate(moduleName)
        : _Program_mergeExports(moduleName + "." + name, obj[name], exports[name])
      : (obj[name] = exports[name]);
  }
}

function _Program_duplicate(moduleName) {
  throw new Error(
    "Your page is loading multiple Geng scripts with a module named " +
      moduleName +
      ". Maybe a duplicate script is getting loaded accidentally? If not, rename one of them so I know which is which!",
  );
}

// A pair is the only thing that spends two code units on one codepoint
// (docs/m1b-str-prim.md §Z3). V8 answers this regex without reading a string
// whose every character is at or below U+00FF (m1b-str.md §T15.2).
var _Str_pair = /[\uD800-\uDBFF][\uDC00-\uDFFF]/g;
var _Str_surrogate = /[\uD800-\uDFFF]/;

function _Str_pairsBefore(s, u) {
  _Str_pair.lastIndex = 0;
  var pairs = 0, m;
  while ((m = _Str_pair.exec(s)) !== null && m.index + 2 <= u) pairs++;
  return pairs;
}
function _Str_length(s) { return s.length - _Str_pairsBefore(s, s.length); }
// An offset past the end is the end, as `String` promises (m4-lemmas.md §LM57).
function _Str_offsetToIndex(s, u) { if (u > s.length) u = s.length; return u - _Str_pairsBefore(s, u); }

// Codepoint order (D8, m1b-str.md §T13): `<` is code unit order, and the two
// differ only where a surrogate is involved, so the regex guards the scan.
function _Str_cmp(a, b) {
  if (a === b) return 0;
  if (!_Str_surrogate.test(a) && !_Str_surrogate.test(b)) return a < b ? -1 : 1;
  var n = a.length < b.length ? a.length : b.length, i = 0;
  while (i < n && a.charCodeAt(i) === b.charCodeAt(i)) i++;
  if (i === n) return a.length < b.length ? -1 : 1;
  return a.codePointAt(i) < b.codePointAt(i) ? -1 : 1;
}

function _Str_foldl(s, acc, f) {
  for (var c of s) acc = A2(f, c.codePointAt(0), acc);
  return acc;
}
function _Str_foldr(s, acc, f) {
  var i = s.length;
  while (i > 0) {
    var u = s.charCodeAt(i - 1);
    var cp = u >= 0xDC00 && u <= 0xDFFF && i > 1 && (s.charCodeAt(i - 2) & 0xFC00) === 0xD800
      ? s.codePointAt(i - 2) : u;
    i -= cp > 0xFFFF ? 2 : 1;
    acc = A2(f, cp, acc);
  }
  return acc;
}

// D1052's `str_join`, which `geng-hs-bodies` reaches, since `String.join`'s
// extern is `Array.join` itself. The array is a JS array or a `_Slice` over a
// growable one (D709), read here without `arrayHelpers`.
function _Str_join(sep, a) {
  return (Array.isArray(a) ? a : a.buf.slice(a.off, a.off + a.len)).join(sep);
}

// Not `String.fromCodePoint(...cs)`: an argument list has a length limit.
function _Str_fromCodepoints(cs) {
  cs = _Arr_flat(cs);
  var out = "";
  for (var i = 0; i < cs.length; i++) out += String.fromCodePoint(cs[i]);
  return out;
}

function _Str_next(s, u) {
  var c = s.charCodeAt(u);
  return c >= 0xD800 && c <= 0xDBFF && u + 1 < s.length && (s.charCodeAt(u + 1) & 0xFC00) === 0xDC00 ? u + 2 : u + 1;
}

function _Str_prev(s, u) {
  var c = s.charCodeAt(u - 1);
  return c >= 0xDC00 && c <= 0xDFFF && u >= 2 && (s.charCodeAt(u - 2) & 0xFC00) === 0xD800 ? u - 2 : u - 1;
}

// D160: a match that splits a surrogate pair at either end is not a match.
function _Str_splitsPair(s, u) {
  if (u <= 0 || u >= s.length) return false;
  var lead = s.charCodeAt(u - 1);
  if (lead < 0xD800 || lead > 0xDBFF) return false;
  var trail = s.charCodeAt(u);
  return trail >= 0xDC00 && trail <= 0xDFFF;
}
function _Str_find(s, needle, from) {
  var u = s.indexOf(needle, from);
  while (u > -1 && (_Str_splitsPair(s, u) || _Str_splitsPair(s, u + needle.length))) u = s.indexOf(needle, u + 1);
  return u;
}
function _Str_findLast(s, needle, from) {
  var u = s.lastIndexOf(needle, from);
  while (u > -1 && (_Str_splitsPair(s, u) || _Str_splitsPair(s, u + needle.length))) u = u === 0 ? -1 : s.lastIndexOf(needle, u - 1);
  return u;
}

// Bytes is a DataView over its own slice of a buffer (D202).
function _Str_toUtf8(s) {
  var u8 = new TextEncoder().encode(s);
  return new DataView(u8.buffer, u8.byteOffset, u8.byteLength);
}
function _Str_fromUtf8(b) {
  // `ignoreBOM` keeps a leading U+FEFF (m1b-protobuf.md §Q14).
  return new TextDecoder("utf-8", { ignoreBOM: true }).decode(b);
}
function _Str_utf8Valid(b) {
  try {
    new TextDecoder("utf-8", { fatal: true, ignoreBOM: true }).decode(b);
    return true;
  } catch (e) {
    return false;
  }
}

// geng-lang D709 (m3-pushlast.md §PL14): an `Array` is either a JS
// array, which is never written after it is made, or a `_Slice`: `len`
// elements of a growable JS array `buf` from `off`. A growable array carries
// `f`, the index of its first written element; its `length` is how far it has
// been written, D607's `used`. An append writes in place when its left
// operand ends at `buf.length`, or its right one starts at `buf.f` with room
// before it; otherwise it copies into a new growable array.
// `Array.isArray` tells the two apart: V8 inlines it, where `instanceof`
// walks the prototype chain, which cost `geng fmt` 6% where this costs 2.5%
// (geng-lang m3-pushlast.md §PL14.3).
function _Slice(buf, off, len) {
  this.buf = buf;
  this.off = off;
  this.len = len;
}

function _Arr_len(a) { return !Array.isArray(a) ? a.len : a.length; }

function _Arr_get(a, i) { return !Array.isArray(a) ? a.buf[a.off + i] : a[i]; }

// A JS array of the elements: the array itself, or a copy of a slice's.
function _Arr_flat(a) { return !Array.isArray(a) ? a.buf.slice(a.off, a.off + a.len) : a; }

function _Arr_set(a, i, v) {
  var it = !Array.isArray(a) ? a.buf.slice(a.off, a.off + a.len) : a.slice();
  it[i] = v;
  return it;
}

// A view, unless it would hold less than a quarter of what it keeps alive or
// is four elements or fewer: then a copy, as before.
function _Arr_slice(a, i, j) {
  var n = j - i;
  var buf, off;
  if (!Array.isArray(a)) { buf = a.buf; off = a.off + i; } else { buf = a; off = i; }
  if (n === _Arr_len(a)) return a;
  if (n > 4 && n * 4 >= buf.length - (buf.f | 0)) return new _Slice(buf, off, n);
  return buf.slice(off, off + n);
}

function _Arr_append(a, b) {
  var al = _Arr_len(a), bl = _Arr_len(b), i;
  if (al === 0) return b;
  if (bl === 0) return a;
  var buf;
  if (!Array.isArray(a) && a.buf.f !== undefined && a.off + al === a.buf.length) {
    buf = a.buf;
    if (!Array.isArray(b)) { for (i = 0; i < bl; i++) buf.push(b.buf[b.off + i]); }
    else { for (i = 0; i < bl; i++) buf.push(b[i]); }
    return new _Slice(buf, a.off, al + bl);
  }
  if (!Array.isArray(b) && b.buf.f !== undefined && b.off === b.buf.f && al <= b.off) {
    buf = b.buf;
    var at = b.off - al;
    if (!Array.isArray(a)) { for (i = 0; i < al; i++) buf[at + i] = a.buf[a.off + i]; }
    else { for (i = 0; i < al; i++) buf[at + i] = a[i]; }
    buf.f = at;
    return new _Slice(buf, at, al + bl);
  }
  // A new growable array, room at the front when the right operand is the
  // longer: the end grows by `push`, as JavaScript grows any array. The longer
  // operand is copied once by JavaScript's own `slice` or `concat` (D710): a
  // loop of `push`es made the shapes that copy every step 1.5 to 3 times
  // slower than before, and a second copy of a long array, each a fresh
  // mapping past V8's large-object threshold, as much again (§PL15).
  var front;
  if (al >= bl) {
    front = 0;
    buf = Array.isArray(a) ? a.slice() : a.buf.slice(a.off, a.off + al);
    if (Array.isArray(b)) { for (i = 0; i < bl; i++) buf.push(b[i]); }
    else { for (i = 0; i < bl; i++) buf.push(b.buf[b.off + i]); }
  } else {
    front = al + bl;
    var head = new Array(front);
    if (Array.isArray(a)) { for (i = 0; i < al; i++) head.push(a[i]); }
    else { for (i = 0; i < al; i++) head.push(a.buf[a.off + i]); }
    buf = head.concat(_Arr_flat(b));
  }
  buf.f = front;
  return new _Slice(buf, front, al + bl);
}

// A handle on an array, for as long as the builder lives (geng-lang
// m4-own.md D976). The ownership checker refuses a program that uses a
// builder after giving it up (D963), so a write stores into the array and
// answers the same handle, with no record of what it replaced. An owner
// (state 0) writes its array; a frozen handle's (1) array is written by
// nothing any more (an `Array`'s, or one `toArray` handed out), and its first
// write copies it into one of its own, which it then owns.
function _ArrayPrim_Transient(live, state, link) {
  this.live = live;
  this.state = state;
  this.link = link;
}

function _ArrayPrim_trNew(capacity) {
  return new _ArrayPrim_Transient(0, 0, new Array(capacity));
}

// `tr_new_or_crash`: a count below 0 stands for one past 2^31 - 1, which ends
// the program naming the limit, as `_BytesPrim_new` does for bytes
// (geng-lang m4-refine.md §RF41, Dnene5).
function _ArrayPrim_trNewOrCrash(capacity) {
  if (capacity < 0) throw new Error("Array: the result is longer than 2^31 - 1 elements");
  return _ArrayPrim_trNew(capacity);
}

function _ArrayPrim_trFromArray(array) {
  array = _Arr_flat(array);
  return new _ArrayPrim_Transient(array.length, 1, array);
}

// The array a write through `t` goes into: its own, or a copy of its items
// that it then owns.
function _ArrayPrim_trOwn(t) {
  if (t.state !== 0) {
    t.link = t.link.slice(0, t.live);
    t.state = 0;
  }
  return t.link;
}

function _ArrayPrim_trPush(t, value) {
  var array = _ArrayPrim_trOwn(t);
  if (t.live < array.length) { array[t.live] = value; } else { array.push(value); }
  t.live++;
  return t;
}

function _ArrayPrim_trSet(t, index, value) {
  _ArrayPrim_trOwn(t)[index] = value;
  return t;
}

function _ArrayPrim_trGet(t, index) {
  return t.link[index];
}

// A run written at `index` (D904, §VA11): `write(array, index)` stores its
// `count` items there, and the length moves to cover them.
function _ArrayPrim_trRun(t, index, count, write) {
  var array = _ArrayPrim_trOwn(t);
  write(array, index);
  if (index + count > t.live) t.live = index + count;
  return t;
}

function _ArrayPrim_trFill(t, index, count, value) {
  if (count <= 0) return t;
  return _ArrayPrim_trRun(t, index, count, function (array, at) {
    for (var k = 0; k < count; k++) array[at + k] = value;
  });
}

function _ArrayPrim_trSetArray(t, index, values) {
  values = _Arr_flat(values);
  var count = values.length;
  if (count === 0) return t;
  return _ArrayPrim_trRun(t, index, count, function (array, at) {
    for (var k = 0; k < count; k++) array[at + k] = values[k];
  });
}

// `copyWithin`'s, which reads its source before it writes where they overlap:
// a loop in the direction that does, since V8's own `copyWithin` takes its
// generic path on an array made by `new Array(n)`, which is holey, and cost
// four times a loop of `trSet` over 24 rows (§VA11).
function _ArrayPrim_trCopyWithin(t, to, from, count) {
  if (count <= 0 || to === from) return t;
  return _ArrayPrim_trRun(t, to, count, function (array, at) {
    var k;
    if (at < from) { for (k = 0; k < count; k++) array[at + k] = array[from + k]; }
    else { for (k = count - 1; k >= 0; k--) array[at + k] = array[from + k]; }
  });
}

// `count` pushes of `f(first)` onward; the length moves once they are all
// written, so `f` sees none of the run.
function _ArrayPrim_trGenerate(t, first, count, f) {
  if (count <= 0) return t;
  var array = _ArrayPrim_trOwn(t);
  var live = t.live;
  for (var k = 0; k < count; k++) {
    var v = f((first + k) | 0);
    if (live + k < array.length) { array[live + k] = v; } else { array.push(v); }
  }
  t.live = live + count;
  return t;
}

function _ArrayPrim_trLength(t) { return t.live; }

// A copy of items `from` up to `to`, which a frozen handle's array holds as an
// owner's does.
function _ArrayPrim_trSlice(t, from, to) { return t.link.slice(from, to); }

// `rotate`'s turn of `count` items from `from` by `by` toward the start
// (D991): the `by` that pass the start saved, the rest moved down by a loop,
// as `trCopyWithin`'s is, and the saved put back at the end.
function _ArrayPrim_trRotate(t, from, count, by) {
  if (by <= 0 || by >= count) return t;
  return _ArrayPrim_trRun(t, from, count, function (array, at) {
    var saved = array.slice(at, at + by);
    var k;
    for (k = 0; k < count - by; k++) array[at + k] = array[at + by + k];
    for (k = 0; k < by; k++) array[at + count - by + k] = saved[k];
  });
}

// `appendSlice`'s push of `source`'s items from `from` up to `to` (D996):
// read from `source`'s array once `t`'s is its own, so that the two being one
// builder reads the array the write goes into.
function _ArrayPrim_trAppendSlice(t, source, from, to) {
  var count = to - from;
  if (count <= 0) return t;
  return _ArrayPrim_trRun(t, t.live, count, function (array, at) {
    var items = source.link;
    for (var k = 0; k < count; k++) array[at + k] = items[from + k];
  });
}

// `tr_push_utf8`: a code point's UTF-8, one to four bytes in one write; a
// value that is not a scalar value is U+FFFD's (geng-lang
// m3-bytes-access.md §BA21, Dnene32).
function _ArrayPrim_trPushUtf8(t, cp) {
  var bytes;
  if (cp < 0 || cp > 0x10ffff || (cp >= 0xd800 && cp <= 0xdfff)) bytes = [0xef, 0xbf, 0xbd];
  else if (cp < 0x80) bytes = [cp];
  else if (cp < 0x800) bytes = [0xc0 | (cp >> 6), 0x80 | (cp & 0x3f)];
  else if (cp < 0x10000) bytes = [0xe0 | (cp >> 12), 0x80 | ((cp >> 6) & 0x3f), 0x80 | (cp & 0x3f)];
  else bytes = [0xf0 | (cp >> 18), 0x80 | ((cp >> 12) & 0x3f), 0x80 | ((cp >> 6) & 0x3f), 0x80 | (cp & 0x3f)];
  return _ArrayPrim_trRun(t, t.live, bytes.length, function (array, at) {
    for (var k = 0; k < bytes.length; k++) array[at + k] = bytes[k];
  });
}

// `tr_span_masked`: over Int64 items, BigInts, the first index from `from`,
// below `stop` and the length, whose item masked is not `want`; `from` when
// there is none to look at (Dnene32).
function _ArrayPrim_trSpanMasked(t, mask, want, from, stop) {
  var end = stop < t.live ? stop : t.live;
  var i = from < 0 ? 0 : from;
  if (i >= end) return from;
  var items = t.link;
  while (i < end && (items[i] & mask) === want) i++;
  return i;
}

// `tr_append_narrowed`: the low 8 bits of `source`'s Int64 items from
// `from` up to `stop`, clamped, pushed onto `t`'s UInt8 items (Dnene32).
function _ArrayPrim_trAppendNarrowed(t, source, from, stop) {
  var end = stop < source.live ? stop : source.live;
  var start = from < 0 ? 0 : from;
  var count = end - start;
  if (count <= 0) return t;
  return _ArrayPrim_trRun(t, t.live, count, function (array, at) {
    var items = source.link;
    for (var k = 0; k < count; k++) array[at + k] = Number(BigInt.asUintN(8, items[start + k]));
  });
}

// The owner hands its array out, which nothing writes after, and is frozen
// on it; a frozen handle answers a copy.
function _ArrayPrim_trToArray(t) {
  var array = t.link;
  if (t.state === 0) {
    t.state = 1;
    array.length = t.live;
    return array;
  }
  return array.slice(0, t.live);
}

function _Extern_crash(extern, value, says) {
  var shown;
  try { shown = JSON.stringify(value); } catch (e) { shown = undefined; }
  if (typeof value === 'bigint') shown = value + 'n';
  if (shown === undefined) shown = String(value);
  throw new Error('extern ' + extern + ': the implementation gave ' + shown + ' where the type says ' + says);
}
function _Extern_number(extern, type, v) {
  if (typeof v !== 'number') _Extern_crash(extern, v, type);
  return v;
}
function _Extern_Int(extern, v) { return _Extern_number(extern, 'Int', v) | 0; }
function _Extern_UInt32(extern, v) { return _Extern_number(extern, 'UInt32', v) >>> 0; }
function _Extern_Int8(extern, v) { return _Extern_number(extern, 'Int8', v) << 24 >> 24; }
function _Extern_UInt8(extern, v) { return _Extern_number(extern, 'UInt8', v) & 255; }
function _Extern_Int16(extern, v) { return _Extern_number(extern, 'Int16', v) << 16 >> 16; }
function _Extern_UInt16(extern, v) { return _Extern_number(extern, 'UInt16', v) & 65535; }
function _Extern_Float(extern, v) { return _Extern_number(extern, 'Float', v); }
function _Extern_Float32(extern, v) { return Math.fround(_Extern_number(extern, 'Float32', v)); }
function _Extern_wide(extern, type, v) {
  if (typeof v === 'bigint') return v;
  if (typeof v === 'number' && Number.isSafeInteger(v)) return BigInt(v);
  _Extern_crash(extern, v, type + ', which takes a BigInt or a safe integer');
}
function _Extern_Int64(extern, v) { return BigInt.asIntN(64, _Extern_wide(extern, 'Int64', v)); }
function _Extern_UInt64(extern, v) { return BigInt.asUintN(64, _Extern_wide(extern, 'UInt64', v)); }
function _Extern_Bool(extern, v) {
  if (typeof v !== 'boolean') _Extern_crash(extern, v, 'Bool');
  return v;
}
function _Extern_Char(extern, v) {
  if (!(Number.isInteger(v) && v >= 0 && v <= 0x10FFFF && !(v >= 0xD800 && v <= 0xDFFF))) {
    _Extern_crash(extern, v, 'Char, a code point that is not a surrogate');
  }
  return v;
}
function _Extern_String(extern, v) {
  if (typeof v !== 'string') _Extern_crash(extern, v, 'String');
  if (!v.isWellFormed()) _Extern_crash(extern, v, 'String, which has no lone surrogate');
  return v;
}
function _Extern_Bytes(extern, v) {
  if (!(v instanceof Uint8Array)) _Extern_crash(extern, v, 'Bytes, which takes a Uint8Array');
  return new DataView(v.buffer, v.byteOffset, v.byteLength);
}
function _Extern_bytesOut(v) { return new Uint8Array(v.buffer, v.byteOffset, v.byteLength); }
function _Extern_Array(extern, v, element) {
  if (!Array.isArray(v)) _Extern_crash(extern, v, 'Array');
  return v.map(function (x) { return element(extern, x); });
}

// D71's mailbox, as an implementation sees it: the two things it may do to a
// source, and not the source itself. `emit` checks its value the way a returned
// one is checked, so a host number cannot reach a `Source Int64`. Emitting into
// a closed source is a no-op rather than an error -- an event that arrives
// while the program is shutting down is the ordinary case, not a mistake --
// and `emit` answers 'closed' for it and 'ok' otherwise, the BEAM's two atoms
// (D430, D486), so an implementation that emits for as long as it is let, as
// `Time.every`'s ticker does, knows when to stop.
function _Extern_source(extern, source, element) {
  return {
    emit: function (value) {
      return _SourcePrim_emit(source, element(extern, value)) ? 'ok' : 'closed';
    },
    close: function () {
      _SourcePrim_shut(source);
    },
  };
}
function _Extern_Never(extern, v) {
  _Extern_crash(extern, v, 'Never, so the implementation may not fail');
}
function _Extern_twice(extern) {
  throw new Error('extern ' + extern + ': the implementation completed more than once');
}
function _Extern_arity(extern, file, name, wanted, fn) {
  if (typeof fn !== 'function') {
    throw new Error('extern ' + extern + ': ' + file + ' declares no function ' + name);
  }
  if (fn.length !== wanted) {
    throw new Error('extern ' + extern + ': ' + file + ' declares ' + name + ' with ' + fn.length + (fn.length === 1 ? ' parameter' : ' parameters') + ', and the type needs ' + wanted);
  }
}
var $app$$Ext$TaskShapes$$ = (function () {
// D193's shape: the arguments, then succeed and fail. Each calls one of the two
// once, now or later, and may return a function that stops the work.

var cancellations = [];

// No arguments: the extern is a Task value, not a function.
function now(succeed, fail) {
  succeed(1757808000000);
}

// Completes before it returns.
function double(n, succeed, fail) {
  succeed(n * 2);
}

// Fails on a later turn of the event loop.
function failLater(message, succeed, fail) {
  setTimeout(function () {
    fail(message);
  }, 0);
}

// Never completes by itself. The function it returns is what Task.race calls
// when this loses, and it leaves a record that it ran.
function block(label, succeed, fail) {
  var timer = setTimeout(function () {
    succeed(0);
  }, 5000);
  return function () {
    clearTimeout(timer);
    cancellations.push(label);
  };
}

function cancelled(succeed, fail) {
  succeed(cancellations.slice());
}

// A {} result: whatever succeed is handed, Geng sees {} (D203).
function ignored(succeed, fail) {
  succeed(42);
}

// A Promise-based API adapts in one line.
function viaPromise(text, succeed, fail) {
  Promise.resolve(text + "!").then(succeed, fail);
}

;return {block: typeof block === 'undefined' ? undefined : block, cancelled: typeof cancelled === 'undefined' ? undefined : cancelled, double: typeof double === 'undefined' ? undefined : double, failLater: typeof failLater === 'undefined' ? undefined : failLater, ignored: typeof ignored === 'undefined' ? undefined : ignored, now: typeof now === 'undefined' ? undefined : now, viaPromise: typeof viaPromise === 'undefined' ? undefined : viaPromise};
}());
var $core$$Ext$Console$$ = (function () {
// Console's externs (portable-core.md P1, P9; geng-lang m1b-source.md §SO13).
//
// On node the task completes in the write's callback rather than after the
// call, since a write to a pipe is asynchronous on POSIX: completing early would
// let a program end with its last lines still queued. The callback is also
// where a failed write lands, and it is ignored, because `Console` cannot fail.
// Node also tells the stream's listeners of it, and ends a program that has
// none, so each stream is given one: without it, `program | head -1` ended
// with a stack trace.
//
// Without `process`, in a browser, the console is the only place text can go.
// It is line-oriented and adds its own line break, so one trailing newline is
// dropped rather than printed as an empty line.

function write(text, succeed, fail) {
  put(typeof process !== "undefined" && process.stdout, console.log, text, succeed);
}

function writeErr(text, succeed, fail) {
  put(typeof process !== "undefined" && process.stderr, console.error, text, succeed);
}

function ignore() {}

function put(stream, log, text, succeed) {
  if (stream) {
    if (!stream.listeners("error").includes(ignore)) {
      stream.on("error", ignore);
    }
    stream.write(text, function () {
      succeed({});
    });
    return;
  }
  log(text.endsWith("\n") ? text.slice(0, -1) : text);
  succeed({});
}

;return {write: typeof write === 'undefined' ? undefined : write};
}());
var $core$$Ext$String$$ = (function () {
// `String.split`, `String.join` and `String.shortestDigits` on JavaScript.

// `String.split` (D484, geng-lang `pre-m3-js.md` §JS8): JavaScript's own, as
// stock Gren's kernel had it, 3.4 times faster than the Geng body on node.
// `split` works on UTF-16 code units, and that is right for a non-empty
// separator because a `String` holds no lone surrogate (D209): the separator
// begins and ends on a whole codepoint, so it cannot match half of a pair, and
// every piece is whole codepoints too. The empty separator is the case units
// get wrong -- `"😀".split("")` is two surrogates, core#163 -- so it answers
// `Array.from`, which walks codepoints. `accept/string-split-astral` holds both
// to the Geng body, which `geng-hs-bodies` runs.
function split(sep, string) {
  return sep === "" ? Array.from(string) : string.split(sep);
}

// `String.join` (D782, geng-lang `m3-closeout.md` §CL22). The Geng body folds
// `primAppend`, which on V8 is a rope: linear, and `String.join "" [acc, piece]`
// in a loop stays linear, where stock's `strs.join(sep)` flattens `acc` every
// time (§SW12.3). But a rope holds a 32-byte cell for every piece until
// something reads it, so joining 52 million one-byte pieces held 1.7 GB. Here a
// piece under 64 characters joins a run that `Array.join` writes flat, at most
// 4,096 to a run, and a longer piece goes onto the rope as it is: a short piece
// is copied once, a long one never, so every pattern stays linear, and the rope
// has a cell for each long piece or run.
function join(sep, strings) {
  var out = "", run = [];
  function piece(s) {
    if (s.length < 64) {
      run.push(s);
      if (run.length === 4096) {
        out += run.join("");
        run = [];
      }
    } else {
      if (run.length > 0) {
        out += run.join("");
        run = [];
      }
      out += s;
    }
  }
  for (var i = 0; i < strings.length; i++) {
    if (i > 0 && sep !== "") piece(sep);
    piece(strings[i]);
  }
  if (run.length > 0) out += run.join("");
  return out;
}

// `String.shortestDigits` on JavaScript (D328, geng-lang `m1b-ryu.md` §Y16).
//
// `toExponential()` with no argument is ECMA-262's Number::toString digits —
// the shortest that read back as the number — laid out as `d.ddde±x`. The Geng
// body answers Ryu's digits as `ddddex`, so this drops the point and the plus
// sign and leaves the rest: `1.5e-7` becomes `15e-7`, `1e+21` becomes `1e21`.
// The caller has already handled the sign, zero, infinities and NaN.
//
// Where the specification leaves the last digit open, V8 and SpiderMonkey
// agree with Ryu on every case §Y16.2 found; the `geng-hs-bodies` target and
// `accept/float-shortest-digits` hold that to the corpus.
function shortestDigits(x) {
  return Math.abs(x).toExponential().replace(".", "").replace("+", "");
}

;return {join: typeof join === 'undefined' ? undefined : join};
}());
var $core$$Array$isEmpty = function(array) {
	return _Arr_len(array) === 0;
};
var $core$$Array$mapHelp$ = function(fn, array, index, len, acc) {
	$t0$0:
	while (true) {
		var $m0 = index < len;
		if ($m0) {
			var $temp$fn = fn,
			$temp$array = array,
			$temp$index = (index + 1) | 0,
			$temp$len = len,
			$temp$acc = _ArrayPrim_trPush(acc, fn(_Arr_get(array, index)));
			fn = $temp$fn;
			array = $temp$array;
			index = $temp$index;
			len = $temp$len;
			acc = $temp$acc;
			continue $t0$0;
		} else {
		}
		return acc;
	}
};
var $core$$Array$mapHelp = F5($core$$Array$mapHelp$);
var $core$$Array$map$ = function(fn, array) {
	var len = _Arr_len(array);
	return _ArrayPrim_trToArray($core$$Array$mapHelp$(fn, array, 0, len, _ArrayPrim_trNew(len)));
};
var $core$$Array$map = F2($core$$Array$map$);
var $core$$Array$Builder$pushLast$ = function(value, builder) {
	return _ArrayPrim_trPush(builder, value);
};
var $core$$Array$Builder$pushLast = F2($core$$Array$Builder$pushLast$);
var $core$$Basics$$i$Integral$Int$idiv$ = function(n, d) {
	var $m0 = d === 0;
	if ($m0) {
		return 0;
	} else {
	}
	return (n / d) | 0;
};
var $core$$Basics$$i$Integral$Int$idiv = F2($core$$Basics$$i$Integral$Int$idiv$);
var $core$$Basics$$i$Integral$Int$remainderBy$ = function(d, n) {
	var $m0 = d === 0;
	if ($m0) {
		return n;
	} else {
	}
	return (n % d) | 0;
};
var $core$$Basics$$i$Integral$Int$remainderBy = F2($core$$Basics$$i$Integral$Int$remainderBy$);
var $core$$Basics$$i$Integral$Int64$idiv$ = function(n, d) {
	var $m0 = d === 0n;
	if ($m0) {
		return 0n;
	} else {
	}
	return BigInt.asIntN(64, n / d);
};
var $core$$Basics$$i$Integral$Int64$idiv = F2($core$$Basics$$i$Integral$Int64$idiv$);
var $core$$Basics$$i$Integral$Int64$remainderBy$ = function(d, n) {
	var $m0 = d === 0n;
	if ($m0) {
		return n;
	} else {
	}
	return n % d;
};
var $core$$Basics$$i$Integral$Int64$remainderBy = F2($core$$Basics$$i$Integral$Int64$remainderBy$);
var $core$$Basics$clamp$sc4a933db$ = function(low, high, value) {
	var $m1 = value < low;
	if ($m1) {
		return low;
	} else {
	}
	var $m0 = high < value;
	if ($m0) {
		return high;
	} else {
	}
	return value;
};
var $core$$Basics$clamp$sc4a933db = F3($core$$Basics$clamp$sc4a933db$);
var $core$$Array$Builder$empty = function(capacity) {
	return _ArrayPrim_trNew($core$$Basics$clamp$sc4a933db$(0, 65536, capacity));
};
var $core$$Basics$max$s1b747c32$ = function(x, y) {
	var $m0 = y < x;
	if ($m0) {
		return x;
	} else {
	}
	return y;
};
var $core$$Basics$max$s1b747c32 = F2($core$$Basics$max$s1b747c32$);
var $core$$Basics$min$sc2927dc1$ = function(x, y) {
	var $m0 = x < y;
	if ($m0) {
		return x;
	} else {
	}
	return y;
};
var $core$$Basics$min$sc2927dc1 = F2($core$$Basics$min$sc2927dc1$);
var $core$$Basics$never = function($0) {
	$t0$0:
	while (true) {
		var nvr = $0.a;
		var $temp$$0 = nvr;
		$0 = $temp$$0;
		continue $t0$0;
	}
};
var $core$$Basics$not = function(bool) {
	if (bool) {
		return false;
	} else {
	}
	return true;
};
var $core$$Basics$ge$sf0447c9e$ = function(a, b) {
	return !(a < b);
};
var $core$$Basics$ge$sf0447c9e = F2($core$$Basics$ge$sf0447c9e$);
var $core$$Basics$le$sc4afa1f7$ = function(a, b) {
	return !(b < a);
};
var $core$$Basics$le$sc4afa1f7 = F2($core$$Basics$le$sc4afa1f7$);
var $core$$Bitwise$$i$Bits$Int$shiftRightBy$ = function(offset, value) {
	var $m2 = offset < 1;
	if ($m2) {
		return value;
	} else {
	}
	var $m1 = $core$$Basics$ge$sf0447c9e$(offset, 32);
	if ($m1) {
		var $m0 = value < 0;
		if ($m0) {
			return -1;
		} else {
		}
		return 0;
	} else {
	}
	return value >> offset;
};
var $core$$Bitwise$$i$Bits$Int$shiftRightBy = F2($core$$Bitwise$$i$Bits$Int$shiftRightBy$);
var $core$$Bitwise$$i$Bits$Int$shiftRightZfBy$ = function(offset, value) {
	var $m1 = offset < 1;
	if ($m1) {
		return value;
	} else {
	}
	var $m0 = $core$$Basics$ge$sf0447c9e$(offset, 32);
	if ($m0) {
		return 0;
	} else {
	}
	return (value >>> offset) | 0;
};
var $core$$Bitwise$$i$Bits$Int$shiftRightZfBy = F2($core$$Bitwise$$i$Bits$Int$shiftRightZfBy$);
_Extern_arity('Case.block', 'src/Ext/TaskShapes.js', 'block', 3, $app$$Ext$TaskShapes$$.block);
var $app$$Case$block = function (p0) {
return _TaskPrim_binding(function (callback) {
  var settled = false;
  var cancel = $app$$Ext$TaskShapes$$.block(p0, function (v) { if (settled) _Extern_twice('Case.block'); settled = true; callback(_TaskPrim_succeed(_Extern_Int('Case.block', v))); }, function (v) { if (settled) _Extern_twice('Case.block'); settled = true; callback(_TaskPrim_fail(_Extern_String('Case.block', v))); });
  return typeof cancel === 'function' ? cancel : null;
});
};
_Extern_arity('Case.cancelled', 'src/Ext/TaskShapes.js', 'cancelled', 2, $app$$Ext$TaskShapes$$.cancelled);
var $app$$Case$cancelled = (function () {
return _TaskPrim_binding(function (callback) {
  var settled = false;
  var cancel = $app$$Ext$TaskShapes$$.cancelled(function (v) { if (settled) _Extern_twice('Case.cancelled'); settled = true; callback(_TaskPrim_succeed(_Extern_Array('Case.cancelled', v, _Extern_String))); }, function (v) { if (settled) _Extern_twice('Case.cancelled'); settled = true; callback(_TaskPrim_fail(v)); });
  return typeof cancel === 'function' ? cancel : null;
});
}());
_Extern_arity('Case.double', 'src/Ext/TaskShapes.js', 'double', 3, $app$$Ext$TaskShapes$$.double);
var $app$$Case$double = function (p0) {
return _TaskPrim_binding(function (callback) {
  var settled = false;
  var cancel = $app$$Ext$TaskShapes$$.double(p0, function (v) { if (settled) _Extern_twice('Case.double'); settled = true; callback(_TaskPrim_succeed(_Extern_Int('Case.double', v))); }, function (v) { if (settled) _Extern_twice('Case.double'); settled = true; callback(_TaskPrim_fail(v)); });
  return typeof cancel === 'function' ? cancel : null;
});
};
_Extern_arity('Case.failLater', 'src/Ext/TaskShapes.js', 'failLater', 3, $app$$Ext$TaskShapes$$.failLater);
var $app$$Case$failLater = function (p0) {
return _TaskPrim_binding(function (callback) {
  var settled = false;
  var cancel = $app$$Ext$TaskShapes$$.failLater(p0, function (v) { if (settled) _Extern_twice('Case.failLater'); settled = true; callback(_TaskPrim_succeed(_Extern_Int('Case.failLater', v))); }, function (v) { if (settled) _Extern_twice('Case.failLater'); settled = true; callback(_TaskPrim_fail(_Extern_String('Case.failLater', v))); });
  return typeof cancel === 'function' ? cancel : null;
});
};
_Extern_arity('Case.ignored', 'src/Ext/TaskShapes.js', 'ignored', 2, $app$$Ext$TaskShapes$$.ignored);
var $app$$Case$ignored = (function () {
return _TaskPrim_binding(function (callback) {
  var settled = false;
  var cancel = $app$$Ext$TaskShapes$$.ignored(function (v) { if (settled) _Extern_twice('Case.ignored'); settled = true; callback(_TaskPrim_succeed({})); }, function (v) { if (settled) _Extern_twice('Case.ignored'); settled = true; callback(_TaskPrim_fail(v)); });
  return typeof cancel === 'function' ? cancel : null;
});
}());
_Extern_arity('Case.now', 'src/Ext/TaskShapes.js', 'now', 2, $app$$Ext$TaskShapes$$.now);
var $app$$Case$now = (function () {
return _TaskPrim_binding(function (callback) {
  var settled = false;
  var cancel = $app$$Ext$TaskShapes$$.now(function (v) { if (settled) _Extern_twice('Case.now'); settled = true; callback(_TaskPrim_succeed(_Extern_Int64('Case.now', v))); }, function (v) { if (settled) _Extern_twice('Case.now'); settled = true; callback(_TaskPrim_fail(v)); });
  return typeof cancel === 'function' ? cancel : null;
});
}());
_Extern_arity('Case.viaPromise', 'src/Ext/TaskShapes.js', 'viaPromise', 3, $app$$Ext$TaskShapes$$.viaPromise);
var $app$$Case$viaPromise = function (p0) {
return _TaskPrim_binding(function (callback) {
  var settled = false;
  var cancel = $app$$Ext$TaskShapes$$.viaPromise(p0, function (v) { if (settled) _Extern_twice('Case.viaPromise'); settled = true; callback(_TaskPrim_succeed(_Extern_String('Case.viaPromise', v))); }, function (v) { if (settled) _Extern_twice('Case.viaPromise'); settled = true; callback(_TaskPrim_fail(v)); });
  return typeof cancel === 'function' ? cancel : null;
});
};
var $core$$Char$$i$Eq$Char$eq$ = function(a, b) {
	return a === b;
};
var $core$$Char$$i$Eq$Char$eq = F2($core$$Char$$i$Eq$Char$eq$);
_Extern_arity('Console.write', 'src/Ext/Console.js', 'write', 3, $core$$Ext$Console$$.write);
var $core$$Console$write = function (p0) {
return _TaskPrim_binding(function (callback) {
  var settled = false;
  var cancel = $core$$Ext$Console$$.write(p0, function (v) { if (settled) _Extern_twice('Console.write'); settled = true; callback(_TaskPrim_succeed({})); }, function (v) { if (settled) _Extern_twice('Console.write'); settled = true; callback(_TaskPrim_fail(v)); });
  return typeof cancel === 'function' ? cancel : null;
});
};
var $core$$Inspect$$i$Inspect$Int64$inspectAnnotation = function($0) {
	return { $: 'Just', a: 'Int64' };
};
var $core$$Inspect$annotated$ = function(tipe, digits) {
	return '(' + digits + ' : ' + tipe + ')';
};
var $core$$Inspect$annotated = F2($core$$Inspect$annotated$);
var $core$$Inspect$element = function($0) {
	return $core$$Inspect$Proxy;
};
var $core$$Inspect$proxyOf = function($0) {
	return $core$$Inspect$Proxy;
};
var $core$$Int64$toInt = function(n) {
	var $m1 = 2147483647n < n;
	if ($m1) {
		return 2147483647;
	} else {
	}
	var $m0 = n < -2147483648n;
	if ($m0) {
		return -2147483648;
	} else {
	}
	return Number(BigInt.asIntN(32, n));
};
var $core$$String$endsWith$ = function(sub, string) {
	var end = string.length;
	var at = (end - sub.length) | 0;
	var $m0 = $core$$Basics$ge$sf0447c9e$(at, 0);
	if ($m0) {
		return string.slice(at, end) === sub;
	} else {
	}
	return false;
};
var $core$$String$endsWith = F2($core$$String$endsWith$);
var $core$$String$intDigits = function(n) {
	var quotient = $core$$Basics$$i$Integral$Int$idiv$(n, 10);
	var digit = '0123456789'.slice((-$core$$Basics$$i$Integral$Int$remainderBy$(10, n)) | 0, (1 - $core$$Basics$$i$Integral$Int$remainderBy$(10, n)) | 0);
	var $m0 = quotient === 0;
	if ($m0) {
		return digit;
	} else {
	}
	return $core$$String$intDigits(quotient) + digit;
};
var $core$$String$fromInt = function(n) {
	var $m0 = n < 0;
	if ($m0) {
		return '-' + $core$$String$intDigits(n);
	} else {
	}
	return $core$$String$intDigits((-n) | 0);
};
var $core$$Inspect$$i$Inspect$Int$inspect = function(n) {
	return $core$$String$fromInt(n);
};
var $core$$String$int64Digits = function(n) {
	var quotient = $core$$Basics$$i$Integral$Int64$idiv$(n, 10n);
	var digit = $core$$String$fromInt($core$$Int64$toInt(BigInt.asIntN(64, -$core$$Basics$$i$Integral$Int64$remainderBy$(10n, n))));
	var $m0 = quotient === 0n;
	if ($m0) {
		return digit;
	} else {
	}
	return $core$$String$int64Digits(quotient) + digit;
};
var $core$$String$fromInt64 = function(n) {
	var $m0 = n < 0n;
	if ($m0) {
		return '-' + $core$$String$int64Digits(n);
	} else {
	}
	return $core$$String$int64Digits(BigInt.asIntN(64, -n));
};
var $core$$Inspect$$i$Inspect$Int64$inspect = function(n) {
	return $core$$Inspect$annotated$('Int64', $core$$String$fromInt64(n));
};
_Extern_arity('String.join', 'src/Ext/String.js', 'join', 2, $core$$Ext$String$$.join);
var $core$$String$join$ = function (p0, p1) {
return _Extern_String('String.join', $core$$Ext$String$$.join(p0, _Arr_flat(p1)));
};
var $core$$String$join = F2($core$$String$join$);
var $core$$Inspect$brackets$ = function(render, xs) {
	return '[' + $core$$String$join$(', ', $core$$Array$map$(render, xs)) + ']';
};
var $core$$Inspect$brackets = F2($core$$Inspect$brackets$);
var $core$$Inspect$record = function(fields) {
	var $m0 = _Arr_len(fields) === 0;
	if ($m0) {
		return '{}';
	} else {
	}
	return '{ ' + $core$$String$join$(', ', $core$$Array$map$(function(entry) {
				return entry.name + ' = ' + entry.value;
			}, fields)) + ' }';
};
var $core$$String$offsetAfter$ = function(string, $1, n) {
	$t0$0:
	while (true) {
		var o = $1.a;
		var $m0 = $core$$Basics$le$sc4afa1f7$(n, 0);
		if ($m0) {
			return { $: 'Offset', a: o };
		} else {
		}
		var $temp$string = string,
		$temp$$1 = { $: 'Offset', a: _Str_next(string, o) },
		$temp$n = (n - 1) | 0;
		string = $temp$string;
		$1 = $temp$$1;
		n = $temp$n;
		continue $t0$0;
	}
};
var $core$$String$offsetAfter = F3($core$$String$offsetAfter$);
var $core$$String$offsetValue = function($0) {
	var o = $0.a;
	return o;
};
var $core$$String$popFirst = function(string) {
	var end = string.length;
	var $m0 = end === 0;
	if ($m0) {
		return $core$$Maybe$Nothing;
	} else {
	}
	return { $: 'Just', a: { first: string.codePointAt(0), rest: string.slice(_Str_next(string, 0), end) } };
};
var $core$$Inspect$hasTopLevelSpace$ = function(depth, quote, chars) {
	$t0$0:
	while (true) {
		var $m13 = $core$$String$popFirst(chars);
		if ($m13.$ === 'Nothing') {
			return false;
		} else {
		}
		var c = $m13.a.first;
		var rest = $m13.a.rest;
		if (quote.$ === 'Just') {
			var quoteChar = quote.a;
			var $m2 = $core$$Char$$i$Eq$Char$eq$(c, 92);
			if ($m2) {
				var $n0 = rest.length;
				var $m0 = $n0 === 0;
				if ($m0) {
					return false;
				} else {
				}
				var $n1 = { first: rest.codePointAt(0), rest: rest.slice(_Str_next(rest, 0), $n0) };
				var $temp$depth = depth,
				$temp$quote = quote,
				$temp$chars = $n1.rest;
				depth = $temp$depth;
				quote = $temp$quote;
				chars = $temp$chars;
				continue $t0$0;
			} else {
			}
			var $m1 = $core$$Char$$i$Eq$Char$eq$(c, quoteChar);
			if ($m1) {
				var $temp$depth = depth,
				$temp$quote = $core$$Maybe$Nothing,
				$temp$chars = rest;
				depth = $temp$depth;
				quote = $temp$quote;
				chars = $temp$chars;
				continue $t0$0;
			} else {
			}
			var $temp$depth = depth,
			$temp$quote = quote,
			$temp$chars = rest;
			depth = $temp$depth;
			quote = $temp$quote;
			chars = $temp$chars;
			continue $t0$0;
		} else {
		}
		$m12$9: {
			var $m3 = $core$$Char$$i$Eq$Char$eq$(c, 34);
			if ($m3) {
				var $m12 = true;
				break $m12$9;
			} else {
			}
			var $m12 = $core$$Char$$i$Eq$Char$eq$(c, 39);
			break $m12$9;
		}
		if ($m12) {
			var $temp$depth = depth,
			$temp$quote = { $: 'Just', a: c },
			$temp$chars = rest;
			depth = $temp$depth;
			quote = $temp$quote;
			chars = $temp$chars;
			continue $t0$0;
		} else {
		}
		$m11$9: {
			var $m5 = $core$$Char$$i$Eq$Char$eq$(c, 91);
			if ($m5) {
				var $m11 = true;
				break $m11$9;
			} else {
			}
			var $m4 = $core$$Char$$i$Eq$Char$eq$(c, 123);
			if ($m4) {
				var $m11 = true;
				break $m11$9;
			} else {
			}
			var $m11 = $core$$Char$$i$Eq$Char$eq$(c, 40);
			break $m11$9;
		}
		if ($m11) {
			var $temp$depth = (depth + 1) | 0,
			$temp$quote = $core$$Maybe$Nothing,
			$temp$chars = rest;
			depth = $temp$depth;
			quote = $temp$quote;
			chars = $temp$chars;
			continue $t0$0;
		} else {
		}
		$m10$9: {
			var $m7 = $core$$Char$$i$Eq$Char$eq$(c, 93);
			if ($m7) {
				var $m10 = true;
				break $m10$9;
			} else {
			}
			var $m6 = $core$$Char$$i$Eq$Char$eq$(c, 125);
			if ($m6) {
				var $m10 = true;
				break $m10$9;
			} else {
			}
			var $m10 = $core$$Char$$i$Eq$Char$eq$(c, 41);
			break $m10$9;
		}
		if ($m10) {
			var $temp$depth = (depth - 1) | 0,
			$temp$quote = $core$$Maybe$Nothing,
			$temp$chars = rest;
			depth = $temp$depth;
			quote = $temp$quote;
			chars = $temp$chars;
			continue $t0$0;
		} else {
		}
		$m9$9: {
			var $m8 = $core$$Char$$i$Eq$Char$eq$(c, 32);
			if ($m8) {
				var $m9 = depth === 0;
				break $m9$9;
			} else {
			}
			var $m9 = false;
			break $m9$9;
		}
		if ($m9) {
			return true;
		} else {
		}
		var $temp$depth = depth,
		$temp$quote = $core$$Maybe$Nothing,
		$temp$chars = rest;
		depth = $temp$depth;
		quote = $temp$quote;
		chars = $temp$chars;
		continue $t0$0;
	}
};
var $core$$Inspect$hasTopLevelSpace = F3($core$$Inspect$hasTopLevelSpace$);
var $core$$Inspect$arg = function(rendered) {
	var $m0 = $core$$Inspect$hasTopLevelSpace$(0, $core$$Maybe$Nothing, rendered);
	if ($m0) {
		return '(' + rendered + ')';
	} else {
	}
	return rendered;
};
var $core$$String$primLength = function($0) {
	return _Str_length($0);
};
var $core$$String$count = $core$$String$primLength;
var $core$$String$pushFirst$ = function(_char, string) {
	return _Str_fromCodepoints([ _char ]) + string;
};
var $core$$String$pushFirst = F2($core$$String$pushFirst$);
var $core$$String$fromChar = function(_char) {
	return $core$$String$pushFirst$(_char, '');
};
var $core$$String$slice$ = function(start, end, string) {
	var length = _Str_length(string);
	var clampIndex = function(i) {
		var $m0 = i < 0;
		if ($m0) {
			return $core$$Basics$max$s1b747c32$(0, (length + i) | 0);
		} else {
		}
		return $core$$Basics$min$sc2927dc1$(length, i);
	};
	var from = clampIndex(start);
	var to = clampIndex(end);
	var $m2 = $core$$Basics$le$sc4afa1f7$(to, from);
	if ($m2) {
		return '';
	} else {
	}
	var $m1 = length === string.length;
	if ($m1) {
		return string.slice(from, to);
	} else {
	}
	var fromOffset = $core$$String$offsetAfter$(string, { $: 'Offset', a: 0 }, from);
	var toOffset = $core$$String$offsetAfter$(string, fromOffset, (to - from) | 0);
	return string.slice($core$$String$offsetValue(fromOffset), $core$$String$offsetValue(toOffset));
};
var $core$$String$slice = F3($core$$String$slice$);
var $core$$Inspect$hexDigit = function(n) {
	return $core$$String$slice$(n, (n + 1) | 0, '0123456789ABCDEF');
};
var $core$$Inspect$hex = function(n) {
	var $m0 = n < 16;
	if ($m0) {
		return $core$$Inspect$hexDigit(n);
	} else {
	}
	return $core$$Inspect$hex($core$$Bitwise$$i$Bits$Int$shiftRightZfBy$(4, n)) + $core$$Inspect$hexDigit(n & 15);
};
var $core$$String$dropFirst$ = function(n, string) {
	var $m0 = n < 1;
	if ($m0) {
		return string;
	} else {
	}
	return $core$$String$slice$(n, _Str_length(string), string);
};
var $core$$String$dropFirst = F2($core$$String$dropFirst$);
var $core$$String$dropLast$ = function(n, string) {
	var $m0 = n < 1;
	if ($m0) {
		return string;
	} else {
	}
	return $core$$String$slice$(0, (-n) | 0, string);
};
var $core$$String$dropLast = F2($core$$String$dropLast$);
var $core$$String$startsWith$ = function(sub, string) {
	var width = sub.length;
	var $m0 = $core$$Basics$le$sc4afa1f7$(width, string.length);
	if ($m0) {
		return string.slice(0, width) === sub;
	} else {
	}
	return false;
};
var $core$$String$startsWith = F2($core$$String$startsWith$);
var $core$$Inspect$unannotated$ = function(tipe, rendered) {
	if (tipe.$ === 'Just') {
		var t = tipe.a;
		var suffix = ' : ' + t + ')';
		$m1$9: {
			var $m0 = $core$$String$startsWith$('(', rendered);
			if ($m0) {
				var $m1 = $core$$String$endsWith$(suffix, rendered);
				break $m1$9;
			} else {
			}
			var $m1 = false;
			break $m1$9;
		}
		if ($m1) {
			var $q254 = $core$$String$dropFirst$(1, rendered);
			return $core$$String$dropLast$($core$$String$count(suffix), $q254);
		} else {
		}
		return rendered;
	} else {
	}
	return rendered;
};
var $core$$Inspect$unannotated = F2($core$$Inspect$unannotated$);
var $core$$Inspect$$i$Inspect$Array$inspect$s4caf42f8 = function(xs) {
	var $m0 = $core$$Array$isEmpty(xs);
	if ($m0) {
		return '[]';
	} else {
	}
	var $n2 = 'Array ' + $core$$Inspect$arg('Int64');
	var $n3 = $core$$Inspect$$i$Inspect$Int64$inspectAnnotation($core$$Inspect$element($core$$Inspect$proxyOf(xs)));
	return $core$$Inspect$annotated$($n2, $core$$Inspect$brackets$(function($n4) {
				return $core$$Inspect$unannotated$($n3, $core$$Inspect$$i$Inspect$Int64$inspect($n4));
			}, xs));
};
var $core$$String$toArray = function(string) {
	return _ArrayPrim_trToArray(function () {
			var $n0 = $core$$Array$Builder$pushLast;
			var $n1 = $core$$Array$Builder$empty(0);
			return _Str_foldl(string, $n1, $n0);
		}());
};
var $core$$Task$andThen$ = function($0, $1) {
	return _TaskPrim_andThen($0, $1);
};
var $core$$Task$andThen = F2($core$$Task$andThen$);
var $core$$Task$map$ = function($0, $1) {
	return _TaskPrim_map($0, $1);
};
var $core$$Task$map = F2($core$$Task$map$);
var $core$$Task$onError$ = function($0, $1) {
	return _TaskPrim_onError($0, $1);
};
var $core$$Task$onError = F2($core$$Task$onError$);
var $core$$Task$race$ = function($0, $1) {
	return _TaskPrim_race($0, $1);
};
var $core$$Task$race = F2($core$$Task$race$);
var $core$$Unicode$Lookup$asciiBit$ = function(code, bits) {
	word$9: {
		var $m2 = code < 32;
		if ($m2) {
			var word = bits.w0;
			break word$9;
		} else {
		}
		var $m1 = code < 64;
		if ($m1) {
			var word = bits.w1;
			break word$9;
		} else {
		}
		var $m0 = code < 96;
		if ($m0) {
			var word = bits.w2;
			break word$9;
		} else {
		}
		var word = bits.w3;
		break word$9;
	}
	return ($core$$Bitwise$$i$Bits$Int$shiftRightBy$(code & 31, word) & 1) === 1;
};
var $core$$Unicode$Lookup$asciiBit = F2($core$$Unicode$Lookup$asciiBit$);
var $core$$Unicode$Lookup$halve$ = function(code, table, stride, low, high) {
	$t0$0:
	while (true) {
		var $m10 = high < low;
		if ($m10) {
			return -1;
		} else {
		}
		var mid = (low + $core$$Basics$$i$Integral$Int$idiv$((high - low) | 0, 2)) | 0;
		var at = Math.imul(mid, stride);
		var $n4 = _Arr_len(table);
		$n5$9: {
			var $m0 = at < 0;
			if ($m0) {
				var $n5 = ($n4 + at) | 0;
				break $n5$9;
			} else {
			}
			var $n5 = at;
			break $n5$9;
		}
		$m9$9: {
			var $m1 = $n5 < 0;
			if ($m1) {
				var $m9 = true;
				break $m9$9;
			} else {
			}
			var $m9 = !($n5 < $n4);
			break $m9$9;
		}
		if ($m9) {
			return -1;
		} else {
		}
		var $n6 = _Arr_get(table, $n5);
		var $m8 = code < $n6;
		if ($m8) {
			var $temp$code = code,
			$temp$table = table,
			$temp$stride = stride,
			$temp$low = low,
			$temp$high = (mid - 1) | 0;
			code = $temp$code;
			table = $temp$table;
			stride = $temp$stride;
			low = $temp$low;
			high = $temp$high;
			continue $t0$0;
		} else {
		}
		var $m7 = stride === 1;
		if ($m7) {
			var $m2 = $n6 < code;
			if ($m2) {
				var $temp$code = code,
				$temp$table = table,
				$temp$stride = stride,
				$temp$low = (mid + 1) | 0,
				$temp$high = high;
				code = $temp$code;
				table = $temp$table;
				stride = $temp$stride;
				low = $temp$low;
				high = $temp$high;
				continue $t0$0;
			} else {
			}
			return mid;
		} else {
		}
		var $n7 = (at + 1) | 0;
		var $n8 = _Arr_len(table);
		$n9$9: {
			var $m3 = $n7 < 0;
			if ($m3) {
				var $n9 = ($n8 + $n7) | 0;
				break $n9$9;
			} else {
			}
			var $n9 = $n7;
			break $n9$9;
		}
		$m6$9: {
			var $m4 = $n9 < 0;
			if ($m4) {
				var $m6 = true;
				break $m6$9;
			} else {
			}
			var $m6 = !($n9 < $n8);
			break $m6$9;
		}
		if ($m6) {
			return -1;
		} else {
		}
		var $n10 = _Arr_get(table, $n9);
		var $m5 = $n10 < code;
		if ($m5) {
			var $temp$code = code,
			$temp$table = table,
			$temp$stride = stride,
			$temp$low = (mid + 1) | 0,
			$temp$high = high;
			code = $temp$code;
			table = $temp$table;
			stride = $temp$stride;
			low = $temp$low;
			high = $temp$high;
			continue $t0$0;
		} else {
		}
		return mid;
	}
};
var $core$$Unicode$Lookup$halve = F5($core$$Unicode$Lookup$halve$);
var $core$$Unicode$Lookup$inRanges$ = function(code, table) {
	return $core$$Basics$ge$sf0447c9e$($core$$Unicode$Lookup$halve$(code, table, 2, 0, ($core$$Basics$$i$Integral$Int$idiv$(_Arr_len(table), 2) - 1) | 0), 0);
};
var $core$$Unicode$Lookup$inRanges = F2($core$$Unicode$Lookup$inRanges$);
var $core$$Unicode$Tables$nonPrintableAscii = { w0: -1, w1: 0, w2: 0, w3: -2147483648 };
var $core$$Unicode$Tables$nonPrintableRanges = [ 0, 31, 127, 160, 173, 173, 888, 889, 896, 899, 907, 907, 909, 909, 930, 930, 1328, 1328, 1367, 1367, 1424, 1424, 1482, 1487, 1515, 1518, 1525, 1541, 1564, 1564, 1757, 1757, 1806, 1807, 1867, 1868, 1970, 1983, 2043, 2044, 2094, 2095, 2111, 2111, 2140, 2141, 2143, 2143, 2155, 2159, 2192, 2198, 2274, 2274, 2436, 2436, 2445, 2446, 2449, 2450, 2473, 2473, 2481, 2481, 2483, 2485, 2490, 2491, 2501, 2502, 2505, 2506, 2511, 2518, 2520, 2523, 2526, 2526, 2532, 2533, 2559, 2560, 2564, 2564, 2571, 2574, 2577, 2578, 2601, 2601, 2609, 2609, 2612, 2612, 2615, 2615, 2618, 2619, 2621, 2621, 2627, 2630, 2633, 2634, 2638, 2640, 2642, 2648, 2653, 2653, 2655, 2661, 2679, 2688, 2692, 2692, 2702, 2702, 2706, 2706, 2729, 2729, 2737, 2737, 2740, 2740, 2746, 2747, 2758, 2758, 2762, 2762, 2766, 2767, 2769, 2783, 2788, 2789, 2802, 2808, 2816, 2816, 2820, 2820, 2829, 2830, 2833, 2834, 2857, 2857, 2865, 2865, 2868, 2868, 2874, 2875, 2885, 2886, 2889, 2890, 2894, 2898, 2904, 2907, 2910, 2910, 2916, 2917, 2936, 2945, 2948, 2948, 2955, 2957, 2961, 2961, 2966, 2968, 2971, 2971, 2973, 2973, 2976, 2978, 2981, 2983, 2987, 2989, 3002, 3005, 3011, 3013, 3017, 3017, 3022, 3023, 3025, 3030, 3032, 3045, 3067, 3071, 3085, 3085, 3089, 3089, 3113, 3113, 3130, 3131, 3141, 3141, 3145, 3145, 3150, 3156, 3159, 3159, 3163, 3163, 3166, 3167, 3172, 3173, 3184, 3190, 3213, 3213, 3217, 3217, 3241, 3241, 3252, 3252, 3258, 3259, 3269, 3269, 3273, 3273, 3278, 3284, 3287, 3291, 3295, 3295, 3300, 3301, 3312, 3312, 3316, 3327, 3341, 3341, 3345, 3345, 3397, 3397, 3401, 3401, 3408, 3411, 3428, 3429, 3456, 3456, 3460, 3460, 3479, 3481, 3506, 3506, 3516, 3516, 3518, 3519, 3527, 3529, 3531, 3534, 3541, 3541, 3543, 3543, 3552, 3557, 3568, 3569, 3573, 3584, 3643, 3646, 3676, 3712, 3715, 3715, 3717, 3717, 3723, 3723, 3748, 3748, 3750, 3750, 3774, 3775, 3781, 3781, 3783, 3783, 3791, 3791, 3802, 3803, 3808, 3839, 3912, 3912, 3949, 3952, 3992, 3992, 4029, 4029, 4045, 4045, 4059, 4095, 4294, 4294, 4296, 4300, 4302, 4303, 4681, 4681, 4686, 4687, 4695, 4695, 4697, 4697, 4702, 4703, 4745, 4745, 4750, 4751, 4785, 4785, 4790, 4791, 4799, 4799, 4801, 4801, 4806, 4807, 4823, 4823, 4881, 4881, 4886, 4887, 4955, 4956, 4989, 4991, 5018, 5023, 5110, 5111, 5118, 5119, 5760, 5760, 5789, 5791, 5881, 5887, 5910, 5918, 5943, 5951, 5972, 5983, 5997, 5997, 6001, 6001, 6004, 6015, 6110, 6111, 6122, 6127, 6138, 6143, 6158, 6158, 6170, 6175, 6265, 6271, 6315, 6319, 6390, 6399, 6431, 6431, 6444, 6447, 6460, 6463, 6465, 6467, 6510, 6511, 6517, 6527, 6572, 6575, 6602, 6607, 6619, 6621, 6684, 6685, 6751, 6751, 6781, 6782, 6794, 6799, 6810, 6815, 6830, 6831, 6897, 6911, 6989, 6989, 7156, 7163, 7224, 7226, 7242, 7244, 7307, 7311, 7355, 7356, 7368, 7375, 7419, 7423, 7958, 7959, 7966, 7967, 8006, 8007, 8014, 8015, 8024, 8024, 8026, 8026, 8028, 8028, 8030, 8030, 8062, 8063, 8117, 8117, 8133, 8133, 8148, 8149, 8156, 8156, 8176, 8177, 8181, 8181, 8191, 8207, 8232, 8239, 8287, 8303, 8306, 8307, 8389, 8399, 8433, 8447, 8588, 8591, 9258, 9279, 9291, 9311, 11124, 11125, 11508, 11512, 11558, 11558, 11560, 11564, 11566, 11567, 11624, 11630, 11633, 11646, 11671, 11679, 11687, 11687, 11695, 11695, 11703, 11703, 11711, 11711, 11719, 11719, 11727, 11727, 11735, 11735, 11743, 11743, 11870, 11871, 11876, 11903, 11930, 11930, 12020, 12031, 12246, 12271, 12288, 12288, 12352, 12352, 12439, 12440, 12544, 12548, 12592, 12592, 12687, 12687, 12774, 12782, 12831, 12831, 42125, 42127, 42183, 42191, 42540, 42559, 42744, 42751, 42974, 42977, 42979, 42992, 43053, 43055, 43066, 43071, 43128, 43135, 43206, 43213, 43226, 43231, 43348, 43358, 43389, 43391, 43470, 43470, 43482, 43485, 43519, 43519, 43575, 43583, 43598, 43599, 43610, 43611, 43715, 43738, 43767, 43776, 43783, 43784, 43791, 43792, 43799, 43807, 43815, 43815, 43823, 43823, 43886, 43887, 44014, 44015, 44026, 44031, 55204, 55215, 55239, 55242, 55292, 63743, 64110, 64111, 64218, 64255, 64263, 64274, 64280, 64284, 64311, 64311, 64317, 64317, 64319, 64319, 64322, 64322, 64325, 64325, 64976, 65007, 65050, 65055, 65107, 65107, 65127, 65127, 65132, 65135, 65141, 65141, 65277, 65280, 65471, 65473, 65480, 65481, 65488, 65489, 65496, 65497, 65501, 65503, 65511, 65511, 65519, 65531, 65534, 65535, 65548, 65548, 65575, 65575, 65595, 65595, 65598, 65598, 65614, 65615, 65630, 65663, 65787, 65791, 65795, 65798, 65844, 65846, 65935, 65935, 65949, 65951, 65953, 65999, 66046, 66175, 66205, 66207, 66257, 66271, 66300, 66303, 66340, 66348, 66379, 66383, 66427, 66431, 66462, 66462, 66500, 66503, 66518, 66559, 66718, 66719, 66730, 66735, 66772, 66775, 66812, 66815, 66856, 66863, 66916, 66926, 66939, 66939, 66955, 66955, 66963, 66963, 66966, 66966, 66978, 66978, 66994, 66994, 67002, 67002, 67005, 67007, 67060, 67071, 67383, 67391, 67414, 67423, 67432, 67455, 67462, 67462, 67505, 67505, 67520, 67583, 67590, 67591, 67593, 67593, 67638, 67638, 67641, 67643, 67645, 67646, 67670, 67670, 67743, 67750, 67760, 67807, 67827, 67827, 67830, 67834, 67868, 67870, 67898, 67902, 67930, 67967, 68024, 68027, 68048, 68049, 68100, 68100, 68103, 68107, 68116, 68116, 68120, 68120, 68150, 68151, 68155, 68158, 68169, 68175, 68185, 68191, 68256, 68287, 68327, 68330, 68343, 68351, 68406, 68408, 68438, 68439, 68467, 68471, 68498, 68504, 68509, 68520, 68528, 68607, 68681, 68735, 68787, 68799, 68851, 68857, 68904, 68911, 68922, 68927, 68966, 68968, 68998, 69005, 69008, 69215, 69247, 69247, 69290, 69290, 69294, 69295, 69298, 69313, 69320, 69320, 69359, 69359, 69416, 69423, 69466, 69487, 69514, 69551, 69580, 69599, 69623, 69631, 69710, 69713, 69750, 69758, 69821, 69821, 69827, 69839, 69865, 69871, 69882, 69887, 69941, 69941, 69960, 69967, 70007, 70015, 70112, 70112, 70133, 70143, 70162, 70162, 70210, 70271, 70279, 70279, 70281, 70281, 70286, 70286, 70302, 70302, 70314, 70319, 70379, 70383, 70394, 70399, 70404, 70404, 70413, 70414, 70417, 70418, 70441, 70441, 70449, 70449, 70452, 70452, 70458, 70458, 70469, 70470, 70473, 70474, 70478, 70479, 70481, 70486, 70488, 70492, 70500, 70501, 70509, 70511, 70517, 70527, 70538, 70538, 70540, 70541, 70543, 70543, 70582, 70582, 70593, 70593, 70595, 70596, 70598, 70598, 70603, 70603, 70614, 70614, 70617, 70624, 70627, 70655, 70748, 70748, 70754, 70783, 70856, 70863, 70874, 71039, 71094, 71095, 71134, 71167, 71237, 71247, 71258, 71263, 71277, 71295, 71354, 71359, 71370, 71375, 71396, 71423, 71451, 71452, 71468, 71471, 71495, 71679, 71740, 71839, 71923, 71934, 71943, 71944, 71946, 71947, 71956, 71956, 71959, 71959, 71990, 71990, 71993, 71994, 72007, 72015, 72026, 72095, 72104, 72105, 72152, 72153, 72165, 72191, 72264, 72271, 72355, 72367, 72441, 72447, 72459, 72543, 72552, 72639, 72674, 72687, 72698, 72703, 72713, 72713, 72759, 72759, 72774, 72783, 72813, 72815, 72848, 72849, 72872, 72872, 72887, 72959, 72967, 72967, 72970, 72970, 73015, 73017, 73019, 73019, 73022, 73022, 73032, 73039, 73050, 73055, 73062, 73062, 73065, 73065, 73103, 73103, 73106, 73106, 73113, 73119, 73130, 73135, 73180, 73183, 73194, 73199, 73202, 73439, 73465, 73471, 73489, 73489, 73531, 73533, 73563, 73647, 73649, 73663, 73714, 73726, 74650, 74751, 75076, 75087, 75399, 77711, 77811, 77823, 78896, 78911, 78934, 78943, 82939, 82943, 83527, 90367, 90426, 92159, 92729, 92735, 92767, 92767, 92778, 92781, 92863, 92863, 92874, 92879, 92910, 92911, 92918, 92927, 92998, 93007, 93018, 93018, 93026, 93026, 93048, 93052, 93072, 93503, 93562, 93759, 93851, 93855, 93881, 93882, 93908, 93951, 94027, 94030, 94088, 94094, 94112, 94175, 94181, 94191, 94199, 94207, 101595, 101630, 101665, 101759, 101875, 101887, 102802, 102815, 102867, 110575, 110580, 110580, 110588, 110588, 110591, 110591, 110889, 110897, 110899, 110927, 110931, 110932, 110934, 110947, 110953, 110959, 111356, 113663, 113771, 113775, 113789, 113791, 113801, 113807, 113818, 113819, 113824, 117759, 118013, 118015, 118452, 118457, 118481, 118481, 118485, 118492, 118526, 118527, 118574, 118575, 118599, 118607, 118724, 118783, 119030, 119039, 119155, 119162, 119366, 119375, 119426, 119487, 119508, 119519, 119540, 119551, 119639, 119647, 119673, 119807, 119893, 119893, 119965, 119965, 119968, 119969, 119971, 119972, 119975, 119976, 119981, 119981, 119994, 119994, 119996, 119996, 120004, 120004, 120070, 120070, 120075, 120076, 120085, 120085, 120093, 120093, 120122, 120122, 120127, 120127, 120133, 120133, 120135, 120137, 120145, 120145, 120487, 120487, 120780, 120781, 121484, 121498, 121504, 121504, 121520, 121599, 121629, 122623, 122754, 122767, 122775, 122828, 122887, 122887, 122905, 122906, 122914, 122914, 122917, 122917, 122923, 122927, 122990, 123022, 123024, 123135, 123181, 123183, 123198, 123199, 123210, 123213, 123216, 123535, 123567, 123583, 123642, 123646, 123648, 124111, 124154, 124367, 124411, 124414, 124416, 124607, 124639, 124639, 124662, 124669, 124672, 124895, 124903, 124903, 124908, 124908, 124911, 124911, 124927, 124927, 125125, 125126, 125143, 125183, 125260, 125263, 125274, 125277, 125280, 126064, 126133, 126208, 126270, 126463, 126468, 126468, 126496, 126496, 126499, 126499, 126501, 126502, 126504, 126504, 126515, 126515, 126520, 126520, 126522, 126522, 126524, 126529, 126531, 126534, 126536, 126536, 126538, 126538, 126540, 126540, 126544, 126544, 126547, 126547, 126549, 126550, 126552, 126552, 126554, 126554, 126556, 126556, 126558, 126558, 126560, 126560, 126563, 126563, 126565, 126566, 126571, 126571, 126579, 126579, 126584, 126584, 126589, 126589, 126591, 126591, 126602, 126602, 126620, 126624, 126628, 126628, 126634, 126634, 126652, 126703, 126706, 126975, 127020, 127023, 127124, 127135, 127151, 127152, 127168, 127168, 127184, 127184, 127222, 127231, 127407, 127461, 127491, 127503, 127548, 127551, 127561, 127567, 127570, 127583, 127590, 127743, 128730, 128731, 128749, 128751, 128765, 128767, 128988, 128991, 129004, 129007, 129036, 129039, 129096, 129103, 129114, 129119, 129160, 129167, 129198, 129199, 129212, 129215, 129218, 129231, 129241, 129279, 129624, 129631, 129646, 129647, 129661, 129663, 129735, 129735, 129737, 129739, 129758, 129758, 129772, 129774, 129787, 129791, 129939, 129939, 130043, 131071, 173792, 173823, 178207, 178207, 183982, 183983, 191457, 191471, 192094, 194559, 195102, 196607, 201547, 201551, 210042, 249855, 261184, 917759, 918000, 1114111 ];
var $core$$Unicode$Lookup$isNonPrintable = function(c) {
	var code = c;
	var $m0 = code < 128;
	if ($m0) {
		return $core$$Unicode$Lookup$asciiBit$(code, $core$$Unicode$Tables$nonPrintableAscii);
	} else {
	}
	return $core$$Unicode$Lookup$inRanges$(code, $core$$Unicode$Tables$nonPrintableRanges);
};
var $core$$Inspect$escape$ = function(quote, c) {
	var $m5 = $core$$Char$$i$Eq$Char$eq$(c, 92);
	if ($m5) {
		return '\\\\';
	} else {
	}
	var $m4 = $core$$Char$$i$Eq$Char$eq$(c, quote);
	if ($m4) {
		return '\\' + $core$$String$fromChar(c);
	} else {
	}
	var $m3 = $core$$Char$$i$Eq$Char$eq$(c, 10);
	if ($m3) {
		return '\\n';
	} else {
	}
	var $m2 = $core$$Char$$i$Eq$Char$eq$(c, 13);
	if ($m2) {
		return '\\r';
	} else {
	}
	var $m1 = $core$$Char$$i$Eq$Char$eq$(c, 9);
	if ($m1) {
		return '\\t';
	} else {
	}
	var $m0 = $core$$Unicode$Lookup$isNonPrintable(c);
	if ($m0) {
		return '\\u{' + $core$$Inspect$hex(c) + '}';
	} else {
	}
	return $core$$String$fromChar(c);
};
var $core$$Inspect$escape = F2($core$$Inspect$escape$);
var $core$$Inspect$$i$Inspect$String$inspect = function(s) {
	return '"' + $core$$String$join$('', $core$$Array$map$(function(c) {
				return $core$$Inspect$escape$(34, c);
			}, $core$$String$toArray(s))) + '"';
};
var $core$$Inspect$$i$Inspect$Array$inspect$s1793c5fe = function(xs) {
	var $m0 = $core$$Array$isEmpty(xs);
	if ($m0) {
		return '[]';
	} else {
	}
	return $core$$Inspect$brackets$(function($n2) {
			return $core$$Inspect$$i$Inspect$String$inspect($n2);
		}, xs);
};
var $app$$Case$run = function(write) {
	var say = function(text) {
		return _TaskPrim_onError($core$$Basics$never, write(text));
	};
	var section = F2(function(name, task) {
			return _TaskPrim_andThen(function($0) {
					return task;
				}, write('-- ' + name));
		});
	var caught = function(task) {
		return _TaskPrim_onError($core$$Basics$never, _TaskPrim_onError(function(error) {
					return say('caught: ' + error);
				}, _TaskPrim_map(function($0) {
						return {  };
					}, task)));
	};
	return _TaskPrim_andThen(function($0) {
			return A2(section, 'a Promise adapted', _TaskPrim_andThen(say, $app$$Case$viaPromise('then')));
		}, _TaskPrim_andThen(function($0) {
				return A2(section, 'a {} result', _TaskPrim_andThen(function(unit) {
							return say($core$$Inspect$record([  ]));
						}, $app$$Case$ignored));
			}, _TaskPrim_andThen(function($0) {
					return _TaskPrim_andThen(function(names) {
							return say('cancelled: ' + $core$$Inspect$$i$Inspect$Array$inspect$s1793c5fe(names));
						}, $app$$Case$cancelled);
				}, _TaskPrim_andThen(function($0) {
						return A2(section, 'cancelled by race', caught(_TaskPrim_race($app$$Case$block('the loser'), [ $app$$Case$failLater('the deadline') ])));
					}, _TaskPrim_andThen(function($0) {
							return A2(section, 'fails on a later turn', caught($app$$Case$failLater('late')));
						}, _TaskPrim_andThen(function($0) {
								return A2(section, 'no arguments, performed twice', _TaskPrim_andThen(function(t) {
											return _TaskPrim_andThen(function(u) {
													return say($core$$Inspect$$i$Inspect$Array$inspect$s4caf42f8([ t, u ]));
												}, $app$$Case$now);
										}, $app$$Case$now));
							}, A2(section, 'completes inside the call', _TaskPrim_andThen(function(n) {
										return say($core$$Inspect$$i$Inspect$Int$inspect(n));
									}, $app$$Case$double(21)))))))));
};
var $app$$Harness$Runner$main = $app$$Case$run(function(text) {
		return $core$$Console$write(text + '\n');
	});
_Program_export({'Harness':{'Runner':{'init':_TaskPrim_runMain($app$$Harness$Runner$main)}}});}(this.module ? this.module.exports : this));