# -*- coding: utf-8 -*-
"""
Extrait du référentiel d'app_cout_irrigation_v3 les paramètres de coût de l'irrigation
=====================================================================================
Source : ``app_cout_irrigation_v3/referentiel/referentiel_irrigation.xlsx`` (feuilles Equipement, Acces_ressource,
Ressources, Cultures, References). Le classeur reste la source unique ; ce script en copie les valeurs utiles à
app_ptge, avec la référence bibliographique de chacune, dans ``donnees/referentiels/irrigation_v3.json``.

    python outils/extraire_referentiel_v3.py [chemin_du_classeur]
"""
from __future__ import annotations

import json
import os
import sys

import openpyxl

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V3 = os.path.join(os.path.dirname(RACINE), "app_cout_irrigation_v3", "referentiel", "referentiel_irrigation.xlsx")
DEST = os.path.join(RACINE, "donnees", "referentiels", "irrigation_v3.json")
CULTURES = {"Maïs": "mais_grain", "Soja": "soja", "Sorgho": "sorgho", "Tournesol": "tournesol", "Blé tendre": "ble"}


def lire(f: str) -> dict:
    wb = openpyxl.load_workbook(f, read_only=True, data_only=True)

    def feuille(nom):
        rows = list(wb[nom].iter_rows(values_only=True))
        h = [str(x or "") for x in rows[0]]
        col = {k: next(i for i, x in enumerate(h) if x.startswith(k)) for k in ("Objet", "Code", "Libell", "Valeur", "Unit", "Réf", "Précision")}
        out = {}
        for r in rows[1:]:
            if not r[col["Objet"]] or r[col["Valeur"]] is None:
                continue
            out.setdefault(str(r[col["Objet"]]), {})[str(r[col["Code"]])] = {
                "valeur": r[col["Valeur"]], "unite": r[col["Unit"]], "libelle": r[col["Libell"]], "ref": r[col["Réf"]],
                "precision": r[col["Précision"]]}
        return out

    eq, acc, res, cu = feuille("Equipement"), feuille("Acces_ressource"), feuille("Ressources"), feuille("Cultures")
    refs = {}
    for r in wb["References"].iter_rows(values_only=True):
        if r[0] and r[2]:
            refs[str(r[0])] = {"court": r[1], "complet": r[2], "url": r[3] if len(r) > 3 else None}
    d = {"meta": {"source": "app_cout_irrigation_v3, referentiel/referentiel_irrigation.xlsx",
                  "extrait_par": "outils/extraire_referentiel_v3.py"},
         "equipement": eq, "acces": acc,
         "redevance": res.get("Adour-Garonne", {}), "energie": res.get("Énergie", {}),
         "cultures": {CULTURES[k]: v for k, v in cu.items() if k in CULTURES}}
    utiles = {p["ref"] for bloc in (eq, acc, {"r": res.get("Adour-Garonne", {})}, {"e": res.get("Énergie", {})}) for o in bloc.values()
              for p in o.values() if p.get("ref")}
    utiles |= {p["ref"] for o in d["cultures"].values() for p in o.values() if p.get("ref")}
    d["references"] = {k: v for k, v in refs.items() if k in utiles}
    return d


if __name__ == "__main__":
    d = lire(sys.argv[1] if len(sys.argv) > 1 else V3)
    os.makedirs(os.path.dirname(DEST), exist_ok=True)
    json.dump(d, open(DEST, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
    print(DEST, {k: len(v) for k, v in d.items()})
