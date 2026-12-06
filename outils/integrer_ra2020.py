# -*- coding: utf-8 -*-
"""
Part irriguée par commune (recensement agricole 2020) sur le périmètre d'un PTGE
================================================================================
Source : indicateur Agreste « part de la superficie irriguée dans la SAU en 2020 » (partirrig20),
publié en fichier ouvert sur data.gouv.fr par TACCT (ADEME), Licence Ouverte 2.0.
Récupéré par l'API publique de data.gouv.fr (dernière version du fichier).

Ce que contient la source, et ce qu'on en tire :
* une **part** (%), pas une surface ; elle est rapportée au **siège** des exploitations
  (une exploitation compte dans la commune de son siège, pas dans celle de ses parcelles) ;
* environ 28 % des communes de France sont sous **secret statistique** (valeur absente ≠ 0).

Estimation des hectares irrigués (à remplacer par les données SRISE / DRAAF dès qu'elles arrivent) :
1. commune connue : part RA 2020 × surface déclarée à la PAC localisée dans la commune (RPG) ;
2. commune sous secret : surfaces de maïs-soja-sorgho de la commune (RPG) × ratio
   « irrigué estimé / maïs-soja-sorgho » observé sur les communes connues du même sous-bassin
   (ratio du périmètre si le sous-bassin n'a pas assez de communes connues).
Chaque valeur porte sa méthode : l'écran et le rapport distinguent l'observé de l'imputé.

    python outils/integrer_ra2020.py garonne_amont 2024      (2024 = année du RPG utilisé)
"""
from __future__ import annotations

import io
import json
import os
import ssl
import sys
import urllib.request

import certifi
import pandas as pd

SSL = ssl.create_default_context(cafile=certifi.where())

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PERIMETRES = os.path.join(RACINE, "donnees", "perimetres")
RPG = os.path.join(RACINE, "donnees", "rpg")
SORTIE = os.path.join(RACINE, "donnees", "ra2020")
JEU = "part-de-la-superficie-irriguee-dans-la-superficie-agricole-utilisee-sau-en-2020"
API = "https://www.data.gouv.fr/api/1/datasets/" + JEU + "/"
UA = {"User-Agent": "app-ptge/0.1 (part irriguee RA2020)"}
MIN_ETE_HA = 200          # surface de maïs-soja-sorgho connue minimale pour utiliser le ratio du sous-bassin


def _get(url: str) -> bytes:
    # magasin de certificats certifi : celui de Python sur ce poste contient une racine expirée
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=300, context=SSL) as r:
        return r.read()


def telecharger() -> tuple[pd.DataFrame, dict]:
    meta = json.loads(_get(API))
    res = meta["resources"][0]
    df = pd.read_csv(io.BytesIO(_get(res["url"])), sep=";", dtype={"code_geographique": str})
    df["code"] = df["code_geographique"].str.zfill(5)
    src = {"jeu": meta["title"], "producteur": (meta.get("organization") or {}).get("name"), "licence": meta.get("license"),
           "fichier": res["url"], "mise_a_jour": res.get("last_modified"),
           "page": "https://www.data.gouv.fr/datasets/" + JEU}
    return df[["code", "part_irr_SAU_2020"]], src


def integrer(ident: str, annee_rpg: int) -> dict:
    ra, src = telecharger()
    com = pd.read_csv(os.path.join(PERIMETRES, ident + "_communes.csv"), sep=";", dtype={"code": str})
    with open(os.path.join(RPG, f"{ident}_{annee_rpg}_communes.json"), encoding="utf-8") as f:
        rpg = json.load(f)["donnees"]
    com["sau_rpg"] = com["code"].map(lambda k: rpg.get(k, {}).get("sau_rpg_ha", 0.0))
    com["ete"] = com["code"].map(lambda k: sum(rpg.get(k, {}).get("cultures_ete_ha", {}).values()))
    com = com.merge(ra, on="code", how="left").rename(columns={"part_irr_SAU_2020": "part_irr"})

    connu = com["part_irr"].notna()
    com.loc[connu, "irr_ha"] = com.loc[connu, "part_irr"] / 100 * com.loc[connu, "sau_rpg"]
    com.loc[connu, "methode"] = "observe"

    k = com[connu]
    ratio_global = k["irr_ha"].sum() / k["ete"].sum() if k["ete"].sum() else 0
    ratios = {}
    for sb, g in k.groupby("sous_bassin"):
        ratios[sb] = g["irr_ha"].sum() / g["ete"].sum() if g["ete"].sum() >= MIN_ETE_HA else None
    for i in com.index[~connu]:
        r = ratios.get(com.at[i, "sous_bassin"])
        # plafond 1 : on n'impute pas à une commune plus d'irrigation que ses cultures d'été
        # (un ratio > 1 vient de cultures irriguées hors maïs-soja-sorgho ou de l'écart siège / parcelle)
        com.at[i, "irr_ha"] = com.at[i, "ete"] * min(1.0, r if r is not None else ratio_global)
        com.at[i, "methode"] = "impute_sous_bassin" if r is not None else "impute_perimetre"

    donnees = {}
    for _, c in com.iterrows():
        donnees[c["code"]] = {"part_irr_ra2020": None if pd.isna(c["part_irr"]) else round(float(c["part_irr"]), 1),
                              "irr_ha_est": round(float(c["irr_ha"]), 1), "methode": c["methode"]}
    sbs = {}
    for sb, g in com.groupby("sous_bassin"):
        obs = g["methode"] == "observe"
        sbs[sb] = {"irr_ha_est": round(float(g["irr_ha"].sum()), 0), "irr_ha_observe": round(float(g.loc[obs, "irr_ha"].sum()), 0),
                   "communes": int(len(g)), "communes_secret": int((~obs).sum()),
                   "ratio_irr_ete": None if ratios.get(sb) is None else round(ratios[sb], 3)}

    meta = {"source": src, "annee_rpg": annee_rpg,
            "methode": {"observe": "part irriguée RA 2020 × surface PAC localisée (RPG)",
                        "impute_sous_bassin": "secret statistique : maïs-soja-sorgho (RPG) × ratio irrigué / maïs-soja-sorgho du sous-bassin (plafonné à 1)",
                        "impute_perimetre": "secret statistique : maïs-soja-sorgho (RPG) × ratio du périmètre"},
            "ratio_perimetre": round(ratio_global, 3),
            "avertissement": ("Estimation : la part irriguée du RA est rapportée au siège des exploitations, la surface PAC à la "
                              "localisation des parcelles. À remplacer par les surfaces irriguées SRISE / DRAAF.")}
    os.makedirs(SORTIE, exist_ok=True)
    with open(os.path.join(SORTIE, f"{ident}_irrigation.json"), "w", encoding="utf-8") as f:
        json.dump({"meta": meta, "communes": donnees, "sous_bassins": sbs}, f, ensure_ascii=False)

    strict = com["part_strict"] >= 0.5
    return {"communes": int(len(com)), "communes_connues": int(connu.sum()),
            "irr_ha_observe": round(float(com.loc[connu, "irr_ha"].sum())),
            "irr_ha_impute": round(float(com.loc[~connu, "irr_ha"].sum())),
            "irr_ha_total_elargi": round(float(com["irr_ha"].sum())),
            "irr_ha_total_strict_communes_50pct": round(float(com.loc[strict, "irr_ha"].sum())),
            "ratio_perimetre": round(ratio_global, 3)}


if __name__ == "__main__":
    ident = sys.argv[1] if len(sys.argv) > 1 else "garonne_amont"
    annee = int(sys.argv[2]) if len(sys.argv) > 2 else 2024
    print(json.dumps(integrer(ident, annee), ensure_ascii=False, indent=2))
