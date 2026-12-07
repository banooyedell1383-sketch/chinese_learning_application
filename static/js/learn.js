(function () {
  "use strict";

  var toast = document.getElementById("learn-toast");
  var toastText = document.getElementById("learn-toast-text");
  var toastEmoji = toast ? toast.querySelector(".toast-emoji") : null;
  var hideTimer = null;

  function fa(value) {
    return String(value).replace(/[0-9]/g, function (digit) {
      return "۰۱۲۳۴۵۶۷۸۹"[Number(digit)];
    });
  }

  /* ---------- toast ---------- */
  /* آیکون‌ها SVG هستند؛ به‌جای ایموجی سیستمی، شناسه‌ی symbol موجود در اسپرایت را عوض می‌کنیم. */
  function setToastIcon(name) {
    if (!toastEmoji) return;
    var use = toastEmoji.querySelector("use");
    if (!use) return;
    var href = use.getAttribute("href") || use.getAttribute("xlink:href") || "";
    var base = href.indexOf("#") >= 0 ? href.slice(0, href.indexOf("#")) : href;
    use.setAttribute("href", base + "#" + name);
  }

  function showToast(message, icon, tone) {
    if (!toast || !toastText) return;
    toastText.textContent = message;
    if (icon) setToastIcon(icon);
    toast.classList.toggle("is-warning", tone === "warning");
    toast.classList.add("is-visible");
    window.clearTimeout(hideTimer);
    hideTimer = window.setTimeout(function () {
      toast.classList.remove("is-visible");
    }, 5400);
  }

  /* ---------- award intro: animate the quests that were just completed ---------- */
  var awardData = document.getElementById("learn-award-data");
  if (awardData) {
    var awarded = [];
    try {
      awarded = JSON.parse(awardData.textContent || "[]");
    } catch (error) {
      awarded = [];
    }

    if (awarded.length) {
      var total = 0;
      awarded.forEach(function (item) {
        total += Number(item.xp) || 0;
        var card = document.querySelector('[data-quest="' + item.key + '"]');
        if (card) {
          card.classList.add("is-just-done");
          window.setTimeout(function () {
            card.classList.remove("is-just-done");
          }, 2600);
        }
      });

      var message =
        awarded.length === 1
          ? "مأموریت «" + awarded[0].title + "» کامل شد! +" + fa(awarded[0].xp) + " XP"
          : fa(awarded.length) + " مأموریت کامل شد! +" + fa(total) + " XP";

      window.setTimeout(function () {
        showToast(message, "trophy");
      }, 600);
    }
  }

  /* ---------- interactive map: keyboard navigation + real locked state ---------- */
  var map = document.getElementById("learn-map");
  if (map) {
    var nodes = Array.prototype.slice.call(map.querySelectorAll(".map-node"));
    var lockedMessage = function (node) {
      return node.getAttribute("data-lock-reason") || "این منطقه هنوز قفل است.";
    };

    nodes.forEach(function (node, index) {
      node.addEventListener("click", function (event) {
        if (!node.hasAttribute("data-locked")) return;
        event.preventDefault();
        showToast(lockedMessage(node), "lock", "warning");
      });

      node.addEventListener("keydown", function (event) {
        if (node.hasAttribute("data-locked") && (event.key === "Enter" || event.key === " ")) {
          event.preventDefault();
          showToast(lockedMessage(node), "lock", "warning");
          return;
        }

        var next = null;
        if (event.key === "ArrowRight" || event.key === "ArrowDown") {
          next = nodes[(index + 1) % nodes.length];
        } else if (event.key === "ArrowLeft" || event.key === "ArrowUp") {
          next = nodes[(index - 1 + nodes.length) % nodes.length];
        } else if (event.key === "Home") {
          next = nodes[0];
        } else if (event.key === "End") {
          next = nodes[nodes.length - 1];
        }

        if (next) {
          event.preventDefault();
          next.focus();
        }
      });
    });
  }

  /* ---------- dismiss the toast with Escape ---------- */
  document.addEventListener("keydown", function (event) {
    if (event.key === "Escape" && toast) {
      toast.classList.remove("is-visible");
    }
  });
})();
