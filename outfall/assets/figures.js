/* Lesson figures: open any figure full screen, zoom in, close with Escape or the Close button.
   Works on the public site and in the client player, where lessons are drawn after load,
   so it listens on the document instead of on each figure. */
(function () {
  "use strict";
  var dlg, stage, img, zoomBtn, opener;
  function build() {
    dlg = document.createElement("dialog");
    dlg.className = "viewer";
    dlg.setAttribute("aria-labelledby", "v-title");
    dlg.innerHTML = '<div class="v-top"><span class="v-title" id="v-title"></span>' +
      '<button type="button" class="v-btn ghost" data-v-zoom>Zoom in</button>' +
      '<button type="button" class="v-btn" data-v-close>Close</button></div>' +
      '<div class="v-stage"><img alt=""></div>' +
      '<div class="v-foot"><p class="v-turn">Turn your phone sideways for a bigger view.</p>' +
      '<p class="v-cap"></p><p class="fig-credit v-cred"></p></div>';
    document.body.appendChild(dlg);
    stage = dlg.querySelector(".v-stage");
    img = stage.querySelector("img");
    zoomBtn = dlg.querySelector("[data-v-zoom]");
    zoomBtn.addEventListener("click", function () { setZoom(!stage.classList.contains("zoomed")); });
    dlg.querySelector("[data-v-close]").addEventListener("click", function () { dlg.close(); });
    dlg.addEventListener("close", function () { if (opener) opener.focus(); });
    img.addEventListener("dblclick", function () { setZoom(!stage.classList.contains("zoomed")); });
    // Drag to pan when zoomed in with a mouse; touch screens scroll natively.
    var drag = null;
    stage.addEventListener("pointerdown", function (ev) {
      if (!stage.classList.contains("zoomed") || ev.pointerType !== "mouse") return;
      drag = { x: ev.clientX, y: ev.clientY, l: stage.scrollLeft, t: stage.scrollTop };
      ev.preventDefault();
    });
    window.addEventListener("pointermove", function (ev) {
      if (!drag) return;
      // The page may be scaled down for a laptop (scale.js): turn screen pixels into page pixels.
      var k = parseFloat(getComputedStyle(document.documentElement).getPropertyValue("--k")) || 1;
      stage.scrollLeft = drag.l - (ev.clientX - drag.x) / k;
      stage.scrollTop = drag.t - (ev.clientY - drag.y) / k;
    });
    window.addEventListener("pointerup", function () { drag = null; });
  }
  function setZoom(on) {
    stage.classList.toggle("zoomed", on);
    zoomBtn.textContent = on ? "Fit to screen" : "Zoom in";
  }
  function open(fig, from) {
    if (!dlg) build();
    if (typeof dlg.showModal !== "function") { window.open(fig.querySelector("img").src); return; }
    var src = fig.querySelector(".fig-media img");
    var diagram = fig.classList.contains("diagram");
    opener = from;
    img.src = src.src;
    img.alt = src.alt;
    stage.classList.toggle("photo", !diagram);
    dlg.querySelector(".v-turn").className = "v-turn" + (diagram ? " diagram" : "");
    dlg.querySelector(".v-title").textContent = fig.getAttribute("data-fig-title") || "";
    var cap = fig.querySelector(".fig-cap"), cred = fig.querySelector(".fig-credit");
    dlg.querySelector(".v-cap").innerHTML = cap ? cap.innerHTML : "";
    dlg.querySelector(".v-cred").innerHTML = cred ? cred.innerHTML : "";
    setZoom(false);
    dlg.showModal();
    zoomBtn.focus();
  }
  document.addEventListener("click", function (ev) {
    var t = ev.target;
    if (!(t instanceof Element)) return;
    var hit = t.closest(".fig-zoom, .fig-media img");
    if (!hit) return;
    var fig = hit.closest("[data-fig]");
    if (!fig) return;
    ev.preventDefault();
    open(fig, fig.querySelector(".fig-zoom") || hit);
  });
})();
