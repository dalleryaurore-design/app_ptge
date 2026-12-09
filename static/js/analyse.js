/* Analyse : légende de l'indicateur de la carte, fiches des exploitations types, explications des barres, sous-onglets */
(function () {
  "use strict";
  var choix = document.getElementById("indicateur");
  if (choix) {
    var maj = function () {
      var o = choix.options[choix.selectedIndex];
      document.getElementById("indic-titre").textContent = o.textContent;
      document.getElementById("indic-desc").textContent = o.dataset.desc || "";
      document.getElementById("indic-methode").textContent = o.dataset.methode || "";
    };
    choix.addEventListener("change", maj);
    if (choix.selectedIndex >= 0) { maj(); }
  }
  // Un clic sur un type ouvre sa fiche sur toute la largeur ; un second clic la referme
  document.querySelectorAll(".type-carte").forEach(function (b) {
    b.addEventListener("click", function () {
      var ouvrir = b.getAttribute("aria-selected") !== "true";
      document.querySelectorAll(".type-carte").forEach(function (x) { x.setAttribute("aria-selected", "false"); });
      document.querySelectorAll(".type-detail").forEach(function (x) { x.hidden = true; });
      if (ouvrir) {
        b.setAttribute("aria-selected", "true");
        var p = document.getElementById("type-" + b.dataset.type);
        p.hidden = false;
        p.scrollIntoView({ behavior: "smooth", block: "nearest" });
      }
    });
  });
  // Indicateurs « aujourd'hui → sans projet » : explication sous la grille
  document.querySelectorAll(".barre-carte").forEach(function (b) {
    b.addEventListener("click", function () {
      var zone = document.getElementById(b.getAttribute("aria-controls"));
      var ouvrir = b.getAttribute("aria-expanded") !== "true";
      document.querySelectorAll(".barre-carte[aria-controls=\"" + zone.id + "\"]").forEach(function (x) { x.setAttribute("aria-expanded", "false"); });
      zone.querySelectorAll("[data-expl-barre]").forEach(function (x) { x.hidden = x.dataset.explBarre !== b.dataset.barre; });
      zone.hidden = !ouvrir;
      if (ouvrir) { b.setAttribute("aria-expanded", "true"); }
    });
  });
  // Sous-onglets (VAN économique / financière)
  document.querySelectorAll(".sous-onglet").forEach(function (t) {
    t.addEventListener("click", function () {
      document.querySelectorAll(".sous-onglet").forEach(function (x) {
        x.setAttribute("aria-selected", x === t ? "true" : "false");
        document.getElementById(x.getAttribute("aria-controls")).hidden = x !== t;
      });
      if (window.graphiques) { window.graphiques(document.getElementById(t.getAttribute("aria-controls"))); }
    });
  });

  // Catalogue des leviers et des actions : un clic ouvre la fiche sous son domaine ; un second clic la referme
  document.querySelectorAll(".cat-carte").forEach(function (b) {
    b.addEventListener("click", function () {
      var ouvrir = b.getAttribute("aria-selected") !== "true";
      document.querySelectorAll(".cat-carte").forEach(function (x) { x.setAttribute("aria-selected", "false"); });
      document.querySelectorAll(".cat-fiche").forEach(function (x) { x.hidden = true; });
      if (ouvrir) {
        b.setAttribute("aria-selected", "true");
        var f = document.getElementById(b.getAttribute("aria-controls"));
        if (f) { f.hidden = false; f.scrollIntoView({ behavior: "smooth", block: "nearest" }); }
      }
    });
  });
})();