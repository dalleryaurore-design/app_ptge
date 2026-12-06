# -*- coding: utf-8 -*-
"""
Code personnel de connexion à TERRITEAU (administration SGPE)
============================================================
    python -m referentiel_grist.codes --email prenom.nom@exemple.fr

Crée un nouveau code pour un utilisateur déjà présent dans la table ``Utilisateurs`` et l'affiche **une seule fois** :
seule son empreinte (PBKDF2, salée) est enregistrée dans Grist. Le code se transmet à la personne par un canal
distinct de l'e-mail d'invitation (téléphone, messagerie de l'administration). Relancer la commande révoque l'ancien code.
La clé du compte technique est lue dans l'environnement (GRIST_API_KEY, GRIST_REF_DOC_ID, GRIST_SERVEUR).
"""
from __future__ import annotations

import argparse
import sys

from .client import Grist
from .connecteur import empreinte, nouveau_code, utilisateur


def main(argv=None, client=None) -> int:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--email", required=True)
    a.add_argument("--revoquer", action="store_true", help="efface le code sans en créer de nouveau")
    o = a.parse_args(argv)
    g = client or Grist()
    u = utilisateur(g, o.email)
    if not u:
        print(f"{o.email} n'est pas dans la table Utilisateurs : l'y ajouter d'abord (avec ses droits dans Droits_PTGE).")
        return 1
    if o.revoquer:
        g.modifier("Utilisateurs", [{"id": u["id"], "Empreinte_code": ""}])
        print("Code révoqué.")
        return 0
    code = nouveau_code()
    g.modifier("Utilisateurs", [{"id": u["id"], "Empreinte_code": empreinte(code)}])
    print(f"Code personnel de {o.email} (affiché une seule fois, non enregistré) :\n\n    {code}\n")
    if not u.get("Actif"):
        print("Attention : le compte est inactif (colonne Actif) ; la connexion sera refusée tant qu'il ne sera pas activé.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
