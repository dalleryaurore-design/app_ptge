# -*- coding: utf-8 -*-
"""
Passage des données du moteur TERRITEAU vers les tables du référentiel (et jeux de test)
=====================================================================================
* ``nationaux()`` : catalogues nationaux tirés du moteur (Indicateurs, Hypotheses_ref, Leviers, Sources) ;
* ``territoriaux(data, code)`` : lignes territoriales d'un jeu de données de l'application (sous-bassins, types,
  assolements, filières, hypothèses locales, scénarios, volumes) — même conversion que le connecteur de synchronisation ;
* ``demonstration()`` : comptes et droits fictifs (domaine example.org) et données explicitement fictives pour
  Adour amont et Chéran, afin de tester l'isolation entre PTGE.

Les codes métier (Code, Cle) servent de clé de fusion : relancer l'import met à jour sans dupliquer.
"""
from __future__ import annotations

import json
import os
import sys
from typing import Dict, List, Tuple

ICI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ICI)

STATUT = {"nationale": "nationale", "national": "nationale", "regionale": "régionale", "régionale": "régionale",
          "locale": "locale", "observee": "observée", "observée": "observée", "estimation": "estimation", "manquante": "manquante"}
CYCLE = {"exploratoire": "exploratoire", "propose": "proposé", "proposé": "proposé", "verifie": "vérifié", "vérifié": "vérifié",
         "valide": "validé", "validee": "validé", "validé": "validé", "abandonne": "abandonné", "reference": "validé"}
FICTIF = "DONNÉE FICTIVE de démonstration – ne pas utiliser"


def charger(jeu: str) -> dict:
    from moteur.scenario import TERRITOIRES
    with open(os.path.join(ICI, "donnees", TERRITOIRES[jeu]), encoding="utf-8") as f:
        d = json.load(f)
    d.setdefault("id", jeu)
    return d


# ---------------------------------------------------------------------------------------------
def nationaux() -> List[Tuple[str, str, list]]:
    from moteur.amc import CRITERES
    d = charger("garonne_amont")
    sources = [
        {"Code_source": "GESTEAU", "Nom": "Gest'eau – export national des PTGE", "Organisme": "OFB / Office international de l'eau",
         "Lien": "https://www.gesteau.fr/export-ptge/csv", "Format": "CSV", "Conditions_acces": "Public"},
        {"Code_source": "RICA", "Nom": "Réseau d'information comptable agricole", "Organisme": "SSP (Agreste)",
         "Lien": "https://agreste.agriculture.gouv.fr", "Echelle_geographique": "Région × OTEX", "Conditions_acces": "Secret statistique : agrégats seulement"},
        {"Code_source": "RA2020", "Nom": "Recensement agricole 2020", "Organisme": "SSP (Agreste)", "Conditions_acces": "Public (secret statistique)"},
        {"Code_source": "BNPE", "Nom": "Banque nationale des prélèvements quantitatifs en eau", "Organisme": "OFB", "Lien": "https://bnpe.eaufrance.fr"},
        {"Code_source": "HYDRO", "Nom": "Hydroportail (débits)", "Organisme": "Schapi", "Lien": "https://hydro.eaufrance.fr"},
        {"Code_source": "OPTIRRIG", "Nom": "Abaques OPTIRRIG", "Organisme": "INRAE", "Conditions_acces": "Convention INRAE"},
        {"Code_source": "TERRITEAU", "Nom": "Moteur TERRITEAU (valeurs par défaut du prototype)", "Organisme": "SGPE"},
    ]
    ind = [{"Code": c[0], "Libelle": c[1], "Sens": "plus" if c[2] > 0 else "moins", "Unite": c[3], "Nature": "simulé",
            "Thematique": "Analyse multicritère", "Niveau_confidentialite": "public", "Actif": True} for c in CRITERES]
    ind += [{"Code": k, "Libelle": l, "Sens": s, "Unite": u, "Nature": "calculé", "Thematique": th, "Niveau_confidentialite": "public", "Actif": True}
            for k, l, s, u, th in [("van_collectivite", "Valeur actualisée nette pour la collectivité", "plus", "M€", "Analyse coûts-bénéfices"),
                                   ("van_financiere", "Valeur actualisée nette financière (irrigants)", "plus", "M€", "Analyse financière"),
                                   ("volume_preleve_irrigation", "Volume prélevé pour l'irrigation", "moins", "Mm³", "Eau"),
                                   ("deficit_doe", "Déficit au point nodal", "moins", "Mm³", "Eau")]]
    hyp = []
    for h in d["hypotheses"]:
        st = STATUT.get(str(h.get("statut", "")).lower(), "estimation")
        national = st in ("nationale", "régionale")
        hyp.append({"Code": h["cle"], "Libelle": h.get("libelle", ""), "Categorie": h.get("categorie", ""),
                    "Valeur_defaut": h.get("valeur") if national and isinstance(h.get("valeur"), (int, float)) else None,
                    "Unite": h.get("unite", ""), "Valeur_min": h.get("min"), "Valeur_max": h.get("max"),
                    "Source_detail": h.get("source", ""), "Methode": h.get("methode", ""), "Statut_donnee": st if national else "manquante",
                    "Niveau_confiance": {"elevee": "élevée", "moyenne": "moyenne", "faible": "faible"}.get(h.get("confiance", ""), None)})
    lev = [{"Code": l["id"], "Famille": l.get("famille", ""), "Libelle": l.get("libelle", ""), "Effet_eau": l.get("hydro", ""),
            "Effet_agronomique": l.get("agro", ""), "Effet_economique": l.get("eco", ""), "Financeurs": l.get("financeurs", ""),
            "Conditions": l.get("conditions", ""), "Source_detail": l.get("source", ""), "Actif": True,
            "Parametres_defaut": json.dumps({k: l.get(k) for k in ("parametres", "effet", "couts")}, ensure_ascii=False)}
           for l in d["leviers"]]
    src_v3, ref_v3 = referentiel_irrigation()
    sources += [s for s in src_v3 if s["Code_source"] not in {x["Code_source"] for x in sources}]
    return [("Sources", "Code_source", sources), ("Indicateurs", "Code", ind), ("Hypotheses_ref", "Code", hyp), ("Leviers", "Code", lev),
            ("Referentiel_irrigation", "Code", ref_v3), ("Catalogue_actions", "Code", catalogue_actions())]


def catalogue_actions() -> list:
    """Types d'actions du catalogue national (moteur/catalogue_national.py) ; Levier = code, traduit en référence à l'import."""
    from moteur.catalogue_national import TYPES
    return [dict(x, Statut_validation="à vérifier", Actif=True,
                 Source_detail=x.get("Source_detail") or "Première version TERRITEAU (09/12/2026) : leviers du moteur et fiches-actions du PTGA Garonne Amont 2020")
            for x in TYPES]


BLOCS_V3 = {"equipement": "matériel d'irrigation", "acces": "accès à la ressource", "redevance": "redevance", "energie": "énergie",
            "cultures": "culture"}
USAGE_V3 = {
    "redevance": "Coût de l'eau de chaque type : redevance selon la catégorie (ZRE, retenue collinaire, retenue par pompage)",
    "part_remplissage_pompe": "Coût de l'eau de chaque type : énergie du remplissage pompé d'une retenue",
    "maintenance_pct": "Entretien du matériel, compté sur l'écart de surface irriguée ; compte d'irrigation par type",
    "mo_eur_ha": ("Levier « efficience » : écart de main-d'œuvre entre ancien et nouveau matériel, partagé selon les UTA salariées "
                  "(EBE) et familiales (temps libéré, hors VAN sauf variante) ; compte d'irrigation par type"),
    "energie_kwh_m3": ("Levier « efficience » : l'énergie par m³ du type est multipliée par le rapport des consommations du parc après "
                       "et avant conversion (le prix de l'énergie au m³ reste l'hypothèse du PTGE)"),
    "prix_energie_m3": "Repli pour un matériel sans consommation connue (le moteur calcule prix de l'électricité × kWh/m³)",
    "prix_electricite_kwh": "Valeur par défaut ; le moteur utilise l'hypothèse « prix_electricite_kwh » du PTGE",
    "part_pertes_evaporees": "Bilan de l'eau : part des pertes de distribution évaporée (consommée), le reste retourne au milieu",
    "hauteur_relevage": "Énergie de relevage d'un forage (kWh/m³ = 9,81 × H / 3 600 / rendement)",
    "hauteur_remplissage": "Énergie du remplissage pompé d'une retenue",
}


def referentiel_irrigation():
    """Sources et lignes du référentiel v3 (donnees/referentiels/irrigation_v3.json, extrait de l'Excel de la v3)."""
    with open(os.path.join(ICI, "donnees", "referentiels", "irrigation_v3.json"), encoding="utf-8") as f:
        r = json.load(f)
    sources = [{"Code_source": k, "Nom": v.get("complet") or v.get("court") or k, "Organisme": v.get("court") or "",
                "Lien": v.get("url") or "", "Type_donnees": "Référence du référentiel de coûts de l'irrigation (v3)"}
               for k, v in r["references"].items()]
    lignes = []
    for bloc in ("equipement", "acces", "redevance", "energie", "cultures"):
        items = r[bloc].items() if bloc in ("equipement", "acces", "cultures") else [("", r[bloc])]
        for objet, params in items:
            for p, x in params.items():
                if not isinstance(x, dict) or not isinstance(x.get("valeur"), (int, float)):
                    continue
                usage = USAGE_V3.get(p) or USAGE_V3.get(bloc) or (
                    "Non utilisé : TERRITEAU a ses propres références agronomiques (abaques, CropWat)" if bloc == "cultures"
                    else "Compte d'irrigation par type (affiché, n'entre pas dans la VAN)")
                lignes.append({"Code": ".".join(z for z in (bloc, objet, p) if z), "Bloc": BLOCS_V3[bloc], "Objet": objet or "Adour-Garonne" if bloc == "redevance" else objet,
                               "Parametre": p, "Libelle": x.get("libelle") or p, "Valeur": float(x["valeur"]), "Unite": x.get("unite") or "",
                               "Code_source": x.get("ref") or "", "Precision": x.get("precision") or "", "Usage_TERRITEAU": usage,
                               "Statut_validation": "proposé"})
    # barèmes de redevance des six agences de l'eau (08/12/2026) : le moteur prend celui de l'agence du territoire
    for ag, a in r.get("redevance_agences", {}).items():
        for p in ("cat1_superficielle", "cat1_souterraine", "cat2_superficielle", "cat2_souterraine"):
            if isinstance(a.get(p), (int, float)):
                lignes.append({"Code": f"redevance_agences.{ag}.{p}", "Bloc": "redevance", "Objet": a["agence"], "Parametre": p,
                               "Libelle": f"{a['usage']}, {p.replace('_', ' ')}, {a['annee']}", "Valeur": float(a[p]),
                               "Unite": a["unite"], "Code_source": a.get("ref") or "", "Precision": a["source"] + " (" + a["statut"] + ")",
                               "Usage_TERRITEAU": "Redevance de prélèvement des types du territoire, selon son agence de l'eau",
                               "Statut_validation": "proposé"})
    return sources, lignes


def toutes():
    return nationaux()


# ---------------------------------------------------------------------------------------------
def territoriaux(data: dict, ptge_id: int) -> Dict[str, list]:
    """Lignes territoriales (sans identifiants Grist des références secondaires : résolues par sync.py)."""
    t, P = data["territoire"], ptge_id
    out: Dict[str, list] = {}
    out["Sous_bassins"] = [{"PTGE": P, "Code": s["id"], "Nom": s["nom"], "Description": s.get("description", ""),
                            "Commentaire": "Unités : " + ", ".join(s.get("codes", []))} for s in t.get("sous_bassins", [])]
    out["Sous_bassin_Unites_hydro"] = [{"_sb": s["id"], "Code_unite": c, "Referentiel": "BD Carthage (zones hydrographiques)"}
                                       for s in t.get("sous_bassins", []) for c in s.get("codes", [])]
    out["Types_exploitation"], out["Assolements"] = [], []
    for ty in data["types"]:
        out["Types_exploitation"].append({
            "PTGE": P, "Code": ty["id"], "Nom": ty["nom"], "Nombre_exploitations": ty.get("nombre"),
            "SAU": round(sum(ty.get("irrigue", {}).values()) + sum(ty.get("pluvial", {}).values()), 1),
            "Surface_irriguee": round(sum(ty.get("irrigue", {}).values()), 1), "UTA": ty.get("uta"), "UTA_familiale": ty.get("uta_familiale"),
            "_sbs": list(ty.get("sous_bassins", {})), "Sols": ty.get("sol", ""), "Acces_eau": f"{ty.get('acces', '')} – {ty.get('source_eau', '')}",
            "Materiel": ", ".join(f"{k} {v:.0%}" for k, v in ty.get("materiel", {}).items()), "Efficience": ty.get("efficience"),
            "Statut_donnee": "estimation", "Statut_validation": "proposé", "Version_typologie": "TERRITEAU 1", "Version": 1,
            "Parametres_TERRITEAU": json.dumps(ty, ensure_ascii=False)})
        for mode, champ in (("irrigue", "Surface_irriguee_ha"), ("pluvial", None)):
            for cult, ha in ty.get(mode, {}).items():
                out["Assolements"].append({"PTGE": P, "_type": ty["id"], "Culture": cult, "Surface_totale_ha": ha,
                                           "Surface_irriguee_ha": ha if champ else 0, "Statut_validation": "proposé"})
    out["Filieres"] = [{"PTGE": P, "Code": k, "Libelle": f.get("libelle", ""), "Unite": f.get("unite", ""), "VA_par_unite": f.get("va_par_unite"),
                        "Emplois_par_1000": f.get("emplois_par_1000"), "Seuil_viabilite": f.get("seuil_part"),
                        "Statut_donnee": STATUT.get(f.get("statut_seuil", ""), "estimation"), "Statut_validation": "proposé",
                        "Source_detail": f.get("source_seuil", ""), "Version": 1} for k, f in data.get("filieres", {}).items()]
    out["Hypotheses"] = [{"PTGE": P, "Cle": h["cle"], "Valeur_numerique": h["valeur"] if isinstance(h.get("valeur"), (int, float)) else None,
                          "Valeur_texte": None if isinstance(h.get("valeur"), (int, float)) else json.dumps(h.get("valeur"), ensure_ascii=False),
                          "Unite": h.get("unite", ""), "Statut_donnee": STATUT.get(str(h.get("statut", "")).lower(), "estimation"),
                          "Statut_validation": "proposé", "Source_detail": h.get("source", ""), "Annee_reference": h.get("annee"), "Version": 1}
                         for h in data["hypotheses"] if STATUT.get(str(h.get("statut", "")).lower()) not in ("nationale",)]
    if t.get("volume_prelevable_actuel_mm3"):
        out["Volumes"] = [{"PTGE": P, "Usage": "irrigation", "Nature": "prélevable", "Periode": "étiage",
                           "Volume_m3": t["volume_prelevable_actuel_mm3"] * 1e6, "Statut_donnee": "observée", "Statut_validation": "proposé",
                           "Source_detail": t.get("volume_prelevable_note", ""), "Version": 1}]
    out["Scenarios"], out["Scenario_leviers"] = [], []
    for s in data["scenarios"]:
        if s.get("origine") == "programme":   # le programme adopté vit dans Programme_actions (jamais de copie figée ici)
            continue
        out["Scenarios"].append({"PTGE": P, "Code": s["id"], "Nom": s["nom"], "Description": s.get("description", ""),
                                 "Origine": "ANALYSE", "Statut_validation": CYCLE.get(s.get("statut", ""), "exploratoire"),
                                 "Ajustement_VP_pct": s.get("ajustement_vp_pct"), "Auteur": "TERRITEAU (import initial)",
                                 "Definition_complete": json.dumps(s, ensure_ascii=False)})
        for lid, p in (s.get("leviers") or {}).items():
            out["Scenario_leviers"].append({"PTGE": P, "_sc": s["id"], "_lev": lid, "Adoption": p.get("adoption"), "Aide": p.get("aide"),
                                            "Deploiement": p.get("deploiement"),
                                            "Parametres_complementaires": json.dumps({k: v for k, v in p.items() if k not in ("adoption", "aide", "deploiement")}, ensure_ascii=False)})
    return out


def demonstration() -> Dict[str, list]:
    """Comptes et droits fictifs (example.org) pour les tests d'isolation ; données fictives Adour amont et Chéran."""
    return {
        "Utilisateurs": [
            {"Email": "sgpe.test@example.org", "Nom": "SGPE (test)", "Organisme": "SGPE", "Role_global": "SGPE", "Actif": True},
            {"Email": "animation.garonne@example.org", "Nom": "Animation Garonne amont (test)", "Organisme": "Fictif", "Role_global": "autre", "Actif": True},
            {"Email": "bureau.etudes@example.org", "Nom": "Bureau d'études (test)", "Organisme": "Fictif", "Role_global": "autre", "Actif": True},
            {"Email": "lecteur.ddt@example.org", "Nom": "Lecteur DDT (test)", "Organisme": "Fictif", "Role_global": "administration", "Actif": True},
            {"Email": "intrus@example.org", "Nom": "Non autorisé (test)", "Organisme": "Fictif", "Role_global": "autre", "Actif": False},
        ],
        # (email, code PTGE, rôle, lire, modifier, valider)
        "Droits": [("animation.garonne@example.org", "PTGE05009", "animateur", True, True, True),
                   ("bureau.etudes@example.org", "PTGE05005", "bureau d'études", True, True, False),
                   ("bureau.etudes@example.org", "PTGE06066", "bureau d'études", True, True, False),
                   ("lecteur.ddt@example.org", "PTGE05009", "lecteur", True, False, False)],
        "Volumes": [
            {"_code": "PTGE05005", "Usage": "irrigation", "Nature": "prélevable", "Periode": "étiage", "Annee": 2025, "Volume_m3": 30_000_000,
             "Statut_donnee": "estimation", "Statut_validation": "proposé", "Commentaire": FICTIF, "Version": 1},
            {"_code": "PTGE06066", "Usage": "eau potable", "Nature": "prélevé", "Periode": "annuel", "Annee": 2024, "Volume_m3": 4_000_000,
             "Statut_donnee": "estimation", "Statut_validation": "proposé", "Commentaire": FICTIF, "Version": 1},
        ],
        "Sous_bassins": [{"_code": "PTGE05005", "Code": "amont", "Nom": "Adour amont (fictif)", "Commentaire": FICTIF},
                         {"_code": "PTGE06066", "Code": "cheran", "Nom": "Chéran (fictif)", "Commentaire": FICTIF}],
    }
