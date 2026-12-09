# Ouvrir un autre PTGE dans TERRITEAU

La chaîne de données est commune ; ce qui est propre au territoire est dans `donnees/configurations/<id>.json`.
`<id>` est un identifiant court (ex. `garonne_amont`). Code du PTGE : celui de Gest'eau (ex. PTGE05009).

## 1. Données publiques (scripts paramétrés par `<id>`)

| Étape | Commande | Produit |
|---|---|---|
| Périmètre et communes (Gest'eau, Sandre) | `python outils/construire_perimetre.py <id>` | `perimetres/<id>.json`, `<id>_communes.csv` |
| Prélèvements 2018 (BNPE, OFB) | `python outils/recuperer_bnpe.py <id>` | `prelevements/<id>_bnpe_2018.json` |
| Prélèvements annuels (Hub'Eau) | `python outils/recuperer_bnpe_hubeau.py <id> 2012 2024` | `prelevements/<id>_bnpe_hubeau.json` |
| Assolement (RPG) | `python outils/recuperer_rpg.py <id> 2024` | `rpg/<id>_2024_communes.json` |
| Surfaces irriguées (RA 2020) | `python outils/integrer_ra2020.py <id> 2024` | `ra2020/<id>_irrigation.json` |
| Sols et mailles SAFRAN | `python outils/cropwat_preparer.py <id> <grille_safran.gpkg>` | `cropwat/<id>_mailles.csv` |
| Petites régions agricoles | `python outils/pra_preparer.py <id> <safran_grid_pra>` | `cropwat/<id>_communes_pra.csv` |
| Climat journalier | `python outils/climat.py <id> openmeteo 2003 2022` | `climat/<id>_openmeteo.csv` |
| Bilan hydrique et abaque (CropWat, R) | `Rscript outils/cropwat_lancer.R <id> openmeteo`, `Rscript outils/cropwat_abaque.R …`, `python outils/abaque_construire.py <id> openmeteo` | `abaques/<id>/` |
| Calendrier d'irrigation | `Rscript outils/cropwat_calendrier.R <id> openmeteo` | `cropwat/<id>_calendrier_irrigation.csv` |
| Typologie | `python outils/construire_typologie.py <id>` | `typologie/<id>_typologie.json` |

`python outils/construire_territoire.py <id>` liste les entrées manquantes avant de s'arrêter.

## 2. Configuration du territoire

Copier `donnees/configurations/garonne_amont.json` en `<id>.json` et adapter :

- `sous_bassins` : groupes de zones hydrographiques (codes BD Carthage) ou de périmètres de gestion collective ; part des retours d'irrigation à l'étiage ;
- `reduction.ougc` : chaque OUGC avec ses volumes prélevables actuel et cible (AUP) et les codes BNPE de son périmètre (`"reste"` pour le reste du territoire) ;
- `noms_types`, `enjeux`, `milieux` (DOE, jours sous le DOE), `programme_fichier` (programme d'actions dans `donnees/programmes/`), `part_mais_semence`.

## 3. Assemblage et compléments

```
python outils/construire_territoire.py <id>
python outils/complements_territoire.py <id>          # rendement maximal calé sur la SAA
python outils/efficience_point_nodal.py               # station et DOE du point nodal à adapter
```

Puis déclarer le territoire dans `moteur/scenario.py` (`TERRITOIRES`) et `outils/recenser_ptge.py` (`CALCULABLES`).

## Limites actuelles

- Typologie et RICA calés sur l'Occitanie (typologie DRAAF des irrigants 2020, RICA Occitanie) : pour une autre région, remplacer les référentiels régionaux.
- Les six types (T1 à T6) suivent la typologie DRAAF Occitanie : un autre territoire peut demander d'autres types.
- La station et le DOE du point nodal sont écrits dans `outils/efficience_point_nodal.py` (Marquefave, 25 m³/s).
- Les cibles de rendement de `complements_territoire.py` sont celles de l'Occitanie (SAA 2017-2021).
