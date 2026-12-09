function read(succeed, fail) {
  var frame = document.getElementById("frame");
  succeed(
    "srcdoc " + frame.getAttribute("srcdoc") +
      ", data-srcdoc " + frame.getAttribute("data-srcdoc") +
      ", child in the element " + (frame.textContent == "fallback") +
      ", child in the frame's page " +
      (frame.contentDocument != null && frame.contentDocument.body != null &&
        frame.contentDocument.body.textContent.indexOf("fallback") >= 0),
  );
}
