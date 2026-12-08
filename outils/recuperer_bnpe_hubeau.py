# -*- coding: utf-8 -*-
"""
Prélèvements d'irrigation déclarés, chronique annuelle par commune et par sous-bassin (BNPE, API Hub'Eau)
=======================================================================================================
Source : API Hub'Eau « Prélèvements en eau » (https://hubeau.eaufrance.fr/page/api-prelevements-eau), données de la
Banque nationale des prélèvements quantitatifs en eau (BNPE, OFB et agences de l'eau), usage « IRRIGATION » (IRR).
Volumes annuels déclarés pour la redevance « prélèvement », par ouvrage, rattachés à la commune de l'ouvrage.

Remplace la synthèse 2018 (outils/recuperer_bnpe.py) : l'API, en erreur le 06/12/2026, répond de nouveau le 07/12/2026.

Limites : seuls les prélèvements soumis à redevance (au-dessus de 10 000 m³/an, 7 000 m³ en zone de répartition des
eaux) ; volume compté à la commune du point de prélèvement, pas à celle des parcelles ; une commune à cheval sur deux
sous-bassins est entièrement rattachée à son sous-bassin principal ; les dernières années peuvent être incomplètes
(déclarations en cours de traitement).

    python outils/recuperer_bnpe_hubeau.py garonne_amont 2012 2023

Sortie : donnees/prelevements/<id>_bnpe_hubeau.json
         {meta, annees, perimetre: {annee: m³}, sous_bassins: {code hydro: {annee: m³}}, ouvrages: {annee: nb}}
"""
from __future__ import annotations

import json
import os
import ssl
import sys
import time
import urllib.parse
import urllib.request

import certifi
import pandas as pd

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DON = os.path.join(RACINE, "donnees")
CTX = ssl.create_default_context(cafile=certifi.where())
API = "https://hubeau.eaufrance.fr/api/v1/prelevements/chroniques"


def chronique(departement: str, annee: int) -> list:
    """Toutes les lignes d'irrigation d'un département pour une année (pagination de l'API)."""
    out, page = [], 1
    while True:
        q = urllib.parse.urlencode({"code_departement": departement, "annee": annee, "code_usage": "IRR", "size": 5000,
                                    "page": page, "fields": "code_ouvrage,code_commune_insee,annee,volume"})
        for essai in range(3):
            try:
                with urllib.request.urlopen(API + "?" + q, context=CTX, timeout=180) as r:
                    d = json.load(r)
                break
            except Exception:  # noqa: BLE001 - réseau : nouvel essai
                if essai == 2:
                    raise
                time.sleep(5)
        out += d.get("data") or []
        if not d.get("next"):
            return out
        page += 1


def main(ident: str, debut: int, fin: int) -> dict:
    com = pd.read_csv(os.path.join(DON, "perimetres", f"{ident}_communes.csv"), sep=None, engine="python", dtype={"code": str})
    com["code"] = com["code"].str.zfill(5)
    deps = sorted(com["codeDepartement"].astype(str).str.zfill(2).unique())
    sb_de = dict(zip(com["code"], com["sous_bassin"]))
    res = {"perimetre": {}, "sous_bassins": {}, "ouvrages": {}}
    for an in range(debut, fin + 1):
        lignes = [l for d in deps for l in chronique(d, an) if l.get("code_commune_insee") in sb_de and l.get("volume")]
        res["perimetre"][str(an)] = round(sum(l["volume"] for l in lignes))
        res["ouvrages"][str(an)] = len({l["code_ouvrage"] for l in lignes})
        for l in lignes:
            s = res["sous_bassins"].setdefault(sb_de[l["code_commune_insee"]], {})
            s[str(an)] = s.get(str(an), 0) + l["volume"]
        print(an, res["perimetre"][str(an)], "m³", res["ouvrages"][str(an)], "ouvrages")
    for s in res["sous_bassins"].values():
        for k in s:
            s[k] = round(s[k])
    res["meta"] = {"source": "BNPE (OFB, agences de l'eau), API Hub'Eau « Prélèvements en eau », usage irrigation",
                   "url": "https://hubeau.eaufrance.fr/page/api-prelevements-eau", "extraction": time.strftime("%Y-%m-%d"),
                   "unite": "m³ prélevés dans l'année", "rattachement": "commune du point de prélèvement, sous-bassin principal de la commune",
                   "communes": len(com), "departements": deps}
    res["annees"] = [str(a) for a in range(debut, fin + 1)]
    dest = os.path.join(DON, "prelevements")
    os.makedirs(dest, exist_ok=True)
    with open(os.path.join(dest, f"{ident}_bnpe_hubeau.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    return res


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]))
