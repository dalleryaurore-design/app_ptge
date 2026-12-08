# -*- coding: utf-8 -*-
"""Annexe 5 du guide INRAE (compte de résultat, VA, chronique), méthode app_cout_irrigation_v3 (coûts de l'eau par type),
TRI, majoration ERC, récupération des coûts, risque (07/12/2026)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from moteur import etat as E, financier as F, risques as K, scenario as S, service  # noqa: E402

ok = 0


def verifie(cond, msg):
    global ok
    assert cond, msg
    ok += 1
    print("ok ", msg)


d = S.charger_donnees("garonne_amont")
e = E.initial(d)
c = service.calculer(d, e)

# --- Annexe 5 : la VA additive (EBE − aides + charges non CI) égale la VA soustractive, pour chaque type et scénario ----
for sid in ("S0", "S3"):
    for tid, x in c["res"][sid]["annees"]["mediane"]["types"].items():
        cr = F.compte_resultat(x, next(t for t in d["types"] if t["id"] == tid), c["ctx"]["part_ci_structure"])
        assert abs(cr["ecart_va"]) < 1e-6, (sid, tid, cr["ecart_va"])
        assert abs(cr["marge_brute"] - (cr["produit_ventes"] - cr["charges_ope"] - cr["eau_variable"] - cr["part_fixe"]
                                        - cr["atelier_charges"])) < 1, (sid, tid)
        assert abs(cr["ebe"] - (cr["marge_brute"] - cr["charges_structure"] - cr["leviers_om"] - cr["maintenance_irrigation_var"]
                                - cr["mo_salariee_var"] + cr["aides"])) < 1, ("cascade EBE", sid, tid)
verifie(True, "VA calculée par addition (annexe 5) = VA calculée par soustraction, tous types")
det = F.detail_charges_ope("mais_grain", 891)
verifie(abs(sum(det) - 891) < 1e-6 and det[2] / 891 > 0.1, "charges opérationnelles réparties selon l'annexe 5 (phytosanitaires inclus)")

# --- Chronique : ancres à l'année zéro et aux horizons, différentiel variable dans le temps ----------------------------
ev = c["ev"]["S2"]
an = [a["annee"] for a in ev["chronique"]["ancres"]]
verifie(an[0] == c["ctx"]["annee_zero"] == 2026 and 2050 in an, "chronique ancrée sur l'année zéro et l'horizon")
verifie(len({round(a["eco"]) for a in ev["chronique"]["ancres"]}) > 1, "le différentiel change avec le climat (annexe 5)")
ch = ev["chronique"]["eco"]
anc = ev["chronique"]["ancres"]
y_fin = ev["chronique"]["annees"][-1]
a, b = [x for x in anc if x["annee"] <= y_fin][-1], next(x for x in anc if x["annee"] >= y_fin)
verifie(len(ch) >= int(c["ctx"]["duree_analyse"]) and min(a["eco"], b["eco"]) - 1e-6 <= ch[-1] <= max(a["eco"], b["eco"]) + 1e-6,
        "interpolation linéaire entre deux années simulées")
c50 = service.calculer(d, dict(e, valeurs=dict(e["valeurs"], duree_analyse=50)))
ev50 = c50["ev"]["S2"]["chronique"]
verifie(ev50["eco"][-1] == ev50["ancres"][-1]["eco"] and ev50["annees"][-1] > ev50["ancres"][-1]["annee"], "valeur conservée après la dernière ancre")
r = c["ctx"]["taux_actualisation_collectif"]
verifie(abs(sum(f / (1 + r) ** t for t, f in enumerate(ev["flux_net_eco"])) - ev["van_eco"]) < 1, "VAN = somme actualisée des flux nets")
e2 = E.initial(d)
e2["reference"]["annee_zero"] = 2030
c2 = service.calculer(d, e2)
verifie(c2["ctx"]["annee_zero"] == 2030 and c2["ev"]["S2"]["chronique"]["ancres"][0]["annee"] == 2030, "année zéro paramétrable")

# --- TRI et temps de retour --------------------------------------------------------------------------------------------
verifie(abs(S.tri([-100, 110]) - 0.10) < 1e-6, "TRI d'un flux simple : 10 %")
verifie(S.tri([100, 50]) is None, "TRI non défini sans changement de signe")
verifie(S.temps_retour([-100, 60, 60], 0.0) == 2, "temps de retour")

# --- Majoration ERC : sur les seuls investissements d'infrastructure -----------------------------------------------------
cap = {}
for pct in (0, 25):
    e3 = E.initial(d)
    e3["valeurs"]["majoration_erc_pct"] = pct
    cap[pct] = service.calculer(d, e3)["res"]["S3"]["couts"]
verifie(abs(cap[25]["par_levier"]["retenue"]["capex"] - 1.25 * cap[0]["par_levier"]["retenue"]["capex"]) < 1, "retenue majorée de 25 %")
verifie(cap[25]["par_levier"]["efficience"]["capex"] == cap[0]["par_levier"]["efficience"]["capex"], "matériel des exploitants non majoré")

# --- Récupération des coûts (note AFB-AEAG-AERMC 2018) -------------------------------------------------------------------
rc = c["ev"]["S3"]["recuperation"]["retenue"]
verifie(abs(rc["taux_fonctionnement"] - rc["recettes"] / rc["om"]) < 1e-9
        and abs(rc["taux_complet"] - rc["recettes"] / (rc["om"] + rc["ccf_non_subventionnee"])) < 1e-9, "taux 1 et taux 2")
verifie(abs(rc["tarif_equilibre_complet"] * rc["volume_livre"] - (rc["om"] + rc["ccf_non_subventionnee"])) < 1, "tarif d'équilibre")

# --- Méthode v3 : coût de l'eau selon la source et la catégorie de redevance ----------------------------------------------
t = {"acces": "individuel", "source_eau": "Retenue collinaire", "zre": True}
verifie(abs(F.couts_eau_type(t, 0.07)["redevance_m3"] - 0.0104) < 1e-9, "retenue collinaire en ZRE : catégorie 1")
t = {"acces": "individuel", "source_eau": "Pompage sur cours d'eau", "zre": True}
verifie(abs(F.couts_eau_type(t, 0.07)["redevance_m3"] - 0.0208) < 1e-9, "cours d'eau en ZRE : catégorie 2")
t = {"acces": "individuel", "source_eau": "Retenue par pompage", "zre": True}
cv = F.couts_eau_type(t, 0.07)
verifie(abs(cv["redevance_m3"] - 0.0104) < 1e-9 and abs(cv["energie_m3"] - 0.07 * 1.95) < 1e-9, "retenue par pompage : catégorie 1, énergie de remplissage")
verifie(F.couts_eau_type({"acces": "asa", "source_eau": "ASA"}, 0.07) == {"energie_m3": 0.0, "redevance_m3": 0.0, "source": "asa"},
        "ASA : énergie et redevance dans la part volumétrique")
verifie(F.couts_eau_type(t, 0.07, redevance_saisie=0.03)["redevance_m3"] == 0.03, "valeur locale saisie : remplace le barème")
eq = F.referentiel()["equipement"]
verifie(F.capex_materiel(eq, "Pivot", 40) == 2 * 70000, "pivot : dimensionnement par unités entières (v3)")
verifie(F.maintenance_ha(eq, "Pivot") == 74, "maintenance en €/ha/an")
ch_irr = F.charges_irrigation_ha({"Enrouleur-canon": 0.6, "Pivot": 0.4})
verifie(abs(ch_irr["maintenance"] - (0.6 * 61 + 0.4 * 74)) < 1e-9, "entretien pondéré du parc de matériel")
a0 = c["actuel"]["annees"]["mediane"]["types"]
verifie(all(abs(x.get("maintenance_irrigation_var", 0)) < 1e-6 for x in a0.values()), "pas d'écart d'entretien dans la situation actuelle")

# --- Levier efficience calculé sur le parc de matériel (v3) --------------------------------------------------------------
cp = F.conversion_parc({"Enrouleur-canon": 0.6, "Pivot": 0.4}, "Pivot", 0.3)
verifie(abs(cp["part_convertie"] - 0.18) < 1e-9 and abs(cp["efficience_apres"] - cp["efficience_avant"] - 0.18 * (0.92 - 0.875)) < 1e-9,
        "conversion : seuls les enrouleurs passent au pivot, gain d'efficience au prorata")
verifie(cp["capex_ha"] == 2121 and cp["duree"] == 25 and abs(cp["delta_entretien_ha"] - (74 - 61)) < 1e-9 and cp["delta_main_oeuvre_ha"] == 4 - 57,
        "coût, durée, entretien et main-d'œuvre du matériel cible (référentiel v3)")
verifie(abs(cp["facteur_energie"] - (0.42 * 0.54 + 0.58 * 0.43) / (0.6 * 0.54 + 0.4 * 0.43)) < 1e-9,
        "énergie par m³ : rapport des consommations du parc après et avant (INRAE 2020)")
verifie(F.conversion_parc({"Pivot": 1.0}, "Pivot", 0.5)["part_convertie"] == 0 and F.conversion_parc({}, "Pivot", 0.5) is None,
        "rien à convertir pour un parc déjà au pivot ; parc inconnu : ancienne méthode")
pl = c["res"]["S1"]["couts"]["par_levier"]["efficience"]
verifie(pl["materiel_cible"] == "Pivot" and pl["duree"] == 25 and abs(pl["capex"] - 2121 * pl["ha_convertis"]) < 1, "coût du levier = hectares convertis × coût du pivot")
e4 = E.initial(d)
s1 = next(s for s in e4["scenarios"] if s["id"] == "S1")
s1["leviers"]["efficience"]["materiel_cible"] = "Goutte-à-goutte enterré"
c4 = service.calculer(d, e4)
pg = c4["res"]["S1"]["couts"]["par_levier"]["efficience"]
verifie(pg["ha_convertis"] > pl["ha_convertis"] and pg["duree"] == 15 and c4["ev"]["S1"]["vol_gagne"] > c["ev"]["S1"]["vol_gagne"],
        "goutte-à-goutte enterré : plus d'hectares convertis (pivots compris), plus d'eau économisée")

# Main-d'œuvre : part salariée dans l'EBE (pas dans la VA), part familiale hors VAN sauf variante
for tid, x in c["res"]["S1"]["annees"]["mediane"]["types"].items():
    cr = F.compte_resultat(x, next(t for t in d["types"] if t["id"] == tid), c["ctx"]["part_ci_structure"])
    assert abs(cr["ecart_va"]) < 1e-6, ("VA avec salaires", tid)
t1 = c["res"]["S1"]["annees"]["mediane"]["types"]["T4"]
verifie(t1["mo_salariee_var"] < 0 and t1["travail_familial_libere"] > 0
        and abs(t1["mo_salariee_var"] / (t1["mo_salariee_var"] - t1["travail_familial_libere"]) - (1 - 1.2 / 1.92)) < 1e-9,
        "gain de main-d'œuvre partagé selon les UTA salariées et familiales du type")
e5 = E.initial(d)
e5["valeurs"]["valorisation_travail_familial_pct"] = 100
c5 = service.calculer(d, e5)
verifie(c5["ev"]["S1"]["van_eco"] > c["ev"]["S1"]["van_eco"] and c["ctx"]["valorisation_travail_familial"] == 0,
        "variante : le temps familial libéré valorisé augmente la VAN ; 0 % par défaut (cadre du guide)")

# --- Risque ---------------------------------------------------------------------------------------------------------------
enc = K.encadrement(d, e, next(s for s in e["scenarios"] if s["id"] == "S3"))
verifie(enc["pessimiste"]["van_eco"] <= enc["moyen"]["van_eco"] <= enc["optimiste"]["van_eco"], "pessimiste ≤ moyen ≤ optimiste")
mc = K.monte_carlo(d, e, next(s for s in e["scenarios"] if s["id"] == "S2"), n=8)
verifie(mc["van_eco"]["p10"] <= mc["van_eco"]["p50"] <= mc["van_eco"]["p90"] and 0 <= mc["van_eco"]["prob_positive"] <= 1, "Monte-Carlo")

print(f"{ok} tests réussis (annexe 5, v3, TRI, ERC, récupération des coûts, risque)")
