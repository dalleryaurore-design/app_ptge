# -*- coding: utf-8 -*-
"""
Animation simplifiée (décision du 09/12/2026)
============================================
Cinq séances types. Pour préparer une séance, l'animateur ne choisit que : titre, date, objectif, participants ou collèges,
scénarios à examiner, indicateurs à présenter, sujets à arbitrer. Le déroulé et les supports sont préremplis à partir de
l'Analyse. La séance s'anime sur une interface unique, pensée pour être projetée, en six étapes :

    1. Introduction et objectif      4. Approfondir les effets
    2. Partager le diagnostic        5. Tester une variante
    3. Comparer les scénarios        6. Conclure et enregistrer les suites

Un registre unique suit les questions ouvertes, hypothèses contestées, propositions, décisions et actions. Une proposition
ne devient jamais une décision d'elle-même : la décision est créée par une validation de l'instance compétente.
À la fin de la séance, l'application génère le compte rendu.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

SEANCES = [
    {"id": "diagnostic", "icone": "fr-icon-search-line", "titre": "Partager le diagnostic et les enjeux", "etape": 1,
     "objectif": "Partager une même lecture du territoire et valider la liste des enjeux.",
     "indicateurs": ["prelev", "va_tot", "emplois", "sous_seuil"], "scenarios": [],
     "sujets": ["Les constats correspondent-ils à ce que vous observez ?", "Quels enjeux manquent ?", "Quelles données locales pouvez-vous apporter ?"]},
    {"id": "reference", "icone": "fr-icon-line-chart-line", "titre": "Scénario de référence", "etape": 2,
     "objectif": "S'accorder sur ce que devient le territoire en 2050 sans nouveau programme d'actions.",
     "indicateurs": ["prelev", "va_tot", "revenu", "emplois", "sous_seuil", "deficit"], "scenarios": ["S0"],
     "sujets": ["L'adaptation spontanée retenue est-elle réaliste ?", "Les prix et les coûts de l'énergie retenus sont-ils représentatifs ?",
                "Valider le scénario de référence"]},
    {"id": "scenarios", "icone": "fr-icon-git-branch-line", "titre": "Construire les scénarios et programmes d'actions", "etape": 3,
     "objectif": "Comprendre les conséquences de deux ou trois scénarios, les faire évoluer et retenir les actions.",
     "indicateurs": ["prelev", "va_tot", "revenu", "emplois", "cout_public", "deficit"], "scenarios": ["S0", "S1", "S2", "S3"],
     "sujets": ["Quels scénarios approfondir ?", "Quelles actions font consensus ?", "Qui supporte l'effort ?"]},
    {"id": "repartition", "icone": "fr-icon-scales-3-line", "titre": "Répartition de l'eau", "etape": 3,
     "objectif": "Comparer des règles de partage d'un même volume et en discuter les effets sur chaque type d'exploitation.",
     "indicateurs": ["revenu", "sous_seuil", "prelev"], "scenarios": ["S0"],
     "sujets": ["Quelle règle de partage retenir pour le prochain exercice ?", "Faut-il un volume plancher garanti ?", "Faut-il une réallocation en cours de campagne ?"]},
    {"id": "financement", "icone": "fr-icon-money-euro-circle-line", "titre": "Financement et mise en œuvre", "etape": 4,
     "objectif": "Arrêter le plan de financement, les maîtres d'ouvrage et le calendrier des actions retenues.",
     "indicateurs": ["cout_public", "revenu", "va_tot"], "scenarios": [],
     "sujets": ["Qui finance quoi, à quel taux ?", "Quels maîtres d'ouvrage et quel calendrier ?", "Quels indicateurs de suivi ?"]},
]

# Indicateurs proposés (clés de service.INDICATEURS) ; « milieux » est lu dans les effets qualitatifs
INDICATEURS = [("prelev", "Eau prélevée à l'étiage"), ("deficit", "Déficit au point nodal"), ("va_tot", "Valeur ajoutée"),
               ("revenu", "Revenus des exploitations"), ("emplois", "Emplois"), ("sous_seuil", "Exploitations sous le seuil de revenu"),
               ("cout_public", "Coût public"), ("milieux", "Effets sur les milieux")]

ETAPES = [(1, "Introduction et objectif", "fr-icon-flag-line"), (2, "Partager le diagnostic", "fr-icon-search-line"),
          (3, "Comparer les scénarios", "fr-icon-bar-chart-box-line"), (4, "Approfondir les effets", "fr-icon-zoom-in-line"),
          (5, "Tester une variante", "fr-icon-equalizer-line"), (6, "Conclure et enregistrer les suites", "fr-icon-check-line")]

# Registre unique : type -> (libellé, statuts possibles, statut initial)
TYPES_REGISTRE = {
    "question": ("Question ouverte", ["À examiner", "Traitée"], "À examiner"),
    "hypothese": ("Hypothèse contestée", ["À vérifier", "Confirmée", "Modifiée"], "À vérifier"),
    "proposition": ("Proposition", ["À discuter", "Soumise à l'instance", "Écartée", "Retenue par l'instance"], "À discuter"),
    "decision": ("Décision", ["Validée en instance"], "Validée en instance"),
    "action": ("Action", ["À réaliser", "En cours", "Réalisée"], "À réaliser"),
}
OUVERTS = {"À examiner", "À vérifier", "À discuter", "Soumise à l'instance", "À réaliser", "En cours"}


def seance_type(tid: str) -> Dict[str, Any]:
    return next((s for s in SEANCES if s["id"] == tid), SEANCES[2])


def registre(e: Dict[str, Any]) -> List[Dict[str, Any]]:
    return e.setdefault("registre", [])


def ajouter(e: Dict[str, Any], type_: str, description: str, origine: str = "", argument: str = "", responsable: str = "",
            echeance: str = "", seance: Optional[int] = None, date: str = "", statut: Optional[str] = None, lien: Optional[int] = None) -> Dict[str, Any]:
    if type_ not in TYPES_REGISTRE:
        raise ValueError(type_)
    reg = registre(e)
    x = {"id": max([r["id"] for r in reg] or [0]) + 1, "type": type_, "description": description.strip()[:600], "origine": origine.strip()[:160],
         "argument": argument.strip()[:600], "statut": statut if statut in TYPES_REGISTRE[type_][1] else TYPES_REGISTRE[type_][2],
         "responsable": responsable.strip()[:120], "echeance": echeance.strip()[:20], "seance": seance, "date": date, "lien": lien}
    reg.append(x)
    return x


def valider_en_instance(e: Dict[str, Any], pid: int, instance: str, date: str, description: str = "") -> Optional[Dict[str, Any]]:
    """Seule voie vers une décision : l'instance compétente valide une proposition (ou une question). La décision est un
    nouvel élément, lié à la proposition, qui garde sa trace."""
    p = next((x for x in registre(e) if x["id"] == pid), None)
    if not p or not instance.strip():
        return None
    d = ajouter(e, "decision", description or p["description"], origine=instance, argument=f"Validation de l'élément n° {pid}",
                date=date, lien=pid)
    if p["type"] == "proposition":
        p["statut"] = "Retenue par l'instance"
    elif p["type"] == "question":
        p["statut"] = "Traitée"
    p["decision"] = d["id"]
    return d


def resume(e: Dict[str, Any]) -> Dict[str, Any]:
    """Compteurs du registre pour la page Animation."""
    reg = registre(e)
    return {t: {"libelle": v[0], "ouverts": sum(1 for x in reg if x["type"] == t and x["statut"] in OUVERTS),
                "total": sum(1 for x in reg if x["type"] == t)} for t, v in TYPES_REGISTRE.items()}


def compte_rendu(e: Dict[str, Any], se: Dict[str, Any], variantes: List[Dict[str, Any]], noms: Dict[str, str]) -> Dict[str, Any]:
    """Contenu du compte rendu, généré à partir de la séance et du registre."""
    reg = [x for x in registre(e) if x.get("seance") == se["id"]]
    par = lambda t: [x for x in reg if x["type"] == t]  # noqa: E731
    ouvertes = [x for x in registre(e) if x["type"] in ("question", "hypothese") and x["statut"] in OUVERTS]
    return {"objet": se.get("objectif") or "", "participants": se.get("participants") or [], "participants_libre": se.get("participants_libre", ""),
            "scenarios": [(s, noms.get(s, s)) for s in se.get("scenarios") or []],
            "variantes": [(v["id"], v["nom"], v.get("parent")) for v in variantes],
            "accords": [l for l in (se.get("accords") or "").splitlines() if l.strip()],
            "desaccords": [l for l in (se.get("desaccords") or "").splitlines() if l.strip()],
            "decisions": par("decision"), "propositions": par("proposition"),
            "questions": ouvertes, "actions": par("action"), "corrections": par("hypothese"),
            "sujets": se.get("sujets") or []}
