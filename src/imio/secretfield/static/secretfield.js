// The widget of a secret field. It changes the data-state attribute of
// .secret-widget, and the stylesheet shows the parts of that state. The
// hidden replace and delete checkboxes tell the server what to do.
(function () {
  "use strict";

  function init(widget) {
    const input = widget.querySelector(".secret-widget-input");
    if (!input || widget.dataset.secretReady) {
      return;
    }
    widget.dataset.secretReady = "1";
    const reveal = widget.querySelector(".secret-widget-reveal");
    const replace = widget.querySelector(".secret-widget-replace");
    const remove = widget.querySelector(".secret-widget-delete");

    function hide() {
      input.type = "password";
      reveal.setAttribute("aria-pressed", "false");
    }

    function update() {
      widget.classList.toggle("is-dirty", input.value.trim() !== "");
    }

    function setState(state) {
      widget.dataset.state = state;
      if (replace) {
        replace.checked = state === "replacing";
      }
      if (remove) {
        remove.checked = state === "deleting";
      }
      if (state !== "empty" && state !== "replacing") {
        input.value = "";
        hide();
      }
      update();
    }

    widget.addEventListener("click", function (event) {
      const button = event.target.closest("[data-secret-action]");
      if (!button || !widget.contains(button)) {
        return;
      }
      const action = button.dataset.secretAction;
      if (action === "replace") {
        setState("replacing");
        input.focus();
      } else if (action === "delete") {
        setState("deleting");
      } else if (action === "cancel") {
        setState("locked");
      } else if (action === "reveal") {
        const shown = input.type === "text";
        input.type = shown ? "password" : "text";
        reveal.setAttribute("aria-pressed", String(!shown));
      }
    });
    input.addEventListener("input", update);
    // A browser can keep the value of a text input in its form history.
    if (input.form) {
      input.form.addEventListener("submit", hide);
    }
    setState(widget.dataset.state);
  }

  function initAll() {
    document.querySelectorAll(".secret-widget[data-state]").forEach(init);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initAll);
  } else {
    initAll();
  }
})();
