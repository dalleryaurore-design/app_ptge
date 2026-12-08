# -*- coding: utf-8 -*-
"""Prise en compte du risque (guide INRAE 2019, p. 79) : scénarios optimiste et pessimiste, tirages de Monte-Carlo.

Les hypothèses incertaines sont celles du registre qui ont une borne basse et une borne haute (min, max), sauf les
conventions de calcul (taux d'actualisation, durées, seuils), qui ne sont pas des incertitudes mais des choix.

* Optimiste / pessimiste : chaque hypothèse est d'abord testée seule à ses deux bornes ; le scénario pessimiste réunit,
  pour chacune, la borne qui fait baisser la VAN économique du scénario, l'optimiste celle qui la fait monter. C'est un
  encadrement volontairement large (toutes les hypothèses défavorables en même temps).
* Monte-Carlo : tirages indépendants dans une loi triangulaire (min, valeur retenue, max) ; on en tire la distribution de
  la VAN économique et financière, et la probabilité qu'elles soient positives. Les corrélations entre hypothèses ne sont
  pas représentées (limite signalée).
"""
from __future__ import annotations

import random
from typing import Any, Dict, List, Optional

from . import scenario as S

CONVENTIONS = ("taux_actualisation_collectif", "taux_actualisation_prive", "duree_analyse", "duree_analyse_privee",
               "seuil_revenu_par_uta_familiale", "multiplicateur_tertiaire", "part_consommee", "reduction_reglementaire_pct",
               "valorisation_travail_familial_pct")


def incertaines(data: Dict[str, Any], valeurs: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
    out = []
    for h in data["hypotheses"]:
        v = (valeurs or {}).get(h["cle"], h.get("valeur"))
        lo, hi = h.get("min"), h.get("max")
        # redevance : barème de l'agence par catégorie tant que le projet n'a pas saisi de valeur locale (ne pas mélanger)
        if h["cle"] == "redevance_m3" and "redevance_m3" not in (valeurs or {}):
            continue
        if h["cle"] in CONVENTIONS or not all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in (v, lo, hi)):
            continue
        if hi <= lo:
            continue
        out.append({"cle": h["cle"], "libelle": h.get("libelle", h["cle"]), "valeur": float(v), "min": float(lo), "max": float(hi),
                    "unite": h.get("unite", "")})
    return out


def _van(data, valeurs, reference, scenario, ref_def):
    ctx = S.contexte(data, valeurs, reference)
    ref = S.simuler(ctx, ref_def)
    ev = S.evaluer(ctx, S.simuler(ctx, scenario), ref, scenario, ref_def)
    return ev


def encadrement(data, etat, scenario) -> Dict[str, Any]:  # environ 3 s
    """Scénarios pessimiste, moyen et optimiste pour un scénario donné."""
    val0 = dict(etat.get("valeurs") or {})
    ref_def = next((s for s in etat["scenarios"] if s["id"] == "S0"), {"id": "S0", "leviers": {}})
    base = _van(data, val0, etat.get("reference"), scenario, ref_def)
    hyp = incertaines(data, val0)
    tests = []
    for h in hyp:
        vb = _van(data, dict(val0, **{h["cle"]: h["min"]}), etat.get("reference"), scenario, ref_def)["van_eco"]
        vh = _van(data, dict(val0, **{h["cle"]: h["max"]}), etat.get("reference"), scenario, ref_def)["van_eco"]
        tests.append(dict(h, van_bas=vb, van_haut=vh, effet=abs(vh - vb)))
    tests.sort(key=lambda x: -x["effet"])
    pess = dict(val0, **{t["cle"]: (t["min"] if t["van_bas"] < t["van_haut"] else t["max"]) for t in tests if t["effet"] > 0})
    opti = dict(val0, **{t["cle"]: (t["max"] if t["van_bas"] < t["van_haut"] else t["min"]) for t in tests if t["effet"] > 0})
    ep = _van(data, pess, etat.get("reference"), scenario, ref_def)
    eo = _van(data, opti, etat.get("reference"), scenario, ref_def)
    ligne = lambda ev: {"van_eco": ev["van_eco"], "van_privee": ev["van_privee"], "tri_eco": ev["tri_eco"]}  # noqa: E731
    return {"pessimiste": ligne(ep), "moyen": ligne(base), "optimiste": ligne(eo), "tests": tests,
            "valeurs_pessimistes": {t["cle"]: pess[t["cle"]] for t in tests if t["effet"] > 0},
            "valeurs_optimistes": {t["cle"]: opti[t["cle"]] for t in tests if t["effet"] > 0}}


def monte_carlo(data, etat, scenario, n: int = 100, graine: int = 2019) -> Dict[str, Any]:  # environ 15 s pour 100 tirages
    """Distribution de la VAN économique et financière par tirages triangulaires indépendants."""
    rnd = random.Random(graine)
    val0 = dict(etat.get("valeurs") or {})
    ref_def = next((s for s in etat["scenarios"] if s["id"] == "S0"), {"id": "S0", "leviers": {}})
    hyp = incertaines(data, val0)
    eco, priv = [], []
    for _ in range(n):
        v = dict(val0)
        for h in hyp:
            mode = min(max(h["valeur"], h["min"]), h["max"])
            v[h["cle"]] = rnd.triangular(h["min"], h["max"], mode)
        ev = _van(data, v, etat.get("reference"), scenario, ref_def)
        eco.append(ev["van_eco"])
        priv.append(ev["van_privee"])

    def q(xs, p):
        xs = sorted(xs)
        k = (len(xs) - 1) * p
        i = int(k)
        return xs[i] + (xs[min(i + 1, len(xs) - 1)] - xs[i]) * (k - i)

    resume = lambda xs: {"p10": q(xs, .1), "p50": q(xs, .5), "p90": q(xs, .9), "moyenne": sum(xs) / len(xs),  # noqa: E731
                         "prob_positive": sum(1 for x in xs if x > 0) / len(xs), "valeurs": xs}
    return {"n": n, "hypotheses": [h["cle"] for h in hyp], "van_eco": resume(eco), "van_privee": resume(priv)}
