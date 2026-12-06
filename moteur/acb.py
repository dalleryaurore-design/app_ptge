# -*- coding: utf-8 -*-
"""
Calculs génériques de l'analyse coûts-bénéfices (guide INRAE, § 3.5.4 et annexe 6)
==================================================================================
Loubier S., Garin P., Hassenforder E., Lejars C. – Analyse économique et financière des PTGE à
composante agricole. Principes méthodologiques (Irstea, Cirad).

    VAN   = Σ_p Σ_n Σ_t [(B − C)proj − (B − C)ref] / (1 + a)^t       (p. 77)
    FNTA  = Σ_{t=1..T} [(B − C)proj − (B − C)ref] / (1 + i)^t,  T = 15 à 20 ans   (p. 78)
    A     = I (1 − s) · i(1 + i)^D / ((1 + i)^D − 1)                 (annexe 6)

Les flux sont des différentiels (avec projet − sans projet), indexés par année à partir de t = 0.
Ces fonctions ne dépendent pas du modèle du territoire : elles servent à la VAN par acteur et par
action, au FNTA de chaque acteur privé et à la recherche du taux de subvention d'équilibre.
"""
from __future__ import annotations

from typing import Callable, Dict, Iterable, Optional, Sequence


def van(flux: Sequence[float], taux: float) -> float:
    """Valeur actualisée nette d'une chronique de flux (flux[0] en année 0, non actualisé)."""
    return sum(f / (1 + taux) ** t for t, f in enumerate(flux))


def chronique(annee0: float = 0.0, annuel: float = 0.0, horizon: int = 50) -> list:
    """Chronique simple : un flux en année 0 puis un flux constant de l'année 1 à ``horizon`` − 1."""
    return [annee0] + [annuel] * (horizon - 1)


def van_par_acteur(flux_par_acteur: Dict[str, Sequence[float]], taux: float) -> Dict[str, float]:
    """VAN de chaque acteur et VAN totale (intérêt général), clé ``"total"``."""
    out = {p: van(f, taux) for p, f in flux_par_acteur.items()}
    out["total"] = sum(out.values())
    return out


def annuite_emprunt(investissement: float, subvention: float, taux_interet: float, duree: int) -> float:
    """Annuité d'emprunt de la part non subventionnée (annexe 6)."""
    capital = investissement * (1 - subvention)
    if duree <= 0:
        return 0.0
    if not taux_interet:
        return capital / duree
    k = (1 + taux_interet) ** duree
    return capital * taux_interet * k / (k - 1)


def fnta(flux_annuels: Iterable[float], taux_prive: float) -> float:
    """Flux net de trésorerie actualisé d'un acteur privé ; flux_annuels[0] correspond à l'année 1."""
    return sum(f / (1 + taux_prive) ** t for t, f in enumerate(flux_annuels, start=1))


def taux_subvention_equilibre(fnta_selon_s: Callable[[float], float], cible: float = 0.0,
                              tol: float = 1e-6) -> Optional[float]:
    """Plus petit taux de subvention s ∈ [0, 1] tel que FNTA(s) ≥ cible (dichotomie, FNTA croissant en s).

    Renvoie 0 si le projet est déjà rentable sans aide, None s'il ne l'est pas même à 100 %."""
    if fnta_selon_s(0.0) >= cible:
        return 0.0
    if fnta_selon_s(1.0) < cible:
        return None
    bas, haut = 0.0, 1.0
    while haut - bas > tol:
        m = (bas + haut) / 2
        if fnta_selon_s(m) >= cible:
            haut = m
        else:
            bas = m
    return haut


def quadrant(van_eco: float, fnta_prive: float) -> Dict[str, str]:
    """Les quatre cas du guide (p. 31) : souhaitable / rentable."""
    souhaitable, rentable = van_eco >= 0, fnta_prive >= 0
    cas = {(True, True): ("1", "Réalisable"), (True, False): ("2", "À aider"),
           (False, True): ("3", "À dissuader"), (False, False): ("4", "Non réalisable")}[(souhaitable, rentable)]
    return {"cas": cas[0], "libelle": cas[1]}
