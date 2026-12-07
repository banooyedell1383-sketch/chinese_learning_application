(function () {
  "use strict";

  function fa(value) {
    return String(value).replace(/[0-9]/g, function (digit) {
      return "۰۱۲۳۴۵۶۷۸۹"[Number(digit)];
    });
  }

  var sidebar = document.getElementById("profile-sidebar");
  var navToggle = document.getElementById("profile-nav-toggle");
  if (sidebar && navToggle) {
    sidebar.classList.add("is-enhanced");

    var setOpen = function (open) {
      sidebar.classList.toggle("is-open", open);
      navToggle.setAttribute("aria-expanded", open ? "true" : "false");
    };

    navToggle.addEventListener("click", function () {
      setOpen(!sidebar.classList.contains("is-open"));
    });

    document.addEventListener("keydown", function (event) {
      if (event.key === "Escape") setOpen(false);
    });
  }

  var avatarInput = document.getElementById("id_avatar_image");
  var previewWrap = document.getElementById("avatar-file-preview-wrap");
  var previewImage = document.getElementById("avatar-file-preview");
  var clearCheckbox = document.querySelector('input[name="avatar_image-clear"]');
  var previewUrl = "";

  function clearPreview() {
    if (previewUrl) {
      URL.revokeObjectURL(previewUrl);
      previewUrl = "";
    }
    if (previewWrap) previewWrap.hidden = true;
    if (previewImage) previewImage.removeAttribute("src");
  }

  if (avatarInput && previewWrap && previewImage) {
    avatarInput.addEventListener("change", function () {
      var file = avatarInput.files && avatarInput.files[0];
      if (!file || !/^image\//.test(file.type)) {
        clearPreview();
        return;
      }
      if (previewUrl) URL.revokeObjectURL(previewUrl);
      previewUrl = URL.createObjectURL(file);
      previewImage.src = previewUrl;
      previewWrap.hidden = false;
    });
  }

  if (clearCheckbox) {
    clearCheckbox.addEventListener("change", function () {
      if (clearCheckbox.checked) clearPreview();
    });
  }

  document.addEventListener("kawaii:favorite", function (event) {
    var detail = event.detail || {};
    if (detail.favorited) return;

    var button = document.querySelector('[data-favorite="' + detail.wordId + '"]');
    var card = button ? button.closest(".vcard") : null;
    if (card) card.remove();

    var grid = document.querySelector("[data-favorites-grid]");
    var count = document.querySelector("[data-favorite-count]");
    var empty = document.querySelector("[data-favorites-empty]");
    if (grid && count) {
      count.textContent = fa(grid.querySelectorAll(".vcard").length);
    }
    if (grid && !grid.querySelector(".vcard")) {
      grid.hidden = true;
      if (empty) empty.hidden = false;
    }
  });
})();
