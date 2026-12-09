// Writes from another document of the same page, an about:blank frame,
// whose storage is the page's own, so the page hears them as changes.
function writeFromFrame(succeed, fail) {
  var frame = document.createElement("iframe");
  frame.style.display = "none";
  document.body.appendChild(frame);
  var w = frame.contentWindow;
  w.sessionStorage.setItem("tab", "one");
  w.localStorage.setItem("a", "1");
  w.localStorage.setItem("a", "2");
  w.localStorage.removeItem("a");
  w.localStorage.setItem("b", "3");
  // A clear of an area that is already empty is not a change, and no page
  // hears of it, so the frame leaves a key to clear.
  w.localStorage.clear();
  succeed({});
}
