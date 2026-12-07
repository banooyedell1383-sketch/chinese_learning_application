(function () {
  "use strict";

  var deckEl = document.getElementById("deck-data");
  var stage = document.getElementById("study");
  if (!deckEl || !stage) return;

  var deck = JSON.parse(deckEl.textContent);
  if (!deck.length) return;

  var csrfToken = stage.dataset.csrf;
  var submitUrl = stage.dataset.submitUrl;

  var el = {
    flip: document.getElementById("flip"),
    actions: document.getElementById("actions"),
    tip: document.querySelector(".study-tip"),
    done: document.getElementById("done"),
    doneStats: document.getElementById("done-stats"),
    hanzi: document.getElementById("card-hanzi"),
    pinyin: document.getElementById("card-pinyin"),
    translation: document.getElementById("card-translation"),
    example: document.getElementById("card-example"),
    level: document.getElementById("card-level"),
    english: document.getElementById("card-english"),
    speak: document.getElementById("card-speak"),
    fav: document.getElementById("card-fav"),
    now: document.getElementById("progress-now"),
    fill: document.getElementById("progress-fill"),
    score: document.getElementById("score"),
    yes: document.getElementById("btn-yes"),
    no: document.getElementById("btn-no")
  };

  var index = 0;
  var flipped = false;
  var knownCount = 0;

  function fa(value) {
    return String(value).replace(/[0-9]/g, function (digit) {
      return "۰۱۲۳۴۵۶۷۸۹"[Number(digit)];
    });
  }

  function sendResult(wordId, known) {
    fetch(submitUrl, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-CSRFToken": csrfToken
      },
      body: JSON.stringify({ word_id: wordId, known: known, mode: "study" })
    }).catch(function () {
      /* offline or cancelled: keep going, it will be re-recorded next round */
    });
  }

  function paint() {
    var card = deck[index];
    el.hanzi.textContent = card.hanzi;
    el.pinyin.textContent = card.pinyin;
    el.translation.textContent = card.translation;
    el.example.textContent = card.example || "";
    el.example.hidden = !card.example;
    el.level.textContent = "HSK " + fa(card.level);
    if (el.english) {
      el.english.textContent = card.english || "";
      el.english.hidden = !card.english;
    }
    if (el.speak) el.speak.setAttribute("data-speak", card.hanzi);
    if (el.fav) {
      el.fav.setAttribute("data-favorite", String(card.id));
      el.fav.setAttribute("aria-pressed", card.favorite ? "true" : "false");
      el.fav.classList.toggle("is-on", !!card.favorite);
    }

    flipped = false;
    el.flip.classList.remove("is-flipped");
    el.actions.classList.remove("is-visible");

    el.now.textContent = fa(index + 1);
    el.fill.style.width = (index / deck.length) * 100 + "%";
    el.score.textContent = fa(knownCount) + " ✓";
  }

  function flipCard() {
    if (!el.done.hidden) return;
    flipped = !flipped;
    el.flip.classList.toggle("is-flipped", flipped);
    el.actions.classList.toggle("is-visible", flipped);
  }

  function finish() {
    if (window.KawaiiLearn) window.KawaiiLearn.logEvent("study_done", "session");
    el.flip.hidden = true;
    el.actions.hidden = true;
    if (el.tip) el.tip.hidden = true;
    el.fill.style.width = "100%";
    el.now.textContent = fa(deck.length);

    var percent = Math.round((knownCount / deck.length) * 100);
    el.doneStats.textContent =
      fa(knownCount) + " از " + fa(deck.length) + " را می‌دانستی (" + fa(percent) + "٪)";
    el.done.hidden = false;
  }

  function answer(known) {
    if (!flipped || index >= deck.length || !el.done.hidden) return;

    var card = deck[index];
    if (known) knownCount++;
    sendResult(card.id, known);

    index++;
    if (index >= deck.length) {
      finish();
    } else {
      paint();
    }
  }

  el.flip.addEventListener("click", function (event) {
    if (event.target.closest("button")) return;
    flipCard();
  });

  el.flip.addEventListener("keydown", function (event) {
    if (event.key === " " || event.key === "Enter") {
      event.preventDefault();
      flipCard();
    }
  });

  el.yes.addEventListener("click", function () { answer(true); });
  el.no.addEventListener("click", function () { answer(false); });

  document.addEventListener("keydown", function (event) {
    var onFormControl =
      event.target instanceof Element && event.target.closest("input, textarea, select");
    if (onFormControl) return;

    if (event.key === " " || event.key === "Enter") {
      if (event.target === el.flip) return; // handled above
      event.preventDefault();
      flipCard();
    } else if (event.key === "1") {
      event.preventDefault();
      answer(false);
    } else if (event.key === "2") {
      event.preventDefault();
      answer(true);
    }
  });

  paint();
})();
