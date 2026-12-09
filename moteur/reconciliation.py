# -*- coding: utf-8 -*-
"""
Réconciliation du besoin simulé et des prélèvements déclarés (guide INRAE p. 62)
===============================================================================
Le guide demande de confronter les besoins actuels calculés aux volumes déclarés (BNPE, OUGC) et de retenir des
hypothèses basse, moyenne et haute de prélèvement. Par sous-bassin :

* déclaré : prélèvements d'irrigation de la BNPE (Hub'Eau, par ouvrage, rattachés aux zones hydrographiques), chaque
  année disponible ; hypothèse basse = minimum, moyenne = médiane, haute = maximum ; année sèche = celle de plus fort
  prélèvement parmi les années disponibles ;
* simulé : prélèvement de la situation actuelle (année médiane et année sèche 1 sur 5) et besoin des cultures à
  l'optimum économique, année sèche 1 sur 5.

Lecture : un simulé très supérieur au déclaré signale un besoin surestimé (abaque, assolement, surfaces) ou des volumes
non déclarés ; très inférieur, des surfaces irriguées sous-estimées ou des usages non agricoles comptés en irrigation.
"""
from __future__ import annotations

import json
import os
import statistics
from typing import Any, Dict, Optional

DONNEES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "donnees")
TOLERANCE = 0.25   # écart relatif au déclaré médian au-delà duquel la ligne est signalée


def _lire(data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    f = os.path.join(DONNEES, "prelevements", f"{data.get('id')}_bnpe_hubeau.json")
    if not os.path.exists(f):
        return None
    with open(f, encoding="utf-8") as h:
        return json.load(h)


def _stats(serie: Dict[str, float]) -> Dict[str, Any]:
    v = [x for x in serie.values() if x is not None]
    if not v:
        return {}
    an_sec = max(serie, key=lambda k: serie[k] or 0)
    return {"basse": min(v), "moyenne": statistics.median(v), "haute": max(v), "annee_max": an_sec, "n": len(v),
            "periode": f"{min(serie)}-{max(serie)}"}


def tableau(data: Dict[str, Any], calc: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    b = _lire(data)
    if not b:
        return None
    sbs = data["territoire"].get("sous_bassins", [])
    act = calc["actuel"]["annees"]
    med, sec = act["mediane"], act.get("seche5") or act["mediane"]
    sec10 = act.get("seche10") or sec
    lignes = []
    for s in sbs:
        serie: Dict[str, float] = {}
        for code in s.get("codes", []):
            for an, v in (b["sous_bassins"].get(code) or {}).items():
                serie[an] = serie.get(an, 0.0) + (v or 0.0)
        st = _stats(serie)
        besoin = sum(t["besoin_v95"] * t["n"] * (t.get("sous_bassins") or {}).get(s["id"], 0.0) for t in sec["types"].values())
        l = {"id": s["id"], "nom": s["nom"], "declare": st, "serie": serie,
             "simule_median": med["sous_bassins"][s["id"]]["preleve"], "simule_sec": sec["sous_bassins"][s["id"]]["preleve"],
             "simule_sec10": sec10["sous_bassins"][s["id"]]["preleve"], "besoin_sec": besoin}
        m = st.get("moyenne")
        l["ecart"] = (l["simule_median"] - m) / m if m else None
        l["alerte"] = l["ecart"] is not None and abs(l["ecart"]) > TOLERANCE and m > 0.5e6   # pas d'alerte sur de très petits volumes
        lignes.append(l)
    tot_serie: Dict[str, float] = {}
    for l in lignes:
        for an, v in l["serie"].items():
            tot_serie[an] = tot_serie.get(an, 0.0) + v
    tot = {"declare": _stats(tot_serie), "simule_median": sum(l["simule_median"] for l in lignes),
           "simule_sec": sum(l["simule_sec"] for l in lignes), "simule_sec10": sum(l["simule_sec10"] for l in lignes),
           "besoin_sec": sum(l["besoin_sec"] for l in lignes)}
    m = tot["declare"].get("moyenne")
    tot["ecart"] = (tot["simule_median"] - m) / m if m else None
    return {"lignes": lignes, "total": tot, "source": (b.get("meta") or {}).get("source", "BNPE (Hub'Eau)"),
            "annees": sorted(tot_serie)}
