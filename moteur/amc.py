# -*- coding: utf-8 -*-
"""
Analyse multicritère et distributive
====================================
Les critères restent séparés : l'outil ne calcule pas de score global unique. Il donne, pour chaque
collège, le classement issu de ses propres poids, et l'ensemble des scénarios non dominés (qu'on ne
peut améliorer sur un critère sans en dégrader un autre).
"""
from __future__ import annotations

from typing import Any, Dict, List

CRITERES = [
    # id, libellé, sens (+1 : plus c'est haut, mieux c'est), unité, mise en forme
    ("revenu", "Revenu agricole (écart annuel moyen)", 1, "M€/an"),
    ("emplois", "Emplois agricoles et des filières", 1, "emplois"),
    ("va", "Valeur ajoutée agriculture + filières", 1, "M€/an"),
    ("prelevements", "Prélèvements dans le milieu à l'étiage (année sèche 1/5)", -1, "Mm³"),
    ("consommation", "Consommation nette de l'agriculture", -1, "Mm³/an"),
    ("cout_public", "Coût public actualisé", -1, "M€"),
    ("sous_seuil", "Exploitations sous le seuil de revenu (revenu moyen pluriannuel)", -1, "exploitations"),
    ("equite", "Dispersion entre types des écarts de revenu par rapport à aujourd'hui", -1, "points de %"),
    ("resilience", "Revenu agricole en année sèche 1/10", 1, "M€"),
]


def valeurs(res: Dict[str, Any], ev: Dict[str, Any]) -> Dict[str, float]:
    s5, s10 = res["annees"]["seche5"], res["annees"]["seche10"]
    return {
        "revenu": ev["delta"]["revenu"] / 1e6 if ev else 0.0,
        "emplois": res["esp"]["emplois_agri"] + res["esp"]["emplois_filieres"],
        "va": (res["esp"]["va"] + res["esp"]["va_filieres"]) / 1e6,
        "prelevements": s5["hydro"]["preleve_milieu_total"] / 1e6,
        "consommation": res["esp"]["consomme_agri"] / 1e6,
        "cout_public": (ev["cout_public"] / 1e6) if ev else 0.0,
        "sous_seuil": res["esp"]["nb_sous_seuil"],
        "equite": res.get("equite_vs_actuel", ev["equite"]["ecart_type_pct"] if ev else 0.0),
        "resilience": s10["tot"]["revenu"] / 1e6,
    }


def normaliser(tab: Dict[str, Dict[str, float]]) -> Dict[str, Dict[str, float]]:
    """Score de 0 (le moins bon des scénarios comparés) à 1 (le meilleur), par critère."""
    out = {sid: {} for sid in tab}
    for cid, _, sens, _ in CRITERES:
        xs = [tab[s][cid] for s in tab]
        lo, hi = min(xs), max(xs)
        for s in tab:
            if hi - lo < 1e-9:
                out[s][cid] = 0.5
            else:
                v = (tab[s][cid] - lo) / (hi - lo)
                out[s][cid] = v if sens > 0 else 1 - v
    return out


def classements(scores: Dict[str, Dict[str, float]], colleges: List[Dict[str, Any]]) -> Dict[str, Any]:
    res = {}
    for c in colleges:
        p = c["poids"]
        tot = sum(p.values()) or 1.0
        note = {s: sum(p.get(cid, 0) * scores[s][cid] for cid, *_ in CRITERES) / tot for s in scores}
        ordre = sorted(note, key=lambda s: -note[s])
        res[c["id"]] = {"libelle": c["libelle"], "notes": note, "ordre": ordre}
    return res


def non_domines(tab: Dict[str, Dict[str, float]]) -> List[str]:
    """Scénarios de Pareto : aucun autre n'est au moins aussi bon partout et meilleur sur un critère."""
    def mieux_ou_egal(a, b, cid, sens):
        return (tab[a][cid] - tab[b][cid]) * sens >= -1e-9

    def strictement(a, b, cid, sens):
        return (tab[a][cid] - tab[b][cid]) * sens > 1e-9

    out = []
    for s in tab:
        domine = False
        for o in tab:
            if o == s:
                continue
            if all(mieux_ou_egal(o, s, cid, sens) for cid, _, sens, _ in CRITERES) and \
                    any(strictement(o, s, cid, sens) for cid, _, sens, _ in CRITERES):
                domine = True
                break
        if not domine:
            out.append(s)
    return out


def robustesse(scores: Dict[str, Dict[str, float]], colleges: List[Dict[str, Any]]) -> Dict[str, int]:
    """Nombre de collèges pour lesquels chaque scénario arrive premier."""
    cl = classements(scores, colleges)
    out = {s: 0 for s in scores}
    for c in cl.values():
        out[c["ordre"][0]] += 1
    return out
