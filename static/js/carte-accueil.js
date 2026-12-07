/* Carte de l'accueil : périmètre du PTGE et sous-bassins sur le Plan IGN (Géoplateforme).
   Leaflet est servi par l'application ; seules les tuiles du fond viennent de la Géoplateforme (service public). */
(function () {
  "use strict";
  var el = document.getElementById("carte-accueil");
  if (!el || !window.L || !window.CARTE_ACCUEIL) { return; }
  var URL_IGN = "https://data.geopf.fr/wmts?SERVICE=WMTS&VERSION=1.0.0&REQUEST=GetTile" +
    "&LAYER=GEOGRAPHICALGRIDSYSTEMS.PLANIGNV2&STYLE=normal&TILEMATRIXSET=PM" +
    "&FORMAT=image/png&TILEMATRIX={z}&TILECOL={x}&TILEROW={y}";
  var PALETTE = ["#000091", "#18753C", "#C3992A", "#CE614A", "#6A6AF4", "#009081", "#A558A0", "#7F7F7F"];
  var carte = L.map(el, { scrollWheelZoom: false, keyboard: true });
  L.tileLayer(URL_IGN, { minZoom: 5, maxZoom: 14, attribution: "Plan IGN – Géoplateforme · Sandre" }).addTo(carte);
  carte.attributionControl.setPrefix("");
  fetch(window.CARTE_ACCUEIL).then(function (r) { return r.json(); }).then(function (geo) {
    var i = 0;
    L.geoJSON(geo, {
      filter: function (f) { return f.properties.nature === "sous_bassin"; },
      style: function () { return { color: "#fff", weight: 1, fillColor: PALETTE[(i++) % PALETTE.length], fillOpacity: 0.3 }; },
      onEachFeature: function (f, l) { l.bindTooltip(f.properties.nom || f.properties.code, { sticky: true }); }
    }).addTo(carte);
    var contour = L.geoJSON(geo, {
      filter: function (f) { return f.properties.nature === "perimetre"; },
      style: function (f) { return f.properties.code === "strict" ? { color: "#161616", weight: 2.5, fill: false } : { color: "#C3992A", weight: 2, dashArray: "6 5", fill: false }; },
      interactive: false
    }).addTo(carte);
    var b = contour.getBounds();
    carte.fitBounds(b.isValid() ? b : L.geoJSON(geo).getBounds(), { padding: [8, 8] });
  }).catch(function () { el.textContent = "Carte indisponible."; });
})();
