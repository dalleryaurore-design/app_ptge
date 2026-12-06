# -*- coding: utf-8 -*-
"""
Petites régions agricoles (PRA) et deltas climatiques DRIAS des mailles d'un territoire
=====================================================================================
Deux compléments aux mailles SAFRAN préparées par ``cropwat_preparer.py`` :

1. **PRA de chaque maille et de chaque commune.** Source : « PRA shapefile safran grid » (data.gouv.fr,
   V. Douzal, G. Michel, DRAAF PACA - SRISE ; P. Estival, Cartodébat ; Licence Ouverte), qui rattache
   chaque maille SAFRAN 8 km à une PRA (clés LAMBX, LAMBY en hm, identiques à SIM2). La table nationale,
   sans géométrie, est conservée dans ``donnees/referentiels/safran_grid_pra.csv``.
   Une commune prend la PRA qui couvre la plus grande part de sa surface (mailles × communes).
   Les PRA (INSEE 1946, mises à jour en 1981) sont des ensembles de communes : l'affectation par maille
   est une approximation aux limites, signalée dans ``part_pra`` (part de la commune dans sa PRA).

2. **Deltas climatiques DRIAS** (horizons H2 2041-2070 et H3 2071-2100 rapportés à H1 2021-2050), par mois,
   au point DRIAS le plus proche de chaque maille. Source : ``climate_data.xlsx`` d'app_cout_irrigation_v3
   (DRIAS, EURO-CORDEX 2020, ALADIN63_CNRM-CM5, RCP4.5, normales mensuelles), lu par son cache
   ``climate_data.cache.npz``. Un seul modèle et un seul scénario : à remplacer par les 4 narratifs
   Explore2 aux niveaux de la TRACC (fiche de cadrage OPTIRRIG).

    python outils/pra_preparer.py garonne_amont <dossier_safran_grid_pra.shp_ou_csv> [climate_data.cache.npz]

Sorties (donnees/) :
    cropwat/<id>_mailles.csv              colonnes pra, pra_lib ajoutées
    cropwat/<id>_communes_pra.csv         code commune, pra, pra_lib, part_pra
    climat/<id>_drias_deltas.csv          id_maille;horizon;mois;f_P;f_ET0 (rapports au H1)
"""
from __future__ import annotations

import json
import os
import sys

import numpy as np
import pandas as pd

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DON = os.path.join(RACINE, "donnees")
V3_NPZ = os.path.join(os.path.dirname(RACINE), "app_cout_irrigation_v3", "climate_data.cache.npz")


def table_pra(source: str) -> pd.DataFrame:
    dest = os.path.join(DON, "referentiels", "safran_grid_pra.csv")
    if source.lower().endswith(".csv"):
        t = pd.read_csv(source, sep=";", dtype=str)
    else:
        import geopandas as gpd
        g = gpd.read_file(source)
        t = pd.DataFrame({"lambx": g["LAMBX (hm)"].astype(int), "lamby": g["LAMBY (hm)"].astype(int),
                          "ra": g["_ra_cod"].astype(str), "pra": g["_pra_cod"].astype(str),
                          "pra_lib": g["_pra_lib"].astype(str), "dep": g["_dep_cod"].astype(str)})
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        t.to_csv(dest, sep=";", index=False)
    t["lambx"] = t["lambx"].astype(int)
    t["lamby"] = t["lamby"].astype(int)
    return t


def deltas_drias(m: pd.DataFrame, npz: str) -> pd.DataFrame:
    z = np.load(npz)
    c, p, e = z["coords"], z["pluie"], z["etp"]
    lignes = []
    for _, r in m.iterrows():
        d = (c[:, 0] - r.lat) ** 2 + ((c[:, 1] - r.lon) * np.cos(np.radians(r.lat))) ** 2
        d[np.isnan(p[:, 0, 6])] = np.inf
        i = int(np.argmin(d))
        for h, nom in ((1, "H2"), (2, "H3")):
            for mo in range(12):
                fp = p[i, h, mo] / p[i, 0, mo] if p[i, 0, mo] > 0 else 1.0
                fe = e[i, h, mo] / e[i, 0, mo] if e[i, 0, mo] > 0 else 1.0
                lignes.append((int(r.id_maille), nom, mo + 1, round(float(fp), 4), round(float(fe), 4)))
    return pd.DataFrame(lignes, columns=["id_maille", "horizon", "mois", "f_P", "f_ET0"])


def main(ident: str, source_pra: str, npz: str = V3_NPZ) -> dict:
    fm = os.path.join(DON, "cropwat", f"{ident}_mailles.csv")
    m = pd.read_csv(fm, sep=";")
    m = m.drop(columns=[c for c in ("pra", "pra_lib") if c in m.columns])
    t = table_pra(source_pra)
    m = m.merge(t[["lambx", "lamby", "pra", "pra_lib"]], on=["lambx", "lamby"], how="left")
    manque = int(m["pra"].isna().sum())
    # mailles de bordure (Espagne, Andorre) absentes de la table : PRA de la maille renseignée la plus proche
    ok = m.dropna(subset=["pra"])
    for i in m.index[m["pra"].isna()]:
        j = ((ok.lambx - m.at[i, "lambx"]) ** 2 + (ok.lamby - m.at[i, "lamby"]) ** 2).idxmin()
        m.loc[i, ["pra", "pra_lib"]] = ok.loc[j, ["pra", "pra_lib"]].values
    m.to_csv(fm, sep=";", index=False)

    mc = pd.read_csv(os.path.join(DON, "cropwat", f"{ident}_mailles_communes.csv"), sep=";", dtype={"code": str})
    mc = mc.merge(m[["id_maille", "pra", "pra_lib"]], on="id_maille", how="left").dropna(subset=["pra"])
    s = mc.groupby(["code", "pra", "pra_lib"])["surf_ha"].sum().reset_index()
    s["part_pra"] = s["surf_ha"] / s.groupby("code")["surf_ha"].transform("sum")
    cp = s.sort_values("part_pra", ascending=False).drop_duplicates("code").sort_values("code")
    cp[["code", "pra", "pra_lib", "part_pra"]].round(3).to_csv(
        os.path.join(DON, "cropwat", f"{ident}_communes_pra.csv"), sep=";", index=False)

    dl = deltas_drias(m, npz)
    os.makedirs(os.path.join(DON, "climat"), exist_ok=True)
    dl.to_csv(os.path.join(DON, "climat", f"{ident}_drias_deltas.csv"), sep=";", index=False)
    ete = dl[dl.mois.between(4, 9)].groupby("horizon")[["f_P", "f_ET0"]].mean().round(3)
    return {"mailles": len(m), "mailles_sans_pra": manque, "pra": m.groupby(["pra", "pra_lib"]).size().to_dict(),
            "communes": len(cp), "communes_part_pra_min": round(float(cp["part_pra"].min()), 2),
            "deltas_avril_septembre": ete.to_dict()}


if __name__ == "__main__":
    r = main(*sys.argv[1:])
    print(json.dumps({k: (str(v) if k == "pra" else v) for k, v in r.items()}, ensure_ascii=False, indent=2))
