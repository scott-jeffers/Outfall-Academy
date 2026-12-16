/* Outfall Academy module player.
 * One page per module. Works standalone (progress in localStorage), inside a SCORM 1.2 LMS,
 * or as a cmi5 assignable unit. No dependencies. */
(function () {
  "use strict";
  var DATA = JSON.parse(document.getElementById("course-data").textContent);
  var MOD = DATA.module;
  var app = document.getElementById("app");
  var pages = MOD.lessons.map(function (l) { return { kind: "lesson", lesson: l }; });
  if (MOD.quiz) pages.push({ kind: "quiz" });
  var state = { page: 0, visited: {}, quiz: null };
  var started = Date.now();

  /* ---------- runtimes ---------- */
  var runtime = { init: function () {}, save: function () {}, finish: function () {} };

  function findScormApi(win) {
    for (var i = 0; win && i < 10; i++) {
      if (win.API) return win.API;
      if (win.parent === win) break;
      win = win.parent;
    }
    return null;
  }

  function isoDuration(ms) {
    var s = Math.max(0, Math.round(ms / 1000));
    return "PT" + Math.floor(s / 3600) + "H" + Math.floor((s % 3600) / 60) + "M" + (s % 60) + "S";
  }

  function scormTime(ms) {
    var s = Math.max(0, Math.round(ms / 1000));
    function p(n, w) { n = String(n); while (n.length < w) n = "0" + n; return n; }
    return p(Math.floor(s / 3600), 4) + ":" + p(Math.floor((s % 3600) / 60), 2) + ":" + p(s % 60, 2);
  }

  if (DATA.runtime === "scorm12") {
    var api = findScormApi(window) || (window.opener && findScormApi(window.opener));
    runtime = {
      init: function () {
        if (!api) { console.warn("SCORM API not found; running without LMS tracking"); return; }
        api.LMSInitialize("");
        var sd = api.LMSGetValue("cmi.suspend_data");
        if (sd) { try { Object.assign(state, JSON.parse(sd)); } catch (e) { /* ignore */ } }
        if (api.LMSGetValue("cmi.core.lesson_status") === "not attempted") {
          api.LMSSetValue("cmi.core.lesson_status", "incomplete");
        }
        api.LMSCommit("");
      },
      save: function () {
        if (!api) return;
        api.LMSSetValue("cmi.core.lesson_location", String(state.page));
        // SCORM 1.2 caps suspend_data at 4096 characters; drop saved answers rather than truncate JSON.
        var sd = JSON.stringify({ page: state.page, visited: state.visited, quiz: state.quiz });
        if (sd.length > 4000) sd = JSON.stringify({ page: state.page, visited: state.visited, quiz: state.quiz && { score: state.quiz.score, passed: state.quiz.passed, answers: {} } });
        if (sd.length <= 4000) api.LMSSetValue("cmi.suspend_data", sd);
        api.LMSCommit("");
      },
      complete: function (result) {
        if (!api) return;
        if (result) {
          api.LMSSetValue("cmi.core.score.min", "0");
          api.LMSSetValue("cmi.core.score.max", "100");
          api.LMSSetValue("cmi.core.score.raw", String(result.score));
          api.LMSSetValue("cmi.core.lesson_status", result.passed ? "passed" : "failed");
        } else {
          api.LMSSetValue("cmi.core.lesson_status", "completed");
        }
        runtime.save();
      },
      finish: function () {
        if (!api || runtime.finished) return;
        runtime.finished = true;
        api.LMSSetValue("cmi.core.session_time", scormTime(Date.now() - started));
        api.LMSSetValue("cmi.core.exit", "suspend");
        api.LMSCommit("");
        api.LMSFinish("");
      }
    };
  } else if (DATA.runtime === "cmi5") {
    var q = new URLSearchParams(location.search);
    var cmi = {
      endpoint: q.get("endpoint"), fetchUrl: q.get("fetch"), registration: q.get("registration"),
      activityId: q.get("activityId"), actor: q.get("actor") ? JSON.parse(q.get("actor")) : null,
      token: null, launch: {}, sent: {}
    };
    var uuid = function () {
      return "xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx".replace(/[xy]/g, function (c) {
        var r = (Math.random() * 16) | 0; return (c === "x" ? r : (r & 0x3) | 0x8).toString(16);
      });
    };
    var lrs = function (method, path, body) {
      return fetch(cmi.endpoint.replace(/\/?$/, "/") + path, {
        method: method,
        headers: { "Authorization": "Basic " + cmi.token, "X-Experience-API-Version": "1.0.3", "Content-Type": "application/json" },
        body: body ? JSON.stringify(body) : undefined
      });
    };
    var send = function (verb, result, moveOn) {
      var ctx = JSON.parse(JSON.stringify(cmi.launch.contextTemplate || {}));
      ctx.registration = cmi.registration;
      ctx.contextActivities = ctx.contextActivities || {};
      var cats = ctx.contextActivities.category || [];
      cats.push({ id: "https://w3id.org/xapi/cmi5/context/categories/cmi5" });
      if (moveOn) cats.push({ id: "https://w3id.org/xapi/cmi5/context/categories/moveon" });
      ctx.contextActivities.category = cats;
      if ((verb === "passed" || verb === "failed") && cmi.launch.masteryScore != null) {
        ctx.extensions = ctx.extensions || {};
        ctx.extensions["https://w3id.org/xapi/cmi5/context/extensions/masteryscore"] = cmi.launch.masteryScore;
      }
      var st = {
        id: uuid(), timestamp: new Date().toISOString(), actor: cmi.actor,
        verb: { id: "http://adlnet.gov/expapi/verbs/" + verb, display: { "en-US": verb } },
        object: { id: cmi.activityId, objectType: "Activity" }, context: ctx
      };
      if (result) st.result = result;
      cmi.sent[verb] = true;
      return lrs("POST", "statements", st);
    };
    runtime = {
      ready: null,
      init: function () {
        if (!cmi.endpoint || !cmi.fetchUrl) { console.warn("cmi5 launch parameters missing; running without LMS tracking"); return; }
        runtime.ready = fetch(cmi.fetchUrl, { method: "POST" })
          .then(function (r) { return r.json(); })
          .then(function (j) {
            cmi.token = j["auth-token"];
            var stateUrl = "activities/state?stateId=LMS.LaunchData&activityId=" + encodeURIComponent(cmi.activityId) +
              "&agent=" + encodeURIComponent(JSON.stringify(cmi.actor)) + "&registration=" + encodeURIComponent(cmi.registration);
            return lrs("GET", stateUrl).then(function (r) { return r.ok ? r.json() : {}; });
          })
          .then(function (ld) { cmi.launch = ld || {}; return send("initialized"); })
          .catch(function (e) { console.error("cmi5 init failed", e); });
      },
      save: function () {
        try { localStorage.setItem("outfall:" + MOD.id, JSON.stringify(state)); } catch (e) { /* ignore */ }
      },
      complete: function (result) {
        if (!runtime.ready) return;
        var dur = isoDuration(Date.now() - started);
        runtime.ready = runtime.ready.then(function () {
          var p = cmi.sent.completed ? Promise.resolve() : send("completed", { completion: true, duration: dur }, true);
          if (!result || cmi.sent.passed) return p;
          var mastery = cmi.launch.masteryScore != null ? cmi.launch.masteryScore : MOD.quiz.passing_score / 100;
          var passed = result.score / 100 >= mastery;
          return p.then(function () {
            return send(passed ? "passed" : "failed",
              { success: passed, score: { scaled: result.score / 100, raw: result.score, min: 0, max: 100 }, duration: dur }, true);
          });
        });
      },
      finish: function () {
        if (!runtime.ready || runtime.finished) return;
        runtime.finished = true;
        runtime.ready.then(function () { return send("terminated", { duration: isoDuration(Date.now() - started) }); });
      }
    };
  } else {
    runtime = {
      init: function () {
        try { var s = localStorage.getItem("outfall:" + MOD.id); if (s) Object.assign(state, JSON.parse(s)); } catch (e) { /* ignore */ }
      },
      save: function () {
        try { localStorage.setItem("outfall:" + MOD.id, JSON.stringify(state)); } catch (e) { /* ignore */ }
      },
      complete: function () {},
      finish: function () {}
    };
  }

  /* ---------- rendering ---------- */
  function el(tag, attrs, children) {
    var n = document.createElement(tag);
    Object.keys(attrs || {}).forEach(function (k) {
      if (k === "html") n.innerHTML = attrs[k];
      else if (k === "text") n.textContent = attrs[k];
      else if (k.slice(0, 2) === "on") n.addEventListener(k.slice(2), attrs[k]);
      else n.setAttribute(k, attrs[k]);
    });
    (children || []).forEach(function (c) { if (c) n.appendChild(c); });
    return n;
  }

  function citationList(cites) {
    var ul = el("ul", { "class": "citations" });
    cites.forEach(function (c) {
      var li = el("li");
      li.appendChild(el("a", { href: c.url, target: "_blank", rel: "noopener", text: c.text }));
      if (c.note) li.appendChild(document.createTextNode(" (" + c.note + ")"));
      ul.appendChild(li);
    });
    return ul;
  }

  function allLessonsVisited() {
    return MOD.lessons.every(function (l) { return state.visited[l.id]; });
  }

  // A narrated video (outfall video) when the site was built with one for this lesson; the files sit on the site.
  function renderVideo(v) {
    if (!v) return null;
    var video = el("video", { controls: "", playsinline: "", preload: "none", poster: v.poster }, [
      el("source", { src: v.mp4, type: "video/mp4" }),
      el("track", { kind: "captions", src: v.vtt, srclang: "en", label: "English" })
    ]);
    var tr = el("details", { "class": "lv-transcript" }, [el("summary", { text: "Transcript and sources" })]);
    v.transcript.forEach(function (s) {
      tr.appendChild(el("h4", { text: s.heading }));
      var para = el("p", { text: s.text + " " });
      para.appendChild(el("span", { "class": "lv-cite", text: "[" + s.cite + "]" }));
      tr.appendChild(para);
    });
    tr.appendChild(el("p", { "class": "lv-voice", text: "Voice: Kokoro-82M, an open-source text-to-speech model. " +
      "Every line comes from this " + (v.overview ? "module" : "lesson") + " and its sources." }));
    return el("section", { "class": "lesson-video" }, [
      el("h3", { text: "Watch the " + v.minutes + "-minute " + (v.overview ? "module " : "") + "overview" }),
      el("p", { "class": "meta", text: v.overview
        ? "A narrated summary of the whole module, with captions (turn them on with CC). The lessons follow, starting below."
        : "A narrated summary with captions (turn them on with CC). The full lesson is below." }),
      el("div", { "class": "lv-frame" }, [video]),
      tr
    ]);
  }

  function renderLesson(l) {
    state.visited[l.id] = true;
    var art = el("article", { "class": "lesson" }, [
      el("h2", { text: l.title }),
      el("p", { "class": "meta", text: "About " + l.minutes + " min" }),
      renderVideo(l.video),
      el("div", { "class": "body", html: l.html }),
      el("aside", { "class": "sources" }, [el("h3", { text: "Sources for this lesson" }), citationList(l.citations)])
    ]);
    if (!MOD.quiz && allLessonsVisited()) runtime.complete(null);
    return art;
  }

  function renderQuiz() {
    var quiz = MOD.quiz;
    var form = el("form", { "class": "quiz" });
    form.appendChild(el("h2", { text: "Check your understanding" }));
    form.appendChild(el("p", { "class": "meta", text: "Passing score: " + quiz.passing_score + "%" }));
    quiz.questions.forEach(function (qq, qi) {
      var fs = el("fieldset", { "data-q": qq.id });
      fs.appendChild(el("legend", { text: (qi + 1) + ". " + qq.prompt + (qq.type === "multiple" ? " (select all that apply)" : "") }));
      qq.choices.forEach(function (c, ci) {
        var id = "q" + qi + "c" + ci;
        var input = el("input", { type: qq.type === "multiple" ? "checkbox" : "radio", name: "q" + qi, id: id, value: String(ci) });
        if (state.quiz && state.quiz.answers[qq.id] && state.quiz.answers[qq.id].indexOf(ci) >= 0) input.checked = true;
        fs.appendChild(el("div", { "class": "choice" }, [input, el("label", { "for": id, text: c })]));
      });
      fs.appendChild(el("div", { "class": "feedback", hidden: "hidden" }));
      form.appendChild(fs);
    });
    var result = el("div", { "class": "result", role: "status" });
    form.appendChild(el("button", { type: "submit", text: "Submit answers" }));
    form.appendChild(result);
    form.addEventListener("submit", function (ev) {
      ev.preventDefault();
      var correct = 0, answers = {};
      quiz.questions.forEach(function (qq, qi) {
        var picked = Array.prototype.slice.call(form.querySelectorAll("input[name=q" + qi + "]:checked"))
          .map(function (i) { return Number(i.value); }).sort();
        answers[qq.id] = picked;
        var ok = JSON.stringify(picked) === JSON.stringify(qq.answer.slice().sort());
        if (ok) correct++;
        var fb = form.querySelector("fieldset[data-q='" + qq.id + "'] .feedback");
        fb.hidden = false;
        fb.className = "feedback " + (ok ? "right" : "wrong");
        fb.innerHTML = "";
        fb.appendChild(el("p", { text: (ok ? "Correct. " : "Not quite. ") + qq.explanation }));
        fb.appendChild(citationList([qq.citation]));
      });
      var score = Math.round((100 * correct) / quiz.questions.length);
      var passed = score >= quiz.passing_score;
      state.quiz = { answers: answers, score: score, passed: passed };
      result.textContent = "Score: " + score + "% (" + correct + " of " + quiz.questions.length + "). " +
        (passed ? "You passed this module." : "Review the lessons and try again.");
      result.className = "result " + (passed ? "right" : "wrong");
      runtime.complete({ score: score, passed: passed });
      runtime.save();
    });
    return form;
  }

  // The module header is built once and stays put, so moving between lessons never changes the page above the lesson.
  var headerEl = null;

  function buildHeader() {
    var header = el("header", {}, [
      el("p", { "class": "program", text: DATA.program }),
      el("h1", { text: MOD.title }),
      el("p", { "class": "summary", text: MOD.summary })
    ]);
    if (MOD.review.status !== "approved") {
      header.appendChild(el("p", { "class": "banner", text: "Draft content (" + MOD.review.status + "): not yet approved by a subject-matter reviewer." }));
    }
    return header;
  }

  function pageLabel(p) { return p.kind === "quiz" ? "Quiz" : p.lesson.title; }

  function render() {
    if (!headerEl) { headerEl = buildHeader(); }
    app.innerHTML = "";
    var nav = el("nav", { "aria-label": "Module contents" });
    var ol = el("ol");
    pages.forEach(function (p, i) {
      var a = el("a", { href: "#", text: pageLabel(p), onclick: function (e) { e.preventDefault(); go(i); } });
      if (i === state.page) a.setAttribute("aria-current", "page");
      var li = el("li", {}, [a]);
      if (p.kind === "lesson" && state.visited[p.lesson.id]) li.className = "done";
      ol.appendChild(li);
    });
    nav.appendChild(ol);
    var page = pages[state.page];
    var content = page.kind === "quiz" ? renderQuiz() : renderLesson(page.lesson);
    // Objectives open the first lesson instead of growing the header on that page only.
    if (state.page === 0 && MOD.objectives.length && page.kind === "lesson") {
      var obj = el("details", { "class": "objectives", open: "open" }, [el("summary", { text: "What you will learn" })]);
      var ul = el("ul");
      MOD.objectives.forEach(function (o) { ul.appendChild(el("li", { text: o })); });
      obj.appendChild(ul);
      content.insertBefore(obj, content.children[2] || null);
    }
    var main = el("main", { id: "lesson-top", tabindex: "-1" }, [content]);
    // Previous / Next ride along at the bottom of the screen while the lesson is in view.
    var next = state.page < pages.length - 1 ? pages[state.page + 1] : null;
    var pager = el("div", { "class": "pager" }, [
      state.page > 0 ? el("button", { type: "button", "class": "prev", text: "← Previous", onclick: function () { go(state.page - 1); } }) : el("span"),
      el("span", { "class": "meta", text: (state.page + 1) + " of " + pages.length }),
      next ? el("button", { type: "button", "class": "next", text: "Next: " + pageLabel(next) + " →", onclick: function () { go(state.page + 1); } }) : el("span")
    ]);
    main.appendChild(pager);
    var done = MOD.lessons.filter(function (l) { return state.visited[l.id]; }).length;
    var progress = el("div", { "class": "progress", role: "progressbar", "aria-label": "Lessons read", "aria-valuemin": "0", "aria-valuemax": String(MOD.lessons.length), "aria-valuenow": String(done) },
      [el("span", { style: "width:" + Math.round((100 * done) / MOD.lessons.length) + "%" })]);
    app.appendChild(headerEl);
    app.appendChild(progress);
    app.appendChild(el("div", { "class": "layout" }, [nav, main]));
    app.appendChild(el("footer", { text: MOD.id + " v" + MOD.version + " · content " + DATA.built_from }));
    runtime.save();
    return main;
  }

  function go(i) {
    state.page = Math.max(0, Math.min(pages.length - 1, i));
    var main = render();
    // Land on the new lesson itself, not the top of the page, and only move if it starts above the screen.
    var top = main.getBoundingClientRect().top;
    if (top < 0 || top > window.innerHeight * 0.6) {
      var smooth = !(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);
      main.scrollIntoView({ block: "start", behavior: smooth ? "smooth" : "auto" });
    }
    main.focus({ preventScroll: true });
  }

  runtime.init();
  if (state.page >= pages.length) state.page = 0;
  render();
  window.addEventListener("pagehide", function () { runtime.finish(); });
  window.addEventListener("beforeunload", function () { runtime.finish(); });
})();
