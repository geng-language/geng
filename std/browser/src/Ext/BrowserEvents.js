// Browser.Events' externs (geng-lang docs/browser.md §BR11, D1095). Each
// registers a listener that emits into the program's Source and answers a
// handle; `remove` takes it back. A decoder's answer is
// { message, preventDefault } or null, built by `handled` and `none`, since
// a Maybe does not cross (D192).

function listening(target, event, fn) {
  target.addEventListener(event, fn);
  return {
    stop: function () {
      target.removeEventListener(event, fn);
    },
  };
}

function onResize(tagger, source, succeed, fail) {
  succeed(
    listening(window, "resize", function () {
      source.emit(tagger(window.innerWidth, window.innerHeight));
    }),
  );
}

function onAnimationFrame(tagger, source, succeed, fail) {
  var id;
  function frame(time) {
    source.emit(tagger(time));
    id = requestAnimationFrame(frame);
  }
  id = requestAnimationFrame(frame);
  succeed({
    stop: function () {
      cancelAnimationFrame(id);
    },
  });
}

function onVisibility(tagger, source, succeed, fail) {
  succeed(
    listening(document, "visibilitychange", function () {
      source.emit(tagger(document.visibilityState === "hidden"));
    }),
  );
}

// A listener of `on` or `preventDefaultOn` (Browser.Events), on the document
// or the window. `run` answers { message, preventDefault } or null. One that
// may prevent the default is registered as not passive: Chromium, Firefox
// and WebKit all make a document's wheel listener passive unless told
// (corpus/browser/document-keys-prevent-default, browser.md §BR17), and a
// passive listener's preventDefault does nothing.
function onTarget(onWindow, event, passive, run, source, succeed, fail) {
  var target = onWindow ? window : document;
  function heard(e) {
    var result = run(e);
    if (result !== null) {
      if (result.preventDefault) {
        e.preventDefault();
      }
      source.emit(result.message);
    }
  }
  var options = { passive: passive };
  target.addEventListener(event, heard, options);
  succeed({
    stop: function () {
      target.removeEventListener(event, heard, options);
    },
  });
}

function remove(handle, succeed, fail) {
  handle.stop();
  succeed({});
}

function handled(message, preventDefault) {
  return { message: message, preventDefault: preventDefault };
}

function none(_) {
  return null;
}
