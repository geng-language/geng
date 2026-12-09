// Html.Events' externs (geng-lang docs/browser.md §BR10, D1099). A decoder
// reads the live event one property at a time: each function here looks at
// one host value and answers through the `found` function or the `missing`
// value Geng hands it, since a Maybe is not built here (D192).

function field(name, found, missing, value) {
  if (value === null || value === undefined) {
    return missing;
  }
  var v = value[name];
  return v === undefined ? missing : found(v);
}

// An element of an array or of an array-like host object (TouchList,
// FileList, an HTMLCollection).
function index(i, found, missing, value) {
  if (value === null || value === undefined || typeof value.length !== "number") {
    return missing;
  }
  return i >= 0 && i < value.length ? found(value[i]) : missing;
}

function length(found, missing, value) {
  return value !== null && value !== undefined && typeof value.length === "number"
    ? found(value.length)
    : missing;
}

function string(found, missing, value) {
  return typeof value === "string" ? found(value) : missing;
}

function float(found, missing, value) {
  return typeof value === "number" ? found(value) : missing;
}

// An Int is a 32-bit integer (D2), so a number outside that is not one.
function int(found, missing, value) {
  return typeof value === "number" && (value | 0) === value ? found(value) : missing;
}

function bool(found, missing, value) {
  return typeof value === "boolean" ? found(value) : missing;
}

// event.getModifierState(name), the one method a decoder calls.
function modifierState(name, found, missing, value) {
  if (value === null || value === undefined || typeof value.getModifierState !== "function") {
    return missing;
  }
  return found(value.getModifierState(name) === true);
}

function isNull(value) {
  return value === null;
}

// What a handler's run answers (Ext/VirtualDom.js, "an event handler is
// { passive, run }").
function handled(message, stopPropagation, preventDefault) {
  return {
    message: message,
    stopPropagation: stopPropagation,
    preventDefault: preventDefault,
  };
}

function ignored(_) {
  return null;
}
