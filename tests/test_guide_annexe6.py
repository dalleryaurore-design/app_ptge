# -*- coding: utf-8 -*-
"""
Cas de référence : annexe 6 du guide INRAE (« Exemple de calcul de VAN », p. 121-123).

Retenue de substitution de 1 Mm³, investissement 6 M€ subventionné à 40 %, durée de vie 50 ans,
exploitation et maintenance 0,12 €/m³ (120 k€/an), 100 irrigants gagnant chacun 3 000 € de VA/an,
filières +75 k€/an (valeur du tableau ; le texte indique 50 k€, le tableau et les totaux utilisent 75).
Analyse économique : 50 ans (t = 0 à 49), 2,5 %. Analyse financière : 20 ans, 8 %, emprunt du
gestionnaire sur 20 ans à 2 %.

Valeurs publiées : VAN 1 158 k€ (irrigants 1 453, filières 2 105, financeurs −2 400) ; annuité
220 164 €/an, soit 2 202 € par irrigant ; FNTA −3 943 € ; subvention d'équilibre > 51 % ; 65 % pour
500 €/an de bénéfice.

    python -m pytest tests -q        (ou : python tests/test_guide_annexe6.py)
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from moteur import acb  # noqa: E402

I, S, N_IRR, OM, VA_IRR, VA_FIL = 6e6, 0.40, 100, 120e3, 300e3, 75e3
HORIZON, A = 50, 0.025


def flux_acteurs():
    return {"irrigants": acb.chronique(-I * (1 - S), VA_IRR - OM, HORIZON),
            "filieres": acb.chronique(0.0, VA_FIL, HORIZON),
            "financeurs": acb.chronique(-I * S, 0.0, HORIZON)}


def test_van_par_acteur():
    v = acb.van_par_acteur(flux_acteurs(), A)
    assert abs(v["irrigants"] / 1e3 - 1453) < 1.5
    assert abs(v["filieres"] / 1e3 - 2105) < 1.5
    assert abs(v["financeurs"] / 1e3 + 2400) < 0.01
    assert abs(v["total"] / 1e3 - 1158) < 1.5


def test_premieres_annees_actualisees():
    f = flux_acteurs()["irrigants"]
    assert round(f[1] / 1.025 / 1e3) == 176 and round(f[2] / 1.025 ** 2 / 1e3) == 171


def test_annuite_emprunt():
    a = acb.annuite_emprunt(I, S, 0.02, 20)
    assert abs(a - 220164) < 5
    assert round(a / N_IRR) == 2202


def fnta_irrigant(s):
    net = 3000 - 1200 - acb.annuite_emprunt(I, s, 0.02, 20) / N_IRR
    return acb.fnta([net] * 20, 0.08)


def test_fnta_negatif():
    assert abs(fnta_irrigant(S) + 3943) < 6   # le guide arrondit l'annuité à 2 202 €
    assert acb.quadrant(1158e3, fnta_irrigant(S))["cas"] == "2"   # souhaitable mais à aider


def test_taux_subvention_equilibre():
    s0 = acb.taux_subvention_equilibre(fnta_irrigant)
    assert 0.50 < s0 < 0.52                      # « plus de 51 % »
    cible_500 = acb.fnta([500] * 20, 0.08)       # 500 € de bénéfice par an
    s500 = acb.taux_subvention_equilibre(fnta_irrigant, cible_500)
    assert 0.64 < s500 < 0.66                    # « 65 % »


if __name__ == "__main__":
    n = 0
    for nom, f in list(globals().items()):
        if nom.startswith("test_") and callable(f):
            f()
            n += 1
            print("ok ", nom)
    print(f"{n} tests réussis")
