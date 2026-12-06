# -*- coding: utf-8 -*-
"""
Construction du périmètre d'un PTGE à partir des référentiels publics
=====================================================================
Lit la définition ``donnees/perimetres/<id>.json`` puis :

1. télécharge les zones hydrographiques BD Carthage (Sandre) de l'emprise et garde celles des
   sous-secteurs listés, moins les zones exclues : c'est le **périmètre strict** ;
2. ajoute les périmètres de gestion collective (PGC, Sandre) listés : **périmètre élargi** ;
3. découpe le périmètre élargi en **sous-bassins** (sous-secteurs hydrographiques + PGC ajoutés),
   échelle de ventilation des résultats demandée par le guide INRAE (p. 77, 80) ;
4. croise avec les contours des communes (Sandre, référentiel 2025) : part de la surface communale dans
   chaque périmètre, pour relier les données communales (RA 2020, BNPE…).

Sorties dans ``donnees/perimetres/`` :
    <id>.geojson            périmètres strict et élargi + sous-bassins (WGS84, géométries simplifiées)
    <id>_communes.csv       communes touchées, parts de surface, sous-bassin principal
    <id>_communes.geojson   contours des communes retenues (pour les cartes)

    python outils/construire_perimetre.py garonne_amont
"""
from __future__ import annotations

import csv
import json
import os
import ssl
import sys
import urllib.parse
import urllib.request

import certifi
import geopandas as gpd
import pandas as pd

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOSSIER = os.path.join(RACINE, "donnees", "perimetres")
WFS_SANDRE = "https://services.sandre.eaufrance.fr/geo/sandre"
L93 = 2154
TOLERANCE_M = 60          # simplification des contours affichés (m)
UA = {"User-Agent": "app-ptge/0.1 (construction de perimetre)"}
SSL = ssl.create_default_context(cafile=certifi.where())   # magasin de Python du poste : racine expirée


def _get(url: str) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=300, context=SSL) as r:
        return r.read()


def wfs_sandre(couche: str, bbox) -> gpd.GeoDataFrame:
    """Entités d'une couche WFS du Sandre dans une emprise (lon_min, lat_min, lon_max, lat_max)."""
    x0, y0, x1, y1 = bbox
    params = {"SERVICE": "WFS", "VERSION": "2.0.0", "REQUEST": "GetFeature", "TYPENAMES": couche,
              "OUTPUTFORMAT": "application/json; subtype=geojson", "SRSNAME": "EPSG:4326", "COUNT": "5000",
              "BBOX": f"{y0},{x0},{y1},{x1},urn:ogc:def:crs:EPSG::4326"}
    data = json.loads(_get(WFS_SANDRE + "?" + urllib.parse.urlencode(params)))
    return gpd.GeoDataFrame.from_features(data["features"], crs=4326)


def communes(bbox) -> gpd.GeoDataFrame:
    """Communes (référentiel Sandre 2025, issu de l'IGN) de l'emprise.

    La population (INSEE) sera ajoutée avec les autres données communales."""
    c = wfs_sandre("sa:Commune_2025", bbox)
    return c.rename(columns={"CdCommune": "code", "LbCommune": "nom", "CdDepartement": "codeDepartement"})


def construire(ident: str) -> dict:
    with open(os.path.join(DOSSIER, ident + ".json"), encoding="utf-8") as f:
        conf = json.load(f)
    bbox = conf["bbox_wgs84"]

    # 1. Périmètre strict : zones hydrographiques
    zh = wfs_sandre("sa:ZoneHydro_FXX_Carthage2017", bbox)
    st = conf["strict"]
    zh = zh[zh["CdSousSecteurHydro"].isin(st["sous_secteurs_hydro"]) & ~zh["CdZoneHydro"].isin(st.get("zones_hydro_exclues", []))]
    zh = zh.to_crs(L93)
    strict = zh.union_all().buffer(0)

    # 2. Périmètre élargi : + périmètres de gestion collective
    el = conf.get("elargi", {})
    pgc = wfs_sandre("sa:PGC_FXX", bbox)
    pgc = pgc[pgc["CdPerimetre"].astype(str).isin(el.get("perimetres_gestion_collective", []))].to_crs(L93)
    elargi = strict.union(pgc.union_all()).buffer(0) if len(pgc) else strict

    # 3. Sous-bassins : sous-secteurs hydrographiques, puis la part des PGC hors périmètre strict
    sb = zh.dissolve(by=["CdSousSecteurHydro", "LbSousSecteurHydro"], as_index=False)[["CdSousSecteurHydro", "LbSousSecteurHydro", "geometry"]]
    sb = sb.rename(columns={"CdSousSecteurHydro": "code", "LbSousSecteurHydro": "nom"})
    sb["nom"] = sb["code"].map(st.get("noms_sous_bassins", {})).fillna(sb["nom"])
    sb["origine"] = "sous-secteur hydrographique (BD Carthage)"
    lignes = [sb]
    for _, p in pgc.iterrows():
        reste = p.geometry.difference(strict)
        if not reste.is_empty:
            lignes.append(gpd.GeoDataFrame([{"code": "PGC" + str(p["CdPerimetre"]), "nom": f"{p['NomPerimetre']} (hors bassin amont) – {p['NomIntervenant']}",
                                             "origine": "périmètre de gestion collective (Sandre)", "geometry": reste}], crs=L93))
    sb = pd.concat(lignes, ignore_index=True)
    sb["surface_km2"] = (sb.area / 1e6).round(1)

    # 4. Communes
    com = communes(bbox).to_crs(L93)
    com["surf"] = com.area
    com["part_strict"] = com.intersection(strict).area / com["surf"]
    com["part_elargi"] = com.intersection(elargi).area / com["surf"]
    seuil = conf.get("seuil_commune", 0.05)
    com = com[com["part_elargi"] >= seuil].copy()
    inter = gpd.overlay(com[["code", "geometry"]], sb[["code", "geometry"]].rename(columns={"code": "sous_bassin"}), how="intersection")
    inter["a"] = inter.area
    principal = inter.sort_values("a").groupby("code").last()["sous_bassin"]
    com["sous_bassin"] = com["code"].map(principal)

    # Écriture
    def simplifier(g):
        return g.simplify(TOLERANCE_M)

    perims = gpd.GeoDataFrame([
        {"nature": "perimetre", "code": "strict", "nom": st["libelle"], "surface_km2": round(strict.area / 1e6, 1), "geometry": strict},
        {"nature": "perimetre", "code": "elargi", "nom": el.get("libelle", "Périmètre élargi"), "surface_km2": round(elargi.area / 1e6, 1), "geometry": elargi},
    ], crs=L93)
    sb["nature"] = "sous_bassin"
    sortie = pd.concat([perims, sb[["nature", "code", "nom", "origine", "surface_km2", "geometry"]]], ignore_index=True)
    sortie["geometry"] = simplifier(sortie.geometry)
    sortie = gpd.GeoDataFrame(sortie, crs=L93).to_crs(4326)
    sortie.to_file(os.path.join(DOSSIER, ident + ".geojson"), driver="GeoJSON", COORDINATE_PRECISION=5)

    com["surface_km2"] = (com["surf"] / 1e6).round(2)
    cg = com[["code", "nom", "codeDepartement", "surface_km2", "part_strict", "part_elargi", "sous_bassin", "geometry"]].copy()
    cg["part_strict"] = cg["part_strict"].round(3)
    cg["part_elargi"] = cg["part_elargi"].round(3)
    cg["geometry"] = simplifier(cg.geometry)
    cg.to_crs(4326).to_file(os.path.join(DOSSIER, ident + "_communes.geojson"), driver="GeoJSON", COORDINATE_PRECISION=5)
    cg.drop(columns="geometry").sort_values("code").to_csv(os.path.join(DOSSIER, ident + "_communes.csv"), index=False,
                                                           sep=";", encoding="utf-8", quoting=csv.QUOTE_MINIMAL)

    bilan = {"strict_km2": round(strict.area / 1e6), "elargi_km2": round(elargi.area / 1e6),
             "sous_bassins": len(sb), "communes": len(cg),
             "communes_strict_50pct": int((cg["part_strict"] >= 0.5).sum()),
             "departements": cg["codeDepartement"].value_counts().to_dict()}
    return bilan


if __name__ == "__main__":
    print(json.dumps(construire(sys.argv[1] if len(sys.argv) > 1 else "garonne_amont"), ensure_ascii=False, indent=2))
