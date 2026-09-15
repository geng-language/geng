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
