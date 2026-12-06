# -*- coding: utf-8 -*-
"""Simulateur des règles d'accès Grist (referentiel_grist/acces.py) : cinq profils de la spécification.

Reproduit la logique de Grist : pour une cellule, règles de la colonne, puis de la table, puis du document ;
droit par droit, la première règle qui correspond et qui fixe ce droit l'emporte ; à défaut, les éditeurs ont tout.
Les règles qui lisent ``newRec`` ne valent que pour la création et la modification.
Ce test vérifie la logique des règles ; il ne remplace pas le contrôle « Voir en tant que » dans Grist (voir le guide SGPE).
Lancer : python tests/test_acces_grist.py
"""
import os
import sys
from types import SimpleNamespace as N

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from referentiel_grist.acces import regles  # noqa: E402

R = regles()
OWNER, EDITOR, VIEWER = "owners", "editors", "viewers"


def utilisateur(email, role=None, lecture=(), ecriture=(), validation=(), acces=EDITOR, uid=10):
    moi = N(id=uid if role or lecture else 0, Role_global=role, Actif=bool(role or lecture), PTGE_lecture=list(lecture),
            PTGE_ecriture=list(ecriture), PTGE_validation=list(validation))
    return N(Email=email, Access=acces, Moi=moi, ShareRef=None)


def ligne(**k):
    return N(**{"id": 1, "PTGE": 0, "Statut_validation": None, "Email": "", "Utilisateur": 0, **k})


def autorise(user, bit, table, col="*", rec=None, newRec=None):
    for res in ([(table, col)] if col != "*" else []) + [(table, "*"), ("*", "*")]:
        for f, p, _ in R.get(res, []):
            if "newRec" in f and bit not in "CU":
                continue
            # À la création, on ne présume pas de ce que vaut « rec » dans Grist (ligne vide ou nouvelle ligne) :
            # une règle qui décide le droit C doit donner le même résultat dans les deux cas.
            recs = [ligne(), newRec] if bit == "C" else [rec or ligne()]
            vals = {bool(eval(f, {}, {"user": user, "rec": x, "newRec": newRec or rec or ligne(), "OWNER": OWNER}))  # noqa: S307
                    if f else True for x in recs}
            fixe_c = p in ("all", "none") or "C" in p
            if len(vals) > 1:
                if fixe_c:
                    raise AssertionError(f"règle ambiguë à la création : {f} ({p})")
                continue
            if not vals.pop():
                continue
            if p == "all":
                return True
            if p == "none":
                return False
            signe = None
            for c in p:
                if c in "+-":
                    signe = c
                elif c == bit:
                    return signe == "+"
    return user.Access in (OWNER, EDITOR) if bit != "S" else user.Access == OWNER


A, B = 1, 2   # deux PTGE
animateur = utilisateur("anim@a.fr", "autre", lecture=[A], ecriture=[A])
bureau = utilisateur("be@x.fr", "autre", lecture=[A, B], ecriture=[A, B])
sgpe = utilisateur("sgpe@gouv.fr", "SGPE")
lecteur = utilisateur("lect@ddt.fr", "administration", lecture=[A])
intrus = utilisateur("inconnu@x.fr")
valideur = utilisateur("val@a.fr", "autre", lecture=[A], ecriture=[A], validation=[A])

vol_A, vol_B = ligne(PTGE=A, Statut_validation="proposé"), ligne(PTGE=B, Statut_validation="proposé")
ok = 0


def verifie(cond, msg):
    global ok
    assert cond, msg
    ok += 1


# Test 1 – isolation
verifie(autorise(animateur, "R", "Volumes", rec=vol_A), "animateur lit son PTGE")
verifie(not autorise(animateur, "R", "Volumes", rec=vol_B), "animateur ne lit pas B")
verifie(not autorise(animateur, "U", "Volumes", rec=vol_B, newRec=vol_B), "animateur ne modifie pas B")
verifie(not autorise(animateur, "U", "Volumes", rec=vol_A, newRec=ligne(PTGE=B)), "animateur ne déplace pas une ligne vers B")
verifie(not autorise(animateur, "C", "Volumes", newRec=ligne(PTGE=B)), "animateur ne crée pas dans B")
verifie(not autorise(animateur, "D", "Volumes", rec=vol_B), "animateur ne supprime pas dans B")
# Bureau d'études sur deux PTGE
verifie(autorise(bureau, "U", "Volumes", rec=vol_B, newRec=vol_B) and autorise(bureau, "R", "Volumes", rec=vol_A), "BE sur A et B")
verifie(not autorise(bureau, "R", "Volumes", rec=ligne(PTGE=3)), "BE pas sur un 3e PTGE")
# Test 2 – SGPE
verifie(all(autorise(sgpe, b, "Volumes", rec=vol_B, newRec=vol_B) for b in "CRUD"), "SGPE administre tout")
verifie(autorise(sgpe, "U", "Leviers", rec=ligne()), "SGPE modifie les référentiels nationaux")
# Lecteur
verifie(autorise(lecteur, "R", "Volumes", rec=vol_A) and not autorise(lecteur, "U", "Volumes", rec=vol_A, newRec=vol_A), "lecteur")
verifie(not autorise(lecteur, "C", "Volumes", newRec=vol_A), "lecteur ne crée pas")
# Non autorisé
verifie(not any(autorise(intrus, b, "Volumes", rec=vol_A, newRec=vol_A) for b in "CRUD"), "intrus : rien sur les données")
verifie(not autorise(intrus, "R", "PTGE", rec=ligne(id=A)), "intrus : pas même l'annuaire")
verifie(not autorise(intrus, "R", "Leviers"), "intrus : pas les référentiels")
# Référentiels nationaux en lecture seule pour les territoriaux
verifie(autorise(animateur, "R", "Leviers") and not autorise(animateur, "U", "Leviers"), "national en lecture seule")
# Fiche PTGE : code protégé, contact réservé
verifie(autorise(animateur, "U", "PTGE", "Site", rec=ligne(id=A)), "animateur met à jour sa fiche")
verifie(not autorise(animateur, "U", "PTGE", "Code", rec=ligne(id=A)), "code non modifiable")
verifie(not autorise(animateur, "U", "PTGE", "Site", rec=ligne(id=B)), "pas la fiche d'un autre PTGE")
verifie(autorise(animateur, "R", "PTGE", "Nom", rec=ligne(id=B)), "annuaire national lisible")
verifie(not autorise(animateur, "R", "PTGE", "Animateur", rec=ligne(id=B)), "contact d'un autre PTGE masqué")
# Validation et historisation
valide_A = ligne(PTGE=A, Statut_validation="validé")
verifie(not autorise(animateur, "U", "Volumes", rec=valide_A, newRec=valide_A), "valeur validée non modifiable")
verifie(not autorise(animateur, "U", "Volumes", "Statut_validation", rec=vol_A, newRec=valide_A), "animateur ne valide pas")
verifie(autorise(valideur, "U", "Volumes", "Statut_validation", rec=vol_A, newRec=valide_A), "valideur valide")
verifie(autorise(animateur, "C", "Volumes", newRec=ligne(PTGE=A, Statut_validation="proposé")), "nouvelle version proposée")
# Lignes nationales des tables mixtes
verifie(autorise(animateur, "R", "Hypotheses", rec=ligne(PTGE=0)) and not autorise(animateur, "U", "Hypotheses", rec=ligne(PTGE=0), newRec=ligne(PTGE=0)),
        "hypothèse nationale lisible, non modifiable")
# Journal : ajout seulement
verifie(not autorise(sgpe, "U", "Journal", rec=ligne(PTGE=A)) and autorise(animateur, "C", "Journal", newRec=ligne(PTGE=A)), "journal")
# Droits : chacun voit les siens seulement
verifie(not autorise(animateur, "R", "Utilisateurs", rec=ligne(Email="autre@x.fr")), "annuaire des utilisateurs réservé")
verifie(not autorise(animateur, "S", "Volumes"), "structure réservée")

verifie(not autorise(valideur, "U", "Volumes", "Volume_m3", rec=valide_A, newRec=valide_A), "valideur ne modifie pas une valeur validée")
verifie(not autorise(valideur, "D", "Volumes", rec=valide_A), "valideur ne supprime pas une valeur validée")
obsolete_A = ligne(PTGE=A, Statut_validation="obsolète")
verifie(autorise(valideur, "U", "Volumes", "Statut_validation", rec=valide_A, newRec=obsolete_A), "valideur rend obsolète")
verifie(not autorise(animateur, "U", "Volumes", "Statut_validation", rec=valide_A, newRec=obsolete_A), "animateur sans droit : non")
verifie(not autorise(valideur, "U", "Volumes", "Statut_validation", rec=valide_A, newRec=vol_A), "pas de retour à « proposé »")
verifie(not autorise(animateur, "C", "Volumes", newRec=valide_A), "animateur ne crée pas de valeur validée")
# Formulaire publié (répondant anonyme, lien de partage)
repondant = N(Email="", Access=None, Moi=N(id=0, Role_global=None, Actif=None, PTGE_lecture=[], PTGE_ecriture=[], PTGE_validation=[]), ShareRef=3)
a_verifier = ligne(PTGE=B, Statut_validation="à vérifier")
verifie(autorise(repondant, "C", "Volumes", newRec=a_verifier), "formulaire : création d'une ligne à vérifier")
verifie(not autorise(repondant, "C", "Volumes", newRec=ligne(PTGE=B, Statut_validation="validé")), "formulaire : jamais de ligne validée")
verifie(not any(autorise(repondant, b, "Volumes", rec=a_verifier, newRec=a_verifier) for b in "RUD"), "formulaire : ni lecture ni modification")
verifie(not autorise(repondant, "C", "Hypotheses", newRec=ligne(PTGE=B)), "formulaire : seulement les tables à formulaire")
verifie(autorise(repondant, "R", "PTGE", "Nom", rec=ligne(id=A)) and not autorise(repondant, "R", "PTGE", "Animateur", rec=ligne(id=A)), "formulaire : liste des PTGE sans contacts")
verifie(autorise(valideur, "C", "Volumes", newRec=valide_A), "valideur crée une valeur validée")
# Grist n'applique sur une colonne que R et U : aucune règle de colonne ne doit porter C, D ou S
for (tb, col), liste in R.items():
    if col != "*":
        for _, p, _ in liste:
            verifie(p in ("all", "none") or not any(b in p for b in "CDS"), f"{tb}.{col} : {p} invalide sur une colonne")

print(f"{ok} contrôles d'accès réussis")
