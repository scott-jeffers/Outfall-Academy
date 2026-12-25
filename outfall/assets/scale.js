/* Laptop scale: show the whole page on a laptop as Chrome does at 80% zoom.
   scale.py puts this inline in the head of every site page, so the size is set before the first paint.
   It sets --k (0.8 to 1) and the class "shrunk" on <html>; the stylesheets do the rest.
   80% up to 1600 px wide, 96% at 1920, 100% from 2000. Phones, touch-only devices and course packages stay at 100%.
   It reads the outer width: the inner width grows when a visitor zooms out, which would undo their own zoom. */
(function () {
  "use strict";
  function set() {
    var root = document.documentElement, scr = window.screen, k = 1;
    var phone = Math.min(scr.width, scr.height) < 600;
    var mouse = window.matchMedia("(any-pointer: fine)").matches;
    if (!phone && mouse && window.CSS && CSS.supports("zoom", "0.8")) {
      // A tab opened in the background can report an outer width of 0; use the screen until it is shown.
      k = Math.max(0.8, Math.min(1, Math.min(window.outerWidth || scr.availWidth, scr.availWidth) / 2000));
    }
    root.style.setProperty("--k", k);
    root.classList.toggle("shrunk", k < 1);
  }
  set();
  window.addEventListener("resize", set);
})();
