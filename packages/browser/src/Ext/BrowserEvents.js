// Browser.Events' externs (geng-lang docs/browser.md §BR11, D1095). Each
// registers a listener that emits into the program's Source and answers a
// handle; `remove` takes it back. A decoder's answer is { message } or null,
// built by `some` and `none`, since a Maybe does not cross (D192).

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

function onDocument(event, run, source, succeed, fail) {
  succeed(
    listening(document, event, function (e) {
      var result = run(e);
      if (result !== null) {
        source.emit(result.message);
      }
    }),
  );
}

function remove(handle, succeed, fail) {
  handle.stop();
  succeed({});
}

function some(message) {
  return { message: message };
}

function none(_) {
  return null;
}
