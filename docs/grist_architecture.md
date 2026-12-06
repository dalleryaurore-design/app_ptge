# Grist pour TERRITEAU : une base pour tous les PTGE

Objectif : un Grist où chaque PTGE a sa vue, que TERRITEAU lit pour préremplir les données du PTGE, et où l'application écrit ce que
l'animateur et le bureau d'études saisissent (données, scénarios négociés en séance, avancement). Le SGPE garde une vue d'ensemble
et ajoute les données régionales (RICA, références de coûts).

## 1. Organisation recommandée : un document central, des droits par PTGE

* Un seul document **« TERRITEAU – PTGE »**. Chaque table « par PTGE » a une colonne de référence `PTGE`.
* **Règles d'accès Grist** : une table `Acces` (e-mail, PTGE, rôle) sert de table d'attributs utilisateur. Règle sur toutes les tables par PTGE :
  lecture et écriture si `rec.PTGE == user.Acces.PTGE` ; lecture seule pour les référentiels nationaux ; tout pour le rôle `SGPE`.
* Une **page Grist par usage** (pas par PTGE) : chaque animateur ne voit que les lignes de son PTGE, le SGPE voit tout et compare.
* L'application se connecte avec une clé d'API de service et filtre sur le PTGE choisi dans le sélecteur ; l'identifiant du PTGE
  est le même partout (`PTGE.Code`, celui de `donnees/ptge/catalogue.json`).

## 2. Tables

### Référentiel des PTGE (renseigné par le recensement national)

| Table | Colonnes principales | Rempli par |
|---|---|---|
| `PTGE` | Code, Nom, Bassin (agence), Régions, Départements, Structure porteuse, Animateur (contact), Préfet référent, Étape (1-4), Date de lancement, Date de validation, Composante agricole (oui/non), Surface km², Lien Gest'eau, Calculable dans TERRITEAU | SGPE (recensement) |
| `Livrables` | PTGE, Étape, Type (état des lieux, diagnostic, analyse éco., programme d'actions, CR de comité, arrêté…), Titre, Date, Auteur, URL, Pièce jointe, Statut | SGPE puis animateur |
| `Etapes` | PTGE, N°, Statut (à venir / en cours / validé), Date de validation, Instance | application (tableau de bord) |
| `Chantiers` | PTGE, Étape, Libellé, Statut, Responsable, Échéance | application, animateur |
| `Acces` | E-mail, PTGE, Rôle (animateur, bureau d'études, lecteur, SGPE) | SGPE |

### Territoire (un jeu de lignes par PTGE)

| Table | Colonnes principales |
|---|---|
| `Sous_bassins` | PTGE, Code, Nom, Unités hydrographiques (codes BD Carthage/Topage), Surface |
| `Communes` | PTGE, Code INSEE, Nom, Département, Part dans le périmètre, Sous-bassin |
| `Masses_eau` | PTGE, Code européen, Nom, Type (cours d'eau, souterraine), État quantitatif, Sous-bassin |
| `OUGC` + `PTGE_OUGC` | Code, Nom, Structure, Arrêté AUP ; liaison plusieurs-à-plusieurs avec les PTGE |
| `Volumes` | PTGE, OUGC ou sous-bassin, Année, Nature (prélevable, autorisé, prélevé), Usage (irrigation, AEP, industrie), Période (étiage, hors étiage), Mm³, Source — **formulaire Grist** pour que chaque PTGE saisisse ses volumes prélevables |
| `Points_nodaux` | PTGE, Station, DOE, DCR, Jours sous DOE, Déficit quinquennal, Source |

### Économie agricole

| Table | Colonnes principales |
|---|---|
| `RICA` | Région, Année, OTEX, Variable, Valeur, Unité — import direct des tableaux Excel du RICA (une ligne par variable) |
| `Cultures_ref` | Région, Culture, Rendement sec, Rendement irrigué, Prix, Charges opérationnelles, Besoin en eau, Source, Année |
| `Types_exploitation` | PTGE, Code, Nom, Nombre, SAU, UTA, Sous-bassins, Statut de validation, Date |
| `Assolements` | Type, Culture, Surface, Part irriguée |
| `Filieres` | PTGE, Code, Libellé, Unité, VA par unité, Emplois par 1000 unités, Seuil de viabilité, Source |

### Analyse (lue et écrite par TERRITEAU)

| Table | Colonnes principales |
|---|---|
| `Hypotheses` | PTGE (vide = valeur nationale par défaut), Clé, Valeur, Unité, Statut de la donnée, Source, Statut de validation, Instance, Date |
| `Leviers` | Code, Famille, Libellé, Textes (eau, agronomie, économie), Financeurs — catalogue national |
| `Leviers_valeurs` | PTGE, Levier, Bloc (coût, effet, paramètre), Clé, Valeur, Statut, Source — **formulaire** de saisie d'une donnée économique |
| `Scenarios` | PTGE, Code, Nom, Origine (ANALYSE, séance AGORA), Statut, Ajustement du volume prélevable, Séance |
| `Scenario_leviers` | Scénario, Levier, Adoption, Aide, Déploiement, autres paramètres |
| `Resultats` | PTGE, Scénario, Indicateur, Horizon, Année type, Valeur, Date du calcul — écrit par l'application après chaque calcul, pour les tableaux de bord Grist |
| `Indicateurs` | Code, Libellé, Unité, Sens (plus = mieux / moins = mieux) |

### Concertation (AGORA)

`Seances` (PTGE, date, type d'atelier, scénarios, notes, compte rendu validé), `Enjeux`, `Contestations`, `Propositions`
(titre, porteur, échéance, statut proposition/engagement) et `Journal` (qui a modifié quoi).

## 3. Passage de l'existant à cette structure

Aujourd'hui l'application écrit **un registre JSON par PTGE** dans la table `Registres` (et un `Journal`). C'est simple et déjà opérationnel.
Proposition en trois temps, sans rien casser :

1. **Garder le registre JSON** et ajouter les tables `PTGE`, `Livrables`, `Acces` (recensement national, droits).
2. **Écrire en clair** les tables les plus utiles hors application : `Volumes`, `Leviers_valeurs`, `Hypotheses`, `Etapes`, `Resultats`,
   en lecture et écriture par TERRITEAU (le registre JSON reste la copie de secours).
3. **Préremplir** un nouveau PTGE à partir de Grist : l'application construit son jeu de données (périmètre, communes, sous-bassins, types, volumes)
   depuis les tables, au lieu d'un fichier `donnees/territoire_<id>.json`.

## 4. Alternatives

| Option | Avantages | Limites |
|---|---|---|
| **A. Un document central avec droits par PTGE** (recommandé) | Comparaisons nationales immédiates ; une seule structure à maintenir ; formulaires communs | Règles d'accès à soigner ; taille du document (raisonnable : quelques dizaines de milliers de lignes) |
| **B. Un document par PTGE créé depuis un modèle + un document central de catalogue** | Isolement total, chaque PTGE maître de son document ; droits simples | Consolidation nationale par l'API (script de synchronisation) ; évolutions de structure à répercuter dans chaque document |
| **C. Base PostgreSQL (ou Supabase) + formulaires dans l'application** | Robuste, volumétrie illimitée, historique fin | Développement plus lourd ; moins accessible aux animateurs que le tableur |
| **D. Grist en saisie + entrepôt (Parquet/PostgreSQL) en lecture pour les tableaux de bord** | Grist reste simple, les calculs lourds sont ailleurs | Deux outils à maintenir |
| **E. NocoDB ou Baserow** | Tableurs-bases libres comparables | Pas d'offre de l'État ; à héberger |

Hébergement : pour des données d'agents publics, préférer l'instance **Grist de l'État** (`grist.numerique.gouv.fr`, Suite numérique) plutôt que
`docs.getgrist.com` ; l'application n'a qu'à changer la variable `GRIST_SERVEUR`.
