// Waits that end only when `wake` ends them, so no row depends on a timer.

var parked = [];

// No cancel function, as 128 of the tree's 131 task externs have none: a
// cancelled caller is still in `parked`, and `wake` still calls it back.
function park(label, succeed, fail) {
  parked.push(function () {
    succeed({});
  });
}

// No arguments, so the whole program shares one scheduler node for it
// (§SO22.3). Its cancel function takes this run's entry out of `parked`.
function parkShared(succeed, fail) {
  var entry = function () {
    succeed({});
  };
  parked.push(entry);
  return function () {
    var i = parked.indexOf(entry);
    if (i >= 0) {
      parked.splice(i, 1);
    }
  };
}

// Calls back everything still parked, and answers how many that was.
function wake(succeed, fail) {
  var all = parked;
  parked = [];
  for (var i = 0; i < all.length; i++) {
    all[i]();
  }
  succeed(all.length);
}
