# -*- coding: utf-8 -*-
"""
Génère un abaque OPTIRRIG FICTIF (maïs grain, sol profond) au format table longue attendu par
moteur/courbes.py, pour montrer comment les abaques remplacent les courbes à trois points.

    python donnees/generer_abaque_demo.py

Les valeurs ne sont PAS issues d'OPTIRRIG : elles imitent la forme d'un abaque (plusieurs saisons
climatiques par année type, plafonds de volume de 0 à 300 mm). À remplacer par les sorties réelles
d'OPTIRRIG transmises par l'INRAE (une ligne par culture × sol × année type × stratégie × saison × volume).
"""
import csv
import math
import os
import random

ICI = os.path.dirname(os.path.abspath(__file__))
SORTIE = os.path.join(ICI, "abaques", "gabarit", "FICTIF_mais_grain_profond.csv")


def main():
    random.seed(42)
    os.makedirs(os.path.dirname(SORTIE), exist_ok=True)
    lignes = []
    for annee, (y0, ymax, v95) in {"mediane": (8.4, 13.1, 185), "seche5": (6.6, 12.7, 235), "seche10": (5.4, 12.3, 270)}.items():
        for saison in range(1, 8):
            bruit_y, bruit_v = random.gauss(0, 0.25), random.gauss(0, 10)
            for v in range(0, 320, 20):
                # légère forme en S : les premiers apports, trop précoces, valorisent un peu moins bien
                k = math.log(20) / (v95 + bruit_v)
                s = 1 - math.exp(-k * v) * (1 + 0.6 * k * v)
                s95 = 1 - math.exp(-k * (v95 + bruit_v)) * (1 + 0.6 * k * (v95 + bruit_v))
                y = y0 + bruit_y + (ymax - y0) * min(s / s95 * 0.95, 1.0)
                lignes.append({"culture": "mais_grain", "sol": "profond", "annee_type": annee, "strategie": "pratique",
                               "saison": f"{annee}-{saison}", "volume_mm": v, "rendement": round(y, 2),
                               "source": "FICTIF - démonstration, non issu d'OPTIRRIG"})
    with open(SORTIE, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(lignes[0]), delimiter=";")
        w.writeheader()
        w.writerows(lignes)
    print(f"{len(lignes)} lignes écrites dans {SORTIE}")


if __name__ == "__main__":
    main()
