# -*- coding: utf-8 -*-
"""Génère docs/grist_dictionnaire.md (une section par table, une ligne par champ) à partir de schema.py et acces.py.

    python -m referentiel_grist.documenter
"""
import os

from .acces import regles
from .schema import SCHEMA_VERSION, T

TYPES = {"Text": "Texte", "Numeric": "Numérique", "Int": "Entier", "Bool": "Booléen", "Date": "Date", "DateTime": "Date et heure",
         "Choice": "Choix", "ChoiceList": "Choix multiple", "Ref": "Référence", "RefList": "Liste de références", "Attachments": "Pièce jointe"}


def generer() -> str:
    R = regles()
    l = [f"# Dictionnaire du référentiel Grist « TERRITEAU – PTGE »", "",
         f"*Généré depuis `referentiel_grist/schema.py` (schéma {SCHEMA_VERSION}). Ne pas modifier à la main : modifier le schéma puis relancer "
         "`python -m referentiel_grist.documenter`.*", "",
         "Conventions : chaque table territoriale porte une colonne **PTGE** (référence directe), filtrée par les règles d'accès. "
         "Les tables **nationales** n'en ont pas et sont en lecture seule hors SGPE. **Statut de la donnée** (d'où vient-elle) et "
         "**statut de validation** (qu'en a décidé l'instance) sont distincts. Une valeur validée ne se modifie pas : on ajoute une "
         "nouvelle ligne (colonne *Remplace*, *Version* + 1). Volumes en m³ (unité canonique).", ""]
    bloc = None
    for t in T:
        if t.bloc != bloc:
            bloc = t.bloc
            l += [f"## {bloc}", ""]
        portee = "nationale" if t.national else ("territoriale (PTGE facultatif : vide = valeur nationale)"
                                                 if not any(c.id == "PTGE" and c.required for c in t.cols) else "territoriale")
        l += [f"### {t.id}", "", t.desc, "", f"- Portée : {portee}" + (f" · clé métier : `{t.cle}`" if t.cle else "")
              + (f" · formulaire : {t.formulaire}" if t.formulaire else ""),
              f"- Règles d'accès : {len(R.get((t.id, '*'), []))} règles de table"
              + "".join(f", règles propres à `{c}`" for (tb, c) in R if tb == t.id and c != "*"), "",
              "| Champ | Type | Obligatoire | Description |", "|---|---|---|---|"]
        for c in t.cols:
            ty = TYPES.get(c.type, c.type) + (f" → {c.ref}" if c.ref else "") + (" (formule)" if c.formula else "")
            desc = c.desc + (f" Choix : {', '.join(c.choices)}." if c.choices else "")
            l.append(f"| `{c.id}` | {ty} | {'oui' if c.required else ''} | {desc.replace('|', '/')} |")
        l.append("")
    return "\n".join(l)


if __name__ == "__main__":
    dest = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docs", "grist_dictionnaire.md")
    with open(dest, "w", encoding="utf-8") as f:
        f.write(generer() + "\n")
    print("écrit :", dest)
