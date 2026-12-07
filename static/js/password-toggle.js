(function () {
  'use strict';

  function bindPeek(button) {
    var targetId = button.getAttribute('data-target');
    var input = targetId ? document.getElementById(targetId) : null;
    if (!input) input = document.getElementById('password');
    if (!input) return;

    button.addEventListener('click', function () {
      var show = input.type === 'password';
      input.type = show ? 'text' : 'password';
      button.classList.toggle('is-on', show);
      button.setAttribute('aria-label', show ? 'پنهان کردن رمز عبور' : 'نمایش رمز عبور');
      input.focus({ preventScroll: true });
      try {
        input.setSelectionRange(input.value.length, input.value.length);
      } catch (e) {
        /* some input types reject selection ranges */
      }
    });
  }

  var buttons = document.querySelectorAll('[data-peek], #peek');
  for (var i = 0; i < buttons.length; i++) bindPeek(buttons[i]);
})();
