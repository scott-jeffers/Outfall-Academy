/* Outfall Academy optional accounts: sign-in by email link, progress sync, certificates, verify,
   joining a city program and the manager dashboard. Talks only to the API named in <meta name="oa-api">.
   Without that meta tag it does nothing but say accounts are not switched on yet. */
(function () {
  "use strict";
  var meta = document.querySelector('meta[name="oa-api"]');
  var API = meta ? meta.getAttribute("content") : "";
  function $(sel, root) { return (root || document).querySelector(sel); }
  function $all(sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); }
  function el(tag, attrs, text) {
    var n = document.createElement(tag);
    Object.keys(attrs || {}).forEach(function (k) { n.setAttribute(k, attrs[k]); });
    if (text != null) n.textContent = text;
    return n;
  }
  function show(sel, on) { $all(sel).forEach(function (n) { n.hidden = !on; }); }
  var params = new URLSearchParams(location.search);
  var siteRoot = (function () {
    var css = $('link[rel="stylesheet"][href$="assets/academy.css"]');
    return css ? css.href.replace(/assets\/academy\.css$/, "") : location.origin + "/";
  })();
  function sitePath(rel) { return new URL(rel, siteRoot).pathname; }
  function day(iso) { return iso ? new Date(iso).toLocaleDateString(undefined, { year: "numeric", month: "long", day: "numeric" }) : ""; }

  if (!API) { show("[data-api-off]", true); return; }
  show("[data-api-on]", true);

  function api(path, opts) {
    opts = opts || {};
    var init = { method: opts.method || "GET", credentials: opts.anon ? "omit" : "include", headers: {} };
    if (opts.body !== undefined) { init.headers["Content-Type"] = "application/json"; init.body = JSON.stringify(opts.body); }
    return fetch(API + path, init).then(function (r) {
      return r.json().catch(function () { return {}; }).then(function (data) {
        if (!r.ok) { var err = new Error(data.error || "Something went wrong. Try again."); err.status = r.status; throw err; }
        return data;
      });
    }, function () { throw new Error("Could not reach Outfall Academy. Check your connection and try again."); });
  }

  var local = window.OutfallAcademy;
  var me = api("/me").catch(function () { return { user: null }; });

  // Sign-in forms (My learning, Join)
  $all("form[data-signin]").forEach(function (f) {
    f.addEventListener("submit", function (ev) {
      ev.preventDefault();
      var status = $("[data-signin-status]", f), btn = $("button", f);
      var next = f.closest("[data-join-signin]") ? location.pathname + location.search : sitePath("account/");
      btn.disabled = true;
      status.textContent = "Sending...";
      api("/auth/request", { method: "POST", body: { email: f.email.value, next: next } }).then(function () {
        status.textContent = "Check your email. We sent a sign-in link to " + f.email.value.trim() +
          ". It works once, for 15 minutes. Open it on this device.";
      }, function (err) { status.textContent = err.message; }).then(function () { btn.disabled = false; });
    });
  });

  // After signing in, or on any page while signed in: bring this browser's lessons into the account,
  // then bring the account's progress into this browser so ticks show everywhere.
  me.then(function (m) {
    if (!m.user || !local) return;
    var p = local.load();
    var lessonKey = document.body.getAttribute("data-lesson");
    var send = {};
    if (params.get("signed_in")) send = p.lessons;
    else if (lessonKey && p.lessons[lessonKey]) send[lessonKey] = p.lessons[lessonKey];
    var sync = Object.keys(send).length ? api("/progress", { method: "POST", body: { lessons: send } }) : api("/progress");
    return sync.then(function (server) {
      var q = local.load();
      Object.keys(server.lessons).forEach(function (k) { if (!q.lessons[k] || server.lessons[k] < q.lessons[k]) q.lessons[k] = server.lessons[k]; });
      Object.keys(server.quizzes).forEach(function (k) {
        var s = server.quizzes[k], l = q.quizzes[k];
        if (!l || s.score > l.score || (s.passed && !l.passed)) q.quizzes[k] = { score: s.score, passed: s.passed, at: s.at, title: s.title || (l && l.title) || k };
      });
      local.save(q);
      local.refresh();
    });
  }).catch(function () { /* offline: the browser copy still works */ });
  if (params.get("signed_in")) {
    params.delete("signed_in");
    history.replaceState(null, "", location.pathname + (params.toString() ? "?" + params : "") + location.hash);
  }

  // Quizzes: grade again on the server when signed in, and issue the certificate on a pass.
  document.addEventListener("oa:quiz", function (ev) {
    me.then(function (m) {
      var note = $("[data-record-note]");
      if (!m.user || !note) return;
      api("/quiz-attempts", { method: "POST", body: { quiz_key: ev.detail.key, answers: ev.detail.answers } }).then(function (r) {
        note.textContent = "";
        if (r.certificate) {
          note.appendChild(document.createTextNode("Your certificate is ready. "));
          note.appendChild(el("a", { href: sitePath("certificate/") + "?code=" + encodeURIComponent(r.certificate.code), "class": "btn small primary" }, "View and print certificate " + r.certificate.code));
        } else if (r.needs_name) {
          note.appendChild(document.createTextNode("Saved to your account. Add the name to print on certificates on "));
          note.appendChild(el("a", { href: sitePath("account/") }, "My learning"));
          note.appendChild(document.createTextNode(" and your certificate is issued there."));
        } else if (!r.passed) {
          note.textContent = "Saved to your account.";
        }
      }, function (err) { note.textContent = "Your result is saved in this browser, but not in your account: " + err.message; });
    });
  });

  // My learning
  if ($("[data-signed-in]")) {
    me.then(function (m) {
      show("[data-signed-out]", !m.user);
      show("[data-signed-in]", !!m.user);
      if (!m.user) return;
      $("[data-email]").textContent = m.user.email;
      var nameForm = $("[data-name-form]");
      nameForm.name.value = m.user.name || "";
      nameForm.addEventListener("submit", function (ev) {
        ev.preventDefault();
        var st = $("[data-name-status]");
        api("/me", { method: "PATCH", body: { name: nameForm.name.value } }).then(function (r) {
          st.textContent = r.user.name ? "Saved." : "Name removed.";
          if (r.user.name) return api("/certificates", { method: "POST", body: {} }).then(renderCerts);
        }, function (err) { st.textContent = err.message; });
      });
      api("/certificates").then(renderCerts);
      if (m.orgs && m.orgs.length) {
        show("[data-org-block]", true);
        var ul = $("[data-org-list]");
        m.orgs.forEach(function (o) {
          var li = el("li");
          li.appendChild(el("b", {}, o.name));
          li.appendChild(document.createTextNode(o.role === "manager" ? " (manager) " : " "));
          if (o.role === "manager") li.appendChild(el("a", { href: sitePath("manage/") + "?org=" + encodeURIComponent(o.slug) }, "Open the program dashboard"));
          ul.appendChild(li);
        });
      }
    });
    var out = $("[data-signout]");
    if (out) out.addEventListener("click", function () { api("/auth/signout", { method: "POST", body: {} }).then(function () { location.reload(); }); });
    var del = $("[data-delete-account]");
    if (del) del.addEventListener("click", function () {
      api("/me", { method: "DELETE" }).then(function () { location.reload(); }, function (err) { $("[data-delete-status]").textContent = err.message; });
    });
  }

  function renderCerts(r) {
    var box = $("[data-cert-list]");
    if (!box) return;
    box.innerHTML = "";
    if (!r.certificates.length) {
      box.appendChild(el("p", {}, "None yet. Pass a module quiz while signed in and your certificate appears here."));
      return;
    }
    var t = el("table", { "class": "data" });
    var hr = el("tr");
    ["Course", "Issued", "Code", ""].forEach(function (h) { hr.appendChild(el("th", { scope: "col" }, h)); });
    t.appendChild(hr);
    r.certificates.forEach(function (c) {
      var tr = el("tr");
      tr.appendChild(el("td", {}, c.course_title));
      tr.appendChild(el("td", {}, day(c.issued_at)));
      tr.appendChild(el("td", { "class": "nowrap" }, c.code));
      var td = el("td");
      td.appendChild(el("a", { href: sitePath("certificate/") + "?code=" + encodeURIComponent(c.code) }, "View and print"));
      tr.appendChild(td);
      t.appendChild(tr);
    });
    box.appendChild(t);
  }

  function getCert(code) { return api("/certificates/" + encodeURIComponent(code.trim().toUpperCase()), { anon: true }); }
  function verifyUrl(code) { return new URL(sitePath("verify/") + "?code=" + encodeURIComponent(code), location.origin).toString(); }

  // Certificate page
  var certEl = $("[data-certificate]");
  if (certEl) {
    var msg = $("[data-cert-message]");
    var code = params.get("code") || "";
    if (!code) { var empty = $("[data-cert-empty]"); if (empty) empty.hidden = false; else msg.textContent = "No certificate code was given."; }
    else getCert(code).then(function (c) {
      if (!c.valid) { msg.textContent = "This certificate has been withdrawn."; return; }
      $("[data-c-name]", certEl).textContent = c.name;
      $("[data-c-course]", certEl).textContent = c.course_title;
      var hours = Math.round(c.minutes / 6) / 10;
      $("[data-c-detail]", certEl).textContent = "Passed the module quiz with " + c.score + " percent. About " + hours + (hours === 1 ? " hour" : " hours") + " of study.";
      $("[data-c-code]", certEl).textContent = c.code;
      $("[data-c-date]", certEl).textContent = day(c.issued_at);
      var url = verifyUrl(c.code);
      $("[data-c-url]", certEl).textContent = url.replace(/^https?:\/\//, "");
      $("[data-cert-verify]").href = url;
      $("[data-c-review]", certEl).hidden = c.content_status === "approved";
      if (window.qrcode) {
        var qr = window.qrcode(0, "M");
        qr.addData(url);
        qr.make();
        $("[data-c-qr]", certEl).innerHTML = qr.createSvgTag({ cellSize: 3, margin: 0, scalable: true });
      }
      document.title = "Certificate " + c.code + " | Outfall Academy";
      certEl.hidden = false;
      show("[data-cert-tools]", true);
    }, function (err) { msg.textContent = err.message; });
  }

  // Verify page
  var vform = $("[data-verify-form]");
  if (vform) {
    var vout = $("[data-verify-result]");
    var check = function (code) {
      vout.innerHTML = "";
      getCert(code).then(function (c) {
        var box = el("div", { "class": "panel verify " + (c.valid ? "ok" : "bad") });
        box.appendChild(el("p", { "class": "h3" }, c.valid ? "Valid certificate" : "Withdrawn certificate"));
        var dl = el("dl", { "class": "facts" });
        [["Name", c.name], ["Course", c.course_title], ["Quiz score", c.score + " percent"], ["Issued", day(c.issued_at)], ["Code", c.code]].forEach(function (r) {
          dl.appendChild(el("dt", {}, r[0])); dl.appendChild(el("dd", {}, r[1]));
        });
        box.appendChild(dl);
        if (c.content_status !== "approved") box.appendChild(el("p", { "class": "small", style: "margin-top:10px" }, "The course content was still in expert review when this certificate was issued."));
        vout.appendChild(box);
      }, function (err) { vout.appendChild(el("p", { "class": "banner" }, err.status === 404 ? "No certificate has that code. Check the letters and numbers and try again." : err.message)); });
    };
    vform.addEventListener("submit", function (ev) { ev.preventDefault(); check(vform.code.value); });
    if (params.get("code")) { vform.code.value = params.get("code"); check(params.get("code")); }
  }

  // Join page
  var joinBox = $("[data-join]");
  if (joinBox) {
    var jcode = params.get("code") || "";
    if (!jcode) joinBox.appendChild(el("p", { "class": "lede" }, "Open the invite link your program manager sent you."));
    else Promise.all([api("/invites/" + encodeURIComponent(jcode)), me]).then(function (r) {
      var inv = r[0], m = r[1];
      joinBox.appendChild(el("p", { "class": "lede" }, inv.org.name + " invites you to join its training program" + (inv.role === "manager" ? " as a manager." : ".")));
      show("[data-join-signin]", !m.user);
      show("[data-join-go]", !!m.user);
      var go = $("[data-join-accept]");
      go.textContent = "Join " + inv.org.name;
      go.addEventListener("click", function () {
        go.disabled = true;
        api("/invites/" + encodeURIComponent(jcode) + "/accept", { method: "POST", body: {} }).then(function () {
          location.href = inv.role === "manager" ? sitePath("manage/") + "?org=" + encodeURIComponent(inv.org.slug) : sitePath("account/");
        }, function (err) { go.disabled = false; joinBox.appendChild(el("p", { "class": "banner" }, err.message)); });
      });
    }, function (err) { joinBox.appendChild(el("p", { "class": "banner" }, err.message)); });
  }

  // Manager dashboard
  var manage = $("[data-manage]");
  if (manage) {
    var slug = params.get("org") || "";
    var mmsg = $("[data-m-message]");
    var quizzes = fetch(siteRoot + "data/quizzes.json").then(function (r) { return r.json(); }).catch(function () { return {}; });
    var load = function () {
      return api("/orgs/" + encodeURIComponent(slug) + "/dashboard").then(function (d) {
        $("[data-m-title]").textContent = d.org.name;
        document.title = d.org.name + " | Outfall Academy";
        mmsg.textContent = "";
        manage.hidden = false;
        $("[data-csv]").href = API + "/orgs/" + encodeURIComponent(slug) + "/training-log.csv";
        renderAssignments(d);
        renderStaff(d);
      }, function (err) {
        mmsg.textContent = err.status === 401 ? "Sign in on My learning first, then come back to this page." : err.message;
      });
    };
    var renderAssignments = function (d) {
      var box = $("[data-assign-list]");
      box.innerHTML = "";
      if (!d.assignments.length) { box.appendChild(el("p", {}, "No courses assigned yet. Assigned courses show each person what to finish, and by when.")); return; }
      var t = el("table", { "class": "data" }), hr = el("tr");
      ["Course", "Due", "Finished", ""].forEach(function (h) { hr.appendChild(el("th", { scope: "col" }, h)); });
      t.appendChild(hr);
      d.assignments.forEach(function (a) {
        var done = d.members.filter(function (m) { return m.completed.some(function (c) { return c.quiz_key === a.quiz_key; }); }).length;
        var tr = el("tr");
        tr.appendChild(el("td", {}, a.title));
        tr.appendChild(el("td", {}, a.due_on ? new Date(a.due_on + "T12:00:00").toLocaleDateString() : "No date"));
        tr.appendChild(el("td", {}, done + " of " + d.members.length));
        var td = el("td"), rm = el("button", { type: "button", "class": "btn small" }, "Remove");
        rm.addEventListener("click", function () {
          api("/orgs/" + encodeURIComponent(slug) + "/assignments", { method: "POST", body: { quiz_key: a.quiz_key, remove: true } }).then(load);
        });
        td.appendChild(rm); tr.appendChild(td); t.appendChild(tr);
      });
      box.appendChild(t);
    };
    var renderStaff = function (d) {
      var box = $("[data-staff]");
      box.innerHTML = "";
      if (!d.members.length) { box.appendChild(el("p", {}, "Nobody has joined yet. Send a staff link to get started.")); return; }
      var t = el("table", { "class": "data" }), hr = el("tr");
      ["Name", "Email", "Role", "Courses passed", ""].forEach(function (h) { hr.appendChild(el("th", { scope: "col" }, h)); });
      t.appendChild(hr);
      d.members.forEach(function (m) {
        var tr = el("tr");
        tr.appendChild(el("td", {}, m.name || "(no name yet)"));
        tr.appendChild(el("td", {}, m.email));
        tr.appendChild(el("td", {}, m.role === "manager" ? "Manager" : "Staff"));
        var td = el("td");
        if (!m.completed.length) td.textContent = "None yet";
        m.completed.forEach(function (c) {
          var line = el("div", { "class": "small" }, c.title + ", " + day(c.passed_at) + " ");
          if (c.certificate) line.appendChild(el("a", { href: sitePath("verify/") + "?code=" + encodeURIComponent(c.certificate) }, c.certificate));
          td.appendChild(line);
        });
        tr.appendChild(td);
        var act = el("td"), rm = el("button", { type: "button", "class": "btn small" }, "Remove");
        rm.addEventListener("click", function () {
          if (rm.getAttribute("data-armed")) {
            api("/orgs/" + encodeURIComponent(slug) + "/members/" + encodeURIComponent(m.id), { method: "DELETE" }).then(load, function (err) { rm.textContent = err.message; });
          } else { rm.setAttribute("data-armed", "1"); rm.textContent = "Press again to remove"; }
        });
        act.appendChild(rm); tr.appendChild(act); t.appendChild(tr);
      });
      box.appendChild(t);
    };
    $all("[data-invite]").forEach(function (b) {
      b.addEventListener("click", function () {
        var role = b.getAttribute("data-invite");
        api("/orgs/" + encodeURIComponent(slug) + "/invites", { method: "POST", body: { role: role } }).then(function (inv) {
          var out = $("[data-invite-out]");
          out.hidden = false;
          $("[data-invite-label]").textContent = (role === "manager" ? "Manager link" : "Staff link") + ", good until " + day(inv.expires_at);
          var input = $("#invite-url");
          input.value = new URL(sitePath("join/") + "?code=" + inv.code, location.origin).toString();
          input.select();
        }, function (err) { mmsg.textContent = err.message; });
      });
    });
    var copy = $("[data-copy]");
    if (copy) copy.addEventListener("click", function () {
      var input = $("#invite-url");
      (navigator.clipboard ? navigator.clipboard.writeText(input.value) : Promise.reject()).then(function () { copy.textContent = "Copied"; }, function () { input.select(); });
    });
    var aform = $("[data-assign-form]");
    quizzes.then(function (qs) {
      var sel = aform.quiz_key;
      Object.keys(qs).sort(function (a, b) { return qs[a].title.localeCompare(qs[b].title); }).forEach(function (k) {
        sel.appendChild(el("option", { value: k }, qs[k].title));
      });
    });
    aform.addEventListener("submit", function (ev) {
      ev.preventDefault();
      api("/orgs/" + encodeURIComponent(slug) + "/assignments", { method: "POST", body: { quiz_key: aform.quiz_key.value, due_on: aform.due_on.value || null } })
        .then(function () { $("[data-assign-status]").textContent = "Assigned."; load(); }, function (err) { $("[data-assign-status]").textContent = err.message; });
    });
    if (!slug) mmsg.textContent = "Open this page from My learning, where your programs are listed.";
    else load();
  }
})();
