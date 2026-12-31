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
var $core$$Bytes$LE = { $: 'LE' };
var $core$$Bytes$BE = { $: 'BE' };
var $core$$Bytes$Decode$Decoder = function (a) {
	return { $: 'Decoder', a: a };
};
var $core$$Bytes$Decode$Good = function (record) {
	return { $: 'Good', offset: record.offset, value: record.value };
};
var $core$$Bytes$Decode$Bad = function (record) {
	return { $: 'Bad', offset: record.offset, reason: record.reason };
};
var $core$$Bytes$Encode$I8 = function (a) {
	return { $: 'I8', a: a };
};
var $core$$Bytes$Encode$I16 = function (record) {
	return { $: 'I16', endian: record.endian, number: record.number };
};
var $core$$Bytes$Encode$I32 = function (record) {
	return { $: 'I32', endian: record.endian, number: record.number };
};
var $core$$Bytes$Encode$U8 = function (a) {
	return { $: 'U8', a: a };
};
var $core$$Bytes$Encode$U16 = function (record) {
	return { $: 'U16', endian: record.endian, number: record.number };
};
var $core$$Bytes$Encode$U32 = function (record) {
	return { $: 'U32', endian: record.endian, number: record.number };
};
var $core$$Bytes$Encode$F32 = function (record) {
	return { $: 'F32', endian: record.endian, number: record.number };
};
var $core$$Bytes$Encode$F64 = function (record) {
	return { $: 'F64', endian: record.endian, number: record.number };
};
var $core$$Bytes$Encode$Seq = function (record) {
	return { $: 'Seq', items: record.items, width: record.width };
};
var $core$$Bytes$Encode$Bytes = function (a) {
	return { $: 'Bytes', a: a };
};
var $core$$Dict$RBNode_gren_builtin = function (record) {
	return { $: 'RBNode_gren_builtin', color: record.color, key: record.key, left: record.left, right: record.right, value: record.value };
};
var $core$$Dict$RBEmpty_gren_builtin = { $: 'RBEmpty_gren_builtin' };
var $core$$Dict$Red = { $: 'Red' };
var $core$$Dict$Black = { $: 'Black' };
var $core$$Inspect$Proxy = { $: 'Proxy' };
var $core$$Json$Decode$Decoder = function (a) {
	return { $: 'Decoder', a: a };
};
var $core$$Json$Decode$Field = function (record) {
	return { $: 'Field', error: record.error, name: record.name };
};
var $core$$Json$Decode$Index = function (record) {
	return { $: 'Index', error: record.error, index: record.index };
};
var $core$$Json$Decode$OneOf = function (a) {
	return { $: 'OneOf', a: a };
};
var $core$$Json$Decode$Failure = function (record) {
	return { $: 'Failure', message: record.message, value: record.value };
};
var $core$$Json$Value$Scanned = function (record) {
	return { $: 'Scanned', next: record.next, str: record.str };
};
var $core$$Json$Value$ScanFailed = function (record) {
	return { $: 'ScanFailed', offset: record.offset, reason: record.reason };
};
var $core$$Json$Value$Top = { $: 'Top' };
var $core$$Json$Value$Frame = function (record) {
	return { $: 'Frame', below: record.below, clash: record.clash, elements: record.elements, hashes: record.hashes, key: record.key, kind: record.kind, pairs: record.pairs };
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
var $core$$Source$Closed = { $: 'Closed' };
var $core$$String$Offset = function (a) {
	return { $: 'Offset', a: a };
};
var $core$$Unicode$Grapheme$State = function (a) {
	return { $: 'State', a: a };
};
var _Dict_owners = 0;
function _Dict_owner() {
	return _Dict_owners = _Dict_owners + 1;
}
function _Dict_node(o, c, k, v, l, r) {
	return { $: 'RBNode_gren_builtin', color: c, key: k, left: l, right: r, value: v, $o: o };
}
function _Dict_edit(o, n, c, l, r) {
	if (n.$o === o) {
		n.color = c;
		if (n.left !== l) {
			n.left = l;
		} else {
		}
		if (n.right !== r) {
			n.right = r;
		} else {
		}
		return n;
	} else {
	}
	if ((n.color === c) && ((n.left === l) && (n.right === r))) {
		return n;
	} else {
	}
	return _Dict_node(o, c, n.key, n.value, l, r);
}
function _Dict_editValue(o, n, v) {
	if (n.$o === o) {
		n.value = v;
		return n;
	} else {
	}
	return _Dict_node(o, n.color, n.key, v, n.left, n.right);
}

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

// One buffer for every float bits primitive (docs/m1b-bytes-prim.md §BY3). A
// call writes it and reads it back before returning, so nothing can see it
// between two calls.
var _Float_f64 = new Float64Array(1);
var _Float_u64 = new BigUint64Array(_Float_f64.buffer);
var _Float_f32 = new Float32Array(1);
var _Float_u32 = new Uint32Array(_Float_f32.buffer);
function _Float_bits64(x) { _Float_f64[0] = x; return _Float_u64[0]; }
function _Float_fromBits64(x) { _Float_u64[0] = x; return _Float_f64[0]; }
function _Float_bits32(x) { _Float_f32[0] = x; return _Float_u32[0]; }
function _Float_fromBits32(x) { _Float_u32[0] = x; return _Float_f32[0]; }
// A double's two words (D391). Which half of the buffer is the high word is
// the machine's byte order, so it is asked rather than assumed.
var _Float_i32 = new Int32Array(_Float_f64.buffer);
var _Float_hi = new Uint8Array(new Uint16Array([1]).buffer)[0];
function _Float_highWord(x) { _Float_f64[0] = x; return _Float_i32[_Float_hi]; }
function _Float_lowWord(x) { _Float_f64[0] = x; return _Float_i32[1 - _Float_hi]; }
function _Float_fromWords(h, l) { _Float_i32[_Float_hi] = h; _Float_i32[1 - _Float_hi] = l; return _Float_f64[0]; }
// The one bits of a 32-bit pattern, an Int's or a UInt32's (geng-lang
// Dgmk14): pairs, nibbles and bytes summed in place, then the four bytes by
// one multiplication. `&` and `>>>` read any number as its 32 bits.
function _Bits_popcount32(x) {
  x = x - ((x >>> 1) & 0x55555555);
  x = (x & 0x33333333) + ((x >>> 2) & 0x33333333);
  x = (x + (x >>> 4)) & 0x0F0F0F0F;
  return Math.imul(x, 0x01010101) >>> 24;
}
// An Int64's or a UInt64's, as a BigInt: the unsigned pattern's two halves.
function _Bits_popcount64(x) {
  var u = BigInt.asUintN(64, x);
  return BigInt(_Bits_popcount32(Number(u & 0xFFFFFFFFn)) + _Bits_popcount32(Number(u >> 32n)));
}

// A zero-filled transient. A size below 0 stands for one past 2^31 - 1, which
// ends the program naming the limit, as the native Array.append does (D863).
function _BytesPrim_new(n) {
  if (n < 0) throw new Error("Bytes: the result is longer than 2^31 - 1 bytes");
  return new DataView(new ArrayBuffer(n));
}

// A view onto the same buffer, O(1) (docs/m1b-bytes-prim.md §BY4).
function _BytesPrim_slice(b, i, j) { return new DataView(b.buffer, b.byteOffset + i, j - i); }

// `bytes_span_within`: the first index from `from`, below `stop` and the
// length, whose byte is outside `lo..hi`; `from` when there is none to look
// at (geng-lang m3-bytes-access.md §BA19, Dnene27).
function _BytesPrim_spanWithin(b, lo, hi, from, stop) {
  var end = stop < b.byteLength ? stop : b.byteLength;
  var i = from < 0 ? 0 : from;
  if (i >= end) return from;
  while (i < end) {
    var c = b.getUint8(i);
    if (c < lo || c > hi) return i;
    i++;
  }
  return i;
}

// Content, not identity: two views of different buffers, or of one buffer at
// different offsets, are equal when their bytes are.
function _BytesPrim_eq(a, b) {
  var len = a.byteLength;
  if (len !== b.byteLength) return false;
  for (var i = 0; i < len; i++) {
    if (a.getUint8(i) !== b.getUint8(i)) return false;
  }
  return true;
}

function _BytesPrim_setU8(t, i, v) { t.setUint8(i, v); return t; }

function _BytesPrim_setBytes(t, i, b) {
  new Uint8Array(t.buffer, t.byteOffset + i, b.byteLength).set(new Uint8Array(b.buffer, b.byteOffset, b.byteLength));
  return t;
}

// An `Array UInt8`'s bytes (D1018). The array is a JS array or a `_Slice`
// over a growable one, read here without `arrayHelpers`, which a program that
// reaches this need not have.
function _BytesPrim_fromArray(a) {
  var items = a, off = 0, n;
  if (!Array.isArray(a)) { items = a.buf; off = a.off; n = a.len; } else { n = a.length; }
  var out = new Uint8Array(n);
  for (var i = 0; i < n; i++) out[i] = items[off + i];
  return new DataView(out.buffer);
}

// D1031's `Bytes.Owned.fromBuilder`: a builder of `UInt8`'s bytes, at their
// exact length. Its array is the transient's own (`arrayHelpers`, which every
// program has), live up to `t.live`.
function _BytesPrim_ownedFromBuilder(t) {
  var n = t.live, items = t.link, out = new Uint8Array(n);
  for (var i = 0; i < n; i++) out[i] = items[i];
  return new DataView(out.buffer);
}

// `Bytes.Owned.appendTo`: the bytes from `from` up to `to` pushed onto the
// builder, as `_ArrayPrim_trAppendSlice` pushes a builder's.
function _BytesPrim_ownedAppendTo(t, o, from, to) {
  var count = to - from;
  if (count <= 0) return t;
  return _ArrayPrim_trRun(t, t.live, count, function (array, at) {
    for (var k = 0; k < count; k++) array[at + k] = o.getUint8(from + k);
  });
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
var $core$$Ext$Bytes$$ = (function () {
// Bytes's two externs (m1b-bytes-prim.md D231, D234). Everything else in
// `Bytes`, `Bytes.Decode` and `Bytes.Encode` is Geng over the `bytes_` and
// `bt_` primitives (D233).

// Not `new Uint8Array(new Uint32Array([1]))[0]`, which was the kernel's: that
// copies the element 1 into a byte, which is 1 on every host, so it answered LE
// on a big-endian one too. The byte order is in the buffer.
function hostEndianness(le, be, succeed, fail) {
  succeed(new Uint8Array(new Uint32Array([1]).buffer)[0] === 1 ? le : be);
}

// A decode that exhausts the stack answers `exhausted` (D231). V8 reports an
// exhausted stack as a `RangeError`, and so does nothing else a decode can
// reach now that a read checks its bounds, but the message is what tells them
// apart, as the kernel did (m1b-protobuf.md §Q14.2). Anything else is rethrown.
function guard(run, input, exhausted) {
  try {
    return run(input);
  } catch (e) {
    if (e instanceof RangeError && /call stack/i.test(e.message)) {
      return exhausted;
    }
    throw e;
  }
}

;return {guard: typeof guard === 'undefined' ? undefined : guard};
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
var $core$$Ext$Json$$ = (function () {
// Json's fast path for `decodeString` on JavaScript (m1b-json.md §O16, D215,
// D222–D227). `JSON.parse` reads the text, and a walk hands each value to the
// Geng builder for its constructor, so the tree is the one `Json.Value`'s own
// parser builds, and nothing here names a constructor (D192).
//
// It answers what the Geng parser answers on every input, and gives the text
// back to it, by returning `notFound`, on exactly four things (D224, D228):
//
//   - `JSON.parse` fails. The message is the Geng parser's (D217).
//   - An object's first key is an array index. JavaScript orders an object's
//     own keys with every array index first, ascending, and the rest in
//     creation order, so the first key is the only one to look at: if it is not
//     an index, none is. Source order is D213's.
//   - Two of an object's keys are the same once made well formed, as
//     `{"\ud800":1,"\udc00":2}` is. The Geng parser keeps the last value in
//     the source at the first position, and `JSON.parse` has already kept a
//     last value for each of the two keys apart, so which came last is lost.
//   - The walk runs out of stack, somewhere past 1,000 levels.
//
// What `JSON.parse` already does as §O7 says, it is left to do: a duplicate key
// keeps its last value at its first position (D213), a number is the correctly
// rounded double with `-0` and the overflows (D214), and `__proto__` is an own
// member. A lone surrogate, in a key or a value, becomes U+FFFD (D209). The
// builders' parameters are type variables, which cross unchecked (D223), so
// every string handed over is made well formed here.

var _Json_GAVE_UP = {};

// A canonical decimal below 2^32 - 1, which is what an array index is.
function _Json_isIndex(key) {
  var length = key.length;
  if (length === 0 || length > 10) return false;
  var c = key.charCodeAt(0);
  if (c < 48 || c > 57) return false;
  if (c === 48) return length === 1;
  for (var i = 1; i < length; i++) {
    var d = key.charCodeAt(i);
    if (d < 48 || d > 57) return false;
  }
  return Number(key) < 4294967295;
}

function _Json_wellFormed(s) {
  return s.isWellFormed() ? s : s.toWellFormed();
}

function parseWith(nul, bool, number, string, array, object, found, notFound, text) {
  function walk(v) {
    if (v === null) return nul;
    switch (typeof v) {
      case "boolean":
        return bool(v);
      case "number":
        return number(v);
      case "string":
        return string(_Json_wellFormed(v));
    }
    if (Array.isArray(v)) {
      var length = v.length;
      var items = new Array(length);
      for (var i = 0; i < length; i++) {
        var item = walk(v[i]);
        if (item === _Json_GAVE_UP) return _Json_GAVE_UP;
        items[i] = item;
      }
      return array(items);
    }
    var keys = [];
    var values = [];
    var madeWellFormed = false;
    for (var key in v) {
      if (keys.length === 0 && _Json_isIndex(key)) return _Json_GAVE_UP;
      var value = walk(v[key]);
      if (value === _Json_GAVE_UP) return _Json_GAVE_UP;
      if (key.isWellFormed()) {
        keys.push(key);
      } else {
        keys.push(key.toWellFormed());
        madeWellFormed = true;
      }
      values.push(value);
    }
    if (madeWellFormed && new Set(keys).size !== keys.length) return _Json_GAVE_UP;
    return object(keys, values);
  }

  var parsed;
  try {
    parsed = JSON.parse(text);
  } catch (e) {
    return notFound;
  }
  var tree;
  try {
    tree = walk(parsed);
  } catch (e) {
    // A RangeError, from a walk deeper than the stack.
    return notFound;
  }
  return tree === _Json_GAVE_UP ? notFound : found(tree);
}

;return {parseWith: typeof parseWith === 'undefined' ? undefined : parseWith};
}());
var $core$$Ext$Process$$ = (function () {
// Process's extern (m1b-extern.md §H8 step 6). `spawn` and `kill` are the
// scheduler's, as the primitives task_spawn and task_kill (D283).

function sleep(time, succeed, fail) {
  var id = setTimeout(function () {
    succeed();
  }, time);

  return function () {
    clearTimeout(id);
  };
}

// `Process.work` (geng-lang m3-cost.md D754): the CPU time the process has
// used, user and system, in microseconds, where node has `process.cpuUsage`;
// in a browser the time since the page started, in microseconds. `Int64` is a
// `BigInt` (D74).
function work(build, succeed, fail) {
  var micros;
  if (typeof process !== "undefined" && typeof process.cpuUsage === "function") {
    var used = process.cpuUsage();
    micros = used.user + used.system;
  } else {
    micros = Math.round(performance.now() * 1000);
  }
  succeed(build(BigInt(micros)));
}

;return {sleep: typeof sleep === 'undefined' ? undefined : sleep};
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

;return {join: typeof join === 'undefined' ? undefined : join, shortestDigits: typeof shortestDigits === 'undefined' ? undefined : shortestDigits, split: typeof split === 'undefined' ? undefined : split};
}());
var $core$$Array$findFirstHelp$ = function(fn, array, index, len) {
	$t0$0:
	while (true) {
		var $m1 = index < len;
		if ($m1) {
			var value = _Arr_get(array, index);
			var $m0 = fn(value);
			if ($m0) {
				return { $: 'Just', a: { index: index, value: value } };
			} else {
			}
			var $temp$fn = fn,
			$temp$array = array,
			$temp$index = (index + 1) | 0,
			$temp$len = len;
			fn = $temp$fn;
			array = $temp$array;
			index = $temp$index;
			len = $temp$len;
			continue $t0$0;
		} else {
		}
		return $core$$Maybe$Nothing;
	}
};
var $core$$Array$findFirstHelp = F4($core$$Array$findFirstHelp$);
var $core$$Array$findFirst$ = function(fn, array) {
	return $core$$Array$findFirstHelp$(fn, array, 0, _Arr_len(array));
};
var $core$$Array$findFirst = F2($core$$Array$findFirst$);
var $core$$Array$initialize$ = function(len, offset, fn) {
	var $m0 = len < 1;
	if ($m0) {
		return [  ];
	} else {
	}
	return _ArrayPrim_trToArray(_ArrayPrim_trGenerate(_ArrayPrim_trNew(len), offset, len, fn));
};
var $core$$Array$initialize = F3($core$$Array$initialize$);
var $core$$Array$isEmpty = function(array) {
	return _Arr_len(array) === 0;
};
var $core$$Array$keepIfHelp$ = function(fn, array, index, len, acc) {
	$t0$0:
	while (true) {
		var $m1 = index < len;
		if ($m1) {
			var value = _Arr_get(array, index);
			var $temp$fn = fn,
			$temp$array = array,
			$temp$index = (index + 1) | 0,
			$temp$len = len,
			$temp$acc = function () {
				var $m0 = fn(value);
				if ($m0) {
					return _ArrayPrim_trPush(acc, value);
				} else {
				}
				return acc;
			}();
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
var $core$$Array$keepIfHelp = F5($core$$Array$keepIfHelp$);
var $core$$Array$keepIf$ = function(fn, array) {
	var len = _Arr_len(array);
	return _ArrayPrim_trToArray($core$$Array$keepIfHelp$(fn, array, 0, len, _ArrayPrim_trNew(len)));
};
var $core$$Array$keepIf = F2($core$$Array$keepIf$);
var $core$$Array$map2Help$ = function(fn, xs, ys, index, len, acc) {
	$t0$0:
	while (true) {
		var $m0 = index < len;
		if ($m0) {
			var $temp$fn = fn,
			$temp$xs = xs,
			$temp$ys = ys,
			$temp$index = (index + 1) | 0,
			$temp$len = len,
			$temp$acc = _ArrayPrim_trPush(acc, A2(fn, _Arr_get(xs, index), _Arr_get(ys, index)));
			fn = $temp$fn;
			xs = $temp$xs;
			ys = $temp$ys;
			index = $temp$index;
			len = $temp$len;
			acc = $temp$acc;
			continue $t0$0;
		} else {
		}
		return acc;
	}
};
var $core$$Array$map2Help = F6($core$$Array$map2Help$);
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
var $core$$Array$partitionHelp$ = function(fn, array, index, len, trues, falses) {
	$t0$0:
	while (true) {
		var $m1 = index < len;
		if ($m1) {
			var value = _Arr_get(array, index);
			var $m0 = fn(value);
			if ($m0) {
				var $temp$fn = fn,
				$temp$array = array,
				$temp$index = (index + 1) | 0,
				$temp$len = len,
				$temp$trues = _ArrayPrim_trPush(trues, value),
				$temp$falses = falses;
				fn = $temp$fn;
				array = $temp$array;
				index = $temp$index;
				len = $temp$len;
				trues = $temp$trues;
				falses = $temp$falses;
				continue $t0$0;
			} else {
			}
			var $temp$fn = fn,
			$temp$array = array,
			$temp$index = (index + 1) | 0,
			$temp$len = len,
			$temp$trues = trues,
			$temp$falses = _ArrayPrim_trPush(falses, value);
			fn = $temp$fn;
			array = $temp$array;
			index = $temp$index;
			len = $temp$len;
			trues = $temp$trues;
			falses = $temp$falses;
			continue $t0$0;
		} else {
		}
		var $ftrues = _ArrayPrim_trToArray(trues);
		var $ffalses = _ArrayPrim_trToArray(falses);
		return { falses: $ffalses, trues: $ftrues };
	}
};
var $core$$Array$partitionHelp = F6($core$$Array$partitionHelp$);
var $core$$Array$partition$ = function(fn, array) {
	return $core$$Array$partitionHelp$(fn, array, 0, _Arr_len(array), _ArrayPrim_trNew(0), _ArrayPrim_trNew(0));
};
var $core$$Array$partition = F2($core$$Array$partition$);
var $core$$Array$pushAll$ = function(array, acc) {
	return _ArrayPrim_trSetArray(acc, _ArrayPrim_trLength(acc), array);
};
var $core$$Array$pushAll = F2($core$$Array$pushAll$);
var $core$$Array$flattenHelp$ = function(arrays, index, len, acc) {
	$t0$0:
	while (true) {
		var $m0 = index < len;
		if ($m0) {
			var $temp$arrays = arrays,
			$temp$index = (index + 1) | 0,
			$temp$len = len,
			$temp$acc = $core$$Array$pushAll$(_Arr_get(arrays, index), acc);
			arrays = $temp$arrays;
			index = $temp$index;
			len = $temp$len;
			acc = $temp$acc;
			continue $t0$0;
		} else {
		}
		return acc;
	}
};
var $core$$Array$flattenHelp = F4($core$$Array$flattenHelp$);
var $core$$Array$flatten = function(arrays) {
	return _ArrayPrim_trToArray($core$$Array$flattenHelp$(arrays, 0, _Arr_len(arrays), _ArrayPrim_trNew(0)));
};
var $core$$Array$mapAndFlattenHelp$ = function(fn, array, index, len, acc) {
	$t0$0:
	while (true) {
		var $m0 = index < len;
		if ($m0) {
			var $temp$fn = fn,
			$temp$array = array,
			$temp$index = (index + 1) | 0,
			$temp$len = len,
			$temp$acc = $core$$Array$pushAll$(fn(_Arr_get(array, index)), acc);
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
var $core$$Array$mapAndFlattenHelp = F5($core$$Array$mapAndFlattenHelp$);
var $core$$Array$mapAndFlatten$ = function(fn, array) {
	return _ArrayPrim_trToArray($core$$Array$mapAndFlattenHelp$(fn, array, 0, _Arr_len(array), _ArrayPrim_trNew(0)));
};
var $core$$Array$mapAndFlatten = F2($core$$Array$mapAndFlatten$);
var $core$$Array$pushFirst$ = function(value, array) {
	return _Arr_append([ value ], array);
};
var $core$$Array$pushFirst = F2($core$$Array$pushFirst$);
var $core$$Array$pushLast$ = function(value, array) {
	return _Arr_append(array, [ value ]);
};
var $core$$Array$pushLast = F2($core$$Array$pushLast$);
var $core$$Array$repeat$ = function(n, val) {
	var $m0 = n < 1;
	if ($m0) {
		return [  ];
	} else {
	}
	return _ArrayPrim_trToArray(_ArrayPrim_trFill(_ArrayPrim_trNew(n), 0, n, val));
};
var $core$$Array$repeat = F2($core$$Array$repeat$);
var $core$$Array$reverseHelp$ = function(array, index, acc) {
	$t0$0:
	while (true) {
		var $m0 = index < 0;
		if ($m0) {
			return acc;
		} else {
		}
		var $temp$array = array,
		$temp$index = (index + -1) | 0,
		$temp$acc = _ArrayPrim_trPush(acc, _Arr_get(array, index));
		array = $temp$array;
		index = $temp$index;
		acc = $temp$acc;
		continue $t0$0;
	}
};
var $core$$Array$reverseHelp = F3($core$$Array$reverseHelp$);
var $core$$Array$reverse = function(array) {
	var len = _Arr_len(array);
	return _ArrayPrim_trToArray($core$$Array$reverseHelp$(array, (len + -1) | 0, _ArrayPrim_trNew(len)));
};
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
var $core$$Array$spliceStart$ = function(index, len) {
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
var $core$$Array$spliceStart = F2($core$$Array$spliceStart$);
var $core$$Array$insert$ = function(index, value, array) {
	var len = _Arr_len(array);
	var start = $core$$Array$spliceStart$(index, len);
	var $m1 = start === 0;
	if ($m1) {
		return _Arr_append([ value ], array);
	} else {
	}
	var $m0 = start === len;
	if ($m0) {
		return _Arr_append(array, [ value ]);
	} else {
	}
	return _Arr_flat(array).toSpliced(start, 0, value);
};
var $core$$Array$insert = F3($core$$Array$insert$);
var $core$$Array$takeLast$ = function(n, array) {
	var len = _Arr_len(array);
	var $m1 = n < 0;
	if ($m1) {
		return [  ];
	} else {
	}
	var $m0 = len < n;
	if ($m0) {
		return array;
	} else {
	}
	return $core$$Array$slice$((len - n) | 0, len, array);
};
var $core$$Array$takeLast = F2($core$$Array$takeLast$);
var $core$$Array$Builder$append$ = function(array, builder) {
	return _ArrayPrim_trSetArray(builder, _ArrayPrim_trLength(builder), array);
};
var $core$$Array$Builder$append = F2($core$$Array$Builder$append$);
var $core$$Array$Builder$bound$ = function(index, len) {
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
var $core$$Array$Builder$bound = F2($core$$Array$Builder$bound$);
var $core$$Array$Builder$appendSlice$ = function(from, to, source, builder) {
	var len = _ArrayPrim_trLength(source);
	var lo = $core$$Array$Builder$bound$(from, len);
	var hi = $core$$Array$Builder$bound$(to, len);
	var $m0 = lo < hi;
	if ($m0) {
		return _ArrayPrim_trAppendSlice(builder, source, lo, hi);
	} else {
	}
	return builder;
};
var $core$$Array$Builder$appendSlice = F4($core$$Array$Builder$appendSlice$);
var $core$$Array$Builder$pushLast$ = function(value, builder) {
	return _ArrayPrim_trPush(builder, value);
};
var $core$$Array$Builder$pushLast = F2($core$$Array$Builder$pushLast$);
var $core$$Array$Builder$slice$ = function(from, to, builder) {
	var len = _ArrayPrim_trLength(builder);
	var lo = $core$$Array$Builder$bound$(from, len);
	var hi = $core$$Array$Builder$bound$(to, len);
	var $m0 = lo < hi;
	if ($m0) {
		return _ArrayPrim_trSlice(builder, lo, hi);
	} else {
	}
	return [  ];
};
var $core$$Array$Builder$slice = F3($core$$Array$Builder$slice$);
var $core$$Basics$$i$Eq$Bool$eq$ = function(a, b) {
	if (a) {
		return b;
	} else {
	}
	if (b) {
		return false;
	} else {
	}
	return true;
};
var $core$$Basics$$i$Eq$Bool$eq = F2($core$$Basics$$i$Eq$Bool$eq$);
var $core$$Basics$$i$Integral$BigInt$idiv$ = function(n, d) {
	var $m0 = d === 0n;
	if ($m0) {
		return 0n;
	} else {
	}
	return n / d;
};
var $core$$Basics$$i$Integral$BigInt$idiv = F2($core$$Basics$$i$Integral$BigInt$idiv$);
var $core$$Basics$$i$Integral$BigInt$remainderBy$ = function(d, n) {
	var $m0 = d === 0n;
	if ($m0) {
		return n;
	} else {
	}
	return n % d;
};
var $core$$Basics$$i$Integral$BigInt$remainderBy = F2($core$$Basics$$i$Integral$BigInt$remainderBy$);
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
var $core$$Basics$$i$Integral$UInt32$idiv$ = function(n, d) {
	var $m0 = d === 0;
	if ($m0) {
		return 0;
	} else {
	}
	return (n / d) >>> 0;
};
var $core$$Basics$$i$Integral$UInt32$idiv = F2($core$$Basics$$i$Integral$UInt32$idiv$);
var $core$$Basics$$i$Integral$UInt32$modBy$ = function(d, n) {
	var $m0 = d === 0;
	if ($m0) {
		return n;
	} else {
	}
	return n % d;
};
var $core$$Basics$$i$Integral$UInt32$modBy = F2($core$$Basics$$i$Integral$UInt32$modBy$);
var $core$$Basics$$i$Integral$UInt32$remainderBy$ = function(d, n) {
	var $m0 = d === 0;
	if ($m0) {
		return n;
	} else {
	}
	return n % d;
};
var $core$$Basics$$i$Integral$UInt32$remainderBy = F2($core$$Basics$$i$Integral$UInt32$remainderBy$);
var $core$$Basics$$i$Integral$UInt64$idiv$ = function(n, d) {
	var $m0 = d === 0n;
	if ($m0) {
		return 0n;
	} else {
	}
	return BigInt.asUintN(64, n / d);
};
var $core$$Basics$$i$Integral$UInt64$idiv = F2($core$$Basics$$i$Integral$UInt64$idiv$);
var $core$$Basics$$i$Integral$UInt64$modBy$ = function(d, n) {
	var $m0 = d === 0n;
	if ($m0) {
		return n;
	} else {
	}
	return n % d;
};
var $core$$Basics$$i$Integral$UInt64$modBy = F2($core$$Basics$$i$Integral$UInt64$modBy$);
var $core$$Basics$$i$Integral$UInt64$remainderBy$ = function(d, n) {
	var $m0 = d === 0n;
	if ($m0) {
		return n;
	} else {
	}
	return n % d;
};
var $core$$Basics$$i$Integral$UInt64$remainderBy = F2($core$$Basics$$i$Integral$UInt64$remainderBy$);
var $core$$Basics$$i$Num$Int$negate = function(a) {
	return (-a) | 0;
};
var $core$$Basics$$i$Num$Int16$add$ = function(a, b) {
	return (((a + b) | 0) << 16) >> 16;
};
var $core$$Basics$$i$Num$Int16$add = F2($core$$Basics$$i$Num$Int16$add$);
var $core$$Basics$$i$Num$Int16$mul$ = function(a, b) {
	return (Math.imul(a, b) << 16) >> 16;
};
var $core$$Basics$$i$Num$Int16$mul = F2($core$$Basics$$i$Num$Int16$mul$);
var $core$$Basics$$i$Num$Int8$add$ = function(a, b) {
	return (((a + b) | 0) << 24) >> 24;
};
var $core$$Basics$$i$Num$Int8$add = F2($core$$Basics$$i$Num$Int8$add$);
var $core$$Basics$$i$Num$Int8$mul$ = function(a, b) {
	return (Math.imul(a, b) << 24) >> 24;
};
var $core$$Basics$$i$Num$Int8$mul = F2($core$$Basics$$i$Num$Int8$mul$);
var $core$$Basics$$i$Num$UInt16$add$ = function(a, b) {
	return ((a + b) | 0) & 65535;
};
var $core$$Basics$$i$Num$UInt16$add = F2($core$$Basics$$i$Num$UInt16$add$);
var $core$$Basics$$i$Num$UInt16$mul$ = function(a, b) {
	return Math.imul(a, b) & 65535;
};
var $core$$Basics$$i$Num$UInt16$mul = F2($core$$Basics$$i$Num$UInt16$mul$);
var $core$$Basics$$i$Num$UInt8$add$ = function(a, b) {
	return ((a + b) | 0) & 255;
};
var $core$$Basics$$i$Num$UInt8$add = F2($core$$Basics$$i$Num$UInt8$add$);
var $core$$Basics$$i$Num$UInt8$mul$ = function(a, b) {
	return Math.imul(a, b) & 255;
};
var $core$$Basics$$i$Num$UInt8$mul = F2($core$$Basics$$i$Num$UInt8$mul$);
var $core$$Basics$$i$Ord$BigInt$compare$ = function(a, b) {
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
var $core$$Basics$$i$Ord$BigInt$compare = F2($core$$Basics$$i$Ord$BigInt$compare$);
var $core$$Basics$$i$Ord$Float$compare$ = function(a, b) {
	var $m4 = a !== a;
	if ($m4) {
		var $m0 = b !== b;
		if ($m0) {
			return $core$$Basics$EQ;
		} else {
		}
		return $core$$Basics$GT;
	} else {
	}
	var $m3 = b !== b;
	if ($m3) {
		return $core$$Basics$LT;
	} else {
	}
	var $m2 = a < b;
	if ($m2) {
		return $core$$Basics$LT;
	} else {
	}
	var $m1 = b < a;
	if ($m1) {
		return $core$$Basics$GT;
	} else {
	}
	return $core$$Basics$EQ;
};
var $core$$Basics$$i$Ord$Float$compare = F2($core$$Basics$$i$Ord$Float$compare$);
var $core$$Basics$$i$Ord$Float32$compare$ = function(a, b) {
	var $m4 = a !== a;
	if ($m4) {
		var $m0 = b !== b;
		if ($m0) {
			return $core$$Basics$EQ;
		} else {
		}
		return $core$$Basics$GT;
	} else {
	}
	var $m3 = b !== b;
	if ($m3) {
		return $core$$Basics$LT;
	} else {
	}
	var $m2 = a < b;
	if ($m2) {
		return $core$$Basics$LT;
	} else {
	}
	var $m1 = b < a;
	if ($m1) {
		return $core$$Basics$GT;
	} else {
	}
	return $core$$Basics$EQ;
};
var $core$$Basics$$i$Ord$Float32$compare = F2($core$$Basics$$i$Ord$Float32$compare$);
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
var $core$$Array$sort$sa1613085 = function(array) {
	return $core$$Array$sortWith$($core$$Basics$$i$Ord$Int$compare, array);
};
var $core$$Array$sortBy$s752bbe64$ = function(toKey, array) {
	return $core$$Array$map$(function(pair) {
			return pair.value;
		}, $core$$Array$sortWith$(F2(function(x, y) {
					return $core$$Basics$$i$Ord$Int$compare$(x.key, y.key);
				}), $core$$Array$map$(function(x) {
					return { key: toKey(x), value: x };
				}, array)));
};
var $core$$Array$sortBy$s752bbe64 = F2($core$$Array$sortBy$s752bbe64$);
var $core$$Basics$$i$Ord$Int64$compare$ = function(a, b) {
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
var $core$$Basics$$i$Ord$Int64$compare = F2($core$$Basics$$i$Ord$Int64$compare$);
var $core$$Basics$$i$Ord$UInt32$compare$ = function(a, b) {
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
var $core$$Basics$$i$Ord$UInt32$compare = F2($core$$Basics$$i$Ord$UInt32$compare$);
var $core$$Basics$$i$Ord$UInt64$compare$ = function(a, b) {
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
var $core$$Basics$$i$Ord$UInt64$compare = F2($core$$Basics$$i$Ord$UInt64$compare$);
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
var $core$$Array$Builder$empty = function(capacity) {
	return _ArrayPrim_trNew($core$$Basics$clamp$sc4a933db$(0, 65536, capacity));
};
var $core$$Basics$divInt$ = function($0, $1) {
	return ($0 / $1) | 0;
};
var $core$$Basics$divInt = F2($core$$Basics$divInt$);
var $core$$Basics$identity = function(x) {
	return x;
};
var $core$$Basics$intToFloat = function($0) {
	return $0;
};
var $core$$Basics$lt$s1c21eecd$ = function(a, b) {
	var $m1 = a < b;
	if ($m1) {
		return true;
	} else {
	}
	var $m0 = b < a;
	if ($m0) {
		return false;
	} else {
	}
	return false;
};
var $core$$Basics$lt$s1c21eecd = F2($core$$Basics$lt$s1c21eecd$);
var $core$$Basics$lt$s23208b8b$ = function(a, b) {
	var $n0 = _Str_cmp(a, b);
	return $n0 < 0;
};
var $core$$Basics$lt$s23208b8b = F2($core$$Basics$lt$s23208b8b$);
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
var $core$$Basics$lt$sf1c802d5$ = function(a, b) {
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
var $core$$Basics$lt$sf1c802d5 = F2($core$$Basics$lt$sf1c802d5$);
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
var $core$$Array$map2$ = function(fn, xs, ys) {
	var len = $core$$Basics$min$sc2927dc1$(_Arr_len(xs), _Arr_len(ys));
	return _ArrayPrim_trToArray($core$$Array$map2Help$(fn, xs, ys, 0, len, _ArrayPrim_trNew(len)));
};
var $core$$Array$map2 = F3($core$$Array$map2$);
var $core$$Array$Builder$copyWithin$ = function(at, from, to, builder) {
	var len = _ArrayPrim_trLength(builder);
	var target = $core$$Array$Builder$bound$(at, len);
	var start = $core$$Array$Builder$bound$(from, len);
	var count = $core$$Basics$min$sc2927dc1$(($core$$Array$Builder$bound$(to, len) - start) | 0, (len - target) | 0);
	var $m0 = 0 < count;
	if ($m0) {
		return _ArrayPrim_trCopyWithin(builder, target, start, count);
	} else {
	}
	return builder;
};
var $core$$Array$Builder$copyWithin = F4($core$$Array$Builder$copyWithin$);
var $core$$Basics$not = function(bool) {
	if (bool) {
		return false;
	} else {
	}
	return true;
};
var $core$$Array$compareFrom$s49365843$ = function(index, a, b) {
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
		var $m8 = $n11 < $n14;
		if ($m8) {
			return $core$$Basics$LT;
		} else {
		}
		var $m7 = $n14 < $n11;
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
var $core$$Array$compareFrom$s49365843 = F3($core$$Array$compareFrom$s49365843$);
var $core$$Array$$i$Ord$Array$compare$s0de0cb89$ = function(a, b) {
	return $core$$Array$compareFrom$s49365843$(0, a, b);
};
var $core$$Array$$i$Ord$Array$compare$s0de0cb89 = F2($core$$Array$$i$Ord$Array$compare$s0de0cb89$);
var $core$$Array$eqFrom$s33d80685$ = function(index, a, b) {
	$t0$0:
	while (true) {
		var $n3 = _Arr_len(a);
		$n4$9: {
			var $m0 = index < 0;
			if ($m0) {
				var $n4 = ($n3 + index) | 0;
				break $n4$9;
			} else {
			}
			var $n4 = index;
			break $n4$9;
		}
		$m6$9: {
			var $m1 = $n4 < 0;
			if ($m1) {
				var $m6 = true;
				break $m6$9;
			} else {
			}
			var $m6 = !($n4 < $n3);
			break $m6$9;
		}
		if ($m6) {
			return true;
		} else {
		}
		var $n6 = _Arr_len(b);
		$n7$9: {
			var $m2 = index < 0;
			if ($m2) {
				var $n7 = ($n6 + index) | 0;
				break $n7$9;
			} else {
			}
			var $n7 = index;
			break $n7$9;
		}
		$m5$9: {
			var $m3 = $n7 < 0;
			if ($m3) {
				var $m5 = true;
				break $m5$9;
			} else {
			}
			var $m5 = !($n7 < $n6);
			break $m5$9;
		}
		if ($m5) {
			return false;
		} else {
		}
		var $n5 = _Arr_get(a, $n4);
		var $n8 = _Arr_get(b, $n7);
		var $m4 = $n5 === $n8;
		if ($m4) {
			var $temp$index = (index + 1) | 0,
			$temp$a = a,
			$temp$b = b;
			index = $temp$index;
			a = $temp$a;
			b = $temp$b;
			continue $t0$0;
		} else {
		}
		return false;
	}
};
var $core$$Array$eqFrom$s33d80685 = F3($core$$Array$eqFrom$s33d80685$);
var $core$$Array$$i$Eq$Array$eq$s978fafcb$ = function(a, b) {
	var $m0 = _Arr_len(a) === _Arr_len(b);
	if ($m0) {
		return $core$$Array$eqFrom$s33d80685$(0, a, b);
	} else {
	}
	return false;
};
var $core$$Array$$i$Eq$Array$eq$s978fafcb = F2($core$$Array$$i$Eq$Array$eq$s978fafcb$);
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
var $core$$Array$intersperse$ = function(sep, xs) {
	var $m0 = $core$$Array$popFirst(xs);
	if ($m0.$ === 'Nothing') {
		return [  ];
	} else {
	}
	var head = $m0.a.first;
	var tail = $m0.a.rest;
	return $core$$Array$pushFirst$(head, $core$$Array$mapAndFlatten$(function(val) {
				return [ sep, val ];
			}, tail));
};
var $core$$Array$intersperse = F2($core$$Array$intersperse$);
var $core$$Array$removeMany$ = function(index, toRemove, array) {
	var len = _Arr_len(array);
	var start = $core$$Array$spliceStart$(index, len);
	$m5$9: {
		var $m0 = toRemove < 1;
		if ($m0) {
			var $m5 = true;
			break $m5$9;
		} else {
		}
		var $m5 = !(start < len);
		break $m5$9;
	}
	if ($m5) {
		return array;
	} else {
	}
	count$9: {
		var $m1 = ((len - start) | 0) < toRemove;
		if ($m1) {
			var count = (len - start) | 0;
			break count$9;
		} else {
		}
		var count = toRemove;
		break count$9;
	}
	$m4$9: {
		var $m3 = count === 1;
		if ($m3) {
			var $m2 = 0 < start;
			if ($m2) {
				var $m4 = start < ((len - 1) | 0);
				break $m4$9;
			} else {
			}
			var $m4 = false;
			break $m4$9;
		} else {
		}
		var $m4 = false;
		break $m4$9;
	}
	if ($m4) {
		return _Arr_flat(array).toSpliced(start, 1);
	} else {
	}
	return _Arr_append(_Arr_slice(array, 0, start), _Arr_slice(array, (start + count) | 0, len));
};
var $core$$Array$removeMany = F3($core$$Array$removeMany$);
var $core$$Array$remove$ = function(index, array) {
	return $core$$Array$removeMany$(index, 1, array);
};
var $core$$Array$remove = F2($core$$Array$remove$);
var $core$$Array$set$ = function(index, value, array) {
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
		return array;
	} else {
	}
	return _Arr_set(array, actual, value);
};
var $core$$Array$set = F3($core$$Array$set$);
var $core$$Basics$ge$s0a985b54$ = function(a, b) {
	return !(a < b);
};
var $core$$Basics$ge$s0a985b54 = F2($core$$Basics$ge$s0a985b54$);
var $core$$Basics$ge$s1b6f0e92$ = function(a, b) {
	return !$core$$Basics$lt$saf98fe07$(a, b);
};
var $core$$Basics$ge$s1b6f0e92 = F2($core$$Basics$ge$s1b6f0e92$);
var $core$$Basics$ge$sf0447c9e$ = function(a, b) {
	return !(a < b);
};
var $core$$Basics$ge$sf0447c9e = F2($core$$Basics$ge$sf0447c9e$);
var $core$$Basics$le$s68950b7c$ = function(a, b) {
	return !(b < a);
};
var $core$$Basics$le$s68950b7c = F2($core$$Basics$le$s68950b7c$);
var $core$$Basics$le$sa247f570$ = function(a, b) {
	return !$core$$Basics$lt$s1c21eecd$(b, a);
};
var $core$$Basics$le$sa247f570 = F2($core$$Basics$le$sa247f570$);
var $core$$Basics$le$sc4afa1f7$ = function(a, b) {
	return !(b < a);
};
var $core$$Basics$le$sc4afa1f7 = F2($core$$Basics$le$sc4afa1f7$);
var $core$$Array$range$ = function(from, to) {
	var $m3 = to < from;
	if ($m3) {
		return [  ];
	} else {
	}
	var $m2 = from === to;
	if ($m2) {
		return [ from ];
	} else {
	}
	$m1$9: {
		var $m0 = $core$$Basics$le$sc4afa1f7$(from, 0);
		if ($m0) {
			var $m1 = ((2147483646 + from) | 0) < to;
			break $m1$9;
		} else {
		}
		var $m1 = false;
		break $m1$9;
	}
	if ($m1) {
		return _ArrayPrim_trToArray(_ArrayPrim_trNewOrCrash(-1));
	} else {
	}
	return $core$$Array$initialize$((((to - from) | 0) + 1) | 0, from, $core$$Basics$identity);
};
var $core$$Array$range = F2($core$$Array$range$);
var $core$$Array$rangeChecked$ = function(from, to) {
	var $m0 = ((2147483646 + $core$$Basics$min$sc2927dc1$(from, 1)) | 0) < to;
	if ($m0) {
		return $core$$Maybe$Nothing;
	} else {
	}
	return { $: 'Just', a: $core$$Array$range$(from, to) };
};
var $core$$Array$rangeChecked = F2($core$$Array$rangeChecked$);
var $core$$Basics$le$sdf528c28$ = function(a, b) {
	return !$core$$Basics$lt$saf98fe07$(b, a);
};
var $core$$Basics$le$sdf528c28 = F2($core$$Basics$le$sdf528c28$);
var $core$$Basics$notEqual$s36b98e21$ = function(a, b) {
	return !(a === b);
};
var $core$$Basics$notEqual$s36b98e21 = F2($core$$Basics$notEqual$s36b98e21$);
var $core$$Basics$notEqual$s40dfedd0$ = function(a, b) {
	return !(a === b);
};
var $core$$Basics$notEqual$s40dfedd0 = F2($core$$Basics$notEqual$s40dfedd0$);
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
var $core$$Basics$$i$Eq$Float32$eq$ = function(a, b) {
	return $core$$Basics$or$(a === b, $core$$Basics$and$(a !== a, b !== b));
};
var $core$$Basics$$i$Eq$Float32$eq = F2($core$$Basics$$i$Eq$Float32$eq$);
var $core$$Basics$powIntegralLoop$s7f471f7b$ = function(rawDiv, rawRem, base, exponent, acc) {
	$t0$0:
	while (true) {
		var $m1 = exponent === 0;
		if ($m1) {
			return acc;
		} else {
		}
		var $temp$rawDiv = rawDiv,
		$temp$rawRem = rawRem,
		$temp$base = Math.imul(base, base),
		$temp$exponent = A2(rawDiv, exponent, 2),
		$temp$acc = function () {
			var $m0 = A2(rawRem, exponent, 2) === 0;
			if ($m0) {
				return acc;
			} else {
			}
			return Math.imul(acc, base);
		}();
		rawDiv = $temp$rawDiv;
		rawRem = $temp$rawRem;
		base = $temp$base;
		exponent = $temp$exponent;
		acc = $temp$acc;
		continue $t0$0;
	}
};
var $core$$Basics$powIntegralLoop$s7f471f7b = F5($core$$Basics$powIntegralLoop$s7f471f7b$);
var $core$$Basics$powIntegral$s291accfa$ = function(rawDiv, rawRem, base, exponent) {
	var $m3 = exponent < 0;
	if ($m3) {
		var $m2 = base === 1;
		if ($m2) {
			return 1;
		} else {
		}
		var $m1 = base === -1;
		if ($m1) {
			var $m0 = A2(rawRem, exponent, 2) === 0;
			if ($m0) {
				return 1;
			} else {
			}
			return -1;
		} else {
		}
		return 0;
	} else {
	}
	return $core$$Basics$powIntegralLoop$s7f471f7b$(rawDiv, rawRem, base, exponent, 1);
};
var $core$$Basics$powIntegral$s291accfa = F4($core$$Basics$powIntegral$s291accfa$);
var $core$$Basics$remInt$ = function($0, $1) {
	return ($0 % $1) | 0;
};
var $core$$Basics$remInt = F2($core$$Basics$remInt$);
var $core$$Basics$$i$Num$Int$pow$ = function(a, b) {
	return $core$$Basics$powIntegral$s291accfa$($core$$Basics$divInt, $core$$Basics$remInt, a, b);
};
var $core$$Basics$$i$Num$Int$pow = F2($core$$Basics$$i$Num$Int$pow$);
var $core$$Basics$signsDisagree$ = function(r, d) {
	return $core$$Basics$and$(!(r === 0), !$core$$Basics$$i$Eq$Bool$eq$(r < 0, d < 0));
};
var $core$$Basics$signsDisagree = F2($core$$Basics$signsDisagree$);
var $core$$Basics$$i$Integral$Int$modBy$ = function(d, n) {
	var $m1 = d === 0;
	if ($m1) {
		return n;
	} else {
	}
	var r = (n % d) | 0;
	var $m0 = $core$$Basics$signsDisagree$(r, d);
	if ($m0) {
		return (r + d) | 0;
	} else {
	}
	return r;
};
var $core$$Basics$$i$Integral$Int$modBy = F2($core$$Basics$$i$Integral$Int$modBy$);
var $core$$Array$Builder$rotate$ = function(from, to, by, builder) {
	var len = _ArrayPrim_trLength(builder);
	var lo = $core$$Array$Builder$bound$(from, len);
	var count = ($core$$Array$Builder$bound$(to, len) - lo) | 0;
	places$9: {
		$m2$9: {
			var $m0 = $core$$Basics$le$sc4afa1f7$(0, by);
			if ($m0) {
				var $m2 = by < count;
				break $m2$9;
			} else {
			}
			var $m2 = false;
			break $m2$9;
		}
		if ($m2) {
			var places = by;
			break places$9;
		} else {
		}
		var $m1 = 0 < count;
		if ($m1) {
			var places = $core$$Basics$$i$Integral$Int$modBy$(count, by);
			break places$9;
		} else {
		}
		var places = 0;
		break places$9;
	}
	$m4$9: {
		var $m3 = 0 < places;
		if ($m3) {
			var $m4 = places < count;
			break $m4$9;
		} else {
		}
		var $m4 = false;
		break $m4$9;
	}
	if ($m4) {
		return _ArrayPrim_trRotate(builder, lo, count, places);
	} else {
	}
	return builder;
};
var $core$$Array$Builder$rotate = F4($core$$Array$Builder$rotate$);
var $core$$Basics$signsDisagreeBigInt$ = function(r, d) {
	return $core$$Basics$and$(!(r === 0n), !$core$$Basics$$i$Eq$Bool$eq$(r < 0n, d < 0n));
};
var $core$$Basics$signsDisagreeBigInt = F2($core$$Basics$signsDisagreeBigInt$);
var $core$$Basics$$i$Integral$BigInt$modBy$ = function(d, n) {
	var $m1 = d === 0n;
	if ($m1) {
		return n;
	} else {
	}
	var r = n % d;
	var $m0 = $core$$Basics$signsDisagreeBigInt$(r, d);
	if ($m0) {
		return r + d;
	} else {
	}
	return r;
};
var $core$$Basics$$i$Integral$BigInt$modBy = F2($core$$Basics$$i$Integral$BigInt$modBy$);
var $core$$Basics$signsDisagreeInt64$ = function(r, d) {
	return $core$$Basics$and$(!(r === 0n), !$core$$Basics$$i$Eq$Bool$eq$(r < 0n, d < 0n));
};
var $core$$Basics$signsDisagreeInt64 = F2($core$$Basics$signsDisagreeInt64$);
var $core$$Basics$$i$Integral$Int64$modBy$ = function(d, n) {
	var $m1 = d === 0n;
	if ($m1) {
		return n;
	} else {
	}
	var r = n % d;
	var $m0 = $core$$Basics$signsDisagreeInt64$(r, d);
	if ($m0) {
		return BigInt.asIntN(64, r + d);
	} else {
	}
	return r;
};
var $core$$Basics$$i$Integral$Int64$modBy = F2($core$$Basics$$i$Integral$Int64$modBy$);
var $core$$Basics$toFloat = $core$$Basics$intToFloat;
var $core$$BigInt$abs = function(value) {
	var $m1 = value < 0n;
	if ($m1) {
		return -value;
	} else {
	}
	var $m0 = 0n < value;
	if ($m0) {
		return value;
	} else {
	}
	return value;
};
var $core$$BigInt$complement = function(value) {
	return (-value) - 1n;
};
var $core$$BigInt$fitsSigned$ = function(width, value) {
	var $m1 = $core$$Basics$le$sc4afa1f7$(width, 0);
	if ($m1) {
		return value === 0n;
	} else {
	}
	var $n0 = (width - 1) | 0;
	var bound = 1n << BigInt($n0);
	var $m0 = $core$$Basics$le$sa247f570$(-bound, value);
	if ($m0) {
		return $core$$Basics$lt$s1c21eecd$(value, bound);
	} else {
	}
	return false;
};
var $core$$BigInt$fitsSigned = F2($core$$BigInt$fitsSigned$);
var $core$$BigInt$largestPower$ = function(base, value, count) {
	$t0$0:
	while (true) {
		var $n0 = $core$$Basics$$i$Integral$Int$idiv$(1073741823, base);
		var $m0 = $n0 < value;
		if ($m0) {
			var $fvalue = value;
			var $fdigits = count;
			return { digits: $fdigits, value: $fvalue };
		} else {
		}
		var $temp$base = base,
		$temp$value = Math.imul(value, base),
		$temp$count = (count + 1) | 0;
		base = $temp$base;
		value = $temp$value;
		count = $temp$count;
		continue $t0$0;
	}
};
var $core$$BigInt$largestPower = F3($core$$BigInt$largestPower$);
var $core$$BigInt$maskTo$ = function(width, value) {
	var $m0 = $core$$Basics$le$sc4afa1f7$(width, 0);
	if ($m0) {
		return 0n;
	} else {
	}
	return value & ((1n << BigInt(width)) - 1n);
};
var $core$$BigInt$maskTo = F2($core$$BigInt$maskTo$);
var $core$$BigInt$shiftLeftBy$ = function(count, value) {
	var $m0 = count < 0;
	if ($m0) {
		return value >> BigInt((-count) | 0);
	} else {
	}
	return value << BigInt(count);
};
var $core$$BigInt$shiftLeftBy = F2($core$$BigInt$shiftLeftBy$);
var $core$$BigInt$shiftRightBy$ = function(count, value) {
	var $m0 = count < 0;
	if ($m0) {
		return value << BigInt((-count) | 0);
	} else {
	}
	return value >> BigInt(count);
};
var $core$$BigInt$shiftRightBy = F2($core$$BigInt$shiftRightBy$);
var $core$$BigInt$toInt64 = function(value) {
	var $m0 = $core$$BigInt$fitsSigned$(64, value);
	if ($m0) {
		return { $: 'Just', a: BigInt.asIntN(64, value) };
	} else {
	}
	return $core$$Maybe$Nothing;
};
var $core$$Bitwise$$i$Bits$Int$popCount = function(a) {
	return _Bits_popcount32(a);
};
var $core$$Bitwise$$i$Bits$Int$shiftLeftBy$ = function(offset, value) {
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
	return value << offset;
};
var $core$$Bitwise$$i$Bits$Int$shiftLeftBy = F2($core$$Bitwise$$i$Bits$Int$shiftLeftBy$);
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
var $core$$Bitwise$$i$Bits$Int64$popCount = function(a) {
	return Number(BigInt.asIntN(32, _Bits_popcount64(a)));
};
var $core$$Bitwise$$i$Bits$Int64$shiftLeftBy$ = function(offset, value) {
	var $m1 = offset < 1;
	if ($m1) {
		return value;
	} else {
	}
	var $m0 = $core$$Basics$ge$sf0447c9e$(offset, 64);
	if ($m0) {
		return 0n;
	} else {
	}
	return BigInt.asIntN(64, value << BigInt(offset));
};
var $core$$Bitwise$$i$Bits$Int64$shiftLeftBy = F2($core$$Bitwise$$i$Bits$Int64$shiftLeftBy$);
var $core$$Bitwise$$i$Bits$Int64$shiftRightBy$ = function(offset, value) {
	var $m2 = offset < 1;
	if ($m2) {
		return value;
	} else {
	}
	var $m1 = $core$$Basics$ge$sf0447c9e$(offset, 64);
	if ($m1) {
		var $m0 = value < 0n;
		if ($m0) {
			return -1n;
		} else {
		}
		return 0n;
	} else {
	}
	return value >> BigInt(offset);
};
var $core$$Bitwise$$i$Bits$Int64$shiftRightBy = F2($core$$Bitwise$$i$Bits$Int64$shiftRightBy$);
var $core$$Bitwise$$i$Bits$Int64$shiftRightZfBy$ = function(offset, value) {
	var $m1 = offset < 1;
	if ($m1) {
		return value;
	} else {
	}
	var $m0 = $core$$Basics$ge$sf0447c9e$(offset, 64);
	if ($m0) {
		return 0n;
	} else {
	}
	return BigInt.asIntN(64, BigInt.asUintN(64, value) >> BigInt(offset));
};
var $core$$Bitwise$$i$Bits$Int64$shiftRightZfBy = F2($core$$Bitwise$$i$Bits$Int64$shiftRightZfBy$);
var $core$$Bitwise$$i$Bits$UInt32$popCount = function(a) {
	return _Bits_popcount32(a) | 0;
};
var $core$$Bitwise$$i$Bits$UInt32$shiftLeftBy$ = function(offset, value) {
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
	return (value << offset) >>> 0;
};
var $core$$Bitwise$$i$Bits$UInt32$shiftLeftBy = F2($core$$Bitwise$$i$Bits$UInt32$shiftLeftBy$);
var $core$$Bitwise$$i$Bits$UInt32$shiftRightBy$ = function(offset, value) {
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
	return value >>> offset;
};
var $core$$Bitwise$$i$Bits$UInt32$shiftRightBy = F2($core$$Bitwise$$i$Bits$UInt32$shiftRightBy$);
var $core$$Bitwise$$i$Bits$UInt32$shiftRightZfBy$ = function(offset, value) {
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
	return value >>> offset;
};
var $core$$Bitwise$$i$Bits$UInt32$shiftRightZfBy = F2($core$$Bitwise$$i$Bits$UInt32$shiftRightZfBy$);
var $core$$Bitwise$$i$Bits$UInt64$popCount = function(a) {
	return Number(BigInt.asUintN(32, _Bits_popcount64(a))) | 0;
};
var $core$$Bitwise$$i$Bits$UInt64$shiftLeftBy$ = function(offset, value) {
	var $m1 = offset < 1;
	if ($m1) {
		return value;
	} else {
	}
	var $m0 = $core$$Basics$ge$sf0447c9e$(offset, 64);
	if ($m0) {
		return 0n;
	} else {
	}
	return BigInt.asUintN(64, value << BigInt(offset));
};
var $core$$Bitwise$$i$Bits$UInt64$shiftLeftBy = F2($core$$Bitwise$$i$Bits$UInt64$shiftLeftBy$);
var $core$$Bitwise$$i$Bits$UInt64$shiftRightBy$ = function(offset, value) {
	var $m1 = offset < 1;
	if ($m1) {
		return value;
	} else {
	}
	var $m0 = $core$$Basics$ge$sf0447c9e$(offset, 64);
	if ($m0) {
		return 0n;
	} else {
	}
	return value >> BigInt(offset);
};
var $core$$Bitwise$$i$Bits$UInt64$shiftRightBy = F2($core$$Bitwise$$i$Bits$UInt64$shiftRightBy$);
var $core$$Bitwise$$i$Bits$UInt64$shiftRightZfBy$ = function(offset, value) {
	var $m1 = offset < 1;
	if ($m1) {
		return value;
	} else {
	}
	var $m0 = $core$$Basics$ge$sf0447c9e$(offset, 64);
	if ($m0) {
		return 0n;
	} else {
	}
	return value >> BigInt(offset);
};
var $core$$Bitwise$$i$Bits$UInt64$shiftRightZfBy = F2($core$$Bitwise$$i$Bits$UInt64$shiftRightZfBy$);
var $core$$Bitwise$countLeadingZeros = function($0) {
	return Math.clz32($0);
};
var $core$$Bytes$$i$Eq$Endianness$eq$ = function($0, $1) {
	if ($0.$ === 'LE') {
		if ($1.$ === 'LE') {
			return true;
		} else {
		}
		return false;
	} else {
	}
	if ($1.$ === 'BE') {
		return true;
	} else {
	}
	return false;
};
var $core$$Bytes$$i$Eq$Endianness$eq = F2($core$$Bytes$$i$Eq$Endianness$eq$);
var $core$$Bytes$empty = _BytesPrim_new(0);
var $core$$Bytes$flattenFrom$ = function(pieces, count, index, offset, _transient, size) {
	$t0$0:
	while (true) {
		var $m1 = $core$$Basics$ge$sf0447c9e$(index, count);
		if ($m1) {
			return _transient;
		} else {
		}
		var piece = _Arr_get(pieces, index);
		var n = piece.byteLength;
		var $m0 = $core$$Basics$le$sc4afa1f7$(n, (size - offset) | 0);
		if ($m0) {
			var $temp$pieces = pieces,
			$temp$count = count,
			$temp$index = (index + 1) | 0,
			$temp$offset = (offset + n) | 0,
			$temp$transient = _BytesPrim_setBytes(_transient, offset, piece),
			$temp$size = size;
			pieces = $temp$pieces;
			count = $temp$count;
			index = $temp$index;
			offset = $temp$offset;
			_transient = $temp$transient;
			size = $temp$size;
			continue $t0$0;
		} else {
		}
		return _transient;
	}
};
var $core$$Bytes$flattenFrom = F6($core$$Bytes$flattenFrom$);
var $core$$Bytes$primEq$ = function($0, $1) {
	return _BytesPrim_eq($0, $1);
};
var $core$$Bytes$primEq = F2($core$$Bytes$primEq$);
var $core$$Bytes$$i$Eq$Bytes$eq = $core$$Bytes$primEq;
var $core$$Bytes$primLength = function($0) {
	return $0.byteLength;
};
var $core$$Bytes$length = $core$$Bytes$primLength;
var $core$$Bytes$isEmpty = function(bytes) {
	return $core$$Bytes$length(bytes) === 0;
};
var $core$$Bytes$primToUtf8 = function($0) {
	return _Str_toUtf8($0);
};
var $core$$Bytes$fromString = $core$$Bytes$primToUtf8;
var $core$$Bytes$toString = function(bytes) {
	var $m0 = _Str_utf8Valid(bytes);
	if ($m0) {
		return { $: 'Just', a: _Str_fromUtf8(bytes) };
	} else {
	}
	return $core$$Maybe$Nothing;
};
var $core$$Bytes$totalFrom$ = function(pieces, count, index, sum) {
	$t0$0:
	while (true) {
		var $m1 = $core$$Basics$ge$sf0447c9e$(index, count);
		if ($m1) {
			return sum;
		} else {
		}
		var n = _Arr_get(pieces, index).byteLength;
		var $m0 = $core$$Basics$le$sc4afa1f7$(n, (2147483647 - sum) | 0);
		if ($m0) {
			var $temp$pieces = pieces,
			$temp$count = count,
			$temp$index = (index + 1) | 0,
			$temp$sum = (sum + n) | 0;
			pieces = $temp$pieces;
			count = $temp$count;
			index = $temp$index;
			sum = $temp$sum;
			continue $t0$0;
		} else {
		}
		return -1;
	}
};
var $core$$Bytes$totalFrom = F4($core$$Bytes$totalFrom$);
var $core$$Bytes$flatten = function(arrayOfBytes) {
	var count = _Arr_len(arrayOfBytes);
	var total = $core$$Bytes$totalFrom$(arrayOfBytes, count, 0, 0);
	return $core$$Bytes$flattenFrom$(arrayOfBytes, count, 0, 0, _BytesPrim_new(total), total);
};
var $core$$Bytes$Decode$byte$ = function(bites, offset) {
	return bites.getUint8(offset);
};
var $core$$Bytes$Decode$byte = F2($core$$Bytes$Decode$byte$);
var $core$$Bytes$Decode$ended = function(bites) {
	return { $: 'Bad', offset: bites.byteLength, reason: 'the input ended' };
};
var $core$$Bytes$Decode$bytes = function(n) {
	return { $: 'Decoder', a: F2(function(bites, offset) {
			var $m2 = n < 0;
			if ($m2) {
				return { $: 'Bad', offset: offset, reason: 'a negative length' };
			} else {
			}
			$m1$9: {
				var $m0 = offset < 0;
				if ($m0) {
					var $m1 = true;
					break $m1$9;
				} else {
				}
				var $m1 = ((bites.byteLength - offset) | 0) < n;
				break $m1$9;
			}
			if ($m1) {
				return $core$$Bytes$Decode$ended(bites);
			} else {
			}
			return { $: 'Good', offset: (offset + n) | 0, value: _BytesPrim_slice(bites, offset, (offset + n) | 0) };
		}) };
};
_Extern_arity('Bytes.Decode.guard', 'src/Ext/Bytes.js', 'guard', 3, $core$$Ext$Bytes$$.guard);
var $core$$Bytes$Decode$guard$ = function (p0, p1, p2) {
return $core$$Ext$Bytes$$.guard(function (a0) { return p0(a0); }, p1, p2);
};
var $core$$Bytes$Decode$guard = F3($core$$Bytes$Decode$guard$);
var $core$$Bytes$Decode$decode$ = function($0, bs) {
	var decoder = $0.a;
	return $core$$Bytes$Decode$guard$(function(input) {
			var $m0 = A2(decoder, input, 0);
			if ($m0.$ === 'Good') {
				var g = { offset: $m0.offset, value: $m0.value };
				return { $: 'Just', a: g.value };
			} else {
			}
			return $core$$Maybe$Nothing;
		}, bs, $core$$Maybe$Nothing);
};
var $core$$Bytes$Decode$decode = F2($core$$Bytes$Decode$decode$);
var $core$$Bytes$Decode$map2$ = function(func, $1, $2) {
	var decodeA = $1.a;
	var decodeB = $2.a;
	return { $: 'Decoder', a: F2(function(bites, offset) {
			var $m1 = A2(decodeA, bites, offset);
			if ($m1.$ === 'Bad') {
				var x = { offset: $m1.offset, reason: $m1.reason };
				return function (record) {
					return { $: 'Bad', offset: record.offset, reason: record.reason };
				}(x);
			} else {
			}
			var a = { offset: $m1.offset, value: $m1.value };
			var $m0 = A2(decodeB, bites, a.offset);
			if ($m0.$ === 'Bad') {
				var x = { offset: $m0.offset, reason: $m0.reason };
				return function (record) {
					return { $: 'Bad', offset: record.offset, reason: record.reason };
				}(x);
			} else {
			}
			var b = { offset: $m0.offset, value: $m0.value };
			return { $: 'Good', offset: b.offset, value: A2(func, a.value, b.value) };
		}) };
};
var $core$$Bytes$Decode$map2 = F3($core$$Bytes$Decode$map2$);
var $core$$Bytes$Decode$map3$ = function(func, $1, $2, $3) {
	var decodeA = $1.a;
	var decodeB = $2.a;
	var decodeC = $3.a;
	return { $: 'Decoder', a: F2(function(bites, offset) {
			var $m2 = A2(decodeA, bites, offset);
			if ($m2.$ === 'Bad') {
				var x = { offset: $m2.offset, reason: $m2.reason };
				return function (record) {
					return { $: 'Bad', offset: record.offset, reason: record.reason };
				}(x);
			} else {
			}
			var a = { offset: $m2.offset, value: $m2.value };
			var $m1 = A2(decodeB, bites, a.offset);
			if ($m1.$ === 'Bad') {
				var x = { offset: $m1.offset, reason: $m1.reason };
				return function (record) {
					return { $: 'Bad', offset: record.offset, reason: record.reason };
				}(x);
			} else {
			}
			var b = { offset: $m1.offset, value: $m1.value };
			var $m0 = A2(decodeC, bites, b.offset);
			if ($m0.$ === 'Bad') {
				var x = { offset: $m0.offset, reason: $m0.reason };
				return function (record) {
					return { $: 'Bad', offset: record.offset, reason: record.reason };
				}(x);
			} else {
			}
			var c = { offset: $m0.offset, value: $m0.value };
			return { $: 'Good', offset: c.offset, value: A3(func, a.value, b.value, c.value) };
		}) };
};
var $core$$Bytes$Decode$map3 = F4($core$$Bytes$Decode$map3$);
var $core$$Bytes$Decode$map5$ = function(func, $1, $2, $3, $4, $5) {
	var decodeA = $1.a;
	var decodeB = $2.a;
	var decodeC = $3.a;
	var decodeD = $4.a;
	var decodeE = $5.a;
	return { $: 'Decoder', a: F2(function(bites, offset) {
			var $m4 = A2(decodeA, bites, offset);
			if ($m4.$ === 'Bad') {
				var x = { offset: $m4.offset, reason: $m4.reason };
				return function (record) {
					return { $: 'Bad', offset: record.offset, reason: record.reason };
				}(x);
			} else {
			}
			var a = { offset: $m4.offset, value: $m4.value };
			var $m3 = A2(decodeB, bites, a.offset);
			if ($m3.$ === 'Bad') {
				var x = { offset: $m3.offset, reason: $m3.reason };
				return function (record) {
					return { $: 'Bad', offset: record.offset, reason: record.reason };
				}(x);
			} else {
			}
			var b = { offset: $m3.offset, value: $m3.value };
			var $m2 = A2(decodeC, bites, b.offset);
			if ($m2.$ === 'Bad') {
				var x = { offset: $m2.offset, reason: $m2.reason };
				return function (record) {
					return { $: 'Bad', offset: record.offset, reason: record.reason };
				}(x);
			} else {
			}
			var c = { offset: $m2.offset, value: $m2.value };
			var $m1 = A2(decodeD, bites, c.offset);
			if ($m1.$ === 'Bad') {
				var x = { offset: $m1.offset, reason: $m1.reason };
				return function (record) {
					return { $: 'Bad', offset: record.offset, reason: record.reason };
				}(x);
			} else {
			}
			var d = { offset: $m1.offset, value: $m1.value };
			var $m0 = A2(decodeE, bites, d.offset);
			if ($m0.$ === 'Bad') {
				var x = { offset: $m0.offset, reason: $m0.reason };
				return function (record) {
					return { $: 'Bad', offset: record.offset, reason: record.reason };
				}(x);
			} else {
			}
			var e = { offset: $m0.offset, value: $m0.value };
			return { $: 'Good', offset: e.offset, value: A5(func, a.value, b.value, c.value, d.value, e.value) };
		}) };
};
var $core$$Bytes$Decode$map5 = F6($core$$Bytes$Decode$map5$);
var $core$$Bytes$Decode$sized$ = function(width, read, bites, offset) {
	$m1$9: {
		var $m0 = offset < 0;
		if ($m0) {
			var $m1 = true;
			break $m1$9;
		} else {
		}
		var $m1 = ((bites.byteLength - offset) | 0) < width;
		break $m1$9;
	}
	if ($m1) {
		return $core$$Bytes$Decode$ended(bites);
	} else {
	}
	return { $: 'Good', offset: (offset + width) | 0, value: A2(read, bites, offset) };
};
var $core$$Bytes$Decode$sized = F4($core$$Bytes$Decode$sized$);
var $core$$Bytes$Decode$string = function(n) {
	var $m2 = $core$$Bytes$Decode$bytes(n);
	var readBytes = $m2.a;
	return { $: 'Decoder', a: F2(function(bites, offset) {
			var $m1 = A2(readBytes, bites, offset);
			if ($m1.$ === 'Good') {
				var read = { offset: $m1.offset, value: $m1.value };
				var $m0 = _Str_utf8Valid(read.value);
				if ($m0) {
					var $n0 = _Str_fromUtf8(read.value);
					return { $: 'Good', offset: read.offset, value: $n0 };
				} else {
				}
				return { $: 'Bad', offset: offset, reason: 'not UTF-8' };
			} else {
			}
			var e = { offset: $m1.offset, reason: $m1.reason };
			return function (record) {
				return { $: 'Bad', offset: record.offset, reason: record.reason };
			}(e);
		}) };
};
var $core$$Bytes$Decode$unsignedInt8 = { $: 'Decoder', a: F2(function(bites, offset) {
		var $m1 = offset < 0;
		if ($m1) {
			return $core$$Bytes$Decode$ended(bites);
		} else {
		}
		var $m0 = offset < bites.byteLength;
		if ($m0) {
			return { $: 'Good', offset: (offset + 1) | 0, value: bites.getUint8(offset) };
		} else {
		}
		return $core$$Bytes$Decode$ended(bites);
	}) };
var $core$$Bytes$Decode$word16$ = function(isLE, bites, o) {
	if (isLE) {
		return $core$$Bytes$Decode$byte$(bites, o) | ($core$$Bytes$Decode$byte$(bites, (o + 1) | 0) << 8);
	} else {
	}
	return ($core$$Bytes$Decode$byte$(bites, o) << 8) | $core$$Bytes$Decode$byte$(bites, (o + 1) | 0);
};
var $core$$Bytes$Decode$word16 = F3($core$$Bytes$Decode$word16$);
var $core$$Bytes$Decode$signedInt16 = function(endianness) {
	return { $: 'Decoder', a: A2($core$$Bytes$Decode$sized, 2, F2(function(b, o) {
				return ($core$$Bytes$Decode$word16$($core$$Bytes$$i$Eq$Endianness$eq$(endianness, $core$$Bytes$LE), b, o) << 16) >> 16;
			})) };
};
var $core$$Bytes$Decode$unsignedInt16 = function(endianness) {
	return { $: 'Decoder', a: A2($core$$Bytes$Decode$sized, 2, F2(function(b, o) {
				return $core$$Bytes$Decode$word16$($core$$Bytes$$i$Eq$Endianness$eq$(endianness, $core$$Bytes$LE), b, o) & 65535;
			})) };
};
var $core$$Bytes$Decode$word32$ = function(isLE, bites, o) {
	if (isLE) {
		return (($core$$Bytes$Decode$byte$(bites, o) | ($core$$Bytes$Decode$byte$(bites, (o + 1) | 0) << 8)) | ($core$$Bytes$Decode$byte$(bites, (o + 2) | 0) << 16)) | ($core$$Bytes$Decode$byte$(bites, (o + 3) | 0) << 24);
	} else {
	}
	return ((($core$$Bytes$Decode$byte$(bites, o) << 24) | ($core$$Bytes$Decode$byte$(bites, (o + 1) | 0) << 16)) | ($core$$Bytes$Decode$byte$(bites, (o + 2) | 0) << 8)) | $core$$Bytes$Decode$byte$(bites, (o + 3) | 0);
};
var $core$$Bytes$Decode$word32 = F3($core$$Bytes$Decode$word32$);
var $core$$Bytes$Decode$float32 = function(endianness) {
	return { $: 'Decoder', a: A2($core$$Bytes$Decode$sized, 4, F2(function(b, o) {
				return _Float_fromBits32($core$$Bytes$Decode$word32$($core$$Bytes$$i$Eq$Endianness$eq$(endianness, $core$$Bytes$LE), b, o) >>> 0);
			})) };
};
var $core$$Bytes$Decode$float64At$ = function(isLE, b, o) {
	var first = BigInt($core$$Bytes$Decode$word32$(isLE, b, o) >>> 0);
	var second = BigInt($core$$Bytes$Decode$word32$(isLE, b, (o + 4) | 0) >>> 0);
	if (isLE) {
		return _Float_fromBits64(BigInt.asUintN(64, second << BigInt(32)) | first);
	} else {
	}
	return _Float_fromBits64(BigInt.asUintN(64, first << BigInt(32)) | second);
};
var $core$$Bytes$Decode$float64At = F3($core$$Bytes$Decode$float64At$);
var $core$$Bytes$Decode$float64 = function(endianness) {
	return { $: 'Decoder', a: A2($core$$Bytes$Decode$sized, 8, F2(function(b, o) {
				return $core$$Bytes$Decode$float64At$($core$$Bytes$$i$Eq$Endianness$eq$(endianness, $core$$Bytes$LE), b, o);
			})) };
};
var $core$$Bytes$Decode$signedInt32 = function(endianness) {
	return { $: 'Decoder', a: A2($core$$Bytes$Decode$sized, 4, F2(function(b, o) {
				return $core$$Bytes$Decode$word32$($core$$Bytes$$i$Eq$Endianness$eq$(endianness, $core$$Bytes$LE), b, o);
			})) };
};
var $core$$Bytes$Decode$unsignedInt32 = function(endianness) {
	return { $: 'Decoder', a: A2($core$$Bytes$Decode$sized, 4, F2(function(b, o) {
				return $core$$Bytes$Decode$word32$($core$$Bytes$$i$Eq$Endianness$eq$(endianness, $core$$Bytes$LE), b, o) >>> 0;
			})) };
};
var $core$$Bytes$Encode$bytes = function($0) {
	return { $: 'Bytes', a: $0 };
};
var $core$$Bytes$Encode$float32$ = function(e, n) {
	return { $: 'F32', endian: e, number: n };
};
var $core$$Bytes$Encode$float32 = F2($core$$Bytes$Encode$float32$);
var $core$$Bytes$Encode$float64$ = function(e, n) {
	return { $: 'F64', endian: e, number: n };
};
var $core$$Bytes$Encode$float64 = F2($core$$Bytes$Encode$float64$);
var $core$$Bytes$Encode$getLength = function(builder) {
	if (builder.$ === 'I8') {
		return 1;
	} else {
	}
	if (builder.$ === 'I16') {
		return 2;
	} else {
	}
	if (builder.$ === 'I32') {
		return 4;
	} else {
	}
	if (builder.$ === 'U8') {
		return 1;
	} else {
	}
	if (builder.$ === 'U16') {
		return 2;
	} else {
	}
	if (builder.$ === 'U32') {
		return 4;
	} else {
	}
	if (builder.$ === 'F32') {
		return 4;
	} else {
	}
	if (builder.$ === 'F64') {
		return 8;
	} else {
	}
	if (builder.$ === 'Seq') {
		var w = builder.width;
		return w;
	} else {
	}
	var bs = builder.a;
	return bs.byteLength;
};
var $core$$Bytes$Encode$foldlHelp$q84$ = function(acc, array, index, len) {
	$t0$0:
	while (true) {
		var $m3 = index < len;
		if ($m3) {
			var $q88 = _Arr_get(array, index);
			var $q89 = acc;
			var $q90 = $core$$Bytes$Encode$getLength($q88);
			$q91$9: {
				$m2$9: {
					var $m0 = $q89 < 0;
					if ($m0) {
						var $m2 = true;
						break $m2$9;
					} else {
					}
					var $m2 = $q90 < 0;
					break $m2$9;
				}
				if ($m2) {
					var $q91 = -1;
					break $q91$9;
				} else {
				}
				var $m1 = $core$$Basics$le$sc4afa1f7$($q90, (2147483647 - $q89) | 0);
				if ($m1) {
					var $q91 = ($q89 + $q90) | 0;
					break $q91$9;
				} else {
				}
				var $q91 = -1;
				break $q91$9;
			}
			var $q92 = (index + 1) | 0;
			var $temp$acc = $q91,
			$temp$array = array,
			$temp$index = $q92,
			$temp$len = len;
			acc = $temp$acc;
			array = $temp$array;
			index = $temp$index;
			len = $temp$len;
			continue $t0$0;
		} else {
		}
		return acc;
	}
};
var $core$$Bytes$Encode$foldlHelp$q84 = F4($core$$Bytes$Encode$foldlHelp$q84$);
var $core$$Bytes$Encode$getLengths$ = function(length, builders) {
	return $core$$Bytes$Encode$foldlHelp$q84$(length, builders, 0, _Arr_len(builders));
};
var $core$$Bytes$Encode$getLengths = F2($core$$Bytes$Encode$getLengths$);
var $core$$Bytes$Encode$sequence = function(builders) {
	return function (record) {
		return { $: 'Seq', items: record.items, width: record.width };
	}(function () {
			var $fwidth = $core$$Bytes$Encode$getLengths$(0, builders);
			var $fitems = builders;
			return { items: $fitems, width: $fwidth };
		}());
};
var $core$$Bytes$Encode$setWord16$ = function(isLE, t, o, n) {
	if (isLE) {
		return _BytesPrim_setU8(_BytesPrim_setU8(t, o, n & 255), (o + 1) | 0, ((n >>> 8) | 0) & 255);
	} else {
	}
	return _BytesPrim_setU8(_BytesPrim_setU8(t, o, ((n >>> 8) | 0) & 255), (o + 1) | 0, n & 255);
};
var $core$$Bytes$Encode$setWord16 = F4($core$$Bytes$Encode$setWord16$);
var $core$$Bytes$Encode$setWord32$ = function(isLE, t, o, n) {
	if (isLE) {
		return _BytesPrim_setU8(_BytesPrim_setU8(_BytesPrim_setU8(_BytesPrim_setU8(t, o, n & 255), (o + 1) | 0, ((n >>> 8) | 0) & 255), (o + 2) | 0, ((n >>> 16) | 0) & 255), (o + 3) | 0, (n >>> 24) | 0);
	} else {
	}
	return _BytesPrim_setU8(_BytesPrim_setU8(_BytesPrim_setU8(_BytesPrim_setU8(t, o, (n >>> 24) | 0), (o + 1) | 0, ((n >>> 16) | 0) & 255), (o + 2) | 0, ((n >>> 8) | 0) & 255), (o + 3) | 0, n & 255);
};
var $core$$Bytes$Encode$setWord32 = F4($core$$Bytes$Encode$setWord32$);
var $core$$Bytes$Encode$foldlHelp$q97$ = function(acc, array, index, len) {
	$t0$0:
	while (true) {
		var $m0 = index < len;
		if ($m0) {
			var $q102 = _Arr_get(array, index);
			var $q103 = acc;
			var $q104 = $core$$Bytes$Encode$write$($q102, $q103.t, $q103.offset);
			var $q105 = ($q103.offset + $core$$Bytes$Encode$getLength($q102)) | 0;
			var $q106 = { offset: $q105, t: $q104 };
			var $q107 = (index + 1) | 0;
			var $temp$acc = $q106,
			$temp$array = array,
			$temp$index = $q107,
			$temp$len = len;
			acc = $temp$acc;
			array = $temp$array;
			index = $temp$index;
			len = $temp$len;
			continue $t0$0;
		} else {
		}
		return acc;
	}
};
var $core$$Bytes$Encode$foldlHelp$q97 = F4($core$$Bytes$Encode$foldlHelp$q97$);
var $core$$Bytes$Encode$write$ = function(builder, mb, offset) {
	var $m9 = offset < 0;
	if ($m9) {
		return mb;
	} else {
	}
	if (builder.$ === 'I8') {
		var n = builder.a;
		var $m0 = $core$$Basics$le$sc4afa1f7$(offset, (mb.byteLength - 1) | 0);
		if ($m0) {
			return _BytesPrim_setU8(mb, offset, n & 255);
		} else {
		}
		return mb;
	} else {
	}
	if (builder.$ === 'I16') {
		var e = builder.endian;
		var n = builder.number;
		var $m1 = $core$$Basics$le$sc4afa1f7$(offset, (mb.byteLength - 2) | 0);
		if ($m1) {
			return $core$$Bytes$Encode$setWord16$($core$$Bytes$$i$Eq$Endianness$eq$(e, $core$$Bytes$LE), mb, offset, n);
		} else {
		}
		return mb;
	} else {
	}
	if (builder.$ === 'I32') {
		var e = builder.endian;
		var n = builder.number;
		var $m2 = $core$$Basics$le$sc4afa1f7$(offset, (mb.byteLength - 4) | 0);
		if ($m2) {
			return $core$$Bytes$Encode$setWord32$($core$$Bytes$$i$Eq$Endianness$eq$(e, $core$$Bytes$LE), mb, offset, n);
		} else {
		}
		return mb;
	} else {
	}
	if (builder.$ === 'U8') {
		var n = builder.a;
		var $m3 = $core$$Basics$le$sc4afa1f7$(offset, (mb.byteLength - 1) | 0);
		if ($m3) {
			return _BytesPrim_setU8(mb, offset, n & 255);
		} else {
		}
		return mb;
	} else {
	}
	if (builder.$ === 'U16') {
		var e = builder.endian;
		var n = builder.number;
		var $m4 = $core$$Basics$le$sc4afa1f7$(offset, (mb.byteLength - 2) | 0);
		if ($m4) {
			return $core$$Bytes$Encode$setWord16$($core$$Bytes$$i$Eq$Endianness$eq$(e, $core$$Bytes$LE), mb, offset, n);
		} else {
		}
		return mb;
	} else {
	}
	if (builder.$ === 'U32') {
		var e = builder.endian;
		var n = builder.number;
		var $m5 = $core$$Basics$le$sc4afa1f7$(offset, (mb.byteLength - 4) | 0);
		if ($m5) {
			return $core$$Bytes$Encode$setWord32$($core$$Bytes$$i$Eq$Endianness$eq$(e, $core$$Bytes$LE), mb, offset, n | 0);
		} else {
		}
		return mb;
	} else {
	}
	if (builder.$ === 'F32') {
		var e = builder.endian;
		var n = builder.number;
		var $m6 = $core$$Basics$le$sc4afa1f7$(offset, (mb.byteLength - 4) | 0);
		if ($m6) {
			return $core$$Bytes$Encode$setWord32$($core$$Bytes$$i$Eq$Endianness$eq$(e, $core$$Bytes$LE), mb, offset, _Float_bits32(Math.fround(n)) | 0);
		} else {
		}
		return mb;
	} else {
	}
	if (builder.$ === 'F64') {
		var e = builder.endian;
		var n = builder.number;
		var $m7 = $core$$Basics$le$sc4afa1f7$(offset, (mb.byteLength - 8) | 0);
		if ($m7) {
			var bits = _Float_bits64(n);
			var high = Number(BigInt.asUintN(32, bits >> BigInt(32))) | 0;
			var low = Number(BigInt.asUintN(32, bits)) | 0;
			if (e.$ === 'LE') {
				return $core$$Bytes$Encode$setWord32$(true, $core$$Bytes$Encode$setWord32$(true, mb, offset, low), (offset + 4) | 0, high);
			} else {
			}
			return $core$$Bytes$Encode$setWord32$(false, $core$$Bytes$Encode$setWord32$(false, mb, offset, high), (offset + 4) | 0, low);
		} else {
		}
		return mb;
	} else {
	}
	if (builder.$ === 'Seq') {
		var bs = builder.items;
		return $core$$Bytes$Encode$writeSequence$(bs, mb, offset);
	} else {
	}
	var bs = builder.a;
	var $m8 = $core$$Basics$le$sc4afa1f7$(bs.byteLength, (mb.byteLength - offset) | 0);
	if ($m8) {
		return _BytesPrim_setBytes(mb, offset, bs);
	} else {
	}
	return mb;
};
var $core$$Bytes$Encode$write = F3($core$$Bytes$Encode$write$);
var $core$$Bytes$Encode$writeSequence$ = function(builders, mb, offset) {
	var $ft = mb;
	var $foffset = offset;
	var $q94 = { offset: $foffset, t: $ft };
	var $n0 = $core$$Bytes$Encode$foldlHelp$q97$($q94, builders, 0, _Arr_len(builders));
	return $n0.t;
};
var $core$$Bytes$Encode$writeSequence = F3($core$$Bytes$Encode$writeSequence$);
var $core$$Bytes$Encode$encode = function(encoder) {
	return $core$$Bytes$Encode$write$(encoder, _BytesPrim_new($core$$Bytes$Encode$getLength(encoder)), 0);
};
var $core$$Bytes$Encode$signedInt16$ = function(e, n) {
	return { $: 'I16', endian: e, number: n };
};
var $core$$Bytes$Encode$signedInt16 = F2($core$$Bytes$Encode$signedInt16$);
var $core$$Bytes$Encode$signedInt32$ = function(e, n) {
	return { $: 'I32', endian: e, number: n };
};
var $core$$Bytes$Encode$signedInt32 = F2($core$$Bytes$Encode$signedInt32$);
var $core$$Bytes$Encode$unsignedInt16$ = function(e, n) {
	return { $: 'U16', endian: e, number: n };
};
var $core$$Bytes$Encode$unsignedInt16 = F2($core$$Bytes$Encode$unsignedInt16$);
var $core$$Bytes$Encode$unsignedInt32$ = function(e, n) {
	return { $: 'U32', endian: e, number: n };
};
var $core$$Bytes$Encode$unsignedInt32 = F2($core$$Bytes$Encode$unsignedInt32$);
var $core$$Bytes$Encode$unsignedInt8 = function(n) {
	return { $: 'U8', a: n };
};
var $core$$Bytes$Owned$bound$ = function(index, len) {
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
var $core$$Bytes$Owned$bound = F2($core$$Bytes$Owned$bound$);
var $core$$Bytes$Owned$appendTo$ = function(from, to, owned, builder) {
	var len = owned.byteLength;
	var lo = $core$$Bytes$Owned$bound$(from, len);
	var hi = $core$$Bytes$Owned$bound$(to, len);
	var $m0 = lo < hi;
	if ($m0) {
		return _BytesPrim_ownedAppendTo(builder, owned, lo, hi);
	} else {
	}
	return builder;
};
var $core$$Bytes$Owned$appendTo = F4($core$$Bytes$Owned$appendTo$);
var $core$$Bytes$Owned$get$ = function(index, owned) {
	$m1$9: {
		var $m0 = $core$$Basics$ge$sf0447c9e$(index, 0);
		if ($m0) {
			var $m1 = index < owned.byteLength;
			break $m1$9;
		} else {
		}
		var $m1 = false;
		break $m1$9;
	}
	if ($m1) {
		return { $: 'Just', a: owned.getUint8(index) };
	} else {
	}
	return $core$$Maybe$Nothing;
};
var $core$$Bytes$Owned$get = F2($core$$Bytes$Owned$get$);
var $core$$Bytes$Owned$takeFirst$ = function(n, owned) {
	return _BytesPrim_slice(owned, 0, $core$$Bytes$Owned$bound$($core$$Basics$max$s1b747c32$(0, n), owned.byteLength));
};
var $core$$Bytes$Owned$takeFirst = F2($core$$Bytes$Owned$takeFirst$);
var $app$$Case$foldlHelp$q112$ = function(acc, array, index, len) {
	$t0$0:
	while (true) {
		var $m0 = index < len;
		if ($m0) {
			var $temp$acc = (_Arr_get(array, index) + acc) | 0,
			$temp$array = array,
			$temp$index = (index + 1) | 0,
			$temp$len = len;
			acc = $temp$acc;
			array = $temp$array;
			index = $temp$index;
			len = $temp$len;
			continue $t0$0;
		} else {
		}
		return acc;
	}
};
var $app$$Case$foldlHelp$q112 = F4($app$$Case$foldlHelp$q112$);
var $app$$Case$foldlHelp$q152$ = function(acc, array, index, len) {
	$t0$0:
	while (true) {
		var $m0 = index < len;
		if ($m0) {
			var $temp$acc = function () {
				var $n0 = _Arr_get(array, index);
				return _ArrayPrim_trPushUtf8(acc, $n0);
			}(),
			$temp$array = array,
			$temp$index = (index + 1) | 0,
			$temp$len = len;
			acc = $temp$acc;
			array = $temp$array;
			index = $temp$index;
			len = $temp$len;
			continue $t0$0;
		} else {
		}
		return acc;
	}
};
var $app$$Case$foldlHelp$q152 = F4($app$$Case$foldlHelp$q152$);
var $app$$Case$foldrHelp$q117$ = function(acc, array, index) {
	$t0$0:
	while (true) {
		var $m0 = index < 0;
		if ($m0) {
			return acc;
		} else {
		}
		var $q120 = _Arr_get(array, index);
		var $q121 = acc;
		var $q122 = _Arr_append($q121, [ $q120 ]);
		var $q123 = (index + -1) | 0;
		var $temp$acc = $q122,
		$temp$array = array,
		$temp$index = $q123;
		acc = $temp$acc;
		array = $temp$array;
		index = $temp$index;
		continue $t0$0;
	}
};
var $app$$Case$foldrHelp$q117 = F3($app$$Case$foldrHelp$q117$);
var $app$$Case$opaque$ = function(n, x) {
	$t0$0:
	while (true) {
		var $m0 = 0 < n;
		if ($m0) {
			var $temp$n = (n - 1) | 0,
			$temp$x = x;
			n = $temp$n;
			x = $temp$x;
			continue $t0$0;
		} else {
		}
		return x;
	}
};
var $app$$Case$opaque = F2($app$$Case$opaque$);
var $app$$Case$row$ = function(name, value) {
	return name + ' = ' + value;
};
var $app$$Case$row = F2($app$$Case$row$);
var $core$$Char$$i$Eq$Char$eq$ = function(a, b) {
	return a === b;
};
var $core$$Char$$i$Eq$Char$eq = F2($core$$Char$$i$Eq$Char$eq$);
var $core$$Basics$notEqual$s0305d486$ = function(a, b) {
	return !$core$$Char$$i$Eq$Char$eq$(a, b);
};
var $core$$Basics$notEqual$s0305d486 = F2($core$$Basics$notEqual$s0305d486$);
var $core$$Char$$i$Ord$Char$compare$ = function(a, b) {
	return $core$$Basics$$i$Ord$Int$compare$(a, b);
};
var $core$$Char$$i$Ord$Char$compare = F2($core$$Char$$i$Ord$Char$compare$);
var $core$$Basics$lt$sefd542e9$ = function(a, b) {
	var $m0 = $core$$Char$$i$Ord$Char$compare$(a, b);
	if ($m0.$ === 'LT') {
		return true;
	} else {
	}
	return false;
};
var $core$$Basics$lt$sefd542e9 = F2($core$$Basics$lt$sefd542e9$);
var $core$$Char$fromCode = function(code) {
	$m3$9: {
		var $m0 = $core$$Basics$le$sc4afa1f7$(0, code);
		if ($m0) {
			var $m3 = $core$$Basics$le$sc4afa1f7$(code, 55295);
			break $m3$9;
		} else {
		}
		var $m3 = false;
		break $m3$9;
	}
	if ($m3) {
		return { $: 'Just', a: code };
	} else {
	}
	$m2$9: {
		var $m1 = $core$$Basics$le$sc4afa1f7$(57344, code);
		if ($m1) {
			var $m2 = $core$$Basics$le$sc4afa1f7$(code, 1114111);
			break $m2$9;
		} else {
		}
		var $m2 = false;
		break $m2$9;
	}
	if ($m2) {
		return { $: 'Just', a: code };
	} else {
	}
	return $core$$Maybe$Nothing;
};
_Extern_arity('Console.write', 'src/Ext/Console.js', 'write', 3, $core$$Ext$Console$$.write);
var $core$$Console$write = function (p0) {
return _TaskPrim_binding(function (callback) {
  var settled = false;
  var cancel = $core$$Ext$Console$$.write(p0, function (v) { if (settled) _Extern_twice('Console.write'); settled = true; callback(_TaskPrim_succeed({})); }, function (v) { if (settled) _Extern_twice('Console.write'); settled = true; callback(_TaskPrim_fail(v)); });
  return typeof cancel === 'function' ? cancel : null;
});
};
var $core$$Dict$balanceT$ = function(owner, n, color, left, right) {
	$j14:
	while (true) {
		if (right.$ === 'RBNode_gren_builtin') {
			var $m15 = { color: right.color, key: right.key, left: right.left, right: right.right, value: right.value };
			var $m16 = $m15.color;
			var $m17 = $m15.left;
			var $m18 = $m15.right;
			if ($m16.$ === 'Red') {
				var rLeft = right.left;
				var rRight = right.right;
				$j0:
				while (true) {
					if (left.$ === 'RBNode_gren_builtin') {
						var $m1 = { color: left.color, key: left.key, left: left.left, right: left.right, value: left.value };
						var $m2 = $m1.color;
						var $m3 = $m1.left;
						var $m4 = $m1.right;
						if ($m2.$ === 'Red') {
							var lLeft = left.left;
							var lRight = left.right;
							return _Dict_edit(owner, n, $core$$Dict$Red, _Dict_edit(owner, left, $core$$Dict$Black, lLeft, lRight), _Dict_edit(owner, right, $core$$Dict$Black, rLeft, rRight));
						} else {
						}
						break $j0;
					} else {
					}
					break $j0;
				}
				return _Dict_edit(owner, right, color, _Dict_edit(owner, n, $core$$Dict$Red, left, rLeft), rRight);
			} else {
			}
			break $j14;
		} else {
		}
		break $j14;
	}
	$j5:
	while (true) {
		if (left.$ === 'RBNode_gren_builtin') {
			var $m6 = { color: left.color, key: left.key, left: left.left, right: left.right, value: left.value };
			var $m7 = $m6.color;
			var $m8 = $m6.left;
			var $m9 = $m6.right;
			if ($m7.$ === 'Red') {
				if ($m8.$ === 'RBNode_gren_builtin') {
					var $m10 = { color: $m8.color, key: $m8.key, left: $m8.left, right: $m8.right, value: $m8.value };
					var $m11 = $m10.color;
					var $m12 = $m10.left;
					var $m13 = $m10.right;
					if ($m11.$ === 'Red') {
						var ll = left.left;
						var llLeft = left.left.left;
						var llRight = left.left.right;
						var lRight = left.right;
						return _Dict_edit(owner, left, $core$$Dict$Red, _Dict_edit(owner, ll, $core$$Dict$Black, llLeft, llRight), _Dict_edit(owner, n, $core$$Dict$Black, lRight, right));
					} else {
					}
					break $j5;
				} else {
				}
				break $j5;
			} else {
			}
			break $j5;
		} else {
		}
		break $j5;
	}
	return _Dict_edit(owner, n, color, left, right);
};
var $core$$Dict$balanceT = F5($core$$Dict$balanceT$);
var $core$$Dict$blackenT$ = function(owner, dict) {
	$j0:
	while (true) {
		if (dict.$ === 'RBNode_gren_builtin') {
			var $m1 = { color: dict.color, key: dict.key, left: dict.left, right: dict.right, value: dict.value };
			var $m2 = $m1.color;
			var $m3 = $m1.left;
			var $m4 = $m1.right;
			if ($m2.$ === 'Red') {
				var left = dict.left;
				var right = dict.right;
				return _Dict_edit(owner, dict, $core$$Dict$Black, left, right);
			} else {
			}
			break $j0;
		} else {
		}
		break $j0;
	}
	return dict;
};
var $core$$Dict$blackenT = F2($core$$Dict$blackenT$);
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
var $core$$Dict$foldl$q202$ = function(acc, dict) {
	$t0$0:
	while (true) {
		if (dict.$ === 'RBEmpty_gren_builtin') {
			return acc;
		} else {
		}
		var key = dict.key;
		var left = dict.left;
		var right = dict.right;
		var $q206 = key;
		var $q208 = $core$$Dict$foldl$q202$(acc, left);
		var $q212 = _ArrayPrim_trPush($q208, $q206);
		var $temp$acc = $q212,
		$temp$dict = right;
		acc = $temp$acc;
		dict = $temp$dict;
		continue $t0$0;
	}
};
var $core$$Dict$foldl$q202 = F2($core$$Dict$foldl$q202$);
var $core$$Dict$get$sa649b667$ = function(targetKey, dict) {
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
		var $n0 = _Str_cmp(targetKey, key);
		var $m1 = $n0 < 0;
		if ($m1) {
			var $temp$targetKey = targetKey,
			$temp$dict = left;
			targetKey = $temp$targetKey;
			dict = $temp$dict;
			continue $t0$0;
		} else {
		}
		var $m0 = 0 < $n0;
		if ($m0) {
			var $temp$targetKey = targetKey,
			$temp$dict = right;
			targetKey = $temp$targetKey;
			dict = $temp$dict;
			continue $t0$0;
		} else {
		}
		return { $: 'Just', a: value };
	}
};
var $core$$Dict$get$sa649b667 = F2($core$$Dict$get$sa649b667$);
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
	return _ArrayPrim_trToArray($core$$Dict$foldl$q202$($core$$Array$Builder$empty(0), dict));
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
var $core$$Dict$removeHelpPrepEQGT$sc44c937b$ = function(targetKey, dict, color, key, value, left, right) {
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
var $core$$Dict$removeHelpPrepEQGT$sc44c937b = F7($core$$Dict$removeHelpPrepEQGT$sc44c937b$);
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
var $core$$Dict$setHelp$s62f97623$ = function(key, value, dict) {
	if (dict.$ === 'RBEmpty_gren_builtin') {
		return $core$$Dict$node$($core$$Dict$Red, key, value, $core$$Dict$RBEmpty_gren_builtin, $core$$Dict$RBEmpty_gren_builtin);
	} else {
	}
	var nColor = dict.color;
	var nKey = dict.key;
	var nLeft = dict.left;
	var nRight = dict.right;
	var nValue = dict.value;
	var $m1 = key < nKey;
	if ($m1) {
		return $core$$Dict$balance$(nColor, nKey, nValue, $core$$Dict$setHelp$s62f97623$(key, value, nLeft), nRight);
	} else {
	}
	var $m0 = nKey < key;
	if ($m0) {
		return $core$$Dict$balance$(nColor, nKey, nValue, nLeft, $core$$Dict$setHelp$s62f97623$(key, value, nRight));
	} else {
	}
	return $core$$Dict$node$(nColor, nKey, value, nLeft, nRight);
};
var $core$$Dict$setHelp$s62f97623 = F3($core$$Dict$setHelp$s62f97623$);
var $core$$Dict$set$s756d999b$ = function(setKey, setValue, dict) {
	var $m0 = $core$$Dict$setHelp$s62f97623$(setKey, setValue, dict);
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
var $core$$Dict$set$s756d999b = F3($core$$Dict$set$s756d999b$);
var $core$$Dict$setHelpT$sc3f66a44$ = function(owner, key, value, dict) {
	if (dict.$ === 'RBEmpty_gren_builtin') {
		return _Dict_node(owner, $core$$Dict$Red, key, value, $core$$Dict$RBEmpty_gren_builtin, $core$$Dict$RBEmpty_gren_builtin);
	} else {
	}
	var nColor = dict.color;
	var nKey = dict.key;
	var nLeft = dict.left;
	var nRight = dict.right;
	var $n0 = _Str_cmp(key, nKey);
	var $m1 = $n0 < 0;
	if ($m1) {
		return $core$$Dict$balanceT$(owner, dict, nColor, $core$$Dict$setHelpT$sc3f66a44$(owner, key, value, nLeft), nRight);
	} else {
	}
	var $m0 = 0 < $n0;
	if ($m0) {
		return $core$$Dict$balanceT$(owner, dict, nColor, nLeft, $core$$Dict$setHelpT$sc3f66a44$(owner, key, value, nRight));
	} else {
	}
	return _Dict_editValue(owner, dict, value);
};
var $core$$Dict$setHelpT$sc3f66a44 = F4($core$$Dict$setHelpT$sc3f66a44$);
var $core$$Dict$setT$s9bb42c8f$ = function(owner, setKey, setValue, dict) {
	return $core$$Dict$blackenT$(owner, $core$$Dict$setHelpT$sc3f66a44$(owner, setKey, setValue, dict));
};
var $core$$Dict$setT$s9bb42c8f = F4($core$$Dict$setT$s9bb42c8f$);
var $core$$Dict$foldl$q287$tr$ = function($owner, acc, dict) {
	$t0$0:
	while (true) {
		if (dict.$ === 'RBEmpty_gren_builtin') {
			return acc;
		} else {
		}
		var key = dict.key;
		var left = dict.left;
		var right = dict.right;
		var value = dict.value;
		var $temp$$owner = $owner,
		$temp$acc = $core$$Dict$setT$s9bb42c8f$($owner, key, value, $core$$Dict$foldl$q287$tr$($owner, acc, left)),
		$temp$dict = right;
		$owner = $temp$$owner;
		acc = $temp$acc;
		dict = $temp$dict;
		continue $t0$0;
	}
};
var $core$$Dict$foldl$q287$tr = F3($core$$Dict$foldl$q287$tr$);
var $core$$Dict$foldl$q287$ = function(acc, dict) {
	return $core$$Dict$foldl$q287$tr$(_Dict_owner(), acc, dict);
};
var $core$$Dict$foldl$q287 = F2($core$$Dict$foldl$q287$);
var $core$$Dict$singleton$s240fc7f6$ = function(key, value) {
	return $core$$Dict$node$($core$$Dict$Black, key, value, $core$$Dict$RBEmpty_gren_builtin, $core$$Dict$RBEmpty_gren_builtin);
};
var $core$$Dict$singleton$s240fc7f6 = F2($core$$Dict$singleton$s240fc7f6$);
var $core$$Dict$union$sd38ece56$ = function(t1, t2) {
	return $core$$Dict$foldl$q287$(t2, t1);
};
var $core$$Dict$union$sd38ece56 = F2($core$$Dict$union$sd38ece56$);
var $core$$Inspect$$i$Inspect$BigInt$inspectAnnotation = function($0) {
	return { $: 'Just', a: 'BigInt' };
};
var $core$$Inspect$$i$Inspect$Bool$inspect = function(b) {
	if (b) {
		return 'True';
	} else {
	}
	return 'False';
};
var $core$$Inspect$$i$Inspect$Float32$inspectAnnotation = function($0) {
	return { $: 'Just', a: 'Float32' };
};
var $core$$Inspect$$i$Inspect$Int16$inspectAnnotation = function($0) {
	return { $: 'Just', a: 'Int16' };
};
var $core$$Inspect$$i$Inspect$Int64$inspectAnnotation = function($0) {
	return { $: 'Just', a: 'Int64' };
};
var $core$$Inspect$$i$Inspect$Int8$inspectAnnotation = function($0) {
	return { $: 'Just', a: 'Int8' };
};
var $core$$Inspect$$i$Inspect$Order$inspect = function(order) {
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
var $core$$Inspect$$i$Inspect$UInt16$inspectAnnotation = function($0) {
	return { $: 'Just', a: 'UInt16' };
};
var $core$$Inspect$$i$Inspect$UInt32$inspectAnnotation = function($0) {
	return { $: 'Just', a: 'UInt32' };
};
var $core$$Inspect$$i$Inspect$UInt64$inspectAnnotation = function($0) {
	return { $: 'Just', a: 'UInt64' };
};
var $core$$Inspect$$i$Inspect$UInt8$inspectAnnotation = function($0) {
	return { $: 'Just', a: 'UInt8' };
};
var $core$$Inspect$annotated$ = function(tipe, digits) {
	return '(' + digits + ' : ' + tipe + ')';
};
var $core$$Inspect$annotated = F2($core$$Inspect$annotated$);
var $core$$Inspect$element = function($0) {
	return $core$$Inspect$Proxy;
};
var $core$$Inspect$isNegativeZero = function(f) {
	var $m0 = $core$$Basics$$i$Eq$Float$eq$(f, 0.0);
	if ($m0) {
		return $core$$Basics$lt$saf98fe07$(1.0 / f, 0.0);
	} else {
	}
	return false;
};
var $core$$Inspect$isNegativeZero32 = function(f) {
	var $m0 = $core$$Basics$$i$Eq$Float32$eq$(f, 0.0);
	if ($m0) {
		return $core$$Basics$lt$sf1c802d5$(Math.fround(1.0 / f), 0.0);
	} else {
	}
	return false;
};
var $core$$Inspect$proxyOf = function($0) {
	return $core$$Inspect$Proxy;
};
var $core$$Int64$fromInt = function($0) {
	return BigInt($0);
};
var $app$$Case$masked = function () {
	var words = _ArrayPrim_trFromArray($core$$Array$map$($core$$Int64$fromInt, [ 321, 322, 577, 323 ]));
	var negative = _ArrayPrim_trFromArray($core$$Array$map$($core$$Int64$fromInt, [ -256, -255, -1, -2 ]));
	var mask = BigInt(65280);
	var want = BigInt(256);
	return [ _ArrayPrim_trSpanMasked(words, mask, want, 0, 4), _ArrayPrim_trSpanMasked(words, mask, want, 1, 99), _ArrayPrim_trSpanMasked(words, mask, want, -5, -3), _ArrayPrim_trSpanMasked(words, mask, want, 3, 99), function () {
		var $n0 = BigInt(-256);
		var $n1 = BigInt(-256);
		return _ArrayPrim_trSpanMasked(negative, $n0, $n1, 0, 99);
	}(), _ArrayPrim_trSpanMasked(words, mask, want, 2, 2) ];
}();
var $core$$Int64$negativeTwoToThe63 = -(9.223372036854776e18);
var $core$$Int64$fromIntegralFloat = function(x) {
	var $m2 = x !== x;
	if ($m2) {
		return 0n;
	} else {
	}
	var $m1 = $core$$Basics$ge$s1b6f0e92$(x, 9.223372036854776e18);
	if ($m1) {
		return 9223372036854775807n;
	} else {
	}
	var $m0 = $core$$Basics$lt$saf98fe07$(x, $core$$Int64$negativeTwoToThe63);
	if ($m0) {
		return -9223372036854775808n;
	} else {
	}
	return BigInt(Math.trunc(x));
};
var $core$$Int64$ceiling = function(x) {
	return $core$$Int64$fromIntegralFloat(Math.ceil(x));
};
var $core$$Int64$floor = function(x) {
	return $core$$Int64$fromIntegralFloat(Math.floor(x));
};
var $core$$Int64$roundFloat = function(x) {
	var down = Math.floor(x);
	var $m0 = $core$$Basics$lt$saf98fe07$(x - down, 0.5);
	if ($m0) {
		return down;
	} else {
	}
	return down + 1.0;
};
var $core$$Int64$round = function(x) {
	return $core$$Int64$fromIntegralFloat($core$$Int64$roundFloat(x));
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
var $core$$Int64$truncate = function(x) {
	return $core$$Int64$fromIntegralFloat(Math.trunc(x));
};
var $core$$Json$Decode$arrayHelp$ = function(run, items, i, count, acc) {
	$t0$0:
	while (true) {
		var $m4 = $core$$Basics$ge$sf0447c9e$(i, count);
		if ($m4) {
			return { $: 'Ok', a: _ArrayPrim_trToArray(acc) };
		} else {
		}
		var $n0 = _Arr_len(items);
		$n1$9: {
			var $m0 = i < 0;
			if ($m0) {
				var $n1 = ($n0 + i) | 0;
				break $n1$9;
			} else {
			}
			var $n1 = i;
			break $n1$9;
		}
		$m3$9: {
			var $m1 = $n1 < 0;
			if ($m1) {
				var $m3 = true;
				break $m3$9;
			} else {
			}
			var $m3 = !($n1 < $n0);
			break $m3$9;
		}
		if ($m3) {
			return { $: 'Ok', a: _ArrayPrim_trToArray(acc) };
		} else {
		}
		var $n2 = _Arr_get(items, $n1);
		var $m2 = run($n2);
		if ($m2.$ === 'Ok') {
			var $n3 = $m2.a;
			var $temp$run = run,
			$temp$items = items,
			$temp$i = (i + 1) | 0,
			$temp$count = count,
			$temp$acc = _ArrayPrim_trPush(acc, $n3);
			run = $temp$run;
			items = $temp$items;
			i = $temp$i;
			count = $temp$count;
			acc = $temp$acc;
			continue $t0$0;
		} else {
		}
		var $n4 = $m2.a;
		return { $: 'Err', a: function (record) {
			return { $: 'Index', error: record.error, index: record.index };
		}(function () {
				var $n5 = i;
				var $n6 = $n4;
				return { error: $n6, index: $n5 };
			}()) };
	}
};
var $core$$Json$Decode$arrayHelp = F5($core$$Json$Decode$arrayHelp$);
var $core$$Json$Decode$expecting$ = function(what, v) {
	return { $: 'Err', a: { $: 'Failure', message: 'Expecting ' + what, value: v } };
};
var $core$$Json$Decode$expecting = F2($core$$Json$Decode$expecting$);
var $core$$Json$Decode$array = function($0) {
	var run = $0.a;
	return { $: 'Decoder', a: function(v) {
		if (v.$ === 'Arr') {
			var items = v.a;
			return $core$$Json$Decode$arrayHelp$(run, items, 0, _Arr_len(items), _ArrayPrim_trNew(_Arr_len(items)));
		} else {
		}
		return $core$$Json$Decode$expecting$('an ARRAY', v);
	} };
};
var $core$$Json$Decode$float = { $: 'Decoder', a: function(v) {
	if (v.$ === 'Number') {
		var f = v.a;
		return { $: 'Ok', a: f };
	} else {
	}
	return $core$$Json$Decode$expecting$('a FLOAT', v);
} };
var $core$$Json$Decode$value = { $: 'Decoder', a: function($0) {
	return { $: 'Ok', a: $0 };
} };
var $core$$Json$Encode$float = function($0) {
	return { $: 'Number', a: $0 };
};
var $core$$Json$Encode$string = function($0) {
	return { $: 'Str', a: $0 };
};
var $core$$Json$Value$codeAt$ = function(s, i) {
	return s.codePointAt(i);
};
var $core$$Json$Value$codeAt = F2($core$$Json$Value$codeAt$);
var $core$$Json$Value$digits$ = function(s, end, i) {
	$t0$0:
	while (true) {
		var $m2 = i < end;
		if ($m2) {
			var c = $core$$Json$Value$codeAt$(s, i);
			$m1$9: {
				var $m0 = $core$$Basics$ge$sf0447c9e$(c, 48);
				if ($m0) {
					var $m1 = $core$$Basics$le$sc4afa1f7$(c, 57);
					break $m1$9;
				} else {
				}
				var $m1 = false;
				break $m1$9;
			}
			if ($m1) {
				var $temp$s = s,
				$temp$end = end,
				$temp$i = (i + 1) | 0;
				s = $temp$s;
				end = $temp$end;
				i = $temp$i;
				continue $t0$0;
			} else {
			}
			return i;
		} else {
		}
		return i;
	}
};
var $core$$Json$Value$digits = F3($core$$Json$Value$digits$);
var $core$$Json$Value$foldlHelp$q334$tr$ = function($owner, acc, array, index, len) {
	$t0$0:
	while (true) {
		var $m0 = index < len;
		if ($m0) {
			var $q337 = _Arr_get(array, index);
			var $q338 = acc;
			var $q339 = $core$$Dict$setT$s9bb42c8f$($owner, $q337.key, $q337.value, $q338);
			var $q340 = (index + 1) | 0;
			var $temp$$owner = $owner,
			$temp$acc = $q339,
			$temp$array = array,
			$temp$index = $q340,
			$temp$len = len;
			$owner = $temp$$owner;
			acc = $temp$acc;
			array = $temp$array;
			index = $temp$index;
			len = $temp$len;
			continue $t0$0;
		} else {
		}
		return acc;
	}
};
var $core$$Json$Value$foldlHelp$q334$tr = F5($core$$Json$Value$foldlHelp$q334$tr$);
var $core$$Json$Value$foldlHelp$q334$ = function(acc, array, index, len) {
	return $core$$Json$Value$foldlHelp$q334$tr$(_Dict_owner(), acc, array, index, len);
};
var $core$$Json$Value$foldlHelp$q334 = F4($core$$Json$Value$foldlHelp$q334$);
var $core$$Json$Value$foldlHelp$q409$tr$ = function($owner, acc, array, index, len) {
	$t0$0:
	while (true) {
		var $m0 = index < len;
		if ($m0) {
			var $q412 = _Arr_get(array, index);
			var $q413 = acc;
			var $q414 = $core$$Dict$setT$s9bb42c8f$($owner, $q412, {  }, $q413);
			var $q415 = (index + 1) | 0;
			var $temp$$owner = $owner,
			$temp$acc = $q414,
			$temp$array = array,
			$temp$index = $q415,
			$temp$len = len;
			$owner = $temp$$owner;
			acc = $temp$acc;
			array = $temp$array;
			index = $temp$index;
			len = $temp$len;
			continue $t0$0;
		} else {
		}
		return acc;
	}
};
var $core$$Json$Value$foldlHelp$q409$tr = F5($core$$Json$Value$foldlHelp$q409$tr$);
var $core$$Json$Value$foldlHelp$q409$ = function(acc, array, index, len) {
	return $core$$Json$Value$foldlHelp$q409$tr$(_Dict_owner(), acc, array, index, len);
};
var $core$$Json$Value$foldlHelp$q409 = F4($core$$Json$Value$foldlHelp$q409$);
var $core$$Json$Value$foldrHelp$q358$ = function($q359, $q360, acc, array, index) {
	$t0$0:
	while (true) {
		var $m0 = index < 0;
		if ($m0) {
			return acc;
		} else {
		}
		var $q368 = _Arr_get(array, index);
		var $q369 = acc;
		var $q370 = ',' + $q360;
		var $q371 = $q368;
		var $q372 = ($q359 + 1) | 0;
		var $q373 = $q369;
		var $q375 = { depth: $q372, rest: $q373, value: $q371 };
		var $q374 = function (record) {
			return { $: 'Emit', depth: record.depth, rest: record.rest, value: record.value };
		}($q375);
		var $q376 = { rest: $q374, text: $q370 };
		var $q377 = function (record) {
			return { $: 'Write', rest: record.rest, text: record.text };
		}($q376);
		var $q378 = (index + -1) | 0;
		var $temp$$q359 = $q359,
		$temp$$q360 = $q360,
		$temp$acc = $q377,
		$temp$array = array,
		$temp$index = $q378;
		$q359 = $temp$$q359;
		$q360 = $temp$$q360;
		acc = $temp$acc;
		array = $temp$array;
		index = $temp$index;
		continue $t0$0;
	}
};
var $core$$Json$Value$foldrHelp$q358 = F5($core$$Json$Value$foldrHelp$q358$);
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
var $core$$Json$Value$foldrHelp$q383$ = function($q384, $q385, $q386, acc, array, index) {
	$t0$0:
	while (true) {
		var $m0 = index < 0;
		if ($m0) {
			return acc;
		} else {
		}
		var $q394 = _Arr_get(array, index);
		var $q395 = acc;
		var $q396 = $core$$Json$Value$escapeString$($q394.key, ',' + $q386) + $q384;
		var $q397 = $q394.value;
		var $q398 = ($q385 + 1) | 0;
		var $q399 = $q395;
		var $q401 = { depth: $q398, rest: $q399, value: $q397 };
		var $q400 = function (record) {
			return { $: 'Emit', depth: record.depth, rest: record.rest, value: record.value };
		}($q401);
		var $q402 = { rest: $q400, text: $q396 };
		var $q403 = function (record) {
			return { $: 'Write', rest: record.rest, text: record.text };
		}($q402);
		var $q404 = (index + -1) | 0;
		var $temp$$q384 = $q384,
		$temp$$q385 = $q385,
		$temp$$q386 = $q386,
		$temp$acc = $q403,
		$temp$array = array,
		$temp$index = $q404;
		$q384 = $temp$$q384;
		$q385 = $temp$$q385;
		$q386 = $temp$$q386;
		acc = $temp$acc;
		array = $temp$array;
		index = $temp$index;
		continue $t0$0;
	}
};
var $core$$Json$Value$foldrHelp$q383 = F6($core$$Json$Value$foldrHelp$q383$);
var $core$$Json$Value$hexDigit = function(c) {
	$m5$9: {
		var $m0 = $core$$Basics$ge$sf0447c9e$(c, 48);
		if ($m0) {
			var $m5 = $core$$Basics$le$sc4afa1f7$(c, 57);
			break $m5$9;
		} else {
		}
		var $m5 = false;
		break $m5$9;
	}
	if ($m5) {
		return (c - 48) | 0;
	} else {
	}
	$m4$9: {
		var $m1 = $core$$Basics$ge$sf0447c9e$(c, 97);
		if ($m1) {
			var $m4 = $core$$Basics$le$sc4afa1f7$(c, 102);
			break $m4$9;
		} else {
		}
		var $m4 = false;
		break $m4$9;
	}
	if ($m4) {
		return (c - 87) | 0;
	} else {
	}
	$m3$9: {
		var $m2 = $core$$Basics$ge$sf0447c9e$(c, 65);
		if ($m2) {
			var $m3 = $core$$Basics$le$sc4afa1f7$(c, 70);
			break $m3$9;
		} else {
		}
		var $m3 = false;
		break $m3$9;
	}
	if ($m3) {
		return (c - 55) | 0;
	} else {
	}
	return -1;
};
var $core$$Json$Value$hex4$ = function(s, end, i) {
	var $n0 = (i + 4) | 0;
	var $m4 = end < $n0;
	if ($m4) {
		return -1;
	} else {
	}
	var a = $core$$Json$Value$hexDigit($core$$Json$Value$codeAt$(s, i));
	var b = $core$$Json$Value$hexDigit($core$$Json$Value$codeAt$(s, (i + 1) | 0));
	var c = $core$$Json$Value$hexDigit($core$$Json$Value$codeAt$(s, (i + 2) | 0));
	var d = $core$$Json$Value$hexDigit($core$$Json$Value$codeAt$(s, (i + 3) | 0));
	$m3$9: {
		var $m2 = a < 0;
		if ($m2) {
			var $m3 = true;
			break $m3$9;
		} else {
		}
		var $m1 = b < 0;
		if ($m1) {
			var $m3 = true;
			break $m3$9;
		} else {
		}
		var $m0 = c < 0;
		if ($m0) {
			var $m3 = true;
			break $m3$9;
		} else {
		}
		var $m3 = d < 0;
		break $m3$9;
	}
	if ($m3) {
		return -1;
	} else {
	}
	return (Math.imul((Math.imul((Math.imul(a, 16) + b) | 0, 16) + c) | 0, 16) + d) | 0;
};
var $core$$Json$Value$hex4 = F3($core$$Json$Value$hex4$);
var $core$$Json$Value$hexString$ = function(n, acc) {
	$t0$0:
	while (true) {
		var digit = '0123456789ABCDEF'.slice((n - Math.imul($core$$Basics$$i$Integral$Int$idiv$(n, 16), 16)) | 0, (((n - Math.imul($core$$Basics$$i$Integral$Int$idiv$(n, 16), 16)) | 0) + 1) | 0);
		var $m0 = n < 16;
		if ($m0) {
			return digit + acc;
		} else {
		}
		var $temp$n = $core$$Basics$$i$Integral$Int$idiv$(n, 16),
		$temp$acc = digit + acc;
		n = $temp$n;
		acc = $temp$acc;
		continue $t0$0;
	}
};
var $core$$Json$Value$hexString = F2($core$$Json$Value$hexString$);
var $core$$Json$Value$invisible = function(c) {
	var $m33 = c < 127;
	if ($m33) {
		return c < 32;
	} else {
	}
	var $m32 = c < 8192;
	if ($m32) {
		var $m10 = $core$$Basics$le$sc4afa1f7$(c, 160);
		if ($m10) {
			return true;
		} else {
		}
		var $m9 = c === 173;
		if ($m9) {
			return true;
		} else {
		}
		$m8$9: {
			var $m0 = $core$$Basics$ge$sf0447c9e$(c, 1536);
			if ($m0) {
				var $m8 = $core$$Basics$le$sc4afa1f7$(c, 1541);
				break $m8$9;
			} else {
			}
			var $m8 = false;
			break $m8$9;
		}
		if ($m8) {
			return true;
		} else {
		}
		var $m7 = c === 1564;
		if ($m7) {
			return true;
		} else {
		}
		var $m6 = c === 1757;
		if ($m6) {
			return true;
		} else {
		}
		var $m5 = c === 1807;
		if ($m5) {
			return true;
		} else {
		}
		var $m4 = c === 2192;
		if ($m4) {
			return true;
		} else {
		}
		var $m3 = c === 2193;
		if ($m3) {
			return true;
		} else {
		}
		var $m2 = c === 2274;
		if ($m2) {
			return true;
		} else {
		}
		var $m1 = c === 5760;
		if ($m1) {
			return true;
		} else {
		}
		return c === 6158;
	} else {
	}
	var $m31 = c < 12289;
	if ($m31) {
		var $m17 = $core$$Basics$le$sc4afa1f7$(c, 8207);
		if ($m17) {
			return true;
		} else {
		}
		$m16$9: {
			var $m11 = $core$$Basics$ge$sf0447c9e$(c, 8232);
			if ($m11) {
				var $m16 = $core$$Basics$le$sc4afa1f7$(c, 8239);
				break $m16$9;
			} else {
			}
			var $m16 = false;
			break $m16$9;
		}
		if ($m16) {
			return true;
		} else {
		}
		$m15$9: {
			var $m12 = $core$$Basics$ge$sf0447c9e$(c, 8287);
			if ($m12) {
				var $m15 = $core$$Basics$le$sc4afa1f7$(c, 8292);
				break $m15$9;
			} else {
			}
			var $m15 = false;
			break $m15$9;
		}
		if ($m15) {
			return true;
		} else {
		}
		$m14$9: {
			var $m13 = $core$$Basics$ge$sf0447c9e$(c, 8294);
			if ($m13) {
				var $m14 = $core$$Basics$le$sc4afa1f7$(c, 8303);
				break $m14$9;
			} else {
			}
			var $m14 = false;
			break $m14$9;
		}
		if ($m14) {
			return true;
		} else {
		}
		return c === 12288;
	} else {
	}
	var $m30 = c === 65279;
	if ($m30) {
		return true;
	} else {
	}
	$m29$9: {
		var $m18 = $core$$Basics$ge$sf0447c9e$(c, 65529);
		if ($m18) {
			var $m29 = $core$$Basics$le$sc4afa1f7$(c, 65531);
			break $m29$9;
		} else {
		}
		var $m29 = false;
		break $m29$9;
	}
	if ($m29) {
		return true;
	} else {
	}
	var $m28 = c === 69821;
	if ($m28) {
		return true;
	} else {
	}
	var $m27 = c === 69837;
	if ($m27) {
		return true;
	} else {
	}
	$m26$9: {
		var $m19 = $core$$Basics$ge$sf0447c9e$(c, 78896);
		if ($m19) {
			var $m26 = $core$$Basics$le$sc4afa1f7$(c, 78911);
			break $m26$9;
		} else {
		}
		var $m26 = false;
		break $m26$9;
	}
	if ($m26) {
		return true;
	} else {
	}
	$m25$9: {
		var $m20 = $core$$Basics$ge$sf0447c9e$(c, 113824);
		if ($m20) {
			var $m25 = $core$$Basics$le$sc4afa1f7$(c, 113827);
			break $m25$9;
		} else {
		}
		var $m25 = false;
		break $m25$9;
	}
	if ($m25) {
		return true;
	} else {
	}
	$m24$9: {
		var $m21 = $core$$Basics$ge$sf0447c9e$(c, 119155);
		if ($m21) {
			var $m24 = $core$$Basics$le$sc4afa1f7$(c, 119162);
			break $m24$9;
		} else {
		}
		var $m24 = false;
		break $m24$9;
	}
	if ($m24) {
		return true;
	} else {
	}
	var $m23 = c === 917505;
	if ($m23) {
		return true;
	} else {
	}
	var $m22 = $core$$Basics$ge$sf0447c9e$(c, 917536);
	if ($m22) {
		return $core$$Basics$le$sc4afa1f7$(c, 917631);
	} else {
	}
	return false;
};
var $core$$Json$Value$keyBit = function(k) {
	var n = k.length;
	var $m0 = n === 0;
	if ($m0) {
		return 1;
	} else {
	}
	return 1 << (((((Math.imul(n, 7) + $core$$Json$Value$codeAt$(k, 0)) | 0) + Math.imul(3, $core$$Json$Value$codeAt$(k, _Str_prev(k, n)))) | 0) & 31);
};
var $core$$Json$Value$noElements = function($0) {
	return $core$$Array$Builder$empty(0);
};
var $core$$Json$Value$noPairs = function($0) {
	return $core$$Array$Builder$empty(0);
};
var $core$$Json$Value$object$ = function(keys, values) {
	return { $: 'Obj', a: $core$$Array$map2$(F2(function(key, value) {
				return { key: key, value: value };
			}), keys, values) };
};
var $core$$Json$Value$object = F2($core$$Json$Value$object$);
_Extern_arity('Json.Value.parseWith', 'src/Ext/Json.js', 'parseWith', 9, $core$$Ext$Json$$.parseWith);
var $core$$Json$Value$parseWith$ = function (p0, p1, p2, p3, p4, p5, p6, p7, p8) {
return $core$$Ext$Json$$.parseWith(p0, function (a0) { return p1(a0); }, function (a0) { return p2(a0); }, function (a0) { return p3(a0); }, function (a0) { return p4(a0); }, function (a0, a1) { return A2(p5, a0, a1); }, function (a0) { return p6(a0); }, p7, p8);
};
var $core$$Json$Value$parseWith = F9($core$$Json$Value$parseWith$);
var $core$$Json$Value$positionHelp$ = function(s, offset, line, lineStart) {
	$t0$0:
	while (true) {
		var lf = _Str_find(s, '\n', lineStart);
		$m1$9: {
			var $m0 = $core$$Basics$ge$sf0447c9e$(lf, 0);
			if ($m0) {
				var $m1 = lf < offset;
				break $m1$9;
			} else {
			}
			var $m1 = false;
			break $m1$9;
		}
		if ($m1) {
			var $temp$s = s,
			$temp$offset = offset,
			$temp$line = (line + 1) | 0,
			$temp$lineStart = (lf + 1) | 0;
			s = $temp$s;
			offset = $temp$offset;
			line = $temp$line;
			lineStart = $temp$lineStart;
			continue $t0$0;
		} else {
		}
		var $fline = line;
		var $fcolumn = (((_Str_offsetToIndex(s, offset) - _Str_offsetToIndex(s, lineStart)) | 0) + 1) | 0;
		return { column: $fcolumn, line: $fline };
	}
};
var $core$$Json$Value$positionHelp = F4($core$$Json$Value$positionHelp$);
var $core$$Json$Value$position$ = function(s, offset) {
	return $core$$Json$Value$positionHelp$(s, offset, 1, 0);
};
var $core$$Json$Value$position = F2($core$$Json$Value$position$);
var $core$$Json$Value$repeatsKey = function(keys) {
	return $core$$Basics$notEqual$s40dfedd0$($core$$Dict$count($core$$Json$Value$foldlHelp$q409$($core$$Dict$RBEmpty_gren_builtin, keys, 0, _Arr_len(keys))), _Arr_len(keys));
};
var $core$$Json$Value$scanNumber$ = function(s, end, i) {
	afterSign$9: {
		var $m0 = $core$$Json$Value$codeAt$(s, i) === 45;
		if ($m0) {
			var afterSign = (i + 1) | 0;
			break afterSign$9;
		} else {
		}
		var afterSign = i;
		break afterSign$9;
	}
	afterInt$9: {
		$m2$9: {
			var $m1 = afterSign < end;
			if ($m1) {
				var $m2 = $core$$Json$Value$codeAt$(s, afterSign) === 48;
				break $m2$9;
			} else {
			}
			var $m2 = false;
			break $m2$9;
		}
		if ($m2) {
			var afterInt = (afterSign + 1) | 0;
			break afterInt$9;
		} else {
		}
		var afterInt = $core$$Json$Value$digits$(s, end, afterSign);
		break afterInt$9;
	}
	var $m13 = afterInt === afterSign;
	if ($m13) {
		return -1;
	} else {
	}
	afterFrac$9: {
		$m4$9: {
			var $m3 = afterInt < end;
			if ($m3) {
				var $m4 = $core$$Json$Value$codeAt$(s, afterInt) === 46;
				break $m4$9;
			} else {
			}
			var $m4 = false;
			break $m4$9;
		}
		if ($m4) {
			var afterFrac = $core$$Json$Value$digits$(s, end, (afterInt + 1) | 0);
			break afterFrac$9;
		} else {
		}
		var afterFrac = afterInt;
		break afterFrac$9;
	}
	var $m12 = afterFrac === ((afterInt + 1) | 0);
	if ($m12) {
		return -1;
	} else {
	}
	$m11$9: {
		var $m6 = afterFrac < end;
		if ($m6) {
			var $m5 = $core$$Json$Value$codeAt$(s, afterFrac) === 101;
			if ($m5) {
				var $m11 = true;
				break $m11$9;
			} else {
			}
			var $m11 = $core$$Json$Value$codeAt$(s, afterFrac) === 69;
			break $m11$9;
		} else {
		}
		var $m11 = false;
		break $m11$9;
	}
	if ($m11) {
		j$9: {
			$m9$9: {
				var $m8 = ((afterFrac + 1) | 0) < end;
				if ($m8) {
					var $m7 = $core$$Json$Value$codeAt$(s, (afterFrac + 1) | 0) === 43;
					if ($m7) {
						var $m9 = true;
						break $m9$9;
					} else {
					}
					var $m9 = $core$$Json$Value$codeAt$(s, (afterFrac + 1) | 0) === 45;
					break $m9$9;
				} else {
				}
				var $m9 = false;
				break $m9$9;
			}
			if ($m9) {
				var j = (afterFrac + 2) | 0;
				break j$9;
			} else {
			}
			var j = (afterFrac + 1) | 0;
			break j$9;
		}
		var k = $core$$Json$Value$digits$(s, end, j);
		var $m10 = k === j;
		if ($m10) {
			return -1;
		} else {
		}
		return k;
	} else {
	}
	return afterFrac;
};
var $core$$Json$Value$scanNumber = F3($core$$Json$Value$scanNumber$);
var $core$$Json$Value$seenBefore$ = function(pairs, key, i, j) {
	$t0$0:
	while (true) {
		var $m4 = $core$$Basics$ge$sf0447c9e$(i, j);
		if ($m4) {
			return false;
		} else {
		}
		var $n0 = _Arr_len(pairs);
		$n1$9: {
			var $m0 = i < 0;
			if ($m0) {
				var $n1 = ($n0 + i) | 0;
				break $n1$9;
			} else {
			}
			var $n1 = i;
			break $n1$9;
		}
		$m3$9: {
			var $m1 = $n1 < 0;
			if ($m1) {
				var $m3 = true;
				break $m3$9;
			} else {
			}
			var $m3 = !($n1 < $n0);
			break $m3$9;
		}
		if ($m3) {
			return false;
		} else {
		}
		var $n2 = _Arr_get(pairs, $n1);
		var $m2 = $n2.key === key;
		if ($m2) {
			return true;
		} else {
		}
		var $temp$pairs = pairs,
		$temp$key = key,
		$temp$i = (i + 1) | 0,
		$temp$j = j;
		pairs = $temp$pairs;
		key = $temp$key;
		i = $temp$i;
		j = $temp$j;
		continue $t0$0;
	}
};
var $core$$Json$Value$seenBefore = F4($core$$Json$Value$seenBefore$);
var $core$$Json$Value$hasDuplicate$ = function(pairs, count, j) {
	$t0$0:
	while (true) {
		var $m4 = $core$$Basics$ge$sf0447c9e$(j, count);
		if ($m4) {
			return false;
		} else {
		}
		var $n0 = _Arr_len(pairs);
		$n1$9: {
			var $m0 = j < 0;
			if ($m0) {
				var $n1 = ($n0 + j) | 0;
				break $n1$9;
			} else {
			}
			var $n1 = j;
			break $n1$9;
		}
		$m3$9: {
			var $m1 = $n1 < 0;
			if ($m1) {
				var $m3 = true;
				break $m3$9;
			} else {
			}
			var $m3 = !($n1 < $n0);
			break $m3$9;
		}
		if ($m3) {
			return false;
		} else {
		}
		var $n2 = _Arr_get(pairs, $n1);
		var $m2 = $core$$Json$Value$seenBefore$(pairs, $n2.key, 0, j);
		if ($m2) {
			return true;
		} else {
		}
		var $temp$pairs = pairs,
		$temp$count = count,
		$temp$j = (j + 1) | 0;
		pairs = $temp$pairs;
		count = $temp$count;
		j = $temp$j;
		continue $t0$0;
	}
};
var $core$$Json$Value$hasDuplicate = F3($core$$Json$Value$hasDuplicate$);
_Extern_arity('Json.Value.shortestDigits', 'src/Ext/String.js', 'shortestDigits', 1, $core$$Ext$String$$.shortestDigits);
var $core$$Json$Value$shortestDigits = function (p0) {
return _Extern_String('Json.Value.shortestDigits', $core$$Ext$String$$.shortestDigits(p0));
};
var $core$$Json$Value$skipWs$ = function(s, end, i) {
	$t0$0:
	while (true) {
		var $m4 = i < end;
		if ($m4) {
			var c = $core$$Json$Value$codeAt$(s, i);
			$m3$9: {
				var $m2 = c === 32;
				if ($m2) {
					var $m3 = true;
					break $m3$9;
				} else {
				}
				var $m1 = c === 10;
				if ($m1) {
					var $m3 = true;
					break $m3$9;
				} else {
				}
				var $m0 = c === 13;
				if ($m0) {
					var $m3 = true;
					break $m3$9;
				} else {
				}
				var $m3 = c === 9;
				break $m3$9;
			}
			if ($m3) {
				var $temp$s = s,
				$temp$end = end,
				$temp$i = (i + 1) | 0;
				s = $temp$s;
				end = $temp$end;
				i = $temp$i;
				continue $t0$0;
			} else {
			}
			return i;
		} else {
		}
		return i;
	}
};
var $core$$Json$Value$skipWs = F3($core$$Json$Value$skipWs$);
var $core$$Json$Value$stringEnd$ = function(s, end, i) {
	$t0$0:
	while (true) {
		var $m3 = $core$$Basics$ge$sf0447c9e$(i, end);
		if ($m3) {
			return -1;
		} else {
		}
		var c = $core$$Json$Value$codeAt$(s, i);
		var $m2 = c === 34;
		if ($m2) {
			return i;
		} else {
		}
		var $m1 = c === 92;
		if ($m1) {
			return (-2 - i) | 0;
		} else {
		}
		var $m0 = c < 32;
		if ($m0) {
			return -1;
		} else {
		}
		var $temp$s = s,
		$temp$end = end,
		$temp$i = _Str_next(s, i);
		s = $temp$s;
		end = $temp$end;
		i = $temp$i;
		continue $t0$0;
	}
};
var $core$$Json$Value$stringEnd = F3($core$$Json$Value$stringEnd$);
var $core$$Json$Value$unescapeWith$ = function($0, notFound, $2, $3, $4, $5) {
	return notFound;
};
var $core$$Json$Value$unescapeWith = F6($core$$Json$Value$unescapeWith$);
var $core$$Json$Value$word$ = function(s, end, i, w) {
	var stop = (i + w.length) | 0;
	var $m0 = $core$$Basics$le$sc4afa1f7$(stop, end);
	if ($m0) {
		return s.slice(i, stop) === w;
	} else {
	}
	return false;
};
var $core$$Json$Value$word = F4($core$$Json$Value$word$);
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
var $core$$Math$ceiling = function(x) {
	return $core$$Math$fromIntegralFloat(Math.ceil(x));
};
var $core$$Math$floor = function(x) {
	return $core$$Math$fromIntegralFloat(Math.floor(x));
};
var $core$$Math$roundFloat = function(x) {
	var down = Math.floor(x);
	var $m0 = $core$$Basics$lt$saf98fe07$(x - down, 0.5);
	if ($m0) {
		return down;
	} else {
	}
	return down + 1.0;
};
var $core$$Math$round = function(x) {
	return $core$$Math$fromIntegralFloat($core$$Math$roundFloat(x));
};
var $core$$Math$truncate = function(x) {
	return $core$$Math$fromIntegralFloat(Math.trunc(x));
};
var $core$$Math$Fdlibm$withHighWord$ = function(hi, x) {
	return _Float_fromWords(hi, _Float_lowWord(x));
};
var $core$$Math$Fdlibm$withHighWord = F2($core$$Math$Fdlibm$withHighWord$);
var $core$$Math$Fdlibm$logNormal$ = function(hx0, x0, k0) {
	var $m7 = $core$$Basics$ge$sf0447c9e$(hx0, 2146435072);
	if ($m7) {
		return x0 + x0;
	} else {
	}
	var hx = hx0 & 1048575;
	var i = ((hx + 614244) | 0) & 1048576;
	var x = $core$$Math$Fdlibm$withHighWord$(hx | (i ^ 1072693248), x0);
	var k = (((k0 + (($core$$Bitwise$$i$Bits$Int$shiftRightBy$(20, hx0) - 1023) | 0)) | 0) + $core$$Bitwise$$i$Bits$Int$shiftRightBy$(20, i)) | 0;
	var f = x - 1.0;
	var dk = k;
	var $m6 = (1048575 & ((2 + hx) | 0)) < 3;
	if ($m6) {
		var $m2 = $core$$Basics$$i$Eq$Float$eq$(f, 0.0);
		if ($m2) {
			var $m0 = k === 0;
			if ($m0) {
				return 0.0;
			} else {
			}
			return (dk * 0.6931471803691238) + (dk * 1.9082149292705877e-10);
		} else {
		}
		var r = (f * f) * (0.5 - (0.3333333333333333 * f));
		var $m1 = k === 0;
		if ($m1) {
			return f - r;
		} else {
		}
		return (dk * 0.6931471803691238) - ((r - (dk * 1.9082149292705877e-10)) - f);
	} else {
	}
	var s = f / (2.0 + f);
	var z = s * s;
	var w = z * z;
	var t1 = w * (0.3999999999940942 + (w * (0.22222198432149784 + (w * 0.15313837699209373))));
	var t2 = z * (0.6666666666666735 + (w * (0.2857142874366239 + (w * (0.1818357216161805 + (w * 0.14798198605116586))))));
	var r = t2 + t1;
	var ij = ((hx - 398458) | 0) | ((440401 - hx) | 0);
	var $m5 = 0 < ij;
	if ($m5) {
		var hfsq = (0.5 * f) * f;
		var $m3 = k === 0;
		if ($m3) {
			return f - (hfsq - (s * (hfsq + r)));
		} else {
		}
		return (dk * 0.6931471803691238) - ((hfsq - ((s * (hfsq + r)) + (dk * 1.9082149292705877e-10))) - f);
	} else {
	}
	var $m4 = k === 0;
	if ($m4) {
		return f - (s * (f - r));
	} else {
	}
	return (dk * 0.6931471803691238) - (((s * (f - r)) - (dk * 1.9082149292705877e-10)) - f);
};
var $core$$Math$Fdlibm$logNormal = F3($core$$Math$Fdlibm$logNormal$);
var $core$$Math$Fdlibm$log = function(x) {
	var hx = _Float_highWord(x);
	var $m2 = hx < 1048576;
	if ($m2) {
		var $m1 = ((hx & 2147483647) | _Float_lowWord(x)) === 0;
		if ($m1) {
			return (-(1.8014398509481984e16)) / 0.0;
		} else {
		}
		var $m0 = hx < 0;
		if ($m0) {
			return (x - x) / 0.0;
		} else {
		}
		var scaled = x * 1.8014398509481984e16;
		return $core$$Math$Fdlibm$logNormal$(_Float_highWord(scaled), scaled, -54);
	} else {
	}
	return $core$$Math$Fdlibm$logNormal$(hx, x, 0);
};
var $core$$Math$Fdlibm$log10Normal$ = function(hx, x, k0) {
	var $m0 = $core$$Basics$ge$sf0447c9e$(hx, 2146435072);
	if ($m0) {
		return x + x;
	} else {
	}
	var k = (k0 + (($core$$Bitwise$$i$Bits$Int$shiftRightBy$(20, hx) - 1023) | 0)) | 0;
	var i = $core$$Bitwise$$i$Bits$Int$shiftRightZfBy$(31, k);
	var y = (k + i) | 0;
	var z = (y * 3.694239077158931e-13) + (0.4342944819032518 * $core$$Math$Fdlibm$log($core$$Math$Fdlibm$withHighWord$((hx & 1048575) | $core$$Bitwise$$i$Bits$Int$shiftLeftBy$(20, (1023 - i) | 0), x)));
	return z + (y * 0.30102999566361177);
};
var $core$$Math$Fdlibm$log10Normal = F3($core$$Math$Fdlibm$log10Normal$);
var $core$$Math$Fdlibm$log10 = function(x) {
	var hx = _Float_highWord(x);
	var $m2 = hx < 1048576;
	if ($m2) {
		var $m1 = ((hx & 2147483647) | _Float_lowWord(x)) === 0;
		if ($m1) {
			return (-(1.8014398509481984e16)) / 0.0;
		} else {
		}
		var $m0 = hx < 0;
		if ($m0) {
			return (x - x) / 0.0;
		} else {
		}
		var scaled = x * 1.8014398509481984e16;
		return $core$$Math$Fdlibm$log10Normal$(_Float_highWord(scaled), scaled, -54);
	} else {
	}
	return $core$$Math$Fdlibm$log10Normal$(hx, x, 0);
};
var $core$$Math$logBase$ = function(base, number) {
	var $m0 = $core$$Basics$$i$Eq$Float$eq$(base, 10.0);
	if ($m0) {
		return $core$$Math$Fdlibm$log10(number);
	} else {
	}
	return $core$$Math$Fdlibm$log(number) / $core$$Math$Fdlibm$log(base);
};
var $core$$Math$logBase = F2($core$$Math$logBase$);
var $core$$Maybe$map$ = function(f, maybe) {
	if (maybe.$ === 'Just') {
		var value = maybe.a;
		return { $: 'Just', a: f(value) };
	} else {
	}
	return $core$$Maybe$Nothing;
};
var $core$$Maybe$map = F2($core$$Maybe$map$);
var $core$$Maybe$withDefault$ = function(_default, maybe) {
	if (maybe.$ === 'Just') {
		var value = maybe.a;
		return value;
	} else {
	}
	return _default;
};
var $core$$Maybe$withDefault = F2($core$$Maybe$withDefault$);
var $core$$Process$kill = function($0) {
	return _TaskPrim_kill($0);
};
_Extern_arity('Process.sleep', 'src/Ext/Process.js', 'sleep', 3, $core$$Ext$Process$$.sleep);
var $core$$Process$sleep = function (p0) {
return _TaskPrim_binding(function (callback) {
  var settled = false;
  var cancel = $core$$Ext$Process$$.sleep(p0, function (v) { if (settled) _Extern_twice('Process.sleep'); settled = true; callback(_TaskPrim_succeed({})); }, function (v) { if (settled) _Extern_twice('Process.sleep'); settled = true; callback(_TaskPrim_fail(v)); });
  return typeof cancel === 'function' ? cancel : null;
});
};
var $core$$Process$spawn = function($0) {
	return _TaskPrim_spawn($0);
};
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
var $core$$Source$close = function($0) {
	return _SourcePrim_close($0);
};
var $core$$Source$deliverPrim$ = function($0, $1) {
	return _SourcePrim_deliver($0, $1);
};
var $core$$Source$deliverPrim = F2($core$$Source$deliverPrim$);
var $core$$Source$emit$ = function($0, $1) {
	return _SourcePrim_emitTask($0, $1);
};
var $core$$Source$emit = F2($core$$Source$emit$);
var $core$$Source$new = _SourcePrim_new;
var $core$$Source$nextPrim = function($0) {
	return _SourcePrim_next($0);
};
var $core$$String$$i$Ord$String$compare$ = function(a, b) {
	var c = _Str_cmp(a, b);
	var $m1 = c < 0;
	if ($m1) {
		return $core$$Basics$LT;
	} else {
	}
	var $m0 = 0 < c;
	if ($m0) {
		return $core$$Basics$GT;
	} else {
	}
	return $core$$Basics$EQ;
};
var $core$$String$$i$Ord$String$compare = F2($core$$String$$i$Ord$String$compare$);
var $core$$Dict$removeHelp$saa163865$ = function(targetKey, dict) {
	if (dict.$ === 'RBEmpty_gren_builtin') {
		return $core$$Dict$RBEmpty_gren_builtin;
	} else {
	}
	var color = dict.color;
	var key = dict.key;
	var left = dict.left;
	var right = dict.right;
	var value = dict.value;
	var $m8 = $core$$Basics$lt$s23208b8b$(targetKey, key);
	if ($m8) {
		$j4:
		while (true) {
			if (left.$ === 'RBNode_gren_builtin') {
				var $m5 = { color: left.color, key: left.key, left: left.left, right: left.right, value: left.value };
				var $m6 = $m5.color;
				var $m7 = $m5.left;
				if ($m6.$ === 'Black') {
					var lLeft = left.left;
					$j1:
					while (true) {
						if (lLeft.$ === 'RBNode_gren_builtin') {
							var $m2 = { color: lLeft.color, key: lLeft.key, left: lLeft.left, right: lLeft.right, value: lLeft.value };
							var $m3 = $m2.color;
							if ($m3.$ === 'Red') {
								return $core$$Dict$node$(color, key, value, $core$$Dict$removeHelp$saa163865$(targetKey, left), right);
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
						return $core$$Dict$balance$(nColor, nKey, nValue, $core$$Dict$removeHelp$saa163865$(targetKey, nLeft), nRight);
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
		return $core$$Dict$node$(color, key, value, $core$$Dict$removeHelp$saa163865$(targetKey, left), right);
	} else {
	}
	return $core$$Dict$removeHelpEQGT$sa37b0960$(targetKey, $core$$Dict$removeHelpPrepEQGT$sc44c937b$(targetKey, dict, color, key, value, left, right));
};
var $core$$Dict$removeHelp$saa163865 = F2($core$$Dict$removeHelp$saa163865$);
var $core$$Dict$removeHelpEQGT$sa37b0960$ = function(targetKey, dict) {
	if (dict.$ === 'RBNode_gren_builtin') {
		var color = dict.color;
		var key = dict.key;
		var left = dict.left;
		var right = dict.right;
		var value = dict.value;
		var $m1 = $core$$String$$i$Ord$String$compare$(targetKey, key);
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
		return $core$$Dict$balance$(color, key, value, left, $core$$Dict$removeHelp$saa163865$(targetKey, right));
	} else {
	}
	return $core$$Dict$RBEmpty_gren_builtin;
};
var $core$$Dict$removeHelpEQGT$sa37b0960 = F2($core$$Dict$removeHelpEQGT$sa37b0960$);
var $core$$Dict$remove$sbcdfcb2b$ = function(key, dict) {
	var $m0 = $core$$Dict$removeHelp$saa163865$(key, dict);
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
var $core$$Dict$remove$sbcdfcb2b = F2($core$$Dict$remove$sbcdfcb2b$);
var $core$$Json$Value$foldlHelp$q345$ = function(acc, array, index, len) {
	$t0$0:
	while (true) {
		var $m1 = index < len;
		if ($m1) {
			var $q349 = _Arr_get(array, index);
			var $q350 = acc;
			$q352$9: {
				var $m0 = $core$$Dict$get$sa649b667$($q349.key, $q350.left);
				if ($m0.$ === 'Just') {
					var $q351 = $m0.a;
					var $q352 = { left: $core$$Dict$remove$sbcdfcb2b$($q349.key, $q350.left), out: function () {
						var $n0 = { key: $q349.key, value: $q351 };
						return _ArrayPrim_trPush($q350.out, $n0);
					}() };
					break $q352$9;
				} else {
				}
				var $q352 = $q350;
				break $q352$9;
			}
			var $q353 = (index + 1) | 0;
			var $temp$acc = $q352,
			$temp$array = array,
			$temp$index = $q353,
			$temp$len = len;
			acc = $temp$acc;
			array = $temp$array;
			index = $temp$index;
			len = $temp$len;
			continue $t0$0;
		} else {
		}
		return acc;
	}
};
var $core$$Json$Value$foldlHelp$q345 = F4($core$$Json$Value$foldlHelp$q345$);
var $core$$Json$Value$dedupe = function(pairs) {
	var last = $core$$Json$Value$foldlHelp$q334$($core$$Dict$RBEmpty_gren_builtin, pairs, 0, _Arr_len(pairs));
	var $m0 = $core$$Dict$count(last) === _Arr_len(pairs);
	if ($m0) {
		return pairs;
	} else {
	}
	return _ArrayPrim_trToArray(function () {
			var $q342 = { left: last, out: _ArrayPrim_trNew($core$$Dict$count(last)) };
			return $core$$Json$Value$foldlHelp$q345$($q342, pairs, 0, _Arr_len(pairs));
		}().out);
};
var $core$$Json$Value$members = function(pairs) {
	var count = _Arr_len(pairs);
	var $m3 = count < 2;
	if ($m3) {
		return pairs;
	} else {
	}
	var $m2 = $core$$Basics$le$sc4afa1f7$(count, 8);
	if ($m2) {
		var $m0 = $core$$Json$Value$hasDuplicate$(pairs, count, 1);
		if ($m0) {
			return $core$$Json$Value$dedupe(pairs);
		} else {
		}
		return pairs;
	} else {
	}
	var $m1 = $core$$Json$Value$repeatsKey($core$$Array$map$(function($r) {
				return $r.key;
			}, pairs));
	if ($m1) {
		return $core$$Json$Value$dedupe(pairs);
	} else {
	}
	return pairs;
};
var $core$$Json$Encode$object = function(pairs) {
	return { $: 'Obj', a: $core$$Json$Value$members(pairs) };
};
var $core$$String$closeGrapheme$ = function(fn, acc) {
	var $m0 = acc.current === '';
	if ($m0) {
		return acc.value;
	} else {
	}
	return A2(fn, acc.current, acc.value);
};
var $core$$String$closeGrapheme = F2($core$$String$closeGrapheme$);
var $core$$String$closeWord = function(acc) {
	var $m0 = acc.current === '';
	if ($m0) {
		return acc.done;
	} else {
	}
	return _ArrayPrim_trPush(acc.done, acc.current);
};
var $core$$String$contains$ = function(sub, string) {
	return $core$$Basics$ge$sf0447c9e$(_Str_find(string, sub, 0), 0);
};
var $core$$String$contains = F2($core$$String$contains$);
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
var $core$$String$firstIndexOf$ = function(sub, string) {
	var found = _Str_find(string, sub, 0);
	var $m0 = found < 0;
	if ($m0) {
		return $core$$Maybe$Nothing;
	} else {
	}
	return { $: 'Just', a: _Str_offsetToIndex(string, found) };
};
var $core$$String$firstIndexOf = F2($core$$String$firstIndexOf$);
var $core$$String$indicesHelp$ = function(sub, subEnd, string, $3, lastIndex, $5, acc) {
	$t0$0:
	while (true) {
		var from = $3.a;
		var lastOffset = $5.a;
		var found = _Str_find(string, sub, from);
		var $m0 = found < 0;
		if ($m0) {
			return _ArrayPrim_trToArray(acc);
		} else {
		}
		var index = (lastIndex + _Str_length(string.slice(lastOffset, found))) | 0;
		var $temp$sub = sub,
		$temp$subEnd = subEnd,
		$temp$string = string,
		$temp$$3 = { $: 'Offset', a: (found + subEnd) | 0 },
		$temp$lastIndex = index,
		$temp$$5 = { $: 'Offset', a: found },
		$temp$acc = _ArrayPrim_trPush(acc, index);
		sub = $temp$sub;
		subEnd = $temp$subEnd;
		string = $temp$string;
		$3 = $temp$$3;
		lastIndex = $temp$lastIndex;
		$5 = $temp$$5;
		acc = $temp$acc;
		continue $t0$0;
	}
};
var $core$$String$indicesHelp = F7($core$$String$indicesHelp$);
var $core$$String$indices$ = function(sub, string) {
	var subEnd = sub.length;
	var $m0 = subEnd < 1;
	if ($m0) {
		return [  ];
	} else {
	}
	return $core$$String$indicesHelp$(sub, subEnd, string, { $: 'Offset', a: 0 }, 0, { $: 'Offset', a: 0 }, $core$$Array$Builder$empty(0));
};
var $core$$String$indices = F2($core$$String$indices$);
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
var $core$$Inspect$$i$Inspect$Int16$inspect = function(n) {
	return $core$$Inspect$annotated$('Int16', $core$$String$fromInt(n));
};
var $core$$Inspect$$i$Inspect$Int8$inspect = function(n) {
	return $core$$Inspect$annotated$('Int8', $core$$String$fromInt(n));
};
var $core$$Inspect$$i$Inspect$UInt16$inspect = function(n) {
	return $core$$Inspect$annotated$('UInt16', $core$$String$fromInt(n));
};
var $core$$Inspect$$i$Inspect$UInt8$inspect = function(n) {
	return $core$$Inspect$annotated$('UInt8', $core$$String$fromInt(n));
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
var $core$$Inspect$$i$Inspect$Array$inspect$s3725294c = function(xs) {
	var $m0 = $core$$Array$isEmpty(xs);
	if ($m0) {
		return '[]';
	} else {
	}
	return $core$$Inspect$brackets$(function($n2) {
			return $core$$Inspect$$i$Inspect$Bool$inspect($n2);
		}, xs);
};
var $core$$Inspect$$i$Inspect$Array$inspect$s481937b7 = function(xs) {
	var $m0 = $core$$Array$isEmpty(xs);
	if ($m0) {
		return '[]';
	} else {
	}
	return $core$$Inspect$brackets$(function($n2) {
			return $core$$Inspect$$i$Inspect$Int$inspect($n2);
		}, xs);
};
var $core$$Inspect$ctor$ = function(name, args) {
	var $m0 = _Arr_len(args) === 0;
	if ($m0) {
		return name;
	} else {
	}
	return name + ' ' + $core$$String$join$(' ', args);
};
var $core$$Inspect$ctor = F2($core$$Inspect$ctor$);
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
var $core$$String$lastIndexOf$ = function(sub, string) {
	var found = _Str_findLast(string, sub, string.length);
	var $m0 = found < 0;
	if ($m0) {
		return $core$$Maybe$Nothing;
	} else {
	}
	return { $: 'Just', a: _Str_offsetToIndex(string, found) };
};
var $core$$String$lastIndexOf = F2($core$$String$lastIndexOf$);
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
var $core$$String$orZero = function(digits) {
	var $m0 = digits === '';
	if ($m0) {
		return '0';
	} else {
	}
	return digits;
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
var $core$$Inspect$$i$Inspect$Maybe$inspect$s03bcabf3 = function(m) {
	if (m.$ === 'Just') {
		var value = m.a;
		return $core$$Inspect$ctor$('Just', [ $core$$Inspect$arg($core$$Inspect$$i$Inspect$Int64$inspect(value)) ]);
	} else {
	}
	return 'Nothing';
};
var $core$$Inspect$$i$Inspect$Maybe$inspect$s2073d3e4 = function(m) {
	if (m.$ === 'Just') {
		var value = m.a;
		return $core$$Inspect$ctor$('Just', [ $core$$Inspect$arg($core$$Inspect$record([ { name: 'index', value: $core$$Inspect$$i$Inspect$Int$inspect(value.index) }, { name: 'value', value: $core$$Inspect$$i$Inspect$Int$inspect(value.value) } ])) ]);
	} else {
	}
	return 'Nothing';
};
var $core$$Inspect$$i$Inspect$Maybe$inspect$s33f1f5f1 = function(m) {
	if (m.$ === 'Just') {
		var value = m.a;
		return $core$$Inspect$ctor$('Just', [ $core$$Inspect$arg($core$$Inspect$$i$Inspect$Array$inspect$s481937b7(value)) ]);
	} else {
	}
	return 'Nothing';
};
var $core$$Inspect$$i$Inspect$Maybe$inspect$s74b18397 = function(m) {
	if (m.$ === 'Just') {
		var value = m.a;
		return $core$$Inspect$ctor$('Just', [ $core$$Inspect$arg($core$$Inspect$$i$Inspect$Int$inspect(value)) ]);
	} else {
	}
	return 'Nothing';
};
var $core$$Inspect$$i$Inspect$Maybe$inspect$sba3378f1 = function(m) {
	if (m.$ === 'Just') {
		var value = m.a;
		return $core$$Inspect$ctor$('Just', [ $core$$Inspect$arg($core$$Inspect$$i$Inspect$UInt8$inspect(value)) ]);
	} else {
	}
	return 'Nothing';
};
var $core$$String$popLast = function(string) {
	var end = string.length;
	var $m0 = end === 0;
	if ($m0) {
		return $core$$Maybe$Nothing;
	} else {
	}
	var lastStart = _Str_prev(string, end);
	return { $: 'Just', a: { last: string.codePointAt(lastStart), rest: string.slice(0, lastStart) } };
};
var $core$$String$primFromCodepoints = function($0) {
	return _Str_fromCodepoints($0);
};
var $core$$String$fromArray = $core$$String$primFromCodepoints;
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
var $core$$Json$Value$codepoint = function(cp) {
	var $m0 = $core$$Char$fromCode(cp);
	if ($m0.$ === 'Just') {
		var ch = $m0.a;
		return $core$$String$fromChar(ch);
	} else {
	}
	return '�';
};
var $core$$String$pushLast$ = function(_char, string) {
	return string + _Str_fromCodepoints([ _char ]);
};
var $core$$String$pushLast = F2($core$$String$pushLast$);
var $core$$String$keepIf$ = function(isGood, str) {
	return _Str_foldl(str, '', F2(function(_char, acc) {
				var $m0 = isGood(_char);
				if ($m0) {
					return $core$$String$pushLast$(_char, acc);
				} else {
				}
				return acc;
			}));
};
var $core$$String$keepIf = F2($core$$String$keepIf$);
var $core$$String$map$ = function(fn, str) {
	return _Str_foldl(str, '', F2(function(_char, acc) {
				return $core$$String$pushLast$(fn(_char), acc);
			}));
};
var $core$$String$map = F2($core$$String$map$);
var $core$$String$mapCase$ = function(delta, expansion, c, acc) {
	var distance = delta(c);
	var $m2 = $core$$Basics$notEqual$s40dfedd0$(distance, 0);
	if ($m2) {
		var $m0 = $core$$Char$fromCode((c + distance) | 0);
		if ($m0.$ === 'Just') {
			var mapped = $m0.a;
			return $core$$String$pushLast$(mapped, acc);
		} else {
		}
		return $core$$String$pushLast$(c, acc);
	} else {
	}
	var $m1 = expansion(c);
	if ($m1.$ === 'Just') {
		var chars = $m1.a;
		return acc + $core$$String$fromArray(chars);
	} else {
	}
	return $core$$String$pushLast$(c, acc);
};
var $core$$String$mapCase = F4($core$$String$mapCase$);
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
var $app$$Case$spans = [ function () {
	var $n0 = $core$$Bytes$fromString('2026-11-09');
	return _BytesPrim_spanWithin($n0, 48, 57, 0, 10);
}(), function () {
	var $n1 = $core$$Bytes$fromString($core$$String$repeat$(40, 'a') + '1');
	return _BytesPrim_spanWithin($n1, 97, 122, 0, 100);
}(), function () {
	var $n2 = $core$$Bytes$fromString('héé!');
	return _BytesPrim_spanWithin($n2, 128, 255, 1, 99);
}(), function () {
	var $n3 = $core$$Bytes$fromString('123');
	return _BytesPrim_spanWithin($n3, 48, 57, -5, -3);
}(), function () {
	var $n4 = $core$$Bytes$fromString('123');
	return _BytesPrim_spanWithin($n4, 48, 57, -5, 2);
}(), function () {
	var $n5 = $core$$Bytes$fromString('123');
	return _BytesPrim_spanWithin($n5, 57, 48, 0, 3);
}(), function () {
	var $n6 = $core$$Bytes$fromString($core$$String$repeat$(33, '0') + 'x');
	return _BytesPrim_spanWithin($n6, 48, 48, 0, 100);
}() ];
var $core$$Json$Value$hexWidth$ = function(width, n) {
	var text = $core$$Json$Value$hexString$(n, '');
	return $core$$String$repeat$((width - text.length) | 0, '0') + text;
};
var $core$$Json$Value$hexWidth = F2($core$$Json$Value$hexWidth$);
var $core$$Json$Value$describeChar = function(c) {
	var $m0 = $core$$Json$Value$invisible(c);
	if ($m0) {
		return 'U+' + $core$$Json$Value$hexWidth$(4, c);
	} else {
	}
	return '\'' + $core$$Json$Value$codepoint(c) + '\'';
};
var $core$$Json$Value$describe$ = function(s, end, i) {
	var $m0 = $core$$Basics$ge$sf0447c9e$(i, end);
	if ($m0) {
		return 'the end of the input';
	} else {
	}
	return $core$$Json$Value$describeChar($core$$Json$Value$codeAt$(s, i));
};
var $core$$Json$Value$describe = F3($core$$Json$Value$describe$);
var $core$$Json$Value$lineBreak$ = function(gap, depth) {
	var $m0 = gap.length === 0;
	if ($m0) {
		return '';
	} else {
	}
	return '\n' + $core$$String$repeat$(depth, gap);
};
var $core$$Json$Value$lineBreak = F2($core$$Json$Value$lineBreak$);
var $core$$Json$Value$numberProblem$ = function(s, end, i) {
	afterSign$9: {
		var $m0 = $core$$Json$Value$codeAt$(s, i) === 45;
		if ($m0) {
			var afterSign = (i + 1) | 0;
			break afterSign$9;
		} else {
		}
		var afterSign = i;
		break afterSign$9;
	}
	afterInt$9: {
		$m2$9: {
			var $m1 = afterSign < end;
			if ($m1) {
				var $m2 = $core$$Json$Value$codeAt$(s, afterSign) === 48;
				break $m2$9;
			} else {
			}
			var $m2 = false;
			break $m2$9;
		}
		if ($m2) {
			var afterInt = (afterSign + 1) | 0;
			break afterInt$9;
		} else {
		}
		var afterInt = $core$$Json$Value$digits$(s, end, afterSign);
		break afterInt$9;
	}
	var $m9 = afterInt === afterSign;
	if ($m9) {
		return { offset: afterSign, reason: 'Expected a digit after \'-\', but found ' + $core$$Json$Value$describe$(s, end, afterSign) };
	} else {
	}
	afterFrac$9: {
		$m4$9: {
			var $m3 = afterInt < end;
			if ($m3) {
				var $m4 = $core$$Json$Value$codeAt$(s, afterInt) === 46;
				break $m4$9;
			} else {
			}
			var $m4 = false;
			break $m4$9;
		}
		if ($m4) {
			var afterFrac = $core$$Json$Value$digits$(s, end, (afterInt + 1) | 0);
			break afterFrac$9;
		} else {
		}
		var afterFrac = afterInt;
		break afterFrac$9;
	}
	var $m8 = afterFrac === ((afterInt + 1) | 0);
	if ($m8) {
		return { offset: afterFrac, reason: 'Expected a digit after \'.\', but found ' + $core$$Json$Value$describe$(s, end, afterFrac) };
	} else {
	}
	j$9: {
		$m7$9: {
			var $m6 = ((afterFrac + 1) | 0) < end;
			if ($m6) {
				var $m5 = $core$$Json$Value$codeAt$(s, (afterFrac + 1) | 0) === 43;
				if ($m5) {
					var $m7 = true;
					break $m7$9;
				} else {
				}
				var $m7 = $core$$Json$Value$codeAt$(s, (afterFrac + 1) | 0) === 45;
				break $m7$9;
			} else {
			}
			var $m7 = false;
			break $m7$9;
		}
		if ($m7) {
			var j = (afterFrac + 2) | 0;
			break j$9;
		} else {
		}
		var j = (afterFrac + 1) | 0;
		break j$9;
	}
	return { offset: j, reason: 'Expected a digit in the exponent, but found ' + $core$$Json$Value$describe$(s, end, j) };
};
var $core$$Json$Value$numberProblem = F3($core$$Json$Value$numberProblem$);
var $core$$Json$Value$scan$ = function(s, end, acc, start, i) {
	$t0$0:
	while (true) {
		var $m24 = $core$$Basics$ge$sf0447c9e$(i, end);
		if ($m24) {
			return { $: 'ScanFailed', offset: i, reason: 'Unterminated string' };
		} else {
		}
		var c = $core$$Json$Value$codeAt$(s, i);
		var $m23 = c === 34;
		if ($m23) {
			return function (record) {
				return { $: 'Scanned', next: record.next, str: record.str };
			}(function () {
					var $fstr = acc + s.slice(start, i);
					var $fnext = (i + 1) | 0;
					return { next: $fnext, str: $fstr };
				}());
		} else {
		}
		var $m22 = c === 92;
		if ($m22) {
			var $m20 = $core$$Basics$ge$sf0447c9e$((i + 1) | 0, end);
			if ($m20) {
				return { $: 'ScanFailed', offset: (i + 1) | 0, reason: 'Unterminated string' };
			} else {
			}
			var before = acc + s.slice(start, i);
			var e = $core$$Json$Value$codeAt$(s, (i + 1) | 0);
			var $m19 = e === 117;
			if ($m19) {
				var u = $core$$Json$Value$hex4$(s, end, (i + 2) | 0);
				var $m9 = u < 0;
				if ($m9) {
					return { $: 'ScanFailed', offset: i, reason: 'Expected four hexadecimal digits after \\u' };
				} else {
				}
				$m8$9: {
					var $m0 = $core$$Basics$ge$sf0447c9e$(u, 55296);
					if ($m0) {
						var $m8 = $core$$Basics$le$sc4afa1f7$(u, 56319);
						break $m8$9;
					} else {
					}
					var $m8 = false;
					break $m8$9;
				}
				if ($m8) {
					low$9: {
						$m3$9: {
							var $m2 = ((i + 7) | 0) < end;
							if ($m2) {
								var $m1 = $core$$Json$Value$codeAt$(s, (i + 6) | 0) === 92;
								if ($m1) {
									var $m3 = $core$$Json$Value$codeAt$(s, (i + 7) | 0) === 117;
									break $m3$9;
								} else {
								}
								var $m3 = false;
								break $m3$9;
							} else {
							}
							var $m3 = false;
							break $m3$9;
						}
						if ($m3) {
							var low = $core$$Json$Value$hex4$(s, end, (i + 8) | 0);
							break low$9;
						} else {
						}
						var low = -1;
						break low$9;
					}
					$m5$9: {
						var $m4 = $core$$Basics$ge$sf0447c9e$(low, 56320);
						if ($m4) {
							var $m5 = $core$$Basics$le$sc4afa1f7$(low, 57343);
							break $m5$9;
						} else {
						}
						var $m5 = false;
						break $m5$9;
					}
					if ($m5) {
						var $temp$s = s,
						$temp$end = end,
						$temp$acc = before + $core$$Json$Value$codepoint((((65536 + Math.imul((u - 55296) | 0, 1024)) | 0) + ((low - 56320) | 0)) | 0),
						$temp$start = (i + 12) | 0,
						$temp$i = (i + 12) | 0;
						s = $temp$s;
						end = $temp$end;
						acc = $temp$acc;
						start = $temp$start;
						i = $temp$i;
						continue $t0$0;
					} else {
					}
					var $temp$s = s,
					$temp$end = end,
					$temp$acc = before + '�',
					$temp$start = (i + 6) | 0,
					$temp$i = (i + 6) | 0;
					s = $temp$s;
					end = $temp$end;
					acc = $temp$acc;
					start = $temp$start;
					i = $temp$i;
					continue $t0$0;
				} else {
				}
				$m7$9: {
					var $m6 = $core$$Basics$ge$sf0447c9e$(u, 56320);
					if ($m6) {
						var $m7 = $core$$Basics$le$sc4afa1f7$(u, 57343);
						break $m7$9;
					} else {
					}
					var $m7 = false;
					break $m7$9;
				}
				if ($m7) {
					var $temp$s = s,
					$temp$end = end,
					$temp$acc = before + '�',
					$temp$start = (i + 6) | 0,
					$temp$i = (i + 6) | 0;
					s = $temp$s;
					end = $temp$end;
					acc = $temp$acc;
					start = $temp$start;
					i = $temp$i;
					continue $t0$0;
				} else {
				}
				var $temp$s = s,
				$temp$end = end,
				$temp$acc = before + $core$$Json$Value$codepoint(u),
				$temp$start = (i + 6) | 0,
				$temp$i = (i + 6) | 0;
				s = $temp$s;
				end = $temp$end;
				acc = $temp$acc;
				start = $temp$start;
				i = $temp$i;
				continue $t0$0;
			} else {
			}
			piece$9: {
				var $m17 = e === 34;
				if ($m17) {
					var piece = '"';
					break piece$9;
				} else {
				}
				var $m16 = e === 92;
				if ($m16) {
					var piece = '\\';
					break piece$9;
				} else {
				}
				var $m15 = e === 47;
				if ($m15) {
					var piece = '/';
					break piece$9;
				} else {
				}
				var $m14 = e === 110;
				if ($m14) {
					var piece = '\n';
					break piece$9;
				} else {
				}
				var $m13 = e === 116;
				if ($m13) {
					var piece = '\t';
					break piece$9;
				} else {
				}
				var $m12 = e === 114;
				if ($m12) {
					var piece = '\r';
					break piece$9;
				} else {
				}
				var $m11 = e === 98;
				if ($m11) {
					var piece = '\u0008';
					break piece$9;
				} else {
				}
				var $m10 = e === 102;
				if ($m10) {
					var piece = '\u000c';
					break piece$9;
				} else {
				}
				var piece = '';
				break piece$9;
			}
			var $m18 = piece.length === 0;
			if ($m18) {
				return { $: 'ScanFailed', offset: i, reason: 'Unknown escape, a backslash followed by ' + $core$$Json$Value$describeChar(e) };
			} else {
			}
			var $temp$s = s,
			$temp$end = end,
			$temp$acc = before + piece,
			$temp$start = (i + 2) | 0,
			$temp$i = (i + 2) | 0;
			s = $temp$s;
			end = $temp$end;
			acc = $temp$acc;
			start = $temp$start;
			i = $temp$i;
			continue $t0$0;
		} else {
		}
		var $m21 = c < 32;
		if ($m21) {
			return { $: 'ScanFailed', offset: i, reason: 'Unescaped control character ' + $core$$Json$Value$describeChar(c) + ' in a string' };
		} else {
		}
		var $temp$s = s,
		$temp$end = end,
		$temp$acc = acc,
		$temp$start = start,
		$temp$i = _Str_next(s, i);
		s = $temp$s;
		end = $temp$end;
		acc = $temp$acc;
		start = $temp$start;
		i = $temp$i;
		continue $t0$0;
	}
};
var $core$$Json$Value$scan = F5($core$$Json$Value$scan$);
var $core$$Json$Value$readKey$ = function(s, end, i) {
	$m6$9: {
		var $m0 = i < end;
		if ($m0) {
			var $m6 = $core$$Json$Value$codeAt$(s, i) === 34;
			break $m6$9;
		} else {
		}
		var $m6 = false;
		break $m6$9;
	}
	if ($m6) {
		var $m4 = $core$$Json$Value$scan$(s, end, '', (i + 1) | 0, (i + 1) | 0);
		if ($m4.$ === 'Scanned') {
			var next = $m4.next;
			var str = $m4.str;
			var colon = $core$$Json$Value$skipWs$(s, end, next);
			$m3$9: {
				var $m1 = colon < end;
				if ($m1) {
					var $m3 = $core$$Json$Value$codeAt$(s, colon) === 58;
					break $m3$9;
				} else {
				}
				var $m3 = false;
				break $m3$9;
			}
			if ($m3) {
				return function (record) {
					return { $: 'Scanned', next: record.next, str: record.str };
				}(function () {
						var $fstr = str;
						var $fnext = $core$$Json$Value$skipWs$(s, end, (colon + 1) | 0);
						return { next: $fnext, str: $fstr };
					}());
			} else {
			}
			var $m2 = $core$$Basics$ge$sf0447c9e$(colon, end);
			if ($m2) {
				return { $: 'ScanFailed', offset: colon, reason: 'Unexpected end of input in an object' };
			} else {
			}
			return { $: 'ScanFailed', offset: colon, reason: 'Expected \':\' after an object key, but found ' + $core$$Json$Value$describe$(s, end, colon) };
		} else {
		}
		var failed = $m4;
		return failed;
	} else {
	}
	var $m5 = $core$$Basics$ge$sf0447c9e$(i, end);
	if ($m5) {
		return { $: 'ScanFailed', offset: i, reason: 'Unexpected end of input in an object' };
	} else {
	}
	return { $: 'ScanFailed', offset: i, reason: 'Expected a double-quoted object key, but found ' + $core$$Json$Value$describe$(s, end, i) };
};
var $core$$Json$Value$readKey = F3($core$$Json$Value$readKey$);
var $core$$Json$Value$keyProblem$ = function(s, end, k) {
	var $m0 = $core$$Json$Value$readKey$(s, end, k);
	if ($m0.$ === 'ScanFailed') {
		var problem = { offset: $m0.offset, reason: $m0.reason };
		return problem;
	} else {
	}
	return { offset: k, reason: 'Expected \':\' after an object key' };
};
var $core$$Json$Value$keyProblem = F3($core$$Json$Value$keyProblem$);
var $core$$Json$Value$stringProblem$ = function(s, end, open) {
	after$9: {
		var $m0 = open < end;
		if ($m0) {
			var after = _Str_next(s, open);
			break after$9;
		} else {
		}
		var after = (open + 1) | 0;
		break after$9;
	}
	var $m1 = $core$$Json$Value$scan$(s, end, '', after, after);
	if ($m1.$ === 'ScanFailed') {
		var problem = { offset: $m1.offset, reason: $m1.reason };
		return problem;
	} else {
	}
	return { offset: open, reason: 'Unterminated string' };
};
var $core$$Json$Value$stringProblem = F3($core$$Json$Value$stringProblem$);
var $core$$Json$Value$stringAt$ = function(s, end, open, closing) {
	var $m2 = $core$$Basics$ge$sf0447c9e$(closing, 0);
	if ($m2) {
		return function (record) {
			return { $: 'Scanned', next: record.next, str: record.str };
		}(function () {
				var $fstr = s.slice((open + 1) | 0, closing);
				var $fnext = (closing + 1) | 0;
				return { next: $fnext, str: $fstr };
			}());
	} else {
	}
	var $m1 = closing === -1;
	if ($m1) {
		return function (record) {
			return { $: 'ScanFailed', offset: record.offset, reason: record.reason };
		}($core$$Json$Value$stringProblem$(s, end, open));
	} else {
	}
	var backslash = (-2 - closing) | 0;
	var $m0 = $core$$Json$Value$unescapeWith$(F2(function(str, next) {
				return { $: 'Just', a: function (record) {
					return { $: 'Scanned', next: record.next, str: record.str };
				}(function () {
						var $fstr = str;
						var $fnext = next;
						return { next: $fnext, str: $fstr };
					}()) };
			}), $core$$Maybe$Nothing, s, end, (open + 1) | 0, backslash);
	if ($m0.$ === 'Just') {
		var scanned = $m0.a;
		return scanned;
	} else {
	}
	return $core$$Json$Value$scan$(s, end, s.slice((open + 1) | 0, backslash), backslash, backslash);
};
var $core$$Json$Value$stringAt = F4($core$$Json$Value$stringAt$);
var $core$$Json$Value$afterEscapedKey$ = function(s, end, k, closing) {
	var $m0 = $core$$Json$Value$stringAt$(s, end, k, closing);
	if ($m0.$ === 'Scanned') {
		var next = $m0.next;
		return $core$$Json$Value$skipWs$(s, end, next);
	} else {
	}
	return end;
};
var $core$$Json$Value$afterEscapedKey = F4($core$$Json$Value$afterEscapedKey$);
var $core$$Json$Value$escapedKey$ = function(s, end, k, closing) {
	var $m0 = $core$$Json$Value$stringAt$(s, end, k, closing);
	if ($m0.$ === 'Scanned') {
		var str = $m0.str;
		return str;
	} else {
	}
	return '';
};
var $core$$Json$Value$escapedKey = F4($core$$Json$Value$escapedKey$);
var $core$$Json$Value$run$ = function(s, end, i, stack, kind, elements, pairs, key, hashes, clash, have, v) {
	$t0$0:
	while (true) {
		if (have) {
			var j = $core$$Json$Value$skipWs$(s, end, i);
			var $m14 = kind === 1;
			if ($m14) {
				var $m2 = $core$$Basics$ge$sf0447c9e$(j, end);
				if ($m2) {
					return { $: 'Err', a: { offset: j, reason: 'Unexpected end of input in an array' } };
				} else {
				}
				var more = _ArrayPrim_trPush(elements, v);
				var c = $core$$Json$Value$codeAt$(s, j);
				var $m1 = c === 44;
				if ($m1) {
					var $temp$s = s,
					$temp$end = end,
					$temp$i = $core$$Json$Value$skipWs$(s, end, (j + 1) | 0),
					$temp$stack = stack,
					$temp$kind = 1,
					$temp$elements = more,
					$temp$pairs = $core$$Json$Value$noPairs({  }),
					$temp$key = '',
					$temp$hashes = 0,
					$temp$clash = false,
					$temp$have = false,
					$temp$v = $core$$Json$Value$Null;
					s = $temp$s;
					end = $temp$end;
					i = $temp$i;
					stack = $temp$stack;
					kind = $temp$kind;
					elements = $temp$elements;
					pairs = $temp$pairs;
					key = $temp$key;
					hashes = $temp$hashes;
					clash = $temp$clash;
					have = $temp$have;
					v = $temp$v;
					continue $t0$0;
				} else {
				}
				var $m0 = c === 93;
				if ($m0) {
					var done = { $: 'Arr', a: _ArrayPrim_trToArray(more) };
					if (stack.$ === 'Frame') {
						var f = { below: stack.below, clash: stack.clash, elements: stack.elements, hashes: stack.hashes, key: stack.key, kind: stack.kind, pairs: stack.pairs };
						var $temp$s = s,
						$temp$end = end,
						$temp$i = (j + 1) | 0,
						$temp$stack = f.below,
						$temp$kind = f.kind,
						$temp$elements = f.elements,
						$temp$pairs = f.pairs,
						$temp$key = f.key,
						$temp$hashes = f.hashes,
						$temp$clash = f.clash,
						$temp$have = true,
						$temp$v = done;
						s = $temp$s;
						end = $temp$end;
						i = $temp$i;
						stack = $temp$stack;
						kind = $temp$kind;
						elements = $temp$elements;
						pairs = $temp$pairs;
						key = $temp$key;
						hashes = $temp$hashes;
						clash = $temp$clash;
						have = $temp$have;
						v = $temp$v;
						continue $t0$0;
					} else {
					}
					var $temp$s = s,
					$temp$end = end,
					$temp$i = (j + 1) | 0,
					$temp$stack = $core$$Json$Value$Top,
					$temp$kind = 0,
					$temp$elements = $core$$Json$Value$noElements({  }),
					$temp$pairs = $core$$Json$Value$noPairs({  }),
					$temp$key = '',
					$temp$hashes = 0,
					$temp$clash = false,
					$temp$have = true,
					$temp$v = done;
					s = $temp$s;
					end = $temp$end;
					i = $temp$i;
					stack = $temp$stack;
					kind = $temp$kind;
					elements = $temp$elements;
					pairs = $temp$pairs;
					key = $temp$key;
					hashes = $temp$hashes;
					clash = $temp$clash;
					have = $temp$have;
					v = $temp$v;
					continue $t0$0;
				} else {
				}
				return { $: 'Err', a: { offset: j, reason: 'Expected \',\' or \']\' after an array element, but found ' + $core$$Json$Value$describe$(s, end, j) } };
			} else {
			}
			var $m13 = kind === 2;
			if ($m13) {
				var $m11 = $core$$Basics$ge$sf0447c9e$(j, end);
				if ($m11) {
					return { $: 'Err', a: { offset: j, reason: 'Unexpected end of input in an object' } };
				} else {
				}
				var $n0 = { key: key, value: v };
				var more = _ArrayPrim_trPush(pairs, $n0);
				var c = $core$$Json$Value$codeAt$(s, j);
				var $m10 = c === 44;
				if ($m10) {
					var k = $core$$Json$Value$skipWs$(s, end, (j + 1) | 0);
					closing$9: {
						$m4$9: {
							var $m3 = k < end;
							if ($m3) {
								var $m4 = $core$$Json$Value$codeAt$(s, k) === 34;
								break $m4$9;
							} else {
							}
							var $m4 = false;
							break $m4$9;
						}
						if ($m4) {
							var closing = $core$$Json$Value$stringEnd$(s, end, (k + 1) | 0);
							break closing$9;
						} else {
						}
						var closing = -1;
						break closing$9;
					}
					colon$9: {
						var $m5 = $core$$Basics$ge$sf0447c9e$(closing, 0);
						if ($m5) {
							var colon = $core$$Json$Value$skipWs$(s, end, (closing + 1) | 0);
							break colon$9;
						} else {
						}
						var colon = $core$$Json$Value$afterEscapedKey$(s, end, k, closing);
						break colon$9;
					}
					$m8$9: {
						var $m6 = $core$$Basics$ge$sf0447c9e$(colon, end);
						if ($m6) {
							var $m8 = true;
							break $m8$9;
						} else {
						}
						var $m8 = $core$$Basics$notEqual$s40dfedd0$($core$$Json$Value$codeAt$(s, colon), 58);
						break $m8$9;
					}
					if ($m8) {
						return { $: 'Err', a: $core$$Json$Value$keyProblem$(s, end, k) };
					} else {
					}
					newKey$9: {
						var $m7 = $core$$Basics$ge$sf0447c9e$(closing, 0);
						if ($m7) {
							var newKey = s.slice((k + 1) | 0, closing);
							break newKey$9;
						} else {
						}
						var newKey = $core$$Json$Value$escapedKey$(s, end, k, closing);
						break newKey$9;
					}
					var bit = $core$$Json$Value$keyBit(newKey);
					var $temp$s = s,
					$temp$end = end,
					$temp$i = $core$$Json$Value$skipWs$(s, end, (colon + 1) | 0),
					$temp$stack = stack,
					$temp$kind = 2,
					$temp$elements = $core$$Json$Value$noElements({  }),
					$temp$pairs = more,
					$temp$key = newKey,
					$temp$hashes = hashes | bit,
					$temp$clash = clash ? true : $core$$Basics$notEqual$s40dfedd0$(hashes & bit, 0),
					$temp$have = false,
					$temp$v = $core$$Json$Value$Null;
					s = $temp$s;
					end = $temp$end;
					i = $temp$i;
					stack = $temp$stack;
					kind = $temp$kind;
					elements = $temp$elements;
					pairs = $temp$pairs;
					key = $temp$key;
					hashes = $temp$hashes;
					clash = $temp$clash;
					have = $temp$have;
					v = $temp$v;
					continue $t0$0;
				} else {
				}
				var $m9 = c === 125;
				if ($m9) {
					var finished = _ArrayPrim_trToArray(more);
					var done = { $: 'Obj', a: clash ? $core$$Json$Value$members(finished) : finished };
					if (stack.$ === 'Frame') {
						var f = { below: stack.below, clash: stack.clash, elements: stack.elements, hashes: stack.hashes, key: stack.key, kind: stack.kind, pairs: stack.pairs };
						var $temp$s = s,
						$temp$end = end,
						$temp$i = (j + 1) | 0,
						$temp$stack = f.below,
						$temp$kind = f.kind,
						$temp$elements = f.elements,
						$temp$pairs = f.pairs,
						$temp$key = f.key,
						$temp$hashes = f.hashes,
						$temp$clash = f.clash,
						$temp$have = true,
						$temp$v = done;
						s = $temp$s;
						end = $temp$end;
						i = $temp$i;
						stack = $temp$stack;
						kind = $temp$kind;
						elements = $temp$elements;
						pairs = $temp$pairs;
						key = $temp$key;
						hashes = $temp$hashes;
						clash = $temp$clash;
						have = $temp$have;
						v = $temp$v;
						continue $t0$0;
					} else {
					}
					var $temp$s = s,
					$temp$end = end,
					$temp$i = (j + 1) | 0,
					$temp$stack = $core$$Json$Value$Top,
					$temp$kind = 0,
					$temp$elements = $core$$Json$Value$noElements({  }),
					$temp$pairs = $core$$Json$Value$noPairs({  }),
					$temp$key = '',
					$temp$hashes = 0,
					$temp$clash = false,
					$temp$have = true,
					$temp$v = done;
					s = $temp$s;
					end = $temp$end;
					i = $temp$i;
					stack = $temp$stack;
					kind = $temp$kind;
					elements = $temp$elements;
					pairs = $temp$pairs;
					key = $temp$key;
					hashes = $temp$hashes;
					clash = $temp$clash;
					have = $temp$have;
					v = $temp$v;
					continue $t0$0;
				} else {
				}
				return { $: 'Err', a: { offset: j, reason: 'Expected \',\' or \'}\' after an object member, but found ' + $core$$Json$Value$describe$(s, end, j) } };
			} else {
			}
			var $m12 = j === end;
			if ($m12) {
				return { $: 'Ok', a: v };
			} else {
			}
			return { $: 'Err', a: { offset: j, reason: 'Unexpected ' + $core$$Json$Value$describe$(s, end, j) + ' after the JSON value' } };
		} else {
		}
		var $m43 = $core$$Basics$ge$sf0447c9e$(i, end);
		if ($m43) {
			return { $: 'Err', a: { offset: i, reason: 'Unexpected end of input where a value was expected' } };
		} else {
		}
		var c = $core$$Json$Value$codeAt$(s, i);
		var $m42 = c === 34;
		if ($m42) {
			var closing = $core$$Json$Value$stringEnd$(s, end, (i + 1) | 0);
			var $m16 = $core$$Basics$ge$sf0447c9e$(closing, 0);
			if ($m16) {
				var $temp$s = s,
				$temp$end = end,
				$temp$i = (closing + 1) | 0,
				$temp$stack = stack,
				$temp$kind = kind,
				$temp$elements = elements,
				$temp$pairs = pairs,
				$temp$key = key,
				$temp$hashes = hashes,
				$temp$clash = clash,
				$temp$have = true,
				$temp$v = { $: 'Str', a: s.slice((i + 1) | 0, closing) };
				s = $temp$s;
				end = $temp$end;
				i = $temp$i;
				stack = $temp$stack;
				kind = $temp$kind;
				elements = $temp$elements;
				pairs = $temp$pairs;
				key = $temp$key;
				hashes = $temp$hashes;
				clash = $temp$clash;
				have = $temp$have;
				v = $temp$v;
				continue $t0$0;
			} else {
			}
			var $m15 = $core$$Json$Value$stringAt$(s, end, i, closing);
			if ($m15.$ === 'Scanned') {
				var next = $m15.next;
				var str = $m15.str;
				var $temp$s = s,
				$temp$end = end,
				$temp$i = next,
				$temp$stack = stack,
				$temp$kind = kind,
				$temp$elements = elements,
				$temp$pairs = pairs,
				$temp$key = key,
				$temp$hashes = hashes,
				$temp$clash = clash,
				$temp$have = true,
				$temp$v = { $: 'Str', a: str };
				s = $temp$s;
				end = $temp$end;
				i = $temp$i;
				stack = $temp$stack;
				kind = $temp$kind;
				elements = $temp$elements;
				pairs = $temp$pairs;
				key = $temp$key;
				hashes = $temp$hashes;
				clash = $temp$clash;
				have = $temp$have;
				v = $temp$v;
				continue $t0$0;
			} else {
			}
			var problem = { offset: $m15.offset, reason: $m15.reason };
			return { $: 'Err', a: problem };
		} else {
		}
		$m41$9: {
			var $m18 = c === 45;
			if ($m18) {
				var $m41 = true;
				break $m41$9;
			} else {
			}
			var $m17 = $core$$Basics$ge$sf0447c9e$(c, 48);
			if ($m17) {
				var $m41 = $core$$Basics$le$sc4afa1f7$(c, 57);
				break $m41$9;
			} else {
			}
			var $m41 = false;
			break $m41$9;
		}
		if ($m41) {
			var stop = $core$$Json$Value$scanNumber$(s, end, i);
			var $m19 = stop < 0;
			if ($m19) {
				return { $: 'Err', a: $core$$Json$Value$numberProblem$(s, end, i) };
			} else {
			}
			var $temp$s = s,
			$temp$end = end,
			$temp$i = stop,
			$temp$stack = stack,
			$temp$kind = kind,
			$temp$elements = elements,
			$temp$pairs = pairs,
			$temp$key = key,
			$temp$hashes = hashes,
			$temp$clash = clash,
			$temp$have = true,
			$temp$v = { $: 'Number', a: Number(s.slice(i, stop)) };
			s = $temp$s;
			end = $temp$end;
			i = $temp$i;
			stack = $temp$stack;
			kind = $temp$kind;
			elements = $temp$elements;
			pairs = $temp$pairs;
			key = $temp$key;
			hashes = $temp$hashes;
			clash = $temp$clash;
			have = $temp$have;
			v = $temp$v;
			continue $t0$0;
		} else {
		}
		var $m40 = c === 123;
		if ($m40) {
			var k = $core$$Json$Value$skipWs$(s, end, (i + 1) | 0);
			$m27$9: {
				var $m20 = k < end;
				if ($m20) {
					var $m27 = $core$$Json$Value$codeAt$(s, k) === 125;
					break $m27$9;
				} else {
				}
				var $m27 = false;
				break $m27$9;
			}
			if ($m27) {
				var $temp$s = s,
				$temp$end = end,
				$temp$i = (k + 1) | 0,
				$temp$stack = stack,
				$temp$kind = kind,
				$temp$elements = elements,
				$temp$pairs = pairs,
				$temp$key = key,
				$temp$hashes = hashes,
				$temp$clash = clash,
				$temp$have = true,
				$temp$v = { $: 'Obj', a: [  ] };
				s = $temp$s;
				end = $temp$end;
				i = $temp$i;
				stack = $temp$stack;
				kind = $temp$kind;
				elements = $temp$elements;
				pairs = $temp$pairs;
				key = $temp$key;
				hashes = $temp$hashes;
				clash = $temp$clash;
				have = $temp$have;
				v = $temp$v;
				continue $t0$0;
			} else {
			}
			closing$9: {
				$m22$9: {
					var $m21 = k < end;
					if ($m21) {
						var $m22 = $core$$Json$Value$codeAt$(s, k) === 34;
						break $m22$9;
					} else {
					}
					var $m22 = false;
					break $m22$9;
				}
				if ($m22) {
					var closing = $core$$Json$Value$stringEnd$(s, end, (k + 1) | 0);
					break closing$9;
				} else {
				}
				var closing = -1;
				break closing$9;
			}
			colon$9: {
				var $m23 = $core$$Basics$ge$sf0447c9e$(closing, 0);
				if ($m23) {
					var colon = $core$$Json$Value$skipWs$(s, end, (closing + 1) | 0);
					break colon$9;
				} else {
				}
				var colon = $core$$Json$Value$afterEscapedKey$(s, end, k, closing);
				break colon$9;
			}
			$m26$9: {
				var $m24 = $core$$Basics$ge$sf0447c9e$(colon, end);
				if ($m24) {
					var $m26 = true;
					break $m26$9;
				} else {
				}
				var $m26 = $core$$Basics$notEqual$s40dfedd0$($core$$Json$Value$codeAt$(s, colon), 58);
				break $m26$9;
			}
			if ($m26) {
				return { $: 'Err', a: $core$$Json$Value$keyProblem$(s, end, k) };
			} else {
			}
			newKey$9: {
				var $m25 = $core$$Basics$ge$sf0447c9e$(closing, 0);
				if ($m25) {
					var newKey = s.slice((k + 1) | 0, closing);
					break newKey$9;
				} else {
				}
				var newKey = $core$$Json$Value$escapedKey$(s, end, k, closing);
				break newKey$9;
			}
			var outer = function (record) {
				return { $: 'Frame', below: record.below, clash: record.clash, elements: record.elements, hashes: record.hashes, key: record.key, kind: record.kind, pairs: record.pairs };
			}(function () {
					var $fkind = kind;
					var $felements = elements;
					var $fpairs = pairs;
					var $fkey = key;
					var $fhashes = hashes;
					var $fclash = clash;
					var $fbelow = stack;
					return { below: $fbelow, clash: $fclash, elements: $felements, hashes: $fhashes, key: $fkey, kind: $fkind, pairs: $fpairs };
				}());
			var $temp$s = s,
			$temp$end = end,
			$temp$i = $core$$Json$Value$skipWs$(s, end, (colon + 1) | 0),
			$temp$stack = outer,
			$temp$kind = 2,
			$temp$elements = $core$$Json$Value$noElements({  }),
			$temp$pairs = $core$$Array$Builder$empty(0),
			$temp$key = newKey,
			$temp$hashes = $core$$Json$Value$keyBit(newKey),
			$temp$clash = false,
			$temp$have = false,
			$temp$v = $core$$Json$Value$Null;
			s = $temp$s;
			end = $temp$end;
			i = $temp$i;
			stack = $temp$stack;
			kind = $temp$kind;
			elements = $temp$elements;
			pairs = $temp$pairs;
			key = $temp$key;
			hashes = $temp$hashes;
			clash = $temp$clash;
			have = $temp$have;
			v = $temp$v;
			continue $t0$0;
		} else {
		}
		var $m39 = c === 91;
		if ($m39) {
			var k = $core$$Json$Value$skipWs$(s, end, (i + 1) | 0);
			$m29$9: {
				var $m28 = k < end;
				if ($m28) {
					var $m29 = $core$$Json$Value$codeAt$(s, k) === 93;
					break $m29$9;
				} else {
				}
				var $m29 = false;
				break $m29$9;
			}
			if ($m29) {
				var $temp$s = s,
				$temp$end = end,
				$temp$i = (k + 1) | 0,
				$temp$stack = stack,
				$temp$kind = kind,
				$temp$elements = elements,
				$temp$pairs = pairs,
				$temp$key = key,
				$temp$hashes = hashes,
				$temp$clash = clash,
				$temp$have = true,
				$temp$v = { $: 'Arr', a: [  ] };
				s = $temp$s;
				end = $temp$end;
				i = $temp$i;
				stack = $temp$stack;
				kind = $temp$kind;
				elements = $temp$elements;
				pairs = $temp$pairs;
				key = $temp$key;
				hashes = $temp$hashes;
				clash = $temp$clash;
				have = $temp$have;
				v = $temp$v;
				continue $t0$0;
			} else {
			}
			var outer = function (record) {
				return { $: 'Frame', below: record.below, clash: record.clash, elements: record.elements, hashes: record.hashes, key: record.key, kind: record.kind, pairs: record.pairs };
			}(function () {
					var $fkind = kind;
					var $felements = elements;
					var $fpairs = pairs;
					var $fkey = key;
					var $fhashes = hashes;
					var $fclash = clash;
					var $fbelow = stack;
					return { below: $fbelow, clash: $fclash, elements: $felements, hashes: $fhashes, key: $fkey, kind: $fkind, pairs: $fpairs };
				}());
			var $temp$s = s,
			$temp$end = end,
			$temp$i = k,
			$temp$stack = outer,
			$temp$kind = 1,
			$temp$elements = $core$$Array$Builder$empty(0),
			$temp$pairs = $core$$Json$Value$noPairs({  }),
			$temp$key = '',
			$temp$hashes = 0,
			$temp$clash = false,
			$temp$have = false,
			$temp$v = $core$$Json$Value$Null;
			s = $temp$s;
			end = $temp$end;
			i = $temp$i;
			stack = $temp$stack;
			kind = $temp$kind;
			elements = $temp$elements;
			pairs = $temp$pairs;
			key = $temp$key;
			hashes = $temp$hashes;
			clash = $temp$clash;
			have = $temp$have;
			v = $temp$v;
			continue $t0$0;
		} else {
		}
		$m38$9: {
			var $m30 = c === 116;
			if ($m30) {
				var $m38 = $core$$Json$Value$word$(s, end, i, 'true');
				break $m38$9;
			} else {
			}
			var $m38 = false;
			break $m38$9;
		}
		if ($m38) {
			var $temp$s = s,
			$temp$end = end,
			$temp$i = (i + 4) | 0,
			$temp$stack = stack,
			$temp$kind = kind,
			$temp$elements = elements,
			$temp$pairs = pairs,
			$temp$key = key,
			$temp$hashes = hashes,
			$temp$clash = clash,
			$temp$have = true,
			$temp$v = { $: 'Bool', a: true };
			s = $temp$s;
			end = $temp$end;
			i = $temp$i;
			stack = $temp$stack;
			kind = $temp$kind;
			elements = $temp$elements;
			pairs = $temp$pairs;
			key = $temp$key;
			hashes = $temp$hashes;
			clash = $temp$clash;
			have = $temp$have;
			v = $temp$v;
			continue $t0$0;
		} else {
		}
		$m37$9: {
			var $m31 = c === 102;
			if ($m31) {
				var $m37 = $core$$Json$Value$word$(s, end, i, 'false');
				break $m37$9;
			} else {
			}
			var $m37 = false;
			break $m37$9;
		}
		if ($m37) {
			var $temp$s = s,
			$temp$end = end,
			$temp$i = (i + 5) | 0,
			$temp$stack = stack,
			$temp$kind = kind,
			$temp$elements = elements,
			$temp$pairs = pairs,
			$temp$key = key,
			$temp$hashes = hashes,
			$temp$clash = clash,
			$temp$have = true,
			$temp$v = { $: 'Bool', a: false };
			s = $temp$s;
			end = $temp$end;
			i = $temp$i;
			stack = $temp$stack;
			kind = $temp$kind;
			elements = $temp$elements;
			pairs = $temp$pairs;
			key = $temp$key;
			hashes = $temp$hashes;
			clash = $temp$clash;
			have = $temp$have;
			v = $temp$v;
			continue $t0$0;
		} else {
		}
		$m36$9: {
			var $m32 = c === 110;
			if ($m32) {
				var $m36 = $core$$Json$Value$word$(s, end, i, 'null');
				break $m36$9;
			} else {
			}
			var $m36 = false;
			break $m36$9;
		}
		if ($m36) {
			var $temp$s = s,
			$temp$end = end,
			$temp$i = (i + 4) | 0,
			$temp$stack = stack,
			$temp$kind = kind,
			$temp$elements = elements,
			$temp$pairs = pairs,
			$temp$key = key,
			$temp$hashes = hashes,
			$temp$clash = clash,
			$temp$have = true,
			$temp$v = $core$$Json$Value$Null;
			s = $temp$s;
			end = $temp$end;
			i = $temp$i;
			stack = $temp$stack;
			kind = $temp$kind;
			elements = $temp$elements;
			pairs = $temp$pairs;
			key = $temp$key;
			hashes = $temp$hashes;
			clash = $temp$clash;
			have = $temp$have;
			v = $temp$v;
			continue $t0$0;
		} else {
		}
		var $m35 = c === 116;
		if ($m35) {
			return { $: 'Err', a: { offset: i, reason: 'Expected \'true\'' } };
		} else {
		}
		var $m34 = c === 102;
		if ($m34) {
			return { $: 'Err', a: { offset: i, reason: 'Expected \'false\'' } };
		} else {
		}
		var $m33 = c === 110;
		if ($m33) {
			return { $: 'Err', a: { offset: i, reason: 'Expected \'null\'' } };
		} else {
		}
		return { $: 'Err', a: { offset: i, reason: 'Expected a JSON value, but found ' + $core$$Json$Value$describe$(s, end, i) } };
	}
};
var $core$$Json$Value$run = function (s) {
	return function (end) {
		return function (i) {
			return function (stack) {
				return function (kind) {
					return function (elements) {
						return function (pairs) {
							return function (key) {
								return function (hashes) {
									return function (clash) {
										return function (have) {
											return function (v) {
												return $core$$Json$Value$run$(s, end, i, stack, kind, elements, pairs, key, hashes, clash, have, v);
											};
										};
									};
								};
							};
						};
					};
				};
			};
		};
	};
};
var $core$$Json$Value$parseGeng = function(s) {
	var end = s.length;
	return $core$$Json$Value$run$(s, end, $core$$Json$Value$skipWs$(s, end, 0), $core$$Json$Value$Top, 0, $core$$Json$Value$noElements({  }), $core$$Json$Value$noPairs({  }), '', 0, false, false, $core$$Json$Value$Null);
};
var $core$$Json$Value$parse = function(s) {
	var $m0 = $core$$Json$Value$parseWith$($core$$Json$Value$Null, function($0) {
			return { $: 'Bool', a: $0 };
		}, function($0) {
			return { $: 'Number', a: $0 };
		}, function($0) {
			return { $: 'Str', a: $0 };
		}, function($0) {
			return { $: 'Arr', a: $0 };
		}, $core$$Json$Value$object, function($0) {
			return { $: 'Just', a: $0 };
		}, $core$$Maybe$Nothing, s);
	if ($m0.$ === 'Just') {
		var v = $m0.a;
		return { $: 'Ok', a: v };
	} else {
	}
	return $core$$Json$Value$parseGeng(s);
};
var $core$$Json$Decode$decodeString$ = function($0, text) {
	var run = $0.a;
	var $m0 = $core$$Json$Value$parse(text);
	if ($m0.$ === 'Ok') {
		var v = $m0.a;
		return run(v);
	} else {
	}
	var problem = $m0.a;
	var place = $core$$Json$Value$position$(text, problem.offset);
	return { $: 'Err', a: { $: 'Failure', message: 'This is not valid JSON! ' + problem.reason + ' at line ' + $core$$String$fromInt(place.line) + ', column ' + $core$$String$fromInt(place.column), value: { $: 'Str', a: text } } };
};
var $core$$Json$Decode$decodeString = F2($core$$Json$Decode$decodeString$);
var $core$$String$pad$ = function(n, _char, string) {
	var half = ((n - $core$$String$count(string)) | 0) / 2.0;
	return $core$$String$repeat$($core$$Math$ceiling(half), $core$$String$fromChar(_char)) + string + $core$$String$repeat$($core$$Math$floor(half), $core$$String$fromChar(_char));
};
var $core$$String$pad = F3($core$$String$pad$);
var $core$$String$padLeft$ = function(n, _char, string) {
	return $core$$String$repeat$((n - $core$$String$count(string)) | 0, $core$$String$fromChar(_char)) + string;
};
var $core$$String$padLeft = F3($core$$String$padLeft$);
_Extern_arity('String.shortestDigits', 'src/Ext/String.js', 'shortestDigits', 1, $core$$Ext$String$$.shortestDigits);
var $core$$String$shortestDigits = function (p0) {
return _Extern_String('String.shortestDigits', $core$$Ext$String$$.shortestDigits(p0));
};
var $core$$String$skipDigits$ = function(string, end, o) {
	$t0$0:
	while (true) {
		$m2$9: {
			var $m1 = o < end;
			if ($m1) {
				var $m0 = $core$$Basics$ge$sf0447c9e$(string.codePointAt(o), 48);
				if ($m0) {
					var $m2 = $core$$Basics$le$sc4afa1f7$(string.codePointAt(o), 57);
					break $m2$9;
				} else {
				}
				var $m2 = false;
				break $m2$9;
			} else {
			}
			var $m2 = false;
			break $m2$9;
		}
		if ($m2) {
			var $temp$string = string,
			$temp$end = end,
			$temp$o = (o + 1) | 0;
			string = $temp$string;
			end = $temp$end;
			o = $temp$o;
			continue $t0$0;
		} else {
		}
		return o;
	}
};
var $core$$String$skipDigits = F3($core$$String$skipDigits$);
var $core$$String$isDecimal = function(string) {
	var end = string.length;
	afterSign$9: {
		$m2$9: {
			var $m1 = 0 < end;
			if ($m1) {
				var $m0 = $core$$Char$$i$Eq$Char$eq$(string.codePointAt(0), 45);
				if ($m0) {
					var $m2 = true;
					break $m2$9;
				} else {
				}
				var $m2 = $core$$Char$$i$Eq$Char$eq$(string.codePointAt(0), 43);
				break $m2$9;
			} else {
			}
			var $m2 = false;
			break $m2$9;
		}
		if ($m2) {
			var afterSign = 1;
			break afterSign$9;
		} else {
		}
		var afterSign = 0;
		break afterSign$9;
	}
	var rest = string.slice(afterSign, end);
	var $m14 = rest === 'Infinity';
	if ($m14) {
		return true;
	} else {
	}
	var intEnd = $core$$String$skipDigits$(rest, rest.length, 0);
	$m13$9: {
		$m4$9: {
			var $m3 = intEnd < rest.length;
			if ($m3) {
				var $m4 = $core$$Char$$i$Eq$Char$eq$(rest.codePointAt(intEnd), 46);
				break $m4$9;
			} else {
			}
			var $m4 = false;
			break $m4$9;
		}
		if ($m4) {
			var $ffracStart = (intEnd + 1) | 0;
			var $ffracEnd = $core$$String$skipDigits$(rest, rest.length, (intEnd + 1) | 0);
			var $m13 = { fracEnd: $ffracEnd, fracStart: $ffracStart };
			break $m13$9;
		} else {
		}
		var $ffracStart = intEnd;
		var $ffracEnd = intEnd;
		var $m13 = { fracEnd: $ffracEnd, fracStart: $ffracStart };
		break $m13$9;
	}
	var fracEnd = $m13.fracEnd;
	var fracStart = $m13.fracStart;
	var mantissaDigits = (intEnd + ((fracEnd - fracStart) | 0)) | 0;
	var $m12 = mantissaDigits === 0;
	if ($m12) {
		return false;
	} else {
	}
	var $m11 = fracEnd === rest.length;
	if ($m11) {
		return true;
	} else {
	}
	$m10$9: {
		var $m5 = $core$$Char$$i$Eq$Char$eq$(rest.codePointAt(fracEnd), 101);
		if ($m5) {
			var $m10 = true;
			break $m10$9;
		} else {
		}
		var $m10 = $core$$Char$$i$Eq$Char$eq$(rest.codePointAt(fracEnd), 69);
		break $m10$9;
	}
	if ($m10) {
		var expSign = (fracEnd + 1) | 0;
		expStart$9: {
			$m8$9: {
				var $m7 = expSign < rest.length;
				if ($m7) {
					var $m6 = $core$$Char$$i$Eq$Char$eq$(rest.codePointAt(expSign), 45);
					if ($m6) {
						var $m8 = true;
						break $m8$9;
					} else {
					}
					var $m8 = $core$$Char$$i$Eq$Char$eq$(rest.codePointAt(expSign), 43);
					break $m8$9;
				} else {
				}
				var $m8 = false;
				break $m8$9;
			}
			if ($m8) {
				var expStart = (expSign + 1) | 0;
				break expStart$9;
			} else {
			}
			var expStart = expSign;
			break expStart$9;
		}
		var expEnd = $core$$String$skipDigits$(rest, rest.length, expStart);
		var $m9 = expStart < expEnd;
		if ($m9) {
			return expEnd === rest.length;
		} else {
		}
		return false;
	} else {
	}
	return false;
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
var $core$$BigInt$digitChar = function(value) {
	return $core$$String$slice$(value, (value + 1) | 0, '0123456789abcdefghijklmnopqrstuvwxyz');
};
var $core$$BigInt$wordToString$ = function(base, value) {
	var $m0 = value < base;
	if ($m0) {
		return $core$$BigInt$digitChar(value);
	} else {
	}
	return $core$$BigInt$wordToString$(base, $core$$Basics$$i$Integral$Int$idiv$(value, base)) + $core$$BigInt$digitChar($core$$Basics$$i$Integral$Int$modBy$(base, value));
};
var $core$$BigInt$wordToString = F2($core$$BigInt$wordToString$);
var $core$$BigInt$chunks$ = function(divisor, width, base, magnitude, acc) {
	$t0$0:
	while (true) {
		var quotient = magnitude / divisor;
		var text = $core$$BigInt$wordToString$(base, Number(BigInt.asIntN(32, BigInt.asIntN(64, magnitude % divisor))));
		var $m0 = quotient === 0n;
		if ($m0) {
			return $core$$String$join$('', $core$$Array$pushFirst$(text, acc));
		} else {
		}
		var $temp$divisor = divisor,
		$temp$width = width,
		$temp$base = base,
		$temp$magnitude = quotient,
		$temp$acc = $core$$Array$pushFirst$($core$$String$padLeft$(width, 48, text), acc);
		divisor = $temp$divisor;
		width = $temp$width;
		base = $temp$base;
		magnitude = $temp$magnitude;
		acc = $temp$acc;
		continue $t0$0;
	}
};
var $core$$BigInt$chunks = F5($core$$BigInt$chunks$);
var $core$$BigInt$toStringWithBase$ = function(base, value) {
	$m4$9: {
		var $m0 = base < 2;
		if ($m0) {
			var $m4 = true;
			break $m4$9;
		} else {
		}
		var $m4 = 36 < base;
		break $m4$9;
	}
	if ($m4) {
		return '';
	} else {
	}
	var $m3 = value === 0n;
	if ($m3) {
		return '0';
	} else {
	}
	var chunk = $core$$BigInt$largestPower$(base, 1, 0);
	var body = $core$$BigInt$chunks$(BigInt(chunk.value), chunk.digits, base, $core$$BigInt$abs(value), [  ]);
	var $m2 = value < 0n;
	if ($m2) {
		return '-' + body;
	} else {
	}
	var $m1 = 0n < value;
	if ($m1) {
		return body;
	} else {
	}
	return body;
};
var $core$$BigInt$toStringWithBase = F2($core$$BigInt$toStringWithBase$);
var $core$$BigInt$toString = function(value) {
	return $core$$BigInt$toStringWithBase$(10, value);
};
var $core$$Inspect$$i$Inspect$BigInt$inspect = function(n) {
	return $core$$Inspect$annotated$('BigInt', $core$$BigInt$toString(n));
};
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
_Extern_arity('String.split', 'src/Ext/String.js', 'split', 2, $core$$Ext$String$$.split);
var $core$$String$split$ = function (p0, p1) {
return _Extern_Array('String.split', $core$$Ext$String$$.split(p0, p1), _Extern_String);
};
var $core$$String$split = F2($core$$String$split$);
var $core$$String$replace$ = function(before, after, string) {
	return $core$$String$join$(after, $core$$String$split$(before, string));
};
var $core$$String$replace = F3($core$$String$replace$);
var $core$$String$lines = function(string) {
	return $core$$String$split$('\n', $core$$String$replace$('\r', '\n', $core$$String$replace$('\r\n', '\n', string)));
};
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
			var $q299 = $core$$String$dropFirst$(1, rendered);
			return $core$$String$dropLast$($core$$String$count(suffix), $q299);
		} else {
		}
		return rendered;
	} else {
	}
	return rendered;
};
var $core$$Inspect$unannotated = F2($core$$Inspect$unannotated$);
var $core$$Inspect$$i$Inspect$Array$inspect$s1192cca8 = function(xs) {
	var $m0 = $core$$Array$isEmpty(xs);
	if ($m0) {
		return '[]';
	} else {
	}
	var $n2 = 'Array ' + $core$$Inspect$arg('UInt8');
	var $n3 = $core$$Inspect$$i$Inspect$UInt8$inspectAnnotation($core$$Inspect$element($core$$Inspect$proxyOf(xs)));
	return $core$$Inspect$annotated$($n2, $core$$Inspect$brackets$(function($n4) {
				return $core$$Inspect$unannotated$($n3, $core$$Inspect$$i$Inspect$UInt8$inspect($n4));
			}, xs));
};
var $core$$Inspect$$i$Inspect$Array$inspect$s3dd3a9aa = function(xs) {
	var $m0 = $core$$Array$isEmpty(xs);
	if ($m0) {
		return '[]';
	} else {
	}
	var $n2 = 'Array ' + $core$$Inspect$arg('UInt16');
	var $n3 = $core$$Inspect$$i$Inspect$UInt16$inspectAnnotation($core$$Inspect$element($core$$Inspect$proxyOf(xs)));
	return $core$$Inspect$annotated$($n2, $core$$Inspect$brackets$(function($n4) {
				return $core$$Inspect$unannotated$($n3, $core$$Inspect$$i$Inspect$UInt16$inspect($n4));
			}, xs));
};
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
var $core$$Inspect$$i$Inspect$Array$inspect$s643ea3ed = function(xs) {
	var $m0 = $core$$Array$isEmpty(xs);
	if ($m0) {
		return '[]';
	} else {
	}
	var $n2 = 'Array ' + $core$$Inspect$arg('BigInt');
	var $n3 = $core$$Inspect$$i$Inspect$BigInt$inspectAnnotation($core$$Inspect$element($core$$Inspect$proxyOf(xs)));
	return $core$$Inspect$annotated$($n2, $core$$Inspect$brackets$(function($n4) {
				return $core$$Inspect$unannotated$($n3, $core$$Inspect$$i$Inspect$BigInt$inspect($n4));
			}, xs));
};
var $app$$Case$bigint = function () {
	var a = $app$$Case$opaque$(0, 340282366920938463463374607431768211457n);
	var b = $app$$Case$opaque$(0, -12345678901234567890123n);
	return [ $app$$Case$row$('BigInt + - * ', $core$$Inspect$$i$Inspect$Array$inspect$s643ea3ed([ a + b, a - b, a * b, -b ])), $app$$Case$row$('BigInt // remainderBy modBy', $core$$Inspect$$i$Inspect$Array$inspect$s643ea3ed([ $core$$Basics$$i$Integral$BigInt$idiv$(a, b), $core$$Basics$$i$Integral$BigInt$remainderBy$(b, a), $core$$Basics$$i$Integral$BigInt$modBy$(b, a) ])), $app$$Case$row$('BigInt == \u003c compare', $core$$Inspect$$i$Inspect$Array$inspect$s3725294c([ a === b, $core$$Basics$lt$s1c21eecd$(a, b) ]) + ' ' + $core$$Inspect$$i$Inspect$Order$inspect($core$$Basics$$i$Ord$BigInt$compare$(a, b))), $app$$Case$row$('BigInt bitwise', $core$$Inspect$$i$Inspect$Array$inspect$s643ea3ed([ a & b, a | b, a ^ b, $core$$BigInt$complement(a) ])), $app$$Case$row$('BigInt shifts', $core$$Inspect$$i$Inspect$Array$inspect$s643ea3ed([ $core$$BigInt$shiftLeftBy$(3, a), $core$$BigInt$shiftRightBy$(70, b) ])), $app$$Case$row$('BigInt conversions', $core$$Inspect$$i$Inspect$Array$inspect$s643ea3ed([ BigInt($app$$Case$opaque$(0, -7)), BigInt($app$$Case$opaque$(0, 9)) ]) + ' ' + $core$$Inspect$$i$Inspect$Maybe$inspect$s03bcabf3($core$$BigInt$toInt64(b)) + ' ' + $core$$Inspect$$i$Inspect$Maybe$inspect$s03bcabf3($core$$BigInt$toInt64($core$$BigInt$maskTo$(63, b)))) ];
}();
var $core$$Inspect$$i$Inspect$Array$inspect$s7d0c2a8a = function(xs) {
	var $m0 = $core$$Array$isEmpty(xs);
	if ($m0) {
		return '[]';
	} else {
	}
	var $n2 = 'Array ' + $core$$Inspect$arg('Int8');
	var $n3 = $core$$Inspect$$i$Inspect$Int8$inspectAnnotation($core$$Inspect$element($core$$Inspect$proxyOf(xs)));
	return $core$$Inspect$annotated$($n2, $core$$Inspect$brackets$(function($n4) {
				return $core$$Inspect$unannotated$($n3, $core$$Inspect$$i$Inspect$Int8$inspect($n4));
			}, xs));
};
var $core$$Inspect$$i$Inspect$Array$inspect$saaa0f32c = function(xs) {
	var $m0 = $core$$Array$isEmpty(xs);
	if ($m0) {
		return '[]';
	} else {
	}
	var $n2 = 'Array ' + $core$$Inspect$arg('Int16');
	var $n3 = $core$$Inspect$$i$Inspect$Int16$inspectAnnotation($core$$Inspect$element($core$$Inspect$proxyOf(xs)));
	return $core$$Inspect$annotated$($n2, $core$$Inspect$brackets$(function($n4) {
				return $core$$Inspect$unannotated$($n3, $core$$Inspect$$i$Inspect$Int16$inspect($n4));
			}, xs));
};
var $app$$Case$narrow = [ $app$$Case$row$('Int8 + * toInt fromIntWrap', $core$$Inspect$$i$Inspect$Array$inspect$s7d0c2a8a([ $core$$Basics$$i$Num$Int8$add$(-100, -100), $core$$Basics$$i$Num$Int8$mul$(-100, 3), (200 << 24) >> 24 ]) + ' ' + $core$$Inspect$$i$Inspect$Int$inspect(-100)), $app$$Case$row$('UInt8 + * toInt fromIntWrap', $core$$Inspect$$i$Inspect$Array$inspect$s1192cca8([ $core$$Basics$$i$Num$UInt8$add$(200, 200), $core$$Basics$$i$Num$UInt8$mul$(200, 3), -1 & 255 ]) + ' ' + $core$$Inspect$$i$Inspect$Int$inspect(200)), $app$$Case$row$('Int16 + * toInt fromIntWrap', $core$$Inspect$$i$Inspect$Array$inspect$saaa0f32c([ $core$$Basics$$i$Num$Int16$add$(-30000, -30000), $core$$Basics$$i$Num$Int16$mul$(-30000, 3), (40000 << 16) >> 16 ]) + ' ' + $core$$Inspect$$i$Inspect$Int$inspect(-30000)), $app$$Case$row$('UInt16 + * toInt fromIntWrap', $core$$Inspect$$i$Inspect$Array$inspect$s3dd3a9aa([ $core$$Basics$$i$Num$UInt16$add$(60000, 60000), $core$$Basics$$i$Num$UInt16$mul$(60000, 3), -1 & 65535 ]) + ' ' + $core$$Inspect$$i$Inspect$Int$inspect(60000)) ];
var $core$$String$takeFirst$ = function(n, string) {
	var $m0 = n < 1;
	if ($m0) {
		return '';
	} else {
	}
	return $core$$String$slice$(0, n, string);
};
var $core$$String$takeFirst = F2($core$$String$takeFirst$);
var $core$$String$place$ = function(sign, digits, exponent) {
	$m3$9: {
		var $m0 = exponent < -6;
		if ($m0) {
			var $m3 = true;
			break $m3$9;
		} else {
		}
		var $m3 = 20 < exponent;
		break $m3$9;
	}
	if ($m3) {
		return sign + $core$$String$takeFirst$(1, digits) + '.' + $core$$String$orZero($core$$String$dropFirst$(1, digits)) + 'e' + $core$$String$fromInt(exponent);
	} else {
	}
	var $m2 = exponent < 0;
	if ($m2) {
		return sign + '0.' + $core$$String$repeat$((((-exponent) | 0) - 1) | 0, '0') + digits;
	} else {
	}
	var $n0 = $core$$String$count(digits);
	var $n1 = (exponent + 1) | 0;
	var $m1 = $n1 < $n0;
	if ($m1) {
		return sign + $core$$String$takeFirst$((exponent + 1) | 0, digits) + '.' + $core$$String$dropFirst$((exponent + 1) | 0, digits);
	} else {
	}
	return sign + digits + $core$$String$repeat$((((exponent + 1) | 0) - $core$$String$count(digits)) | 0, '0') + '.0';
};
var $core$$String$place = F3($core$$String$place$);
var $core$$String$takeLast$ = function(n, string) {
	var $m0 = n < 1;
	if ($m0) {
		return '';
	} else {
	}
	return $core$$String$slice$((-n) | 0, _Str_length(string), string);
};
var $core$$String$takeLast = F2($core$$String$takeLast$);
var $core$$String$toArray = function(string) {
	return _ArrayPrim_trToArray(function () {
			var $n0 = $core$$Array$Builder$pushLast;
			var $n1 = $core$$Array$Builder$empty(0);
			return _Str_foldl(string, $n1, $n0);
		}());
};
var $core$$String$reverse = function(str) {
	return $core$$String$fromArray($core$$Array$reverse($core$$String$toArray(str)));
};
var $core$$String$toFloat = function(string) {
	var $m1 = string === 'NaN';
	if ($m1) {
		return { $: 'Just', a: 0.0 / 0.0 };
	} else {
	}
	var $m0 = $core$$String$isDecimal(string);
	if ($m0) {
		return { $: 'Just', a: Number(string) };
	} else {
	}
	return $core$$Maybe$Nothing;
};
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
			var queuedItems = $core$$Json$Value$foldrHelp$q358$(depth, inner, close, others, (_Arr_len(others) + -1) | 0);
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
		var queuedPairs = $core$$Json$Value$foldrHelp$q383$(colon, depth, inner, close, others, (_Arr_len(others) + -1) | 0);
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
var $core$$Json$Value$$i$Inspect$Value$inspect = function(v) {
	return $core$$Json$Value$encode$(0, v);
};
var $core$$String$fromFloat = function(number) {
	var $m5 = number !== number;
	if ($m5) {
		return 'NaN';
	} else {
	}
	var $m4 = (number === Infinity) || (number === (-(Infinity)));
	if ($m4) {
		var $m0 = $core$$Basics$lt$saf98fe07$(number, 0.0);
		if ($m0) {
			return '-Infinity';
		} else {
		}
		return 'Infinity';
	} else {
	}
	var $m3 = $core$$Basics$$i$Eq$Float$eq$(number, 0.0);
	if ($m3) {
		return '0.0';
	} else {
	}
	var normalized = $core$$String$shortestDigits(number);
	var $n0 = _Str_find(normalized, 'e', 0);
	var $m2 = $n0 < 0;
	if ($m2) {
		return normalized;
	} else {
	}
	sign$9: {
		var $m1 = $core$$Basics$lt$saf98fe07$(number, 0.0);
		if ($m1) {
			var sign = '-';
			break sign$9;
		} else {
		}
		var sign = '';
		break sign$9;
	}
	var $n1 = _Str_offsetToIndex(normalized, $n0);
	return $core$$String$place$(sign, $core$$String$takeFirst$($n1, normalized), $core$$Maybe$withDefault$(0, $core$$String$toInt($core$$String$dropFirst$(($n1 + 1) | 0, normalized))));
};
var $core$$Inspect$$i$Inspect$Float$inspect = function(f) {
	var $m3 = f !== f;
	if ($m3) {
		return 'nan';
	} else {
	}
	var $m2 = (f === Infinity) || (f === (-(Infinity)));
	if ($m2) {
		var $m0 = $core$$Basics$lt$saf98fe07$(f, 0.0);
		if ($m0) {
			return '-infinity';
		} else {
		}
		return 'infinity';
	} else {
	}
	var $m1 = $core$$Inspect$isNegativeZero(f);
	if ($m1) {
		return '-0.0';
	} else {
	}
	return $core$$String$fromFloat(f);
};
var $app$$Case$int = function () {
	var a = $app$$Case$opaque$(0, 7);
	var b = $app$$Case$opaque$(0, -3);
	return [ $app$$Case$row$('Int + - * negate', $core$$Inspect$$i$Inspect$Array$inspect$s481937b7([ (a + b) | 0, (a - b) | 0, Math.imul(a, b), (-a) | 0 ])), $app$$Case$row$('Int // remainderBy modBy', $core$$Inspect$$i$Inspect$Array$inspect$s481937b7([ $core$$Basics$$i$Integral$Int$idiv$(a, b), $core$$Basics$$i$Integral$Int$remainderBy$(b, a), $core$$Basics$$i$Integral$Int$modBy$(b, a), $core$$Basics$$i$Integral$Int$idiv$(a, 0) ])), $app$$Case$row$('Int == \u003c compare', $core$$Inspect$$i$Inspect$Array$inspect$s3725294c([ a === b, a < b, b < a ]) + ' ' + $core$$Inspect$$i$Inspect$Order$inspect($core$$Basics$$i$Ord$Int$compare$(a, b))), $app$$Case$row$('Int ^', $core$$Inspect$$i$Inspect$Int$inspect($core$$Basics$$i$Num$Int$pow$(2, 10))), $app$$Case$row$('Int bitwise', $core$$Inspect$$i$Inspect$Array$inspect$s481937b7([ a & b, a | b, a ^ b, ~a ])), $app$$Case$row$('Int shifts', $core$$Inspect$$i$Inspect$Array$inspect$s481937b7([ $core$$Bitwise$$i$Bits$Int$shiftLeftBy$(3, a), $core$$Bitwise$$i$Bits$Int$shiftRightBy$(1, b), $core$$Bitwise$$i$Bits$Int$shiftRightZfBy$(28, b) ])), $app$$Case$row$('Int countLeadingZeros', $core$$Inspect$$i$Inspect$Array$inspect$s481937b7($core$$Array$map$($core$$Bitwise$countLeadingZeros, [ a, 0, 1, -1, 2147483647, -2147483648 ]))), $app$$Case$row$('Int popCount', $core$$Inspect$$i$Inspect$Array$inspect$s481937b7($core$$Array$map$($core$$Bitwise$$i$Bits$Int$popCount, [ a, b, 0, -1, -2147483648 ]))), $app$$Case$row$('Int toFloat', $core$$Inspect$$i$Inspect$Float$inspect(a)) ];
}();
var $core$$Inspect$$i$Inspect$Array$inspect$sf9418aad = function(xs) {
	var $m0 = $core$$Array$isEmpty(xs);
	if ($m0) {
		return '[]';
	} else {
	}
	return $core$$Inspect$brackets$(function($n2) {
			return $core$$Inspect$$i$Inspect$Float$inspect($n2);
		}, xs);
};
var $core$$Inspect$$i$Inspect$Maybe$inspect$s3c5f3c2d = function(m) {
	if (m.$ === 'Just') {
		var value = m.a;
		return $core$$Inspect$ctor$('Just', [ $core$$Inspect$arg($core$$Inspect$$i$Inspect$Float$inspect(value)) ]);
	} else {
	}
	return 'Nothing';
};
var $core$$String$Ryu$at$ = function(table, i) {
	return $core$$Maybe$withDefault$(0n, $core$$Array$get$(i, table));
};
var $core$$String$Ryu$at = F2($core$$String$Ryu$at$);
var $core$$String$Ryu$exactLoop = function(state) {
	$t0$0:
	while (true) {
		var vpDiv10 = $core$$Basics$$i$Integral$UInt64$idiv$(state.vp, 10n);
		var vmDiv10 = $core$$Basics$$i$Integral$UInt64$idiv$(state.vm, 10n);
		var $m2 = $core$$Basics$le$s68950b7c$(vpDiv10, vmDiv10);
		if ($m2) {
			return state;
		} else {
		}
		var $temp$state = function () {
			var $fvr = $core$$Basics$$i$Integral$UInt64$idiv$(state.vr, 10n);
			var $fvp = vpDiv10;
			var $fvm = vmDiv10;
			var $fremoved = (state.removed + 1) | 0;
			var $flastRemoved = $core$$Basics$$i$Integral$UInt64$remainderBy$(10n, state.vr);
			$fvrIsTrailingZeros$9: {
				var $m0 = state.vrIsTrailingZeros;
				if ($m0) {
					var $fvrIsTrailingZeros = state.lastRemoved === 0n;
					break $fvrIsTrailingZeros$9;
				} else {
				}
				var $fvrIsTrailingZeros = false;
				break $fvrIsTrailingZeros$9;
			}
			$fvmIsTrailingZeros$9: {
				var $m1 = state.vmIsTrailingZeros;
				if ($m1) {
					var $fvmIsTrailingZeros = $core$$Basics$$i$Integral$UInt64$remainderBy$(10n, state.vm) === 0n;
					break $fvmIsTrailingZeros$9;
				} else {
				}
				var $fvmIsTrailingZeros = false;
				break $fvmIsTrailingZeros$9;
			}
			return { lastRemoved: $flastRemoved, removed: $fremoved, vm: $fvm, vmIsTrailingZeros: $fvmIsTrailingZeros, vp: $fvp, vr: $fvr, vrIsTrailingZeros: $fvrIsTrailingZeros };
		}();
		state = $temp$state;
		continue $t0$0;
	}
};
var $core$$String$Ryu$isMultipleOfPowerOf2$ = function(value, p) {
	return (value & BigInt.asUintN(64, $core$$Bitwise$$i$Bits$UInt64$shiftLeftBy$(p, 1n) - 1n)) === 0n;
};
var $core$$String$Ryu$isMultipleOfPowerOf2 = F2($core$$String$Ryu$isMultipleOfPowerOf2$);
var $core$$String$Ryu$log10Pow2 = function(e) {
	return $core$$Bitwise$$i$Bits$Int$shiftRightBy$(18, Math.imul(e, 78913));
};
var $core$$String$Ryu$log10Pow5 = function(e) {
	return $core$$Bitwise$$i$Bits$Int$shiftRightBy$(20, Math.imul(e, 732923));
};
var $core$$String$Ryu$mulShift32$ = function(m, factor, shift) {
	var bits0 = BigInt.asUintN(64, m * (factor & 4294967295n));
	var bits1 = BigInt.asUintN(64, m * $core$$Bitwise$$i$Bits$UInt64$shiftRightZfBy$(32, factor));
	return $core$$Bitwise$$i$Bits$UInt64$shiftRightZfBy$((shift - 32) | 0, BigInt.asUintN(64, $core$$Bitwise$$i$Bits$UInt64$shiftRightZfBy$(32, bits0) + bits1)) & 4294967295n;
};
var $core$$String$Ryu$mulShift32 = F3($core$$String$Ryu$mulShift32$);
var $core$$String$Ryu$pow5FactorHelp$ = function(value, count) {
	$t0$0:
	while (true) {
		$m1$9: {
			var $m0 = value === 0n;
			if ($m0) {
				var $m1 = true;
				break $m1$9;
			} else {
			}
			var $m1 = $core$$Basics$notEqual$s36b98e21$($core$$Basics$$i$Integral$UInt64$remainderBy$(5n, value), 0n);
			break $m1$9;
		}
		if ($m1) {
			return count;
		} else {
		}
		var $temp$value = $core$$Basics$$i$Integral$UInt64$idiv$(value, 5n),
		$temp$count = (count + 1) | 0;
		value = $temp$value;
		count = $temp$count;
		continue $t0$0;
	}
};
var $core$$String$Ryu$pow5FactorHelp = F2($core$$String$Ryu$pow5FactorHelp$);
var $core$$String$Ryu$pow5Factor = function(value) {
	return $core$$String$Ryu$pow5FactorHelp$(value, 0);
};
var $core$$String$Ryu$isMultipleOfPowerOf5$ = function(value, p) {
	return $core$$Basics$ge$sf0447c9e$($core$$String$Ryu$pow5Factor(value), p);
};
var $core$$String$Ryu$isMultipleOfPowerOf5 = F2($core$$String$Ryu$isMultipleOfPowerOf5$);
var $core$$String$Ryu$pow5bits = function(e) {
	return ($core$$Bitwise$$i$Bits$Int$shiftRightBy$(19, Math.imul(e, 1217359)) + 1) | 0;
};
var $core$$String$Ryu$quickLoop = function(state) {
	$t0$0:
	while (true) {
		var vpDiv10 = $core$$Basics$$i$Integral$UInt64$idiv$(state.vp, 10n);
		var vmDiv10 = $core$$Basics$$i$Integral$UInt64$idiv$(state.vm, 10n);
		var $m0 = $core$$Basics$le$s68950b7c$(vpDiv10, vmDiv10);
		if ($m0) {
			return state;
		} else {
		}
		var $temp$state = function () {
			var $fvr = $core$$Basics$$i$Integral$UInt64$idiv$(state.vr, 10n);
			var $fvp = vpDiv10;
			var $fvm = vmDiv10;
			var $fremoved = (state.removed + 1) | 0;
			var $froundUp = $core$$Basics$ge$s0a985b54$($core$$Basics$$i$Integral$UInt64$remainderBy$(10n, state.vr), 5n);
			return { removed: $fremoved, roundUp: $froundUp, vm: $fvm, vp: $fvp, vr: $fvr };
		}();
		state = $temp$state;
		continue $t0$0;
	}
};
var $core$$String$Ryu$removeQuickly = function(s) {
	var $n0 = $core$$Basics$$i$Integral$UInt64$idiv$(s.vp, 100n);
	var $n1 = $core$$Basics$$i$Integral$UInt64$idiv$(s.vm, 100n);
	start$9: {
		var $m0 = $n1 < $n0;
		if ($m0) {
			var $fvr = $core$$Basics$$i$Integral$UInt64$idiv$(s.vr, 100n);
			var $fvp = $core$$Basics$$i$Integral$UInt64$idiv$(s.vp, 100n);
			var $fvm = $core$$Basics$$i$Integral$UInt64$idiv$(s.vm, 100n);
			var $froundUp = $core$$Basics$ge$s0a985b54$($core$$Basics$$i$Integral$UInt64$remainderBy$(100n, s.vr), 50n);
			var start = { removed: 2, roundUp: $froundUp, vm: $fvm, vp: $fvp, vr: $fvr };
			break start$9;
		} else {
		}
		var $fvr = s.vr;
		var $fvp = s.vp;
		var $fvm = s.vm;
		var $froundUp = $core$$Basics$ge$s0a985b54$(s.lastRemoved, 5n);
		var start = { removed: 0, roundUp: $froundUp, vm: $fvm, vp: $fvp, vr: $fvr };
		break start$9;
	}
	var _final = $core$$String$Ryu$quickLoop(start);
	return { mantissa: BigInt.asUintN(64, _final.vr + function () {
			$m2$9: {
				var $m1 = _final.vr === _final.vm;
				if ($m1) {
					var $m2 = true;
					break $m2$9;
				} else {
				}
				var $m2 = _final.roundUp;
				break $m2$9;
			}
			if ($m2) {
				return 1n;
			} else {
			}
			return 0n;
		}()), removed: _final.removed };
};
var $core$$String$Ryu$zerosLoop = function(state) {
	$t0$0:
	while (true) {
		var $m1 = $core$$Basics$notEqual$s36b98e21$($core$$Basics$$i$Integral$UInt64$remainderBy$(10n, state.vm), 0n);
		if ($m1) {
			return state;
		} else {
		}
		var $temp$state = function () {
			var $fvr = $core$$Basics$$i$Integral$UInt64$idiv$(state.vr, 10n);
			var $fvp = $core$$Basics$$i$Integral$UInt64$idiv$(state.vp, 10n);
			var $fvm = $core$$Basics$$i$Integral$UInt64$idiv$(state.vm, 10n);
			var $fremoved = (state.removed + 1) | 0;
			var $flastRemoved = $core$$Basics$$i$Integral$UInt64$remainderBy$(10n, state.vr);
			$fvrIsTrailingZeros$9: {
				var $m0 = state.vrIsTrailingZeros;
				if ($m0) {
					var $fvrIsTrailingZeros = state.lastRemoved === 0n;
					break $fvrIsTrailingZeros$9;
				} else {
				}
				var $fvrIsTrailingZeros = false;
				break $fvrIsTrailingZeros$9;
			}
			var $fvmIsTrailingZeros = state.vmIsTrailingZeros;
			return { lastRemoved: $flastRemoved, removed: $fremoved, vm: $fvm, vmIsTrailingZeros: $fvmIsTrailingZeros, vp: $fvp, vr: $fvr, vrIsTrailingZeros: $fvrIsTrailingZeros };
		}();
		state = $temp$state;
		continue $t0$0;
	}
};
var $core$$String$Ryu$removeExactly = function(s) {
	var afterInterval = $core$$String$Ryu$exactLoop(function () {
			var $fvr = s.vr;
			var $fvp = s.vp;
			var $fvm = s.vm;
			var $flastRemoved = s.lastRemoved;
			var $fvrIsTrailingZeros = s.vrIsTrailingZeros;
			var $fvmIsTrailingZeros = s.vmIsTrailingZeros;
			return { lastRemoved: $flastRemoved, removed: 0, vm: $fvm, vmIsTrailingZeros: $fvmIsTrailingZeros, vp: $fvp, vr: $fvr, vrIsTrailingZeros: $fvrIsTrailingZeros };
		}());
	afterZeros$9: {
		var $m0 = afterInterval.vmIsTrailingZeros;
		if ($m0) {
			var afterZeros = $core$$String$Ryu$zerosLoop(afterInterval);
			break afterZeros$9;
		} else {
		}
		var afterZeros = afterInterval;
		break afterZeros$9;
	}
	outside$9: {
		var $m2 = afterZeros.vr === afterZeros.vm;
		if ($m2) {
			var $m1 = s.acceptBounds;
			if ($m1) {
				var outside = !afterZeros.vmIsTrailingZeros;
				break outside$9;
			} else {
			}
			var outside = true;
			break outside$9;
		} else {
		}
		var outside = false;
		break outside$9;
	}
	return { mantissa: BigInt.asUintN(64, afterZeros.vr + function () {
			var $m6 = function () {
				if (outside) {
					return true;
				} else {
				}
				lastRemoved$9: {
					$m5$9: {
						var $m4 = afterZeros.vrIsTrailingZeros;
						if ($m4) {
							var $m3 = afterZeros.lastRemoved === 5n;
							if ($m3) {
								var $m5 = $core$$Basics$$i$Integral$UInt64$remainderBy$(2n, afterZeros.vr) === 0n;
								break $m5$9;
							} else {
							}
							var $m5 = false;
							break $m5$9;
						} else {
						}
						var $m5 = false;
						break $m5$9;
					}
					if ($m5) {
						var lastRemoved = 4n;
						break lastRemoved$9;
					} else {
					}
					var lastRemoved = afterZeros.lastRemoved;
					break lastRemoved$9;
				}
				return $core$$Basics$ge$s0a985b54$(lastRemoved, 5n);
			}();
			if ($m6) {
				return 1n;
			} else {
			}
			return 0n;
		}()), removed: afterZeros.removed };
};
var $core$$String$Ryu$Tables$pow5Hi = [ 1152921504606846976n, 1441151880758558720n, 1801439850948198400n, 2251799813685248000n, 1407374883553280000n, 1759218604441600000n, 2199023255552000000n, 1374389534720000000n, 1717986918400000000n, 2147483648000000000n, 1342177280000000000n, 1677721600000000000n, 2097152000000000000n, 1310720000000000000n, 1638400000000000000n, 2048000000000000000n, 1280000000000000000n, 1600000000000000000n, 2000000000000000000n, 1250000000000000000n, 1562500000000000000n, 1953125000000000000n, 1220703125000000000n, 1525878906250000000n, 1907348632812500000n, 1192092895507812500n, 1490116119384765625n, 1862645149230957031n, 1164153218269348144n, 1455191522836685180n, 1818989403545856475n, 2273736754432320594n, 1421085471520200371n, 1776356839400250464n, 2220446049250313080n, 1387778780781445675n, 1734723475976807094n, 2168404344971008868n, 1355252715606880542n, 1694065894508600678n, 2117582368135750847n, 1323488980084844279n, 1654361225106055349n, 2067951531382569187n, 1292469707114105741n, 1615587133892632177n, 2019483917365790221n, 1262177448353618888n, 1577721810442023610n, 1972152263052529513n, 1232595164407830945n, 1540743955509788682n, 1925929944387235853n, 1203706215242022408n, 1504632769052528010n, 1880790961315660012n, 1175494350822287507n, 1469367938527859384n, 1836709923159824231n, 2295887403949780289n, 1434929627468612680n, 1793662034335765850n, 2242077542919707313n, 1401298464324817070n, 1751623080406021338n, 2189528850507526673n, 1368455531567204170n, 1710569414459005213n, 2138211768073756516n, 1336382355046097823n, 1670477943807622278n, 2088097429759527848n, 1305060893599704905n, 1631326116999631131n, 2039157646249538914n, 1274473528905961821n, 1593091911132452277n, 1991364888915565346n, 1244603055572228341n, 1555753819465285426n, 1944692274331606783n, 1215432671457254239n, 1519290839321567799n, 1899113549151959749n, 1186945968219974843n, 1483682460274968554n, 1854603075343710692n, 1159126922089819183n, 1448908652612273978n, 1811135815765342473n, 2263919769706678091n, 1414949856066673807n, 1768687320083342259n, 2210859150104177824n, 1381786968815111140n, 1727233711018888925n, 2159042138773611156n, 1349401336733506972n, 1686751670916883715n, 2108439588646104644n, 1317774742903815403n, 1647218428629769253n, 2059023035787211567n, 1286889397367007229n, 1608611746708759036n, 2010764683385948796n, 1256727927116217997n, 1570909908895272496n, 1963637386119090621n, 1227273366324431638n, 1534091707905539547n, 1917614634881924434n, 1198509146801202771n, 1498136433501503464n, 1872670541876879330n, 1170419088673049581n, 1463023860841311977n, 1828779826051639971n, 2285974782564549964n, 1428734239102843727n, 1785917798878554659n, 2232397248598193324n, 1395248280373870827n, 1744060350467338534n, 2180075438084173168n, 1362547148802608230n, 1703183936003260287n, 2128979920004075359n, 1330612450002547099n, 1663265562503183874n, 2079081953128979843n, 1299426220705612402n, 1624282775882015502n, 2030353469852519378n, 1268970918657824611n, 1586213648322280764n, 1982767060402850955n, 1239229412751781847n, 1549036765939727309n, 1936295957424659136n, 1210184973390411960n, 1512731216738014950n, 1890914020922518687n, 1181821263076574179n, 1477276578845717724n, 1846595723557147156n, 1154122327223216972n, 1442652909029021215n, 1803316136286276519n, 2254145170357845649n, 1408840731473653530n, 1761050914342066913n, 2201313642927583642n, 1375821026829739776n, 1719776283537174720n, 2149720354421468400n, 1343575221513417750n, 1679469026891772187n, 2099336283614715234n, 1312085177259197021n, 1640106471573996277n, 2050133089467495346n, 1281333180917184591n, 1601666476146480739n, 2002083095183100924n, 1251301934489438077n, 1564127418111797597n, 1955159272639746996n, 1221974545399841872n, 1527468181749802341n, 1909335227187252926n, 1193334516992033078n, 1491668146240041348n, 1864585182800051685n, 1165365739250032303n, 1456707174062540379n, 1820883967578175474n, 2276104959472719343n, 1422565599670449589n, 1778206999588061986n, 2222758749485077483n, 1389224218428173427n, 1736530273035216783n, 2170662841294020979n, 1356664275808763112n, 1695830344760953890n, 2119787930951192363n, 1324867456844495227n, 1656084321055619033n, 2070105401319523792n, 1293815875824702370n, 1617269844780877962n, 2021587305976097453n, 1263492066235060908n, 1579365082793826135n, 1974206353492282669n, 1233878970932676668n, 1542348713665845835n, 1927935892082307294n, 1204959932551442058n, 1506199915689302573n, 1882749894611628216n, 1176718684132267635n, 1470898355165334544n, 1838622943956668180n, 2298278679945835225n, 1436424174966147016n, 1795530218707683770n, 2244412773384604712n, 1402757983365377945n, 1753447479206722431n, 2191809349008403039n, 1369880843130251899n, 1712351053912814874n, 2140438817391018593n, 1337774260869386620n, 1672217826086733276n, 2090272282608416595n, 1306420176630260372n, 1633025220787825465n, 2041281525984781831n, 1275800953740488644n, 1594751192175610805n, 1993438990219513507n, 1245899368887195941n, 1557374211108994927n, 1946717763886243659n, 1216698602428902287n, 1520873253036127858n, 1901091566295159823n, 1188182228934474889n, 1485227786168093612n, 1856534732710117015n, 1160334207943823134n, 1450417759929778918n, 1813022199912223647n, 2266277749890279559n, 1416423593681424724n, 1770529492101780905n, 2213161865127226132n, 1383226165704516332n, 1729032707130645415n, 2161290883913306769n, 1350806802445816731n, 1688508503057270913n, 2110635628821588642n, 1319147268013492901n, 1648934085016866126n, 2061167606271082658n, 1288229753919426661n, 1610287192399283327n, 2012858990499104158n, 1258036869061940099n, 1572546086327425124n, 1965682607909281405n, 1228551629943300878n, 1535689537429126097n, 1919611921786407622n, 1199757451116504763n, 1499696813895630954n, 1874621017369538693n, 1171638135855961683n, 1464547669819952104n, 1830684587274940130n, 2288355734093675162n, 1430222333808546976n, 1787777917260683721n, 2234722396575854651n, 1396701497859909157n, 1745876872324886446n, 2182346090406108057n, 1363966306503817536n, 1704957883129771920n, 2131197353912214900n, 1331998346195134312n, 1664997932743917890n, 2081247415929897363n, 1300779634956185852n, 1625974543695232315n, 2032468179619040394n, 1270292612261900246n, 1587865765327375307n, 1984832206659219134n, 1240520129162011959n, 1550650161452514949n, 1938312701815643686n, 1211445438634777304n, 1514306798293471630n, 1892883497866839537n, 1183052186166774710n, 1478815232708468388n, 1848519040885585485n, 1155324400553490928n, 1444155500691863660n, 1805194375864829576n, 2256492969831036970n, 1410308106144398106n, 1762885132680497632n, 2203606415850622041n, 1377254009906638775n, 1721567512383298469n, 2151959390479123087n, 1344974619049451929n, 1681218273811814911n, 2101522842264768639n, 1313451776415480399n, 1641814720519350499n, 2052268400649188124n, 1282667750405742577n, 1603334688007178222n, 2004168360008972777n, 1252605225005607986n, 1565756531257009982n, 1957195664071262478n, 1223247290044539049n, 1529059112555673811n, 1911323890694592264n, 1194577431684120165n, 1493221789605150206n, 1866527237006437757n, 1166579523129023598n, 1458224403911279498n, 1822780504889099373n, 2278475631111374216n, 1424047269444608885n, 1780059086805761106n ];
var $core$$String$Ryu$belowDown$ = function(mv, q, i) {
	return $core$$String$Ryu$mulShift32$(mv, $core$$String$Ryu$at$($core$$String$Ryu$Tables$pow5Hi, (i + 1) | 0), (((q - 1) | 0) - (($core$$String$Ryu$pow5bits((i + 1) | 0) - 61) | 0)) | 0);
};
var $core$$String$Ryu$belowDown = F3($core$$String$Ryu$belowDown$);
var $core$$String$Ryu$scaleDown32$ = function(mv, mmShift, acceptBounds, e2) {
	var q = $core$$String$Ryu$log10Pow5((-e2) | 0);
	var i = (((-e2) | 0) - q) | 0;
	var mul = $core$$String$Ryu$at$($core$$String$Ryu$Tables$pow5Hi, i);
	var j = (q - (($core$$String$Ryu$pow5bits(i) - 61) | 0)) | 0;
	var $fvr = $core$$String$Ryu$mulShift32$(mv, mul, j);
	var $fvp = $core$$String$Ryu$mulShift32$(BigInt.asUintN(64, mv + 2n), mul, j);
	var $fvm = $core$$String$Ryu$mulShift32$(BigInt.asUintN(64, BigInt.asUintN(64, mv - 1n) - mmShift), mul, j);
	var $fe10 = (q + e2) | 0;
	var $facceptBounds = acceptBounds;
	var base = { acceptBounds: $facceptBounds, e10: $fe10, lastRemoved: 0n, vm: $fvm, vmIsTrailingZeros: false, vp: $fvp, vr: $fvr, vrIsTrailingZeros: false };
	seeded$9: {
		$m1$9: {
			var $m0 = $core$$Basics$notEqual$s40dfedd0$(q, 0);
			if ($m0) {
				var $m1 = $core$$Basics$le$s68950b7c$($core$$Basics$$i$Integral$UInt64$idiv$(BigInt.asUintN(64, base.vp - 1n), 10n), $core$$Basics$$i$Integral$UInt64$idiv$(base.vm, 10n));
				break $m1$9;
			} else {
			}
			var $m1 = false;
			break $m1$9;
		}
		if ($m1) {
			var seeded = { ...base, lastRemoved: $core$$Basics$$i$Integral$UInt64$remainderBy$(10n, $core$$String$Ryu$belowDown$(mv, q, i)) };
			break seeded$9;
		} else {
		}
		var seeded = base;
		break seeded$9;
	}
	var $m3 = $core$$Basics$le$sc4afa1f7$(q, 1);
	if ($m3) {
		if (acceptBounds) {
			var $fvmIsTrailingZeros = mmShift === 1n;
			return { ...seeded, vmIsTrailingZeros: $fvmIsTrailingZeros, vrIsTrailingZeros: true };
		} else {
		}
		var $fvp$again1 = BigInt.asUintN(64, seeded.vp - 1n);
		return { ...seeded, vp: $fvp$again1, vrIsTrailingZeros: true };
	} else {
	}
	var $m2 = q < 31;
	if ($m2) {
		return { ...seeded, vrIsTrailingZeros: $core$$String$Ryu$isMultipleOfPowerOf2$(mv, (q - 1) | 0) };
	} else {
	}
	return seeded;
};
var $core$$String$Ryu$scaleDown32 = F4($core$$String$Ryu$scaleDown32$);
var $core$$String$Ryu$Tables$pow5InvHi = [ 2305843009213693952n, 1844674407370955161n, 1475739525896764129n, 1180591620717411303n, 1888946593147858085n, 1511157274518286468n, 1208925819614629174n, 1934281311383406679n, 1547425049106725343n, 1237940039285380274n, 1980704062856608439n, 1584563250285286751n, 1267650600228229401n, 2028240960365167042n, 1622592768292133633n, 1298074214633706907n, 2076918743413931051n, 1661534994731144841n, 1329227995784915872n, 2126764793255865396n, 1701411834604692317n, 1361129467683753853n, 2177807148294006166n, 1742245718635204932n, 1393796574908163946n, 2230074519853062314n, 1784059615882449851n, 1427247692705959881n, 2283596308329535809n, 1826877046663628647n, 1461501637330902918n, 1169201309864722334n, 1870722095783555735n, 1496577676626844588n, 1197262141301475670n, 1915619426082361072n, 1532495540865888858n, 1225996432692711086n, 1961594292308337738n, 1569275433846670190n, 1255420347077336152n, 2008672555323737844n, 1606938044258990275n, 1285550435407192220n, 2056880696651507552n, 1645504557321206042n, 1316403645856964833n, 2106245833371143733n, 1684996666696914987n, 1347997333357531989n, 2156795733372051183n, 1725436586697640946n, 1380349269358112757n, 2208558830972980411n, 1766847064778384329n, 1413477651822707463n, 2261564242916331941n, 1809251394333065553n, 1447401115466452442n, 1157920892373161954n, 1852673427797059126n, 1482138742237647301n, 1185710993790117841n, 1897137590064188545n, 1517710072051350836n, 1214168057641080669n, 1942668892225729070n, 1554135113780583256n, 1243308091024466605n, 1989292945639146568n, 1591434356511317254n, 1273147485209053803n, 2037035976334486086n, 1629628781067588869n, 1303703024854071095n, 2085924839766513752n, 1668739871813211001n, 1334991897450568801n, 2135987035920910082n, 1708789628736728065n, 1367031702989382452n, 2187250724783011924n, 1749800579826409539n, 1399840463861127631n, 2239744742177804210n, 1791795793742243368n, 1433436634993794694n, 2293498615990071511n, 1834798892792057209n, 1467839114233645767n, 1174271291386916613n, 1878834066219066582n, 1503067252975253265n, 1202453802380202612n, 1923926083808324180n, 1539140867046659344n, 1231312693637327475n, 1970100309819723960n, 1576080247855779168n, 1260864198284623334n, 2017382717255397335n, 1613906173804317868n, 1291124939043454294n, 2065799902469526871n, 1652639921975621497n, 1322111937580497197n, 2115379100128795516n, 1692303280103036413n, 1353842624082429130n, 2166148198531886609n, 1732918558825509287n, 1386334847060407429n, 2218135755296651887n, 1774508604237321510n, 1419606883389857208n, 2271371013423771532n, 1817096810739017226n, 1453677448591213781n, 1162941958872971024n, 1860707134196753639n, 1488565707357402911n, 1190852565885922329n, 1905364105417475727n, 1524291284333980581n, 1219433027467184465n, 1951092843947495144n, 1560874275157996115n, 1248699420126396892n, 1997919072202235028n, 1598335257761788022n, 1278668206209430417n, 2045869129935088668n, 1636695303948070935n, 1309356243158456748n, 2094969989053530796n, 1675975991242824637n, 1340780792994259709n, 2145249268790815535n, 1716199415032652428n, 1372959532026121942n, 2196735251241795108n, 1757388200993436087n, 1405910560794748869n, 2249456897271598191n, 1799565517817278553n, 1439652414253822842n, 2303443862806116547n, 1842755090244893238n, 1474204072195914590n, 1179363257756731672n, 1886981212410770676n, 1509584969928616540n, 1207667975942893232n, 1932268761508629172n, 1545815009206903337n, 1236652007365522670n, 1978643211784836272n, 1582914569427869017n, 1266331655542295214n, 2026130648867672343n, 1620904519094137874n, 1296723615275310299n, 2074757784440496479n, 1659806227552397183n, 1327844982041917746n, 2124551971267068394n, 1699641577013654715n, 1359713261610923772n, 2175541218577478036n, 1740432974861982428n, 1392346379889585943n, 2227754207823337509n, 1782203366258670007n, 1425762693006936005n, 2281220308811097609n, 1824976247048878087n, 1459980997639102469n, 1167984798111281975n, 1868775676978051161n, 1495020541582440929n, 1196016433265952743n, 1913626293225524389n, 1530901034580419511n, 1224720827664335609n, 1959553324262936974n, 1567642659410349579n, 1254114127528279663n, 2006582604045247462n, 1605266083236197969n, 1284212866588958375n, 2054740586542333401n, 1643792469233866721n, 1315033975387093376n, 2104054360619349402n, 1683243488495479522n, 1346594790796383617n, 2154551665274213788n, 1723641332219371030n, 1378913065775496824n, 2206260905240794919n, 1765008724192635935n, 1412006979354108748n, 2259211166966573997n, 1807368933573259198n, 1445895146858607358n, 1156716117486885886n, 1850745787979017418n, 1480596630383213935n, 1184477304306571148n, 1895163686890513836n, 1516130949512411069n, 1212904759609928855n, 1940647615375886168n, 1552518092300708935n, 1242014473840567148n, 1987223158144907436n, 1589778526515925949n, 1271822821212740759n, 2034916513940385215n, 1627933211152308172n, 1302346568921846537n, 2083754510274954460n, 1667003608219963568n, 1333602886575970854n, 2133764618521553367n, 1707011694817242694n, 1365609355853794155n, 2184974969366070648n, 1747979975492856518n, 1398383980394285215n, 2237414368630856344n, 1789931494904685075n, 1431945195923748060n, 2291112313477996896n, 1832889850782397517n, 1466311880625918013n, 1173049504500734410n, 1876879207201175057n, 1501503365760940045n, 1201202692608752036n, 1921924308174003258n, 1537539446539202607n, 1230031557231362085n, 1968050491570179337n, 1574440393256143469n, 1259552314604914775n, 2015283703367863641n, 1612226962694290912n, 1289781570155432730n, 2063650512248692368n, 1650920409798953894n, 1320736327839163115n, 2113178124542660985n, 1690542499634128788n, 1352433999707303030n, 2163894399531684849n, 1731115519625347879n, 1384892415700278303n, 2215827865120445285n, 1772662292096356228n, 1418129833677084982n, 2269007733883335972n, 1815206187106668777n, 1452164949685335022n, 1161731959748268017n, 1858771135597228828n, 1487016908477783062n, 1189613526782226450n, 1903381642851562320n, 1522705314281249856n, 1218164251424999885n, 1949062802279999816n, 1559250241823999852n, 1247400193459199882n, 1995840309534719811n, 1596672247627775849n, 1277337798102220679n, 2043740476963553087n, 1634992381570842469n, 1307993905256673975n, 2092790248410678361n, 1674232198728542688n, 1339385758982834151n, 2143017214372534641n, 1714413771498027713n, 1371531017198422170n, 2194449627517475473n, 1755559702013980378n, 1404447761611184302n, 2247116418577894884n, 1797693134862315907n, 1438154507889852726n ];
var $core$$String$Ryu$pow5Inv = function(q) {
	return BigInt.asUintN(64, $core$$String$Ryu$at$($core$$String$Ryu$Tables$pow5InvHi, q) + 1n);
};
var $core$$String$Ryu$belowUp$ = function(mv, q, e2) {
	return $core$$String$Ryu$mulShift32$(mv, $core$$String$Ryu$pow5Inv((q - 1) | 0), (((((((-e2) | 0) + q) | 0) - 1) | 0) + ((((61 + $core$$String$Ryu$pow5bits((q - 1) | 0)) | 0) - 1) | 0)) | 0);
};
var $core$$String$Ryu$belowUp = F3($core$$String$Ryu$belowUp$);
var $core$$String$Ryu$scaleUp32$ = function(mv, mmShift, acceptBounds, e2) {
	var q = $core$$String$Ryu$log10Pow2(e2);
	var mul = $core$$String$Ryu$pow5Inv(q);
	var i = (((((-e2) | 0) + q) | 0) + ((((61 + $core$$String$Ryu$pow5bits(q)) | 0) - 1) | 0)) | 0;
	var mm = BigInt.asUintN(64, BigInt.asUintN(64, mv - 1n) - mmShift);
	var $fvr = $core$$String$Ryu$mulShift32$(mv, mul, i);
	var $fvp = $core$$String$Ryu$mulShift32$(BigInt.asUintN(64, mv + 2n), mul, i);
	var $fvm = $core$$String$Ryu$mulShift32$(mm, mul, i);
	var $fe10 = q;
	var $facceptBounds = acceptBounds;
	var base = { acceptBounds: $facceptBounds, e10: $fe10, lastRemoved: 0n, vm: $fvm, vmIsTrailingZeros: false, vp: $fvp, vr: $fvr, vrIsTrailingZeros: false };
	seeded$9: {
		$m1$9: {
			var $m0 = $core$$Basics$notEqual$s40dfedd0$(q, 0);
			if ($m0) {
				var $m1 = $core$$Basics$le$s68950b7c$($core$$Basics$$i$Integral$UInt64$idiv$(BigInt.asUintN(64, base.vp - 1n), 10n), $core$$Basics$$i$Integral$UInt64$idiv$(base.vm, 10n));
				break $m1$9;
			} else {
			}
			var $m1 = false;
			break $m1$9;
		}
		if ($m1) {
			var seeded = { ...base, lastRemoved: $core$$Basics$$i$Integral$UInt64$remainderBy$(10n, $core$$String$Ryu$belowUp$(mv, q, e2)) };
			break seeded$9;
		} else {
		}
		var seeded = base;
		break seeded$9;
	}
	var $m4 = 9 < q;
	if ($m4) {
		return seeded;
	} else {
	}
	var $m3 = $core$$Basics$$i$Integral$UInt64$remainderBy$(5n, mv) === 0n;
	if ($m3) {
		return { ...seeded, vrIsTrailingZeros: $core$$String$Ryu$isMultipleOfPowerOf5$(mv, q) };
	} else {
	}
	if (acceptBounds) {
		return { ...seeded, vmIsTrailingZeros: $core$$String$Ryu$isMultipleOfPowerOf5$(mm, q) };
	} else {
	}
	var $m2 = $core$$String$Ryu$isMultipleOfPowerOf5$(BigInt.asUintN(64, mv + 2n), q);
	if ($m2) {
		return { ...seeded, vp: BigInt.asUintN(64, seeded.vp - 1n) };
	} else {
	}
	return seeded;
};
var $core$$String$Ryu$scaleUp32 = F4($core$$String$Ryu$scaleUp32$);
var $core$$String$Ryu$shortest32$ = function(ieeeMantissa, ieeeExponent) {
	$m6$9: {
		var $m0 = ieeeExponent === 0;
		if ($m0) {
			var $m6 = { e2: -151, m2: ieeeMantissa };
			break $m6$9;
		} else {
		}
		var $m6 = { e2: (((((ieeeExponent - 127) | 0) - 23) | 0) - 2) | 0, m2: 8388608n | ieeeMantissa };
		break $m6$9;
	}
	var e2 = $m6.e2;
	var m2 = $m6.m2;
	var acceptBounds = (m2 & 1n) === 0n;
	var mv = BigInt.asUintN(64, 4n * m2);
	mmShift$9: {
		$m2$9: {
			var $m1 = $core$$Basics$notEqual$s36b98e21$(ieeeMantissa, 0n);
			if ($m1) {
				var $m2 = true;
				break $m2$9;
			} else {
			}
			var $m2 = $core$$Basics$le$sc4afa1f7$(ieeeExponent, 1);
			break $m2$9;
		}
		if ($m2) {
			var mmShift = 1n;
			break mmShift$9;
		} else {
		}
		var mmShift = 0n;
		break mmShift$9;
	}
	scaled$9: {
		var $m3 = $core$$Basics$ge$sf0447c9e$(e2, 0);
		if ($m3) {
			var scaled = $core$$String$Ryu$scaleUp32$(mv, mmShift, acceptBounds, e2);
			break scaled$9;
		} else {
		}
		var scaled = $core$$String$Ryu$scaleDown32$(mv, mmShift, acceptBounds, e2);
		break scaled$9;
	}
	shortened$9: {
		$m5$9: {
			var $m4 = scaled.vmIsTrailingZeros;
			if ($m4) {
				var $m5 = true;
				break $m5$9;
			} else {
			}
			var $m5 = scaled.vrIsTrailingZeros;
			break $m5$9;
		}
		if ($m5) {
			var shortened = $core$$String$Ryu$removeExactly(scaled);
			break shortened$9;
		} else {
		}
		var shortened = $core$$String$Ryu$removeQuickly(scaled);
		break shortened$9;
	}
	var $fmantissa = shortened.mantissa;
	var $fexponent = (scaled.e10 + shortened.removed) | 0;
	return { exponent: $fexponent, mantissa: $fmantissa };
};
var $core$$String$Ryu$shortest32 = F2($core$$String$Ryu$shortest32$);
var $core$$Task$andThen$ = function($0, $1) {
	return _TaskPrim_andThen($0, $1);
};
var $core$$Task$andThen = F2($core$$Task$andThen$);
var $app$$Case$foldlHelp$q137$ = function($q138, acc, array, index, len) {
	var $t0$mk0 = function ($q138, $q142) {
		return function($q144) {
			return $q138($q142);
		};
	};
	$t0$0:
	while (true) {
		var $m0 = index < len;
		if ($m0) {
			var $q142 = _Arr_get(array, index);
			var $q143 = acc;
			var $q145 = _TaskPrim_andThen($t0$mk0($q138, $q142), $q143);
			var $q146 = (index + 1) | 0;
			var $temp$$q138 = $q138,
			$temp$acc = $q145,
			$temp$array = array,
			$temp$index = $q146,
			$temp$len = len;
			$q138 = $temp$$q138;
			acc = $temp$acc;
			array = $temp$array;
			index = $temp$index;
			len = $temp$len;
			continue $t0$0;
		} else {
		}
		return acc;
	}
};
var $app$$Case$foldlHelp$q137 = F5($app$$Case$foldlHelp$q137$);
var $core$$Task$bracket$ = function($0, $1, $2) {
	return _TaskPrim_bracket($0, $1, $2);
};
var $core$$Task$bracket = F3($core$$Task$bracket$);
var $core$$Task$concurrent = function($0) {
	return _TaskPrim_concurrent($0);
};
var $core$$Task$fail = function($0) {
	return _TaskPrim_fail($0);
};
var $core$$Task$map$ = function($0, $1) {
	return _TaskPrim_map($0, $1);
};
var $core$$Task$map = F2($core$$Task$map$);
var $core$$Source$next = function(source) {
	return _TaskPrim_map($core$$Array$first, _SourcePrim_next(source));
};
var $core$$Task$map2$ = function($0, $1, $2) {
	return _TaskPrim_map2($0, $1, $2);
};
var $core$$Task$map2 = F3($core$$Task$map2$);
var $core$$Task$onError$ = function($0, $1) {
	return _TaskPrim_onError($0, $1);
};
var $core$$Task$onError = F2($core$$Task$onError$);
var $core$$Task$parallel = function($0) {
	return _TaskPrim_concurrent($0);
};
var $core$$Task$race$ = function($0, $1) {
	return _TaskPrim_race($0, $1);
};
var $core$$Task$race = F2($core$$Task$race$);
var $core$$Task$succeed = function($0) {
	return _TaskPrim_succeed($0);
};
var $core$$Source$deliver$ = function(source, event) {
	return _TaskPrim_andThen(function(taken) {
			if (taken) {
				return _TaskPrim_succeed({  });
			} else {
			}
			return _TaskPrim_fail($core$$Source$Closed);
		}, _SourcePrim_deliver(source, event));
};
var $core$$Source$deliver = F2($core$$Source$deliver$);
var $core$$Task$sequence = function(tasks) {
	var $m1 = _Arr_len(tasks);
	if (!$m1) {
		return _TaskPrim_succeed([  ]);
	} else {
	}
	if ($m1 === 1) {
		var $m0 = $core$$Array$first(tasks);
		if ($m0.$ === 'Just') {
			var task = $m0.a;
			return _TaskPrim_map(function(x) {
					return [ x ];
				}, task);
		} else {
		}
		return _TaskPrim_succeed([  ]);
	} else {
	}
	var n = $m1;
	var half = $core$$Basics$$i$Integral$Int$idiv$(n, 2);
	return _TaskPrim_andThen(function(first) {
			return _TaskPrim_map(function(second) {
					return _Arr_append(first, second);
				}, $core$$Task$sequence($core$$Array$slice$(half, n, tasks)));
		}, $core$$Task$sequence($core$$Array$slice$(0, half, tasks)));
};
var $core$$Task$Context$entries = _TaskPrim_context;
var $core$$Task$Context$foldl$q509$ = function(acc, dict) {
	$t0$0:
	while (true) {
		if (dict.$ === 'RBEmpty_gren_builtin') {
			return acc;
		} else {
		}
		var key = dict.key;
		var left = dict.left;
		var right = dict.right;
		var value = dict.value;
		var $q513 = key;
		var $q514 = value;
		var $q515 = $core$$Task$Context$foldl$q509$(acc, left);
		var $q519 = $core$$Array$pushLast$({ key: $q513, value: $q514 }, $q515);
		var $temp$acc = $q519,
		$temp$dict = right;
		acc = $temp$acc;
		dict = $temp$dict;
		continue $t0$0;
	}
};
var $core$$Task$Context$foldl$q509 = F2($core$$Task$Context$foldl$q509$);
var $core$$Task$Context$foldlHelp$q523$tr$ = function($owner, acc, array, index, len) {
	$t0$0:
	while (true) {
		var $m0 = index < len;
		if ($m0) {
			var $q526 = _Arr_get(array, index);
			var $q527 = acc;
			var $q528 = $core$$Dict$setT$s9bb42c8f$($owner, $q526.key, $q526.value, $q527);
			var $q529 = (index + 1) | 0;
			var $temp$$owner = $owner,
			$temp$acc = $q528,
			$temp$array = array,
			$temp$index = $q529,
			$temp$len = len;
			$owner = $temp$$owner;
			acc = $temp$acc;
			array = $temp$array;
			index = $temp$index;
			len = $temp$len;
			continue $t0$0;
		} else {
		}
		return acc;
	}
};
var $core$$Task$Context$foldlHelp$q523$tr = F5($core$$Task$Context$foldlHelp$q523$tr$);
var $core$$Task$Context$foldlHelp$q523$ = function(acc, array, index, len) {
	return $core$$Task$Context$foldlHelp$q523$tr$(_Dict_owner(), acc, array, index, len);
};
var $core$$Task$Context$foldlHelp$q523 = F4($core$$Task$Context$foldlHelp$q523$);
var $core$$Task$Context$foldl$q520$ = function(acc, array) {
	return $core$$Task$Context$foldlHelp$q523$(acc, array, 0, _Arr_len(array));
};
var $core$$Task$Context$foldl$q520 = F2($core$$Task$Context$foldl$q520$);
var $core$$Task$Context$fromDict = $core$$Task$Context$foldl$q509([  ]);
var $core$$Task$Context$setEntries$ = function($0, $1) {
	return _TaskPrim_withContext($0, $1);
};
var $core$$Task$Context$setEntries = F2($core$$Task$Context$setEntries$);
var $core$$Task$Context$toDict = $core$$Task$Context$foldl$q520($core$$Dict$RBEmpty_gren_builtin);
var $core$$Task$Context$current = _TaskPrim_map($core$$Task$Context$toDict, $core$$Task$Context$entries);
var $core$$Task$Context$get = function(key) {
	return _TaskPrim_map($core$$Dict$get$sa649b667(key), $core$$Task$Context$current);
};
var $core$$Task$Context$with$ = function(fields, task) {
	return _TaskPrim_andThen(function(before) {
			return _TaskPrim_withContext($core$$Task$Context$fromDict($core$$Dict$union$sd38ece56$(fields, $core$$Task$Context$toDict(before))), task);
		}, $core$$Task$Context$entries);
};
var $core$$Task$Context$with = F2($core$$Task$Context$with$);
var $core$$UInt32$fromInt64Wrap = function(n) {
	return Number(BigInt.asIntN(32, n)) >>> 0;
};
var $core$$UInt32$fromInt64 = function(n) {
	var $m1 = n < 0n;
	if ($m1) {
		return 0;
	} else {
	}
	var $m0 = 4294967295n < n;
	if ($m0) {
		return 4294967295;
	} else {
	}
	return $core$$UInt32$fromInt64Wrap(n);
};
var $core$$UInt32$ceiling = function(x) {
	return $core$$UInt32$fromInt64($core$$Int64$ceiling(x));
};
var $core$$UInt32$floor = function(x) {
	return $core$$UInt32$fromInt64($core$$Int64$floor(x));
};
var $core$$UInt32$round = function(x) {
	return $core$$UInt32$fromInt64($core$$Int64$round(x));
};
var $core$$UInt32$toFloat = function(n) {
	return Number(BigInt(n));
};
var $core$$UInt32$toInt = function(n) {
	var $m0 = 2147483647 < n;
	if ($m0) {
		return 2147483647;
	} else {
	}
	return n | 0;
};
var $core$$String$fromUInt32 = function(n) {
	var quotient = $core$$Basics$$i$Integral$UInt32$idiv$(n, 10);
	var digit = $core$$String$fromInt($core$$UInt32$toInt($core$$Basics$$i$Integral$UInt32$remainderBy$(10, n)));
	var $m0 = quotient === 0;
	if ($m0) {
		return digit;
	} else {
	}
	return $core$$String$fromUInt32(quotient) + digit;
};
var $core$$Inspect$$i$Inspect$UInt32$inspect = function(n) {
	return $core$$Inspect$annotated$('UInt32', $core$$String$fromUInt32(n));
};
var $core$$Inspect$$i$Inspect$Array$inspect$s273de89a = function(xs) {
	var $m0 = $core$$Array$isEmpty(xs);
	if ($m0) {
		return '[]';
	} else {
	}
	var $n2 = 'Array ' + $core$$Inspect$arg('UInt32');
	var $n3 = $core$$Inspect$$i$Inspect$UInt32$inspectAnnotation($core$$Inspect$element($core$$Inspect$proxyOf(xs)));
	return $core$$Inspect$annotated$($n2, $core$$Inspect$brackets$(function($n4) {
				return $core$$Inspect$unannotated$($n3, $core$$Inspect$$i$Inspect$UInt32$inspect($n4));
			}, xs));
};
var $core$$UInt32$truncate = function(x) {
	return $core$$UInt32$fromInt64($core$$Int64$truncate(x));
};
var $app$$Case$uint32 = function () {
	var a = $app$$Case$opaque$(0, 4000000000);
	var b = $app$$Case$opaque$(0, 7);
	return [ $app$$Case$row$('UInt32 + - * ', $core$$Inspect$$i$Inspect$Array$inspect$s273de89a([ (a + b) >>> 0, (a - b) >>> 0, Math.imul(a, b) >>> 0, (-b) >>> 0 ])), $app$$Case$row$('UInt32 // remainderBy modBy', $core$$Inspect$$i$Inspect$Array$inspect$s273de89a([ $core$$Basics$$i$Integral$UInt32$idiv$(a, b), $core$$Basics$$i$Integral$UInt32$remainderBy$(b, a), $core$$Basics$$i$Integral$UInt32$modBy$(b, a) ])), $app$$Case$row$('UInt32 == \u003c compare', $core$$Inspect$$i$Inspect$Array$inspect$s3725294c([ a === b, a < b ]) + ' ' + $core$$Inspect$$i$Inspect$Order$inspect($core$$Basics$$i$Ord$UInt32$compare$(a, b))), $app$$Case$row$('UInt32 bitwise', $core$$Inspect$$i$Inspect$Array$inspect$s273de89a([ (a & b) >>> 0, (a | b) >>> 0, (a ^ b) >>> 0, (~a) >>> 0 ])), $app$$Case$row$('UInt32 shifts', $core$$Inspect$$i$Inspect$Array$inspect$s273de89a([ $core$$Bitwise$$i$Bits$UInt32$shiftLeftBy$(3, a), $core$$Bitwise$$i$Bits$UInt32$shiftRightBy$(1, a), $core$$Bitwise$$i$Bits$UInt32$shiftRightZfBy$(28, a) ])), $app$$Case$row$('UInt32 popCount', $core$$Inspect$$i$Inspect$Array$inspect$s481937b7([ $core$$Bitwise$$i$Bits$UInt32$popCount(a), $core$$Bitwise$$i$Bits$UInt32$popCount(b) ])), $app$$Case$row$('UInt32 conversions', $core$$Inspect$$i$Inspect$Array$inspect$s481937b7([ a | 0 ]) + ' ' + $core$$Inspect$$i$Inspect$Float$inspect($core$$UInt32$toFloat(a)) + ' ' + $core$$Inspect$$i$Inspect$UInt32$inspect($core$$UInt32$fromInt64Wrap(BigInt(-1)))), $app$$Case$row$('UInt32 from floats', $core$$Inspect$$i$Inspect$Array$inspect$s273de89a([ $core$$UInt32$round(2.5), $core$$UInt32$floor(2.5), $core$$UInt32$ceiling(2.1), $core$$UInt32$truncate(2.9) ])) ];
}();
var $core$$UInt64$fromInt64 = function(n) {
	var $m0 = n < 0n;
	if ($m0) {
		return 0n;
	} else {
	}
	return BigInt.asUintN(64, n);
};
var $core$$UInt64$fromFloatBelow$ = function(below, x) {
	var $m2 = x !== x;
	if ($m2) {
		return 0n;
	} else {
	}
	var $m1 = $core$$Basics$ge$s1b6f0e92$(x, 1.8446744073709552e19);
	if ($m1) {
		return 18446744073709551615n;
	} else {
	}
	var $m0 = $core$$Basics$ge$s1b6f0e92$(x, 9.223372036854776e18);
	if ($m0) {
		return BigInt.asUintN(64, BigInt(Math.trunc(x - 1.8446744073709552e19)));
	} else {
	}
	return $core$$UInt64$fromInt64(below(x));
};
var $core$$UInt64$fromFloatBelow = F2($core$$UInt64$fromFloatBelow$);
var $core$$UInt64$ceiling = function(x) {
	return $core$$UInt64$fromFloatBelow$($core$$Int64$ceiling, x);
};
var $core$$UInt64$floor = function(x) {
	return $core$$UInt64$fromFloatBelow$($core$$Int64$floor, x);
};
var $core$$UInt64$fromIntWrap = function(n) {
	return BigInt.asUintN(64, BigInt(n));
};
var $app$$Case$int64 = function () {
	var a = $app$$Case$opaque$(0, 9000000000n);
	var b = $app$$Case$opaque$(0, -3n);
	return [ $app$$Case$row$('Int64 + - * negate', $core$$Inspect$$i$Inspect$Array$inspect$s4caf42f8([ BigInt.asIntN(64, a + b), BigInt.asIntN(64, a - b), BigInt.asIntN(64, a * b), BigInt.asIntN(64, -a) ])), $app$$Case$row$('Int64 // remainderBy modBy', $core$$Inspect$$i$Inspect$Array$inspect$s4caf42f8([ $core$$Basics$$i$Integral$Int64$idiv$(a, b), $core$$Basics$$i$Integral$Int64$remainderBy$(b, a), $core$$Basics$$i$Integral$Int64$modBy$(b, a) ])), $app$$Case$row$('Int64 == \u003c compare', $core$$Inspect$$i$Inspect$Array$inspect$s3725294c([ a === b, a < b ]) + ' ' + $core$$Inspect$$i$Inspect$Order$inspect($core$$Basics$$i$Ord$Int64$compare$(a, b))), $app$$Case$row$('Int64 bitwise', $core$$Inspect$$i$Inspect$Array$inspect$s4caf42f8([ a & b, a | b, a ^ b, ~a ])), $app$$Case$row$('Int64 shifts', $core$$Inspect$$i$Inspect$Array$inspect$s4caf42f8([ $core$$Bitwise$$i$Bits$Int64$shiftLeftBy$(3, a), $core$$Bitwise$$i$Bits$Int64$shiftRightBy$(1, b), $core$$Bitwise$$i$Bits$Int64$shiftRightZfBy$(60, b) ])), $app$$Case$row$('Int64 popCount', $core$$Inspect$$i$Inspect$Array$inspect$s481937b7([ $core$$Bitwise$$i$Bits$Int64$popCount(a), $core$$Bitwise$$i$Bits$Int64$popCount(b) ])), $app$$Case$row$('Int64 conversions', $core$$Inspect$$i$Inspect$Array$inspect$s481937b7([ $core$$Int64$toInt(a), Number(BigInt.asIntN(32, a)) ]) + ' ' + $core$$Inspect$$i$Inspect$Int64$inspect(BigInt(-5)) + ' ' + $core$$Inspect$$i$Inspect$Float$inspect(Number(a))), $app$$Case$row$('Int64 from floats', $core$$Inspect$$i$Inspect$Array$inspect$s4caf42f8([ $core$$Int64$round(2.5), $core$$Int64$floor(-(2.5)), $core$$Int64$ceiling(2.1), $core$$Int64$truncate(-(2.9)) ])), $app$$Case$row$('Int64 from unsigned', $core$$Inspect$$i$Inspect$Array$inspect$s4caf42f8([ BigInt(-1 >>> 0), BigInt.asIntN(64, $core$$UInt64$fromIntWrap(-1)) ])) ];
}();
var $core$$UInt64$round = function(x) {
	return $core$$UInt64$fromFloatBelow$($core$$Int64$round, x);
};
var $core$$UInt64$toIntWrap = function(n) {
	return Number(BigInt.asUintN(32, n)) | 0;
};
var $core$$UInt64$toInt = function(n) {
	var $m0 = 2147483647n < n;
	if ($m0) {
		return 2147483647;
	} else {
	}
	return $core$$UInt64$toIntWrap(n);
};
var $core$$String$fromUInt64 = function(n) {
	var quotient = $core$$Basics$$i$Integral$UInt64$idiv$(n, 10n);
	var digit = $core$$String$fromInt($core$$UInt64$toInt($core$$Basics$$i$Integral$UInt64$remainderBy$(10n, n)));
	var $m0 = quotient === 0n;
	if ($m0) {
		return digit;
	} else {
	}
	return $core$$String$fromUInt64(quotient) + digit;
};
var $core$$Inspect$$i$Inspect$UInt64$inspect = function(n) {
	return $core$$Inspect$annotated$('UInt64', $core$$String$fromUInt64(n));
};
var $core$$Inspect$$i$Inspect$Array$inspect$sdfe1f977 = function(xs) {
	var $m0 = $core$$Array$isEmpty(xs);
	if ($m0) {
		return '[]';
	} else {
	}
	var $n2 = 'Array ' + $core$$Inspect$arg('UInt64');
	var $n3 = $core$$Inspect$$i$Inspect$UInt64$inspectAnnotation($core$$Inspect$element($core$$Inspect$proxyOf(xs)));
	return $core$$Inspect$annotated$($n2, $core$$Inspect$brackets$(function($n4) {
				return $core$$Inspect$unannotated$($n3, $core$$Inspect$$i$Inspect$UInt64$inspect($n4));
			}, xs));
};
var $core$$String$Ryu$decimal32 = function(f) {
	var bits = BigInt(_Float_bits32(f));
	var ieeeExponent = $core$$UInt64$toInt($core$$Bitwise$$i$Bits$UInt64$shiftRightZfBy$(23, bits) & 255n);
	var ieeeMantissa = bits & 8388607n;
	return $core$$String$Ryu$shortest32$(ieeeMantissa, ieeeExponent);
};
var $core$$String$fromFloat32 = function(number) {
	var $m5 = number !== number;
	if ($m5) {
		return 'NaN';
	} else {
	}
	var $m4 = (number === Infinity) || (number === (-(Infinity)));
	if ($m4) {
		var $m0 = $core$$Basics$lt$sf1c802d5$(number, 0.0);
		if ($m0) {
			return '-Infinity';
		} else {
		}
		return 'Infinity';
	} else {
	}
	var $m3 = $core$$Basics$$i$Eq$Float32$eq$(number, 0.0);
	if ($m3) {
		return '0.0';
	} else {
	}
	var $m2 = $core$$String$Ryu$decimal32(number);
	var exponent = $m2.exponent;
	var mantissa = $m2.mantissa;
	sign$9: {
		var $m1 = $core$$Basics$lt$sf1c802d5$(number, 0.0);
		if ($m1) {
			var sign = '-';
			break sign$9;
		} else {
		}
		var sign = '';
		break sign$9;
	}
	var digits = $core$$String$fromUInt64(mantissa);
	return $core$$String$place$(sign, digits, (((exponent + $core$$String$count(digits)) | 0) - 1) | 0);
};
var $core$$Inspect$float32Digits = function(f) {
	var $m3 = f !== f;
	if ($m3) {
		return 'nan';
	} else {
	}
	var $m2 = (f === Infinity) || (f === (-(Infinity)));
	if ($m2) {
		var $m0 = $core$$Basics$lt$sf1c802d5$(f, 0.0);
		if ($m0) {
			return '-infinity';
		} else {
		}
		return 'infinity';
	} else {
	}
	var $m1 = $core$$Inspect$isNegativeZero32(f);
	if ($m1) {
		return '-0.0';
	} else {
	}
	return $core$$String$fromFloat32(f);
};
var $core$$Inspect$$i$Inspect$Float32$inspect = function(f) {
	$m1$9: {
		var $m0 = f !== f;
		if ($m0) {
			var $m1 = true;
			break $m1$9;
		} else {
		}
		var $m1 = (f === Infinity) || (f === (-(Infinity)));
		break $m1$9;
	}
	if ($m1) {
		return $core$$Inspect$float32Digits(f);
	} else {
	}
	return $core$$Inspect$annotated$('Float32', $core$$Inspect$float32Digits(f));
};
var $core$$Inspect$$i$Inspect$Array$inspect$s979fbdfb = function(xs) {
	var $m0 = $core$$Array$isEmpty(xs);
	if ($m0) {
		return '[]';
	} else {
	}
	var $n2 = 'Array ' + $core$$Inspect$arg('Float32');
	var $n3 = $core$$Inspect$$i$Inspect$Float32$inspectAnnotation($core$$Inspect$element($core$$Inspect$proxyOf(xs)));
	return $core$$Inspect$annotated$($n2, $core$$Inspect$brackets$(function($n4) {
				return $core$$Inspect$unannotated$($n3, $core$$Inspect$$i$Inspect$Float32$inspect($n4));
			}, xs));
};
var $app$$Case$float32 = function () {
	var a = Math.fround(7.5);
	var b = Math.fround(-(2.0));
	return [ $app$$Case$row$('Float32 + - * negate /', $core$$Inspect$$i$Inspect$Array$inspect$s979fbdfb([ Math.fround(a + b), Math.fround(a - b), Math.fround(a * b), -a, Math.fround(a / b) ])), $app$$Case$row$('Float32 == \u003c compare', $core$$Inspect$$i$Inspect$Array$inspect$s3725294c([ $core$$Basics$$i$Eq$Float32$eq$(a, b), $core$$Basics$lt$sf1c802d5$(a, b) ]) + ' ' + $core$$Inspect$$i$Inspect$Order$inspect($core$$Basics$$i$Ord$Float32$compare$(a, b))), $app$$Case$row$('Float32 isNaN isInfinite', $core$$Inspect$$i$Inspect$Array$inspect$s3725294c([ Math.fround(Math.fround(a / Math.fround(0.0)) - Math.fround(a / Math.fround(0.0))) !== Math.fround(Math.fround(a / Math.fround(0.0)) - Math.fround(a / Math.fround(0.0))), (Math.fround(a / Math.fround(0.0)) === Infinity) || (Math.fround(a / Math.fround(0.0)) === (-(Infinity))) ])), $app$$Case$row$('Float32 conversions', $core$$Inspect$$i$Inspect$Float$inspect(Math.fround(0.1)) + ' ' + $core$$Inspect$$i$Inspect$UInt32$inspect(_Float_bits32(a)) + ' ' + $core$$Inspect$$i$Inspect$Float32$inspect(_Float_fromBits32(_Float_bits32(b)))), $app$$Case$row$('Float32 strings', $core$$String$fromFloat32(Math.fround(0.1))) ];
}();
var $core$$UInt64$truncate = function(x) {
	return $core$$UInt64$fromFloatBelow$($core$$Int64$truncate, x);
};
var $app$$Case$uint64 = function () {
	var a = $app$$Case$opaque$(0, 18000000000000000000n);
	var b = $app$$Case$opaque$(0, 7n);
	return [ $app$$Case$row$('UInt64 + - * ', $core$$Inspect$$i$Inspect$Array$inspect$sdfe1f977([ BigInt.asUintN(64, a + b), BigInt.asUintN(64, a - b), BigInt.asUintN(64, a * b), BigInt.asUintN(64, -b) ])), $app$$Case$row$('UInt64 // remainderBy modBy', $core$$Inspect$$i$Inspect$Array$inspect$sdfe1f977([ $core$$Basics$$i$Integral$UInt64$idiv$(a, b), $core$$Basics$$i$Integral$UInt64$remainderBy$(b, a), $core$$Basics$$i$Integral$UInt64$modBy$(b, a) ])), $app$$Case$row$('UInt64 == \u003c compare', $core$$Inspect$$i$Inspect$Array$inspect$s3725294c([ a === b, a < b ]) + ' ' + $core$$Inspect$$i$Inspect$Order$inspect($core$$Basics$$i$Ord$UInt64$compare$(a, b))), $app$$Case$row$('UInt64 bitwise', $core$$Inspect$$i$Inspect$Array$inspect$sdfe1f977([ a & b, a | b, a ^ b, BigInt.asUintN(64, ~a) ])), $app$$Case$row$('UInt64 shifts', $core$$Inspect$$i$Inspect$Array$inspect$sdfe1f977([ $core$$Bitwise$$i$Bits$UInt64$shiftLeftBy$(3, a), $core$$Bitwise$$i$Bits$UInt64$shiftRightBy$(1, a), $core$$Bitwise$$i$Bits$UInt64$shiftRightZfBy$(60, a) ])), $app$$Case$row$('UInt64 popCount', $core$$Inspect$$i$Inspect$Array$inspect$s481937b7([ $core$$Bitwise$$i$Bits$UInt64$popCount(a), $core$$Bitwise$$i$Bits$UInt64$popCount(b) ])), $app$$Case$row$('UInt64 conversions', $core$$Inspect$$i$Inspect$Array$inspect$s481937b7([ $core$$UInt64$toIntWrap(a) ]) + ' ' + $core$$Inspect$$i$Inspect$Float$inspect(Number(a)) + ' ' + $core$$Inspect$$i$Inspect$UInt64$inspect(BigInt(5)) + ' ' + $core$$Inspect$$i$Inspect$UInt64$inspect(BigInt.asUintN(64, BigInt(-1)))), $app$$Case$row$('UInt64 from floats', $core$$Inspect$$i$Inspect$Array$inspect$sdfe1f977([ $core$$UInt64$round(2.5), $core$$UInt64$floor(2.5), $core$$UInt64$ceiling(2.1), $core$$UInt64$truncate(2.9) ])) ];
}();
var $core$$UInt8$fromInt = function(n) {
	var $m1 = n < 0;
	if ($m1) {
		return 0;
	} else {
	}
	var $m0 = 255 < n;
	if ($m0) {
		return 255;
	} else {
	}
	return n & 255;
};
var $core$$UInt8$toInt = function($0) {
	return $0;
};
var $app$$Case$narrowed = function () {
	var words = _ArrayPrim_trFromArray($core$$Array$map$($core$$Int64$fromInt, [ 321, 322, -1, 511 ]));
	var $q129 = $core$$Array$Builder$empty(4);
	var $n0 = $core$$UInt8$fromInt(7);
	var seven = _ArrayPrim_trPush($q129, $n0);
	return [ $core$$Array$map$($core$$UInt8$toInt, _ArrayPrim_trToArray(_ArrayPrim_trAppendNarrowed(seven, words, 0, 4))), $core$$Array$map$($core$$UInt8$toInt, _ArrayPrim_trToArray(function () {
				var $n1 = $core$$Array$Builder$empty(2);
				return _ArrayPrim_trAppendNarrowed($n1, words, -3, 2);
			}())), $core$$Array$map$($core$$UInt8$toInt, _ArrayPrim_trToArray(function () {
				var $n2 = $core$$Array$Builder$empty(2);
				return _ArrayPrim_trAppendNarrowed($n2, words, 3, 1);
			}())) ];
}();
var $app$$Case$utf8s = $core$$Array$map$($core$$UInt8$toInt, _ArrayPrim_trToArray(function () {
			var $q147 = [ 65, 233, 8364, 128512, 55296, -1, 1114112 ];
			var $q149 = $core$$Array$Builder$empty(4);
			return $app$$Case$foldlHelp$q152$($q149, $q147, 0, _Arr_len($q147));
		}()));
var $core$$Unicode$Grapheme$isBoundary = function($0) {
	var bits = $0.a;
	return (bits & 4096) === 4096;
};
var $core$$Unicode$Grapheme$start = { $: 'State', a: 128 };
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
var $core$$Unicode$Lookup$asciiDelta$ = function(code, run) {
	$m1$9: {
		var $m0 = $core$$Basics$ge$sf0447c9e$(code, run.lo);
		if ($m0) {
			var $m1 = $core$$Basics$le$sc4afa1f7$(code, run.hi);
			break $m1$9;
		} else {
		}
		var $m1 = false;
		break $m1$9;
	}
	if ($m1) {
		return run.delta;
	} else {
	}
	return 0;
};
var $core$$Unicode$Lookup$asciiDelta = F2($core$$Unicode$Lookup$asciiDelta$);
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
var $core$$Unicode$Lookup$expansion$ = function(code, keys, values) {
	var i = $core$$Unicode$Lookup$halve$(code, keys, 1, 0, (_Arr_len(keys) - 1) | 0);
	var $m0 = i < 0;
	if ($m0) {
		return $core$$Maybe$Nothing;
	} else {
	}
	return $core$$Array$get$(i, values);
};
var $core$$Unicode$Lookup$expansion = F3($core$$Unicode$Lookup$expansion$);
var $core$$Unicode$Lookup$inRanges$ = function(code, table) {
	return $core$$Basics$ge$sf0447c9e$($core$$Unicode$Lookup$halve$(code, table, 2, 0, ($core$$Basics$$i$Integral$Int$idiv$(_Arr_len(table), 2) - 1) | 0), 0);
};
var $core$$Unicode$Lookup$inRanges = F2($core$$Unicode$Lookup$inRanges$);
var $core$$Unicode$Lookup$runValue$ = function(code, table) {
	var run = $core$$Unicode$Lookup$halve$(code, table, 3, 0, ($core$$Basics$$i$Integral$Int$idiv$(_Arr_len(table), 3) - 1) | 0);
	var $m3 = run < 0;
	if ($m3) {
		return 0;
	} else {
	}
	var $n0 = (Math.imul(run, 3) + 2) | 0;
	var $n1 = _Arr_len(table);
	$n2$9: {
		var $m0 = $n0 < 0;
		if ($m0) {
			var $n2 = ($n1 + $n0) | 0;
			break $n2$9;
		} else {
		}
		var $n2 = $n0;
		break $n2$9;
	}
	$m2$9: {
		var $m1 = $n2 < 0;
		if ($m1) {
			var $m2 = true;
			break $m2$9;
		} else {
		}
		var $m2 = !($n2 < $n1);
		break $m2$9;
	}
	if ($m2) {
		return 0;
	} else {
	}
	var $n3 = _Arr_get(table, $n2);
	return $n3;
};
var $core$$Unicode$Lookup$runValue = F2($core$$Unicode$Lookup$runValue$);
var $core$$Unicode$Tables$graphemeClasses = { control: 1, cr: 2, extend: 4, gcbMask: 15, hangulL: 9, hangulLv: 12, hangulLvt: 13, hangulT: 11, hangulV: 10, incbConsonant: 32, incbExtend: 64, incbLinker: 96, incbMask: 96, lf: 3, other: 0, pictographic: 16, prepend: 7, regionalIndicator: 6, spacingMark: 8, zwj: 5 };
var $core$$Unicode$Grapheme$advance$ = function(bits, _class) {
	var classes = $core$$Unicode$Tables$graphemeClasses;
	var _this = _class & classes.gcbMask;
	var incb = _class & classes.incbMask;
	var pictographic = bits & 1536;
	var linked = bits & 2048;
	oddIndicators$9: {
		$m1$9: {
			var $m0 = _this === classes.regionalIndicator;
			if ($m0) {
				var $m1 = (bits & 256) === 0;
				break $m1$9;
			} else {
			}
			var $m1 = false;
			break $m1$9;
		}
		if ($m1) {
			var oddIndicators = 256;
			break oddIndicators$9;
		} else {
		}
		var oddIndicators = 0;
		break oddIndicators$9;
	}
	nextPictographic$9: {
		var $m6 = (_class & classes.pictographic) === classes.pictographic;
		if ($m6) {
			var nextPictographic = 512;
			break nextPictographic$9;
		} else {
		}
		$m5$9: {
			var $m2 = pictographic === 512;
			if ($m2) {
				var $m5 = _this === classes.extend;
				break $m5$9;
			} else {
			}
			var $m5 = false;
			break $m5$9;
		}
		if ($m5) {
			var nextPictographic = 512;
			break nextPictographic$9;
		} else {
		}
		$m4$9: {
			var $m3 = pictographic === 512;
			if ($m3) {
				var $m4 = _this === classes.zwj;
				break $m4$9;
			} else {
			}
			var $m4 = false;
			break $m4$9;
		}
		if ($m4) {
			var nextPictographic = 1024;
			break nextPictographic$9;
		} else {
		}
		var nextPictographic = 0;
		break nextPictographic$9;
	}
	nextLinked$9: {
		var $m8 = incb === classes.incbLinker;
		if ($m8) {
			var nextLinked = 2048;
			break nextLinked$9;
		} else {
		}
		var $m7 = incb === classes.incbExtend;
		if ($m7) {
			var nextLinked = linked;
			break nextLinked$9;
		} else {
		}
		var nextLinked = 0;
		break nextLinked$9;
	}
	return nextLinked | (nextPictographic | (oddIndicators | _class));
};
var $core$$Unicode$Grapheme$advance = F2($core$$Unicode$Grapheme$advance$);
var $core$$Unicode$Grapheme$breaks$ = function(bits, _class) {
	var $m30 = (bits & 128) === 128;
	if ($m30) {
		return true;
	} else {
	}
	var classes = $core$$Unicode$Tables$graphemeClasses;
	var _this = _class & classes.gcbMask;
	var before = bits & classes.gcbMask;
	$m29$9: {
		var $m0 = before === classes.cr;
		if ($m0) {
			var $m29 = _this === classes.lf;
			break $m29$9;
		} else {
		}
		var $m29 = false;
		break $m29$9;
	}
	if ($m29) {
		return false;
	} else {
	}
	$m28$9: {
		var $m2 = before === classes.control;
		if ($m2) {
			var $m28 = true;
			break $m28$9;
		} else {
		}
		var $m1 = before === classes.cr;
		if ($m1) {
			var $m28 = true;
			break $m28$9;
		} else {
		}
		var $m28 = before === classes.lf;
		break $m28$9;
	}
	if ($m28) {
		return true;
	} else {
	}
	$m27$9: {
		var $m4 = _this === classes.control;
		if ($m4) {
			var $m27 = true;
			break $m27$9;
		} else {
		}
		var $m3 = _this === classes.cr;
		if ($m3) {
			var $m27 = true;
			break $m27$9;
		} else {
		}
		var $m27 = _this === classes.lf;
		break $m27$9;
	}
	if ($m27) {
		return true;
	} else {
	}
	$m26$9: {
		var $m8 = before === classes.hangulL;
		if ($m8) {
			var $m7 = _this === classes.hangulL;
			if ($m7) {
				var $m26 = true;
				break $m26$9;
			} else {
			}
			var $m6 = _this === classes.hangulV;
			if ($m6) {
				var $m26 = true;
				break $m26$9;
			} else {
			}
			var $m5 = _this === classes.hangulLv;
			if ($m5) {
				var $m26 = true;
				break $m26$9;
			} else {
			}
			var $m26 = _this === classes.hangulLvt;
			break $m26$9;
		} else {
		}
		var $m26 = false;
		break $m26$9;
	}
	if ($m26) {
		return false;
	} else {
	}
	$m25$9: {
		$m11$9: {
			var $m9 = before === classes.hangulLv;
			if ($m9) {
				var $m11 = true;
				break $m11$9;
			} else {
			}
			var $m11 = before === classes.hangulV;
			break $m11$9;
		}
		if ($m11) {
			var $m10 = _this === classes.hangulV;
			if ($m10) {
				var $m25 = true;
				break $m25$9;
			} else {
			}
			var $m25 = _this === classes.hangulT;
			break $m25$9;
		} else {
		}
		var $m25 = false;
		break $m25$9;
	}
	if ($m25) {
		return false;
	} else {
	}
	$m24$9: {
		$m13$9: {
			var $m12 = before === classes.hangulLvt;
			if ($m12) {
				var $m13 = true;
				break $m13$9;
			} else {
			}
			var $m13 = before === classes.hangulT;
			break $m13$9;
		}
		if ($m13) {
			var $m24 = _this === classes.hangulT;
			break $m24$9;
		} else {
		}
		var $m24 = false;
		break $m24$9;
	}
	if ($m24) {
		return false;
	} else {
	}
	$m23$9: {
		var $m14 = _this === classes.extend;
		if ($m14) {
			var $m23 = true;
			break $m23$9;
		} else {
		}
		var $m23 = _this === classes.zwj;
		break $m23$9;
	}
	if ($m23) {
		return false;
	} else {
	}
	var $m22 = _this === classes.spacingMark;
	if ($m22) {
		return false;
	} else {
	}
	var $m21 = before === classes.prepend;
	if ($m21) {
		return false;
	} else {
	}
	$m20$9: {
		var $m15 = (bits & 2048) === 2048;
		if ($m15) {
			var $m20 = (_class & classes.incbMask) === classes.incbConsonant;
			break $m20$9;
		} else {
		}
		var $m20 = false;
		break $m20$9;
	}
	if ($m20) {
		return false;
	} else {
	}
	$m19$9: {
		var $m16 = (bits & 1536) === 1024;
		if ($m16) {
			var $m19 = (_class & classes.pictographic) === classes.pictographic;
			break $m19$9;
		} else {
		}
		var $m19 = false;
		break $m19$9;
	}
	if ($m19) {
		return false;
	} else {
	}
	$m18$9: {
		var $m17 = _this === classes.regionalIndicator;
		if ($m17) {
			var $m18 = (bits & 256) === 256;
			break $m18$9;
		} else {
		}
		var $m18 = false;
		break $m18$9;
	}
	if ($m18) {
		return false;
	} else {
	}
	return true;
};
var $core$$Unicode$Grapheme$breaks = F2($core$$Unicode$Grapheme$breaks$);
var $core$$Unicode$Tables$graphemeControlAscii = { w0: -9217, w1: 0, w2: 0, w3: -2147483648 };
var $core$$Unicode$Tables$graphemeHangul = { hi: 55203, lo: 44032, step: 28 };
var $core$$Unicode$Tables$graphemeRanges = [ 0, 9, 1, 10, 10, 3, 11, 12, 1, 13, 13, 2, 14, 31, 1, 127, 159, 1, 169, 169, 16, 173, 173, 1, 174, 174, 16, 768, 879, 68, 1155, 1161, 68, 1425, 1469, 68, 1471, 1471, 68, 1473, 1474, 68, 1476, 1477, 68, 1479, 1481, 68, 1536, 1541, 7, 1552, 1562, 68, 1564, 1564, 1, 1611, 1631, 68, 1648, 1648, 68, 1750, 1756, 68, 1757, 1757, 7, 1759, 1764, 68, 1767, 1768, 68, 1770, 1773, 68, 1807, 1807, 7, 1809, 1809, 68, 1840, 1866, 68, 1958, 1968, 68, 2027, 2035, 68, 2045, 2045, 68, 2070, 2073, 68, 2075, 2083, 68, 2085, 2087, 68, 2089, 2093, 68, 2137, 2139, 68, 2192, 2193, 7, 2199, 2207, 68, 2250, 2273, 68, 2274, 2274, 7, 2275, 2306, 68, 2307, 2307, 8, 2325, 2361, 32, 2362, 2362, 68, 2363, 2363, 8, 2364, 2364, 68, 2366, 2368, 8, 2369, 2376, 68, 2377, 2380, 8, 2381, 2381, 100, 2382, 2383, 8, 2385, 2391, 68, 2392, 2399, 32, 2402, 2403, 68, 2424, 2431, 32, 2433, 2433, 68, 2434, 2435, 8, 2453, 2472, 32, 2474, 2480, 32, 2482, 2482, 32, 2486, 2489, 32, 2492, 2492, 68, 2494, 2494, 68, 2495, 2496, 8, 2497, 2500, 68, 2503, 2504, 8, 2507, 2508, 8, 2509, 2509, 100, 2519, 2519, 68, 2524, 2525, 32, 2527, 2527, 32, 2530, 2531, 68, 2544, 2545, 32, 2558, 2558, 68, 2561, 2562, 68, 2563, 2563, 8, 2620, 2620, 68, 2622, 2624, 8, 2625, 2626, 68, 2631, 2632, 68, 2635, 2637, 68, 2641, 2641, 68, 2672, 2673, 68, 2677, 2677, 68, 2689, 2690, 68, 2691, 2691, 8, 2709, 2728, 32, 2730, 2736, 32, 2738, 2739, 32, 2741, 2745, 32, 2748, 2748, 68, 2750, 2752, 8, 2753, 2757, 68, 2759, 2760, 68, 2761, 2761, 8, 2763, 2764, 8, 2765, 2765, 100, 2786, 2787, 68, 2809, 2809, 32, 2810, 2815, 68, 2817, 2817, 68, 2818, 2819, 8, 2837, 2856, 32, 2858, 2864, 32, 2866, 2867, 32, 2869, 2873, 32, 2876, 2876, 68, 2878, 2879, 68, 2880, 2880, 8, 2881, 2884, 68, 2887, 2888, 8, 2891, 2892, 8, 2893, 2893, 100, 2899, 2903, 68, 2908, 2909, 32, 2911, 2911, 32, 2914, 2915, 68, 2929, 2929, 32, 2946, 2946, 68, 3006, 3006, 68, 3007, 3007, 8, 3008, 3008, 68, 3009, 3010, 8, 3014, 3016, 8, 3018, 3020, 8, 3021, 3021, 68, 3031, 3031, 68, 3072, 3072, 68, 3073, 3075, 8, 3076, 3076, 68, 3093, 3112, 32, 3114, 3129, 32, 3132, 3132, 68, 3134, 3136, 68, 3137, 3140, 8, 3142, 3144, 68, 3146, 3148, 68, 3149, 3149, 100, 3157, 3158, 68, 3160, 3162, 32, 3170, 3171, 68, 3201, 3201, 68, 3202, 3203, 8, 3260, 3260, 68, 3262, 3262, 8, 3263, 3264, 68, 3265, 3265, 8, 3266, 3266, 68, 3267, 3268, 8, 3270, 3272, 68, 3274, 3277, 68, 3285, 3286, 68, 3298, 3299, 68, 3315, 3315, 8, 3328, 3329, 68, 3330, 3331, 8, 3349, 3386, 32, 3387, 3388, 68, 3390, 3390, 68, 3391, 3392, 8, 3393, 3396, 68, 3398, 3400, 8, 3402, 3404, 8, 3405, 3405, 100, 3406, 3406, 7, 3415, 3415, 68, 3426, 3427, 68, 3457, 3457, 68, 3458, 3459, 8, 3530, 3530, 68, 3535, 3535, 68, 3536, 3537, 8, 3538, 3540, 68, 3542, 3542, 68, 3544, 3550, 8, 3551, 3551, 68, 3570, 3571, 8, 3633, 3633, 68, 3635, 3635, 8, 3636, 3642, 68, 3655, 3662, 68, 3761, 3761, 68, 3763, 3763, 8, 3764, 3772, 68, 3784, 3790, 68, 3864, 3865, 68, 3893, 3893, 68, 3895, 3895, 68, 3897, 3897, 68, 3902, 3903, 8, 3953, 3966, 68, 3967, 3967, 8, 3968, 3972, 68, 3974, 3975, 68, 3981, 3991, 68, 3993, 4028, 68, 4038, 4038, 68, 4096, 4138, 32, 4141, 4144, 68, 4145, 4145, 8, 4146, 4151, 68, 4153, 4153, 100, 4154, 4154, 68, 4155, 4156, 8, 4157, 4158, 68, 4159, 4159, 32, 4176, 4181, 32, 4182, 4183, 8, 4184, 4185, 68, 4186, 4189, 32, 4190, 4192, 68, 4193, 4193, 32, 4197, 4198, 32, 4206, 4208, 32, 4209, 4212, 68, 4213, 4225, 32, 4226, 4226, 68, 4228, 4228, 8, 4229, 4230, 68, 4237, 4237, 68, 4238, 4238, 32, 4253, 4253, 68, 4352, 4447, 9, 4448, 4519, 10, 4520, 4607, 11, 4957, 4959, 68, 5906, 5909, 68, 5938, 5940, 68, 5970, 5971, 68, 6002, 6003, 68, 6016, 6067, 32, 6068, 6069, 68, 6070, 6070, 8, 6071, 6077, 68, 6078, 6085, 8, 6086, 6086, 68, 6087, 6088, 8, 6089, 6097, 68, 6098, 6098, 100, 6099, 6099, 68, 6109, 6109, 68, 6155, 6157, 68, 6158, 6158, 1, 6159, 6159, 68, 6277, 6278, 68, 6313, 6313, 68, 6432, 6434, 68, 6435, 6438, 8, 6439, 6440, 68, 6441, 6443, 8, 6448, 6449, 8, 6450, 6450, 68, 6451, 6456, 8, 6457, 6459, 68, 6679, 6680, 68, 6681, 6682, 8, 6683, 6683, 68, 6688, 6740, 32, 6741, 6741, 8, 6742, 6742, 68, 6743, 6743, 8, 6744, 6750, 68, 6752, 6752, 100, 6754, 6754, 68, 6757, 6764, 68, 6765, 6770, 8, 6771, 6780, 68, 6783, 6783, 68, 6832, 6896, 68, 6912, 6915, 68, 6916, 6916, 8, 6923, 6924, 32, 6931, 6963, 32, 6964, 6973, 68, 6974, 6977, 8, 6978, 6979, 68, 6980, 6980, 100, 6981, 6988, 32, 7019, 7027, 68, 7040, 7041, 68, 7042, 7042, 8, 7043, 7072, 32, 7073, 7073, 8, 7074, 7077, 68, 7078, 7079, 8, 7080, 7082, 68, 7083, 7083, 100, 7084, 7085, 68, 7086, 7087, 32, 7099, 7101, 32, 7142, 7142, 68, 7143, 7143, 8, 7144, 7145, 68, 7146, 7148, 8, 7149, 7149, 68, 7150, 7150, 8, 7151, 7155, 68, 7204, 7211, 8, 7212, 7219, 68, 7220, 7221, 8, 7222, 7223, 68, 7376, 7378, 68, 7380, 7392, 68, 7393, 7393, 8, 7394, 7400, 68, 7405, 7405, 68, 7412, 7412, 68, 7413, 7414, 96, 7415, 7415, 8, 7416, 7417, 68, 7616, 7679, 68, 8203, 8203, 1, 8204, 8204, 4, 8205, 8205, 69, 8206, 8207, 1, 8232, 8238, 1, 8252, 8252, 16, 8265, 8265, 16, 8288, 8303, 1, 8400, 8432, 68, 8482, 8482, 16, 8505, 8505, 16, 8596, 8601, 16, 8617, 8618, 16, 8986, 8987, 16, 9000, 9000, 16, 9167, 9167, 16, 9193, 9203, 16, 9208, 9210, 16, 9410, 9410, 16, 9642, 9643, 16, 9654, 9654, 16, 9664, 9664, 16, 9723, 9726, 16, 9728, 9732, 16, 9742, 9742, 16, 9745, 9745, 16, 9748, 9749, 16, 9752, 9752, 16, 9757, 9757, 16, 9760, 9760, 16, 9762, 9763, 16, 9766, 9766, 16, 9770, 9770, 16, 9774, 9775, 16, 9784, 9786, 16, 9792, 9792, 16, 9794, 9794, 16, 9800, 9811, 16, 9823, 9824, 16, 9827, 9827, 16, 9829, 9830, 16, 9832, 9832, 16, 9851, 9851, 16, 9854, 9855, 16, 9874, 9879, 16, 9881, 9881, 16, 9883, 9884, 16, 9888, 9889, 16, 9895, 9895, 16, 9898, 9899, 16, 9904, 9905, 16, 9917, 9918, 16, 9924, 9925, 16, 9928, 9928, 16, 9934, 9935, 16, 9937, 9937, 16, 9939, 9940, 16, 9961, 9962, 16, 9968, 9973, 16, 9975, 9978, 16, 9981, 9981, 16, 9986, 9986, 16, 9989, 9989, 16, 9992, 9997, 16, 9999, 9999, 16, 10002, 10002, 16, 10004, 10004, 16, 10006, 10006, 16, 10013, 10013, 16, 10017, 10017, 16, 10024, 10024, 16, 10035, 10036, 16, 10052, 10052, 16, 10055, 10055, 16, 10060, 10060, 16, 10062, 10062, 16, 10067, 10069, 16, 10071, 10071, 16, 10083, 10084, 16, 10133, 10135, 16, 10145, 10145, 16, 10160, 10160, 16, 10175, 10175, 16, 10548, 10549, 16, 11013, 11015, 16, 11035, 11036, 16, 11088, 11088, 16, 11093, 11093, 16, 11503, 11505, 68, 11647, 11647, 68, 11744, 11775, 68, 12330, 12335, 68, 12336, 12336, 16, 12349, 12349, 16, 12441, 12442, 68, 12951, 12951, 16, 12953, 12953, 16, 42607, 42610, 68, 42612, 42621, 68, 42654, 42655, 68, 42736, 42737, 68, 43010, 43010, 68, 43014, 43014, 68, 43019, 43019, 68, 43043, 43044, 8, 43045, 43046, 68, 43047, 43047, 8, 43052, 43052, 68, 43136, 43137, 8, 43188, 43203, 8, 43204, 43205, 68, 43232, 43249, 68, 43263, 43263, 68, 43302, 43309, 68, 43335, 43345, 68, 43346, 43346, 8, 43347, 43347, 68, 43360, 43388, 9, 43392, 43394, 68, 43395, 43395, 8, 43401, 43403, 32, 43407, 43442, 32, 43443, 43443, 68, 43444, 43445, 8, 43446, 43449, 68, 43450, 43451, 8, 43452, 43453, 68, 43454, 43455, 8, 43456, 43456, 100, 43488, 43492, 32, 43493, 43493, 68, 43495, 43503, 32, 43514, 43518, 32, 43561, 43566, 68, 43567, 43568, 8, 43569, 43570, 68, 43571, 43572, 8, 43573, 43574, 68, 43587, 43587, 68, 43596, 43596, 68, 43597, 43597, 8, 43616, 43631, 32, 43633, 43635, 32, 43642, 43642, 32, 43644, 43644, 68, 43646, 43647, 32, 43696, 43696, 68, 43698, 43700, 68, 43703, 43704, 68, 43710, 43711, 68, 43713, 43713, 68, 43744, 43754, 32, 43755, 43755, 8, 43756, 43757, 68, 43758, 43759, 8, 43765, 43765, 8, 43766, 43766, 100, 43968, 43994, 32, 44003, 44004, 8, 44005, 44005, 68, 44006, 44007, 8, 44008, 44008, 68, 44009, 44010, 8, 44012, 44012, 8, 44013, 44013, 68, 55216, 55238, 10, 55243, 55291, 11, 64286, 64286, 68, 65024, 65039, 68, 65056, 65071, 68, 65279, 65279, 1, 65438, 65439, 68, 65520, 65531, 1, 66045, 66045, 68, 66272, 66272, 68, 66422, 66426, 68, 68096, 68096, 32, 68097, 68099, 68, 68101, 68102, 68, 68108, 68111, 68, 68112, 68115, 32, 68117, 68119, 32, 68121, 68149, 32, 68152, 68154, 68, 68159, 68159, 100, 68325, 68326, 68, 68900, 68903, 68, 68969, 68973, 68, 69291, 69292, 68, 69323, 69327, 68, 69360, 69375, 68, 69446, 69456, 68, 69506, 69509, 68, 69632, 69632, 8, 69633, 69633, 68, 69634, 69634, 8, 69688, 69702, 68, 69744, 69744, 68, 69747, 69748, 68, 69759, 69761, 68, 69762, 69762, 8, 69808, 69810, 8, 69811, 69814, 68, 69815, 69816, 8, 69817, 69818, 68, 69821, 69821, 7, 69826, 69826, 68, 69837, 69837, 7, 69888, 69890, 68, 69891, 69926, 32, 69927, 69931, 68, 69932, 69932, 8, 69933, 69938, 68, 69939, 69939, 100, 69940, 69940, 68, 69956, 69956, 32, 69957, 69958, 8, 69959, 69959, 32, 70003, 70003, 68, 70016, 70017, 68, 70018, 70018, 8, 70067, 70069, 8, 70070, 70078, 68, 70079, 70079, 8, 70080, 70080, 68, 70082, 70083, 7, 70089, 70092, 68, 70094, 70094, 8, 70095, 70095, 68, 70188, 70190, 8, 70191, 70193, 68, 70194, 70195, 8, 70196, 70199, 68, 70206, 70206, 68, 70209, 70209, 68, 70367, 70367, 68, 70368, 70370, 8, 70371, 70378, 68, 70400, 70401, 68, 70402, 70403, 8, 70459, 70460, 68, 70462, 70462, 68, 70463, 70463, 8, 70464, 70464, 68, 70465, 70468, 8, 70471, 70472, 8, 70475, 70476, 8, 70477, 70477, 68, 70487, 70487, 68, 70498, 70499, 8, 70502, 70508, 68, 70512, 70516, 68, 70528, 70537, 32, 70539, 70539, 32, 70542, 70542, 32, 70544, 70581, 32, 70584, 70584, 68, 70585, 70586, 8, 70587, 70592, 68, 70594, 70594, 68, 70597, 70597, 68, 70599, 70601, 68, 70602, 70602, 8, 70604, 70605, 8, 70606, 70607, 68, 70608, 70608, 100, 70609, 70609, 7, 70610, 70610, 68, 70625, 70626, 68, 70709, 70711, 8, 70712, 70719, 68, 70720, 70721, 8, 70722, 70724, 68, 70725, 70725, 8, 70726, 70726, 68, 70750, 70750, 68, 70832, 70832, 68, 70833, 70834, 8, 70835, 70840, 68, 70841, 70841, 8, 70842, 70842, 68, 70843, 70844, 8, 70845, 70845, 68, 70846, 70846, 8, 70847, 70848, 68, 70849, 70849, 8, 70850, 70851, 68, 71087, 71087, 68, 71088, 71089, 8, 71090, 71093, 68, 71096, 71099, 8, 71100, 71101, 68, 71102, 71102, 8, 71103, 71104, 68, 71132, 71133, 68, 71216, 71218, 8, 71219, 71226, 68, 71227, 71228, 8, 71229, 71229, 68, 71230, 71230, 8, 71231, 71232, 68, 71339, 71339, 68, 71340, 71340, 8, 71341, 71341, 68, 71342, 71343, 8, 71344, 71351, 68, 71453, 71453, 68, 71454, 71454, 8, 71455, 71455, 68, 71458, 71461, 68, 71462, 71462, 8, 71463, 71467, 68, 71724, 71726, 8, 71727, 71735, 68, 71736, 71736, 8, 71737, 71738, 68, 71936, 71942, 32, 71945, 71945, 32, 71948, 71955, 32, 71957, 71958, 32, 71960, 71983, 32, 71984, 71984, 68, 71985, 71989, 8, 71991, 71992, 8, 71995, 71997, 68, 71998, 71998, 100, 71999, 71999, 7, 72000, 72000, 8, 72001, 72001, 7, 72002, 72002, 8, 72003, 72003, 68, 72145, 72147, 8, 72148, 72151, 68, 72154, 72155, 68, 72156, 72159, 8, 72160, 72160, 68, 72164, 72164, 8, 72192, 72192, 32, 72193, 72202, 68, 72203, 72242, 32, 72243, 72248, 68, 72249, 72249, 8, 72250, 72250, 96, 72251, 72254, 68, 72263, 72263, 100, 72272, 72272, 32, 72273, 72278, 68, 72279, 72280, 8, 72281, 72283, 68, 72284, 72323, 32, 72324, 72329, 7, 72330, 72342, 68, 72343, 72343, 8, 72344, 72344, 68, 72345, 72345, 100, 72458, 72458, 32, 72544, 72544, 68, 72545, 72545, 8, 72546, 72548, 68, 72549, 72549, 8, 72550, 72550, 68, 72551, 72551, 8, 72751, 72751, 8, 72752, 72758, 68, 72760, 72765, 68, 72766, 72766, 8, 72767, 72767, 68, 72850, 72871, 68, 72873, 72873, 8, 72874, 72880, 68, 72881, 72881, 8, 72882, 72883, 68, 72884, 72884, 8, 72885, 72886, 68, 73009, 73014, 68, 73018, 73018, 68, 73020, 73021, 68, 73023, 73029, 68, 73030, 73030, 7, 73031, 73031, 68, 73098, 73102, 8, 73104, 73105, 68, 73107, 73108, 8, 73109, 73109, 68, 73110, 73110, 8, 73111, 73111, 68, 73200, 73200, 68, 73201, 73201, 32, 73459, 73460, 68, 73461, 73462, 8, 73472, 73473, 68, 73474, 73474, 7, 73475, 73475, 8, 73476, 73488, 32, 73490, 73523, 32, 73524, 73525, 8, 73526, 73530, 68, 73534, 73535, 8, 73536, 73537, 68, 73538, 73538, 100, 73562, 73562, 68, 78896, 78911, 1, 78912, 78912, 68, 78919, 78933, 68, 90398, 90409, 68, 90410, 90412, 8, 90413, 90415, 68, 92912, 92916, 68, 92976, 92982, 68, 93539, 93539, 10, 93543, 93546, 10, 94031, 94031, 68, 94033, 94087, 8, 94095, 94098, 68, 94180, 94180, 68, 94192, 94193, 68, 113821, 113822, 68, 113824, 113827, 1, 118528, 118573, 68, 118576, 118598, 68, 119079, 119080, 68, 119141, 119145, 68, 119149, 119154, 68, 119155, 119162, 1, 119163, 119170, 68, 119173, 119179, 68, 119210, 119213, 68, 119362, 119364, 68, 119376, 119378, 68, 119387, 119388, 68, 119391, 119391, 68, 119424, 119425, 68, 121344, 121398, 68, 121403, 121452, 68, 121461, 121461, 68, 121476, 121476, 68, 121499, 121503, 68, 121505, 121519, 68, 122880, 122886, 68, 122888, 122904, 68, 122907, 122913, 68, 122915, 122916, 68, 122918, 122922, 68, 123023, 123023, 68, 123184, 123190, 68, 123566, 123566, 68, 123628, 123631, 68, 124140, 124143, 68, 124398, 124399, 68, 124643, 124643, 68, 124646, 124646, 68, 124654, 124655, 68, 124661, 124661, 68, 125136, 125142, 68, 125252, 125258, 68, 126980, 126980, 16, 127020, 127023, 16, 127124, 127135, 16, 127151, 127152, 16, 127168, 127168, 16, 127183, 127184, 16, 127222, 127231, 16, 127344, 127345, 16, 127358, 127359, 16, 127374, 127374, 16, 127377, 127386, 16, 127407, 127461, 16, 127462, 127487, 6, 127489, 127503, 16, 127514, 127514, 16, 127535, 127535, 16, 127538, 127546, 16, 127548, 127551, 16, 127561, 127583, 16, 127590, 127777, 16, 127780, 127891, 16, 127894, 127895, 16, 127897, 127899, 16, 127902, 127984, 16, 127987, 127989, 16, 127991, 127994, 16, 127995, 127999, 68, 128000, 128253, 16, 128255, 128317, 16, 128329, 128334, 16, 128336, 128359, 16, 128367, 128368, 16, 128371, 128378, 16, 128391, 128391, 16, 128394, 128397, 16, 128400, 128400, 16, 128405, 128406, 16, 128420, 128421, 16, 128424, 128424, 16, 128433, 128434, 16, 128444, 128444, 16, 128450, 128452, 16, 128465, 128467, 16, 128476, 128478, 16, 128481, 128481, 16, 128483, 128483, 16, 128488, 128488, 16, 128495, 128495, 16, 128499, 128499, 16, 128506, 128591, 16, 128640, 128709, 16, 128715, 128722, 16, 128725, 128741, 16, 128745, 128745, 16, 128747, 128752, 16, 128755, 128767, 16, 128988, 129008, 16, 129036, 129039, 16, 129096, 129103, 16, 129114, 129119, 16, 129160, 129167, 16, 129198, 129199, 16, 129212, 129215, 16, 129218, 129231, 16, 129241, 129279, 16, 129292, 129338, 16, 129340, 129349, 16, 129351, 129535, 16, 129624, 129631, 16, 129646, 129791, 16, 130048, 131069, 16, 917504, 917535, 1, 917536, 917631, 68, 917632, 917759, 1, 917760, 917999, 68, 918000, 921599, 1 ];
var $core$$Unicode$Lookup$graphemeClass = function(c) {
	var code = c;
	var $m6 = code < 128;
	if ($m6) {
		var $m2 = code === 13;
		if ($m2) {
			return $core$$Unicode$Tables$graphemeClasses.cr;
		} else {
		}
		var $m1 = code === 10;
		if ($m1) {
			return $core$$Unicode$Tables$graphemeClasses.lf;
		} else {
		}
		var $m0 = $core$$Unicode$Lookup$asciiBit$(code, $core$$Unicode$Tables$graphemeControlAscii);
		if ($m0) {
			return $core$$Unicode$Tables$graphemeClasses.control;
		} else {
		}
		return $core$$Unicode$Tables$graphemeClasses.other;
	} else {
	}
	$m5$9: {
		var $m3 = $core$$Basics$ge$sf0447c9e$(code, $core$$Unicode$Tables$graphemeHangul.lo);
		if ($m3) {
			var $m5 = $core$$Basics$le$sc4afa1f7$(code, $core$$Unicode$Tables$graphemeHangul.hi);
			break $m5$9;
		} else {
		}
		var $m5 = false;
		break $m5$9;
	}
	if ($m5) {
		var $m4 = $core$$Basics$$i$Integral$Int$modBy$($core$$Unicode$Tables$graphemeHangul.step, (code - $core$$Unicode$Tables$graphemeHangul.lo) | 0) === 0;
		if ($m4) {
			return $core$$Unicode$Tables$graphemeClasses.hangulLv;
		} else {
		}
		return $core$$Unicode$Tables$graphemeClasses.hangulLvt;
	} else {
	}
	return $core$$Unicode$Lookup$runValue$(code, $core$$Unicode$Tables$graphemeRanges);
};
var $core$$Unicode$Grapheme$step$ = function(c, $1) {
	var bits = $1.a;
	var code = c;
	$m3$9: {
		var $m0 = $core$$Basics$ge$sf0447c9e$(code, 32);
		if ($m0) {
			var $m3 = code < 127;
			break $m3$9;
		} else {
		}
		var $m3 = false;
		break $m3$9;
	}
	if ($m3) {
		var $m1 = (bits & 127) === $core$$Unicode$Tables$graphemeClasses.prepend;
		if ($m1) {
			return { $: 'State', a: 0 };
		} else {
		}
		return { $: 'State', a: 4096 };
	} else {
	}
	var _class = $core$$Unicode$Lookup$graphemeClass(c);
	var $m2 = $core$$Unicode$Grapheme$breaks$(bits, _class);
	if ($m2) {
		return { $: 'State', a: 4096 | $core$$Unicode$Grapheme$advance$(bits, _class) };
	} else {
	}
	return { $: 'State', a: $core$$Unicode$Grapheme$advance$(bits, _class) };
};
var $core$$Unicode$Grapheme$step = F2($core$$Unicode$Grapheme$step$);
var $core$$String$foldlGraphemes$ = function(fn, initial, string) {
	var step = F2(function(c, acc) {
			var state = $core$$Unicode$Grapheme$step$(c, acc.state);
			var $m0 = $core$$Unicode$Grapheme$isBoundary(state);
			if ($m0) {
				var $fstate = state;
				var $fcurrent = $core$$String$fromChar(c);
				var $fvalue = $core$$String$closeGrapheme$(fn, acc);
				return { current: $fcurrent, state: $fstate, value: $fvalue };
			} else {
			}
			var $fstate = state;
			var $fcurrent = $core$$String$pushLast$(c, acc.current);
			var $fvalue = acc.value;
			return { current: $fcurrent, state: $fstate, value: $fvalue };
		});
	return $core$$String$closeGrapheme$(fn, function () {
			var $n0 = { current: '', state: $core$$Unicode$Grapheme$start, value: initial };
			return _Str_foldl(string, $n0, step);
		}());
};
var $core$$String$foldlGraphemes = F3($core$$String$foldlGraphemes$);
var $core$$String$graphemeLength = function(string) {
	return $core$$String$foldlGraphemes$(F2(function($0, n) {
				return (n + 1) | 0;
			}), 0, string);
};
var $core$$String$graphemes = function(string) {
	return _ArrayPrim_trToArray($core$$String$foldlGraphemes$($core$$Array$Builder$pushLast, $core$$Array$Builder$empty(0), string));
};
var $core$$Unicode$Tables$lowerAscii = { delta: 32, hi: 90, lo: 65 };
var $core$$Unicode$Tables$lowerMultiFrom = [ 304 ];
var $core$$Unicode$Tables$lowerMultiTo = [ [ 105, 775 ] ];
var $core$$Unicode$Lookup$lowerExpansion = function(c) {
	var code = c;
	var $m0 = code < 128;
	if ($m0) {
		return $core$$Maybe$Nothing;
	} else {
	}
	return $core$$Unicode$Lookup$expansion$(code, $core$$Unicode$Tables$lowerMultiFrom, $core$$Unicode$Tables$lowerMultiTo);
};
var $core$$Unicode$Tables$lowerRuns = [ 65, 90, 32, 192, 214, 32, 216, 222, 32, 256, 256, 1, 258, 258, 1, 260, 260, 1, 262, 262, 1, 264, 264, 1, 266, 266, 1, 268, 268, 1, 270, 270, 1, 272, 272, 1, 274, 274, 1, 276, 276, 1, 278, 278, 1, 280, 280, 1, 282, 282, 1, 284, 284, 1, 286, 286, 1, 288, 288, 1, 290, 290, 1, 292, 292, 1, 294, 294, 1, 296, 296, 1, 298, 298, 1, 300, 300, 1, 302, 302, 1, 306, 306, 1, 308, 308, 1, 310, 310, 1, 313, 313, 1, 315, 315, 1, 317, 317, 1, 319, 319, 1, 321, 321, 1, 323, 323, 1, 325, 325, 1, 327, 327, 1, 330, 330, 1, 332, 332, 1, 334, 334, 1, 336, 336, 1, 338, 338, 1, 340, 340, 1, 342, 342, 1, 344, 344, 1, 346, 346, 1, 348, 348, 1, 350, 350, 1, 352, 352, 1, 354, 354, 1, 356, 356, 1, 358, 358, 1, 360, 360, 1, 362, 362, 1, 364, 364, 1, 366, 366, 1, 368, 368, 1, 370, 370, 1, 372, 372, 1, 374, 374, 1, 376, 376, -121, 377, 377, 1, 379, 379, 1, 381, 381, 1, 385, 385, 210, 386, 386, 1, 388, 388, 1, 390, 390, 206, 391, 391, 1, 393, 394, 205, 395, 395, 1, 398, 398, 79, 399, 399, 202, 400, 400, 203, 401, 401, 1, 403, 403, 205, 404, 404, 207, 406, 406, 211, 407, 407, 209, 408, 408, 1, 412, 412, 211, 413, 413, 213, 415, 415, 214, 416, 416, 1, 418, 418, 1, 420, 420, 1, 422, 422, 218, 423, 423, 1, 425, 425, 218, 428, 428, 1, 430, 430, 218, 431, 431, 1, 433, 434, 217, 435, 435, 1, 437, 437, 1, 439, 439, 219, 440, 440, 1, 444, 444, 1, 452, 452, 2, 453, 453, 1, 455, 455, 2, 456, 456, 1, 458, 458, 2, 459, 459, 1, 461, 461, 1, 463, 463, 1, 465, 465, 1, 467, 467, 1, 469, 469, 1, 471, 471, 1, 473, 473, 1, 475, 475, 1, 478, 478, 1, 480, 480, 1, 482, 482, 1, 484, 484, 1, 486, 486, 1, 488, 488, 1, 490, 490, 1, 492, 492, 1, 494, 494, 1, 497, 497, 2, 498, 498, 1, 500, 500, 1, 502, 502, -97, 503, 503, -56, 504, 504, 1, 506, 506, 1, 508, 508, 1, 510, 510, 1, 512, 512, 1, 514, 514, 1, 516, 516, 1, 518, 518, 1, 520, 520, 1, 522, 522, 1, 524, 524, 1, 526, 526, 1, 528, 528, 1, 530, 530, 1, 532, 532, 1, 534, 534, 1, 536, 536, 1, 538, 538, 1, 540, 540, 1, 542, 542, 1, 544, 544, -130, 546, 546, 1, 548, 548, 1, 550, 550, 1, 552, 552, 1, 554, 554, 1, 556, 556, 1, 558, 558, 1, 560, 560, 1, 562, 562, 1, 570, 570, 10795, 571, 571, 1, 573, 573, -163, 574, 574, 10792, 577, 577, 1, 579, 579, -195, 580, 580, 69, 581, 581, 71, 582, 582, 1, 584, 584, 1, 586, 586, 1, 588, 588, 1, 590, 590, 1, 880, 880, 1, 882, 882, 1, 886, 886, 1, 895, 895, 116, 902, 902, 38, 904, 906, 37, 908, 908, 64, 910, 911, 63, 913, 929, 32, 931, 939, 32, 975, 975, 8, 984, 984, 1, 986, 986, 1, 988, 988, 1, 990, 990, 1, 992, 992, 1, 994, 994, 1, 996, 996, 1, 998, 998, 1, 1000, 1000, 1, 1002, 1002, 1, 1004, 1004, 1, 1006, 1006, 1, 1012, 1012, -60, 1015, 1015, 1, 1017, 1017, -7, 1018, 1018, 1, 1021, 1023, -130, 1024, 1039, 80, 1040, 1071, 32, 1120, 1120, 1, 1122, 1122, 1, 1124, 1124, 1, 1126, 1126, 1, 1128, 1128, 1, 1130, 1130, 1, 1132, 1132, 1, 1134, 1134, 1, 1136, 1136, 1, 1138, 1138, 1, 1140, 1140, 1, 1142, 1142, 1, 1144, 1144, 1, 1146, 1146, 1, 1148, 1148, 1, 1150, 1150, 1, 1152, 1152, 1, 1162, 1162, 1, 1164, 1164, 1, 1166, 1166, 1, 1168, 1168, 1, 1170, 1170, 1, 1172, 1172, 1, 1174, 1174, 1, 1176, 1176, 1, 1178, 1178, 1, 1180, 1180, 1, 1182, 1182, 1, 1184, 1184, 1, 1186, 1186, 1, 1188, 1188, 1, 1190, 1190, 1, 1192, 1192, 1, 1194, 1194, 1, 1196, 1196, 1, 1198, 1198, 1, 1200, 1200, 1, 1202, 1202, 1, 1204, 1204, 1, 1206, 1206, 1, 1208, 1208, 1, 1210, 1210, 1, 1212, 1212, 1, 1214, 1214, 1, 1216, 1216, 15, 1217, 1217, 1, 1219, 1219, 1, 1221, 1221, 1, 1223, 1223, 1, 1225, 1225, 1, 1227, 1227, 1, 1229, 1229, 1, 1232, 1232, 1, 1234, 1234, 1, 1236, 1236, 1, 1238, 1238, 1, 1240, 1240, 1, 1242, 1242, 1, 1244, 1244, 1, 1246, 1246, 1, 1248, 1248, 1, 1250, 1250, 1, 1252, 1252, 1, 1254, 1254, 1, 1256, 1256, 1, 1258, 1258, 1, 1260, 1260, 1, 1262, 1262, 1, 1264, 1264, 1, 1266, 1266, 1, 1268, 1268, 1, 1270, 1270, 1, 1272, 1272, 1, 1274, 1274, 1, 1276, 1276, 1, 1278, 1278, 1, 1280, 1280, 1, 1282, 1282, 1, 1284, 1284, 1, 1286, 1286, 1, 1288, 1288, 1, 1290, 1290, 1, 1292, 1292, 1, 1294, 1294, 1, 1296, 1296, 1, 1298, 1298, 1, 1300, 1300, 1, 1302, 1302, 1, 1304, 1304, 1, 1306, 1306, 1, 1308, 1308, 1, 1310, 1310, 1, 1312, 1312, 1, 1314, 1314, 1, 1316, 1316, 1, 1318, 1318, 1, 1320, 1320, 1, 1322, 1322, 1, 1324, 1324, 1, 1326, 1326, 1, 1329, 1366, 48, 4256, 4293, 7264, 4295, 4295, 7264, 4301, 4301, 7264, 5024, 5103, 38864, 5104, 5109, 8, 7305, 7305, 1, 7312, 7354, -3008, 7357, 7359, -3008, 7680, 7680, 1, 7682, 7682, 1, 7684, 7684, 1, 7686, 7686, 1, 7688, 7688, 1, 7690, 7690, 1, 7692, 7692, 1, 7694, 7694, 1, 7696, 7696, 1, 7698, 7698, 1, 7700, 7700, 1, 7702, 7702, 1, 7704, 7704, 1, 7706, 7706, 1, 7708, 7708, 1, 7710, 7710, 1, 7712, 7712, 1, 7714, 7714, 1, 7716, 7716, 1, 7718, 7718, 1, 7720, 7720, 1, 7722, 7722, 1, 7724, 7724, 1, 7726, 7726, 1, 7728, 7728, 1, 7730, 7730, 1, 7732, 7732, 1, 7734, 7734, 1, 7736, 7736, 1, 7738, 7738, 1, 7740, 7740, 1, 7742, 7742, 1, 7744, 7744, 1, 7746, 7746, 1, 7748, 7748, 1, 7750, 7750, 1, 7752, 7752, 1, 7754, 7754, 1, 7756, 7756, 1, 7758, 7758, 1, 7760, 7760, 1, 7762, 7762, 1, 7764, 7764, 1, 7766, 7766, 1, 7768, 7768, 1, 7770, 7770, 1, 7772, 7772, 1, 7774, 7774, 1, 7776, 7776, 1, 7778, 7778, 1, 7780, 7780, 1, 7782, 7782, 1, 7784, 7784, 1, 7786, 7786, 1, 7788, 7788, 1, 7790, 7790, 1, 7792, 7792, 1, 7794, 7794, 1, 7796, 7796, 1, 7798, 7798, 1, 7800, 7800, 1, 7802, 7802, 1, 7804, 7804, 1, 7806, 7806, 1, 7808, 7808, 1, 7810, 7810, 1, 7812, 7812, 1, 7814, 7814, 1, 7816, 7816, 1, 7818, 7818, 1, 7820, 7820, 1, 7822, 7822, 1, 7824, 7824, 1, 7826, 7826, 1, 7828, 7828, 1, 7838, 7838, -7615, 7840, 7840, 1, 7842, 7842, 1, 7844, 7844, 1, 7846, 7846, 1, 7848, 7848, 1, 7850, 7850, 1, 7852, 7852, 1, 7854, 7854, 1, 7856, 7856, 1, 7858, 7858, 1, 7860, 7860, 1, 7862, 7862, 1, 7864, 7864, 1, 7866, 7866, 1, 7868, 7868, 1, 7870, 7870, 1, 7872, 7872, 1, 7874, 7874, 1, 7876, 7876, 1, 7878, 7878, 1, 7880, 7880, 1, 7882, 7882, 1, 7884, 7884, 1, 7886, 7886, 1, 7888, 7888, 1, 7890, 7890, 1, 7892, 7892, 1, 7894, 7894, 1, 7896, 7896, 1, 7898, 7898, 1, 7900, 7900, 1, 7902, 7902, 1, 7904, 7904, 1, 7906, 7906, 1, 7908, 7908, 1, 7910, 7910, 1, 7912, 7912, 1, 7914, 7914, 1, 7916, 7916, 1, 7918, 7918, 1, 7920, 7920, 1, 7922, 7922, 1, 7924, 7924, 1, 7926, 7926, 1, 7928, 7928, 1, 7930, 7930, 1, 7932, 7932, 1, 7934, 7934, 1, 7944, 7951, -8, 7960, 7965, -8, 7976, 7983, -8, 7992, 7999, -8, 8008, 8013, -8, 8025, 8025, -8, 8027, 8027, -8, 8029, 8029, -8, 8031, 8031, -8, 8040, 8047, -8, 8072, 8079, -8, 8088, 8095, -8, 8104, 8111, -8, 8120, 8121, -8, 8122, 8123, -74, 8124, 8124, -9, 8136, 8139, -86, 8140, 8140, -9, 8152, 8153, -8, 8154, 8155, -100, 8168, 8169, -8, 8170, 8171, -112, 8172, 8172, -7, 8184, 8185, -128, 8186, 8187, -126, 8188, 8188, -9, 8486, 8486, -7517, 8490, 8490, -8383, 8491, 8491, -8262, 8498, 8498, 28, 8544, 8559, 16, 8579, 8579, 1, 9398, 9423, 26, 11264, 11311, 48, 11360, 11360, 1, 11362, 11362, -10743, 11363, 11363, -3814, 11364, 11364, -10727, 11367, 11367, 1, 11369, 11369, 1, 11371, 11371, 1, 11373, 11373, -10780, 11374, 11374, -10749, 11375, 11375, -10783, 11376, 11376, -10782, 11378, 11378, 1, 11381, 11381, 1, 11390, 11391, -10815, 11392, 11392, 1, 11394, 11394, 1, 11396, 11396, 1, 11398, 11398, 1, 11400, 11400, 1, 11402, 11402, 1, 11404, 11404, 1, 11406, 11406, 1, 11408, 11408, 1, 11410, 11410, 1, 11412, 11412, 1, 11414, 11414, 1, 11416, 11416, 1, 11418, 11418, 1, 11420, 11420, 1, 11422, 11422, 1, 11424, 11424, 1, 11426, 11426, 1, 11428, 11428, 1, 11430, 11430, 1, 11432, 11432, 1, 11434, 11434, 1, 11436, 11436, 1, 11438, 11438, 1, 11440, 11440, 1, 11442, 11442, 1, 11444, 11444, 1, 11446, 11446, 1, 11448, 11448, 1, 11450, 11450, 1, 11452, 11452, 1, 11454, 11454, 1, 11456, 11456, 1, 11458, 11458, 1, 11460, 11460, 1, 11462, 11462, 1, 11464, 11464, 1, 11466, 11466, 1, 11468, 11468, 1, 11470, 11470, 1, 11472, 11472, 1, 11474, 11474, 1, 11476, 11476, 1, 11478, 11478, 1, 11480, 11480, 1, 11482, 11482, 1, 11484, 11484, 1, 11486, 11486, 1, 11488, 11488, 1, 11490, 11490, 1, 11499, 11499, 1, 11501, 11501, 1, 11506, 11506, 1, 42560, 42560, 1, 42562, 42562, 1, 42564, 42564, 1, 42566, 42566, 1, 42568, 42568, 1, 42570, 42570, 1, 42572, 42572, 1, 42574, 42574, 1, 42576, 42576, 1, 42578, 42578, 1, 42580, 42580, 1, 42582, 42582, 1, 42584, 42584, 1, 42586, 42586, 1, 42588, 42588, 1, 42590, 42590, 1, 42592, 42592, 1, 42594, 42594, 1, 42596, 42596, 1, 42598, 42598, 1, 42600, 42600, 1, 42602, 42602, 1, 42604, 42604, 1, 42624, 42624, 1, 42626, 42626, 1, 42628, 42628, 1, 42630, 42630, 1, 42632, 42632, 1, 42634, 42634, 1, 42636, 42636, 1, 42638, 42638, 1, 42640, 42640, 1, 42642, 42642, 1, 42644, 42644, 1, 42646, 42646, 1, 42648, 42648, 1, 42650, 42650, 1, 42786, 42786, 1, 42788, 42788, 1, 42790, 42790, 1, 42792, 42792, 1, 42794, 42794, 1, 42796, 42796, 1, 42798, 42798, 1, 42802, 42802, 1, 42804, 42804, 1, 42806, 42806, 1, 42808, 42808, 1, 42810, 42810, 1, 42812, 42812, 1, 42814, 42814, 1, 42816, 42816, 1, 42818, 42818, 1, 42820, 42820, 1, 42822, 42822, 1, 42824, 42824, 1, 42826, 42826, 1, 42828, 42828, 1, 42830, 42830, 1, 42832, 42832, 1, 42834, 42834, 1, 42836, 42836, 1, 42838, 42838, 1, 42840, 42840, 1, 42842, 42842, 1, 42844, 42844, 1, 42846, 42846, 1, 42848, 42848, 1, 42850, 42850, 1, 42852, 42852, 1, 42854, 42854, 1, 42856, 42856, 1, 42858, 42858, 1, 42860, 42860, 1, 42862, 42862, 1, 42873, 42873, 1, 42875, 42875, 1, 42877, 42877, -35332, 42878, 42878, 1, 42880, 42880, 1, 42882, 42882, 1, 42884, 42884, 1, 42886, 42886, 1, 42891, 42891, 1, 42893, 42893, -42280, 42896, 42896, 1, 42898, 42898, 1, 42902, 42902, 1, 42904, 42904, 1, 42906, 42906, 1, 42908, 42908, 1, 42910, 42910, 1, 42912, 42912, 1, 42914, 42914, 1, 42916, 42916, 1, 42918, 42918, 1, 42920, 42920, 1, 42922, 42922, -42308, 42923, 42923, -42319, 42924, 42924, -42315, 42925, 42925, -42305, 42926, 42926, -42308, 42928, 42928, -42258, 42929, 42929, -42282, 42930, 42930, -42261, 42931, 42931, 928, 42932, 42932, 1, 42934, 42934, 1, 42936, 42936, 1, 42938, 42938, 1, 42940, 42940, 1, 42942, 42942, 1, 42944, 42944, 1, 42946, 42946, 1, 42948, 42948, -48, 42949, 42949, -42307, 42950, 42950, -35384, 42951, 42951, 1, 42953, 42953, 1, 42955, 42955, -42343, 42956, 42956, 1, 42958, 42958, 1, 42960, 42960, 1, 42962, 42962, 1, 42964, 42964, 1, 42966, 42966, 1, 42968, 42968, 1, 42970, 42970, 1, 42972, 42972, -42561, 42973, 42973, -42342, 42978, 42978, -42342, 42997, 42997, 1, 43884, 43885, -33, 65313, 65338, 32, 66560, 66599, 40, 66736, 66771, 40, 66928, 66938, 39, 66940, 66954, 39, 66956, 66962, 39, 66964, 66965, 39, 68736, 68786, 64, 68944, 68965, 32, 71840, 71871, 32, 93760, 93791, 32, 93856, 93880, 27, 122688, 122688, 1, 122696, 122696, 1, 122698, 122698, 1, 122701, 122701, 1, 122705, 122705, 1, 122728, 122728, 1, 122730, 122730, 1, 122732, 122732, 1, 122734, 122734, 1, 122738, 122738, 1, 122740, 122740, 1, 122742, 122742, 1, 122744, 122744, 1, 122746, 122746, 1, 122748, 122748, 1, 122750, 122750, 1, 125184, 125217, 34 ];
var $core$$Unicode$Lookup$lowerDelta = function(c) {
	var code = c;
	var $m0 = code < 128;
	if ($m0) {
		return $core$$Unicode$Lookup$asciiDelta$(code, $core$$Unicode$Tables$lowerAscii);
	} else {
	}
	return $core$$Unicode$Lookup$runValue$(code, $core$$Unicode$Tables$lowerRuns);
};
var $core$$String$toLower = function(string) {
	var $n0 = A2($core$$String$mapCase, $core$$Unicode$Lookup$lowerDelta, $core$$Unicode$Lookup$lowerExpansion);
	return _Str_foldl(string, '', $n0);
};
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
var $core$$Inspect$$i$Inspect$Char$inspect = function(c) {
	return '\'' + $core$$Inspect$escape$(39, c) + '\'';
};
var $core$$Inspect$$i$Inspect$Array$inspect$sab64de17 = function(xs) {
	var $m0 = $core$$Array$isEmpty(xs);
	if ($m0) {
		return '[]';
	} else {
	}
	return $core$$Inspect$brackets$(function($n2) {
			return $core$$Inspect$$i$Inspect$Char$inspect($n2);
		}, xs);
};
var $app$$Case$arrays = function () {
	var xs = [ 3, 1, 2 ];
	return [ $app$$Case$row$('Array basics', $core$$Inspect$$i$Inspect$Array$inspect$s481937b7([ _Arr_len(xs), $core$$Maybe$withDefault$(0, $core$$Array$get$(1, xs)) ]) + ' ' + $core$$Inspect$$i$Inspect$Array$inspect$s481937b7($core$$Array$set$(0, 9, xs))), $app$$Case$row$('Array build', $core$$Inspect$$i$Inspect$Array$inspect$s481937b7($core$$Array$initialize$(4, 0, function(i) {
					return Math.imul(i, i);
				})) + ' ' + $core$$Inspect$$i$Inspect$Array$inspect$sab64de17($core$$Array$repeat$(2, 120)) + ' ' + $core$$Inspect$$i$Inspect$Array$inspect$s481937b7($core$$Array$range$(1, 4)) + ' ' + $core$$Inspect$$i$Inspect$Maybe$inspect$s33f1f5f1($core$$Array$rangeChecked$(0, 2147483647))), $app$$Case$row$('Array map fold', $core$$Inspect$$i$Inspect$Array$inspect$s481937b7($core$$Array$map$(function(x) {
					return (x + 1) | 0;
				}, xs)) + ' ' + $core$$Inspect$$i$Inspect$Int$inspect($app$$Case$foldlHelp$q112$(0, xs, 0, _Arr_len(xs))) + ' ' + $core$$Inspect$$i$Inspect$Array$inspect$s481937b7(function () {
				var $q114 = [  ];
				return $app$$Case$foldrHelp$q117$($q114, xs, (_Arr_len(xs) + -1) | 0);
			}())), $app$$Case$row$('Array slice append', $core$$Inspect$$i$Inspect$Array$inspect$s481937b7($core$$Array$slice$(1, 3, xs)) + ' ' + $core$$Inspect$$i$Inspect$Array$inspect$s481937b7(function () {
				var $n0 = [ 4 ];
				return _Arr_append(xs, $n0);
			}()) + ' ' + $core$$Inspect$$i$Inspect$Array$inspect$s481937b7($core$$Array$pushFirst$(0, xs)) + ' ' + $core$$Inspect$$i$Inspect$Array$inspect$s481937b7($core$$Array$pushLast$(0, xs))), $app$$Case$row$('Array sort reverse', $core$$Inspect$$i$Inspect$Array$inspect$s481937b7($core$$Array$sort$sa1613085(xs)) + ' ' + $core$$Inspect$$i$Inspect$Array$inspect$s481937b7($core$$Array$reverse(xs)) + ' ' + $core$$Inspect$$i$Inspect$Array$inspect$s481937b7($core$$Array$sortBy$s752bbe64$($core$$Basics$$i$Num$Int$negate, xs))), $app$$Case$row$('Array keep find', $core$$Inspect$$i$Inspect$Array$inspect$s481937b7($core$$Array$keepIf$(function(x) {
					return 1 < x;
				}, xs)) + ' ' + $core$$Inspect$$i$Inspect$Maybe$inspect$s2073d3e4($core$$Array$findFirst$(function(x) {
					return 1 < x;
				}, xs)) + ' ' + function () {
			var $n1 = $core$$Array$partition$(function(x) {
					return 1 < x;
				}, xs);
			return $core$$Inspect$record([ { name: 'falses', value: $core$$Inspect$$i$Inspect$Array$inspect$s481937b7($n1.falses) }, { name: 'trues', value: $core$$Inspect$$i$Inspect$Array$inspect$s481937b7($n1.trues) } ]);
		}()), $app$$Case$row$('Array flatten', $core$$Inspect$$i$Inspect$Array$inspect$s481937b7($core$$Array$flatten([ [ 1 ], [ 2, 3 ] ])) + ' ' + $core$$Inspect$$i$Inspect$Array$inspect$s481937b7($core$$Array$mapAndFlatten$(function(x) {
					return [ x, x ];
				}, xs)) + ' ' + $core$$Inspect$$i$Inspect$Array$inspect$s481937b7($core$$Array$intersperse$(0, xs))), $app$$Case$row$('Array remove', $core$$Inspect$$i$Inspect$Array$inspect$s481937b7($core$$Array$remove$(1, xs)) + ' ' + $core$$Inspect$$i$Inspect$Array$inspect$s481937b7($core$$Array$insert$(1, 7, xs)) + ' ' + $core$$Inspect$$i$Inspect$Array$inspect$s481937b7($core$$Array$dropFirst$(1, xs)) + ' ' + $core$$Inspect$$i$Inspect$Array$inspect$s481937b7($core$$Array$takeLast$(2, xs))), $app$$Case$row$('Array Builder', $core$$Inspect$$i$Inspect$Array$inspect$s481937b7(_ArrayPrim_trToArray(function () {
					var $n2 = $core$$Array$Builder$empty(4);
					var $q124 = _ArrayPrim_trPush($n2, 1);
					return $core$$Array$Builder$append$([ 2, 3 ], $q124);
				}())) + ' ' + $core$$Inspect$$i$Inspect$Array$inspect$s481937b7(_ArrayPrim_trToArray(_ArrayPrim_trFromArray(xs))) + ' ' + $core$$Inspect$$i$Inspect$Array$inspect$s481937b7(_ArrayPrim_trToArray($core$$Array$Builder$copyWithin$(0, 1, 3, _ArrayPrim_trFromArray(xs)))) + ' ' + $core$$Inspect$$i$Inspect$Array$inspect$s481937b7($core$$Array$Builder$slice$(1, 3, _ArrayPrim_trFromArray(xs))) + ' ' + $core$$Inspect$$i$Inspect$Array$inspect$s481937b7(_ArrayPrim_trToArray($core$$Array$Builder$rotate$(0, 3, 1, _ArrayPrim_trFromArray(xs)))) + ' ' + $core$$Inspect$$i$Inspect$Array$inspect$s481937b7(_ArrayPrim_trToArray(function () {
					var $q125 = _ArrayPrim_trFromArray(xs);
					return $core$$Array$Builder$appendSlice$(1, 3, _ArrayPrim_trFromArray(xs), $q125);
				}()))), $app$$Case$row$('Array == compare', $core$$Inspect$$i$Inspect$Array$inspect$s3725294c([ $core$$Array$$i$Eq$Array$eq$s978fafcb$(xs, [ 3, 1, 2 ]) ]) + ' ' + $core$$Inspect$$i$Inspect$Order$inspect($core$$Array$$i$Ord$Array$compare$s0de0cb89$(xs, [ 3, 1 ]))), $app$$Case$row$('Dict', $core$$Inspect$$i$Inspect$Array$inspect$s481937b7($core$$Dict$keys($core$$Dict$set$s756d999b$(1, 'a', $core$$Dict$set$s756d999b$(2, 'b', $core$$Dict$RBEmpty_gren_builtin))))) ];
}();
var $core$$Inspect$$i$Inspect$Maybe$inspect$s4314eed3 = function(m) {
	if (m.$ === 'Just') {
		var value = m.a;
		return $core$$Inspect$ctor$('Just', [ $core$$Inspect$arg($core$$Inspect$$i$Inspect$Char$inspect(value)) ]);
	} else {
	}
	return 'Nothing';
};
var $app$$Case$chars = [ $app$$Case$row$('Char toCode fromCode', $core$$Inspect$$i$Inspect$Int$inspect(65) + ' ' + $core$$Inspect$$i$Inspect$Maybe$inspect$s4314eed3($core$$Char$fromCode(128515)) + ' ' + $core$$Inspect$$i$Inspect$Maybe$inspect$s4314eed3($core$$Char$fromCode(55296))), $app$$Case$row$('Char compare', $core$$Inspect$$i$Inspect$Array$inspect$s3725294c([ $core$$Char$$i$Eq$Char$eq$(97, 98), $core$$Basics$lt$sefd542e9$(97, 98) ])) ];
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
var $app$$Case$float = function () {
	var b = -(2.0);
	return [ $app$$Case$row$('Float + - * negate /', $core$$Inspect$$i$Inspect$Array$inspect$sf9418aad([ 7.5 + b, 7.5 - b, 7.5 * b, -(7.5), 7.5 / b ])), $app$$Case$row$('Float == \u003c compare', $core$$Inspect$$i$Inspect$Array$inspect$s3725294c([ $core$$Basics$$i$Eq$Float$eq$(7.5, b), $core$$Basics$lt$saf98fe07$(7.5, b) ]) + ' ' + $core$$Inspect$$i$Inspect$Order$inspect($core$$Basics$$i$Ord$Float$compare$(7.5, b))), $app$$Case$row$('Float isNaN isInfinite', $core$$Inspect$$i$Inspect$Array$inspect$s3725294c([ (0.0 / 0.0) !== (0.0 / 0.0), ((1.0 / 0.0) === Infinity) || ((1.0 / 0.0) === (-(Infinity))) ])), $app$$Case$row$('Float to Int', $core$$Inspect$$i$Inspect$Array$inspect$s481937b7([ $core$$Math$round(7.5), $core$$Math$floor(b), $core$$Math$ceiling(7.5), $core$$Math$truncate(7.5) ])), $app$$Case$row$('Float abs sqrt', $core$$Inspect$$i$Inspect$Array$inspect$sf9418aad([ $core$$Math$abs$s5096b697(b), Math.sqrt(2.0) ])), $app$$Case$row$('Float bits', $core$$Inspect$$i$Inspect$UInt64$inspect(_Float_bits64(7.5)) + ' ' + $core$$Inspect$$i$Inspect$Float$inspect(_Float_fromBits64(_Float_bits64(b)))), $app$$Case$row$('Float words, through fdlibm\'s logarithms', $core$$Inspect$$i$Inspect$Array$inspect$sf9418aad([ $core$$Math$logBase$(2.0, 8.0), $core$$Math$logBase$(10.0, 1000.0), $core$$Math$logBase$(10.0, 5.0e-324), $core$$Math$logBase$(0.5, 10.0) ])), $app$$Case$row$('Float strings', $core$$Inspect$$i$Inspect$Array$inspect$s1793c5fe([ $core$$String$fromFloat(7.5), $core$$String$fromFloat(1.0e21) ]) + ' ' + $core$$Inspect$$i$Inspect$Maybe$inspect$s3c5f3c2d($core$$String$toFloat('2.5e3'))) ];
}();
var $core$$Inspect$$i$Inspect$Array$inspect$s8ae54d3c = function(xs) {
	var $m0 = $core$$Array$isEmpty(xs);
	if ($m0) {
		return '[]';
	} else {
	}
	return $core$$Inspect$brackets$(function($n2) {
			return $core$$Json$Decode$$i$Inspect$Error$inspect($n2);
		}, xs);
};
var $core$$Json$Decode$$i$Inspect$Error$inspect = function($0) {
	if ($0.$ === 'Field') {
		var $c0 = { error: $0.error, name: $0.name };
		return $core$$Inspect$ctor$('Field', [ $core$$Inspect$arg($core$$Inspect$record([ { name: 'error', value: $core$$Json$Decode$$i$Inspect$Error$inspect($c0.error) }, { name: 'name', value: $core$$Inspect$$i$Inspect$String$inspect($c0.name) } ])) ]);
	} else {
	}
	if ($0.$ === 'Index') {
		var $c0 = { error: $0.error, index: $0.index };
		return $core$$Inspect$ctor$('Index', [ $core$$Inspect$arg($core$$Inspect$record([ { name: 'error', value: $core$$Json$Decode$$i$Inspect$Error$inspect($c0.error) }, { name: 'index', value: $core$$Inspect$$i$Inspect$Int$inspect($c0.index) } ])) ]);
	} else {
	}
	if ($0.$ === 'OneOf') {
		var $c0 = $0.a;
		return $core$$Inspect$ctor$('OneOf', [ $core$$Inspect$arg($core$$Inspect$$i$Inspect$Array$inspect$s8ae54d3c($c0)) ]);
	} else {
	}
	var $c0 = { message: $0.message, value: $0.value };
	return $core$$Inspect$ctor$('Failure', [ $core$$Inspect$arg($core$$Inspect$record([ { name: 'message', value: $core$$Inspect$$i$Inspect$String$inspect($c0.message) }, { name: 'value', value: $core$$Json$Value$$i$Inspect$Value$inspect($c0.value) } ])) ]);
};
var $core$$Inspect$$i$Inspect$Maybe$inspect$sbfe3110c = function(m) {
	if (m.$ === 'Just') {
		var value = m.a;
		return $core$$Inspect$ctor$('Just', [ $core$$Inspect$arg($core$$Inspect$record([ { name: 'first', value: $core$$Inspect$$i$Inspect$Char$inspect(value.first) }, { name: 'rest', value: $core$$Inspect$$i$Inspect$String$inspect(value.rest) } ])) ]);
	} else {
	}
	return 'Nothing';
};
var $core$$Inspect$$i$Inspect$Maybe$inspect$sd0a3702e = function(m) {
	if (m.$ === 'Just') {
		var value = m.a;
		return $core$$Inspect$ctor$('Just', [ $core$$Inspect$arg($core$$Inspect$$i$Inspect$String$inspect(value)) ]);
	} else {
	}
	return 'Nothing';
};
var $app$$Case$owned = function () {
	var o = _BytesPrim_ownedFromBuilder(function () {
			var $q132 = $core$$Array$Builder$empty(4);
			var $n0 = $core$$UInt8$fromInt(104);
			var $q131 = _ArrayPrim_trPush($q132, $n0);
			var $n1 = $core$$UInt8$fromInt(105);
			var $q130 = _ArrayPrim_trPush($q131, $n1);
			var $n2 = $core$$UInt8$fromInt(33);
			return _ArrayPrim_trPush($q130, $n2);
		}());
	first$9: {
		var $m0 = 0 < o.byteLength;
		if ($m0) {
			var first = $core$$Inspect$$i$Inspect$UInt8$inspect(o.getUint8(0));
			break first$9;
		} else {
		}
		var first = 'none';
		break first$9;
	}
	var read = $core$$Inspect$$i$Inspect$Int$inspect(o.byteLength) + ' ' + $core$$Inspect$$i$Inspect$Maybe$inspect$sba3378f1($core$$Bytes$Owned$get$(2, o)) + ' ' + first;
	var copied = _BytesPrim_ownedFromBuilder($core$$Bytes$Owned$appendTo$(1, 3, o, $core$$Array$Builder$empty(2)));
	var _short = $core$$Bytes$Owned$takeFirst$(1, o);
	return read + ' ' + $core$$Inspect$$i$Inspect$Maybe$inspect$sd0a3702e($core$$Bytes$toString(copied)) + ' ' + $core$$Inspect$$i$Inspect$Int$inspect(_short.byteLength);
}();
var $app$$Case$tasks = function(write) {
	return _TaskPrim_andThen(function(r) {
			return write($app$$Case$row$('Source emit deliver', r));
		}, _TaskPrim_andThen(function($0) {
				return _TaskPrim_bracket($core$$Source$new, $core$$Source$close, function(src) {
						return _TaskPrim_andThen(function(d) {
								return _TaskPrim_andThen(function(a) {
										return _TaskPrim_map(function(b) {
												return d + ' ' + $core$$Inspect$$i$Inspect$Maybe$inspect$sd0a3702e(a) + ' ' + $core$$Inspect$$i$Inspect$Maybe$inspect$sd0a3702e(b);
											}, $core$$Source$next(src));
									}, $core$$Source$next(src));
							}, _TaskPrim_andThen(function($0$again1) {
									return _TaskPrim_onError(function($0$again2) {
											return _TaskPrim_succeed('Closed');
										}, _TaskPrim_map(function($0$again2) {
												return 'taken';
											}, $core$$Source$deliver$(src, 'two')));
								}, _SourcePrim_emitTask(src, 'one')));
					});
			}, _TaskPrim_andThen(function(r) {
					return write($app$$Case$row$('Source new next close', r));
				}, _TaskPrim_andThen(function($0) {
						return _TaskPrim_bracket($core$$Source$new, $core$$Source$close, function(src) {
								return _TaskPrim_race(_TaskPrim_succeed('nothing arrived'), [ _TaskPrim_map(function($0$again1) {
											return 'an event';
										}, $core$$Source$next(src)) ]);
							});
					}, _TaskPrim_andThen(function($0) {
							return write($app$$Case$row$('Process spawn sleep kill', 'done'));
						}, _TaskPrim_andThen(function($0) {
								return $core$$Process$sleep(0.0);
							}, _TaskPrim_andThen(function(id) {
									return _TaskPrim_kill(id);
								}, _TaskPrim_andThen(function($0) {
										return _TaskPrim_spawn($core$$Process$sleep(5000.0));
									}, _TaskPrim_andThen(function(r) {
											return write($app$$Case$row$('Task.fail onError', r));
										}, _TaskPrim_andThen(function($0) {
												return _TaskPrim_onError(function(e) {
														return _TaskPrim_succeed('recovered ' + e);
													}, _TaskPrim_fail('no'));
											}, _TaskPrim_andThen(function(r) {
													return write($app$$Case$row$('Task.race', r));
												}, _TaskPrim_andThen(function($0) {
														return _TaskPrim_race(_TaskPrim_succeed('first'), [ _TaskPrim_map(function($0$again1) {
																	return 'second';
																}, $core$$Process$sleep(5000.0)) ]);
													}, _TaskPrim_andThen(function(v) {
															return write($app$$Case$row$('Task.Context', $core$$Inspect$$i$Inspect$Maybe$inspect$sd0a3702e(v)));
														}, _TaskPrim_andThen(function($0) {
																return $core$$Task$Context$with$($core$$Dict$singleton$s240fc7f6$('k', 'v'), $core$$Task$Context$get('k'));
															}, _TaskPrim_andThen(function(cs) {
																	return write($app$$Case$row$('Task.parallel', $core$$Inspect$$i$Inspect$Array$inspect$sab64de17(cs)));
																}, _TaskPrim_andThen(function($0) {
																		return _TaskPrim_concurrent([ _TaskPrim_succeed(99), _TaskPrim_succeed(100) ]);
																	}, _TaskPrim_andThen(function(cs) {
																			return write($app$$Case$row$('Task.concurrent', $core$$Inspect$$i$Inspect$Array$inspect$sab64de17(cs)));
																		}, _TaskPrim_andThen(function($0) {
																				return _TaskPrim_concurrent([ _TaskPrim_succeed(97), _TaskPrim_succeed(98) ]);
																			}, _TaskPrim_andThen(function(ns) {
																					return write($app$$Case$row$('Task.sequence', $core$$Inspect$$i$Inspect$Array$inspect$s481937b7(ns)));
																				}, _TaskPrim_andThen(function($0) {
																						return $core$$Task$sequence([ _TaskPrim_succeed(1), _TaskPrim_succeed(2) ]);
																					}, _TaskPrim_andThen(function(n) {
																							return write($app$$Case$row$('Task.map2', $core$$Inspect$$i$Inspect$Int$inspect(n)));
																						}, _TaskPrim_map2(F2(function(a, b) {
																									return (a + b) | 0;
																								}), _TaskPrim_succeed(1), _TaskPrim_succeed(2)))))))))))))))))))))));
};
var $core$$Inspect$$i$Inspect$Maybe$inspect$scea7e557 = function(m) {
	if (m.$ === 'Just') {
		var value = m.a;
		return $core$$Inspect$ctor$('Just', [ $core$$Inspect$arg($core$$Inspect$$i$Inspect$Maybe$inspect$sd0a3702e(value)) ]);
	} else {
	}
	return 'Nothing';
};
var $app$$Case$bytes = function () {
	var encoded = $core$$Bytes$Encode$encode($core$$Bytes$Encode$sequence([ $core$$Bytes$Encode$unsignedInt8(250), $core$$Bytes$Encode$signedInt16$($core$$Bytes$BE, -2), $core$$Bytes$Encode$unsignedInt16$($core$$Bytes$LE, 65000), $core$$Bytes$Encode$signedInt32$($core$$Bytes$BE, -70000), $core$$Bytes$Encode$unsignedInt32$($core$$Bytes$LE, 4000000000), $core$$Bytes$Encode$float32$($core$$Bytes$BE, 1.5), $core$$Bytes$Encode$float64$($core$$Bytes$LE, -(0.25)), $core$$Bytes$Encode$bytes($core$$Bytes$fromString('xy')) ]));
	var decoder = $core$$Bytes$Decode$map5$(F5(function(a, b, c, d, e) {
				return $core$$Inspect$$i$Inspect$Array$inspect$s481937b7([ a, b, c, d ]) + ' ' + $core$$Inspect$$i$Inspect$UInt32$inspect(e);
			}), $core$$Bytes$Decode$unsignedInt8, $core$$Bytes$Decode$signedInt16($core$$Bytes$BE), $core$$Bytes$Decode$unsignedInt16($core$$Bytes$LE), $core$$Bytes$Decode$signedInt32($core$$Bytes$BE), $core$$Bytes$Decode$unsignedInt32($core$$Bytes$LE));
	var rest = $core$$Bytes$Decode$map3$(F3(function(f, g, s) {
				return $core$$Inspect$$i$Inspect$Array$inspect$sf9418aad([ f, g ]) + ' ' + $core$$Inspect$$i$Inspect$String$inspect(s);
			}), $core$$Bytes$Decode$float32($core$$Bytes$BE), $core$$Bytes$Decode$float64($core$$Bytes$LE), $core$$Bytes$Decode$string(2));
	return [ $app$$Case$row$('Bytes length', $core$$Inspect$$i$Inspect$Int$inspect($core$$Bytes$length(encoded)) + ' ' + $core$$Inspect$$i$Inspect$Bool$inspect($core$$Bytes$isEmpty($core$$Bytes$empty))), $app$$Case$row$('Bytes decode', $core$$Inspect$$i$Inspect$Maybe$inspect$sd0a3702e($core$$Bytes$Decode$decode$($core$$Bytes$Decode$map2$(F2(function(x, y) {
							return x + ' ' + y;
						}), decoder, rest), encoded))), $app$$Case$row$('Bytes strings', $core$$Inspect$$i$Inspect$Maybe$inspect$sd0a3702e($core$$Bytes$toString($core$$Bytes$fromString('hé 😃'))) + ' ' + $core$$Inspect$$i$Inspect$Int$inspect($core$$Bytes$length($core$$Bytes$flatten([ $core$$Bytes$fromString('a'), $core$$Bytes$fromString('b') ])))), $app$$Case$row$('Bytes ==', $core$$Inspect$$i$Inspect$Array$inspect$s3725294c([ A2($core$$Bytes$$i$Eq$Bytes$eq, $core$$Bytes$fromString('a'), $core$$Bytes$fromString('a')) ])), $app$$Case$row$('Bytes decode bytes', $core$$Inspect$$i$Inspect$Maybe$inspect$scea7e557($core$$Maybe$map$($core$$Bytes$toString, $core$$Bytes$Decode$decode$($core$$Bytes$Decode$bytes(2), $core$$Bytes$fromString('abc'))))), $app$$Case$row$('Bytes fromUInt8s', $core$$Inspect$$i$Inspect$Maybe$inspect$sd0a3702e($core$$Bytes$toString(_BytesPrim_fromArray($core$$Array$map$($core$$UInt8$fromInt, [ 104, 195, 169 ])))) + ' ' + $core$$Inspect$$i$Inspect$Maybe$inspect$sd0a3702e($core$$Bytes$toString(_BytesPrim_fromArray(_ArrayPrim_trToArray(function () {
							var $q127 = $core$$Array$Builder$empty(2);
							var $n0 = $core$$UInt8$fromInt(111);
							var $q126 = _ArrayPrim_trPush($q127, $n0);
							var $n1 = $core$$UInt8$fromInt(107);
							return _ArrayPrim_trPush($q126, $n1);
						}())))) + ' ' + $core$$Inspect$$i$Inspect$Int$inspect($core$$Bytes$length(_BytesPrim_fromArray([  ])))), $app$$Case$row$('Bytes.Owned', $app$$Case$owned), $app$$Case$row$('Bytes spanWithin', $core$$String$join$(' ', $core$$Array$map$($core$$String$fromInt, $app$$Case$spans))), $app$$Case$row$('Builder pushUtf8', $core$$String$join$(' ', $core$$Array$map$($core$$String$fromInt, $app$$Case$utf8s))), $app$$Case$row$('Builder spanMasked', $core$$String$join$(' ', $core$$Array$map$($core$$String$fromInt, $app$$Case$masked))), $app$$Case$row$('Builder appendNarrowed', $core$$String$join$(' / ', $core$$Array$map$(function(bs) {
					var $m0 = $core$$Array$isEmpty(bs);
					if ($m0) {
						return '-';
					} else {
					}
					return $core$$String$join$(' ', $core$$Array$map$($core$$String$fromInt, bs));
				}, $app$$Case$narrowed))) ];
}();
var $core$$Inspect$$i$Inspect$Result$inspect$s50f20f26 = function(r) {
	if (r.$ === 'Ok') {
		var value = r.a;
		return $core$$Inspect$ctor$('Ok', [ $core$$Inspect$arg($core$$Inspect$$i$Inspect$String$inspect(value)) ]);
	} else {
	}
	var error = r.a;
	return $core$$Inspect$ctor$('Err', [ $core$$Inspect$arg($core$$Json$Decode$$i$Inspect$Error$inspect(error)) ]);
};
var $core$$Inspect$$i$Inspect$Result$inspect$se0567037 = function(r) {
	if (r.$ === 'Ok') {
		var value = r.a;
		return $core$$Inspect$ctor$('Ok', [ $core$$Inspect$arg($core$$Inspect$$i$Inspect$Array$inspect$sf9418aad(value)) ]);
	} else {
	}
	var error = r.a;
	return $core$$Inspect$ctor$('Err', [ $core$$Inspect$arg($core$$Json$Decode$$i$Inspect$Error$inspect(error)) ]);
};
var $app$$Case$json = [ $app$$Case$row$('Json decode', $core$$Inspect$$i$Inspect$Result$inspect$se0567037($core$$Json$Decode$decodeString$($core$$Json$Decode$array($core$$Json$Decode$float), '[1, 2.5, -3e2]'))), $app$$Case$row$('Json encode', A2($core$$Json$Encode$encode, 0, $core$$Json$Encode$object([ { key: 'a', value: $core$$Json$Encode$float(0.1) }, { key: 'b', value: $core$$Json$Encode$string('é\n') } ]))), $app$$Case$row$('Json value', $core$$Inspect$$i$Inspect$Result$inspect$s50f20f26(function () {
			var $q128 = $core$$Json$Decode$decodeString$($core$$Json$Decode$value, '{"k": [true, null, "\\u00e9"]}');
			return $core$$Result$map$($core$$Json$Encode$encode(0), $q128);
		}())) ];
var $core$$Unicode$Tables$upperAscii = { delta: -32, hi: 122, lo: 97 };
var $core$$Unicode$Tables$upperMultiFrom = [ 223, 329, 496, 912, 944, 1415, 7830, 7831, 7832, 7833, 7834, 8016, 8018, 8020, 8022, 8064, 8065, 8066, 8067, 8068, 8069, 8070, 8071, 8072, 8073, 8074, 8075, 8076, 8077, 8078, 8079, 8080, 8081, 8082, 8083, 8084, 8085, 8086, 8087, 8088, 8089, 8090, 8091, 8092, 8093, 8094, 8095, 8096, 8097, 8098, 8099, 8100, 8101, 8102, 8103, 8104, 8105, 8106, 8107, 8108, 8109, 8110, 8111, 8114, 8115, 8116, 8118, 8119, 8124, 8130, 8131, 8132, 8134, 8135, 8140, 8146, 8147, 8150, 8151, 8162, 8163, 8164, 8166, 8167, 8178, 8179, 8180, 8182, 8183, 8188, 64256, 64257, 64258, 64259, 64260, 64261, 64262, 64275, 64276, 64277, 64278, 64279, 122773 ];
var $core$$Unicode$Tables$upperMultiTo = [ [ 83, 83 ], [ 700, 78 ], [ 74, 780 ], [ 921, 776, 769 ], [ 933, 776, 769 ], [ 1333, 1362 ], [ 72, 817 ], [ 84, 776 ], [ 87, 778 ], [ 89, 778 ], [ 65, 702 ], [ 933, 787 ], [ 933, 787, 768 ], [ 933, 787, 769 ], [ 933, 787, 834 ], [ 7944, 921 ], [ 7945, 921 ], [ 7946, 921 ], [ 7947, 921 ], [ 7948, 921 ], [ 7949, 921 ], [ 7950, 921 ], [ 7951, 921 ], [ 7944, 921 ], [ 7945, 921 ], [ 7946, 921 ], [ 7947, 921 ], [ 7948, 921 ], [ 7949, 921 ], [ 7950, 921 ], [ 7951, 921 ], [ 7976, 921 ], [ 7977, 921 ], [ 7978, 921 ], [ 7979, 921 ], [ 7980, 921 ], [ 7981, 921 ], [ 7982, 921 ], [ 7983, 921 ], [ 7976, 921 ], [ 7977, 921 ], [ 7978, 921 ], [ 7979, 921 ], [ 7980, 921 ], [ 7981, 921 ], [ 7982, 921 ], [ 7983, 921 ], [ 8040, 921 ], [ 8041, 921 ], [ 8042, 921 ], [ 8043, 921 ], [ 8044, 921 ], [ 8045, 921 ], [ 8046, 921 ], [ 8047, 921 ], [ 8040, 921 ], [ 8041, 921 ], [ 8042, 921 ], [ 8043, 921 ], [ 8044, 921 ], [ 8045, 921 ], [ 8046, 921 ], [ 8047, 921 ], [ 8122, 921 ], [ 913, 921 ], [ 902, 921 ], [ 913, 834 ], [ 913, 834, 921 ], [ 913, 921 ], [ 8138, 921 ], [ 919, 921 ], [ 905, 921 ], [ 919, 834 ], [ 919, 834, 921 ], [ 919, 921 ], [ 921, 776, 768 ], [ 921, 776, 769 ], [ 921, 834 ], [ 921, 776, 834 ], [ 933, 776, 768 ], [ 933, 776, 769 ], [ 929, 787 ], [ 933, 834 ], [ 933, 776, 834 ], [ 8186, 921 ], [ 937, 921 ], [ 911, 921 ], [ 937, 834 ], [ 937, 834, 921 ], [ 937, 921 ], [ 70, 70 ], [ 70, 73 ], [ 70, 76 ], [ 70, 70, 73 ], [ 70, 70, 76 ], [ 83, 84 ], [ 83, 84 ], [ 1348, 1350 ], [ 1348, 1333 ], [ 1348, 1339 ], [ 1358, 1350 ], [ 1348, 1341 ], [ 83, 83 ] ];
var $core$$Unicode$Lookup$upperExpansion = function(c) {
	var code = c;
	var $m0 = code < 128;
	if ($m0) {
		return $core$$Maybe$Nothing;
	} else {
	}
	return $core$$Unicode$Lookup$expansion$(code, $core$$Unicode$Tables$upperMultiFrom, $core$$Unicode$Tables$upperMultiTo);
};
var $core$$Unicode$Tables$upperRuns = [ 97, 122, -32, 181, 181, 743, 224, 246, -32, 248, 254, -32, 255, 255, 121, 257, 257, -1, 259, 259, -1, 261, 261, -1, 263, 263, -1, 265, 265, -1, 267, 267, -1, 269, 269, -1, 271, 271, -1, 273, 273, -1, 275, 275, -1, 277, 277, -1, 279, 279, -1, 281, 281, -1, 283, 283, -1, 285, 285, -1, 287, 287, -1, 289, 289, -1, 291, 291, -1, 293, 293, -1, 295, 295, -1, 297, 297, -1, 299, 299, -1, 301, 301, -1, 303, 303, -1, 305, 305, -232, 307, 307, -1, 309, 309, -1, 311, 311, -1, 314, 314, -1, 316, 316, -1, 318, 318, -1, 320, 320, -1, 322, 322, -1, 324, 324, -1, 326, 326, -1, 328, 328, -1, 331, 331, -1, 333, 333, -1, 335, 335, -1, 337, 337, -1, 339, 339, -1, 341, 341, -1, 343, 343, -1, 345, 345, -1, 347, 347, -1, 349, 349, -1, 351, 351, -1, 353, 353, -1, 355, 355, -1, 357, 357, -1, 359, 359, -1, 361, 361, -1, 363, 363, -1, 365, 365, -1, 367, 367, -1, 369, 369, -1, 371, 371, -1, 373, 373, -1, 375, 375, -1, 378, 378, -1, 380, 380, -1, 382, 382, -1, 383, 383, -300, 384, 384, 195, 387, 387, -1, 389, 389, -1, 392, 392, -1, 396, 396, -1, 402, 402, -1, 405, 405, 97, 409, 409, -1, 410, 410, 163, 411, 411, 42561, 414, 414, 130, 417, 417, -1, 419, 419, -1, 421, 421, -1, 424, 424, -1, 429, 429, -1, 432, 432, -1, 436, 436, -1, 438, 438, -1, 441, 441, -1, 445, 445, -1, 447, 447, 56, 453, 453, -1, 454, 454, -2, 456, 456, -1, 457, 457, -2, 459, 459, -1, 460, 460, -2, 462, 462, -1, 464, 464, -1, 466, 466, -1, 468, 468, -1, 470, 470, -1, 472, 472, -1, 474, 474, -1, 476, 476, -1, 477, 477, -79, 479, 479, -1, 481, 481, -1, 483, 483, -1, 485, 485, -1, 487, 487, -1, 489, 489, -1, 491, 491, -1, 493, 493, -1, 495, 495, -1, 498, 498, -1, 499, 499, -2, 501, 501, -1, 505, 505, -1, 507, 507, -1, 509, 509, -1, 511, 511, -1, 513, 513, -1, 515, 515, -1, 517, 517, -1, 519, 519, -1, 521, 521, -1, 523, 523, -1, 525, 525, -1, 527, 527, -1, 529, 529, -1, 531, 531, -1, 533, 533, -1, 535, 535, -1, 537, 537, -1, 539, 539, -1, 541, 541, -1, 543, 543, -1, 547, 547, -1, 549, 549, -1, 551, 551, -1, 553, 553, -1, 555, 555, -1, 557, 557, -1, 559, 559, -1, 561, 561, -1, 563, 563, -1, 572, 572, -1, 575, 576, 10815, 578, 578, -1, 583, 583, -1, 585, 585, -1, 587, 587, -1, 589, 589, -1, 591, 591, -1, 592, 592, 10783, 593, 593, 10780, 594, 594, 10782, 595, 595, -210, 596, 596, -206, 598, 599, -205, 601, 601, -202, 603, 603, -203, 604, 604, 42319, 608, 608, -205, 609, 609, 42315, 611, 611, -207, 612, 612, 42343, 613, 613, 42280, 614, 614, 42308, 616, 616, -209, 617, 617, -211, 618, 618, 42308, 619, 619, 10743, 620, 620, 42305, 623, 623, -211, 625, 625, 10749, 626, 626, -213, 629, 629, -214, 631, 631, 42342, 636, 636, 42342, 637, 637, 10727, 640, 640, -218, 642, 642, 42307, 643, 643, -218, 647, 647, 42282, 648, 648, -218, 649, 649, -69, 650, 651, -217, 652, 652, -71, 658, 658, -219, 669, 669, 42261, 670, 670, 42258, 837, 837, 84, 881, 881, -1, 883, 883, -1, 887, 887, -1, 891, 893, 130, 940, 940, -38, 941, 943, -37, 945, 961, -32, 962, 962, -31, 963, 971, -32, 972, 972, -64, 973, 974, -63, 976, 976, -62, 977, 977, -57, 981, 981, -47, 982, 982, -54, 983, 983, -8, 985, 985, -1, 987, 987, -1, 989, 989, -1, 991, 991, -1, 993, 993, -1, 995, 995, -1, 997, 997, -1, 999, 999, -1, 1001, 1001, -1, 1003, 1003, -1, 1005, 1005, -1, 1007, 1007, -1, 1008, 1008, -86, 1009, 1009, -80, 1010, 1010, 7, 1011, 1011, -116, 1013, 1013, -96, 1016, 1016, -1, 1019, 1019, -1, 1072, 1103, -32, 1104, 1119, -80, 1121, 1121, -1, 1123, 1123, -1, 1125, 1125, -1, 1127, 1127, -1, 1129, 1129, -1, 1131, 1131, -1, 1133, 1133, -1, 1135, 1135, -1, 1137, 1137, -1, 1139, 1139, -1, 1141, 1141, -1, 1143, 1143, -1, 1145, 1145, -1, 1147, 1147, -1, 1149, 1149, -1, 1151, 1151, -1, 1153, 1153, -1, 1163, 1163, -1, 1165, 1165, -1, 1167, 1167, -1, 1169, 1169, -1, 1171, 1171, -1, 1173, 1173, -1, 1175, 1175, -1, 1177, 1177, -1, 1179, 1179, -1, 1181, 1181, -1, 1183, 1183, -1, 1185, 1185, -1, 1187, 1187, -1, 1189, 1189, -1, 1191, 1191, -1, 1193, 1193, -1, 1195, 1195, -1, 1197, 1197, -1, 1199, 1199, -1, 1201, 1201, -1, 1203, 1203, -1, 1205, 1205, -1, 1207, 1207, -1, 1209, 1209, -1, 1211, 1211, -1, 1213, 1213, -1, 1215, 1215, -1, 1218, 1218, -1, 1220, 1220, -1, 1222, 1222, -1, 1224, 1224, -1, 1226, 1226, -1, 1228, 1228, -1, 1230, 1230, -1, 1231, 1231, -15, 1233, 1233, -1, 1235, 1235, -1, 1237, 1237, -1, 1239, 1239, -1, 1241, 1241, -1, 1243, 1243, -1, 1245, 1245, -1, 1247, 1247, -1, 1249, 1249, -1, 1251, 1251, -1, 1253, 1253, -1, 1255, 1255, -1, 1257, 1257, -1, 1259, 1259, -1, 1261, 1261, -1, 1263, 1263, -1, 1265, 1265, -1, 1267, 1267, -1, 1269, 1269, -1, 1271, 1271, -1, 1273, 1273, -1, 1275, 1275, -1, 1277, 1277, -1, 1279, 1279, -1, 1281, 1281, -1, 1283, 1283, -1, 1285, 1285, -1, 1287, 1287, -1, 1289, 1289, -1, 1291, 1291, -1, 1293, 1293, -1, 1295, 1295, -1, 1297, 1297, -1, 1299, 1299, -1, 1301, 1301, -1, 1303, 1303, -1, 1305, 1305, -1, 1307, 1307, -1, 1309, 1309, -1, 1311, 1311, -1, 1313, 1313, -1, 1315, 1315, -1, 1317, 1317, -1, 1319, 1319, -1, 1321, 1321, -1, 1323, 1323, -1, 1325, 1325, -1, 1327, 1327, -1, 1377, 1414, -48, 4304, 4346, 3008, 4349, 4351, 3008, 5112, 5117, -8, 7296, 7296, -6254, 7297, 7297, -6253, 7298, 7298, -6244, 7299, 7300, -6242, 7301, 7301, -6243, 7302, 7302, -6236, 7303, 7303, -6181, 7304, 7304, 35266, 7306, 7306, -1, 7545, 7545, 35332, 7549, 7549, 3814, 7566, 7566, 35384, 7681, 7681, -1, 7683, 7683, -1, 7685, 7685, -1, 7687, 7687, -1, 7689, 7689, -1, 7691, 7691, -1, 7693, 7693, -1, 7695, 7695, -1, 7697, 7697, -1, 7699, 7699, -1, 7701, 7701, -1, 7703, 7703, -1, 7705, 7705, -1, 7707, 7707, -1, 7709, 7709, -1, 7711, 7711, -1, 7713, 7713, -1, 7715, 7715, -1, 7717, 7717, -1, 7719, 7719, -1, 7721, 7721, -1, 7723, 7723, -1, 7725, 7725, -1, 7727, 7727, -1, 7729, 7729, -1, 7731, 7731, -1, 7733, 7733, -1, 7735, 7735, -1, 7737, 7737, -1, 7739, 7739, -1, 7741, 7741, -1, 7743, 7743, -1, 7745, 7745, -1, 7747, 7747, -1, 7749, 7749, -1, 7751, 7751, -1, 7753, 7753, -1, 7755, 7755, -1, 7757, 7757, -1, 7759, 7759, -1, 7761, 7761, -1, 7763, 7763, -1, 7765, 7765, -1, 7767, 7767, -1, 7769, 7769, -1, 7771, 7771, -1, 7773, 7773, -1, 7775, 7775, -1, 7777, 7777, -1, 7779, 7779, -1, 7781, 7781, -1, 7783, 7783, -1, 7785, 7785, -1, 7787, 7787, -1, 7789, 7789, -1, 7791, 7791, -1, 7793, 7793, -1, 7795, 7795, -1, 7797, 7797, -1, 7799, 7799, -1, 7801, 7801, -1, 7803, 7803, -1, 7805, 7805, -1, 7807, 7807, -1, 7809, 7809, -1, 7811, 7811, -1, 7813, 7813, -1, 7815, 7815, -1, 7817, 7817, -1, 7819, 7819, -1, 7821, 7821, -1, 7823, 7823, -1, 7825, 7825, -1, 7827, 7827, -1, 7829, 7829, -1, 7835, 7835, -59, 7841, 7841, -1, 7843, 7843, -1, 7845, 7845, -1, 7847, 7847, -1, 7849, 7849, -1, 7851, 7851, -1, 7853, 7853, -1, 7855, 7855, -1, 7857, 7857, -1, 7859, 7859, -1, 7861, 7861, -1, 7863, 7863, -1, 7865, 7865, -1, 7867, 7867, -1, 7869, 7869, -1, 7871, 7871, -1, 7873, 7873, -1, 7875, 7875, -1, 7877, 7877, -1, 7879, 7879, -1, 7881, 7881, -1, 7883, 7883, -1, 7885, 7885, -1, 7887, 7887, -1, 7889, 7889, -1, 7891, 7891, -1, 7893, 7893, -1, 7895, 7895, -1, 7897, 7897, -1, 7899, 7899, -1, 7901, 7901, -1, 7903, 7903, -1, 7905, 7905, -1, 7907, 7907, -1, 7909, 7909, -1, 7911, 7911, -1, 7913, 7913, -1, 7915, 7915, -1, 7917, 7917, -1, 7919, 7919, -1, 7921, 7921, -1, 7923, 7923, -1, 7925, 7925, -1, 7927, 7927, -1, 7929, 7929, -1, 7931, 7931, -1, 7933, 7933, -1, 7935, 7935, -1, 7936, 7943, 8, 7952, 7957, 8, 7968, 7975, 8, 7984, 7991, 8, 8000, 8005, 8, 8017, 8017, 8, 8019, 8019, 8, 8021, 8021, 8, 8023, 8023, 8, 8032, 8039, 8, 8048, 8049, 74, 8050, 8053, 86, 8054, 8055, 100, 8056, 8057, 128, 8058, 8059, 112, 8060, 8061, 126, 8112, 8113, 8, 8126, 8126, -7205, 8144, 8145, 8, 8160, 8161, 8, 8165, 8165, 7, 8526, 8526, -28, 8560, 8575, -16, 8580, 8580, -1, 9424, 9449, -26, 11312, 11359, -48, 11361, 11361, -1, 11365, 11365, -10795, 11366, 11366, -10792, 11368, 11368, -1, 11370, 11370, -1, 11372, 11372, -1, 11379, 11379, -1, 11382, 11382, -1, 11393, 11393, -1, 11395, 11395, -1, 11397, 11397, -1, 11399, 11399, -1, 11401, 11401, -1, 11403, 11403, -1, 11405, 11405, -1, 11407, 11407, -1, 11409, 11409, -1, 11411, 11411, -1, 11413, 11413, -1, 11415, 11415, -1, 11417, 11417, -1, 11419, 11419, -1, 11421, 11421, -1, 11423, 11423, -1, 11425, 11425, -1, 11427, 11427, -1, 11429, 11429, -1, 11431, 11431, -1, 11433, 11433, -1, 11435, 11435, -1, 11437, 11437, -1, 11439, 11439, -1, 11441, 11441, -1, 11443, 11443, -1, 11445, 11445, -1, 11447, 11447, -1, 11449, 11449, -1, 11451, 11451, -1, 11453, 11453, -1, 11455, 11455, -1, 11457, 11457, -1, 11459, 11459, -1, 11461, 11461, -1, 11463, 11463, -1, 11465, 11465, -1, 11467, 11467, -1, 11469, 11469, -1, 11471, 11471, -1, 11473, 11473, -1, 11475, 11475, -1, 11477, 11477, -1, 11479, 11479, -1, 11481, 11481, -1, 11483, 11483, -1, 11485, 11485, -1, 11487, 11487, -1, 11489, 11489, -1, 11491, 11491, -1, 11500, 11500, -1, 11502, 11502, -1, 11507, 11507, -1, 11520, 11557, -7264, 11559, 11559, -7264, 11565, 11565, -7264, 42561, 42561, -1, 42563, 42563, -1, 42565, 42565, -1, 42567, 42567, -1, 42569, 42569, -1, 42571, 42571, -1, 42573, 42573, -1, 42575, 42575, -1, 42577, 42577, -1, 42579, 42579, -1, 42581, 42581, -1, 42583, 42583, -1, 42585, 42585, -1, 42587, 42587, -1, 42589, 42589, -1, 42591, 42591, -1, 42593, 42593, -1, 42595, 42595, -1, 42597, 42597, -1, 42599, 42599, -1, 42601, 42601, -1, 42603, 42603, -1, 42605, 42605, -1, 42625, 42625, -1, 42627, 42627, -1, 42629, 42629, -1, 42631, 42631, -1, 42633, 42633, -1, 42635, 42635, -1, 42637, 42637, -1, 42639, 42639, -1, 42641, 42641, -1, 42643, 42643, -1, 42645, 42645, -1, 42647, 42647, -1, 42649, 42649, -1, 42651, 42651, -1, 42787, 42787, -1, 42789, 42789, -1, 42791, 42791, -1, 42793, 42793, -1, 42795, 42795, -1, 42797, 42797, -1, 42799, 42799, -1, 42803, 42803, -1, 42805, 42805, -1, 42807, 42807, -1, 42809, 42809, -1, 42811, 42811, -1, 42813, 42813, -1, 42815, 42815, -1, 42817, 42817, -1, 42819, 42819, -1, 42821, 42821, -1, 42823, 42823, -1, 42825, 42825, -1, 42827, 42827, -1, 42829, 42829, -1, 42831, 42831, -1, 42833, 42833, -1, 42835, 42835, -1, 42837, 42837, -1, 42839, 42839, -1, 42841, 42841, -1, 42843, 42843, -1, 42845, 42845, -1, 42847, 42847, -1, 42849, 42849, -1, 42851, 42851, -1, 42853, 42853, -1, 42855, 42855, -1, 42857, 42857, -1, 42859, 42859, -1, 42861, 42861, -1, 42863, 42863, -1, 42874, 42874, -1, 42876, 42876, -1, 42879, 42879, -1, 42881, 42881, -1, 42883, 42883, -1, 42885, 42885, -1, 42887, 42887, -1, 42892, 42892, -1, 42897, 42897, -1, 42899, 42899, -1, 42900, 42900, 48, 42903, 42903, -1, 42905, 42905, -1, 42907, 42907, -1, 42909, 42909, -1, 42911, 42911, -1, 42913, 42913, -1, 42915, 42915, -1, 42917, 42917, -1, 42919, 42919, -1, 42921, 42921, -1, 42933, 42933, -1, 42935, 42935, -1, 42937, 42937, -1, 42939, 42939, -1, 42941, 42941, -1, 42943, 42943, -1, 42945, 42945, -1, 42947, 42947, -1, 42952, 42952, -1, 42954, 42954, -1, 42957, 42957, -1, 42959, 42959, -1, 42961, 42961, -1, 42963, 42963, -1, 42965, 42965, -1, 42967, 42967, -1, 42969, 42969, -1, 42971, 42971, -1, 42998, 42998, -1, 43851, 43852, 33, 43859, 43859, -928, 43888, 43967, -38864, 65345, 65370, -32, 66600, 66639, -40, 66776, 66811, -40, 66967, 66977, -39, 66979, 66993, -39, 66995, 67001, -39, 67003, 67004, -39, 68800, 68850, -64, 68976, 68997, -32, 71872, 71903, -32, 93792, 93823, -32, 93883, 93907, -27, 122689, 122689, -1, 122697, 122697, -1, 122699, 122699, -1, 122702, 122702, -1, 122706, 122706, -1, 122729, 122729, -1, 122731, 122731, -1, 122733, 122733, -1, 122735, 122735, -1, 122739, 122739, -1, 122741, 122741, -1, 122743, 122743, -1, 122745, 122745, -1, 122747, 122747, -1, 122749, 122749, -1, 122751, 122751, -1, 125218, 125251, -34 ];
var $core$$Unicode$Lookup$upperDelta = function(c) {
	var code = c;
	var $m0 = code < 128;
	if ($m0) {
		return $core$$Unicode$Lookup$asciiDelta$(code, $core$$Unicode$Tables$upperAscii);
	} else {
	}
	return $core$$Unicode$Lookup$runValue$(code, $core$$Unicode$Tables$upperRuns);
};
var $core$$String$toUpper = function(string) {
	var $n0 = A2($core$$String$mapCase, $core$$Unicode$Lookup$upperDelta, $core$$Unicode$Lookup$upperExpansion);
	return _Str_foldl(string, '', $n0);
};
var $core$$Unicode$Tables$whitespaceAscii = { w0: 15872, w1: 1, w2: 0, w3: 0 };
var $core$$Unicode$Tables$whitespaceRanges = [ 9, 13, 32, 32, 133, 133, 160, 160, 5760, 5760, 8192, 8202, 8232, 8232, 8233, 8233, 8239, 8239, 8287, 8287, 12288, 12288 ];
var $core$$Unicode$Lookup$isWhitespace = function(c) {
	var code = c;
	var $m0 = code < 128;
	if ($m0) {
		return $core$$Unicode$Lookup$asciiBit$(code, $core$$Unicode$Tables$whitespaceAscii);
	} else {
	}
	return $core$$Unicode$Lookup$inRanges$(code, $core$$Unicode$Tables$whitespaceRanges);
};
var $core$$String$trimLeft = function(string) {
	$t0$0:
	while (true) {
		var $m1 = $core$$String$popFirst(string);
		if ($m1.$ === 'Just') {
			var first = $m1.a.first;
			var rest = $m1.a.rest;
			var $m0 = $core$$Unicode$Lookup$isWhitespace(first);
			if ($m0) {
				var $temp$string = rest;
				string = $temp$string;
				continue $t0$0;
			} else {
			}
			return string;
		} else {
		}
		return string;
	}
};
var $core$$String$trimRight = function(string) {
	$t0$0:
	while (true) {
		var $m1 = $core$$String$popLast(string);
		if ($m1.$ === 'Just') {
			var last = $m1.a.last;
			var rest = $m1.a.rest;
			var $m0 = $core$$Unicode$Lookup$isWhitespace(last);
			if ($m0) {
				var $temp$string = rest;
				string = $temp$string;
				continue $t0$0;
			} else {
			}
			return string;
		} else {
		}
		return string;
	}
};
var $core$$String$trim = function(string) {
	return $core$$String$trimRight($core$$String$trimLeft(string));
};
var $core$$String$words = function(string) {
	var step = F2(function(c, acc) {
			var $m0 = $core$$Unicode$Lookup$isWhitespace(c);
			if ($m0) {
				return { current: '', done: $core$$String$closeWord(acc) };
			} else {
			}
			return { ...acc, current: $core$$String$pushLast$(c, acc.current) };
		});
	return _ArrayPrim_trToArray($core$$String$closeWord(function () {
				var $n0 = { current: '', done: $core$$Array$Builder$empty(0) };
				return _Str_foldl(string, $n0, step);
			}()));
};
var $app$$Case$strings = [ $app$$Case$row$('String length slice', $core$$Inspect$$i$Inspect$Array$inspect$s481937b7([ $core$$String$count('héllo, 😃 world'), $core$$String$count($core$$String$slice$(1, 4, 'héllo, 😃 world')) ]) + ' ' + $core$$Inspect$$i$Inspect$String$inspect($core$$String$slice$(1, 4, 'héllo, 😃 world'))), $app$$Case$row$('String append compare', $core$$Inspect$$i$Inspect$String$inspect('héllo, 😃 world' + '!') + ' ' + $core$$Inspect$$i$Inspect$Order$inspect($core$$String$$i$Ord$String$compare$('a', '😃')) + ' ' + $core$$Inspect$$i$Inspect$Bool$inspect(true)), $app$$Case$row$('String split join', $core$$Inspect$$i$Inspect$Array$inspect$s1793c5fe($core$$String$split$(', ', 'héllo, 😃 world')) + ' ' + $core$$Inspect$$i$Inspect$String$inspect($core$$String$join$('-', [ 'a', 'b' ]))), $app$$Case$row$('String indices', $core$$Inspect$$i$Inspect$Array$inspect$s481937b7($core$$String$indices$('o', 'héllo, 😃 world')) + ' ' + $core$$Inspect$$i$Inspect$Bool$inspect($core$$String$startsWith$('hé', 'héllo, 😃 world')) + ' ' + $core$$Inspect$$i$Inspect$Maybe$inspect$s74b18397($core$$String$firstIndexOf$('o', 'héllo, 😃 world')) + ' ' + $core$$Inspect$$i$Inspect$String$inspect($core$$String$replace$('l', 'L', 'héllo, 😃 world')) + ' ' + $core$$Inspect$$i$Inspect$Bool$inspect($core$$String$contains$('😃', 'héllo, 😃 world')) + ' ' + $core$$Inspect$$i$Inspect$Bool$inspect($core$$String$endsWith$('ld', 'héllo, 😃 world')) + ' ' + $core$$Inspect$$i$Inspect$Maybe$inspect$s74b18397($core$$String$lastIndexOf$('o', 'héllo, 😃 world'))), $app$$Case$row$('String case', $core$$Inspect$$i$Inspect$Array$inspect$s1793c5fe([ $core$$String$toUpper('héllo, 😃 world'), $core$$String$toLower('ÉCOLE') ])), $app$$Case$row$('String trim words lines', $core$$Inspect$$i$Inspect$Array$inspect$s1793c5fe([ $core$$String$trim('  x  ') ]) + ' ' + $core$$Inspect$$i$Inspect$Array$inspect$s1793c5fe($core$$String$words(' a  b ')) + ' ' + $core$$Inspect$$i$Inspect$Array$inspect$s1793c5fe($core$$String$lines('a\nb'))), $app$$Case$row$('String ints', $core$$Inspect$$i$Inspect$String$inspect($core$$String$fromInt(-42)) + ' ' + $core$$Inspect$$i$Inspect$Maybe$inspect$s74b18397($core$$String$toInt('123'))), $app$$Case$row$('String chars', $core$$Inspect$$i$Inspect$Array$inspect$sab64de17($core$$String$toArray('a😃')) + ' ' + $core$$Inspect$$i$Inspect$String$inspect($core$$String$fromArray([ 120, 121 ])) + ' ' + $core$$Inspect$$i$Inspect$String$inspect($core$$String$fromChar(122))), $app$$Case$row$('String folds', $core$$Inspect$$i$Inspect$Int$inspect(_Str_foldl('ab', 0, F2(function(c, n) {
					return (n + c) | 0;
				}))) + ' ' + $core$$Inspect$$i$Inspect$String$inspect(_Str_foldr('ab', '', F2(function(c, acc) {
					return $core$$String$fromChar(c) + acc;
				})))), $app$$Case$row$('String reverse repeat', $core$$Inspect$$i$Inspect$Array$inspect$s1793c5fe([ $core$$String$reverse('a😃b'), $core$$String$repeat$(3, 'ab'), $core$$String$pad$(5, 46, 'x'), $core$$String$pushLast$(33, 'x'), $core$$String$takeLast$(2, 'abc') ])), $app$$Case$row$('String graphemes', $core$$Inspect$$i$Inspect$Array$inspect$s1793c5fe($core$$String$graphemes('éx')) + ' ' + $core$$Inspect$$i$Inspect$Int$inspect($core$$String$graphemeLength('éx')) + ' ' + $core$$Inspect$$i$Inspect$Bool$inspect(true)), $app$$Case$row$('String sized ints', $core$$Inspect$$i$Inspect$Array$inspect$s1793c5fe([ $core$$String$fromInt64(BigInt(-1)), $core$$String$fromUInt32(-1 >>> 0), $core$$String$fromUInt64($core$$UInt64$fromIntWrap(-1)) ])), $app$$Case$row$('String map keepIf', $core$$Inspect$$i$Inspect$Array$inspect$s1793c5fe([ $core$$String$map$(function(c) {
				var $m0 = $core$$Char$$i$Eq$Char$eq$(c, 97);
				if ($m0) {
					return 122;
				} else {
				}
				return c;
			}, 'ab'), $core$$String$keepIf$(function(c) {
				return $core$$Basics$notEqual$s0305d486$(c, 98);
			}, 'abc'), $core$$String$trimLeft(' x'), $core$$String$trimRight('x ') ]) + ' ' + $core$$Inspect$$i$Inspect$Maybe$inspect$sbfe3110c($core$$String$popFirst('ab'))) ];
var $app$$Case$run = function(write) {
	var rows = $core$$Array$flatten([ $app$$Case$int, $app$$Case$int64, $app$$Case$uint32, $app$$Case$uint64, $app$$Case$bigint, $app$$Case$narrow, $app$$Case$float, $app$$Case$float32, $app$$Case$chars, $app$$Case$strings, $app$$Case$arrays, $app$$Case$bytes, $app$$Case$json ]);
	return _TaskPrim_andThen(function($0) {
			return $app$$Case$tasks(write);
		}, function () {
			var $q134 = _TaskPrim_succeed({  });
			return $app$$Case$foldlHelp$q137$(write, $q134, rows, 0, _Arr_len(rows));
		}());
};
var $app$$Harness$Runner$main = $app$$Case$run(function(text) {
		return $core$$Console$write(text + '\n');
	});
_Program_export({'Harness':{'Runner':{'init':_TaskPrim_runMain($app$$Harness$Runner$main)}}});}(this.module ? this.module.exports : this));