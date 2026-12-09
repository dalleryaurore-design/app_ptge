# -*- coding: utf-8 -*-
"""Lot 3 (07/12/2026) : croisement avec et sans changement climatique, cadres « programme sur 5 ou 10 ans »,
valeur résiduelle, sensibilité au prix du maïs.
Lancer : python tests/test_cadres_climat.py
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from moteur import scenario as S, service, etat as E  # noqa: E402

ok = 0


def verifie(cond, msg):
    global ok
    assert cond, msg
    ok += 1


for terr in ("gabarit", "garonne_amont"):
    d = S.charger_donnees(terr)
    verifie(any(t["id"] == "sans_cc" for t in d["trajectoires_climat"]) and "2031" in d["horizons"] and "2036" in d["horizons"], terr)
    verifie(d["horizons"]["2030"] < d["horizons"]["2031"] < d["horizons"]["2036"] < d["horizons"]["2040"], d["horizons"])

d = S.charger_donnees("garonne_amont")
e = E.initial(d)

# --- sans changement climatique : climat neutre, déficit historique -------------------------------------------------
sans = S.contexte(d, e.get("valeurs"), {"climat": "sans_cc"})
verifie(sans["reference"]["climat"] == "sans_cc", sans["reference"])
cr = service.croisement_climat(d, e)
verifie([c for c, _ in cr["climats"]] == [e["reference"]["climat"], "sans_cc"], cr["climats"])
s0 = next(l for l in cr["lignes"] if l["id"] == "S0")["climats"]
s4 = next(l for l in cr["lignes"] if l["id"] == "S4")["climats"]
verifie(s0["sans_cc"]["deficit"] < s0[e["reference"]["climat"]]["deficit"], s0)
verifie(abs(s0["sans_cc"]["deficit"] - 13.2e6) < 1e6, s0["sans_cc"]["deficit"])        # historique 1970-2016 du livrable
verifie(s4["sans_cc"]["respect"] and not s4[e["reference"]["climat"]]["respect"], s4)  # livrable : 0 Mm³ avec PTGE sans CC

# --- cadres d'analyse ------------------------------------------------------------------------------------------------
res = {}
for cad, h, n in (("p5", "2031", 5), ("p10", "2036", 10), ("long", "2050", None)):
    e2 = E.initial(d)
    e2["reference"]["cadre"] = cad
    c = service.calculer(d, e2)
    verifie(c["ctx"]["reference"]["horizon"] == h, (cad, c["ctx"]["reference"]["horizon"]))
    if n:
        verifie(c["ctx"]["duree_analyse"] == n and c["ev"]["S4"]["duree"] == n, (cad, c["ctx"]["duree_analyse"]))
    res[cad] = c
# valeur résiduelle : positive pour un investissement non amorti en fin de période courte, jamais supérieure au capex
for cad in ("p5", "p10"):
    for sid, ev in res[cad]["ev"].items():
        if ev:
            verifie(0 <= ev["valeur_residuelle"] <= ev["capex"] + 1, (cad, sid, ev["valeur_residuelle"], ev["capex"]))
verifie(res["p5"]["ev"]["S3"]["valeur_residuelle"] > 0, "résiduel S3 en cadre court")
verifie(all(ev["valeur_residuelle"] == 0 for ev in res["long"]["ev"].values() if ev), "long terme : pas de valeur résiduelle (guide INRAE p. 69)")
r = S._residuel({"x": {"capex": 100.0, "aide_capex": 0.0, "duree": 20, "porteur": "Exploitants"}}, 5)
verifie(abs(r - 75.0) < 1e-9, r)                     # 5 ans sur 20 amortis
verifie(S._residuel({"x": {"capex": 100.0, "aide_capex": 40.0, "duree": 20, "porteur": "Exploitants"}}, 40, net=True) == 0, "40 = 2 × 20")

# --- sensibilité au prix du maïs -------------------------------------------------------------------------------------
sp = service.sensibilite_prix(d, e, "S4")
verifie(len(sp["points"]) == 5 and sp["base"] > 0, sp)
vans = [p["van_privee"] for p in sp["points"]]
verifie(vans == sorted(vans), vans)                  # plus le maïs est cher, plus l'eau gagnée vaut pour les irrigants
verifie(sp["points"][2]["prix"] == sp["base"], sp["points"][2])

print(f"{ok} contrôles : croisement climatique, cadres 5 / 10 ans, valeur résiduelle, prix du maïs")
