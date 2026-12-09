# -*- coding: utf-8 -*-
"""
Atelier « Construire la future gestion de l'eau »
=================================================
Parcours d'animation au fil de l'eau, en cinq étapes enchaînées (chaque étape garde son statut et ses commentaires dans le
registre du projet, ``etat["atelier_gestion"]``) :

1. **État des lieux et synthèse HMUC** : un fait par diapositive, générées à partir des données de TERRITEAU ; l'animateur
   peut en ajouter (faits de l'étude HMUC, du PGE…), les modifier ou les masquer. Chacun réagit : remarque, question,
   désaccord.
2. **Exploitations types** : présentation de chaque type, validation ou demande de correction.
3. **Le territoire en 2050 sans nouveau programme** : hypothèses du scénario tendanciel présentées une à une ; le groupe peut
   faire varier les hypothèses non climatiques (évolution des exploitations, adaptation des pratiques et des assolements,
   prix, intrants) et le moteur recalcule les effets économiques, productifs et hydrologiques.
4. **Construire des scénarios** : choix des actions et de leur déploiement (page « Construire un scénario »).
5. **Comparer et choisir** : comparaison des scénarios, puis analyse économique.
"""
from __future__ import annotations

import copy
from typing import Any, Dict, List, Optional

from . import accueil as A

ETAPES = [
    {"id": "etat_lieux", "num": 1, "titre": "État des lieux et synthèse HMUC",
     "objectif": "Partager une même lecture de la ressource, des usages et de l'économie agricole du territoire.",
     "consigne": "Une diapositive par fait. Après chaque fait : est-ce juste ? que manque-t-il ? Les réactions sont notées sous la diapositive."},
    {"id": "types", "num": 2, "titre": "Valider les exploitations types",
     "objectif": "S'accorder sur les exploitations types qui représentent l'agriculture du territoire.",
     "consigne": "Pour chaque type : se reconnaît-on ? la taille, l'assolement, l'accès à l'eau et le matériel sont-ils réalistes ?"},
    {"id": "tendanciel", "num": 3, "titre": "Le territoire en 2050 sans nouveau programme",
     "objectif": "Comprendre et discuter ce que devient le territoire si rien de nouveau n'est engagé.",
     "consigne": "Les hypothèses sont présentées une à une. Le groupe peut en faire varier certaines (hors climat), "
                 "par exemple à partir d'une enquête de terrain, et voir l'effet sur l'économie, la production et l'eau."},
    {"id": "scenarios", "num": 4, "titre": "Construire des scénarios",
     "objectif": "Composer un ou plusieurs scénarios : actions retenues, ampleur et rythme de déploiement.",
     "consigne": "Partir d'un scénario existant ou d'une page blanche ; préciser l'adoption, les aides et le déploiement de chaque action."},
    {"id": "comparer", "num": 5, "titre": "Comparer et choisir",
     "objectif": "Comparer les scénarios au tendanciel : qui gagne, qui perd, à quel coût, avec quel effet sur l'eau.",
     "consigne": "Lire les écarts au scénario tendanciel, puis l'analyse économique (société, irrigants, acteurs, eau)."},
]
NATURES = [("remarque", "Remarque"), ("question", "Question"), ("desaccord", "Désaccord"), ("complement", "Donnée à ajouter")]

# hypothèses non climatiques que le groupe peut faire varier à l'étape 3 (blocs de la référence du territoire)
HYP_VARIABLES = [
    ("structures", "structures", "Évolution du nombre d'exploitations",
     "Départs à la retraite non remplacés et agrandissement : moins d'exploitations, de plus grande taille."),
    ("adaptation", "adaptations", "Adaptation spontanée des pratiques et des assolements",
     "Part du maïs irrigué remplacée d'ici 2050 par du sorgho irrigué ou du tournesol en sec, sans aide du PTGE."),
    ("marche", "marches", "Prix agricoles", "Trajectoire des prix de vente des productions."),
    ("intrants", "intrants", "Énergie et intrants", "Trajectoire des prix de l'énergie, des engrais et des semences."),
]


def registre(etat: Dict[str, Any]) -> Dict[str, Any]:
    a = etat.setdefault("atelier_gestion", {})
    for k, v in (("statuts", {}), ("slides_ajoutees", []), ("slides_masquees", []), ("slides_modif", {}), ("commentaires", {}),
                 ("types", {}), ("variantes", [])):
        a.setdefault(k, copy.deepcopy(v))
    return a


def _txt(v, dec):
    if v is None:
        return None
    s = f"{v:,.{dec}f}" if isinstance(v, (int, float)) else str(v)
    return s.replace(",", " ").replace(".", ",") if isinstance(v, (int, float)) else s


def slides_auto(data: Dict[str, Any], ref: Dict[str, Any], calc: Optional[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Un fait par diapositive, tiré des repères de l'accueil (territoire, ressource, usages, économie agricole) et du bilan
    hydrologique du PTGE (point nodal, déficit : synthèse PGE / HMUC)."""
    out = []
    for bloc in A.reperes(data, ref, calc):
        for i, x in enumerate(bloc["indicateurs"]):
            if x["v"] is None or x["v"] == "":
                continue
            out.append({"id": f"auto-{bloc['id']}-{i}", "bloc": bloc["titre"], "titre": x["lib"],
                        "chiffre": _txt(x["v"], x["dec"]) if x["dec"] is not None else x["v"], "unite": x["unite"],
                        "texte": "", "source": x["src"], "auto": True})
        if bloc.get("jauge"):
            j = bloc["jauge"]
            out.append({"id": f"auto-{bloc['id']}-jauge", "bloc": bloc["titre"], "titre": "Besoin, volume prélevable et prélèvements",
                        "chiffre": f"{_txt(j['preleve'], 1)} / {_txt(j['prelevable'], 1)} / {_txt(j['besoin'], 1)}", "unite": "Mm³",
                        "texte": "Prélevé par l'irrigation / volume prélevable / besoin des cultures en année sèche 1 sur 5.",
                        "source": "Simulation TERRITEAU de la situation actuelle ; volume prélevable notifié.", "auto": True})
    pn = A._point_nodal(data)
    nom = pn.get("nom") or pn.get("point") or "point nodal"
    if pn.get("doe_m3s"):
        out.append({"id": "auto-pn-doe", "bloc": "Synthèse hydrologique (PGE, HMUC)", "titre": f"Débit d'objectif d'étiage : {nom}",
                    "chiffre": _txt(float(pn["doe_m3s"]), 0), "unite": "m³/s", "texte": pn.get("defaillance") or "",
                    "source": pn.get("_source", ""), "auto": True})
    for i, b in enumerate(pn.get("bilans") or []):
        if b.get("valeur_m3") is None or b.get("situation") == "autre":
            continue
        lib = ", ".join(x for x in (b.get("situation"), b.get("climat"), b.get("horizon")) if x)
        out.append({"id": f"auto-pn-{i}", "bloc": "Synthèse hydrologique (PGE, HMUC)", "titre": f"Déficit quinquennal à {nom} ({lib})",
                    "chiffre": _txt(b["valeur_m3"] / 1e6, 1), "unite": "Mm³", "texte": b.get("methode", ""),
                    "source": f"{pn.get('_source', '')} {b.get('page', '')}".strip(), "auto": True})
    return out


def slides(etat: Dict[str, Any], data: Dict[str, Any], ref: Dict[str, Any], calc, tout: bool = False) -> List[Dict[str, Any]]:
    """Diapositives de l'étape 1 : automatiques (modifiées le cas échéant) puis ajoutées par l'animateur ; sans les masquées
    sauf ``tout``."""
    a = registre(etat)
    out = []
    for s in slides_auto(data, ref, calc) + list(a["slides_ajoutees"]):
        s = dict(s, **(a["slides_modif"].get(s["id"]) or {}))
        s["masquee"] = s["id"] in a["slides_masquees"]
        s["commentaires"] = a["commentaires"].get("slide:" + s["id"], [])
        if tout or not s["masquee"]:
            out.append(s)
    return out


def indicateurs_tendanciel(actuel: Dict[str, Any], ref: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Effets économiques, productifs et hydrologiques : aujourd'hui → tendanciel."""
    a, r = actuel["esp"], ref["esp"]
    s5a, s5r = actuel["annees"]["seche5"]["hydro"], ref["annees"]["seche5"]["hydro"]
    ma, mr = actuel["annees"]["mediane"], ref["annees"]["mediane"]
    lignes = [
        ("Économie", "Valeur ajoutée agricole", a["va"] / 1e6, r["va"] / 1e6, "M€/an", 1),
        ("Économie", "Valeur ajoutée des filières", a["va_filieres"] / 1e6, r["va_filieres"] / 1e6, "M€/an", 1),
        ("Économie", "Revenu agricole total", a["revenu"] / 1e6, r["revenu"] / 1e6, "M€/an", 1),
        ("Économie", "Exploitations sous le seuil de revenu", a["nb_sous_seuil"], r["nb_sous_seuil"], "", 0),
        ("Économie", "Emplois agricoles et des filières", a["emplois_agri"] + a["emplois_filieres"], r["emplois_agri"] + r["emplois_filieres"], "emplois", 0),
        ("Production", "Surface irriguée", sum(c["ha_irrigue"] for c in ma["cultures"].values()),
         sum(c["ha_irrigue"] for c in mr["cultures"].values()), "ha", 0),
    ]
    for cid in ("mais_grain", "soja", "sorgho", "tournesol", "ble"):
        ca, cr = ma["cultures"].get(cid), mr["cultures"].get(cid)
        if ca or cr:
            lib = (ca or cr)["libelle"]
            lignes.append(("Production", f"Production de {lib.lower()} (année médiane)", (ca or {}).get("production", 0.0),
                           (cr or {}).get("production", 0.0), "t", 0))
    lignes += [
        ("Eau", "Besoin des cultures irriguées, année sèche 1/5", s5a["besoin_v95"] / 1e6, s5r["besoin_v95"] / 1e6, "Mm³", 1),
        ("Eau", "Prélèvements agricoles, année sèche 1/5", s5a["preleve_agri"] / 1e6, s5r["preleve_agri"] / 1e6, "Mm³", 1),
        ("Eau", "Impact net de l'agriculture à l'étiage, année sèche 1/5", s5a["impact_etiage_agri"] / 1e6, s5r["impact_etiage_agri"] / 1e6, "Mm³", 1),
    ]
    return [{"theme": t, "libelle": l, "actuel": x, "ref": y, "unite": u, "dec": d} for t, l, x, y, u, d in lignes]


def avancement(etat: Dict[str, Any]) -> Dict[str, str]:
    st = registre(etat)["statuts"]
    return {e["id"]: st.get(e["id"], "a_venir") for e in ETAPES}
