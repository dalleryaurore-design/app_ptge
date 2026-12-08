/* TERRITEAU – graphiques, explications (Comprendre / Méthode), détails dépliables */
(function () {
  "use strict";
  const fmt = (v, d = 1) => (v === null || v === undefined || isNaN(v)) ? "–" :
    v.toLocaleString("fr-FR", { minimumFractionDigits: d, maximumFractionDigits: d }).replace("-", "−");
  window.fmtFR = fmt;

  // Graphiques Chart.js décrits côté serveur
  function graphiques(racine) {
    (racine || document).querySelectorAll("canvas[data-graph]").forEach(c => {
      if (c._chart) return;
      try { c._chart = new Chart(c, JSON.parse(c.dataset.graph)); } catch (e) { console.error(e); }
    });
  }
  window.graphiques = graphiques;
  Chart.defaults.font.family = "Marianne, arial, sans-serif";
  Chart.defaults.color = "#3A3A3A";
  graphiques();

  // Explications « Comprendre / Méthode » (la précision technique s'affiche sous la méthode)
  document.addEventListener("click", ev => {
    const b = ev.target.closest("[data-expl]");
    if (!b) return;
    const x = (window.EXPL || {})[b.dataset.expl];
    if (!x) return;
    const m = document.getElementById("modale-expl");
    m.querySelector("#modale-expl-titre").textContent = x.titre;
    ["comprendre", "methode", "expertise"].forEach(n => { const z = m.querySelector(`[data-niveau=${n}]`); if (z) z.textContent = x[n] || ""; });
  });

  // Détails dépliables : le bouton ouvre ou ferme la zone qui le suit (colonnes « expert-only »)
  document.addEventListener("click", ev => {
    const b = ev.target.closest("[data-detail]");
    if (!b) return;
    const zone = b.nextElementSibling && b.nextElementSibling.matches(".fr-table") ? b.nextElementSibling
      : (b.parentElement.nextElementSibling || b.parentElement);
    const ouvert = zone.classList.toggle("detail-ouvert");
    b.setAttribute("aria-expanded", ouvert ? "true" : "false");
    b.textContent = ouvert ? "Masquer le détail" : "Afficher le détail";
  });

  // Curseurs : affichage de la valeur
  document.querySelectorAll(".curseur input[type=range]").forEach(r => {
    const o = r.closest(".curseur").querySelector("output");
    const maj = () => { if (o) o.textContent = r.value + (r.dataset.unite || ""); };
    r.addEventListener("input", maj); maj();
  });
})();

/* Gouttes d'information : un clic ouvre ou ferme la bulle ; Échap ou un clic ailleurs la ferme */
(function () {
  "use strict";
  document.addEventListener("click", ev => {
    const b = ev.target.closest(".source-btn");
    document.querySelectorAll(".source-goutte.ouvert").forEach(g => { if (!b || g !== b.parentElement) { g.classList.remove("ouvert"); g.firstElementChild.setAttribute("aria-expanded", "false"); } });
    if (!b) return;
    ev.preventDefault();
    const o = b.parentElement.classList.toggle("ouvert");
    b.setAttribute("aria-expanded", o ? "true" : "false");
  });
  document.addEventListener("keydown", ev => {
    if (ev.key === "Escape") document.querySelectorAll(".source-goutte.ouvert").forEach(g => g.classList.remove("ouvert"));
  });
  // Les graphiques d'un bloc dépliable s'affichent à l'ouverture
  document.addEventListener("toggle", ev => { if (ev.target.open && window.graphiques) window.graphiques(ev.target); }, true);
})();
/* Accordéons DSFR : ouverture gérée ici, car le script DSFR ne les anime pas dans TERRITEAU
   (constaté le 07/12/2026 : scénarios et leviers ne se dépliaient pas). Le clic est intercepté
   avant le DSFR pour éviter une double bascule. */
(function () {
  "use strict";
  function regler(btn, ouvert) {
    var el = document.getElementById(btn.getAttribute("aria-controls"));
    if (!el) { return; }
    btn.setAttribute("aria-expanded", ouvert ? "true" : "false");
    el.classList.toggle("fr-collapse--expanded", ouvert);
    el.style.setProperty("--collapse", "0px");
    el.style.setProperty("--collapse-max-height", ouvert ? "none" : "0px");
    el.style.maxHeight = ouvert ? "none" : "0px";
    el.style.overflow = ouvert ? "visible" : "hidden";
    el.style.visibility = ouvert ? "visible" : "hidden";
    if (ouvert && window.graphiques) { window.graphiques(el); }
  }
  function init() {
    document.querySelectorAll(".fr-accordion__btn[aria-controls]").forEach(function (b) {
      regler(b, b.getAttribute("aria-expanded") === "true");
    });
  }
  document.addEventListener("click", function (ev) {
    var b = ev.target.closest ? ev.target.closest(".fr-accordion__btn[aria-controls]") : null;
    if (!b) { return; }
    ev.preventDefault();
    ev.stopPropagation();
    regler(b, b.getAttribute("aria-expanded") !== "true");
  }, true);
  if (document.readyState === "loading") { document.addEventListener("DOMContentLoaded", init); } else { init(); }
  window.addEventListener("load", init);
})();
/* Un lien vers une ancre placée dans un dépliant fermé ouvre le dépliant */
(function () {
  "use strict";
  function ouvrir() {
    if (!location.hash) { return; }
    var el = document.getElementById(decodeURIComponent(location.hash.slice(1)));
    if (!el) { return; }
    for (var p = el; p; p = p.parentElement) { if (p.tagName === "DETAILS") { p.open = true; } }
    el.scrollIntoView();
  }
  window.addEventListener("hashchange", ouvrir);
  if (document.readyState === "loading") { document.addEventListener("DOMContentLoaded", ouvrir); } else { ouvrir(); }
})();