// A custom element standing in for the collaboration site's canvas: it draws
// inside itself, takes `frame` as a property, and tells the program of a
// stroke with an event of its own. Defined by a task, before the program
// draws, so the element is upgraded as it is made.

function define(succeed, fail) {
  if (!customElements.get("test-board")) {
    customElements.define(
      "test-board",
      class extends HTMLElement {
        constructor() {
          super();
          this._frame = 0;
          this._connects = 0;
          this._strokes = 0;
          this._label = null;
        }

        connectedCallback() {
          this._connects += 1;
          if (!this._label) {
            var drawn = document.createElement("div");
            drawn.textContent = "drawn by JavaScript";
            this.appendChild(drawn);
            this._label = document.createElement("div");
            this.appendChild(this._label);
            var self = this;
            this.addEventListener("click", function () {
              self._strokes += 1;
              self.dispatchEvent(new CustomEvent("stroke", { detail: { n: self._strokes } }));
            });
          }
          this._show();
        }

        set frame(n) {
          this._frame = n;
          this._show();
        }

        get frame() {
          return this._frame;
        }

        _show() {
          if (this._label) {
            this._label.textContent = "frame " + this._frame + ", connected " + this._connects;
          }
        }
      },
    );
  }
  succeed({});
}
