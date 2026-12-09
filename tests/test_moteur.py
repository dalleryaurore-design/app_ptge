# -*- coding: utf-8 -*-
"""
Tests du moteur TERRITEAU (invariants économiques et hydrologiques).

    python -m pytest tests -q        (ou : python tests/test_moteur.py)
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from moteur import amc, courbes, exploitation, repartition, scenario as S, service  # noqa: E402
from moteur import etat as E  # noqa: E402

DATA = S.charger_donnees("gabarit")
CTX = S.contexte(DATA)
REF = S.simuler(CTX, {"id": "S0", "leviers": {}})


def scen(i):
    return next(s for s in DATA["scenarios"] if s["id"] == i)


# --- courbes ---------------------------------------------------------------------------------
def test_courbe_trois_points():
    c = courbes.Courbe(5, 12, 200)
    assert c.rendement(0) == 5
    assert abs(c.rendement(200) - (5 + 0.95 * 7)) < 1e-9          # passe par V95
    assert c.rendement(100) > (c.rendement(0) + c.rendement(200)) / 2  # concave
    assert c.rendement(1000) <= 12 + 1e-9


def test_vopt_condition_premier_ordre():
    c = courbes.Courbe(5, 12, 200)
    prix, cout, eff = 190, 0.1, 0.8
    v = c.vopt(prix, cout, eff)
    h = 1e-3
    gain_marginal = prix * (c.rendement(v + h) - c.rendement(v - h)) / (2 * h)  # €/ha par mm
    assert abs(gain_marginal - cout * 10 / eff) < 1e-3
    assert c.vopt(prix, 100.0, eff) == 0.0  # eau trop chère : pas d'irrigation


def test_abaque_caracteristiques():
    pts = [(0, 5.0), (50, 8.0), (100, 10.0), (150, 11.0), (200, 11.5), (250, 11.6)]
    y0, ymax, v95 = courbes.caracteristiques(pts)
    assert (y0, ymax) == (5.0, 11.6)
    c = courbes.Courbe(y0, ymax, v95, pts)
    assert abs(c.rendement(v95) - (y0 + 0.95 * (ymax - y0))) < 1e-9
    assert c.rendement(75) == 9.0  # interpolation linéaire


# --- exploitation ----------------------------------------------------------------------------
def test_contrainte_de_volume_reduit_le_revenu():
    a = next(x for x in CTX["annees"] if x["id"] == "mediane")
    lev = S.params_leviers(CTX, {})
    libre = S.simuler_annee(CTX, lev, a, "2050", {"sans_contrainte": True})
    serre = S.simuler_annee(CTX, lev, a, "2050", {"base": "uniforme"}, volume_total=10e6)
    for tid, t in serre["types"].items():
        assert t["revenu"] <= libre["types"][tid]["revenu"] + 1e-6
        assert t["volume_preleve"] <= libre["types"][tid]["volume_preleve"] + 1e-6
    assert serre["hydro"]["preleve_agri"] <= 10e6 * 1.0001


def test_comptes_coherents():
    t = REF["annees"]["mediane"]["types"]["T1"]
    assert abs(t["marge_brute"] - sum(l["marge_brute"] for l in t["lignes"])) < 1e-3
    assert t["volume_consomme"] <= t["volume_preleve"] + 1e-6


# --- répartition -----------------------------------------------------------------------------
def test_repartition_conserve_le_volume_et_plafonne():
    types = [{"id": "A", "n": 10, "D": 100.0, "H": 80.0, "C": 70.0, "S": 10.0, "irr_ha": 10.0, "sol": "profond", "vm": 0.3},
             {"id": "B", "n": 5, "D": 300.0, "H": 250.0, "C": 200.0, "S": 20.0, "irr_ha": 20.0, "sol": "superficiel", "vm": 0.1}]
    for base in ("historique", "surfaces", "besoins", "uniforme", "sols"):
        alloc = repartition.repartir(1500.0, types, base)
        total = sum(alloc[t["id"]] * t["n"] for t in types)
        assert abs(total - 1500.0) < 1e-6, base
        for t in types:
            assert alloc[t["id"]] <= t["D"] + 1e-6, base
    # volume supérieur à la demande : chacun reçoit sa demande, le reste n'est pas attribué
    alloc = repartition.repartir(10_000.0, types, "uniforme")
    assert all(abs(alloc[t["id"]] - t["D"]) < 1e-6 for t in types)


def test_plancher():
    types = [{"id": "A", "n": 1, "D": 100.0, "H": 100.0, "C": 100.0, "S": 1.0, "irr_ha": 1.0, "sol": "profond", "vm": 0.3},
             {"id": "B", "n": 1, "D": 100.0, "H": 0.0, "C": 0.0, "S": 1.0, "irr_ha": 1.0, "sol": "profond", "vm": 0.1}]
    sans = repartition.repartir(100.0, types, "historique")
    avec = repartition.repartir(100.0, types, "historique", plancher=0.3)
    assert sans["B"] < 1e-9 and avec["B"] >= 30 - 1e-6


def test_equite():
    e = repartition.indicateurs_equite({"a": 10, "b": 10}, {"a": 1, "b": 3})
    assert e["ecart_type_pct"] == 0 and e["perte_moyenne_pct"] == 10


# --- scénarios et évaluation -----------------------------------------------------------------
def test_reference_degradee_par_rapport_a_aujourdhui():
    act = S.simuler(CTX, {"id": "actuel", "leviers": {}}, horizon="2025")
    assert REF["esp"]["va"] < act["esp"]["va"]
    assert REF["esp"]["preleve_agri"] < act["esp"]["preleve_agri"]


def test_reference_a_une_evaluation_nulle():
    ev = S.evaluer(CTX, REF, REF)
    assert abs(ev["van_eco"]) < 1e-6 and ev["cout_public"] == 0


def test_transferts_neutres_dans_la_van():
    """La tarification incitative est un transfert : elle baisse la VA agricole mais pas la VAN (hors effets de comportement)."""
    sc = {"id": "T", "leviers": {"tarification": {"surcout_m3": 0.03, "aide": 0.0, "deploiement": 1}}}
    r = S.simuler(CTX, sc)
    ev = S.evaluer(CTX, r, REF)
    assert ev["delta"]["va"] < 0
    assert ev["flux_eco"] > ev["delta"]["va"]


def test_sobriete_reduit_les_prelevements_milieu():
    r = S.simuler(CTX, scen("S1"))
    assert r["annees"]["seche5"]["hydro"]["preleve_milieu_total"] < REF["annees"]["seche5"]["hydro"]["preleve_milieu_total"]


def test_van_formule():
    """Recalcul indépendant de la VAN économique d'un scénario."""
    r = S.simuler(CTX, scen("S1"))
    ev = S.evaluer(CTX, r, REF)
    taux, N, D = CTX["taux_actualisation_collectif"], int(CTX["duree_analyse"]), ev["deploiement"]
    ech = S._echeancier(r["couts"]["par_levier"], N)
    van = sum(min(1, t / D) * ev["flux_eco"] / (1 + taux) ** t for t in range(1, N + 1)) - sum(ech[t] / (1 + taux) ** t for t in range(N + 1))
    # long terme : pas de valeur résiduelle (guide INRAE p. 69) ; formule vérifiée dans tests/test_cadres_climat.py
    vr = 0.0 if not CTX.get("valeur_residuelle") else sum(d["capex"] * (((N - 1) // int(d["duree"])) * int(d["duree"]) + int(d["duree"]) - N) / int(d["duree"])
             for d in r["couts"]["par_levier"].values() if d["capex"] > 0)
    van += vr / (1 + taux) ** N
    assert math.isclose(vr, ev["valeur_residuelle"], rel_tol=1e-9)
    assert math.isclose(van, ev["van_eco"], rel_tol=1e-9)


# --- multicritère ----------------------------------------------------------------------------
def test_non_domines():
    tab = {"A": {c[0]: 1.0 for c in amc.CRITERES}, "B": {c[0]: 1.0 for c in amc.CRITERES}}
    for cid, _, sens, _ in amc.CRITERES:
        tab["B"][cid] = 1.0 - 0.1 * sens  # B moins bon partout
    assert amc.non_domines(tab) == ["A"]


def test_service_complet():
    e = E.initial(DATA)
    calc = service.calculer(DATA, e)
    assert set(calc["res"]) == {"S0", "S1", "S2", "S3"}
    rep = service.comparer_regles(DATA, e)
    assert len(rep["regles"]) == 4
    for r in rep["regles"]:
        assert abs(r["attribue"] - rep["volume"]) / rep["volume"] < 0.01 or r["attribue"] < rep["volume"]


if __name__ == "__main__":
    n = 0
    for nom, f in list(globals().items()):
        if nom.startswith("test_") and callable(f):
            f()
            n += 1
            print("ok ", nom)
    print(f"{n} tests réussis")
