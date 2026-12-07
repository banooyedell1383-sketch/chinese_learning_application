(function () {
  "use strict";

  var form = document.querySelector("[data-onboarding]");
  if (!form) return;

  var steps = Array.prototype.slice.call(form.querySelectorAll(".onboard-step"));
  if (!steps.length) return;

  var back = document.getElementById("onboard-back");
  var next = document.getElementById("onboard-next");
  var finish = document.getElementById("onboard-finish");
  var progress = document.getElementById("onboard-progress");
  var progressFill = progress ? progress.querySelector("i") : null;
  var stepNum = document.getElementById("onboard-step-num");
  var stepText = document.getElementById("onboard-text");
  var index = steps.findIndex(function (step) {
    return step.classList.contains("is-active");
  });
  if (index < 0) index = 0;

  var faDigits = function (value) {
    return String(value).replace(/[0-9]/g, function (digit) {
      return "۰۱۲۳۴۵۶۷۸۹".charAt(Number(digit));
    });
  };

  function checkedIn(step) {
    return !!step.querySelector('input[type="radio"]:checked');
  }

  function showStep(target) {
    index = Math.max(0, Math.min(steps.length - 1, target));
    steps.forEach(function (step, position) {
      step.classList.toggle("is-active", position === index);
    });

    var total = steps.length;
    var percent = Math.round(((index + 1) / total) * 100);
    if (progressFill) progressFill.style.width = percent + "%";
    if (progress) progress.setAttribute("aria-valuenow", String(percent));
    if (stepNum) stepNum.textContent = faDigits(index + 1);
    if (stepText) stepText.textContent = "گام " + faDigits(index + 1) + " از " + faDigits(total);

    if (back) back.hidden = index === 0;
    if (next) next.hidden = index === total - 1;
    if (finish) finish.hidden = index !== total - 1;

    var active = steps[index];
    var firstInput = active.querySelector('input[type="radio"]');
    if (firstInput && !checkedIn(active)) {
      // Don't steal focus on first paint; only after navigation.
      if (form.classList.contains("is-enhanced") && index > 0) firstInput.focus({ preventScroll: true });
    }
  }

  function clearError(step) {
    var error = step.querySelector("[data-step-error]");
    if (error) error.hidden = true;
  }

  form.classList.add("is-enhanced");
  showStep(index);

  steps.forEach(function (step) {
    step.addEventListener("change", function () {
      clearError(step);
    });
  });

  if (next) {
    next.addEventListener("click", function () {
      var step = steps[index];
      if (!checkedIn(step)) {
        var error = step.querySelector("[data-step-error]");
        if (error) error.hidden = false;
        var input = step.querySelector('input[type="radio"]');
        if (input) input.focus({ preventScroll: false });
        return;
      }
      clearError(step);
      showStep(index + 1);
    });
  }

  if (back) {
    back.addEventListener("click", function () {
      clearError(steps[index]);
      showStep(index - 1);
    });
  }

  form.addEventListener("submit", function (event) {
    if (event.submitter && event.submitter.name === "skip") return;
    var missing = steps.find(function (step) { return !checkedIn(step); });
    if (missing) {
      event.preventDefault();
      showStep(steps.indexOf(missing));
      var error = missing.querySelector("[data-step-error]");
      if (error) error.hidden = false;
      var input = missing.querySelector('input[type="radio"]');
      if (input) input.focus();
    }
  });
})();
