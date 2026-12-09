# -*- coding: utf-8 -*-
"""
Part des prélèvements d'irrigation qui tombe les jours où le débit est sous le DOE au point nodal
================================================================================================
Remplace l'efficience de 0,12 reprise de l'étude Eaucéa (2020), qui ne devait servir que de comparaison.

Une baisse de prélèvement ne réduit le déficit au point nodal que les jours où le débit est sous le DOE (le déficit est la
somme des volumes manquants sous le DOE). Pour une baisse répartie comme les prélèvements d'irrigation dans la saison :

    part_temporelle(année) = Σ_jours sous DOE  part du prélèvement de la saison ce jour-là

On retient la moyenne des années dont le déficit encadre le déficit quinquennal (rangs 14 à 17 sur 19, années sèches 1 sur
5 environ). Données : débits moyens journaliers (QmnJ) de la Garonne à Marquefave, Hub'Eau, 2006-2025 (débits observés,
donc influencés par les prélèvements et le soutien d'étiage). Calendrier des prélèvements : calendrier mensuel CropWat de
chaque culture irriguée (donnees/cropwat/<id>_calendrier_irrigation.csv, outils/cropwat_calendrier.R), pondéré par les
surfaces irriguées des exploitations types ; à défaut, répartition type du maïs (juin 15 %, juillet 45 %, août 35 %,
septembre 5 %).

Usage : python outils/efficience_point_nodal.py [DOE en m³/s, défaut 25]
"""
import calendar
import json
import os
import statistics
import sys

ICI = os.path.dirname(os.path.abspath(__file__))
FICHIER = os.path.join(ICI, "..", "donnees", "hydrometrie", "marquefave_qmj.json")
REPARTITION = {6: 0.15, 7: 0.45, 8: 0.35, 9: 0.05}


CODES = {"mais_grain": "MIS", "mais_semence": "MIS", "mais_fourrage": "MIS", "soja": "SOJ", "sorgho": "SOG"}


def repartition_territoire(ident="garonne_amont"):
    """Répartition mensuelle des prélèvements : calendrier CropWat par culture × surfaces irriguées du territoire."""
    import csv
    f = os.path.join(ICI, "..", "donnees", "cropwat", f"{ident}_calendrier_irrigation.csv")
    t = os.path.join(ICI, "..", "donnees", f"territoire_{ident}.json")
    if not (os.path.exists(f) and os.path.exists(t)):
        return REPARTITION, "répartition type du maïs (estimation)"
    cal = {}
    for l in csv.DictReader(open(f, encoding="utf-8"), delimiter=";"):
        cal.setdefault(l["culture"], {})[int(l["mois"])] = float(l["part"])
    d = json.load(open(t, encoding="utf-8"))
    ha = {}
    for ty in d["types"]:
        for c, x in ty["irrigue"].items():
            code = CODES.get(c)
            if code in cal:
                ha[code] = ha.get(code, 0.0) + float(x) * ty["nombre"]
    tot = sum(ha.values())
    rep = {}
    for code, h in ha.items():
        for m, p in cal[code].items():
            rep[m] = rep.get(m, 0.0) + p * h / tot
    return {m: round(p, 4) for m, p in rep.items() if p > 0}, "calendrier CropWat par culture, pondéré par les surfaces irriguées"


def calculer(doe=25.0, repartition=None):
    repartition = repartition or repartition_territoire()[0]
    brut = json.load(open(FICHIER, encoding="utf-8"))["donnees"]
    jours = {}
    for date, q in brut:   # une valeur par jour (l'API peut renvoyer des doublons)
        jours[date] = q / 1000.0
    an = {}
    for date, q in jours.items():
        y, m, _ = map(int, date.split("-"))
        an.setdefault(y, []).append((m, q))
    lignes = []
    for y, L in sorted(an.items()):
        if len(L) < 330:
            continue
        deficit = sum(max(0.0, doe - q) * 86400 for _, q in L) / 1e6
        nj = {m: calendar.monthrange(y, m)[1] for m in repartition}
        part = sum(repartition[m] / nj[m] for m, q in L if m in repartition and q < doe)
        lignes.append({"annee": y, "deficit_mm3": round(deficit, 1), "part_temporelle": round(part, 3),
                       "jours_sous_doe": sum(1 for _, q in L if q < doe)})
    rang = sorted(lignes, key=lambda x: x["deficit_mm3"])
    n = len(rang)
    autour = rang[int(0.7 * n):int(0.9 * n)] or rang[-2:]
    return {"annees": lignes, "annees_quinquennales": [x["annee"] for x in autour],
            "deficit_quinquennal_mm3": rang[int(round(0.8 * (n - 1)))]["deficit_mm3"],
            "part_temporelle": round(statistics.mean(x["part_temporelle"] for x in autour), 2)}


if __name__ == "__main__":
    r = calculer(float(sys.argv[1]) if len(sys.argv) > 1 else 25.0)
    for x in r["annees"]:
        print(x)
    print("années autour du quinquennal :", r["annees_quinquennales"], "; déficit quinquennal ≈", r["deficit_quinquennal_mm3"], "Mm³")
    print("répartition mensuelle :", repartition_territoire())
    print("part des prélèvements tombant les jours sous le DOE :", r["part_temporelle"])
