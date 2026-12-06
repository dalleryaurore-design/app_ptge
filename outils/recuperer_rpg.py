# -*- coding: utf-8 -*-
"""
Récupération du RPG (Registre parcellaire graphique) sur le périmètre d'un PTGE
==============================================================================
Interroge le service WFS de la Géoplateforme (IGN, ``RPG.<année>:parcelles_graphiques``) maille
par maille sur l'emprise du périmètre élargi, sans téléchargement manuel :

* emprise découpée en mailles de 0,1° ; une maille qui renvoie le maximum d'entités est
  redécoupée en quatre (pas de pagination à gérer côté serveur) ;
* seules les mailles qui touchent le périmètre élargi sont interrogées ;
* chaque parcelle est rattachée, par un point intérieur, à une commune et à un sous-bassin ;
  celles dont le point tombe hors du périmètre élargi sont écartées.

Le RPG ne dit **pas** si une parcelle est irriguée : la part irriguée viendra du recensement
agricole 2020 (données communales) ou des déclarations OUGC.

Sorties dans ``donnees/rpg/`` :
    <id>_<année>_parcelles.gpkg   parcelles retenues (Lambert 93), réutilisables (parcelles réelles)
                                  (External_plot_map) pour les années postérieures à 2022
    <id>_<année>_communes.json    surfaces par commune et par groupe de cultures (ha)
    <id>_<année>_sous_bassins.json  idem par sous-bassin

    python outils/recuperer_rpg.py garonne_amont 2024
"""
from __future__ import annotations

import json
import os
import ssl
import sys
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import certifi
import geopandas as gpd
import pandas as pd
from shapely.geometry import box

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PERIMETRES = os.path.join(RACINE, "donnees", "perimetres")
SORTIE = os.path.join(RACINE, "donnees", "rpg")
WFS = "https://data.geopf.fr/wfs/ows"
MAX = 5000                 # entités par requête ; au-delà la maille est redécoupée
PAS = 0.1                  # maille initiale (degrés)
UA = {"User-Agent": "app-ptge/0.1 (recuperation RPG)"}
L93 = 2154
SSL = ssl.create_default_context(cafile=certifi.where())   # magasin de Python du poste : racine expirée

# Nomenclature des groupes de cultures du RPG (ASP / IGN)
GROUPES = {
    "1": "Blé tendre", "2": "Maïs grain et ensilage", "3": "Orge", "4": "Autres céréales", "5": "Colza",
    "6": "Tournesol", "7": "Autres oléagineux", "8": "Protéagineux", "9": "Plantes à fibres", "10": "Semences",
    "11": "Gel (surfaces gelées sans production)", "12": "Gel industriel", "13": "Autres gels", "14": "Riz",
    "15": "Légumineuses à grains", "16": "Fourrage", "17": "Estives et landes", "18": "Prairies permanentes",
    "19": "Prairies temporaires", "20": "Vergers", "21": "Vignes", "22": "Fruits à coque", "23": "Oliviers",
    "24": "Autres cultures industrielles", "25": "Légumes ou fleurs", "26": "Canne à sucre", "28": "Divers",
}
# Cultures d'été habituellement irriguées dans le Sud-Ouest : repérage, pas une mesure de l'irrigation
CULTURES_ETE = {"MIS": "Maïs grain", "MIE": "Maïs ensilage", "MID": "Maïs doux", "SOJ": "Soja", "SOG": "Sorgho"}
# attention : SRS = sarrasin dans la nomenclature RPG, pas le sorgho


def _get(url: str, essais: int = 4) -> bytes:
    for i in range(essais):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=300, context=SSL) as r:
                return r.read()
        except Exception:
            if i == essais - 1:
                raise
            time.sleep(3 * (i + 1))


def maille(annee: int, x0, y0, x1, y1) -> list:
    params = {"SERVICE": "WFS", "VERSION": "2.0.0", "REQUEST": "GetFeature",
              "TYPENAMES": f"RPG.{annee}:parcelles_graphiques", "OUTPUTFORMAT": "application/json",
              "SRSNAME": "EPSG:4326", "COUNT": str(MAX), "BBOX": f"{y0},{x0},{y1},{x1},urn:ogc:def:crs:EPSG::4326"}
    feats = json.loads(_get(WFS + "?" + urllib.parse.urlencode(params)))["features"]
    if len(feats) >= MAX:                       # trop dense : on redécoupe
        xm, ym = (x0 + x1) / 2, (y0 + y1) / 2
        return sum((maille(annee, *b) for b in [(x0, y0, xm, ym), (xm, y0, x1, ym), (x0, ym, xm, y1), (xm, ym, x1, y1)]), [])
    return feats


def recuperer(ident: str, annee: int) -> dict:
    geo = gpd.read_file(os.path.join(PERIMETRES, ident + ".geojson"))
    elargi = geo[geo["code"] == "elargi"].geometry.iloc[0]
    strict = geo[geo["code"] == "strict"].geometry.iloc[0]
    sb = geo[geo["nature"] == "sous_bassin"][["code", "geometry"]].rename(columns={"code": "sous_bassin"})
    com = gpd.read_file(os.path.join(PERIMETRES, ident + "_communes.geojson"))[["code", "nom", "geometry"]]

    x0, y0, x1, y1 = elargi.bounds
    mailles = []
    x = x0
    while x < x1:
        y = y0
        while y < y1:
            b = (x, y, min(x + PAS, x1), min(y + PAS, y1))
            if box(*b).intersects(elargi):
                mailles.append(b)
            y += PAS
        x += PAS
    print(f"{len(mailles)} mailles à interroger (RPG {annee})", flush=True)

    feats, faites = {}, 0
    with ThreadPoolExecutor(max_workers=4) as ex:
        for lot in ex.map(lambda b: maille(annee, *b), mailles):
            for f in lot:
                feats[f["id"]] = f              # une parcelle à cheval sur deux mailles n'est gardée qu'une fois
            faites += 1
            if faites % 20 == 0:
                print(f"  {faites}/{len(mailles)} mailles, {len(feats)} parcelles", flush=True)

    p = gpd.GeoDataFrame.from_features(list(feats.values()), crs=4326)
    p["geometry"] = p.geometry.make_valid()
    pt = gpd.GeoDataFrame(p.drop(columns="geometry"), geometry=p.geometry.representative_point(), crs=4326)
    pt = pt[pt.within(elargi)]
    pt["strict"] = pt.within(strict)
    pt = gpd.sjoin(pt, com[["code", "geometry"]].rename(columns={"code": "commune"}), how="left", predicate="within").drop(columns="index_right")
    pt = gpd.sjoin(pt, sb, how="left", predicate="within").drop(columns="index_right")
    pt = pt[~pt.index.duplicated()]
    # Contours simplifiés : quelques points tombent dans un interstice → commune / sous-bassin le plus proche
    for col, ref in (("commune", com[["code", "geometry"]].rename(columns={"code": "commune"})), ("sous_bassin", sb)):
        manque = pt[col].isna()
        if manque.any():
            proche = gpd.sjoin_nearest(pt.loc[manque, ["geometry"]].to_crs(L93), ref.to_crs(L93), how="left", max_distance=500)
            proche = proche[~proche.index.duplicated()]
            pt.loc[manque, col] = proche[col]
    p = p.loc[pt.index].copy()
    for c in ("strict", "commune", "sous_bassin"):
        p[c] = pt[c]
    p["code_group"] = p["code_group"].astype(str)
    p["surf_ha"] = p.to_crs(L93).area / 1e4     # surface recalculée ; surf_parc est arrondie

    os.makedirs(SORTIE, exist_ok=True)
    base = os.path.join(SORTIE, f"{ident}_{annee}")
    p.to_crs(L93).to_file(base + "_parcelles.gpkg", driver="GPKG", layer="parcelles")

    def agreger(cle):
        out = {}
        for k, g in p.groupby(cle):
            grp = g.groupby("code_group")["surf_ha"].sum()
            ete = g[g["code_cultu"].isin(CULTURES_ETE)].groupby("code_cultu")["surf_ha"].sum()
            out[k] = {"sau_rpg_ha": round(g["surf_ha"].sum(), 1), "parcelles": int(len(g)),
                      "groupes_ha": {c: round(v, 1) for c, v in grp.items() if v >= 0.05},
                      "cultures_ete_ha": {c: round(v, 1) for c, v in ete.items()},
                      "cultures_ete_part": round(ete.sum() / g["surf_ha"].sum(), 4) if g["surf_ha"].sum() else 0}
        return out

    meta = {"annee": annee, "source": f"IGN / ASP, RPG {annee} (WFS Géoplateforme RPG.{annee}:parcelles_graphiques)",
            "groupes": GROUPES, "cultures_ete": CULTURES_ETE,
            "avertissement": "Le RPG ne contient que les surfaces déclarées à la PAC et n'indique pas l'irrigation."}
    for cle, suffixe in (("commune", "communes"), ("sous_bassin", "sous_bassins")):
        with open(f"{base}_{suffixe}.json", "w", encoding="utf-8") as f:
            json.dump({"meta": meta, "donnees": agreger(cle)}, f, ensure_ascii=False)

    tot = p.groupby("code_group")["surf_ha"].sum().sort_values(ascending=False)
    return {"parcelles": int(len(p)), "sau_rpg_elargi_ha": round(p["surf_ha"].sum()),
            "sau_rpg_strict_ha": round(p.loc[p["strict"], "surf_ha"].sum()),
            "cultures_ete_ha": {c: round(v) for c, v in p[p["code_cultu"].isin(CULTURES_ETE)].groupby("code_cultu")["surf_ha"].sum().items()},
            "premiers_groupes_ha": {GROUPES.get(c, c): round(v) for c, v in tot.head(8).items()},
            "sans_commune": int(p["commune"].isna().sum())}


if __name__ == "__main__":
    ident = sys.argv[1] if len(sys.argv) > 1 else "garonne_amont"
    annee = int(sys.argv[2]) if len(sys.argv) > 2 else 2024
    print(json.dumps(recuperer(ident, annee), ensure_ascii=False, indent=2))
