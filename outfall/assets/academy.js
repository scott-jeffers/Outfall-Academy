/* Outfall Academy public site: guest progress, catalog filters, quizzes, credential finder.
   Progress is kept in this browser (localStorage). Nothing is sent anywhere unless the visitor signs in;
   account.js does that part when accounts are switched on. */
(function () {
  "use strict";
  var KEY = "outfall-academy-progress-v1";

  function load() {
    try { return JSON.parse(localStorage.getItem(KEY)) || { lessons: {}, quizzes: {} }; }
    catch (e) { return { lessons: {}, quizzes: {} }; }
  }
  function save(p) { try { localStorage.setItem(KEY, JSON.stringify(p)); } catch (e) { /* storage off: progress is not kept */ } }
  function $all(sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); }
  function el(tag, attrs, text) {
    var n = document.createElement(tag);
    Object.keys(attrs || {}).forEach(function (k) { n.setAttribute(k, attrs[k]); });
    if (text != null) n.textContent = text;
    return n;
  }

  // Larger text toggle (lesson pages)
  if (localStorage && localStorage.getItem("outfall-text-lg") === "1") document.documentElement.classList.add("text-lg");
  $all("[data-text-size]").forEach(function (b) {
    b.setAttribute("aria-pressed", document.documentElement.classList.contains("text-lg") ? "true" : "false");
    b.addEventListener("click", function () {
      var on = document.documentElement.classList.toggle("text-lg");
      b.setAttribute("aria-pressed", on ? "true" : "false");
      try { localStorage.setItem("outfall-text-lg", on ? "1" : "0"); } catch (e) { /* ignore */ }
    });
  });

  // Mark a lesson as read when its page is opened
  var lessonKey = document.body.getAttribute("data-lesson");
  if (lessonKey) {
    var p = load();
    p.lessons[lessonKey] = p.lessons[lessonKey] || new Date().toISOString();
    p.last = { href: location.pathname, title: document.title, at: new Date().toISOString() };
    save(p);
  }

  // Show ticks next to lessons already read, and quiz results
  var prog = load();
  function showTicks() {
    prog = load();
    $all("[data-progress-key]").forEach(function (n) {
      var k = n.getAttribute("data-progress-key");
      if (prog.lessons[k]) { n.hidden = false; }
    });
    $all("[data-quiz-key]").forEach(function (n) {
      var q = prog.quizzes[n.getAttribute("data-quiz-key")];
      if (q) { n.hidden = false; n.textContent = q.passed ? "Passed, " + q.score + " percent" : "Last score " + q.score + " percent"; }
    });
  }
  showTicks();

  // Catalog filters
  var list = document.querySelector("[data-course-list]");
  if (list) {
    var soonBox = document.querySelector("[data-soon-filter]");
    var state = { role: "all", place: "all", soon: soonBox ? soonBox.checked : true, q: "" };
    var items = $all("li[data-roles]", list);
    var count = document.querySelector("[data-course-count]");
    var apply = function () {
      var shown = 0;
      items.forEach(function (li) {
        var ok = (state.role === "all" || li.getAttribute("data-roles").split(" ").indexOf(state.role) >= 0)
          && (state.place === "all" || li.getAttribute("data-place") === state.place || li.getAttribute("data-place") === "national")
          && (state.soon || li.getAttribute("data-status") !== "stub")
          && (!state.q || li.textContent.toLowerCase().indexOf(state.q) >= 0);
        li.hidden = !ok;
        if (ok) shown++;
      });
      if (count) {
        var ready = items.filter(function (li) { return !li.hidden && li.getAttribute("data-status") !== "stub"; }).length;
        count.textContent = shown + (shown === 1 ? " course" : " courses") + (shown > ready ? ", " + ready + " ready to take" : "");
      }
    };
    $all("[data-role-filter]").forEach(function (b) {
      b.addEventListener("click", function () {
        state.role = b.getAttribute("data-role-filter");
        $all("[data-role-filter]").forEach(function (o) { o.setAttribute("aria-pressed", o === b ? "true" : "false"); });
        apply();
      });
    });
    var place = document.querySelector("[data-place-filter]");
    if (place) place.addEventListener("change", function () { state.place = place.value; apply(); });
    var soon = document.querySelector("[data-soon-filter]");
    if (soon) soon.addEventListener("change", function () { state.soon = soon.checked; apply(); });
    var search = document.querySelector("[data-search]");
    if (search) search.addEventListener("input", function () { state.q = search.value.trim().toLowerCase(); apply(); });
    var params = new URLSearchParams(location.search);
    if (params.get("role")) {
      var b = document.querySelector('[data-role-filter="' + params.get("role") + '"]');
      if (b) b.click();
    }
    apply();
  }

  // Quiz grading
  var quiz = document.querySelector("form[data-quiz]");
  if (quiz) {
    quiz.addEventListener("submit", function (ev) {
      ev.preventDefault();
      var qs = $all("fieldset[data-answer]", quiz), right = 0;
      var answers = qs.map(function (fs) { return $all("input:checked", fs).map(function (i) { return parseInt(i.value, 10); }); });
      qs.forEach(function (fs) {
        var answer = fs.getAttribute("data-answer").split(",").sort().join(",");
        var picked = $all("input:checked", fs).map(function (i) { return i.value; }).sort().join(",");
        var ok = picked === answer;
        if (ok) right++;
        $all(".choice", fs).forEach(function (c) {
          var input = c.querySelector("input");
          c.classList.remove("right", "wrong");
          if (answer.split(",").indexOf(input.value) >= 0) c.classList.add("right");
          else if (input.checked) c.classList.add("wrong");
        });
        var fb = fs.querySelector(".feedback");
        fb.hidden = false;
        fb.className = "feedback " + (ok ? "right" : "wrong");
        fb.querySelector("[data-verdict]").textContent = ok ? "Correct." : (picked ? "Not quite." : "Not answered.");
      });
      var score = Math.round(100 * right / qs.length);
      var pass = parseInt(quiz.getAttribute("data-pass"), 10);
      var passed = score >= pass;
      var out = document.querySelector("[data-quiz-result]");
      out.hidden = false;
      out.className = "result " + (passed ? "pass" : "fail");
      out.querySelector("[data-score]").textContent = score + " percent (" + right + " of " + qs.length + ")";
      out.querySelector("[data-outcome]").textContent = passed
        ? "You passed. Your result is saved in this browser."
        : "You need " + pass + " percent to pass. Review the lessons behind the questions you missed, then try again.";
      var cert = out.querySelector("[data-record]");
      if (cert) cert.hidden = !passed;
      var p = load();
      var key = quiz.getAttribute("data-quiz");
      var prev = p.quizzes[key];
      p.quizzes[key] = { score: score, passed: passed || !!(prev && prev.passed), at: new Date().toISOString(), title: quiz.getAttribute("data-title") };
      save(p);
      out.focus();
      document.dispatchEvent(new CustomEvent("oa:quiz", { detail: { key: key, answers: answers, passed: passed } }));
    });
  }

  // Credential finder
  var finder = document.querySelector("[data-finder]");
  if (finder) {
    var data = JSON.parse(document.getElementById("finder-data").textContent);
    var stateSel = finder.querySelector("[name=state]"), roleSel = finder.querySelector("[name=role]");
    var target = document.querySelector("[data-finder-results]");
    var render = function () {
      var st = data.states[stateSel.value];
      target.innerHTML = "";
      if (!st) return;
      var head = el("div", { "class": "panel" });
      head.appendChild(el("p", { "class": "kicker" }, data.statusLabels[st.status] || ""));
      head.appendChild(el("h2", { "class": "h3", style: "margin-top:6px" }, st.name));
      head.appendChild(el("p", { style: "margin-top:10px" }, st.headline || "Not yet checked against the permit text."));
      var more = el("a", { href: st.href, style: "display:inline-block;margin-top:12px;font-weight:700" }, "Everything for " + st.name);
      head.appendChild(more);
      target.appendChild(head);
      var roles = (st.roles || []).filter(function (r) { return roleSel.value === "all" || r.role === roleSel.value; });
      if (!roles.length) {
        target.appendChild(el("p", { style: "margin-top:20px" }, "No rule is recorded for this role in " + st.name + ". The permit may ask only for a knowledgeable or qualified person."));
        return;
      }
      roles.forEach(function (r) {
        var box = el("section", { "class": "panel", style: "margin-top:16px" });
        box.appendChild(el("h3", { "class": "h3", style: "font-size:19px" }, data.roleLabels[r.role] || r.role));
        box.appendChild(el("p", { style: "margin-top:8px" }, r.rule || ""));
        if (r.quote) box.appendChild(el("blockquote", { "class": "quote" }, r.quote));
        if (r.source && r.source.url) {
          var s = el("p", { "class": "small muted", style: "margin-top:8px" }, "Source: ");
          s.appendChild(el("a", { href: r.source.url }, r.source.label || r.source.url));
          box.appendChild(s);
        }
        if (r.programs && r.programs.length) {
          var ul = el("ul", { "class": "src-list", style: "margin-top:14px" });
          r.programs.forEach(function (pid) {
            var c = data.credentials[pid];
            var li = el("li");
            if (c) {
              li.appendChild(el("a", { href: c.href, style: "font-weight:700" }, c.name));
              if (c.prep) { li.appendChild(document.createTextNode(" Free prep: ")); li.appendChild(el("a", { href: c.prep.href }, c.prep.title)); }
            } else { li.textContent = pid; }
            ul.appendChild(li);
          });
          box.appendChild(ul);
        }
        target.appendChild(box);
      });
    };
    stateSel.addEventListener("change", render);
    roleSel.addEventListener("change", render);
    var params2 = new URLSearchParams(location.search);
    if (params2.get("state") && data.states[params2.get("state")]) stateSel.value = params2.get("state");
    if (params2.get("role")) roleSel.value = params2.get("role");
    finder.addEventListener("submit", function (ev) { ev.preventDefault(); render(); });
    render();
  }

  // My progress page
  var mine = document.querySelector("[data-my-progress]");
  function renderMine() {
    var pr = load();
    var qk = Object.keys(pr.quizzes);
    var ln = Object.keys(pr.lessons).length;
    mine.innerHTML = "";
    if (!qk.length && !ln) {
      mine.appendChild(el("p", { "class": "lede" }, "Nothing yet. Open any lesson and your progress appears here."));
    } else {
      mine.appendChild(el("p", { "class": "lede" }, ln + (ln === 1 ? " lesson" : " lessons") + " read."));
      if (pr.last) {
        var c = el("p", { style: "margin-top:16px" });
        c.appendChild(el("a", { href: pr.last.href, "class": "btn primary" }, "Continue: " + pr.last.title.replace(/ \| Outfall Academy$/, "")));
        mine.appendChild(c);
      }
      if (qk.length) {
        var t = el("table", { "class": "data", style: "margin-top:28px" });
        var hr = el("tr"); ["Quiz", "Result", "Date"].forEach(function (h) { hr.appendChild(el("th", { scope: "col" }, h)); });
        t.appendChild(hr);
        qk.forEach(function (k) {
          var q = pr.quizzes[k], tr = el("tr");
          tr.appendChild(el("td", {}, q.title || k));
          tr.appendChild(el("td", {}, (q.passed ? "Passed" : "Not passed yet") + ", last score " + q.score + " percent"));
          tr.appendChild(el("td", {}, new Date(q.at).toLocaleDateString()));
          t.appendChild(tr);
        });
        mine.appendChild(t);
      }
    }
  }
  if (mine) {
    renderMine();
    var clear = document.querySelector("[data-clear-progress]");
    if (clear) clear.addEventListener("click", function () { try { localStorage.removeItem(KEY); } catch (e) { /* ignore */ } location.reload(); });
  }

  // For account.js: redraw after progress from the account has been merged into this browser.
  window.OutfallAcademy = { load: load, save: save, refresh: function () { showTicks(); if (mine) renderMine(); } };

  // Continue banner on the home page and catalog
  var cont = document.querySelector("[data-continue]");
  if (cont && prog.last) {
    var a = cont.querySelector("a");
    a.href = prog.last.href;
    a.textContent = "Continue: " + prog.last.title.replace(/ \| Outfall Academy$/, "");
    cont.hidden = false;
  }
})();
