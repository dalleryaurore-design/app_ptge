# -*- coding: utf-8 -*-
"""
Préparation du calcul CropWat d'un PTGE : mailles SAFRAN, sols, liens avec les communes
=====================================================================================
Le bilan hydrique (package R CropWat, INRAE UMR G-EAU, méthode FAO-56) est calculé une fois par maille
SAFRAN (8 km) et par culture. Ce script écrit dans ``donnees/cropwat/`` :

    <id>_mailles.gpkg            mailles du périmètre élargi (géométrie découpée)
    <id>_mailles.csv             id_maille, lambx, lamby (hm, Lambert II étendu, clé des fichiers SIM2), lat, lon,
                                 part de la maille dans le périmètre, réserve utile (mm) et profondeur du sol (m)
    <id>_mailles_communes.csv    surface de chaque commune dans chaque maille (pour réagréger)

Sols : Base de données géographique des sols de France (BDGSF, INRAE), classes de réserve utile et de profondeur
(mêmes fichiers et mêmes bornes de classes que le package RADIS). Par maille : moyenne pondérée par la surface.
La valeur de chaque classe est le **milieu** de la classe (RADIS prend la borne haute) : hypothèse à valider.

    python outils/cropwat_preparer.py garonne_amont <grille_safran.gpkg> [<dossier_bdgsf>]
"""
from __future__ import annotations

import os
import sys

import geopandas as gpd
import pandas as pd

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PERIMETRES = os.path.join(RACINE, "donnees", "perimetres")
SORTIE = os.path.join(RACINE, "donnees", "cropwat")
BDGSF_DEFAUT = os.path.join(os.environ.get("LOCALAPPDATA", ""), "radis", "radis", "Cache", "data-raw")
L93 = 2154
# Classes BDGSF (bornes reprises de RADIS) -> valeur retenue : milieu de classe
RU_MM = {1: 25.0, 2: 75.0, 3: 125.0, 4: 175.0, 5: 200.0}          # classe 5 : > 200 mm, plafonnée à 200
PROF_M = {30: 0.15, 50: 0.40, 100: 0.75, 200: 1.50}


def _moyenne_ponderee(mailles: gpd.GeoDataFrame, sol: gpd.GeoDataFrame, champ: str, table: dict) -> pd.Series:
    s = sol.to_crs(L93)
    s["val"] = s[champ].map(table)
    s = s.dropna(subset=["val"])[["val", "geometry"]]
    x = gpd.overlay(mailles[["id_maille", "geometry"]], s, how="intersection")
    x["a"] = x.area
    g = x.assign(p=x["val"] * x["a"]).groupby("id_maille")[["p", "a"]].sum()
    return (g["p"] / g["a"]).round(3)


def preparer(ident: str, grille: str, bdgsf: str = BDGSF_DEFAUT) -> dict:
    per = gpd.read_file(os.path.join(PERIMETRES, ident + ".geojson")).to_crs(L93)
    elargi = per[per["code"] == "elargi"].geometry.iloc[0]
    g = gpd.read_file(grille).to_crs(L93)
    g = g[g.intersects(elargi)].copy()
    g["id_maille"] = g["id_maille"].astype(int)
    g["geometry"] = g.intersection(elargi)
    g["part_dans_perimetre"] = (g.area / (8000 * 8000)).clip(upper=1).round(3)
    pt = g.geometry.representative_point().to_crs(4326)
    g["lat"], g["lon"] = pt.y.round(5).values, pt.x.round(5).values

    ru = gpd.read_file(os.path.join(bdgsf, "soil_awc", "BDGSF", "bdgsf_classe_ru.shp"))
    prof = gpd.read_file(os.path.join(bdgsf, "soil_depth", "BDGSF", "bdgsf_classe_prof.shp"))
    g["ru_mm"] = g["id_maille"].map(_moyenne_ponderee(g, ru, "CLASSE", RU_MM))
    g["prof_m"] = g["id_maille"].map(_moyenne_ponderee(g, prof, "PR_CL", PROF_M))
    manque = int(g["ru_mm"].isna().sum() + g["prof_m"].isna().sum())
    g["ru_mm"] = g["ru_mm"].fillna(g["ru_mm"].median())
    g["prof_m"] = g["prof_m"].fillna(g["prof_m"].median())

    os.makedirs(SORTIE, exist_ok=True)
    g.to_file(os.path.join(SORTIE, f"{ident}_mailles.gpkg"), driver="GPKG")
    cols = ["id_maille", "lambx", "lamby", "lat", "lon", "part_dans_perimetre", "ru_mm", "prof_m"]
    g[cols].to_csv(os.path.join(SORTIE, f"{ident}_mailles.csv"), sep=";", index=False)

    com = gpd.read_file(os.path.join(PERIMETRES, ident + "_communes.geojson")).to_crs(L93)[["code", "geometry"]]
    inter = gpd.overlay(com, g[["id_maille", "geometry"]], how="intersection")
    inter["surf_ha"] = inter.area / 1e4
    inter["part_commune"] = inter["surf_ha"] / inter["code"].map(com.set_index("code").area / 1e4)
    inter[["code", "id_maille", "surf_ha", "part_commune"]].round(4).to_csv(
        os.path.join(SORTIE, f"{ident}_mailles_communes.csv"), sep=";", index=False)
    return {"mailles": len(g), "liens_commune_maille": len(inter), "valeurs_sol_completees": manque,
            "ru_mm": g["ru_mm"].describe().round(0).to_dict(), "prof_m": g["prof_m"].describe().round(2).to_dict()}


if __name__ == "__main__":
    print(preparer(sys.argv[1], sys.argv[2], *(sys.argv[3:4])))
