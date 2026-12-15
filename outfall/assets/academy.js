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

  // Height of whatever is pinned to the top (site header, or the lesson bar in the player), for sticky offsets
  var pinned = document.querySelector(".player .lesson-bar") || document.querySelector(".site-head");
  var setPin = function () { if (pinned) document.documentElement.style.setProperty("--pin-h", pinned.offsetHeight + "px"); };
  setPin();
  window.addEventListener("resize", setPin);

  // Lesson outline: mark the section being read
  var onPage = document.querySelector("[data-on-page]");
  if (onPage && "IntersectionObserver" in window) {
    var links = $all("a", onPage), byId = {};
    links.forEach(function (a) { byId[a.getAttribute("href").slice(1)] = a; });
    var heads = links.map(function (a) { return document.getElementById(a.getAttribute("href").slice(1)); }).filter(Boolean);
    var mark = function () {
      var line = (pinned ? pinned.offsetHeight : 0) + 120, cur = null;
      heads.forEach(function (h) { if (h.getBoundingClientRect().top <= line) cur = h; });
      links.forEach(function (a) { a.removeAttribute("aria-current"); });
      if (cur) byId[cur.id].setAttribute("aria-current", "location");
    };
    var io = new IntersectionObserver(mark, { rootMargin: "0px 0px -60% 0px" });
    heads.forEach(function (h) { io.observe(h); });
    window.addEventListener("scroll", function () { window.requestAnimationFrame(mark); }, { passive: true });
    mark();
  }

  // Menu button on narrow screens
  var head = document.querySelector("[data-head]"), menu = document.querySelector("[data-menu]");
  if (head && menu) {
    menu.addEventListener("click", function () {
      var open = head.classList.toggle("open");
      menu.setAttribute("aria-expanded", open ? "true" : "false");
    });
    document.addEventListener("keydown", function (ev) {
      if (ev.key === "Escape" && head.classList.contains("open")) { head.classList.remove("open"); menu.setAttribute("aria-expanded", "false"); menu.focus(); }
    });
  }

  // "Your state": one choice, remembered in this browser, used by the catalog, the credential finder and course pages
  var STATE_KEY = "outfall-academy-state";
  function getState() { try { return localStorage.getItem(STATE_KEY) || ""; } catch (e) { return ""; } }
  var stateListeners = [];
  function setState(code, from) {
    try { if (code) localStorage.setItem(STATE_KEY, code); else localStorage.removeItem(STATE_KEY); } catch (e) { /* ignore */ }
    stateListeners.forEach(function (fn) { if (fn !== from) fn(code); });
  }
  function onState(fn) { stateListeners.push(fn); return fn; }
  var pick = document.querySelector("[data-state-pick]");
  if (pick) {
    var showPick = onState(function (code) {
      pick.value = code || "";
      pick.parentNode.classList.toggle("set", !!code);
    });
    showPick(getState());
    pick.addEventListener("change", function () { setState(pick.value, showPick); showPick(pick.value); });
  }
  // Course pages: offer the version for the visitor's state
  var nudge = onState(function (code) {
    $all("[data-for-state]").forEach(function (n) { n.hidden = !code || n.getAttribute("data-for-state") !== code.toLowerCase(); });
  });
  nudge(getState());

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

  // Course pages: Start becomes Continue once you have read a lesson
  $all("[data-course-plan]").forEach(function (box) {
    var plan; try { plan = JSON.parse(box.getAttribute("data-course-plan")); } catch (e) { return; }
    var p = load(), done = plan.filter(function (x) { return p.lessons[x.k]; }).length;
    if (!done) return;
    var next = plan.filter(function (x) { return !p.lessons[x.k]; })[0];
    var btn = box.querySelector("[data-start]"), info = box.querySelector("[data-course-progress]");
    if (info) info.textContent = done + " of " + plan.length + " lessons read";
    if (btn && next) { btn.href = next.h; btn.textContent = "Continue: lesson " + (plan.indexOf(next) + 1); }
    else if (btn) { btn.textContent = "Review the course"; }
  });

  // Catalog filters. State and local courses follow "Your state"; everything else is national.
  var lists = $all("[data-course-list]");
  if (lists.length) {
    var filt = { role: "all", q: "", all: false };
    var items = [];
    lists.forEach(function (l) { items = items.concat($all("li[data-roles]", l)); });
    var count = document.querySelector("[data-course-count]");
    var local = document.getElementById("state-local");
    var stateName = function (code) {
      var o = document.querySelector('[data-state-pick] option[value="' + code + '"]');
      return o ? o.textContent : code;
    };
    var placeOk = function (li) {
      var pl = li.getAttribute("data-place");
      if (pl === "national" || filt.all || filt.q || li.getAttribute("data-status") === "stub") return true;
      var st = getState().toLowerCase();
      if (!st) return !(local && local.contains(li));
      return pl === st || li.getAttribute("data-state") === st;
    };
    var apply = function () {
      var ready = 0;
      items.forEach(function (li) {
        var ok = (filt.role === "all" || li.getAttribute("data-roles").split(" ").indexOf(filt.role) >= 0)
          && placeOk(li) && (!filt.q || li.textContent.toLowerCase().indexOf(filt.q) >= 0);
        li.hidden = !ok;
        if (ok && li.getAttribute("data-status") !== "stub") ready++;
      });
      $all("[data-cat-section]").forEach(function (sec) {
        var shown = $all("li[data-roles]", sec).filter(function (li) { return !li.hidden; }).length;
        var c = sec.querySelector("[data-section-count]");
        if (c) c.textContent = shown;
        var empty = sec.querySelector("[data-empty]");
        if (empty) empty.hidden = shown > 0 || sec === local;
        var jump = document.querySelector('.jump a[href="#' + sec.id + '"] span');
        if (jump) jump.textContent = shown;
      });
      if (local) {
        var code = getState(), shownHere = $all("li[data-roles]", local).filter(function (li) { return !li.hidden; }).length;
        var prompt = local.querySelector("[data-state-prompt]"), note = local.querySelector("[data-state-note]");
        var text = note.querySelector("span"), toggle = note.querySelector("[data-all-states]");
        prompt.hidden = !!(code || filt.all || filt.q);
        note.hidden = !prompt.hidden;
        if (filt.q) { text.textContent = "Showing every state that matches your search."; toggle.hidden = true; }
        else if (filt.all) { text.textContent = "Showing courses for every state."; toggle.textContent = code ? "Only " + stateName(code) : "Pick a state"; toggle.hidden = !code; }
        else if (code && !shownHere) { text.textContent = "No courses written for " + stateName(code) + " yet. Its outlines are under In development."; toggle.textContent = "Show all states"; toggle.hidden = false; }
        else if (code) { text.textContent = "Showing courses for " + stateName(code) + "."; toggle.textContent = "Show all states"; toggle.hidden = false; }
      }
      if (count) count.textContent = ready + (ready === 1 ? " course" : " courses") + " ready to take"
        + (filt.role !== "all" || filt.q ? " with these filters" : "");
    };
    $all("[data-role-filter]").forEach(function (b) {
      b.addEventListener("click", function () {
        filt.role = b.getAttribute("data-role-filter");
        $all("[data-role-filter]").forEach(function (o) { o.setAttribute("aria-pressed", o === b ? "true" : "false"); });
        apply();
      });
    });
    $all("[data-all-states]").forEach(function (b) {
      b.addEventListener("click", function () { filt.all = !filt.all; apply(); });
    });
    onState(function () { filt.all = false; apply(); });
    var search = document.querySelector("[data-search]");
    if (search) search.addEventListener("input", function () {
      filt.q = search.value.trim().toLowerCase();
      // Searching should find unwritten courses too, so open the folded list while a search is on
      $all(".soon-box").forEach(function (d) { if (filt.q) d.open = true; });
      apply();
    });
    var params = new URLSearchParams(location.search);
    if (params.get("role")) {
      var rb = document.querySelector('[data-role-filter="' + params.get("role") + '"]');
      if (rb) rb.click();
    }
    if (location.hash === "#in-development") $all(".soon-box").forEach(function (d) { d.open = true; });
    apply();

    // Highlight the section in view in the pinned section bar
    var jumpLinks = $all(".jump a"), secs = $all("[data-cat-section]");
    var markJump = function () {
      var line = (pinned ? pinned.offsetHeight : 0) + 140, cur = null;
      secs.forEach(function (sct) { if (sct.getBoundingClientRect().top <= line) cur = sct; });
      jumpLinks.forEach(function (a) { if (cur && a.getAttribute("href") === "#" + cur.id) a.setAttribute("aria-current", "true"); else a.removeAttribute("aria-current"); });
    };
    window.addEventListener("scroll", function () { window.requestAnimationFrame(markJump); }, { passive: true });
    markJump();
  }

  // Quiz: one question at a time, with the answer and its source shown right after each check.
  var quiz = document.querySelector("form[data-quiz]");
  if (quiz) {
    var qs = $all("fieldset[data-answer]", quiz);
    var grade = function (fs) {
      var answer = fs.getAttribute("data-answer").split(",").sort().join(",");
      var picked = $all("input:checked", fs).map(function (i) { return i.value; }).sort().join(",");
      var ok = picked === answer;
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
      fs.setAttribute("data-graded", ok ? "right" : "wrong");
      return ok;
    };
    var counter = document.querySelector("[data-quiz-count]"), meter = document.querySelector("[data-quiz-meter]");
    var submitRow = quiz.querySelector("[data-quiz-submit]");
    var cur = 0, stepped = qs.length > 1;
    var show = function (i) {
      cur = i;
      qs.forEach(function (fs, j) { fs.hidden = j !== i; });
      counter.textContent = "Question " + (i + 1) + " of " + qs.length;
      var answered = qs.filter(function (fs) { return fs.hasAttribute("data-graded"); }).length;
      meter.firstChild.style.width = Math.round(100 * answered / qs.length) + "%";
      meter.setAttribute("aria-valuenow", Math.round(100 * answered / qs.length));
    };
    if (stepped) {
      quiz.classList.add("stepped");
      counter.hidden = false; meter.hidden = false; submitRow.hidden = true;
      qs.forEach(function (fs, i) {
        var row = el("p", { "class": "q-actions" });
        var check = el("button", { type: "button", "class": "btn primary" }, "Check answer");
        var last = i === qs.length - 1;
        var next = el("button", { type: "button", "class": "btn sun", hidden: "" }, last ? "See my score" : "Next question");
        var back = el("button", { type: "button", "class": "linkish" }, "Previous question");
        if (i === 0) back.hidden = true;
        check.addEventListener("click", function () {
          grade(fs); check.hidden = true; next.hidden = false; show(i); next.focus();
        });
        next.addEventListener("click", function () {
          if (last) { if (quiz.requestSubmit) quiz.requestSubmit(); else quiz.dispatchEvent(new Event("submit", { cancelable: true })); }
          else { show(i + 1); qs[i + 1].querySelector("legend").scrollIntoView({ block: "center" }); var f = qs[i + 1].querySelector("input"); if (f) f.focus({ preventScroll: true }); }
        });
        back.addEventListener("click", function () { show(i - 1); });
        row.appendChild(back); row.appendChild(check); row.appendChild(next);
        fs.appendChild(row);
      });
      show(0);
    }
    quiz.addEventListener("submit", function (ev) {
      ev.preventDefault();
      var right = 0, missed = [];
      var answers = qs.map(function (fs) { return $all("input:checked", fs).map(function (i) { return parseInt(i.value, 10); }); });
      qs.forEach(function (fs, i) { if (grade(fs)) right++; else missed.push(i); });
      // After the last question, show every question again so it can be reviewed
      quiz.classList.remove("stepped");
      qs.forEach(function (fs) { fs.hidden = false; });
      $all(".q-actions", quiz).forEach(function (r) { r.hidden = true; });
      if (counter) counter.hidden = true;
      if (meter) { meter.firstChild.style.width = "100%"; }
      var score = Math.round(100 * right / qs.length);
      var pass = parseInt(quiz.getAttribute("data-pass"), 10);
      var passed = score >= pass;
      var out = document.querySelector("[data-quiz-result]");
      out.hidden = false;
      out.className = "result " + (passed ? "pass" : "fail");
      out.querySelector("[data-score]").textContent = score + " percent (" + right + " of " + qs.length + ")";
      out.querySelector("[data-outcome]").textContent = passed
        ? "You passed. Your result is saved in this browser."
        : "You need " + pass + " percent to pass. Review the questions below and the lessons behind them, then try again.";
      var missBox = out.querySelector("[data-missed]");
      if (missBox) {
        var ul = missBox.querySelector("ul"); ul.innerHTML = "";
        missed.forEach(function (i) {
          var li = el("li"); li.appendChild(el("a", { href: "#" + qs[i].id }, qs[i].querySelector("legend").textContent));
          ul.appendChild(li);
        });
        missBox.hidden = !missed.length;
      }
      var cert = out.querySelector("[data-record]");
      if (cert) cert.hidden = !passed;
      var p = load();
      var key = quiz.getAttribute("data-quiz");
      var prev = p.quizzes[key];
      p.quizzes[key] = { score: score, passed: passed || !!(prev && prev.passed), at: new Date().toISOString(), title: quiz.getAttribute("data-title") };
      save(p);
      // The result sits above the questions so the score is the first thing you see
      quiz.parentNode.insertBefore(out, quiz);
      out.focus();
      out.scrollIntoView({ block: "start" });
      document.dispatchEvent(new CustomEvent("oa:quiz", { detail: { key: key, answers: answers, passed: passed } }));
    });
  }

  // Table filter (All credentials)
  var rowFilter = document.querySelector("[data-row-filter]");
  if (rowFilter) {
    var rows = $all("tr[data-row]"), rc = document.querySelector("[data-row-count]");
    var filterRows = function () {
      var q = rowFilter.value.trim().toLowerCase(), shown = 0;
      rows.forEach(function (r) { var ok = !q || r.textContent.toLowerCase().indexOf(q) >= 0; r.hidden = !ok; if (ok) shown++; });
      if (rc) rc.textContent = q ? shown + " of " + rows.length + " credentials match." : "";
    };
    rowFilter.addEventListener("input", filterRows);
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
      if (!st) { target.appendChild(el("p", { "class": "lede" }, "Choose a state to see who needs which credential there.")); return; }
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
    var finderFromState = onState(function (code) { if (code && data.states[code]) { stateSel.value = code; render(); } });
    stateSel.addEventListener("change", function () { if (stateSel.value) setState(stateSel.value, finderFromState); render(); });
    roleSel.addEventListener("change", render);
    var params2 = new URLSearchParams(location.search);
    if (params2.get("state") && data.states[params2.get("state")]) { stateSel.value = params2.get("state"); setState(stateSel.value, finderFromState); }
    else if (data.states[getState()]) stateSel.value = getState();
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

  // Other state fields (home page finder) start on the saved state
  $all("[data-state-field]").forEach(function (f) {
    if (f.form && f.form.hasAttribute("data-finder")) return;
    var fill = onState(function (code) { if (code) f.value = code; });
    fill(getState());
    f.addEventListener("change", function () { if (f.value) setState(f.value, fill); });
  });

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
