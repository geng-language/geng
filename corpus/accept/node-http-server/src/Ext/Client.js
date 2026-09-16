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
