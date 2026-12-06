# -*- coding: utf-8 -*-
"""
Règles d'accès du document « TERRITEAU – PTGE » (isolation par ligne, par PTGE)
==============================================================================
Principe : un attribut utilisateur ``user.Moi`` = ligne de la table ``Utilisateurs`` dont l'``Email`` est celui du compte
connecté. Ses colonnes calculées ``PTGE_lecture``, ``PTGE_ecriture`` et ``PTGE_validation`` (listes de PTGE) viennent de
``Droits_PTGE`` : une personne présente sur plusieurs PTGE a plusieurs lignes de droits.

Ordre des règles d'une table territoriale (le premier qui décide un droit l'emporte, droit par droit) :
 1. propriétaire du document, SGPE ou compte technique de l'application      → tout ;
 2. ligne validée, sans droit de validation                                  → ni modification ni suppression
    (une valeur validée se remplace par une nouvelle version, colonne ``Remplace``) ;
 3. passage au statut « validé » sans droit de validation                    → refusé (règle de colonne) ;
 4. ligne de mon PTGE, et PTGE après modification aussi à moi                → modification ;
 5. nouvelle ligne rattachée à un PTGE où j'écris                            → création ;
 6. ligne d'un PTGE où j'écris                                               → lecture et suppression ;
 7. ligne d'un PTGE où je lis                                                → lecture seule ;
 8. tous les autres                                                          → rien (ni lecture, ni écriture).

Un filtre d'affichage n'est jamais une protection : ces règles s'appliquent aussi à l'API, aux exports et aux formulaires.
Le même jeu de règles est évalué par ``tests/test_acces_grist.py`` (simulateur) avant toute application au document.
"""
from __future__ import annotations

from typing import Dict, List, Tuple

from .schema import T, TABLES

ADMIN = 'user.Access == OWNER or user.Moi.Role_global in ["SGPE", "Technique"]'
ACTIF = "user.Moi.Actif == True"
VALIDE_INTERDIT = "Valeur validée : créez une nouvelle version (colonne Remplace) au lieu de la modifier."

ATTRIBUT = {"name": "Moi", "tableId": "Utilisateurs", "lookupColId": "Email", "charId": "Email"}

Regle = Tuple[str, str, str]           # (formule, permissions, mémo)


def _territoriales(optionnel: bool, a_validation: bool, journal: bool = False, formulaire: bool = False) -> List[Regle]:
    r: List[Regle] = [(ADMIN, "all", "")]
    if journal:   # journal : ajout seulement, jamais de modification ni de suppression
        r = [(ADMIN, "+CR-UD", ""), ("True", "-UD", "Le journal ne se modifie pas.")]
    if optionnel:  # lignes nationales (PTGE vide) : lecture pour tout utilisateur actif
        r.append(("rec.PTGE == 0 and " + ACTIF, "+R-D", ""))
        r.append(("newRec.PTGE == 0", "-CU", "Une ligne nationale (sans PTGE) n'est créée ou modifiée que par le SGPE."))
    if a_validation:
        # une valeur validée est figée pour tous, valideurs compris (seul son statut peut passer à « obsolète » ou
        # « contesté », règle de colonne ci-dessous) : on la remplace par une nouvelle version, l'historique est conservé
        r.append(('rec.Statut_validation == "validé"', "-UD", VALIDE_INTERDIT))
        # la création se contrôle au niveau de la table (une règle de colonne ne porte que sur R et U)
        r.append(('newRec.Statut_validation == "validé" and newRec.PTGE not in user.Moi.PTGE_validation', "-C",
                  "Seule une personne habilitée à valider peut créer une valeur « validée »."))
    if formulaire:   # réponse par un formulaire publié (lien de partage) : création seule, jamais lecture ni modification ;
        # la ligne arrive « à vérifier » (formule de déclenchement) et une ligne « validée » reste refusée par la règle ci-dessus
        r.append(("user.ShareRef is not None", "+C", ""))
    r += [
        ("rec.PTGE in user.Moi.PTGE_ecriture and newRec.PTGE in user.Moi.PTGE_ecriture", "+U", ""),
        ("newRec.PTGE in user.Moi.PTGE_ecriture", "+C", ""),
        ("rec.PTGE in user.Moi.PTGE_ecriture", "+RD", ""),
        ("rec.PTGE in user.Moi.PTGE_lecture", "+R", ""),
        ("", "none", "Données d'un PTGE auquel vous n'êtes pas rattaché·e."),
    ]
    return r


def regles() -> Dict[Tuple[str, str], List[Regle]]:
    """{(table, colonnes): [(formule, permissions, mémo)…]} dans l'ordre d'application."""
    out: Dict[Tuple[str, str], List[Regle]] = {}
    # Structure : seuls les propriétaires modifient les tables et colonnes
    out[("*", "*")] = [("user.Access != OWNER", "-S", "Seul l'administrateur modifie la structure du référentiel.")]
    for t in T:
        a_validation = any(c.id == "Statut_validation" for c in t.cols)
        if t.id == "PTGE":
            out[("PTGE", "Code")] = [(ADMIN, "all", ""), ("True", "-U", "Le code national d'un PTGE n'est modifiable que par le SGPE.")]
            out[("PTGE", "Animateur")] = [(ADMIN, "all", ""), ("rec.id in user.Moi.PTGE_lecture", "+R", ""),
                                          ("", "none", "Contact réservé aux personnes rattachées à ce PTGE.")]
            out[("PTGE", "*")] = [(ADMIN, "all", ""), ("rec.id in user.Moi.PTGE_ecriture", "+RU", ""),
                                  (ACTIF, "+R-CUD", ""),
                                  # liste déroulante des formulaires publiés : annuaire public (Gest'eau), contacts exclus (règle de colonne)
                                  ("user.ShareRef is not None", "+R-CUD", ""), ("", "none", "Compte non habilité.")]
        elif t.id == "Utilisateurs":
            out[(t.id, "Empreinte_code")] = [(ADMIN, "all", ""), ("", "none", "Réservé au SGPE.")]
            out[(t.id, "*")] = [(ADMIN, "all", ""), ("rec.Email == user.Email", "+R", ""), ("", "none", "Annuaire réservé au SGPE.")]
        elif t.id == "Droits_PTGE":
            out[(t.id, "*")] = [(ADMIN, "all", ""), ("rec.Utilisateur == user.Moi.id", "+R", ""),
                                ("", "none", "Droits réservés au SGPE.")]
        elif t.national:
            out[(t.id, "*")] = [(ADMIN, "all", ""), (ACTIF, "+R-CUD", ""), ("", "none", "Compte non habilité.")]
        elif t.id == "Journal":
            out[(t.id, "*")] = _territoriales(optionnel=True, a_validation=False, journal=True)
        else:
            optionnel = not any(c.id == "PTGE" and c.required for c in t.cols)
            out[(t.id, "*")] = _territoriales(optionnel, a_validation, formulaire=bool(t.formulaire))
        if a_validation and t.id not in ("PTGE",):
            out[(t.id, "Statut_validation")] = [
                (ADMIN, "all", ""),
                ('rec.Statut_validation == "validé" and rec.PTGE in user.Moi.PTGE_validation and '
                 'newRec.Statut_validation in ["obsolète", "contesté"]', "+U", ""),
                ('newRec.Statut_validation == "validé" and newRec.PTGE not in user.Moi.PTGE_validation', "-U",
                 "Seule une personne habilitée à valider peut donner le statut « validé »."),
            ]
    return out


def appliquer(g) -> int:
    """Remplace toutes les règles du document (propriétaire uniquement), en deux temps :
    ressources d'abord (pour connaître leurs identifiants), puis règles. Renvoie le nombre de règles."""
    import json
    anciennes_r = [r["id"] for r in g.lire("_grist_ACLRules")]
    anciennes_s = [r["id"] for r in g.lire("_grist_ACLResources")]
    acts = []
    if anciennes_r:
        acts.append(["BulkRemoveRecord", "_grist_ACLRules", anciennes_r])
    if anciennes_s:
        acts.append(["BulkRemoveRecord", "_grist_ACLResources", anciennes_s])
    res = regles()
    cles = list(res)
    acts.append(["BulkAddRecord", "_grist_ACLResources", [None] * len(cles),
                 {"tableId": [t for t, _ in cles], "colIds": [c for _, c in cles]}])
    r = g.actions(acts)
    ids = r["retValues"][-1]
    lignes = [{"resource": ids[cles.index(("*", "*"))], "aclFormula": "", "permissionsText": "", "rulePos": 1,
               "memo": "", "userAttributes": json.dumps(ATTRIBUT)}]
    pos = 2
    for k, liste in res.items():
        for f, p, m in liste:
            lignes.append({"resource": ids[cles.index(k)], "aclFormula": f, "permissionsText": p, "rulePos": pos, "memo": m,
                           "userAttributes": ""})
            pos += 1
    g.actions([["BulkAddRecord", "_grist_ACLRules", [None] * len(lignes),
                {c: [x[c] for x in lignes] for c in lignes[0]}]])
    return len(lignes)


if __name__ == "__main__":
    n = sum(len(v) for v in regles().values())
    print(f"{len(regles())} ressources, {n} règles ; tables protégées : {len(TABLES)}")
