# -*- coding: utf-8 -*-
"""Import du programme d'actions Garonne Amont (livrable → Grist) sur un faux serveur Grist.

Vérifie : totaux identiques à ceux du livrable, statut « à vérifier », conversions Mm³ → m³, liens (livrable, point nodal,
levier), financements, idempotence, et qu'une ligne validée n'est jamais modifiée.
Lancer : python tests/test_programme_grist.py
"""
import os
import sys

ICI = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(ICI, ".."))
from referentiel_grist import construire, programme  # noqa: E402
from faux_grist import FauxGrist  # noqa: E402

FICHIER = os.path.join(ICI, "..", "donnees", "programmes", "PTGE05009_ptga_2020.json")
ok = 0


def verifie(cond, msg):
    global ok
    assert cond, msg
    ok += 1


p = programme.charger(FICHIER)
verifie(not programme.controler(p), programme.controler(p))
s = programme.synthese(p)
# totaux du livrable (p. 57 et tableau p. 75)
verifie(s["actions"] == 32, s)
proche = lambda a, b: abs(a - b) <= 0.051   # noqa: E731 - le livrable arrondit au dixième
verifie(proche(s["cout_bas_M€"], 14.5) and proche(s["cout_haut_M€"], 18.5), s)
verifie(all(proche(s[k], v) for k, v in [("economie_annuelle_Mm3", 19.5), ("economie_etiage_Mm3", 18.3),
                                          ("mobilisation_stocks_Mm3", 21.6), ("reduction_deficit_Mm3", 24.4)]), s)

# contrôle d'un fichier fautif
faux = {**p, "actions": p["actions"][:1] + [{**p["actions"][1], "Nature": "inventée", "financements": [["Mécène", 1.5]]}]}
verifie(len(programme.controler(faux)) == 3, programme.controler(faux))

g = FauxGrist()
construire.main(["--structure", "--catalogues"], client=g)
g.ajouter("PTGE", [{"Code": "PTGE05009", "Nom": "Garonne Amont"}])
msgs = programme.importer(g, p)
A = list(g.t["Programme_actions"]["rows"].values())
verifie(len(A) == 32, len(A))
verifie(all(a["Statut_validation"] == "à vérifier" for a in A), "statut")
d24 = next(a for a in A if a["Code"] == "D.2.4")
verifie(d24["Reduction_deficit_m3"] == 9_300_000 and d24["Economie_etiage_m3"] == 10_000_000, d24)
verifie(d24["Point_nodal"] and d24["Livrable"], "liens point nodal et livrable")
lev = {r["Code"]: i for i, r in g.t["Leviers"]["rows"].items()}
verifie(next(a for a in A if a["Code"] == "A.3.4").get("Levier") == lev["pilotage"], "levier pilotage")
verifie("Point_nodal" not in next(a for a in A if a["Code"] == "B.1.1"), "pas de point nodal sans effet")
F = list(g.t["Financements"]["rows"].values())
verifie(len(F) == sum(len(a.get("financements", [])) for a in p["actions"]), len(F))
B = list(g.t["Bilans_hydrologiques"]["rows"].values())
verifie(len(B) == 7 and any(b["Valeur"] == 13_200_000 and b["Situation"] == "historique" for b in B), B)
pn = list(g.t["Points_nodaux"]["rows"].values())
verifie(len(pn) == 1 and pn[0]["DOE_m3s"] == 25 and pn[0]["Est_reference_PTGE"], pn)
verifie(len(g.t["Livrables"]["rows"]) == 1, "livrable créé une fois")

# idempotence
programme.importer(g, p)
verifie(len(g.t["Programme_actions"]["rows"]) == 32 and len(g.t["Financements"]["rows"]) == len(F)
        and len(g.t["Bilans_hydrologiques"]["rows"]) == 7 and len(g.t["Livrables"]["rows"]) == 1, "doublons au second import")

# une action validée n'est pas réécrite
i = next(i for i, a in g.t["Programme_actions"]["rows"].items() if a["Code"] == "C.1.3")
g.t["Programme_actions"]["rows"][i].update({"Statut_validation": "validé", "Intitule": "Intitulé validé"})
msgs = programme.importer(g, p)
verifie(g.t["Programme_actions"]["rows"][i]["Intitule"] == "Intitulé validé", "ligne validée modifiée")
verifie(any("1 validées laissées telles quelles" in m for m in msgs), msgs)

# --- lecture par l'application : Grist et fichier de lecture donnent le même programme ---------------------------
from moteur import programme as PR, scenario as S, service, etat as E  # noqa: E402
lev_codes = {i: r.get("Code") for i, r in g.t["Leviers"]["rows"].items()}
rows = lambda t: [{"id": i, **r} for i, r in g.t[t]["rows"].items()]   # noqa: E731
pg = PR.depuis_grist(rows("Programme_actions"), rows("Financements"), rows("Points_nodaux"), rows("Bilans_hydrologiques"), lev_codes,
                     {i: r.get("Titre") for i, r in g.t["Livrables"]["rows"].items()})
pf = PR.depuis_fichier(FICHIER)
cle = lambda p: sorted((a["code"], a["cout"], round(a["taux_aide"], 3), a["effet_deficit_m3"], a["traduite"]) for a in p["actions"])  # noqa: E731
pf_c = [x for x in cle(pf) if x[0] != "C.1.3"]
pg_c = [x for x in cle(pg) if x[0] != "C.1.3"]   # C.1.3 a été « validée » ci-dessus avec un autre intitulé : même contenu chiffré
verifie(pf_c == pg_c, "programme Grist ≠ fichier")
verifie(sorted((b["situation"], b["climat"], b["horizon"], b["valeur_m3"]) for b in pg["point_nodal"]["bilans"])
        == sorted((b["situation"], b["climat"], b["horizon"], b["valeur_m3"]) for b in pf["point_nodal"]["bilans"]), "bilans")
verifie(all(a["taux_aide"] <= PR.PLAFOND_AIDES for a in pf["actions"]) and next(a for a in pf["actions"] if a["code"] == "A.3.4")["taux_aide_brut"] > 1,
        "plafond de 80 %")
verifie({a["code"] for a in pf["actions"] if a["traduite"]} == {"A.1.2", "A.3.4"}, "actions traduites en leviers")

# --- calcul : déficit au point nodal ---------------------------------------------------------------------------------
d = S.charger_donnees("garonne_amont")
verifie(any(s["id"] == "S4" and s.get("origine") == "programme" for s in d["scenarios"]), "scénario S4 absent")
e = E.initial(d)
e["scenarios"] = [s for s in e["scenarios"] if s["id"] != "S4"]   # registre ancien, sans S4 : la synchronisation le rajoute
e = PR.synchroniser(e, d)
verifie(any(s["id"] == "S4" for s in e["scenarios"]), "synchronisation du registre")
c = service.calculer(d, e)
p0, p4 = c["res"]["S0"]["point_nodal"], c["res"]["S4"]["point_nodal"]
verifie(abs(p0["reference_usages_actuels"] - 40e6) < 1, p0["reference_usages_actuels"])   # horizon 2050 : valeur 2030 du livrable conservée
verifie(abs(p4["effet_actions"] - (24.43e6 - 0.03e6)) < 1e3, p4["effet_actions"])           # A.1.2 calculée par le moteur, pas reprise
verifie(p0["deficit"] > p4["deficit"] > 0 and not p4["respect"], (p0["deficit"], p4["deficit"]))
verifie(c["ev"]["S4"]["capex"] > 13e6, c["ev"]["S4"]["capex"])
car = next(x for x in service.cartes(c, e) if x["id"] == "S4")
verifie(any(l["cle"] == "deficit" and l["ton"] == "bon" for l in car["lignes"]), "carte : déficit")
print(f"  déficit à Marquefave (horizon 2050, 1 an sur 5) : S0 {p0['deficit'] / 1e6:.1f} Mm³, S4 {p4['deficit'] / 1e6:.1f} Mm³")

print(f"{ok} contrôles : programme Garonne Amont importé (32 actions, {len(F)} financements, 7 bilans), idempotent, lignes validées préservées")
