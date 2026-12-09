// Puts the page in the two shapes of a page that cannot store, measured in
// browser.md §BR16.1: localStorage throws a SecurityError when it is read
// (a sandboxed frame), and sessionStorage is null (Firefox with storage
// turned off; here the other area, so both shapes are in one page).
function block(succeed, fail) {
  Object.defineProperty(window, "localStorage", {
    configurable: true,
    get: function () {
      throw new DOMException("The operation is insecure.", "SecurityError");
    },
  });
  Object.defineProperty(window, "sessionStorage", {
    configurable: true,
    get: function () {
      return null;
    },
  });
  succeed({});
}
