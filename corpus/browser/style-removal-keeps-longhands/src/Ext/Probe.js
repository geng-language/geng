// The longhands the view kept, as the page computes them.
function read(succeed, fail) {
  var style = getComputedStyle(document.getElementById("box"));
  succeed(
    "padding-top " + style.paddingTop +
      ", padding-left " + style.paddingLeft +
      ", border-left " + style.borderLeftWidth + " " + style.borderLeftStyle + " " + style.borderLeftColor +
      ", border-top " + style.borderTopWidth + " " + style.borderTopStyle,
  );
}
