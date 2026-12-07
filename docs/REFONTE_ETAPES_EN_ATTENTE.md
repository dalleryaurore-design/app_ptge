# Refonte TERRITEAU : étapes en attente

*Créé le 7 décembre 2026. Ces étapes sont suspendues pendant la restructuration de l'onglet Analyse selon le guide INRAE (voir AMELIORATIONS.md).*

## Fait : étape 1, navigation et accueil (07/12/2026, en attente de validation)

Navigation en trois espaces : Accueil, Analyse et Animation. L'accueil présente « le territoire en quatre repères », une carte IGN, la frise des statuts Gest'eau et l'encadré « sans nouveau programme ». Le mode expert et le niveau d'analyse sont retirés. Un onglet « Hydrologie et volumes » est ajouté.

## Étape 2 : statuts de calculabilité et ouverture des 139 PTGE

- Trois statuts :
  - **Calculable** : les données minimales sont présentes.
  - **Calculable avec réserves** : simulation exploratoire, en signalant les hypothèses par défaut utilisées.
  - **Diagnostic uniquement** : les simulations sont désactivées et les écrans affichent « simulation à compléter ».
- Le statut est calculé automatiquement. La SGPE peut le modifier dans Grist (colonne à créer). **La règle exacte est à soumettre à l'utilisatrice avant d'être codée.**
- Tous les PTGE s'ouvrent, même sans données : fiche du territoire, données disponibles, liste des manques, références nationales et régionales proposées.
- On n'utilise plus le territoire fictif pour un PTGE réel.

## Étape 3 : Gest'eau et ressources dans Grist

- Nouvelle table `PTGE_GESTEAU_IMPORT`. Chaque extraction est datée et porte un statut de rapprochement avec la table PTGE (noms, périmètres, doublons). La SGPE valide, puis la fiche PTGE est mise à jour. L'identifiant Gest'eau sert d'identifiant externe.
- Colonnes à ajouter à la table PTGE : `Statut_perimetre`, `URL_perimetre`, `Date_derniere_maj`. Les colonnes Code, Lien_fiche, Etat et Source_recensement existent déjà.
- Périmètres Gest'eau (shapefile du 07/12, conservé hors dépôt) convertis en GeoJSON. Ils sont affichés comme « descriptifs, sans valeur réglementaire » et un périmètre local validé peut les remplacer.
- Nouvelle table `RESSOURCES_CENTRE_PTGE` et une page Grist « Ressources et retours d'expérience ». Champs : titre, auteur, date, type, PTGE, sujet, méthode, indicateurs, lien, utilité pour TERRITEAU, statut d'analyse.
  - Priorité 1 : guide national PTGE 2023 ; guide INRAE-Cirad ; mission CGEDD/CGAAER sur 15 PTGE (2022) ; Lisode 2024.
  - Priorité 2 : cahier pratique de l'AEAG (2024) ; livre blanc sur le projet agricole (2022) ; note PGRE RMC (2019) ; anticipation du changement climatique (2020).
  - Priorité 3 : HMUC Loire-Bretagne (2024) ; OiEau 2022 ; diagnostic sociologique AFB/OiEau (2019) ; ACTeon 2013.
  - Cas à documenter : Garon'Amont, Doux, Adour-amont, Pays de Gex-Léman.
- **Grist : aucune table n'est supprimée.**
  - Les tables techniques ou futures sont masquées des vues courantes.
  - On garde les colonnes de source, statut de la donnée, statut de validation, année et unité.

## Étape 4 : compléments méthodologiques (grille de l'onglet Méthode)

- Majoration ERC des investissements, avec un pourcentage paramétrable et un test de sensibilité (guide INRAE, p. 69-70).
- Coût par m³ de déficit évité ; coût d'un niveau de sécurisation (1 année sur 5 contre 1 année sur 10).
- Liste des actions évaluées, y compris celles écartées, avec leur motif (guide INRAE, p. 80).

## Backlog tiré du forum et des lettres Gest'eau

- Qui paie, et quel effet sur le prix de l'eau et sur les factures ?
- Détecter les scénarios trop proches.
- Fourchettes de résultats et version simplifiée pour le public.
- Solutions fondées sur la nature dans la bibliothèque de leviers.
- Eau d'abreuvement de l'élevage.
- Télérelève des compteurs et rapprochement avec le RPG.
- Comparaison participative des règles de partage.

## Lots 4 à 8 (décidés le 07/12/2026)

- Lot 4 : coût d'opportunité hydroélectrique au prix de pointe (CRE).
- Lot 5 : grilles d'aides de l'AEAG, plafond de 80 %, récupération des coûts.
- Lot 6 : autres usages et eau potable.
- Lot 7 : recalage MSA et RICA.
- Lot 8 : apports de la revue des études (L.211-1, AHP, prix plafond, élevage, cultures sous contrat).

## Points ouverts

- Libellé de la trajectoire climatique « central ».
- Code Hydro de Marquefave.
- Programmes du Chéran et de l'Isle.
- Variables Render `GRIST_REF_DOC_ID` et `GRIST_FORMULAIRES`.
- Phases 4 à 6 du référentiel Grist.
