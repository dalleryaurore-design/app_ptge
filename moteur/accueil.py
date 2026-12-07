# -*- coding: utf-8 -*-
"""Accueil de TERRITEAU : « le territoire en quatre repères », démarche Gest'eau, aperçu « sans nouveau programme ».

Règle d'affichage : une donnée absente vaut None et s'affiche « à renseigner », jamais 0. Les chiffres simulés
(« sans nouveau programme ») ne sont montrés que pour un PTGE calculable.
"""
from __future__ import annotations

import json
import os
from typing import Any, Dict, List, Optional

from .programme import deficit_reference

ICI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Statuts d'avancement publiés par Gest'eau, dans l'ordre de la démarche
PHASES_GESTEAU = [
    ("Non démarré", ("non démarré",)),
    ("Émergence", ("emergence", "émergence")),
    ("État des lieux et diagnostic", ("etat des lieux", "état des lieux")),
    ("Élaboration des scénarios et du programme", ("elaboration", "élaboration")),
    ("Mise en œuvre", ("mise en œuvre", "mise en oeuvre")),
    ("Révision", ("révision", "revision")),
    ("Achevé", ("achevé", "acheve")),
]

STATUTS_CALCUL = {
    "calculable": ("Calculable", "success", "Les données minimales sont présentes : les simulations sont disponibles."),
    "reserves": ("Calculable avec réserves", "warning", "Des données manquent : simulation exploratoire à partir d'hypothèses documentées."),
    "diagnostic": ("Diagnostic uniquement", "info", "Données trop incomplètes pour simuler : fiche et données disponibles seulement."),
    "demonstration": ("Démonstration", "new", "Territoire et valeurs fictifs, pour découvrir l'outil."),
}


def catalogue_complet() -> Dict[str, Any]:
    f = os.path.join(ICI, "donnees", "ptge", "catalogue.json")
    if not os.path.isfile(f):
        return {"ptge": []}
    with open(f, encoding="utf-8") as h:
        return json.load(h)


def statut_calcul(data: Dict[str, Any]) -> Dict[str, str]:
    """Statut de calculabilité (version provisoire de l'étape 1 ; la règle complète viendra à l'étape 2)."""
    if data.get("id") == "demo":
        code = "demonstration"
    elif (data.get("_grist") or {}).get("gabarit_fictif"):
        code = "diagnostic"
    else:
        code = "calculable"
    lib, ton, expl = STATUTS_CALCUL[code]
    return {"code": code, "libelle": lib, "ton": ton, "explication": expl}


def fiche_gesteau(data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Entrée du recensement Gest'eau du PTGE consulté, et position dans la démarche."""
    cat = catalogue_complet()
    code = (data.get("_grist") or {}).get("code")
    p = next((x for x in cat["ptge"] if (code and x.get("code") == code) or (not code and x.get("donnees") == data.get("id"))), None)
    if not p or not p.get("code"):
        return None
    etat = (p.get("etat") or "").lower()
    rang = next((i for i, (_, cles) in enumerate(PHASES_GESTEAU) if any(etat.startswith(c) for c in cles)), None)
    return {"code": p["code"], "etat": p.get("etat"), "rang": rang, "phases": [x[0] for x in PHASES_GESTEAU],
            "lien": p.get("lien_gesteau"), "date": cat.get("date_extraction"), "date_txt": date_fr(cat.get("date_extraction")), "adoption": p.get("date_adoption"),
            "validation": p.get("date_validation"), "porteur": p.get("porteur")}


MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]


def date_fr(iso: Optional[str]) -> str:
    """« 2026-12-07 » -> « 7 décembre 2026 »."""
    try:
        a, mo, j = (int(x) for x in (iso or "").split("-"))
        return f"{j} {MOIS[mo - 1]} {a}"
    except ValueError:
        return iso or "date inconnue"


def _m(v: Optional[float]) -> Optional[float]:
    return None if v is None else v / 1e6


def reperes(data: Dict[str, Any], ref: Dict[str, Any], calc: Optional[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Les quatre repères. Chaque indicateur : libellé, valeur (None = à renseigner), unité, source courte."""
    t = data["territoire"]
    pn = data.get("point_nodal") or {}
    act = calc["actuel"]["esp"] if calc else {}
    hyd = calc["actuel"]["annees"]["mediane"]["hydro"] if calc else {}
    hist = deficit_reference(pn, 0.0, data.get("horizons", {})) if pn else None

    territoire = {"id": "territoire", "titre": "Un territoire", "sous_titre": "Surface, communes et sous-bassins", "icone": "fr-icon-map-pin-2-line",
                  "indicateurs": [
                      ("Surface", ref.get("surface_km2"), "km²", 0),
                      ("Communes", ref.get("n_communes"), "", 0),
                      ("Sous-bassins", ref.get("n_sous_bassins") or None, "", 0),
                      ("Masses d'eau", ref.get("n_masses_eau"), "", 0),
                      ("Point nodal", pn.get("nom"), "", None),
                  ]}
    vp = t.get("volume_prelevable_actuel_mm3")
    prel = _m(act.get("preleve_agri"))
    besoin = _m(act.get("besoin_v95"))
    ressource = {"id": "ressource", "titre": "Une ressource", "sous_titre": "Disponibilité, prélèvements et tensions", "icone": "fr-icon-drop-line",
                 "indicateurs": [
                     ("Volume prélevable (irrigation)", vp, "Mm³", 1),
                     ("Baisse réglementaire prévue", t.get("reduction_reglementaire_pct"), "%", 1),
                     ("Besoin des cultures, année sèche 1 sur 5", besoin, "Mm³", 1),
                     ("Débit d'objectif d'étiage", pn.get("doe_m3s"), "m³/s", 0),
                     ("Déficit historique à l'étiage (1 année sur 5)", _m(hist["valeur"]) if hist else None, "Mm³", 1),
                 ],
                 "jauge": {"preleve": prel, "prelevable": vp, "besoin": besoin} if (prel and vp) else None}
    usages_parts = [("Eau potable", t.get("aep_total_mm3")), ("Industrie", t.get("industrie_mm3")), ("Irrigation", prel)]
    tot = sum(v for _, v in usages_parts if v) or None
    surf_irr = _surface_irriguee(calc)
    usages = {"id": "usages", "titre": "Des usages", "sous_titre": "Agriculture, eau potable et activités économiques", "icone": "fr-icon-community-line",
              "indicateurs": [
                  ("Prélèvements, tous usages", tot, "Mm³/an", 1),
                  ("Part de l'irrigation", (prel / tot * 100) if (prel and tot) else None, "%", 0),
                  ("Surface irriguée", surf_irr, "ha", 0),
                  ("Prises des canaux (en grande partie restituées)", next((u.get("volume_mm3") for u in t.get("autres_usages") or [] if u.get("usage") == "Canaux"), None), "Mm³/an", 1),
              ],
              "repartition": [(n, v) for n, v in usages_parts if v]}
    economie = {"id": "economie", "titre": "Une économie", "sous_titre": "Valeur ajoutée, emplois et dépendance à l'eau", "icone": "fr-icon-money-euro-circle-line",
                "indicateurs": [
                    ("Exploitations agricoles", ref.get("n_exploitations") or None, "", 0),
                    ("Types d'exploitation", ref.get("n_types") or None, "", 0),
                    ("Valeur ajoutée agricole", _m(act.get("va")), "M€/an", 1),
                    ("Valeur ajoutée des filières liées", _m(act.get("va_filieres")), "M€/an", 1),
                    ("Emplois agricoles et des filières", (act.get("emplois_agri", 0) + act.get("emplois_filieres", 0)) or None if act else None, "emplois", 0),
                ]}
    return [territoire, ressource, usages, economie]


def _surface_irriguee(calc) -> Optional[float]:
    """Surface irriguée de la situation actuelle (année médiane), sommée sur les types d'exploitation."""
    if not calc:
        return None
    s = 0.0
    for t in calc["actuel"]["annees"]["mediane"]["types"].values():
        s += t["n"] * sum(l.get("ha", 0) for l in t["lignes"] if l.get("irrigue"))
    return s or None


def sans_programme(calc: Optional[Dict[str, Any]], statut: Dict[str, str], horizon: str) -> Optional[Dict[str, Any]]:
    """Aperçu du scénario de référence : seulement pour un PTGE calculable (ou la démonstration, signalée fictive)."""
    if not calc or statut["code"] not in ("calculable", "demonstration"):
        return None
    a, r = calc["actuel"]["esp"], calc["res"]["S0"]["esp"]
    pr = calc["res"]["S0"].get("point_nodal")
    hist = deficit_reference(calc["ctx"]["data"].get("point_nodal") or {}, 0.0, {}) if pr else None
    pa = {"deficit": hist["valeur"]} if hist else None   # aujourd'hui : déficit historique du livrable
    va_a, va_r = (a["va"] + a["va_filieres"]) / 1e6, (r["va"] + r["va_filieres"]) / 1e6
    out = [{"libelle": "Valeur ajoutée agriculture et filières", "actuel": va_a, "ref": va_r, "unite": "M€/an", "dec": 1, "sens": 1, "expl": "va"},
           {"libelle": "Exploitations sous le seuil de revenu", "actuel": a["nb_sous_seuil"], "ref": r["nb_sous_seuil"], "unite": "", "dec": 0, "sens": -1, "expl": "sous_seuil"}]
    if pa and pr:
        out.append({"libelle": "Déficit à l'étiage au point nodal (1 année sur 5)", "actuel": pa["deficit"] / 1e6, "ref": pr["deficit"] / 1e6,
                    "unite": "Mm³", "dec": 1, "sens": -1, "expl": "deficit"})
    else:
        out.append({"libelle": "Prélèvements agricoles", "actuel": a["preleve_agri"] / 1e6, "ref": r["preleve_agri"] / 1e6,
                    "unite": "Mm³/an", "dec": 1, "sens": -1, "expl": "preleve"})
    return {"horizon": horizon, "indicateurs": out}


def a_completer(data: Dict[str, Any], ref: Dict[str, Any]) -> List[str]:
    """Principales données à compléter : manques signalés par le référentiel Grist, puis trous du référentiel local."""
    out = list((data.get("_grist") or {}).get("manques") or [])
    t = data["territoire"]
    if not ref.get("surface_km2"):
        out.append("Surface du périmètre")
    if not ref.get("n_masses_eau"):
        out.append("Masses d'eau du périmètre")
    if not data.get("point_nodal"):
        out.append("Point nodal, DOE et bilan hydrologique (PGE, étude HMUC)")
    if not t.get("aep_total_mm3"):
        out.append("Prélèvements pour l'eau potable")
    if ref.get("statut_typologie") != "valide":
        out.append("Validation de la typologie des exploitations en comité")
    if "à préciser" in (ref.get("structure_porteuse") or "") or not ref.get("structure_porteuse"):
        out.append("Structure porteuse")
    vus, res = set(), []
    for x in out:
        lib = x if isinstance(x, str) else (x.get("libelle") or x.get("donnee") or str(x))
        if lib not in vus:
            vus.add(lib)
            res.append(lib)
    return res
