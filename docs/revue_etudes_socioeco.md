# Revue des études socio-économiques de PTGE : ce que TERRITEAU doit en tirer

7 décembre 2026. Études lues dans le dossier local `ptge/` (hors dépôt). Elles servent de **comparaison et de méthode** : aucun de leurs chiffres n'entre dans les calculs, sauf comme donnée du PTGE concerné, rangée dans Grist avec sa source.

## 1. Études examinées

| Étude | Territoire, auteur, date | Ce qu'elle apporte |
|---|---|---|
| Analyse financière, économique et effets attendus | Garonne Amont, Eaucéa, 2020 | Coût des 32 fiches-actions sur 5 ans, effet de chaque action sur le déficit à Marquefave, grille multicritère qualitative. Comparaison faite le 06/12/2026 (fichier retiré le 09/12/2026, chiffres périmés). |
| Rapports d'étape 2 (scénario sans projet) et 3 (analyse comparative) | Vie et Jaunay, Auxilia et Vertigo Lab, février et mars 2026 | AMC pondérée par les acteurs, emplois par tableau entrées-sorties, tourisme, analyse de durabilité financière des retenues (prix plafond du m³ par OTEX). |
| Cas concrets d'exploitations agricoles | Grand-Lieu (étude HMUC), Rives & Eaux du Sud-Ouest, juillet 2025 | 5 exploitations d'élevage et de légumes sous contrat, avec la valeur de l'irrigation dans ces systèmes. |
| Rapport CGAAER n° 25119 / IGEDD n° 016557-01 | Adour, juillet 2026 | Nouveau cadre des analyses d'impacts (loi du 11 août 2025), résultats de l'UMR G-EAU sur Adour amont, critique de l'étude des chambres d'agriculture. |
| Rapport CGEDD | 15 PTGE, septembre 2022 | Scénario sans projet rarement fait, ACB et récupération des coûts absentes, plans de financement irréalistes (recommandations 6 et 7). |
| SAGE Oise-Aronde, contrat de rivière de l'Huveaune, feuille de route Vie et Jaunay, Clain, Autizes | divers | Peu d'économie. L'Huveaune (tome 2) donne une présentation utile du plan d'actions par maître d'ouvrage et financeur. |

## 2. Enseignements, et ce qui manque à TERRITEAU

### 2.1 Un cadre réglementaire nouveau : l'analyse d'impacts de l'article L.211-1 (rapport CGAAER, § 2.7)

Ce cadre est réglementaire et s'impose désormais aux études de volumes prélevables.

**Les textes :**
- la loi du 11 août 2025 modifie l'article L.211-1 du code de l'environnement : toute étude de gestion quantitative comporte une **analyse des impacts socio-économiques des volumes prélevables** ;
- la circulaire MTE/MAASA du 17 décembre 2025 et les lignes directrices de mars 2026 en fixent le cadre.

**Ce que l'analyse doit couvrir :**
- **Quatre blocs** : revenus agricoles, emploi (agriculture et filières), alimentation (volume de production) et attractivité rurale.
- **Deux comparaisons** : la situation actuelle avec chaque scénario de volumes prélevables, dans la plage de DOE issue du diagnostic ; puis la trajectoire pour atteindre ces volumes.
- **Une distinction** : cette analyse diffère de l'analyse économique et financière du PTGE, qui compare des scénarios d'actions.

**TERRITEAU** calcule déjà les revenus, les emplois et la valeur ajoutée des filières, mais il ne présente pas les résultats selon ce cadre. → **Créer un module « Impacts L.211-1 »** :
- plage de volumes prélevables et trajectoire annuelle (exemple : 2025-2027) ;
- les quatre blocs, dont la production alimentaire en tonnes et l'attractivité rurale (exploitations, actifs, transmissions) ;
- un rapport au format des lignes directrices.

### 2.2 L'emploi et les effets d'entraînement doivent être sourcés et vérifiables

| Source | Méthode et chiffres |
|---|---|
| UMR G-EAU, Adour amont (cité par le CGAAER) | 13 Mm³ de moins font perdre 10,4 M€ de valeur ajoutée par an : 61 % agriculture, 24 % filières, 15 % reste de l'économie.<br>Emplois perdus : 213 agricoles, 82 dans les filières et 51 ailleurs. |
| Vie et Jaunay | Coefficients du chiffre d'affaires en emplois tirés d'un tableau entrées-sorties (outil ImpacTer). |
| CGAAER, sur l'étude des chambres d'agriculture | Une perte de chiffre d'affaires n'est pas une perte de revenu : les charges s'adaptent (coefficient d'adaptation d'environ 25 % retenu à dire d'expert).<br>Les effets sur les filières et l'aval étaient fortement surestimés. |

→ Dans TERRITEAU :
- Documenter le multiplicateur actuel (`multiplicateur_tertiaire`) et le confronter aux ratios de l'UMR G-EAU, présentés comme référence.
- Montrer à l'écran la différence entre perte de chiffre d'affaires et perte de revenu : le moteur la calcule déjà, puisqu'il raisonne en charges.

### 2.3 Scénario sans projet, ACB et récupération des coûts (CGEDD, recommandations 6 et 7)

**Constat de la mission sur 15 PTGE :**
- aucun scénario sans projet chiffré ;
- aucune ACB ni récupération des coûts ;
- des investissements de stockage inscrits sans plan de financement réaliste ;
- des conditions d'aide européennes méconnues : pas d'aide aux nouvelles surfaces irriguées sur une masse d'eau en mauvais état, et une économie d'eau effective exigée.

**La règle minimale** (instruction de 2019) : les recettes des usagers couvrent tout le fonctionnement et l'amortissement de la part non subventionnée de l'ouvrage.

**TERRITEAU** fait déjà le scénario sans projet et l'ACB (VAN, FNTA). → Il manque :
- un **indicateur de récupération des coûts** par ouvrage (taux, et respect de la règle minimale) ;
- un **contrôle d'éligibilité** des actions aux aides (surface irriguée nette, état de la masse d'eau, économie effective), à intégrer au plan de financement (lot 5).

### 2.4 Analyse multicritère : pondération par les acteurs et robustesse (Vie et Jaunay)

**La méthode suivie :**
- **Critères** : 15 critères, en trois thèmes (environnement, social, économie), validés en commission.
- **Pondération par les acteurs** : questionnaire AHP (échelle de Saaty) envoyé à 241 personnes (24 % de réponses), pondéré pour refléter la composition de la CLE.
- **Notation** : trois méthodes de normalisation (max, min-max, normalisation vectorielle). On ne conclut que si elles donnent le même classement.
- **Indicateurs** :
  - part de la demande satisfaite en 2050 (eau potable et irrigation), comme indicateur d'équité ;
  - coût de chaque levier, en fourchette basse et haute ;
  - facilité de mise en œuvre, notée sur 5 ;
  - chiffre d'affaires touristique perdu.

→ Dans TERRITEAU :
- **pondération** des critères par questionnaire AHP en séance AGORA ;
- **trois normalisations**, avec un test de robustesse du classement ;
- **indicateur « part de la demande satisfaite »**, par usage ;
- **fourchettes de coût** par levier ;
- **critère « facilité de mise en œuvre »**.

### 2.5 Prix plafond du m³ et coût complet du m³ stocké (Vie et Jaunay)

**La méthode :** l'étude compare deux grandeurs.
- **Prix plafond du m³ par OTEX**, tiré des microdonnées RICA : grandes cultures 1,85 €/m³ ; bovins lait 0,37 €/m³.
- **Coût complet du m³ d'une retenue** : 0,3 à 0,9 €/m³ selon la taille.

**Les hypothèses de coût de la retenue :**
- durée : 30 ans ;
- remplissage moyen : 80 % ;
- entretien : 2 % de l'investissement par an ;
- grosse maintenance : 25 % tous les 10 ans ;
- investissement : formule de l'agence Rhône-Méditerranée-Corse actualisée en euros 2025, 1,3 × (2,4 × capacité en m³ + 65 000) €, croisée avec des données de la chambre d'agriculture.

**Une précision de méthode :** l'analyse est menée sur l'**année hydrologique entière**, pour compter la substitution hivernale.

**Dans TERRITEAU :**
- La valeur marginale du m³ par type existe déjà.
- → Ajouter un graphique « prix plafond par type face au coût complet du m³ par taille de retenue ».
- → Ranger la formule de coût des retenues, avec sa source, dans le référentiel des coûts (Grist).

### 2.6 Élevage et cultures sous contrat (Grand-Lieu)

**Ce que montrent les cas concrets :**
- **Maïs ensilage.** La valeur de l'irrigation tient au fourrage : sans irrigation, il faut acheter du fourrage (environ 130 €/t de matière sèche de foin bio) ou réduire le cheptel (de 120 à 50 vaches dans un cas, ce qui rend les emprunts impossibles à rembourser).
- **Cultures sous contrat** (pomme de terre, haricot d'industrie). L'irrigation est imposée par le contrat : sans eau, il n'y a plus de contrat, et 100 % de la valeur dépend de l'irrigation.

**Les limites de TERRITEAU :** la typologie et le calcul raisonnent surtout en grandes cultures vendues.
- → Valoriser l'irrigation des fourrages par le **coût de substitution** (achat de fourrage) ou par la **réduction du cheptel**.
- → Ajouter un attribut « culture sous contrat d'irrigation » : la perte vaut alors tout le produit de la culture.
- → Utiliser des fiches de cas concrets pour faire valider les types en atelier.

### 2.7 Horizon et incertitude sur les prix (CGAAER)

**La critique du CGAAER :** un horizon de 50 ans rend peu crédibles les hypothèses sur la transformation de l'agriculture. De plus, la valeur ajoutée agricole varie de 1 à 5 entre prix bas et prix hauts.

**Ce qui y répond :**
- le mode « programme sur 5 ou 10 ans » (Q5) ;
- le test de sensibilité au prix du maïs.

**→ Dans TERRITEAU :** toujours présenter les résultats pour plusieurs jeux de prix, sans jamais donner un seul chiffre.

## 3. Sources primaires à mobiliser

| Besoin | Source primaire | Statut |
|---|---|---|
| Leviers génériques : pilotage, matériel, esquive, assolement (Q10) | Agence de l'eau Adour-Garonne, *Étude des économies d'eau potentielles en agriculture* (AEAG, Solagro, Cereg, Oréade-Brèche, 2016-2018) : rapport de calcul des gisements, 10 fiches d'actions avec analyse coût-efficacité. Notices sur [documentation.eauetbiodiversite.fr](https://www.documentation.eauetbiodiversite.fr/fr/notice/file/113383) et [Solagro](https://solagro.org/fiche-pdf-reference-89). | À télécharger et à lire. Les valeurs par levier vont dans Grist (`Leviers_valeurs`, `Hypotheses_ref`), avec page et tableau. |
| Taux d'aide et financement (Q8) | 12e programme de l'agence Adour-Garonne (2025-2030) : délibération « gestion quantitative », fiches thématiques « Sobriété et économies d'eau en agriculture » et « Projets multi-usages » (novembre 2025), sur eau-grandsudouest.fr. | À lire : les taux ne figurent pas dans les extraits consultés. |
| Prix de l'électricité de pointe (Q6) | Délibérations de la CRE, prix de marché EPEX Spot (heures de pointe d'hiver). | À collecter. |
| Revenus agricoles (recalage) | MSA (revenus professionnels par canton ou département), RICA (tableaux publics Occitanie 2021-2024, déjà utilisés). | Pour la MSA, à demander. |
| Analyse d'impacts L.211-1 | Lignes directrices de mars 2026 et circulaire du 17 décembre 2025. | À se procurer. |

Sources de la recherche du 7 décembre 2026 :
- [notice de l'étude AEAG](https://www.documentation.eauetbiodiversite.fr/fr/notice/file/113383)
- [fiche Solagro](https://solagro.org/fiche-pdf-reference-89)
- [présentation du 12e programme AEAG](https://environnement.haute-garonne.fr/IMG/pdf/250317-presentation-aeag-12programme-v2.pdf)
- [délibération gestion quantitative du 12e programme](https://eau-grandsudouest.fr/sites/default/files/2025-09/56-24_delib_l21_gestion_quantitative_12ieme_adaptee.pdf)
- [fiche sobriété et économies d'eau en agriculture](https://eau-grandsudouest.fr/sites/default/files/2025-11/fiche-thematique_gq_sobriete-et-economies-d-eau-en-agriculture_hd_bureau.pdf)


## Guide méthodologique SAGE (juillet 2008), annexe 4 « Analyse économique et SAGE »

Fichier local : `ptge/annexe4-analyseeconomique.pdf`, téléchargé depuis Gest'eau le 7 décembre 2026. La démarche y est décrite en 7 étapes. Voici ce que chacune apporte à TERRITEAU.

| Étape du guide | Dans TERRITEAU | À ajouter |
|---|---|---|
| 1. Poids économique des usages et récupération des coûts (exemple : Ardèche, 80 % de coûts récupérés, les ménages contribuent davantage que l'irrigation par la redevance) | Partiel : agriculture et filières seulement | Lot 6 : tableau par usage (emplois, chiffre d'affaires, volume prélevé, redevance payée). Taux de récupération des coûts (lot 5). |
| 2. Scénario tendanciel, avec l'avis des experts locaux | S0 « référence sans PTGE » | Recueillir dans S0 l'avis des experts locaux sous forme de texte (Animation). |
| 3. Scénarios et niveau de satisfaction de chaque usage (exemple : eau potable « sécurité seule » ou « sécurité et développement ») | Leviers par scénario | Grille scénario × usage avec un niveau de service visé (lot 6, eau potable). |
| 4. Coûts directs (pour le maître d'ouvrage du PTGE) et indirects (pertes subies par les usagers), **hypothèses et marge d'erreur explicites** | Capex, coûts de fonctionnement, effets sur le revenu, fourchettes basse/haute | Distinguer coûts directs et indirects dans l'affichage. Exigence réglementaire : R.212-46 (moyens financiers du PAGD). |
| 5. Coût-efficacité (en € par unité de pression évitée) | € par m³ par levier | Ajouter le coût par Mm³ de déficit évité au point nodal (lot 2). |
| 6. Bénéfices non marchands (transfert de valeurs, méthode des coûts de transport, coûts de traitement évités) | Non monétarisés | Liste qualitative des co-bénéfices. Transfert de valeurs plus tard, avec ses conditions. |
| 7. Coûts / bénéfices. **Un ratio défavorable ne prouve pas que les objectifs sont trop ambitieux.** | VAN et AMC | Reprendre cette phrase dans la lecture de la VAN de S4, qui est négative. |

Autres enseignements :
- L'analyse économique doit être menée **en même temps** que l'analyse technique. Faite après coup, elle ne sert presque à rien (p. 9).
- Exemple de la Sélune : des scénarios d'ambition très différente peuvent coûter à peu près autant ; il faut montrer **qui paie** (rééquilibrage des collectivités vers l'agriculture).
