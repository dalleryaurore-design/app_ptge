# -*- coding: utf-8 -*-
"""
Agrégation des résultats CropWat en tables de besoins pour l'appli
==================================================================
Lit ``donnees/cropwat/<id>_<source>_resultats.csv`` (``cropwat_lancer.R`` : maille × culture × campagne) et écrit
``donnees/cropwat/<id>_besoins.json``, lu par la carte du territoire :

    par commune      besoin net (mm) par culture (médiane, année sèche 1 sur 5 = P80, 1 sur 10 = P90),
                     rendement relatif sans irrigation (Y0/Ymax, médiane et P20 = année sèche 1 sur 5),
                     volume net théorique (m³) = surfaces irriguées estimées (RA 2020 × RPG) × assolement irrigué
                     (maïs-soja-sorgho du RPG) × besoin
    par sous-bassin  volume net (médiane, P80, P90)
    périmètre        volume net par année et statistiques

Le besoin est **net, au champ** (ni pertes de transport ni efficience du matériel) et **sans restriction**.
Les statistiques sont calculées sur la série annuelle de volumes (et non en sommant des quantiles).

    python outils/cropwat_agreger.py garonne_amont openmeteo
"""
from __future__ import annotations

import json
import os
import sys

import pandas as pd

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DONNEES = os.path.join(RACINE, "donnees")
CW = os.path.join(DONNEES, "cropwat")
ASSOLEMENT_IRRIGUE = ["MIS", "SOJ", "SOG"]          # le tournesol est simulé mais rarement irrigué sur le territoire
SOURCES = {
    "openmeteo": ("ERA5 (Copernicus) via Open-Meteo : pluie et ET0 FAO-56, maille 0,25°", "ERA5"),
    "sim2": ("SAFRAN-SIM2 (Météo-France) : pluie et ETP Penman-Monteith, maille 8 km", "SAFRAN"),
}


def stats(s: pd.Series) -> dict:
    return {"mediane": round(s.median(), 1), "p80": round(s.quantile(0.8), 1), "p90": round(s.quantile(0.9), 1),
            "n_annees": int(s.size)}


def agreger(ident: str, source: str) -> dict:
    bm = pd.read_csv(os.path.join(CW, f"{ident}_{source}_resultats.csv"), sep=";")
    bm = bm[bm["cycle_complet"].astype(str).str.upper() == "TRUE"]
    lien = pd.read_csv(os.path.join(CW, f"{ident}_mailles_communes.csv"), sep=";", dtype={"code": str})
    com = pd.read_csv(os.path.join(DONNEES, "perimetres", f"{ident}_communes.csv"), sep=";", dtype={"code": str})
    with open(os.path.join(DONNEES, "ra2020", f"{ident}_irrigation.json"), encoding="utf-8") as f:
        irr = json.load(f)
    with open(os.path.join(DONNEES, "rpg", f"{ident}_{irr['meta']['annee_rpg']}_communes.json"), encoding="utf-8") as f:
        rpg = json.load(f)["donnees"]

    # commune × culture × année : moyenne des mailles pondérée par la surface commune ∩ maille
    x = lien.merge(bm, on="id_maille")
    bc = (x.assign(pb=x["besoin_mm"] * x["surf_ha"], py=x["rdt_rel_sec"] * x["surf_ha"])
          .groupby(["code", "culture", "annee"])[["pb", "py", "surf_ha"]].sum().reset_index())
    bc["besoin_mm"] = bc["pb"] / bc["surf_ha"]
    bc["rdt_rel_sec"] = bc["py"] / bc["surf_ha"]

    communes, volumes = {}, []
    for code, g in bc.groupby("code"):
        cult, y0 = {}, {}
        for c, gc in g.groupby("culture"):
            cult[c] = stats(gc.set_index("annee")["besoin_mm"])
            y0[c] = {"mediane": round(gc["rdt_rel_sec"].median(), 3), "p20": round(gc["rdt_rel_sec"].quantile(0.2), 3)}
        ete = rpg.get(code, {}).get("cultures_ete_ha", {})
        tot = sum(ete.get(c, 0) for c in ASSOLEMENT_IRRIGUE)
        parts = {c: ete.get(c, 0) / tot for c in ASSOLEMENT_IRRIGUE} if tot else {"MIS": 1.0}
        ha = irr["communes"].get(code, {}).get("irr_ha_est", 0.0)
        par_an = (g[g["culture"].isin(parts)].assign(v=lambda d: d["culture"].map(parts) * d["besoin_mm"] * 10 * ha)
                  .groupby("annee")["v"].sum())
        communes[code] = {"besoin_mm": cult, "rendement_relatif_sec": y0,
                          "assolement_irrigue": {c: round(p, 3) for c, p in parts.items()},
                          "irr_ha_est": ha, "volume_m3": stats(par_an) if len(par_an) else None}
        volumes.append(par_an.rename(code))

    vol = pd.concat(volumes, axis=1).fillna(0)
    sb_de = com.set_index("code")["sous_bassin"]
    sbs = {}
    for sb in sorted(com["sous_bassin"].dropna().unique()):
        cols = [c for c in vol.columns if sb_de.get(c) == sb]
        if cols:
            sbs[sb] = {"volume_m3": stats(vol[cols].sum(axis=1))}
    total = vol.sum(axis=1)

    annees = sorted(bm["annee"].unique().tolist())
    lib, court = SOURCES.get(source, (source, source))
    meta = {"source": f"CropWat (package R, INRAE UMR G-EAU, FAO-56) ; climat : {lib} ; sols : BDGSF (INRAE)",
            "source_court": f"CropWat, {court}", "climat": source, "annees": [annees[0], annees[-1]],
            "n_annees": len(annees), "cultures_simulees": sorted(bm["culture"].unique().tolist()),
            "assolement_irrigue": ASSOLEMENT_IRRIGUE,
            "definition": ("Besoin net au champ : irrigation déclenchée quand l'épuisement atteint la RFU, dose ramenant le sol "
                           "à la capacité au champ, sans restriction ni pertes ; campagne du 1er mars au 15 octobre, sol plein "
                           "le 1er mars. P80 = année sèche quinquennale (dépassée 1 année sur 5), P90 = décennale."),
            "surfaces": "surfaces irriguées estimées (RA 2020 × RPG), voir donnees/ra2020"}
    with open(os.path.join(CW, f"{ident}_besoins.json"), "w", encoding="utf-8") as f:
        json.dump({"meta": meta, "communes": communes, "sous_bassins": sbs,
                   "perimetre": {"volume_m3": stats(total),
                                 "volume_m3_par_annee": {int(k): round(v) for k, v in total.items()}}},
                  f, ensure_ascii=False)
    # résumé : besoin médian par culture (pondéré par les surfaces irriguées des mailles n'est pas utile ici)
    return {"annees": meta["annees"], "mailles": int(bm["id_maille"].nunique()),
            "besoin_mm_median_mailles": bm.groupby("culture")["besoin_mm"].median().round(0).to_dict(),
            "besoin_mm_p80_mailles": bm.groupby("culture")["besoin_mm"].quantile(0.8).round(0).to_dict(),
            "rdt_rel_sec_median": bm.groupby("culture")["rdt_rel_sec"].median().round(2).to_dict(),
            "volume_net_perimetre_Mm3": {k: round(v / 1e6, 1) for k, v in stats(total).items() if k != "n_annees"},
            "volume_par_annee_Mm3": {int(k): round(v / 1e6, 1) for k, v in total.items()}}


if __name__ == "__main__":
    print(json.dumps(agreger(sys.argv[1], sys.argv[2]), ensure_ascii=False, indent=2))
