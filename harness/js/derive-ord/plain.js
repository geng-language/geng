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

var $core$$Basics$LT = { $: 'LT' };
var $core$$Basics$EQ = { $: 'EQ' };
var $core$$Basics$GT = { $: 'GT' };
var $app$$Case$Red = { $: 'Red' };
var $app$$Case$Green = { $: 'Green' };
var $app$$Case$Blue = { $: 'Blue' };
var $app$$Case$Pair = function (a) {
	return { $: 'Pair', a: a };
};
var $app$$Case$Dot = { $: 'Dot' };
var $app$$Case$Line = function (record) {
	return { $: 'Line', a: record.a, b: record.b };
};
var $app$$Case$Named = function (record) {
	return { $: 'Named', name: record.name, size: record.size };
};
var $core$$Dict$RBNode_gren_builtin = function (record) {
	return { $: 'RBNode_gren_builtin', color: record.color, key: record.key, left: record.left, right: record.right, value: record.value };
};
var $core$$Dict$RBEmpty_gren_builtin = { $: 'RBEmpty_gren_builtin' };
var $core$$Dict$Red = { $: 'Red' };
var $core$$Dict$Black = { $: 'Black' };
var $core$$Maybe$Just = function (a) {
	return { $: 'Just', a: a };
};
var $core$$Maybe$Nothing = { $: 'Nothing' };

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
var $core$$Array$mergeRuns$ = function(fn, src, dst, i, mid, j, hi, out) {
	$t0$0:
	while (true) {
		var $m3 = i < mid;
		if ($m3) {
			var $m1 = j < hi;
			if ($m1) {
				var left = _ArrayPrim_trGet(src, i);
				var right = _ArrayPrim_trGet(src, j);
				var $m0 = A2(fn, right, left);
				if ($m0.$ === 'LT') {
					var $temp$fn = fn,
					$temp$src = src,
					$temp$dst = _ArrayPrim_trSet(dst, out, right),
					$temp$i = i,
					$temp$mid = mid,
					$temp$j = (j + 1) | 0,
					$temp$hi = hi,
					$temp$out = (out + 1) | 0;
					fn = $temp$fn;
					src = $temp$src;
					dst = $temp$dst;
					i = $temp$i;
					mid = $temp$mid;
					j = $temp$j;
					hi = $temp$hi;
					out = $temp$out;
					continue $t0$0;
				} else {
				}
				var $temp$fn = fn,
				$temp$src = src,
				$temp$dst = _ArrayPrim_trSet(dst, out, left),
				$temp$i = (i + 1) | 0,
				$temp$mid = mid,
				$temp$j = j,
				$temp$hi = hi,
				$temp$out = (out + 1) | 0;
				fn = $temp$fn;
				src = $temp$src;
				dst = $temp$dst;
				i = $temp$i;
				mid = $temp$mid;
				j = $temp$j;
				hi = $temp$hi;
				out = $temp$out;
				continue $t0$0;
			} else {
			}
			var $temp$fn = fn,
			$temp$src = src,
			$temp$dst = _ArrayPrim_trSet(dst, out, _ArrayPrim_trGet(src, i)),
			$temp$i = (i + 1) | 0,
			$temp$mid = mid,
			$temp$j = j,
			$temp$hi = hi,
			$temp$out = (out + 1) | 0;
			fn = $temp$fn;
			src = $temp$src;
			dst = $temp$dst;
			i = $temp$i;
			mid = $temp$mid;
			j = $temp$j;
			hi = $temp$hi;
			out = $temp$out;
			continue $t0$0;
		} else {
		}
		var $m2 = j < hi;
		if ($m2) {
			var $temp$fn = fn,
			$temp$src = src,
			$temp$dst = _ArrayPrim_trSet(dst, out, _ArrayPrim_trGet(src, j)),
			$temp$i = i,
			$temp$mid = mid,
			$temp$j = (j + 1) | 0,
			$temp$hi = hi,
			$temp$out = (out + 1) | 0;
			fn = $temp$fn;
			src = $temp$src;
			dst = $temp$dst;
			i = $temp$i;
			mid = $temp$mid;
			j = $temp$j;
			hi = $temp$hi;
			out = $temp$out;
			continue $t0$0;
		} else {
		}
		return dst;
	}
};
var $core$$Array$mergeRuns = F8($core$$Array$mergeRuns$);
var $core$$Array$mergePass$ = function(fn, src, dst, lo, width, len) {
	$t0$0:
	while (true) {
		var $m2 = lo < len;
		if ($m2) {
			$n1$9: {
				var $m0 = width < ((len - lo) | 0);
				if ($m0) {
					var $n1 = (lo + width) | 0;
					break $n1$9;
				} else {
				}
				var $n1 = len;
				break $n1$9;
			}
			$n2$9: {
				var $m1 = width < ((len - $n1) | 0);
				if ($m1) {
					var $n2 = ($n1 + width) | 0;
					break $n2$9;
				} else {
				}
				var $n2 = len;
				break $n2$9;
			}
			var $temp$fn = fn,
			$temp$src = src,
			$temp$dst = $core$$Array$mergeRuns$(fn, src, dst, lo, $n1, $n1, $n2, lo),
			$temp$lo = $n2,
			$temp$width = width,
			$temp$len = len;
			fn = $temp$fn;
			src = $temp$src;
			dst = $temp$dst;
			lo = $temp$lo;
			width = $temp$width;
			len = $temp$len;
			continue $t0$0;
		} else {
		}
		return dst;
	}
};
var $core$$Array$mergePass = F6($core$$Array$mergePass$);
var $core$$Array$runEnd$ = function(fn, array, at, len) {
	$t0$0:
	while (true) {
		var $m1 = at < len;
		if ($m1) {
			var $m0 = A2(fn, _Arr_get(array, at), _Arr_get(array, (at - 1) | 0));
			if ($m0.$ === 'LT') {
				return at;
			} else {
			}
			var $temp$fn = fn,
			$temp$array = array,
			$temp$at = (at + 1) | 0,
			$temp$len = len;
			fn = $temp$fn;
			array = $temp$array;
			at = $temp$at;
			len = $temp$len;
			continue $t0$0;
		} else {
		}
		return len;
	}
};
var $core$$Array$runEnd = F4($core$$Array$runEnd$);
var $core$$Array$sortPasses$ = function(fn, src, dst, width, len) {
	$t0$0:
	while (true) {
		var $m1 = width < len;
		if ($m1) {
			var $n1 = $core$$Array$mergePass$(fn, src, dst, 0, width, len);
			var $m0 = width < ((len - width) | 0);
			if ($m0) {
				var $temp$fn = fn,
				$temp$src = $n1,
				$temp$dst = src,
				$temp$width = (width + width) | 0,
				$temp$len = len;
				fn = $temp$fn;
				src = $temp$src;
				dst = $temp$dst;
				width = $temp$width;
				len = $temp$len;
				continue $t0$0;
			} else {
			}
			return $n1;
		} else {
		}
		return src;
	}
};
var $core$$Array$sortPasses = F5($core$$Array$sortPasses$);
var $core$$Array$sortWith$ = function(fn, array) {
	var len = _Arr_len(array);
	var $m1 = len < 2;
	if ($m1) {
		return array;
	} else {
	}
	var $m0 = $core$$Array$runEnd$(fn, array, 1, len) < len;
	if ($m0) {
		return _ArrayPrim_trToArray($core$$Array$sortPasses$(fn, _ArrayPrim_trFromArray(array), _ArrayPrim_trFromArray(array), 1, len));
	} else {
	}
	return array;
};
var $core$$Array$sortWith = F2($core$$Array$sortWith$);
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
var $core$$Basics$$i$Ord$Bool$compare$ = function(a, b) {
	if (a) {
		if (b) {
			return $core$$Basics$EQ;
		} else {
		}
		return $core$$Basics$GT;
	} else {
	}
	if (b) {
		return $core$$Basics$LT;
	} else {
	}
	return $core$$Basics$EQ;
};
var $core$$Basics$$i$Ord$Bool$compare = F2($core$$Basics$$i$Ord$Bool$compare$);
var $core$$Basics$$i$Ord$Int$compare$ = function(a, b) {
	var $m1 = a < b;
	if ($m1) {
		return $core$$Basics$LT;
	} else {
	}
	var $m0 = b < a;
	if ($m0) {
		return $core$$Basics$GT;
	} else {
	}
	return $core$$Basics$EQ;
};
var $core$$Basics$$i$Ord$Int$compare = F2($core$$Basics$$i$Ord$Int$compare$);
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
var $core$$Basics$not = function(bool) {
	if (bool) {
		return false;
	} else {
	}
	return true;
};
var $core$$Array$compareFrom$s4fc44876$ = function(index, a, b) {
	$t0$0:
	while (true) {
		var $n6 = _Arr_len(a);
		$n7$9: {
			var $m0 = index < 0;
			if ($m0) {
				var $n7 = ($n6 + index) | 0;
				break $n7$9;
			} else {
			}
			var $n7 = index;
			break $n7$9;
		}
		$m8$9: {
			var $m1 = $n7 < 0;
			if ($m1) {
				var $m8 = true;
				break $m8$9;
			} else {
			}
			var $m8 = !($n7 < $n6);
			break $m8$9;
		}
		if ($m8) {
			var $n8 = _Arr_len(b);
			$n9$9: {
				var $m2 = index < 0;
				if ($m2) {
					var $n9 = ($n8 + index) | 0;
					break $n9$9;
				} else {
				}
				var $n9 = index;
				break $n9$9;
			}
			$m4$9: {
				var $m3 = $n9 < 0;
				if ($m3) {
					var $m4 = true;
					break $m4$9;
				} else {
				}
				var $m4 = !($n9 < $n8);
				break $m4$9;
			}
			if ($m4) {
				return $core$$Basics$EQ;
			} else {
			}
			return $core$$Basics$LT;
		} else {
		}
		var $n12 = _Arr_len(b);
		$n13$9: {
			var $m5 = index < 0;
			if ($m5) {
				var $n13 = ($n12 + index) | 0;
				break $n13$9;
			} else {
			}
			var $n13 = index;
			break $n13$9;
		}
		$m7$9: {
			var $m6 = $n13 < 0;
			if ($m6) {
				var $m7 = true;
				break $m7$9;
			} else {
			}
			var $m7 = !($n13 < $n12);
			break $m7$9;
		}
		if ($m7) {
			return $core$$Basics$GT;
		} else {
		}
		var $n11 = _Arr_get(a, $n7);
		var $n14 = _Arr_get(b, $n13);
		if ($n11.$ === 'Red') {
			if ($n14.$ === 'Red') {
				var $temp$index = (index + 1) | 0,
				$temp$a = a,
				$temp$b = b;
				index = $temp$index;
				a = $temp$a;
				b = $temp$b;
				continue $t0$0;
			} else {
			}
			return $core$$Basics$LT;
		} else {
		}
		if ($n11.$ === 'Green') {
			if ($n14.$ === 'Green') {
				var $temp$index = (index + 1) | 0,
				$temp$a = a,
				$temp$b = b;
				index = $temp$index;
				a = $temp$a;
				b = $temp$b;
				continue $t0$0;
			} else {
			}
			if ($n14.$ === 'Red') {
				return $core$$Basics$GT;
			} else {
			}
			return $core$$Basics$LT;
		} else {
		}
		if ($n14.$ === 'Blue') {
			var $temp$index = (index + 1) | 0,
			$temp$a = a,
			$temp$b = b;
			index = $temp$index;
			a = $temp$a;
			b = $temp$b;
			continue $t0$0;
		} else {
		}
		if ($n14.$ === 'Red') {
			return $core$$Basics$GT;
		} else {
		}
		return $core$$Basics$GT;
	}
};
var $core$$Array$compareFrom$s4fc44876 = F3($core$$Array$compareFrom$s4fc44876$);
var $core$$Array$$i$Ord$Array$compare$sa36ad27e$ = function(a, b) {
	return $core$$Array$compareFrom$s4fc44876$(0, a, b);
};
var $core$$Array$$i$Ord$Array$compare$sa36ad27e = F2($core$$Array$$i$Ord$Array$compare$sa36ad27e$);
var $core$$Array$compareFrom$s5eddb09c$ = function(index, a, b) {
	$t0$0:
	while (true) {
		var $n6 = _Arr_len(a);
		$n7$9: {
			var $m0 = index < 0;
			if ($m0) {
				var $n7 = ($n6 + index) | 0;
				break $n7$9;
			} else {
			}
			var $n7 = index;
			break $n7$9;
		}
		$m10$9: {
			var $m1 = $n7 < 0;
			if ($m1) {
				var $m10 = true;
				break $m10$9;
			} else {
			}
			var $m10 = !($n7 < $n6);
			break $m10$9;
		}
		if ($m10) {
			var $n8 = _Arr_len(b);
			$n9$9: {
				var $m2 = index < 0;
				if ($m2) {
					var $n9 = ($n8 + index) | 0;
					break $n9$9;
				} else {
				}
				var $n9 = index;
				break $n9$9;
			}
			$m4$9: {
				var $m3 = $n9 < 0;
				if ($m3) {
					var $m4 = true;
					break $m4$9;
				} else {
				}
				var $m4 = !($n9 < $n8);
				break $m4$9;
			}
			if ($m4) {
				return $core$$Basics$EQ;
			} else {
			}
			return $core$$Basics$LT;
		} else {
		}
		var $n12 = _Arr_len(b);
		$n13$9: {
			var $m5 = index < 0;
			if ($m5) {
				var $n13 = ($n12 + index) | 0;
				break $n13$9;
			} else {
			}
			var $n13 = index;
			break $n13$9;
		}
		$m9$9: {
			var $m6 = $n13 < 0;
			if ($m6) {
				var $m9 = true;
				break $m9$9;
			} else {
			}
			var $m9 = !($n13 < $n12);
			break $m9$9;
		}
		if ($m9) {
			return $core$$Basics$GT;
		} else {
		}
		var $n11 = _Arr_get(a, $n7);
		var $n14 = _Arr_get(b, $n13);
		var $m8 = $n11.x < $n14.x;
		if ($m8) {
			return $core$$Basics$LT;
		} else {
		}
		var $m7 = $n14.x < $n11.x;
		if ($m7) {
			return $core$$Basics$GT;
		} else {
		}
		var $temp$index = (index + 1) | 0,
		$temp$a = a,
		$temp$b = b;
		index = $temp$index;
		a = $temp$a;
		b = $temp$b;
		continue $t0$0;
	}
};
var $core$$Array$compareFrom$s5eddb09c = F3($core$$Array$compareFrom$s5eddb09c$);
var $core$$Array$$i$Ord$Array$compare$s6a34629a$ = function(a, b) {
	return $core$$Array$compareFrom$s5eddb09c$(0, a, b);
};
var $core$$Array$$i$Ord$Array$compare$s6a34629a = F2($core$$Array$$i$Ord$Array$compare$s6a34629a$);
var $app$$Case$$i$Ord$Colour$compare$ = function($0, $1) {
	if ($0.$ === 'Red') {
		if ($1.$ === 'Red') {
			return $core$$Basics$EQ;
		} else {
		}
		return $core$$Basics$LT;
	} else {
	}
	if ($0.$ === 'Green') {
		if ($1.$ === 'Green') {
			return $core$$Basics$EQ;
		} else {
		}
		if ($1.$ === 'Red') {
			return $core$$Basics$GT;
		} else {
		}
		return $core$$Basics$LT;
	} else {
	}
	if ($1.$ === 'Blue') {
		return $core$$Basics$EQ;
	} else {
	}
	if ($1.$ === 'Red') {
		return $core$$Basics$GT;
	} else {
	}
	return $core$$Basics$GT;
};
var $app$$Case$$i$Ord$Colour$compare = F2($app$$Case$$i$Ord$Colour$compare$);
var $core$$Array$sort$se9389039 = function(array) {
	return $core$$Array$sortWith$($app$$Case$$i$Ord$Colour$compare, array);
};
var $app$$Case$$i$Ord$Pair$compare$ = function($0, $1) {
	var $l0 = $0.a;
	var $r0 = $1.a;
	var $m1 = $l0.a < $r0.a;
	if ($m1) {
		return $core$$Basics$LT;
	} else {
	}
	var $m0 = $r0.a < $l0.a;
	if ($m0) {
		return $core$$Basics$GT;
	} else {
	}
	return $core$$Basics$$i$Ord$Int$compare$($l0.z, $r0.z);
};
var $app$$Case$$i$Ord$Pair$compare = F2($app$$Case$$i$Ord$Pair$compare$);
var $app$$Case$$i$Ord$Shape$compare$ = function($0, $1) {
	if ($0.$ === 'Dot') {
		if ($1.$ === 'Dot') {
			return $core$$Basics$EQ;
		} else {
		}
		return $core$$Basics$LT;
	} else {
	}
	if ($0.$ === 'Line') {
		var $l0 = { a: $0.a, b: $0.b };
		if ($1.$ === 'Line') {
			var $r0 = { a: $1.a, b: $1.b };
			var $m1 = $l0.a < $r0.a;
			if ($m1) {
				return $core$$Basics$LT;
			} else {
			}
			var $m0 = $r0.a < $l0.a;
			if ($m0) {
				return $core$$Basics$GT;
			} else {
			}
			return $core$$Basics$$i$Ord$Int$compare$($l0.b, $r0.b);
		} else {
		}
		if ($1.$ === 'Dot') {
			return $core$$Basics$GT;
		} else {
		}
		return $core$$Basics$LT;
	} else {
	}
	var $l0 = { name: $0.name, size: $0.size };
	if ($1.$ === 'Named') {
		var $r0 = { name: $1.name, size: $1.size };
		var $n0 = _Str_cmp($l0.name, $r0.name);
		var $m3 = $n0 < 0;
		if ($m3) {
			return $core$$Basics$LT;
		} else {
		}
		var $m2 = 0 < $n0;
		if ($m2) {
			return $core$$Basics$GT;
		} else {
		}
		return $core$$Basics$$i$Ord$Int$compare$($l0.size, $r0.size);
	} else {
	}
	if ($1.$ === 'Dot') {
		return $core$$Basics$GT;
	} else {
	}
	return $core$$Basics$GT;
};
var $app$$Case$$i$Ord$Shape$compare = F2($app$$Case$$i$Ord$Shape$compare$);
var $app$$Case$describe = function(found) {
	if (found.$ === 'Just') {
		var value = found.a;
		return value;
	} else {
	}
	return 'nothing';
};
var $app$$Case$describeColour = function(colour) {
	if (colour.$ === 'Red') {
		return 'red';
	} else {
	}
	if (colour.$ === 'Green') {
		return 'green';
	} else {
	}
	return 'blue';
};
var $app$$Case$describeShape = function(shape) {
	if (shape.$ === 'Dot') {
		return 'dot';
	} else {
	}
	if (shape.$ === 'Line') {
		return 'line';
	} else {
	}
	return 'named';
};
var $app$$Case$show = function(order) {
	if (order.$ === 'LT') {
		return 'LT';
	} else {
	}
	if (order.$ === 'EQ') {
		return 'EQ';
	} else {
	}
	return 'GT';
};
_Extern_arity('Console.write', 'src/Ext/Console.js', 'write', 3, $core$$Ext$Console$$.write);
var $core$$Console$write = function (p0) {
return _TaskPrim_binding(function (callback) {
  var settled = false;
  var cancel = $core$$Ext$Console$$.write(p0, function (v) { if (settled) _Extern_twice('Console.write'); settled = true; callback(_TaskPrim_succeed({})); }, function (v) { if (settled) _Extern_twice('Console.write'); settled = true; callback(_TaskPrim_fail(v)); });
  return typeof cancel === 'function' ? cancel : null;
});
};
var $core$$Dict$countHelp$ = function(n, dict) {
	$t0$0:
	while (true) {
		if (dict.$ === 'RBEmpty_gren_builtin') {
			return n;
		} else {
		}
		var left = dict.left;
		var right = dict.right;
		var $temp$n = $core$$Dict$countHelp$((n + 1) | 0, right),
		$temp$dict = left;
		n = $temp$n;
		dict = $temp$dict;
		continue $t0$0;
	}
};
var $core$$Dict$countHelp = F2($core$$Dict$countHelp$);
var $core$$Dict$count = function(dict) {
	return $core$$Dict$countHelp$(0, dict);
};
var $core$$Dict$foldl$q159$ = function(acc, dict) {
	$t0$0:
	while (true) {
		if (dict.$ === 'RBEmpty_gren_builtin') {
			return acc;
		} else {
		}
		var key = dict.key;
		var left = dict.left;
		var right = dict.right;
		var $q163 = key;
		var $q165 = $core$$Dict$foldl$q159$(acc, left);
		var $q169 = _ArrayPrim_trPush($q165, $q163);
		var $temp$acc = $q169,
		$temp$dict = right;
		acc = $temp$acc;
		dict = $temp$dict;
		continue $t0$0;
	}
};
var $core$$Dict$foldl$q159 = F2($core$$Dict$foldl$q159$);
var $core$$Dict$get$sa567cb22$ = function(targetKey, dict) {
	$t0$0:
	while (true) {
		if (dict.$ === 'RBEmpty_gren_builtin') {
			return $core$$Maybe$Nothing;
		} else {
		}
		var key = dict.key;
		var left = dict.left;
		var right = dict.right;
		var value = dict.value;
		var $m0 = $app$$Case$$i$Ord$Shape$compare$(targetKey, key);
		if ($m0.$ === 'LT') {
			var $temp$targetKey = targetKey,
			$temp$dict = left;
			targetKey = $temp$targetKey;
			dict = $temp$dict;
			continue $t0$0;
		} else {
		}
		if ($m0.$ === 'EQ') {
			return { $: 'Just', a: value };
		} else {
		}
		var $temp$targetKey = targetKey,
		$temp$dict = right;
		targetKey = $temp$targetKey;
		dict = $temp$dict;
		continue $t0$0;
	}
};
var $core$$Dict$get$sa567cb22 = F2($core$$Dict$get$sa567cb22$);
var $core$$Dict$getMin = function(dict) {
	$t0$0:
	while (true) {
		$j0:
		while (true) {
			if (dict.$ === 'RBNode_gren_builtin') {
				var $m1 = { color: dict.color, key: dict.key, left: dict.left, right: dict.right, value: dict.value };
				var $m2 = $m1.left;
				if ($m2.$ === 'RBNode_gren_builtin') {
					var left = dict.left;
					var $temp$dict = left;
					dict = $temp$dict;
					continue $t0$0;
				} else {
				}
				break $j0;
			} else {
			}
			break $j0;
		}
		return dict;
	}
};
var $core$$Dict$keys = function(dict) {
	return _ArrayPrim_trToArray($core$$Dict$foldl$q159$($core$$Array$Builder$empty(0), dict));
};
var $core$$Dict$node$ = function(color, key, value, left, right) {
	return function (record) {
		return { $: 'RBNode_gren_builtin', color: record.color, key: record.key, left: record.left, right: record.right, value: record.value };
	}(function () {
			var $fcolor = color;
			var $fkey = key;
			var $fvalue = value;
			var $fleft = left;
			var $fright = right;
			return { color: $fcolor, key: $fkey, left: $fleft, right: $fright, value: $fvalue };
		}());
};
var $core$$Dict$node = F5($core$$Dict$node$);
var $core$$Dict$balance$ = function(color, key, value, left, right) {
	$j20:
	while (true) {
		if (right.$ === 'RBNode_gren_builtin') {
			var $m21 = { color: right.color, key: right.key, left: right.left, right: right.right, value: right.value };
			var $m22 = $m21.color;
			var $m23 = $m21.key;
			var $m24 = $m21.left;
			var $m25 = $m21.right;
			var $m26 = $m21.value;
			if ($m22.$ === 'Red') {
				var rK = right.key;
				var rLeft = right.left;
				var rRight = right.right;
				var rV = right.value;
				$j0:
				while (true) {
					if (left.$ === 'RBNode_gren_builtin') {
						var $m1 = { color: left.color, key: left.key, left: left.left, right: left.right, value: left.value };
						var $m2 = $m1.color;
						var $m3 = $m1.key;
						var $m4 = $m1.left;
						var $m5 = $m1.right;
						var $m6 = $m1.value;
						if ($m2.$ === 'Red') {
							var lK = left.key;
							var lLeft = left.left;
							var lRight = left.right;
							var lV = left.value;
							return $core$$Dict$node$($core$$Dict$Red, key, value, $core$$Dict$node$($core$$Dict$Black, lK, lV, lLeft, lRight), $core$$Dict$node$($core$$Dict$Black, rK, rV, rLeft, rRight));
						} else {
						}
						break $j0;
					} else {
					}
					break $j0;
				}
				return $core$$Dict$node$(color, rK, rV, $core$$Dict$node$($core$$Dict$Red, key, value, left, rLeft), rRight);
			} else {
			}
			break $j20;
		} else {
		}
		break $j20;
	}
	$j7:
	while (true) {
		if (left.$ === 'RBNode_gren_builtin') {
			var $m8 = { color: left.color, key: left.key, left: left.left, right: left.right, value: left.value };
			var $m9 = $m8.color;
			var $m10 = $m8.key;
			var $m11 = $m8.left;
			var $m12 = $m8.right;
			var $m13 = $m8.value;
			if ($m9.$ === 'Red') {
				if ($m11.$ === 'RBNode_gren_builtin') {
					var $m14 = { color: $m11.color, key: $m11.key, left: $m11.left, right: $m11.right, value: $m11.value };
					var $m15 = $m14.color;
					var $m16 = $m14.key;
					var $m17 = $m14.left;
					var $m18 = $m14.right;
					var $m19 = $m14.value;
					if ($m15.$ === 'Red') {
						var lK = left.key;
						var llK = left.left.key;
						var llLeft = left.left.left;
						var llRight = left.left.right;
						var llV = left.left.value;
						var lRight = left.right;
						var lV = left.value;
						return $core$$Dict$node$($core$$Dict$Red, lK, lV, $core$$Dict$node$($core$$Dict$Black, llK, llV, llLeft, llRight), $core$$Dict$node$($core$$Dict$Black, key, value, lRight, right));
					} else {
					}
					break $j7;
				} else {
				}
				break $j7;
			} else {
			}
			break $j7;
		} else {
		}
		break $j7;
	}
	return $core$$Dict$node$(color, key, value, left, right);
};
var $core$$Dict$balance = F5($core$$Dict$balance$);
var $core$$Dict$moveRedLeft = function(dict) {
	$j0:
	while (true) {
		$j1:
		while (true) {
			if (dict.$ === 'RBNode_gren_builtin') {
				var $m2 = { color: dict.color, key: dict.key, left: dict.left, right: dict.right, value: dict.value };
				var $m3 = $m2.color;
				var $m4 = $m2.key;
				var $m5 = $m2.left;
				var $m6 = $m2.right;
				var $m7 = $m2.value;
				if ($m5.$ === 'RBNode_gren_builtin') {
					if ($m6.$ === 'RBNode_gren_builtin') {
						var $m8 = { color: $m6.color, key: $m6.key, left: $m6.left, right: $m6.right, value: $m6.value };
						var $m9 = $m8.color;
						var $m10 = $m8.key;
						var $m11 = $m8.left;
						var $m12 = $m8.right;
						var $m13 = $m8.value;
						if ($m11.$ === 'RBNode_gren_builtin') {
							var $m14 = { color: $m11.color, key: $m11.key, left: $m11.left, right: $m11.right, value: $m11.value };
							var $m15 = $m14.color;
							var $m16 = $m14.key;
							var $m17 = $m14.left;
							var $m18 = $m14.right;
							var $m19 = $m14.value;
							if ($m15.$ === 'Red') {
								var k = dict.key;
								var lK = dict.left.key;
								var lLeft = dict.left.left;
								var lRight = dict.left.right;
								var lV = dict.left.value;
								var rK = dict.right.key;
								var rlK = dict.right.left.key;
								var rlL = dict.right.left.left;
								var rlR = dict.right.left.right;
								var rlV = dict.right.left.value;
								var rRight = dict.right.right;
								var rV = dict.right.value;
								var v = dict.value;
								return $core$$Dict$node$($core$$Dict$Red, rlK, rlV, $core$$Dict$node$($core$$Dict$Black, k, v, $core$$Dict$node$($core$$Dict$Red, lK, lV, lLeft, lRight), rlL), $core$$Dict$node$($core$$Dict$Black, rK, rV, rlR, rRight));
							} else {
							}
							break $j0;
						} else {
						}
						break $j0;
					} else {
					}
					break $j1;
				} else {
				}
				break $j1;
			} else {
			}
			break $j1;
		}
		return dict;
	}
	var k = dict.key;
	var lK = dict.left.key;
	var lLeft = dict.left.left;
	var lRight = dict.left.right;
	var lV = dict.left.value;
	var rK = dict.right.key;
	var rLeft = dict.right.left;
	var rRight = dict.right.right;
	var rV = dict.right.value;
	var v = dict.value;
	return $core$$Dict$node$($core$$Dict$Black, k, v, $core$$Dict$node$($core$$Dict$Red, lK, lV, lLeft, lRight), $core$$Dict$node$($core$$Dict$Red, rK, rV, rLeft, rRight));
};
var $core$$Dict$moveRedRight = function(dict) {
	$j0:
	while (true) {
		$j1:
		while (true) {
			if (dict.$ === 'RBNode_gren_builtin') {
				var $m2 = { color: dict.color, key: dict.key, left: dict.left, right: dict.right, value: dict.value };
				var $m3 = $m2.color;
				var $m4 = $m2.key;
				var $m5 = $m2.left;
				var $m6 = $m2.right;
				var $m7 = $m2.value;
				if ($m5.$ === 'RBNode_gren_builtin') {
					var $m8 = { color: $m5.color, key: $m5.key, left: $m5.left, right: $m5.right, value: $m5.value };
					if ($m6.$ === 'RBNode_gren_builtin') {
						var $m9 = $m8.color;
						var $m10 = $m8.key;
						var $m11 = $m8.left;
						var $m12 = $m8.right;
						var $m13 = $m8.value;
						if ($m11.$ === 'RBNode_gren_builtin') {
							var $m14 = { color: $m11.color, key: $m11.key, left: $m11.left, right: $m11.right, value: $m11.value };
							var $m15 = $m14.color;
							var $m16 = $m14.key;
							var $m17 = $m14.left;
							var $m18 = $m14.right;
							var $m19 = $m14.value;
							if ($m15.$ === 'Red') {
								var k = dict.key;
								var lK = dict.left.key;
								var llK = dict.left.left.key;
								var llLeft = dict.left.left.left;
								var llRight = dict.left.left.right;
								var llV = dict.left.left.value;
								var lRight = dict.left.right;
								var lV = dict.left.value;
								var rK = dict.right.key;
								var rLeft = dict.right.left;
								var rRight = dict.right.right;
								var rV = dict.right.value;
								var v = dict.value;
								return $core$$Dict$node$($core$$Dict$Red, lK, lV, $core$$Dict$node$($core$$Dict$Black, llK, llV, llLeft, llRight), $core$$Dict$node$($core$$Dict$Black, k, v, lRight, $core$$Dict$node$($core$$Dict$Red, rK, rV, rLeft, rRight)));
							} else {
							}
							break $j0;
						} else {
						}
						break $j0;
					} else {
					}
					break $j1;
				} else {
				}
				break $j1;
			} else {
			}
			break $j1;
		}
		return dict;
	}
	var k = dict.key;
	var lK = dict.left.key;
	var lLeft = dict.left.left;
	var lRight = dict.left.right;
	var lV = dict.left.value;
	var rK = dict.right.key;
	var rLeft = dict.right.left;
	var rRight = dict.right.right;
	var rV = dict.right.value;
	var v = dict.value;
	return $core$$Dict$node$($core$$Dict$Black, k, v, $core$$Dict$node$($core$$Dict$Red, lK, lV, lLeft, lRight), $core$$Dict$node$($core$$Dict$Red, rK, rV, rLeft, rRight));
};
var $core$$Dict$removeHelpPrepEQGT$s1276b31b$ = function(targetKey, dict, color, key, value, left, right) {
	$j6:
	while (true) {
		if (left.$ === 'RBNode_gren_builtin') {
			var $m7 = { color: left.color, key: left.key, left: left.left, right: left.right, value: left.value };
			var $m8 = $m7.color;
			var $m9 = $m7.key;
			var $m10 = $m7.left;
			var $m11 = $m7.right;
			var $m12 = $m7.value;
			if ($m8.$ === 'Red') {
				var lK = left.key;
				var lLeft = left.left;
				var lRight = left.right;
				var lV = left.value;
				return $core$$Dict$node$(color, lK, lV, lLeft, $core$$Dict$node$($core$$Dict$Red, key, value, lRight, right));
			} else {
			}
			break $j6;
		} else {
		}
		break $j6;
	}
	$j0:
	while (true) {
		if (right.$ === 'RBNode_gren_builtin') {
			var $m1 = { color: right.color, key: right.key, left: right.left, right: right.right, value: right.value };
			var $m2 = $m1.color;
			var $m3 = $m1.left;
			if ($m2.$ === 'Black') {
				if ($m3.$ === 'RBNode_gren_builtin') {
					var $m4 = { color: $m3.color, key: $m3.key, left: $m3.left, right: $m3.right, value: $m3.value };
					var $m5 = $m4.color;
					if ($m5.$ === 'Black') {
						return $core$$Dict$moveRedRight(dict);
					} else {
					}
					break $j0;
				} else {
				}
				return $core$$Dict$moveRedRight(dict);
			} else {
			}
			break $j0;
		} else {
		}
		break $j0;
	}
	return dict;
};
var $core$$Dict$removeHelpPrepEQGT$s1276b31b = F7($core$$Dict$removeHelpPrepEQGT$s1276b31b$);
var $core$$Dict$removeMin = function(dict) {
	$j4:
	while (true) {
		if (dict.$ === 'RBNode_gren_builtin') {
			var $m5 = { color: dict.color, key: dict.key, left: dict.left, right: dict.right, value: dict.value };
			var $m6 = $m5.color;
			var $m7 = $m5.key;
			var $m8 = $m5.left;
			var $m9 = $m5.right;
			var $m10 = $m5.value;
			if ($m8.$ === 'RBNode_gren_builtin') {
				var color = dict.color;
				var key = dict.key;
				var left = dict.left;
				var lColor = dict.left.color;
				var lLeft = dict.left.left;
				var right = dict.right;
				var value = dict.value;
				if (lColor.$ === 'Black') {
					$j1:
					while (true) {
						if (lLeft.$ === 'RBNode_gren_builtin') {
							var $m2 = { color: lLeft.color, key: lLeft.key, left: lLeft.left, right: lLeft.right, value: lLeft.value };
							var $m3 = $m2.color;
							if ($m3.$ === 'Red') {
								return $core$$Dict$node$(color, key, value, $core$$Dict$removeMin(left), right);
							} else {
							}
							break $j1;
						} else {
						}
						break $j1;
					}
					var $m0 = $core$$Dict$moveRedLeft(dict);
					if ($m0.$ === 'RBNode_gren_builtin') {
						var nColor = $m0.color;
						var nKey = $m0.key;
						var nLeft = $m0.left;
						var nRight = $m0.right;
						var nValue = $m0.value;
						return $core$$Dict$balance$(nColor, nKey, nValue, $core$$Dict$removeMin(nLeft), nRight);
					} else {
					}
					return $core$$Dict$RBEmpty_gren_builtin;
				} else {
				}
				return $core$$Dict$node$(color, key, value, $core$$Dict$removeMin(left), right);
			} else {
			}
			break $j4;
		} else {
		}
		break $j4;
	}
	return $core$$Dict$RBEmpty_gren_builtin;
};
var $core$$Dict$removeHelp$sedcdea59$ = function(targetKey, dict) {
	if (dict.$ === 'RBEmpty_gren_builtin') {
		return $core$$Dict$RBEmpty_gren_builtin;
	} else {
	}
	var color = dict.color;
	var key = dict.key;
	var left = dict.left;
	var right = dict.right;
	var value = dict.value;
	var $m8 = $app$$Case$$i$Ord$Shape$compare$(targetKey, key);
	if ($m8.$ === 'LT') {
		$j4:
		while (true) {
			if (left.$ === 'RBNode_gren_builtin') {
				var $m5 = { color: left.color, key: left.key, left: left.left, right: left.right, value: left.value };
				var $m6 = $m5.color;
				var $m7 = $m5.left;
				if ($m6.$ === 'Black') {
					var $n0 = left.left;
					$j1:
					while (true) {
						if ($n0.$ === 'RBNode_gren_builtin') {
							var $m2 = { color: $n0.color, key: $n0.key, left: $n0.left, right: $n0.right, value: $n0.value };
							var $m3 = $m2.color;
							if ($m3.$ === 'Red') {
								return $core$$Dict$node$(color, key, value, $core$$Dict$removeHelp$sedcdea59$(targetKey, left), right);
							} else {
							}
							break $j1;
						} else {
						}
						break $j1;
					}
					var $m0 = $core$$Dict$moveRedLeft(dict);
					if ($m0.$ === 'RBNode_gren_builtin') {
						var $n1 = $m0.color;
						var $n2 = $m0.key;
						var $n3 = $m0.left;
						var $n4 = $m0.right;
						var $n5 = $m0.value;
						return $core$$Dict$balance$($n1, $n2, $n5, $core$$Dict$removeHelp$sedcdea59$(targetKey, $n3), $n4);
					} else {
					}
					return $core$$Dict$RBEmpty_gren_builtin;
				} else {
				}
				break $j4;
			} else {
			}
			break $j4;
		}
		return $core$$Dict$node$(color, key, value, $core$$Dict$removeHelp$sedcdea59$(targetKey, left), right);
	} else {
	}
	return $core$$Dict$removeHelpEQGT$s69270cf6$(targetKey, $core$$Dict$removeHelpPrepEQGT$s1276b31b$(targetKey, dict, color, key, value, left, right));
};
var $core$$Dict$removeHelp$sedcdea59 = F2($core$$Dict$removeHelp$sedcdea59$);
var $core$$Dict$removeHelpEQGT$s69270cf6$ = function(targetKey, dict) {
	if (dict.$ === 'RBNode_gren_builtin') {
		var color = dict.color;
		var key = dict.key;
		var left = dict.left;
		var right = dict.right;
		var value = dict.value;
		var $m1 = $app$$Case$$i$Ord$Shape$compare$(targetKey, key);
		if ($m1.$ === 'EQ') {
			var $m0 = $core$$Dict$getMin(right);
			if ($m0.$ === 'RBNode_gren_builtin') {
				var minKey = $m0.key;
				var minValue = $m0.value;
				return $core$$Dict$balance$(color, minKey, minValue, left, $core$$Dict$removeMin(right));
			} else {
			}
			return $core$$Dict$RBEmpty_gren_builtin;
		} else {
		}
		return $core$$Dict$balance$(color, key, value, left, $core$$Dict$removeHelp$sedcdea59$(targetKey, right));
	} else {
	}
	return $core$$Dict$RBEmpty_gren_builtin;
};
var $core$$Dict$removeHelpEQGT$s69270cf6 = F2($core$$Dict$removeHelpEQGT$s69270cf6$);
var $core$$Dict$remove$sbd6bcdc1$ = function(key, dict) {
	var $m0 = $core$$Dict$removeHelp$sedcdea59$(key, dict);
	$j1:
	while (true) {
		if ($m0.$ === 'RBNode_gren_builtin') {
			var $m2 = { color: $m0.color, key: $m0.key, left: $m0.left, right: $m0.right, value: $m0.value };
			var $m3 = $m2.color;
			var $m4 = $m2.key;
			var $m5 = $m2.left;
			var $m6 = $m2.right;
			var $m7 = $m2.value;
			if ($m3.$ === 'Red') {
				var nKey = $m0.key;
				var left = $m0.left;
				var right = $m0.right;
				var value = $m0.value;
				return $core$$Dict$node$($core$$Dict$Black, nKey, value, left, right);
			} else {
			}
			break $j1;
		} else {
		}
		break $j1;
	}
	var x = $m0;
	return x;
};
var $core$$Dict$remove$sbd6bcdc1 = F2($core$$Dict$remove$sbd6bcdc1$);
var $core$$Dict$setHelp$scb525374$ = function(key, value, dict) {
	if (dict.$ === 'RBEmpty_gren_builtin') {
		return $core$$Dict$node$($core$$Dict$Red, key, value, $core$$Dict$RBEmpty_gren_builtin, $core$$Dict$RBEmpty_gren_builtin);
	} else {
	}
	var nColor = dict.color;
	var nKey = dict.key;
	var nLeft = dict.left;
	var nRight = dict.right;
	var nValue = dict.value;
	var $m0 = $app$$Case$$i$Ord$Shape$compare$(key, nKey);
	if ($m0.$ === 'LT') {
		return $core$$Dict$balance$(nColor, nKey, nValue, $core$$Dict$setHelp$scb525374$(key, value, nLeft), nRight);
	} else {
	}
	if ($m0.$ === 'EQ') {
		return $core$$Dict$node$(nColor, nKey, value, nLeft, nRight);
	} else {
	}
	return $core$$Dict$balance$(nColor, nKey, nValue, nLeft, $core$$Dict$setHelp$scb525374$(key, value, nRight));
};
var $core$$Dict$setHelp$scb525374 = F3($core$$Dict$setHelp$scb525374$);
var $core$$Dict$set$s80b8ad7d$ = function(setKey, setValue, dict) {
	var $m0 = $core$$Dict$setHelp$scb525374$(setKey, setValue, dict);
	$j1:
	while (true) {
		if ($m0.$ === 'RBNode_gren_builtin') {
			var $m2 = { color: $m0.color, key: $m0.key, left: $m0.left, right: $m0.right, value: $m0.value };
			var $m3 = $m2.color;
			var $m4 = $m2.key;
			var $m5 = $m2.left;
			var $m6 = $m2.right;
			var $m7 = $m2.value;
			if ($m3.$ === 'Red') {
				var key = $m0.key;
				var left = $m0.left;
				var right = $m0.right;
				var value = $m0.value;
				return $core$$Dict$node$($core$$Dict$Black, key, value, left, right);
			} else {
			}
			break $j1;
		} else {
		}
		break $j1;
	}
	var x = $m0;
	return x;
};
var $core$$Dict$set$s80b8ad7d = F3($core$$Dict$set$s80b8ad7d$);
var $app$$Case$shapes = function () {
	var $q109 = $core$$Dict$set$s80b8ad7d$({ $: 'Named', name: 'a', size: 1 }, 'named', $core$$Dict$RBEmpty_gren_builtin);
	var $q108 = $core$$Dict$set$s80b8ad7d$({ $: 'Line', a: 1, b: 2 }, 'line', $q109);
	return $core$$Dict$set$s80b8ad7d$($app$$Case$Dot, 'dot', $q108);
}();
var $core$$Maybe$$i$Ord$Maybe$compare$s72e0d833$ = function($0, $1) {
	if ($0.$ === 'Just') {
		var $l0 = $0.a;
		if ($1.$ === 'Just') {
			var $r0 = $1.a;
			return $app$$Case$$i$Ord$Colour$compare$($l0, $r0);
		} else {
		}
		return $core$$Basics$LT;
	} else {
	}
	if ($1.$ === 'Nothing') {
		return $core$$Basics$EQ;
	} else {
	}
	return $core$$Basics$GT;
};
var $core$$Maybe$$i$Ord$Maybe$compare$s72e0d833 = F2($core$$Maybe$$i$Ord$Maybe$compare$s72e0d833$);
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
_Extern_arity('String.join', 'src/Ext/String.js', 'join', 2, $core$$Ext$String$$.join);
var $core$$String$join$ = function (p0, p1) {
return _Extern_String('String.join', $core$$Ext$String$$.join(p0, _Arr_flat(p1)));
};
var $core$$String$join = F2($core$$String$join$);
var $app$$Case$results = [ { name: 'same constructor, no payload', value: $app$$Case$show($app$$Case$$i$Ord$Shape$compare$($app$$Case$Dot, $app$$Case$Dot)) }, { name: 'declaration order beats payload', value: $app$$Case$show($app$$Case$$i$Ord$Shape$compare$($app$$Case$Dot, { $: 'Line', a: -99, b: -99 })) }, { name: 'declaration order, the other way', value: $app$$Case$show($app$$Case$$i$Ord$Shape$compare$({ $: 'Named', name: 'a', size: 1 }, $app$$Case$Dot)) }, { name: 'two Lines, first field decides', value: $app$$Case$show($app$$Case$$i$Ord$Shape$compare$({ $: 'Line', a: 1, b: 9 }, { $: 'Line', a: 2, b: 0 })) }, { name: 'two Lines, first field ties', value: $app$$Case$show($app$$Case$$i$Ord$Shape$compare$({ $: 'Line', a: 1, b: 9 }, { $: 'Line', a: 1, b: 0 })) }, { name: 'two Lines, equal', value: $app$$Case$show($app$$Case$$i$Ord$Shape$compare$({ $: 'Line', a: 1, b: 2 }, { $: 'Line', a: 1, b: 2 })) }, { name: 'a String field', value: $app$$Case$show($app$$Case$$i$Ord$Shape$compare$({ $: 'Named', name: 'a', size: 9 }, { $: 'Named', name: 'b', size: 0 })) }, { name: 'record fields are alphabetical, not declared', value: $app$$Case$show($app$$Case$$i$Ord$Pair$compare$({ $: 'Pair', a: { a: 2, z: 1 } }, { $: 'Pair', a: { a: 1, z: 2 } })) }, { name: 'record fields, alphabetically first ties', value: $app$$Case$show($app$$Case$$i$Ord$Pair$compare$({ $: 'Pair', a: { a: 2, z: 1 } }, { $: 'Pair', a: { a: 2, z: 2 } })) }, { name: 'record fields, equal', value: $app$$Case$show($app$$Case$$i$Ord$Pair$compare$({ $: 'Pair', a: { a: 2, z: 1 } }, { $: 'Pair', a: { a: 2, z: 1 } })) }, { name: 'transparent type derives without asking', value: $app$$Case$show($app$$Case$$i$Ord$Colour$compare$($app$$Case$Red, $app$$Case$Blue)) }, { name: 'transparent type, the other way', value: $app$$Case$show($app$$Case$$i$Ord$Colour$compare$($app$$Case$Blue, $app$$Case$Green)) }, { name: 'transparent type, equal', value: $app$$Case$show($app$$Case$$i$Ord$Colour$compare$($app$$Case$Green, $app$$Case$Green)) }, { name: 'derived Ord through Array\'s instance', value: $app$$Case$show($core$$Array$$i$Ord$Array$compare$sa36ad27e$([ $app$$Case$Red, $app$$Case$Green ], [ $app$$Case$Red, $app$$Case$Blue ])) }, { name: 'derived Ord through Maybe\'s', value: $app$$Case$show($core$$Maybe$$i$Ord$Maybe$compare$s72e0d833$({ $: 'Just', a: $app$$Case$Red }, { $: 'Just', a: $app$$Case$Blue })) }, { name: 'Dict keyed by a derived type, get', value: $app$$Case$describe($core$$Dict$get$sa567cb22$({ $: 'Line', a: 1, b: 2 }, $app$$Case$shapes)) }, { name: 'Dict keyed by a derived type, missing', value: $app$$Case$describe($core$$Dict$get$sa567cb22$({ $: 'Line', a: 1, b: 3 }, $app$$Case$shapes)) }, { name: 'Dict keyed by a derived type, after remove', value: $app$$Case$describe($core$$Dict$get$sa567cb22$($app$$Case$Dot, $core$$Dict$remove$sbd6bcdc1$($app$$Case$Dot, $app$$Case$shapes))) }, { name: 'Dict keyed by a derived type, count', value: $core$$String$fromInt($core$$Dict$count($app$$Case$shapes)) }, { name: 'Dict orders its keys by the derived instance', value: $core$$String$join$(' ', $core$$Array$map$($app$$Case$describeShape, $core$$Dict$keys($app$$Case$shapes))) }, { name: 'sorted by the derived instance', value: $core$$String$join$(' ', $core$$Array$map$($app$$Case$describeColour, $core$$Array$sort$se9389039([ $app$$Case$Blue, $app$$Case$Red, $app$$Case$Green, $app$$Case$Red ]))) }, { name: 'bare record, alphabetical', value: $app$$Case$show($core$$Basics$GT) }, { name: 'bare record, equal', value: $app$$Case$show($core$$Basics$$i$Ord$Int$compare$(2, 2)) }, { name: 'bare record, empty', value: $app$$Case$show($core$$Basics$EQ) }, { name: 'bare record through a witness', value: $app$$Case$show($core$$Array$$i$Ord$Array$compare$s6a34629a$([ { x: 1 } ], [ { x: 2 } ])) }, { name: 'Bool, which core writes rather than derives', value: $app$$Case$show($core$$Basics$$i$Ord$Bool$compare$(false, true)) }, { name: 'Bool, the other way', value: $app$$Case$show($core$$Basics$$i$Ord$Bool$compare$(true, false)) }, { name: 'Bool, equal', value: $app$$Case$show($core$$Basics$$i$Ord$Bool$compare$(false, false)) } ];
var $app$$Harness$Runner$main = $core$$Console$write($core$$String$join$('', $core$$Array$map$(function(row) {
				return row.name + ' = ' + row.value + '\n';
			}, $app$$Case$results)));
_Program_export({'Harness':{'Runner':{'init':_TaskPrim_runMain($app$$Harness$Runner$main)}}});}(this.module ? this.module.exports : this));