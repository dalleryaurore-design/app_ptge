# -*- coding: utf-8 -*-
"""
Moteur de scénarios
===================
    contexte      données du territoire + hypothèses (avec les valeurs modifiées par le projet)
    preparer_type applique au type : trajectoire de référence (climat, prix, intrants, adaptation
                  spontanée), année type (médiane, sèche 1/5, 1/10) et leviers du scénario
    simuler       pour chaque année type : offre en eau, besoins, répartition, exploitations,
                  agrégation (territoire, sous-bassins, filières, hydrologie, coûts des actions)
    evaluer       écarts au scénario de référence, VAN économique (collectivité) et financière
                  (irrigants), coût public, récupération des coûts, coût-efficacité

Le scénario de référence est un scénario sans levier : il intègre ce qui se produirait de toute
façon (climat, volume prélevable réduit, prix, adaptation spontanée, structures). La situation
actuelle (horizon 2025) sert de point de départ et de base aux seuils des filières.
"""
from __future__ import annotations

import copy
import json
import os
from typing import Any, Dict, List, Optional

from . import courbes, exploitation, programme as P, repartition

ICI = os.path.dirname(os.path.abspath(__file__))
DONNEES = os.path.join(ICI, "..", "donnees")
CROISSANCE_AEP_HORIZON = 0.04  # +4 % de besoins d'eau potable à l'horizon (démographie), hypothèse
INDUSTRIE_MM3 = 0.9
ESQUIVE_CULTURES = ("mais_grain", "mais_fourrage")


# ---------------------------------------------------------------------------------------------
# Contexte
# ---------------------------------------------------------------------------------------------
TERRITOIRES = {"demo": "territoire_demo.json", "garonne_amont": "territoire_garonne_amont.json"}


def territoire_actif() -> str:
    """Territoire chargé : variable d'environnement TERRITEAU_TERRITOIRE (demo ou garonne_amont), sinon Garonne Amont
    si son fichier existe, sinon la démonstration."""
    t = os.environ.get("TERRITEAU_TERRITOIRE")
    if t in TERRITOIRES:
        return t
    return "garonne_amont" if os.path.exists(os.path.join(DONNEES, TERRITOIRES["garonne_amont"])) else "demo"


def charger_donnees(territoire: Optional[str] = None) -> Dict[str, Any]:
    t = territoire or territoire_actif()
    with open(os.path.join(DONNEES, TERRITOIRES[t]), encoding="utf-8") as f:
        d = json.load(f)
    d.setdefault("id", t)
    P.charger_fichier(d, DONNEES)   # programme d'actions lu dans un livrable : point nodal et scénario « PTGE adopté »
    return d


REFERENCE_DEFAUT = {"climat": "central", "marche": "tendanciel", "intrants": "tendanciel", "adaptation": "moderee",
                    "structures": "tendance", "horizon": "2050", "regle": "uniforme", "cadre": "long"}
# Cadre d'analyse (décision Q5 du 07/12/2026) : long terme (durée d'analyse des hypothèses, état à l'horizon choisi) ou
# programme d'actions sur 5 ou 10 ans à partir de 2026 (état 2031 ou 2036, durée 5 ou 10 ans). Valeur résiduelle : non comptée
# sur le long terme (guide INRAE 2019, p. 68-69 : « ne tenir compte ni de la valeur résiduelle ni des coûts de déconstruction ») ;
# comptée dans les cadres courts, faute de quoi un ouvrage de 40 ans serait imputé à 5 ou 10 ans de bénéfices.
ANNEE_DEBUT_ANALYSE = 2026
CADRES = {"long": ("Long terme (durée d'analyse des hypothèses)", None, None),
          "p5": ("Programme sur 5 ans (2026-2031)", "2031", 5), "p10": ("Programme sur 10 ans (2026-2036)", "2036", 10)}


def contexte(data: Dict[str, Any], valeurs: Optional[Dict[str, Any]] = None,
             reference: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
    """Contexte de calcul. ``valeurs`` : {clé d'hypothèse: valeur} saisies par le projet."""
    valeurs = valeurs or {}
    ctx: Dict[str, Any] = {"data": data}
    hyp = {h["cle"]: h["valeur"] for h in data["hypotheses"]}
    hyp.update({k: v for k, v in valeurs.items()})
    ctx["hyp"] = hyp
    cultures = copy.deepcopy(data["cultures"])
    for cle, v in hyp.items():
        if cle.startswith("prix.") and cle[5:] in cultures and isinstance(v, (int, float)):
            cultures[cle[5:]]["prix"] = float(v)
    ctx["cultures"] = cultures
    for k in ("taux_actualisation_collectif", "taux_actualisation_prive", "duree_analyse", "duree_analyse_privee",
              "multiplicateur_tertiaire", "part_ci_structure", "part_consommee", "seuil_revenu_par_uta_familiale",
              "reduction_reglementaire_pct", "prix_energie_m3", "redevance_m3"):
        ctx[k] = float(hyp[k])
    ctx["eau"] = dict(data["eau"], energie_m3=ctx["prix_energie_m3"], redevance_m3=ctx["redevance_m3"])
    ctx["reference"] = dict(REFERENCE_DEFAUT, **(reference or {}))
    _, h_cadre, n_cadre = CADRES.get(ctx["reference"].get("cadre") or "long", CADRES["long"])
    if h_cadre and h_cadre in data["horizons"]:
        ctx["reference"]["horizon"] = h_cadre
        ctx["duree_analyse"] = float(n_cadre)
        ctx["duree_analyse_privee"] = min(ctx["duree_analyse_privee"], float(n_cadre))
    ctx["valeur_residuelle"] = bool(h_cadre and h_cadre in data["horizons"])
    ctx["leviers"] = {l["id"]: l for l in data["leviers"]}
    ctx["annees"] = data["annees_types"]
    ctx["abaques"] = courbes.lire_abaques(os.path.join(DONNEES, "abaques", data.get("abaques", data.get("id", "demo"))))
    ctx["vp_actuel"] = sum(t["nombre"] * t["v_attribue"] for t in data["types"])
    return ctx


def _par_id(liste, i):
    for x in liste:
        if x["id"] == i:
            return x
    return liste[0]


def _f(x: float, fh: float) -> float:
    """Applique une fraction d'horizon à un facteur multiplicatif."""
    return 1.0 + (x - 1.0) * fh


def annualisation(taux: float, duree: float) -> float:
    """Facteur de recouvrement du capital (repris de app_cout_irrigation_v3, moteur/calcul.py)."""
    if not duree or duree <= 0:
        return 0.0
    if not taux:
        return 1.0 / duree
    k = (1 + taux) ** duree
    return taux * k / (k - 1)


def params_leviers(ctx, leviers: Dict[str, Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    """Paramètres complets des leviers d'un scénario (défauts de la bibliothèque + valeurs du scénario)."""
    out = {}
    for lid, p in (leviers or {}).items():
        if lid not in ctx["leviers"]:
            continue
        base = ctx["leviers"][lid]
        q = dict(base["parametres"])
        q.update(p or {})
        out[lid] = q
    return out


# ---------------------------------------------------------------------------------------------
# Préparation d'un type
# ---------------------------------------------------------------------------------------------
def preparer_type(ctx, t: Dict[str, Any], lev: Dict[str, Dict[str, Any]], annee: Dict[str, Any], horizon: str,
                  offre: Dict[str, float]) -> Dict[str, Any]:
    data, ref = ctx["data"], ctx["reference"]
    fh = data["horizons"][str(horizon)]
    fh1 = min(fh, 1.0)
    clim = _par_id(data["trajectoires_climat"], ref["climat"])
    marche = _par_id(data["marches"], ref["marche"])
    intr = _par_id(data["intrants"], ref["intrants"])
    adapt = _par_id(data["adaptations"], ref["adaptation"])
    struct = _par_id(data["structures"], ref["structures"])
    fprix = _f(marche["facteur_prix"], fh1)
    fch = _f(intr["facteur_charges"], fh1)
    fen = _f(intr["facteur_energie"], fh1)
    sol = t["sol"]

    irr = {k: float(v) for k, v in t["irrigue"].items()}
    plu = {k: float(v) for k, v in t["pluvial"].items()}

    # adaptation spontanée (référence) : une part du maïs grain passe au sorgho irrigué ou au tournesol en sec
    m = irr.get("mais_grain", 0.0)
    if m > 0:
        sub = adapt["substitution"][sol]
        s1, s2 = m * sub["sorgho"] * fh1, m * sub["tournesol"] * fh1
        irr["mais_grain"] = m - s1 - s2
        irr["sorgho"] = irr.get("sorgho", 0.0) + s1
        plu["tournesol"] = plu.get("tournesol", 0.0) + s2

    # leviers d'assolement
    sorgho_lev = 0.0
    if "sorgho" in lev and irr.get("mais_grain", 0) > 0:
        x = irr["mais_grain"] * lev["sorgho"]["adoption"]
        irr["mais_grain"] -= x
        irr["sorgho"] = irr.get("sorgho", 0.0) + x
        sorgho_lev = x
    if "soja" in lev and irr.get("mais_grain", 0) > 0:
        x = irr["mais_grain"] * lev["soja"]["adoption"]
        irr["mais_grain"] -= x
        irr["soja"] = irr.get("soja", 0.0) + x

    eff = t["efficience"]
    if "efficience" in lev and irr:
        p = lev["efficience"]
        cible = ctx["leviers"]["efficience"]["effet"]["efficience_cible"]
        if eff < cible:
            eff = eff + (cible - eff) * p["adoption"]
        if not p.get("gel_surfaces", True) and plu.get("ble", 0) > 0:
            x = 0.10 * p["adoption"] * plu["ble"]  # effet rebond : une partie du blé passe en maïs irrigué
            plu["ble"] -= x
            irr["mais_grain"] = irr.get("mais_grain", 0.0) + x

    # facteurs de courbe ; une courbe d'abaque propre au type d'année (par_annee) ne reçoit pas les facteurs d'année
    sens = lambda c: ctx["cultures"][c].get("sensibilite_secheresse", 1.0)  # noqa: E731

    def base_courbe(c):
        cu = ctx["cultures"][c]
        return courbes.courbe(c, sol, cu["courbes"][sol], ctx["abaques"], t.get("pra"), annee["id"],
                              annee.get("calendrier", "C0"))

    def facteurs(c, par_annee=False):
        s = sens(c)
        fa_v, fa_y0, fa_ym = (1.0, 1.0, 1.0) if par_annee else (annee["facteur_besoin"], annee["facteur_y0"], annee["facteur_ymax"])
        fy0 = (1 - (1 - _f(clim["facteur_y0"], fh)) * s) * (1 - (1 - fa_y0) * s)
        fv = _f(clim["facteur_besoin"], fh) * fa_v
        fym = _f(clim["facteur_ymax"], fh) * fa_ym
        if "pilotage" in lev:
            fv *= 1 - ctx["leviers"]["pilotage"]["effet"]["reduction_v95"] * lev["pilotage"]["adoption"]
        if "esquive" in lev and c in ESQUIVE_CULTURES:
            e, a = ctx["leviers"]["esquive"]["effet"], lev["esquive"]["adoption"]
            fv *= 1 - e["reduction_v95"] * a
            fym *= 1 - e["baisse_ymax"] * a
            fy0 *= 1 + e["hausse_y0"] * a
        if "sols" in lev:
            e, a = ctx["leviers"]["sols"]["effet"], lev["sols"]["adoption"]
            fy0 *= 1 + e["hausse_y0"] * a
            fv *= 1 - e["reduction_v95"] * a
        return fy0, fym, fv

    eau = ctx["eau"]
    asa = t["acces"] == "asa"
    cvar_reel = eau["energie_m3"] * fen + (eau["asa_part_volumetrique_m3"] if asa else 0.0)
    cvar = cvar_reel + eau["redevance_m3"] + offre.get("tarif_moyen", 0.0) + offre.get("surcout", 0.0)

    irrigue = []
    for c, ha in irr.items():
        if ha <= 1e-9:
            continue
        cu = ctx["cultures"][c]
        base = base_courbe(c)
        fy0, fym, fv = facteurs(c, base.par_annee)
        prix = cu["prix"] * fprix
        if c == "sorgho" and sorgho_lev > 0 and not lev["sorgho"].get("debouche_garanti", True):
            prix *= 1 - 0.10 * sorgho_lev / ha
        irrigue.append({"culture": c, "libelle": cu["libelle"], "ha": ha, "courbe": base.transformer(fy0, fym, fv),
                        "prix": prix, "charges_ope": cu["charges_ope"] * fch, "efficience": eff,
                        "cvar": cvar, "cvar_reel": cvar_reel, "filiere": cu["filiere"]})
    pluvial = []
    for c, ha in plu.items():
        if ha <= 1e-9:
            continue
        cu = ctx["cultures"][c]
        base = base_courbe(c)
        fy0, _, _ = facteurs(c, base.par_annee)
        pluvial.append({"culture": c, "libelle": cu["libelle"], "ha": ha, "y0": base.y0 * fy0,
                        "prix": cu["prix"] * fprix, "charges_ope": cu["charges_ope"] * fch, "filiere": cu["filiere"]})

    # coûts des leviers à l'exploitation
    irr_ha = sum(x["ha"] for x in irrigue)
    sau = irr_ha + sum(x["ha"] for x in pluvial)
    rp = ctx["taux_actualisation_prive"]
    couts = {}
    if irr_ha > 0 and "pilotage" in lev:
        L, a = ctx["leviers"]["pilotage"], lev["pilotage"]["adoption"]
        couts["pilotage"] = {"capex": L["couts"]["capex_expl"] * a, "om": L["couts"]["om_ha"] * irr_ha * a,
                             "aide": lev["pilotage"]["aide"], "aide_om": 0.0, "duree": L["couts"]["duree"]}
    if irr_ha > 0 and "efficience" in lev and t["efficience"] < ctx["leviers"]["efficience"]["effet"]["efficience_cible"]:
        L, a = ctx["leviers"]["efficience"], lev["efficience"]["adoption"]
        couts["efficience"] = {"capex": L["couts"]["capex_ha"] * irr_ha * a, "om": L["couts"]["om_ha"] * irr_ha * a,
                               "aide": lev["efficience"]["aide"], "aide_om": 0.0, "duree": L["couts"]["duree"]}
    if "sols" in lev:
        L, a = ctx["leviers"]["sols"], lev["sols"]["adoption"]
        couts["sols"] = {"capex": 0.0, "om": L["couts"]["om_ha"] * sau * a, "aide": 0.0,
                         "aide_om": lev["sols"]["aide"], "duree": 1}
    om_brut = sum(c["om"] for c in couts.values())
    aide_om = sum(c["om"] * c["aide_om"] for c in couts.values())
    annuite_nette = sum(c["capex"] * (1 - c["aide"]) * annualisation(rp, c["duree"]) for c in couts.values() if c["capex"])

    fa = (1 - struct["baisse_exploitations"] * fh1 * 0.5)  # agrandissement : la moitié des emplois est conservée
    at = t.get("atelier")
    return {
        "id": t["id"], "nom": t["nom"], "court": t["court"], "sol": sol, "n": t["nombre"], "acces": t["acces"],
        "sous_bassins": t["sous_bassins"], "irrigue": irrigue, "pluvial": pluvial, "efficience": eff,
        "uta": t["uta"], "uta_familiale": t["uta_familiale"], "facteur_emplois": fa,
        "charges_structure": t["charges_structure"], "aides": t["aides"], "annuites": t["annuites"],
        "atelier": at, "prix_fourrage": ctx["cultures"]["mais_fourrage"]["prix"] * fprix,
        "part_fixe": eau["asa_part_fixe_ha"] * irr_ha if asa else 0.0,
        "leviers_om_brut": om_brut, "leviers_om_net": om_brut, "aides_leviers_om": aide_om,
        "leviers_annuite_nette": annuite_nette, "couts_leviers": couts,
        "H": t["v_attribue"], "C": t["v_attribue"] * t["taux_conso_hist"], "S": irr_ha, "irr_ha": irr_ha, "sau": sau,
    }


# ---------------------------------------------------------------------------------------------
# Offre en eau
# ---------------------------------------------------------------------------------------------
def offre_eau(ctx, lev, annee, horizon, ajustement_pct: float = 0.0) -> Dict[str, float]:
    """Volume disponible pour l'agriculture. ``ajustement_pct`` : variation du volume prélevable propre au
    scénario (part des économies rendue au milieu, si négative). Une retenue de substitution réduit d'autant le
    volume prélevable d'été dans le milieu pour sa part « substituée »."""
    data = ctx["data"]
    fh = data["horizons"][str(horizon)]
    clim = _par_id(data["trajectoires_climat"], ctx["reference"]["climat"])
    red = ctx["reduction_reglementaire_pct"] / 100.0 if fh > 0 else 0.0
    vp_cible = ctx["vp_actuel"] * (1 - red) * (1 + ajustement_pct / 100.0)
    substitue = lev["retenue"]["volume_mm3"] * 1e6 * lev["retenue"].get("substitution", 0.0) if "retenue" in lev else 0.0
    vp_cible -= substitue
    naturel = vp_cible * _f(clim["disponibilite"], fh) * annee["disponibilite"]
    ret = lev["retenue"]["volume_mm3"] * 1e6 * annee["fiabilite_retenue"] if "retenue" in lev else 0.0
    reut = lev["reut"]["volume_mm3"] * 1e6 if "reut" in lev else 0.0
    total = naturel + ret + reut
    tarif = 0.0
    if total > 0:
        if ret:
            tarif += lev["retenue"]["tarif_m3"] * ret / total
        if reut:
            tarif += lev["reut"]["tarif_m3"] * reut / total
    return {"vp_cible": vp_cible, "substitue": substitue, "naturel": naturel, "retenue": ret, "reut": reut, "total": total,
            "tarif_moyen": tarif, "surcout": lev["tarification"]["surcout_m3"] if "tarification" in lev else 0.0}


# ---------------------------------------------------------------------------------------------
# Simulation
# ---------------------------------------------------------------------------------------------
def info_repartition(tp: Dict[str, Any]) -> Dict[str, Any]:
    return {"id": tp["id"], "n": tp["n"], "D": exploitation.demande(tp["irrigue"], "v95"), "H": tp["H"], "C": tp["C"],
            "S": tp["S"], "sol": tp["sol"], "tranches": exploitation.tranches(tp["irrigue"])}


def simuler_annee(ctx, lev, annee, horizon, regle: Dict[str, Any], volume_total: Optional[float] = None,
                  ajustement_pct: float = 0.0):
    off = offre_eau(ctx, lev, annee, horizon, ajustement_pct)
    if volume_total is not None:
        off["total"] = volume_total
    tps = [preparer_type(ctx, t, lev, annee, horizon, off) for t in ctx["data"]["types"]]
    infos = [info_repartition(tp) for tp in tps if tp["irrigue"]]
    if regle.get("sans_contrainte"):
        alloc = {i["id"]: None for i in infos}
    else:
        alloc = repartition.repartir(off["total"], infos, regle.get("base", "uniforme"), regle.get("plancher", 0.0))
    sims = {}
    for tp in tps:
        v = alloc.get(tp["id"], 0.0) if tp["irrigue"] else 0.0
        sims[tp["id"]] = exploitation.simuler(tp, v, ctx)
    if regle.get("reallocation") and not regle.get("sans_contrainte"):
        utilise = {i["id"]: sims[i["id"]]["volume_preleve"] for i in infos}
        optimum = {}
        for i in infos:
            tp = next(x for x in tps if x["id"] == i["id"])
            optimum[i["id"]] = exploitation.simuler(tp, None, ctx)["volume_preleve"]
        alloc2 = repartition.reallouer(infos, alloc, utilise, optimum)
        for tp in tps:
            if tp["id"] in alloc2:
                sims[tp["id"]] = exploitation.simuler(tp, alloc2[tp["id"]], ctx)
                sims[tp["id"]]["volume_alloue_initial"] = alloc[tp["id"]]
        alloc = alloc2
    return agreger(ctx, tps, sims, infos, off, lev, horizon)


def agreger(ctx, tps, sims, infos, off, lev, horizon):
    data = ctx["data"]
    fh = min(data["horizons"][str(horizon)], 1.0)
    types = {}
    tot = {k: 0.0 for k in ("va", "ebe", "revenu", "produit", "marge_brute", "aides", "volume_alloue", "volume_preleve",
                            "volume_consomme", "volume_apporte", "eau_transfert", "eau_reel", "leviers_om",
                            "charges_ope", "atelier_produit", "atelier_charges", "charges_structure", "part_fixe")}
    emplois_agri = nb_sous_seuil = 0.0
    besoin = sum(i["D"] * i["n"] for i in infos)
    prod_filiere: Dict[str, float] = {}
    prod_culture: Dict[str, Dict[str, float]] = {}
    for tp in tps:
        s = sims[tp["id"]]
        n = tp["n"]
        for k in tot:
            tot[k] += (s.get(k) or 0.0) * n
        emplois_agri += tp["uta"] * tp["facteur_emplois"] * n
        if s["sous_seuil"]:
            nb_sous_seuil += n
        for l in s["lignes"]:
            pc = prod_culture.setdefault(l["culture"], {"libelle": l["libelle"], "ha": 0.0, "production": 0.0,
                                                         "produit": 0.0, "ha_irrigue": 0.0})
            pc["ha"] += l["ha"] * n
            pc["production"] += l["production"] * n
            pc["produit"] += l["produit"] * n
            if l["irrigue"]:
                pc["ha_irrigue"] += l["ha"] * n
            if l["filiere"]:
                prod_filiere[l["filiere"]] = prod_filiere.get(l["filiere"], 0.0) + l["production"] * n
        types[tp["id"]] = dict(s, n=n, nom=tp["nom"], court=tp["court"], sol=tp["sol"], irr_ha=tp["irr_ha"], sau=tp["sau"],
                               besoin_v95=next((i["D"] for i in infos if i["id"] == tp["id"]), 0.0),
                               emplois=tp["uta"] * tp["facteur_emplois"], couts_leviers=tp["couts_leviers"],
                               sous_bassins=tp["sous_bassins"], efficience=tp["efficience"])
    filieres = {}
    va_fil = emp_fil = 0.0
    for fid, f in data["filieres"].items():
        vol = prod_filiere.get(fid, 0.0)
        va = f["va_par_unite"] * vol
        emp = f["emplois_par_1000"] * vol / 1000.0
        filieres[fid] = {"libelle": f["libelle"], "unite": f["unite"], "volume": vol, "va": va, "emplois": emp,
                         "seuil_part": f["seuil_part"], "statut_seuil": f["statut_seuil"], "source_seuil": f["source_seuil"]}
        va_fil += va
        emp_fil += emp
    # hydrologie
    stockage = off["retenue"] + off["reut"]
    part_stock = stockage / off["total"] if off["total"] > 0 else 0.0
    preleve = tot["volume_preleve"]
    depuis_stock = min(preleve * part_stock, stockage)
    aep = data["territoire"]["aep_total_mm3"] * 1e6 * (1 + CROISSANCE_AEP_HORIZON * fh)
    fuites = lev["fuites_aep"]["volume_mm3"] * 1e6 if "fuites_aep" in lev else 0.0
    aep -= fuites
    industrie = data["territoire"].get("industrie_mm3", INDUSTRIE_MM3) * 1e6
    hydro = {"vp_cible": off["vp_cible"], "disponible": off["total"], "naturel": off["naturel"], "stockage": stockage,
             "attribue": tot["volume_alloue"], "preleve_agri": preleve, "depuis_stockage": depuis_stock,
             "preleve_milieu_agri": preleve - depuis_stock, "consomme_agri": tot["volume_consomme"],
             "restitue_agri": preleve - tot["volume_consomme"], "aep": aep, "industrie": industrie,
             "preleve_milieu_total": preleve - depuis_stock + aep + industrie, "besoin_v95": besoin,
             "economie_aep": fuites}
    # sous-bassins
    sb = {}
    for s in data["territoire"]["sous_bassins"]:
        d = {"nom": s["nom"], "va": 0.0, "revenu": 0.0, "preleve": 0.0, "emplois": 0.0, "exploitations": 0.0, "sous_seuil": 0.0}
        for tp in tps:
            w = tp["sous_bassins"].get(s["id"], 0.0) * tp["n"]
            r = sims[tp["id"]]
            d["va"] += r["va"] * w
            d["revenu"] += r["revenu"] * w
            d["preleve"] += r["volume_preleve"] * w
            d["emplois"] += tp["uta"] * tp["facteur_emplois"] * w
            d["exploitations"] += w
            d["sous_seuil"] += w if r["sous_seuil"] else 0.0
        sb[s["id"]] = d
    tert = ctx["multiplicateur_tertiaire"] * (tot["va"] + va_fil)
    return {"types": types, "tot": tot, "emplois_agri": emplois_agri, "nb_sous_seuil": nb_sous_seuil,
            "filieres": filieres, "va_filieres": va_fil, "emplois_filieres": emp_fil, "tertiaire": tert,
            "hydro": hydro, "sous_bassins": sb, "cultures": prod_culture, "offre": off}


SCALAIRES = [
    ("va", lambda a: a["tot"]["va"]), ("ebe", lambda a: a["tot"]["ebe"]), ("revenu", lambda a: a["tot"]["revenu"]),
    ("produit", lambda a: a["tot"]["produit"]), ("marge_brute", lambda a: a["tot"]["marge_brute"]),
    ("eau_transfert", lambda a: a["tot"]["eau_transfert"]), ("va_filieres", lambda a: a["va_filieres"]),
    ("tertiaire", lambda a: a["tertiaire"]), ("emplois_agri", lambda a: a["emplois_agri"]),
    ("emplois_filieres", lambda a: a["emplois_filieres"]), ("nb_sous_seuil", lambda a: a["nb_sous_seuil"]),
    ("preleve_agri", lambda a: a["hydro"]["preleve_agri"]), ("consomme_agri", lambda a: a["hydro"]["consomme_agri"]),
    ("preleve_milieu_total", lambda a: a["hydro"]["preleve_milieu_total"]),
    ("depuis_stockage", lambda a: a["hydro"]["depuis_stockage"]), ("attribue", lambda a: a["hydro"]["attribue"]),
    ("besoin_v95", lambda a: a["hydro"]["besoin_v95"]),
]


def simuler(ctx, scenario: Dict[str, Any], horizon: Optional[str] = None, regle: Optional[Dict[str, Any]] = None,
            volume_total: Optional[float] = None) -> Dict[str, Any]:
    horizon = horizon or ctx["reference"]["horizon"]
    regle = regle or {"base": ctx["reference"].get("regle", "uniforme")}
    lev = params_leviers(ctx, scenario.get("leviers"))
    annees = {}
    for a in ctx["annees"]:
        annees[a["id"]] = simuler_annee(ctx, lev, a, horizon, regle, volume_total,
                                        float(scenario.get("ajustement_vp_pct", 0) or 0))
    esp = {k: sum(a["poids"] * f(annees[a["id"]]) for a in ctx["annees"]) for k, f in SCALAIRES}
    types_esp = {}
    for tid in annees["mediane"]["types"]:
        types_esp[tid] = {k: sum(a["poids"] * (annees[a["id"]]["types"][tid].get(k) or 0.0) for a in ctx["annees"])
                          for k in ("revenu", "ebe", "va", "volume_preleve", "marge_brute", "produit")}
        t_med = annees["mediane"]["types"][tid]
        types_esp[tid]["seuil_revenu"] = t_med["seuil_revenu"]
        types_esp[tid]["sous_seuil"] = types_esp[tid]["revenu"] < t_med["seuil_revenu"]
    # viabilité : revenu moyen pluriannuel (années types pondérées) comparé au seuil ; une année sèche
    # isolée sous le seuil relève de la résilience (critère distinct), pas de la viabilité
    esp["nb_sous_seuil"] = sum(annees["mediane"]["types"][tid]["n"] for tid, x in types_esp.items() if x["sous_seuil"])
    return {"id": scenario.get("id"), "nom": scenario.get("nom"), "horizon": horizon, "leviers": lev,
            "ajustement_vp_pct": float(scenario.get("ajustement_vp_pct", 0) or 0),
            "annees": annees, "esp": esp, "types_esp": types_esp, "programme": scenario.get("programme"),
            "couts": couts_actions(ctx, lev, annees, scenario.get("programme"))}


# ---------------------------------------------------------------------------------------------
# Coûts des actions et bilans par acteur
# ---------------------------------------------------------------------------------------------
def couts_actions(ctx, lev, annees, prog=None) -> Dict[str, Any]:
    """Investissements, fonctionnement et aides par levier, à l'échelle du territoire."""
    med = annees["mediane"]
    par_levier: Dict[str, Dict[str, float]] = {}
    for tid, t in med["types"].items():
        for lid, c in t["couts_leviers"].items():
            d = par_levier.setdefault(lid, {"capex": 0.0, "aide_capex": 0.0, "om": 0.0, "aide_om": 0.0,
                                            "duree": c["duree"], "porteur": "Exploitants"})
            d["capex"] += c["capex"] * t["n"]
            d["aide_capex"] += c["capex"] * c["aide"] * t["n"]
            d["om"] += c["om"] * t["n"]
            d["aide_om"] += c["om"] * c["aide_om"] * t["n"]
    L = ctx["leviers"]
    recettes_retenue = 0.0
    if "retenue" in lev:
        p, c = lev["retenue"], L["retenue"]["couts"]
        v = p["volume_mm3"] * 1e6
        par_levier["retenue"] = {"capex": c["capex_m3"] * v, "aide_capex": c["capex_m3"] * v * p["aide"],
                                 "om": c["om_m3"] * v, "aide_om": 0.0, "duree": c["duree"], "porteur": "Gestionnaire (ASA, SPL…)"}
        for a in ctx["annees"]:
            h = annees[a["id"]]["hydro"]
            part = h["depuis_stockage"] * (annees[a["id"]]["offre"]["retenue"] / h["stockage"]) if h["stockage"] else 0.0
            recettes_retenue += a["poids"] * part * p["tarif_m3"]
    if "reut" in lev:
        p, c = lev["reut"], L["reut"]["couts"]
        par_levier["reut"] = {"capex": c["capex_total"], "aide_capex": c["capex_total"] * p["aide"],
                              "om": c["om_m3"] * p["volume_mm3"] * 1e6, "aide_om": 0.0, "duree": c["duree"],
                              "porteur": "Collectivité (assainissement)"}
    if "fuites_aep" in lev:
        p, c = lev["fuites_aep"], L["fuites_aep"]["couts"]
        par_levier["fuites_aep"] = {"capex": c["capex_total"], "aide_capex": c["capex_total"] * p["aide"],
                                    "om": 0.0, "aide_om": 0.0, "duree": c["duree"], "porteur": "Collectivités (eau potable)"}
    if P.couts(prog):   # actions du programme non traduites en leviers : coût du livrable, aides plafonnées à 80 %
        par_levier["programme"] = P.couts(prog, ctx["duree_analyse"])
    om_ouvrages = sum(par_levier[k]["om"] for k in ("retenue", "reut", "fuites_aep") if k in par_levier)
    retenue = None
    if "retenue" in par_levier:
        r = par_levier["retenue"]
        annuite_nette = (r["capex"] - r["aide_capex"]) * annualisation(ctx["taux_actualisation_collectif"], r["duree"])
        retenue = {"recettes": recettes_retenue, "om": r["om"], "annuite_nette": annuite_nette,
                   "taux_fonctionnement": recettes_retenue / r["om"] if r["om"] else None,
                   "taux_complet": recettes_retenue / (r["om"] + annuite_nette) if (r["om"] + annuite_nette) else None,
                   "tarif_equilibre_fonctionnement": None}
        vol_livre = recettes_retenue / lev["retenue"]["tarif_m3"] if lev["retenue"]["tarif_m3"] else 0.0
        if vol_livre:
            retenue["tarif_equilibre_fonctionnement"] = r["om"] / vol_livre
            retenue["tarif_equilibre_complet"] = (r["om"] + annuite_nette) / vol_livre
            retenue["volume_livre"] = vol_livre
    return {"par_levier": par_levier, "capex": sum(d["capex"] for d in par_levier.values()),
            "aide_capex": sum(d["aide_capex"] for d in par_levier.values()),
            "om": sum(d["om"] for d in par_levier.values()), "om_ouvrages": om_ouvrages,
            "aide_om": sum(d["aide_om"] for d in par_levier.values()), "retenue": retenue}


def _echeancier(par_levier, N, filtre=None, net=False):
    """Investissements par année (renouvellements compris) sur N ans."""
    ech = [0.0] * (N + 1)
    for lid, d in par_levier.items():
        if filtre and not filtre(lid, d):
            continue
        montant = d["capex"] - (d["aide_capex"] if net else 0.0)
        if montant <= 0:
            continue
        t, duree = 0, max(int(d["duree"]), 1)
        while t < N:
            ech[t] += montant
            t += duree
    return ech


def _residuel(par_levier, N, filtre=None, net=False) -> float:
    """Valeur résiduelle en fin de période (année N) des investissements non amortis : amortissement linéaire sur la
    durée de vie, à partir du dernier renouvellement. Utilisée seulement dans les cadres « programme sur 5 ou 10 ans » :
    le guide INRAE (2019, p. 68-69) recommande de ne pas la compter sur une analyse de 40 à 50 ans."""
    v = 0.0
    for lid, d in par_levier.items():
        if filtre and not filtre(lid, d):
            continue
        montant = d["capex"] - (d["aide_capex"] if net else 0.0)
        if montant <= 0 or N <= 0:
            continue
        duree = max(int(d["duree"]), 1)
        reste = ((N - 1) // duree) * duree + duree - N
        if reste > 0:
            v += montant * reste / duree
    return v


def evaluer(ctx, res: Dict[str, Any], ref: Dict[str, Any]) -> Dict[str, Any]:
    """Écarts à la référence et indicateurs économiques et financiers."""
    d = {k: res["esp"][k] - ref["esp"][k] for k in res["esp"]}
    d_annees = {aid: {k: f(res["annees"][aid]) - f(ref["annees"][aid]) for k, f in SCALAIRES} for aid in res["annees"]}
    lev = res["leviers"]
    couts = res["couts"]
    deploiement = max([p.get("deploiement", 1) for p in lev.values()] or [1])
    ramp = lambda t: min(1.0, t / max(deploiement, 1))  # noqa: E731

    r, N = ctx["taux_actualisation_collectif"], int(ctx["duree_analyse"])
    flux_eco = d["va"] + d["eau_transfert"] + d["va_filieres"] - couts["om_ouvrages"]
    ech = _echeancier(couts["par_levier"], N)
    van_eco = sum(ramp(t) * flux_eco / (1 + r) ** t for t in range(1, N + 1)) - sum(ech[t] / (1 + r) ** t for t in range(N + 1))
    residuel = _residuel(couts["par_levier"], N) if ctx.get("valeur_residuelle") else 0.0
    van_eco += residuel / (1 + r) ** N
    van_induit = van_eco + sum(ramp(t) * d["tertiaire"] / (1 + r) ** t for t in range(1, N + 1))

    rp, Np = ctx["taux_actualisation_prive"], int(ctx["duree_analyse_privee"])
    irrigants = [tid for tid, t in res["annees"]["mediane"]["types"].items() if t["irr_ha"] > 0 or ref["annees"]["mediane"]["types"][tid]["irr_ha"] > 0]
    d_ebe_irr = sum(res["types_esp"][tid]["ebe"] * res["annees"]["mediane"]["types"][tid]["n"]
                    - ref["types_esp"][tid]["ebe"] * ref["annees"]["mediane"]["types"][tid]["n"] for tid in irrigants)
    ech_p = _echeancier(couts["par_levier"], Np, filtre=lambda lid, x: x["porteur"] == "Exploitants", net=True)
    van_priv = sum(ramp(t) * d_ebe_irr / (1 + rp) ** t for t in range(1, Np + 1)) - sum(ech_p[t] / (1 + rp) ** t for t in range(Np + 1))
    van_priv += (ctx.get("valeur_residuelle") or 0) * _residuel(couts["par_levier"], Np, filtre=lambda lid, x: x["porteur"] == "Exploitants", net=True) / (1 + rp) ** Np

    aides_ech = [0.0] * (N + 1)
    for lid, x in couts["par_levier"].items():
        if x["capex"] > 0 and x["aide_capex"] > 0:
            t, duree = 0, max(int(x["duree"]), 1)
            while t < N:
                aides_ech[t] += x["aide_capex"]
                t += duree
    cout_public = sum(aides_ech[t] / (1 + r) ** t for t in range(N + 1)) + \
        sum(ramp(t) * couts["aide_om"] / (1 + r) ** t for t in range(1, N + 1))

    # coût-efficacité (année médiane)
    hm, hr = res["annees"]["mediane"]["hydro"], ref["annees"]["mediane"]["hydro"]
    vol_economise = max(hr["besoin_v95"] - hm["besoin_v95"], 0.0) + hm["economie_aep"]
    vol_mobilise = res["annees"]["mediane"]["offre"]["retenue"] + res["annees"]["mediane"]["offre"]["reut"]
    vol_gagne = vol_economise + vol_mobilise
    cout_annuel = sum(x["capex"] * annualisation(r, x["duree"]) for x in couts["par_levier"].values()) + couts["om"]
    cout_m3 = cout_annuel / vol_gagne if vol_gagne > 0 else None

    # répartition des pertes entre types (dispersion des écarts de revenu en %)
    dist = {}
    for tid, t in res["types_esp"].items():
        pr = ref["types_esp"][tid]["produit"]  # écart de revenu en % du produit brut de référence (base stable)
        dist[tid] = (t["revenu"] - ref["types_esp"][tid]["revenu"]) / pr * 100 if pr else 0.0
    poids = {tid: res["annees"]["mediane"]["types"][tid]["n"] for tid in dist}
    eq = repartition.indicateurs_equite(dist, poids)
    return {"delta": d, "delta_annees": d_annees, "flux_eco": flux_eco, "van_eco": van_eco, "van_induit": van_induit,
            "van_privee": van_priv, "delta_ebe_irrigants": d_ebe_irr, "cout_public": cout_public,
            "cout_annuel": cout_annuel, "vol_economise": vol_economise, "vol_mobilise": vol_mobilise,
            "vol_gagne": vol_gagne, "cout_m3": cout_m3, "deploiement": deploiement, "valeur_residuelle": residuel, "duree": N, "ecarts_revenu_pct": dist,
            "equite": eq, "capex": couts["capex"], "aides": couts["aide_capex"], "om": couts["om"]}


def cout_efficacite_leviers(ctx, scenario, ref) -> List[Dict[str, Any]]:
    """Chaque levier du scénario évalué seul face à la référence."""
    out = []
    for lid, p in (scenario.get("leviers") or {}).items():
        res = simuler(ctx, {"id": lid, "leviers": {lid: p}})
        ev = evaluer(ctx, res, ref)
        out.append({"id": lid, "libelle": ctx["leviers"][lid]["libelle"], "famille": ctx["leviers"][lid]["famille"],
                    "vol_gagne": ev["vol_gagne"], "cout_annuel": ev["cout_annuel"], "cout_m3": ev["cout_m3"],
                    "van_eco": ev["van_eco"], "van_privee": ev["van_privee"], "cout_public": ev["cout_public"],
                    "delta_revenu": ev["delta"]["revenu"]})
    out.sort(key=lambda x: (x["cout_m3"] is None, x["cout_m3"] or 0))
    return out


def sensibilite(data, valeurs, reference, scenario) -> List[Dict[str, Any]]:
    """Sensibilité de la VAN économique à quelques hypothèses (une à la fois, bornes basse et haute)."""
    tests = [
        ("Prix agricoles", {"reference": {"marche": "defavorable"}}, {"reference": {"marche": "favorable"}}),
        ("Énergie et intrants", {"reference": {"intrants": "haut"}}, {"reference": {"intrants": "bas"}}),
        ("Climat", {"reference": {"climat": "stress"}}, {"reference": {"climat": "limite"}}),
        ("Adaptation spontanée", {"reference": {"adaptation": "forte"}}, {"reference": {"adaptation": "faible"}}),
        ("Taux d'actualisation", {"valeurs": {"taux_actualisation_collectif": 0.045}}, {"valeurs": {"taux_actualisation_collectif": 0.02}}),
        ("Baisse du volume prélevable", {"valeurs": {"reduction_reglementaire_pct": 10}}, {"valeurs": {"reduction_reglementaire_pct": 30}}),
    ]
    def van(mod):
        v = dict(valeurs or {}); v.update(mod.get("valeurs", {}))
        r = dict(reference or {}); r.update(mod.get("reference", {}))
        c = contexte(data, v, r)
        ref = simuler(c, {"id": "S0", "leviers": {}})
        return evaluer(c, simuler(c, scenario), ref)["van_eco"]
    centre = van({})
    out = []
    for nom, bas, haut in tests:
        vb, vh = van(bas), van(haut)
        out.append({"parametre": nom, "bas": vb, "haut": vh, "centre": centre, "ecart": abs(vh - vb)})
    out.sort(key=lambda x: -x["ecart"])
    return out
