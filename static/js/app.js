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
