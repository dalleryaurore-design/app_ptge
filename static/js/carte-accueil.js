/* Carte de l'accueil : périmètre descriptif du PTGE (contour Gest'eau ; à défaut, contour reconstitué Sandre) sur le Plan IGN.
   Leaflet est servi par l'application ; seules les tuiles du fond viennent de la Géoplateforme (service public). */
(function () {
  "use strict";
  var el = document.getElementById("carte-accueil");
  if (!el || !window.L || !window.CARTE_ACCUEIL) { return; }
  var URL_IGN = "https://data.geopf.fr/wmts?SERVICE=WMTS&VERSION=1.0.0&REQUEST=GetTile" +
    "&LAYER=GEOGRAPHICALGRIDSYSTEMS.PLANIGNV2&STYLE=normal&TILEMATRIXSET=PM" +
    "&FORMAT=image/png&TILEMATRIX={z}&TILECOL={x}&TILEROW={y}";
  var carte = L.map(el, { scrollWheelZoom: false, keyboard: true });
  L.tileLayer(URL_IGN, { minZoom: 5, maxZoom: 14, attribution: "Plan IGN – Géoplateforme · Gest'eau / Sandre" }).addTo(carte);
  carte.attributionControl.setPrefix("");
  fetch(window.CARTE_ACCUEIL).then(function (r) { return r.json(); }).then(function (geo) {
    var gest = geo.features.some(function (f) { return f.properties.code === "gesteau"; });
    var contour = L.geoJSON(geo, {
      // un seul contour : celui de Gest'eau, sinon le périmètre élargi reconstitué
      filter: function (f) { return f.properties.nature === "perimetre" && (gest ? f.properties.code === "gesteau" : f.properties.code === "elargi"); },
      style: function () { return { color: "#000091", weight: 3, fillColor: "#000091", fillOpacity: 0.08 }; },
      onEachFeature: function (f, l) { l.bindTooltip("Périmètre descriptif du PTGE " + (f.properties.nom || ""), { sticky: true }); }
    }).addTo(carte);
    var b = contour.getBounds();
    carte.fitBounds(b.isValid() ? b : L.geoJSON(geo).getBounds(), { padding: [12, 12] });
  }).catch(function () { el.textContent = "Carte indisponible."; });
})();