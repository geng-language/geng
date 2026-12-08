// Whether the required select is valid on its placeholder, and the
// placeholder's value and attribute.
function read(succeed, fail) {
  var select = document.getElementById("req");
  var first = select.options[0];
  succeed(
    "valid " + select.checkValidity() +
      ", value " + JSON.stringify(first.value) +
      ", attribute " + first.hasAttribute("value"),
  );
}
