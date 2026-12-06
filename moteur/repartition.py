# -*- coding: utf-8 -*-
"""
Règles de répartition d'un volume total entre exploitations types
=================================================================
Hypothèses de travail à comparer, pas des recommandations ni des règles de droit.

Toutes les règles reçoivent le même volume total V (m³) et la même description des types :
    n  nombre d'exploitations          D  besoin théorique (V95) par exploitation, m³ prélevés
    H  volume autorisé historique      C  volume consommé historique
    S  surface irriguée                sol, tranches (pour la valeur marginale)

Une exploitation ne reçoit jamais plus que son besoin D : le surplus est redistribué entre les autres
selon la même règle (remplissage par niveaux). Les règles combinables (plancher garanti, réallocation
en cours de campagne) s'ajoutent à une règle de base.
"""
from __future__ import annotations

from typing import Any, Callable, Dict, List

COEF_SOL = {"superficiel": 1.25, "moyen": 1.0, "profond": 0.85}
REGLES_BASE = ["historique", "surfaces", "besoins", "uniforme", "sols", "valeur"]


def _remplir(V: float, types: List[Dict[str, Any]], poids: Dict[str, float], plafond: Dict[str, float]) -> Dict[str, float]:
    """Répartit V au prorata de poids × n, sans dépasser le plafond par exploitation ; redistribue le surplus."""
    alloc = {t["id"]: 0.0 for t in types}
    actifs = [t for t in types if poids.get(t["id"], 0) > 0 and plafond.get(t["id"], 0) > 0]
    reste = max(V, 0.0)
    for _ in range(20):
        if reste <= 1e-6 or not actifs:
            break
        somme = sum(poids[t["id"]] * t["n"] for t in actifs)
        if somme <= 0:
            break
        sature = []
        distribue = 0.0
        for t in actifs:
            part = reste * poids[t["id"]] / somme  # par exploitation
            libre = plafond[t["id"]] - alloc[t["id"]]
            if part >= libre - 1e-9:
                alloc[t["id"]] += libre
                distribue += libre * t["n"]
                sature.append(t)
            else:
                alloc[t["id"]] += part
                distribue += part * t["n"]
        reste -= distribue
        if not sature:
            break
        actifs = [t for t in actifs if t not in sature]
    return alloc


def _valeur(V: float, types: List[Dict[str, Any]], plafond: Dict[str, float]) -> Dict[str, float]:
    """Chaque m³ va à la tranche qui rapporte le plus, tous types confondus."""
    tr = []
    for t in types:
        for x in t["tranches"]:
            if x["net_m3"] > 0:
                tr.append((x["net_m3"], t, x["vol"]))
    tr.sort(key=lambda z: -z[0])
    alloc = {t["id"]: 0.0 for t in types}
    reste = max(V, 0.0)
    for _, t, vol in tr:
        if reste <= 1e-6:
            break
        libre = plafond[t["id"]] - alloc[t["id"]]
        if libre <= 0:
            continue
        v = min(vol, libre, reste / t["n"])
        alloc[t["id"]] += v
        reste -= v * t["n"]
    return alloc


def poids_regle(regle: str, types: List[Dict[str, Any]]) -> Dict[str, float]:
    if regle == "historique":
        return {t["id"]: t["C"] for t in types}
    if regle == "surfaces":
        return {t["id"]: t["S"] for t in types}
    if regle == "besoins":
        return {t["id"]: t["D"] for t in types}
    if regle == "uniforme":
        return {t["id"]: t["H"] for t in types}
    if regle == "sols":
        return {t["id"]: t["D"] * COEF_SOL.get(t["sol"], 1.0) for t in types}
    raise ValueError(regle)


def repartir(V: float, types: List[Dict[str, Any]], base: str = "uniforme", plancher: float = 0.0) -> Dict[str, float]:
    """Volume attribué par exploitation, pour chaque type."""
    types = [t for t in types if t["D"] > 0]
    plafond = {t["id"]: t["D"] for t in types}
    socle = {t["id"]: 0.0 for t in types}
    if plancher > 0:
        tot = sum(plancher * t["D"] * t["n"] for t in types)
        f = min(1.0, V / tot) if tot > 0 else 0.0
        socle = {t["id"]: plancher * t["D"] * f for t in types}
        V = V - sum(socle[t["id"]] * t["n"] for t in types)
        plafond = {t["id"]: t["D"] - socle[t["id"]] for t in types}
    if base == "valeur":
        if plancher > 0:
            # les tranches déjà couvertes par le socle ne sont plus à attribuer : on raisonne sur le reste du besoin
            extra = _valeur_apres_socle(V, types, socle)
        else:
            extra = _valeur(V, types, plafond)
    else:
        extra = _remplir(V, types, poids_regle(base, types), plafond)
    return {tid: socle.get(tid, 0.0) + extra.get(tid, 0.0) for tid in plafond}


def _valeur_apres_socle(V: float, types: List[Dict[str, Any]], socle: Dict[str, float]) -> Dict[str, float]:
    tr = []
    for t in types:
        cumul = 0.0
        for x in sorted(t["tranches"], key=lambda z: -z["net_m3"]):
            if x["net_m3"] <= 0:
                break
            debut, cumul = cumul, cumul + x["vol"]
            couvert = max(0.0, min(cumul, socle[t["id"]]) - debut)
            if x["vol"] - couvert > 1e-9:
                tr.append((x["net_m3"], t, x["vol"] - couvert))
    tr.sort(key=lambda z: -z[0])
    alloc = {t["id"]: 0.0 for t in types}
    reste = max(V, 0.0)
    for _, t, vol in tr:
        if reste <= 1e-6:
            break
        v = min(vol, reste / t["n"], t["D"] - socle[t["id"]] - alloc[t["id"]])
        if v > 0:
            alloc[t["id"]] += v
            reste -= v * t["n"]
    return alloc


def reallouer(types: List[Dict[str, Any]], alloc: Dict[str, float], utilise: Dict[str, float],
              optimum: Dict[str, float]) -> Dict[str, float]:
    """Réallocation simplifiée en cours de campagne : les volumes attribués non utilisés sont redistribués
    aux types dont l'optimum économique n'est pas atteint, au prorata du volume manquant."""
    pool = sum(max(alloc[t["id"]] - utilise[t["id"]], 0.0) * t["n"] for t in types if t["id"] in alloc)
    nouv = {tid: min(alloc[tid], utilise[tid]) for tid in alloc}
    manque = {t["id"]: max(optimum[t["id"]] - utilise[t["id"]], 0.0) for t in types if t["id"] in alloc}
    plafond = {tid: nouv[tid] + manque[tid] for tid in nouv}
    poids = {tid: 1.0 if manque[tid] > 1e-6 else 0.0 for tid in manque}
    # au prorata du manque : poids = manque, plafond = manque
    extra = _remplir(pool, [t for t in types if t["id"] in alloc],
                     {tid: manque[tid] for tid in manque if poids[tid] > 0},
                     {tid: manque[tid] for tid in manque})
    return {tid: nouv[tid] + extra.get(tid, 0.0) for tid in nouv}


def indicateurs_equite(pertes_pct: Dict[str, float], poids: Dict[str, float]) -> Dict[str, float]:
    """Dispersion des pertes de revenu (en % du produit brut, base stable), pondérée par le nombre d'exploitations."""
    tot = sum(poids.values()) or 1.0
    moy = sum(pertes_pct[k] * poids[k] for k in pertes_pct) / tot
    var = sum(poids[k] * (pertes_pct[k] - moy) ** 2 for k in pertes_pct) / tot
    return {"perte_moyenne_pct": moy, "ecart_type_pct": var ** 0.5,
            "perte_max_pct": max(pertes_pct.values()) if pertes_pct else 0.0}
