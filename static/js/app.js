/* TERRITEAU – graphiques, explications à trois niveaux, mode expert */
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

  // Explications « Comprendre / Méthode / Expertise »
  document.addEventListener("click", ev => {
    const b = ev.target.closest("[data-expl]");
    if (!b) return;
    const x = (window.EXPL || {})[b.dataset.expl];
    if (!x) return;
    const m = document.getElementById("modale-expl");
    m.querySelector("#modale-expl-titre").textContent = x.titre;
    ["comprendre", "methode", "expertise"].forEach(n => m.querySelector(`[data-niveau=${n}]`).textContent = x[n]);
  });

  // Mode expert (ANALYSE)
  const t = document.getElementById("mode-expert");
  if (t) {
    const actif = localStorage.getItem("mode-expert") === "1";
    t.checked = actif;
    document.body.classList.toggle("mode-expert", actif);
    t.addEventListener("change", () => {
      localStorage.setItem("mode-expert", t.checked ? "1" : "0");
      document.body.classList.toggle("mode-expert", t.checked);
    });
  }

  // Curseurs : affichage de la valeur
  document.querySelectorAll(".curseur input[type=range]").forEach(r => {
    const o = r.closest(".curseur").querySelector("output");
    const maj = () => { if (o) o.textContent = r.value + (r.dataset.unite || ""); };
    r.addEventListener("input", maj); maj();
  });
})();
