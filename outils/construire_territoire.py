# -*- coding: utf-8 -*-
"""
Fichier de territoire d'un PTGE (donnees/territoire_<id>.json), ici Garonne Amont par défaut
==========================================================================================
Ce qui est propre au territoire (sous-bassins, OUGC et volumes prélevables, noms des types, enjeux, programme) est lu
dans donnees/configurations/<id>.json ; le reste de la chaîne est commun.
Assemble, au schéma du gabarit (territoire_gabarit.json), les données réelles du périmètre :

* périmètre, sous-bassins, eau potable, industrie et canaux : BNPE 2018 (OFB) ;
* volume prélevable et sa trajectoire : arrêté inter-préfectoral de l'AUP de l'OUGC Garonne amont (janvier 2024,
  n° 82-2024-01-03-00004) et OUGC Canal de Saint-Martory (Réseau 31) ;
* typologie : ``outils/construire_typologie.py`` (RPG, RA 2020, OTEX, BNPE, RICA, typologie DRAAF des irrigants) ;
* cultures : prix FranceAgriMer et rendements du référentiel app_cout_irrigation_v3 ; courbes rendement-volume de
  l'abaque CropWat (donnees/abaques/garonne_amont/) ;
* types d'années : abaque (déficit climatique avril-septembre par PRA), calendriers de restriction ;
* trajectoires climatiques : rapports H2/H3 de l'abaque (DRIAS ALADIN63_CNRM-CM5 RCP4.5, méthode des deltas).

Les éléments génériques (leviers, règles de répartition, collèges, marchés, intrants, structures, adaptation,
scénarios) sont repris du démonstrateur et marqués « à valider » : ils doivent être arrêtés avec le comité.

    python outils/construire_territoire.py [<id>]      (garonne_amont par défaut)
"""
from __future__ import annotations

import copy
import csv
import json
import os
from collections import defaultdict

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DON = os.path.join(RACINE, "donnees")
REF = os.path.join(DON, "referentiels")
A_VALIDER = "Repris du gabarit (valeur générique) : à valider pour le territoire"

GROUPES_SB = [
    {"id": "montagne", "nom": "Montagne (Garonne et Neste amont, Salat, Lez)", "codes": ["O00", "O01", "O03", "O04", "O05"],
     "description": "Têtes de bassin pyrénéennes : élevage herbivore, estives ; irrigation quasi nulle.",
     "part_retours_etiage": 0.4},
    {"id": "vallee", "nom": "Vallée de la Garonne (Neste → Arize)", "codes": ["O02", "O06", "O08"],
     "description": "Plaine et terrasses de la Garonne : grandes cultures irriguées par prélèvement en rivière et en nappe d'accompagnement.",
     "part_retours_etiage": 0.5},
    {"id": "coteaux", "nom": "Coteaux (Arize, Louge, Nère)", "codes": ["O07", "O09"],
     "description": "Coteaux de Gascogne et du Volvestre : grandes cultures et polyculture-élevage, retenues collinaires et réalimentation.",
     "part_retours_etiage": 0.2},
    {"id": "saint_martory", "nom": "Canal de Saint-Martory (Touch, Louge aval)", "codes": ["PGC230"],
     "description": "Périmètre de gestion collective 230 : irrigation desservie par le canal (Réseau 31) et ses prises.",
     "part_retours_etiage": 0.3},
]
# Part des retours d'irrigation (drainage, ruissellement, pertes non évaporées) qui rejoint le cours d'eau pendant la
# période d'étiage, selon le contexte hydrologique : rapide en plaine alluviale (nappe d'accompagnement connectée),
# lente ou captée en coteaux argileux (ruissellement vers les retenues, drainage tardif). ESTIMATION à valider avec
# les études HMUC / PGE Garonne-Ariège (SMEAG) et le BRGM.
SOURCE_RETOURS = ("ESTIMATION à valider (SMEAG, BRGM) : part des retours d'irrigation restituée au cours d'eau pendant l'étiage, "
                  "selon le contexte hydrologique du sous-bassin (nappe alluviale connectée en vallée, coteaux argileux).")

# Prix (€/t) : FranceAgriMer, prix payés aux producteurs, moyenne olympique 2020/21-2024/25 recalculée sur la série
# (donnees/referentiels/prix_franceagrimer.json ; le référentiel v3 donnait la campagne 2025/26 seule) ; charges
# opérationnelles : approvisionnements RICA grandes cultures Occitanie (moyenne 2021-2023-2024, €/ha) × indice de
# culture (ESTIMATION à valider avec la chambre d'agriculture).
INDICE_CHARGES = {"mais_grain": 1.6, "mais_fourrage": 1.4, "soja": 0.9, "sorgho": 0.9, "tournesol": 0.7, "ble": 1.0,
                  "prairie": 0.3}
# Indice de culture : rapport entre les charges opérationnelles (semences, engrais, phytosanitaires, hors irrigation) de la
# culture et celles du blé tendre, culture moyenne de l'échantillon RICA grandes cultures (indice 1). Le RICA ne publie que
# les approvisionnements de l'exploitation entière, pas par culture : l'indice les répartit. Repères pour l'expertise
# (charges €/ha, irrigation comprise ou non selon la source) :
REPERES_CHARGES = {
    "mais_grain": "CA Landes 2024 : maïs irrigué 1 138 €/ha (irrigation comprise), maïs sec 874 €/ha",
    "soja": "CA Landes 2024 : soja irrigué 854 €/ha (irrigation comprise), soja sec 633 €/ha",
    "tournesol": "Terres Inovia / CER France : 250 à 450 €/ha, 350 €/ha en moyenne",
    "sorgho": "Terres Inovia (sorgho grain) : proche du soja, à confirmer",
    "mais_fourrage": "Proche du maïs grain sans séchage ni récolte grain : à confirmer (Arvalis, CA Occitanie)",
    "prairie": "Prairie temporaire : semis amorti, fertilisation faible ; à confirmer",
    "ble": "Référence de l'indice (1)",
}
URL_REPERES_CHARGES = ("https://landes.chambres-agriculture.fr/fileadmin/user_upload/296_chambre_dagriculture_des_landes/"
                       "DOCUMENTS/informer/Gerer_entreprise/marges_brutes/2025_04_soja.pdf")
# Prix des fourrages (t MS) : maïs ensilage en silo et foin de prairie, barèmes des chambres d'agriculture 2024 (hors
# Occitanie, à confirmer avec la chambre régionale d'agriculture d'Occitanie)
PRIX_FOURRAGE = {
    "mais_fourrage": (130.0, "Chambres d'agriculture (2024), « Quel prix pour le maïs sur pied en 2024 » : 86 €/t MS sur pied "
                             "(75-97), 109 à 153 €/t MS rendu silo ; valeur retenue 130 €/t MS (silo). À confirmer CA Occitanie. "
                             "https://opera-connaissances.chambres-agriculture.fr/doc_num.php?explnum_id=216158"),
    "prairie": (125.0, "CA Hauts-de-France, barème 2024 des pailles et fourrages : foin de prairie 120 à 130 €/t MS (herbe sur "
                       "pied 40 à 50) ; Cantal 2024 : foin ≈ 100 €/t MS au champ ; valeur retenue 125 €/t MS. À confirmer "
                       "CA Occitanie. https://hautsdefrance.chambres-agriculture.fr/actualites/actualite/"
                       "prix-de-la-paille-et-des-fourrages-bareme-pour-lannee-2024"),
}
# Priorité d'irrigation (stratégie d'allocation « priorité par culture ») : le maïs fourrage passe d'abord, car il nourrit
# le troupeau (sécurité fourragère) ; les semences sous contrat auraient la même priorité. Modifiable par le comité.
PRIORITE = {"mais_fourrage": 1, "mais_semence": 1}
# Rendement observé du maïs grain irrigué (SAA Occitanie 2017-2021, 10,47 t/ha) : sert à retirer le maïs de vente du calage
# de l'atelier du type polyculture-élevage (le Ymax de l'abaque, calé plus haut, surestimerait ce maïs)
RDT_MAIS_IRRIGUE = 10.471


def lire(f):
    with open(f, encoding="utf-8") as h:
        return json.load(h)


def courbes_3pts(abaque, culture):
    """Paramètres (Y0, Ymax, V95) de repli par sol : moyenne des PRA de l'abaque, année médiane, sans restriction."""
    acc = defaultdict(lambda: defaultdict(list))
    for (cu, pra, sol, an, cal, cl), d in abaque.items():
        if cu == culture and an == "mediane" and cal == "C0" and cl == "ref" and "pluvial" in d:
            acc[sol]["y0"].append(d["pluvial"][1])
            best = max(d.values(), key=lambda x: x[1])
            acc[sol]["ymax"].append(best[1])
            acc[sol]["v"].append(max(best[0], 1.0))
    out = {}
    for sol in ("superficiel", "moyen", "profond"):
        a = acc.get(sol)
        if a:
            m = lambda k: sum(a[k]) / len(a[k])  # noqa: E731
            out[sol] = [round(m("y0"), 2), round(m("ymax"), 2), round(m("v"))]
    return out


def facteurs_climat(abaque, horizon):
    """Rapports H/ref de l'abaque (maïs grain, sol moyen, année médiane, C0, moyenne des PRA) : besoin (volume de
    la stratégie optimisée) et rendement pluvial."""
    fv, fy = [], []
    for (cu, pra, sol, an, cal, cl), d in abaque.items():
        if cu == "mais_grain" and sol == "moyen" and an == "mediane" and cal == "C0" and cl == horizon:
            r = abaque.get((cu, pra, sol, an, cal, "ref"))
            if r and "optimisee" in d and "optimisee" in r and r["optimisee"][0] > 0:
                fv.append(d["optimisee"][0] / r["optimisee"][0])
                fy.append(d["pluvial"][1] / r["pluvial"][1])
    if not fv:
        return None
    return round(sum(fv) / len(fv), 3), round(sum(fy) / len(fy), 3)


ENTREES = [   # fichiers à produire avant l'assemblage (dans l'ordre de la chaîne ; voir docs/OUVRIR_UN_PTGE.md)
    ("configurations/{id}.json", "configuration du territoire (copier celle de garonne_amont et l'adapter)"),
    ("perimetres/{id}.json", "python outils/construire_perimetre.py {id}"),
    ("prelevements/{id}_bnpe_2018.json", "python outils/recuperer_bnpe.py {id}"),
    ("prelevements/{id}_bnpe_hubeau.json", "python outils/recuperer_bnpe_hubeau.py {id} 2012 2024"),
    ("rpg/{id}_2024_communes.json", "python outils/recuperer_rpg.py {id} 2024"),
    ("ra2020/{id}_irrigation.json", "python outils/integrer_ra2020.py {id} 2024"),
    ("cropwat/{id}_mailles.csv", "python outils/cropwat_preparer.py {id} <grille_safran.gpkg>"),
    ("cropwat/{id}_communes_pra.csv", "python outils/pra_preparer.py {id} <safran_grid_pra>"),
    ("climat/{id}_openmeteo.csv", "python outils/climat.py {id} openmeteo 2003 2022"),
    ("abaques/{id}", "Rscript outils/cropwat_abaque.R {id} openmeteo puis python outils/abaque_construire.py {id} openmeteo"),
    ("typologie/{id}_typologie.json", "python outils/construire_typologie.py {id}"),
]


def entrees_manquantes(ident):
    return [(f.format(id=ident), c.format(id=ident)) for f, c in ENTREES if not os.path.exists(os.path.join(DON, f.format(id=ident)))]


def configuration(ident):
    return lire(os.path.join(DON, "configurations", f"{ident}.json"))


def construire(ident="garonne_amont"):
    import sys
    sys.path.insert(0, RACINE)
    from moteur import courbes

    cfg = configuration(ident)
    GROUPES_SB = cfg["sous_bassins"]
    demo = lire(os.path.join(DON, "territoire_gabarit.json"))
    typo = lire(os.path.join(DON, "typologie", f"{ident}_typologie.json"))
    bnpe = lire(os.path.join(DON, "prelevements", f"{ident}_bnpe_2018.json"))
    rica = lire(os.path.join(REF, "rica_occitanie.json"))
    v3 = lire(os.path.join(REF, "irrigation_v3.json"))
    perim = lire(os.path.join(DON, "perimetres", f"{ident}.json"))
    ab = courbes.lire_abaques(os.path.join(DON, "abaques", ident))["strategie"]

    d = copy.deepcopy(demo)
    d["id"] = ident
    d["abaques"] = ident
    sbb = bnpe["sous_bassins"]
    aep = bnpe["perimetre"]["vol_aep"] / 1e6
    ind = bnpe["perimetre"]["vol_ind"] / 1e6
    sous_bassins = []
    for g in GROUPES_SB:
        sous_bassins.append({"id": g["id"], "nom": g["nom"], "description": g["description"], "codes": g["codes"],
                             "part_retours_etiage": g["part_retours_etiage"], "source_retours": cfg.get("source_retours", SOURCE_RETOURS),
                             "aep_mm3": round(sum(sbb.get(c, {}).get("vol_aep", 0) for c in g["codes"]) / 1e6, 2),
                             "irrigation_bnpe_2018_mm3": round(sum(sbb.get(c, {}).get("vol_irr", 0) for c in g["codes"]) / 1e6, 2)})
    code_vers_groupe = {c: g["id"] for g in GROUPES_SB for c in g["codes"]}

    # volume prélevable : réduction de chaque OUGC (AUP), pondérée par ses prélèvements BNPE 2018 dans le périmètre
    ougc = cfg["reduction"]["ougc"]
    v_ougc = {}
    for o in ougc:
        if o["codes_bnpe"] != "reste":
            v_ougc[o["nom"]] = sum(sbb.get(c, {}).get("vol_irr", 0.0) for c in o["codes_bnpe"])
    for o in ougc:
        if o["codes_bnpe"] == "reste":
            v_ougc[o["nom"]] = bnpe["perimetre"]["vol_irr"] - sum(v_ougc.values())
    red_o = {o["nom"]: 1 - o["vp_cible_mm3"] / o["vp_actuel_mm3"] for o in ougc}
    red = sum(v_ougc[k] * red_o[k] for k in red_o) / (sum(v_ougc.values()) or 1.0)

    d["territoire"] = {
        "nom": cfg["nom"],
        "avertissement": ("Données publiques assemblées pour l'analyse (RPG 2024, RA 2020, BNPE 2018, RICA Occitanie, "
                          "AUP 2024). Typologie et paramètres génériques à valider en comité ; courbes de réponse à "
                          "l'eau provisoires (CropWat) en attendant les abaques OPTIRRIG de l'INRAE."),
        "surface_km2": None, "structure_porteuse": cfg["structure_porteuse"], "ougc": cfg["ougc"], "code_ptge": cfg.get("code_ptge"),
        "etape_ptge": cfg.get("etape_ptge", 3), "perimetre": perim["description"], "sous_bassins": sous_bassins,
        "agence_eau": cfg.get("agence_eau", "adour_garonne"),
        "volume_prelevable_actuel_mm3": round(bnpe["perimetre"]["vol_irr"] / 1e6, 2),
        "volume_prelevable_note": cfg["volume_prelevable_note"],
        "reduction_reglementaire_pct": round(red * 100, 1),
        "reduction_note": ("Moyenne des réductions des OUGC (" + ", ".join(f"{k} −{red_o[k] * 100:.1f} %" for k in red_o)
                           + ") pondérée par les prélèvements BNPE 2018 du périmètre ("
                           + " et ".join(f"{v_ougc[k] / 1e6:.1f}" for k in red_o) + " Mm³)."),
        "aep_total_mm3": round(aep, 1), "industrie_mm3": round(ind, 1),
        "autres_usages": [
            {"usage": "Eau potable", "volume_mm3": round(aep, 1),
             "valeur": cfg.get("note_aep", "BNPE 2018")},
            {"usage": "Industrie", "volume_mm3": round(ind, 1), "valeur": "BNPE 2018"},
            {"usage": "Canaux", "volume_mm3": round(bnpe["perimetre"]["vol_can"] / 1e6, 1),
             "valeur": "BNPE 2018 (prises des canaux, dont Saint-Martory) : en grande partie restituées"}],
        "milieux": cfg.get("milieux") or {"doe_m3s": None, "jours_sous_doe_actuel": None},
    }

    # années types : la courbe de l'abaque porte déjà le type d'année ; restrictions par calendrier
    d["annees_types"] = [
        {"id": "mediane", "libelle": "Année médiane", "poids": 0.8, "calendrier": "C0", "facteur_besoin": 1.0,
         "facteur_y0": 1.0, "facteur_ymax": 1.0, "disponibilite": 1.0, "fiabilite_retenue": 0.95},
        {"id": "seche5", "libelle": "Année sèche 1 sur 5", "poids": 0.1, "calendrier": "C2", "facteur_besoin": 1.0,
         "facteur_y0": 1.0, "facteur_ymax": 1.0, "disponibilite": 1.0, "fiabilite_retenue": 0.8},
        {"id": "seche10", "libelle": "Année sèche 1 sur 10", "poids": 0.1, "calendrier": "C3", "facteur_besoin": 1.0,
         "facteur_y0": 1.0, "facteur_ymax": 1.0, "disponibilite": 1.0, "fiabilite_retenue": 0.6}]
    d["annees_types_note"] = ("Années types par PRA d'après le déficit climatique avril-septembre (ET0 − P) 2003-2022 "
                              "(ERA5) : médiane ; sèche 1/5 = moyenne des années au-delà du 80e centile ; sèche 1/10 = "
                              "au-delà du 90e. Restrictions : aucune (C0), interdiction du 5 au 18 août (C2), arrêt au "
                              "1er août (C3) – calendriers provisoires, à caler sur les arrêtés sécheresse (VigiEau). "
                              "Fiabilité des retenues : valeurs génériques à valider.")

    h2, h3 = facteurs_climat(ab, "H2"), facteurs_climat(ab, "H3")
    tr = copy.deepcopy(demo["trajectoires_climat"])
    if h2 and h3:
        # Trajectoires par ancres (08/12/2026) : chaque horizon lit directement les courbes de l'abaque du climat
        # correspondant, culture × sol × PRA × type d'année (moteur/scenario.poids_climat, courbes.courbe). Les facteurs
        # globaux (maïs grain, sol moyen) ne servent plus qu'aux cultures hors abaque (blé, prairie), à l'horizon 2050.
        mi = lambda f, k: round(1 + (f - 1) * k, 3)  # noqa: E731
        tr[0].update({"libelle": "Réchauffement plus lent que la TRACC (test) : 2050 à mi-chemin du climat H2",
                      "ancres": {"2025": "ref", "2050": {"ref": 0.5, "H2": 0.5}, "2070": "H2"},
                      "facteur_besoin": mi(h2[0], 0.5), "facteur_y0": mi(h2[1], 0.5), "facteur_ymax": 1.0, "disponibilite": 1.0})
        tr[1].update({"libelle": "TRACC : +2 °C en 2030, +2,7 °C en 2050, +4 °C en 2100 (2050 = DRIAS H2, 2070 = DRIAS H3)",
                      "ancres": {"2025": "ref", "2050": "H2", "2070": "H3"},
                      "facteur_besoin": h2[0], "facteur_y0": h2[1], "facteur_ymax": 1.0, "disponibilite": 1.0})
        tr[2].update({"libelle": "Réchauffement plus rapide (test) : climat de fin de siècle (DRIAS H3) dès 2050",
                      "ancres": {"2025": "ref", "2050": "H3", "2070": "H3"},
                      "facteur_besoin": h3[0], "facteur_y0": h3[1], "facteur_ymax": 1.0, "disponibilite": 1.0})
    d["trajectoires_climat"] = tr
    d["tracc"] = {"niveaux_france_c": {"2030": 2.0, "2050": 2.7, "2100": 4.0},
                  "reference": "Préindustriel (1850-1900)",
                  "source": ("Arrêté et décret n° 2026-23 du 23 janvier 2026 fixant la trajectoire de réchauffement de référence "
                             "pour l'adaptation au changement climatique (TRACC), code de l'environnement"),
                  "url": "https://www.ecologie.gouv.fr/politiques-publiques/trajectoire-rechauffement-reference-ladaptation-changement-climatique-tracc"}
    d["trajectoires_note"] = ("Climats de l'abaque CropWat : « ref » = série observée 2003-2022 (ERA5), proche du climat actuel ; "
                              "« H2 » et « H3 » = même série corrigée des écarts mensuels DRIAS (ALADIN63_CNRM-CM5, RCP4.5) entre "
                              "2021-2050 et 2041-2070 (H2) ou 2071-2100 (H3). Correspondance retenue avec la TRACC : 2025 = ref, "
                              "2050 (+2,7 °C) = H2, 2070 (≈ +3,2 °C) = H3 ; entre deux ancres, les couples volume-rendement de "
                              "chaque stratégie sont interpolés linéairement. HYPOTHÈSE À REMPLACER par les projections DRIAS "
                              "par niveau de réchauffement de la TRACC (Météo-France, DRIAS-2020 et Explore2) dès qu'elles seront "
                              "dans l'abaque. Les facteurs globaux (maïs grain, sol moyen) ne servent qu'aux cultures hors abaque "
                              "(blé, prairie). La baisse de la ressource (Explore2) n'est pas encore représentée : disponibilité = 1.")

    # cultures
    gc = rica["orientations"]["grandes_cultures"]
    appro_ha = sum(v["approvisionnement"] / v["sau"] for v in gc.values()) / len(gc) * 1000
    prix = {"mais_grain": "mais_grain", "soja": "soja", "sorgho": "sorgho", "tournesol": "tournesol", "ble": "ble"}
    fam = lire(os.path.join(REF, "prix_franceagrimer.json"))
    cultures = {}
    for c, cu in demo["cultures"].items():
        if c not in INDICE_CHARGES:
            continue
        x = copy.deepcopy(cu)
        if c in prix:
            p = fam["cultures"][prix[c]]
            x["prix"] = float(p["moyenne_olympique"])
            x["prix_min"], x["prix_max"], x["prix_derniere_campagne"] = p["min"], p["max"], p["derniere_campagne"]
            x["source_prix"] = ("FranceAgriMer, prix moyens payés aux producteurs (France, fin de campagne), moyenne olympique "
                                f"2020/21-2024/25 ; 2025/26 : {p['derniere_campagne']:.0f} €/t (test de sensibilité)")
        else:
            x["prix"], x["source_prix"] = PRIX_FOURRAGE[c]
        x["charges_ope"] = round(appro_ha * INDICE_CHARGES[c])
        x["indice_charges"] = INDICE_CHARGES[c]
        x["source_charges"] = (f"RICA GC Occitanie (approvisionnements, {appro_ha:.0f} €/ha, moyenne de l'exploitation) × "
                               f"indice de culture {INDICE_CHARGES[c]} (rapport aux charges du blé ; ESTIMATION à valider). "
                               f"Repère : {REPERES_CHARGES.get(c, '')}")
        x["url_charges"] = URL_REPERES_CHARGES if c in ("mais_grain", "soja") else None
        x["priorite"] = PRIORITE.get(c, 0)
        c3 = courbes_3pts(ab, c)
        if c3:
            x["courbes"] = {s: c3.get(s, x["courbes"][s]) for s in x["courbes"]}
            x["source_courbes"] = "Abaque CropWat provisoire (moyenne des PRA) ; courbe par PRA lue dans l'abaque"
        else:
            x["source_courbes"] = A_VALIDER
        x["filiere"] = "coop_gc" if c in prix else None
        cultures[c] = x
    if "ble" in cultures:
        y = float(v3["cultures"]["ble"]["rdt_pluvial"]["valeur"]) / 10
        cultures["ble"]["courbes"] = {s: [round(y * f, 2), round(y * f, 2) + 0.01, 1] for s, f in
                                      (("superficiel", 0.85), ("moyen", 1.0), ("profond", 1.1))}
        cultures["ble"]["source_courbes"] = "Référentiel v3 (70 q/ha en sec, SGPE) ; ±15 % selon le sol (estimation) ; non irrigué"
    d["cultures"] = cultures

    d["eau"] = dict(demo["eau"], redevance_m3=float(v3["redevance"]["cat2_superficielle"]["valeur"]) / 100,
                    energie_m3=float(v3["energie"]["prix_energie_m3"]["valeur"]),
                    asa_part_volumetrique_m3=float(v3["acces"]["ASA"]["part_volumetrique"]["valeur"]),
                    asa_part_fixe_ha=float(v3["acces"]["ASA"]["part_fixe"]["valeur"]))
    d["eau_note"] = cfg.get("eau_note", "Tarif ASA : référentiel v3 (Réussir 2026) ; tarif réel à obtenir.")

    # filières : coopérative grandes cultures seulement (les autres filières du démonstrateur sont retirées)
    d["filieres"] = {"coop_gc": dict(demo["filieres"]["coop_gc"], source_seuil=A_VALIDER)}

    # types
    noms = {k: tuple(v) for k, v in cfg["noms_types"].items()}
    types = []
    for t in typo["types"]:
        nom, court, acces, mat, src = noms[t["id"]]
        eff = sum(float(v3["equipement"][m]["efficience"]["valeur"]) * p for m, p in mat.items()) if mat else 0.85
        sbg = defaultdict(float)
        for c, p in t["sous_bassins"].items():
            sbg[code_vers_groupe.get(c, cfg.get("sous_bassin_par_defaut", GROUPES_SB[-1]["id"]))] += p
        s = sum(sbg.values()) or 1.0
        x = {"id": t["id"], "nom": nom, "court": court, "sol": t["sol"], "pra": t["pra"], "acces": acces,
             "efficience": round(eff, 3), "materiel": mat, "source_eau": src, "zre": True, "acces_amorti": True,
             "sous_bassins": {k: round(v / s, 3) for k, v in sbg.items()}, "nombre": int(t["n_calcule"]),
             "irrigue": t["irrigue"], "pluvial": t["pluvial"], "v_attribue": t["v_attribue"],
             "taux_conso_hist": 1.0, "charges_structure": t["charges_structure"], "aides": t["aides"],
             "annuites": t["annuites"], "uta": round(t["uta"], 2), "uta_familiale": round(min(t["uta"], 1.2), 2),
             "salaries": round(max(t["uta"] - 1.2, 0), 2), "modele_regional": t["modele_regional"],
             "statut": "proposition à valider"}
        if t["id"] in ("T4", "T6"):
            orient = "polyculture_polyelevage" if t["id"] == "T4" else "bovins_viande"
            r = rica["orientations"][orient]
            ebe_cible = sum(v["ebe"] / v["sau"] for v in r.values()) / len(r) * 1000 * t["sau"]
            # fourrage autoconsommé : production de l'année médiane rachetée par l'atelier au prix de substitution
            fourrage = 0.0
            for c, ha in list(t["pluvial"].items()) + list(t["irrigue"].items()):
                if c in ("prairie", "mais_fourrage"):
                    y0, ymax, _ = cultures[c]["courbes"][t["sol"]]
                    fourrage += ha * (ymax if c in t["irrigue"] else y0)
            ch_ope_fourrage = sum(ha * cultures[c]["charges_ope"] for c, ha in list(t["pluvial"].items()) + list(t["irrigue"].items())
                                  if c in ("prairie", "mais_fourrage"))
            produit = ebe_cible - t["aides"] + t["charges_structure"] + ch_ope_fourrage
            x["atelier"] = {"libelle": "Atelier bovins (calé sur l'EBE RICA)", "produit": round(produit, -2),
                            "charges": 0.0, "besoin_fourrage_t": round(fourrage),
                            "note": (f"Produit net de l'atelier calé pour que l'EBE de l'année médiane égale l'EBE RICA "
                                     f"Occitanie {orient.replace('_', ' ')} (moyenne 2021-2023-2024, ramenée à la SAU)")}
            # les cultures de vente des types d'élevage sont déjà dans le calage : on ne retient que le fourrage
            x["pluvial"] = {k: v for k, v in t["pluvial"].items() if k in ("prairie",)}
            if t["id"] == "T4":
                x["pluvial"].update({k: v for k, v in t["pluvial"].items() if k != "prairie"})
                x["atelier"]["produit"] = round(produit - sum(
                    ha * (cultures[c]["courbes"][t["sol"]][0] * cultures[c]["prix"] - cultures[c]["charges_ope"])
                    for c, ha in t["pluvial"].items() if c != "prairie")
                    - t["irrigue"].get("mais_grain", 0) * (RDT_MAIS_IRRIGUE * cultures["mais_grain"]["prix"]
                                                           - cultures["mais_grain"]["charges_ope"]), -2)
        x["recit"] = (f"Type construit à partir des données publiques ({t['modele_regional']}) : {t['sau']:.0f} ha de SAU dont "
                      f"{t['irr_ha']:.0f} ha irrigués, sol {t['sol']} (RU {t.get('ru_mm') or '–'} mm). À valider en atelier.")
        types.append(x)
    d["types"] = types

    # génériques à valider
    for bloc in ("leviers", "regles_repartition", "colleges", "scenarios"):
        for x in d[bloc]:
            x["a_valider"] = A_VALIDER
    for k in ("marches", "intrants", "structures", "adaptations"):
        d[k + "_note"] = A_VALIDER
    d["enjeux"] = cfg.get("enjeux") or []
    for h in d["hypotheses"]:
        if h["cle"] == "reduction_reglementaire_pct":
            h.update({"valeur": round(red * 100, 1), "statut": "locale",
                      "source": d["territoire"]["reduction_note"], "annee": cfg["reduction"].get("annee", 2024), "echelle": cfg["nom"]})
        elif h["cle"] == "redevance_m3":
            h.update({"valeur": float(v3["redevance"]["cat2_superficielle"]["valeur"]) / 100, "statut": "nationale",
                      "source": "Agence de l'eau Adour-Garonne, délibération DL/CA/25-39 (catégorie 2, ZRE), 2,08 c€/m³"})
        elif h["cle"] == "prix_energie_m3":
            h.update({"valeur": float(v3["energie"]["prix_energie_m3"]["valeur"]),
                      "libelle": "Coût forfaitaire de l'énergie (repli, matériel sans consommation connue)",
                      "source": "CGEDD et CGAAER (2020), référentiel v3 ; remplacé par prix de l'électricité × kWh/m³ du matériel"})
        elif h["cle"] == "typologie":
            h.update({"libelle": f"Typologie des exploitations ({len(d['types'])} types)", "valeur": f"{len(d['types'])} types",
                      "statut": "locale", "annee": 2020, "echelle": cfg["nom"],
                      "source": "RA 2020 (OTEX communales, part irriguée), RICA Occitanie 2021-2024, RPG 2024, DRAAF Occitanie "
                                "(typologie des irrigants 2020) : outils/construire_typologie.py ; à valider en atelier",
                      "methode": "Classement des exploitations par OTEX communale, accès à l'eau et sol, calé sur les surfaces irriguées RA 2020"})
        elif h["cle"] == "courbes":
            h.update({"valeur": "abaque CropWat", "statut": "estimation", "annee": 2026, "echelle": "Culture × PRA × sol × année type",
                      "source": "Abaque provisoire CropWat (R) sur climat ERA5 2003-2022, 4 stratégies (pluviale, résilience, "
                                "optimisée, confort) : outils/abaque_construire.py ; remplacé par les abaques OPTIRRIG (INRAE) dès livraison",
                      "methode": "Couples (volume, rendement) par stratégie, enveloppe concave croissante, interpolation linéaire ; "
                                 "à défaut Y(V) = Y0 + (Ymax − Y0)(1 − e^(−kV)), k = ln 20 / V95"})
        elif h["cle"].startswith("prix.") and h["cle"][5:] in cultures:
            cu = cultures[h["cle"][5:]]
            h["valeur"] = cu["prix"]
            h["source"] = cu["source_prix"]
            if "prix_min" in cu:
                h.update({"min": cu["prix_min"], "max": cu["prix_max"], "statut": "nationale", "annee": 2025, "echelle": "France",
                          "methode": "Moyenne olympique 2020/21-2024/25 (sans la plus haute ni la plus basse)", "confiance": "moyenne"})
    d["hypotheses"] = [h for h in d["hypotheses"] if not h["cle"].startswith("prix.") or h["cle"][5:] in cultures]
    if "tournesol" in cultures and not any(h["cle"] == "prix.tournesol" for h in d["hypotheses"]):
        cu = cultures["tournesol"]
        d["hypotheses"].append({"cle": "prix.tournesol", "libelle": "Prix du tournesol", "categorie": "Prix", "valeur": cu["prix"],
                                "unite": "€/t", "statut": "nationale", "source": cu["source_prix"], "annee": 2025, "echelle": "France",
                                "methode": "Moyenne olympique 2020/21-2024/25 (sans la plus haute ni la plus basse)",
                                "confiance": "moyenne", "min": cu["prix_min"], "max": cu["prix_max"]})
    ajouter_programme(d, cfg)
    ajouter_horizons_climat(d)
    ajouter_cout_complet_eau(d)
    return d


def ajouter_cout_complet_eau(d):
    """Coût complet de l'eau dans le compte des types (demande du 08/12/2026) : hypothèses pour retirer des charges RICA
    l'irrigation de l'exploitation moyenne, et dispersion des revenus à l'intérieur d'un type."""
    nouvelles = [
        {"cle": "irrigation_rica_part_sau_gc", "libelle": "Part de la SAU irriguée de l'exploitation moyenne RICA grandes cultures",
         "categorie": "Eau", "valeur": 0.10, "unite": "", "statut": "estimation",
         "source": "ESTIMATION à valider : part irriguée de l'échantillon RICA grandes cultures Occitanie, à demander au SRISE "
                   "(DRAAF Occitanie). Sert à retirer des charges RICA l'irrigation déjà comptée (pas de double compte)",
         "annee": 2024, "echelle": "Occitanie", "methode": "Estimation", "confiance": "faible", "min": 0.05, "max": 0.20},
        {"cle": "irrigation_rica_part_sau_pcpe", "libelle": "Part de la SAU irriguée de l'exploitation moyenne RICA polyculture-élevage",
         "categorie": "Eau", "valeur": 0.05, "unite": "", "statut": "estimation",
         "source": "ESTIMATION à valider : à demander au SRISE (DRAAF Occitanie)", "annee": 2024, "echelle": "Occitanie",
         "methode": "Estimation", "confiance": "faible", "min": 0.02, "max": 0.10},
        {"cle": "prelevement_rica_m3_ha", "libelle": "Prélèvement moyen par hectare irrigué de l'exploitation moyenne RICA",
         "categorie": "Eau", "valeur": 1700.0, "unite": "m³/ha", "statut": "estimation",
         "source": "ESTIMATION à valider : ordre de grandeur BNPE et RA 2020 en Occitanie", "annee": 2020, "echelle": "Occitanie",
         "methode": "Estimation", "confiance": "faible", "min": 1200.0, "max": 2200.0},
        {"cle": "dispersion_revenu_type", "libelle": "Dispersion des revenus à l'intérieur d'un type (écart-type / EBE moyen)",
         "categorie": "Économie", "valeur": 0.5, "unite": "", "statut": "estimation",
         "source": "ESTIMATION à valider : écart entre quartiles du RICA par orientation (Agreste, SSP), à demander au SRISE. "
                   "Les exploitations d'un type ne passent pas toutes sous le seuil de revenu en même temps",
         "annee": 2024, "echelle": "Occitanie", "methode": "Loi normale autour du revenu moyen du type", "confiance": "faible",
         "min": 0.3, "max": 0.8},
    ]
    cles = {h["cle"] for h in nouvelles}
    d["hypotheses"] = [h for h in d["hypotheses"] if h["cle"] not in cles] + nouvelles


def ajouter_horizons_climat(d):
    """Décisions Q4 et Q5 du 07/12/2026 : climat théorique « sans changement climatique » pour croiser chaque scénario,
    et horizons de programme 2031 et 2036 (fraction d'horizon interpolée entre 2030 et 2040)."""
    if not any(t["id"] == "sans_cc" for t in d["trajectoires_climat"]):
        d["trajectoires_climat"].append({"id": "sans_cc", "libelle": "Sans changement climatique (théorique, climat actuel prolongé)",
                                         "ancres": {"2025": "ref"},
                                         "facteur_besoin": 1.0, "facteur_y0": 1.0, "facteur_ymax": 1.0, "disponibilite": 1.0})
    h = d["horizons"]
    pas = (h["2040"] - h["2030"]) / 10
    h["2031"], h["2036"] = round(h["2030"] + pas, 4), round(h["2030"] + 6 * pas, 4)
    d["horizons"] = dict(sorted(h.items()))


def ajouter_programme(d, cfg):
    """Programme d'actions adopté et point nodal de Marquefave (décisions Q1 et Q3 du 07/12/2026) : lus dans le livrable,
    fichier donnees/programmes/PTGE05009_ptga_2020.json ; dans Grist, tables Programme_actions et Bilans_hydrologiques."""
    if cfg.get("programme_fichier"):
        d["programme_fichier"] = cfg["programme_fichier"]
    v3 = lire(os.path.join(REF, "irrigation_v3.json"))
    e = v3["energie"].get("prix_electricite_kwh")
    if e:
        d["hypotheses"] = [h for h in d["hypotheses"] if h["cle"] != "prix_electricite_kwh"] + [{
            "cle": "prix_electricite_kwh", "libelle": "Prix de l'électricité (clients non résidentiels, hors TVA)",
            "categorie": "Eau", "valeur": float(e["valeur"]), "unite": "€/kWh", "statut": "nationale",
            "source": e["precision"], "url": e.get("url"), "annee": 2025, "echelle": "France",
            "methode": "Énergie par m³ = prix × kWh/m³ (pression du matériel + relevage du forage + remplissage pompé)",
            "confiance": "moyenne", "min": 0.15, "max": 0.27}]
    # efficience sur le déficit au point nodal : calculée (09/12/2026), plus reprise d'Eaucéa (comparaison seulement)
    import json as _json
    fx = os.path.join(DON, f"territoire_{d['id']}.json")   # valeurs calculées hors de ce script (efficience_point_nodal.py)
    gar = lire(fx) if os.path.exists(fx) else {}
    h_pt = [h for h in gar.get("hypotheses", []) if h["cle"] == "part_prelevements_jours_deficit"]
    d["hypotheses"] = [h for h in d["hypotheses"] if h["cle"] not in ("efficience_deficit_agricole", "part_prelevements_jours_deficit")] + h_pt
    amont = {s_["id"]: (s_.get("part_amont_point_nodal"), s_.get("source_amont")) for s_ in gar.get("territoire", {}).get("sous_bassins", [])}
    for s_ in d["territoire"].get("sous_bassins", []):
        if amont.get(s_["id"], (None,))[0] is not None:
            s_["part_amont_point_nodal"], s_["source_amont"] = amont[s_["id"]]


if __name__ == "__main__":
    import sys
    ident = sys.argv[1] if len(sys.argv) > 1 else "garonne_amont"   # python outils/construire_territoire.py <ident>
    manque = entrees_manquantes(ident)
    if manque:
        print(f"Entrées manquantes pour {ident} :")
        for f_, c_ in manque:
            print(f"  donnees/{f_}  ←  {c_}")
        sys.exit(1)
    cfg = configuration(ident)
    d = construire(ident)
    f = os.path.join(DON, f"territoire_{ident}.json")
    if os.path.exists(f):   # éléments ajoutés hors de ce script (livrables) : conservés
        ancien = lire(f)
        for k in ("livrables", "livrables_note"):
            if k in ancien:
                d[k] = ancien[k]
        # hypothèses ajoutées hors de ce script (emprunt du gestionnaire, élevage, etc.) : conservées
        cles = {h["cle"] for h in d["hypotheses"]}
        d["hypotheses"] += [h for h in ancien.get("hypotheses", []) if h["cle"] not in cles]
    import complements_territoire as CX   # décisions du 09/12/2026 (maïs semence)
    if cfg.get("part_mais_semence"):
        CX.PART_SEMENCE = cfg["part_mais_semence"]
        d = CX.ajouter_mais_semence(d)
    json.dump(d, open(f, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f)
    print(f"Ensuite : python outils/complements_territoire.py {ident} (rendement maximal), python outils/efficience_point_nodal.py, "
          f"et déclarer le territoire dans moteur/scenario.py (TERRITOIRES) et outils/recenser_ptge.py (CALCULABLES).")
    print("réduction", d["territoire"]["reduction_reglementaire_pct"], "% ; VP", sum(t["nombre"] * t["v_attribue"] for t in d["types"]) / 1e6)
    for t in d["types"]:
        print(t["id"], t["nombre"], t["sol"], t["pra"], t["efficience"], t["irrigue"], t.get("atelier", {}).get("produit"))
