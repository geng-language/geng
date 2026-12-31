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

var $browser$$Html$Events$Decoder = function (a) {
	return { $: 'Decoder', a: a };
};
var $core$$Json$Value$Null = { $: 'Null' };
var $core$$Json$Value$Bool = function (a) {
	return { $: 'Bool', a: a };
};
var $core$$Json$Value$Number = function (a) {
	return { $: 'Number', a: a };
};
var $core$$Json$Value$Str = function (a) {
	return { $: 'Str', a: a };
};
var $core$$Json$Value$Arr = function (a) {
	return { $: 'Arr', a: a };
};
var $core$$Json$Value$Obj = function (a) {
	return { $: 'Obj', a: a };
};
var $core$$Json$Value$Finished = { $: 'Finished' };
var $core$$Json$Value$Emit = function (record) {
	return { $: 'Emit', depth: record.depth, rest: record.rest, value: record.value };
};
var $core$$Json$Value$Write = function (record) {
	return { $: 'Write', rest: record.rest, text: record.text };
};
var $app$$Main$Add = function (a) {
	return { $: 'Add', a: a };
};
var $core$$Maybe$Just = function (a) {
	return { $: 'Just', a: a };
};
var $core$$Maybe$Nothing = { $: 'Nothing' };
var $core$$Result$Ok = function (a) {
	return { $: 'Ok', a: a };
};
var $core$$Result$Err = function (a) {
	return { $: 'Err', a: a };
};
var $core$$String$Offset = function (a) {
	return { $: 'Offset', a: a };
};
var $browser$$VirtualDom$Attribute = function (a) {
	return { $: 'Attribute', a: a };
};
var $browser$$VirtualDom$Node = function (a) {
	return { $: 'Node', a: a };
};
var $browser$$VirtualDom$View = function (a) {
	return { $: 'View', a: a };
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

function _SourcePrim_Source() {
  this.queue = [];
  this.waiting = null;
  this.closed = false;
}

var _SourcePrim_new = _TaskPrim_binding(function (callback) {
  callback(_TaskPrim_succeed(new _SourcePrim_Source()));
});

function _SourcePrim_next(source) {
  return _TaskPrim_binding(function (callback) {
    if (source.queue.length > 0) {
      callback(_SourcePrim_answer(source, source.queue.shift()));
      return;
    }
    if (source.closed) {
      callback(_TaskPrim_succeed([]));
      return;
    }
    source.waiting = callback;
    return function () { source.waiting = null; };
  });
}

function _SourcePrim_close(source) {
  return _TaskPrim_binding(function (callback) {
    _SourcePrim_shut(source);
    callback(_TaskPrim_succeed({}));
  });
}

// Shared by `close` and by the `close` an extern implementation is handed: a
// parked reader is answered with the empty array rather than left parked
// forever.
function _SourcePrim_shut(source) {
  source.closed = true;
  var waiting = source.waiting;
  if (waiting) {
    source.waiting = null;
    waiting(_TaskPrim_succeed([]));
  }
}

// D1100: `Source.emit` drops what a closed source will not take, and
// `Source.deliver` answers whether it took it.
function _SourcePrim_emitTask(source, value) {
  return _TaskPrim_binding(function (callback) {
    _SourcePrim_emit(source, value);
    callback(_TaskPrim_succeed({}));
  });
}

function _SourcePrim_deliver(source, value) {
  return _TaskPrim_binding(function (callback) {
    callback(_TaskPrim_succeed(_SourcePrim_emit(source, value)));
  });
}

// Whether the source took the event: false once it is closed.
function _SourcePrim_emit(source, value) {
  if (source.closed) return false;
  var waiting = source.waiting;
  if (waiting) {
    source.waiting = null;
    waiting(_SourcePrim_answer(source, value));
  } else {
    source.queue.push(value);
  }
  return true;
}

// What a reader is answered with: a SUCCEED node that can hand its event back.
// A reader answered but not yet stepped has not read the event, and a kill
// then (a race settled by a sibling in the same batch) would drop it, so
// `_TaskPrim_rawKill` calls `giveBack` on a root it finds still holding one
// (D377, geng-lang m2-beam.md §BM16). The event goes back to the front of the
// queue, or to a reader parked since, and it was emitted before any close, so
// a closed source still delivers it before answering nothing.
function _SourcePrim_answer(source, value) {
  var node = _TaskPrim_succeed([value]);
  node.giveBack = function () {
    var waiting = source.waiting;
    if (waiting) {
      source.waiting = null;
      waiting(_SourcePrim_answer(source, value));
    } else {
      source.queue.unshift(value);
    }
  };
  return node;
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
var $browser$$Ext$Events$$ = (function () {
// Html.Events' externs (geng-lang docs/browser.md §BR10, D1099). A decoder
// reads the live event one property at a time: each function here looks at
// one host value and answers through the `found` function or the `missing`
// value Geng hands it, since a Maybe is not built here (D192).

function field(name, found, missing, value) {
  if (value === null || value === undefined) {
    return missing;
  }
  var v = value[name];
  return v === undefined ? missing : found(v);
}

// An element of an array or of an array-like host object (TouchList,
// FileList, an HTMLCollection).
function index(i, found, missing, value) {
  if (value === null || value === undefined || typeof value.length !== "number") {
    return missing;
  }
  return i >= 0 && i < value.length ? found(value[i]) : missing;
}

function length(found, missing, value) {
  return value !== null && value !== undefined && typeof value.length === "number"
    ? found(value.length)
    : missing;
}

function string(found, missing, value) {
  return typeof value === "string" ? found(value) : missing;
}

function float(found, missing, value) {
  return typeof value === "number" ? found(value) : missing;
}

// An Int is a 32-bit integer (D2), so a number outside that is not one.
function int(found, missing, value) {
  return typeof value === "number" && (value | 0) === value ? found(value) : missing;
}

function bool(found, missing, value) {
  return typeof value === "boolean" ? found(value) : missing;
}

// event.getModifierState(name), the one method a decoder calls.
function modifierState(name, found, missing, value) {
  if (value === null || value === undefined || typeof value.getModifierState !== "function") {
    return missing;
  }
  return found(value.getModifierState(name) === true);
}

function isNull(value) {
  return value === null;
}

// What a handler's run answers (Ext/VirtualDom.js, "an event handler is
// { passive, run }").
function handled(message, stopPropagation, preventDefault) {
  return {
    message: message,
    stopPropagation: stopPropagation,
    preventDefault: preventDefault,
  };
}

function ignored(_) {
  return null;
}

;return {handled: typeof handled === 'undefined' ? undefined : handled, ignored: typeof ignored === 'undefined' ? undefined : ignored};
}());
var $browser$$Ext$VirtualDom$$ = (function () {
// The virtual DOM of `gren-lang/browser` 6.0.2 (src/Gren/Kernel/VirtualDom.js),
// carried as this package's extern file (geng-lang docs/browser.md D1096).
//
// Original work Copyright 2017-2022 Evan Czaplicki
// Modified work Copyright 2022-present The Gren CONTRIBUTORS
// Modified for Geng, 2026. BSD-3-Clause; the licence is LICENSE beside src/.
//
// What changed from stock, and nothing else (browser.md §BR9):
//
// - The kernel splicer is gone (ffi.md F7), so its tag constants are the K*
//   variables below, curried F2/A2 calls are plain calls (D194), and the
//   PROD/DEBUG blocks are one plain path.
// - The functions after "THE EXTERNS" are what `Html`, `Html.Attributes` and
//   `Browser` call. Everything a Geng value could hold is opaque to Geng: a
//   node, an attribute and a render's state are host values (`Extern.Handle`),
//   and only strings, numbers, booleans, arrays and functions cross (D192).
// - An event handler is { passive, run }, where run(event) answers
//   { message, stopPropagation, preventDefault }, or null when the event is
//   not one the handler takes. Stock's handler was a Json decoder of four
//   kinds, run by the Json kernel, which the fork does not have
//   (m1b-json.md §O22). Html.map wraps run, so stock's mapHandler bug, which
//   dropped the mapped decoder, has no counterpart here.
// - The root event node is the program's Source: a message an event makes is
//   emitted into it (F4, D1095).
// - init, the href diversion and the `lazy` family are not carried: the first
//   two belonged to Browser.application and Platform, and Html.Lazy waits
//   (D1097). The thunk machinery stays, compared with ===.

var K2_TEXT = 0;
var K2_NODE = 1;
var K2_KEYED_NODE = 2;
var K2_CUSTOM = 3;
var K2_TAGGER = 4;
var K2_THUNK = 5;
var K3_REDRAW = 0;
var K3_THUNK = 1;
var K3_TAGGER = 2;
var K3_TEXT = 3;
var K3_FACTS = 4;
var K3_CUSTOM = 5;
var K3_REMOVE_LAST = 6;
var K3_APPEND = 7;
var K3_REORDER = 8;
var K3_REMOVE = 9;
var K5_INSERT = 0;
var K5_REMOVE = 1;
var K5_MOVE = 2;

// HELPERS

var _VirtualDom_doc = typeof document !== "undefined" ? document : {};

function _VirtualDom_appendChild(parent, child) {
  parent.appendChild(child);
}

// TEXT

function _VirtualDom_text(string) {
  return {
    $: K2_TEXT,
    __text: string,
  };
}

// NODE

function _VirtualDom_descendants(kids, nodeOf) {
  for (var descendantsCount = 0, i = 0; i < kids.length; i++) {
    descendantsCount += nodeOf(kids[i]).__descendantsCount || 0;
  }
  return descendantsCount + kids.length;
}

function _VirtualDom_nodeNS(namespace, tag, factList, kids) {
  return {
    $: K2_NODE,
    __tag: tag,
    __facts: _VirtualDom_organizeFacts(factList),
    __kids: kids,
    __namespace: namespace,
    __descendantsCount: _VirtualDom_descendants(kids, function (kid) {
      return kid;
    }),
  };
}

// KEYED NODE

function _VirtualDom_keyedNodeNS(namespace, tag, factList, kids) {
  return {
    $: K2_KEYED_NODE,
    __tag: tag,
    __facts: _VirtualDom_organizeFacts(factList),
    __kids: kids,
    __namespace: namespace,
    __descendantsCount: _VirtualDom_descendants(kids, function (kid) {
      return kid.__$node;
    }),
  };
}

// CUSTOM

function _VirtualDom_custom(factList, model, render, diff) {
  return {
    $: K2_CUSTOM,
    __facts: _VirtualDom_organizeFacts(factList),
    __model: model,
    __render: render,
    __diff: diff,
  };
}

// MAP

function _VirtualDom_map(tagger, node) {
  return {
    $: K2_TAGGER,
    __tagger: tagger,
    __node: node,
    __descendantsCount: 1 + (node.__descendantsCount || 0),
  };
}

// LAZY

function _VirtualDom_thunk(view, args, thunk) {
  return {
    $: K2_THUNK,
    __view: view,
    __args: args,
    __thunk: thunk,
    __node: undefined,
  };
}

// FACTS

function _VirtualDom_on(key, handler) {
  return { $: "aK1_EVENT", __key: key, __value: handler };
}

function _VirtualDom_style(key, value) {
  return { $: "aK1_STYLE", __key: key, __value: value };
}

function _VirtualDom_property(key, value) {
  return { $: "aK1_PROP", __key: key, __value: value };
}

function _VirtualDom_attribute(key, value) {
  return { $: "aK1_ATTR", __key: key, __value: value };
}

function _VirtualDom_attributeNS(namespace, key, value) {
  return {
    $: "aK1_ATTR_NS",
    __key: key,
    __value: { __namespace: namespace, __value: value },
  };
}

// XSS ATTACK VECTOR CHECKS (stock's PROD variants)

// These were stock's, and a security review (geng-lang
// docs/security-review-2026-11-30.md L3) found three ways past them: a tag
// is matched without case, since `SCRIPT` makes a <script> that runs; a URL
// is read as the browser's URL parser reads it, which drops leading and
// trailing C0 controls and spaces and every tab, CR and LF, so that
// "\x01javascript:" and "java\tscript:" are refused as "javascript:" is; and
// `srcdoc`, whose value is a page of HTML, is kept from attributes and
// properties as innerHTML is.

function _VirtualDom_noScript(tag) {
  return String(tag).toLowerCase() == "script" ? "p" : tag;
}

function _VirtualDom_noOnOrFormAction(key) {
  return /^(on|formAction$|srcdoc$)/i.test(key) ? "data-" + key : key;
}

function _VirtualDom_noInnerHtmlOrFormAction(key) {
  return key == "innerHTML" ||
    key == "outerHTML" ||
    key == "formAction" ||
    key == "srcdoc"
    ? "data-" + key
    : key;
}

function _VirtualDom_noJavaScriptOrHtmlUri(value) {
  var url = String(value)
    .replace(/^[\u0000-\u0020]+|[\u0000-\u0020]+$/g, "")
    .replace(/[\t\n\r]/g, "");
  return /^(javascript:|data:text\/html)/i.test(url) ? "" : value;
}

// MAP FACTS

function _VirtualDom_mapAttribute(func, attr) {
  return attr.$ === "aK1_EVENT"
    ? _VirtualDom_on(attr.__key, _VirtualDom_mapHandler(func, attr.__value))
    : attr;
}

function _VirtualDom_mapHandler(func, handler) {
  var run = handler.run;
  return {
    passive: handler.passive,
    run: function (event) {
      var result = run(event);
      return result === null
        ? null
        : {
            message: func(result.message),
            stopPropagation: result.stopPropagation,
            preventDefault: result.preventDefault,
          };
    },
  };
}

// ORGANIZE FACTS

function _VirtualDom_organizeFacts(factList) {
  for (var facts = {}, i = 0; i < factList.length; i++) {
    var entry = factList[i];

    var tag = entry.$;
    var key = entry.__key;
    var value = entry.__value;

    if (tag === "aK1_PROP") {
      key === "className"
        ? _VirtualDom_addClass(facts, key, value)
        : (facts[key] = value);

      continue;
    }

    // An attribute with no name is no attribute: `attribute "" ""` is how a
    // view says "nothing here", and `setAttribute("")` throws, which drew
    // nothing at all (browser#71; geng-lang gren-open-issues.md §GI10).
    if ((tag === "aK1_ATTR" || tag === "aK1_ATTR_NS") && key === "") {
      continue;
    }

    var subFacts = facts[tag] || (facts[tag] = {});
    tag === "aK1_ATTR" && key === "class"
      ? _VirtualDom_addClass(subFacts, key, value)
      : (subFacts[key] = value);
  }

  return facts;
}

function _VirtualDom_addClass(object, key, newClass) {
  var classes = object[key];
  object[key] = classes ? classes + " " + newClass : newClass;
}

// RENDER

function _VirtualDom_render(vNode, eventNode) {
  var tag = vNode.$;

  if (tag === K2_THUNK) {
    return _VirtualDom_render(
      vNode.__node || (vNode.__node = vNode.__thunk()),
      eventNode,
    );
  }

  if (tag === K2_TEXT) {
    return _VirtualDom_doc.createTextNode(vNode.__text);
  }

  if (tag === K2_TAGGER) {
    var subNode = vNode.__node;
    var tagger = vNode.__tagger;

    while (subNode.$ === K2_TAGGER) {
      typeof tagger !== "object"
        ? (tagger = [tagger, subNode.__tagger])
        : tagger.push(subNode.__tagger);

      subNode = subNode.__node;
    }

    var subEventRoot = { __tagger: tagger, __parent: eventNode };
    var domNode = _VirtualDom_render(subNode, subEventRoot);
    domNode.gren_event_node_ref = subEventRoot;
    return domNode;
  }

  if (tag === K2_CUSTOM) {
    var domNode = vNode.__render(vNode.__model);
    _VirtualDom_applyFacts(domNode, eventNode, vNode.__facts);
    return domNode;
  }

  // at this point `tag` must be K2_NODE or K2_KEYED_NODE

  var domNode = vNode.__namespace
    ? _VirtualDom_doc.createElementNS(vNode.__namespace, vNode.__tag)
    : _VirtualDom_doc.createElement(vNode.__tag);

  for (var kids = vNode.__kids, i = 0; i < kids.length; i++) {
    _VirtualDom_appendChild(
      domNode,
      _VirtualDom_render(
        tag === K2_NODE ? kids[i] : kids[i].__$node,
        eventNode,
      ),
    );
  }

  // After the children: an `<option value="">` with no text yet already
  // answers "" for its value, so the value was not set, and once its text
  // came it answered that instead, with no `value` attribute, so a required
  // select's placeholder passed (browser#55, #82). A select's value likewise
  // needs its options there.
  _VirtualDom_applyFacts(domNode, eventNode, vNode.__facts);

  return domNode;
}

// APPLY FACTS

// Attributes, then properties with `value` and `checked` last, then styles
// and events: a range input's value set before its `step` attribute, or its
// `step` property, was rounded to the old step (browser#62; geng-lang
// gren-open-issues.md §GI10). Otherwise the view's order is kept.
function _VirtualDom_applyFacts(domNode, eventNode, facts) {
  facts.aK1_ATTR && _VirtualDom_applyAttrs(domNode, facts.aK1_ATTR);
  facts.aK1_ATTR_NS && _VirtualDom_applyAttrsNS(domNode, facts.aK1_ATTR_NS);

  for (var key in facts) {
    if (
      key !== "aK1_STYLE" &&
      key !== "aK1_EVENT" &&
      key !== "aK1_ATTR" &&
      key !== "aK1_ATTR_NS" &&
      key !== "value" &&
      key !== "checked"
    ) {
      _VirtualDom_applyProperty(domNode, key, facts[key]);
    }
  }
  "value" in facts && _VirtualDom_applyProperty(domNode, "value", facts.value);
  "checked" in facts &&
    _VirtualDom_applyProperty(domNode, "checked", facts.checked);

  facts.aK1_STYLE && _VirtualDom_applyStyles(domNode, facts.aK1_STYLE);
  facts.aK1_EVENT &&
    _VirtualDom_applyEvents(domNode, eventNode, facts.aK1_EVENT);
}

// What a removed property is set to: a string's attribute is removed, as if
// it was never set, where "" made a link to this page out of a reused `<a>`,
// an always-invalid input out of `pattern`, and a label for nothing out of
// `for` (browser#75, #83).
var _VirtualDom_REMOVED_STRING = { removed: "string" };
var _VirtualDom_REMOVED_OTHER = { removed: "other" };

var _VirtualDom_propertyAttributes = {
  className: "class",
  htmlFor: "for",
  readOnly: "readonly",
  tabIndex: "tabindex",
  maxLength: "maxlength",
  minLength: "minlength",
  acceptCharset: "accept-charset",
  httpEquiv: "http-equiv",
};

function _VirtualDom_applyProperty(domNode, key, value) {
  if (value === _VirtualDom_REMOVED_STRING || value === _VirtualDom_REMOVED_OTHER) {
    var attr = _VirtualDom_propertyAttributes[key] || key.toLowerCase();
    if (
      key !== "value" &&
      key !== "checked" &&
      domNode.hasAttribute &&
      domNode.hasAttribute(attr)
    ) {
      domNode.removeAttribute(attr);
      return;
    }
    value = value === _VirtualDom_REMOVED_STRING ? "" : null;
  }

  if (key === "checked" && _VirtualDom_heldChecked(domNode, value)) {
    return;
  }

  if ((key === "value" || key === "checked") && domNode[key] === value) {
    return;
  }

  try {
    domNode[key] = value;
  } catch (e) {
    // A property with a getter and no setter, such as a textarea's or a
    // select's `type`: in sloppy JavaScript the assignment did nothing, and
    // here it threw out of the redraw and stopped the program (browser#64,
    // #92, #93). Nothing is lost by doing nothing.
    if (!(e instanceof TypeError)) {
      throw e;
    }
  }
}

// A click on a checkbox or radio button changes `checked` before its
// listeners run, and `change` comes after them. A redraw in a click listener,
// which here is any listener with a message (the redraw is immediate),
// set `checked` back from a model that had not heard of the click, so
// `onCheck` then read the old value and the box never ticked (browser#74).
// During that click the element's `checked` is left alone, and what the
// view wanted is set once the click's events are over.
var _VirtualDom_currentEvent = null;

function _VirtualDom_heldChecked(domNode, value) {
  var event = _VirtualDom_currentEvent;
  if (!event || event.type !== "click" || event.target !== domNode) {
    // A later redraw, `onCheck`'s, is what the view wants now, and is what
    // is set once the click is over.
    domNode.grenHeldChecked && (domNode.grenHeldChecked.value = value);
    return false;
  }
  var pending = domNode.grenHeldChecked;
  domNode.grenHeldChecked = { value: value };
  if (!pending) {
    setTimeout(function () {
      var held = domNode.grenHeldChecked;
      domNode.grenHeldChecked = undefined;
      if (held && domNode.checked !== held.value) {
        domNode.checked = held.value;
      }
    }, 0);
  }
  return true;
}

// APPLY STYLES

// Removals first: removing a shorthand (`padding`) clears its longhands
// (`padding-top`), so a longhand the view still has is set after it, and the
// diff sends every style when it sends a removal (browser#57, #78). A custom
// property (`--size`) is not a field of the style object and needs
// `setProperty` (browser#63).
function _VirtualDom_applyStyles(domNode, styles) {
  var domNodeStyle = domNode.style;

  for (var key in styles) {
    styles[key] === "" && _VirtualDom_setStyle(domNodeStyle, key, "");
  }
  for (var key in styles) {
    styles[key] !== "" && _VirtualDom_setStyle(domNodeStyle, key, styles[key]);
  }
}

function _VirtualDom_setStyle(domNodeStyle, key, value) {
  if (key.charCodeAt(0) === 45 && key.charCodeAt(1) === 45) {
    value === ""
      ? domNodeStyle.removeProperty(key)
      : domNodeStyle.setProperty(key, value);
  } else {
    domNodeStyle[key] = value;
  }
}

// APPLY ATTRS

function _VirtualDom_applyAttrs(domNode, attrs) {
  for (var key in attrs) {
    var value = attrs[key];
    typeof value !== "undefined"
      ? domNode.setAttribute(key, value)
      : domNode.removeAttribute(key);
  }
}

// APPLY NAMESPACED ATTRS

function _VirtualDom_applyAttrsNS(domNode, nsAttrs) {
  for (var key in nsAttrs) {
    var pair = nsAttrs[key];
    var namespace = pair.__namespace;
    var value = pair.__value;

    typeof value !== "undefined"
      ? domNode.setAttributeNS(namespace, key, value)
      : domNode.removeAttributeNS(namespace, key);
  }
}

// APPLY EVENTS

function _VirtualDom_applyEvents(domNode, eventNode, events) {
  var allCallbacks = domNode.grenFs || (domNode.grenFs = {});

  for (var key in events) {
    var newHandler = events[key];
    var oldCallback = allCallbacks[key];

    if (!newHandler) {
      domNode.removeEventListener(key, oldCallback);
      allCallbacks[key] = undefined;
      continue;
    }

    if (oldCallback) {
      var oldHandler = oldCallback.__handler;
      if (oldHandler.passive === newHandler.passive) {
        oldCallback.__handler = newHandler;
        continue;
      }
      domNode.removeEventListener(key, oldCallback);
    }

    oldCallback = _VirtualDom_makeCallback(eventNode, newHandler);
    domNode.addEventListener(
      key,
      oldCallback,
      _VirtualDom_passiveSupported && {
        passive: newHandler.passive,
      },
    );
    allCallbacks[key] = oldCallback;
  }
}

// PASSIVE EVENTS

var _VirtualDom_passiveSupported;

try {
  window.addEventListener(
    "t",
    null,
    Object.defineProperty({}, "passive", {
      get: function () {
        _VirtualDom_passiveSupported = true;
      },
    }),
  );
} catch (e) {}

// EVENT HANDLERS

function _VirtualDom_makeCallback(eventNode, initialHandler) {
  function callback(event) {
    // A node the view no longer has delivers nothing: its tagger may already
    // be the new view's, and a `blur` as a focused input is removed, or an
    // image's late `load`, arrived as a message of another type (browser#77,
    // #86).
    if (callback.__retired) {
      return;
    }

    var outer = _VirtualDom_currentEvent;
    _VirtualDom_currentEvent = event;
    try {
      callback.__run(event);
    } finally {
      _VirtualDom_currentEvent = outer;
    }
  }

  callback.__run = function (event) {
    var result = callback.__handler.run(event);

    if (result === null) {
      return;
    }

    var message = result.message;
    var stopPropagation = result.stopPropagation;
    stopPropagation && event.stopPropagation();
    result.preventDefault && event.preventDefault();
    var currentEventNode = eventNode;
    var tagger;
    var i;
    while ((tagger = currentEventNode.__tagger)) {
      if (typeof tagger == "function") {
        message = tagger(message);
      } else {
        for (var i = tagger.length; i--; ) {
          message = tagger[i](message);
        }
      }
      currentEventNode = currentEventNode.__parent;
    }
    currentEventNode(message, stopPropagation); // stopPropagation implies isSync
  };

  callback.__handler = initialHandler;

  return callback;
}

function _VirtualDom_equalEvents(x, y) {
  return x.passive === y.passive && x.run === y.run;
}

// DIFF

// TODO: Should we do patches like in iOS?
//
// type Patch
//   = At Int Patch
//   | Batch (List Patch)
//   | Change ...
//
// How could it not be better?
//
function _VirtualDom_diff(x, y) {
  var patches = [];
  _VirtualDom_diffHelp(x, y, patches, 0);
  return patches;
}

function _VirtualDom_pushPatch(patches, type, index, data) {
  var patch = {
    $: type,
    __index: index,
    __data: data,
    __domNode: undefined,
    __eventNode: undefined,
  };
  patches.push(patch);
  return patch;
}

function _VirtualDom_diffHelp(x, y, patches, index) {
  if (x === y) {
    return;
  }

  var xType = x.$;
  var yType = y.$;

  // Bail if you run into different types of nodes. Implies that the
  // structure has changed significantly and it's not worth a diff.
  if (xType !== yType) {
    if (xType === K2_NODE && yType === K2_KEYED_NODE) {
      y = _VirtualDom_dekey(y);
      yType = K2_NODE;
    } else {
      _VirtualDom_pushPatch(patches, K3_REDRAW, index, y);
      return;
    }
  }

  // Now we know that both nodes are the same $.
  switch (yType) {
    case K2_THUNK:
      var xArgs = x.__args;
      var yArgs = y.__args;
      var i = xArgs.length;
      var same = i === yArgs.length && x.__view === y.__view;
      while (same && i--) {
        same = xArgs[i] === yArgs[i];
      }
      if (same) {
        y.__node = x.__node;
        return;
      }
      y.__node = y.__thunk();
      var subPatches = [];
      _VirtualDom_diffHelp(x.__node, y.__node, subPatches, 0);
      subPatches.length > 0 &&
        _VirtualDom_pushPatch(patches, K3_THUNK, index, subPatches);
      return;

    case K2_TAGGER:
      // gather nested taggers
      var xTaggers = x.__tagger;
      var yTaggers = y.__tagger;
      var nesting = false;

      var xSubNode = x.__node;
      while (xSubNode.$ === K2_TAGGER) {
        nesting = true;

        typeof xTaggers !== "object"
          ? (xTaggers = [xTaggers, xSubNode.__tagger])
          : xTaggers.push(xSubNode.__tagger);

        xSubNode = xSubNode.__node;
      }

      var ySubNode = y.__node;
      while (ySubNode.$ === K2_TAGGER) {
        nesting = true;

        typeof yTaggers !== "object"
          ? (yTaggers = [yTaggers, ySubNode.__tagger])
          : yTaggers.push(ySubNode.__tagger);

        ySubNode = ySubNode.__node;
      }

      // Just bail if different numbers of taggers. This implies the
      // structure of the virtual DOM has changed.
      if (nesting && xTaggers.length !== yTaggers.length) {
        _VirtualDom_pushPatch(patches, K3_REDRAW, index, y);
        return;
      }

      // check if taggers are "the same"
      if (
        nesting
          ? !_VirtualDom_pairwiseRefEqual(xTaggers, yTaggers)
          : xTaggers !== yTaggers
      ) {
        _VirtualDom_pushPatch(patches, K3_TAGGER, index, yTaggers);
      }

      // diff everything below the taggers
      _VirtualDom_diffHelp(xSubNode, ySubNode, patches, index + 1);
      return;

    case K2_TEXT:
      if (x.__text !== y.__text) {
        _VirtualDom_pushPatch(patches, K3_TEXT, index, y.__text);
      }
      return;

    case K2_NODE:
      _VirtualDom_diffNodes(x, y, patches, index, _VirtualDom_diffKids);
      return;

    case K2_KEYED_NODE:
      _VirtualDom_diffNodes(x, y, patches, index, _VirtualDom_diffKeyedKids);
      return;

    case K2_CUSTOM:
      if (x.__render !== y.__render) {
        _VirtualDom_pushPatch(patches, K3_REDRAW, index, y);
        return;
      }

      var factsDiff = _VirtualDom_diffFacts(x.__facts, y.__facts);
      factsDiff && _VirtualDom_pushPatch(patches, K3_FACTS, index, factsDiff);

      var patch = y.__diff(x.__model, y.__model);
      patch && _VirtualDom_pushPatch(patches, K3_CUSTOM, index, patch);

      return;
  }
}

// assumes the incoming arrays are the same length
function _VirtualDom_pairwiseRefEqual(as, bs) {
  for (var i = 0; i < as.length; i++) {
    if (as[i] !== bs[i]) {
      return false;
    }
  }

  return true;
}

function _VirtualDom_diffNodes(x, y, patches, index, diffKids) {
  // Bail if obvious indicators have changed. Implies more serious
  // structural changes such that it's not worth it to diff.
  if (x.__tag !== y.__tag || x.__namespace !== y.__namespace) {
    _VirtualDom_pushPatch(patches, K3_REDRAW, index, y);
    return;
  }

  // An input whose kind changes is a new input: patched, a password field
  // took over what was typed in the plain field before it, and showed it
  // (browser#84; geng-lang gren-open-issues.md §GI10).
  if (x.__tag === "input" && _VirtualDom_inputType(x) !== _VirtualDom_inputType(y)) {
    _VirtualDom_pushPatch(patches, K3_REDRAW, index, y);
    return;
  }

  var factsDiff = _VirtualDom_diffFacts(x.__facts, y.__facts);
  factsDiff && _VirtualDom_pushPatch(patches, K3_FACTS, index, factsDiff);

  diffKids(x, y, patches, index);
}

function _VirtualDom_inputType(vNode) {
  var facts = vNode.__facts;
  var type = "type" in facts ? facts.type : facts.aK1_ATTR && facts.aK1_ATTR.type;
  return typeof type === "string" ? type.toLowerCase() : "text";
}

// DIFF FACTS

// TODO Instead of creating a new diff object, it's possible to just test if
// there *is* a diff. During the actual patch, do the diff again and make the
// modifications directly. This way, there's no new allocations. Worth it?
function _VirtualDom_diffFacts(x, y, category) {
  var diff;

  // look for changes and removals
  for (var xKey in x) {
    if (
      xKey === "aK1_STYLE" ||
      xKey === "aK1_EVENT" ||
      xKey === "aK1_ATTR" ||
      xKey === "aK1_ATTR_NS"
    ) {
      var subDiff = _VirtualDom_diffFacts(x[xKey], y[xKey] || {}, xKey);
      if (subDiff && xKey === "aK1_STYLE") {
        // A removal clears what the remaining styles share with it, so they
        // are all set again after it (see '_VirtualDom_applyStyles').
        for (var k in subDiff) {
          if (subDiff[k] === "") {
            var ys = y[xKey] || {};
            for (var yk in ys) {
              subDiff[yk] = ys[yk];
            }
            break;
          }
        }
      }
      if (subDiff) {
        diff = diff || {};
        diff[xKey] = subDiff;
      }
      continue;
    }

    // remove if not in the new facts
    if (!(xKey in y)) {
      diff = diff || {};
      diff[xKey] = !category
        ? typeof x[xKey] === "string"
          ? _VirtualDom_REMOVED_STRING
          : _VirtualDom_REMOVED_OTHER
        : category === "aK1_STYLE"
          ? ""
          : category === "aK1_EVENT" || category === "aK1_ATTR"
            ? undefined
            : { __namespace: x[xKey].__namespace, __value: undefined };

      continue;
    }

    var xValue = x[xKey];
    var yValue = y[xKey];

    // reference equal, so don't worry about it
    if (
      (xValue === yValue && xKey !== "value" && xKey !== "checked") ||
      (category === "aK1_EVENT" && _VirtualDom_equalEvents(xValue, yValue))
    ) {
      continue;
    }

    diff = diff || {};
    diff[xKey] = yValue;
  }

  // add new stuff
  for (var yKey in y) {
    if (!(yKey in x)) {
      diff = diff || {};
      diff[yKey] = y[yKey];
    }
  }

  return diff;
}

// DIFF KIDS

function _VirtualDom_diffKids(xParent, yParent, patches, index) {
  var xKids = xParent.__kids;
  var yKids = yParent.__kids;

  var xLen = xKids.length;
  var yLen = yKids.length;

  // FIGURE OUT IF THERE ARE INSERTS OR REMOVALS

  if (xLen > yLen) {
    _VirtualDom_pushPatch(patches, K3_REMOVE_LAST, index, {
      __length: yLen,
      __diff: xLen - yLen,
    });
  } else if (xLen < yLen) {
    _VirtualDom_pushPatch(patches, K3_APPEND, index, {
      __length: xLen,
      __kids: yKids,
    });
  }

  // PAIRWISE DIFF EVERYTHING ELSE

  for (var minLen = xLen < yLen ? xLen : yLen, i = 0; i < minLen; i++) {
    var xKid = xKids[i];
    _VirtualDom_diffHelp(xKid, yKids[i], patches, ++index);
    index += xKid.__descendantsCount || 0;
  }
}

// KEYED DIFF

function _VirtualDom_diffKeyedKids(xParent, yParent, patches, rootIndex) {
  var localPatches = [];

  var changes = {}; // Dict String Entry
  var inserts = []; // Array { index : Int, entry : Entry }
  // type Entry = { tag : String, vnode : VNode, index : Int, data : _ }

  var xKids = xParent.__kids;
  var yKids = yParent.__kids;
  var xLen = xKids.length;
  var yLen = yKids.length;
  var xIndex = 0;
  var yIndex = 0;

  var index = rootIndex;

  while (xIndex < xLen && yIndex < yLen) {
    var x = xKids[xIndex];
    var y = yKids[yIndex];

    var xKey = x.__$key;
    var yKey = y.__$key;
    var xNode = x.__$node;
    var yNode = y.__$node;

    var newMatch = undefined;
    var oldMatch = undefined;

    // check if keys match

    if (xKey === yKey) {
      index++;
      _VirtualDom_diffHelp(xNode, yNode, localPatches, index);
      index += xNode.__descendantsCount || 0;

      xIndex++;
      yIndex++;
      continue;
    }

    // look ahead 1 to detect insertions and removals.

    var xNext = xKids[xIndex + 1];
    var yNext = yKids[yIndex + 1];

    if (xNext) {
      var xNextKey = xNext.__$key;
      var xNextNode = xNext.__$node;
      oldMatch = yKey === xNextKey;
    }

    if (yNext) {
      var yNextKey = yNext.__$key;
      var yNextNode = yNext.__$node;
      newMatch = xKey === yNextKey;
    }

    // swap x and y
    if (newMatch && oldMatch) {
      index++;
      _VirtualDom_diffHelp(xNode, yNextNode, localPatches, index);
      _VirtualDom_insertNode(
        changes,
        localPatches,
        xKey,
        yNode,
        yIndex,
        inserts,
      );
      index += xNode.__descendantsCount || 0;

      index++;
      _VirtualDom_removeNode(changes, localPatches, xKey, xNextNode, index);
      index += xNextNode.__descendantsCount || 0;

      xIndex += 2;
      yIndex += 2;
      continue;
    }

    // insert y
    if (newMatch) {
      index++;
      _VirtualDom_insertNode(
        changes,
        localPatches,
        yKey,
        yNode,
        yIndex,
        inserts,
      );
      _VirtualDom_diffHelp(xNode, yNextNode, localPatches, index);
      index += xNode.__descendantsCount || 0;

      xIndex += 1;
      yIndex += 2;
      continue;
    }

    // remove x
    if (oldMatch) {
      index++;
      _VirtualDom_removeNode(changes, localPatches, xKey, xNode, index);
      index += xNode.__descendantsCount || 0;

      index++;
      _VirtualDom_diffHelp(xNextNode, yNode, localPatches, index);
      index += xNextNode.__descendantsCount || 0;

      xIndex += 2;
      yIndex += 1;
      continue;
    }

    // remove x, insert y
    if (xNext && xNextKey === yNextKey) {
      index++;
      _VirtualDom_removeNode(changes, localPatches, xKey, xNode, index);
      _VirtualDom_insertNode(
        changes,
        localPatches,
        yKey,
        yNode,
        yIndex,
        inserts,
      );
      index += xNode.__descendantsCount || 0;

      index++;
      _VirtualDom_diffHelp(xNextNode, yNextNode, localPatches, index);
      index += xNextNode.__descendantsCount || 0;

      xIndex += 2;
      yIndex += 2;
      continue;
    }

    break;
  }

  // eat up any remaining nodes with removeNode and insertNode

  while (xIndex < xLen) {
    index++;
    var x = xKids[xIndex];
    var xNode = x.__$node;
    _VirtualDom_removeNode(changes, localPatches, x.__$key, xNode, index);
    index += xNode.__descendantsCount || 0;
    xIndex++;
  }

  while (yIndex < yLen) {
    var endInserts = endInserts || [];
    var y = yKids[yIndex];
    _VirtualDom_insertNode(
      changes,
      localPatches,
      y.__$key,
      y.__$node,
      undefined,
      endInserts,
    );
    yIndex++;
  }

  if (localPatches.length > 0 || inserts.length > 0 || endInserts) {
    _VirtualDom_pushPatch(patches, K3_REORDER, rootIndex, {
      __patches: localPatches,
      __inserts: inserts,
      __endInserts: endInserts,
    });
  }
}

// CHANGES FROM KEYED DIFF

var _VirtualDom_POSTFIX = "_grenW6BL";

function _VirtualDom_insertNode(
  changes,
  localPatches,
  key,
  vnode,
  yIndex,
  inserts,
) {
  var entry = changes[key];

  // never seen this key before
  if (!entry) {
    entry = {
      __tag: K5_INSERT,
      __vnode: vnode,
      __index: yIndex,
      __data: undefined,
    };

    inserts.push({ __index: yIndex, __entry: entry });
    changes[key] = entry;

    return;
  }

  // this key was removed earlier, a match!
  if (entry.__tag === K5_REMOVE) {
    inserts.push({ __index: yIndex, __entry: entry });

    entry.__tag = K5_MOVE;
    var subPatches = [];
    _VirtualDom_diffHelp(entry.__vnode, vnode, subPatches, entry.__index);
    entry.__index = yIndex;
    entry.__data.__data = {
      __patches: subPatches,
      __entry: entry,
    };

    return;
  }

  // this key has already been inserted or moved, a duplicate!
  _VirtualDom_insertNode(
    changes,
    localPatches,
    key + _VirtualDom_POSTFIX,
    vnode,
    yIndex,
    inserts,
  );
}

function _VirtualDom_removeNode(changes, localPatches, key, vnode, index) {
  var entry = changes[key];

  // never seen this key before
  if (!entry) {
    var patch = _VirtualDom_pushPatch(
      localPatches,
      K3_REMOVE,
      index,
      undefined,
    );

    changes[key] = {
      __tag: K5_REMOVE,
      __vnode: vnode,
      __index: index,
      __data: patch,
    };

    return;
  }

  // this key was inserted earlier, a match!
  if (entry.__tag === K5_INSERT) {
    entry.__tag = K5_MOVE;
    var subPatches = [];
    _VirtualDom_diffHelp(vnode, entry.__vnode, subPatches, index);

    _VirtualDom_pushPatch(localPatches, K3_REMOVE, index, {
      __patches: subPatches,
      __entry: entry,
    });

    return;
  }

  // this key has already been removed or moved, a duplicate!
  _VirtualDom_removeNode(
    changes,
    localPatches,
    key + _VirtualDom_POSTFIX,
    vnode,
    index,
  );
}

// ADD DOM NODES
//
// Each DOM node has an "index" assigned in order of traversal. It is important
// to minimize our crawl over the actual DOM, so these indexes (along with the
// descendantsCount of virtual nodes) let us skip touching entire subtrees of
// the DOM if we know there are no patches there.

function _VirtualDom_addDomNodes(domNode, vNode, patches, eventNode) {
  _VirtualDom_addDomNodesHelp(
    domNode,
    vNode,
    patches,
    0,
    0,
    vNode.__descendantsCount,
    eventNode,
  );
}

// assumes `patches` is non-empty and indexes increase monotonically.
function _VirtualDom_addDomNodesHelp(
  domNode,
  vNode,
  patches,
  i,
  low,
  high,
  eventNode,
) {
  var patch = patches[i];
  var index = patch.__index;

  while (index === low) {
    var patchType = patch.$;

    if (patchType === K3_THUNK) {
      _VirtualDom_addDomNodes(domNode, vNode.__node, patch.__data, eventNode);
    } else if (patchType === K3_REORDER) {
      patch.__domNode = domNode;
      patch.__eventNode = eventNode;

      var subPatches = patch.__data.__patches;
      if (subPatches.length > 0) {
        _VirtualDom_addDomNodesHelp(
          domNode,
          vNode,
          subPatches,
          0,
          low,
          high,
          eventNode,
        );
      }
    } else if (patchType === K3_REMOVE) {
      patch.__domNode = domNode;
      patch.__eventNode = eventNode;

      var data = patch.__data;
      if (data) {
        data.__entry.__data = domNode;
        var subPatches = data.__patches;
        if (subPatches.length > 0) {
          _VirtualDom_addDomNodesHelp(
            domNode,
            vNode,
            subPatches,
            0,
            low,
            high,
            eventNode,
          );
        }
      }
    } else {
      patch.__domNode = domNode;
      patch.__eventNode = eventNode;
    }

    i++;

    if (!(patch = patches[i]) || (index = patch.__index) > high) {
      return i;
    }
  }

  var tag = vNode.$;

  if (tag === K2_TAGGER) {
    var subNode = vNode.__node;

    while (subNode.$ === K2_TAGGER) {
      subNode = subNode.__node;
    }

    return _VirtualDom_addDomNodesHelp(
      domNode,
      subNode,
      patches,
      i,
      low + 1,
      high,
      domNode.gren_event_node_ref,
    );
  }

  // tag must be K2_NODE or K2_KEYED_NODE at this point

  var vKids = vNode.__kids;
  var childNodes = domNode.childNodes;
  for (var j = 0; j < vKids.length; j++) {
    low++;
    var vKid = tag === K2_NODE ? vKids[j] : vKids[j].__$node;
    var nextLow = low + (vKid.__descendantsCount || 0);
    if (low <= index && index <= nextLow) {
      i = _VirtualDom_addDomNodesHelp(
        childNodes[j],
        vKid,
        patches,
        i,
        low,
        nextLow,
        eventNode,
      );
      if (!(patch = patches[i]) || (index = patch.__index) > high) {
        return i;
      }
    }
    low = nextLow;
  }
  return i;
}

// APPLY PATCHES

function _VirtualDom_applyPatches(
  rootDomNode,
  oldVirtualNode,
  patches,
  eventNode,
) {
  if (patches.length === 0) {
    return rootDomNode;
  }

  _VirtualDom_addDomNodes(rootDomNode, oldVirtualNode, patches, eventNode);
  return _VirtualDom_applyPatchesHelp(rootDomNode, patches);
}

function _VirtualDom_applyPatchesHelp(rootDomNode, patches) {
  for (var i = 0; i < patches.length; i++) {
    var patch = patches[i];
    var localDomNode = patch.__domNode;
    var newNode = _VirtualDom_applyPatch(localDomNode, patch);
    if (localDomNode === rootDomNode) {
      rootDomNode = newNode;
    }
  }
  return rootDomNode;
}

function _VirtualDom_applyPatch(domNode, patch) {
  switch (patch.$) {
    case K3_REDRAW:
      return _VirtualDom_applyPatchRedraw(
        domNode,
        patch.__data,
        patch.__eventNode,
      );

    case K3_FACTS:
      _VirtualDom_applyFacts(domNode, patch.__eventNode, patch.__data);
      return domNode;

    case K3_TEXT:
      domNode.replaceData(0, domNode.length, patch.__data);
      return domNode;

    case K3_THUNK:
      return _VirtualDom_applyPatchesHelp(domNode, patch.__data);

    case K3_TAGGER:
      if (domNode.gren_event_node_ref) {
        domNode.gren_event_node_ref.__tagger = patch.__data;
      } else {
        domNode.gren_event_node_ref = {
          __tagger: patch.__data,
          __parent: patch.__eventNode,
        };
      }
      return domNode;

    case K3_REMOVE_LAST:
      var data = patch.__data;
      for (var i = 0; i < data.__diff; i++) {
        var gone = domNode.childNodes[data.__length];
        _VirtualDom_retire(gone);
        domNode.removeChild(gone);
      }
      return domNode;

    case K3_APPEND:
      var data = patch.__data;
      var kids = data.__kids;
      var i = data.__length;
      var theEnd = domNode.childNodes[i];
      for (; i < kids.length; i++) {
        domNode.insertBefore(
          _VirtualDom_render(kids[i], patch.__eventNode),
          theEnd,
        );
      }
      return domNode;

    case K3_REMOVE:
      var data = patch.__data;
      if (!data) {
        _VirtualDom_retire(domNode);
        domNode.parentNode.removeChild(domNode);
        return domNode;
      }
      var entry = data.__entry;
      if (typeof entry.__index !== "undefined") {
        domNode.parentNode.removeChild(domNode);
      }
      entry.__data = _VirtualDom_applyPatchesHelp(domNode, data.__patches);
      return domNode;

    case K3_REORDER:
      return _VirtualDom_applyPatchReorder(domNode, patch);

    case K3_CUSTOM:
      return patch.__data(domNode);

    default:
      throw new Error("VirtualDom: an unknown patch");
  }
}

function _VirtualDom_applyPatchRedraw(domNode, vNode, eventNode) {
  var parentNode = domNode.parentNode;
  var newNode = _VirtualDom_render(vNode, eventNode);

  if (!newNode.gren_event_node_ref) {
    newNode.gren_event_node_ref = domNode.gren_event_node_ref;
  }

  if (parentNode && newNode !== domNode) {
    _VirtualDom_retire(domNode);
    parentNode.replaceChild(newNode, domNode);
  }
  return newNode;
}

// Every listener in a subtree the view has dropped stops delivering, before
// the subtree leaves the document, since leaving it can fire `blur`.
function _VirtualDom_retire(domNode) {
  var callbacks = domNode.grenFs;
  if (callbacks) {
    for (var key in callbacks) {
      callbacks[key] && (callbacks[key].__retired = true);
    }
  }
  for (var kid = domNode.firstChild; kid; kid = kid.nextSibling) {
    _VirtualDom_retire(kid);
  }
}

function _VirtualDom_applyPatchReorder(domNode, patch) {
  var data = patch.__data;

  // remove end inserts
  var frag = _VirtualDom_applyPatchReorderEndInsertsHelp(
    data.__endInserts,
    patch,
  );

  // removals
  domNode = _VirtualDom_applyPatchesHelp(domNode, data.__patches);

  // inserts
  var inserts = data.__inserts;
  for (var i = 0; i < inserts.length; i++) {
    var insert = inserts[i];
    var entry = insert.__entry;
    var node =
      entry.__tag === K5_MOVE
        ? entry.__data
        : _VirtualDom_render(entry.__vnode, patch.__eventNode);
    domNode.insertBefore(node, domNode.childNodes[insert.__index]);
  }

  // add end inserts
  if (frag) {
    _VirtualDom_appendChild(domNode, frag);
  }

  return domNode;
}

function _VirtualDom_applyPatchReorderEndInsertsHelp(endInserts, patch) {
  if (!endInserts) {
    return;
  }

  var frag = _VirtualDom_doc.createDocumentFragment();
  for (var i = 0; i < endInserts.length; i++) {
    var insert = endInserts[i];
    var entry = insert.__entry;
    _VirtualDom_appendChild(
      frag,
      entry.__tag === K5_MOVE
        ? entry.__data
        : _VirtualDom_render(entry.__vnode, patch.__eventNode),
    );
  }
  return frag;
}

function _VirtualDom_virtualize(node) {
  // TEXT NODES

  if (node.nodeType === 3) {
    return _VirtualDom_text(node.textContent);
  }

  // WEIRD NODES

  if (node.nodeType !== 1) {
    return _VirtualDom_text("");
  }

  // ELEMENT NODES

  var attrs = node.attributes;
  var attrList = new Array(attrs.length);

  for (var i = 0; i < attrs.length; i++) {
    var attr = attrs[i];
    var name = attr.name;
    var value = attr.value;
    attrList[i] = _VirtualDom_attribute(name, value);
  }

  var tag = node.tagName.toLowerCase();
  var kids = node.childNodes;
  var kidList = new Array(kids.length);

  for (var i = 0; i < kids.length; i++) {
    kidList[i] = _VirtualDom_virtualize(kids[i]);
  }

  return _VirtualDom_nodeNS(undefined, tag, attrList, kidList);
}

function _VirtualDom_dekey(keyedNode) {
  var keyedKids = keyedNode.__kids;
  var len = keyedKids.length;
  var kids = new Array(len);

  for (var i = 0; i < len; i++) {
    kids[i] = keyedKids[i].b;
  }

  return {
    $: K2_NODE,
    __tag: keyedNode.__tag,
    __facts: keyedNode.__facts,
    __kids: kids,
    __namespace: keyedNode.__namespace,
    __descendantsCount: keyedNode.__descendantsCount,
  };
}

// THE EXTERNS
//
// Pure ones build values; `mount` and `redraw` are tasks, called with succeed
// and fail after their arguments (D193).

function text(string) {
  return _VirtualDom_text(string);
}

function node(tag, attributes, kids) {
  return _VirtualDom_nodeNS(undefined, _VirtualDom_noScript(tag), attributes, kids);
}

function nodeNS(namespace, tag, attributes, kids) {
  return _VirtualDom_nodeNS(namespace, _VirtualDom_noScript(tag), attributes, kids);
}

// A keyed node's kids arrive as two arrays, since a { key, node } record does
// not cross (D192).
function keyedNode(tag, attributes, keys, kids) {
  var keyed = new Array(kids.length);
  for (var i = 0; i < kids.length; i++) {
    keyed[i] = { __$key: keys[i], __$node: kids[i] };
  }
  return _VirtualDom_keyedNodeNS(undefined, _VirtualDom_noScript(tag), attributes, keyed);
}

// A foreign element (Html.foreign, browser.md §BR13) is stock's custom node
// with no model: its render makes the element, and its diff answers no patch,
// so after the first render only its facts are diffed and what JavaScript put
// inside it stays. The render is one function per tag, since the diff redraws
// a custom node whose render is not the one before: a changed tag is a new
// element.
var _VirtualDom_foreignRenders = Object.create(null);

function _VirtualDom_foreignUnchanged(x, y) {
  return false;
}

function foreign(tag, attributes) {
  var safe = _VirtualDom_noScript(tag);
  var render =
    _VirtualDom_foreignRenders[safe] ||
    (_VirtualDom_foreignRenders[safe] = function (t) {
      return _VirtualDom_doc.createElement(t);
    });
  return _VirtualDom_custom(attributes, safe, render, _VirtualDom_foreignUnchanged);
}

function map(tagger, html) {
  return _VirtualDom_map(tagger, html);
}

function attribute(key, value) {
  return _VirtualDom_attribute(
    _VirtualDom_noAnimatedHref(_VirtualDom_noOnOrFormAction(key), value),
    _VirtualDom_noJavaScriptOrHtmlUri(value),
  );
}

function attributeNS(namespace, key, value) {
  return _VirtualDom_attributeNS(
    namespace,
    _VirtualDom_noAnimatedHref(_VirtualDom_noOnOrFormAction(key), value),
    _VirtualDom_noJavaScriptOrHtmlUri(value),
  );
}

// An SVG animation (`animate`, `set`) names the attribute it changes with
// `attributeName`, and its `values`, `from`, `to` and `by` are what it puts
// there: `values="0;javascript:..."` starts with no `javascript:` for the
// check on values to see, and puts one on a link's `href` a step later. So an
// animation may not name an `href` or an `on...` attribute: its
// `attributeName` is kept as `data-attributeName`, and it changes nothing
// (geng-lang Svg, ohnotype's wishlist item 1).
function _VirtualDom_noAnimatedHref(key, value) {
  return /^attributeName$/i.test(key) &&
    /^\s*((xlink:)?href|on)/i.test(String(value))
    ? "data-" + key
    : key;
}

function style(key, value) {
  return _VirtualDom_style(key, value);
}

// A property's value arrives as JSON text: Html.Attributes encodes its
// Json.Value, since a Geng custom type does not cross (D192) and core does
// not expose a fold over one.
function property(key, json) {
  var value = JSON.parse(json);
  var safe =
    typeof value === "string" ? _VirtualDom_noJavaScriptOrHtmlUri(value) : value;
  return _VirtualDom_property(_VirtualDom_noInnerHtmlOrFormAction(key), safe);
}

function on(key, passive, run) {
  return _VirtualDom_on(key, { passive: passive, run: run });
}

function mapAttribute(func, attr) {
  return _VirtualDom_mapAttribute(func, attr);
}

// The element with this id becomes the program's view, or a new <div> with
// the id at the end of the body when the page has none. It is read as a
// virtual node, so the first redraw patches it rather than replacing it, as
// stock's Browser.element did. A message from an event is emitted into the
// source.
function mount(id, source, succeed, fail) {
  var domNode = _VirtualDom_doc.getElementById(id);
  if (!domNode) {
    domNode = _VirtualDom_doc.createElement("div");
    domNode.id = id;
    _VirtualDom_doc.body.appendChild(domNode);
  }
  succeed({
    domNode: domNode,
    vNode: _VirtualDom_virtualize(domNode),
    eventNode: function (message) {
      source.emit(message);
    },
  });
}

// What waits for the next draw: Browser.Navigation's intercepted
// navigations, whose scroll is restored once the view of their change is
// drawn (geng-lang docs/browser.md §BR23.4). Keyed by Symbol.for, so no extern
// needs another's names.
var _VirtualDom_drawnKey = Symbol.for("geng.browser.drawn");

function redraw(view, html, succeed, fail) {
  var patches = _VirtualDom_diff(view.vNode, html);
  view.domNode = _VirtualDom_applyPatches(view.domNode, view.vNode, patches, view.eventNode);
  view.vNode = html;
  var waiting = globalThis[_VirtualDom_drawnKey];
  if (waiting && waiting.length > 0) {
    globalThis[_VirtualDom_drawnKey] = [];
    for (var i = 0; i < waiting.length; i++) {
      waiting[i]();
    }
  }
  succeed({});
}

;return {map: typeof map === 'undefined' ? undefined : map, mapAttribute: typeof mapAttribute === 'undefined' ? undefined : mapAttribute, mount: typeof mount === 'undefined' ? undefined : mount, node: typeof node === 'undefined' ? undefined : node, on: typeof on === 'undefined' ? undefined : on, property: typeof property === 'undefined' ? undefined : property, redraw: typeof redraw === 'undefined' ? undefined : redraw, text: typeof text === 'undefined' ? undefined : text};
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

;return {shortestDigits: typeof shortestDigits === 'undefined' ? undefined : shortestDigits};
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
var $core$$Array$sliceBound$ = function(index, len) {
	var $m2 = index < 0;
	if ($m2) {
		var fromEnd = (len + index) | 0;
		var $m0 = fromEnd < 0;
		if ($m0) {
			return 0;
		} else {
		}
		return fromEnd;
	} else {
	}
	var $m1 = len < index;
	if ($m1) {
		return len;
	} else {
	}
	return index;
};
var $core$$Array$sliceBound = F2($core$$Array$sliceBound$);
var $core$$Array$slice$ = function(from, to, array) {
	var len = _Arr_len(array);
	var start = $core$$Array$sliceBound$(from, len);
	var end = $core$$Array$sliceBound$(to, len);
	var $m0 = start < end;
	if ($m0) {
		return _Arr_slice(array, start, end);
	} else {
	}
	return [  ];
};
var $core$$Array$slice = F3($core$$Array$slice$);
var $core$$Array$dropFirst$ = function(n, array) {
	var $m0 = n < 1;
	if ($m0) {
		return array;
	} else {
	}
	return $core$$Array$slice$(n, _Arr_len(array), array);
};
var $core$$Array$dropFirst = F2($core$$Array$dropFirst$);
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
var $core$$Basics$and$ = function(a, b) {
	if (a) {
		return b;
	} else {
	}
	return false;
};
var $core$$Basics$and = F2($core$$Basics$and$);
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
var $core$$Basics$intToFloat = function($0) {
	return $0;
};
var $core$$Basics$lt$saf98fe07$ = function(a, b) {
	var $m2 = a !== a;
	if ($m2) {
		var $m0 = b !== b;
		if ($m0) {
			return false;
		} else {
		}
		return false;
	} else {
	}
	var $m1 = b !== b;
	if ($m1) {
		return true;
	} else {
	}
	return a < b;
};
var $core$$Basics$lt$saf98fe07 = F2($core$$Basics$lt$saf98fe07$);
var $core$$Basics$not = function(bool) {
	if (bool) {
		return false;
	} else {
	}
	return true;
};
var $core$$Array$get$ = function(index, array) {
	var len = _Arr_len(array);
	actual$9: {
		var $m0 = index < 0;
		if ($m0) {
			var actual = (len + index) | 0;
			break actual$9;
		} else {
		}
		var actual = index;
		break actual$9;
	}
	$m2$9: {
		var $m1 = actual < 0;
		if ($m1) {
			var $m2 = true;
			break $m2$9;
		} else {
		}
		var $m2 = !(actual < len);
		break $m2$9;
	}
	if ($m2) {
		return $core$$Maybe$Nothing;
	} else {
	}
	return { $: 'Just', a: _Arr_get(array, actual) };
};
var $core$$Array$get = F2($core$$Array$get$);
var $core$$Array$first = function(array) {
	return $core$$Array$get$(0, array);
};
var $core$$Array$popFirst = function(array) {
	var $m0 = $core$$Array$first(array);
	if ($m0.$ === 'Just') {
		var value = $m0.a;
		return { $: 'Just', a: { first: value, rest: $core$$Array$dropFirst$(1, array) } };
	} else {
	}
	return $core$$Maybe$Nothing;
};
var $core$$Basics$ge$s1b6f0e92$ = function(a, b) {
	return !$core$$Basics$lt$saf98fe07$(a, b);
};
var $core$$Basics$ge$s1b6f0e92 = F2($core$$Basics$ge$s1b6f0e92$);
var $core$$Basics$ge$sf0447c9e$ = function(a, b) {
	return !(a < b);
};
var $core$$Basics$ge$sf0447c9e = F2($core$$Basics$ge$sf0447c9e$);
var $core$$Basics$le$sc4afa1f7$ = function(a, b) {
	return !(b < a);
};
var $core$$Basics$le$sc4afa1f7 = F2($core$$Basics$le$sc4afa1f7$);
var $core$$Basics$le$sdf528c28$ = function(a, b) {
	return !$core$$Basics$lt$saf98fe07$(b, a);
};
var $core$$Basics$le$sdf528c28 = F2($core$$Basics$le$sdf528c28$);
var $core$$Basics$or$ = function(a, b) {
	if (a) {
		return true;
	} else {
	}
	return b;
};
var $core$$Basics$or = F2($core$$Basics$or$);
var $core$$Basics$$i$Eq$Float$eq$ = function(a, b) {
	return $core$$Basics$or$(a === b, $core$$Basics$and$(a !== a, b !== b));
};
var $core$$Basics$$i$Eq$Float$eq = F2($core$$Basics$$i$Eq$Float$eq$);
var $core$$Basics$toFloat = $core$$Basics$intToFloat;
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
var $browser$$Html$Events$decodeValue$ = function($0, h) {
	var decode = $0.a;
	return decode(h);
};
var $browser$$Html$Events$decodeValue = F2($browser$$Html$Events$decodeValue$);
_Extern_arity('Html.Events.handledExtern', 'src/Ext/Events.js', 'handled', 3, $browser$$Ext$Events$$.handled);
var $browser$$Html$Events$handledExtern$ = function (p0, p1, p2) {
return $browser$$Ext$Events$$.handled(p0, p1, p2);
};
var $browser$$Html$Events$handledExtern = F3($browser$$Html$Events$handledExtern$);
_Extern_arity('Html.Events.ignoredExtern', 'src/Ext/Events.js', 'ignored', 1, $browser$$Ext$Events$$.ignored);
var $browser$$Html$Events$ignoredExtern = function (p0) {
return $browser$$Ext$Events$$.ignored(p0);
};
var $browser$$Html$Events$run = $browser$$Html$Events$decodeValue;
var $browser$$Html$Events$succeed = function(a) {
	return { $: 'Decoder', a: function($0) {
		return { $: 'Ok', a: a };
	} };
};
var $core$$Json$Encode$string = function($0) {
	return { $: 'Str', a: $0 };
};
var $core$$Json$Value$codeAt$ = function(s, i) {
	return s.codePointAt(i);
};
var $core$$Json$Value$codeAt = F2($core$$Json$Value$codeAt$);
var $core$$Json$Value$foldrHelp$q341$ = function($q342, $q343, acc, array, index) {
	$t0$0:
	while (true) {
		var $m0 = index < 0;
		if ($m0) {
			return acc;
		} else {
		}
		var $q351 = _Arr_get(array, index);
		var $q352 = acc;
		var $q353 = ',' + $q343;
		var $q354 = $q351;
		var $q355 = ($q342 + 1) | 0;
		var $q356 = $q352;
		var $q358 = { depth: $q355, rest: $q356, value: $q354 };
		var $q357 = function (record) {
			return { $: 'Emit', depth: record.depth, rest: record.rest, value: record.value };
		}($q358);
		var $q359 = { rest: $q357, text: $q353 };
		var $q360 = function (record) {
			return { $: 'Write', rest: record.rest, text: record.text };
		}($q359);
		var $q361 = (index + -1) | 0;
		var $temp$$q342 = $q342,
		$temp$$q343 = $q343,
		$temp$acc = $q360,
		$temp$array = array,
		$temp$index = $q361;
		$q342 = $temp$$q342;
		$q343 = $temp$$q343;
		acc = $temp$acc;
		array = $temp$array;
		index = $temp$index;
		continue $t0$0;
	}
};
var $core$$Json$Value$foldrHelp$q341 = F5($core$$Json$Value$foldrHelp$q341$);
var $core$$Json$Value$hexChar = function(n) {
	return '0123456789abcdef'.slice(n, (n + 1) | 0);
};
var $core$$Json$Value$escapeChar = function(c) {
	var $m6 = c === 34;
	if ($m6) {
		return '\\"';
	} else {
	}
	var $m5 = c === 92;
	if ($m5) {
		return '\\\\';
	} else {
	}
	var $m4 = c === 10;
	if ($m4) {
		return '\\n';
	} else {
	}
	var $m3 = c === 13;
	if ($m3) {
		return '\\r';
	} else {
	}
	var $m2 = c === 9;
	if ($m2) {
		return '\\t';
	} else {
	}
	var $m1 = c === 8;
	if ($m1) {
		return '\\b';
	} else {
	}
	var $m0 = c === 12;
	if ($m0) {
		return '\\f';
	} else {
	}
	return '\\u00' + $core$$Json$Value$hexChar($core$$Basics$$i$Integral$Int$idiv$(c, 16)) + $core$$Json$Value$hexChar((c - Math.imul($core$$Basics$$i$Integral$Int$idiv$(c, 16), 16)) | 0);
};
var $core$$Json$Value$escapeRun$ = function(str, end, acc, start, i) {
	$t0$0:
	while (true) {
		var $m3 = $core$$Basics$ge$sf0447c9e$(i, end);
		if ($m3) {
			return acc + str.slice(start, i);
		} else {
		}
		var c = $core$$Json$Value$codeAt$(str, i);
		$m2$9: {
			var $m1 = c === 34;
			if ($m1) {
				var $m2 = true;
				break $m2$9;
			} else {
			}
			var $m0 = c === 92;
			if ($m0) {
				var $m2 = true;
				break $m2$9;
			} else {
			}
			var $m2 = c < 32;
			break $m2$9;
		}
		if ($m2) {
			var $temp$str = str,
			$temp$end = end,
			$temp$acc = acc + str.slice(start, i) + $core$$Json$Value$escapeChar(c),
			$temp$start = (i + 1) | 0,
			$temp$i = (i + 1) | 0;
			str = $temp$str;
			end = $temp$end;
			acc = $temp$acc;
			start = $temp$start;
			i = $temp$i;
			continue $t0$0;
		} else {
		}
		var $temp$str = str,
		$temp$end = end,
		$temp$acc = acc,
		$temp$start = start,
		$temp$i = _Str_next(str, i);
		str = $temp$str;
		end = $temp$end;
		acc = $temp$acc;
		start = $temp$start;
		i = $temp$i;
		continue $t0$0;
	}
};
var $core$$Json$Value$escapeRun = F5($core$$Json$Value$escapeRun$);
var $core$$Json$Value$escapeString$ = function(str, acc) {
	return $core$$Json$Value$escapeRun$(str, str.length, acc + '"', 0, 0) + '"';
};
var $core$$Json$Value$escapeString = F2($core$$Json$Value$escapeString$);
var $core$$Json$Value$foldrHelp$q366$ = function($q367, $q368, $q369, acc, array, index) {
	$t0$0:
	while (true) {
		var $m0 = index < 0;
		if ($m0) {
			return acc;
		} else {
		}
		var $q377 = _Arr_get(array, index);
		var $q378 = acc;
		var $q379 = $core$$Json$Value$escapeString$($q377.key, ',' + $q369) + $q367;
		var $q380 = $q377.value;
		var $q381 = ($q368 + 1) | 0;
		var $q382 = $q378;
		var $q384 = { depth: $q381, rest: $q382, value: $q380 };
		var $q383 = function (record) {
			return { $: 'Emit', depth: record.depth, rest: record.rest, value: record.value };
		}($q384);
		var $q385 = { rest: $q383, text: $q379 };
		var $q386 = function (record) {
			return { $: 'Write', rest: record.rest, text: record.text };
		}($q385);
		var $q387 = (index + -1) | 0;
		var $temp$$q367 = $q367,
		$temp$$q368 = $q368,
		$temp$$q369 = $q369,
		$temp$acc = $q386,
		$temp$array = array,
		$temp$index = $q387;
		$q367 = $temp$$q367;
		$q368 = $temp$$q368;
		$q369 = $temp$$q369;
		acc = $temp$acc;
		array = $temp$array;
		index = $temp$index;
		continue $t0$0;
	}
};
var $core$$Json$Value$foldrHelp$q366 = F6($core$$Json$Value$foldrHelp$q366$);
_Extern_arity('Json.Value.shortestDigits', 'src/Ext/String.js', 'shortestDigits', 1, $core$$Ext$String$$.shortestDigits);
var $core$$Json$Value$shortestDigits = function (p0) {
return _Extern_String('Json.Value.shortestDigits', $core$$Ext$String$$.shortestDigits(p0));
};
var $core$$Math$abs$s5096b697 = function(n) {
	var $m0 = $core$$Basics$le$sdf528c28$(n, 0.0);
	if ($m0) {
		return 0.0 - n;
	} else {
	}
	return n;
};
var $core$$Math$fromIntegralFloat = function(x) {
	var $m2 = x !== x;
	if ($m2) {
		return 0;
	} else {
	}
	var $m1 = $core$$Basics$ge$s1b6f0e92$(x, 2.147483648e9);
	if ($m1) {
		return 2147483647;
	} else {
	}
	var $m0 = $core$$Basics$lt$saf98fe07$(x, -(2.147483648e9));
	if ($m0) {
		return -2147483648;
	} else {
	}
	return x | 0;
};
var $core$$Math$truncate = function(x) {
	return $core$$Math$fromIntegralFloat(Math.trunc(x));
};
var $core$$Maybe$withDefault$ = function(_default, maybe) {
	if (maybe.$ === 'Just') {
		var value = maybe.a;
		return value;
	} else {
	}
	return _default;
};
var $core$$Maybe$withDefault = F2($core$$Maybe$withDefault$);
var $core$$Result$map$ = function(func, ra) {
	if (ra.$ === 'Ok') {
		var a = ra.a;
		return { $: 'Ok', a: func(a) };
	} else {
	}
	var e = ra.a;
	return { $: 'Err', a: e };
};
var $core$$Result$map = F2($core$$Result$map$);
var $browser$$Html$Events$map$ = function(f, decoder) {
	return { $: 'Decoder', a: function(h) {
		return $core$$Result$map$(f, A2($browser$$Html$Events$run, decoder, h));
	} };
};
var $browser$$Html$Events$map = F2($browser$$Html$Events$map$);
var $core$$Source$new = _SourcePrim_new;
var $core$$Source$nextPrim = function($0) {
	return _SourcePrim_next($0);
};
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
var $core$$String$repeatHelp$ = function(n, chunk, acc) {
	$t0$0:
	while (true) {
		var $m2 = $core$$Basics$le$sc4afa1f7$(n, 0);
		if ($m2) {
			return acc;
		} else {
		}
		var rest = $core$$Bitwise$$i$Bits$Int$shiftRightZfBy$(1, n);
		withChunk$9: {
			var $m0 = (n & 1) === 1;
			if ($m0) {
				var withChunk = acc + chunk;
				break withChunk$9;
			} else {
			}
			var withChunk = acc;
			break withChunk$9;
		}
		var $m1 = rest === 0;
		if ($m1) {
			return withChunk;
		} else {
		}
		var $temp$n = rest,
		$temp$chunk = chunk + chunk,
		$temp$acc = withChunk;
		n = $temp$n;
		chunk = $temp$chunk;
		acc = $temp$acc;
		continue $t0$0;
	}
};
var $core$$String$repeatHelp = F3($core$$String$repeatHelp$);
var $core$$String$repeat$ = function(n, chunk) {
	return $core$$String$repeatHelp$(n, chunk, '');
};
var $core$$String$repeat = F2($core$$String$repeat$);
var $core$$Json$Value$lineBreak$ = function(gap, depth) {
	var $m0 = gap.length === 0;
	if ($m0) {
		return '';
	} else {
	}
	return '\n' + $core$$String$repeat$(depth, gap);
};
var $core$$Json$Value$lineBreak = F2($core$$Json$Value$lineBreak$);
var $core$$String$toIntHelp$ = function(string, end, $2, acc) {
	$t0$0:
	while (true) {
		var o = $2.a;
		var $m5 = o === end;
		if ($m5) {
			return { $: 'Just', a: acc };
		} else {
		}
		var code = string.codePointAt(o);
		$m4$9: {
			var $m0 = code < 48;
			if ($m0) {
				var $m4 = true;
				break $m4$9;
			} else {
			}
			var $m4 = 57 < code;
			break $m4$9;
		}
		if ($m4) {
			return $core$$Maybe$Nothing;
		} else {
		}
		var digit = (code - 48) | 0;
		$m3$9: {
			var $m2 = acc < -214748364;
			if ($m2) {
				var $m3 = true;
				break $m3$9;
			} else {
			}
			var $m1 = acc === -214748364;
			if ($m1) {
				var $m3 = 8 < digit;
				break $m3$9;
			} else {
			}
			var $m3 = false;
			break $m3$9;
		}
		if ($m3) {
			return $core$$Maybe$Nothing;
		} else {
		}
		var $temp$string = string,
		$temp$end = end,
		$temp$$2 = { $: 'Offset', a: _Str_next(string, o) },
		$temp$acc = (Math.imul(acc, 10) - digit) | 0;
		string = $temp$string;
		end = $temp$end;
		$2 = $temp$$2;
		acc = $temp$acc;
		continue $t0$0;
	}
};
var $core$$String$toIntHelp = F4($core$$String$toIntHelp$);
var $core$$String$toInt = function(string) {
	var end = string.length;
	first$9: {
		var $m0 = end === 0;
		if ($m0) {
			var first = 0;
			break first$9;
		} else {
		}
		var first = string.codePointAt(0);
		break first$9;
	}
	signed$9: {
		var $m1 = first === 45;
		if ($m1) {
			var signed = true;
			break signed$9;
		} else {
		}
		var signed = first === 43;
		break signed$9;
	}
	var start = signed ? _Str_next(string, 0) : 0;
	var $m5 = start === end;
	if ($m5) {
		return $core$$Maybe$Nothing;
	} else {
	}
	var $m4 = $core$$String$toIntHelp$(string, end, { $: 'Offset', a: start }, 0);
	if ($m4.$ === 'Nothing') {
		return $core$$Maybe$Nothing;
	} else {
	}
	var magnitude = $m4.a;
	var $m3 = first === 45;
	if ($m3) {
		return { $: 'Just', a: magnitude };
	} else {
	}
	var $m2 = magnitude === -2147483648;
	if ($m2) {
		return $core$$Maybe$Nothing;
	} else {
	}
	return { $: 'Just', a: (-magnitude) | 0 };
};
var $core$$Json$Value$splitShortest = function(normalized) {
	var $n0 = _Str_find(normalized, 'e', 0);
	var $m0 = $n0 < 0;
	if ($m0) {
		return { digits: normalized, exponent: 0 };
	} else {
	}
	var $n1 = _Str_offsetToIndex(normalized, $n0);
	return { digits: normalized.slice(0, $n1), exponent: $core$$Maybe$withDefault$(0, $core$$String$toInt(normalized.slice(($n1 + 1) | 0, normalized.length))) };
};
var $core$$Json$Value$number = function(f) {
	$m13$9: {
		var $m0 = f !== f;
		if ($m0) {
			var $m13 = true;
			break $m13$9;
		} else {
		}
		var $m13 = (f === Infinity) || (f === (-(Infinity)));
		break $m13$9;
	}
	if ($m13) {
		return 'null';
	} else {
	}
	var $m12 = $core$$Basics$$i$Eq$Float$eq$(f, 0.0);
	if ($m12) {
		return '0';
	} else {
	}
	$m11$9: {
		var $m1 = $core$$Basics$lt$saf98fe07$($core$$Math$abs$s5096b697(f), 2.147483648e9);
		if ($m1) {
			var $m11 = $core$$Basics$$i$Eq$Float$eq$(f, $core$$Math$truncate(f));
			break $m11$9;
		} else {
		}
		var $m11 = false;
		break $m11$9;
	}
	if ($m11) {
		return $core$$String$fromInt($core$$Math$truncate(f));
	} else {
	}
	sign$9: {
		var $m2 = $core$$Basics$lt$saf98fe07$(f, 0.0);
		if ($m2) {
			var sign = '-';
			break sign$9;
		} else {
		}
		var sign = '';
		break sign$9;
	}
	var shortest = $core$$Json$Value$splitShortest($core$$Json$Value$shortestDigits($core$$Math$abs$s5096b697(f)));
	var ds = shortest.digits;
	var k = ds.length;
	var n = (shortest.exponent + 1) | 0;
	$m10$9: {
		var $m3 = $core$$Basics$le$sc4afa1f7$(k, n);
		if ($m3) {
			var $m10 = $core$$Basics$le$sc4afa1f7$(n, 21);
			break $m10$9;
		} else {
		}
		var $m10 = false;
		break $m10$9;
	}
	if ($m10) {
		return sign + ds + $core$$String$repeat$((n - k) | 0, '0');
	} else {
	}
	$m9$9: {
		var $m4 = 0 < n;
		if ($m4) {
			var $m9 = $core$$Basics$le$sc4afa1f7$(n, 21);
			break $m9$9;
		} else {
		}
		var $m9 = false;
		break $m9$9;
	}
	if ($m9) {
		return sign + ds.slice(0, n) + '.' + ds.slice(n, k);
	} else {
	}
	$m8$9: {
		var $m5 = -6 < n;
		if ($m5) {
			var $m8 = $core$$Basics$le$sc4afa1f7$(n, 0);
			break $m8$9;
		} else {
		}
		var $m8 = false;
		break $m8$9;
	}
	if ($m8) {
		return sign + '0.' + $core$$String$repeat$((0 - n) | 0, '0') + ds;
	} else {
	}
	expo$9: {
		var $m6 = ((n - 1) | 0) < 0;
		if ($m6) {
			var expo = '-' + $core$$String$fromInt((1 - n) | 0);
			break expo$9;
		} else {
		}
		var expo = '+' + $core$$String$fromInt((n - 1) | 0);
		break expo$9;
	}
	var $m7 = k === 1;
	if ($m7) {
		return sign + ds + 'e' + expo;
	} else {
	}
	return sign + ds.slice(0, 1) + '.' + ds.slice(1, k) + 'e' + expo;
};
var $core$$Json$Value$encodeLoop$ = function(gap, acc, work) {
	$t0$0:
	while (true) {
		if (work.$ === 'Finished') {
			return acc;
		} else {
		}
		if (work.$ === 'Write') {
			var rest = work.rest;
			var text = work.text;
			var $temp$gap = gap,
			$temp$acc = acc + text,
			$temp$work = rest;
			gap = $temp$gap;
			acc = $temp$acc;
			work = $temp$work;
			continue $t0$0;
		} else {
		}
		var depth = work.depth;
		var rest = work.rest;
		var value = work.value;
		if (value.$ === 'Null') {
			var $temp$gap = gap,
			$temp$acc = acc + 'null',
			$temp$work = rest;
			gap = $temp$gap;
			acc = $temp$acc;
			work = $temp$work;
			continue $t0$0;
		} else {
		}
		if (value.$ === 'Bool') {
			var b = value.a;
			var $temp$gap = gap,
			$temp$acc = acc + (b ? 'true' : 'false'),
			$temp$work = rest;
			gap = $temp$gap;
			acc = $temp$acc;
			work = $temp$work;
			continue $t0$0;
		} else {
		}
		if (value.$ === 'Number') {
			var f = value.a;
			var $temp$gap = gap,
			$temp$acc = acc + $core$$Json$Value$number(f),
			$temp$work = rest;
			gap = $temp$gap;
			acc = $temp$acc;
			work = $temp$work;
			continue $t0$0;
		} else {
		}
		if (value.$ === 'Str') {
			var str = value.a;
			var $temp$gap = gap,
			$temp$acc = $core$$Json$Value$escapeString$(str, acc),
			$temp$work = rest;
			gap = $temp$gap;
			acc = $temp$acc;
			work = $temp$work;
			continue $t0$0;
		} else {
		}
		if (value.$ === 'Arr') {
			var items = value.a;
			var $m0 = $core$$Array$popFirst(items);
			if ($m0.$ === 'Nothing') {
				var $temp$gap = gap,
				$temp$acc = acc + '[]',
				$temp$work = rest;
				gap = $temp$gap;
				acc = $temp$acc;
				work = $temp$work;
				continue $t0$0;
			} else {
			}
			var first = $m0.a.first;
			var others = $m0.a.rest;
			var inner = $core$$Json$Value$lineBreak$(gap, (depth + 1) | 0);
			var close = function (record) {
				return { $: 'Write', rest: record.rest, text: record.text };
			}(function () {
					var $ftext = $core$$Json$Value$lineBreak$(gap, depth) + ']';
					var $frest = rest;
					return { rest: $frest, text: $ftext };
				}());
			var queuedItems = $core$$Json$Value$foldrHelp$q341$(depth, inner, close, others, (_Arr_len(others) + -1) | 0);
			var $temp$gap = gap,
			$temp$acc = acc + '[' + inner,
			$temp$work = function (record) {
				return { $: 'Emit', depth: record.depth, rest: record.rest, value: record.value };
			}(function () {
					var $fvalue = first;
					var $fdepth = (depth + 1) | 0;
					var $frest = queuedItems;
					return { depth: $fdepth, rest: $frest, value: $fvalue };
				}());
			gap = $temp$gap;
			acc = $temp$acc;
			work = $temp$work;
			continue $t0$0;
		} else {
		}
		var pairs = value.a;
		var $m2 = $core$$Array$popFirst(pairs);
		if ($m2.$ === 'Nothing') {
			var $temp$gap = gap,
			$temp$acc = acc + '{}',
			$temp$work = rest;
			gap = $temp$gap;
			acc = $temp$acc;
			work = $temp$work;
			continue $t0$0;
		} else {
		}
		var first = $m2.a.first;
		var others = $m2.a.rest;
		var inner = $core$$Json$Value$lineBreak$(gap, (depth + 1) | 0);
		colon$9: {
			var $m1 = gap.length === 0;
			if ($m1) {
				var colon = ':';
				break colon$9;
			} else {
			}
			var colon = ': ';
			break colon$9;
		}
		var close = function (record) {
			return { $: 'Write', rest: record.rest, text: record.text };
		}(function () {
				var $ftext = $core$$Json$Value$lineBreak$(gap, depth) + '}';
				var $frest = rest;
				return { rest: $frest, text: $ftext };
			}());
		var queuedPairs = $core$$Json$Value$foldrHelp$q366$(colon, depth, inner, close, others, (_Arr_len(others) + -1) | 0);
		var $temp$gap = gap,
		$temp$acc = $core$$Json$Value$escapeString$(first.key, acc + '{' + inner) + colon,
		$temp$work = function (record) {
			return { $: 'Emit', depth: record.depth, rest: record.rest, value: record.value };
		}(function () {
				var $fvalue = first.value;
				var $fdepth = (depth + 1) | 0;
				var $frest = queuedPairs;
				return { depth: $fdepth, rest: $frest, value: $fvalue };
			}());
		gap = $temp$gap;
		acc = $temp$acc;
		work = $temp$work;
		continue $t0$0;
	}
};
var $core$$Json$Value$encodeLoop = F3($core$$Json$Value$encodeLoop$);
var $core$$Json$Value$encode$ = function(indent, v) {
	var gap = $core$$String$repeat$($core$$Basics$clamp$sc4a933db$(0, 10, indent), ' ');
	return $core$$Json$Value$encodeLoop$(gap, '', function (record) {
			return { $: 'Emit', depth: record.depth, rest: record.rest, value: record.value };
		}(function () {
				var $fvalue = v;
				return { depth: 0, rest: $core$$Json$Value$Finished, value: $fvalue };
			}()));
};
var $core$$Json$Value$encode = F2($core$$Json$Value$encode$);
var $core$$Json$Encode$encode = $core$$Json$Value$encode;
var $core$$Task$andThen$ = function($0, $1) {
	return _TaskPrim_andThen($0, $1);
};
var $core$$Task$andThen = F2($core$$Task$andThen$);
var $core$$Task$map$ = function($0, $1) {
	return _TaskPrim_map($0, $1);
};
var $core$$Task$map = F2($core$$Task$map$);
var $core$$Source$next = function(source) {
	return _TaskPrim_map($core$$Array$first, _SourcePrim_next(source));
};
var $core$$Task$succeed = function($0) {
	return _TaskPrim_succeed($0);
};
var $browser$$VirtualDom$attributeHandles = function(attributes) {
	return $core$$Array$map$(function($0) {
			var h = $0.a;
			return h;
		}, attributes);
};
var $browser$$VirtualDom$handles = function(nodes) {
	return $core$$Array$map$(function($0) {
			var h = $0.a;
			return h;
		}, nodes);
};
_Extern_arity('VirtualDom.mapAttributeExtern', 'src/Ext/VirtualDom.js', 'mapAttribute', 2, $browser$$Ext$VirtualDom$$.mapAttribute);
var $browser$$VirtualDom$mapAttributeExtern$ = function (p0, p1) {
return $browser$$Ext$VirtualDom$$.mapAttribute(function (a0) { return p0(a0); }, p1);
};
var $browser$$VirtualDom$mapAttributeExtern = F2($browser$$VirtualDom$mapAttributeExtern$);
var $browser$$VirtualDom$mapAttribute$ = function(func, $1) {
	var h = $1.a;
	return { $: 'Attribute', a: $browser$$VirtualDom$mapAttributeExtern$(func, h) };
};
var $browser$$VirtualDom$mapAttribute = F2($browser$$VirtualDom$mapAttribute$);
var $browser$$Html$Attributes$map = $browser$$VirtualDom$mapAttribute;
_Extern_arity('VirtualDom.mapExtern', 'src/Ext/VirtualDom.js', 'map', 2, $browser$$Ext$VirtualDom$$.map);
var $browser$$VirtualDom$mapExtern$ = function (p0, p1) {
return $browser$$Ext$VirtualDom$$.map(function (a0) { return p0(a0); }, p1);
};
var $browser$$VirtualDom$mapExtern = F2($browser$$VirtualDom$mapExtern$);
var $browser$$VirtualDom$map$ = function(tagger, $1) {
	var h = $1.a;
	return { $: 'Node', a: $browser$$VirtualDom$mapExtern$(tagger, h) };
};
var $browser$$VirtualDom$map = F2($browser$$VirtualDom$map$);
var $browser$$Html$map = $browser$$VirtualDom$map;
_Extern_arity('VirtualDom.mountExtern', 'src/Ext/VirtualDom.js', 'mount', 4, $browser$$Ext$VirtualDom$$.mount);
var $browser$$VirtualDom$mountExtern$ = function (p0, p1) {
return _TaskPrim_binding(function (callback) {
  var settled = false;
  var cancel = $browser$$Ext$VirtualDom$$.mount(p0, _Extern_source('VirtualDom.mountExtern', p1, function (e, x) { return x; }), function (v) { if (settled) _Extern_twice('VirtualDom.mountExtern'); settled = true; callback(_TaskPrim_succeed(v)); }, function (v) { if (settled) _Extern_twice('VirtualDom.mountExtern'); settled = true; callback(_TaskPrim_fail(v)); });
  return typeof cancel === 'function' ? cancel : null;
});
};
var $browser$$VirtualDom$mountExtern = F2($browser$$VirtualDom$mountExtern$);
var $browser$$VirtualDom$mount$ = function(id, source) {
	return _TaskPrim_map(function($0) {
			return { $: 'View', a: $0 };
		}, $browser$$VirtualDom$mountExtern$(id, source));
};
var $browser$$VirtualDom$mount = F2($browser$$VirtualDom$mount$);
_Extern_arity('VirtualDom.nodeExtern', 'src/Ext/VirtualDom.js', 'node', 3, $browser$$Ext$VirtualDom$$.node);
var $browser$$VirtualDom$nodeExtern$ = function (p0, p1, p2) {
return $browser$$Ext$VirtualDom$$.node(p0, _Arr_flat(p1), _Arr_flat(p2));
};
var $browser$$VirtualDom$nodeExtern = F3($browser$$VirtualDom$nodeExtern$);
var $browser$$VirtualDom$node$ = function(tag, attributes, kids) {
	return { $: 'Node', a: $browser$$VirtualDom$nodeExtern$(tag, $browser$$VirtualDom$attributeHandles(attributes), $browser$$VirtualDom$handles(kids)) };
};
var $browser$$VirtualDom$node = F3($browser$$VirtualDom$node$);
var $browser$$Html$button = $browser$$VirtualDom$node('button');
var $browser$$Html$div = $browser$$VirtualDom$node('div');
var $browser$$Html$p = $browser$$VirtualDom$node('p');
_Extern_arity('VirtualDom.onExtern', 'src/Ext/VirtualDom.js', 'on', 3, $browser$$Ext$VirtualDom$$.on);
var $browser$$VirtualDom$onExtern$ = function (p0, p1, p2) {
return $browser$$Ext$VirtualDom$$.on(p0, p1, function (a0) { return p2(a0); });
};
var $browser$$VirtualDom$onExtern = F3($browser$$VirtualDom$onExtern$);
var $browser$$VirtualDom$on$ = function(key, passive, run) {
	return { $: 'Attribute', a: $browser$$VirtualDom$onExtern$(key, passive, run) };
};
var $browser$$VirtualDom$on = F3($browser$$VirtualDom$on$);
var $browser$$Html$Events$handler$ = function(event, passive, $2) {
	var decode = $2.a;
	return $browser$$VirtualDom$on$(event, passive, function(e) {
			var $m0 = decode(e);
			if ($m0.$ === 'Ok') {
				var r = $m0.a;
				return $browser$$Html$Events$handledExtern$(r.message, r.stopPropagation, r.preventDefault);
			} else {
			}
			return $browser$$Html$Events$ignoredExtern(0);
		});
};
var $browser$$Html$Events$handler = F3($browser$$Html$Events$handler$);
var $browser$$Html$Events$on$ = function(event, decoder) {
	return $browser$$Html$Events$handler$(event, true, $browser$$Html$Events$map$(function(message) {
				var $fmessage = message;
				return { message: $fmessage, preventDefault: false, stopPropagation: false };
			}, decoder));
};
var $browser$$Html$Events$on = F2($browser$$Html$Events$on$);
var $browser$$Html$Events$onClick = function(message) {
	return $browser$$Html$Events$on$('click', $browser$$Html$Events$succeed(message));
};
_Extern_arity('VirtualDom.propertyExtern', 'src/Ext/VirtualDom.js', 'property', 2, $browser$$Ext$VirtualDom$$.property);
var $browser$$VirtualDom$propertyExtern$ = function (p0, p1) {
return $browser$$Ext$VirtualDom$$.property(p0, p1);
};
var $browser$$VirtualDom$propertyExtern = F2($browser$$VirtualDom$propertyExtern$);
var $browser$$VirtualDom$property$ = function(key, json) {
	return { $: 'Attribute', a: $browser$$VirtualDom$propertyExtern$(key, json) };
};
var $browser$$VirtualDom$property = F2($browser$$VirtualDom$property$);
var $browser$$Html$Attributes$property$ = function(key, json) {
	return $browser$$VirtualDom$property$(key, A2($core$$Json$Encode$encode, 0, json));
};
var $browser$$Html$Attributes$property = F2($browser$$Html$Attributes$property$);
var $browser$$Html$Attributes$stringProperty$ = function(key, string) {
	return $browser$$Html$Attributes$property$(key, $core$$Json$Encode$string(string));
};
var $browser$$Html$Attributes$stringProperty = F2($browser$$Html$Attributes$stringProperty$);
var $browser$$Html$Attributes$id = $browser$$Html$Attributes$stringProperty('id');
_Extern_arity('VirtualDom.redrawExtern', 'src/Ext/VirtualDom.js', 'redraw', 4, $browser$$Ext$VirtualDom$$.redraw);
var $browser$$VirtualDom$redrawExtern$ = function (p0, p1) {
return _TaskPrim_binding(function (callback) {
  var settled = false;
  var cancel = $browser$$Ext$VirtualDom$$.redraw(p0, p1, function (v) { if (settled) _Extern_twice('VirtualDom.redrawExtern'); settled = true; callback(_TaskPrim_succeed({})); }, function (v) { if (settled) _Extern_twice('VirtualDom.redrawExtern'); settled = true; callback(_TaskPrim_fail(v)); });
  return typeof cancel === 'function' ? cancel : null;
});
};
var $browser$$VirtualDom$redrawExtern = F2($browser$$VirtualDom$redrawExtern$);
var $browser$$VirtualDom$redraw$ = function($0, $1) {
	var view = $0.a;
	var html = $1.a;
	return $browser$$VirtualDom$redrawExtern$(view, html);
};
var $browser$$VirtualDom$redraw = F2($browser$$VirtualDom$redraw$);
var $browser$$Browser$sandboxLoop$ = function(program, source, mounted, model) {
	return _TaskPrim_andThen(function(next) {
			if (next.$ === 'Just') {
				var msg = next.a;
				return $browser$$Browser$sandboxLoop$(program, source, mounted, A2(program.update, msg, model));
			} else {
			}
			return _TaskPrim_succeed({  });
		}, _TaskPrim_andThen(function($0) {
				return $core$$Source$next(source);
			}, $browser$$VirtualDom$redraw$(mounted, program.view(model))));
};
var $browser$$Browser$sandboxLoop = F4($browser$$Browser$sandboxLoop$);
var $browser$$Browser$sandbox = function(program) {
	return _TaskPrim_andThen(function(source) {
			return _TaskPrim_andThen(function(mounted) {
					return $browser$$Browser$sandboxLoop$(program, source, mounted, program.init);
				}, $browser$$VirtualDom$mount$(program.node, source));
		}, $core$$Source$new);
};
_Extern_arity('VirtualDom.textExtern', 'src/Ext/VirtualDom.js', 'text', 1, $browser$$Ext$VirtualDom$$.text);
var $browser$$VirtualDom$textExtern = function (p0) {
return $browser$$Ext$VirtualDom$$.text(p0);
};
var $browser$$VirtualDom$text = function(string) {
	return { $: 'Node', a: $browser$$VirtualDom$textExtern(string) };
};
var $browser$$Html$text = $browser$$VirtualDom$text;
var $app$$Main$view = function(count) {
	return A2($browser$$Html$div, [  ], [ A2($browser$$Html$p, [ $browser$$Html$Attributes$id('count') ], [ $browser$$Html$text('count ' + $core$$String$fromInt(count)) ]), A2($browser$$Html$button, [ $browser$$Html$Attributes$id('plus'), $browser$$Html$Events$onClick({ $: 'Add', a: 1 }) ], [ $browser$$Html$text('+1') ]), A2($browser$$Html$button, [ $browser$$Html$Attributes$id('minus'), $browser$$Html$Events$onClick({ $: 'Add', a: -1 }) ], [ $browser$$Html$text('-1') ]), A2($browser$$Html$map, function(n) {
				return { $: 'Add', a: Math.imul(n, 10) };
			}, A2($browser$$Html$button, [ $browser$$Html$Attributes$id('mapped'), $browser$$Html$Events$onClick(1) ], [ $browser$$Html$text('+10') ])), A2($browser$$Html$button, [ $browser$$Html$Attributes$id('mapped-attr'), A2($browser$$Html$Attributes$map, function(n) {
					return { $: 'Add', a: Math.imul(n, 100) };
				}, $browser$$Html$Events$onClick(1)) ], [ $browser$$Html$text('+100') ]) ]);
};
var $app$$Main$main = $browser$$Browser$sandbox({ init: 0, node: 'app', update: F2(function($0, count) {
			var n = $0.a;
			return (count + n) | 0;
		}), view: $app$$Main$view });
_Program_export({'Main':{'init':_TaskPrim_runMain($app$$Main$main)}});}(this.module ? this.module.exports : this));
this.Geng.Main.init({});
