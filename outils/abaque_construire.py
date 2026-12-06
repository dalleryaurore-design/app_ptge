# -*- coding: utf-8 -*-
"""
Abaque provisoire volume - rendement (format des abaques OPTIRRIG attendus de l'INRAE)
====================================================================================
L'INRAE doit livrer, pour une culture × une petite région agricole (PRA) × une stratégie d'irrigation (pluviale,
résilience, optimisée, confort) × un type de sol × un type d'année (sèche, moyenne), le couple (volume, rendement).
En attendant, ce script produit la même table à partir des saisons simulées par CropWat (``cropwat_abaque.R``).

Étapes :
1. chaque PRA reçoit les climats de ses mailles SAFRAN, pondérés par la part de chaque maille dans le périmètre ;
   pour chaque année, volume et rendement relatif sont la moyenne pondérée des climats de la PRA ;
2. types d'année, par PRA, d'après le déficit climatique d'avril à septembre (ET0 − pluie) de la série de référence :
       mediane  année moyenne : médiane des 20 années
       seche5   année sèche une fois sur cinq : moyenne des années au-delà du 80e centile du déficit
       seche10  année sèche une fois sur dix  : moyenne des années au-delà du 90e centile du déficit
   (les mêmes années servent pour les climats futurs H2 et H3) ;
3. rendement (t/ha) = rendement de référence sans stress (Ymax) × rendement relatif CropWat (FAO-33 : 1 − Ky (1 − ETa/ETc)).

    python outils/abaque_construire.py garonne_amont openmeteo

Sortie : donnees/abaques/<id>/cropwat_<id>.csv, une ligne par culture × PRA × sol × stratégie × type d'année × calendrier ×
climat ; colonnes : culture;pra;pra_lib;sol;strategie;annee_type;calendrier;climat;volume_mm;rendement;
rendement_relatif;n_annees;source. Lue par ``moteur/courbes.py``.
"""
from __future__ import annotations

import json
import os
import sys

import numpy as np
import pandas as pd

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DON = os.path.join(RACINE, "donnees")

# Culture du moteur ← culture simulée par CropWat ; Ymax = rendement irrigué sans stress (t/ha ou t MS/ha)
CULTURES = {
    "mais_grain":    ("MIS", 10.7, "Référentiel app_cout_irrigation_v3 (rendement irrigué du maïs, Agreste 2025)"),
    "mais_semence":  ("MIS", 3.6, "ESTIMATION à valider (contrats semenciers) ; réponse à l'eau du maïs grain"),
    "mais_fourrage": ("MIS", 15.0, "ESTIMATION à valider (Arvalis, maïs fourrage irrigué) ; réponse à l'eau du maïs grain"),
    "soja":          ("SOJ", 3.8, "Référentiel app_cout_irrigation_v3 (Terres Inovia 2021)"),
    "sorgho":        ("SOG", 8.0, "Référentiel app_cout_irrigation_v3 (rendement irrigué, estimation SGPE)"),
    "tournesol":     ("TRN", 3.2, "Référentiel app_cout_irrigation_v3 (Terres Inovia)"),
}
TYPES_ANNEE = {"mediane": None, "seche5": 0.80, "seche10": 0.90}


def construire(ident: str, source: str) -> dict:
    s = pd.read_csv(os.path.join(DON, "cropwat", f"{ident}_{source}_abaque_saisons.csv"), sep=";")
    mc = pd.read_csv(os.path.join(DON, "cropwat", f"{ident}_{source}_mailles_climat.csv"), sep=";")
    m = pd.read_csv(os.path.join(DON, "cropwat", f"{ident}_mailles.csv"), sep=";", dtype={"pra": str})
    m = m.merge(mc, on="id_maille")
    poids = m.groupby(["pra", "pra_lib", "id_climat"])["part_dans_perimetre"].sum().reset_index(name="w")

    x = s.merge(poids, on="id_climat")
    cles = ["pra", "pra_lib", "culture", "sol", "strategie", "calendrier", "climat", "annee"]
    x["wv"], x["wr"], x["wd"] = x.w * x.volume_mm, x.w * x.rendement_relatif, x.w * x.deficit_clim_mm
    a = x.groupby(cles)[["wv", "wr", "wd", "w"]].sum().reset_index()
    a["volume_mm"], a["rr"], a["deficit"] = a.wv / a.w, a.wr / a.w, a.wd / a.w

    # années sèches par PRA (déficit de la série de référence, identique pour toutes les cultures)
    d = a[(a.climat == "ref")].groupby(["pra", "annee"])["deficit"].first().reset_index()
    annees = {}
    for pra, g in d.groupby("pra"):
        annees[pra] = {"mediane": list(g.annee)}
        for t, q in TYPES_ANNEE.items():
            if q is not None:
                annees[pra][t] = list(g.annee[g.deficit >= g.deficit.quantile(q)])

    lignes = []
    for (pra, lib, cu, sol, st, cal, cl), g in a.groupby(cles[:-1]):
        for t, ans in annees[pra].items():
            h = g[g.annee.isin(ans)]
            if h.empty:
                continue
            v = h.volume_mm.median() if t == "mediane" else h.volume_mm.mean()
            r = h.rr.median() if t == "mediane" else h.rr.mean()
            for cible, (code, ymax, _) in CULTURES.items():
                if code == cu:
                    lignes.append({"culture": cible, "pra": pra, "pra_lib": lib, "sol": sol, "strategie": st,
                                   "annee_type": t, "calendrier": cal, "climat": cl, "volume_mm": round(v, 1),
                                   "rendement": round(ymax * r, 3), "rendement_relatif": round(r, 4),
                                   "n_annees": len(h), "source": f"CropWat ({source}), provisoire en attendant OPTIRRIG"})
    out = pd.DataFrame(lignes)
    dest = os.path.join(DON, "abaques", ident)
    os.makedirs(dest, exist_ok=True)
    f = os.path.join(dest, f"cropwat_{ident}.csv")
    out.to_csv(f, sep=";", index=False)
    meta = {"fichier": os.path.relpath(f, RACINE).replace(os.sep, "/"), "lignes": len(out), "pra": sorted(out.pra.unique().tolist()),
            "annees_seches": {p: {k: v for k, v in t.items() if k != "mediane"} for p, t in annees.items()},
            "ymax": {k: {"valeur": v[1], "source": v[2]} for k, v in CULTURES.items()},
            "source_climat": source}
    json.dump(meta, open(os.path.join(dest, f"cropwat_{ident}.meta.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1, default=int)
    return meta


def resume(ident: str) -> pd.DataFrame:
    """Tableau de contrôle : maïs grain, sol moyen, calendrier C0, climat de référence, toutes PRA."""
    t = pd.read_csv(os.path.join(DON, "abaques", ident, f"cropwat_{ident}.csv"), sep=";", dtype={"pra": str})
    t = t[(t.culture == "mais_grain") & (t.sol == "moyen") & (t.calendrier == "C0") & (t.climat == "ref")]
    return t.pivot_table(index=["pra_lib", "annee_type"], columns="strategie", values=["volume_mm", "rendement"]).round(1)


if __name__ == "__main__":
    r = construire(sys.argv[1], sys.argv[2])
    print(json.dumps({k: v for k, v in r.items() if k != "annees_seches"}, ensure_ascii=False, indent=1, default=int))
    with pd.option_context("display.width", 250, "display.max_columns", 20):
        print(resume(sys.argv[1]))
