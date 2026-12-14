// The virtual DOM of `gren-lang/browser` 6.0.2 (src/Gren/Kernel/VirtualDom.js),
// carried as this package's extern file (geng-lang docs/browser.md D1096).
//
// Original work Copyright 2017-2022 Evan Czaplicki
// Modified work Copyright 2022-present The Gren CONTRIBUTORS
// Modified for Geng, 2026. BSD-3-Clause; the licence is LICENSE beside src/.
//
// What changed from stock, and nothing else (browser.md §BR9):
//
// - The kernel splicer is gone (ffi.md F7), so its tag constants are the K*
//   variables below, curried F2/A2 calls are plain calls (D194), and the
//   PROD/DEBUG blocks are one plain path.
// - The functions after "THE EXTERNS" are what `Html`, `Html.Attributes` and
//   `Browser` call. Everything a Geng value could hold is opaque to Geng: a
//   node, an attribute and a render's state are host values (`Extern.Handle`),
//   and only strings, numbers, booleans, arrays and functions cross (D192).
// - An event handler is { passive, run }, where run(event) answers
//   { message, stopPropagation, preventDefault }, or null when the event is
//   not one the handler takes. Stock's handler was a Json decoder of four
//   kinds, run by the Json kernel, which the fork does not have
//   (m1b-json.md §O22). Html.map wraps run, so stock's mapHandler bug, which
//   dropped the mapped decoder, has no counterpart here.
// - The root event node is the program's Source: a message an event makes is
//   emitted into it (F4, D1095).
// - init, the href diversion and the `lazy` family are not carried: the first
//   two belonged to Browser.application and Platform, and Html.Lazy waits
//   (D1097). The thunk machinery stays, compared with ===.

var K2_TEXT = 0;
var K2_NODE = 1;
var K2_KEYED_NODE = 2;
var K2_CUSTOM = 3;
var K2_TAGGER = 4;
var K2_THUNK = 5;
var K3_REDRAW = 0;
var K3_THUNK = 1;
var K3_TAGGER = 2;
var K3_TEXT = 3;
var K3_FACTS = 4;
var K3_CUSTOM = 5;
var K3_REMOVE_LAST = 6;
var K3_APPEND = 7;
var K3_REORDER = 8;
var K3_REMOVE = 9;
var K5_INSERT = 0;
var K5_REMOVE = 1;
var K5_MOVE = 2;

// HELPERS

var _VirtualDom_doc = typeof document !== "undefined" ? document : {};

function _VirtualDom_appendChild(parent, child) {
  parent.appendChild(child);
}

// TEXT

function _VirtualDom_text(string) {
  return {
    $: K2_TEXT,
    __text: string,
  };
}

// NODE

function _VirtualDom_descendants(kids, nodeOf) {
  for (var descendantsCount = 0, i = 0; i < kids.length; i++) {
    descendantsCount += nodeOf(kids[i]).__descendantsCount || 0;
  }
  return descendantsCount + kids.length;
}

function _VirtualDom_nodeNS(namespace, tag, factList, kids) {
  return {
    $: K2_NODE,
    __tag: tag,
    __facts: _VirtualDom_organizeFacts(factList),
    __kids: kids,
    __namespace: namespace,
    __descendantsCount: _VirtualDom_descendants(kids, function (kid) {
      return kid;
    }),
  };
}

// KEYED NODE

function _VirtualDom_keyedNodeNS(namespace, tag, factList, kids) {
  return {
    $: K2_KEYED_NODE,
    __tag: tag,
    __facts: _VirtualDom_organizeFacts(factList),
    __kids: kids,
    __namespace: namespace,
    __descendantsCount: _VirtualDom_descendants(kids, function (kid) {
      return kid.__$node;
    }),
  };
}

// CUSTOM

function _VirtualDom_custom(factList, model, render, diff) {
  return {
    $: K2_CUSTOM,
    __facts: _VirtualDom_organizeFacts(factList),
    __model: model,
    __render: render,
    __diff: diff,
  };
}

// MAP

function _VirtualDom_map(tagger, node) {
  return {
    $: K2_TAGGER,
    __tagger: tagger,
    __node: node,
    __descendantsCount: 1 + (node.__descendantsCount || 0),
  };
}

// LAZY

function _VirtualDom_thunk(view, args, thunk) {
  return {
    $: K2_THUNK,
    __view: view,
    __args: args,
    __thunk: thunk,
    __node: undefined,
  };
}

// FACTS

function _VirtualDom_on(key, handler) {
  return { $: "aK1_EVENT", __key: key, __value: handler };
}

function _VirtualDom_style(key, value) {
  return { $: "aK1_STYLE", __key: key, __value: value };
}

function _VirtualDom_property(key, value) {
  return { $: "aK1_PROP", __key: key, __value: value };
}

function _VirtualDom_attribute(key, value) {
  return { $: "aK1_ATTR", __key: key, __value: value };
}

function _VirtualDom_attributeNS(namespace, key, value) {
  return {
    $: "aK1_ATTR_NS",
    __key: key,
    __value: { __namespace: namespace, __value: value },
  };
}

// XSS ATTACK VECTOR CHECKS (stock's PROD variants)

// These were stock's, and a security review (geng-lang
// docs/security-review-2026-11-30.md L3) found three ways past them: a tag
// is matched without case, since `SCRIPT` makes a <script> that runs; a URL
// is read as the browser's URL parser reads it, which drops leading and
// trailing C0 controls and spaces and every tab, CR and LF, so that
// "\x01javascript:" and "java\tscript:" are refused as "javascript:" is; and
// `srcdoc`, whose value is a page of HTML, is kept from attributes and
// properties as innerHTML is.

function _VirtualDom_noScript(tag) {
  return String(tag).toLowerCase() == "script" ? "p" : tag;
}

function _VirtualDom_noOnOrFormAction(key) {
  return /^(on|formAction$|srcdoc$)/i.test(key) ? "data-" + key : key;
}

function _VirtualDom_noInnerHtmlOrFormAction(key) {
  return key == "innerHTML" ||
    key == "outerHTML" ||
    key == "formAction" ||
    key == "srcdoc"
    ? "data-" + key
    : key;
}

function _VirtualDom_noJavaScriptOrHtmlUri(value) {
  var url = String(value)
    .replace(/^[\u0000-\u0020]+|[\u0000-\u0020]+$/g, "")
    .replace(/[\t\n\r]/g, "");
  return /^(javascript:|data:text\/html)/i.test(url) ? "" : value;
}

// MAP FACTS

function _VirtualDom_mapAttribute(func, attr) {
  return attr.$ === "aK1_EVENT"
    ? _VirtualDom_on(attr.__key, _VirtualDom_mapHandler(func, attr.__value))
    : attr;
}

function _VirtualDom_mapHandler(func, handler) {
  var run = handler.run;
  return {
    passive: handler.passive,
    run: function (event) {
      var result = run(event);
      return result === null
        ? null
        : {
            message: func(result.message),
            stopPropagation: result.stopPropagation,
            preventDefault: result.preventDefault,
          };
    },
  };
}

// ORGANIZE FACTS

function _VirtualDom_organizeFacts(factList) {
  for (var facts = {}, i = 0; i < factList.length; i++) {
    var entry = factList[i];

    var tag = entry.$;
    var key = entry.__key;
    var value = entry.__value;

    if (tag === "aK1_PROP") {
      key === "className"
        ? _VirtualDom_addClass(facts, key, value)
        : (facts[key] = value);

      continue;
    }

    // An attribute with no name is no attribute: `attribute "" ""` is how a
    // view says "nothing here", and `setAttribute("")` throws, which drew
    // nothing at all (browser#71; geng-lang gren-open-issues.md §GI10).
    if ((tag === "aK1_ATTR" || tag === "aK1_ATTR_NS") && key === "") {
      continue;
    }

    var subFacts = facts[tag] || (facts[tag] = {});
    tag === "aK1_ATTR" && key === "class"
      ? _VirtualDom_addClass(subFacts, key, value)
      : (subFacts[key] = value);
  }

  return facts;
}

function _VirtualDom_addClass(object, key, newClass) {
  var classes = object[key];
  object[key] = classes ? classes + " " + newClass : newClass;
}

// RENDER

function _VirtualDom_render(vNode, eventNode) {
  var tag = vNode.$;

  if (tag === K2_THUNK) {
    return _VirtualDom_render(
      vNode.__node || (vNode.__node = vNode.__thunk()),
      eventNode,
    );
  }

  if (tag === K2_TEXT) {
    return _VirtualDom_doc.createTextNode(vNode.__text);
  }

  if (tag === K2_TAGGER) {
    var subNode = vNode.__node;
    var tagger = vNode.__tagger;

    while (subNode.$ === K2_TAGGER) {
      typeof tagger !== "object"
        ? (tagger = [tagger, subNode.__tagger])
        : tagger.push(subNode.__tagger);

      subNode = subNode.__node;
    }

    var subEventRoot = { __tagger: tagger, __parent: eventNode };
    var domNode = _VirtualDom_render(subNode, subEventRoot);
    domNode.gren_event_node_ref = subEventRoot;
    return domNode;
  }

  if (tag === K2_CUSTOM) {
    var domNode = vNode.__render(vNode.__model);
    _VirtualDom_applyFacts(domNode, eventNode, vNode.__facts);
    return domNode;
  }

  // at this point `tag` must be K2_NODE or K2_KEYED_NODE

  var domNode = vNode.__namespace
    ? _VirtualDom_doc.createElementNS(vNode.__namespace, vNode.__tag)
    : _VirtualDom_doc.createElement(vNode.__tag);

  for (var kids = vNode.__kids, i = 0; i < kids.length; i++) {
    _VirtualDom_appendChild(
      domNode,
      _VirtualDom_render(
        tag === K2_NODE ? kids[i] : kids[i].__$node,
        eventNode,
      ),
    );
  }

  // After the children: an `<option value="">` with no text yet already
  // answers "" for its value, so the value was not set, and once its text
  // came it answered that instead, with no `value` attribute, so a required
  // select's placeholder passed (browser#55, #82). A select's value likewise
  // needs its options there.
  _VirtualDom_applyFacts(domNode, eventNode, vNode.__facts);

  return domNode;
}

// APPLY FACTS

// Attributes, then properties with `value` and `checked` last, then styles
// and events: a range input's value set before its `step` attribute, or its
// `step` property, was rounded to the old step (browser#62; geng-lang
// gren-open-issues.md §GI10). Otherwise the view's order is kept.
function _VirtualDom_applyFacts(domNode, eventNode, facts) {
  facts.aK1_ATTR && _VirtualDom_applyAttrs(domNode, facts.aK1_ATTR);
  facts.aK1_ATTR_NS && _VirtualDom_applyAttrsNS(domNode, facts.aK1_ATTR_NS);

  for (var key in facts) {
    if (
      key !== "aK1_STYLE" &&
      key !== "aK1_EVENT" &&
      key !== "aK1_ATTR" &&
      key !== "aK1_ATTR_NS" &&
      key !== "value" &&
      key !== "checked"
    ) {
      _VirtualDom_applyProperty(domNode, key, facts[key]);
    }
  }
  "value" in facts && _VirtualDom_applyProperty(domNode, "value", facts.value);
  "checked" in facts &&
    _VirtualDom_applyProperty(domNode, "checked", facts.checked);

  facts.aK1_STYLE && _VirtualDom_applyStyles(domNode, facts.aK1_STYLE);
  facts.aK1_EVENT &&
    _VirtualDom_applyEvents(domNode, eventNode, facts.aK1_EVENT);
}

// What a removed property is set to: a string's attribute is removed, as if
// it was never set, where "" made a link to this page out of a reused `<a>`,
// an always-invalid input out of `pattern`, and a label for nothing out of
// `for` (browser#75, #83).
var _VirtualDom_REMOVED_STRING = { removed: "string" };
var _VirtualDom_REMOVED_OTHER = { removed: "other" };

var _VirtualDom_propertyAttributes = {
  className: "class",
  htmlFor: "for",
  readOnly: "readonly",
  tabIndex: "tabindex",
  maxLength: "maxlength",
  minLength: "minlength",
  acceptCharset: "accept-charset",
  httpEquiv: "http-equiv",
};

function _VirtualDom_applyProperty(domNode, key, value) {
  if (value === _VirtualDom_REMOVED_STRING || value === _VirtualDom_REMOVED_OTHER) {
    var attr = _VirtualDom_propertyAttributes[key] || key.toLowerCase();
    if (
      key !== "value" &&
      key !== "checked" &&
      domNode.hasAttribute &&
      domNode.hasAttribute(attr)
    ) {
      domNode.removeAttribute(attr);
      return;
    }
    value = value === _VirtualDom_REMOVED_STRING ? "" : null;
  }

  if (key === "checked" && _VirtualDom_heldChecked(domNode, value)) {
    return;
  }

  if ((key === "value" || key === "checked") && domNode[key] === value) {
    return;
  }

  try {
    domNode[key] = value;
  } catch (e) {
    // A property with a getter and no setter, such as a textarea's or a
    // select's `type`: in sloppy JavaScript the assignment did nothing, and
    // here it threw out of the redraw and stopped the program (browser#64,
    // #92, #93). Nothing is lost by doing nothing.
    if (!(e instanceof TypeError)) {
      throw e;
    }
  }
}

// A click on a checkbox or radio button changes `checked` before its
// listeners run, and `change` comes after them. A redraw in a click listener,
// which here is any listener with a message (the redraw is immediate),
// set `checked` back from a model that had not heard of the click, so
// `onCheck` then read the old value and the box never ticked (browser#74).
// During that click the element's `checked` is left alone, and what the
// view wanted is set once the click's events are over.
var _VirtualDom_currentEvent = null;

function _VirtualDom_heldChecked(domNode, value) {
  var event = _VirtualDom_currentEvent;
  if (!event || event.type !== "click" || event.target !== domNode) {
    // A later redraw, `onCheck`'s, is what the view wants now, and is what
    // is set once the click is over.
    domNode.grenHeldChecked && (domNode.grenHeldChecked.value = value);
    return false;
  }
  var pending = domNode.grenHeldChecked;
  domNode.grenHeldChecked = { value: value };
  if (!pending) {
    setTimeout(function () {
      var held = domNode.grenHeldChecked;
      domNode.grenHeldChecked = undefined;
      if (held && domNode.checked !== held.value) {
        domNode.checked = held.value;
      }
    }, 0);
  }
  return true;
}

// APPLY STYLES

// Removals first: removing a shorthand (`padding`) clears its longhands
// (`padding-top`), so a longhand the view still has is set after it, and the
// diff sends every style when it sends a removal (browser#57, #78). A custom
// property (`--size`) is not a field of the style object and needs
// `setProperty` (browser#63).
function _VirtualDom_applyStyles(domNode, styles) {
  var domNodeStyle = domNode.style;

  for (var key in styles) {
    styles[key] === "" && _VirtualDom_setStyle(domNodeStyle, key, "");
  }
  for (var key in styles) {
    styles[key] !== "" && _VirtualDom_setStyle(domNodeStyle, key, styles[key]);
  }
}

function _VirtualDom_setStyle(domNodeStyle, key, value) {
  if (key.charCodeAt(0) === 45 && key.charCodeAt(1) === 45) {
    value === ""
      ? domNodeStyle.removeProperty(key)
      : domNodeStyle.setProperty(key, value);
  } else {
    domNodeStyle[key] = value;
  }
}

// APPLY ATTRS

function _VirtualDom_applyAttrs(domNode, attrs) {
  for (var key in attrs) {
    var value = attrs[key];
    typeof value !== "undefined"
      ? domNode.setAttribute(key, value)
      : domNode.removeAttribute(key);
  }
}

// APPLY NAMESPACED ATTRS

function _VirtualDom_applyAttrsNS(domNode, nsAttrs) {
  for (var key in nsAttrs) {
    var pair = nsAttrs[key];
    var namespace = pair.__namespace;
    var value = pair.__value;

    typeof value !== "undefined"
      ? domNode.setAttributeNS(namespace, key, value)
      : domNode.removeAttributeNS(namespace, key);
  }
}

// APPLY EVENTS

function _VirtualDom_applyEvents(domNode, eventNode, events) {
  var allCallbacks = domNode.grenFs || (domNode.grenFs = {});

  for (var key in events) {
    var newHandler = events[key];
    var oldCallback = allCallbacks[key];

    if (!newHandler) {
      domNode.removeEventListener(key, oldCallback);
      allCallbacks[key] = undefined;
      continue;
    }

    if (oldCallback) {
      var oldHandler = oldCallback.__handler;
      if (oldHandler.passive === newHandler.passive) {
        oldCallback.__handler = newHandler;
        continue;
      }
      domNode.removeEventListener(key, oldCallback);
    }

    oldCallback = _VirtualDom_makeCallback(eventNode, newHandler);
    domNode.addEventListener(
      key,
      oldCallback,
      _VirtualDom_passiveSupported && {
        passive: newHandler.passive,
      },
    );
    allCallbacks[key] = oldCallback;
  }
}

// PASSIVE EVENTS

var _VirtualDom_passiveSupported;

try {
  window.addEventListener(
    "t",
    null,
    Object.defineProperty({}, "passive", {
      get: function () {
        _VirtualDom_passiveSupported = true;
      },
    }),
  );
} catch (e) {}

// EVENT HANDLERS

function _VirtualDom_makeCallback(eventNode, initialHandler) {
  function callback(event) {
    // A node the view no longer has delivers nothing: its tagger may already
    // be the new view's, and a `blur` as a focused input is removed, or an
    // image's late `load`, arrived as a message of another type (browser#77,
    // #86).
    if (callback.__retired) {
      return;
    }

    var outer = _VirtualDom_currentEvent;
    _VirtualDom_currentEvent = event;
    try {
      callback.__run(event);
    } finally {
      _VirtualDom_currentEvent = outer;
    }
  }

  callback.__run = function (event) {
    var result = callback.__handler.run(event);

    if (result === null) {
      return;
    }

    var message = result.message;
    var stopPropagation = result.stopPropagation;
    stopPropagation && event.stopPropagation();
    result.preventDefault && event.preventDefault();
    var currentEventNode = eventNode;
    var tagger;
    var i;
    while ((tagger = currentEventNode.__tagger)) {
      if (typeof tagger == "function") {
        message = tagger(message);
      } else {
        for (var i = tagger.length; i--; ) {
          message = tagger[i](message);
        }
      }
      currentEventNode = currentEventNode.__parent;
    }
    currentEventNode(message, stopPropagation); // stopPropagation implies isSync
  };

  callback.__handler = initialHandler;

  return callback;
}

function _VirtualDom_equalEvents(x, y) {
  return x.passive === y.passive && x.run === y.run;
}

// DIFF

// TODO: Should we do patches like in iOS?
//
// type Patch
//   = At Int Patch
//   | Batch (List Patch)
//   | Change ...
//
// How could it not be better?
//
function _VirtualDom_diff(x, y) {
  var patches = [];
  _VirtualDom_diffHelp(x, y, patches, 0);
  return patches;
}

function _VirtualDom_pushPatch(patches, type, index, data) {
  var patch = {
    $: type,
    __index: index,
    __data: data,
    __domNode: undefined,
    __eventNode: undefined,
  };
  patches.push(patch);
  return patch;
}

function _VirtualDom_diffHelp(x, y, patches, index) {
  if (x === y) {
    return;
  }

  var xType = x.$;
  var yType = y.$;

  // Bail if you run into different types of nodes. Implies that the
  // structure has changed significantly and it's not worth a diff.
  if (xType !== yType) {
    if (xType === K2_NODE && yType === K2_KEYED_NODE) {
      y = _VirtualDom_dekey(y);
      yType = K2_NODE;
    } else {
      _VirtualDom_pushPatch(patches, K3_REDRAW, index, y);
      return;
    }
  }

  // Now we know that both nodes are the same $.
  switch (yType) {
    case K2_THUNK:
      var xArgs = x.__args;
      var yArgs = y.__args;
      var i = xArgs.length;
      var same = i === yArgs.length && x.__view === y.__view;
      while (same && i--) {
        same = xArgs[i] === yArgs[i];
      }
      if (same) {
        y.__node = x.__node;
        return;
      }
      y.__node = y.__thunk();
      var subPatches = [];
      _VirtualDom_diffHelp(x.__node, y.__node, subPatches, 0);
      subPatches.length > 0 &&
        _VirtualDom_pushPatch(patches, K3_THUNK, index, subPatches);
      return;

    case K2_TAGGER:
      // gather nested taggers
      var xTaggers = x.__tagger;
      var yTaggers = y.__tagger;
      var nesting = false;

      var xSubNode = x.__node;
      while (xSubNode.$ === K2_TAGGER) {
        nesting = true;

        typeof xTaggers !== "object"
          ? (xTaggers = [xTaggers, xSubNode.__tagger])
          : xTaggers.push(xSubNode.__tagger);

        xSubNode = xSubNode.__node;
      }

      var ySubNode = y.__node;
      while (ySubNode.$ === K2_TAGGER) {
        nesting = true;

        typeof yTaggers !== "object"
          ? (yTaggers = [yTaggers, ySubNode.__tagger])
          : yTaggers.push(ySubNode.__tagger);

        ySubNode = ySubNode.__node;
      }

      // Just bail if different numbers of taggers. This implies the
      // structure of the virtual DOM has changed.
      if (nesting && xTaggers.length !== yTaggers.length) {
        _VirtualDom_pushPatch(patches, K3_REDRAW, index, y);
        return;
      }

      // check if taggers are "the same"
      if (
        nesting
          ? !_VirtualDom_pairwiseRefEqual(xTaggers, yTaggers)
          : xTaggers !== yTaggers
      ) {
        _VirtualDom_pushPatch(patches, K3_TAGGER, index, yTaggers);
      }

      // diff everything below the taggers
      _VirtualDom_diffHelp(xSubNode, ySubNode, patches, index + 1);
      return;

    case K2_TEXT:
      if (x.__text !== y.__text) {
        _VirtualDom_pushPatch(patches, K3_TEXT, index, y.__text);
      }
      return;

    case K2_NODE:
      _VirtualDom_diffNodes(x, y, patches, index, _VirtualDom_diffKids);
      return;

    case K2_KEYED_NODE:
      _VirtualDom_diffNodes(x, y, patches, index, _VirtualDom_diffKeyedKids);
      return;

    case K2_CUSTOM:
      if (x.__render !== y.__render) {
        _VirtualDom_pushPatch(patches, K3_REDRAW, index, y);
        return;
      }

      var factsDiff = _VirtualDom_diffFacts(x.__facts, y.__facts);
      factsDiff && _VirtualDom_pushPatch(patches, K3_FACTS, index, factsDiff);

      var patch = y.__diff(x.__model, y.__model);
      patch && _VirtualDom_pushPatch(patches, K3_CUSTOM, index, patch);

      return;
  }
}

// assumes the incoming arrays are the same length
function _VirtualDom_pairwiseRefEqual(as, bs) {
  for (var i = 0; i < as.length; i++) {
    if (as[i] !== bs[i]) {
      return false;
    }
  }

  return true;
}

function _VirtualDom_diffNodes(x, y, patches, index, diffKids) {
  // Bail if obvious indicators have changed. Implies more serious
  // structural changes such that it's not worth it to diff.
  if (x.__tag !== y.__tag || x.__namespace !== y.__namespace) {
    _VirtualDom_pushPatch(patches, K3_REDRAW, index, y);
    return;
  }

  // An input whose kind changes is a new input: patched, a password field
  // took over what was typed in the plain field before it, and showed it
  // (browser#84; geng-lang gren-open-issues.md §GI10).
  if (x.__tag === "input" && _VirtualDom_inputType(x) !== _VirtualDom_inputType(y)) {
    _VirtualDom_pushPatch(patches, K3_REDRAW, index, y);
    return;
  }

  var factsDiff = _VirtualDom_diffFacts(x.__facts, y.__facts);
  factsDiff && _VirtualDom_pushPatch(patches, K3_FACTS, index, factsDiff);

  diffKids(x, y, patches, index);
}

function _VirtualDom_inputType(vNode) {
  var facts = vNode.__facts;
  var type = "type" in facts ? facts.type : facts.aK1_ATTR && facts.aK1_ATTR.type;
  return typeof type === "string" ? type.toLowerCase() : "text";
}

// DIFF FACTS

// TODO Instead of creating a new diff object, it's possible to just test if
// there *is* a diff. During the actual patch, do the diff again and make the
// modifications directly. This way, there's no new allocations. Worth it?
function _VirtualDom_diffFacts(x, y, category) {
  var diff;

  // look for changes and removals
  for (var xKey in x) {
    if (
      xKey === "aK1_STYLE" ||
      xKey === "aK1_EVENT" ||
      xKey === "aK1_ATTR" ||
      xKey === "aK1_ATTR_NS"
    ) {
      var subDiff = _VirtualDom_diffFacts(x[xKey], y[xKey] || {}, xKey);
      if (subDiff && xKey === "aK1_STYLE") {
        // A removal clears what the remaining styles share with it, so they
        // are all set again after it (see '_VirtualDom_applyStyles').
        for (var k in subDiff) {
          if (subDiff[k] === "") {
            var ys = y[xKey] || {};
            for (var yk in ys) {
              subDiff[yk] = ys[yk];
            }
            break;
          }
        }
      }
      if (subDiff) {
        diff = diff || {};
        diff[xKey] = subDiff;
      }
      continue;
    }

    // remove if not in the new facts
    if (!(xKey in y)) {
      diff = diff || {};
      diff[xKey] = !category
        ? typeof x[xKey] === "string"
          ? _VirtualDom_REMOVED_STRING
          : _VirtualDom_REMOVED_OTHER
        : category === "aK1_STYLE"
          ? ""
          : category === "aK1_EVENT" || category === "aK1_ATTR"
            ? undefined
            : { __namespace: x[xKey].__namespace, __value: undefined };

      continue;
    }

    var xValue = x[xKey];
    var yValue = y[xKey];

    // reference equal, so don't worry about it
    if (
      (xValue === yValue && xKey !== "value" && xKey !== "checked") ||
      (category === "aK1_EVENT" && _VirtualDom_equalEvents(xValue, yValue))
    ) {
      continue;
    }

    diff = diff || {};
    diff[xKey] = yValue;
  }

  // add new stuff
  for (var yKey in y) {
    if (!(yKey in x)) {
      diff = diff || {};
      diff[yKey] = y[yKey];
    }
  }

  return diff;
}

// DIFF KIDS

function _VirtualDom_diffKids(xParent, yParent, patches, index) {
  var xKids = xParent.__kids;
  var yKids = yParent.__kids;

  var xLen = xKids.length;
  var yLen = yKids.length;

  // FIGURE OUT IF THERE ARE INSERTS OR REMOVALS

  if (xLen > yLen) {
    _VirtualDom_pushPatch(patches, K3_REMOVE_LAST, index, {
      __length: yLen,
      __diff: xLen - yLen,
    });
  } else if (xLen < yLen) {
    _VirtualDom_pushPatch(patches, K3_APPEND, index, {
      __length: xLen,
      __kids: yKids,
    });
  }

  // PAIRWISE DIFF EVERYTHING ELSE

  for (var minLen = xLen < yLen ? xLen : yLen, i = 0; i < minLen; i++) {
    var xKid = xKids[i];
    _VirtualDom_diffHelp(xKid, yKids[i], patches, ++index);
    index += xKid.__descendantsCount || 0;
  }
}

// KEYED DIFF

function _VirtualDom_diffKeyedKids(xParent, yParent, patches, rootIndex) {
  var localPatches = [];

  var changes = {}; // Dict String Entry
  var inserts = []; // Array { index : Int, entry : Entry }
  // type Entry = { tag : String, vnode : VNode, index : Int, data : _ }

  var xKids = xParent.__kids;
  var yKids = yParent.__kids;
  var xLen = xKids.length;
  var yLen = yKids.length;
  var xIndex = 0;
  var yIndex = 0;

  var index = rootIndex;

  while (xIndex < xLen && yIndex < yLen) {
    var x = xKids[xIndex];
    var y = yKids[yIndex];

    var xKey = x.__$key;
    var yKey = y.__$key;
    var xNode = x.__$node;
    var yNode = y.__$node;

    var newMatch = undefined;
    var oldMatch = undefined;

    // check if keys match

    if (xKey === yKey) {
      index++;
      _VirtualDom_diffHelp(xNode, yNode, localPatches, index);
      index += xNode.__descendantsCount || 0;

      xIndex++;
      yIndex++;
      continue;
    }

    // look ahead 1 to detect insertions and removals.

    var xNext = xKids[xIndex + 1];
    var yNext = yKids[yIndex + 1];

    if (xNext) {
      var xNextKey = xNext.__$key;
      var xNextNode = xNext.__$node;
      oldMatch = yKey === xNextKey;
    }

    if (yNext) {
      var yNextKey = yNext.__$key;
      var yNextNode = yNext.__$node;
      newMatch = xKey === yNextKey;
    }

    // swap x and y
    if (newMatch && oldMatch) {
      index++;
      _VirtualDom_diffHelp(xNode, yNextNode, localPatches, index);
      _VirtualDom_insertNode(
        changes,
        localPatches,
        xKey,
        yNode,
        yIndex,
        inserts,
      );
      index += xNode.__descendantsCount || 0;

      index++;
      _VirtualDom_removeNode(changes, localPatches, xKey, xNextNode, index);
      index += xNextNode.__descendantsCount || 0;

      xIndex += 2;
      yIndex += 2;
      continue;
    }

    // insert y
    if (newMatch) {
      index++;
      _VirtualDom_insertNode(
        changes,
        localPatches,
        yKey,
        yNode,
        yIndex,
        inserts,
      );
      _VirtualDom_diffHelp(xNode, yNextNode, localPatches, index);
      index += xNode.__descendantsCount || 0;

      xIndex += 1;
      yIndex += 2;
      continue;
    }

    // remove x
    if (oldMatch) {
      index++;
      _VirtualDom_removeNode(changes, localPatches, xKey, xNode, index);
      index += xNode.__descendantsCount || 0;

      index++;
      _VirtualDom_diffHelp(xNextNode, yNode, localPatches, index);
      index += xNextNode.__descendantsCount || 0;

      xIndex += 2;
      yIndex += 1;
      continue;
    }

    // remove x, insert y
    if (xNext && xNextKey === yNextKey) {
      index++;
      _VirtualDom_removeNode(changes, localPatches, xKey, xNode, index);
      _VirtualDom_insertNode(
        changes,
        localPatches,
        yKey,
        yNode,
        yIndex,
        inserts,
      );
      index += xNode.__descendantsCount || 0;

      index++;
      _VirtualDom_diffHelp(xNextNode, yNextNode, localPatches, index);
      index += xNextNode.__descendantsCount || 0;

      xIndex += 2;
      yIndex += 2;
      continue;
    }

    break;
  }

  // eat up any remaining nodes with removeNode and insertNode

  while (xIndex < xLen) {
    index++;
    var x = xKids[xIndex];
    var xNode = x.__$node;
    _VirtualDom_removeNode(changes, localPatches, x.__$key, xNode, index);
    index += xNode.__descendantsCount || 0;
    xIndex++;
  }

  while (yIndex < yLen) {
    var endInserts = endInserts || [];
    var y = yKids[yIndex];
    _VirtualDom_insertNode(
      changes,
      localPatches,
      y.__$key,
      y.__$node,
      undefined,
      endInserts,
    );
    yIndex++;
  }

  if (localPatches.length > 0 || inserts.length > 0 || endInserts) {
    _VirtualDom_pushPatch(patches, K3_REORDER, rootIndex, {
      __patches: localPatches,
      __inserts: inserts,
      __endInserts: endInserts,
    });
  }
}

// CHANGES FROM KEYED DIFF

var _VirtualDom_POSTFIX = "_grenW6BL";

function _VirtualDom_insertNode(
  changes,
  localPatches,
  key,
  vnode,
  yIndex,
  inserts,
) {
  var entry = changes[key];

  // never seen this key before
  if (!entry) {
    entry = {
      __tag: K5_INSERT,
      __vnode: vnode,
      __index: yIndex,
      __data: undefined,
    };

    inserts.push({ __index: yIndex, __entry: entry });
    changes[key] = entry;

    return;
  }

  // this key was removed earlier, a match!
  if (entry.__tag === K5_REMOVE) {
    inserts.push({ __index: yIndex, __entry: entry });

    entry.__tag = K5_MOVE;
    var subPatches = [];
    _VirtualDom_diffHelp(entry.__vnode, vnode, subPatches, entry.__index);
    entry.__index = yIndex;
    entry.__data.__data = {
      __patches: subPatches,
      __entry: entry,
    };

    return;
  }

  // this key has already been inserted or moved, a duplicate!
  _VirtualDom_insertNode(
    changes,
    localPatches,
    key + _VirtualDom_POSTFIX,
    vnode,
    yIndex,
    inserts,
  );
}

function _VirtualDom_removeNode(changes, localPatches, key, vnode, index) {
  var entry = changes[key];

  // never seen this key before
  if (!entry) {
    var patch = _VirtualDom_pushPatch(
      localPatches,
      K3_REMOVE,
      index,
      undefined,
    );

    changes[key] = {
      __tag: K5_REMOVE,
      __vnode: vnode,
      __index: index,
      __data: patch,
    };

    return;
  }

  // this key was inserted earlier, a match!
  if (entry.__tag === K5_INSERT) {
    entry.__tag = K5_MOVE;
    var subPatches = [];
    _VirtualDom_diffHelp(vnode, entry.__vnode, subPatches, index);

    _VirtualDom_pushPatch(localPatches, K3_REMOVE, index, {
      __patches: subPatches,
      __entry: entry,
    });

    return;
  }

  // this key has already been removed or moved, a duplicate!
  _VirtualDom_removeNode(
    changes,
    localPatches,
    key + _VirtualDom_POSTFIX,
    vnode,
    index,
  );
}

// ADD DOM NODES
//
// Each DOM node has an "index" assigned in order of traversal. It is important
// to minimize our crawl over the actual DOM, so these indexes (along with the
// descendantsCount of virtual nodes) let us skip touching entire subtrees of
// the DOM if we know there are no patches there.

function _VirtualDom_addDomNodes(domNode, vNode, patches, eventNode) {
  _VirtualDom_addDomNodesHelp(
    domNode,
    vNode,
    patches,
    0,
    0,
    vNode.__descendantsCount,
    eventNode,
  );
}

// assumes `patches` is non-empty and indexes increase monotonically.
function _VirtualDom_addDomNodesHelp(
  domNode,
  vNode,
  patches,
  i,
  low,
  high,
  eventNode,
) {
  var patch = patches[i];
  var index = patch.__index;

  while (index === low) {
    var patchType = patch.$;

    if (patchType === K3_THUNK) {
      _VirtualDom_addDomNodes(domNode, vNode.__node, patch.__data, eventNode);
    } else if (patchType === K3_REORDER) {
      patch.__domNode = domNode;
      patch.__eventNode = eventNode;

      var subPatches = patch.__data.__patches;
      if (subPatches.length > 0) {
        _VirtualDom_addDomNodesHelp(
          domNode,
          vNode,
          subPatches,
          0,
          low,
          high,
          eventNode,
        );
      }
    } else if (patchType === K3_REMOVE) {
      patch.__domNode = domNode;
      patch.__eventNode = eventNode;

      var data = patch.__data;
      if (data) {
        data.__entry.__data = domNode;
        var subPatches = data.__patches;
        if (subPatches.length > 0) {
          _VirtualDom_addDomNodesHelp(
            domNode,
            vNode,
            subPatches,
            0,
            low,
            high,
            eventNode,
          );
        }
      }
    } else {
      patch.__domNode = domNode;
      patch.__eventNode = eventNode;
    }

    i++;

    if (!(patch = patches[i]) || (index = patch.__index) > high) {
      return i;
    }
  }

  var tag = vNode.$;

  if (tag === K2_TAGGER) {
    var subNode = vNode.__node;

    while (subNode.$ === K2_TAGGER) {
      subNode = subNode.__node;
    }

    return _VirtualDom_addDomNodesHelp(
      domNode,
      subNode,
      patches,
      i,
      low + 1,
      high,
      domNode.gren_event_node_ref,
    );
  }

  // tag must be K2_NODE or K2_KEYED_NODE at this point

  var vKids = vNode.__kids;
  var childNodes = domNode.childNodes;
  for (var j = 0; j < vKids.length; j++) {
    low++;
    var vKid = tag === K2_NODE ? vKids[j] : vKids[j].__$node;
    var nextLow = low + (vKid.__descendantsCount || 0);
    if (low <= index && index <= nextLow) {
      i = _VirtualDom_addDomNodesHelp(
        childNodes[j],
        vKid,
        patches,
        i,
        low,
        nextLow,
        eventNode,
      );
      if (!(patch = patches[i]) || (index = patch.__index) > high) {
        return i;
      }
    }
    low = nextLow;
  }
  return i;
}

// APPLY PATCHES

function _VirtualDom_applyPatches(
  rootDomNode,
  oldVirtualNode,
  patches,
  eventNode,
) {
  if (patches.length === 0) {
    return rootDomNode;
  }

  _VirtualDom_addDomNodes(rootDomNode, oldVirtualNode, patches, eventNode);
  return _VirtualDom_applyPatchesHelp(rootDomNode, patches);
}

function _VirtualDom_applyPatchesHelp(rootDomNode, patches) {
  for (var i = 0; i < patches.length; i++) {
    var patch = patches[i];
    var localDomNode = patch.__domNode;
    var newNode = _VirtualDom_applyPatch(localDomNode, patch);
    if (localDomNode === rootDomNode) {
      rootDomNode = newNode;
    }
  }
  return rootDomNode;
}

function _VirtualDom_applyPatch(domNode, patch) {
  switch (patch.$) {
    case K3_REDRAW:
      return _VirtualDom_applyPatchRedraw(
        domNode,
        patch.__data,
        patch.__eventNode,
      );

    case K3_FACTS:
      _VirtualDom_applyFacts(domNode, patch.__eventNode, patch.__data);
      return domNode;

    case K3_TEXT:
      domNode.replaceData(0, domNode.length, patch.__data);
      return domNode;

    case K3_THUNK:
      return _VirtualDom_applyPatchesHelp(domNode, patch.__data);

    case K3_TAGGER:
      if (domNode.gren_event_node_ref) {
        domNode.gren_event_node_ref.__tagger = patch.__data;
      } else {
        domNode.gren_event_node_ref = {
          __tagger: patch.__data,
          __parent: patch.__eventNode,
        };
      }
      return domNode;

    case K3_REMOVE_LAST:
      var data = patch.__data;
      for (var i = 0; i < data.__diff; i++) {
        var gone = domNode.childNodes[data.__length];
        _VirtualDom_retire(gone);
        domNode.removeChild(gone);
      }
      return domNode;

    case K3_APPEND:
      var data = patch.__data;
      var kids = data.__kids;
      var i = data.__length;
      var theEnd = domNode.childNodes[i];
      for (; i < kids.length; i++) {
        domNode.insertBefore(
          _VirtualDom_render(kids[i], patch.__eventNode),
          theEnd,
        );
      }
      return domNode;

    case K3_REMOVE:
      var data = patch.__data;
      if (!data) {
        _VirtualDom_retire(domNode);
        domNode.parentNode.removeChild(domNode);
        return domNode;
      }
      var entry = data.__entry;
      if (typeof entry.__index !== "undefined") {
        domNode.parentNode.removeChild(domNode);
      }
      entry.__data = _VirtualDom_applyPatchesHelp(domNode, data.__patches);
      return domNode;

    case K3_REORDER:
      return _VirtualDom_applyPatchReorder(domNode, patch);

    case K3_CUSTOM:
      return patch.__data(domNode);

    default:
      throw new Error("VirtualDom: an unknown patch");
  }
}

function _VirtualDom_applyPatchRedraw(domNode, vNode, eventNode) {
  var parentNode = domNode.parentNode;
  var newNode = _VirtualDom_render(vNode, eventNode);

  if (!newNode.gren_event_node_ref) {
    newNode.gren_event_node_ref = domNode.gren_event_node_ref;
  }

  if (parentNode && newNode !== domNode) {
    _VirtualDom_retire(domNode);
    parentNode.replaceChild(newNode, domNode);
  }
  return newNode;
}

// Every listener in a subtree the view has dropped stops delivering, before
// the subtree leaves the document, since leaving it can fire `blur`.
function _VirtualDom_retire(domNode) {
  var callbacks = domNode.grenFs;
  if (callbacks) {
    for (var key in callbacks) {
      callbacks[key] && (callbacks[key].__retired = true);
    }
  }
  for (var kid = domNode.firstChild; kid; kid = kid.nextSibling) {
    _VirtualDom_retire(kid);
  }
}

function _VirtualDom_applyPatchReorder(domNode, patch) {
  var data = patch.__data;

  // remove end inserts
  var frag = _VirtualDom_applyPatchReorderEndInsertsHelp(
    data.__endInserts,
    patch,
  );

  // removals
  domNode = _VirtualDom_applyPatchesHelp(domNode, data.__patches);

  // inserts
  var inserts = data.__inserts;
  for (var i = 0; i < inserts.length; i++) {
    var insert = inserts[i];
    var entry = insert.__entry;
    var node =
      entry.__tag === K5_MOVE
        ? entry.__data
        : _VirtualDom_render(entry.__vnode, patch.__eventNode);
    domNode.insertBefore(node, domNode.childNodes[insert.__index]);
  }

  // add end inserts
  if (frag) {
    _VirtualDom_appendChild(domNode, frag);
  }

  return domNode;
}

function _VirtualDom_applyPatchReorderEndInsertsHelp(endInserts, patch) {
  if (!endInserts) {
    return;
  }

  var frag = _VirtualDom_doc.createDocumentFragment();
  for (var i = 0; i < endInserts.length; i++) {
    var insert = endInserts[i];
    var entry = insert.__entry;
    _VirtualDom_appendChild(
      frag,
      entry.__tag === K5_MOVE
        ? entry.__data
        : _VirtualDom_render(entry.__vnode, patch.__eventNode),
    );
  }
  return frag;
}

function _VirtualDom_virtualize(node) {
  // TEXT NODES

  if (node.nodeType === 3) {
    return _VirtualDom_text(node.textContent);
  }

  // WEIRD NODES

  if (node.nodeType !== 1) {
    return _VirtualDom_text("");
  }

  // ELEMENT NODES

  var attrs = node.attributes;
  var attrList = new Array(attrs.length);

  for (var i = 0; i < attrs.length; i++) {
    var attr = attrs[i];
    var name = attr.name;
    var value = attr.value;
    attrList[i] = _VirtualDom_attribute(name, value);
  }

  var tag = node.tagName.toLowerCase();
  var kids = node.childNodes;
  var kidList = new Array(kids.length);

  for (var i = 0; i < kids.length; i++) {
    kidList[i] = _VirtualDom_virtualize(kids[i]);
  }

  return _VirtualDom_nodeNS(undefined, tag, attrList, kidList);
}

function _VirtualDom_dekey(keyedNode) {
  var keyedKids = keyedNode.__kids;
  var len = keyedKids.length;
  var kids = new Array(len);

  for (var i = 0; i < len; i++) {
    kids[i] = keyedKids[i].b;
  }

  return {
    $: K2_NODE,
    __tag: keyedNode.__tag,
    __facts: keyedNode.__facts,
    __kids: kids,
    __namespace: keyedNode.__namespace,
    __descendantsCount: keyedNode.__descendantsCount,
  };
}

// THE EXTERNS
//
// Pure ones build values; `mount` and `redraw` are tasks, called with succeed
// and fail after their arguments (D193).

function text(string) {
  return _VirtualDom_text(string);
}

function node(tag, attributes, kids) {
  return _VirtualDom_nodeNS(undefined, _VirtualDom_noScript(tag), attributes, kids);
}

function nodeNS(namespace, tag, attributes, kids) {
  return _VirtualDom_nodeNS(namespace, _VirtualDom_noScript(tag), attributes, kids);
}

// A keyed node's kids arrive as two arrays, since a { key, node } record does
// not cross (D192).
function keyedNode(tag, attributes, keys, kids) {
  var keyed = new Array(kids.length);
  for (var i = 0; i < kids.length; i++) {
    keyed[i] = { __$key: keys[i], __$node: kids[i] };
  }
  return _VirtualDom_keyedNodeNS(undefined, _VirtualDom_noScript(tag), attributes, keyed);
}

// A foreign element (Html.foreign, browser.md §BR13) is stock's custom node
// with no model: its render makes the element, and its diff answers no patch,
// so after the first render only its facts are diffed and what JavaScript put
// inside it stays. The render is one function per tag, since the diff redraws
// a custom node whose render is not the one before: a changed tag is a new
// element.
var _VirtualDom_foreignRenders = Object.create(null);

function _VirtualDom_foreignUnchanged(x, y) {
  return false;
}

function foreign(tag, attributes) {
  var safe = _VirtualDom_noScript(tag);
  var render =
    _VirtualDom_foreignRenders[safe] ||
    (_VirtualDom_foreignRenders[safe] = function (t) {
      return _VirtualDom_doc.createElement(t);
    });
  return _VirtualDom_custom(attributes, safe, render, _VirtualDom_foreignUnchanged);
}

function map(tagger, html) {
  return _VirtualDom_map(tagger, html);
}

function attribute(key, value) {
  return _VirtualDom_attribute(
    _VirtualDom_noAnimatedHref(_VirtualDom_noOnOrFormAction(key), value),
    _VirtualDom_noJavaScriptOrHtmlUri(value),
  );
}

function attributeNS(namespace, key, value) {
  return _VirtualDom_attributeNS(
    namespace,
    _VirtualDom_noAnimatedHref(_VirtualDom_noOnOrFormAction(key), value),
    _VirtualDom_noJavaScriptOrHtmlUri(value),
  );
}

// An SVG animation (`animate`, `set`) names the attribute it changes with
// `attributeName`, and its `values`, `from`, `to` and `by` are what it puts
// there: `values="0;javascript:..."` starts with no `javascript:` for the
// check on values to see, and puts one on a link's `href` a step later. So an
// animation may not name an `href` or an `on...` attribute: its
// `attributeName` is kept as `data-attributeName`, and it changes nothing
// (geng-lang Svg, ohnotype's wishlist item 1).
function _VirtualDom_noAnimatedHref(key, value) {
  return /^attributeName$/i.test(key) &&
    /^\s*((xlink:)?href|on)/i.test(String(value))
    ? "data-" + key
    : key;
}

function style(key, value) {
  return _VirtualDom_style(key, value);
}

// A property's value arrives as JSON text: Html.Attributes encodes its
// Json.Value, since a Geng custom type does not cross (D192) and core does
// not expose a fold over one.
function property(key, json) {
  var value = JSON.parse(json);
  var safe =
    typeof value === "string" ? _VirtualDom_noJavaScriptOrHtmlUri(value) : value;
  return _VirtualDom_property(_VirtualDom_noInnerHtmlOrFormAction(key), safe);
}

function on(key, passive, run) {
  return _VirtualDom_on(key, { passive: passive, run: run });
}

function mapAttribute(func, attr) {
  return _VirtualDom_mapAttribute(func, attr);
}

// The element with this id becomes the program's view, or a new <div> with
// the id at the end of the body when the page has none. It is read as a
// virtual node, so the first redraw patches it rather than replacing it, as
// stock's Browser.element did. A message from an event is emitted into the
// source.
function mount(id, source, succeed, fail) {
  var domNode = _VirtualDom_doc.getElementById(id);
  if (!domNode) {
    domNode = _VirtualDom_doc.createElement("div");
    domNode.id = id;
    _VirtualDom_doc.body.appendChild(domNode);
  }
  succeed({
    domNode: domNode,
    vNode: _VirtualDom_virtualize(domNode),
    eventNode: function (message) {
      source.emit(message);
    },
  });
}

// What waits for the next draw: Browser.Navigation's intercepted
// navigations, whose scroll is restored once the view of their change is
// drawn (geng-lang docs/browser.md §BR23.4). Keyed by Symbol.for, so no extern
// needs another's names.
var _VirtualDom_drawnKey = Symbol.for("geng.browser.drawn");

function redraw(view, html, succeed, fail) {
  var patches = _VirtualDom_diff(view.vNode, html);
  view.domNode = _VirtualDom_applyPatches(view.domNode, view.vNode, patches, view.eventNode);
  view.vNode = html;
  var waiting = globalThis[_VirtualDom_drawnKey];
  if (waiting && waiting.length > 0) {
    globalThis[_VirtualDom_drawnKey] = [];
    for (var i = 0; i < waiting.length; i++) {
      waiting[i]();
    }
  }
  succeed({});
}
