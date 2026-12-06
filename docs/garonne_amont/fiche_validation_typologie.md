# Typologie des exploitations du PTGE Garonne Amont – fiche de validation

*Proposition construite à partir de données publiques, à valider en atelier avec la chambre d'agriculture, les OUGC et les représentants des irrigants. Générée par `outils/construire_typologie.py` et `outils/construire_territoire.py`.*

## Construction

| Étape | Donnée | Fichier de l'appli |
|---|---|---|
| Surface irriguée par commune | RA 2020 (part irriguée, TACCT) × RPG 2024 ; secret statistique imputé | `donnees/ra2020/garonne_amont_irrigation.json` |
| Affectation aux types | sous-bassin (PGC 230 → T2 ; O02, O06, O08 → T1 ; autres → T3) et OTEX communale RA 2020 (élevage → part vers T4) | `donnees/referentiels/otex_communes_2020.csv` |
| Taille des exploitations | SAU, SAU irriguée, ETP des types régionaux d'irrigants (DRAAF Occitanie, RA 2020) | `donnees/referentiels/typologie_irrigantes_occitanie_2020.json` |
| Assolement irrigué | cultures d'été du RPG 2024 des communes du type | `donnees/rpg/garonne_amont_2024_communes.json` |
| Sol | réserve utile de la grille SAFRAN pondérée par la surface irriguée | `donnees/cropwat/garonne_amont_mailles.csv` |
| Volume attribué | prélèvements d'irrigation BNPE 2018 au prorata de la surface irriguée | `donnees/prelevements/garonne_amont_bnpe_2018.json` |
| Aides, charges de structure, annuités, UTA | RICA Occitanie 2021-2023-2024 (moyenne, ramenée à l'hectare) | `donnees/referentiels/rica_occitanie.json` |
| Résultat | fichier de territoire lu par le moteur | `donnees/typologie/garonne_amont_typologie.json`, `donnees/territoire_garonne_amont.json` |

## Les six types proposés

| Type | Nombre | SAU (ha) | Irrigué (ha) | Sol | Accès | Assolement irrigué (ha) | Volume BNPE (m³) | EBE simulé (€) | Revenu simulé (€) |
|---|---|---|---|---|---|---|---|---|---|
| **T1** Grandes cultures irriguées de la vallée de la Garonne | 69 | 119 | 46,7 | moyen | individuel (Pompage sur cours d'eau) | mais grain 41,4, soja 3,0, sorgho 2,3 | 79 800 | 23 385 | −6 115 |
| **T2** Grandes cultures irriguées du canal de Saint-Martory | 89 | 115 | 40,0 | profond | asa (ASA) | mais grain 30,8, soja 4,3, sorgho 4,9 | 69 000 | 8 715 | −19 785 |
| **T3** Grandes cultures irriguées des coteaux | 169 | 95 | 23,0 | moyen | individuel (Retenue collinaire) | mais grain 16,4, soja 3,7, sorgho 2,9 | 39 500 | 24 674 | 1 074 |
| **T4** Polyculture-élevage avec maïs irrigué | 24 | 114 | 27,4 | moyen | individuel (Pompage sur cours d'eau) | mais grain 13,7, mais fourrage 13,7 | 47 400 | 44 998 | 11 798 |
| **T5** Grandes cultures en sec | 226 | 113 | 0,0 | moyen | aucun  | – | 0 | 37 041 | 9 141 |
| **T6** Élevage herbivore de piémont et de montagne | 943 | 105 | 0,0 | superficiel | aucun  | – | 0 | 43 438 | 20 438 |

Contrôles : 11 314 ha irrigués répartis ; 19,47 Mm³ prélevés en 2018 (BNPE), soit 1 721 m³/ha ; terres labourables RPG 59 129 ha dont 33 663 ha chez les irrigants ; herbe 102 402 ha. Les estives collectives (groupe RPG 17) ne sont attribuées à aucun type. Part de la surface irriguée des communes d'élevage attribuée à T4 : 10,8 %.

EBE et revenu : année médiane, situation actuelle (2025), courbes CropWat provisoires, prix FranceAgriMer. Pour mémoire, l'EBE moyen RICA grandes cultures Occitanie est de 36 k€ en 2024, 44 k€ en 2023 et 63 k€ en 2021 et le RCAI de 8, 15 et 39 k€ : les revenus faibles ou négatifs des types irrigants reflètent ces années et le prix du maïs retenu (147 €/t).

## Questions à trancher en atelier

1. Le découpage en six types est-il le bon ? Faut-il séparer le maïs semence (absent du RPG comme culture distincte), les irrigants en nappe et en rivière dans la vallée, ou les petits irrigants de coteaux ?
2. Les règles d'affectation par sous-bassin et OTEX communale sont-elles acceptables, ou faut-il partir des déclarations OUGC (Gest'ea) par point de prélèvement ?
3. Matériel et accès : parts enrouleur / pivot, part des retenues collinaires en coteaux, tarif réel de Réseau 31 (Saint-Martory) au lieu du tarif ASA générique (180 €/ha + 0,13 €/m³).
4. Volume attribué : les volumes autorisés par l'OUGC (plan annuel de répartition) au lieu des prélèvements BNPE 2018.
5. Charges opérationnelles par culture : remplacer l'estimation (approvisionnements RICA × indice) par les références de la chambre d'agriculture.
6. Types d'élevage (T4, T6) : l'atelier animal est calé sur l'EBE RICA ; faut-il un atelier lait ?
7. Nombre d'exploitations : à confronter au RA 2020 (nombre d'exploitations par commune) et à la liste des irrigants de l'OUGC.
