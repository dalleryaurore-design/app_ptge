/* Méthode : chemin de l'étude, acteurs cliquables */
(function () {
  "use strict";
  function bascule(selBtn, attrBtn, selDetail, attrDetail, aria) {
    var boutons = document.querySelectorAll(selBtn);
    boutons.forEach(function (b) {
      b.addEventListener("click", function () {
        boutons.forEach(function (x) { x.setAttribute(aria, x === b ? "true" : "false"); });
        document.querySelectorAll(selDetail).forEach(function (d) { d.hidden = d.getAttribute(attrDetail) !== b.getAttribute(attrBtn); });
      });
    });
  }
  bascule(".chemin-etape", "data-etape", "[data-etape-detail]", "data-etape-detail", "aria-expanded");
  bascule(".acteur", "data-acteur", "[data-acteur-detail]", "data-acteur-detail", "aria-pressed");
})();