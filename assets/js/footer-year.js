/* Footer year: the site has no build step, so the page moves the printed year on by itself. Without JS the year in the HTML stays. */
(function () {
  var year = new Date().getFullYear();
  document.querySelectorAll('[data-footer-year]').forEach(function (el) {
    if (year > Number(el.textContent)) el.textContent = year; // never goes backwards if a visitor's clock is wrong
  });
})();
