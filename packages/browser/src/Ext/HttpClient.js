// HttpClient.send in the browser (browser.md §BR18, Dnene143): node's
// extern (vendor/gren-lang/node, Ext/HttpClient.js) over the browser's own
// fetch. A response crosses as its status, status text, header names and
// header values, and the body, all handed to the Geng function that builds
// it. A failure crosses as a kind and a detail, except a bad status, which
// carries a whole response with its body as bytes.
//
// What the browser would refuse or quietly change is checked before fetch is
// called, so the error does not depend on the engine's wording (§BR18.1): a
// URL that does not parse or holds a user name, and a header whose name is not
// a token, whose value is not printable ASCII (WebKit sends Latin-1 as UTF-8),
// or whose name the browser keeps for itself (it drops those without a word).

function toBytes(arrayBuffer) {
  return new Uint8Array(arrayBuffer);
}

// fetch combines repeated headers with ", "; each name's values are collected
// into one array, as in node's.
function headersOf(res) {
  var names = [];
  var values = [];
  var index = {};
  for (const [key, value] of res.headers.entries()) {
    var name = key.toLowerCase();
    if (Object.prototype.hasOwnProperty.call(index, name)) {
      values[index[name]].push(value);
    } else {
      index[name] = names.length;
      names.push(name);
      values.push([value]);
    }
  }
  return { names: names, values: values };
}

function respond(makeResponse, res, body) {
  var headers = headersOf(res);
  return makeResponse(
    res.status,
    res.statusText,
    headers.names,
    headers.values,
    body,
  );
}

var _HttpClient_token = /^[!#$%&'*+.^_`|~0-9A-Za-z-]+$/;
var _HttpClient_printable = /^[\t\x20-\x7e]*$/;

// The Fetch standard's forbidden request-header names, and its two forbidden
// prefixes.
var _HttpClient_forbidden = [
  "accept-charset", "accept-encoding", "access-control-request-headers",
  "access-control-request-method", "access-control-request-private-network",
  "connection", "content-length", "cookie", "cookie2", "date", "dnt", "expect",
  "host", "keep-alive", "origin", "referer", "set-cookie", "te", "trailer",
  "transfer-encoding", "upgrade", "via",
];

function _HttpClient_headerProblem(name, value) {
  if (!_HttpClient_token.test(name)) {
    return "header name " + JSON.stringify(name) + " is not a token";
  }
  var lower = name.toLowerCase();
  if (_HttpClient_forbidden.indexOf(lower) !== -1 || lower.startsWith("sec-") || lower.startsWith("proxy-")) {
    return "header " + JSON.stringify(name) + " is the browser's own to set";
  }
  if (!_HttpClient_printable.test(value)) {
    return "header " + JSON.stringify(name) + "'s value is not printable ASCII";
  }
  return null;
}

function request(
  expectType,
  makeResponse,
  makeBadStatus,
  makeError,
  method,
  url,
  headerNames,
  headerValues,
  bodyType,
  bodyText,
  bodyBytes,
  timeoutMs,
  succeed,
  fail,
) {
  var target;
  try {
    target = new URL(url, document.baseURI);
  } catch (e) {
    fail(makeError("BAD_URL", JSON.stringify(url) + " is not a URL"));
    return;
  }
  if (target.username !== "" || target.password !== "") {
    fail(makeError("BAD_URL", JSON.stringify(url) + " holds a user name or password, which fetch refuses"));
    return;
  }

  var headers = new Headers();
  for (var i = 0; i < headerNames.length; i++) {
    for (var j = 0; j < headerValues[i].length; j++) {
      var problem = _HttpClient_headerProblem(headerNames[i], headerValues[i][j]);
      if (problem !== null) {
        fail(makeError("BAD_HEADERS", problem));
        return;
      }
      headers.append(headerNames[i], headerValues[i][j]);
    }
  }

  var body =
    bodyType === "STRING"
      ? bodyText
      : bodyType === "BYTES"
        ? bodyBytes
        : null;

  const controller = new AbortController();
  // A timer of our own, and an abort with a reason of our own: WebKit
  // reports AbortSignal.timeout as a plain AbortError (§BR18.1).
  const timeout = setTimeout(() => controller.abort("ERR_TIMEOUT"), timeoutMs);

  function succeedWith(value) {
    clearTimeout(timeout);
    succeed(value);
  }

  function failWith(value) {
    clearTimeout(timeout);
    fail(value);
  }

  var sent;
  try {
    sent = fetch(target.href, {
      method: method,
      headers: headers,
      body: body,
      signal: controller.signal,
    });
  } catch (e) {
    // fetch is specified to reject rather than throw; an engine that throws
    // is answered the same way.
    sent = Promise.reject(e);
  }

  // fetch rejects with a TypeError both when no answer could be read
  // (refused, offline, CORS) and when it refuses the request itself (a GET
  // with a body, TRACE); `refusedBeforeSending` tells the second apart.
  sent
    .then((res) => {
      if (!res.ok) {
        return res.arrayBuffer().then((b) => {
          var headers = headersOf(res);
          return () => failWith(
            makeBadStatus(
              res.status,
              res.statusText,
              headers.names,
              headers.values,
              toBytes(b),
            ),
          );
        });
      }

      switch (expectType) {
        case "NOTHING":
          return res.arrayBuffer().then((b) => {
            if (b.byteLength === 0) {
              return () => succeedWith(respond(makeResponse, res, {}));
            } else {
              return () => failWith(
                makeError(
                  "UNEXPECTED_BODY",
                  "Received response body where I expected none.",
                ),
              );
            }
          });

        case "ANYTHING":
          return () => succeedWith(respond(makeResponse, res, {}));

        case "STRING":
          return res.text().then((t) => {
            return () => succeedWith(respond(makeResponse, res, t));
          });

        // The JSON is decoded in Geng, which reports a body that is not JSON
        // as UnexpectedResponseBody, as it does one of the wrong shape.
        case "JSON":
          return res.text().then((t) => {
            return () => succeedWith(respond(makeResponse, res, t));
          });

        case "BYTES":
          return res.arrayBuffer().then((b) => {
            return () => succeedWith(respond(makeResponse, res, toBytes(b)));
          });

        case "STREAM":
          return () => succeedWith(respond(makeResponse, res, res.body));
      }
    })
    .catch((e) => {
      if (controller.signal.reason === "ERR_TIMEOUT") {
        return () => failWith(makeError("TIMEOUT", ""));
      } else if (e && e.name === "TypeError" && refusedBeforeSending(method, body)) {
        return () => failWith(makeError("UNKNOWN", method + " " + target.href + ": " + e.message));
      } else if (e && e.name === "TypeError") {
        return () => failWith(makeError("NETWORK", method + " " + target.href + ": " + e.message));
      } else {
        return () => failWith(
          makeError("UNKNOWN", method + " " + target.href + ": " + (e && e.name ? e.name + ": " + e.message : String(e))),
        );
      }
    })
    // Each step above answers how to settle rather than settling, and this
    // settles outside the chain's .catch: settling runs the Geng continuation,
    // and a crash there must not be caught as a failed request and answered a
    // second time (as node's extern does).
    .then((settle) => settle());

  return () => {
    controller.abort();
  };
}

// What fetch refuses before anything is sent, after the checks above, as
// measured (§BR18.1): a GET or HEAD with a body, and the methods the Fetch
// standard forbids. Its TypeError then is not a network failure.
function refusedBeforeSending(method, body) {
  var upper = method.toUpperCase();
  if (body !== null && (upper === "GET" || upper === "HEAD")) return true;
  return upper === "CONNECT" || upper === "TRACE" || upper === "TRACK";
}

function believe(x) {
  return x;
}

// A request under `initializeForHost base` (Dnene129; node#85): a URL that is
// not a full one is appended to the base, as it always was, and a full one is
// taken as written. Either way the result is parsed, and it must have the
// base's scheme, host and port, and a path at or under the base's, compared
// after `..` and `.` are resolved. Otherwise the answer is `refuse` with why,
// and no request is made. The check was the string append alone, so `:8080/`,
// `.evil.net/` or `@evil.net/` reached another port or host, and a full URL
// was appended to the base.
function resolveForHost(accept, refuse, base, url) {
  var baseUrl;
  try {
    baseUrl = new URL(base);
  } catch (e) {
    return refuse("the permission's base " + JSON.stringify(base) + " is not a URL");
  }
  var full = URL.canParse(url) ? url : base + url;
  var target;
  try {
    target = new URL(full);
  } catch (e) {
    return refuse(JSON.stringify(full) + " is not a URL");
  }
  if (target.protocol !== baseUrl.protocol || target.host !== baseUrl.host) {
    return refuse(
      target.href + " is not on " + baseUrl.protocol + "//" + baseUrl.host +
        ", the only host this permission reaches",
    );
  }
  var basePath = baseUrl.pathname;
  var under =
    target.pathname === basePath ||
    target.pathname.startsWith(basePath.endsWith("/") ? basePath : basePath + "/");
  if (!under) {
    return refuse(target.href + " is not under " + baseUrl.href + ", the only path this permission reaches");
  }
  return accept(target.href);
}
