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
  // offsetHeight ignores the laptop scale (scale.js) and getBoundingClientRect includes it, so convert before comparing
  var pinLine = function (gap) {
    var k = parseFloat(document.documentElement.style.getPropertyValue("--k")) || 1;
    return ((pinned ? pinned.offsetHeight : 0) + gap) * k;
  };
  window.addEventListener("resize", setPin);

  // Lesson outline: mark the section being read
  var onPage = document.querySelector("[data-on-page]");
  if (onPage && "IntersectionObserver" in window) {
    var links = $all("a", onPage), byId = {};
    links.forEach(function (a) { byId[a.getAttribute("href").slice(1)] = a; });
    var heads = links.map(function (a) { return document.getElementById(a.getAttribute("href").slice(1)); }).filter(Boolean);
    var mark = function () {
      var line = pinLine(120), cur = null;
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
  // "Change state" next to a chosen state: show that section's state question again
  $all("[data-change-state]").forEach(function (b) {
    b.addEventListener("click", function () {
      var sec = b.closest("section") || document;
      var prompt = sec.querySelector("[data-state-prompt], [data-path-prompt]");
      if (!prompt) return;
      b.parentNode.hidden = true;
      prompt.hidden = false;
      var f = prompt.querySelector("select");
      if (f) f.focus();
    });
  });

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
    var total = items.filter(function (li) { return li.getAttribute("data-status") !== "stub"; }).length;
    var local = document.getElementById("state-local");
    var stateName = function (code) {
      var o = document.querySelector('[data-state-field] option[value="' + code + '"]');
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
      if (count) count.textContent = "Showing " + ready + " of " + total + " courses"
        + (filt.role !== "all" || filt.q ? " that match these filters" : "");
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
      var line = pinLine(140), cur = null;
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
    if (clear) clear.addEventListener("click", function () { if (!window.confirm("Clear the lesson and quiz progress saved in this browser?")) return; try { localStorage.removeItem(KEY); } catch (e) { /* ignore */ } location.reload(); });
  }

  // Other state fields (home page finder) start on the saved state
  $all("[data-state-field]").forEach(function (f) {
    if (f.form && f.form.hasAttribute("data-finder")) return;
    var fill = onState(function (code) { if (code) f.value = code; });
    fill(getState());
    f.addEventListener("change", function () { if (f.value) setState(f.value, fill); });
  });


  // Site root, from the stylesheet link every page carries
  var css = document.querySelector('link[rel="stylesheet"][href$="assets/academy.css"]');
  var ROOT = css ? css.getAttribute("href").replace(/assets\/academy\.css$/, "") : "";
  var courseData = null;
  function getCourses() {
    if (!courseData) courseData = fetch(ROOT + "data/courses.json").then(function (r) { return r.json(); }).catch(function () { return {}; });
    return courseData;
  }
  // Lessons read per course, counted once whichever state version they were read in
  function readByCourse() {
    var out = {}, p = load();
    Object.keys(p.lessons).forEach(function (k) {
      var parts = k.split("/");
      if (parts.length < 3) return;
      (out[parts[0]] = out[parts[0]] || {})[parts[parts.length - 1]] = true;
    });
    return out;
  }
  function courseDone(info, read, cid) {
    var r = read[cid] || {};
    return info.l.filter(function (id) { return r[id]; }).length;
  }
  function fillBar(bar, done, total) {
    if (!bar) return;
    bar.hidden = !done;
    bar.firstChild.style.width = Math.round(100 * done / total) + "%";
  }

  // Catalog cards: how far you are in each course
  if (document.querySelector("li[data-course] [data-card-progress]")) {
    getCourses().then(function (all) {
      var read = readByCourse();
      $all("li[data-course]").forEach(function (li) {
        var info = all[li.getAttribute("data-course")], label = li.querySelector("[data-card-progress]");
        if (!info || !label) return;
        var done = courseDone(info, read, li.getAttribute("data-course"));
        if (!done) return;
        label.textContent = done === info.n ? "Done" : done + " of " + info.n + " read";
        li.classList.toggle("is-done", done === info.n);
        fillBar(li.querySelector(".s-bar"), done, info.n);
      });
    });
  }

  // Path pages: step progress, the next step, your state's courses and versions
  var pathPage = document.querySelector(".path-page");
  if (pathPage) {
    var showPath = function () {
      getCourses().then(function (all) {
        var read = readByCourse(), code = getState(), lc = code.toLowerCase();
        var blocks = $all("[data-path-state]", pathPage), mine = null;
        blocks.forEach(function (b) { b.hidden = b.getAttribute("data-path-state") !== lc; if (!b.hidden) mine = b; });
        var prompt = pathPage.querySelector("[data-path-prompt]"), none = pathPage.querySelector("[data-path-none]");
        if (prompt) prompt.hidden = !!code;
        var showing = pathPage.querySelector("[data-path-showing]");
        if (none) none.hidden = !code || !!mine;
        if (showing) showing.hidden = !code || !mine;
        var o = document.querySelector('[data-state-field] option[value="' + code + '"]');
        $all("[data-path-state-name]", pathPage).forEach(function (nm) { nm.textContent = o ? o.textContent : code; });
        var ordered = [], next = null, finished = 0;
        $all("li.step", pathPage).forEach(function (li) {
          var cid = li.getAttribute("data-course"), info = all[cid], a = li.querySelector("a.step-card");
          var vers = {}; try { vers = JSON.parse(li.getAttribute("data-versions") || "{}"); } catch (e) { /* none */ }
          if (!a.hasAttribute("data-base")) a.setAttribute("data-base", a.getAttribute("href"));
          a.setAttribute("href", vers[lc] || a.getAttribute("data-base"));
          li.classList.remove("next", "is-done");
          if (!info) return;
          var done = courseDone(info, read, cid), st = li.querySelector("[data-step-status]");
          fillBar(li.querySelector(".s-bar"), done, info.n);
          li.classList.toggle("is-done", done === info.n);
          st.textContent = done === info.n ? "Done" : done ? done + " of " + info.n + " read" : "";
          var counted = !li.parentNode.hidden && !li.parentNode.classList.contains("opt");
          if (counted) { ordered.push(li); if (done === info.n) finished++; else if (!next) next = li; }
        });
        if (next) { next.classList.add("next"); var ns = next.querySelector("[data-step-status]"); if (!ns.textContent) ns.textContent = "Next up"; }
        var pp = pathPage.querySelector("[data-path-progress]");
        if (pp) {
          pp.innerHTML = "";
          if (finished || next !== ordered[0]) {
            pp.appendChild(document.createTextNode(finished + " of " + ordered.length + " courses done. "));
          }
          if (next) {
            var go = el("a", { "class": "btn primary small", href: next.querySelector("a.step-card").getAttribute("href") },
              (finished || next !== ordered[0] ? "Continue: " : "Start: ") + next.querySelector(".s-title").firstChild.textContent.trim());
            pp.appendChild(go);
          } else if (ordered.length) {
            pp.appendChild(document.createTextNode("Path complete. Pick an exam below if you want a credential."));
          }
        }
      });
    };
    onState(showPath);
    showPath();
  }

  // My learning: courses in progress and done, with the next lesson for each
  var learning = document.querySelector("[data-my-learning]");
  function renderLearning() {
    if (!learning) return;
    getCourses().then(function (all) {
      var read = readByCourse(), going = [], done = [];
      Object.keys(read).forEach(function (cid) {
        var info = all[cid]; if (!info) return;
        var n = courseDone(info, read, cid);
        if (!n) return;
        (n === info.n ? done : going).push({ id: cid, info: info, n: n });
      });
      learning.innerHTML = "";
      var section = function (title, list, cont) {
        if (!list.length) return;
        learning.appendChild(el("h2", { "class": "h3", style: "margin-top:28px" }, title + " (" + list.length + ")"));
        var ul = el("ul", { "class": "learn-list" });
        list.forEach(function (x) {
          var li = el("li");
          li.appendChild(el("a", { href: ROOT + x.info.h, "class": "l-title" }, x.info.t));
          li.appendChild(el("span", { "class": "small muted" }, x.n + " of " + x.info.n + " lessons read"));
          var bar = el("span", { "class": "s-bar", "aria-hidden": "true" }); bar.appendChild(el("span")); fillBar(bar, x.n, x.info.n);
          li.appendChild(bar);
          if (cont) {
            var r = read[x.id] || {}, nextId = x.info.l.filter(function (id) { return !r[id]; })[0];
            if (nextId) li.appendChild(el("a", { "class": "btn small", href: ROOT + "courses/" + x.id + "/" + nextId + "/index.html" },
              "Next lesson " + (x.info.l.indexOf(nextId) + 1)));
          }
          ul.appendChild(li);
        });
        learning.appendChild(ul);
      };
      section("In progress", going, true);
      section("Done", done, false);
      var p = el("p", { style: "margin-top:24px" });
      p.appendChild(el("a", { href: ROOT + "paths/index.html" }, going.length || done.length ? "See your path" : "Pick a path to start"));
      learning.appendChild(p);
    });
  }
  renderLearning();

  // Site search
  var sform = document.querySelector("[data-site-search]");
  if (sform) {
    var sinput = sform.querySelector("input[type=search]"), sstatus = document.querySelector("[data-search-status]");
    var sresults = document.querySelector("[data-search-results]"), sdata = null;
    var getIndex = function () {
      if (!sdata) sdata = fetch(ROOT + "data/search.json").then(function (r) { return r.json(); }).then(function (items) {
        items.forEach(function (it) { it._t = it.t.toLowerCase(); it._x = (it.x || "").toLowerCase(); it._c = (it.c || "").toLowerCase(); });
        return items;
      });
      return sdata;
    };
    var snippet = function (text, terms) {
      var low = text.toLowerCase(), at = -1;
      terms.forEach(function (t) { var i = low.indexOf(t); if (i >= 0 && (at < 0 || i < at)) at = i; });
      if (at < 0) return text.slice(0, 160) + (text.length > 160 ? "…" : "");
      var start = Math.max(0, at - 70), end = Math.min(text.length, at + 130);
      return (start ? "…" : "") + text.slice(start, end).trim() + (end < text.length ? "…" : "");
    };
    var highlight = function (node, text, terms) {
      var re = new RegExp("(" + terms.map(function (t) { return t.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"); }).join("|") + ")", "ig");
      text.split(re).forEach(function (part, i) { node.appendChild(i % 2 ? el("mark", {}, part) : document.createTextNode(part)); });
    };
    var KIND_RANK = { "Course": 0, "Credential": 1, "State": 2, "Lesson": 3, "Course outline": 4, "Diagram": 5, "Photo": 5, "Video": 4 };
    var runSearch = function (q) {
      var terms = q.toLowerCase().split(/\s+/).filter(function (t) { return t.length > 1; });
      sresults.innerHTML = "";
      if (!terms.length) { sstatus.textContent = "Searches every course, lesson, credential and state."; return; }
      getIndex().then(function (items) {
        var hits = [];
        items.forEach(function (it) {
          var score = 0;
          for (var i = 0; i < terms.length; i++) {
            var t = terms[i], inT = it._t.indexOf(t) >= 0, inX = it._x.indexOf(t) >= 0, inC = it._c.indexOf(t) >= 0;
            if (!inT && !inX && !inC) return;
            score += inT ? 20 : inC ? 6 : Math.min(5, it._x.split(t).length - 1);
          }
          hits.push({ it: it, s: score - KIND_RANK[it.k] });
        });
        hits.sort(function (a, b) { return b.s - a.s; });
        var shown = hits.slice(0, 40);
        sstatus.textContent = hits.length ? (hits.length > 40 ? "Top 40 of " + hits.length : hits.length) + (hits.length === 1 ? " result" : " results") + " for “" + q + "”."
          : "Nothing matches “" + q + "”. Try fewer or shorter words.";
        shown.forEach(function (h) {
          var it = h.it, li = el("li"), a = el("a", { href: ROOT + it.h });
          li.appendChild(el("span", { "class": "r-kind" }, it.k + (it.c ? " in " + it.c : "")));
          highlight(a, it.t, terms);
          li.appendChild(a);
          if (it.x) { var p = el("p"); highlight(p, snippet(it.x, terms), terms); li.appendChild(p); }
          sresults.appendChild(li);
        });
      }).catch(function () { sstatus.textContent = "Search could not load. Browse all courses instead."; });
    };
    var timer = null;
    sinput.addEventListener("input", function () { clearTimeout(timer); timer = setTimeout(function () { runSearch(sinput.value.trim()); }, 180); });
    sform.addEventListener("submit", function (ev) {
      ev.preventDefault();
      var q = sinput.value.trim();
      history.replaceState(null, "", q ? "?q=" + encodeURIComponent(q) : location.pathname);
      runSearch(q);
    });
    var q0 = new URLSearchParams(location.search).get("q");
    if (q0) { sinput.value = q0; runSearch(q0); }
  }

  // Requirements by state: the legend filters the tile map and the list
  var legendBox = document.querySelector("[data-status-legend]");
  if (legendBox) {
    var smap = document.querySelector(".state-map"), sitems = $all(".state-grid li[data-status]");
    var scount = document.querySelector("[data-status-count]");
    $all("[data-status-filter]", legendBox).forEach(function (btn) {
      btn.addEventListener("click", function () {
        var k = btn.getAttribute("data-status-filter");
        $all("[data-status-filter]", legendBox).forEach(function (o) { o.setAttribute("aria-pressed", o === btn ? "true" : "false"); });
        var shown = 0;
        sitems.forEach(function (li) { li.hidden = k !== "all" && li.getAttribute("data-status") !== k; if (!li.hidden) shown++; });
        if (smap) {
          smap.classList.toggle("filtered", k !== "all");
          $all(".m-tile", smap).forEach(function (t) { t.classList.toggle("on", t.getAttribute("data-status") === k); });
        }
        if (scount) scount.textContent = k === "all" ? "" : "(" + shown + " shown)";
      });
    });
  }

  // For account.js: redraw after progress from the account has been merged into this browser.
  window.OutfallAcademy = { load: load, save: save, refresh: function () { showTicks(); if (mine) renderMine(); renderLearning(); } };

  // Continue banner on the home page and catalog
  var cont = document.querySelector("[data-continue]");
  if (cont && prog.last) {
    var a = cont.querySelector("a");
    a.href = prog.last.href;
    a.textContent = "Continue: " + prog.last.title.replace(/ \| Outfall Academy$/, "");
    cont.hidden = false;
  }
})();
