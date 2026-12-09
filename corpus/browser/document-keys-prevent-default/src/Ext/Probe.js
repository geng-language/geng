// After the program's listeners, on the window in the bubbling phase, the
// probe writes down whether each keydown's default was prevented, in an
// element of its own beside the program's.
function watch(succeed, fail) {
  var out = document.createElement("p");
  out.id = "probe";
  out.textContent = "prevented:";
  document.body.appendChild(out);
  window.addEventListener("keydown", function (e) {
    out.textContent += " " + e.key + "=" + e.defaultPrevented;
  });
  succeed({});
}

// A window event for the Window listener, and a cancelable wheel event on the
// document, which a passive listener could not prevent.
function poke(succeed, fail) {
  window.dispatchEvent(new Event("geng-poke"));
  var wheel = new WheelEvent("wheel", { bubbles: true, cancelable: true, deltaY: 10 });
  document.body.dispatchEvent(wheel);
  succeed(wheel.defaultPrevented);
}
