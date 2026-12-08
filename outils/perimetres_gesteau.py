# -*- coding: utf-8 -*-
"""Périmètres descriptifs des PTGE d'après la couche Gest'eau (Sandre, « Ptge », EPSG:4326).

Entrée : l'archive téléchargée sur Gest'eau (ptge_metropole_shp.zip), gardée hors dépôt dans ptge/_gesteau/<date>/.
Sortie : un GeoJSON simplifié par PTGE dans donnees/perimetres/gesteau/<code>.geojson, avec seulement le code, le nom,
l'état de la démarche et la source (aucune donnée personnelle : les animateurs ne sont pas dans cette couche).

    python outils/perimetres_gesteau.py ..\\ptge\\_gesteau\\2026-12-07\\ptge_metropole_shp.zip
"""
import json
import os
import sys

import geopandas as gpd

ICI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SORTIE = os.path.join(ICI, "donnees", "perimetres", "gesteau")
TOLERANCE = 0.001   # degrés (≈ 100 m) : suffisant pour une carte de périmètre


def main(archive: str) -> None:
    date = os.path.basename(os.path.dirname(os.path.abspath(archive)))
    g = gpd.read_file(f"zip://{archive}!ptge_shape.shp")
    os.makedirs(SORTIE, exist_ok=True)
    n = 0
    for _, r in g.iterrows():
        if not r["code"] or r.geometry is None:
            continue
        geo = r.geometry.simplify(TOLERANCE, preserve_topology=True)
        f = {"type": "Feature", "geometry": json.loads(gpd.GeoSeries([geo]).to_json())["features"][0]["geometry"],
             "properties": {"nature": "perimetre", "code": "gesteau", "code_ptge": r["code"], "nom": r["nom"],
                            "etat": (r["lb_etat"] or "").replace("d?a", "d'a").replace("?", "œ"),
                            "source": f"Gest'eau (Sandre, couche Ptge), extraction du {date}"}}
        with open(os.path.join(SORTIE, r["code"] + ".geojson"), "w", encoding="utf-8") as h:
            json.dump({"type": "FeatureCollection", "features": [f]}, h, ensure_ascii=False, separators=(",", ":"))
        n += 1
    print(f"{n} périmètres écrits dans {SORTIE}")


if __name__ == "__main__":
    main(sys.argv[1])
