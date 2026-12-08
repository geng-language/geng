// The box's width, and what it says of --size: the first time the probe runs,
// the second after the property is removed.
var widths = [];
function read(succeed, fail) {
  var box = document.getElementById("box");
  widths.push(box.offsetWidth + "px (" + JSON.stringify(box.style.getPropertyValue("--size")) + ")");
  succeed(widths.join(", then "));
}
