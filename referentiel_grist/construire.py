# -*- coding: utf-8 -*-
"""
Construction et mise à jour du document Grist « TERRITEAU – PTGE » à partir de schema.py
=========================================================================================
Idempotent : crée ce qui manque, met à jour libellés, descriptions, choix et formules ; ne supprime jamais une table ni
une colonne (une colonne retirée du schéma est seulement signalée).

    # variables : GRIST_SERVEUR, GRIST_API_KEY, GRIST_REF_DOC_ID (jamais dans le dépôt)
    python -m referentiel_grist.construire --plan              # affiche ce qui serait fait, sans rien écrire
    python -m referentiel_grist.construire --structure          # tables et colonnes
    python -m referentiel_grist.construire --acces              # remplace les règles d'accès (propriétaire du document)
    python -m referentiel_grist.construire --recensement <dossier ptge>   # PTGE + Livrables depuis _recensement/*.csv
    python -m referentiel_grist.construire --catalogues         # Indicateurs, Hypotheses_ref, Leviers, Sources depuis le moteur

Pour créer le document : dans Grist, « Nouveau document » nommé « TERRITEAU – PTGE », puis copier son identifiant
(Paramètres du document > ID) dans GRIST_REF_DOC_ID.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys

from .schema import SCHEMA_VERSION, T, TABLES

AFFICHAGE = ["Code", "Code_seance", "Code_INSEE", "Code_UE", "Code_station", "Code_source", "Email", "Titre", "Nom", "Libelle", "Cle"]


def affichage(table: str) -> str:
    t = TABLES[table]
    ids = [c.id for c in t.cols]
    if t.id == "PTGE":
        return "Nom"
    return next((a for a in ([t.cle] if t.cle else []) + AFFICHAGE if a in ids), "")


def plan_structure(existant: dict) -> list:
    """Liste d'opérations [(op, table, détail)] ; existant = {table: {col: champs}}."""
    ops = []
    for t in T:
        if t.id not in existant:
            ops.append(("table", t.id, [c for c in t.cols if c.type not in ("Ref", "RefList") and not c.formula]))
    for t in T:
        cols = existant.get(t.id, {})
        for c in t.cols:
            if c.id not in cols and not (t.id not in existant and c.type not in ("Ref", "RefList") and not c.formula):
                ops.append(("colonne", t.id, c))
            elif c.id in cols:
                ops.append(("maj", t.id, c))
        for cid in cols:
            if cid not in {c.id for c in t.cols} and not cid.startswith(("gristHelper", "manualSort")):
                ops.append(("hors schéma", t.id, cid))
    return ops


def structure(g, plan_seul: bool = False) -> None:
    existant = {}
    for tid in g.tables() if not plan_seul or os.environ.get("GRIST_REF_DOC_ID") else []:
        existant[tid] = {c["id"]: c["fields"] for c in g.colonnes(tid)}
    ops = plan_structure(existant)
    for op, table, x in ops:
        if op == "hors schéma":
            print(f"  ! {table}.{x} n'est pas dans le schéma (conservée)")
    if plan_seul:
        for op, table, x in ops:
            if op != "maj":
                print(op, table, [c.id for c in x] if isinstance(x, list) else getattr(x, "id", x))
        return
    nouvelles = [(table, cols) for op, table, cols in ops if op == "table"]
    if nouvelles:   # passe 1 : tables avec leurs colonnes simples
        g.requete("POST", g.d("tables"), {"tables": [{"id": t, "columns": [{"id": c.id, "fields": c.champs_grist()} for c in cols]}
                                                      for t, cols in nouvelles]})
        print(f"{len(nouvelles)} tables créées")
    # passe 2 : références, formules, colonnes manquantes
    ajout = {}
    for op, table, c in ops:
        if op == "colonne":
            ajout.setdefault(table, []).append(c)
    for table, cols in ajout.items():
        g.requete("POST", g.d(f"tables/{table}/columns"), {"columns": [{"id": c.id, "fields": c.champs_grist()} for c in cols]})
    print(f"{sum(len(v) for v in ajout.values())} colonnes ajoutées")
    # passe 3 : mise à jour des métadonnées (libellé, description, choix, formule) et colonne affichée des références
    refs = {tid: {c["id"]: c["fields"]["colRef"] for c in g.colonnes(tid)} for tid in {c.ref for t in T for c in t.refs}}
    for t in T:
        maj = []
        for c in t.cols:
            f = c.champs_grist()
            if c.type in ("Ref", "RefList") and affichage(c.ref):
                f["visibleCol"] = refs[c.ref].get(affichage(c.ref))
            if (op_existant := existant.get(t.id, {}).get(c.id)) and op_existant.get("type") not in (None, "Any", f["type"]):
                f.pop("type")   # ne jamais convertir le type d'une colonne existante en silence
                print(f"  ! {t.id}.{c.id} : type {op_existant.get('type')} conservé (schéma : {c.type})")
            maj.append({"id": c.id, "fields": f})
        groupes = {}   # Grist exige les mêmes champs pour toutes les colonnes d'un même PATCH
        for m in maj:
            groupes.setdefault(tuple(sorted(m["fields"])), []).append(m)
        for lot in groupes.values():
            try:
                g.requete("PATCH", g.d(f"tables/{t.id}/columns"), {"columns": lot})
            except Exception as e:  # noqa: BLE001 - on isole la colonne fautive et on continue
                print(f"  ! {t.id} : mise à jour groupée refusée ({e}) ; colonne par colonne :")
                for m in lot:
                    try:
                        g.requete("PATCH", g.d(f"tables/{t.id}/columns"), {"columns": [m]})
                    except Exception as e2:  # noqa: BLE001
                        print(f"    ! {t.id}.{m['id']} : {e2}")
    # le journal ne s'écrit qu'en ajout (règle d'accès, propriétaire compris) : une ligne par passage
    import datetime as _dt
    g.ajouter("Journal", [{
        "Action": "Structure du référentiel", "Identifiant_enregistrement": f"schéma {SCHEMA_VERSION}", "Origine": "import",
        "Table_concernee": "*", "Auteur": "construire.py", "Date": _dt.datetime.now(_dt.timezone.utc).timestamp()}])
    print("structure à jour (schéma", SCHEMA_VERSION, ")")


def acces(g) -> None:
    from .acces import appliquer
    n = appliquer(g)
    print(f"{n} règles d'accès appliquées : vérifier avec « Voir en tant que » (guide SGPE, § tests)")


ETAT = {"non démarré": "non démarré", "emergence": "émergence", "etat des lieux et diagnostic": "état des lieux et diagnostic",
        "elaboration, co-construction des scénarios et programme d’actions": "élaboration",
        "mise en œuvre du programme d’actions": "mise en œuvre", "révision": "révision", "achevé": "achevé"}
BASSIN = {"Guadeloupe": "Outre-mer", "Martinique": "Outre-mer", "Réunion": "Outre-mer", "Mayotte": "Outre-mer", "Guyane": "Outre-mer"}


def date_iso(txt: str):
    """« 31/03/2021 » -> epoch (Grist Date) ; sinon None (la valeur texte d'origine reste dans les colonnes texte)."""
    import datetime as dt
    try:
        j, m, a = txt.strip().split("/")
        return int(dt.datetime(int(a), int(m), int(j), tzinfo=dt.timezone.utc).timestamp())
    except Exception:  # noqa: BLE001
        return None


def lignes_ptge(dossier: str, avec_contacts: bool = False) -> list:
    rows = list(csv.DictReader(open(os.path.join(dossier, "_recensement", "ptge.csv"), encoding="utf-8-sig"), delimiter=";"))
    out = []
    for r in rows:
        out.append({"Code": r["code"], "Nom": r["nom"], "Bassin": BASSIN.get(r["bassin"], r["bassin"]),
                    "Departement_pilote": r["departement_pilote"], "Structure_porteuse": r["porteur"],
                    "Etape": str(r["etape"]), "Etat": ETAT.get(r["etat"].lower(), r["etat"].lower()),
                    "Date_emergence": r["date_emergence"], "Date_adoption": r["date_adoption"],
                    "Date_validation": date_iso(r["date_validation"]), "Revision": r["revision"], "SAGE": r["sage"],
                    "Site": r["site"], "Lien_fiche": r["lien_gesteau"], "Calculable_TERRITEAU": bool(r["donnees"]),
                    "Jeu_donnees_TERRITEAU": r["donnees"], "Statut_synchronisation": "jamais",
                    "Source_recensement": "Export Gest'eau du 7 décembre 2026 (gesteau.fr/export-ptge/csv)"})
    return out


def recensement(g, dossier: str) -> None:
    ptge = lignes_ptge(dossier)
    g.fusionner("PTGE", ["Code"], ptge)
    ids = {r["Code"]: r["id"] for r in g.lire("PTGE")}
    livs = list(csv.DictReader(open(os.path.join(dossier, "_recensement", "livrables.csv"), encoding="utf-8-sig"), delimiter=";"))
    existants = {r.get("URL") for r in g.lire("Livrables")}
    nouv = [{"PTGE": ids[x["PTGE"]], "Type": x["Type"] if x["Type"] in TABLES["Livrables"].cols[2].choices else "autre",
             "Titre": x["Titre"][:250], "Auteur_ou_bureau_etudes": x["Auteur"], "URL": x["URL"],
             "URL_stockage": x["Dossier_local"], "Statut": x["Statut"] if x["Statut"] in ("prévu", "à trier", "déposé", "validé") else "à trier",
             "Source_detail": "Collecte automatique sur le site du PTGE (à trier)" if x["Type"] != "site du PTGE" else "Export Gest'eau"}
            for x in livs if x["PTGE"] in ids and x["URL"] not in existants]
    g.ajouter("Livrables", nouv)
    print(f"{len(ptge)} PTGE fusionnés, {len(nouv)} livrables ajoutés")


def catalogues(g) -> None:
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from . import catalogues as C
    for table, cle, lignes in C.toutes():
        if table == "Referentiel_irrigation":   # lien vers le catalogue des sources (référence Grist), par le code de la source
            src = {r.get("Code_source"): r["id"] for r in g.lire("Sources")}
            lignes = [dict(x, Source=src[x["Code_source"]]) if x.get("Code_source") in src else x for x in lignes]
            deja = {r.get("Code"): r for r in g.lire(table)}
            # une valeur validée dans Grist n'est jamais réécrite par l'import
            lignes = [x for x in lignes if (deja.get(x["Code"]) or {}).get("Statut_validation") != "validé"]
        if table == "Catalogue_actions":   # le levier est une référence Grist ; une ligne validée n'est pas réécrite
            lev = {r.get("Code"): r["id"] for r in g.lire("Leviers")}
            deja = {r.get("Code"): r for r in g.lire(table)}
            lignes = [dict(x, Levier=lev.get(x.get("Levier"), 0)) for x in lignes
                      if (deja.get(x["Code"]) or {}).get("Statut_validation") != "validé"]
        g.fusionner(table, [cle], lignes)
        print(f"{table} : {len(lignes)} lignes")


def main(argv=None, client=None) -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--plan", action="store_true")
    p.add_argument("--structure", action="store_true")
    p.add_argument("--acces", action="store_true")
    p.add_argument("--recensement")
    p.add_argument("--catalogues", action="store_true")
    p.add_argument("--demo", action="store_true", help="Garonne Amont (jeu de l'application) + comptes et données fictifs de test")
    p.add_argument("--tout", action="store_true", help="structure, catalogues, recensement (--recensement requis), démonstration, accès")
    a = p.parse_args(argv)
    if a.tout:
        a.structure = a.catalogues = a.demo = a.acces = True
    if a.plan and not os.environ.get("GRIST_API_KEY"):
        for op, table, x in plan_structure({}):
            if op == "table":
                print(f"table {table} : {len(x)} colonnes simples")
        print(f"{len(T)} tables ; références et formules ajoutées en passe 2")
        return
    from .client import Grist
    g = client or Grist()
    if a.plan:
        structure(g, plan_seul=True)
    if a.structure:
        structure(g)
    if a.recensement:
        recensement(g, a.recensement)
    if a.catalogues:
        catalogues(g)
    if a.demo:
        from .sync import charger_demonstration, charger_jeu
        for m in charger_jeu(g, "PTGE05009", "garonne_amont") + charger_demonstration(g):
            print(" ", m)
    if a.acces:   # en dernier : les règles ne gênent pas le chargement initial
        acces(g)


if __name__ == "__main__":
    main()
