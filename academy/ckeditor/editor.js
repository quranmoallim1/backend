// SPDX-License-Identifier: GPL-2.0-or-later

import {
  BlockQuote,
  Bold,
  ClassicEditor,
  Essentials,
  Heading,
  Italic,
  Link,
  List,
  Paragraph,
  SourceEditing,
  Underline,
} from "ckeditor5";
import "ckeditor5/ckeditor5.css";
import "./editor.css";

const plugins = [
  Essentials,
  Paragraph,
  Heading,
  Bold,
  Italic,
  Underline,
  Link,
  List,
  BlockQuote,
  SourceEditing,
];

const toolbar = [
  "undo",
  "redo",
  "|",
  "sourceEditing",
  "heading",
  "|",
  "bold",
  "italic",
  "underline",
  "|",
  "bulletedList",
  "numberedList",
  "blockQuote",
  "link",
];

function initEditor(textarea) {
  if (textarea.dataset.ckeditorReady) return;
  textarea.dataset.ckeditorReady = "loading";

  const host = document.createElement("div");
  host.className = "landing-page-ckeditor";
  textarea.insertAdjacentElement("beforebegin", host);

  ClassicEditor.create({
    attachTo: host,
    licenseKey: "GPL",
    plugins,
    toolbar,
    heading: {
      options: [
        {
          model: "paragraph",
          title: "Paragraph",
          class: "ck-heading_paragraph",
        },
        {
          model: "heading2",
          view: "h2",
          title: "Heading 2",
          class: "ck-heading_heading2",
        },
        {
          model: "heading3",
          view: "h3",
          title: "Heading 3",
          class: "ck-heading_heading3",
        },
      ],
    },
    link: {
      addTargetToExternalLinks: true,
      defaultProtocol: "https://",
    },
  }).then((editor) => {
    editor.setData(textarea.value);
    textarea.hidden = true;
    textarea.dataset.ckeditorReady = "true";

    if (textarea.form) {
      textarea.form.addEventListener("submit", () => {
        const sourceEditing = editor.commands.get("sourceEditing");
        if (sourceEditing?.value) editor.execute("sourceEditing");
        textarea.value = editor.getData();
      });
    }
  }).catch((error) => {
    textarea.dataset.ckeditorReady = "failed";
    host.remove();

    const notice = document.createElement("p");
    notice.className = "errornote";
    notice.textContent =
      "The rich-text editor could not start. You can still edit the page as plain text.";
    textarea.insertAdjacentElement("beforebegin", notice);
    console.error("Could not initialize CKEditor for a landing page.", error);
  });
}

function initEditors() {
  document
    .querySelectorAll('textarea[data-ckeditor5="true"]')
    .forEach(initEditor);
}

if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", initEditors, { once: true });
} else {
  initEditors();
}
