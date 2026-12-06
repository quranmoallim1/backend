(function () {
  "use strict";

  function setStatus(widget, message) {
    var status = widget.querySelector(".academy-cloudinary-image-status");
    if (status) status.textContent = message;
  }

  function readAsDataUrl(file) {
    return new Promise(function (resolve, reject) {
      var reader = new FileReader();
      reader.onload = function () { resolve(String(reader.result || "")); };
      reader.onerror = function () { reject(new Error("Could not read the selected image.")); };
      reader.readAsDataURL(file);
    });
  }

  function csrfToken(widget) {
    var form = widget.closest("form");
    var field = form && form.querySelector('input[name="csrfmiddlewaretoken"]');
    return field ? field.value : "";
  }

  async function uploadImage(widget, fileInput) {
    var file = fileInput.files && fileInput.files[0];
    if (!file) return;
    if (!/^image\//i.test(file.type)) {
      setStatus(widget, "Choose a valid image file.");
      fileInput.value = "";
      return;
    }
    if (file.size > 5 * 1024 * 1024) {
      setStatus(widget, "Image must be 5 MB or smaller.");
      fileInput.value = "";
      return;
    }

    var token = csrfToken(widget);
    if (!token) {
      setStatus(widget, "Could not verify the admin session. Refresh and try again.");
      fileInput.value = "";
      return;
    }

    var hidden = widget.querySelector('input[type="hidden"]');
    var preview = widget.querySelector(".academy-cloudinary-image-preview");
    var image = preview && preview.querySelector("img");
    var removeButton = widget.querySelector(".academy-cloudinary-image-remove");
    fileInput.disabled = true;
    setStatus(widget, "Uploading image to Cloudinary...");
    try {
      var response = await fetch(widget.dataset.uploadUrl, {
        method: "POST",
        credentials: "same-origin",
        headers: {
          "Content-Type": "application/json",
          "X-CSRFToken": token
        },
        body: JSON.stringify({
          image: await readAsDataUrl(file),
          folder: widget.dataset.cloudinaryFolder
        })
      });
      var result;
      try {
        result = await response.json();
      } catch (error) {
        throw new Error("The upload service returned an invalid response.");
      }
      if (!response.ok) {
        throw new Error(result.detail || result.error || ("Upload failed (" + response.status + ")."));
      }
      if (!result.url || !/^https:\/\//i.test(result.url)) {
        throw new Error("The upload service did not return a secure image URL.");
      }
      hidden.value = result.url;
      image.src = result.url;
      preview.hidden = false;
      removeButton.hidden = false;
      setStatus(widget, "Featured image uploaded.");
    } catch (error) {
      setStatus(widget, "Image upload failed: " + error.message);
      fileInput.value = "";
    } finally {
      fileInput.disabled = false;
    }
  }

  function initWidget(widget) {
    var fileInput = widget.querySelector(".academy-cloudinary-image-file");
    var hidden = widget.querySelector('input[type="hidden"]');
    var preview = widget.querySelector(".academy-cloudinary-image-preview");
    var image = preview && preview.querySelector("img");
    var removeButton = widget.querySelector(".academy-cloudinary-image-remove");
    if (!fileInput || !hidden || !preview || !image || !removeButton) return;

    fileInput.addEventListener("change", function () {
      uploadImage(widget, fileInput);
    });
    removeButton.addEventListener("click", function () {
      hidden.value = "";
      fileInput.value = "";
      image.removeAttribute("src");
      preview.hidden = true;
      removeButton.hidden = true;
      setStatus(widget, "Featured image removed. Save the page to apply this change.");
    });
  }

  function init() {
    document.querySelectorAll(".academy-cloudinary-image-widget").forEach(initWidget);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
