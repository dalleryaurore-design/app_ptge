# -*- coding: utf-8 -*-
"""
Eau d'abreuvement des élevages (décision du 09/12/2026)
======================================================
Volume prélevé pour l'abreuvement par exploitation type, aujourd'hui et à l'horizon, avec la hausse de consommation due
à la chaleur. Calcul provisoire, toutes les valeurs sont des hypothèses modifiables (registre des hypothèses) :

    UGB            = besoin en fourrage de l'atelier (t MS/an) ÷ ration annuelle par UGB (t MS)
    volume (m³/an) = UGB × Σ_saisons litres/UGB/jour × jours × (1 + hausse_par_degre × ΔT_été(horizon)) / 1000
    ΔT_été         = (niveau TRACC France à l'horizon − niveau actuel) × amplification estivale

Données à obtenir pour remplacer ces hypothèses :
* cheptel par type et par commune (RA 2020 : UGB herbivores ; BDNI pour les bovins), et mois en estive ;
* consommations d'abreuvement par catégorie d'animal et par saison (Idele, chambres d'agriculture) ;
* origine de l'eau (réseau d'eau potable, forage, source, cours d'eau) : enquête ou fichiers des syndicats d'eau ;
* relation consommation – indice température-humidité (THI) et températures et humidités journalières futures (DRIAS).
"""
from __future__ import annotations

import json
import os
from typing import Any, Dict

DEFAUTS = {
    "elevage.ration_t_ms_ugb": 4.6,          # t MS par UGB et par an
    "elevage.litres_ugb_jour_ete": 60.0,     # mai à octobre
    "elevage.litres_ugb_jour_hiver": 40.0,   # novembre à avril
    "elevage.hausse_par_degre": 0.03,        # +3 % de consommation par °C de réchauffement estival
    "elevage.amplification_ete": 1.3,        # réchauffement estival / réchauffement annuel
    "elevage.niveau_actuel_c": 1.7,          # réchauffement actuel en France par rapport au préindustriel
    "elevage.part_reseau_aep": 0.5,          # part de l'abreuvement prise sur le réseau d'eau potable
}
JOURS_ETE, JOURS_HIVER = 184, 181


def _h(hyp, k):
    return float(hyp.get(k, DEFAUTS[k]))


def eau_elevage(data: Dict[str, Any], hyp: Dict[str, Any], horizon: str = "2025") -> Dict[str, Any]:
    tracc = (data.get("tracc") or {}).get("niveaux_france_c") or {}
    niv = {int(k): v for k, v in tracc.items()}
    h = int(horizon)
    actuel = _h(hyp, "elevage.niveau_actuel_c")
    if niv and h > 2025:
        pts = sorted(niv.items())
        prev = (2025, actuel)
        niveau = pts[-1][1]
        for a, v in [prev] + pts:
            if h <= a:
                a0, v0 = prev
                niveau = v0 + (v - v0) * (h - a0) / (a - a0) if a > a0 else v
                break
            prev = (a, v)
    else:
        niveau = actuel
    dt_ete = max(niveau - actuel, 0.0) * _h(hyp, "elevage.amplification_ete")
    hausse = _h(hyp, "elevage.hausse_par_degre") * dt_ete
    types, tot, tot_ete = [], 0.0, 0.0
    for t in data["types"]:
        at = t.get("atelier") or {}
        if not at.get("besoin_fourrage_t"):
            continue
        ugb = at["besoin_fourrage_t"] / _h(hyp, "elevage.ration_t_ms_ugb")
        ete = ugb * _h(hyp, "elevage.litres_ugb_jour_ete") * JOURS_ETE * (1 + hausse) / 1000
        hiver = ugb * _h(hyp, "elevage.litres_ugb_jour_hiver") * JOURS_HIVER * (1 + hausse * 0.3) / 1000
        v = ete + hiver
        types.append({"id": t["id"], "court": t.get("court", t["id"]), "n": t["nombre"], "ugb": ugb, "m3_expl": v,
                      "m3_ete_expl": ete, "total": v * t["nombre"], "total_ete": ete * t["nombre"]})
        tot += v * t["nombre"]
        tot_ete += ete * t["nombre"]
    # Cheptel observé du recensement agricole 2020 (communes du périmètre), s'il a été extrait (outils/cheptel_ra2020.py)
    ra = None
    f = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "donnees", "ra2020", f"{data.get('id', '')}_cheptel.json")
    if os.path.isfile(f):
        brut = json.load(open(f, encoding="utf-8"))
        ugb = brut["total"].get("ugb_total") or 0.0
        ete = ugb * _h(hyp, "elevage.litres_ugb_jour_ete") * JOURS_ETE * (1 + hausse) / 1000
        hiver = ugb * _h(hyp, "elevage.litres_ugb_jour_hiver") * JOURS_HIVER * (1 + hausse * 0.3) / 1000
        ra = {"ugb": ugb, "total_m3": ete + hiver, "total_ete_m3": ete, "secret": brut["communes_secret"].get("ugb_total", 0),
              "communes": brut["meta"]["communes_trouvees"], "source": brut["meta"]["source"], "methode": brut["meta"]["methode"], "echelle": brut["meta"].get("echelle", "commune"),
              "tetes": {k: brut["total"].get(k) for k in ("bovins", "vaches_laitieres", "vaches_allaitantes", "ovins", "caprins", "porcin", "volailles", "equidé")}}
    return {"ra": ra, "horizon": horizon, "rechauffement_ete_c": dt_ete, "hausse_pct": hausse * 100, "types": types,
            "total_m3": tot, "total_ete_m3": tot_ete, "part_reseau_aep": _h(hyp, "elevage.part_reseau_aep"),
            "ugb_total": sum(x["ugb"] * x["n"] for x in types)}
