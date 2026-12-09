function read(succeed, fail) {
  var svg = document.getElementById("drawing");
  var circle = document.getElementById("dot");
  var inner = document.getElementById("inner");
  var anim = document.getElementById("anim");
  var link = document.getElementById("link");
  succeed(
    "svg " + svg.namespaceURI +
      ", circle " + circle.namespaceURI +
      ", html inside " + inner.namespaceURI +
      ", circle r " + circle.getAttribute("r") +
      ", class " + circle.getAttribute("class") +
      ", animation's attributeName " + anim.getAttribute("attributeName") +
      ", data-attributeName " + anim.getAttribute("data-attributeName") +
      ", link href " + link.getAttribute("href"),
  );
}
