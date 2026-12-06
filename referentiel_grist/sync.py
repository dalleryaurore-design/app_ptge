# -*- coding: utf-8 -*-
"""
Chargement d'un jeu de données TERRITEAU dans le référentiel (sens TERRITEAU → Grist), avec résolution des références.

Règles : fusion sur les codes métier (pas de doublon) ; une ligne déjà « validée » n'est jamais réécrite (elle est
signalée) ; chaque chargement est tracé dans ``Synchronisations`` et ``Journal``.
"""
from __future__ import annotations

import datetime as dt
from typing import Dict, List

from . import catalogues as C

CLES = {"Sous_bassins": ["PTGE", "Code"], "Sous_bassin_Unites_hydro": ["Sous_bassin", "Code_unite"],
        "Types_exploitation": ["PTGE", "Code", "Version"], "Assolements": ["PTGE", "Type_exploitation", "Culture"],
        "Filieres": ["PTGE", "Code", "Version"], "Hypotheses": ["PTGE", "Cle", "Version"],
        "Volumes": ["PTGE", "Usage", "Nature", "Periode", "Version"], "Scenarios": ["PTGE", "Code"],
        "Scenario_leviers": ["Scenario", "Levier"]}


def _maintenant() -> float:
    return dt.datetime.now(dt.timezone.utc).timestamp()


def _fusion(g, table: str, lignes: List[dict], journal: List[str]) -> Dict[str, int]:
    """Fusionne en sautant les lignes déjà validées ; renvoie {Code: id} quand la table a un Code."""
    if not lignes:
        return {}
    cle = CLES[table]
    existants = {tuple(r.get(k) for k in cle): r for r in g.lire(table)}
    a_ecrire = []
    for x in lignes:
        r = existants.get(tuple(x.get(k) for k in cle))
        if r and r.get("Statut_validation") == "validé":
            journal.append(f"{table} {x.get('Code') or x.get('Cle') or ''} : valeur validée conservée (non réécrite)")
            continue
        a_ecrire.append(x)
    g.fusionner(table, cle, a_ecrire)
    return {r["Code"]: r["id"] for r in g.lire(table) if r.get("Code")} if "Code" in cle else {}


def charger_jeu(g, code: str, jeu: str) -> List[str]:
    """Charge le jeu de données ``jeu`` de l'application dans le PTGE de code national ``code``."""
    ptge = {r["Code"]: r["id"] for r in g.lire("PTGE")}
    if code not in ptge:
        raise ValueError(f"PTGE {code} absent de la table PTGE : lancer d'abord --recensement")
    P, journal = ptge[code], []
    data = C.charger(jeu)
    t = C.territoriaux(data, P)
    sb = _fusion(g, "Sous_bassins", t["Sous_bassins"], journal)
    sb = {k: v for k, v in sb.items()}
    _fusion(g, "Sous_bassin_Unites_hydro", [{**{k: v for k, v in x.items() if k != "_sb"}, "Sous_bassin": sb[x["_sb"]]}
                                            for x in t["Sous_bassin_Unites_hydro"] if x["_sb"] in sb], journal)
    types = [{**{k: v for k, v in x.items() if k != "_sbs"}, "Sous_bassins": ["L"] + [sb[s] for s in x["_sbs"] if s in sb]}
             for x in t["Types_exploitation"]]
    _fusion(g, "Types_exploitation", types, journal)
    ty = {r["Code"]: r["id"] for r in g.lire("Types_exploitation", {"PTGE": [P]})}
    _fusion(g, "Assolements", [{**{k: v for k, v in x.items() if k != "_type"}, "Type_exploitation": ty[x["_type"]]}
                               for x in t["Assolements"] if x["_type"] in ty], journal)
    for table in ("Filieres", "Hypotheses", "Volumes"):
        _fusion(g, table, t.get(table, []), journal)
    _fusion(g, "Scenarios", t["Scenarios"], journal)
    sc = {r["Code"]: r["id"] for r in g.lire("Scenarios", {"PTGE": [P]})}
    lev = {r["Code"]: r["id"] for r in g.lire("Leviers")}
    _fusion(g, "Scenario_leviers", [{**{k: v for k, v in x.items() if not k.startswith("_")}, "Scenario": sc[x["_sc"]], "Levier": lev[x["_lev"]]}
                                    for x in t["Scenario_leviers"] if x["_sc"] in sc and x["_lev"] in lev], journal)
    n = sum(len(v) for v in t.values())
    g.ajouter("Synchronisations", [{"PTGE": P, "Date": _maintenant(), "Sens": "TERRITEAU vers Grist", "Type_objet": f"jeu {jeu}",
                                    "Statut": "ok", "Nombre_enregistrements": n, "Erreur": "\n".join(journal)}])
    g.ajouter("Journal", [{"PTGE": P, "Date": _maintenant(), "Auteur": "sync.py", "Action": f"Chargement du jeu {jeu}",
                           "Table_concernee": "*", "Origine": "synchronisation"}])
    g.modifier("PTGE", [{"id": P, "Statut_synchronisation": "ok", "Date_derniere_synchronisation": _maintenant(),
                         "Calculable_TERRITEAU": True, "Jeu_donnees_TERRITEAU": jeu}])
    return journal + [f"{code} : {n} lignes chargées depuis {jeu}"]


def charger_demonstration(g) -> List[str]:
    d = C.demonstration()
    ptge = {r["Code"]: r["id"] for r in g.lire("PTGE")}
    g.fusionner("Utilisateurs", ["Email"], d["Utilisateurs"])
    us = {r["Email"]: r["id"] for r in g.lire("Utilisateurs")}
    g.fusionner("Droits_PTGE", ["Utilisateur", "PTGE"], [
        {"Utilisateur": us[e], "PTGE": ptge[c], "Role": r, "Peut_lire": l, "Peut_modifier": m, "Peut_valider": v, "Statut": "actif"}
        for e, c, r, l, m, v in d["Droits"] if c in ptge])
    j: List[str] = []
    for table in ("Sous_bassins", "Volumes"):
        _fusion(g, table, [{**{k: v for k, v in x.items() if k != "_code"}, "PTGE": ptge[x["_code"]]} for x in d[table] if x["_code"] in ptge], j)
    return j + [f"{len(d['Utilisateurs'])} comptes de test, {len(d['Droits'])} droits, données fictives Adour amont et Chéran"]
