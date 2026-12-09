# Feuille de route et améliorations à apporter

Document de suivi tenu à jour au fil des échanges. Dernière mise à jour : 6 décembre 2026.

Référence méthodologique : Loubier S., Garin P., Hassenforder E., Lejars C. (Irstea, Cirad), *Analyse économique et
financière des PTGE à composante agricole. Principes méthodologiques* (« guide INRAE »). Les numéros de page
renvoient à la version finale en ligne sur inrae.fr.

## Décisions prises

| Date | Décision |
|---|---|
| 06/12/2026 | Territoire test : **PTGE Garonne Amont**. Protocole en aveugle : l'étude `2020_Analyse-financiere-economique-et-effets-attendus.pdf` n'est **pas lue** avant que notre propre analyse soit terminée, puis on compare. |
| 06/12/2026 | Durée de l'analyse économique : **40 ans** (guide p. 33 et 73). Fait. |
| 06/12/2026 | Exploitations : **RPG de la dernière année disponible + RA 2020 (données communales publiques)** en première étape ; plus tard, requête au SRISE des DRAAF via l'INRAE. |
| 06/12/2026 | Part irriguée par défaut : part irriguée par culture et par commune issue du RA 2020, appliquée aux parcelles du RPG. |
| 06/12/2026 | RICA : **tableaux publics** ; typologie construite automatiquement, **validée et ajustable par le bureau d'études**. |
| 06/12/2026 | Annexe 6 du guide = **cas de test de référence** du calcul VAN / FNTA (`tests/test_guide_annexe6.py`). Fait. |
| 06/12/2026 | Le coût des actions des programmes existants (ex. `PROGRAMME_ACTIONS_V.Final.pdf`, PTGE du Chéran) peut être lu pour compléter le référentiel de coûts (Grist). |
| 06/12/2026 | CAWET doit être **utilisable par un animateur de PTGE depuis l'appli** (pas seulement par un expert sous R). |
| 06/12/2026 | CAWET : **tables précalculées sur Garonne Amont** (option 2 du § CAWET). Test sur le RPG Occitanie téléchargé localement. |
| 06/12/2026 | **CAWET abandonné, remplacé par le package CropWat appelé directement** (tables précalculées par maille SAFRAN). Ensuite : abaques OPTIRRIG avec l'INRAE. |
| 06/12/2026 | **Fin du protocole en aveugle** : l'étude économique Garonne Amont (2020) peut être lue, mais seulement comme **point de comparaison**. Aucun de ses chiffres n'entre dans nos calculs (voir § Repères Garonne Amont). |
| 06/12/2026 | RPG : pas de téléchargement manuel ; l'appli l'interroge par le **WFS de la Géoplateforme** (`RPG.2024:parcelles_graphiques`, années 2015-2024 disponibles), découpé au périmètre. |
| 06/12/2026 | Référentiel économique créé dans Grist : « Référentiel économique PTGE ». Fait. |
| 06/12/2026 | **Abaque au format OPTIRRIG** (culture × PRA × stratégie pluviale / résilience / optimisée / confort × sol × année type × calendrier × climat → volume, rendement), produit provisoirement par CropWat (`outils/cropwat_abaque.R`, `outils/abaque_construire.py`, `donnees/abaques/garonne_amont/`). Lu par `moteur/courbes.py` (enveloppe concave). Fait. |
| 06/12/2026 | Volume brut = apporté / efficience du matériel du type ; restrictions par calendrier d'année type (C0 / C2 / C3) ; climat futur DRIAS H2 / H3 par les rapports de l'abaque. Fait. |
| 06/12/2026 | **Typologie Garonne Amont** (6 types) : `outils/construire_typologie.py` (RPG, RA 2020, OTEX TACCT, BNPE, RICA Occitanie 2021-2023-2024, typologie DRAAF des irrigants). Fiche de validation `docs/garonne_amont/fiche_validation_typologie.md`. **À valider en atelier.** |
| 06/12/2026 | Volume prélevable : BNPE 2018 (19,5 Mm³) − 20,4 % (AUP OUGC Garonne amont 2024-2027 et OUGC Saint-Martory, pondérés). Territoire réel `donnees/territoire_garonne_amont.json` chargé par défaut (variable TERRITEAU_TERRITOIRE=demo pour la démonstration). Fait. |
| 06/12/2026 | **Compte de l'irrigation de l'exploitation repris d'app_cout_irrigation_v3** (`moteur/financier.py`, référentiel `donnees/referentiels/irrigation_v3.json`) : postes, annualisation, subventions, fixes / variables, avec et sans subvention, bilan, prix d'équilibre ; affiché dans le détail d'un type (AGORA). Fait. |
| 06/12/2026 | Comparaison avec l'étude 2020 faite après nos calculs : `docs/garonne_amont/comparaison_etude_2020.md` ; note méthodologique complétée (§ 6.6 à 6.11, annexe des sources donnée → fichier → écran). |
| 07/12/2026 | **Q1 – Programme réel.** Ajouter le scénario « PTGE adopté ». Le programme d'actions est **lu dans les livrables** du PTGE (fiches-actions), rangé dans Grist avec sa source et le statut « à vérifier », puis lu par l'appli. Les volumes et les coûts manquants viennent de sources primaires. Le programme est une **donnée du PTGE** : nos hypothèses et nos effets restent indépendants de l'étude. |
| 07/12/2026 | **Q3 – Indicateur hydrologique.** Le déficit au point nodal (DOE, déficit quinquennal, défaillance tolérée une année sur cinq) est lu dans les études PGE et HMUC de chaque PTGE, rangé dans Grist, puis lu par l'appli. |
| 07/12/2026 | **Q4 – Climat.** Chaque scénario est croisé avec et sans changement climatique. |
| 07/12/2026 | **Q5 – Horizons.** On garde 40 ans et 2050, avec un point de lecture en 2030. On ajoute un **mode programme sur 5 ou 10 ans** (2031 / 2036). |
| 07/12/2026 | **Q6 – Hydroélectricité.** Le **coût d'opportunité** de l'eau déstockée pour le soutien d'étiage est valorisé avec un prix de l'électricité de pointe (CRE ou marché). |
| 07/12/2026 | **Q7 – Autres usages.** (a) Un panneau d'enjeux pour tous les usages (eau potable, industrie, tourisme, ski, pêche). (b) Un calcul pour l'**eau potable** seulement. |
| 07/12/2026 | **Q8 – Financement.** Plan par financeur et par maître d'ouvrage, selon les grilles du **12e programme (2025-2030)**, avec un plafond d'aides publiques de 80 %. |
| 07/12/2026 | **Q10 – Leviers génériques.** Les valeurs du démonstrateur sont remplacées par des **sources primaires**, à commencer par l'étude des économies d'eau en agriculture de l'agence Adour-Garonne (2016-2018). |
| 07/12/2026 | **Refonte, étape 1 (navigation et accueil)** : livrée, en attente de validation. Trois espaces : Accueil, Analyse (5 étapes ; la Méthode fait partie de l'étape 5) et Animation (espace participatif, ex-AGORA, avec la page de suivi /animation). L'accueil présente « le territoire en quatre repères » (moteur/accueil.py), une carte Leaflet sur le Plan IGN, la frise des statuts Gest'eau, l'encadré « sans nouveau programme » (affiché seulement pour un PTGE calculable) et les données à compléter. Le niveau d'analyse est supprimé (il n'avait aucun effet sur les calculs). Le mode expert est remplacé par des détails dépliables, l'onglet Expertise par des liens vers le rapport et l'export. Le bandeau tient sur une ligne. Résultats : nouvel onglet « Hydrologie et volumes ». Le catalogue est mis à jour avec l'export Gest'eau du 07/12 (139 PTGE). Prochaines étapes : 2. statuts de calculabilité ; 3. Gest'eau et ressources dans Grist ; 4. ERC, coût par m³ de déficit évité, actions écartées. |
| 07/12/2026 | **Onglet Méthode** (/methode, moteur/methodologie.py), demandé par l'animatrice. Il comprend : les étapes d'une étude menée par un bureau d'études ; le schéma de la méthode INRAE (3 questions, 5 phases, 4 cas souhaitable / rentable) ; une grille à cocher de 35 éléments, avec source et ce que fait TERRITEAU (19 oui, 9 en partie, 7 non), enregistrée dans l'état ; un comparatif des coûts et bénéfices selon les guides INRAE 2019 et SAGE 2008 ; un glossaire. **Correction** : la valeur résiduelle n'est plus comptée sur le long terme. Le guide INRAE, p. 68-69, recommande de ne pas la compter ; elle reste dans les cadres de 5 et 10 ans. |
| 07/12/2026 | **Choix de traduction du programme validés.** Seules les actions dont le livrable fixe l'ambition (coût ou volume) et qui correspondent à un levier du moteur sont traduites en leviers ; leur effet et leur coût sont alors calculés par le moteur. C.1.1 n'est pas traduite. Les autres actions entrent par leur coût et leur effet annoncé. Les aides sont plafonnées à 80 %. Efficience agricole à Marquefave : 12 % (fourchette de 7 à 17 %). Au-delà de 2030, la valeur 2030 du déficit est conservée. Les bénéfices non marchands ne sont pas monétarisés. |
| 07/12/2026 | Revue des autres études socio-économiques (Vie et Jaunay, Grand-Lieu, CGAAER 2026, CGEDD 2022) : `docs/revue_etudes_socioeco.md`. Les questions Q2 et Q9 restent sans réponse. |

## Conformité au guide INRAE : écarts à combler

✅ fait · 🟡 partiel · ❌ absent

| Exigence (page du guide) | État | À faire |
|---|---|---|
| Durée d'analyse publique 40–50 ans (p. 33, 73) | ✅ | Passée de 30 à 40 ans |
| Calcul VAN / FNTA / annuité / subvention d'équilibre (p. 77–78, annexe 6) | ✅ | `moteur/acb.py`, testé sur l'annexe 6 ; **reste à brancher** sur les écrans et le rapport |
| Périmètre, acteurs hors territoire (p. 21) | ❌ | Module périmètre (voir Données) |
| Leviers « changement maximal » : bio, circuits courts, restauration collective (p. 25) | ❌ | Ajouter à la bibliothèque de leviers |
| Matrice des 4 cas souhaitable × rentable (p. 31) | 🟡 | Afficher le cas (`acb.quadrant`) par action et par acteur |
| Récupération des coûts : simuler plusieurs tarifs et taux de subvention (p. 36) | 🟡 | Grille tarif × subvention |
| Pré-analyse sommaire : prix de revient du m³ selon le taux de subvention vs seuil de rentabilité de chaque substitution de culture (p. 38–39) | ❌ | Nouvel écran « pré-analyse » |
| Typologie d'exploitations ≈ 5 types couvrant ~90 % SAU/SI ; paramètres taille, OTEX, part irriguée, accès, technique (p. 45–51) | 🟡 | Construite automatiquement pour Garonne Amont (6 types) ; validation en atelier à faire |
| Typologie pédoclimatique : déficits printemps/été (seuil ≈ 30 mm), classes de RU, croisement avec les types, extrapolation à 100 % de la SI (p. 51–56) | ❌ | Lié à CAWET |
| Filières : opérateurs, aires de collecte, PB « sortie de filière », VA consolidée (p. 57, 64–65, 71) | 🟡 | Fiche filière éditable, sources Agreste/INSEE |
| Besoins actuels confrontés aux volumes déclarés (BNPE, OUGC) ; hypothèses basse / moyenne / haute de prélèvement (p. 62) | ❌ | Écran de réconciliation |
| Années sèche, **humide** et moyenne (p. 63) | 🟡 | Ajouter l'année humide |
| Coûts immatériels : animation, personnel, formation, études (p. 68) | ❌ | Type de levier « immatériel » (cf. coûts du Chéran) |
| Majoration des investissements pour la séquence ERC (p. 69, 82) + test de sensibilité | ❌ | Paramètre % par ouvrage |
| Arrêt de l'irrigation : retirer les charges d'irrigation (amortissement matériel) (p. 74, 76) | 🟡 | Vérifier dans `exploitation.py` |
| VAN par acteur et par secteur hydrographique (p. 77, 80) | 🟡 | Aujourd'hui écarts annuels ; passer en VAN avec `acb.van_par_acteur`, ventiler par sous-bassin |
| FNTA par acteur privé (type d'exploitation, filière), TRI, temps de retour (p. 78) | 🟡 | Aujourd'hui une VAN agrégée « irrigants » |
| Conditions de rentabilité privée : taux de subvention d'équilibre (p. 78, 80) | 🟡 | Fonction prête (`acb.taux_subvention_equilibre`), à afficher |
| Sensibilité : taux de subvention, prix de l'énergie, prix du maïs −20 % ; Monte-Carlo (p. 79) | 🟡 | Ajouter ces paramètres ; Monte-Carlo en option |
| Contenu du rapport (p. 79–80) : participation, paramètres et hypothèses datés avec validateurs, liste exhaustive des actions (y c. écartées), scénario sans projet détaillé, VAN par acteur et secteur, sensibilité, effets non monétarisés | 🟡 | Refonte du rapport (voir Livrables) |
| AMC : autres usages, surplus de débit d'étiage vs sans projet, phytosanitaires, haies, emplois, équité, coût d'opportunité (chap. 4) | 🟡 | Ajouter critères ; pondération par les acteurs en option |

## Données

### Périmètres PTGE
- La couche `IMPACTS-CLIMAT-PTGE` de la Géoplateforme n'existe qu'en **WMTS (images)** ; son `GetFeatureInfo` renvoie une erreur (couche source `PTGE_France` introuvable). Pas de WFS public. Sa notice cite les données PTGE ouvertes du Sandre.
- Sandre : pas de couche PTGE dans les services `zon` ni `zpl`. Couches utiles trouvées : `sa:ZRE_FXX` (zones de répartition des eaux) et `sa:PGC_FXX` (périmètres de gestion collective / OUGC) sur `https://services.sandre.eaufrance.fr/geo/zon`.
- Pistes : jeux régionaux sur data.gouv.fr (Grand-Est avec WFS, Auvergne-Rhône-Alpes), Gest'eau (123 PTGE sur 136 ont un périmètre renseigné, infographie 2026), demande directe à l'OFB / Gest'eau.
- `ptge/carte_ptge.pdf` : carte imprimée (image), utile pour repérer les territoires mais **pas exploitable comme géométrie**.
- **Fait (06/12) – périmètre Garonne Amont reconstruit** par `outils/construire_perimetre.py` à partir de la définition `donnees/perimetres/garonne_amont.json` :
  - strict = zones hydrographiques BD Carthage des sous-secteurs O00 à O09, sans O098 (Garonne en aval de Muret) : **5 666 km², 469 communes** (472 annoncées dans les fiches actions) ;
  - élargi = + PGC 230 « Touch, Louge et canal de Saint-Martory » (OUGC Canal de Saint-Martory) : **6 244 km², 523 communes** ;
  - 11 sous-bassins (10 sous-secteurs + la partie Saint-Martory hors bassin) ; chaque commune porte sa part de surface dans le strict, dans l'élargi et son sous-bassin principal ;
  - sorties : `garonne_amont.geojson`, `garonne_amont_communes.geojson`, `garonne_amont_communes.csv`.
  - Forme conforme à la carte Eaucéa. **À valider** : l'amont de la Louge est aussi dans le PGC « Système Neste » (OUGC Neste) ; Toulouse Métropole non incluse.
  - communes prises dans le Sandre (`sa:Commune_2025`), sans population (à ajouter depuis l'INSEE ; geo.api.gouv.fr redevient utilisable avec `certifi`, voir la note technique plus bas).
- Pour un autre PTGE : écrire un nouveau `<id>.json` (sous-secteurs, zones exclues, PGC ajoutés) puis relancer l'outil.

### Cartes
- **Fait (06/12)** : onglet ANALYSE « Carte du territoire » (`/analyse/carte`) en Leaflet, avec fond Plan IGN et les couches périmètre strict, périmètre élargi, sous-bassins et communes (infobulles).
- **Fait (06/12) – RPG 2024** récupéré par `outils/recuperer_rpg.py garonne_amont 2024` (WFS Géoplateforme, 95 mailles, sans téléchargement manuel) :
  - 93 543 parcelles, 266 398 ha déclarés à la PAC dans le périmètre élargi (237 645 ha dans le strict) ; estives et prairies permanentes dominent (97 000 et 85 000 ha) ;
  - maïs grain 16 166 ha, soja 2 140 ha, sorgho (code `SOG`) 2 245 ha ; pas de code maïs ensilage (MIE) en 2024 ; **attention `SRS` = sarrasin** (erreur corrigée le 06/12 : le sorgho était compté avec le mauvais code) ;
  - 136 parcelles (2 539 ha, surtout des estives en limite) tombent dans des communes à moins de 1 % dans le périmètre : non rattachées à une commune ;
  - sorties `donnees/rpg/` : agrégats par commune et sous-bassin (JSON, servis à la carte) et `*_parcelles.gpkg` (60 Mo, ignoré par git, réutilisable comme External_plot_map CAWET) ;
  - carte : 4 indicateurs par commune (part déclarée PAC, maïs-soja-sorgho en ha et en %, prairies et estives) ; tableau RPG par sous-bassin.
  - **Le RPG n'indique pas l'irrigation** : part irriguée à prendre dans le RA 2020 communal (secret statistique à gérer).
- **Fait (06/12) – part irriguée RA 2020** par `outils/integrer_ra2020.py garonne_amont 2024` :
  - source : indicateur Agreste `partirrig20` (part de la SAU irriguée, par commune), fichier ouvert publié sur data.gouv.fr par TACCT / ADEME (Licence Ouverte), lu par l'API data.gouv ; **pas de SAU communale RA 2020 en fichier ouvert** ;
  - 354 communes sur 523 ont une valeur, 169 sont sous secret statistique (elles portent 27 % du maïs-soja-sorgho) ;
  - estimation : part RA × surface PAC localisée (RPG) pour les communes connues (9 284 ha) ; pour les communes sous secret, maïs-soja-sorgho × ratio du sous-bassin, plafonné à 1 (2 453 ha) ; **total ≈ 11 740 ha** sur le périmètre élargi ;
  - limite : la part RA est rapportée au siège de l'exploitation, la surface RPG à la parcelle (ratio > 1 en O06) → **à remplacer par les surfaces irriguées SRISE / DRAAF** (demande INRAE) ;
  - sortie `donnees/ra2020/garonne_amont_irrigation.json` (valeur, méthode observé / imputé par commune, totaux par sous-bassin) ; carte : part irriguée (secret en gris) et hectares estimés (imputés signalés dans l'infobulle).
  - Pistes non retenues : le service interne du portail Cartostat d'Agreste (non documenté, refusé par les règles de sécurité) ; les pages DISAR RA2020_0051 / 0053 (indisponibles le 06/12, à retenter pour les surfaces irrigables départementales).
- Note technique : le magasin de certificats de Python sur le poste contient une racine expirée (erreur « certificate has expired » sur data.gouv.fr et geo.api.gouv.fr) ; les outils utilisent `certifi`, la vérification TLS reste active.
- À venir, dans l'ordre : besoins CAWET → prélèvements BNPE → ZRE et VigiEau → OTEX et valeur ajoutée → effets d'un scénario par commune ou sous-bassin ; puis export des cartes dans le rapport et le mode présentation.

### Exploitations, cultures, irrigation
- RPG niveau 1 anonyme (dernière année) : parcelles et cultures. Le RPG ne dit pas si une parcelle est irriguée.
- RA 2020, données communales : SAU, surfaces irrigables et irriguées, OTEX ; secret statistique (< 3 exploitations ou > 85 %). Le RA ne contient **pas de parcelles**.
- Étape 2 : requête SRISE (DRAAF) par l'INRAE pour la typologie fine (guide p. 50).
- RICA : tableaux publics par OTEX × classe de taille × région.
- BNPE : volumes prélevés par usage et par ressource ; OUGC : volumes autorisés et irrigants (données nominatives : RGPD).

### Volumes prélevables
- Garonne Amont est en Adour-Garonne : les volumes prélevables viennent d'études propres au bassin (pas de « HMUC » au sens Loire-Bretagne). **Sources à identifier.**
- Du guide HMUC (Loire-Bretagne) : reprendre les indicateurs d'analyse multicritère (§ 4.2.1) et la répartition des volumes par usage (§ 4.1.4).

### OPTIRRIG
- Format actuel de `moteur/courbes.py` : `culture;sol;annee_type;strategie;saison;volume_mm;rendement`.
- Les abaques réels ont pour clés : type de sol, **horizon climatique**, stratégie (pluvial, résilience, optimisé, abondance), culture… Adapter le lecteur à leur réception.
- À trancher : quel volume fait foi pour « optimisé » / « abondance », celui de CropWat ou celui d'OPTIRRIG ?

## Besoins en eau d'irrigation : CropWat (remplace CAWET)

**Décision (06/12) : CAWET abandonné.** Trop lourd pour l'usage visé (lancement de 5 à 10 min par année, série 2003–2022
interrompue par manque de mémoire, dépendance à RADIS). On appelle directement le package R **CropWat** (INRAE, UMR G-EAU,
D. Dorchies et al., v0.3.0, AGPL ; installé avec CAWET depuis `inrae.r-universe.dev`), c'est-à-dire le moteur FAO-56 que
CAWET utilisait. Ensuite : **abaques OPTIRRIG** avec l'INRAE pour la réponse du rendement à l'eau.

Chaîne (tout dans `donnees/`, outils dans `outils/`) :
1. `cropwat_preparer.py <id> <grille_safran.gpkg>` → `cropwat/<id>_mailles.{gpkg,csv}` (124 mailles SAFRAN du périmètre élargi,
   lambx/lamby = clés SIM2, réserve utile et profondeur de sol) et `cropwat/<id>_mailles_communes.csv`.
   Sols : BDGSF (classes RU et profondeur, fichiers mis en cache par RADIS dans `%LOCALAPPDATA%/radis`), **milieu de classe**
   (RADIS prend la borne haute) — hypothèse à valider. RU médiane 81 mm (25 à 174), profondeur médiane 0,74 m ; 16 valeurs
   manquantes (montagne, urbain) complétées par la médiane.
2. `climat.py <id> openmeteo|sim2 2003 2022` → `climat/<id>_<source>.csv` (pluie, ET0 ; saison du 1er mars au 15 octobre).
   - **SAFRAN-SIM2** (référence) : fichiers `QUOT_SIM2_<année>.csv.gz` (data.gouv.fr, « SIM quotidienne ») à déposer dans un
     dossier : le stockage `meteofrance.s3.sbg.io.cloud.ovh.net` refuse les connexions TLS depuis ce poste (curl et Python,
     même hors bac à sable) ; à télécharger depuis un navigateur.
   - **ERA5 via Open-Meteo** (repli, utilisé aujourd'hui) : `models=era5` (0,25°). `era5_land` renvoie des valeurs vides pour la
     pluie et l'ET0 journalières. Limite de débit (erreur 429) : requêtes par année et par maille, cache dans
     `climat/cache_openmeteo/`, pause de 15 min automatique.
3. `Rscript cropwat_lancer.R <id> <source>` → `cropwat/<id>_<source>_resultats.csv` : maille × culture × campagne ; besoin net
   (déclenchement à la RFU, dose jusqu'à la capacité au champ, `CW_irrig_fun_factory(1, apply_Dr = TRUE)`), ETc, et une
   simulation **sans irrigation** → rendement relatif en sec (FAO-33/66) = Y0/Ymax. Campagne annuelle du 1er mars au 15 octobre,
   sol plein le 1er mars (hypothèse). Environ 0,4 min par maille.
4. `cropwat_agreger.py <id> <source>` → `cropwat/<id>_besoins.json` (lu par la carte) : besoins mm, rendement relatif en sec,
   volumes nets par commune, sous-bassin et périmètre (médiane, P80, P90).
- Paramètres de cultures : `cropwat/cultures_ptge.csv` (Kc, Z, p, Ky FAO ; durées FAO-56 tab. 11 ; semis maïs 20/04, tournesol 10/04,
  soja 05/05, sorgho 10/05 — **hypothèses à valider**).
- À faire : passer à SAFRAN-SIM2 ; horizons DRIAS ; efficience (net → brut) ; restrictions ; dates de semis ; brancher
  besoins et Y0/Ymax sur les courbes rendement-volume du moteur en attendant OPTIRRIG.

## Lots de travail décidés le 7 décembre 2026 (étude 2020 et revue des études)

| Lot | Contenu | Données dans Grist |
|---|---|---|
| 1. Programme réel | Extraction des fiches-actions des livrables (Garonne Amont, Chéran, Isle) vers Grist, avec le statut « à vérifier ». Scénario « PTGE adopté » construit depuis Grist. Correspondance entre actions et leviers du moteur (mobilisation de stocks existants, économies, substitution, eau potable…). **07/12 : fait pour Garonne Amont** (schéma 1.1.0, `donnees/programmes/PTGE05009_ptga_2020.json` : 32 actions, 54 financements, 7 bilans à Marquefave ; `referentiel_grist/programme.py` ; `tests/test_programme_grist.py`). Les totaux sont identiques au livrable. Reste à faire : l'import réel, les pages Grist, le code Hydro de Marquefave, puis le Chéran et l'Isle. | Nouvelles tables `Programme_actions`, `Financements`, `Grilles_aides` et `Bilans_hydrologiques` |
| 2. Hydrologie | Déficit au point nodal, à côté du volume prélevable. Fréquence de défaillance (une année sur cinq). Effet de chaque action sur le déficit d'étiage. **07/12 : fait** (`moteur/programme.py`). Scénario S4 « PTGE adopté » lu dans Grist, ou à défaut dans le fichier de lecture. Seules les actions dont le livrable fixe l'ambition (coût ou volume) et qui correspondent à un levier du moteur (pilotage, fuites d'eau potable) sont traduites en leviers. Les autres entrent par leur coût (moyenne des hypothèses basse et haute, aides plafonnées à 80 %) et par leur effet annoncé. Formule : déficit = déficit à usages actuels (livrable, interpolé jusqu'en 2030 puis conservé) − efficience (7 à 17 %, hypothèse `efficience_deficit_agricole` = 12 %) × baisse des prélèvements agricoles calculée en année sèche 1/5 − effets annoncés. Résultat à l'horizon 2050 : S0 39,5 Mm³, S4 15,1 Mm³ (l'étude annonce environ 16). L'indicateur apparaît dans les cartes, dans la page Scénarios et dans l'export Excel. Reste à faire : l'intégrer comme critère de l'analyse multicritère (lot 8), et projeter le déficit après 2030 (aucune valeur dans le livrable). | `Points_nodaux`, `Observations_hydrologiques` et résultats par scénario |
| 3. Climat et horizons | Croisement avec et sans changement climatique. Lecture en 2030. Mode programme sur 5 ou 10 ans. **07/12 : fait.** Ajout d'une trajectoire théorique `sans_cc` (facteurs neutres ; au point nodal, on garde le déficit historique). Ajout d'un « cadre d'analyse » dans la référence : long terme, ou programme sur 5 ans (2026-2031) ou sur 10 ans (2026-2036). Horizons 2031 et 2036 interpolés. Valeur résiduelle des investissements non amortis comptée en fin de période, dans tous les cadres (amortissement linéaire). Onglet Sensibilité : croisement scénario × climat et VAN selon le prix du maïs (−30 % à +30 %). Tests : `tests/test_cadres_climat.py`. Reste à faire : la baisse de la ressource (Explore2) n'est pas représentée (disponibilité = 1). | `Hypotheses` |
| 4. Hydroélectricité | Coût d'opportunité du déstockage : volume × énergie spécifique de la chute × prix de pointe. | `Infrastructures`, `Hypotheses_ref` (prix) |
| 5. Financement | Plan par financeur et par maître d'ouvrage. Grilles du 12e programme. Plafond de 80 %. Contrôle d'éligibilité aux aides européennes. **Taux de récupération des coûts** (instruction de 2019). | `Financements` |
| 6. Autres usages | (a) Panneau des enjeux. (b) Calcul pour l'eau potable : prélèvements, restrictions, coût de sécurisation. | `Volumes`, `Enjeux` |
| 7. Recalage et sensibilité | Revenus recalés sur la MSA et le RICA. Sensibilité au prix du maïs, toujours présentée en plusieurs jeux de prix. | `RICA`, `Hypotheses` |
| 8. Apports de la revue | Module « Impacts L.211-1 » (4 blocs). AMC pondérée par questionnaire AHP, avec trois normalisations. Part de la demande satisfaite. Prix plafond du m³ face au coût complet du stockage. Élevage (coût de substitution des fourrages) et cultures sous contrat. Emplois sourcés (ratios de l'UMR G-EAU). Leviers tirés de sources primaires (Q10). | divers |

## Autres usages de l'eau
Guide INRAE chap. 4 et guide HMUC § 2.5 : inventaire + dépendance à l'eau + potentiel de sobriété + indicateurs d'analyse multicritère ;
monétarisation seulement si faisable (coût de remplacement d'un captage AEP, coût d'évitement, coût d'opportunité en cas de transfert).
Module à créer : BNPE par usage, AEP (SISPEA taux de fuite, démographie INSEE), hydroélectricité, industrie, loisirs.

## Référentiel économique (Grist)
Document « Référentiel économique PTGE » (créé le 06/12/2026 ; identifiant hors dépôt). Trois tables :
- `References` (70) : références APA du référentiel v3, plus le guide INRAE, le guide HMUC, Gauthey 2018, le programme d'actions
  du Chéran et une référence « valeurs de démonstration » à remplacer.
- `Couts_actions` (117) : coûts du matériel et de l'accès à la ressource (v3) ; coûts des leviers de l'appli (statut
  « Démonstration à remplacer ») ; 37 coûts unitaires du programme d'actions du Chéran.
- `Parametres` (76) : paramètres économiques de l'appli (actualisation, durées, prix), redevances des 6 agences, énergie,
  seuils de tension.

Colonnes : `Source` renvoie à `References`, `Statut`, `Utilise_par` (app_ptge / app_cout_irrigation_v3).

Les commentaires de plus de 300 caractères ont été tronqués : le texte complet reste dans `referentiel_irrigation.xlsx`.

À faire :
- remplacer les valeurs de démonstration ;
- ajouter les coûts du programme d'actions de Garonne Amont, une fois l'analyse en aveugle terminée ;
- lire le Grist depuis l'appli (API) au lieu de `territoire_demo.json`.

## Repères Garonne Amont (étude Eaucéa, nov. 2020) — à comparer, pas à reprendre
- Périmètre : bassin de la Garonne en amont de Muret, plus un périmètre « élargi » au périmètre élémentaire de l'OUGC
  Saint-Martory (canal de Saint-Martory). Les chiffres sont donnés aux deux échelles.
- Prélèvements moyens 2003-2016 (prélevé / consommé) :
  - eau potable : 57 / 11,5 Mm³ ;
  - industrie : 40 / 2,8 Mm³ ;
  - irrigation : 23 / 23 Mm³.
  - Périmètre élargi : 98 / 20, 43 / 3 et 34 / 34 Mm³.
- Surfaces irriguées :
  - 11 558 ha au RA 2010, dont 84 % de maïs ;
  - 12 602 ha selon la DRAAF en 2016, soit un besoin théorique de 25 Mm³, pour 21,5 Mm³ réellement prélevés en 2016.
- Déficit quinquennal à Marquefave (DOE 25 m³/s) :
  - 13,2 Mm³ aujourd'hui ;
  - environ 40 Mm³ en 2030 avec le changement climatique ;
  - les actions du PTGA le réduisent d'environ 24 Mm³, d'où un déficit résiduel d'environ 16 Mm³.
- Programme : 32 actions, **14,5 à 18,5 M€ HT sur 2020-2025**. Les 92 M€ sur 10 ans de renouvellement des réseaux d'eau potable
  sont hors enveloppe.
- Maïs irrigué :
  - gain de rendement : +28 q/ha ;
  - charges : amortissement 310 €/ha, énergie 0,11 €/m³, redevances 37 à 52 €/ha ;
  - seuil de rentabilité : maïs à environ 215 €/t.
- Méthode de l'étude : coût-efficacité et grille multicritère qualitative. Il n'y a **ni VAN, ni FNTA, ni typologie d'exploitations,
  ni pertes par exploitant**. Ce sont les apports attendus de notre analyse au regard du guide INRAE.

## Livrables
- Rapport « bureau d'études » couvrant les points p. 79–80 du guide ; export **PDF** et **Word**.
- Présentation : mode présentation dans l'appli et export **PPTX**.
- Rédaction : textes à trous reproductibles ou API Claude (à décider).
- **Fait (06/12)** : `docs/livrables/` contient la note méthodologique et le script de présentation pour l'INRAE
  (Word et PDF). On les régénère avec `python docs/livrables/generer_note_methodo.py`, puis `generer_script_oral.py`,
  puis `powershell -File docs/livrables/convertir_pdf.ps1 <docx…>`. Cette dernière étape passe par Word, qui met à jour
  le sommaire. La note relit les chiffres CropWat dans `donnees/cropwat/` : il faut la régénérer après chaque agrégation.

## Déploiement
- `etat/projet.json` unique : passer à une base de données, un projet par PTGE, des comptes.
- Fichiers lourds de la v3 (`AWCr_mm_0_200.tif` 644 Mo, CSV de 22 et 32 Mo) : hors GitHub, précalculés par périmètre.
- `app_ptge` : pas encore de dépôt git ni de `Procfile`.

## Analyse restructurée selon le guide INRAE 2019 (07/12/2026), étape A : squelette
- Sept parties dans le menu Analyse (`/analyse/guide/<n>`, `moteur/guide_inrae.py`, `templates/analyse_phase.html`) : 0 Cadrage, 1 Année zéro, 2 Sans projet, 3 Avec projet, 4 Économie et finances, 5 Autres effets, 6 Restitution. Méthode reste à part.
- Chaque partie : ce que demande le guide (pages citées), où le traiter dans TERRITEAU (rubriques existantes), chiffres du PTGE, à compléter.
- Les pages existantes sont rangées dans ces parties (menu et fils d'Ariane) ; le bouton Analyse ouvre « 0. Cadrage ».
- Suite : B. circuit des scénarios (création en Animation, examen en partie 3) ; C. calculs manquants (coût de l'étude ramené à l'unité, représentativité par zone pédoclimatique, ERC, TRI, VAN par action, récupération des coûts, actions écartées).

## Analyse selon le guide INRAE : étapes B et C, annexe 5 et méthode v3 (07/12/2026)

**B. Circuit des scénarios** (Animation crée, Grist enregistre, Analyse examine)
- Animation > « Construire un scénario » (`/animation/scenario`) : scénarios rangés par provenance (référence, automatiques, plan d'actions Grist, créés en atelier) ; création (nom, description, nature minimal / intermédiaire / maximal, scénario de départ, leviers), modification.
- `connecteur.ecrire_scenario` (Scenarios + Scenario_leviers, journal, refus pour S0, le programme et un scénario validé) et `ecrire_resultats` (table Resultats, codes du catalogue Indicateurs). Les variantes de séance et les scénarios modifiés en Analyse sont aussi écrits dans Grist.
- Analyse > fiche d'examen (`/analyse/scenario/<id>`) : coûts par action et porteur (ERC), bénéfices, chronique, VAN par action, récupération des coûts, matrice par acteur, comptes annexe 5 par type, risque ; boutons « vérifié » et « résultats dans Grist ».

**C. Éléments ajoutés**
- Partie 0 : année zéro paramétrable, coût de l'étude en €/ha irrigué, c€/m³ et €/exploitation, niveau d'analyse selon les seuils RMC.
- Partie 1 : représentativité de la typologie et classes de déficit d'été (CropWat) par sous-bassin ; comptes des types au format annexe 5.
- Partie 2 : volume modélisé comparé à la BNPE 2018 par sous-bassin.
- Partie 3 : majoration ERC (hypothèse `majoration_erc_pct`, 10 %, fourchette 5 à 16 % tirée de la littérature : voir plus bas).
- Partie 4 : TRI, temps de retour, taux d'aide d'équilibre, récupération des coûts (taux 1 et 2, retenue et REUT), scénarios optimiste / pessimiste, Monte-Carlo (100 tirages à la demande).
- Partie 5 : dépenses phytosanitaires (répartition annexe 5), pondération du COPIL.
- Partie 6 : actions écartées et motif, conditions d'un FNTA positif, date et instance de validation des hypothèses.

**Annexe 5 et v3**
- VAN sur chronique annuelle : simulations à l'année zéro, 2040, 2050, 2070, interpolation linéaire (guide p. 63, annexe 5). L'ancien mode constant reste disponible sans définitions de scénario.
- Coût de l'eau par type selon sa source (v3) : énergie y compris remplissage pompé, redevance par catégorie (ZRE, retenue collinaire et retenue par pompage en catégorie 1), ASA. Entretien du matériel compté sur l'écart de surface irriguée.
- `financier.py` : maintenance en % du CAPEX si l'unité l'indique, dimensionnement par unités (pivot), règle de la retenue par pompage.
- Tests : `tests/test_annexe5_v3.py` (26), connecteur 59.
- Restent à faire : déficit de printemps, VAN par secteur (lots 4 et 6), corrélations Monte-Carlo, hausse relative de l'énergie.

## Référentiel de coûts de l'irrigation (v3) dans Grist et coûts ERC (07/12/2026)

**Référentiel v3 dans Grist**
- Nouvelle table nationale `Referentiel_irrigation` (schéma 1.2.0) : 172 valeurs (matériel 38, accès à la ressource 26, redevances 7, énergie 1, cultures 100), chacune reliée à sa source dans la table `Sources` (30 références ajoutées : CDAF 2025, Arvalis 2018, Serra-Wittling et Molle 2017, AEAG 2025…), avec le détail du calcul (« Precision ») et l'usage dans TERRITEAU.
- Le connecteur lit la table à l'ouverture d'un PTGE : les valeurs de Grist remplacent celles du fichier `irrigation_v3.json` (repli si la table est absente) ; les lignes obsolètes ou rejetées sont ignorées ; une valeur validée n'est jamais réécrite par `construire.py`. Le cache de calcul tient compte des valeurs du référentiel.
- Les données de cultures (rendements, Kc, prix) sont versées pour mémoire : TERRITEAU utilise ses propres références agronomiques.
- Levier « efficience » calculé à partir du parc de matériel de chaque type (fait le 07/12/2026, voir ci-dessous).

**Coûts ERC (littérature)**
- 5 à 10 % du coût total de l'opération : estimations remises à la commission d'enquête du Sénat, reprises par le CGEDD (rapport n° 011090-01, sept. 2017, § 1.4.5, p. 17), « avec de grosses variations d'un projet à l'autre » ; compensation par l'offre de 40 000 €/ha en France.
- Barrage de Sivens (retenue en zone humide) : mesures compensatoires estimées à 1,17 M€ (13 ha de zones humides détruits, 19,5 ha compensés), sur 8,44 M€ engagés compensation comprise, soit environ 16 % du reste du projet (CGEDD, rapport n° 009953-01, oct. 2014, p. 27 et 31). La note de bas de page indique que ce montant comprend les acquisitions, la reconquête des milieux, 10 ans d'entretien et le suivi, alors que le texte dit « hors acquisitions foncières » : à vérifier.
- Hypothèse retenue : 10 % (min 5, max 16), testée en sensibilité (16 % contre 5 %). À remplacer par le coût des mesures de l'étude d'impact du projet quand elle existe (études d'impact de retenues de substitution en Adour-Garonne à recueillir).

**Levier « efficience » calculé sur le parc de matériel (07/12/2026)**
- Le levier devient « Conversion du matériel d'irrigation » avec un paramètre « matériel cible » (pivot par défaut, rampe, goutte-à-goutte de surface ou enterré), choisi dans Animation.
- Pour chaque type, une part « adoption » des matériels moins efficients que la cible est remplacée (`financier.conversion_parc`). Effet : efficience moyenne du parc recalculée (référentiel v3). Coût : coût à l'hectare de la cible × hectares convertis, durée de vie de la cible, écart d'entretien. Le gain ou la perte de main-d'œuvre est affiché, hors EBE (en grande partie du travail familial).
- Garonne Amont : S1 convertit 2 361 ha d'enrouleurs en pivots, 5,0 M€ sur 25 ans (au lieu de 6,1 M€ sur 15 ans appliqués à tous les hectares, pivots compris) ; VAN économique de S1 −12,3 M€ au lieu de −18,7 M€, S3 −24,4 M€ au lieu de −28,6 M€ ; volume économisé inchangé.
- Si le parc d'un type est inconnu (jeu de démonstration), l'ancienne méthode s'applique (efficience cible, 1 800 €/ha, 15 ans).
- Écart d'énergie selon la pression de service (ajouté le 07/12/2026) : consommations mesurées en pompage individuel électrique (enrouleur 0,54 ; pivot et rampe 0,43 ; goutte-à-goutte 0,14 kWh/m³), Serra-Wittling et Molle, INRAE 2020, tableau 17 p. 46 (vérifié sur le rapport, HAL hal-03169465) ; économies indicatives du tableau 18 p. 45 : 20 % de l'enrouleur au pivot, 70 % vers le goutte-à-goutte. L'énergie par m³ du type est multipliée par le rapport des consommations du parc après et avant ; l'énergie de remplissage d'une retenue ne change pas ; l'ASA n'est pas concernée (énergie dans son tarif). Effet : VAN de S1 −11,5 M€ au lieu de −12,3 M€, S3 −23,8 M€ au lieu de −24,4 M€.
- Non pris en compte : valeur de revente du matériel remplacé, coût de pivots non divisibles sur de petites parcelles.

**Main-d'œuvre du levier « efficience » : méthode et choix théoriques (07/12/2026)**

*Données.* Coût de la main-d'œuvre d'irrigation par matériel en €/ha/an, valorisé au barème du référentiel v3 (Arvalis 2018 : pose, dépose, temps de campagne) : enrouleur 57, pivot et rampe 4, goutte-à-goutte de surface 190, couverture intégrale 166. Goutte-à-goutte enterré corrigé de 53 à 26 €/ha/an : 57 × (1 − 55 %), d'après l'économie de temps de 55 % de l'enrouleur au goutte-à-goutte enterré (Serra-Wittling et Molle, INRAE 2020, tableau 22 p. 54, hors installation initiale) ; l'ancienne valeur comptait une pose et une dépose chaque année, sans objet pour un réseau enterré à demeure. Le même tableau confirme l'ordre de grandeur du pivot (−95 % de temps contre −93 % dans la v3).

*Calcul.* Écart de main-d'œuvre = (coût du matériel cible − coût de l'ancien) × hectares convertis. Il est partagé selon la part salariée des UTA du type, (UTA totales − UTA familiales) / UTA totales, tirée des données RICA du type (Garonne Amont : T1 25 %, T2 31 %, T3 16 %, T4 38 %).

*Choix théoriques.*
1. **Part salariée** : c'est une variation de charges de personnel. Elle entre dans l'EBE, donc dans le revenu et la VAN des irrigants. Elle n'entre pas dans la valeur ajoutée : la VA « rémunère le travail » (salaires, revenus d'exploitation, frais financiers, taxes : guide INRAE 2019, p. 71). Un salaire en moins ne détruit ni ne crée de richesse ; il change le partage de la VA entre l'exploitant et le salarié. Dans le compte de l'annexe 5, la VA additive réintègre ces salaires (VA = EBE − aides + charges de structure hors consommations intermédiaires + salaires de l'irrigation).
2. **Part familiale** : pas de dépense, donc pas d'effet sur l'EBE. C'est du temps libéré pour l'exploitant et sa famille. Dans le cadre du guide (VAN économique fondée sur la VA, emploi suivi comme indicateur distinct), il n'entre pas dans la VAN : il est affiché dans la fiche d'examen du scénario, en euros au barème.
3. **Variante coûts-bénéfices** : une analyse coûts-bénéfices stricte compterait le temps libéré à son coût d'opportunité, c'est-à-dire ce qu'il permet de produire ou de gagner ailleurs. Ce coût est incertain : élevé en été, quand l'irrigation concurrence les autres travaux, faible si le temps libéré n'a pas d'autre usage marchand. L'hypothèse `valorisation_travail_familial_pct` (0 % par défaut, de 0 à 100 %) permet de l'ajouter à la VAN économique et à la VAN des irrigants ; elle figure dans l'analyse de sensibilité (100 % contre 0 %). C'est une convention de méthode : elle n'est pas tirée au hasard dans le Monte-Carlo.
4. **Emplois** : la main-d'œuvre économisée n'est pas convertie en emplois perdus : le temps libéré reste dans l'exploitation (agrandissement, autres ateliers), et le nombre d'UTA du type n'est pas modifié.

*Résultats Garonne Amont* (S1 : 2 361 ha d'enrouleurs passés au pivot) : 29 k€/an de salaires en moins (EBE) et 96 k€/an de travail familial libéré. VAN économique −11,5 M€ (cadre du guide), −9,4 M€ en variante à 100 % ; VAN des irrigants −5,8 M€, −5,0 M€ en variante. S3 : VAN économique −23,8 M€, −22,4 M€ en variante.

*Limites.* Le barème €/ha d'Arvalis mélange temps et taux horaire : le nombre d'heures libérées n'est pas affiché. Le temps d'installation initiale du pivot ou du goutte-à-goutte enterré n'est pas compté (comme dans le tableau 22 de l'INRAE).

## Améliorations possibles

- **IFT (indicateur de fréquence de traitement)** : la partie 5 affiche la dépense phytosanitaire en euros (répartition de l'annexe 5). Ajouter l'IFT par culture et par type (références Agreste, enquête Pratiques culturales en grandes cultures) pour mesurer la pression phytosanitaire indépendamment des prix, et suivre son évolution entre scénarios.

## Refonte de l'interface (07/12/2026)

Demandée par l'utilisatrice (commentaires page par page). Fait :

- **En-tête** : logo entier + titre « TERRITEAU Prototype Outil d'aide à l'analyse socio-économique et à la concertation des PTGE » ; sélecteur « PTGE » réduit ; « Se connecter / s'inscrire » ; puis Accueil, Analyse, Animation. Bandeau jaune « Document de travail » retiré.
- **Accueil** : titre → frise de la démarche (Gest'eau) → carte pleine largeur du périmètre descriptif (shapefile Gest'eau, `donnees/perimetres/gesteau/`, données publiques Sandre) → Synthèse du territoire (gouttes de source, « à renseigner » cliquable vers le formulaire Grist pour la personne connectée) → statu quo | scénarios analysés → prochaines étapes. Boutons Analyser / Préparer un atelier et colonnes validé / à discuter / engagements retirés de l'accueil. Le rappel « les scénarios ne prédisent pas l'avenir » est passé dans la construction des scénarios (Animation et Analyse).
- **Analyse** : navigation par liens simples (les menus DSFR ne répondaient pas) ; bandeau bleu retiré ; « Ce que demande le guide » en bas de chaque page, petit, fond gris. Modification réservée aux personnes connectées (`PEUT_MODIFIER`).
  - 0. Cadrage : livrables du PTGE (table Grist `Livrables`), l'analyse économique existante en tête.
  - 1. Année zéro : chiffres, carte directe avec choix de l'indicateur et légende de calcul, périmètre dépliable, une case par exploitation type (fiche pleine largeur avec gouttes de sources), puis dépliants représentativité, compte des exploitations types (modèle de l'annexe 5) et volumes par sous-bassin (déplacés depuis Sans projet).
  - 2. Sans projet : hypothèses en trois colonnes, cadre méthodologique, dépliant Hypothèses (paramètre, valeur, source, modifier ; défaut commun dans Grist, valeur propre au PTGE enregistrée à part), dépliant cultures (prix et charges seulement ; rendement et besoin : OPTIRRIG), graphiques en barres aujourd'hui → sans projet avec l'écart et une explication vulgarisée au clic.
  - 3. Renommée « Caractérisation des scénarios » : catalogue des leviers (littérature, références manquantes, modification, retour aux valeurs de référence), un cadre par scénario (paramétrage, eau gagnée), création de scénario. Les coûts passent en partie 4.
  - 4. Sous-onglets « VAN économique (société) » et « VAN financière (acteurs privés) », coûts des scénarios.
- **BNPE** : chroniques 2012-2024 par sous-bassin via l'API Hub'Eau (`outils/recuperer_bnpe_hubeau.py` → `donnees/prelevements/<id>_bnpe_hubeau.json`), avec méthode vulgarisée du prélevé modélisé. Garonne Amont : 18,2 à 31,1 Mm³ selon les années.
- **Accordéons** : le script DSFR n'anime pas les accordéons dans TERRITEAU ; `static/js/app.js` gère désormais l'ouverture (scénarios et leviers se déplient). À vérifier dans un navigateur.
- **Méthode** : trois onglets. « Comment se monte l'étude » fusionne le parcours et la méthode INRAE (trois questions, chemin illustré en huit étapes, quatre cas, schéma interactif « qui paie, qui gagne », schéma coûts-bénéfices et comparatif). Grille à cocher : explication courte au clic sur chaque élément. Glossaire illustré par de petits exemples chiffrés (ordres de grandeur, pas des résultats).
- **Animation** : étapes de la démarche et ressources du centre de ressources PTGE de Gest'eau (`moteur/ressources_ptge.py`), avec l'outil TERRITEAU de chaque étape.
- **OPTIRRIG** : note d'intégration `docs/OPTIRRIG.md` (format attendu, questions pour l'INRAE, étapes).

Reste à faire :
- créer le formulaire Grist « territoire » et l'ajouter à `GRIST_FORMULAIRES` (Render) ;
- ajouter le lien de l'analyse économique 2020 (Eaucéa, comparaison seulement) dans Grist (`Livrables`, id 362) ;
- années Serra-Wittling & Molle dans le classeur des leviers : toutes de 2017, incrémentées par erreur (2018…2025) ;
- trouver des références pour les leviers signalés « référence manquante » ;
- exploiter les retours d'expérience Gest'eau (partage d'expériences, réunions d'animateurs).

### Suite de la refonte (08/12/2026), validée par l'utilisatrice : points 5, 6 et 11

- **5. Autres effets** : un graphique par critère (9 critères de l'analyse multicritère + déficit au point nodal) montrant l'**écart de chaque scénario au sans projet** (les valeurs brutes sont trop proches pour être lisibles) ; explication et sources au clic ; classement multicritère avec goutte ; tableaux des valeurs, phytosanitaires et pondération du COPIL en dépliants.
- **6. Restitution** : barres empilées pour la validation des hypothèses et la couverture de la grille du guide ; graphique du FNTA des irrigants avec la condition pour qu'il soit positif ; actions écartées et validation des hypothèses en dépliants ; boutons Rapport technique et Export Excel.
- **Gouttes des résultats économiques** (partie 4) : VAN, TRI, délai de retour, coût par m³, déficit, cas du guide, FNTA, TRI privé, aide d'équilibre (`GI.EXPL_ECO`).
- **Anciennes pages masquées** (rien de supprimé, `?ancienne=1` les rouvre) : `/analyse` → 0. Cadrage ; `/analyse/carte` → 1. Année zéro (carte) ; `/analyse/typologie` → 1. Année zéro (fiches, UTA et taux de consommation ajoutés) ; `/analyse/hypotheses` → 2. Sans projet, où ont été déplacés le graphique des trajectoires climatiques, les courbes rendement-volume (dépliant pour le bureau d'études) et le détail de chaque hypothèse (statut, échelle, méthode, confiance, plage, validation, provenance Grist) dans une goutte. Un lien vers une ancre ouvre le dépliant qui la contient.
- Restent ouvertes car sans équivalent : Diagnostic, Données, Leviers, Composer les scénarios, Analyses détaillées.
- **À examiner** : l'indicateur « exploitations sous le seuil de revenu » vaut 1 520 (toutes) dans tous les scénarios en 2050 ; aujourd'hui, T1 et T2 ont un revenu négatif. L'indicateur ne distingue donc pas les scénarios : calibrage des revenus et du seuil (15 000 € par actif familial) à revoir.

### Revenus négatifs de T1 et T2 : diagnostic (08/12/2026)

- **Prix de vente** : le référentiel v3 (classeur `app_cout_irrigation_v3`, feuille Cultures) annonce une « moyenne olympique des cinq dernières campagnes », mais les valeurs retenues sont celles de la **campagne 2025/26 en cours** (vérifié pour le tournesol : la moyenne olympique de 2020/21 à 2024/25 donne 457 €/t, la valeur retenue est 501 €/t ; même chose pour le colza : 483 contre 454). Maïs 147 €/t et blé 160 €/t correspondent à une campagne basse. Test en mémoire (rien d'enregistré) avec des prix sur cinq ans **estimés, non vérifiés** (maïs 200, blé 215, sorgho 185, soja 430) : revenu de T1 de −6,1 à +30,4 k€, de T2 de −13,5 à +19,3 k€ ; exploitations sous le seuil aujourd'hui : de 577 à 89 ; sans projet 2050 : de 1 520 à 1 294.
- **Charges de structure** : RICA grandes cultures Occitanie 2023-2024, deux années mauvaises (EBE 43,5 et 36,1 k€ contre 62,9 en 2021). Combinées à des prix bas, elles cumulent deux pessimismes.
- **Double compte possible du coût de l'eau** : les « charges externes » du RICA (reprises dans les charges de structure) comprennent déjà l'énergie et les redevances d'eau de l'exploitation moyenne ; TERRITEAU ajoute en plus le coût de l'eau des types irrigués (T1 : 5,6 k€ ; T2 : 9,0 k€ dont 7,2 k€ de part fixe du canal).
- **Maïs irrigué moins rentable que le blé sec** pour T1 (344 contre 563 €/ha de marge brute) : prix bas, Ymax de 10,7 t/ha (Agreste) et volume attribué inférieur au besoin (172 mm apportés pour 216 mm).
- **Indicateur binaire par type** : un type entier passe sous le seuil d'un coup (T6 = 943 exploitations), ce qui rend l'indicateur grossier.

### Coût complet de l'eau, prix, rendements, seuil de revenu (08/12/2026)

Demande : modéliser le coût total de l'eau comme dans `app_cout_irrigation_v3` et l'inclure dans l'analyse financière ; rendements = Ymax INRAE × potentiel relatif des abaques ; « pour le reste, faire ce qu'un économiste de l'agriculture ferait ».

- **Coût complet de l'eau dans le compte des types** (`scenario.couts_fixes_irrigation`, `exploitation.simuler`) : énergie, redevance, parts fixe et volumétrique de l'ASA (déjà là) + **entretien du parc actuel** et **main-d'œuvre d'irrigation** (part salariée dans l'EBE, part familiale affichée mais non décaissée) + **annuités de renouvellement du matériel et de l'accès** (aides déduites, entre EBE et revenu). Méthode et barèmes : `financier.compte_irrigation` (référentiel v3). Affiché dans la fiche de chaque type (partie 1) : total, €/m³, €/ha et postes. T1 17,2 k€ (0,22 €/m³), T2 23,9 k€ (0,35 €/m³), T3 11,0 k€ (0,28 €/m³), T4 10,3 k€ (0,22 €/m³).
- **Pas de double compte** : les charges de structure et annuités viennent du RICA, qui contient déjà l'irrigation de l'exploitation moyenne. Cette part est retirée, calculée avec le même référentiel sur la SAU irriguée moyenne du RICA. Nouvelles hypothèses **ESTIMATION à valider** (à demander au SRISE, DRAAF Occitanie) : part irriguée de la SAU RICA grandes cultures 10 %, polyculture-élevage 5 %, prélèvement 1 700 m³/ha. Dans Grist : `Hypotheses_ref` id 20 à 22.
- **VAN** : la correction de niveau est la même dans tous les scénarios, donc la VAN n'en dépend pas (vérifié par test). Ce qui change entre scénarios est compté : renouvellement du matériel quand la surface irriguée change (brut pour la société, net d'aides pour les irrigants).
- **Prix** : vraies moyennes olympiques FranceAgriMer 2020/21-2024/25 (prix payés aux producteurs, fin de campagne), recalculées sur la série téléchargée : maïs 181 (au lieu de 147), blé tendre 205 (160), sorgho 173 (139), soja 475 (391), tournesol 457 (501) €/t. Plage = plus bas et plus haut des cinq campagnes ; 2025/26 conservée comme test de sensibilité. Fichier `donnees/referentiels/prix_franceagrimer.json` ; générateur `outils/construire_territoire.py` ; Grist `Hypotheses_ref` (id 12 à 15, 19 pour le tournesol) et `Hypotheses` id 7 (sorgho). Le référentiel v3 (classeur et table `Referentiel_irrigation`) garde son étiquette erronée « moyenne olympique » : **à corriger dans app_cout_irrigation_v3**.
- **Seuil de revenu progressif** : les revenus d'un type sont supposés dispersés autour de la moyenne (loi normale, écart-type = 0,5 × EBE, hypothèse `dispersion_revenu_type`, ESTIMATION à caler sur les quartiles du RICA). On compte la **part** des exploitations sous le seuil, plus tout ou rien. Exploitations sous le seuil : aujourd'hui 734, sans projet 2050 892, S1 901, S2 834, S3 893, S4 886 : l'indicateur distingue désormais les scénarios.
- **Rendements** : `moteur/courbes.py` lit `ymax.csv` (culture;pra;sol;ymax;source) et calcule rendement = `rendement_relatif` × Ymax ; sans ce fichier, la colonne `rendement` est lue. Note `docs/OPTIRRIG.md` mise à jour.
- **Résultats (année médiane, situation actuelle)** : revenus T1 14,9 k€, T2 7,4, T3 16,2, T4 7,2, T5 26,7, T6 20,4 (avant : −6,1 / −13,5 / 1,5 / 11,8 / 9,1 / 20,4). VAN économique / financière (M€) : S1 −11,1 / −5,6 ; S2 22,3 / 16,9 ; S3 −22,2 / −1,6 ; S4 −11,7 / 2,7 (avant : S2 16,5 / 15,4, le reste presque inchangé : l'écart vient des prix).
- **T4** : l'atelier d'élevage est recalé sur l'EBE RICA avec les nouveaux prix ; son revenu baisse car son coût complet de l'eau est désormais compté en plus de ce que contient la moyenne RICA.
- **Point à trancher** : l'hypothèse `efficience_deficit_agricole` (0,12) vient de l'étude Eaucéa 2020, alors que cette étude doit servir **seulement de comparaison**. À remplacer par une autre source ou à confirmer.

## Retours du 08/12/2026 (23 points) : ce qui est fait, ce qui reste

### Fait dans le moteur et les données
- **Climat par horizon (TRACC + abaques)** : chaque trajectoire porte des ancres (`ancres` : 2025 = ref, 2050 = H2, 2070 = H3 pour la TRACC). Le moteur lit directement les couples volume-rendement de l'abaque pour chaque culture × sol × PRA × année type, interpolés entre ancres (`scenario.poids_climat`, `courbes.courbe`). Le facteur unique « maïs sol moyen » ne sert plus qu'au blé et à la prairie (hors abaque). Le lien entre RCP4.5 (DRIAS) et les niveaux TRACC (+2,7 °C en 2050) est une **hypothèse à remplacer** par les projections DRIAS par niveau de réchauffement dès qu'elles sont dans l'abaque.
- **Stratégies OPTIRRIG** : le lecteur d'abaque accepte les stratégies pluviale, seuil (déclenchement), calendrier (tour d'eau) et confort (alias reconnus). Les quatre couples par sol × climat × culture × horizon × PRA d'OPTIRRIG s'intègrent sans modifier le code.
- **Bilan de l'eau à la place des 85 %** : prélevé → apporté (efficience du matériel) → évapotranspiration supplémentaire due à l'irrigation (bilan hydrique CropWat par culture × sol × climat, `outils/bilan_eau_construire.py`, de 0,44 à 0,69 de l'eau apportée) → pertes de distribution, dont une part évaporée selon le matériel (`part_pertes_evaporees`, Playán et al. 2005) → retours au milieu → part des retours restituée pendant l'étiage selon le sous-bassin (`part_retours_etiage`, ESTIMATION à valider avec le SMEAG et le BRGM). Indicateur « impact à l'étiage » = prélèvement dans le milieu − retours restitués à l'étiage.
- **Répartition de l'eau dans l'exploitation** : besoin complet de chaque culture calculé d'abord (optimum sans contrainte), puis trois stratégies au choix dans la référence : optimale (tranches les plus rentables), réduction proportionnelle, priorité par culture (maïs fourrage et semences d'abord, colonne `priorite`).
- **Énergie** : prix de l'électricité (Eurostat nrg_pc_205, 0,209 €/kWh HTVA 2025) × kWh/m³ (pression du matériel + relevage du forage + remplissage pompé d'une retenue). Le forfait de 0,07 €/m³ ne sert plus que de repli.
- **Redevance par agence** : barèmes 2026 des six agences de l'eau (référentiel et Grist, avec liens) ; l'agence du territoire est lue dans `territoire.agence_eau`. Seine-Normandie et Artois-Picardie : à vérifier dans les délibérations.
- **Matériel à l'hectare** : CAPEX = prix par hectare équipé (pivot 2 121 €/ha) au lieu d'unités entières.
- **Prix des fourrages** : maïs ensilage 130 €/t MS, foin 125 €/t MS (barèmes chambres d'agriculture 2024, à confirmer en Occitanie).
- **Fiches de type modifiables** avec historique (avant, après, qui, quand, source) ; **page « Données à expertiser »** (organisme et rôle à contacter, saisie écrite dans Grist).
- **Grist** : chaque valeur du référentiel de coûts a une source ; liens ajoutés (AEAG 2025, LFI 2024, Eurostat, agences) ; trois liens ARVALIS erronés écartés.

### Reste à faire
- **Efficience sur le déficit à Marquefave** (remplacer Eaucéa) : calcul propre à partir des débits journaliers Hub'Eau à Marquefave (O2620010), du calendrier d'irrigation CropWat, des parts rivière / nappe / retenues et de la position amont des prélèvements. Comparer à la fourchette 7-17 % d'Eaucéa.
- **Liens à retrouver** : ARVALIS 2018, ARVALIS 2025, ARVALIS efficience, Agreste 2025, APCA 2025, CA Hauts-de-France, CRA 71, Réussir 2026, FAO 33.
- **Indice de culture des charges** : à remplacer par des charges par culture de la chambre d'agriculture d'Occitanie (marges brutes) ou des coûts de production Arvalis / Terres Inovia, hors irrigation.
- **Agriculture biologique** : types ou variantes bio (prix, rendements, charges, réponse à l'eau propres).
- **Diversification et prix sous contrat** : semences, légumes de plein champ, contrats de filière (prix garantis, pénalités de non-livraison), qui changent la valeur de l'eau et la priorité d'irrigation.
- **Distribution des revenus** : remplacer la loi normale (écart-type = 50 % de l'EBE) par les quartiles du RICA par OTEX (demande au SRISE) ; distinguer revenu disponible de l'exploitation et rémunération par travailleur familial ; justifier le seuil (SMIC, revenu médian agricole, seuil de pauvreté).
- **Validation de la typologie** avec le SRISE, l'OUGC et les acteurs locaux : croiser OTEX, pédoclimat, accès à l'eau et équipement, dépendance à l'irrigation, situation économique et taille ; ne garder que les types dont la réponse diffère vraiment.
- **Enquêtes d'exploitations types** : kit `docs/kits/kit_enquete_exploitations_types.xlsx` (10 à 15 entretiens, 2 à 3 par type).
- **Filières** : kit `docs/kits/kit_filieres_operateurs.xlsx` (opérateurs, sites de collecte, volumes, part irriguée, seuils de fonctionnement), à reporter sur la carte.

## Retours du 09/12/2026 (préparation du travail avec l'UMR G-EAU)

### Fait
- **Allocation optimisée par tranches de 10 mm retirée** (elle supposait un exploitant parfaitement informé et surestimait les gains) : dans l'exploitation, réduction proportionnelle du besoin de chaque culture par défaut, ou priorité aux cultures sous contrat (reste en réduction proportionnelle) ; entre types, la règle « selon la valeur marginale de l'eau » est masquée. Règle par défaut : chaque exploitation voit son volume actuel réduit du même pourcentage que le volume prélevable (« réduction proportionnelle des volumes actuels »). Les deux règles d'allocation sous contrainte seront testées avec les abaques OPTIRRIG.
- **Retenue réservée aux types raccordés** : paramètre `types_raccordes` du levier (cases à cocher ; par défaut les types irrigants des sous-bassins `sous_bassins_retenue`, « coteaux »). L'eau de la retenue s'ajoute à leur part du volume commun, au prorata du besoin non couvert ; ils paient le tarif au m³ utilisé (retenue utilisée en dernier). Le tarif n'est plus étalé sur tous les irrigants. Encadré « Coût de la retenue : qui paie ? » dans la partie 4. **À valider** : localisation des retenues et types raccordés.
- **Coût-efficacité** : « eau gagnée » = prélèvement évité à besoin constant (l'efficience ne crée pas d'eau à redistribuer, le volume prélevable de tous les usages baisse) + volume mobilisé.
- **Bug corrigé** : `exploitation.simuler` écrasait l'évapotranspiration par culture (`et_irrigation`) par le coût des transferts.
- **Revenus des types irrigués** (diagnostic) : pas de double compte. Le revenu simulé (EBE − annuités) correspond au RCAI du RICA Occitanie grandes cultures (6,9 k€ en 2024, 13,4 k€ en 2023). Les irrigants gagnent moins que T5 (sec) parce que la marge du maïs irrigué (≈ 500 à 600 €/ha à 181 €/t, Ymax 10,7 t/ha, charges 891 €/ha par l'indice 1,6) est inférieure à celle du blé (878 €/ha) et que l'eau coûte 13 à 17 k€ par exploitation. À recaler : Ymax du maïs (OPTIRRIG), charges par culture (référentiels), prix.
- **Livrables supprimés** (`docs/livrables/`, `docs/garonne_amont/comparaison_etude_2020.md`) : chiffres périmés.
- **Interface** : accueil (portage, boutons Site du PTGE et Gest'eau, avancement, carte dans les marges, tableau du statu quo, prochaines étapes en encadré) ; cadrage (livrable existant téléchargeable avec référence APA, paramétrages en blocs déroulants) ; partie 4 refondue (choix des scénarios, six encadrés : société, irrigants, acteurs et types, coût public avec cascade par action, eau avec cascade par action, sensibilité ; détail sur la même page) ; partie 5 : matrice multicritère expliquée (ex-onglet Analyses > Multicritère) et grille des effets qualitatifs et externalités non marchandes (proposition automatique par levier, appréciation saisie et justifiée).
- **Atelier « Construire la future gestion de l'eau »** (Animation) : parcours en 5 étapes (état des lieux et synthèse HMUC en diapositives commentables ; validation des types ; tendanciel 2050 avec variantes non climatiques recalculées ; construction des scénarios ; comparaison). Réactions enregistrées dans le registre.

### Reste à faire
- **Modèle hydrologique** pour estimer l'effet des actions sur la ressource (débits au point nodal, déficit au DOE) au lieu du bilan de volumes : pistes MAELIA (INRAE), modèle du PGE Garonne-Ariège (SMEAG), GR (INRAE, airGR) avec un module de prélèvements ; au minimum, chronique Hub'Eau à Marquefave (O2620010) et calendrier d'irrigation CropWat.
- **Climat aligné sur la TRACC : passer en RCP8.5.** Les abaques utilisent ALADIN63_CNRM-CM5 en **RCP4.5** (méthode des deltas). Il faut les normales mensuelles DRIAS du même modèle en **RCP8.5** (ou, mieux, les jeux DRIAS par niveau de réchauffement de la TRACC : +2 °C, +2,7 °C, +4 °C), puis relancer `outils/pra_preparer.py`, `abaque_construire.py` et `bilan_eau_construire.py`. Téléchargement DRIAS (compte) à faire par l'utilisatrice.
- **Eau de l'élevage** (abreuvement), avec hausse liée au stress thermique (THI). Données nécessaires : cheptel par type et par commune (RA 2020, UGB herbivores ; BDNI pour les bovins) ; consommations d'abreuvement par catégorie et par saison (référentiel Idele ou chambres d'agriculture) ; origine de l'eau (réseau d'eau potable, forage, source, cours d'eau) ; mois en estive ; relation consommation–THI (littérature Idele / INRAE) ; Tmax et humidité journalières futures (DRIAS RCP8.5, même modèle que les abaques).
- **Charges par culture** : remplacer l'indice de culture (maïs 1,6, soja 0,9, tournesol 0,7 × 557 €/ha) par des références par culture : marges brutes des chambres d'agriculture d'Occitanie (irrigué et sec), coûts de production Arvalis / AGPM (maïs), Terres Inovia (soja, tournesol), barème BCMA pour la mécanisation. Le RICA reste la référence des charges de structure et sert de contrôle (somme des charges par culture ≈ approvisionnements du RICA).
- **Effets qualitatifs** : faire valider le tableau `qualitatif.EFFETS_LEVIERS` (sens attendu de chaque levier) ; monétarisation éventuelle à part de la VAN (valeur tutélaire du carbone, transfert de consentements à payer, coûts évités).
- **Poids des collèges** du multicritère : génériques (repris du démonstrateur), à remplacer par ceux des acteurs du PTGE.
- **REUT** : appliquer la même logique que la retenue (types raccordés, tarif au m³ reçu) ; aujourd'hui son tarif reste réparti sur le volume commun.

### Suite du 09/12/2026 (après-midi)
- **Démo « Bassin de la Lise » retirée** de l'application (catalogue, registre fictif, statut « démonstration »). Le jeu fictif devient un gabarit interne (`donnees/territoire_gabarit.json`, id `gabarit`) : schéma pour ouvrir un PTGE depuis Grist et pour les tests.
- **Catalogue des leviers lisible** : paramètres en clair avec unités (`PARAMS_LEVIER` et `param_levier` dans `app.py`), fiche en trois blocs (effet, coûts, réglages et financeurs) ; mention « Valeurs de référence : littérature compilée… » supprimée.
- **Actions du programme dans le catalogue** (32 actions, dont eau potable, industrie, gouvernance, observatoires, canal, cours d'eau) et cochables dans tout scénario (`actions_programme`) : coût du livrable, aides plafonnées à 80 %, effet annoncé sur le déficit (`programme.sous_programme`).
- **Efficience sur le déficit à Marquefave recalculée** (le 0,12 d'Eaucéa n'est plus utilisé) : part nette (retours à l'étiage) × part en amont du point nodal (`part_amont_point_nodal` par sous-bassin, coteaux 0,4 ESTIMATION) × part des prélèvements les jours sous le DOE (0,12, `outils/efficience_point_nodal.py`, débits Hub'Eau O0800010 2007-2025, calendrier type du maïs à remplacer). Résultat 0,08 à 0,11 selon les scénarios. Serra-Wittling et Molle (2017) restent la source des efficiences des matériels à la parcelle (ce n'est pas la même grandeur).
- **Annexe 6 branchée** : annuité d'emprunt du gestionnaire (2 %, 20 ans) pour la récupération des coûts et le tarif d'équilibre ; cas du guide (souhaitable / rentable) par scénario et par action, avec l'aide d'équilibre des irrigants.
- Reste : subvention d'équilibre propre à la retenue (FNTA des types raccordés), taux privé de l'annexe 6 (8 %) en sensibilité, VAN par acteur et sous-bassin, année humide, calendrier réel des prélèvements, ajout du maïs semence aux types de la vallée.

## Suite du 09/12/2026 (soir) : propositions validées

- **Maïs semence** dans T1 et T2 (20 % du maïs irrigué, ESTIMATION ; Occitanie ≈ 23 %, Agreste Occitanie Études n° 310) : prix équivalent 1 076 €/t, charges 1 238 €/ha dont castration 22,5 h/ha (CA Landes 2021, Réussir 2025), priorité 1. `outils/complements_territoire.py`.
- **Rendement du maïs recalé** sur la SAA Occitanie 2017-2021 (Insee Conjoncture Occitanie n° 37) : Ymax 12,81 t/ha (grain) et 4,28 t/ha (semence) dans `donnees/abaques/garonne_amont/ymax.csv`, simulé actuel = 10,47 et 3,40 t/ha. Soja et sorgho non recalés (déjà plausibles). Atelier de T4 calé sur le rendement observé.
- Conséquences : revenus T1 38 k€, T2 21 k€, T3 21 k€, T4 9 k€ (au lieu de 11, 4, 15, 4). S2 « Transformation agricole » passe de +7,9 à −11,4 M€ de VAN économique : remplacer du maïs à 10,5 t/ha par du sorgho ou du soja coûte plus cher. À discuter avec G-EAU.
- **Subvention d'équilibre de la retenue** (annexe 6) : taux d'aide qui annule la FNTA des types raccordés (S3 : 76 %) et taux qui leur laisse 500 €/expl./an (83 %), contre 70 % prévus. `scenario.subvention_equilibre_retenue`, affiché sous « Coût de la retenue : qui paie ? ».
- **Réconciliation BNPE** (guide p. 62) : `moteur/reconciliation.py`, partie 1 de l'analyse. Déclaré 2012-2024 : basse 16,3, médiane 23,2, haute 31,1 Mm³ ; simulé 19,5 Mm³ (−16 %) ; Saint-Martory −31 %.
- **Calendrier des prélèvements** CropWat par culture (`outils/cropwat_calendrier.R`, `donnees/cropwat/garonne_amont_calendrier_irrigation.csv`) : juin 16 %, juillet 49 %, août 33 % ; part sous le DOE 0,11 (0,05 à 0,16).
- **Eau d'abreuvement** (`moteur/elevage.py`, hypothèses « Élevage » toutes ESTIMATION) : ≈ 1,8 Mm³/an, +3,9 % l'été en 2050.
- **Ouvrir un autre PTGE** : `donnees/configurations/<id>.json`, `construire_territoire.py <id>` et `construire_typologie.py <id>` paramétrés, liste des entrées manquantes, procédure `docs/OUVRIR_UN_PTGE.md`. Limites : référentiels Occitanie, six types DRAAF, station du point nodal écrite dans le script.

## 09/12/2026 (nuit) : rapport méthodologique, PTGE Isle, alignement sur l'étude G-EAU Adour amont

- **Rapport méthodologique PDF** (`outils/rapport_methode.py` → `Rapports_2026-12/TERRITEAU_rapport_methodologique.pdf`, 27 p.) : tableaux relus dans les données et recalculés par le moteur à chaque génération (registre des hypothèses, types, cultures, leviers, sensibilité, Monte-Carlo, résultats, Isle, comparaison avec CGAAER-IGEDD 2026 et CRAO 2022).
- **PTGE Isle (PTGE05012)** ouvert avec la chaîne générique : `donnees/configurations/isle.json`, typologie (T1 vallée, T3 amont, T4, T5, T6 ; pas de T2), climat ERA5 (16 points), abaque CropWat, territoire, catalogue. Ymax **non calé** (le calage donnait 15,3 t/ha : les prélèvements BNPE ne couvrent que ≈ 40 % du besoin simulé). À vérifier : surface irriguée, retenues non déclarées, besoin CropWat. Vergers, fraises, noix absents du moteur ; références Occitanie.
- OTEX communales étendues aux communes de l'Isle (même source TACCT ; Garonne inchangée). Part de maïs semence lue dans la configuration (`complements_territoire.part_semence`). Correction `app.py` diagnostic : types cherchés par identifiant (l'Isle n'a pas de T2).
- **Alignement sur G-EAU Adour amont / mission CGAAER-IGEDD** :
  - baisse de la disponibilité naturelle `baisse_disponibilite_2050` (Garonne 0,20 ; Isle 0,27), × coefficient de trajectoire (`coef_disponibilite`), hors retenues ;
  - adaptation de la référence : maïs précoce (culture `mais_precoce` = courbe du maïs × effets de l'esquive) et abandon, par classe de sol ;
  - prix bas / hauts −14 % / +45 % (FranceAgriMer 2020-2026) au lieu de ±15 % ;
  - variante filières `multiplicateur_filieres` (0,22 / 0,9) en sensibilité ; emplois équivalents ΔVA / 30 k€ (`delta.emplois_equivalents_va`) ;
  - écart autorisé / consommé (`taux_utilisation_autorise`, `taux_utilisation_max` 0,8) dans l'offre en eau ; couverture du besoin par type (`couverture_besoin`, `taux_couverture`, `risque_eau`).
  - Effet Garonne (VAN éco, M€) : S1 −9,5 → −10,4 ; S2 −11,4 → −9,1 ; S3 −23,3 → −22,1 ; S4 −9,7 → −11,5. Référence 2050 : prélevé médian 15,5 → 12,4 Mm³ avec la baisse de ressource.

## 09/12/2026 (relecture des pages du guide)

- Cadrage : téléchargement de l'analyse économique lu dans Grist à chaque consultation (lien public, sinon pièce jointe relayée par le serveur) ;
  tuiles « Territoire et acteurs » ; financeurs saisis par l'animateur ; proportionnalité réduite à deux indicateurs ; taux privé 8 %.
- Trajectoire : seule la TRACC 2050 est proposée pour l'instant.
- Partie 1 : filières saisies par l'animateur ; « Besoin simulé vs Prélèvements déclarés » en graphes par sous-bassin ; abreuvement calculé
  sur le cheptel du recensement agricole 2020 (outils/cheptel_ra2020.py ; fichier DRAAF Occitanie : l'Isle reste sur l'estimation par type).
- Partie 3 : catalogue unique des leviers et des actions par domaine (moteur/catalogue.py) ; marge brute comparée pour les substitutions ;
  leviers à bénéfices surtout non marchands signalés (cas du guide calculé sur les seuls effets marchands).
- Animation : cinq séances types, préparation légère, interface projetée en six étapes, registre unique, compte rendu généré.
- À faire : table nationale du catalogue dans Grist ; monétariser les bénéfices non marchands des couverts ; année humide dans les abaques ;
  typologie croisée avec les sols (voir réponse du 09/12 sur les 6 types).

## 09/12/2026 (soir) : améliorations validées

- **Typologie croisée avec les sols** (outils/typologie_sols.py, scenario.croiser_sols) : T1 à T4 découpés en sol moyen / sol profond
  (superficiel < 1 % de la surface irriguée) ; 10 types au lieu de 6. Ymax du maïs recalé (12,81 → 12,64 t/ha ; semence 4,28 → 4,24).
  Effets (S0 2050, M€) : VA agricole 30,4 → 31,2 ; VAN éco S1 −10,7 → −10,1 ; S2 −9,5 → −3,8 ; S3 −36,5 → −22,6 ; S4 −12,1 → −12,5.
  Le connecteur Grist croise après avoir lu les nombres d'exploitations de Grist (codes T1…T6 inchangés dans Grist).
  À affiner : répartition de l'irrigation entre sols au prorata de la surface (RPG parcellaire × carte des sols).
- **Cheptel de l'Isle** : RA 2020 par EPCI (outils/cheptel_ra2020_epci.py), 119 300 UGB, 2,2 Mm³/an dont 1,3 en été.
  Méthode vérifiée sur Garonne Amont : 88 500 UGB contre 104 700 avec le fichier communal. Doublons du fichier source : plus petite valeur.
- **Grist (schéma 1.3.0)** : tables Catalogue_actions (24 types d'actions, nationale) et Financeurs_PTGE ; colonnes Niveau, Productions,
  Operateurs, Lien_eau dans Filieres ; Programme_actions.Type_catalogue (32 fiches Garonne rattachées). Garonne : 4 financeurs et
  6 filières décrites (étude 2020). L'application lit et écrit ces tables (retrait = statut « obsolète »).
  **À faire** : appliquer les règles d'accès des nouvelles tables (`python -m referentiel_grist.construire --acces`, clé du propriétaire).
- Export Excel : plantait sur les hypothèses sans année (erreur antérieure), corrigé.
- Prochains chantiers notés : note des bénéfices non marchands pour chaque action (colonne Benefices_non_marchands prête) ;
  animation (mode projection, compte rendu Word, registre dans Grist, séance du jour à l'accueil) ; année humide.
