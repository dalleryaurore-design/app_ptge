# -*- coding: utf-8 -*-
"""
Résultats de référence d'un territoire (contrôle et comparaison)
===============================================================
Simule la situation actuelle (horizon 2025, sans contrainte de restriction de volume au-delà de l'existant) et la
référence S0 à l'horizon 2050, puis écrit ``donnees/resultats/<id>_reference.json`` : par type et par année type,
assolement, volumes, rendements, marge brute, EBE, revenu, compte de l'irrigation (méthode v3).

    python outils/resultats_territoire.py [garonne_amont]
"""
from __future__ import annotations

import json
import os
import sys

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RACINE)

from moteur import financier, scenario as S  # noqa: E402


def resultats(tid: str = "garonne_amont"):
    data = S.charger_donnees(tid)
    ctx = S.contexte(data)
    fiches = {t["id"]: t for t in data["types"]}
    out = {}
    for nom, horizon in (("actuel", "2025"), ("S0_2050", "2050")):
        r = S.simuler(ctx, {"id": "S0", "leviers": {}}, horizon=horizon)
        bloc = {"esp": r["esp"], "annees": {}}
        for an, a in r["annees"].items():
            bloc["annees"][an] = {
                "hydro": a["hydro"],
                "types": {k: {"n": t["n"], "revenu": t["revenu"], "ebe": t["ebe"], "marge_brute": t["marge_brute"],
                              "volume_preleve": t["volume_preleve"], "volume_alloue": t["volume_alloue"],
                              "besoin_v95": t["besoin_v95"], "valeur_marginale": t["valeur_marginale"],
                              "lignes": [{x: l[x] for x in ("culture", "ha", "irrigue", "apport_mm", "rendement", "y0", "ymax",
                                                            "marge_brute", "source_courbe")} for l in t["lignes"]],
                              "compte": financier.compte_type(t, fiches[k])} for k, t in a["types"].items()}}
        out[nom] = bloc
    dest = os.path.join(RACINE, "donnees", "resultats")
    os.makedirs(dest, exist_ok=True)
    json.dump(out, open(os.path.join(dest, f"{tid}_reference.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1,
              default=float)
    return out


if __name__ == "__main__":
    o = resultats(sys.argv[1] if len(sys.argv) > 1 else "garonne_amont")
    for nom, b in o.items():
        print("=====", nom, {k: round(v / 1e6, 2) if abs(v) > 1e4 else round(v, 1) for k, v in b["esp"].items()})
        for an in ("mediane", "seche10"):
            a = b["annees"][an]
            h = a["hydro"]
            print(" ", an, "dispo", round(h["disponible"] / 1e6, 2), "prélevé", round(h["preleve_agri"] / 1e6, 2), "besoin", round(h["besoin_v95"] / 1e6, 2))
            for k, t in a["types"].items():
                c = t["compte"]
                print("   ", k, t["n"], "rev", round(t["revenu"]), "ebe", round(t["ebe"]), "vol", round(t["volume_preleve"]),
                      "alloue", round(t["volume_alloue"] or 0), "Vm", round(t["valeur_marginale"] or 0, 3),
                      [(l["culture"], round(l["apport_mm"]), round(l["rendement"], 2), l["source_courbe"][:24]) for l in t["lignes"] if l["irrigue"]],
                      "compte", None if not c else (round(c["total"]), round(c["par_m3"], 3), round(c["gain"]), round(c["bilan"])))
