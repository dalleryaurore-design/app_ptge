# -*- coding: utf-8 -*-
"""
Fichier de territoire du PTGE Garonne Amont (donnees/territoire_garonne_amont.json)
==================================================================================
Assemble, au schéma du démonstrateur (territoire_demo.json), les données réelles du périmètre :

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

    python outils/construire_territoire.py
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
A_VALIDER = "Repris du démonstrateur (valeur générique) : à valider pour Garonne Amont"

GROUPES_SB = [
    {"id": "montagne", "nom": "Montagne (Garonne et Neste amont, Salat, Lez)", "codes": ["O00", "O01", "O03", "O04", "O05"],
     "description": "Têtes de bassin pyrénéennes : élevage herbivore, estives ; irrigation quasi nulle."},
    {"id": "vallee", "nom": "Vallée de la Garonne (Neste → Arize)", "codes": ["O02", "O06", "O08"],
     "description": "Plaine et terrasses de la Garonne : grandes cultures irriguées par prélèvement en rivière et en nappe d'accompagnement."},
    {"id": "coteaux", "nom": "Coteaux (Arize, Louge, Nère)", "codes": ["O07", "O09"],
     "description": "Coteaux de Gascogne et du Volvestre : grandes cultures et polyculture-élevage, retenues collinaires et réalimentation."},
    {"id": "saint_martory", "nom": "Canal de Saint-Martory (Touch, Louge aval)", "codes": ["PGC230"],
     "description": "Périmètre de gestion collective 230 : irrigation desservie par le canal (Réseau 31) et ses prises."},
]

# Prix (€/t) : FranceAgriMer, moyenne olympique des cinq dernières campagnes (référentiel v3) ; charges
# opérationnelles : approvisionnements RICA grandes cultures Occitanie (moyenne 2021-2023-2024, €/ha) × indice de
# culture (ESTIMATION à valider avec la chambre d'agriculture).
INDICE_CHARGES = {"mais_grain": 1.6, "mais_fourrage": 1.4, "soja": 0.9, "sorgho": 0.9, "tournesol": 0.7, "ble": 1.0,
                  "prairie": 0.3}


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


def construire():
    import sys
    sys.path.insert(0, RACINE)
    from moteur import courbes

    demo = lire(os.path.join(DON, "territoire_demo.json"))
    typo = lire(os.path.join(DON, "typologie", "garonne_amont_typologie.json"))
    bnpe = lire(os.path.join(DON, "prelevements", "garonne_amont_bnpe_2018.json"))
    rica = lire(os.path.join(REF, "rica_occitanie.json"))
    v3 = lire(os.path.join(REF, "irrigation_v3.json"))
    perim = lire(os.path.join(DON, "perimetres", "garonne_amont.json"))
    ab = courbes.lire_abaques(os.path.join(DON, "abaques", "garonne_amont"))["strategie"]

    d = copy.deepcopy(demo)
    d["id"] = "garonne_amont"
    d["abaques"] = "garonne_amont"
    sbb = bnpe["sous_bassins"]
    aep = bnpe["perimetre"]["vol_aep"] / 1e6
    ind = bnpe["perimetre"]["vol_ind"] / 1e6
    sous_bassins = []
    for g in GROUPES_SB:
        sous_bassins.append({"id": g["id"], "nom": g["nom"], "description": g["description"], "codes": g["codes"],
                             "aep_mm3": round(sum(sbb.get(c, {}).get("vol_aep", 0) for c in g["codes"]) / 1e6, 2),
                             "irrigation_bnpe_2018_mm3": round(sum(sbb.get(c, {}).get("vol_irr", 0) for c in g["codes"]) / 1e6, 2)})
    code_vers_groupe = {c: g["id"] for g in GROUPES_SB for c in g["codes"]}

    # volume prélevable : réduction pondérée par les prélèvements BNPE 2018 des deux OUGC
    v_sm = sbb.get("PGC230", {}).get("vol_irr", 0.0)
    v_ga = bnpe["perimetre"]["vol_irr"] - v_sm
    red_ga = 1 - 48.212 / 63.60
    red_sm = 1 - 27.24 / 32.0
    red = (v_ga * red_ga + v_sm * red_sm) / (v_ga + v_sm)

    d["territoire"] = {
        "nom": "Garonne Amont",
        "avertissement": ("Données publiques assemblées pour l'analyse (RPG 2024, RA 2020, BNPE 2018, RICA Occitanie, "
                          "AUP 2024). Typologie et paramètres génériques à valider en comité ; courbes de réponse à "
                          "l'eau provisoires (CropWat) en attendant les abaques OPTIRRIG de l'INRAE."),
        "surface_km2": None, "structure_porteuse": "PTGE Garonne Amont (à préciser)",
        "ougc": "OUGC Garonne amont (Chambre d'agriculture 31) ; OUGC Canal de Saint-Martory (Réseau 31)",
        "etape_ptge": 3, "perimetre": perim["description"], "sous_bassins": sous_bassins,
        "volume_prelevable_actuel_mm3": round(bnpe["perimetre"]["vol_irr"] / 1e6, 2),
        "volume_prelevable_note": ("Prélèvements d'irrigation 2018 dans le périmètre (BNPE, OFB). L'AUP de l'OUGC "
                                   "Garonne amont (janvier 2024) porte sur un périmètre plus large que le PTGE : 63,60 "
                                   "Mm³ en 2024 → 48,21 Mm³ en 2027 en cours d'eau et nappe d'accompagnement ; "
                                   "Saint-Martory : 32 → 27,24 Mm³ à l'horizon 2031."),
        "reduction_reglementaire_pct": round(red * 100, 1),
        "reduction_note": (f"Moyenne des réductions des deux OUGC (Garonne amont −{red_ga * 100:.1f} %, Saint-Martory "
                           f"−{red_sm * 100:.1f} %) pondérée par les prélèvements BNPE 2018 du périmètre "
                           f"({v_ga / 1e6:.1f} et {v_sm / 1e6:.1f} Mm³)."),
        "aep_total_mm3": round(aep, 1), "industrie_mm3": round(ind, 1),
        "autres_usages": [
            {"usage": "Eau potable", "volume_mm3": round(aep, 1),
             "valeur": "BNPE 2018 ; comprend les prises de l'agglomération toulousaine situées dans le périmètre (à vérifier)"},
            {"usage": "Industrie", "volume_mm3": round(ind, 1), "valeur": "BNPE 2018"},
            {"usage": "Canaux", "volume_mm3": round(bnpe["perimetre"]["vol_can"] / 1e6, 1),
             "valeur": "BNPE 2018 (prises des canaux, dont Saint-Martory) : en grande partie restituées"}],
        "milieux": {"doe_m3s": None, "jours_sous_doe_actuel": 24,
                    "jours_sous_doe_note": ("DOE non tenu 22 à 26 jours par an à Valentine, Marquefave et Portet "
                                            "(2010-2018), fiches OUGC 2020"),
                    "masses_eau_etat_moyen_ou_mauvais": None, "zones_humides_ha": None},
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
        tr[0].update({"libelle": "Milieu de siècle (DRIAS RCP4.5, 2041-2070)", "facteur_besoin": h2[0], "facteur_y0": h2[1],
                      "facteur_ymax": 1.0, "disponibilite": 1.0})
        tr[1].update({"libelle": "Fin de siècle (DRIAS RCP4.5, 2071-2100)", "facteur_besoin": h3[0], "facteur_y0": h3[1],
                      "facteur_ymax": 1.0, "disponibilite": 1.0})
        tr[2].update({"libelle": "Stress (extrapolation ×1,5 des écarts de fin de siècle)",
                      "facteur_besoin": round(1 + (h3[0] - 1) * 1.5, 3), "facteur_y0": round(1 - (1 - h3[1]) * 1.5, 3),
                      "facteur_ymax": 1.0, "disponibilite": 1.0})
    d["trajectoires_climat"] = tr
    d["trajectoires_note"] = ("Rapports de l'abaque CropWat entre climats futurs (série observée × deltas mensuels DRIAS "
                              "ALADIN63_CNRM-CM5 RCP4.5) et climat de référence. La baisse de la ressource (Explore2) "
                              "n'est pas encore représentée : disponibilité = 1.")

    # cultures
    gc = rica["orientations"]["grandes_cultures"]
    appro_ha = sum(v["approvisionnement"] / v["sau"] for v in gc.values()) / len(gc) * 1000
    prix = {"mais_grain": "mais_grain", "soja": "soja", "sorgho": "sorgho", "tournesol": "tournesol", "ble": "ble"}
    cultures = {}
    for c, cu in demo["cultures"].items():
        if c not in INDICE_CHARGES:
            continue
        x = copy.deepcopy(cu)
        if c in prix:
            x["prix"] = float(v3["cultures"][prix[c]]["prix_vente"]["valeur"])
            x["source_prix"] = "FranceAgriMer, moyenne olympique 5 campagnes (référentiel v3)"
        else:
            x["prix"] = 150.0
            x["source_prix"] = "ESTIMATION à valider : prix de substitution du fourrage (t MS)"
        x["charges_ope"] = round(appro_ha * INDICE_CHARGES[c])
        x["source_charges"] = (f"RICA GC Occitanie (approvisionnements, {appro_ha:.0f} €/ha) × indice {INDICE_CHARGES[c]} "
                               "(ESTIMATION à valider)")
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

    d["eau"] = dict(demo["eau"], asa_part_volumetrique_m3=float(v3["acces"]["ASA"]["part_volumetrique"]["valeur"]),
                    asa_part_fixe_ha=float(v3["acces"]["ASA"]["part_fixe"]["valeur"]))
    d["eau_note"] = "Tarif ASA : référentiel v3 (Réussir 2026) ; tarif réel de Réseau 31 à obtenir."

    # filières : coopérative grandes cultures seulement (les autres filières du démonstrateur sont retirées)
    d["filieres"] = {"coop_gc": dict(demo["filieres"]["coop_gc"], source_seuil=A_VALIDER)}

    # types
    noms = {
        "T1": ("Grandes cultures irriguées de la vallée de la Garonne", "Vallée irriguée", "individuel",
               {"Enrouleur-canon": 0.6, "Pivot": 0.4}, "Pompage sur cours d'eau"),
        "T2": ("Grandes cultures irriguées du canal de Saint-Martory", "Saint-Martory", "asa",
               {"Enrouleur-canon": 0.5, "Pivot": 0.5}, "ASA"),
        "T3": ("Grandes cultures irriguées des coteaux", "Coteaux irrigués", "individuel",
               {"Enrouleur-canon": 0.9, "Pivot": 0.1}, "Retenue collinaire"),
        "T4": ("Polyculture-élevage avec maïs irrigué", "Polyculture-élevage", "individuel",
               {"Enrouleur-canon": 1.0}, "Pompage sur cours d'eau"),
        "T5": ("Grandes cultures en sec", "Grandes cultures sec", "aucun", {}, ""),
        "T6": ("Élevage herbivore de piémont et de montagne", "Élevage herbivore", "aucun", {}, ""),
    }
    types = []
    for t in typo["types"]:
        nom, court, acces, mat, src = noms[t["id"]]
        eff = sum(float(v3["equipement"][m]["efficience"]["valeur"]) * p for m, p in mat.items()) if mat else 0.85
        sbg = defaultdict(float)
        for c, p in t["sous_bassins"].items():
            sbg[code_vers_groupe.get(c, "coteaux")] += p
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
                    - t["irrigue"].get("mais_grain", 0) * (cultures["mais_grain"]["courbes"][t["sol"]][1] * cultures["mais_grain"]["prix"]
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
    d["enjeux"] = [{"id": "E1", "libelle": "Réduire le nombre de jours sous le débit d'objectif d'étiage (Valentine, Marquefave, Portet)",
                    "statut": "propose", "instance": ""},
                   {"id": "E2", "libelle": "Respecter la trajectoire de l'AUP 2024-2027 sans perte de viabilité des exploitations irrigantes",
                    "statut": "propose", "instance": ""},
                   {"id": "E3", "libelle": "Sécuriser l'eau potable de l'agglomération toulousaine", "statut": "propose", "instance": ""}]
    for h in d["hypotheses"]:
        if h["cle"] == "reduction_reglementaire_pct":
            h.update({"valeur": round(red * 100, 1), "statut": "locale",
                      "source": d["territoire"]["reduction_note"], "annee": 2024, "echelle": "Garonne Amont"})
        elif h["cle"] == "redevance_m3":
            h.update({"valeur": float(v3["redevance"]["cat2_superficielle"]["valeur"]) / 100, "statut": "nationale",
                      "source": "Agence de l'eau Adour-Garonne, délibération DL/CA/25-39 (catégorie 2, ZRE), 2,08 c€/m³"})
        elif h["cle"] == "prix_energie_m3":
            h.update({"valeur": float(v3["energie"]["prix_energie_m3"]["valeur"]), "source": "CGEDD et CGAAER (2020), référentiel v3"})
        elif h["cle"] == "typologie":
            h.update({"libelle": f"Typologie des exploitations ({len(d['types'])} types)", "valeur": f"{len(d['types'])} types",
                      "statut": "locale", "annee": 2020, "echelle": "Garonne Amont",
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
            h["valeur"] = cultures[h["cle"][5:]]["prix"]
            h["source"] = cultures[h["cle"][5:]]["source_prix"]
    d["hypotheses"] = [h for h in d["hypotheses"] if not h["cle"].startswith("prix.") or h["cle"][5:] in cultures]
    ajouter_programme(d)
    ajouter_horizons_climat(d)
    return d


def ajouter_horizons_climat(d):
    """Décisions Q4 et Q5 du 07/12/2026 : climat théorique « sans changement climatique » pour croiser chaque scénario,
    et horizons de programme 2031 et 2036 (fraction d'horizon interpolée entre 2030 et 2040)."""
    if not any(t["id"] == "sans_cc" for t in d["trajectoires_climat"]):
        d["trajectoires_climat"].append({"id": "sans_cc", "libelle": "Sans changement climatique (théorique, climat actuel prolongé)",
                                         "facteur_besoin": 1.0, "facteur_y0": 1.0, "facteur_ymax": 1.0, "disponibilite": 1.0})
    h = d["horizons"]
    pas = (h["2040"] - h["2030"]) / 10
    h["2031"], h["2036"] = round(h["2030"] + pas, 4), round(h["2030"] + 6 * pas, 4)
    d["horizons"] = dict(sorted(h.items()))


def ajouter_programme(d):
    """Programme d'actions adopté et point nodal de Marquefave (décisions Q1 et Q3 du 07/12/2026) : lus dans le livrable,
    fichier donnees/programmes/PTGE05009_ptga_2020.json ; dans Grist, tables Programme_actions et Bilans_hydrologiques."""
    d["programme_fichier"] = "PTGE05009_ptga_2020.json"
    d["hypotheses"] = [h for h in d["hypotheses"] if h["cle"] != "efficience_deficit_agricole"] + [{
        "cle": "efficience_deficit_agricole", "libelle": "Efficience d'une économie d'eau agricole sur le déficit à Marquefave",
        "categorie": "Eau", "valeur": 0.12, "unite": "", "statut": "locale",
        "source": "Eaucéa (2020), Analyse financière, économique et effets attendus du PTGA, p. 73 : 1 000 m³ prélevés en moins "
                  "réduisent le déficit de 70 à 170 m³ (7 % sous 17 Mm³ consommés, 17 % vers 30 Mm³) ; valeur centrale retenue",
        "annee": 2020, "echelle": "Garonne Amont (Marquefave)", "methode": "Modèle du PGE Garonne-Ariège (SMEAG), scénarios agricoles",
        "confiance": "moyenne", "min": 0.07, "max": 0.17}]


if __name__ == "__main__":
    d = construire()
    f = os.path.join(DON, "territoire_garonne_amont.json")
    json.dump(d, open(f, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f)
    print("réduction", d["territoire"]["reduction_reglementaire_pct"], "% ; VP", sum(t["nombre"] * t["v_attribue"] for t in d["types"]) / 1e6)
    for t in d["types"]:
        print(t["id"], t["nombre"], t["sol"], t["pra"], t["efficience"], t["irrigue"], t.get("atelier", {}).get("produit"))
    print(d["trajectoires_climat"])
