# -*- coding: utf-8 -*-
"""
Climat journalier par maille (pluie et ET0) pour le bilan CropWat
=================================================================
Deux sources, au choix, qui écrivent le même format ``donnees/climat/<id>_<source>.csv`` :
    id_maille;date;P_mm;ET0_mm

* ``sim2``      SAFRAN-SIM2 quotidien de Météo-France (référence française, maille 8 km), fichiers annuels
                ``QUOT_SIM2_<année>.csv.gz`` publiés sur data.gouv.fr (« Données changement climatique - SIM
                quotidienne »). Les fichiers sont lus dans un dossier local : sur ce poste, le stockage de
                Météo-France (meteofrance.s3.sbg.io.cloud.ovh.net) refuse les connexions des scripts ; les
                télécharger depuis un navigateur. P = PRELIQ_Q + PRENEI_Q ; ET0 = ETP_Q (Penman-Monteith).
                Clé de jointure : LAMBX, LAMBY (hm, Lambert II étendu), identiques à la grille SAFRAN.
* ``openmeteo`` ERA5-Land (Copernicus, maille 0,1°) via l'API d'archives d'Open-Meteo : précipitations et ET0
                FAO-56 Penman-Monteith calculée par Open-Meteo, au point représentatif de chaque maille.
                Solution de remplacement en attendant SIM2.

    python outils/climat.py garonne_amont openmeteo 2003 2022
    python outils/climat.py garonne_amont sim2 2003 2022 <dossier_des_fichiers_QUOT_SIM2>
"""
from __future__ import annotations

import csv
import gzip
import io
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
CROPWAT = os.path.join(RACINE, "donnees", "cropwat")
SORTIE = os.path.join(RACINE, "donnees", "climat")
CTX = ssl.create_default_context(cafile=certifi.where())
URL_OM = "https://archive-api.open-meteo.com/v1/archive"


def mailles(ident: str) -> pd.DataFrame:
    return pd.read_csv(os.path.join(CROPWAT, f"{ident}_mailles.csv"), sep=";")


# Saison utile au bilan : du 1er mars (sol supposé à la capacité au champ après l'hiver) au 15 octobre
SAISON = ("03-01", "10-15")


# Modèle de réanalyse demandé à Open-Meteo. « era5_land » ne renvoie ni pluie ni ET0 journalières (valeurs vides) ;
# « era5 » (0,25°, série homogène de 1940 à aujourd'hui) est retenu.
MODELE_OM = os.environ.get("MODELE_OPENMETEO", "era5")


def _om(lat, lon, debut, fin):
    q = urllib.parse.urlencode({"latitude": lat, "longitude": lon, "start_date": debut, "end_date": fin,
                                "models": MODELE_OM, "timezone": "Europe/Paris",
                                "daily": "precipitation_sum,et0_fao_evapotranspiration"})
    for essai in range(40):
        try:
            with urllib.request.urlopen(URL_OM + "?" + q, context=CTX, timeout=120) as rep:
                d = json.load(rep)["daily"]
            x = pd.DataFrame({"date": d["time"], "P_mm": d["precipitation_sum"], "ET0_mm": d["et0_fao_evapotranspiration"]})
            if x[["P_mm", "ET0_mm"]].isna().mean().max() > 0.05:
                raise SystemExit(f"Open-Meteo ({MODELE_OM}) renvoie des valeurs vides pour {lat}, {lon}, {debut}–{fin}")
            return x
        except urllib.error.HTTPError as e:
            if e.code != 429 or essai == 39:
                raise
            print("limite de débit Open-Meteo atteinte : pause de 15 min", flush=True)
            time.sleep(900)
        except OSError:
            time.sleep(30)
    raise RuntimeError("Open-Meteo injoignable")


def openmeteo(ident: str, an1: int, an2: int) -> dict:
    """Open-Meteo limite le volume demandé (par heure et par jour) : on ne demande que la saison utile, année par
    année, avec un cache par maille et par année ; une interruption se reprend là où elle s'est arrêtée."""
    m = mailles(ident)
    cache = os.path.join(SORTIE, "cache_openmeteo", ident)
    os.makedirs(cache, exist_ok=True)
    # ERA5 a une maille de 0,25° : plusieurs mailles SAFRAN (8 km) tombent sur le même point de grille.
    # On télécharge chaque point ERA5 une seule fois, pour toute la période.
    pas = 0.25 if MODELE_OM == "era5" else 0.1
    m["pt"] = [f"{round(la / pas) * pas:.2f}_{round(lo / pas) * pas:.2f}" for la, lo in zip(m.lat, m.lon)]
    points = sorted(m["pt"].unique())
    serie = {}
    for k, pt in enumerate(points, 1):
        f = os.path.join(cache, f"{MODELE_OM}_{pt}_{an1}_{an2}.csv")
        if not os.path.exists(f):
            la, lo = (float(v) for v in pt.split("_"))
            _om(la, lo, f"{an1}-{SAISON[0]}", f"{an2}-{SAISON[1]}").to_csv(f, sep=";", index=False)
            time.sleep(1)
        x = pd.read_csv(f, sep=";")
        serie[pt] = x[(x["date"].str[5:] >= SAISON[0]) & (x["date"].str[5:] <= SAISON[1])]
        print(f"{k}/{len(points)} points ERA5", flush=True)
    morceaux = [serie[r.pt].assign(id_maille=int(r.id_maille))[["id_maille", "date", "P_mm", "ET0_mm"]]
                for _, r in m.iterrows()]
    return _ecrire(ident, "openmeteo", pd.concat(morceaux))


def sim2(ident: str, an1: int, an2: int, dossier: str) -> dict:
    m = mailles(ident)
    cle = {(int(a), int(b)): int(i) for i, a, b in zip(m.id_maille, m.lambx, m.lamby)}
    lignes = []
    for an in range(an1, an2 + 1):
        f = os.path.join(dossier, f"QUOT_SIM2_{an}.csv.gz")
        if not os.path.exists(f):
            raise SystemExit(f"Fichier manquant : {f}")
        with gzip.open(f, "rt", encoding="utf-8") as fh:        # lecture en flux : le fichier national est gros
            lec = csv.reader(fh, delimiter=";")
            ent = next(lec)
            ix, iy, idt = ent.index("LAMBX"), ent.index("LAMBY"), ent.index("DATE")
            ipl, ipn, ietp = ent.index("PRELIQ_Q"), ent.index("PRENEI_Q"), ent.index("ETP_Q")
            for l in lec:
                i = cle.get((int(l[ix]), int(l[iy])))
                if i is None:
                    continue
                dt = l[idt]
                if not (SAISON[0] <= f"{dt[4:6]}-{dt[6:8]}" <= SAISON[1]):
                    continue
                lignes.append((i, f"{dt[:4]}-{dt[4:6]}-{dt[6:8]}", float(l[ipl]) + float(l[ipn]), float(l[ietp])))
    return _ecrire(ident, "sim2", pd.DataFrame(lignes, columns=["id_maille", "date", "P_mm", "ET0_mm"]))


def _ecrire(ident: str, source: str, df: pd.DataFrame) -> dict:
    df = df.sort_values(["id_maille", "date"])
    os.makedirs(SORTIE, exist_ok=True)
    f = os.path.join(SORTIE, f"{ident}_{source}.csv")
    df.to_csv(f, sep=";", index=False)
    a = df.assign(an=df["date"].str[:4]).groupby(["id_maille", "an"])[["P_mm", "ET0_mm"]].sum()
    return {"fichier": f, "mailles": int(df["id_maille"].nunique()), "jours": int(df["date"].nunique()),
            "valeurs_manquantes": int(df[["P_mm", "ET0_mm"]].isna().sum().sum()),
            "P_annuelle_mm_mediane": round(a["P_mm"].median()), "ET0_annuelle_mm_mediane": round(a["ET0_mm"].median())}


if __name__ == "__main__":
    ident, source, a1, a2 = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
    res = openmeteo(ident, a1, a2) if source == "openmeteo" else sim2(ident, a1, a2, sys.argv[5])
    print(json.dumps(res, ensure_ascii=False, indent=2))
