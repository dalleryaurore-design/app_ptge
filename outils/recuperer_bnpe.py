# -*- coding: utf-8 -*-
"""
Prélèvements d'eau par commune et par usage (BNPE 2018, synthèse OFB)
====================================================================
Source : « Synthèse des prélèvements en eau (commune) (source BNPE, traitement OFB 2020) », Office français de la
biodiversité, data.gouv.fr (service WFS ``usage:us_omon_prelevement_eau_com_2018_ofb_pol_3857`` de wxs.ofb.fr).
Volumes prélevés en 2018 déclarés à la Banque nationale des prélèvements quantitatifs en eau (redevances des agences de
l'eau), rattachés à la commune de l'ouvrage, par usage : irrigation (irr), eau potable (aep), industrie (ind),
énergie (ene), canaux (can), autres (aut). Une seule année : l'API Hub'Eau « prélèvements », qui donne les chroniques
annuelles par ouvrage, renvoyait une erreur serveur (HTTP 500) le 06/12/2026 ; à reprendre pour 2012-2023.

Limites : prélèvements soumis à redevance seulement (au-dessus du seuil de 10 000 m³/an, 7 000 m³ en ZRE) ; le
volume est compté à la commune du point de prélèvement, pas à celle des parcelles irriguées ; l'eau du canal de
Saint-Martory est comptée à la prise (usage « canaux » ou irrigation selon la déclaration).

    python outils/recuperer_bnpe.py garonne_amont

Sortie : donnees/prelevements/<id>_bnpe_2018.csv (code;nb_ouv_irr;vol_irr;vol_aep;vol_ind;vol_can;vol_ene;vol_aut)
         donnees/prelevements/<id>_bnpe_2018.json (sommes par sous-bassin et pour le périmètre, en m³)
"""
from __future__ import annotations

import json
import os
import ssl
import sys
import urllib.parse
import urllib.request

import certifi
import pandas as pd

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DON = os.path.join(RACINE, "donnees")
CTX = ssl.create_default_context(cafile=certifi.where())
WFS = "https://wxs.ofb.fr/geoserver/usage/ows"
COUCHE = "usage:us_omon_prelevement_eau_com_2018_ofb_pol_3857"
CHAMPS = ["insee_com", "nb_ouv_irr", "vol_irr", "vol_aep", "vol_ind", "vol_can", "vol_ene", "vol_aut"]


def lot(codes):
    q = urllib.parse.urlencode({"service": "WFS", "version": "2.0.0", "request": "GetFeature", "typename": COUCHE,
                                "outputFormat": "application/json", "propertyName": ",".join(CHAMPS),
                                "cql_filter": "insee_com IN (%s)" % ",".join("'%s'" % c for c in codes)})
    with urllib.request.urlopen(WFS + "?" + q, context=CTX, timeout=180) as r:
        return [f["properties"] for f in json.load(r)["features"]]


def main(ident: str) -> dict:
    com = pd.read_csv(os.path.join(DON, "perimetres", f"{ident}_communes.csv"), sep=None, engine="python", dtype={"code": str})
    com["code"] = com["code"].str.zfill(5)
    codes = list(com["code"])
    lignes = []
    for i in range(0, len(codes), 80):
        lignes += lot(codes[i:i + 80])
    t = pd.DataFrame(lignes).rename(columns={"insee_com": "code"})
    for c in CHAMPS[1:]:
        t[c] = pd.to_numeric(t[c], errors="coerce").fillna(0.0)
    t = com[["code", "nom", "sous_bassin", "part_elargi"]].merge(t, on="code", how="left").fillna(
        {c: 0.0 for c in CHAMPS[1:]})
    dest = os.path.join(DON, "prelevements")
    os.makedirs(dest, exist_ok=True)
    t.to_csv(os.path.join(dest, f"{ident}_bnpe_2018.csv"), sep=";", index=False)
    vol = [c for c in CHAMPS if c.startswith("vol_")]
    sb = t.groupby("sous_bassin")[vol + ["nb_ouv_irr"]].sum().round(0)
    res = {"meta": {"source": "BNPE 2018, synthèse communale OFB (traitement 2020), data.gouv.fr, service WFS " + COUCHE,
                    "unite": "m³ prélevés en 2018", "communes": len(t), "communes_trouvees": int(t["vol_irr"].notna().sum()),
                    "rattachement": "commune du point de prélèvement"},
           "perimetre": t[vol + ["nb_ouv_irr"]].sum().round(0).to_dict(),
           "sous_bassins": sb.to_dict(orient="index")}
    json.dump(res, open(os.path.join(dest, f"{ident}_bnpe_2018.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return res


if __name__ == "__main__":
    r = main(sys.argv[1])
    print(json.dumps(r["perimetre"], ensure_ascii=False))
    print(json.dumps(r["sous_bassins"], ensure_ascii=False))
