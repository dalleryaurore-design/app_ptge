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

Depuis le 08/12/2026, ce coût complet entre dans le compte des types (``scenario.couts_fixes_irrigation``) : entretien et
main-d'œuvre salariée dans l'EBE, annuités du matériel et de l'accès entre l'EBE et le revenu ; l'irrigation de l'exploitation
moyenne du RICA, déjà comprise dans les charges reprises du RICA, est retirée pour ne pas la compter deux fois.
"""
from __future__ import annotations

import json
import math
import os
from typing import Any, Dict, List, Optional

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


def empreinte() -> str:
    """Empreinte des valeurs du référentiel (clé du cache de calcul : une valeur changée dans Grist invalide les résultats)."""
    import hashlib
    R = referentiel()
    vals = [(b, o, p, x.get("valeur")) for b in ("equipement", "acces") for o, ps in R[b].items() for p, x in ps.items()]
    vals += [(b, p, x.get("valeur")) for b in ("redevance", "energie") for p, x in R[b].items()]
    return hashlib.sha1(json.dumps(vals, default=str).encode()).hexdigest()[:12]


def appliquer_grist(lignes: List[Dict[str, Any]]) -> int:
    """Remplace les valeurs du référentiel par celles de la table Grist « Referentiel_irrigation » (codes bloc.objet.paramètre).
    Valeurs nationales : elles valent pour tous les PTGE. Renvoie le nombre de valeurs appliquées."""
    R = referentiel()
    n = 0
    for r in lignes:
        code, v = r.get("Code") or "", r.get("Valeur")
        if not isinstance(v, (int, float)):
            continue
        morceaux = code.split(".")
        bloc = morceaux[0]
        if bloc == "redevance_agences" and len(morceaux) == 3 and morceaux[1] in R.get(bloc, {}):
            R[bloc][morceaux[1]][morceaux[2]] = float(v)
            R[bloc][morceaux[1]]["origine"] = "Grist"
            n += 1
            continue
        if bloc in ("redevance", "energie") and len(morceaux) == 2:
            cible = R.get(bloc, {}).get(morceaux[1])
        elif len(morceaux) == 3:
            cible = R.get(bloc, {}).get(morceaux[1], {}).get(morceaux[2])
        else:
            cible = None
        if isinstance(cible, dict):
            cible["valeur"] = v
            cible["origine"] = "Grist"
            n += 1
    return n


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


def maintenance_ha(eq: Dict[str, Any], nom: str) -> float:
    """Entretien du matériel en €/ha/an. Le référentiel v3 l'exprime en €/ha/an, ou en % du CAPEX quand son unité est « % »
    (même règle que app_cout_irrigation_v3, calcul.py : ``p.est_pourcentage``)."""
    p = (eq.get(nom) or {}).get("maintenance_pct") or {}
    v = _v(eq, nom, "maintenance_pct")
    if "%" in str(p.get("unite", "")) and "ha" not in str(p.get("unite", "")):
        return _v(eq, nom, "capex_ha") * (v / 100.0 if v > 1 else v)
    return v


def capex_materiel(eq: Dict[str, Any], nom: str, ha: float) -> float:
    """CAPEX du matériel pour une surface, **à l'hectare** (08/12/2026) : prix par hectare équipé du référentiel, ou à
    défaut prix d'une unité / surface qu'elle couvre (pivot de 70 000 € pour 33 ha → 2 121 €/ha). Le calcul par unités
    entières de la v3 surdimensionnait les petites surfaces d'un type moyen (un pivot entier pour 5 ha) : un type moyen
    représente des exploitations dont les unités sont partagées ou d'occasion."""
    c_ha = _v(eq, nom, "capex_ha")
    if c_ha <= 0:
        cu, su = _v(eq, nom, "capex_unitaire"), _v(eq, nom, "surface_unitaire")
        c_ha = cu / su if cu > 0 and su > 0 else 0.0
    return c_ha * max(ha, 0.0)


def kwh_relevage(hauteur_m: float) -> float:
    """Énergie électrique pour élever 1 m³ de ``hauteur_m`` mètres : ρ g H / (3,6·10⁶ × rendement du groupe)."""
    rend = max(float(referentiel()["energie"].get("rendement_pompe", {}).get("valeur", 0.6)), 0.1)
    return 9.81 * max(hauteur_m, 0.0) / 3600.0 / rend


def energie_kwh_m3(materiel: Dict[str, float], source: str) -> Dict[str, float]:
    """Électricité consommée par m³ prélevé (kWh/m³) : mise en pression selon le parc de matériel (moyenne pondérée),
    relevage depuis la ressource (forage), remplissage pompé d'une retenue (part pompée × hauteur de remplissage).
    Le matériel sans consommation connue est ignoré dans la moyenne ; parc vide → None (repli au forfait €/m³)."""
    R = referentiel()
    eq, acc = R["equipement"], R["acces"]
    connus = {m: float(p) for m, p in (materiel or {}).items() if _v(eq, m, "energie_kwh_m3") > 0 and float(p) > 0}
    tot = sum(connus.values())
    pression = sum(_v(eq, m, "energie_kwh_m3") * p for m, p in connus.items()) / tot if tot > 0 else None
    tsrc = type_source(source)
    relevage = kwh_relevage(_v(acc, source, "hauteur_relevage")) if tsrc == "forage" else 0.0
    part_pompe = _v(acc, source, "part_remplissage_pompe") if tsrc.startswith("retenue") else 0.0
    remplissage = part_pompe * kwh_relevage(_v(acc, source, "hauteur_remplissage"))
    return {"pression": pression, "relevage": relevage, "remplissage": remplissage,
            "total": None if pression is None else pression + relevage + remplissage}


def agence_de(code: Optional[str]) -> Optional[str]:
    """Clé de l'agence de l'eau (bloc ``redevance_agences`` du référentiel) à partir d'un code ou d'un nom libre."""
    if not code:
        return None
    k = str(code).lower().replace("-", "_").replace(" ", "_").replace("é", "e").replace("ô", "o")
    ags = referentiel().get("redevance_agences", {})
    return next((a for a in ags if a == k or a.startswith(k) or k.startswith(a.split("_")[0])), None)


def taux_redevance(cat: int, origine: str, agence: Optional[str] = None) -> Optional[float]:
    """Taux de redevance irrigation (c€/m³) de l'agence du territoire ; à défaut, barème Adour-Garonne du bloc
    ``redevance`` (historique de la v3, modifiable dans Grist)."""
    R = referentiel()
    a = R.get("redevance_agences", {}).get(agence_de(agence) or "")
    if a and a.get(f"cat{cat}_{origine}") is not None and agence_de(agence) != "adour_garonne":
        return float(a[f"cat{cat}_{origine}"])
    v = R["redevance"].get(f"cat{cat}_{origine}", {}).get("valeur")
    return None if v is None else float(v)


def categorie_redevance(tsrc: str, zre: bool) -> int:
    """Catégorie de redevance (v3) : 2 en ZRE, 1 hors ZRE ; retenue collinaire en catégorie 1 partout (art. L213-10-9
    C. env.) ; retenue remplie par pompage en catégorie 1 si le barème de l'agence le prévoit (« retenue_hors_zre »)."""
    if not zre or tsrc == "retenue_collinaire":
        return 1
    if tsrc == "retenue_pompage" and float(referentiel()["redevance"].get("retenue_hors_zre", {}).get("valeur", 0)) >= 0.5:
        return 1
    return 2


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
                      subv_equipement: Optional[float] = None, subv_acces: Optional[float] = None,
                      agence: Optional[str] = None) -> Dict[str, Any]:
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
        c = capex_materiel(eq, nom, ha)
        a = annualisation(i_eq, _v(eq, nom, "duree_vie", 15))
        capex_eq += c
        annuite_eq += c * (1 - s_eq) * a
        annuite_eq_sans += c * a
        maint += maintenance_ha(eq, nom) * ha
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
    # prix de l'électricité × kWh/m³ (pression du matériel + relevage + remplissage) ; repli au forfait €/m³
    prix_en = float(en.get("prix_energie_m3", {}).get("valeur", 0.07))
    part_pompe = _v(acc, source, "part_remplissage_pompe") if tsrc.startswith("retenue") else 0.0
    kwh = energie_kwh_m3(materiel, source)
    prix_kwh = float(en.get("prix_electricite_kwh", {}).get("valeur", 0.0))
    e_m3 = kwh["total"] * prix_kwh if (kwh["total"] is not None and prix_kwh > 0) else (1 + part_pompe) * prix_en
    energie = 0.0 if tsrc == "asa" else v_prel * e_m3
    # --- redevance Adour-Garonne ---
    origine = "souterraine" if tsrc == "forage" else "superficielle"
    cat = categorie_redevance(tsrc, zre)
    taux_c = taux_redevance(cat, origine, agence) or 0.0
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
        "energie": {"kwh_m3": kwh, "prix_kwh": prix_kwh, "eur_m3": e_m3},
        "redevance": {"categorie": cat, "origine": origine, "taux_c_m3": taux_c, "seuil": seuil, "agence": agence_de(agence),
                      "incluse_asa": tsrc == "asa"},
        "gain": gain, "bilan": bilan, "bilan_par_ha": bilan / irr_ha if irr_ha else 0.0,
        "bilan_sans_subvention": gain - total_sans,
        "seuil_prix": total / gain_t if gain_t > 0 else None, "prix_moyen": prix_moyen,
        "seuil_prix_sans_subvention": total_sans / gain_t if gain_t > 0 else None,
        "seuil_gain_t": total / prix_moyen if prix_moyen > 0 else None, "gain_t": gain_t,
    }


def couts_eau_type(t: Dict[str, Any], prix_energie_m3: float, redevance_saisie: Optional[float] = None,
                   redevance_defaut: float = 0.0208, prix_kwh: Optional[float] = None, agence: Optional[str] = None,
                   materiel: Optional[Dict[str, float]] = None) -> Dict[str, float]:
    """Coût variable unitaire de l'eau d'un type selon sa source (même règles que ``compte_irrigation`` et que la v3).

    * énergie : prix forfaitaire par m³ prélevé, majoré du remplissage pompé d'une retenue ; nulle pour l'ASA (eau livrée
      sous pression, énergie dans la part volumétrique) ;
    * redevance : barème de l'agence, catégorie 2 en ZRE, 1 hors ZRE ; retenue collinaire au tarif de catégorie 1
      (art. L213-10-9 C. env.) ; nulle pour l'ASA (acquittée par le gestionnaire, comprise dans son tarif).
      ``redevance_saisie`` (valeur locale du projet) remplace le barème pour les prélèvements individuels.
    Le seuil d'assujettissement (7 000 ou 10 000 m³) n'est pas appliqué : un type moyen le dépasse.
    """
    R = referentiel()
    src = t.get("source_eau") or ""
    tsrc = type_source(src) if src else ("asa" if t.get("acces") == "asa" else "autre")
    if t.get("acces") == "asa":
        tsrc = "asa"
    part_pompe = _v(R["acces"], src, "part_remplissage_pompe") if tsrc.startswith("retenue") else 0.0
    kwh = energie_kwh_m3(materiel if materiel is not None else (t.get("materiel") or {}), src) if prix_kwh else None
    if tsrc == "asa":
        energie = 0.0
    elif kwh and kwh["total"] is not None:
        energie = prix_kwh * kwh["total"]
    else:
        energie = prix_energie_m3 * (1 + part_pompe)
    if tsrc == "asa":
        red = 0.0
    elif redevance_saisie is not None:
        red = redevance_saisie
    else:
        cat = categorie_redevance(tsrc, t.get("zre", True))
        origine = "souterraine" if tsrc == "forage" else "superficielle"
        taux_c = taux_redevance(cat, origine, agence)
        red = float(taux_c) / 100.0 if taux_c is not None else redevance_defaut
    out = {"energie_m3": energie, "redevance_m3": red, "source": tsrc}
    if kwh and kwh["total"] is not None and tsrc != "asa":
        out["kwh_m3"] = kwh["total"]
    return out


def charges_irrigation_ha(materiel: Dict[str, float]) -> Dict[str, float]:
    """Entretien et main-d'œuvre d'irrigation par hectare irrigué (€/ha/an), moyenne pondérée du parc de matériel (v3)."""
    eq = referentiel()["equipement"]
    tot = sum(materiel.values()) or 0.0
    if not tot:
        return {"maintenance": 0.0, "main_oeuvre": 0.0}
    return {"maintenance": sum(maintenance_ha(eq, n) * p for n, p in materiel.items()) / tot,
            "main_oeuvre": sum(_v(eq, n, "mo_eur_ha") * p for n, p in materiel.items()) / tot}


# Levier « efficience » : conversion d'une part du parc de matériel vers un matériel plus efficient (référentiel v3)
MATERIELS_CIBLES = ("Pivot", "Rampe", "Goutte-à-goutte surfacique", "Goutte-à-goutte enterré")


def conversion_parc(materiel: Dict[str, float], cible: str, adoption: float) -> Optional[Dict[str, Any]]:
    """Une part ``adoption`` de chaque matériel moins efficient que ``cible`` est remplacée par ``cible``.
    Renvoie le parc après conversion, la part de surface convertie, l'efficience moyenne avant et après (moyenne pondérée
    par la surface, comme l'efficience des types), le coût d'investissement et la durée de vie du matériel cible,
    et les écarts d'entretien et de main-d'œuvre par hectare converti. None si le parc est inconnu."""
    eq = referentiel()["equipement"]
    tot = sum(float(v) for v in (materiel or {}).values())
    if tot <= 0 or cible not in eq:
        return None
    avant = {k: float(v) / tot for k, v in materiel.items()}
    apres = dict(avant)
    e_c = _v(eq, cible, "efficience")
    conv = {}
    for m, p in avant.items():
        if m != cible and _v(eq, m, "efficience", 1.0) < e_c:
            x = p * adoption
            apres[m] -= x
            apres[cible] = apres.get(cible, 0.0) + x
            conv[m] = x
    part = sum(conv.values())
    eff = lambda parc: sum(_v(eq, m, "efficience") * p for m, p in parc.items())  # noqa: E731
    moy = lambda f: sum(x * (f(cible) - f(m)) for m, x in conv.items()) / part if part else 0.0  # noqa: E731
    # énergie de pompage par m³ selon la pression de service (INRAE 2020, pompage individuel) : rapport parc après / avant,
    # 1 si un matériel du parc n'a pas de valeur
    kwh = lambda parc: sum(_v(eq, m, "energie_kwh_m3") * p for m, p in parc.items())  # noqa: E731
    connu = all(_v(eq, m, "energie_kwh_m3") > 0 for m in apres if apres[m] > 1e-12)
    f_en = kwh(apres) / kwh(avant) if connu and kwh(avant) > 0 else 1.0
    return {"cible": cible, "parc_avant": avant, "parc_apres": apres, "converti": conv, "part_convertie": part,
            "facteur_energie": f_en,
            "efficience_avant": eff(avant), "efficience_apres": eff(apres),
            "capex_ha": _v(eq, cible, "capex_ha"), "duree": _v(eq, cible, "duree_vie", 15.0),
            "delta_entretien_ha": moy(lambda m: maintenance_ha(eq, m)),
            "delta_main_oeuvre_ha": moy(lambda m: _v(eq, m, "mo_eur_ha"))}


# ---------------------------------------------------------------------------------------------
# Compte de résultat d'une exploitation type au format de l'annexe 5 du guide INRAE (2019, p. 116-120)
# ---------------------------------------------------------------------------------------------
# Détail des charges opérationnelles hors irrigation (€/ha) de l'exemple pédagogique de l'annexe 5 : sert seulement à
# RÉPARTIR la charge opérationnelle de chaque culture (RICA) entre postes ; le guide prévient que ces valeurs ne sont pas
# exactes. Irrigation forfaitaire et volumétrique : calculées par le moteur (part fixe ASA, énergie, redevance, tarifs).
POSTES_OPE = ["Semences", "Engrais", "Phytosanitaires", "Récolte / séchage", "Autres charges opérationnelles", "Assurance récolte"]
_DETAIL_ANNEXE5 = {"mais": [150, 230, 110, 250, 50, 60], "soja": [50, 90, 70, 90, 44, 50], "ble": [80, 160, 120, 90, 23, 50],
                   "tournesol": [80, 100, 80, 90, 30, 30], "mais_semence": [300, 250, 110, 400, 60, 100]}
_FAMILLE = {"mais_grain": "mais", "mais_fourrage": "mais", "sorgho": "mais", "mais_semence": "mais_semence", "soja": "soja",
            "ble": "ble", "ble_dur": "ble", "orge": "ble", "tournesol": "tournesol", "colza": "tournesol"}


def detail_charges_ope(culture: str, charges_ope_ha: float) -> Optional[List[float]]:
    """Répartition indicative (annexe 5) d'une charge opérationnelle à l'hectare ; None si la culture n'y figure pas."""
    d = _DETAIL_ANNEXE5.get(_FAMILLE.get(culture, ""))
    if not d:
        return None
    s = sum(d)
    return [charges_ope_ha * x / s for x in d]


def compte_resultat(sim: Dict[str, Any], t: Dict[str, Any], part_ci_structure: float) -> Dict[str, Any]:
    """Soldes intermédiaires de gestion et valeur ajoutée d'une exploitation type, présentés comme l'annexe 5.

    sim : résultat de ``exploitation.simuler`` pour un type (une année) ; t : fiche du type (charges RICA).
    La VA est calculée de deux façons, qui doivent coïncider :
      soustractive : production − consommations intermédiaires (charges opérationnelles, eau, part CI des charges de structure) ;
      additive (annexe 5) : EBE − aides + charges de structure qui ne sont pas des consommations intermédiaires
      (fermage, impôts fonciers, charges sociales de l'exploitant, frais de personnel).
    Le moteur ne distingue pas amortissements et frais financiers : les « annuités » du RICA (remboursements) en tiennent lieu
    pour passer de l'EBE au revenu disponible.
    """
    lignes_cult = []
    det_tot = [0.0] * len(POSTES_OPE)
    non_detaille = 0.0
    for l in sim["lignes"]:
        ha = l["ha"]
        d = detail_charges_ope(l["culture"], l["charges_ope"] / ha if ha else 0.0)
        if d:
            det_tot = [a + b * ha for a, b in zip(det_tot, d)]
        else:
            non_detaille += l["charges_ope"]
        lignes_cult.append({"libelle": l["libelle"], "ha": ha, "irrigue": l["irrigue"], "rendement": l["rendement"],
                            "volume_m3_ha": l["apport_mm"] * 10.0 if l["irrigue"] else 0.0,
                            "prix": l["produit"] / l["production"] if l.get("production") else 0.0,
                            "produit_ha": l["produit"] / ha if ha else 0.0,
                            "detail_ha": d, "charges_ope_ha": l["charges_ope"] / ha if ha else 0.0,
                            "eau_ha": l["eau"] / ha if ha else 0.0, "marge_brute_ha": l["marge_brute"] / ha if ha else 0.0})
    cs = sim["charges_structure"]
    non_ci = (1 - part_ci_structure) * cs
    sal = sim.get("mo_salariee_var", 0.0)   # charges de personnel de l'irrigation : rémunération du travail, donc dans la VA
    # coût complet de l'eau : entretien du parc et main-d'œuvre salariée d'irrigation du type, moins l'irrigation de
    # l'exploitation moyenne du RICA déjà dans les charges de structure (partie consommations intermédiaires et salaires)
    irr_struct = (sim.get("maintenance_irrigation_base", 0.0) + sim.get("mo_irrigation_salariee", 0.0)
                  - sim.get("rica_irrigation_ebe", 0.0))
    sal_irr = sim.get("mo_irrigation_salariee", 0.0) - (sim.get("rica_irrigation_ebe", 0.0) - sim.get("rica_irrigation_ci", 0.0))
    va_add = sim["ebe"] - sim["aides"] + non_ci + sal + sal_irr
    return {
        "cultures": lignes_cult, "postes_ope": list(zip(POSTES_OPE, det_tot)), "ope_non_detaille": non_detaille,
        # cascade de l'annexe 5 : l'irrigation forfaitaire (part fixe ASA) et l'atelier d'élevage entrent dans la marge brute
        "produit_ventes": sim["produit"],   # cultures + atelier "produit_cultures": sim["produit_cultures"], "atelier_produit": sim["atelier_produit"],
        "charges_ope": sim["charges_ope"], "eau_variable": sim["eau_reel"] + sim["eau_transfert"],
        "eau_transfert": sim["eau_transfert"], "part_fixe": sim["part_fixe"], "atelier_charges": sim["atelier_charges"],
        "marge_brute": sim["marge_brute"] + sim["atelier_produit"] - sim["atelier_charges"] - sim["part_fixe"], "charges_structure": cs, "structure_ci": part_ci_structure * cs,
        "structure_non_ci": non_ci, "leviers_om": sim["leviers_om"], "maintenance_irrigation_var": sim.get("maintenance_irrigation_var", 0.0),
        "irrigation_structure": irr_struct, "annuite_irrigation": sim.get("annuite_irrigation", 0.0),
        "cout_complet_eau": sim.get("cout_complet_eau", 0.0),
        "mo_salariee_var": sal, "travail_familial_libere": sim.get("travail_familial_libere", 0.0),
        "aides": sim["aides"], "ebe": sim["ebe"], "revenu": sim["revenu"],
        "annuites": sim["ebe"] - sim["revenu"],   # annuités RICA + annuités nettes des investissements des leviers
        "va": sim["va"], "va_additive": va_add, "ecart_va": va_add - sim["va"],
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
                             t.get("zre", True), t.get("acces_amorti", True), gain_t, prix_moyen,
                             t.get("taux_subvention_materiel"), t.get("taux_subvention_acces"), t.get("agence_eau"))
