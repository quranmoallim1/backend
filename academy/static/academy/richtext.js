/* Rich-text editor for staff admin pages.
 *
 * Every <textarea data-richtext> is upgraded in place: the textarea is hidden,
 * a formatting toolbar and a contenteditable surface are inserted before it,
 * and the HTML is copied back into the textarea on input and on submit.
 *
 * Formatting uses document.execCommand, which every current browser still
 * supports for these basic commands. Output is sanitised again on the website
 * before it is ever rendered to visitors.
 */
(function () {
  "use strict";

  var BUTTONS = [
    { cmd: "bold", html: "<b>B</b>", title: "Bold" },
    { cmd: "italic", html: "<i>I</i>", title: "Italic" },
    { cmd: "underline", html: "<u>U</u>", title: "Underline" },
    { block: "h2", html: "H2", title: "Section heading" },
    { block: "h3", html: "H3", title: "Small heading" },
    { block: "p", html: "P", title: "Normal paragraph" },
    { cmd: "insertUnorderedList", html: "&bull; List", title: "Bullet list" },
    { cmd: "insertOrderedList", html: "1. List", title: "Numbered list" },
    { block: "blockquote", html: "&#10077;", title: "Quote" },
    { cmd: "createLink", html: "Link", title: "Insert link", dialog: true },
    { cmd: "unlink", html: "Unlink", title: "Remove link" },
    { cmd: "removeFormat", html: "Clear", title: "Clear formatting" },
    { toggle: "source", html: "Src", title: "Show HTML source" },
  ];

  function escapeHtml(value) {
    return String(value == null ? "" : value).replace(/[&<>"']/g, function (ch) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[ch];
    });
  }

  function isBlank(html) {
    return !String(html || "")
      .replace(/<[^>]*>/g, "")
      .replace(/&nbsp;/gi, " ")
      .replace(/\s+/g, "")
      .length;
  }

  function normalise(html) {
    return isBlank(html) ? "" : String(html).trim();
  }

  function plainTextToHtml(text) {
    return String(text || "")
      .replace(/\r\n?/g, "\n")
      .split(/\n{2,}/)
      .map(function (block) {
        return "<p>" + block.split("\n").map(escapeHtml).join("<br>") + "</p>";
      })
      .join("");
  }

  function buildToolbar(editor) {
    var bar = document.createElement("div");
    bar.className = "rte-toolbar";
    bar.setAttribute("role", "toolbar");
    bar.setAttribute("aria-label", "Text formatting");

    BUTTONS.forEach(function (tool) {
      var button = document.createElement("button");
      button.type = "button";
      button.className = "rte-btn";
      button.innerHTML = tool.html;
      button.title = tool.title;
      button.setAttribute("aria-label", tool.title);
      button.addEventListener("mousedown", function (event) {
        event.preventDefault();
        editor.focus();
        if (tool.block) {
          document.execCommand("formatBlock", false, "<" + tool.block + ">");
        } else if (tool.dialog) {
          var href = window.prompt("Link address (https://...) or leave empty to remove:", "https://");
          if (href === null) return;
          href = href.trim();
          if (href) {
            document.execCommand("createLink", false, href);
          } else {
            document.execCommand("unlink", false, null);
          }
        } else if (tool.toggle) {
          // Toggle source editing mode
          editor.dataset.sourceMode = (editor.dataset.sourceMode !== "1");
          if (editor.dataset.sourceMode === "1") {
            // Switch to source mode: hide editor, show textarea with raw HTML
            var sourceTextarea = document.createElement("textarea");
            sourceTextarea.value = editor.innerHTML;
            sourceTextarea.className = "rte-source";
            sourceTextarea.style.cssText = "width:100%;height:300px;padding:10px;font-family:monospace;font-size:14px;border:1px solid var(--line);border-radius:4px;";
            editor.style.display = "none";
            editor.parentNode.insertBefore(sourceTextarea, editor);
            sourceTextarea.focus();
            sourceTextarea.select();
          } else {
            // Switch back to formatted mode: grab value from textarea, restore editor
            var sourceTextarea = editor.parentNode.querySelector(".rte-source");
            if (sourceTextarea) {
                editor.innerHTML = sourceTextarea.value;
                sourceTextarea.remove();
                editor.style.display = "";
            }
          }
        } else {
          document.execCommand(tool.cmd, false, null);
        }
      });
      bar.appendChild(button);
    });

    return bar;
  }

  function enhance(textarea) {
    if (textarea.dataset.rteReady === "true") return;
    textarea.dataset.rteReady = "true";

    var editor = document.createElement("div");
    editor.className = "rte-editor";
    editor.contentEditable = "true";
    editor.setAttribute("role", "textbox");
    editor.setAttribute("aria-multiline", "true");
    editor.setAttribute("aria-label", "Formatted text");
    editor.innerHTML = normalise(textarea.value);

    var wrapper = document.createElement("div");
    wrapper.className = "rte";
    wrapper.appendChild(buildToolbar(editor));
    wrapper.appendChild(editor);

    textarea.classList.add("rte-source");
    textarea.parentNode.insertBefore(wrapper, textarea);
    wrapper.appendChild(textarea);

    function sync() {
      textarea.value = normalise(editor.innerHTML);
    }

    editor.addEventListener("input", sync);
    editor.addEventListener("blur", sync);
    editor.addEventListener("paste", function (event) {
      if (!event.clipboardData) return;
      var text = event.clipboardData.getData("text/plain");
      if (!text) return;
      event.preventDefault();
      document.execCommand("insertHTML", false, plainTextToHtml(text));
      sync();
    });
    if (textarea.form) {
      textarea.form.addEventListener("submit", sync);
    }
  }

  function start() {
    try {
      document.execCommand("defaultParagraphSeparator", false, "p");
    } catch (error) {
      /* Older browsers fall back to their own paragraph handling. */
    }
    document.querySelectorAll("textarea[data-richtext]").forEach(enhance);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", start);
  } else {
    start();
  }
})();
