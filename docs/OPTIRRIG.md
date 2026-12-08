# Intégrer les abaques OPTIRRIG dans TERRITEAU

Note de travail pour la réunion avec l'INRAE (semaine du 14/12/2026). Elle décrit ce que TERRITEAU attend des abaques,
ce qui existe déjà (abaque CropWat provisoire au même format), les questions à trancher avec l'INRAE et les étapes
d'intégration.

## 1. À quoi servent les abaques dans TERRITEAU

Pour chaque exploitation type, le moteur doit savoir **quel rendement donne chaque culture selon l'eau apportée**. C'est la
courbe rendement-volume. Elle sert à quatre choses :

1. le **rendement** et donc le produit de chaque culture, l'année médiane, sèche 1 sur 5 et sèche 1 sur 10 ;
2. le **besoin en eau** (volume pour une conduite donnée), qui donne le volume prélevé une fois divisé par l'efficience du matériel ;
3. l'**effet d'une restriction** (volume plafonné, calendrier d'arrêté sécheresse) sur le rendement ;
4. l'**effet des leviers** (matériel plus efficient, changement de culture, stockage) dans les scénarios.

Dans l'interface, la ligne « Rendement et besoin en eau » de la partie 2 (Sans projet › Paramètres des cultures) renvoie à OPTIRRIG.
Seuls les prix de vente et les charges opérationnelles y sont détaillés : le reste vient des abaques.

## 2. Ce qui existe : un abaque provisoire au format visé

`donnees/abaques/garonne_amont/cropwat_garonne_amont.csv` (9 072 lignes), produit par le package R CropWat (INRAE G-EAU,
FAO-56/33) avec `outils/cropwat_abaque.R` et `outils/abaque_construire.py`. Il a **déjà la forme attendue des abaques OPTIRRIG** :

| Colonne | Valeurs actuelles (Garonne Amont) | Rôle |
|---|---|---|
| `culture` | mais_grain, mais_semence, mais_fourrage, soja, sorgho, tournesol | identifiant du référentiel des cultures |
| `pra` | 12 petites régions agricoles (09392 … 65146) | localisation |
| `sol` | superficiel (50 mm), moyen (100 mm), profond (175 mm) | réserve utile (fiche de cadrage OPTIRRIG) |
| `strategie` | pluvial, resilience, optimisee, confort | conduite de l'irrigation |
| `annee_type` | mediane, seche5, seche10 | type d'année (années sèches par PRA dans le `.meta.json`) |
| `calendrier` | C0 (sans restriction), C2, C3 | calendrier de restriction |
| `climat` | ref, H2, H3 | climat passé ou horizon futur |
| `volume_mm` | apport net à la parcelle | |
| `rendement` | t/ha | utilisé seulement s'il n'y a pas de `ymax.csv` |
| `rendement_relatif` | 0 à 1 | part du rendement maximal : c'est ce que donnent les abaques de l'INRAE |
| `source` | « CropWat (openmeteo), provisoire en attendant OPTIRRIG » | affichée dans l'application |

Lecture : `moteur/courbes.py` (`lire_abaques`, `courbe`). Pour une culture × PRA × sol × année × calendrier × climat, les quatre
couples (volume, rendement) sont classés par volume et réduits à leur **enveloppe concave croissante** ; le rendement est
interpolé entre eux. Repli : PRA voisine (signalé), puis calendrier C0, puis courbe à trois points (Y0, Ymax, V95).

**Ce que CropWat ne fait pas bien, et qu'on attend d'OPTIRRIG** : la réponse du rendement au stress (CropWat applique le
coefficient Ky de la FAO), les stratégies réellement pratiquées (aujourd'hui définies comme des seuils de déclenchement
CropWat), les dates de semis par PRA, et le climat futur (aujourd'hui, H2/H3 sont des corrections du climat passé).

### Rendements : relatif × maximal (décision du 08/12/2026)

L'INRAE fournira les **rendements maximaux** (Ymax) issus de ses simulations, et les abaques donnent un **potentiel de rendement
relatif** au rendement maximal. TERRITEAU lit donc :

- `ymax.csv` dans le dossier des abaques, colonnes `culture;pra;sol;ymax;source` (t/ha ; `pra` et `sol` peuvent être vides : la
  valeur vaut alors pour toutes les PRA ou tous les sols ; la plus précise l'emporte) ;
- la colonne `rendement_relatif` de l'abaque.

Rendement retenu = `rendement_relatif` × Ymax. Sans `ymax.csv`, la colonne `rendement` est lue telle quelle (abaque CropWat
actuel, Ymax du référentiel v3 : maïs grain 10,7 t/ha). Contrôle automatique dans `tests/test_annexe5_v3.py`.

## 3. Questions à poser à l'INRAE

1. **Clés** : OPTIRRIG peut-il livrer par PRA, ou seulement par zone climatique / maille SAFRAN ? Si c'est par maille, TERRITEAU
   agrège par sous-bassin (table de passage `cropwat/<id>_mailles_communes.csv`).
2. **Stratégies** : correspondance des noms (OPTIRRIG : pluviale, résilience, optimisée, abondance / confort ?). Quelle définition
   pour chacune (seuils, nombre de tours d'eau, dose) ? Laquelle représente la **pratique actuelle** des irrigants ?
3. **Années types** : OPTIRRIG livre-t-il l'année médiane et les quantiles 1 sur 5 et 1 sur 10, ou la série annuelle (préférable :
   TERRITEAU calculerait les quantiles lui-même, de façon cohérente avec le débit au point nodal) ?
4. **Climat futur** : quelles projections (DRIAS 2020, TRACC +2,7 °C / +4 °C), quels horizons (2030, 2050, 2070) ? Correspondance
   avec les trajectoires de TERRITEAU (`trajectoires_climat` : ref, H2, H3).
5. **Restrictions** : OPTIRRIG peut-il simuler un calendrier d'arrêtés sécheresse (date d'arrêt, réduction de 50 %) ? Sinon on garde
   C0 seul et TERRITEAU plafonne le volume.
6. **Cultures** : liste prioritaire (maïs grain, maïs semence, soja, sorgho, tournesol ; puis maïs fourrage, céréales à paille irriguées,
   légumes ?). Ymax : à quelle échelle (PRA, sol, maille) et pour quel climat (passé, horizons futurs) ? Le Ymax change-t-il
   avec le climat futur, ou seul le rendement relatif change-t-il ?
7. **Sols** : les trois classes de réserve utile conviennent-elles, ou OPTIRRIG utilise-t-il la RU de la BDGSF par maille ?
8. **Format et droits** : fichier CSV « long » (une ligne par combinaison et stratégie), licence de réutilisation, version citable
   (lot, date, DOI), droit de publier les abaques dans le dépôt public de TERRITEAU (ou seulement dans Grist, côté serveur).
9. **Incertitude** : OPTIRRIG peut-il donner un intervalle (quantiles sur les années) pour l'analyse de sensibilité ?

## 4. Étapes d'intégration

1. **Recevoir le fichier** et le déposer dans `donnees/abaques/<territoire>/optirrig_<lot>.csv` (ou le charger dans la table Grist
   `Abaques_OPTIRRIG`, déjà prévue : Culture, PRA, Sol, RU_mm, Climat, Annee_type, Calendrier_restriction, Strategie, Volume_mm,
   Rendement, Lot, Source). Le fichier CropWat est **conservé** (masqué, pas supprimé) pour la comparaison.
2. **Convertir** si besoin vers les colonnes du § 2 (petit script `outils/optirrig_convertir.py` à écrire selon le format reçu :
   noms des stratégies, codes des années, des climats et des cultures).
3. **Adapter la lecture** (`moteur/courbes.py`) :
   - lire la colonne `source` au lieu de l'étiquette fixe « abaque CropWat provisoire » ;
   - si les deux fichiers sont présents, donner la priorité à OPTIRRIG, combinaison par combinaison, et signaler les trous comblés par CropWat ;
   - si OPTIRRIG livre la série annuelle, calculer médiane, 1 sur 5 et 1 sur 10 (à ajouter à `abaque_construire.py`).
4. **Vérifier** : courbes concaves et croissantes, Ymax cohérent avec Agreste / Arvalis, besoin « pratique » proche des prélèvements
   déclarés (BNPE 2012-2024, désormais dans `donnees/prelevements/garonne_amont_bnpe_hubeau.json`). Lancer `tests/test_annexe5_v3.py`
   et `tests/test_cadres_climat.py`, puis comparer les VAN avant / après (tableau à consigner dans `AMELIORATIONS.md`).
5. **Afficher** : dans « Paramètres des cultures », la ligne de méthode indique le lot OPTIRRIG ; les gouttes des exploitations types
   (volume prélevé, produit) citent la source lue dans le fichier.
6. **Statut de validation** : les abaques arrivent « à vérifier » dans Grist ; la personne habilitée les passe « validé » après relecture.

## 5. Ce qu'il ne faut pas faire

- Ne pas mélanger, pour une même culture et une même PRA, des stratégies venant de CropWat et d'OPTIRRIG : la courbe doit être cohérente.
- Ne pas présenter les valeurs CropWat comme des valeurs OPTIRRIG : l'étiquette de source suit chaque ligne.
- Ne pas publier dans le dépôt public un fichier dont la licence ne le permet pas : dans ce cas, il reste dans Grist, lu côté serveur.
