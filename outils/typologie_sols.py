# -*- coding: utf-8 -*-
"""
Croisement de la typologie avec les sols (décision du 09/12/2026, guide INRAE 2019, p. 51-56)
============================================================================================
Le guide demande de croiser la typologie socio-économique avec une typologie pédoclimatique. Chaque type irrigant
(T1 à T4) est ici réparti entre les trois classes de réserve utile des abaques (superficiel < 75 mm, moyen 75-125 mm,
profond > 125 mm) :

* surface irriguée de chaque commune affectée aux types selon les règles de ``construire_typologie.affecter`` ;
* dans chaque commune, répartie entre classes de sol au prorata de la surface des mailles SAFRAN de chaque classe
  (réserve utile BDGSF, INRAE : ``donnees/cropwat/<id>_mailles.csv``) ;
* part de chaque classe = part de la surface irriguée du type.

Hypothèse : à l'intérieur d'une commune, l'irrigation se répartit entre sols comme la surface (les sols profonds de
vallée sont sans doute plus irrigués : la part « profond » est donc plutôt sous-estimée). À affiner avec le RPG
parcellaire croisé avec la carte des sols.

Écrit ``types[*].sols`` dans ``donnees/territoire_<id>.json`` ; le moteur découpe alors chaque type en sous-types
(``scenario.croiser_sols``).

    python outils/typologie_sols.py garonne_amont
"""
from __future__ import annotations

import json
import os
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import construire_typologie as CT  # noqa: E402


def parts_sols(ident: str) -> dict:
    com, pra, otex, rpg, ra, ru, bnpe, typo, rica = CT.charger(ident)
    rg = CT.regles(ident)
    ty = typo["types"]
    cible_t4 = ty["mais_fourrages"]["sau_irriguee_ha"] / sum(ty[k]["sau_irriguee_ha"] for k in ("mais", "mais_soja", "mais_autres_gc", "mais_fourrages"))
    T, *_ = CT.affecter(com, pra, otex, rpg, ra, ru, 1.0, rg)
    irr_tot = sum(T[k]["irr"] for k in T)
    part_t4 = min(cible_t4 * irr_tot / T["T4"]["irr"], 1.0) if T["T4"]["irr"] else 0.0
    mailles = {r["id_maille"]: CT.classe_sol(float(r["ru_mm"])) for r in CT.lire_csv(os.path.join(CT.DON, "cropwat", f"{ident}_mailles.csv"))}
    classes = defaultdict(Counter)
    for r in CT.lire_csv(os.path.join(CT.DON, "cropwat", f"{ident}_mailles_communes.csv")):
        if r["id_maille"] in mailles:
            classes[r["code"]][mailles[r["id_maille"]]] += float(r["surf_ha"])
    out = defaultdict(Counter)
    for c in com:
        Tc, *_ = CT.affecter({c: com[c]}, pra, otex, rpg, ra, ru, part_t4, rg)
        cl = classes.get(c)
        if not cl:
            continue
        s = sum(cl.values())
        for t, a in Tc.items():
            for k, v in cl.items():
                out[t][k] += a["irr"] * v / s
    return {t: {k: round(v / sum(x.values()), 3) for k, v in sorted(x.items())} for t, x in out.items() if sum(x.values()) > 0}


def main(ident="garonne_amont"):
    p = parts_sols(ident)
    f = os.path.join(CT.DON, f"territoire_{ident}.json")
    raw = open(f, encoding="utf-8").read()
    d = json.loads(raw)
    for t in d["types"]:
        if t["id"] in p:
            t["sols"] = p[t["id"]]
            t["sols_source"] = ("Surface irriguée du type répartie selon la réserve utile des mailles SAFRAN de chaque commune "
                                "(BDGSF, INRAE) ; outils/typologie_sols.py, 09/12/2026. Estimation à affiner avec le RPG et la carte des sols.")
    d["territoire"]["croisement_sols"] = True
    open(f, "w", encoding="utf-8").write(json.dumps(d, ensure_ascii=False, indent=1) + ("\n" if raw.endswith("\n") else ""))
    print(json.dumps(p, ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "garonne_amont")
