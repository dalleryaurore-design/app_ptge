# Référentiel Grist TERRITEAU – guide d'administration (SGPE)

Document central : **TERRITEAU – PTGE**. Structure, règles d'accès et imports sont produits par des scripts
(`referentiel_grist/`) : le document se reconstruit à l'identique sur une autre instance.

| Fichier | Rôle |
|---|---|
| `schema.py` | Source unique de la structure : 47 tables, types, choix, références, formules, descriptions |
| `construire.py` | Crée ou met à jour le document (idempotent, ne supprime jamais rien) |
| `acces.py` | Règles d'accès par ligne (isolation par PTGE) |
| `catalogues.py`, `sync.py` | Catalogues nationaux tirés du moteur ; chargement d'un jeu TERRITEAU ; données de test |
| `client.py` | Client REST côté serveur (clé lue dans l'environnement, reprise automatique sur erreur 429/5xx) |
| `documenter.py` | Régénère `docs/grist_dictionnaire.md` |

## 1. Créer ou mettre à jour le document

**Opérations réservées au propriétaire du document**, car il faut sa clé API :

1. Dans Grist, créer le document « TERRITEAU – PTGE ».
   - Sur grist.numerique.gouv.fr pour la cible.
   - Le document de démonstration existe déjà sur docs.getgrist.com. Son identifiant (Paramètres du document > ID du document) ne s'écrit pas dans le dépôt.
2. Récupérer la clé : Profil > API > Créer.
3. Lancer, **dans son propre terminal** (la clé n'est écrite dans aucun fichier) :

```powershell
$env:GRIST_SERVEUR = "https://docs.getgrist.com"        # ou https://grist.numerique.gouv.fr
$env:GRIST_REF_DOC_ID = Read-Host "ID du document Grist"   # Paramètres du document > ID du document
$s = Read-Host "Clé API Grist" -AsSecureString                # saisie masquée, rien n'est enregistré
$env:GRIST_API_KEY = [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($s))
python -m referentiel_grist.construire --tout --recensement ..\ptge
```

`--tout` enchaîne les étapes suivantes :
- la structure (47 tables, en deux passes : tables, puis références et formules) ;
- les catalogues nationaux : Sources, Indicateurs, Hypotheses_ref, Leviers ;
- le recensement : 137 PTGE et 361 livrables, lus dans `ptge/_recensement` ;
- le chargement de Garonne Amont depuis l'application ;
- les comptes et données fictifs de test ;
- les règles d'accès, en dernier.

Chaque étape existe aussi seule (`--structure`, `--catalogues`, `--recensement`, `--demo`, `--acces`). Pour voir ce qui serait fait sans rien écrire : `--plan`.

Après le premier passage, supprimer la table vide `Table1` créée par Grist.

**Contacts des animateurs.** La colonne `Animateur` n'est pas remplie par le script : le dépôt public ne contient aucune donnée personnelle. Pour l'importer, utiliser l'import CSV de Grist à partir de `ptge/_recensement/gesteau_export_ptge_20260306.csv`, qui reste dans tes fichiers. Une règle de colonne la masque à toute personne qui n'est pas rattachée au PTGE.

## 2. Gérer les utilisateurs

1. Partager le document avec la personne en tant qu'**éditeur** : ce sont les règles qui restreignent ses droits ensuite.
2. Ajouter une ligne dans `Utilisateurs` :
   - `Email` identique à celui de son compte Grist ;
   - `Role_global` = `autre` ou `administration` (`SGPE` donne tous les droits) ;
   - `Actif` coché.
3. Ajouter une ligne `Droits_PTGE` **par PTGE** : rôle et cases lire, modifier, valider. Un bureau d'études sur deux PTGE a donc deux lignes.
4. Pour retirer un accès, mettre `Statut` = `révoqué`. On ne supprime pas la ligne, pour garder l'historique.

Le compte technique de l'application porte `Role_global` = `Technique`. Sa clé n'existe que dans les variables d'environnement de Render.

## 3. Ce que garantissent les règles d'accès

| Profil | Données de son PTGE | Autres PTGE | Référentiels nationaux | Annuaire des PTGE |
|---|---|---|---|---|
| SGPE / propriétaire / compte technique | tout | tout | tout | tout |
| Animateur | lire, créer, modifier, supprimer | rien | lecture | lecture ; sa fiche modifiable sauf le `Code` |
| Bureau d'études | selon ses lignes `Droits_PTGE` | rien | lecture | lecture |
| Lecteur | lecture | rien | lecture | lecture |
| Non autorisé ou inactif | rien | rien | rien | rien |

Règles complémentaires :
- **Valeur validée.** Elle n'est ni modifiée ni supprimée, même par un valideur : on crée une nouvelle version. Seul son statut peut passer à « obsolète » ou « contesté », par un valideur du PTGE. Le SGPE garde la main pour corriger une erreur.
- **Statut « validé ».** Seuls les détenteurs du droit `Peut_valider` peuvent le poser.
- **Changement de PTGE.** Une ligne ne peut pas être déplacée vers un PTGE où l'on n'écrit pas.
- **Journal.** On peut seulement y ajouter des lignes.
- **Structure du document.** Seul le propriétaire peut la modifier.

Les règles s'appliquent aussi à l'API, aux exports et aux formulaires. Elles sont vérifiées par le simulateur `tests/test_acces_grist.py` (29 contrôles).

**À faire dans Grist après application.** Le simulateur reproduit la logique de Grist, mais pas Grist lui-même. Ouvrir Paramètres > Règles d'accès > **Voir en tant que** avec les comptes de test `@example.org`. Pour chacun, vérifier :

1. Isolation : `animation.garonne@example.org` ne voit aucune ligne d'Adour amont ni de Chéran dans `Volumes` et `Sous_bassins`.
2. Bureau d'études : `bureau.etudes@example.org` voit Adour amont et Chéran, mais pas Garonne Amont.
3. Lecteur : `lecteur.ddt@example.org` voit Garonne Amont et ne peut rien modifier.
4. Non autorisé : `intrus@example.org` ne voit rien, pas même la table PTGE.
5. Validation : en tant que `animation.garonne@example.org` (qui a le droit de valider), essayer de modifier le volume d'une ligne `validé`. Le refus doit afficher le mémo « créez une nouvelle version ». Passer son statut à « obsolète » doit en revanche fonctionner.

Noter le résultat de chaque point dans `docs/grist_rapport_tests.md`.

## 4. Points à vérifier sur grist.numerique.gouv.fr avant la bascule

Je n'ai pas pu les vérifier : je n'ai pas accès à l'instance.
- Les comptes non agents de l'État peuvent-ils être invités ? Les bureaux d'études et les chambres d'agriculture en ont besoin.
- Les clés API sont-elles autorisées, ou faut-il un compte de service ?
- Quotas de lignes et de pièces jointes par document. Le recensement représente environ 500 lignes ; les séries hydrologiques et le RICA détaillé iront dans PostgreSQL si le quota est bas.
- Les formulaires sont-ils autorisés, et sont-ils publics ?

Si l'isolation par ligne n'était pas suffisante, prévoir l'option « un document par PTGE » :
- la colonne `PTGE.Document_Grist_ID` est déjà prévue ;
- `construire.py` s'applique tel quel à chaque document ;
- `sync.py` reçoit l'identifiant du document.

## 5. Mettre la structure à jour

1. Modifier `schema.py`.
2. Lancer `construire.py --structure`, puis `--acces`.
3. Lancer `python -m referentiel_grist.documenter`.

Le script ne convertit jamais en silence le type d'une colonne existante, et il ne supprime aucune colonne retirée du schéma : il les signale toutes les deux.

## 6. Importer un programme d'actions lu dans un livrable

Le circuit a été décidé le 7 décembre 2026 :
1. On lit le livrable du PTGE (fiches-actions, annexe des coûts, tableau des effets).
2. On écrit ce qu'on y lit dans un fichier `donnees/programmes/<code PTGE>_<programme>.json`, avec la page et les écarts relevés.
3. On l'importe dans Grist au statut « à vérifier ».
4. Une personne habilitée contrôle chaque ligne.
5. TERRITEAU lit le programme dans Grist.

Le fichier de Garonne Amont, `PTGE05009_ptga_2020.json`, sert de modèle.

```powershell
# 1. contrôle du fichier et totaux, sans clé et sans écriture : comparer les totaux avec ceux du livrable
python -m referentiel_grist.programme --fichier donnees/programmes/PTGE05009_ptga_2020.json --plan
# 2. structure (schéma 1.1.0 : tables Programme_actions, Financements, Grilles_aides, Bilans_hydrologiques), puis règles d'accès
python -m referentiel_grist.construire --structure --acces
# 3. import
python -m referentiel_grist.programme --fichier donnees/programmes/PTGE05009_ptga_2020.json
```

Ce que fait l'import :
- **Tables remplies :**
  - `Programme_actions` : une ligne par fiche-action ;
  - `Financements` : une ligne par financeur. Il s'agit des taux maximum potentiels, pas des aides acquises ;
  - `Bilans_hydrologiques` : les déficits au point nodal ;
  - `Points_nodaux` : le point de référence du PTGE ;
  - `Livrables` : le livrable est créé s'il n'existe pas.
- **Idempotence :** relancer l'import ne crée pas de doublon. Une ligne déjà « validée » n'est jamais modifiée, elle est seulement signalée.
- **Pages Grist :** dans l'interface, ajouter une page « Programme d'actions » (table `Programme_actions`, avec `Financements` liée en dessous) et une page « Bilans hydrologiques ».
