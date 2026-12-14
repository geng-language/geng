// Browser.Storage's externs (geng-lang docs/browser.md §BR16). A page that
// cannot store looks like one of three things, measured in the gate's three
// engines: reading `localStorage` throws (a sandboxed frame: SecurityError),
// the store is null (Firefox with storage turned off), or a write throws
// QuotaExceededError. The first two are `unavailable`, with the browser's
// message; the third is `full`. A value that may be missing answers an array
// of none or one, since a Maybe does not cross (D192).

function _BrowserStorage_area(session) {
  var store = session ? globalThis.sessionStorage : globalThis.localStorage;
  if (store === null || store === undefined) {
    throw new Error("the browser has storage turned off");
  }
  return store;
}

function _BrowserStorage_reason(e) {
  return e && e.message ? e.message : String(e);
}

function _BrowserStorage_isFull(e) {
  return !!e && (e.name === "QuotaExceededError" || e.code === 22);
}

function _BrowserStorage_run(unavailable, full, session, body, succeed, fail) {
  var store;
  try {
    store = _BrowserStorage_area(session);
  } catch (e) {
    fail(unavailable(_BrowserStorage_reason(e)));
    return;
  }
  var answer;
  try {
    answer = body(store);
  } catch (e) {
    fail(_BrowserStorage_isFull(e) ? full : unavailable(_BrowserStorage_reason(e)));
    return;
  }
  succeed(answer);
}

function get(unavailable, full, session, key, succeed, fail) {
  _BrowserStorage_run(unavailable, full, session, function (store) {
    var value = store.getItem(key);
    return value === null ? [] : [value];
  }, succeed, fail);
}

function set(unavailable, full, session, key, value, succeed, fail) {
  _BrowserStorage_run(unavailable, full, session, function (store) {
    store.setItem(key, value);
    return {};
  }, succeed, fail);
}

function remove(unavailable, full, session, key, succeed, fail) {
  _BrowserStorage_run(unavailable, full, session, function (store) {
    store.removeItem(key);
    return {};
  }, succeed, fail);
}

function keys(unavailable, full, session, succeed, fail) {
  _BrowserStorage_run(unavailable, full, session, function (store) {
    var answer = [];
    for (var i = 0; i < store.length; i++) {
      answer.push(store.key(i));
    }
    return answer;
  }, succeed, fail);
}

function clear(unavailable, full, session, succeed, fail) {
  _BrowserStorage_run(unavailable, full, session, function (store) {
    store.clear();
    return {};
  }, succeed, fail);
}

function _BrowserStorage_isSessionArea(area) {
  try {
    return area !== null && area === globalThis.sessionStorage;
  } catch (e) {
    return false;
  }
}

function _BrowserStorage_maybe(value) {
  return value === null || value === undefined ? [] : [value];
}

function onChange(tagger, source, succeed, fail) {
  function heard(e) {
    source.emit(
      tagger(
        _BrowserStorage_isSessionArea(e.storageArea),
        _BrowserStorage_maybe(e.key),
        _BrowserStorage_maybe(e.oldValue),
        _BrowserStorage_maybe(e.newValue),
      ),
    );
  }
  globalThis.addEventListener("storage", heard);
  succeed({
    stop: function () {
      globalThis.removeEventListener("storage", heard);
    },
  });
}

function stop(handle, succeed, fail) {
  handle.stop();
  succeed({});
}
