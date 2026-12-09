# -*- coding: utf-8 -*-
"""
Effets qualitatifs et externalités non marchandes
=================================================
Le guide INRAE (2019, chap. 4, p. 81-84) demande de compléter la VAN par les effets que l'on ne monétarise pas, en
particulier sur l'environnement. TERRITEAU les décrit par une grille qualitative scénario × enjeu :

* une **proposition automatique** déduite des actions du scénario (tableau ``EFFETS_LEVIERS``, sens attendu d'après la
  littérature, à discuter) ;
* une **appréciation** saisie par le bureau d'études ou en atelier (−− à ++), avec sa justification, qui remplace la
  proposition. Elle est enregistrée dans le registre du projet (``etat["effets_qualitatifs"]``).

Échelle : −2 (effet négatif fort) à +2 (effet positif fort), par rapport au scénario sans projet. Les notes ne sont pas
additionnées entre enjeux.
"""
from __future__ import annotations

from typing import Any, Dict, List

ENJEUX = [
    ("milieux", "Milieux aquatiques et biodiversité", "Débits d'étiage, continuité, zones humides, espèces"),
    ("qualite", "Qualité de l'eau", "Nitrates, phytosanitaires, température de l'eau"),
    ("sols", "Sols et carbone", "Matière organique, érosion, stockage de carbone"),
    ("paysage", "Paysages et cadre de vie", "Haies, plans d'eau, emprise des ouvrages"),
    ("risques", "Risques naturels", "Sécheresse, inondation, incendie"),
    ("eau_potable", "Sécurité de l'eau potable", "Continuité du service en été"),
    ("territoire", "Vitalité rurale et emploi", "Installation, emplois non salariés, services"),
    ("acceptabilite", "Acceptabilité et gouvernance", "Conflits d'usage, confiance, équité perçue"),
]

NOTES = {-2: "−−", -1: "−", 0: "0", 1: "+", 2: "++"}

# Sens attendu de chaque levier sur chaque enjeu (proposition à discuter, d'après la littérature et la revue des études
# socio-économiques, docs/revue_etudes_socioeco.md). 0 ou absent : pas d'effet notable attendu.
EFFETS_LEVIERS: Dict[str, Dict[str, int]] = {
    "pilotage": {"milieux": 1, "qualite": 1, "acceptabilite": 1},
    "efficience": {"milieux": 1, "acceptabilite": 1},
    "esquive": {"milieux": 1},
    "sorgho": {"milieux": 1, "qualite": 1},
    "soja": {"milieux": 1, "qualite": 1, "sols": 1},
    "sols": {"sols": 2, "qualite": 1, "risques": 1, "milieux": 1},
    "retenue": {"milieux": -1, "paysage": -1, "risques": 1, "acceptabilite": -1, "territoire": 1},
    "reut": {"milieux": -1, "qualite": -1, "acceptabilite": -1},
    "fuites_aep": {"milieux": 1, "eau_potable": 2},
    "tarification": {"milieux": 1, "acceptabilite": -1},
}
JUSTIF_LEVIERS = {
    "retenue": "retenue : moins de prélèvements d'été dans le milieu pour la part substituée, mais emprise, évaporation, effet "
               "cumulé des ouvrages sur l'hydrologie et contestation fréquente",
    "reut": "REUT : moins d'eau rejetée à l'aval des stations en été, risques sanitaires à encadrer",
    "sols": "couverts et matière organique : réserve utile, carbone et infiltration",
    "fuites_aep": "fuites : moins de prélèvements pour l'eau potable",
    "tarification": "tarification : incitation à économiser, souvent mal acceptée",
}


def proposition(leviers: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    """Note proposée par enjeu pour un ensemble de leviers : signe dominant des effets attendus, borné à ±2."""
    out = {}
    for eid, _, _ in ENJEUX:
        s = sum(EFFETS_LEVIERS.get(lid, {}).get(eid, 0) for lid in (leviers or {}))
        just = [JUSTIF_LEVIERS[lid] for lid in (leviers or {}) if EFFETS_LEVIERS.get(lid, {}).get(eid) and lid in JUSTIF_LEVIERS]
        out[eid] = {"note": max(-2, min(2, s)), "justif": " ; ".join(just), "origine": "proposition"}
    return out


def grille(etat: Dict[str, Any], ids: List[str]) -> Dict[str, Dict[str, Dict[str, Any]]]:
    """Grille scénario × enjeu : appréciation saisie si elle existe, sinon proposition automatique."""
    saisies = etat.get("effets_qualitatifs") or {}
    out = {}
    for sid in ids:
        sc = next((s for s in etat["scenarios"] if s["id"] == sid), {})
        prop = proposition(sc.get("leviers") or {})
        for eid, x in (saisies.get(sid) or {}).items():
            if eid in prop and x.get("note") is not None:
                prop[eid] = {"note": int(x["note"]), "justif": x.get("justif", ""), "origine": "saisie"}
        out[sid] = prop
    return out
