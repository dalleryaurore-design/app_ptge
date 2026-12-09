# -*- coding: utf-8 -*-
"""Cheptel du recensement agricole 2020 par commune du périmètre (décision du 09/12/2026).

Source : DRAAF Occitanie, « Données RA 2020 par commune, cheptels, secrétisées » (Agreste), copie dans
``6-Adaptation/03. Elevage/draaf_donnees_ra20_r76_commune_cheptel_secretise_vd.xlsx``. Couvre l'Occitanie seulement :
Garonne Amont oui, l'Isle (Nouvelle-Aquitaine) non.

Sortie : ``donnees/ra2020/<territoire>_cheptel.json`` : UGB (coefficient alimentation totale) et têtes par espèce, par commune,
pondérées par la part de la commune dans le bassin ; nombre de communes sous secret statistique.

    python outils/cheptel_ra2020.py garonne_amont
"""
import csv
import json
import os
import sys

import openpyxl

ICI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ICI, "..", "..", "03. Elevage", "draaf_donnees_ra20_r76_commune_cheptel_secretise_vd.xlsx")
# feuille : (code RA, libellé) ; la colonne « Nb têtes » (ou UGB) suit la colonne « En ayant »
VARIABLES = {"UGB": [("UGBTA.TOT", "ugb_total"), ("UGBAG.BOV", "ugb_bovins_herbivores")],
             "Bovin": [("CHEPTQ_110000", "bovins"), ("CHEPTQ_111100", "vaches_laitieres"), ("CHEPTQ_111200", "vaches_allaitantes")],
             "Ovin": [("CHEPTQ_410000", "ovins")], "Caprin": [("CHEPTQ_310000", "caprins")],
             "Porcin": [], "Volailles": [], "Equidé": []}


def nombre(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def lire(ws, codes):
    lignes = list(ws.iter_rows(values_only=True))
    entete = lignes[0]
    cols = {}
    for code, nom in codes:
        if code in entete:
            cols[nom] = entete.index(code) + 1
    if not codes:   # feuille sans code choisi : première variable = total de l'espèce
        cols[ws.title.lower()] = 3
    out = {}
    for r in lignes[3:]:
        if not r[0]:
            continue
        out[str(r[0]).zfill(5)] = {nom: nombre(r[c]) for nom, c in cols.items()}
    return out


def main(ident):
    per = os.path.join(ICI, "donnees", "perimetres", f"{ident}_communes.csv")
    communes = {r["code"]: r for r in csv.DictReader(open(per, encoding="utf-8"), delimiter=";")}
    wb = openpyxl.load_workbook(SRC, read_only=True)
    par = {}
    for feuille, codes in VARIABLES.items():
        nom_f = next(n for n in wb.sheetnames if n.lower().startswith(feuille.lower()[:5]))
        for code, vals in lire(wb[nom_f], codes).items():
            if code in communes:
                par.setdefault(code, {}).update(vals)
    tot, secret, sb = {}, {}, {}
    for code, vals in par.items():
        part = float(communes[code]["part_strict"] or 0)
        for k, v in vals.items():
            if v is None:
                secret[k] = secret.get(k, 0) + 1
            else:
                tot[k] = tot.get(k, 0) + v * part
                if k == "ugb_total":
                    s = communes[code]["sous_bassin"]
                    sb[s] = sb.get(s, 0) + v * part
    res = {"meta": {"source": "Agreste, recensement agricole 2020, données communales de cheptel secrétisées (DRAAF Occitanie)",
                    "methode": "Somme des communes du périmètre, chacune pondérée par sa part de surface dans le bassin (part_strict). "
                               "Les communes sous secret statistique (S) ne sont pas comptées : total sous-estimé.",
                    "communes_perimetre": len(communes), "communes_trouvees": len(par)},
           "total": tot, "communes_secret": secret, "ugb_par_sous_bassin": sb, "communes": par}
    f = os.path.join(ICI, "donnees", "ra2020", f"{ident}_cheptel.json")
    json.dump(res, open(f, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f, {k: round(v) for k, v in tot.items()}, secret)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "garonne_amont")
