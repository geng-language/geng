// HttpServer's and HttpServer.Response's externs in a simulation build
// (geng-lang m4-simulation.md §SM12, §SM27). A simulation has no network and
// no client in it, so a server listens and is never asked anything: its
// listeners are added and removed, and no request is emitted. What a run can
// see is the listening itself: a second server on an address one already
// listens on in the run fails as node's does, with EADDRINUSE, and a fault
// may refuse a listen as a port held by another program would. Port 0 is
// given the next of the ephemeral ports, 32768 up, as Linux gives one.

var simListening = new Set();
var simNextPort = 32768;

function simAddress(host, port) {
  return (host.indexOf(":") >= 0 ? "[" + host + "]" : host) + ":" + port;
}

function createServer(makeError, host, port, maxBodyBytes, succeed, fail) {
  var label = "HttpServer.listen " + simAddress(host, port);
  return _GengSim.at(
    0,
    function () {
      var bound = port === 0 ? simNextPort++ : port;
      var address = simAddress(host, bound);
      if (simListening.has(address) || _GengSim.fault(label)) {
        fail(makeError("EADDRINUSE", "listen EADDRINUSE: address already in use " + address));
        return;
      }
      simListening.add(address);
      succeed({ address: address, maxBodyBytes: maxBodyBytes });
    },
    label,
  );
}

// LISTENING

// The listener is the handle, as the real one's is; nothing calls it.
function onRequest(server, requests, build, succeed, fail) {
  succeed({ server: server, requests: requests, build: build });
}

function removeListener(handle, succeed, fail) {
  succeed();
}

// RESPONDING

// There is no request to answer, so no response reaches these; a response
// a program made up itself is taken, as a finished one is.
function sendString(response, status, keys, values, body, succeed, fail) {
  return _GengSim.at(0, function () { succeed(); }, "HttpServer.Response.send " + status);
}

function sendBytes(response, status, keys, values, body, succeed, fail) {
  return _GengSim.at(0, function () { succeed(); }, "HttpServer.Response.send " + status);
}
