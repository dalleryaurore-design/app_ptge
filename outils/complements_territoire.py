# -*- coding: utf-8 -*-
"""
Compléments au jeu de données d'un territoire (décisions du 09/12/2026)
======================================================================
Appelés par ``construire_territoire.py`` après l'assemblage, ou seuls sur le jeu existant :

    python outils/complements_territoire.py [garonne_amont]

1. ``ajouter_mais_semence`` : maïs semence sous contrat dans les types irrigués de la vallée et du canal de
   Saint-Martory. Part du maïs irrigué : 20 % (ESTIMATION). En Occitanie, maïs et sorgho semence ≈ 25 000 ha (50 % des
   50 000 ha de semences, dont 3/4 dans le Gers, le Tarn-et-Garonne, le Tarn, la Haute-Garonne et l'Ariège), pour
   107 533 ha irrigués de maïs grain et semence (Agreste Occitanie Études n° 310, 2023, d'après le RA 2020) : ≈ 23 %.
   Le RPG ne distingue pas le maïs semence (code MIS) : la part locale est à demander à l'AGPM / FNAMS et aux semenciers.
   Économie : marge brute ≈ 2 750 €/ha avant main-d'œuvre de castration (CA Landes 2021 : 2 710 €/ha ; témoignage d'un
   multiplicateur des Landes, Réussir 2025 : 2 800 €/ha), 20 à 25 h/ha de main-d'œuvre ; rendement de référence 3,39 t/ha
   (maïs semence, Occitanie, moyenne 2017-2021, statistique agricole annuelle, Insee Conjoncture Occitanie n° 37, 2023).
   Le prix est déduit : (marge brute + charges hors main-d'œuvre) ÷ rendement de référence.
2. ``caler_ymax`` : rendement maximal du maïs grain et du maïs semence calé pour que le rendement simulé de la situation
   actuelle (moyenne des années types, types irrigants) égale le rendement observé : maïs grain irrigué 10,47 t/ha
   (Occitanie, moyenne 2017-2021, même source). Écrit ``donnees/abaques/<id>/ymax.csv`` (rendement = rendement relatif de
   l'abaque × Ymax). En attendant les rendements maximaux d'OPTIRRIG. Soja et sorgho ne sont pas recalés : le rendement
   simulé du soja irrigué (3,33 t/ha) dépasse déjà la moyenne de tout le soja d'Occitanie (2,59 t/ha, irrigué et sec, même
   source) et celui du sorgho irrigué (7,24 t/ha) est plausible ; la SAA publiée ne donne pas le sorgho.
"""
from __future__ import annotations

import csv
import json
import os
import sys

ICI = os.path.dirname(os.path.abspath(__file__))
RACINE = os.path.dirname(ICI)
DON = os.path.join(RACINE, "donnees")
sys.path.insert(0, RACINE)

PART_SEMENCE = {"T1": 0.20, "T2": 0.20}
SOURCE_SAA = ("Statistique agricole annuelle, Occitanie, moyenne 2017-2021 (Insee Conjoncture Occitanie n° 37, juin 2023, "
              "« Agriculture - Entre sécheresse précoce et marchés déstabilisés », figure 2) : https://www.insee.fr/fr/statistiques/7622667")
CIBLES = {"mais_grain": (10.471, "maïs grain irrigué 104,71 q/ha"), "mais_semence": (3.391, "maïs semence 33,91 q/ha")}
MB_SEMENCE, CH_HORS_MO, HEURES, COUT_HEURE = 2750.0, 900.0, 22.5, 15.0


def part_semence(ident: str) -> dict:
    """Part du maïs irrigué en maïs semence par type : bloc « part_mais_semence » de la configuration du territoire."""
    f = os.path.join(DON, "configurations", f"{ident}.json")
    if os.path.exists(f):
        with open(f, encoding="utf-8") as h:
            c = json.load(h)
        if "part_mais_semence" in c:
            return c["part_mais_semence"] or {}
    return PART_SEMENCE


def ajouter_mais_semence(d: dict, parts: dict = None) -> dict:
    parts = PART_SEMENCE if parts is None else parts
    cu = d["cultures"]
    if "mais_grain" not in cu or not parts:
        return d
    g = cu["mais_grain"]
    k = 3.6 / 10.7   # rapport des rendements maximaux de l'abaque CropWat (maïs semence / maïs grain)
    y_ref = CIBLES["mais_semence"][0]
    mo = HEURES * COUT_HEURE
    cu["mais_semence"] = {
        "libelle": "Maïs semence (sous contrat)", "unite": "t/ha",
        "prix": round((MB_SEMENCE + CH_HORS_MO) / y_ref), "charges_ope": round(CH_HORS_MO + mo),
        "filiere": None, "sensibilite_secheresse": 1.0,
        "courbes": {s: [round(v[0] * k, 2), round(v[1] * k, 2), v[2]] for s, v in g["courbes"].items()},
        "source_prix": ("Prix équivalent déduit de la marge brute (≈ 2 750 €/ha avant main-d'œuvre : CA Landes 2021, 2 710 €/ha ; "
                        "Réussir, 4 février 2025, 2 800 €/ha) et du rendement de référence 3,39 t/ha (SAA Occitanie 2017-2021). "
                        "ESTIMATION : contrats réels à obtenir auprès des semenciers et de l'AGPM / FNAMS."),
        "source_charges": (f"Charges hors main-d'œuvre ≈ maïs grain ({CH_HORS_MO:.0f} €/ha, semences de base fournies par l'obtenteur) "
                           f"+ castration et épuration {HEURES} h/ha × {COUT_HEURE:.0f} €/h (Réussir 2025 : 20 à 25 h/ha). ESTIMATION."),
        "indice_charges": None, "priorite": 1,
        "source_courbes": "Abaque CropWat provisoire (culture mais_semence) ; rendement maximal calé sur la SAA (ymax.csv)",
        "note": "Culture sous contrat : servie en priorité dans la stratégie « priorité par culture ». Filière semences (stations) à documenter.",
    }
    for t in d["types"]:
        p = parts.get(t["id"])
        if not p or "mais_grain" not in t["irrigue"] or "mais_semence" in t["irrigue"]:
            continue
        ha = t["irrigue"]["mais_grain"]
        t["irrigue"]["mais_grain"] = round(ha * (1 - p), 1)
        t["irrigue"]["mais_semence"] = round(ha * p, 1)
        t["note_semence"] = (f"{p:.0%} du maïs irrigué en maïs semence sous contrat (ESTIMATION, Occitanie ≈ 23 % : Agreste "
                             "Occitanie Études n° 310, 2023). À valider avec l'OUGC et les semenciers.")
    hyp = [h for h in d["hypotheses"] if h["cle"] != "part_mais_semence"]
    hyp.append({"cle": "part_mais_semence", "libelle": "Part du maïs irrigué conduite en maïs semence (vallée, Saint-Martory)",
                "categorie": "Agriculture", "valeur": 0.2, "unite": "", "statut": "estimation",
                "source": "Occitanie : maïs et sorgho semence ≈ 25 000 ha pour 107 533 ha irrigués de maïs (Agreste Occitanie Études "
                          "n° 310, 2023) ; part locale non connue (le RPG ne distingue pas le maïs semence)",
                "confiance": "faible", "min": 0.1, "max": 0.35})
    d["hypotheses"] = hyp
    return d


def _rendements_simules(d: dict) -> dict:
    from moteur import scenario as S
    ctx = S.contexte(d, {}, None)
    r = S.simuler(ctx, {"id": "actuel", "leviers": {}}, horizon="2025")
    poids = {a["id"]: a["poids"] for a in d["annees_types"]}
    out = {}
    for c in CIBLES:
        num = den = 0.0
        for an, a in r["annees"].items():
            for t in a["types"].values():
                for l in t["lignes"]:
                    if l["culture"] == c and l["irrigue"]:
                        w = poids.get(an, 0) * l["ha"] * t["n"]
                        num += w * l["rendement"]
                        den += w
        out[c] = num / den if den else None
    return out


def caler_ymax(d: dict, iterations: int = 3) -> dict:
    """Écrit ymax.csv pour que le rendement simulé moyen (situation actuelle) égale le rendement observé."""
    dossier = os.path.join(DON, "abaques", d.get("abaques", d.get("id")))
    f = os.path.join(dossier, "ymax.csv")
    base = {"mais_grain": 10.7, "mais_semence": 3.6}   # rendement maximal de l'abaque CropWat (rendement relatif = 1)
    ymax = dict(base)
    if os.path.exists(f):
        os.remove(f)
    from moteur import courbes
    courbes._CACHE.clear()
    sim = {}
    for _ in range(iterations):
        sim = _rendements_simules(d)
        for c, (cible, _) in CIBLES.items():
            if sim.get(c):
                ymax[c] = ymax[c] * cible / sim[c]
        with open(f, "w", encoding="utf-8", newline="") as h:
            w = csv.writer(h, delimiter=";")
            w.writerow(["culture", "pra", "sol", "ymax", "source"])
            for c, (cible, lib) in CIBLES.items():
                w.writerow([c, "", "", round(ymax[c], 2),
                            f"Calé pour retrouver le rendement observé ({lib}) en situation actuelle ; {SOURCE_SAA}. "
                            "Provisoire, en attendant OPTIRRIG."])
        from moteur import courbes
        courbes._CACHE.clear()   # relire l'abaque avec le nouveau ymax.csv
    sim = _rendements_simules(d)
    return {"ymax": {c: round(v, 2) for c, v in ymax.items()}, "simule": {c: round(v, 2) for c, v in sim.items() if v}}


if __name__ == "__main__":
    tid = sys.argv[1] if len(sys.argv) > 1 else "garonne_amont"
    chemin = os.path.join(DON, f"territoire_{tid}.json")
    with open(chemin, encoding="utf-8") as h:
        d = json.load(h)
    if "mais_semence" not in d["cultures"]:
        d = ajouter_mais_semence(d, part_semence(tid))
    with open(chemin, "w", encoding="utf-8") as h:
        json.dump(d, h, ensure_ascii=False, indent=1)
    from moteur import scenario as S
    print(caler_ymax(S.charger_donnees(tid)))
