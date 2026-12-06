# -*- coding: utf-8 -*-
"""
Compte de l'irrigation d'une exploitation type (repris d'app_cout_irrigation_v3)
==============================================================================
Reprend, pour un type d'exploitation et une année simulée, la chaîne de calcul de ``app_cout_irrigation_v3/
moteur/calcul.py`` (fonctions ``simuler``, ``capital_acces``, ``calcul_redevance``) :

* volume prélevé = volume apporté / efficience du matériel ;
* coût par poste : énergie (€/m³ prélevé, sauf eau livrée sous pression), redevance de l'agence de l'eau
  (taux selon la catégorie ZRE / hors ZRE et l'origine, seuil d'assujettissement), matériel (annuité du CAPEX net
  de subvention + maintenance), main-d'œuvre, accès à la ressource (annuité de l'ouvrage, part fixe et part
  volumétrique d'ASA) ;
* annualisation a = i (1 + i)^n / ((1 + i)^n − 1) ;
* charges fixes (dues même sans irriguer) et variables ; coût total avec et sans subvention ;
* gain = (rendement irrigué − rendement pluvial) × prix, culture par culture ; bilan = gain − coût ;
* seuils : prix minimal qui couvre le coût, gain de rendement minimal.

Les paramètres viennent du référentiel de la v3 (``donnees/referentiels/irrigation_v3.json``, extrait par
``outils/extraire_referentiel_v3.py`` avec la référence bibliographique de chaque valeur).

Ce compte est une **lecture** du résultat : le moteur de scénario compte déjà l'énergie, la redevance et l'ASA
dans la marge brute, et l'amortissement du matériel dans les charges de structure et les annuités du type (RICA).
Il n'est pas ajouté une seconde fois au revenu.
"""
from __future__ import annotations

import json
import math
import os
from typing import Any, Dict, Optional

ICI = os.path.dirname(os.path.abspath(__file__))
REF_V3 = os.path.join(os.path.dirname(ICI), "donnees", "referentiels", "irrigation_v3.json")
_REF: Optional[Dict[str, Any]] = None

POSTES = [("energie", "Énergie"), ("redevance", "Redevance de prélèvement"), ("equipement", "Matériel (annuité + maintenance)"),
          ("main_oeuvre", "Main-d'œuvre"), ("acces", "Accès à la ressource")]


def referentiel() -> Dict[str, Any]:
    global _REF
    if _REF is None:
        with open(REF_V3, encoding="utf-8") as f:
            _REF = json.load(f)
    return _REF


def _v(bloc: Dict[str, Any], objet: str, code: str, defaut: float = 0.0) -> float:
    try:
        return float(bloc[objet][code]["valeur"])
    except (KeyError, TypeError, ValueError):
        return defaut


def annualisation(taux: float, duree: float) -> float:
    if not duree or duree <= 0:
        return 0.0
    if not taux:
        return 1.0 / duree
    k = (1 + taux) ** duree
    return taux * k / (k - 1)


def type_source(nom: str) -> str:
    n = (nom or "").lower()
    if "forage" in n:
        return "forage"
    if "cours" in n:
        return "cours_eau"
    if "asa" in n or "réseau" in n:
        return "asa"
    if "pompage" in n and "retenue" in n:
        return "retenue_pompage"
    if "retenue" in n:
        return "retenue_collinaire"
    return "autre"


def compte_irrigation(irr_ha: float, v_prel: float, gain: float, materiel: Dict[str, float], source: str,
                      zre: bool = True, deja_amorti: bool = True, gain_t: float = 0.0, prix_moyen: float = 0.0,
                      subv_equipement: Optional[float] = None, subv_acces: Optional[float] = None) -> Dict[str, Any]:
    """Compte annuel de l'irrigation d'une exploitation (€/an).

    irr_ha : surface irriguée ; v_prel : volume prélevé (m³) ; gain : supplément de produit dû à l'irrigation (€) ;
    materiel : {équipement du référentiel: part de la surface} ; source : type d'accès du référentiel ;
    deja_amorti : l'ouvrage d'accès est amorti (cas général des irrigants installés), le matériel ne l'est pas
    (renouvellement) ; gain_t et prix_moyen : pour les seuils.
    """
    R = referentiel()
    eq, acc, red_b, en = R["equipement"], R["acces"], R["redevance"], R["energie"]
    i_eq = _v(eq, "Général", "taux_actualisation", 0.03)
    s_eq = _v(eq, "Général", "taux_subvention", 0.4) if subv_equipement is None else subv_equipement
    # --- matériel ---
    capex_eq = maint = mo = 0.0
    annuite_eq = annuite_eq_sans = 0.0
    eff_pond = 0.0
    tot_part = sum(materiel.values()) or 1.0
    for nom, part in materiel.items():
        ha = irr_ha * part / tot_part
        c = _v(eq, nom, "capex_ha") * ha
        a = annualisation(i_eq, _v(eq, nom, "duree_vie", 15))
        capex_eq += c
        annuite_eq += c * (1 - s_eq) * a
        annuite_eq_sans += c * a
        maint += _v(eq, nom, "maintenance_pct") * ha  # €/ha/an dans le référentiel
        mo += _v(eq, nom, "mo_eur_ha") * ha
        eff_pond += _v(eq, nom, "efficience", 1.0) * part / tot_part
    # --- accès ---
    tsrc = type_source(source)
    i_acc = _v(acc, "Général", "taux_actualisation", 0.03)
    s_acc = (_v(acc, source, "taux_subvention", _v(acc, "Général", "taux_subvention", 0.7)) if subv_acces is None
             else subv_acces)
    n_ouv = _v(acc, source, "duree_vie", 30)
    capex_acc = capex_pompe = 0.0
    if tsrc == "forage":
        capex_pompe = _v(acc, source, "pompe_abri")
        capex_acc = (_v(acc, source, "dossier_etude") + _v(acc, source, "raccordement_electrique")
                     + _v(acc, source, "foration_ml") * _v(acc, source, "profondeur", 50) + capex_pompe)
    elif tsrc == "cours_eau":
        capex_acc = _v(acc, source, "capex_station")
    elif tsrc == "asa":
        capex_acc = _v(acc, source, "capex_branchement")
    elif tsrc.startswith("retenue"):
        rempl = max(_v(acc, "Général", "taux_remplissage", 1.0), 0.01)
        capex_acc = math.ceil(v_prel / rempl / 1000.0) * 1000.0 * _v(acc, source, "cout_stockage")
    reseau = 0.0 if tsrc == "asa" else _v(acc, "Général", "distance_amenee") * _v(acc, "Général", "cout_tuyau_ml")
    an_acc_brut = ((capex_acc - capex_pompe) * annualisation(i_acc, n_ouv)
                   + capex_pompe * annualisation(i_acc, _v(acc, source, "duree_vie_pompe", n_ouv))
                   + reseau * annualisation(i_acc, _v(acc, "Général", "duree_vie_reseau", 30)))
    an_acc = 0.0 if deja_amorti else an_acc_brut * (1 - s_acc)
    an_acc_sans = 0.0 if deja_amorti else an_acc_brut
    part_fixe = _v(acc, source, "part_fixe") * irr_ha
    part_vol = _v(acc, source, "part_volumetrique") * v_prel
    # --- énergie (eau livrée sous pression par l'ASA : comprise dans la part volumétrique) ---
    prix_en = float(en.get("prix_energie_m3", {}).get("valeur", 0.07))
    part_pompe = _v(acc, source, "part_remplissage_pompe") if tsrc.startswith("retenue") else 0.0
    energie = 0.0 if tsrc == "asa" else v_prel * (1 + part_pompe) * prix_en
    # --- redevance Adour-Garonne ---
    origine = "souterraine" if tsrc == "forage" else "superficielle"
    cat = 2 if zre else 1
    if zre and tsrc == "retenue_collinaire":
        cat = 1  # art. L213-10-9 C. env. : retenue collinaire au tarif de catégorie 1
    taux_c = float(red_b.get(f"cat{cat}_{origine}", {}).get("valeur", 0.0))
    seuil = float(red_b.get(f"seuil_cat{cat}", {}).get("valeur", 7000.0 if cat == 2 else 10000.0))
    redevance = 0.0 if (tsrc == "asa" or v_prel < seuil) else v_prel * taux_c / 100.0
    # --- totaux ---
    montants = {"energie": energie, "redevance": redevance, "equipement": annuite_eq + maint, "main_oeuvre": mo,
                "acces": an_acc + part_fixe + part_vol}
    total = sum(montants.values())
    fixes = annuite_eq + maint + an_acc + part_fixe
    variables = energie + redevance + part_vol + mo
    aide = (annuite_eq_sans - annuite_eq) + (an_acc_sans - an_acc)
    total_sans = total + aide
    bilan = gain - total
    return {
        "irr_ha": irr_ha, "volume_preleve": v_prel, "efficience_materiel": eff_pond, "source": source, "zre": zre,
        "postes": [{"cle": k, "libelle": l, "montant": montants[k], "part": montants[k] / total if total else 0.0}
                   for k, l in POSTES],
        "total": total, "par_ha": total / irr_ha if irr_ha else 0.0, "par_m3": total / v_prel if v_prel else 0.0,
        "fixes": fixes, "variables": variables, "part_fixes": fixes / total if total else 0.0,
        "aide_publique_annuelle": aide, "total_sans_subvention": total_sans,
        "capex": {"materiel": capex_eq, "subvention_materiel": capex_eq * s_eq, "acces": capex_acc + reseau,
                  "subvention_acces": (capex_acc + reseau) * s_acc, "acces_amorti": deja_amorti},
        "redevance": {"categorie": cat, "origine": origine, "taux_c_m3": taux_c, "seuil": seuil,
                      "incluse_asa": tsrc == "asa"},
        "gain": gain, "bilan": bilan, "bilan_par_ha": bilan / irr_ha if irr_ha else 0.0,
        "bilan_sans_subvention": gain - total_sans,
        "seuil_prix": total / gain_t if gain_t > 0 else None, "prix_moyen": prix_moyen,
        "seuil_prix_sans_subvention": total_sans / gain_t if gain_t > 0 else None,
        "seuil_gain_t": total / prix_moyen if prix_moyen > 0 else None, "gain_t": gain_t,
    }


def compte_type(sim_type: Dict[str, Any], t: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Compte de l'irrigation d'un type à partir du résultat simulé (``exploitation.simuler``) et de sa fiche."""
    lignes = [l for l in sim_type.get("lignes", []) if l["irrigue"]]
    if not lignes:
        return None
    irr_ha = sum(l["ha"] for l in lignes)
    gain_t = sum((l["rendement"] - l["y0"]) * l["ha"] for l in lignes)
    gain = sum((l["rendement"] - l["y0"]) * l["ha"] * (l["produit"] / l["production"] if l["production"] else 0.0)
               for l in lignes)
    prix_moyen = gain / gain_t if gain_t > 0 else 0.0
    return compte_irrigation(irr_ha, sim_type.get("volume_preleve", 0.0), gain,
                             t.get("materiel") or {"Enrouleur-canon": 1.0}, t.get("source_eau") or "Forage individuel",
                             t.get("zre", True), t.get("acces_amorti", True), gain_t, prix_moyen)
