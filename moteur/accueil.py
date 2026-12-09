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
    # Libellés affichés (codes inchangés) : « Calculable » n'était pas compris ; l'explication s'affiche dans la goutte d'information
    "calculable": ("Simulations disponibles", "success", "Les données minimales du PTGE sont réunies (exploitations types, volumes "
                   "d'eau, bilan au point nodal) : TERRITEAU peut simuler le territoire sans programme d'actions et les scénarios. "
                   "Les chiffres restent des propositions à valider en comité."),
    "reserves": ("Simulations avec réserves", "warning", "Une partie des données minimales manque : les simulations sont "
                 "exploratoires et reposent sur des hypothèses par défaut, signalées comme telles."),
    "diagnostic": ("Diagnostic seulement", "info", "Les données sont trop incomplètes pour simuler : TERRITEAU affiche la fiche "
                   "du PTGE et les données disponibles, sans calcul de scénarios."),
}


def catalogue_complet() -> Dict[str, Any]:
    f = os.path.join(ICI, "donnees", "ptge", "catalogue.json")
    if not os.path.isfile(f):
        return {"ptge": []}
    with open(f, encoding="utf-8") as h:
        return json.load(h)


def statut_calcul(data: Dict[str, Any]) -> Dict[str, str]:
    """Statut de calculabilité (version provisoire de l'étape 1 ; la règle complète viendra à l'étape 2)."""
    if (data.get("_grist") or {}).get("gabarit_fictif"):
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
            "validation": p.get("date_validation"), "porteur": p.get("porteur"), "site": p.get("site"),
            "date_court": date_court(cat.get("date_extraction"))}


MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]


def date_court(iso: Optional[str]) -> str:
    """« 2026-12-07 » -> « 07/12/26 »."""
    try:
        a, m, j = (iso or "")[:10].split("-")
        return f"{j}/{m}/{a[2:]}"
    except ValueError:
        return iso or ""


def date_fr(iso: Optional[str]) -> str:
    """« 2026-12-07 » -> « 7 décembre 2026 »."""
    try:
        a, mo, j = (int(x) for x in (iso or "").split("-"))
        return f"{j} {MOIS[mo - 1]} {a}"
    except ValueError:
        return iso or "date inconnue"


def _m(v: Optional[float]) -> Optional[float]:
    return None if v is None else v / 1e6


def _point_nodal(data: Dict[str, Any]) -> Dict[str, Any]:
    """Point nodal du territoire ; à défaut, celui lu dans le livrable du programme d'actions (scénario « PTGE adopté »)."""
    pn = data.get("point_nodal") or {}
    if pn:
        return dict(pn, _source="Données du territoire (bilan hydrologique saisi dans Grist)")
    for s in data.get("scenarios", []):
        p = (s.get("programme") or {}).get("point_nodal")
        if p:
            return dict(p, _source="Livrable « " + s["programme"].get("source", "programme d'actions") + f" » (statut : "
                                   f"{s['programme'].get('statut', 'à vérifier')})")
    return {}


def _ind(lib, v, unite, dec, src, form=""):
    """Indicateur d'un repère : la source (goutte d'information) et le formulaire Grist qui complète la donnée manquante."""
    return {"lib": lib, "v": v, "unite": unite, "dec": dec, "src": src, "form": form}


def reperes(data: Dict[str, Any], ref: Dict[str, Any], calc: Optional[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Les quatre blocs de la synthèse du territoire. Chaque indicateur porte sa source (texte court et vulgarisé)."""
    t = data["territoire"]
    pn = _point_nodal(data)
    act = calc["actuel"]["esp"] if calc else {}
    hist = deficit_reference(pn, 0.0, data.get("horizons", {})) if pn.get("bilans") else None
    saisie = (data.get("_grist") or {}).get("code")
    sim = "Simulation TERRITEAU de la situation actuelle (moyenne des années types pondérées)"

    src_surface = ("Surface saisie dans le référentiel Grist du PTGE." if t.get("surface_km2") else
                   "Calculée sur la carte du périmètre élargi : zones hydrographiques BD Carthage et périmètre de gestion "
                   "collective de l'OUGC (Sandre).")
    territoire = {"id": "territoire", "titre": "Un territoire", "icone": "fr-icon-map-pin-2-line",
                  "indicateurs": [
                      _ind("Surface", ref.get("surface_km2"), "km²", 0, src_surface, "territoire"),
                      _ind("Communes", ref.get("n_communes"), "", 0,
                           "Communes 2025 (Sandre, d'après l'IGN) qui recoupent le périmètre élargi du PTGE."),
                      _ind("Sous-bassins", ref.get("n_sous_bassins") or None, "", 0,
                           "Regroupement des zones hydrographiques en sous-bassins homogènes, proposé pour l'analyse (à valider en comité)."),
                      _ind("Masses d'eau", ref.get("n_masses_eau"), "", 0,
                           "Masses d'eau du SDAGE comprises dans le périmètre : à saisir dans le référentiel Grist.", "territoire"),
                      _ind("Point nodal", pn.get("nom") or pn.get("point"), "", None,
                           (pn.get("_source") or "") + (f" DOE : {pn['doe_m3s']} m³/s ; {pn.get('defaillance', '')}." if pn.get("doe_m3s") else ""),
                           "volumes"),
                  ]}
    vp = t.get("volume_prelevable_actuel_mm3")
    prel = _m(act.get("preleve_agri"))
    besoin = _m(act.get("besoin_v95"))
    ressource = {"id": "ressource", "titre": "Une ressource", "icone": "fr-icon-drop-line",
                 "indicateurs": [
                     _ind("Volume prélevable (irrigation)", vp, "Mm³", 1, t.get("volume_prelevable_note") or "Volume prélevable notifié (AUP de l'OUGC).", "volumes"),
                     _ind("Baisse réglementaire prévue", t.get("reduction_reglementaire_pct"), "%", 1, t.get("reduction_note") or "", "volumes"),
                     _ind("Besoin des cultures, année sèche 1 sur 5", besoin, "Mm³", 1,
                          "Eau qu'il faudrait apporter aux cultures irriguées des exploitations types une année sèche sur cinq, pour un "
                          "rendement non limité par l'eau. Calcul TERRITEAU avec des abaques CropWat provisoires (en attendant OPTIRRIG, INRAE)."),
                     _ind("Débit d'objectif d'étiage", pn.get("doe_m3s"), "m³/s", 0,
                          f"DOE au point nodal {pn.get('nom') or pn.get('point') or ''} (SDAGE Adour-Garonne). {pn.get('_source', '')}", "volumes"),
                     _ind("Déficit historique à l'étiage (1 année sur 5)", _m(hist["valeur"]) if hist else None, "Mm³", 1,
                          (f"Volume manquant pour tenir le DOE une année sèche sur cinq. {hist.get('note', '')}. {pn.get('_source', '')}"
                           if hist else "Bilan hydrologique au point nodal (PGE, étude HMUC) : à saisir dans Grist."), "volumes"),
                 ],
                 "jauge": {"preleve": prel, "prelevable": vp, "besoin": besoin} if (prel and vp) else None}
    usages_parts = [("Eau potable", t.get("aep_total_mm3")), ("Industrie", t.get("industrie_mm3")), ("Irrigation", prel)]
    tot = sum(v for _, v in usages_parts if v) or None
    surf_irr = _surface_irriguee(calc)
    au = {u.get("usage"): u for u in t.get("autres_usages") or []}
    usages = {"id": "usages", "titre": "Des usages", "icone": "fr-icon-community-line",
              "indicateurs": [
                  _ind("Prélèvements, tous usages", tot, "Mm³/an", 1,
                       f"Eau potable et industrie : Banque nationale des prélèvements en eau (BNPE, OFB), 2018. {(au.get('Eau potable') or {}).get('valeur', '')} "
                       f"Irrigation : {sim.lower()}."),
                  _ind("Part de l'irrigation", (prel / tot * 100) if (prel and tot) else None, "%", 0, "Prélèvements d'irrigation simulés ÷ prélèvements tous usages."),
                  _ind("Surface irriguée", surf_irr, "ha", 0,
                       "Somme des surfaces irriguées des exploitations types : recensement agricole 2020 (Agreste), assolement du RPG 2024."),
                  _ind("Prises des canaux (en grande partie restituées)", (au.get("Canaux") or {}).get("volume_mm3"), "Mm³/an", 1,
                       (au.get("Canaux") or {}).get("valeur") or "BNPE (OFB)."),
              ],
              "repartition": [(n, v) for n, v in usages_parts if v]}
    economie = {"id": "economie", "titre": "Économie agricole", "icone": "fr-icon-plant-line",
                "indicateurs": [
                    _ind("Exploitations agricoles", ref.get("n_exploitations") or None, "", 0,
                         "Exploitations du périmètre classées en types (orientation, accès à l'eau, sol) d'après le recensement agricole 2020.", "agricoles"),
                    _ind("Types d'exploitation", ref.get("n_types") or None, "", 0,
                         "Typologie proposée par TERRITEAU, à valider en comité (guide INRAE, phase 1).", "agricoles"),
                    _ind("Valeur ajoutée agricole", _m(act.get("va")), "M€/an", 1,
                         f"{sim} : ventes − consommations intermédiaires (semences, engrais, énergie, eau…), sur le modèle de l'annexe 5 du "
                         "guide INRAE. Références économiques : RICA Occitanie.", "economie"),
                    _ind("Valeur ajoutée des filières liées", _m(act.get("va_filieres")), "M€/an", 1,
                         "Production agricole du territoire × valeur ajoutée par unité dans les filières d'aval (collecte, transformation), "
                         "d'après les tableaux entrées-sorties : hypothèse à valider avec les opérateurs.", "economie"),
                    _ind("Emplois agricoles et des filières", (act.get("emplois_agri", 0) + act.get("emplois_filieres", 0)) or None if act else None, "emplois", 0,
                         "Unités de travail des exploitations types (RICA) et emplois des filières par 1 000 t produites."),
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
    if not calc or statut["code"] not in ("calculable",):
        return None
    a, r = calc["actuel"]["esp"], calc["res"]["S0"]["esp"]
    pr = calc["res"]["S0"].get("point_nodal")
    hist = deficit_reference(calc["ctx"]["data"].get("point_nodal") or {}, 0.0, {}) if pr else None
    pa = {"deficit": hist["valeur"]} if hist else None   # aujourd'hui : déficit historique du livrable
    va_a, va_r = (a["va"] + a["va_filieres"]) / 1e6, (r["va"] + r["va_filieres"]) / 1e6
    out = [{"libelle": "Valeur ajoutée agriculture et filières", "actuel": va_a, "ref": va_r, "unite": "M€/an", "dec": 1, "sens": 1, "expl": "va",
            "src": "Richesse créée chaque année par les exploitations et les filières d'aval (ventes moins achats de biens et services). "
                   f"Aujourd'hui : simulation de la situation actuelle. En {horizon} : même calcul avec le climat de {horizon}, les volumes "
                   "prélevables réduits et l'adaptation spontanée des assolements (scénario sans nouveau programme)."},
           {"libelle": "Exploitations sous le seuil de revenu", "actuel": a["nb_sous_seuil"], "ref": r["nb_sous_seuil"], "unite": "", "dec": 0, "sens": -1, "expl": "sous_seuil",
            "src": "Nombre d'exploitations dont le revenu moyen par actif familial passe sous le seuil retenu (hypothèse « seuil de "
                   "revenu », à valider en comité). Revenu simulé pour chaque exploitation type, puis multiplié par le nombre d'exploitations du type."}]
    if pa and pr:
        out.append({"libelle": "Déficit à l'étiage au point nodal (1 année sur 5)", "actuel": pa["deficit"] / 1e6, "ref": pr["deficit"] / 1e6,
                    "unite": "Mm³", "dec": 1, "sens": -1, "expl": "deficit",
                    "src": "Volume qui manque à la rivière pour tenir le débit d'objectif d'étiage une année sèche sur cinq. Aujourd'hui : "
                           "déficit historique lu dans le livrable du PTGE. En " + horizon + " : " + (pr.get("note_reference") or
                           "déficit projeté") + " Moins la part des prélèvements agricoles qui baisse avec la réduction des volumes."})
    out.append({"libelle": "Prélèvements agricoles", "actuel": a["preleve_agri"] / 1e6, "ref": r["preleve_agri"] / 1e6,
                "unite": "Mm³/an", "dec": 1, "sens": -1, "expl": "preleve",
                "src": "Eau prélevée pour l'irrigation par les exploitations types, plafonnée par les volumes prélevables "
                       "(chaque exploitation voit son volume actuel réduit du même pourcentage que le volume prélevable)."})
    return {"horizon": horizon, "indicateurs": out}


def perimetre_gesteau(gesteau: Optional[Dict[str, Any]]) -> Optional[str]:
    """Nom du fichier du périmètre Gest'eau du PTGE (donnees/perimetres/gesteau/<code>.geojson), s'il existe."""
    if not gesteau:
        return None
    f = os.path.join(ICI, "donnees", "perimetres", "gesteau", gesteau["code"] + ".geojson")
    return gesteau["code"] + ".geojson" if os.path.isfile(f) else None


def scenarios_analyses(calc: Optional[Dict[str, Any]], etat: Dict[str, Any], statut: Dict[str, str]) -> List[Dict[str, Any]]:
    """Synthèse des scénarios examinés dans l'Analyse : volume d'eau gagné, déficit au point nodal, VAN économique."""
    if not calc or statut["code"] not in ("calculable",):
        return []
    out = []
    for s in etat["scenarios"]:
        sid = s["id"]
        if sid == "S0" or sid not in calc["res"]:
            continue
        ev = calc["ev"].get(sid) or {}
        pn = calc["res"][sid].get("point_nodal")
        out.append({"id": sid, "nom": s["nom"], "description": s.get("description", ""), "statut": s.get("statut"),
                    "vol_gagne": _m(ev.get("vol_gagne")), "van_eco": _m(ev.get("van_eco")),
                    "deficit": _m(pn["deficit"]) if pn else None})
    return out


def prochaines_etapes(gesteau: Optional[Dict[str, Any]], manques: List[str], etat: Dict[str, Any]) -> List[Dict[str, str]]:
    """Prochaines étapes du PTGE : étape suivante de la démarche, scénarios à examiner, principales données à compléter."""
    out = []
    if gesteau and gesteau.get("rang") is not None and gesteau["rang"] + 1 < len(gesteau["phases"]):
        out.append({"quoi": f"Démarche : préparer l'étape « {gesteau['phases'][gesteau['rang'] + 1]} »", "ou": "animation"})
    a_examiner = [s["nom"] for s in etat["scenarios"] if s.get("statut") in ("propose", "a_examiner", "en_cours")]
    if a_examiner:
        out.append({"quoi": "Examiner puis faire valider en comité les scénarios : " + ", ".join(a_examiner), "ou": "analyse"})
    for x in manques[:5]:
        out.append({"quoi": "Compléter : " + x, "ou": "donnees"})
    return out


def a_completer(data: Dict[str, Any], ref: Dict[str, Any]) -> List[str]:
    """Principales données à compléter : manques signalés par le référentiel Grist, puis trous du référentiel local."""
    out = list((data.get("_grist") or {}).get("manques") or [])
    t = data["territoire"]
    if not ref.get("surface_km2"):
        out.append("Surface du périmètre")
    if not ref.get("n_masses_eau"):
        out.append("Masses d'eau du périmètre")
    if not _point_nodal(data):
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
