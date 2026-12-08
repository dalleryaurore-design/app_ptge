# -*- coding: utf-8 -*-
"""
Bilan hydrique de l'irrigation par culture × sol × climat (remplace le taux forfaitaire de 85 % d'eau consommée)
================================================================================================================
Pour chaque maille SAFRAN, campagne, culture, sol et climat, CropWat a simulé la même saison en sec (stratégie
pluviale) et irriguée (stratégie optimisée, sans restriction). L'évapotranspiration réelle supplémentaire due à
l'irrigation est la différence des deux ETR ; rapportée au volume apporté à la parcelle, elle donne la **part de l'eau
apportée réellement évapotranspirée par la culture** :

    part_et = Σ (ETR irriguée − ETR pluviale) / Σ volume apporté        (mailles × campagnes 2003-2022)

Le reste de l'eau apportée n'est pas « consommé » : il rejoint le sol en profondeur, la nappe ou le ruissellement
(drainage accru après les pluies sur un sol maintenu humide). C'est un bilan à la parcelle : où et quand cette eau
revient au milieu est traité à part (moteur : retours en période d'étiage selon le contexte hydrologique du type).

Limites : règle d'irrigation de CropWat (déclenchement à la RFU, dose jusqu'à la capacité au champ) qui maximise le
drainage ; sol plein au 1er mars ; climat ERA5. À remplacer par le bilan d'OPTIRRIG quand ses sorties seront fournies.

    python outils/bilan_eau_construire.py garonne_amont openmeteo
→ donnees/abaques/<id>/bilan_eau.json (lu par moteur/courbes.lire_abaques)
"""
from __future__ import annotations

import csv
import json
import os
import sys
from collections import defaultdict

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DON = os.path.join(RACINE, "donnees")
# culture du moteur ← culture simulée par CropWat (même correspondance que outils/abaque_construire.py)
CULTURES = {"mais_grain": "MIS", "mais_semence": "MIS", "mais_fourrage": "MIS", "soja": "SOJ", "sorgho": "SOG",
            "tournesol": "TRN"}


def construire(ident: str, source: str, strategie: str = "optimisee") -> dict:
    f = os.path.join(DON, "cropwat", f"{ident}_{source}_abaque_saisons.csv")
    sec, irr = {}, []
    with open(f, encoding="utf-8") as h:
        for x in csv.DictReader(h, delimiter=";"):
            if x["calendrier"] != "C0":
                continue
            k = (x["id_climat"], x["culture"], x["sol"], x["climat"], x["annee"])
            if x["strategie"] == "pluvial":
                sec[k] = float(x["etr_mm"])
            elif x["strategie"] == strategie:
                irr.append((k, float(x["volume_mm"]), float(x["etr_mm"])))
    acc = defaultdict(lambda: [0.0, 0.0, 0])
    for k, v, e in irr:
        if k in sec and v > 0:
            a = acc[(k[1], k[2], k[3])]
            a[0] += e - sec[k]
            a[1] += v
            a[2] += 1
    part = {}
    for cu, code in CULTURES.items():
        for (c, sol, cl), (det, vol, n) in acc.items():
            if c == code and vol > 0:
                part.setdefault(cu, {}).setdefault(sol, {})[cl] = {"part_et": round(det / vol, 3), "n": n}
    return {"_lisez_moi": __doc__.strip().split("\n\n")[1],
            "source": f"CropWat ({source}), stratégie {strategie}, calendrier sans restriction, campagnes 2003-2022",
            "strategie": strategie, "part_et": part}


if __name__ == "__main__":
    ident = sys.argv[1] if len(sys.argv) > 1 else "garonne_amont"
    src = sys.argv[2] if len(sys.argv) > 2 else "openmeteo"
    out = construire(ident, src)
    dest = os.path.join(DON, "abaques", ident, "bilan_eau.json")
    with open(dest, "w", encoding="utf-8") as h:
        json.dump(out, h, ensure_ascii=False, indent=1)
    for cu, d in out["part_et"].items():
        print(cu, {sol: {cl: x["part_et"] for cl, x in v.items()} for sol, v in d.items()})
