(function () {
  "use strict";

  var csrfMeta = document.querySelector('meta[name="csrf-token"]');
  var csrfToken = csrfMeta ? csrfMeta.getAttribute("content") : "";
  var eventUrl = document.body ? document.body.getAttribute("data-event-url") : "";

  function logLearningEvent(kind, ref) {
    if (!eventUrl || !kind) return;
    fetch(eventUrl, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-CSRFToken": csrfToken
      },
      body: JSON.stringify({ kind: kind, ref: ref || "" })
    }).catch(function () {
      /* progress logging is best-effort; the UI must never break for it */
    });
  }

  window.KawaiiLearn = { logEvent: logLearningEvent };

  function fa(value) {
    return String(value).replace(/[0-9]/g, function (digit) {
      return "۰۱۲۳۴۵۶۷۸۹"[Number(digit)];
    });
  }

  function speakText(text) {
    if (!text || !window.speechSynthesis) return false;
    window.speechSynthesis.cancel();
    var utter = new SpeechSynthesisUtterance(text);
    utter.lang = "zh-CN";
    utter.rate = 0.82;
    var voices = window.speechSynthesis.getVoices();
    for (var i = 0; i < voices.length; i++) {
      var lang = (voices[i].lang || "").toLowerCase();
      if (lang.indexOf("zh") === 0) {
        utter.voice = voices[i];
        break;
      }
    }
    window.speechSynthesis.speak(utter);
    return true;
  }

  if (window.speechSynthesis) {
    window.speechSynthesis.onvoiceschanged = function () {};
  } else {
    var speakButtons = document.querySelectorAll("[data-speak]");
    for (var s = 0; s < speakButtons.length; s++) {
      speakButtons[s].disabled = true;
      speakButtons[s].title = "مرورگر این دستگاه تلفظ را پشتیبانی نمی‌کند.";
    }
  }

  var navWrap = document.getElementById("site-nav");
  var navToggle = document.getElementById("nav-toggle");
  var navTabs = document.getElementById("nav-tabs");
  if (navWrap && navToggle && navTabs) {
    var setNav = function (open) {
      navWrap.classList.toggle("is-open", open);
      navTabs.classList.toggle("is-open", open);
      navToggle.setAttribute("aria-expanded", open ? "true" : "false");
    };
    navToggle.addEventListener("click", function () {
      setNav(!navWrap.classList.contains("is-open"));
    });
    navToggle.addEventListener("keydown", function (event) {
      if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        setNav(!navWrap.classList.contains("is-open"));
      }
    });
    document.addEventListener("keydown", function (event) {
      if (event.key === "Escape") setNav(false);
    });
  }

  document.addEventListener("click", function (event) {
    var speak = event.target.closest("[data-speak]");
    if (speak && !speak.disabled) {
      speakText(speak.getAttribute("data-speak"));
    }

    var reveal = event.target.closest(".reveal-btn");
    if (reveal) {
      var panel = document.getElementById(reveal.getAttribute("aria-controls"));
      if (!panel) return;
      var show = panel.hidden;
      panel.hidden = !show;
      reveal.setAttribute("aria-expanded", show ? "true" : "false");
      reveal.textContent = show ? "پنهان کردن ترجمه" : "نمایش ترجمه";
    }

    var fav = event.target.closest("[data-favorite]");
    if (fav) toggleFavorite(fav);

    var track = event.target.closest("[data-track]");
    if (track && !track.disabled && !track.dataset.trackLogged) {
      track.dataset.trackLogged = "1";
      logLearningEvent(
        track.getAttribute("data-track"),
        track.getAttribute("data-track-ref") || ""
      );
    }
  });

  document.querySelectorAll("details[data-track]").forEach(function (detail) {
    detail.addEventListener("toggle", function () {
      if (!detail.open) return;
      logLearningEvent(
        detail.getAttribute("data-track"),
        detail.getAttribute("data-track-ref") || ""
      );
    });
  });

  function toggleFavorite(button) {
    var url = document.body.getAttribute("data-fav-url");
    var wordId = button.getAttribute("data-favorite");
    if (!url || !wordId || button.dataset.busy === "1") return;
    button.dataset.busy = "1";
    button.classList.remove("is-error");
    fetch(url, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-CSRFToken": csrfToken
      },
      body: JSON.stringify({ word_id: Number(wordId) })
    })
      .then(function (response) {
        if (!response.ok) throw new Error("favorite failed");
        return response.json();
      })
      .then(function (data) {
        var on = !!data.favorited;
        button.classList.toggle("is-on", on);
        button.setAttribute("aria-pressed", on ? "true" : "false");
        button.setAttribute("aria-label", on ? "حذف از علاقه‌مندی‌ها" : "افزودن به علاقه‌مندی‌ها");
        document.querySelectorAll('[data-favorite="' + wordId + '"]').forEach(function (other) {
          other.classList.toggle("is-on", on);
          other.setAttribute("aria-pressed", on ? "true" : "false");
        });
        document.dispatchEvent(
          new CustomEvent("kawaii:favorite", {
            detail: { wordId: String(wordId), favorited: on }
          })
        );
      })
      .catch(function () {
        button.classList.add("is-error");
      })
      .finally(function () {
        button.dataset.busy = "0";
      });
  }

  var canvas = document.getElementById("trace-canvas");
  var clearBtn = document.getElementById("trace-clear");
  if (canvas && canvas.getContext) {
    var ctx = canvas.getContext("2d");
    var drawing = false;
    var tracePad = canvas.closest("[data-track]");
    var traceLogged = false;
    var traceDrawn = false;
    ctx.lineWidth = 8;
    ctx.lineCap = "round";
    ctx.lineJoin = "round";
    ctx.strokeStyle = "#7d5cb8";

    function point(event) {
      var rect = canvas.getBoundingClientRect();
      var source = event.touches ? event.touches[0] : event;
      return {
        x: (source.clientX - rect.left) * (canvas.width / rect.width),
        y: (source.clientY - rect.top) * (canvas.height / rect.height)
      };
    }

    function start(event) {
      drawing = true;
      var p = point(event);
      ctx.beginPath();
      ctx.moveTo(p.x, p.y);
      if (event.cancelable) event.preventDefault();
    }

    function move(event) {
      if (!drawing) return;
      var p = point(event);
      ctx.lineTo(p.x, p.y);
      ctx.stroke();
      traceDrawn = true;
      if (event.cancelable) event.preventDefault();
    }

    function end() {
      drawing = false;
      if (tracePad && traceDrawn && !traceLogged) {
        traceLogged = true;
        logLearningEvent(
          tracePad.getAttribute("data-track"),
          tracePad.getAttribute("data-track-ref") || ""
        );
      }
    }

    canvas.addEventListener("pointerdown", start);
    canvas.addEventListener("pointermove", move);
    window.addEventListener("pointerup", end);
    canvas.addEventListener("touchstart", start, { passive: false });
    canvas.addEventListener("touchmove", move, { passive: false });
    window.addEventListener("touchend", end);

    if (clearBtn) {
      clearBtn.addEventListener("click", function () {
        ctx.clearRect(0, 0, canvas.width, canvas.height);
      });
    }
  }

  var recStart = document.getElementById("rec-start");
  var recStop = document.getElementById("rec-stop");
  var recAudio = document.getElementById("rec-audio");
  var recStatus = document.getElementById("rec-status");
  if (recStart && recStop && recAudio) {
    var recorder = null;
    var chunks = [];
    var stream = null;

    if (!navigator.mediaDevices || !window.MediaRecorder) {
      recStart.disabled = true;
      if (recStatus) recStatus.textContent = "ضبط صدا در این مرورگر در دسترس نیست.";
    }

    recStart.addEventListener("click", function () {
      logLearningEvent("speaking", "recorder");
      navigator.mediaDevices.getUserMedia({ audio: true }).then(function (userStream) {
        stream = userStream;
        chunks = [];
        recorder = new MediaRecorder(userStream);
        recorder.addEventListener("dataavailable", function (event) {
          if (event.data.size) chunks.push(event.data);
        });
        recorder.addEventListener("stop", function () {
          var blob = new Blob(chunks, { type: recorder.mimeType || "audio/webm" });
          recAudio.src = URL.createObjectURL(blob);
          recAudio.hidden = false;
          if (recStatus) recStatus.textContent = "ضبط آماده پخش است.";
          stream.getTracks().forEach(function (track) { track.stop(); });
        });
        recorder.start();
        recStart.hidden = true;
        recStop.hidden = false;
        if (recStatus) recStatus.textContent = "در حال ضبط… جمله را بگو.";
      }).catch(function () {
        if (recStatus) recStatus.textContent = "دسترسی به میکروفون داده نشد.";
      });
    });

    recStop.addEventListener("click", function () {
      if (recorder && recorder.state === "recording") recorder.stop();
      recStop.hidden = true;
      recStart.hidden = false;
    });
  }

  var quizApp = document.getElementById("quiz-app");
  var quizData = document.getElementById("quiz-data");
  var quizRoot = document.getElementById("quiz-root");
  if (quizApp && quizData && quizRoot) {
    var questions = JSON.parse(quizData.textContent || "[]");
    var mode = quizApp.getAttribute("data-mode");
    var submitUrl = quizApp.getAttribute("data-submit-url");
    var retryUrl = quizApp.getAttribute("data-retry");
    var index = 0;
    var correct = 0;
    var locked = false;

    function sendReview(wordId, known) {
      if (!submitUrl) return;
      fetch(submitUrl, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-CSRFToken": csrfToken
        },
        body: JSON.stringify({ word_id: wordId, known: known, mode: mode })
      }).catch(function () {});
    }

    function choiceButton(label, question) {
      var button = document.createElement("button");
      button.type = "button";
      button.className = "choice";
      button.textContent = label;
      button.addEventListener("click", function () {
        if (locked) return;
        locked = true;
        var ok = label === question.answer;
        if (ok) correct += 1;
        sendReview(question.id, ok);
        var buttons = quizRoot.querySelectorAll(".choice");
        for (var i = 0; i < buttons.length; i++) {
          buttons[i].disabled = true;
          if (buttons[i].textContent === question.answer) buttons[i].classList.add("is-correct");
          else if (buttons[i] === button && !ok) buttons[i].classList.add("is-wrong");
        }
        var explain = document.createElement("div");
        explain.className = "explain";
        var title = document.createElement("p");
        title.className = "explain-title";
        title.textContent = ok ? "درست بود." : "این بار نه — جواب درست مشخص شد.";
        explain.appendChild(title);
        var hanzi = document.createElement("p");
        hanzi.className = "zh";
        hanzi.lang = "zh";
        hanzi.textContent = question.hanzi + "  ·  " + question.pinyin;
        explain.appendChild(hanzi);
        if (question.example) {
          var example = document.createElement("p");
          example.className = "zh";
          example.lang = "zh";
          example.textContent = question.example;
          explain.appendChild(example);
        }
        var next = document.createElement("button");
        next.type = "button";
        next.className = "btn btn--sm";
        next.textContent = index + 1 >= questions.length ? "دیدن نتیجه" : "سؤال بعدی";
        next.addEventListener("click", function () {
          index += 1;
          if (index >= questions.length) finish();
          else render();
        });
        explain.appendChild(next);
        quizRoot.appendChild(explain);
      });
      return button;
    }

    function render() {
      locked = false;
      quizRoot.textContent = "";
      var question = questions[index];
      var head = document.createElement("div");
      head.className = "quiz-head";
      var progress = document.createElement("p");
      progress.textContent = "سؤال " + fa(index + 1) + " از " + fa(questions.length);
      var score = document.createElement("p");
      score.textContent = fa(correct) + " درست";
      head.appendChild(progress);
      head.appendChild(score);
      quizRoot.appendChild(head);

      var bar = document.createElement("div");
      bar.className = "bar";
      var fill = document.createElement("i");
      fill.style.width = (index / questions.length) * 100 + "%";
      bar.appendChild(fill);
      quizRoot.appendChild(bar);

      var prompt = document.createElement("div");
      prompt.className = "quiz-prompt";
      if (mode === "listening") {
        var listen = document.createElement("button");
        listen.type = "button";
        listen.className = "speak speak--lg";
        listen.setAttribute("data-speak", question.hanzi);
        listen.textContent = "پخش صوت سؤال";
        prompt.appendChild(listen);
        var hint = document.createElement("p");
        hint.className = "muted";
        hint.textContent = "کاراکتر بعد از جواب نشان داده می‌شود.";
        prompt.appendChild(hint);
      } else {
        var glyph = document.createElement("p");
        glyph.className = "quiz-hanzi zh";
        glyph.lang = "zh";
        glyph.textContent = question.hanzi;
        var py = document.createElement("p");
        py.className = "daily-py";
        py.dir = "ltr";
        py.textContent = question.pinyin;
        prompt.appendChild(glyph);
        prompt.appendChild(py);
      }
      quizRoot.appendChild(prompt);

      var list = document.createElement("div");
      list.className = "choices";
      question.choices.forEach(function (label) {
        list.appendChild(choiceButton(label, question));
      });
      quizRoot.appendChild(list);
    }

    function finish() {
      logLearningEvent(
        mode === "listening" ? "listening_done" : "quiz_done",
        "session"
      );
      quizRoot.textContent = "";
      var done = document.createElement("div");
      done.className = "study-done";
      var title = document.createElement("p");
      title.className = "done-title";
      title.textContent = "آزمون تمام شد";
      var stats = document.createElement("p");
      stats.className = "done-stats";
      var percent = Math.round((correct / questions.length) * 100);
      stats.textContent = fa(correct) + " از " + fa(questions.length) + " درست (" + fa(percent) + "٪)";
      var row = document.createElement("div");
      row.className = "row center";
      var again = document.createElement("a");
      again.className = "btn btn--sm";
      again.href = retryUrl || window.location.href;
      again.textContent = "یک دور دیگر";
      var home = document.createElement("a");
      home.className = "btn btn--sm btn--ghost";
      home.href = "/";
      home.textContent = "خانه";
      row.appendChild(again);
      row.appendChild(home);
      done.appendChild(title);
      done.appendChild(stats);
      done.appendChild(row);
      quizRoot.appendChild(done);
    }

    if (questions.length) render();
  }
})();
