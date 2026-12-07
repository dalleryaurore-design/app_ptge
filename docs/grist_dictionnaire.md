# Dictionnaire du référentiel Grist « TERRITEAU – PTGE »

*Généré depuis `referentiel_grist/schema.py` (schéma 1.1.0). Ne pas modifier à la main : modifier le schéma puis relancer `python -m referentiel_grist.documenter`.*

Conventions : chaque table territoriale porte une colonne **PTGE** (référence directe), filtrée par les règles d'accès. Les tables **nationales** n'en ont pas et sont en lecture seule hors SGPE. **Statut de la donnée** (d'où vient-elle) et **statut de validation** (qu'en a décidé l'instance) sont distincts. Une valeur validée ne se modifie pas : on ajoute une nouvelle ligne (colonne *Remplace*, *Version* + 1). Volumes en m³ (unité canonique).

## A. Recensement et suivi

### PTGE

Registre national des PTGE (une ligne par démarche).

- Portée : nationale · clé métier : `Code`
- Règles d'accès : 5 règles de table, règles propres à `Code`, règles propres à `Animateur`

| Champ | Type | Obligatoire | Description |
|---|---|---|---|
| `Code` | Texte | oui | Code national stable (code Gest'eau, ex. PTGE05009). Unique, non modifiable hors SGPE. |
| `Nom` | Texte | oui | Nom du PTGE. |
| `Bassin` | Choix |  | Bassin hydrographique. Choix : Adour-Garonne, Loire-Bretagne, Rhin-Meuse, Rhône-Méditerranée, Corse, Seine-Normandie, Artois-Picardie, Outre-mer. |
| `Regions` | Choix multiple |  | Régions concernées. Choix : Auvergne-Rhône-Alpes, Bourgogne-Franche-Comté, Bretagne, Centre-Val de Loire, Corse, Grand Est, Hauts-de-France, Île-de-France, Normandie, Nouvelle-Aquitaine, Occitanie, Pays de la Loire, Provence-Alpes-Côte d'Azur, Guadeloupe, Martinique, Guyane, La Réunion, Mayotte. |
| `Departements` | Choix multiple |  | Départements concernés (numéros). |
| `Departement_pilote` | Texte |  | Département pilote (Gest'eau). |
| `Structure_porteuse` | Texte |  | Structure(s) porteuse(s). |
| `Animateur` | Texte |  | Animateur ou animatrice (contact public). Visible des seuls utilisateurs habilités. |
| `Prefet_referent` | Texte |  | Préfet référent. |
| `SAGE` | Texte |  | SAGE sur le territoire. |
| `Etape` | Choix |  | Étape TERRITEAU : 1 périmètre/état des lieux, 2 diagnostic/référence, 3 scénarios/programme, 4 mise en œuvre. Choix : 1, 2, 3, 4. |
| `Etat` | Choix |  | État d'avancement (nomenclature Gest'eau). Choix : non démarré, émergence, état des lieux et diagnostic, élaboration, validé, mise en œuvre, révision, achevé, abandonné. |
| `Date_emergence` | Texte |  | Année ou date d'émergence (texte : formats hétérogènes à la source). |
| `Date_lancement` | Date |  | Date de lancement. |
| `Date_adoption` | Texte |  | Adoption par le comité de pilotage ou la CLE (texte source). |
| `Date_validation` | Date |  | Approbation par le préfet coordonnateur de bassin. |
| `Revision` | Texte |  | Révision : décision, adoption, approbation. |
| `Composante_agricole` | Booléen |  | Le PTGE comporte un volet agricole (irrigation). |
| `Surface_km2` | Numérique |  | Surface du périmètre (km²). |
| `Nb_communes` | Entier |  | Nombre de communes du périmètre. |
| `Lien_fiche` | Texte |  | URL de la fiche (Gest'eau ou agence de l'eau). |
| `Site` | Texte |  | Site internet du PTGE. |
| `Calculable_TERRITEAU` | Booléen |  | Un jeu de données suffisant existe pour lancer les calculs. |
| `Jeu_donnees_TERRITEAU` | Texte |  | Identifiant du jeu de données de l'application (ex. garonne_amont). |
| `Document_Grist_ID` | Texte |  | Document Grist dédié, si l'option « un document par PTGE » est retenue. |
| `URL_TERRITEAU` | Texte (formule) |  | Lien d'ouverture dans l'application. |
| `Date_derniere_synchronisation` | Date et heure |  | Dernière synchronisation avec TERRITEAU. |
| `Statut_synchronisation` | Choix |  | Résultat de la dernière synchronisation. Choix : ok, erreur, jamais. |
| `Nb_livrables` | Entier (formule) |  | Nombre de livrables recensés. |
| `Renseignement_pct` | Numérique (formule) |  | Part des blocs de données renseignés (territoire, volumes, typologie, hypothèses, leviers). |
| `Source_recensement` | Texte |  | Origine de la fiche (ex. export Gest'eau du 6 mars 2026). |

### Livrables

Documents produits par chaque PTGE.

- Portée : territoriale · formulaire : Dépôt d'un livrable
- Règles d'accès : 9 règles de table, règles propres à `Statut_validation`

| Champ | Type | Obligatoire | Description |
|---|---|---|---|
| `PTGE` | Référence → PTGE | oui | PTGE auquel la ligne est rattachée (obligatoire). |
| `Etape` | Choix |  | Étape de la démarche. Choix : 1, 2, 3, 4. |
| `Type` | Choix |  | Type de livrable. Choix : site du PTGE, état des lieux, diagnostic, analyse économique et financière, scénarios, programme d'actions, compte rendu, arrêté ou validation, charte de gouvernance, document du PTGE, autre. |
| `Titre` | Texte | oui | Titre du document. |
| `Date` | Date |  | Date du document. |
| `Auteur_ou_bureau_etudes` | Texte |  | Auteur ou bureau d'études. |
| `URL` | Texte |  | Adresse publique du document. |
| `Fichier` | Pièce jointe |  | Pièce jointe (si compatible avec la politique de stockage ; sinon URL_stockage). |
| `URL_stockage` | Texte |  | Emplacement dans le stockage documentaire (fichiers lourds). |
| `Statut` | Choix |  | Prévu, à trier (repéré automatiquement), déposé, validé. Choix : prévu, à trier, déposé, validé. |
| `Source` | Référence → Sources |  | Source (table Sources). |
| `Source_detail` | Texte |  | Précision sur la source. |
| `Statut_validation` | Choix |  | Statut de validation (« à vérifier » par défaut à la création). Choix : proposé, en cours, validé, contesté, à vérifier, obsolète, rejeté. |
| `Date_maj` | Date et heure |  | Dernière modification. |
| `Commentaire` | Texte |  | Commentaire libre. |

### Etapes

Avancement par étape (alimenté par le tableau de bord AGORA).

- Portée : territoriale
- Règles d'accès : 6 règles de table

| Champ | Type | Obligatoire | Description |
|---|---|---|---|
| `PTGE` | Référence → PTGE | oui | PTGE auquel la ligne est rattachée (obligatoire). |
| `Numero` | Choix |  | Étape 1 à 4. Choix : 1, 2, 3, 4. |
| `Statut` | Choix |  | À venir, en cours, validé. Choix : à venir, en cours, validé. |
| `Date_debut` | Date |  | Début. |
| `Date_fin` | Date |  | Fin ou validation. |
| `Instance` | Texte |  | Instance qui a validé. |
| `Commentaire` | Texte |  | Commentaire. |

### Chantiers

Chantiers à conduire et livrables attendus par étape.

- Portée : territoriale
- Règles d'accès : 6 règles de table

| Champ | Type | Obligatoire | Description |
|---|---|---|---|
| `PTGE` | Référence → PTGE | oui | PTGE auquel la ligne est rattachée (obligatoire). |
| `Etape` | Choix |  | Étape. Choix : 1, 2, 3, 4. |
| `Libelle` | Texte | oui | Chantier. |
| `Responsable` | Texte |  | Responsable. |
| `Echeance` | Date |  | Échéance. |
| `Statut` | Choix |  | À faire, en cours, fait. Choix : à faire, en cours, fait, abandonné. |
| `Commentaire` | Texte |  | Commentaire. |

### Utilisateurs

Personnes habilitées. Table d'attributs des règles d'accès (recherche par e-mail).

- Portée : nationale · clé métier : `Email`
- Règles d'accès : 3 règles de table, règles propres à `Empreinte_code`

| Champ | Type | Obligatoire | Description |
|---|---|---|---|
| `Email` | Texte | oui | E-mail de connexion (identique au compte Grist et à TERRITEAU). |
| `Nom` | Texte |  | Nom. |
| `Organisme` | Texte |  | Organisme. |
| `Role_global` | Choix |  | SGPE (administration nationale), Technique (compte de service de l'application), administration, autre. Choix : SGPE, Technique, administration, autre. |
| `Actif` | Booléen |  | Compte actif. |
| `PTGE_lecture` | Liste de références → PTGE (formule) |  | PTGE consultables (calculé depuis Droits_PTGE). |
| `PTGE_ecriture` | Liste de références → PTGE (formule) |  | PTGE modifiables (calculé depuis Droits_PTGE). |
| `PTGE_validation` | Liste de références → PTGE (formule) |  | PTGE où l'utilisateur peut valider (calculé). |
| `Empreinte_code` | Texte |  | Empreinte (PBKDF2) du code personnel de connexion à TERRITEAU. Jamais le code lui-même ; lisible du seul SGPE. Générée par : python -m referentiel_grist.codes. |

### Droits_PTGE

Droits d'un utilisateur sur un PTGE (plusieurs lignes pour un utilisateur multi-PTGE).

- Portée : territoriale
- Règles d'accès : 3 règles de table

| Champ | Type | Obligatoire | Description |
|---|---|---|---|
| `PTGE` | Référence → PTGE | oui | PTGE auquel la ligne est rattachée (obligatoire). |
| `Utilisateur` | Référence → Utilisateurs | oui | Utilisateur. |
| `Role` | Choix |  | Rôle sur ce PTGE. Choix : animateur, bureau d'études, lecteur, administration. |
| `Peut_lire` | Booléen |  | Lecture. |
| `Peut_modifier` | Booléen |  | Modification. |
| `Peut_valider` | Booléen |  | Validation des données. |
| `Date_debut` | Date |  | Début. |
| `Date_fin` | Date |  | Fin. |
| `Statut` | Choix |  | Actif ou révoqué. Choix : actif, révoqué. |

## B. Territoire et ressource

### Sous_bassins

Sous-bassins de calcul du PTGE.

- Portée : territoriale · clé métier : `Code`
- Règles d'accès : 6 règles de table

| Champ | Type | Obligatoire | Description |
|---|---|---|---|
| `PTGE` | Référence → PTGE | oui | PTGE auquel la ligne est rattachée (obligatoire). |
| `Code` | Texte | oui | Code du sous-bassin (stable dans le PTGE). |
| `Nom` | Texte |  | Nom. |
| `Description` | Texte |  | Description (milieux, usages). |
| `Surface_km2` | Numérique |  | Surface. |
| `Geometrie_URL` | Texte |  | Adresse de la géométrie (GeoJSON, PostGIS). |
| `Commentaire` | Texte |  | Commentaire. |

### Sous_bassin_Unites_hydro

Unités hydrographiques (BD TOPAGE/Carthage) d'un sous-bassin.

- Portée : territoriale
- Règles d'accès : 6 règles de table

| Champ | Type | Obligatoire | Description |
|---|---|---|---|
| `PTGE` | Référence → PTGE | oui | PTGE auquel la ligne est rattachée (obligatoire). |
| `Sous_bassin` | Référence → Sous_bassins |  | Sous-bassin. |
| `Code_unite` | Texte |  | Code de l'unité (zone ou sous-secteur hydrographique). |
| `Nom_unite` | Texte |  | Nom. |
| `Surface_km2` | Numérique |  | Surface. |
| `Referentiel` | Texte |  | BD TOPAGE, BD Carthage 2017, PGC… |

### Communes

Communes du périmètre.

- Portée : territoriale · clé métier : `Code_INSEE`
- Règles d'accès : 6 règles de table

| Champ | Type | Obligatoire | Description |
|---|---|---|---|
| `PTGE` | Référence → PTGE | oui | PTGE auquel la ligne est rattachée (obligatoire). |
| `Code_INSEE` | Texte | oui | Code officiel géographique. |
| `Nom` | Texte |  | Nom. |
| `Departement` | Texte |  | Département. |
| `Part_perimetre` | Numérique |  | Part de la surface communale dans le périmètre (0-1). |
| `Millesime_COG` | Entier |  | Millésime du COG. |
| `Commentaire` | Texte |  | Commentaire. |

### Commune_Sous_bassin

Répartition d'une commune entre sous-bassins.

- Portée : territoriale
- Règles d'accès : 6 règles de table

| Champ | Type | Obligatoire | Description |
|---|---|---|---|
| `PTGE` | Référence → PTGE | oui | PTGE auquel la ligne est rattachée (obligatoire). |
| `Commune` | Référence → Communes |  | Commune. |
| `Sous_bassin` | Référence → Sous_bassins |  | Sous-bassin. |
| `Part` | Numérique |  | Part de la commune dans le sous-bassin (0-1). |

### Masses_eau

Masses d'eau du périmètre.

- Portée : territoriale · clé métier : `Code_UE`
- Règles d'accès : 8 règles de table, règles propres à `Statut_validation`

| Champ | Type | Obligatoire | Description |
|---|---|---|---|
| `PTGE` | Référence → PTGE | oui | PTGE auquel la ligne est rattachée (obligatoire). |
| `Code_UE` | Texte | oui | Code européen. |
| `Nom` | Texte |  | Nom. |
| `Type` | Choix |  | Superficielle ou souterraine. Choix : superficielle, souterraine. |
| `Etat_quantitatif` | Choix |  | État quantitatif. Choix : bon, médiocre, inconnu. |
| `Source` | Référence → Sources |  | Source (table Sources). |
| `Source_detail` | Texte |  | Précision sur la source. |
| `Statut_validation` | Choix |  | Statut de validation (« à vérifier » par défaut à la création). Choix : proposé, en cours, validé, contesté, à vérifier, obsolète, rejeté. |
| `Date_maj` | Date et heure |  | Dernière modification. |
| `Commentaire` | Texte |  | Commentaire libre. |

### Masse_eau_Sous_bassin

Intersections masses d'eau × sous-bassins.

- Portée : territoriale
- Règles d'accès : 6 règles de table

| Champ | Type | Obligatoire | Description |
|---|---|---|---|
| `PTGE` | Référence → PTGE | oui | PTGE auquel la ligne est rattachée (obligatoire). |
| `Masse_eau` | Référence → Masses_eau |  | Masse d'eau. |
| `Sous_bassin` | Référence → Sous_bassins |  | Sous-bassin. |
| `Part` | Numérique |  | Part de la masse d'eau dans le sous-bassin. |

### OUGC

Organismes uniques de gestion collective (référentiel national).

- Portée : nationale · clé métier : `Code`
- Règles d'accès : 3 règles de table

| Champ | Type | Obligatoire | Description |
|---|---|---|---|
| `Code` | Texte | oui | Code (périmètre de gestion collective Sandre). |
| `Nom` | Texte |  | Nom. |
| `Structure` | Texte |  | Structure désignée. |
| `Bassin` | Choix |  | Bassin. Choix : Adour-Garonne, Loire-Bretagne, Rhin-Meuse, Rhône-Méditerranée, Corse, Seine-Normandie, Artois-Picardie, Outre-mer. |
| `Lien_site` | Texte |  | Site. |
| `Statut` | Choix |  | Actif ou dissous. Choix : actif, dissous. |

### AUP

Autorisations uniques pluriannuelles (historisées).

- Portée : nationale
- Règles d'accès : 3 règles de table, règles propres à `Statut_validation`

| Champ | Type | Obligatoire | Description |
|---|---|---|---|
| `OUGC` | Référence → OUGC |  | OUGC. |
| `Numero_arrete` | Texte |  | Numéro de l'arrêté. |
| `Date_signature` | Date |  | Signature. |
| `Date_debut_validite` | Date |  | Début de validité. |
| `Date_fin_validite` | Date |  | Fin de validité. |
| `Document` | Texte |  | Lien vers l'arrêté. |
| `Volume_annuel_m3` | Numérique |  | Volume annuel autorisé (m³). |
| `Volume_etiage_m3` | Numérique |  | Volume d'étiage autorisé (m³). |
| `Trajectoire` | Texte |  | Trajectoire de réduction prévue. |
| `Source` | Référence → Sources |  | Source (table Sources). |
| `Source_detail` | Texte |  | Précision sur la source. |
| `Statut_validation` | Choix |  | Statut de validation (« à vérifier » par défaut à la création). Choix : proposé, en cours, validé, contesté, à vérifier, obsolète, rejeté. |
| `Date_maj` | Date et heure |  | Dernière modification. |
| `Commentaire` | Texte |  | Commentaire libre. |

### PTGE_OUGC

OUGC concernés par chaque PTGE.

- Portée : territoriale
- Règles d'accès : 6 règles de table

| Champ | Type | Obligatoire | Description |
|---|---|---|---|
| `PTGE` | Référence → PTGE | oui | PTGE auquel la ligne est rattachée (obligatoire). |
| `OUGC` | Référence → OUGC |  | OUGC. |
| `Date_debut` | Date |  | Début. |
| `Date_fin` | Date |  | Fin. |
| `Commentaire` | Texte |  | Commentaire. |

### Volumes

Volumes d'eau (unité canonique m³). Ne jamais confondre prélevable, autorisé, alloué, prélevé, consommé.

- Portée : territoriale · formulaire : Volumes d'eau
- Règles d'accès : 9 règles de table, règles propres à `Statut_validation`

| Champ | Type | Obligatoire | Description |
|---|---|---|---|
| `PTGE` | Référence → PTGE | oui | PTGE auquel la ligne est rattachée (obligatoire). |
| `OUGC` | Référence → OUGC |  | OUGC (facultatif). |
| `Sous_bassin` | Référence → Sous_bassins |  | Sous-bassin (facultatif). |
| `Masse_eau` | Référence → Masses_eau |  | Masse d'eau (facultatif). |
| `Usage` | Choix |  | Usage. Choix : irrigation, eau potable, industrie, énergie, autre. |
| `Nature` | Choix |  | Nature du volume. Choix : prélevable, autorisé, alloué, prélevé, apporté, consommé, restitué, substitué. |
| `Origine_ressource` | Choix |  | Origine. Choix : eau superficielle, nappe d'accompagnement, nappe profonde, retenue, REUT, autre. |
| `Periode` | Choix |  | Période. Choix : étiage, hors étiage, annuel, mensuel. |
| `Date_debut` | Date |  | Début de la période. |
| `Date_fin` | Date |  | Fin de la période. |
| `Annee` | Entier |  | Année. |
| `Volume_m3` | Numérique | oui | Volume en m³ (unité canonique des calculs et des échanges). |
| `Volume_Mm3` | Numérique (formule) |  | Volume en millions de m³ (affichage). |
| `Source` | Référence → Sources |  | Source de référence (table Sources). |
| `Source_detail` | Texte |  | Précision sur la source (page, tableau, contact). |
| `Statut_donnee` | Choix |  | Nature de la donnée : observée, locale, régionale, nationale, estimation, manquante. Choix : observée, locale, régionale, nationale, estimation, manquante. |
| `Statut_validation` | Choix |  | Décision de l'instance : proposé, en cours, validé, contesté, à vérifier, obsolète, rejeté. « à vérifier » par défaut à la création. Choix : proposé, en cours, validé, contesté, à vérifier, obsolète, rejeté. |
| `Annee_reference` | Entier |  | Année à laquelle se rapporte la valeur. |
| `Date_collecte` | Date |  | Date de collecte ou de saisie. |
| `Date_maj` | Date et heure |  | Dernière modification (mise à jour par l'application ou la formule de déclenchement). |
| `Auteur` | Texte |  | Personne ou organisme qui a saisi la valeur. |
| `Version` | Entier |  | Numéro de version de la valeur (1, 2, …). |
| `Remplace` | Référence → Volumes |  | Ligne (version précédente) que cette ligne remplace. |
| `Commentaire` | Texte |  | Commentaire libre. |

### Points_nodaux

Points nodaux et stations de référence.

- Portée : territoriale · clé métier : `Code_station`
- Règles d'accès : 8 règles de table, règles propres à `Statut_validation`

| Champ | Type | Obligatoire | Description |
|---|---|---|---|
| `PTGE` | Référence → PTGE | oui | PTGE auquel la ligne est rattachée (obligatoire). |
| `Code_station` | Texte | oui | Code Hydro. |
| `Nom_station` | Texte |  | Nom. |
| `Cours_eau` | Texte |  | Cours d'eau. |
| `Sous_bassin` | Référence → Sous_bassins |  | Sous-bassin. |
| `DOE_m3s` | Numérique |  | Débit objectif d'étiage. |
| `DCR_m3s` | Numérique |  | Débit de crise. |
| `Indicateur_reference` | Texte |  | Indicateur de gestion retenu par le PTGE (ex. déficit quinquennal par rapport au DOE). |
| `Defaillance_toleree` | Texte |  | Règle de défaillance du SDAGE (ex. DOE respecté 4 années sur 5). |
| `Est_reference_PTGE` | Booléen |  | Point nodal qui sert d'indicateur hydrologique au PTGE (lu par TERRITEAU). |
| `Source` | Référence → Sources |  | Source (table Sources). |
| `Source_detail` | Texte |  | Précision sur la source. |
| `Statut_validation` | Choix |  | Statut de validation (« à vérifier » par défaut à la création). Choix : proposé, en cours, validé, contesté, à vérifier, obsolète, rejeté. |
| `Date_maj` | Date et heure |  | Dernière modification. |
| `Commentaire` | Texte |  | Commentaire libre. |

### Bilans_hydrologiques

Déficits et bilans au point nodal lus dans les études (PGE, HMUC, PTGE) : historique, sans PTGE, avec PTGE, avec et sans changement climatique. Valeurs d'étude, distinctes des observations brutes.

- Portée : territoriale
- Règles d'accès : 8 règles de table, règles propres à `Statut_validation`

| Champ | Type | Obligatoire | Description |
|---|---|---|---|
| `PTGE` | Référence → PTGE | oui | PTGE auquel la ligne est rattachée (obligatoire). |
| `Station` | Référence → Points_nodaux | oui | Point nodal. |
| `Indicateur` | Choix |  | Indicateur. Choix : déficit quinquennal (m³), déficit moyen (m³), déficit décennal (m³), années de défaillance sur 10, volume de soutien d'étiage (m³), jours sous DOE. |
| `Situation` | Choix |  | Situation décrite. Choix : historique, sans PTGE, avec PTGE, effet du PTGE, autre. |
| `Climat` | Choix |  | Climat de la simulation. Choix : observé, actuel, changement climatique. |
| `Horizon` | Texte |  | Période ou horizon (ex. 1970-2016, 2030). |
| `Valeur` | Numérique |  | Valeur (m³ pour les déficits, unité canonique). |
| `Valeur_Mm3` | Numérique (formule) |  | Valeur en Mm³ (affichage). |
| `Methode` | Texte |  | Modèle ou méthode (ex. modèle du PGE Garonne-Ariège, chronique glissante de 30 ans). |
| `Livrable` | Référence → Livrables |  | Livrable d'où la valeur est tirée. |
| `Page` | Texte |  | Page, tableau ou figure. |
| `Unite` | Texte |  | Unité, si elle n'est pas fixée par le catalogue de l'indicateur. |
| `Source` | Référence → Sources |  | Source de référence (table Sources). |
| `Source_detail` | Texte |  | Précision sur la source (page, tableau, contact). |
| `Statut_donnee` | Choix |  | Nature de la donnée : observée, locale, régionale, nationale, estimation, manquante. Choix : observée, locale, régionale, nationale, estimation, manquante. |
| `Statut_validation` | Choix |  | Décision de l'instance : proposé, en cours, validé, contesté, à vérifier, obsolète, rejeté. « à vérifier » par défaut à la création. Choix : proposé, en cours, validé, contesté, à vérifier, obsolète, rejeté. |
| `Annee_reference` | Entier |  | Année à laquelle se rapporte la valeur. |
| `Date_collecte` | Date |  | Date de collecte ou de saisie. |
| `Date_maj` | Date et heure |  | Dernière modification (mise à jour par l'application ou la formule de déclenchement). |
| `Auteur` | Texte |  | Personne ou organisme qui a saisi la valeur. |
| `Version` | Entier |  | Numéro de version de la valeur (1, 2, …). |
| `Remplace` | Référence → Bilans_hydrologiques |  | Ligne (version précédente) que cette ligne remplace. |
| `Commentaire` | Texte |  | Commentaire libre. |

### Observations_hydrologiques

Séries d'observations (jours sous DOE, déficit, débits) ; jamais écrasées.

- Portée : territoriale
- Règles d'accès : 8 règles de table, règles propres à `Statut_validation`

| Champ | Type | Obligatoire | Description |
|---|---|---|---|
| `PTGE` | Référence → PTGE | oui | PTGE auquel la ligne est rattachée (obligatoire). |
| `Station` | Référence → Points_nodaux |  | Station. |
| `Indicateur` | Choix |  | Indicateur observé. Choix : jours sous DOE, jours sous DCR, déficit (m³), VCN10 (m³/s), QMNA5 (m³/s), débit moyen (m³/s). |
| `Date` | Date |  | Date ou année (1er janvier). |
| `Valeur` | Numérique |  | Valeur. |
| `Unite` | Texte |  | Unité, si elle n'est pas fixée par le catalogue de l'indicateur. |
| `Source` | Référence → Sources |  | Source de référence (table Sources). |
| `Source_detail` | Texte |  | Précision sur la source (page, tableau, contact). |
| `Statut_donnee` | Choix |  | Nature de la donnée : observée, locale, régionale, nationale, estimation, manquante. Choix : observée, locale, régionale, nationale, estimation, manquante. |
| `Statut_validation` | Choix |  | Décision de l'instance : proposé, en cours, validé, contesté, à vérifier, obsolète, rejeté. « à vérifier » par défaut à la création. Choix : proposé, en cours, validé, contesté, à vérifier, obsolète, rejeté. |
| `Annee_reference` | Entier |  | Année à laquelle se rapporte la valeur. |
| `Date_collecte` | Date |  | Date de collecte ou de saisie. |
| `Date_maj` | Date et heure |  | Dernière modification (mise à jour par l'application ou la formule de déclenchement). |
| `Auteur` | Texte |  | Personne ou organisme qui a saisi la valeur. |
| `Version` | Entier |  | Numéro de version de la valeur (1, 2, …). |
| `Remplace` | Référence → Observations_hydrologiques |  | Ligne (version précédente) que cette ligne remplace. |
| `Commentaire` | Texte |  | Commentaire libre. |

## C. Économie agricole

### RICA

Références RICA agrégées (format long). Jamais de microdonnées individuelles.

- Portée : nationale
- Règles d'accès : 3 règles de table, règles propres à `Statut_validation`

| Champ | Type | Obligatoire | Description |
|---|---|---|---|
| `Region` | Texte |  | Région. |
| `Annee` | Entier |  | Exercice. |
| `OTEX` | Texte |  | Orientation technico-économique. |
| `Dimension_economique` | Texte |  | Classe de dimension économique. |
| `Variable` | Choix |  | Variable (dictionnaire national). Choix : produit brut, chiffre d'affaires, charges opérationnelles, charges de structure, EBE, valeur ajoutée, revenu disponible, résultat courant, aides, annuités, endettement, UTA totale, UTA familiale, SAU, surface irriguée. |
| `Valeur` | Numérique |  | Valeur moyenne. |
| `Effectif` | Entier |  | Nombre d'exploitations de l'échantillon (secret si < seuil). |
| `Methode_agregation` | Texte |  | Moyenne pondérée, médiane… |
| `Fichier_source` | Référence → Fichiers_sources |  | Fichier importé. |
| `Import` | Référence → Imports |  | Lot d'import. |
| `Unite` | Texte |  | Unité, si elle n'est pas fixée par le catalogue de l'indicateur. |
| `Source` | Référence → Sources |  | Source de référence (table Sources). |
| `Source_detail` | Texte |  | Précision sur la source (page, tableau, contact). |
| `Statut_donnee` | Choix |  | Nature de la donnée : observée, locale, régionale, nationale, estimation, manquante. Choix : observée, locale, régionale, nationale, estimation, manquante. |
| `Statut_validation` | Choix |  | Décision de l'instance : proposé, en cours, validé, contesté, à vérifier, obsolète, rejeté. « à vérifier » par défaut à la création. Choix : proposé, en cours, validé, contesté, à vérifier, obsolète, rejeté. |
| `Annee_reference` | Entier |  | Année à laquelle se rapporte la valeur. |
| `Date_collecte` | Date |  | Date de collecte ou de saisie. |
| `Date_maj` | Date et heure |  | Dernière modification (mise à jour par l'application ou la formule de déclenchement). |
| `Auteur` | Texte |  | Personne ou organisme qui a saisi la valeur. |
| `Version` | Entier |  | Numéro de version de la valeur (1, 2, …). |
| `Remplace` | Référence → RICA |  | Ligne (version précédente) que cette ligne remplace. |
| `Commentaire` | Texte |  | Commentaire libre. |

### Cultures_ref

Références par culture (nationales ou régionales).

- Portée : nationale
- Règles d'accès : 3 règles de table, règles propres à `Statut_validation`

| Champ | Type | Obligatoire | Description |
|---|---|---|---|
| `Code_culture` | Texte | oui | Code culture (nomenclature TERRITEAU / RPG). |
| `Culture` | Texte |  | Libellé. |
| `Region` | Texte |  | Région (vide = France). |
| `Annee` | Entier |  | Année. |
| `Rdt_sec` | Numérique |  | Rendement en sec (t/ha). |
| `Rdt_irrigue` | Numérique |  | Rendement irrigué (t/ha). |
| `Prix` | Numérique |  | Prix (€/t). |
| `Charges_op` | Numérique |  | Charges opérationnelles (€/ha). |
| `Besoin_eau_m3ha` | Numérique |  | Besoin d'irrigation (m³/ha). |
| `Source` | Référence → Sources |  | Source de référence (table Sources). |
| `Source_detail` | Texte |  | Précision sur la source (page, tableau, contact). |
| `Statut_donnee` | Choix |  | Nature de la donnée : observée, locale, régionale, nationale, estimation, manquante. Choix : observée, locale, régionale, nationale, estimation, manquante. |
| `Statut_validation` | Choix |  | Décision de l'instance : proposé, en cours, validé, contesté, à vérifier, obsolète, rejeté. « à vérifier » par défaut à la création. Choix : proposé, en cours, validé, contesté, à vérifier, obsolète, rejeté. |
| `Annee_reference` | Entier |  | Année à laquelle se rapporte la valeur. |
| `Date_collecte` | Date |  | Date de collecte ou de saisie. |
| `Date_maj` | Date et heure |  | Dernière modification (mise à jour par l'application ou la formule de déclenchement). |
| `Auteur` | Texte |  | Personne ou organisme qui a saisi la valeur. |
| `Version` | Entier |  | Numéro de version de la valeur (1, 2, …). |
| `Remplace` | Référence → Cultures_ref |  | Ligne (version précédente) que cette ligne remplace. |
| `Commentaire` | Texte |  | Commentaire libre. |

### Abaques_OPTIRRIG

Couples volume-rendement (abaques INRAE), réutilisés par le moteur.

- Portée : nationale
- Règles d'accès : 3 règles de table, règles propres à `Statut_validation`

| Champ | Type | Obligatoire | Description |
|---|---|---|---|
| `Culture` | Texte |  | Culture. |
| `PRA` | Texte |  | Petite région agricole. |
| `Sol` | Texte |  | Type de sol. |
| `RU_mm` | Numérique |  | Réserve utile. |
| `Climat` | Texte |  | Climat ou trajectoire. |
| `Annee_type` | Choix |  | Année type. Choix : médiane, sèche 1/5, sèche 1/10, humide. |
| `Calendrier_restriction` | Texte |  | Calendrier de restriction. |
| `Strategie` | Choix |  | Stratégie d'irrigation. Choix : pluviale, résilience, optimisée, confort. |
| `Volume_mm` | Numérique |  | Volume apporté (mm). |
| `Rendement` | Numérique |  | Rendement (t/ha). |
| `Lot` | Texte |  | Lot d'abaques (version). |
| `Source` | Référence → Sources |  | Source (table Sources). |
| `Source_detail` | Texte |  | Précision sur la source. |
| `Statut_validation` | Choix |  | Statut de validation (« à vérifier » par défaut à la création). Choix : proposé, en cours, validé, contesté, à vérifier, obsolète, rejeté. |
| `Date_maj` | Date et heure |  | Dernière modification. |
| `Commentaire` | Texte |  | Commentaire libre. |

### Types_exploitation

Exploitations types (typologie versionnée).

- Portée : territoriale · clé métier : `Code` · formulaire : Données agricoles
- Règles d'accès : 9 règles de table, règles propres à `Statut_validation`

| Champ | Type | Obligatoire | Description |
|---|---|---|---|
| `PTGE` | Référence → PTGE | oui | PTGE auquel la ligne est rattachée (obligatoire). |
| `Code` | Texte | oui | Code du type (T1…). |
| `Nom` | Texte |  | Nom. |
| `Nombre_exploitations` | Entier |  | Nombre d'exploitations représentées. |
| `SAU` | Numérique |  | SAU moyenne (ha). |
| `Surface_irriguee` | Numérique |  | Surface irriguée moyenne (ha). |
| `UTA` | Numérique |  | UTA totales. |
| `UTA_familiale` | Numérique |  | UTA familiales. |
| `Sous_bassins` | Liste de références → Sous_bassins |  | Sous-bassins où le type est présent. |
| `Sols` | Texte |  | Sols dominants. |
| `Acces_eau` | Texte |  | Accès à l'eau (rivière, nappe, retenue, réseau collectif). |
| `Materiel` | Texte |  | Matériel d'irrigation. |
| `Efficience` | Numérique |  | Efficience de l'irrigation (0-1). |
| `Ateliers_elevage` | Texte |  | Ateliers d'élevage. |
| `Version_typologie` | Texte |  | Version de la typologie. |
| `Date_validation` | Date |  | Date de validation. |
| `Parametres_TERRITEAU` | Texte |  | Paramètres complets du moteur (JSON, lecture seule). |
| `Source` | Référence → Sources |  | Source de référence (table Sources). |
| `Source_detail` | Texte |  | Précision sur la source (page, tableau, contact). |
| `Statut_donnee` | Choix |  | Nature de la donnée : observée, locale, régionale, nationale, estimation, manquante. Choix : observée, locale, régionale, nationale, estimation, manquante. |
| `Statut_validation` | Choix |  | Décision de l'instance : proposé, en cours, validé, contesté, à vérifier, obsolète, rejeté. « à vérifier » par défaut à la création. Choix : proposé, en cours, validé, contesté, à vérifier, obsolète, rejeté. |
| `Annee_reference` | Entier |  | Année à laquelle se rapporte la valeur. |
| `Date_collecte` | Date |  | Date de collecte ou de saisie. |
| `Date_maj` | Date et heure |  | Dernière modification (mise à jour par l'application ou la formule de déclenchement). |
| `Auteur` | Texte |  | Personne ou organisme qui a saisi la valeur. |
| `Version` | Entier |  | Numéro de version de la valeur (1, 2, …). |
| `Remplace` | Référence → Types_exploitation |  | Ligne (version précédente) que cette ligne remplace. |
| `Commentaire` | Texte |  | Commentaire libre. |

### Assolements

Assolement de chaque type.

- Portée : territoriale
- Règles d'accès : 8 règles de table, règles propres à `Statut_validation`

| Champ | Type | Obligatoire | Description |
|---|---|---|---|
| `PTGE` | Référence → PTGE | oui | PTGE auquel la ligne est rattachée (obligatoire). |
| `Type_exploitation` | Référence → Types_exploitation |  | Type. |
| `Culture` | Texte |  | Code culture. |
| `Annee` | Entier |  | Année. |
| `Surface_totale_ha` | Numérique |  | Surface totale (ha). |
| `Surface_irriguee_ha` | Numérique |  | Surface irriguée (ha). |
| `Surface_non_irriguee_ha` | Numérique (formule) |  | Surface non irriguée. |
| `Part_irriguee` | Numérique (formule) |  | Part irriguée. |
| `Source` | Référence → Sources |  | Source (table Sources). |
| `Source_detail` | Texte |  | Précision sur la source. |
| `Statut_validation` | Choix |  | Statut de validation (« à vérifier » par défaut à la création). Choix : proposé, en cours, validé, contesté, à vérifier, obsolète, rejeté. |
| `Date_maj` | Date et heure |  | Dernière modification. |
| `Commentaire` | Texte |  | Commentaire libre. |

### Filieres

Filières aval du territoire.

- Portée : territoriale · clé métier : `Code` · formulaire : Filières
- Règles d'accès : 9 règles de table, règles propres à `Statut_validation`

| Champ | Type | Obligatoire | Description |
|---|---|---|---|
| `PTGE` | Référence → PTGE | oui | PTGE auquel la ligne est rattachée (obligatoire). |
| `Code` | Texte | oui | Code. |
| `Libelle` | Texte |  | Libellé. |
| `Unite` | Texte |  | Unité de collecte (t, hl…). |
| `Volume_collecte` | Numérique |  | Volume collecté (unité). |
| `Capacite_transformation` | Numérique |  | Capacité de transformation. |
| `VA_par_unite` | Numérique |  | Valeur ajoutée par unité (€). |
| `Emplois_par_1000` | Numérique |  | Emplois pour 1000 unités. |
| `Seuil_viabilite` | Numérique |  | Seuil de viabilité (part de la collecte actuelle). |
| `Source` | Référence → Sources |  | Source de référence (table Sources). |
| `Source_detail` | Texte |  | Précision sur la source (page, tableau, contact). |
| `Statut_donnee` | Choix |  | Nature de la donnée : observée, locale, régionale, nationale, estimation, manquante. Choix : observée, locale, régionale, nationale, estimation, manquante. |
| `Statut_validation` | Choix |  | Décision de l'instance : proposé, en cours, validé, contesté, à vérifier, obsolète, rejeté. « à vérifier » par défaut à la création. Choix : proposé, en cours, validé, contesté, à vérifier, obsolète, rejeté. |
| `Annee_reference` | Entier |  | Année à laquelle se rapporte la valeur. |
| `Date_collecte` | Date |  | Date de collecte ou de saisie. |
| `Date_maj` | Date et heure |  | Dernière modification (mise à jour par l'application ou la formule de déclenchement). |
| `Auteur` | Texte |  | Personne ou organisme qui a saisi la valeur. |
| `Version` | Entier |  | Numéro de version de la valeur (1, 2, …). |
| `Remplace` | Référence → Filieres |  | Ligne (version précédente) que cette ligne remplace. |
| `Commentaire` | Texte |  | Commentaire libre. |

### Economie_types

Résultats économiques observés ou de référence par type.

- Portée : territoriale · formulaire : Références économiques
- Règles d'accès : 9 règles de table, règles propres à `Statut_validation`

| Champ | Type | Obligatoire | Description |
|---|---|---|---|
| `PTGE` | Référence → PTGE | oui | PTGE auquel la ligne est rattachée (obligatoire). |
| `Type_exploitation` | Référence → Types_exploitation |  | Type. |
| `OTEX` | Texte |  | OTEX de référence. |
| `Annee` | Entier |  | Année. |
| `Produit` | Numérique |  | Produit brut (€). |
| `Charges` | Numérique |  | Charges totales (€). |
| `Marge_brute` | Numérique |  | Marge brute (€). |
| `EBE` | Numérique |  | EBE (€). |
| `Revenu_disponible` | Numérique |  | Revenu disponible (€). |
| `VA` | Numérique |  | Valeur ajoutée (€). |
| `Aides` | Numérique |  | Aides (€). |
| `Annuites` | Numérique |  | Annuités (€). |
| `UTA` | Numérique |  | UTA. |
| `Source` | Référence → Sources |  | Source de référence (table Sources). |
| `Source_detail` | Texte |  | Précision sur la source (page, tableau, contact). |
| `Statut_donnee` | Choix |  | Nature de la donnée : observée, locale, régionale, nationale, estimation, manquante. Choix : observée, locale, régionale, nationale, estimation, manquante. |
| `Statut_validation` | Choix |  | Décision de l'instance : proposé, en cours, validé, contesté, à vérifier, obsolète, rejeté. « à vérifier » par défaut à la création. Choix : proposé, en cours, validé, contesté, à vérifier, obsolète, rejeté. |
| `Annee_reference` | Entier |  | Année à laquelle se rapporte la valeur. |
| `Date_collecte` | Date |  | Date de collecte ou de saisie. |
| `Date_maj` | Date et heure |  | Dernière modification (mise à jour par l'application ou la formule de déclenchement). |
| `Auteur` | Texte |  | Personne ou organisme qui a saisi la valeur. |
| `Version` | Entier |  | Numéro de version de la valeur (1, 2, …). |
| `Remplace` | Référence → Economie_types |  | Ligne (version précédente) que cette ligne remplace. |
| `Commentaire` | Texte |  | Commentaire libre. |

### Infrastructures

Ouvrages et réseaux (retenues, réseaux collectifs, stations).

- Portée : territoriale · clé métier : `Code` · formulaire : Infrastructures
- Règles d'accès : 9 règles de table, règles propres à `Statut_validation`

| Champ | Type | Obligatoire | Description |
|---|---|---|---|
| `PTGE` | Référence → PTGE | oui | PTGE auquel la ligne est rattachée (obligatoire). |
| `Code` | Texte | oui | Code. |
| `Nom` | Texte |  | Nom. |
| `Type` | Choix |  | Type. Choix : retenue de substitution, retenue collinaire, réseau collectif, canal, station de pompage, REUT, réalimentation, autre. |
| `Gestionnaire` | Texte |  | Gestionnaire. |
| `Capacite_m3` | Numérique |  | Capacité (m³). |
| `Volume_mobilisable_m3` | Numérique |  | Volume mobilisable (m³). |
| `Investissement_initial` | Numérique |  | Investissement (€). |
| `Annee_investissement` | Entier |  | Année. |
| `Duree_vie` | Entier |  | Durée de vie (ans). |
| `Cout_fonctionnement_annuel` | Numérique |  | €/an. |
| `Cout_energie` | Numérique |  | €/an. |
| `Cout_renouvellement` | Numérique |  | €/an. |
| `Financement_public` | Numérique |  | Part financée par les aides (0-1). |
| `Contribution_usagers` | Numérique |  | Tarif ou contribution (€/m³). |
| `Source` | Référence → Sources |  | Source de référence (table Sources). |
| `Source_detail` | Texte |  | Précision sur la source (page, tableau, contact). |
| `Statut_donnee` | Choix |  | Nature de la donnée : observée, locale, régionale, nationale, estimation, manquante. Choix : observée, locale, régionale, nationale, estimation, manquante. |
| `Statut_validation` | Choix |  | Décision de l'instance : proposé, en cours, validé, contesté, à vérifier, obsolète, rejeté. « à vérifier » par défaut à la création. Choix : proposé, en cours, validé, contesté, à vérifier, obsolète, rejeté. |
| `Annee_reference` | Entier |  | Année à laquelle se rapporte la valeur. |
| `Date_collecte` | Date |  | Date de collecte ou de saisie. |
| `Date_maj` | Date et heure |  | Dernière modification (mise à jour par l'application ou la formule de déclenchement). |
| `Auteur` | Texte |  | Personne ou organisme qui a saisi la valeur. |
| `Version` | Entier |  | Numéro de version de la valeur (1, 2, …). |
| `Remplace` | Référence → Infrastructures |  | Ligne (version précédente) que cette ligne remplace. |
| `Commentaire` | Texte |  | Commentaire libre. |

## D. Analyse

### Sources

Catalogue des sources de données.

- Portée : nationale · clé métier : `Code_source`
- Règles d'accès : 3 règles de table

| Champ | Type | Obligatoire | Description |
|---|---|---|---|
| `Code_source` | Texte | oui | Code. |
| `Nom` | Texte |  | Nom. |
| `Organisme` | Texte |  | Producteur. |
| `Type_donnees` | Texte |  | Type de données. |
| `Lien` | Texte |  | Adresse. |
| `Periode_couverte` | Texte |  | Période. |
| `Echelle_geographique` | Texte |  | Échelle. |
| `Frequence_maj` | Texte |  | Fréquence. |
| `Format` | Texte |  | Format. |
| `Conditions_acces` | Texte |  | Licence, secret statistique. |
| `Date_derniere_maj` | Date |  | Dernière mise à jour. |

### Indicateurs

Catalogue national des indicateurs (résultats comparables entre PTGE).

- Portée : nationale · clé métier : `Code`
- Règles d'accès : 3 règles de table

| Champ | Type | Obligatoire | Description |
|---|---|---|---|
| `Code` | Texte | oui | Code (identique au moteur TERRITEAU). |
| `Libelle` | Texte |  | Libellé. |
| `Definition` | Texte |  | Définition. |
| `Unite` | Texte |  | Unité. |
| `Sens` | Choix |  | Plus = mieux ou moins = mieux. Choix : plus, moins. |
| `Formule` | Texte |  | Formule ou renvoi au code. |
| `Thematique` | Texte |  | Thème. |
| `Sous_thematique` | Texte |  | Sous-thème. |
| `Echelle` | Texte |  | Bassin, sous-bassin, type, filière. |
| `Frequence` | Texte |  | Fréquence. |
| `Nature` | Choix |  | Observé, simulé, calculé. Choix : observé, simulé, calculé. |
| `Source_prioritaire` | Texte |  | Source prioritaire. |
| `Methode_agregation` | Texte |  | Agrégation. |
| `Niveau_confidentialite` | Choix |  | Public, restreint, confidentiel. Choix : public, restreint, confidentiel. |
| `Actif` | Booléen |  | Actif. |

### Hypotheses_ref

Catalogue des hypothèses et valeurs nationales par défaut.

- Portée : nationale · clé métier : `Code`
- Règles d'accès : 3 règles de table

| Champ | Type | Obligatoire | Description |
|---|---|---|---|
| `Code` | Texte | oui | Clé du moteur (ex. prix.mais_grain). |
| `Libelle` | Texte |  | Libellé. |
| `Categorie` | Texte |  | Catégorie. |
| `Definition` | Texte |  | Définition. |
| `Valeur_defaut` | Numérique |  | Valeur par défaut. |
| `Unite` | Texte |  | Unité. |
| `Valeur_min` | Numérique |  | Borne basse (sensibilité). |
| `Valeur_max` | Numérique |  | Borne haute. |
| `Source` | Référence → Sources |  | Source. |
| `Source_detail` | Texte |  | Précision. |
| `Methode` | Texte |  | Méthode. |
| `Statut_donnee` | Choix |  | Nature de la valeur par défaut. Choix : observée, locale, régionale, nationale, estimation, manquante. |
| `Niveau_confiance` | Choix |  | Confiance. Choix : élevée, moyenne, faible. |
| `Horizon_application` | Texte |  | Horizon. |

### Hypotheses

Valeurs locales (PTGE renseigné) ou nationales retenues (PTGE vide). Les valeurs locales priment sans effacer les nationales.

- Portée : territoriale (PTGE facultatif : vide = valeur nationale)
- Règles d'accès : 10 règles de table, règles propres à `Statut_validation`

| Champ | Type | Obligatoire | Description |
|---|---|---|---|
| `PTGE` | Référence → PTGE |  | PTGE (vide = valeur nationale). |
| `Hypothese_ref` | Référence → Hypotheses_ref |  | Hypothèse du catalogue. |
| `Cle` | Texte | oui | Clé du moteur (copie stable). |
| `Valeur_numerique` | Numérique |  | Valeur. |
| `Valeur_texte` | Texte |  | Valeur non numérique. |
| `Instance` | Texte |  | Instance qui a validé. |
| `Date` | Date |  | Date de la décision. |
| `Unite` | Texte |  | Unité, si elle n'est pas fixée par le catalogue de l'indicateur. |
| `Source` | Référence → Sources |  | Source de référence (table Sources). |
| `Source_detail` | Texte |  | Précision sur la source (page, tableau, contact). |
| `Statut_donnee` | Choix |  | Nature de la donnée : observée, locale, régionale, nationale, estimation, manquante. Choix : observée, locale, régionale, nationale, estimation, manquante. |
| `Statut_validation` | Choix |  | Décision de l'instance : proposé, en cours, validé, contesté, à vérifier, obsolète, rejeté. « à vérifier » par défaut à la création. Choix : proposé, en cours, validé, contesté, à vérifier, obsolète, rejeté. |
| `Annee_reference` | Entier |  | Année à laquelle se rapporte la valeur. |
| `Date_collecte` | Date |  | Date de collecte ou de saisie. |
| `Date_maj` | Date et heure |  | Dernière modification (mise à jour par l'application ou la formule de déclenchement). |
| `Auteur` | Texte |  | Personne ou organisme qui a saisi la valeur. |
| `Version` | Entier |  | Numéro de version de la valeur (1, 2, …). |
| `Remplace` | Référence → Hypotheses |  | Ligne (version précédente) que cette ligne remplace. |
| `Commentaire` | Texte |  | Commentaire libre. |

### Leviers

Catalogue national des leviers.

- Portée : nationale · clé métier : `Code`
- Règles d'accès : 3 règles de table

| Champ | Type | Obligatoire | Description |
|---|---|---|---|
| `Code` | Texte | oui | Code (identique au moteur). |
| `Famille` | Texte |  | Famille. |
| `Libelle` | Texte |  | Libellé. |
| `Description` | Texte |  | Description. |
| `Effet_eau` | Texte |  | Effet sur l'eau. |
| `Effet_agronomique` | Texte |  | Effet agronomique. |
| `Effet_economique` | Texte |  | Effet économique. |
| `Financeurs` | Texte |  | Financeurs. |
| `Conditions` | Texte |  | Conditions. |
| `Parametres_defaut` | Texte |  | Paramètres, effets et coûts par défaut du moteur (JSON). |
| `Source` | Référence → Sources |  | Source. |
| `Source_detail` | Texte |  | Précision. |
| `Actif` | Booléen |  | Actif. |

### Leviers_valeurs

Valeurs locales d'un levier (coût, effet, paramètre).

- Portée : territoriale · formulaire : Paramétrage d'un levier
- Règles d'accès : 9 règles de table, règles propres à `Statut_validation`

| Champ | Type | Obligatoire | Description |
|---|---|---|---|
| `PTGE` | Référence → PTGE | oui | PTGE auquel la ligne est rattachée (obligatoire). |
| `Levier` | Référence → Leviers | oui | Levier. |
| `Bloc` | Choix |  | Coût, effet ou paramètre. Choix : couts, effet, parametres. |
| `Cle_parametre` | Texte | oui | Clé (ex. capex_m3). |
| `Valeur_numerique` | Numérique |  | Valeur. |
| `Unite` | Texte |  | Unité, si elle n'est pas fixée par le catalogue de l'indicateur. |
| `Source` | Référence → Sources |  | Source de référence (table Sources). |
| `Source_detail` | Texte |  | Précision sur la source (page, tableau, contact). |
| `Statut_donnee` | Choix |  | Nature de la donnée : observée, locale, régionale, nationale, estimation, manquante. Choix : observée, locale, régionale, nationale, estimation, manquante. |
| `Statut_validation` | Choix |  | Décision de l'instance : proposé, en cours, validé, contesté, à vérifier, obsolète, rejeté. « à vérifier » par défaut à la création. Choix : proposé, en cours, validé, contesté, à vérifier, obsolète, rejeté. |
| `Annee_reference` | Entier |  | Année à laquelle se rapporte la valeur. |
| `Date_collecte` | Date |  | Date de collecte ou de saisie. |
| `Date_maj` | Date et heure |  | Dernière modification (mise à jour par l'application ou la formule de déclenchement). |
| `Auteur` | Texte |  | Personne ou organisme qui a saisi la valeur. |
| `Version` | Entier |  | Numéro de version de la valeur (1, 2, …). |
| `Remplace` | Référence → Leviers_valeurs |  | Ligne (version précédente) que cette ligne remplace. |
| `Commentaire` | Texte |  | Commentaire libre. |

### Scenarios

Scénarios enregistrés (référence, scénarios d'ANALYSE, variantes de séance). La référence n'est jamais écrasée.

- Portée : territoriale · clé métier : `Code`
- Règles d'accès : 8 règles de table, règles propres à `Statut_validation`

| Champ | Type | Obligatoire | Description |
|---|---|---|---|
| `PTGE` | Référence → PTGE | oui | PTGE auquel la ligne est rattachée (obligatoire). |
| `Code` | Texte | oui | Code (S0 = référence, S1…, V1… variantes). |
| `Nom` | Texte |  | Nom. |
| `Description` | Texte |  | Description. |
| `Scenario_parent` | Référence → Scenarios |  | Scénario dont il dérive. |
| `Origine` | Choix |  | Origine. Choix : ANALYSE, séance AGORA, import. |
| `Statut_validation` | Choix |  | Cycle de vie. Choix : exploratoire, proposé, vérifié, validé, abandonné. |
| `Ajustement_VP_pct` | Numérique |  | Ajustement du volume prélevable (%). |
| `Seance` | Référence → Seances |  | Séance de création. |
| `Auteur` | Texte |  | Auteur. |
| `Date_creation` | Date et heure |  | Création. |
| `Date_modification` | Date et heure |  | Modification. |
| `Version_moteur` | Texte |  | Version du moteur TERRITEAU. |
| `Version_reference` | Texte |  | Empreinte des données et hypothèses utilisées. |
| `Identifiant_simulation` | Texte |  | Identifiant de la dernière simulation enregistrée. |
| `Definition_complete` | Texte |  | Définition complète au format du moteur (JSON) pour rejouer le scénario. |
| `Lien_TERRITEAU` | Texte (formule) |  | Ouvre le scénario dans l'application (droits vérifiés par l'application). |

### Programme_actions

Programme d'actions adopté, lu dans les livrables (fiches-actions) : coûts, maîtres d'ouvrage, effets annoncés. Source du scénario « PTGE adopté » de TERRITEAU. Saisi « à vérifier ».

- Portée : territoriale · clé métier : `Code`
- Règles d'accès : 8 règles de table, règles propres à `Statut_validation`

| Champ | Type | Obligatoire | Description |
|---|---|---|---|
| `PTGE` | Référence → PTGE | oui | PTGE auquel la ligne est rattachée (obligatoire). |
| `Programme` | Texte | oui | Programme (ex. PTGA Garonne Amont 2020-2025) : distingue un programme initial de sa révision. |
| `Code` | Texte | oui | Numéro de la fiche-action (ex. C.1.3). |
| `Intitule` | Texte |  | Intitulé de l'action. |
| `Axe` | Texte |  | Axe ou volet du programme. |
| `Sous_axe` | Texte |  | Sous-axe. |
| `Nature` | Choix |  | Nature de l'action (sert à la traduire dans le moteur). Choix : économie d'eau, mobilisation de stock existant, nouveau stockage, substitution, solution fondée sur la nature, restauration des milieux, connaissance et suivi, gouvernance et animation, autre. |
| `Usage` | Choix |  | Usage principalement concerné. Choix : irrigation, eau potable, industrie, hydroélectricité, milieux, tous usages. |
| `Levier` | Référence → Leviers |  | Levier du moteur TERRITEAU correspondant (vide si aucun). |
| `Maitre_ouvrage` | Texte |  | Maître(s) d'ouvrage. |
| `Annee_debut` | Entier |  | Début. |
| `Annee_fin` | Entier |  | Fin. |
| `Cout_bas` | Numérique |  | Coût, hypothèse basse (€ HT, sur la durée du programme). |
| `Cout_haut` | Numérique |  | Coût, hypothèse haute (€ HT). |
| `Cout_fonctionnement_annuel` | Numérique |  | Coût de fonctionnement annuel après le programme (€/an), s'il est connu. |
| `Economie_annuelle_m3` | Numérique |  | Économie d'eau annuelle annoncée (m³ prélevés en moins). |
| `Economie_etiage_m3` | Numérique |  | Dont économie pendant l'étiage (m³). |
| `Mobilisation_stock_m3` | Numérique |  | Volume mobilisé sur la ressource (stocks, soutien d'étiage, substitution) (m³). |
| `Reduction_deficit_m3` | Numérique |  | Effet annoncé sur le déficit au point nodal (m³). |
| `Point_nodal` | Référence → Points_nodaux |  | Point nodal de l'effet annoncé. |
| `Avancement` | Choix |  | Avancement. Choix : prévu, engagé, réalisé, abandonné, piste à instruire. |
| `Livrable` | Référence → Livrables |  | Livrable d'où l'action est tirée. |
| `Page` | Texte |  | Page ou tableau. |
| `Cout_moyen` | Numérique (formule) |  | Coût moyen (€ HT). |
| `Source` | Référence → Sources |  | Source de référence (table Sources). |
| `Source_detail` | Texte |  | Précision sur la source (page, tableau, contact). |
| `Statut_donnee` | Choix |  | Nature de la donnée : observée, locale, régionale, nationale, estimation, manquante. Choix : observée, locale, régionale, nationale, estimation, manquante. |
| `Statut_validation` | Choix |  | Décision de l'instance : proposé, en cours, validé, contesté, à vérifier, obsolète, rejeté. « à vérifier » par défaut à la création. Choix : proposé, en cours, validé, contesté, à vérifier, obsolète, rejeté. |
| `Annee_reference` | Entier |  | Année à laquelle se rapporte la valeur. |
| `Date_collecte` | Date |  | Date de collecte ou de saisie. |
| `Date_maj` | Date et heure |  | Dernière modification (mise à jour par l'application ou la formule de déclenchement). |
| `Auteur` | Texte |  | Personne ou organisme qui a saisi la valeur. |
| `Version` | Entier |  | Numéro de version de la valeur (1, 2, …). |
| `Remplace` | Référence → Programme_actions |  | Ligne (version précédente) que cette ligne remplace. |
| `Commentaire` | Texte |  | Commentaire libre. |

### Financements

Plan de financement d'une action : un financeur par ligne (taux potentiel ou acquis).

- Portée : territoriale
- Règles d'accès : 8 règles de table, règles propres à `Statut_validation`

| Champ | Type | Obligatoire | Description |
|---|---|---|---|
| `PTGE` | Référence → PTGE | oui | PTGE auquel la ligne est rattachée (obligatoire). |
| `Action` | Référence → Programme_actions | oui | Action du programme. |
| `Financeur` | Choix |  | Financeur. Choix : Agence de l'eau, Région, Département, État, FEADER, autre fonds européen, intercommunalité, maître d'ouvrage, usagers, autre. |
| `Nom_financeur` | Texte |  | Nom (ex. Département de la Haute-Garonne). |
| `Taux` | Numérique |  | Taux d'aide (0-1). |
| `Montant` | Numérique |  | Montant (€), s'il est connu. |
| `Nature_taux` | Choix |  | Nature. Choix : taux maximum potentiel, taux retenu, montant acquis. |
| `Dispositif` | Texte |  | Dispositif d'aide (ex. AEAG 11e programme, PDR Midi-Pyrénées). |
| `Grille` | Référence → Grilles_aides |  | Ligne de la grille d'aide nationale utilisée. |
| `Source` | Référence → Sources |  | Source de référence (table Sources). |
| `Source_detail` | Texte |  | Précision sur la source (page, tableau, contact). |
| `Statut_donnee` | Choix |  | Nature de la donnée : observée, locale, régionale, nationale, estimation, manquante. Choix : observée, locale, régionale, nationale, estimation, manquante. |
| `Statut_validation` | Choix |  | Décision de l'instance : proposé, en cours, validé, contesté, à vérifier, obsolète, rejeté. « à vérifier » par défaut à la création. Choix : proposé, en cours, validé, contesté, à vérifier, obsolète, rejeté. |
| `Annee_reference` | Entier |  | Année à laquelle se rapporte la valeur. |
| `Date_collecte` | Date |  | Date de collecte ou de saisie. |
| `Date_maj` | Date et heure |  | Dernière modification (mise à jour par l'application ou la formule de déclenchement). |
| `Auteur` | Texte |  | Personne ou organisme qui a saisi la valeur. |
| `Version` | Entier |  | Numéro de version de la valeur (1, 2, …). |
| `Remplace` | Référence → Financements |  | Ligne (version précédente) que cette ligne remplace. |
| `Commentaire` | Texte |  | Commentaire libre. |

### Grilles_aides

Grilles d'aide des financeurs (taux maximum par type d'action), pour bâtir les plans de financement.

- Portée : nationale
- Règles d'accès : 3 règles de table, règles propres à `Statut_validation`

| Champ | Type | Obligatoire | Description |
|---|---|---|---|
| `Financeur` | Choix |  | Financeur. Choix : Agence de l'eau, Région, Département, État, FEADER, autre fonds européen, intercommunalité, maître d'ouvrage, usagers, autre. |
| `Nom_financeur` | Texte |  | Nom (ex. Agence de l'eau Adour-Garonne). |
| `Programme` | Texte | oui | Programme ou règlement (ex. 12e programme 2025-2030). |
| `Bassin` | Choix |  | Bassin (agences de l'eau). Choix : Adour-Garonne, Loire-Bretagne, Rhin-Meuse, Rhône-Méditerranée, Corse, Seine-Normandie, Artois-Picardie, Outre-mer. |
| `Thematique` | Texte |  | Thématique ou ligne. |
| `Type_action` | Texte |  | Type d'action aidée. |
| `Nature_action` | Choix multiple |  | Natures d'action concernées. Choix : économie d'eau, mobilisation de stock existant, nouveau stockage, substitution, solution fondée sur la nature, restauration des milieux, connaissance et suivi, gouvernance et animation, autre. |
| `Beneficiaires` | Texte |  | Bénéficiaires éligibles. |
| `Taux_max` | Numérique |  | Taux maximum (0-1). |
| `Plafond` | Texte |  | Plafond ou assiette. |
| `Conditions` | Texte |  | Conditions d'éligibilité (zone, économie effective…). |
| `Annee_debut` | Entier |  | Début de validité. |
| `Annee_fin` | Entier |  | Fin de validité. |
| `Source` | Référence → Sources |  | Source. |
| `Source_detail` | Texte |  | Page, article de la délibération. |
| `Statut_validation` | Choix |  | Statut. Choix : proposé, en cours, validé, contesté, à vérifier, obsolète, rejeté. |

### Scenario_leviers

Leviers mobilisés par un scénario.

- Portée : territoriale
- Règles d'accès : 6 règles de table

| Champ | Type | Obligatoire | Description |
|---|---|---|---|
| `PTGE` | Référence → PTGE | oui | PTGE auquel la ligne est rattachée (obligatoire). |
| `Scenario` | Référence → Scenarios | oui | Scénario. |
| `Levier` | Référence → Leviers | oui | Levier. |
| `Adoption` | Numérique |  | Taux d'adoption (0-1). |
| `Aide` | Numérique |  | Taux d'aide (0-1). |
| `Deploiement` | Numérique |  | Durée de déploiement (ans). |
| `Date_debut` | Entier |  | Année de début. |
| `Parametres_complementaires` | Texte |  | Autres paramètres (JSON, non structurants). |

### Parametres_scenario

Paramètres structurants d'un scénario (une ligne par paramètre).

- Portée : territoriale
- Règles d'accès : 8 règles de table, règles propres à `Statut_validation`

| Champ | Type | Obligatoire | Description |
|---|---|---|---|
| `PTGE` | Référence → PTGE | oui | PTGE auquel la ligne est rattachée (obligatoire). |
| `Scenario` | Référence → Scenarios | oui | Scénario. |
| `Cle_parametre` | Texte |  | Clé (levier.paramètre ou paramètre global). |
| `Valeur` | Numérique |  | Valeur. |
| `Unite` | Texte |  | Unité. |
| `Source` | Référence → Sources |  | Source. |
| `Statut_validation` | Choix |  | Statut. Choix : proposé, en cours, validé, contesté, à vérifier, obsolète, rejeté. |

### Resultats

Résultats des scénarios enregistrés (écrits par TERRITEAU).

- Portée : territoriale
- Règles d'accès : 6 règles de table

| Champ | Type | Obligatoire | Description |
|---|---|---|---|
| `PTGE` | Référence → PTGE | oui | PTGE auquel la ligne est rattachée (obligatoire). |
| `Scenario` | Référence → Scenarios | oui | Scénario. |
| `Indicateur` | Référence → Indicateurs | oui | Indicateur. |
| `Zone` | Texte |  | Bassin, code du sous-bassin, du type ou de la filière. |
| `Horizon` | Texte |  | Horizon (2050…). |
| `Annee_type` | Choix |  | Année type. Choix : moyenne, médiane, sèche 1/5, sèche 1/10. |
| `Valeur` | Numérique |  | Valeur. |
| `Unite` | Texte |  | Unité. |
| `Date_calcul` | Date et heure |  | Date du calcul. |
| `Identifiant_simulation` | Texte |  | Simulation. |
| `Version_moteur` | Texte |  | Version du moteur. |
| `Version_donnees` | Texte |  | Empreinte des données. |
| `Version_hypotheses` | Texte |  | Empreinte des hypothèses. |

## E. Concertation

### Seances

Séances et ateliers AGORA.

- Portée : territoriale · clé métier : `Code_seance`
- Règles d'accès : 6 règles de table

| Champ | Type | Obligatoire | Description |
|---|---|---|---|
| `PTGE` | Référence → PTGE | oui | PTGE auquel la ligne est rattachée (obligatoire). |
| `Code_seance` | Texte | oui | Code. |
| `Date` | Date |  | Date. |
| `Type_atelier` | Texte |  | Type d'atelier. |
| `Objectif` | Texte |  | Objectif. |
| `Animateur` | Texte |  | Animateur. |
| `Participants` | Texte |  | Participants (organismes). |
| `Notes` | Texte |  | Notes. |
| `CR_valide` | Booléen |  | Compte rendu validé. |
| `Date_validation` | Date |  | Date de validation. |

### Seance_scenarios

Scénarios présentés en séance.

- Portée : territoriale
- Règles d'accès : 6 règles de table

| Champ | Type | Obligatoire | Description |
|---|---|---|---|
| `PTGE` | Référence → PTGE | oui | PTGE auquel la ligne est rattachée (obligatoire). |
| `Seance` | Référence → Seances |  | Séance. |
| `Scenario` | Référence → Scenarios |  | Scénario. |
| `Ordre_affichage` | Entier |  | Ordre. |
| `Scenario_reference` | Booléen |  | Sert de référence à la comparaison. |

### Enjeux

Enjeux du territoire.

- Portée : territoriale
- Règles d'accès : 8 règles de table, règles propres à `Statut_validation`

| Champ | Type | Obligatoire | Description |
|---|---|---|---|
| `PTGE` | Référence → PTGE | oui | PTGE auquel la ligne est rattachée (obligatoire). |
| `Code` | Texte |  | Code. |
| `Libelle` | Texte | oui | Libellé. |
| `Description` | Texte |  | Description. |
| `Statut_validation` | Choix |  | Statut. Choix : proposé, en cours, validé, contesté, à vérifier, obsolète, rejeté. |
| `Instance` | Texte |  | Instance. |
| `Date_validation` | Date |  | Date. |

### Contestations

Contestations d'hypothèses ou de scénarios.

- Portée : territoriale · formulaire : Proposition ou contestation
- Règles d'accès : 7 règles de table

| Champ | Type | Obligatoire | Description |
|---|---|---|---|
| `PTGE` | Référence → PTGE | oui | PTGE auquel la ligne est rattachée (obligatoire). |
| `Seance` | Référence → Seances |  | Séance. |
| `Hypothese` | Texte |  | Clé de l'hypothèse ou code du scénario contesté. |
| `Auteur` | Texte |  | Auteur. |
| `College` | Texte |  | Collège. |
| `Argument` | Texte |  | Argument. |
| `Valeur_proposee` | Numérique |  | Valeur proposée. |
| `Source` | Texte |  | Source de la valeur proposée. |
| `Statut` | Choix |  | Statut. Choix : ouverte, close, rejetée. |
| `Resolution` | Texte |  | Résolution. |
| `Date` | Date |  | Date. |

### Propositions

Propositions et engagements.

- Portée : territoriale
- Règles d'accès : 6 règles de table

| Champ | Type | Obligatoire | Description |
|---|---|---|---|
| `PTGE` | Référence → PTGE | oui | PTGE auquel la ligne est rattachée (obligatoire). |
| `Titre` | Texte | oui | Titre. |
| `Description` | Texte |  | Description. |
| `Porteur` | Texte |  | Porteur. |
| `Echeance` | Texte |  | Échéance. |
| `Conditions` | Texte |  | Conditions. |
| `Statut` | Choix |  | Statut. Choix : proposition, engagement, réalisé, abandonné. |
| `Scenario` | Référence → Scenarios |  | Scénario. |
| `Seance` | Référence → Seances |  | Séance. |
| `Date_creation` | Date |  | Date. |

### Decisions

Décisions des instances.

- Portée : territoriale
- Règles d'accès : 8 règles de table, règles propres à `Statut_validation`

| Champ | Type | Obligatoire | Description |
|---|---|---|---|
| `PTGE` | Référence → PTGE | oui | PTGE auquel la ligne est rattachée (obligatoire). |
| `Objet` | Texte | oui | Objet. |
| `Instance` | Texte |  | Instance. |
| `Date_decision` | Date |  | Date. |
| `Decision` | Texte |  | Décision. |
| `Scenario_concerne` | Référence → Scenarios |  | Scénario. |
| `Statut_validation` | Choix |  | Statut. Choix : proposé, en cours, validé, contesté, à vérifier, obsolète, rejeté. |
| `Document_justificatif` | Référence → Livrables |  | Livrable justificatif. |

### Journal

Historique des modifications (valeur avant/après), toutes origines.

- Portée : territoriale (PTGE facultatif : vide = valeur nationale)
- Règles d'accès : 9 règles de table

| Champ | Type | Obligatoire | Description |
|---|---|---|---|
| `PTGE` | Référence → PTGE |  | PTGE concerné (vide = national). |
| `Date` | Date et heure |  | Date. |
| `Auteur` | Texte |  | Auteur. |
| `Action` | Texte |  | Action. |
| `Table_concernee` | Texte |  | Table. |
| `Identifiant_enregistrement` | Texte |  | Code ou identifiant de la ligne. |
| `Ancienne_valeur` | Texte |  | Valeur avant. |
| `Nouvelle_valeur` | Texte |  | Valeur après. |
| `Source` | Texte |  | Source de la nouvelle valeur. |
| `Motif` | Texte |  | Motif. |
| `Statut_avant` | Texte |  | Statut de validation avant. |
| `Statut_apres` | Texte |  | Statut de validation après. |
| `Origine` | Choix |  | Origine. Choix : Grist, ANALYSE, AGORA, import, synchronisation. |

## F. Documents et imports

### Fichiers_sources

Fichiers sources (Excel RICA, études, pièces justificatives).

- Portée : territoriale (PTGE facultatif : vide = valeur nationale)
- Règles d'accès : 10 règles de table, règles propres à `Statut_validation`

| Champ | Type | Obligatoire | Description |
|---|---|---|---|
| `PTGE` | Référence → PTGE |  | PTGE (vide = fichier national). |
| `Titre` | Texte | oui | Titre. |
| `Categorie` | Choix |  | Catégorie. Choix : RICA, étude, arrêté, données hydrologiques, données agricoles, autre. |
| `Organisme_source` | Texte |  | Organisme. |
| `Annee` | Entier |  | Année. |
| `URL_stockage` | Texte |  | Emplacement dans le stockage sécurisé. |
| `Fichier` | Pièce jointe |  | Pièce jointe (fichiers légers). |
| `Format` | Texte |  | Format. |
| `Date_import` | Date et heure |  | Date. |
| `Responsable` | Texte |  | Responsable. |
| `Statut_validation` | Choix |  | Statut. Choix : proposé, en cours, validé, contesté, à vérifier, obsolète, rejeté. |
| `Donnees_extraites` | Booléen |  | Des données ont été extraites. |
| `Empreinte` | Texte |  | Empreinte SHA-256 du fichier. |
| `Commentaire` | Texte |  | Commentaire. |

### Imports

Lots d'import contrôlés (aperçu puis validation).

- Portée : territoriale (PTGE facultatif : vide = valeur nationale)
- Règles d'accès : 8 règles de table

| Champ | Type | Obligatoire | Description |
|---|---|---|---|
| `PTGE` | Référence → PTGE |  | PTGE (vide = national). |
| `Type_import` | Choix |  | Type. Choix : RICA, volumes, hypothèses, leviers, recensement, autre. |
| `Fichier_source` | Référence → Fichiers_sources |  | Fichier. |
| `Date_import` | Date et heure |  | Date. |
| `Utilisateur` | Texte |  | Utilisateur. |
| `Statut` | Choix |  | Statut. Choix : aperçu, validé, intégré, rejeté. |
| `Nombre_lignes` | Entier |  | Lignes. |
| `Nombre_erreurs` | Entier |  | Erreurs. |
| `Rapport_controle` | Texte |  | Rapport de contrôle. |
| `Version_script` | Texte |  | Version du traitement. |
| `Date_validation` | Date et heure |  | Validation. |

### Synchronisations

Journal des échanges entre Grist et TERRITEAU.

- Portée : territoriale (PTGE facultatif : vide = valeur nationale)
- Règles d'accès : 8 règles de table

| Champ | Type | Obligatoire | Description |
|---|---|---|---|
| `PTGE` | Référence → PTGE |  | PTGE. |
| `Date` | Date et heure |  | Date. |
| `Sens` | Choix |  | Sens. Choix : Grist vers TERRITEAU, TERRITEAU vers Grist. |
| `Type_objet` | Texte |  | Objet. |
| `Identifiant_objet` | Texte |  | Identifiant. |
| `Statut` | Choix |  | Statut. Choix : ok, erreur, conflit, reprise. |
| `Erreur` | Texte |  | Erreur. |
| `Nombre_enregistrements` | Entier |  | Enregistrements. |
| `Version_donnees` | Texte |  | Version. |

### Soumissions

Saisies des formulaires publics, à vérifier avant intégration (jamais de modification directe des données validées).

- Portée : territoriale (PTGE facultatif : vide = valeur nationale)
- Règles d'accès : 8 règles de table

| Champ | Type | Obligatoire | Description |
|---|---|---|---|
| `PTGE` | Référence → PTGE |  | PTGE déclaré (à contrôler). |
| `Formulaire` | Texte |  | Formulaire d'origine. |
| `Table_cible` | Texte |  | Table à alimenter. |
| `Contenu` | Texte |  | Contenu saisi (JSON). |
| `Auteur` | Texte |  | Auteur déclaré. |
| `Email` | Texte |  | E-mail déclaré. |
| `Date` | Date et heure |  | Date. |
| `Statut` | Choix |  | Statut. Choix : à vérifier, intégrée, rejetée. |
| `Controle` | Texte |  | Résultat du contrôle. |

