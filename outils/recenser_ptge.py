# -*- coding: utf-8 -*-
"""
Recensement national des PTGE à partir de l'export Gest'eau (https://www.gesteau.fr/export-ptge/csv).

    python outils/recenser_ptge.py <export_gesteau.csv> <dossier_ptge>

Produit :
* ``donnees/ptge/catalogue.json`` (dépôt PUBLIC) : une entrée par PTGE, colonnes de la table Grist « PTGE ».
  Aucune donnée personnelle (noms et e-mails des animateurs exclus) ;
* dans <dossier_ptge> (fichiers de l'utilisatrice, hors dépôt) : un dossier ``<bassin>/<ptge>/`` par PTGE avec ``fiche.md``
  (y compris les contacts publiés par Gest'eau), ``_recensement/ptge.csv`` (table PTGE pour Grist) et
  ``_recensement/livrables.csv`` (table Livrables, amorcée avec le site de chaque PTGE).

Les PTGE calculables dans TERRITEAU (jeu de données existant) gardent le lien vers leurs données.
"""
from __future__ import annotations

import csv
import json
import os
import re
import sys
import unicodedata

ICI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CALCULABLES = {"PTGE05009": "garonne_amont"}
ETAPE = {"non démarré": 1, "emergence": 1, "etat des lieux et diagnostic": 2,
         "elaboration, co-construction des scénarios et programme d’actions": 3,
         "mise en œuvre du programme d’actions": 4, "révision": 4, "achevé": 4}


def slug(txt: str) -> str:
    """Identifiant de dossier et d'URL (même règle que les adresses Gest'eau : minuscules, sans accent ni apostrophe)."""
    t = unicodedata.normalize("NFKD", txt).encode("ascii", "ignore").decode().lower()
    t = re.sub(r"['’]", "", t)
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")


def principal(r):
    return [r[f"Structure Porteuse {i} - Nom"].strip() for i in (1, 2) if r[f"Structure Porteuse {i} - Nom"].strip()]


def main(export_csv: str, dossier: str) -> None:
    rows = list(csv.DictReader(open(export_csv, encoding="utf-8-sig"), delimiter=";"))
    cat, table, livrables = [], [], []
    for r in rows:
        code, nom = r["Code du PTGE"].strip(), r["Nom du PTGE"].strip()
        bassin = r["Bassin hydrographique"].strip()
        etat = r["État d'avancement"].strip()
        dossier_ptge = os.path.join(slug(bassin), slug(nom))
        validation = r["Approbation par le préfet coordonnateur de bassin"].strip() or r["Adoption par le comité de pilotage ou la CLE"].strip()
        e = {"id": CALCULABLES.get(code, slug(nom)), "code": code, "nom": nom, "bassin": bassin,
             "departement_pilote": r["Département pilote"].strip(), "porteur": " ; ".join(principal(r)),
             "etat": etat, "etape": ETAPE.get(etat.lower(), 1), "date_emergence": r["Date d'émergence du PTGE"].strip(),
             "date_adoption": r["Adoption par le comité de pilotage ou la CLE"].strip(),
             "date_validation": r["Approbation par le préfet coordonnateur de bassin"].strip(),
             "revision": " ; ".join(x for x in (r["Décision d'engager la révision"].strip(), r["Adoption du PTGE révisé"].strip(),
                                                r["Approbation du PTGE révisé"].strip()) if x),
             "sage": r["SAGE sur le territoire"].strip(), "site": r["Site internet"].strip(),
             "lien_gesteau": f"https://www.gesteau.fr/ptge/{slug(nom)}", "dossier_local": dossier_ptge.replace(os.sep, "/"),
             "donnees": CALCULABLES.get(code, ""), "grist_doc": ""}
        cat.append(e)
        table.append({**e, "validation": validation})
        if e["site"]:
            livrables.append({"PTGE": code, "Nom_PTGE": nom, "Etape": "", "Type": "site du PTGE", "Titre": f"Site du PTGE {nom}",
                              "Date": "", "Auteur": e["porteur"], "URL": e["site"], "Dossier_local": e["dossier_local"], "Statut": "déposé"})
        # fiche locale (contacts compris : données publiées par Gest'eau, conservées hors dépôt)
        d = os.path.join(dossier, dossier_ptge)
        os.makedirs(d, exist_ok=True)
        contacts = [f"- {r[f'Intervenant {i} - Nom']} ({r[f'Intervenant {i} - Fonction']}) – {r[f'Intervenant {i} - Email']}"
                    for i in (1, 2, 3) if r[f"Intervenant {i} - Nom"].strip()]
        lignes = [f"# PTGE {nom} ({code})", "", f"*Source : export Gest'eau, copie du 6 mars 2026 (Internet Archive).*", "",
                  f"- **Bassin** : {bassin} · **département pilote** : {e['departement_pilote']}",
                  f"- **État d'avancement** : {etat} (étape TERRITEAU {e['etape']})",
                  f"- **SAGE** : {e['sage'] or '–'}",
                  f"- **Émergence** : {e['date_emergence'] or '–'} · **adoption** : {e['date_adoption'] or '–'} · **approbation préfet** : {e['date_validation'] or '–'}",
                  f"- **Révision** : {e['revision'] or '–'}",
                  f"- **Structures porteuses** : {e['porteur'] or '–'}",
                  f"- **Site** : {e['site'] or '–'}", f"- **Fiche Gest'eau** : {e['lien_gesteau']}", "", "## Contacts", ""] + (contacts or ["–"]) + \
                 ["", "## Livrables", "", "Voir `_recensement/livrables.csv` et les documents de ce dossier."]
        with open(os.path.join(d, "fiche.md"), "w", encoding="utf-8") as f:
            f.write("\n".join(lignes) + "\n")

    cat.append({"id": "demo", "code": "", "nom": "Bassin de la Lise (fictif)", "bassin": "Démonstration", "departement_pilote": "",
                "porteur": "Syndicat mixte fictif", "etat": "Démonstration", "etape": 3, "donnees": "demo", "grist_doc": ""})
    cat.sort(key=lambda x: (x["donnees"] == "", x["bassin"], x["nom"]))
    with open(os.path.join(ICI, "donnees", "ptge", "catalogue.json"), "w", encoding="utf-8") as f:
        json.dump({"note": "Recensement national des PTGE (export Gest'eau du 6 mars 2026). Même colonnes que la table Grist « PTGE ». "
                           "Sans données personnelles : les contacts sont gardés hors dépôt. Calculable dans TERRITEAU si « donnees » est renseigné.",
                   "source": "https://www.gesteau.fr/export-ptge/csv (copie Internet Archive 20260306183009)", "ptge": cat},
                  f, ensure_ascii=False, indent=1)
    rec = os.path.join(dossier, "_recensement")
    os.makedirs(rec, exist_ok=True)
    champs = list(table[0].keys())
    with open(os.path.join(rec, "ptge.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=champs, delimiter=";")
        w.writeheader()
        w.writerows(table)
    with open(os.path.join(rec, "livrables.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(livrables[0].keys()), delimiter=";")
        w.writeheader()
        w.writerows(livrables)
    print(f"{len(rows)} PTGE ; {len(livrables)} livrables amorcés ; dossiers dans {dossier}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
