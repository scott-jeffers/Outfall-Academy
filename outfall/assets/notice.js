/* First-visit notice: license, "as is" and no-liability terms, shown once per browser.
   Self-contained (builds its own markup and styles) so the academy, client review sites and module players can all
   load it. The full text is docs/disclaimer.md, published at /disclaimer/.
   When the terms change in a way that matters, change VERSION to the new date and everyone is asked again. */
(function () {
  "use strict";
  var KEY = "outfall-academy-terms", VERSION = "2026-12-24";
  var root = new URL("../", document.currentScript.src).href;

  function agreed() {
    try { return (JSON.parse(localStorage.getItem(KEY)) || {}).version === VERSION; } catch (e) { return false; }
  }
  if (agreed() || typeof HTMLDialogElement !== "function") return;

  var css = document.createElement("style");
  css.textContent =
    ".oa-notice{box-sizing:border-box;width:min(560px,calc(100vw / var(--k, 1) - 24px));max-height:calc(100dvh / var(--k, 1) - 24px);overflow-y:auto;margin:auto;padding:28px;" +
    "border:3px solid #13294B;border-radius:20px;background:#fff;color:#2A3F5F;font-size:16px;line-height:1.5}" +
    ".oa-notice::backdrop{background:rgba(19,41,75,.6)}" +
    ".oa-notice h2{margin:0 0 10px;font-size:22px;line-height:1.2;color:#13294B}" +
    ".oa-notice p{margin:0 0 12px}.oa-notice ul{margin:0 0 12px;padding-left:20px}.oa-notice li{margin:0 0 8px}" +
    ".oa-notice b{color:#13294B}.oa-notice a{color:#0E7A75}" +
    ".oa-notice-go{display:flex;flex-wrap:wrap;align-items:center;gap:12px 20px;margin-top:18px}" +
    ".oa-notice button{font:inherit;font-weight:800;min-height:44px;padding:10px 22px;border:2px solid #13294B;border-radius:999px;background:#13294B;color:#fff;cursor:pointer}" +
    ".oa-notice button:hover{background:#24406B}" +
    ".oa-notice :focus-visible{outline:3px solid #FF6B4A;outline-offset:3px}" +
    "@media (max-width:480px){.oa-notice{padding:20px;font-size:15px}.oa-notice button{width:100%}}" +
    "@media print{.oa-notice{display:none}}";
  document.head.appendChild(css);

  var dlg = document.createElement("dialog");
  dlg.className = "oa-notice";
  dlg.setAttribute("aria-labelledby", "oa-notice-title");
  dlg.innerHTML =
    '<h2 id="oa-notice-title" tabindex="-1" autofocus style="outline:none">Before you start</h2>' +
    "<p>Outfall Academy is free training material. By using it, you agree that:</p>" +
    "<ul><li><b>You use it at your own risk.</b> It comes “as is”, with no warranty. To the fullest extent the law allows, " +
    "we are not liable for anything that results from using or relying on it.</li>" +
    "<li><b>It is not professional advice.</b> Rules change and lessons can contain mistakes. Always check the official permit, " +
    "manual or agency.</li>" +
    "<li><b>It is not a license or credential.</b> Those come only from the organizations that issue them.</li>" +
    '<li><b>Course content is licensed <a href="' + root + 'license/index.html">CC BY-NC 4.0</a>.</b> Share and adapt it with credit, ' +
    "but not for commercial use without a partner license.</li></ul>" +
    '<div class="oa-notice-go"><button type="button">I understand and agree</button>' +
    '<a href="' + root + 'disclaimer/index.html">Read the full disclaimer</a></div>';
  document.body.appendChild(dlg);
  dlg.querySelector("button").addEventListener("click", function () {
    try { localStorage.setItem(KEY, JSON.stringify({ version: VERSION, agreed: new Date().toISOString() })); }
    catch (e) { /* storage off: asked again on the next page */ }
    dlg.close();
  });
  // Only the button counts as agreeing, so Escape does not dismiss it.
  dlg.addEventListener("cancel", function (ev) { ev.preventDefault(); });
  dlg.showModal();
})();
