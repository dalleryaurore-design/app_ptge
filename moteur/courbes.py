# -*- coding: utf-8 -*-
"""
Courbes rendement-volume
========================
Interface unique entre les modèles agronomiques et le calcul économique.

Trois sources, dans l'ordre de priorité :

1. **Abaque par stratégie** (format attendu des abaques OPTIRRIG de l'INRAE, produit en attendant par CropWat :
   ``outils/abaque_construire.py``) : pour une culture × petite région agricole (PRA) × sol × type d'année
   (× calendrier de restriction × climat), un couple (volume, rendement) par stratégie d'irrigation :
   pluviale (V = 0, Y0), résilience, optimisée, confort. Les couples sont classés par volume et réduits à leur
   enveloppe concave croissante (un m³ supplémentaire ne rapporte jamais plus que le précédent, et une stratégie
   qui consomme plus sans rapporter plus est écartée) ; le rendement est interpolé linéairement entre eux.
   Colonnes : culture;pra;sol;strategie;annee_type;calendrier;climat;volume_mm;rendement
2. **Abaque par plafond de volume** (ancien format de démonstration, une ligne par saison et par plafond) :
   culture;sol;annee_type;strategie;volume_mm;rendement, stratégie « pratique », année médiane.
3. **Courbe à trois points** (Y0, Ymax, V95) du territoire, en attendant les abaques :

       Y(V) = Y0 + (Ymax − Y0) · (1 − exp(−k·V)),   k = ln(20) / V95

   La forme est concave et passe exactement par Y(V95) = Y0 + 0,95 (Ymax − Y0).

V95 = plus petit V tel que Y − Y0 ≥ 0,95 (Ymax − Y0) (fiche de cadrage OPTIRRIG, section 4).
Le module est sans dépendance d'interface : il peut être repris tel quel dans app_cout_irrigation_v3.
"""
from __future__ import annotations

import csv
import math
import os
from typing import Dict, List, Optional, Tuple

LN20 = math.log(20.0)
STRATEGIES = ("pluvial", "resilience", "optimisee", "confort")


class Courbe:
    """Réponse du rendement (t/ha) au volume apporté à la parcelle (mm)."""

    def __init__(self, y0: float, ymax: float, v95: float, points: Optional[List[Tuple[float, float]]] = None,
                 source: str = "3 points", par_annee: bool = False, strategies: Optional[Dict[str, Tuple[float, float]]] = None):
        self.y0 = max(y0, 0.0)
        self.ymax = max(ymax, self.y0)
        self.v95 = max(v95, 1.0)
        self.points = sorted(points) if points else None
        self.source = source
        self.par_annee = par_annee          # la courbe décrit déjà le type d'année (pas de facteur d'année à appliquer)
        self.strategies = strategies or {}  # couples (volume, rendement) bruts de l'abaque, pour l'affichage
        self.k = LN20 / self.v95

    # --- lecture -------------------------------------------------------------------------------
    def rendement(self, v_mm: float) -> float:
        v = max(v_mm, 0.0)
        if self.points:
            pts = self.points
            if v >= pts[-1][0]:
                return pts[-1][1]
            for (v1, y1), (v2, y2) in zip(pts, pts[1:]):
                if v1 <= v <= v2:
                    return y1 + (y2 - y1) * (v - v1) / (v2 - v1) if v2 > v1 else y2
            return pts[0][1]
        return self.y0 + (self.ymax - self.y0) * (1.0 - math.exp(-self.k * v))

    def v_max_utile(self) -> float:
        """Volume au-delà duquel le gain est négligeable (99,5 % du gain)."""
        if self.points:
            return self.points[-1][0]
        return math.log(200.0) / self.k

    def vopt(self, prix: float, cout_m3_preleve: float, efficience: float) -> float:
        """Volume (mm apportés) où le gain marginal égale le coût du m³ : prix·dY/dV = coût.

        dY/dV en t/ha par mm ; 1 mm apporté = 10 m³/ha apportés = 10/efficience m³ prélevés.
        """
        if prix <= 0 or self.ymax <= self.y0:
            return 0.0
        cout_par_mm = cout_m3_preleve * 10.0 / max(efficience, 0.05)
        if self.points:
            v = 0.0
            for (v1, y1), (v2, y2) in zip(self.points, self.points[1:]):
                if v2 > v1 and prix * (y2 - y1) / (v2 - v1) > cout_par_mm:
                    v = v2
                else:
                    break
            return v
        a = prix * (self.ymax - self.y0) * self.k
        if a <= cout_par_mm:
            return 0.0
        return math.log(a / cout_par_mm) / self.k

    # --- transformations (climat, année, leviers) ----------------------------------------------
    def transformer(self, f_y0: float = 1.0, f_ymax: float = 1.0, f_v: float = 1.0) -> "Courbe":
        if self.points:
            pts = [(v * f_v, y0_interp(y, self.y0, self.ymax, f_y0, f_ymax)) for v, y in self.points]
            return Courbe(self.y0 * f_y0, self.ymax * f_ymax, self.v95 * f_v, pts, self.source, self.par_annee,
                          self.strategies)
        y0 = self.y0 * f_y0
        ymax = max(self.ymax * f_ymax, y0)
        return Courbe(y0, ymax, self.v95 * f_v, None, self.source)


def y0_interp(y: float, y0: float, ymax: float, f_y0: float, f_ymax: float) -> float:
    """Applique des facteurs différents au bas (Y0) et au haut (Ymax) d'une courbe tabulée."""
    if ymax <= y0:
        return y * f_y0
    t = (y - y0) / (ymax - y0)
    return y0 * f_y0 + t * (ymax * f_ymax - y0 * f_y0)


def enveloppe_concave(points: List[Tuple[float, float]]) -> List[Tuple[float, float]]:
    """Enveloppe concave croissante d'une courbe tabulée (une stratégie qui consomme plus sans rapporter plus est
    écartée ; aucune pente ne dépasse la précédente)."""
    pts = sorted(points)
    mono = [pts[0]]
    for v, y in pts[1:]:
        if y > mono[-1][1] + 1e-9 and v > mono[-1][0]:
            mono.append((v, y))
    env: List[Tuple[float, float]] = []
    for p in mono:
        while len(env) >= 2:
            (v1, y1), (v2, y2) = env[-2], env[-1]
            # le point du milieu est sous la corde : il est retiré
            if (y2 - y1) * (p[0] - v1) <= (p[1] - y1) * (v2 - v1):
                env.pop()
            else:
                break
        env.append(p)
    return env


# ---------------------------------------------------------------------------------------------
# Lecture des abaques
# ---------------------------------------------------------------------------------------------
_CACHE: Dict[str, Dict] = {}


def lire_abaques(dossier: str) -> Dict:
    """Lit les abaques du dossier.

    Renvoie {"plafond": {(culture, sol): [(volume_mm, rendement)]},
             "strategie": {(culture, pra, sol, annee_type, calendrier, climat): {strategie: (volume_mm, rendement)}},
             "fichiers": [...]}.
    """
    if dossier in _CACHE:
        return _CACHE[dossier]
    plafond: Dict[Tuple[str, str], Dict[float, List[float]]] = {}
    strat: Dict[Tuple[str, ...], Dict[str, Tuple[float, float]]] = {}
    fichiers = []
    if os.path.isdir(dossier):
        for nom in sorted(os.listdir(dossier)):
            if not nom.lower().endswith(".csv"):
                continue
            fichiers.append(nom)
            with open(os.path.join(dossier, nom), encoding="utf-8") as f:
                for ligne in csv.DictReader(f, delimiter=";"):
                    s = ligne.get("strategie") or "pratique"
                    if s in STRATEGIES and ligne.get("pra"):
                        cle = (ligne["culture"], ligne["pra"], ligne["sol"], ligne.get("annee_type") or "mediane",
                               ligne.get("calendrier") or "C0", ligne.get("climat") or "ref")
                        strat.setdefault(cle, {})[s] = (float(ligne["volume_mm"]), float(ligne["rendement"]))
                        continue
                    if (ligne.get("annee_type") or "mediane") != "mediane" or s != "pratique":
                        continue
                    cle2 = (ligne["culture"], ligne["sol"])
                    plafond.setdefault(cle2, {}).setdefault(float(ligne["volume_mm"]), []).append(float(ligne["rendement"]))
    out_p = {}
    for cle2, d in plafond.items():
        pts = []
        for v, ys in sorted(d.items()):
            ys = sorted(ys)
            pts.append((v, ys[len(ys) // 2]))
        out_p[cle2] = pts
    res = {"plafond": out_p, "strategie": strat, "fichiers": fichiers}
    _CACHE[dossier] = res
    return res


def caracteristiques(points: List[Tuple[float, float]]) -> Tuple[float, float, float]:
    """Y0, Ymax et V95 d'une courbe tabulée."""
    y0 = points[0][1]
    ymax = max(y for _, y in points)
    cible = y0 + 0.95 * (ymax - y0)
    for (v1, y1), (v2, y2) in zip(points, points[1:]):
        if y2 >= cible:
            return y0, ymax, v1 + (v2 - v1) * (cible - y1) / (y2 - y1) if y2 > y1 else v2
    return y0, ymax, points[-1][0]


def courbe(culture: str, sol: str, params: List[float], abaques: Dict, pra: Optional[str] = None,
           annee: str = "mediane", calendrier: str = "C0", climat: str = "ref") -> Courbe:
    """Courbe d'une culture pour un sol, une PRA et un type d'année.

    Abaque par stratégie si la combinaison existe (la PRA demandée, sinon n'importe quelle PRA du fichier pour la
    culture et le sol : signalé dans ``source``) ; sinon abaque par plafond ; sinon courbe à trois points.
    """
    strat = (abaques or {}).get("strategie", {})
    if strat:
        cle = (culture, pra, sol, annee, calendrier, climat)
        d = strat.get(cle)
        note = ""
        if d is None and calendrier != "C0":
            d = strat.get((culture, pra, sol, annee, "C0", climat))
            note = " (sans restriction)" if d else ""
        if d is None:
            autres = [k for k in strat if k[0] == culture and k[2] == sol and k[3] == annee and k[4] == "C0" and k[5] == climat]
            if autres:
                d = strat[sorted(autres)[0]]
                note = f" (PRA {sorted(autres)[0][1]} par défaut)"
        if d is not None and "pluvial" not in d:
            # le rendement pluvial ne dépend pas du calendrier de restriction : repris du calendrier C0
            base = strat.get((cle[0], cle[1], sol, annee, "C0", climat)) or {}
            if "pluvial" in base:
                d = dict(d, pluvial=base["pluvial"])
        if d and "pluvial" in d and len(d) >= 2:
            pts = enveloppe_concave([(0.0, d["pluvial"][1])] + [d[s] for s in STRATEGIES[1:] if s in d])
            if len(pts) >= 2:
                y0, ymax, v95 = caracteristiques(pts)
                return Courbe(y0, ymax, v95, pts, "abaque CropWat provisoire" + note, par_annee=True, strategies=d)
            return Courbe(pts[0][1], pts[0][1], 1.0, [(0.0, pts[0][1]), (1.0, pts[0][1])],
                          "abaque CropWat provisoire (pas de gain)" + note, par_annee=True, strategies=d)
    pts = (abaques or {}).get("plafond", {}).get((culture, sol))
    if pts and len(pts) >= 3:
        y0, ymax, v95 = caracteristiques(pts)
        return Courbe(y0, ymax, v95, pts, "abaque OPTIRRIG")
    y0, ymax, v95 = params
    return Courbe(y0, ymax, v95, None, "3 points")
