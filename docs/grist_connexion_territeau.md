# Connexion entre le référentiel Grist et TERRITEAU (phase 3)

Depuis la fiche d'un PTGE dans Grist, le lien **URL TERRITEAU** (`https://app-ptge.onrender.com/ptge/<code>`) ouvre ce PTGE dans l'application. Les données sont préremplies depuis Grist, et les modifications faites dans TERRITEAU y sont renvoyées avec leur historique.

## Principes de sécurité

- **Clé Grist.** L'application lit et écrit Grist **uniquement côté serveur**, avec la clé du compte technique (`GRIST_API_KEY`). Le navigateur ne reçoit jamais la clé.
- **Droits.** Le code du PTGE dans l'adresse n'est **pas une autorisation**. Le serveur identifie la personne, puis relit ses droits dans `Utilisateurs` et `Droits_PTGE`. Ce sont les mêmes droits que ceux des règles d'accès de Grist.
- **Identification.** La personne saisit son e-mail et un **code personnel** remis par le SGPE. Grist ne conserve que l'**empreinte** du code (PBKDF2 salé, colonne `Utilisateurs.Empreinte_code`), lisible du seul SGPE.
  - Après 5 essais erronés, la connexion est bloquée 15 minutes.
  - Le cahier des charges prévoit OAuth ou ProConnect quand l'instance le permettra. Seul le module d'identification changera alors (`connecteur.identifier`).
- **Lecture seule.** Une personne qui a seulement le droit de lecture consulte et fait des calculs sans les enregistrer : tout enregistrement est refusé (erreur 403).

## Ce qui est prérempli (test 4)

| Donnée de TERRITEAU | Source dans Grist | Règle |
|---|---|---|
| Nom, structure porteuse, étape, surface | `PTGE` | Grist fait foi. |
| Volume prélevable (irrigation, étiage) | `Volumes` | Version en vigueur (ni obsolète ni rejetée), année la plus récente, somme des sous-bassins. Conversion de m³ en Mm³. |
| Typologie | `Types_exploitation` | Paramètres complets du moteur (`Parametres_TERRITEAU`). Le nombre d'exploitations, l'efficience et le nom saisis dans Grist priment. |
| Hypothèses | `Hypotheses`, puis `Hypotheses_ref` | 1. Valeur locale du PTGE. 2. Sinon, valeur nationale du catalogue. 3. Sinon, valeur du jeu de données. La provenance s'affiche sous chaque valeur. |
| Coûts, effets et paramètres des leviers | `Leviers_valeurs` | Valeur locale en vigueur. |
| Scénarios | `Scenarios.Definition_complete` | La référence S0 n'est remplacée que par une version validée. |

### Données manquantes (test 10)

Un PTGE sans jeu de données TERRITEAU s'ouvre quand même. La typologie, les cultures et les filières viennent alors du territoire **fictif** de démonstration. Ce choix est signalé :
- par un bandeau sur chaque page ;
- par la liste des références par défaut dans « Données et territoire ».

Une valeur par défaut ne remplace jamais en silence une donnée locale.

## Ce qui est renvoyé dans Grist (test 5)

Deux saisies sont renvoyées dans Grist :
- les **hypothèses** (page « Scénario de référence »), vers la table `Hypotheses` ;
- les **données des leviers** (page « Leviers »), vers la table `Leviers_valeurs`.

| Situation dans Grist | Ce que fait l'application |
|---|---|
| Aucune valeur locale | Elle crée une ligne en version 1, au statut « proposé ». |
| Valeur proposée ou en cours | Elle modifie cette ligne. |
| Valeur **validée** | Elle ne la modifie **jamais**. Elle crée une nouvelle version (`Version` + 1, `Remplace` = ligne validée), au statut « proposé ». L'ancienne version reste intacte jusqu'à ce qu'une personne habilitée la passe à « obsolète ». |

Chaque écriture ajoute :
- une ligne au `Journal` : table, clé, valeur avant, valeur après, auteur, date, source, statut avant, statut après, origine « ANALYSE » ;
- une ligne aux `Synchronisations`.

L'application ne crée jamais de valeur « validée » : la validation se fait dans Grist par une personne habilitée.

## Conflits (test 9)

À l'affichage, chaque valeur porte un **jeton** : l'empreinte de la ligne de Grist telle qu'elle a été lue. Avant d'écrire, le serveur relit la ligne. Si elle a changé entre-temps (autre utilisateur, saisie dans Grist ou formulaire) :
- l'écriture est **refusée** ;
- la personne voit la valeur actuelle et son auteur ;
- le conflit est tracé dans `Synchronisations` avec le statut « conflit ».

Aucune saisie n'est donc perdue sans que la personne en soit avertie. Une création simultanée de la même valeur est traitée de la même façon.

## Mise en service (administration SGPE)

1. **Appliquer le schéma et les règles** (nouvelle colonne `Empreinte_code`, 375 règles). Dans PowerShell, depuis `app_ptge`, avec la clé chargée :
   ```powershell
   python -m referentiel_grist.construire --structure --acces
   ```
2. **Remettre un code à chaque personne** (affiché une seule fois, à transmettre par un autre canal que l'e-mail) :
   ```powershell
   python -m referentiel_grist.codes --email prenom.nom@organisme.fr
   ```
   Relancer la commande remplace l'ancien code. Pour retirer l'accès : `--revoquer`.
3. **Sur Render** (Environment), ajouter `GRIST_REF_DOC_ID`, l'identifiant du référentiel. `GRIST_API_KEY` doit être la clé d'un compte **propriétaire** du référentiel, ou d'un compte inscrit dans `Utilisateurs` avec le rôle « Technique ».
   - **Démonstration.** La clé du compte propriétaire suffit.
   - **Production.** Créer un compte de service dédié.

## Limites connues

- Ne sont renvoyés dans Grist que les hypothèses et les leviers. Les volumes, la typologie et les filières se modifient dans Grist ou par les formulaires. Les scénarios, les séances et les propositions relèvent de la phase 4.
- Le cache du serveur est relu à chaque ouverture et après chaque écriture de l'application. Une modification faite dans Grist pendant qu'une page est ouverte apparaît avec le lien « actualiser depuis Grist ». Si on tente de l'écraser, elle est détectée comme un conflit.
- Les tests portent sur un faux serveur Grist en mémoire (`tests/test_connecteur_grist.py`, 51 contrôles). L'essai réel sur le document de démonstration reste à faire.
