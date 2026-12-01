// A client for the case's own server: node's `fetch`, started without waiting,
// so that the program can read the request its server receives before it
// waits for the answer. The answer is the status, the content type and the
// body, or the name of the error when there is none.

function start(method, port, path, body, timeout, succeed, fail) {
  var answer = fetch("http://127.0.0.1:" + port + path, {
    method: method,
    body: method === "GET" ? undefined : body,
    headers: { "x-geng": "yes" },
    signal: AbortSignal.timeout(timeout),
  })
    .then(function (response) {
      return response.text().then(function (text) {
        return [
          String(response.status),
          response.headers.get("content-type") || "",
          text,
        ];
      });
    })
    .catch(function (error) {
      return [error.name];
    });
  succeed(answer);
}

function finish(answer, succeed, fail) {
  answer.then(succeed);
}

// A request written as it is on a plain socket, which `fetch` cannot send (a
// Host that is not one): the answer is the response's status line, or what
// ended the wait.
function raw(port, text, succeed, fail) {
  var net = require("node:net");
  var got = "";
  var done = false;
  var answer = function (line) {
    if (!done) {
      done = true;
      socket.destroy();
      succeed(line);
    }
  };
  var socket = net.connect(port, "127.0.0.1", function () {
    socket.write(text);
  });
  socket.on("data", function (chunk) {
    got += chunk.toString("latin1");
    var end = got.indexOf("\r\n");
    if (end >= 0) answer(got.slice(0, end));
  });
  socket.on("error", function (e) {
    answer(e.code || "error");
  });
  socket.on("close", function () {
    answer(got === "" ? "closed with no answer" : got);
  });
  socket.setTimeout(3000, function () {
    answer("no answer in 3 s");
  });
}

// A raw request started without waiting, as `start` starts `fetch`: the
// answer, for `finish`, is the response's status line.
function rawStart(port, text, succeed, fail) {
  succeed(
    new Promise(function (resolve) {
      raw(port, text, function (line) {
        resolve([line]);
      });
    }),
  );
}
