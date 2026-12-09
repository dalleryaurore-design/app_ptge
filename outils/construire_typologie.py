# -*- coding: utf-8 -*-
"""
Typologie des exploitations du PTGE Garonne Amont (proposition à faire valider)
==============================================================================
Construit six types d'exploitations à partir de données publiques, sans reprendre les hypothèses de l'étude
Eaucéa 2020 (qui ne sert qu'à la comparaison, après coup) :

=====================  ===========================================================================================
Donnée                 Source (fichier de l'appli)
=====================  ===========================================================================================
Communes, sous-bassins Sandre BD Carthage + PGC 230 (donnees/perimetres/garonne_amont_communes.csv)
PRA                    Grille SAFRAN-PRA, DRAAF PACA SRISE (donnees/cropwat/garonne_amont_communes_pra.csv)
OTEX communale 2020    RA 2020, jeu TACCT « OTEX dominante » (donnees/referentiels/otex_communes_2020.csv)
Assolement 2024        RPG 2024 IGN/ASP (donnees/rpg/garonne_amont_2024_communes.json)
Surface irriguée       RA 2020, part irriguée TACCT × RPG (donnees/ra2020/garonne_amont_irrigation.json)
Volumes prélevés 2018  BNPE / OFB (donnees/prelevements/garonne_amont_bnpe_2018.json)
Réserve utile          Grille SAFRAN (donnees/cropwat/garonne_amont_mailles.csv, colonne ru_mm)
Structure des types    DRAAF Occitanie, L'Essentiel n° 1, janvier 2024, « Typologie des exploitations
irrigantes »           irrigantes – RA 2020 » (SAU, SAU irriguée, ETP par type) (donnees/referentiels/
                       typologie_irrigantes_occitanie_2020.json)
Résultats économiques  RICA Occitanie 2021, 2023, 2024 (DRAAF Occitanie, SRISET) (donnees/referentiels/
                       rica_occitanie.json)
Coûts de l'irrigation  Référentiel app_cout_irrigation_v3 (donnees/referentiels/irrigation_v3.json)
=====================  ===========================================================================================

Règles d'affectation (à valider en atelier) :
* surface irriguée d'une commune → T2 si la commune est dans le périmètre de gestion collective 230 (canal de
  Saint-Martory) ; sinon T1 dans la vallée de la Garonne (sous-bassins O02, O06, O08) ; sinon T3 (coteaux : Arize,
  Louge, Nère). Dans les communes dont l'OTEX dominante est d'élevage ou de polyculture-élevage, une part est
  attribuée au type T4, calée pour que T4 pèse dans le périmètre ce que pèsent les exploitations « maïs grain et
  fourrages » dans la surface irriguée en maïs d'Occitanie (5,8 %, RA 2020) ;
* nombre d'exploitations irrigantes = surface irriguée du type / surface irriguée moyenne d'une exploitation du
  type régional correspondant (RA 2020 Occitanie) ;
* terres labourables restantes (RPG) → T5 (grandes cultures en sec) ; prairies et fourrages restants → T6
  (élevage herbivore) ; les estives et landes collectives (groupe RPG 17) ne sont pas affectées à des exploitations ;
* classe de sol du type = réserve utile moyenne pondérée par la surface irriguée (< 75 mm superficiel,
  75 à 125 mm moyen, > 125 mm profond) ;
* résultats économiques (aides, charges de structure, annuités, UTA) = moyenne RICA Occitanie 2021, 2023, 2024 de
  l'orientation correspondante, rapportée à l'hectare puis à la SAU du type.

    python outils/construire_typologie.py
"""
from __future__ import annotations

import csv
import json
import os
from collections import Counter, defaultdict

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DON = os.path.join(RACINE, "donnees")
REF = os.path.join(DON, "referentiels")

ELEVAGE = ("Polyculture", "Bovin", "Ovins", "Porcins", "Equidés", "Équidés")
VALLEE = ("O02", "O06", "O08")
LABOURS = [str(g) for g in range(1, 16)] + ["24", "28"]
HERBE = ["16", "18", "19"]


def lire_csv(f, **kw):
    with open(f, encoding="utf-8") as h:
        return list(csv.DictReader(h, delimiter=";", **kw))


def charger(ident="garonne_amont", annee_rpg=2024):
    com = {r["code"]: r for r in lire_csv(os.path.join(DON, "perimetres", f"{ident}_communes.csv"))}
    pra = defaultdict(list)
    for r in lire_csv(os.path.join(DON, "cropwat", f"{ident}_communes_pra.csv")):
        pra[r["code"]].append((float(r["part_pra"]), r["pra"], r["pra_lib"]))
    otex = {r["code"]: r["otex"] for r in lire_csv(os.path.join(REF, "otex_communes_2020.csv"))}
    rpg = json.load(open(os.path.join(DON, "rpg", f"{ident}_{annee_rpg}_communes.json"), encoding="utf-8"))["donnees"]
    ra = json.load(open(os.path.join(DON, "ra2020", f"{ident}_irrigation.json"), encoding="utf-8"))["communes"]
    mailles = {r["id_maille"]: float(r["ru_mm"]) for r in lire_csv(os.path.join(DON, "cropwat", f"{ident}_mailles.csv"))}
    ru = defaultdict(lambda: [0.0, 0.0])
    for r in lire_csv(os.path.join(DON, "cropwat", f"{ident}_mailles_communes.csv")):
        if r["id_maille"] in mailles:
            w = float(r["surf_ha"])
            ru[r["code"]][0] += w * mailles[r["id_maille"]]
            ru[r["code"]][1] += w
    ru = {c: a / b for c, (a, b) in ru.items() if b > 0}
    bnpe = json.load(open(os.path.join(DON, "prelevements", f"{ident}_bnpe_2018.json"), encoding="utf-8"))
    typo = json.load(open(os.path.join(REF, "typologie_irrigantes_occitanie_2020.json"), encoding="utf-8"))
    rica = json.load(open(os.path.join(REF, "rica_occitanie.json"), encoding="utf-8"))
    return com, pra, otex, rpg, ra, ru, bnpe, typo, rica


def classe_sol(ru_mm):
    return "superficiel" if ru_mm < 75 else ("moyen" if ru_mm <= 125 else "profond")


REGLES_DEFAUT = {"T2": ["PGC230"], "T1": list(VALLEE)}   # Garonne Amont ; sinon donnees/configurations/<id>.json, bloc « typologie »


def regles(ident):
    f = os.path.join(DON, "configurations", f"{ident}.json")
    if os.path.exists(f):
        r = json.load(open(f, encoding="utf-8")).get("typologie")
        if r:
            return r
    return REGLES_DEFAUT


def affecter(com, pra, otex, rpg, ra, ru, part_t4=0.0, regle=None):
    """Agrégats par type : surface irriguée, cultures d'été, terres labourables et herbe, RU, PRA, sous-bassins.

    part_t4 : part de la surface irriguée des communes d'élevage attribuée au type T4 (le reste va au type de grandes
    cultures du lieu), calée pour que T4 représente dans le périmètre la même part de la surface irriguée en maïs que
    les exploitations « maïs grain et fourrages » en Occitanie (RA 2020)."""
    T = {k: Counter() for k in ("T1", "T2", "T3", "T4")}
    meta = {k: {"pra": Counter(), "sb": Counter(), "ru": [0.0, 0.0]} for k in T}
    reste_lab, reste_herbe = Counter(), Counter()
    reste_pra, reste_sb = {"T5": Counter(), "T6": Counter()}, {"T5": Counter(), "T6": Counter()}
    for c, r in com.items():
        p = float(r.get("part_elargi") or 0)
        if p <= 0:
            continue
        sb = r["sous_bassin"]
        o = otex.get(c, "")
        g = rpg.get(c, {})
        gr = {k: v * p for k, v in g.get("groupes_ha", {}).items()}
        ete = {k: v * p for k, v in g.get("cultures_ete_ha", {}).items()}
        irr = (ra.get(c, {}).get("irr_ha_est") or 0.0) * p
        pr = max(pra.get(c, [(1.0, "?", "?")]))[1]
        if irr > 0:
            regle = regle or REGLES_DEFAUT
            t_gc = "T2" if sb in regle.get("T2", []) else ("T1" if sb in regle.get("T1", []) else "T3")
            parts = [("T4", irr * part_t4), (t_gc, irr * (1 - part_t4))] if o.startswith(ELEVAGE) else [(t_gc, irr)]
        else:
            parts = []
        for t, irr_t in parts:
            irr_c = irr
            irr = irr_t
            a = T[t]
            a["irr"] += irr
            mais_soja_sorgho = sum(ete.get(k, 0.0) for k in ("MIS", "SOJ", "SOG"))
            for k in ("MIS", "SOJ", "SOG"):
                if mais_soja_sorgho > 0:
                    a["irr_" + k] += irr * ete.get(k, 0.0) / mais_soja_sorgho
            meta[t]["pra"][pr] += irr
            meta[t]["sb"][sb] += irr
            if c in ru:
                meta[t]["ru"][0] += irr * ru[c]
                meta[t]["ru"][1] += irr
            irr = irr_c
        lab = sum(gr.get(k, 0.0) for k in LABOURS)
        herbe = sum(gr.get(k, 0.0) for k in HERBE)
        reste_lab[c] = lab
        reste_herbe[c] = herbe
        for k, v in gr.items():
            reste_lab["g" + k] += v if k in LABOURS else 0.0
        reste_pra["T5"][pr] += lab
        reste_pra["T6"][pr] += herbe
        reste_sb["T5"][sb] += lab
        reste_sb["T6"][sb] += herbe
    return T, meta, reste_lab, reste_herbe, reste_pra, reste_sb


def moyenne_rica(rica, orientation):
    ans = rica["orientations"][orientation]
    cles = set.intersection(*(set(v) for v in ans.values()))
    return {k: sum(v[k] for v in ans.values()) / len(ans) for k in cles}


def construire(ident="garonne_amont"):
    com, pra, otex, rpg, ra, ru, bnpe, typo, rica = charger(ident)
    ty = typo["types"]
    cible_t4 = ty["mais_fourrages"]["sau_irriguee_ha"] / sum(ty[k]["sau_irriguee_ha"] for k in ("mais", "mais_soja", "mais_autres_gc", "mais_fourrages"))
    rg = regles(ident)
    T, *_ = affecter(com, pra, otex, rpg, ra, ru, 1.0, rg)
    irr_tot = sum(T[k]["irr"] for k in T)
    part_t4 = min(cible_t4 * irr_tot / T["T4"]["irr"], 1.0) if T["T4"]["irr"] else 0.0
    T, meta, reste_lab, reste_herbe, reste_pra, reste_sb = affecter(com, pra, otex, rpg, ra, ru, part_t4, rg)
    gc = moyenne_rica(rica, "grandes_cultures")
    bv = moyenne_rica(rica, "bovins_viande")
    pe = moyenne_rica(rica, "polyculture_polyelevage")

    def par_ha(r, k):
        return r[k] * 1000.0 / r["sau"]

    # correspondance types locaux ↔ types régionaux (RA 2020 Occitanie)
    modele = {"T1": "mais_soja", "T2": "mais_autres_gc", "T3": "mais", "T4": "mais_fourrages"}
    types = []
    total_irr = sum(T[k]["irr"] for k in T)
    vol_irr = bnpe["perimetre"]["vol_irr"]
    lab_irrigants = 0.0
    herbe_irrigants = 0.0
    for tid, a in T.items():
        if a["irr"] <= 0:   # type absent du territoire (ex. pas de canal collectif)
            continue
        reg = typo["types"][modele[tid]]
        sau_f = reg["sau_ha"] / reg["n"]
        irr_f = reg["sau_irriguee_ha"] / reg["n"]
        n = max(round(a["irr"] / irr_f), 1)
        ru_m = meta[tid]["ru"][0] / meta[tid]["ru"][1] if meta[tid]["ru"][1] else 100.0
        sb_tot = sum(meta[tid]["sb"].values())
        mss = a["irr_MIS"] + a["irr_SOJ"] + a["irr_SOG"] or 1.0
        if tid == "T4":
            irrigue = {"mais_grain": round(irr_f * 0.5, 1), "mais_fourrage": round(irr_f * 0.5, 1)}
            sec = sau_f - irr_f
            pluvial = {"prairie": round(sec * 0.6, 1), "ble": round(sec * 0.3, 1), "tournesol": round(sec * 0.1, 1)}
            r = pe
        else:
            irrigue = {"mais_grain": round(irr_f * a["irr_MIS"] / mss, 1), "soja": round(irr_f * a["irr_SOJ"] / mss, 1),
                       "sorgho": round(irr_f * a["irr_SOG"] / mss, 1)}
            sec = sau_f - irr_f
            pluvial = {"ble": round(sec * 0.6, 1), "tournesol": round(sec * 0.3, 1), "prairie": round(sec * 0.1, 1)}
            r = gc
        lab_irrigants += n * (sum(irrigue.values()) + pluvial.get("ble", 0) + pluvial.get("tournesol", 0))
        herbe_irrigants += n * pluvial.get("prairie", 0)
        v_att = vol_irr * a["irr"] / total_irr / n  # volume BNPE 2018 réparti au prorata de la surface irriguée
        types.append({
            "id": tid, "n_calcule": n, "sau": round(sau_f, 1), "irr_ha": round(irr_f, 1),
            "irr_total_ha": round(a["irr"]), "sol": classe_sol(ru_m), "ru_mm": round(ru_m),
            "pra": meta[tid]["pra"].most_common(1)[0][0],
            "pra_detail": {k: round(v / a["irr"], 3) for k, v in meta[tid]["pra"].most_common()},
            "sous_bassins": {k: round(v / sb_tot, 3) for k, v in meta[tid]["sb"].most_common() if v / sb_tot >= 0.01},
            "irrigue": {k: v for k, v in irrigue.items() if v > 0}, "pluvial": {k: v for k, v in pluvial.items() if v > 0},
            "v_attribue": round(v_att, -2), "uta": round(reg["etp"] / reg["n"], 2),
            "aides": round(par_ha(r, "subventions") * sau_f, -2),
            "charges_structure": round((par_ha(r, "charges_externes") + par_ha(r, "fermage") + par_ha(r, "impots")
                                        + par_ha(r, "personnel")) * sau_f, -2),
            "annuites": round((par_ha(r, "amortissements") + par_ha(r, "charges_financieres")) * sau_f, -2),
            "modele_regional": modele[tid]})
    # non-irrigants
    lab_tot = sum(v for k, v in reste_lab.items() if not k.startswith("g"))
    herbe_tot = sum(reste_herbe.values())
    lab5 = max(lab_tot - lab_irrigants, 0.0)
    herbe6 = max(herbe_tot - herbe_irrigants, 0.0)
    sau5 = gc["sau"]
    sau6 = bv["sau"]
    pra5 = reste_pra["T5"]
    pra6 = reste_pra["T6"]

    def norm(cn):
        s = sum(cn.values()) or 1.0
        return {k: round(v / s, 3) for k, v in cn.most_common() if v / s >= 0.01}

    types.append({"id": "T5", "n_calcule": round(lab5 / sau5), "sau": round(sau5, 1), "irr_ha": 0.0,
                  "sol": "moyen", "pra": pra5.most_common(1)[0][0], "sous_bassins": norm(reste_sb["T5"]),
                  "irrigue": {}, "pluvial": {"ble": round(sau5 * 0.5, 1), "tournesol": round(sau5 * 0.3, 1),
                                             "sorgho_sec": 0.0, "prairie": round(sau5 * 0.2, 1)},
                  "v_attribue": 0, "uta": gc["uta"], "aides": round(gc["subventions"] * 1000, -2),
                  "charges_structure": round((gc["charges_externes"] + gc["fermage"] + gc["impots"] + gc["personnel"]) * 1000, -2),
                  "annuites": round((gc["amortissements"] + gc["charges_financieres"]) * 1000, -2), "modele_regional": "RICA GC"})
    types.append({"id": "T6", "n_calcule": round(herbe6 / sau6), "sau": round(sau6, 1), "irr_ha": 0.0,
                  "sol": "superficiel", "pra": pra6.most_common(1)[0][0], "sous_bassins": norm(reste_sb["T6"]),
                  "irrigue": {}, "pluvial": {"prairie": round(sau6, 1)},
                  "v_attribue": 0, "uta": bv["uta"], "aides": round(bv["subventions"] * 1000, -2),
                  "charges_structure": round((bv["charges_externes"] + bv["fermage"] + bv["impots"] + bv["personnel"]) * 1000, -2),
                  "annuites": round((bv["amortissements"] + bv["charges_financieres"]) * 1000, -2),
                  "modele_regional": "RICA bovins viande"})
    for t in types:
        t["pluvial"] = {k: v for k, v in t["pluvial"].items() if v > 0}
    controle = {"surface_irriguee_ha": round(total_irr), "part_t4_communes_elevage": round(part_t4, 3), "cible_t4": round(cible_t4, 3), "volume_bnpe_2018_m3": vol_irr,
                "prelevement_moyen_m3_ha": round(vol_irr / total_irr), "terres_labourables_rpg_ha": round(lab_tot),
                "herbe_rpg_ha": round(herbe_tot), "labours_irrigants_ha": round(lab_irrigants),
                "herbe_irrigants_ha": round(herbe_irrigants), "rica_gc_moyenne": gc, "rica_bv_moyenne": bv,
                "rica_pcpe_moyenne": pe}
    return types, controle


if __name__ == "__main__":
    import sys
    ident = sys.argv[1] if len(sys.argv) > 1 else "garonne_amont"   # python outils/construire_typologie.py <ident>
    types, ctl = construire(ident)
    dest = os.path.join(DON, "typologie")
    os.makedirs(dest, exist_ok=True)
    json.dump({"types": types, "controle": ctl}, open(os.path.join(dest, f"{ident}_typologie.json"), "w",
                                                       encoding="utf-8"), ensure_ascii=False, indent=1)
    for t in types:
        print(t["id"], t["n_calcule"], t["sau"], t["irr_ha"], t["sol"], t.get("ru_mm"), t["pra"], t["irrigue"],
              t["pluvial"], t["v_attribue"], t["aides"], t["charges_structure"], t["annuites"], t["uta"], t["sous_bassins"])
    print(json.dumps({k: v for k, v in ctl.items() if not k.startswith("rica")}, ensure_ascii=False))
