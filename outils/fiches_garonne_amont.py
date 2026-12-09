# -*- coding: utf-8 -*-
"""
Fiche de validation de la typologie et comparaison avec l'étude Garonne Amont 2020
==================================================================================
Écrit, à partir des fichiers produits par la chaîne (typologie, territoire, résultats de référence) :

* ``docs/garonne_amont/fiche_validation_typologie.md`` : les six types proposés, leur construction et les
  questions à trancher en atelier ;
* ``docs/garonne_amont/comparaison_etude_2020.md`` : nos résultats confrontés, après coup, à l'étude Eaucéa 2020
  (« Cadrage global des enjeux socio-économiques du PTGA », novembre 2020). L'étude ne sert qu'à la comparaison :
  aucune de ses valeurs n'entre dans le calcul.

    python outils/fiches_garonne_amont.py
"""
from __future__ import annotations

import json
import os

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DON = os.path.join(RACINE, "donnees")
DEST = os.path.join(RACINE, "docs", "garonne_amont")


def n(v, d=0):
    if v is None:
        return "–"
    return f"{v:,.{d}f}".replace(",", " ").replace(".", ",").replace("-", "−")


def lire(*p):
    with open(os.path.join(DON, *p), encoding="utf-8") as f:
        return json.load(f)


def fiche_typologie(terr, typo, res):
    act = res["actuel"]["annees"]["mediane"]["types"]
    L = ["# Typologie des exploitations du PTGE Garonne Amont – fiche de validation", "",
         "*Proposition construite à partir de données publiques, à valider en atelier avec la chambre d'agriculture, "
         "les OUGC et les représentants des irrigants. Générée par `outils/construire_typologie.py` et "
         "`outils/construire_territoire.py`.*", "",
         "## Construction", "",
         "| Étape | Donnée | Fichier de l'appli |", "|---|---|---|",
         "| Surface irriguée par commune | RA 2020 (part irriguée, TACCT) × RPG 2024 ; secret statistique imputé | `donnees/ra2020/garonne_amont_irrigation.json` |",
         "| Affectation aux types | sous-bassin (PGC 230 → T2 ; O02, O06, O08 → T1 ; autres → T3) et OTEX communale RA 2020 (élevage → part vers T4) | `donnees/referentiels/otex_communes_2020.csv` |",
         "| Taille des exploitations | SAU, SAU irriguée, ETP des types régionaux d'irrigants (DRAAF Occitanie, RA 2020) | `donnees/referentiels/typologie_irrigantes_occitanie_2020.json` |",
         "| Assolement irrigué | cultures d'été du RPG 2024 des communes du type | `donnees/rpg/garonne_amont_2024_communes.json` |",
         "| Sol | réserve utile de la grille SAFRAN pondérée par la surface irriguée | `donnees/cropwat/garonne_amont_mailles.csv` |",
         "| Volume attribué | prélèvements d'irrigation BNPE 2018 au prorata de la surface irriguée | `donnees/prelevements/garonne_amont_bnpe_2018.json` |",
         "| Aides, charges de structure, annuités, UTA | RICA Occitanie 2021-2023-2024 (moyenne, ramenée à l'hectare) | `donnees/referentiels/rica_occitanie.json` |",
         "| Résultat | fichier de territoire lu par le moteur | `donnees/typologie/garonne_amont_typologie.json`, `donnees/territoire_garonne_amont.json` |",
         "", "## Les six types proposés", "",
         "| Type | Nombre | SAU (ha) | Irrigué (ha) | Sol | Accès | Assolement irrigué (ha) | Volume BNPE (m³) | EBE simulé (€) | Revenu simulé (€) |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    for t in terr["types"]:
        a = act[t["id"]]
        irr = ", ".join(f"{k.replace('_', ' ')} {n(v, 1)}" for k, v in t["irrigue"].items()) or "–"
        L.append(f"| **{t['id']}** {t['nom']} | {t['nombre']} | {n(sum(t['irrigue'].values()) + sum(t['pluvial'].values()))} | "
                 f"{n(sum(t['irrigue'].values()), 1)} | {t['sol']} | {t['acces']} {('(' + t['source_eau'] + ')') if t['source_eau'] else ''} | {irr} | "
                 f"{n(t['v_attribue'])} | {n(a['ebe'])} | {n(a['revenu'])} |")
    c = typo["controle"]
    L += ["", f"Contrôles : {n(c['surface_irriguee_ha'])} ha irrigués répartis ; {n(c['volume_bnpe_2018_m3'] / 1e6, 2)} Mm³ "
          f"prélevés en 2018 (BNPE), soit {n(c['prelevement_moyen_m3_ha'])} m³/ha ; terres labourables RPG "
          f"{n(c['terres_labourables_rpg_ha'])} ha dont {n(c['labours_irrigants_ha'])} ha chez les irrigants ; "
          f"herbe {n(c['herbe_rpg_ha'])} ha. Les estives collectives (groupe RPG 17) ne sont attribuées à aucun type. "
          f"Part de la surface irriguée des communes d'élevage attribuée à T4 : {n(c['part_t4_communes_elevage'] * 100, 1)} %.",
          "", "EBE et revenu : année médiane, situation actuelle (2025), courbes CropWat provisoires, prix FranceAgriMer. "
          "Pour mémoire, l'EBE moyen RICA grandes cultures Occitanie est de 36 k€ en 2024, 44 k€ en 2023 et 63 k€ en 2021 "
          "et le RCAI de 8, 15 et 39 k€ : les revenus faibles ou négatifs des types irrigants reflètent ces années et le "
          "prix du maïs retenu (147 €/t).",
          "", "## Questions à trancher en atelier", "",
          "1. Le découpage en six types est-il le bon ? Faut-il séparer le maïs semence (absent du RPG comme culture distincte), "
          "les irrigants en nappe et en rivière dans la vallée, ou les petits irrigants de coteaux ?",
          "2. Les règles d'affectation par sous-bassin et OTEX communale sont-elles acceptables, ou faut-il partir des "
          "déclarations OUGC (Gest'ea) par point de prélèvement ?",
          "3. Matériel et accès : parts enrouleur / pivot, part des retenues collinaires en coteaux, tarif réel de Réseau 31 "
          "(Saint-Martory) au lieu du tarif ASA générique (180 €/ha + 0,13 €/m³).",
          "4. Volume attribué : les volumes autorisés par l'OUGC (plan annuel de répartition) au lieu des prélèvements BNPE 2018.",
          "5. Charges opérationnelles par culture : remplacer l'estimation (approvisionnements RICA × indice) par les "
          "références de la chambre d'agriculture.",
          "6. Types d'élevage (T4, T6) : l'atelier animal est calé sur l'EBE RICA ; faut-il un atelier lait ?",
          "7. Nombre d'exploitations : à confronter au RA 2020 (nombre d'exploitations par commune) et à la liste des "
          "irrigants de l'OUGC."]
    return "\n".join(L)


def comparaison(terr, typo, res):
    a, f = res["actuel"], res["S0_2050"]
    c = typo["controle"]
    comptes = {k: v["compte"] for k, v in a["annees"]["mediane"]["types"].items() if v["compte"]}
    t1 = comptes.get("T1")
    L = ["# Garonne Amont : nos résultats comparés à l'étude 2020", "",
         "*L'étude Eaucéa de novembre 2020 (« Cadrage global des enjeux socio-économiques du Projet de Territoire Garonne "
         "Amont », `Irrigation/ptge/Garonne-Amont-2020_Analyse-financiere-economique-et-effets-attendus.pdf`) n'a servi "
         "à aucune hypothèse. Elle est lue ici après coup, pour comparaison. Générée par `outils/fiches_garonne_amont.py`.*", "",
         "| Grandeur | Notre analyse | Étude 2020 | Lecture |", "|---|---|---|---|",
         f"| Surface irriguée | {n(c['surface_irriguee_ha'])} ha (RA 2020 × RPG 2024, secret imputé) | 11 558 ha (RGA 2010) ; 12 602 ha (DRAAF 2016) | Ordres de grandeur cohérents ; sources et années différentes. |",
         f"| Prélèvements d'irrigation | {n(c['volume_bnpe_2018_m3'] / 1e6, 1)} Mm³ en 2018 (BNPE, périmètre élargi à Saint-Martory) | 23 Mm³ (strict) à 34 Mm³ (élargi), moyennes 2003-2016 ; 21,5 / 30 Mm³ en 2016 | Une seule année (printemps 2018 pluvieux dans le Sud-Ouest, à vérifier sur la série) : une série BNPE pluriannuelle est nécessaire. |",
         f"| Prélèvement par hectare | {n(c['prelevement_moyen_m3_ha'])} m³/ha prélevés | 2 200 m³/ha (besoin théorique du maïs) | Notre valeur est observée ; la leur est une norme. |",
         f"| Besoin brut pour une conduite optimisée (V95) | {n(a['esp']['besoin_v95'] / 1e6, 1)} Mm³ aujourd'hui, {n(f['esp']['besoin_v95'] / 1e6, 1)} Mm³ en 2050 (CropWat provisoire, efficience du matériel) | ≈ 25 Mm³ (surfaces DRAAF 2016 × besoin théorique) | Notre besoin est celui d'une irrigation sans stress : il dépasse nettement les prélèvements observés (sous-irrigation, quotas, maïs non irrigué à pleine dose). À recaler avec OPTIRRIG. |",
         f"| Volume pour l'agriculture en 2050 | {n(f['esp']['attribue'] / 1e6, 1)} Mm³ (BNPE 2018 − {n(terr['territoire']['reduction_reglementaire_pct'], 1)} %, trajectoire de l'AUP 2024-2027) | non chiffré ; déficit de 13,2 Mm³ à Marquefave 1 an sur 5, jusqu'à ≈ 40 Mm³ en 2030 | L'étude raisonne en déficit au point nodal ; nous en volume prélevable. Les deux ne sont pas additionnables. |",
         f"| Coût de l'irrigation du maïs | {n(t1['par_ha']) if t1 else '–'} €/ha irrigué (T1 : énergie 7 c€/m³, matériel neuf subventionné à 40 %, ouvrage amorti) ; 320 à 570 €/ha selon le type | 300 à 500 €/ha (dire d'expert CD31) ; amortissement 310 €/ha, énergie 0,11 €/m³, redevances 37-52 €/ha | Notre énergie (CGEDD 2020) est plus basse ; leur amortissement ne déduit pas d'aide. |",
         f"| Gain de rendement du maïs | {n(t1['gain_t'] / t1['irr_ha'] * 10, 1) if t1 else '–'} q/ha en moyenne sur l'assolement irrigué de T1 (année médiane) | 28 q/ha (Agreste, 3 départements) | Proches. |",
         f"| Prix d'équilibre du maïs | {n(t1['seuil_prix']) if t1 else '–'} €/t (T1), {n(comptes['T2']['seuil_prix']) if 'T2' in comptes else '–'} €/t (T2, réseau collectif) | 215 €/t | Écart dû surtout au coût du matériel et de l'énergie ; avec un ouvrage à amortir ou sans aide, nos seuils montent (voir le compte « sans subvention » de chaque type). |",
         f"| Exploitations sous le seuil de revenu | {n(a['esp']['nb_sous_seuil'])} aujourd'hui, {n(f['esp']['nb_sous_seuil'])} en 2050 (référence S0) | non chiffré | Indicateur propre au guide INRAE. |",
         "| Coût du programme d'actions | non encore chiffré dans l'appli (leviers génériques à adapter) | 14,5 à 18,5 M€ sur 5 ans (32 fiches-actions) | À intégrer : leviers de Garonne Amont (pilotage, matériel, retenues, recharge, zones humides). |",
         "", "## Ce que la comparaison apprend", "",
         "* Les **surfaces irriguées** et le **gain de rendement du maïs** sont cohérents entre les deux analyses, malgré des sources différentes.",
         "* Les **volumes** diffèrent : l'année 2018 de la BNPE est basse par rapport à la moyenne 2003-2016 de l'étude. Il faut une série BNPE 2012-2022 ou les volumes de l'OUGC avant de conclure.",
         "* Le **besoin** de l'abaque CropWat (stratégie optimisée) est supérieur aux prélèvements réels : les irrigants apportent moins qu'une conduite sans stress. C'est exactement ce que les abaques OPTIRRIG (stratégies résilience / optimisée / confort) doivent permettre de représenter.",
         "* Le **coût de l'irrigation** et le **seuil de rentabilité** dépendent surtout de deux hypothèses : matériel déjà amorti ou non, et prix de l'énergie. L'étude 2020 retient des coûts plus élevés, d'où un seuil de 215 €/t ; les deux doivent être discutés en atelier avec des références locales.",
         "* L'étude 2020 ne simule pas les exploitations : notre analyse ajoute la répartition par type, le revenu, la viabilité et les effets de la baisse du volume prélevable."]
    return "\n".join(L)


if __name__ == "__main__":
    terr = lire("territoire_garonne_amont.json")
    typo = lire("typologie", "garonne_amont_typologie.json")
    res = lire("resultats", "garonne_amont_reference.json")
    os.makedirs(DEST, exist_ok=True)
    # la comparaison à l'étude Eaucéa 2020 (comparaison_etude_2020.md) a été retirée le 09/12/2026 avec les livrables ;
    # la fonction comparaison() reste disponible pour la régénérer si besoin
    for nom, txt in (("fiche_validation_typologie.md", fiche_typologie(terr, typo, res)),):
        with open(os.path.join(DEST, nom), "w", encoding="utf-8") as f:
            f.write(txt + "\n")
        print(os.path.join(DEST, nom))
