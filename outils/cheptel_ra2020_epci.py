# -*- coding: utf-8 -*-
"""Cheptel du recensement agricole 2020 par EPCI, ramené au périmètre du PTGE (pour les régions sans fichier communal).

Source : Agreste, RA 2020, cheptels par EPCI (``6-Adaptation/03. Elevage/RA_2020_cheptel_EPCI.csv``, France entière).
Rattachement commune → EPCI : geo.api.gouv.fr (copie dans ``donnees/ra2020/communes_epci/communes_<dep>.json``).

Méthode : chaque morceau d'EPCI (EPCI × département) reçoit la part de sa surface située dans le bassin
(somme des surfaces communales × part_strict / surface du morceau). Les têtes par catégorie sont converties
en UGB « alimentation totale » avec les coefficients ci-dessous (Eurostat, proches de ceux d'Agreste).
Le fichier contient quelques lignes en double pour un même EPCI et une même catégorie, avec des valeurs différentes :
on garde la plus petite valeur non secrète et on compte ces cas (voir « doublons »).

    python outils/cheptel_ra2020_epci.py isle
"""
import csv
import json
import os
import sys

ICI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ICI, "..", "..", "03. Elevage", "RA_2020_cheptel_EPCI.csv")
# catégorie RA (feuille la plus fine sans double compte) : (coefficient UGB, regroupement)
UGB = {"1.11.1": (1.0, "vaches_laitieres"), "1.11.2": (0.9, "vaches_allaitantes"), "1.11.3": (1.0, "bovins"),
       "1.12": (0.4, "bovins"), "1.14": (0.7, "bovins"), "1.15": (1.0, "bovins"), "1.16": (0.7, "bovins"), "1.17": (0.8, "bovins"),
       "2": (0.8, "equidé"),
       "3.11": (0.15, "caprins"), "3.12": (0.1, "caprins"), "3.13": (0.1, "caprins"), "3.14": (0.1, "caprins"),
       "4.11": (0.15, "ovins"), "4.12": (0.15, "ovins"), "4.13": (0.1, "ovins"), "4.14": (0.1, "ovins"), "4.15": (0.1, "ovins"),
       "5.11": (0.5, "porcin"), "5.12": (0.027, "porcin"), "5.13": (0.3, "porcin"), "5.14": (0.3, "porcin"),
       "6": (0.02, "lapins"),
       "7.11.1": (0.014, "volailles"), "7.11.2": (0.014, "volailles"), "7.11.3": (0.007, "volailles"), "7.11.4": (0.007, "volailles"),
       "7.12": (0.03, "volailles"), "7.13": (0.02, "volailles"), "7.14": (0.01, "volailles"), "7.15": (0.001, "volailles"),
       "7.16": (0.35, "volailles"), "7.17": (0.001, "volailles"), "7.18": (0.014, "volailles"), "7.19": (0.001, "volailles")}


def main(ident):
    per = os.path.join(ICI, "donnees", "perimetres", f"{ident}_communes.csv")
    communes = {r["code"]: r for r in csv.DictReader(open(per, encoding="utf-8"), delimiter=";")}
    deps = sorted({r["codeDepartement"] for r in communes.values()})
    surf_morceau, dans_bassin, epci_de = {}, {}, {}
    for d in deps:
        for c in json.load(open(os.path.join(ICI, "donnees", "ra2020", "communes_epci", f"communes_{d}.json"), encoding="utf-8")):
            k = (c.get("codeEpci"), d)
            surf_morceau[k] = surf_morceau.get(k, 0) + (c.get("surface") or 0)
            if c["code"] in communes:
                epci_de[c["code"]] = k
                dans_bassin[k] = dans_bassin.get(k, 0) + (c.get("surface") or 0) * float(communes[c["code"]]["part_strict"] or 0)
    poids = {k: dans_bassin[k] / surf_morceau[k] for k in dans_bassin if surf_morceau.get(k)}
    vals = {}   # (morceau, catégorie) -> liste de (valeur, secret)
    for x in csv.DictReader(open(SRC, encoding="utf-8-sig"), delimiter=";"):
        if not x["GEO"].startswith("EPCI") or x["N027"] != "040.01" or x["N122"] != "0" or x["ra_cheptel2"] not in UGB:
            continue
        k = (x["GEO"][6:], x["GEO"][4:6])
        if k in poids:
            vals.setdefault((k, x["ra_cheptel2"]), []).append(None if x["Secret"] == "oui" or x["VALEUR_EXTRAPOLEE"] == "" else float(x["VALEUR_EXTRAPOLEE"]))
    tot, secret, doublons, sb = {"ugb_total": 0.0}, 0, 0, {}
    sb_de_morceau = {}
    for code, k in epci_de.items():
        sb_de_morceau.setdefault(k, {}).setdefault(communes[code]["sous_bassin"], 0)
        sb_de_morceau[k][communes[code]["sous_bassin"]] += float(communes[code]["part_strict"] or 0)
    for (k, cat), lv in vals.items():
        ok = [v for v in lv if v is not None]
        if len(lv) > 1:
            doublons += 1
        if not ok:
            secret += 1
            continue
        v = min(ok) * poids[k]
        coef, grp = UGB[cat]
        tot[grp] = tot.get(grp, 0) + v
        tot["ugb_total"] += v * coef
        r = sb_de_morceau.get(k, {}); s_tot = sum(r.values()) or 1
        for s, p in r.items():
            sb[s] = sb.get(s, 0) + v * coef * p / s_tot
    tot["bovins"] = tot.get("bovins", 0) + tot.get("vaches_laitieres", 0) + tot.get("vaches_allaitantes", 0)
    res = {"meta": {"source": "Agreste, recensement agricole 2020, cheptels par EPCI (France entière)",
                    "methode": "Cheptel de chaque EPCI pondéré par la part de sa surface dans le bassin, converti en UGB alimentation totale "
                               "(coefficients Eurostat). Les catégories sous secret statistique ne sont pas comptées ; quelques doublons du fichier "
                               "source sont résolus en gardant la plus petite valeur. Répartition uniforme du cheptel dans chaque EPCI : estimation.",
                    "communes_perimetre": len(communes), "communes_trouvees": len(epci_de), "epci": len(poids),
                    "doublons": doublons, "echelle": "EPCI"},
           "total": tot, "communes_secret": {"ugb_total": secret}, "ugb_par_sous_bassin": sb,
           "epci": {f"{k[0]}_{k[1]}": round(p, 4) for k, p in poids.items()}}
    f = os.path.join(ICI, "donnees", "ra2020", f"{ident}_cheptel{'' if len(sys.argv) < 3 else '_' + sys.argv[2]}.json")
    json.dump(res, open(f, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f, {k: round(v) for k, v in tot.items()}, "secret", secret, "doublons", doublons, "epci", len(poids), "communes", len(epci_de))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "isle")
