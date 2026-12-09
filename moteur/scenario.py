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
import math
import json
import os
from typing import Any, Dict, List, Optional

from . import acb, courbes, exploitation, financier, programme as P, repartition

ICI = os.path.dirname(os.path.abspath(__file__))
DONNEES = os.path.join(ICI, "..", "donnees")
CROISSANCE_AEP_HORIZON = 0.04  # +4 % de besoins d'eau potable à l'horizon (démographie), hypothèse
INDUSTRIE_MM3 = 0.9
ESQUIVE_CULTURES = ("mais_grain", "mais_fourrage")


# ---------------------------------------------------------------------------------------------
# Contexte
# ---------------------------------------------------------------------------------------------
TERRITOIRES = {"gabarit": "territoire_gabarit.json", "garonne_amont": "territoire_garonne_amont.json", "isle": "territoire_isle.json"}


def territoire_actif() -> str:
    """Territoire chargé : variable d'environnement TERRITEAU_TERRITOIRE (gabarit, garonne_amont ou isle), sinon Garonne Amont
    si son fichier existe, sinon le gabarit fictif (tests)."""
    t = os.environ.get("TERRITEAU_TERRITOIRE")
    if t in TERRITOIRES:
        return t
    return "garonne_amont" if os.path.exists(os.path.join(DONNEES, TERRITOIRES["garonne_amont"])) else "gabarit"


def charger_donnees(territoire: Optional[str] = None, croiser: bool = True) -> Dict[str, Any]:
    t = territoire or territoire_actif()
    with open(os.path.join(DONNEES, TERRITOIRES[t]), encoding="utf-8") as f:
        d = json.load(f)
    d.setdefault("id", t)
    d.setdefault("strategies_allocation", exploitation.STRATEGIES_ALLOCATION)
    for t_ in d.get("types", []):   # barème de redevance de l'agence du territoire, aussi pour le compte d'irrigation
        t_.setdefault("agence_eau", d.get("territoire", {}).get("agence_eau"))
    if croiser:   # le connecteur Grist croise après avoir appliqué la typologie de Grist (codes T1…)
        croiser_sols(d)
    P.charger_fichier(d, DONNEES)   # programme d'actions lu dans un livrable : point nodal et scénario « PTGE adopté »
    raccorder_retenue(d)
    return d


SUFFIXES_SOL = {"superficiel": "s", "moyen": "m", "profond": "p"}


def croiser_sols(d: Dict[str, Any], part_min: float = 0.1, n_min: int = 3) -> None:
    """Typologie croisée avec les sols (guide INRAE 2019, p. 51-56 ; outils/typologie_sols.py) : chaque type qui porte une
    répartition ``sols`` est découpé en sous-types, un par classe de sol pesant au moins ``part_min`` de sa surface irriguée
    et ``n_min`` exploitations. Les sous-types gardent la structure économique du type ; seuls le sol (donc l'abaque et
    l'adaptation spontanée) et le nombre d'exploitations changent. Désactivé si ``territoire.croisement_sols`` est faux."""
    if not d.get("territoire", {}).get("croisement_sols"):
        return
    out = []
    for t in d.get("types", []):
        parts = {k: v for k, v in (t.get("sols") or {}).items() if v >= part_min and k in SUFFIXES_SOL}
        if len(parts) < 2:
            out.append(t)
            continue
        tot = sum(parts.values())
        brut = {k: t["nombre"] * v / tot for k, v in parts.items()}
        n = {k: int(v) for k, v in brut.items()}
        for k in sorted(brut, key=lambda k: brut[k] - n[k], reverse=True)[:t["nombre"] - sum(n.values())]:
            n[k] += 1
        petits = [k for k in n if n[k] < n_min]
        if petits:
            gros = max(n, key=n.get)
            for k in petits:
                n[gros] += n.pop(k)
        if len(n) < 2:
            out.append(t)
            continue
        for k in sorted(n, key=lambda k: list(SUFFIXES_SOL).index(k)):
            s = dict(t, id=t["id"] + SUFFIXES_SOL[k], parent=t["id"], sol=k, nombre=n[k],
                     court=f"{t['court']} · sol {k}", nom=f"{t['nom']} (sol {k})",
                     recit=(t.get("recit") or "") + f" Sous-type sol {k} : {n[k]} des {t['nombre']} exploitations "
                                                      f"({parts[k] / tot * 100:.0f} % de la surface irriguée du type).")
            s.pop("sols", None)
            out.append(s)
    enfants = {}
    for s in out:
        if s.get("parent"):
            enfants.setdefault(s["parent"], []).append(s["id"])
    d["types"] = out
    for l in d.get("leviers", []):   # types raccordés à une retenue déjà fixés avec les codes des types parents
        r = (l.get("parametres") or {}).get("types_raccordes")
        if r:
            l["parametres"]["types_raccordes"] = [x for i in r for x in enfants.get(i, [i])]


def raccorder_retenue(d: Dict[str, Any]) -> None:
    """Types raccordés par défaut à une retenue (levier « retenue », paramètre ``types_raccordes``) : les types irrigants
    présents dans le ou les sous-bassins où la retenue est prévue (``sous_bassins_retenue`` du levier, « coteaux » par
    défaut s'il existe, sinon tous les sous-bassins). Les cases cochées d'un scénario remplacent ce défaut."""
    for l in d.get("leviers", []):
        if l["id"] != "retenue" or "types_raccordes" in l.get("parametres", {}):
            continue
        sbs = {s["id"] for s in d.get("territoire", {}).get("sous_bassins", [])}
        cibles = l.get("sous_bassins_retenue") or (["coteaux"] if "coteaux" in sbs else sorted(sbs))
        irr = [t for t in d.get("types", []) if sum(float(v) for v in t["irrigue"].values()) > 0]
        l["parametres"]["types_raccordes"] = [t["id"] for t in irr
                                              if any((t.get("sous_bassins") or {}).get(c, 0) > 0 for c in cibles)] or [t["id"] for t in irr]
        l.setdefault("sous_bassins_retenue", cibles)


REFERENCE_DEFAUT = {"climat": "central", "marche": "tendanciel", "intrants": "tendanciel", "adaptation": "moderee",
                    "structures": "tendance", "horizon": "2050", "regle": "uniforme", "allocation": "proportionnelle", "cadre": "long"}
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
    # copie superficielle : la chronique ajoute des horizons intermédiaires (année zéro…) sans toucher aux données partagées
    ctx: Dict[str, Any] = {"data": dict(data, horizons=dict(data["horizons"]))}
    hyp = {h["cle"]: h["valeur"] for h in data["hypotheses"]}
    hyp.update({k: v for k, v in valeurs.items()})
    ctx["hyp"] = hyp
    cultures = copy.deepcopy(data["cultures"])
    for cle, v in hyp.items():
        if cle.startswith("prix.") and cle[5:] in cultures and isinstance(v, (int, float)):
            cultures[cle[5:]]["prix"] = float(v)
        elif cle.startswith("charges.") and cle[8:] in cultures and isinstance(v, (int, float)):
            cultures[cle[8:]]["charges_ope"] = float(v)
        elif cle.startswith("priorite.") and cle[9:] in cultures and isinstance(v, (int, float)):
            cultures[cle[9:]]["priorite"] = float(v)
    if "mais_grain" in cultures and "mais_precoce" not in cultures:
        # Adaptation de la référence (09/12/2026, règles G-EAU Adour amont) : maïs grain à cycle court, même prix et
        # charges que le maïs grain, courbe du maïs grain transformée par les effets de l'esquive (moins d'eau, Ymax plus bas)
        cultures["mais_precoce"] = dict(cultures["mais_grain"], libelle="Maïs grain précoce (adaptation)", courbe_de="mais_grain",
                                        precoce=True)
    ctx["cultures"] = cultures
    for k in ("taux_actualisation_collectif", "taux_actualisation_prive", "duree_analyse", "duree_analyse_privee",
              "multiplicateur_tertiaire", "part_ci_structure", "part_consommee", "seuil_revenu_par_uta_familiale",
              "reduction_reglementaire_pct", "prix_energie_m3", "redevance_m3"):
        ctx[k] = float(hyp[k])
    ctx["eau"] = dict(data["eau"], energie_m3=ctx["prix_energie_m3"], redevance_m3=ctx["redevance_m3"])
    # Énergie (08/12/2026) : prix de l'électricité × kWh/m³ du matériel et de la ressource (financier.energie_kwh_m3) ;
    # le forfait prix_energie_m3 ne sert plus qu'au matériel sans consommation connue. Redevance : barème de l'agence
    # de l'eau du territoire (référentiel, bloc redevance_agences)
    ctx["prix_electricite_kwh"] = float(hyp.get("prix_electricite_kwh") or financier.referentiel()["energie"]
                                        .get("prix_electricite_kwh", {}).get("valeur", 0.0) or 0.0)
    ctx["agence"] = data["territoire"].get("agence_eau")
    ctx["reference"] = dict(REFERENCE_DEFAUT, **(reference or {}))
    _, h_cadre, n_cadre = CADRES.get(ctx["reference"].get("cadre") or "long", CADRES["long"])
    if h_cadre and h_cadre in data["horizons"]:
        ctx["reference"]["horizon"] = h_cadre
        ctx["duree_analyse"] = float(n_cadre)
        ctx["duree_analyse_privee"] = min(ctx["duree_analyse_privee"], float(n_cadre))
    ctx["valeur_residuelle"] = bool(h_cadre and h_cadre in data["horizons"])
    # Année zéro (guide INRAE p. 23 et 48) : année de mise en œuvre, commune à tous les scénarios ; paramétrable par PTGE
    ctx["annee_zero"] = int(ctx["reference"].get("annee_zero") or ANNEE_DEBUT_ANALYSE)
    # Majoration des investissements d'infrastructure pour la séquence éviter-réduire-compenser (guide p. 69-70) :
    # pourcentage « à définir localement » avec l'État et l'agence de l'eau, assorti d'un test de sensibilité
    ctx["majoration_erc"] = float(hyp.get("majoration_erc_pct", 0.0) or 0.0) / 100.0
    ctx["valorisation_travail_familial"] = float(hyp.get("valorisation_travail_familial_pct", 0.0) or 0.0) / 100.0
    # Coût complet de l'eau (08/12/2026) : part de la SAU irriguée de l'exploitation moyenne du RICA de chaque orientation,
    # dont les coûts d'irrigation sont déjà dans les charges de structure et les annuités reprises du RICA (à retirer)
    ctx["irrigation_rica"] = {"gc": float(hyp.get("irrigation_rica_part_sau_gc", 0.10)),
                              "pcpe": float(hyp.get("irrigation_rica_part_sau_pcpe", 0.05)), "bv": 0.0}
    ctx["prelevement_rica_m3_ha"] = float(hyp.get("prelevement_rica_m3_ha", 1700.0))
    # Dispersion des revenus à l'intérieur d'un type (écart-type en part de l'EBE moyen) : les exploitations d'un type
    # ne passent pas toutes sous le seuil en même temps
    ctx["dispersion_revenu"] = float(hyp.get("dispersion_revenu_type", 0.5))
    # Ressource (09/12/2026) : baisse de la disponibilité naturelle en 2050 (trajectoire centrale), hors retenues
    ctx["baisse_disponibilite"] = float(hyp.get("baisse_disponibilite_2050", 0.0) or 0.0)
    # Volumes autorisés et consommés (CGAAER-IGEDD 2026, § 2.2) : la consommation plafonne à 75-80 % de l'autorisé ;
    # une baisse de l'autorisé ne réduit la consommation que lorsque (1 − baisse) × plafond passe sous le taux observé
    ctx["taux_utilisation_max"] = float(hyp.get("taux_utilisation_max", 0.8) or 0.8)
    ctx["taux_utilisation_autorise"] = float(hyp.get("taux_utilisation_autorise") or ctx["taux_utilisation_max"])
    # Filières : 0 = VA par unité produite (référentiel des filières) ; > 0 = coefficient appliqué à la VA agricole
    # (guide encart 9 ; INSEE 2017 : 0,22 ; G-EAU Adour amont : 0,9). Emplois équivalents : VA / coût annuel d'un emploi
    ctx["multiplicateur_filieres"] = float(hyp.get("multiplicateur_filieres", 0.0) or 0.0)
    ctx["cout_emploi"] = float(hyp.get("cout_annuel_emploi", 30000.0) or 30000.0)
    # Redevance : barème de l'agence par catégorie (app_cout_irrigation_v3) sauf si le projet a saisi sa propre valeur
    ctx["redevance_saisie"] = "redevance_m3" in valeurs
    ctx["leviers"] = {l["id"]: l for l in data["leviers"]}
    ctx["annees"] = data["annees_types"]
    ctx["abaques"] = courbes.lire_abaques(os.path.join(DONNEES, "abaques", data.get("abaques", data.get("id", "gabarit"))))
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


def poids_climat(clim: Dict[str, Any], horizon) -> Optional[Dict[str, float]]:
    """Poids des climats de l'abaque pour un horizon, d'après les ancres de la trajectoire climatique.

    ``clim["ancres"]`` = {année: climat de l'abaque ou {climat: poids}}, ex. TRACC : {"2025": "ref", "2050": "H2",
    "2070": "H3"}. Entre deux ancres, interpolation linéaire des poids ; avant la première et après la dernière, poids
    de l'ancre. None si la trajectoire n'a pas d'ancres (ancienne méthode des facteurs globaux)."""
    anc = clim.get("ancres")
    if not anc:
        return None
    try:
        y = int(str(horizon)[:4])
    except ValueError:
        return None
    pts = sorted((int(k), v if isinstance(v, dict) else {v: 1.0}) for k, v in anc.items())
    if y <= pts[0][0]:
        return dict(pts[0][1])
    if y >= pts[-1][0]:
        return dict(pts[-1][1])
    for (a, pa), (b, pb) in zip(pts, pts[1:]):
        if a <= y <= b:
            w = (y - a) / (b - a) if b > a else 1.0
            out: Dict[str, float] = {}
            for k, v in pa.items():
                out[k] = out.get(k, 0.0) + (1 - w) * v
            for k, v in pb.items():
                out[k] = out.get(k, 0.0) + w * v
            return {k: v for k, v in out.items() if v > 1e-9}
    return None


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
    abandon = 0.0
    if m > 0:
        sub = adapt["substitution"][sol]
        s1, s2 = m * sub["sorgho"] * fh1, m * sub["tournesol"] * fh1
        s3 = m * sub.get("mais_precoce", 0.0) * fh1 if "mais_precoce" in ctx["cultures"] else 0.0
        abandon = m * sub.get("abandon", 0.0) * fh1   # surface qui n'est plus cultivée (G-EAU Adour amont, sols superficiels)
        irr["mais_grain"] = m - s1 - s2 - s3 - abandon
        irr["sorgho"] = irr.get("sorgho", 0.0) + s1
        plu["tournesol"] = plu.get("tournesol", 0.0) + s2
        if s3 > 0:
            irr["mais_precoce"] = irr.get("mais_precoce", 0.0) + s3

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
    conv = None
    if "efficience" in lev and irr:
        p = lev["efficience"]
        # Conversion du parc de matériel du type vers le matériel choisi (référentiel v3) ; sans parc connu, ancienne
        # méthode : rapprochement de l'efficience cible du levier, au prorata de l'adoption
        mat_c = p.get("materiel_cible") or ctx["leviers"]["efficience"].get("parametres", {}).get("materiel_cible") or "Pivot"
        conv = financier.conversion_parc(t.get("materiel") or {}, mat_c, p["adoption"])
        if conv:
            eff = eff + conv["efficience_apres"] - conv["efficience_avant"]
        else:
            cible = ctx["leviers"]["efficience"]["effet"]["efficience_cible"]
            if eff < cible:
                eff = eff + (cible - eff) * p["adoption"]
        if not p.get("gel_surfaces", True) and plu.get("ble", 0) > 0:
            x = 0.10 * p["adoption"] * plu["ble"]  # effet rebond : une partie du blé passe en maïs irrigué
            plu["ble"] -= x
            irr["mais_grain"] = irr.get("mais_grain", 0.0) + x

    # facteurs de courbe ; une courbe d'abaque propre au type d'année (par_annee) ne reçoit pas les facteurs d'année
    sens = lambda c: ctx["cultures"][c].get("sensibilite_secheresse", 1.0)  # noqa: E731

    # climat : la trajectoire désigne, pour chaque horizon, le climat de l'abaque (ou un mélange de deux climats) ;
    # les courbes de l'abaque portent alors directement l'effet du climat futur, culture par culture et sol par sol.
    # Les facteurs globaux de la trajectoire ne servent plus qu'aux cultures hors abaque (blé, prairie : courbes à 3 points).
    poids = poids_climat(clim, horizon)

    def base_courbe(c):
        cb = ctx["cultures"][c].get("courbe_de", c)
        return courbes.courbe(cb, sol, ctx["cultures"][cb]["courbes"][sol], ctx["abaques"], t.get("pra"), annee["id"],
                              annee.get("calendrier", "C0"), poids or "ref")

    def facteurs(c, par_annee=False, integre=False):
        s = sens(c)
        fa_v, fa_y0, fa_ym = (1.0, 1.0, 1.0) if par_annee else (annee["facteur_besoin"], annee["facteur_y0"], annee["facteur_ymax"])
        fc_y0, fc_v, fc_ym = ((1.0, 1.0, 1.0) if integre or (poids is not None and par_annee)
                              else (_f(clim["facteur_y0"], fh), _f(clim["facteur_besoin"], fh), _f(clim["facteur_ymax"], fh)))
        fy0 = (1 - (1 - fc_y0) * s) * (1 - (1 - fa_y0) * s)
        fv = fc_v * fa_v
        fym = fc_ym * fa_ym
        if "pilotage" in lev:
            fv *= 1 - ctx["leviers"]["pilotage"]["effet"]["reduction_v95"] * lev["pilotage"]["adoption"]
        if "esquive" in lev and c in ESQUIVE_CULTURES:
            e, a = ctx["leviers"]["esquive"]["effet"], lev["esquive"]["adoption"]
            fv *= 1 - e["reduction_v95"] * a
            fym *= 1 - e["baisse_ymax"] * a
            fy0 *= 1 + e["hausse_y0"] * a
        if ctx["cultures"][c].get("precoce") and "esquive" in ctx["leviers"]:
            e = ctx["leviers"]["esquive"]["effet"]   # variété précoce : effets de l'esquive, adoption complète
            fv *= 1 - e["reduction_v95"]
            fym *= 1 - e["baisse_ymax"]
            fy0 *= 1 + e["hausse_y0"]
        if "sols" in lev:
            e, a = ctx["leviers"]["sols"]["effet"], lev["sols"]["adoption"]
            fy0 *= 1 + e["hausse_y0"] * a
            fv *= 1 - e["reduction_v95"] * a
        return fy0, fym, fv

    eau = ctx["eau"]
    asa = t["acces"] == "asa"
    # Coût variable de l'eau selon la source du type (app_cout_irrigation_v3, calcul.py) : énergie de pompage (y compris le
    # remplissage pompé d'une retenue), part volumétrique de l'ASA qui comprend énergie et redevance, redevance de l'agence
    # selon la catégorie (ZRE ou non, retenue collinaire au tarif de catégorie 1)
    cv = financier.couts_eau_type(t, eau["energie_m3"], None if not ctx.get("redevance_saisie") else eau["redevance_m3"],
                                  eau["redevance_m3"], prix_kwh=ctx.get("prix_electricite_kwh"), agence=ctx.get("agence"),
                                  materiel=(conv or {}).get("parc_apres") or t.get("materiel"))
    if conv and not asa and "kwh_m3" not in cv:   # repli forfaitaire : seule l'énergie de distribution change
        cv = dict(cv, energie_m3=cv["energie_m3"] + eau["energie_m3"] * (conv["facteur_energie"] - 1.0))
    cvar_reel = (0.0 if asa else cv["energie_m3"] * fen) + (eau["asa_part_volumetrique_m3"] if asa else 0.0)
    cvar = cvar_reel + cv["redevance_m3"] + offre.get("tarif_moyen", 0.0) + offre.get("surcout", 0.0)

    irrigue = []
    for c, ha in irr.items():
        if ha <= 1e-9:
            continue
        cu = ctx["cultures"][c]
        base = base_courbe(c)
        fy0, fym, fv = facteurs(c, base.par_annee, base.climat_integre)
        prix = cu["prix"] * fprix
        if c == "sorgho" and sorgho_lev > 0 and not lev["sorgho"].get("debouche_garanti", True):
            prix *= 1 - 0.10 * sorgho_lev / ha
        irrigue.append({"culture": c, "libelle": cu["libelle"], "ha": ha, "courbe": base.transformer(fy0, fym, fv),
                        "prix": prix, "charges_ope": cu["charges_ope"] * fch, "efficience": eff,
                        "cvar": cvar, "cvar_reel": cvar_reel, "filiere": cu["filiere"],
                        "part_et": courbes.part_et(ctx["abaques"], cu.get("courbe_de", c), sol, poids or "ref"),
                        "priorite": cu.get("priorite", 0)})
    pluvial = []
    for c, ha in plu.items():
        if ha <= 1e-9:
            continue
        cu = ctx["cultures"][c]
        base = base_courbe(c)
        fy0, _, _ = facteurs(c, base.par_annee, base.climat_integre)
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
    mo_conv = 0.0
    # Écart de main-d'œuvre (€/an, valorisé au barème du référentiel) partagé selon la part salariée des UTA du type :
    # la part salariée change les charges de personnel (EBE) ; la part familiale est du temps libéré, hors EBE
    part_sal = min(max(1.0 - t["uta_familiale"] / t["uta"], 0.0), 1.0) if t.get("uta") else 0.0
    if irr_ha > 0 and conv and conv["part_convertie"] > 0:
        # coût du matériel cible sur les hectares convertis ; écart d'entretien (peut être négatif) ; durée de vie du matériel
        ha_c = irr_ha * conv["part_convertie"]
        couts["efficience"] = {"capex": conv["capex_ha"] * ha_c, "om": conv["delta_entretien_ha"] * ha_c,
                               "aide": lev["efficience"]["aide"], "aide_om": 0.0, "duree": conv["duree"],
                               "materiel_cible": conv["cible"], "ha_convertis": ha_c}
        mo_conv = conv["delta_main_oeuvre_ha"] * ha_c
    elif irr_ha > 0 and "efficience" in lev and not conv and t["efficience"] < ctx["leviers"]["efficience"]["effet"]["efficience_cible"]:
        L, a = ctx["leviers"]["efficience"], lev["efficience"]["adoption"]
        couts["efficience"] = {"capex": L["couts"]["capex_ha"] * irr_ha * a, "om": L["couts"]["om_ha"] * irr_ha * a,
                               "aide": lev["efficience"]["aide"], "aide_om": 0.0, "duree": L["couts"]["duree"]}
    if "sols" in lev:
        L, a = ctx["leviers"]["sols"], lev["sols"]["adoption"]
        couts["sols"] = {"capex": 0.0, "om": L["couts"]["om_ha"] * sau * a, "aide": 0.0,
                         "aide_om": lev["sols"]["aide"], "duree": 1}
    # Entretien du matériel d'irrigation proportionnel à la surface irriguée (v3 : maintenance €/ha/an par équipement) :
    # la référence RICA le contient pour la surface actuelle ; seul l'écart de surface irriguée est compté
    irr0 = sum(float(v) for v in t["irrigue"].values())
    ch_irr = financier.charges_irrigation_ha(t.get("materiel") or {}) if irr0 > 0 else {"maintenance": 0.0, "main_oeuvre": 0.0}
    maint_var = (irr_ha - irr0) * ch_irr["maintenance"]
    om_brut = sum(c["om"] for c in couts.values())
    aide_om = sum(c["om"] * c["aide_om"] for c in couts.values())
    cf = couts_fixes_irrigation(t, irr_ha, irr0, ch_irr, part_sal, ctx)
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
        "maintenance_irrigation_var": maint_var, "mo_irrigation_var": (irr_ha - irr0) * ch_irr["main_oeuvre"] + mo_conv,
        "conversion_materiel": conv, "mo_salariee_var": mo_conv * part_sal, "travail_familial_libere": -mo_conv * (1.0 - part_sal),
        "redevance_m3": cv["redevance_m3"], "energie_m3": 0.0 if asa else cv["energie_m3"] * fen, "source_eau": t.get("source_eau"),
        "materiel": t.get("materiel"), "zre": t.get("zre"), **cf,
        "bilan_eau": bilan_eau_type(ctx, t, conv),
        "H": t["v_attribue"], "C": t["v_attribue"] * t["taux_conso_hist"], "S": irr_ha, "irr_ha": irr_ha, "sau": sau,
        "ha_abandonnes": abandon,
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
    # la baisse porte sur les volumes autorisés ; la consommation n'en suit qu'une partie (taux d'utilisation, foisonnement)
    u0, umax = ctx.get("taux_utilisation_autorise", 0.8), ctx.get("taux_utilisation_max", 0.8)
    f_red = min(1.0, (1 - red) * umax / u0) if u0 > 0 else (1 - red)
    vp_cible = ctx["vp_actuel"] * f_red * (1 + ajustement_pct / 100.0)
    substitue = lev["retenue"]["volume_mm3"] * 1e6 * lev["retenue"].get("substitution", 0.0) if "retenue" in lev else 0.0
    vp_cible -= substitue
    # disponibilité naturelle : valeur propre à la trajectoire si elle en a une, sinon baisse du registre × coefficient de la
    # trajectoire (central 1 ; stress 1,5 ; limite 0,5 ; sans changement climatique 0), prolongée au-delà de 2050
    dispo = clim["disponibilite"] if clim.get("disponibilite", 1.0) != 1.0 else \
        1.0 - ctx.get("baisse_disponibilite", 0.0) * clim.get("coef_disponibilite", 1.0)
    naturel = vp_cible * max(_f(dispo, fh), 0.0) * annee["disponibilite"]
    ret = lev["retenue"]["volume_mm3"] * 1e6 * annee["fiabilite_retenue"] if "retenue" in lev else 0.0
    reut = lev["reut"]["volume_mm3"] * 1e6 if "reut" in lev else 0.0
    total = naturel + ret + reut
    # Tarif moyen du volume commun (naturel + REUT) ; l'eau de la retenue n'est pas dans ce volume commun : elle va aux seuls
    # types raccordés, qui paient son tarif (simuler_annee, exploitation.simuler)
    tarif = 0.0
    commun = naturel + reut
    if commun > 0 and reut:
        tarif += lev["reut"]["tarif_m3"] * reut / commun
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
    ret_types: Dict[str, float] = {}
    if regle.get("sans_contrainte"):
        alloc = {i["id"]: None for i in infos}
    else:
        # volume commun (naturel + REUT) réparti entre tous les types selon la règle ; l'eau de la retenue est ensuite
        # attribuée aux seuls types raccordés, au prorata du besoin que leur part du volume commun laisse non couvert
        commun = max(off["total"] - off["retenue"], 0.0)
        alloc = repartition.repartir(commun, infos, regle.get("base", "uniforme"), regle.get("plancher", 0.0))
        if off["retenue"] > 0:
            racc = set(lev["retenue"].get("types_raccordes") or [i["id"] for i in infos])
            cand = [i for i in infos if i["id"] in racc and i["D"] - alloc.get(i["id"], 0.0) > 1e-6]
            manque = {i["id"]: i["D"] - alloc.get(i["id"], 0.0) for i in cand}
            ret_types = repartition._remplir(off["retenue"], cand, manque, manque) if cand else {}
            for tid, v in ret_types.items():
                alloc[tid] = alloc.get(tid, 0.0) + v
    for tp in tps:
        tp["retenue_m3"] = ret_types.get(tp["id"], 0.0)
        tp["tarif_retenue"] = lev["retenue"]["tarif_m3"] if "retenue" in lev else 0.0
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


ORIENTATION_RICA = {"mais": "gc", "mais_soja": "gc", "mais_autres_gc": "gc", "RICA GC": "gc",
                    "mais_fourrages": "pcpe", "RICA polyculture-élevage": "pcpe", "RICA bovins viande": "bv"}
PARC_RICA = {"Enrouleur-canon": 0.7, "Pivot": 0.3}   # parc type de l'irrigant moyen (ESTIMATION à valider)


def couts_fixes_irrigation(t, irr_ha, irr0, ch_irr, part_sal, ctx) -> Dict[str, float]:
    """Coût complet de l'eau, partie fixe (référentiel app_cout_irrigation_v3, ``financier.compte_irrigation``).

    * Le type supporte ses propres coûts : entretien du matériel (EBE), main-d'œuvre d'irrigation (part salariée dans l'EBE,
      part familiale affichée dans le coût complet mais non décaissée), renouvellement du matériel et, si l'ouvrage n'est pas
      amorti, de l'accès (annuités, entre l'EBE et le revenu ; aides déduites).
    * Les charges de structure et les annuités du type viennent du RICA de son orientation : elles contiennent déjà
      l'irrigation de l'exploitation moyenne (énergie, redevance, entretien, main-d'œuvre salariée, amortissement du matériel).
      Cette part est retirée (sinon double compte), calculée avec le même référentiel sur la SAU irriguée moyenne du RICA.
    Les deux corrections de niveau sont constantes entre scénarios, sauf l'écart de surface irriguée : la VAN n'en dépend
    que par le renouvellement du matériel quand la surface irriguée change (compté dans les flux).
    """
    out = {"maintenance_irrigation_base": 0.0, "mo_irrigation_salariee": 0.0, "mo_irrigation_familiale": 0.0,
           "annuite_irrigation": 0.0, "renouvellement_irrigation_brut": 0.0, "rica_irrigation_ebe": 0.0,
           "rica_irrigation_ci": 0.0, "rica_irrigation_annuite": 0.0}
    if irr_ha > 0:
        c = financier.compte_irrigation(irr_ha, 0.0, 0.0, t.get("materiel") or {"Enrouleur-canon": 1.0},
                                        t.get("source_eau") or "Forage individuel", t.get("zre", True), t.get("acces_amorti", True))
        p = {x["cle"]: x["montant"] for x in c["postes"]}
        maint = irr_ha * ch_irr["maintenance"]
        part_fixe_ref = financier._v(financier.referentiel()["acces"], t.get("source_eau") or "", "part_fixe") * irr_ha
        ann_eq = max(p["equipement"] - maint, 0.0)
        ann_acc = max(p["acces"] - (part_fixe_ref or 0.0), 0.0)
        out.update({"maintenance_irrigation_base": irr0 * ch_irr["maintenance"],
                    "mo_irrigation_salariee": p["main_oeuvre"] * part_sal, "mo_irrigation_familiale": p["main_oeuvre"] * (1 - part_sal),
                    "annuite_irrigation": ann_eq + ann_acc, "renouvellement_irrigation_brut": ann_eq + ann_acc + c["aide_publique_annuelle"]})
    orient = ORIENTATION_RICA.get(t.get("modele_regional") or "")
    ha_rica = ctx.get("irrigation_rica", {}).get(orient, 0.0) * (t.get("sau") or sum(t["irrigue"].values()) + sum(t["pluvial"].values()))
    if ha_rica > 0:
        r = financier.compte_irrigation(ha_rica, ha_rica * ctx["prelevement_rica_m3_ha"], 0.0, PARC_RICA, "Pompage sur cours d'eau", True, True)
        p = {x["cle"]: x["montant"] for x in r["postes"]}
        m_ha = financier.charges_irrigation_ha(PARC_RICA)
        maint = ha_rica * m_ha["maintenance"]
        out["rica_irrigation_ebe"] = p["energie"] + p["redevance"] + maint + p["main_oeuvre"] * part_sal
        out["rica_irrigation_ci"] = p["energie"] + p["redevance"] + maint
        # matériel au coût à l'hectare (pas par unités entières : la SAU irriguée moyenne du RICA est une moyenne)
        R = financier.referentiel()["equipement"]
        i, s = financier._v(R, "Général", "taux_actualisation", 0.03), financier._v(R, "Général", "taux_subvention", 0.4)
        out["rica_irrigation_annuite"] = ha_rica * sum(part * financier._v(R, nom, "capex_ha") * (1 - s)
                                                       * financier.annualisation(i, financier._v(R, nom, "duree_vie", 15))
                                                       for nom, part in PARC_RICA.items())
    return out


def bilan_eau_type(ctx, t: Dict[str, Any], conv: Optional[Dict[str, Any]] = None) -> Dict[str, float]:
    """Paramètres du bilan de l'eau d'un type (remplace le taux forfaitaire d'eau consommée) :

    * part des pertes de distribution (prélevé − apporté) évaporée, moyenne du parc de matériel (référentiel v3,
      ``part_pertes_evaporees``) ; parc après conversion si le levier « efficience » s'applique ;
    * part des retours (eau non consommée) restituée au cours d'eau pendant l'étiage, moyenne des sous-bassins du type
      pondérée par sa présence (``part_retours_etiage`` du territoire)."""
    eq = financier.referentiel()["equipement"]
    parc = (conv or {}).get("parc_apres") or t.get("materiel") or {}
    tot = sum(float(v) for v in parc.values())
    connus = {m: float(p) for m, p in parc.items() if "part_pertes_evaporees" in (eq.get(m) or {})}
    pe = (sum(financier._v(eq, m, "part_pertes_evaporees") * p for m, p in connus.items()) / sum(connus.values())
          if connus and sum(connus.values()) > 0 else ctx.get("part_pertes_evaporees_defaut", 0.6))
    sbs = {s["id"]: s for s in ctx["data"]["territoire"].get("sous_bassins", [])}
    w = {k: v for k, v in (t.get("sous_bassins") or {}).items() if "part_retours_etiage" in (sbs.get(k) or {})}
    hyp = ctx.get("hyp") or {}
    retour = lambda k: float(hyp.get(f"retours_etiage.{k}", sbs[k]["part_retours_etiage"]))  # noqa: E731
    pr = (sum(retour(k) * v for k, v in w.items()) / sum(w.values()) if w and sum(w.values()) > 0
          else ctx.get("part_retours_etiage_defaut", 0.3))
    return {"part_pertes_evaporees": pe, "part_retours_etiage": pr, "parc_connu": bool(tot)}


def agreger(ctx, tps, sims, infos, off, lev, horizon):
    data = ctx["data"]
    fh = min(data["horizons"][str(horizon)], 1.0)
    types = {}
    tot = {k: 0.0 for k in ("va", "ebe", "revenu", "produit", "marge_brute", "aides", "volume_alloue", "volume_preleve",
                            "volume_consomme", "volume_apporte", "volume_et_irrigation", "pertes", "pertes_evaporees",
                            "retours", "retours_etiage", "eau_transfert", "eau_reel", "leviers_om",
                            "charges_ope", "atelier_produit", "atelier_charges", "charges_structure", "part_fixe",
                            "mo_salariee_var", "travail_familial_libere", "renouvellement_irrigation_brut", "annuite_irrigation",
                            "cout_complet_eau", "retenue_attribuee", "retenue_livree", "cout_retenue")}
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
        nb_sous_seuil += s["part_sous_seuil"] * n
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
    mf = ctx.get("multiplicateur_filieres", 0.0)
    for fid, f in ({} if mf > 0 else data["filieres"]).items():
        vol = prod_filiere.get(fid, 0.0)
        va = f["va_par_unite"] * vol
        emp = f["emplois_par_1000"] * vol / 1000.0
        filieres[fid] = {"libelle": f["libelle"], "unite": f["unite"], "volume": vol, "va": va, "emplois": emp,
                         "seuil_part": f["seuil_part"], "statut_seuil": f["statut_seuil"], "source_seuil": f["source_seuil"]}
        va_fil += va
        emp_fil += emp
    if mf > 0:   # coefficient appliqué à la VA agricole (guide encart 9)
        va_fil = mf * tot["va"]
        emp_fil = va_fil / ctx.get("cout_emploi", 30000.0)
        filieres["coefficient"] = {"libelle": f"Filières (coefficient {mf:.2f} × VA agricole)", "unite": "€", "volume": 0.0,
                                   "va": va_fil, "emplois": emp_fil, "seuil_part": None, "statut_seuil": "", "source_seuil": ""}
    # hydrologie
    stockage = off["retenue"] + off["reut"]
    preleve = tot["volume_preleve"]
    # eau prise dans la retenue : volume livré aux types raccordés ; REUT : au prorata du volume commun
    commun = off["total"] - off["retenue"]
    depuis_reut = min((preleve - tot["retenue_livree"]) * off["reut"] / commun, off["reut"]) if commun > 0 else 0.0
    depuis_stock = min(tot["retenue_livree"] + depuis_reut, stockage)
    aep = data["territoire"]["aep_total_mm3"] * 1e6 * (1 + CROISSANCE_AEP_HORIZON * fh)
    fuites = lev["fuites_aep"]["volume_mm3"] * 1e6 if "fuites_aep" in lev else 0.0
    aep -= fuites
    industrie = data["territoire"].get("industrie_mm3", INDUSTRIE_MM3) * 1e6
    hydro = {"vp_cible": off["vp_cible"], "disponible": off["total"], "naturel": off["naturel"], "stockage": stockage,
             "attribue": tot["volume_alloue"], "preleve_agri": preleve, "depuis_stockage": depuis_stock,
             "preleve_milieu_agri": preleve - depuis_stock, "consomme_agri": tot["volume_consomme"],
             "restitue_agri": preleve - tot["volume_consomme"], "aep": aep, "industrie": industrie,
             # bilan de l'eau (08/12/2026) : apporté, évapotranspiration supplémentaire, pertes, retours et part des retours
             # restituée pendant l'étiage ; l'effet net sur le cours d'eau à l'étiage = prélèvement dans le milieu − retours
             # restitués à l'étiage (les retours des volumes issus du stockage sont comptés au prorata)
             "apporte_agri": tot["volume_apporte"], "et_irrigation_agri": tot["volume_et_irrigation"],
             "pertes_agri": tot["pertes"], "pertes_evaporees_agri": tot["pertes_evaporees"],
             "retours_agri": tot["retours"], "retours_etiage_agri": tot["retours_etiage"],
             "impact_etiage_agri": (preleve - depuis_stock) - tot["retours_etiage"] * ((preleve - depuis_stock) / preleve if preleve else 0.0),
             "preleve_milieu_total": preleve - depuis_stock + aep + industrie, "besoin_v95": besoin,
             "economie_aep": fuites, "retenue_livree": tot["retenue_livree"], "retenue_attribuee": tot["retenue_attribuee"],
             "cout_retenue": tot["cout_retenue"]}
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
            d["sous_seuil"] += w * r["part_sous_seuil"]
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
    ("travail_familial_libere", lambda a: a["tot"]["travail_familial_libere"]),
    ("renouvellement_irrigation_brut", lambda a: a["tot"]["renouvellement_irrigation_brut"]),
    ("annuite_irrigation", lambda a: a["tot"]["annuite_irrigation"]),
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
        # part des exploitations du type sous le seuil (revenus dispersés autour de la moyenne du type, cf. exploitation.py)
        sd = max(ctx.get("dispersion_revenu", 0.5) * abs(types_esp[tid]["ebe"]), 1.0)
        types_esp[tid]["part_sous_seuil"] = 0.5 * (1.0 + math.erf((t_med["seuil_revenu"] - types_esp[tid]["revenu"]) / (sd * math.sqrt(2.0))))
    # viabilité : revenu moyen pluriannuel (années types pondérées) comparé au seuil ; une année sèche
    # isolée sous le seuil relève de la résilience (critère distinct), pas de la viabilité
    esp["nb_sous_seuil"] = sum(annees["mediane"]["types"][tid]["n"] * x["part_sous_seuil"] for tid, x in types_esp.items())
    # Couverture du besoin (CGAAER-IGEDD 2026, § 2.6) : probabilité que le volume attribué couvre le besoin à l'optimum
    # économique (apport ≥ 95 % du besoin), d'après les années types ; risque faible ≥ 0,9, moyen ≥ 0,8, fort ≥ 0,7, extrême
    for tid in types_esp:
        p = taux = 0.0
        for a in ctx["annees"]:
            ls = [l for l in annees[a["id"]]["types"][tid]["lignes"] if l["irrigue"]]
            b = sum(l["ha"] * (l.get("besoin_mm") or 0.0) for l in ls)
            ap = sum(l["ha"] * l["apport_mm"] for l in ls)
            if not ls or b <= 0 or ap >= 0.95 * b:
                p += a["poids"]
            taux += a["poids"] * (min(ap / b, 1.0) if ls and b > 0 else 1.0)
        types_esp[tid]["couverture_besoin"] = p
        types_esp[tid]["taux_couverture"] = taux   # part moyenne du besoin couverte (années types pondérées)
        types_esp[tid]["risque_eau"] = ("faible" if p >= 0.9 - 1e-9 else "moyen" if p >= 0.8 - 1e-9
                                        else "fort" if p >= 0.7 - 1e-9 else "extrême")
    # programme adopté, ou actions du catalogue choisies dans un scénario d'atelier
    prog = scenario.get("programme") or P.sous_programme(ctx["data"], scenario.get("actions_programme") or [])
    return {"id": scenario.get("id"), "nom": scenario.get("nom"), "horizon": horizon, "leviers": lev,
            "ajustement_vp_pct": float(scenario.get("ajustement_vp_pct", 0) or 0),
            "annees": annees, "esp": esp, "types_esp": types_esp, "programme": prog,
            "couts": couts_actions(ctx, lev, annees, prog)}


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
            if c.get("ha_convertis"):   # levier efficience : hectares dont le matériel est remplacé
                d["ha_convertis"] = d.get("ha_convertis", 0.0) + c["ha_convertis"] * t["n"]
                d["materiel_cible"] = c["materiel_cible"]
    L = ctx["leviers"]
    erc = ctx.get("majoration_erc", 0.0)   # majoration ERC des seuls investissements d'infrastructure (guide p. 69-70)
    recettes_retenue = recettes_reut = 0.0
    if "retenue" in lev:
        p, c = lev["retenue"], L["retenue"]["couts"]
        v = p["volume_mm3"] * 1e6
        cx = c["capex_m3"] * v * (1 + erc)
        par_levier["retenue"] = {"capex": cx, "aide_capex": cx * p["aide"], "erc": c["capex_m3"] * v * erc,
                                 "om": c["om_m3"] * v, "aide_om": 0.0, "duree": c["duree"], "porteur": "Gestionnaire (ASA, SPL…)"}
        for a in ctx["annees"]:
            recettes_retenue += a["poids"] * annees[a["id"]]["hydro"]["retenue_livree"] * p["tarif_m3"]
    if "reut" in lev:
        p, c = lev["reut"], L["reut"]["couts"]
        cx = c["capex_total"] * (1 + erc)
        par_levier["reut"] = {"capex": cx, "aide_capex": cx * p["aide"], "erc": c["capex_total"] * erc,
                              "om": c["om_m3"] * p["volume_mm3"] * 1e6, "aide_om": 0.0, "duree": c["duree"],
                              "porteur": "Collectivité (assainissement)"}
        for a in ctx["annees"]:
            recettes_reut += a["poids"] * annees[a["id"]]["offre"]["reut"] * p["tarif_m3"]
    if "fuites_aep" in lev:
        p, c = lev["fuites_aep"], L["fuites_aep"]["couts"]
        par_levier["fuites_aep"] = {"capex": c["capex_total"], "aide_capex": c["capex_total"] * p["aide"],
                                    "om": 0.0, "aide_om": 0.0, "duree": c["duree"], "porteur": "Collectivités (eau potable)"}
    if P.couts(prog):   # actions du programme non traduites en leviers : coût du livrable, aides plafonnées à 80 %
        par_levier["programme"] = P.couts(prog, ctx["duree_analyse"], erc)
    om_ouvrages = sum(par_levier[k]["om"] for k in ("retenue", "reut", "fuites_aep") if k in par_levier)
    retenue = None
    if "retenue" in par_levier:
        r = par_levier["retenue"]
        annuite_nette = _annuite_gestionnaire(ctx, r)
        retenue = {"recettes": recettes_retenue, "om": r["om"], "annuite_nette": annuite_nette,
                   "taux_fonctionnement": recettes_retenue / r["om"] if r["om"] else None,
                   "taux_complet": recettes_retenue / (r["om"] + annuite_nette) if (r["om"] + annuite_nette) else None,
                   "tarif_equilibre_fonctionnement": None}
        vol_livre = recettes_retenue / lev["retenue"]["tarif_m3"] if lev["retenue"]["tarif_m3"] else 0.0
        if vol_livre:
            retenue["tarif_equilibre_fonctionnement"] = r["om"] / vol_livre
            retenue["tarif_equilibre_complet"] = (r["om"] + annuite_nette) / vol_livre
            retenue["volume_livre"] = vol_livre
    # Récupération des coûts (guide § 2.4, note AFB-AEAG-AERMC 2018) pour chaque ouvrage dont les usagers paient l'eau
    recup = {}
    for lid, rec in (("retenue", recettes_retenue), ("reut", recettes_reut)):
        if lid not in par_levier:
            continue
        r = par_levier[lid]
        # charges financières + consommation de capital fixe de la part non subventionnée = annuité de cette part
        ccf = _annuite_gestionnaire(ctx, r)
        recup[lid] = {"libelle": L[lid]["libelle"], "recettes": rec, "om": r["om"], "ccf_non_subventionnee": ccf,
                      "taux_fonctionnement": rec / r["om"] if r["om"] else None,
                      "taux_complet": rec / (r["om"] + ccf) if (r["om"] + ccf) else None,
                      "tarif": lev[lid]["tarif_m3"]}
        vol = rec / lev[lid]["tarif_m3"] if lev[lid]["tarif_m3"] else 0.0
        recup[lid]["volume_livre"] = vol
        recup[lid]["tarif_equilibre_fonctionnement"] = r["om"] / vol if vol else None
        recup[lid]["tarif_equilibre_complet"] = (r["om"] + ccf) / vol if vol else None
    return {"par_levier": par_levier, "recuperation": recup, "erc": sum(d.get("erc", 0.0) for d in par_levier.values()),
            "capex": sum(d["capex"] for d in par_levier.values()),
            "aide_capex": sum(d["aide_capex"] for d in par_levier.values()),
            "om": sum(d["om"] for d in par_levier.values()), "om_ouvrages": om_ouvrages,
            "aide_om": sum(d["aide_om"] for d in par_levier.values()), "retenue": retenue}


def _annuite_gestionnaire(ctx, r) -> float:
    """Annuité d'emprunt du gestionnaire sur la part non subventionnée de l'ouvrage (guide INRAE, annexe 6 : emprunt sur
    20 ans à 2 %). C'est elle que les usagers doivent couvrir pour récupérer le coût complet."""
    hyp = ctx.get("hyp") or {}
    taux = float(hyp.get("taux_emprunt_gestionnaire", 0.02))
    duree = int(hyp.get("duree_emprunt_gestionnaire", 20)) or int(r["duree"])
    if r["capex"] <= 0:
        return 0.0
    return acb.annuite_emprunt(r["capex"], r["aide_capex"] / r["capex"], taux, duree)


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


def _flux(ctx, res: Dict[str, Any], ref: Dict[str, Any]) -> Dict[str, float]:
    """Différentiels annuels (avec projet − sans projet) d'une simulation à un horizon donné."""
    d = {k: res["esp"][k] - ref["esp"][k] for k in res["esp"]}
    irrigants = [tid for tid, t in res["annees"]["mediane"]["types"].items()
                 if t["irr_ha"] > 0 or ref["annees"]["mediane"]["types"][tid]["irr_ha"] > 0]
    d_ebe_irr = sum(res["types_esp"][tid]["ebe"] * res["annees"]["mediane"]["types"][tid]["n"]
                    - ref["types_esp"][tid]["ebe"] * ref["annees"]["mediane"]["types"][tid]["n"] for tid in irrigants)
    # Travail familial libéré : hors VAN dans le cadre du guide (la VA rémunère le travail) ; compté à son coût
    # d'opportunité seulement en variante (hypothèse valorisation_travail_familial_pct, 0 % par défaut)
    vt = ctx.get("valorisation_travail_familial", 0.0) * d.get("travail_familial_libere", 0.0)
    # renouvellement du parc d'irrigation (annuité équivalente) : brut pour la société, net des aides pour les irrigants
    d_ren = d.get("renouvellement_irrigation_brut", 0.0)
    d_ann = d.get("annuite_irrigation", 0.0)
    return {"eco": d["va"] + d["eau_transfert"] + d["va_filieres"] - res["couts"]["om_ouvrages"] + vt - d_ren,
            "prive": d_ebe_irr + vt - d_ann, "travail_familial": d.get("travail_familial_libere", 0.0), "tertiaire": d["tertiaire"], "va": d["va"], "va_filieres": d["va_filieres"],
            "transferts": d["eau_transfert"]}


def _fh(horizons: Dict[str, float], annee: int) -> float:
    """Fraction d'horizon d'une année quelconque, interpolée entre les horizons connus."""
    pts = sorted((int(k), v) for k, v in horizons.items() if k.isdigit())
    if annee <= pts[0][0]:
        return pts[0][1]
    for (a0, v0), (a1, v1) in zip(pts, pts[1:]):
        if annee <= a1:
            return v0 + (v1 - v0) * (annee - a0) / (a1 - a0)
    return pts[-1][1]


def chronique(ctx, scenario: Dict[str, Any], ref_def: Dict[str, Any], res: Dict[str, Any], ref: Dict[str, Any],
              N: int, points: Optional[List[int]] = None) -> Dict[str, Any]:
    """Chronique des différentiels de valeur ajoutée année par année (guide INRAE p. 63 et annexe 5 p. 118 : le différentiel
    change chaque année avec le changement climatique). Le scénario et la référence sont simulés à l'année zéro et à quelques
    horizons ; entre deux points, l'évolution est linéaire ; après le dernier point, la valeur est conservée."""
    a0 = ctx["annee_zero"]
    hz = ctx["data"]["horizons"]
    h = int(ctx["reference"]["horizon"])
    pts = points or sorted({a0, h} | {y for y in (2040, 2050, 2070) if a0 < y})
    garde = []
    for y in pts:
        garde.append(y)
        if y >= a0 + N:
            break
    cache = ctx.setdefault("_ref_horizons", {})
    ancres = []
    for y in garde:
        if y == h:
            f = _flux(ctx, res, ref)
        else:
            k = str(y)
            if k not in hz:
                hz[k] = round(_fh(hz, y), 6)
            cle = (k, json.dumps(ref_def.get("leviers") or {}, sort_keys=True), ref_def.get("ajustement_vp_pct"))
            if cle not in cache:
                cache[cle] = simuler(ctx, ref_def, horizon=k)
            f = _flux(ctx, simuler(ctx, scenario, horizon=k), cache[cle])
        ancres.append((y, f))

    def valeur(cle, y):
        if y <= ancres[0][0]:
            return ancres[0][1][cle]
        for (y0, f0), (y1, f1) in zip(ancres, ancres[1:]):
            if y <= y1:
                return f0[cle] + (f1[cle] - f0[cle]) * (y - y0) / (y1 - y0)
        return ancres[-1][1][cle]

    annees = [a0 + t for t in range(1, N + 1)]
    return {"ancres": [{"annee": y, **f} for y, f in ancres], "annees": annees,
            **{cle: [valeur(cle, y) for y in annees] for cle in ("eco", "prive", "tertiaire", "va", "va_filieres", "transferts")}}


def tri(flux: List[float], bas: float = -0.5, haut: float = 1.0) -> Optional[float]:
    """Taux de rentabilité interne d'une chronique (flux[0] en année 0) : taux qui annule la VAN ; None s'il n'existe pas
    dans [bas, haut] (somme des flux négative, ou pas de changement de signe)."""
    v = lambda x: sum(f / (1 + x) ** t for t, f in enumerate(flux))  # noqa: E731
    if not any(f < 0 for f in flux) or not any(f > 0 for f in flux):
        return None
    vb, vh = v(bas), v(haut)
    if vb * vh > 0:
        return None
    for _ in range(80):
        m = (bas + haut) / 2
        if v(m) * vb > 0:
            bas, vb = m, v(m)
        else:
            haut = m
    return (bas + haut) / 2


def temps_retour(flux: List[float], taux: float) -> Optional[int]:
    """Première année où le cumul des flux actualisés devient positif ; None s'il ne l'est jamais sur la période."""
    c = 0.0
    for t, f in enumerate(flux):
        c += f / (1 + taux) ** t
        if t > 0 and c >= 0:
            return t
    return None


def evaluer(ctx, res: Dict[str, Any], ref: Dict[str, Any], scenario: Optional[Dict[str, Any]] = None,
            ref_def: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Écarts à la référence et indicateurs économiques et financiers.

    Avec ``scenario`` et ``ref_def`` (définitions), les bénéfices suivent la chronique année par année (``chronique``) ;
    sans elles, le différentiel de l'horizon choisi est appliqué à toutes les années (ancien mode, gardé pour les tests)."""
    d = {k: res["esp"][k] - ref["esp"][k] for k in res["esp"]}
    # emplois équivalents (méthode G-EAU Adour amont, reprise par la mission CGAAER-IGEDD) : ΔVA totale / coût d'un emploi
    d["emplois_equivalents_va"] = (d.get("va", 0.0) + d.get("va_filieres", 0.0) + d.get("tertiaire", 0.0)) / ctx.get("cout_emploi", 30000.0)
    d_annees = {aid: {k: f(res["annees"][aid]) - f(ref["annees"][aid]) for k, f in SCALAIRES} for aid in res["annees"]}
    lev = res["leviers"]
    couts = res["couts"]
    deploiement = max([p.get("deploiement", 1) for p in lev.values()] or [1])
    ramp = lambda t: min(1.0, t / max(deploiement, 1))  # noqa: E731

    r, N = ctx["taux_actualisation_collectif"], int(ctx["duree_analyse"])
    rp, Np = ctx["taux_actualisation_prive"], int(ctx["duree_analyse_privee"])
    f_h = _flux(ctx, res, ref)
    flux_eco, d_ebe_irr = f_h["eco"], f_h["prive"]
    chron = chronique(ctx, scenario, ref_def, res, ref, max(N, Np)) if (scenario is not None and ref_def is not None) else None
    serie = lambda cle, n: ([chron[cle][t - 1] for t in range(1, n + 1)] if chron else [f_h[cle]] * n)  # noqa: E731
    eco, prive, tert = serie("eco", N), serie("prive", Np), serie("tertiaire", N)

    ech = _echeancier(couts["par_levier"], N)
    residuel = _residuel(couts["par_levier"], N) if ctx.get("valeur_residuelle") else 0.0
    flux_net = [-ech[0]] + [ramp(t) * eco[t - 1] - ech[t] for t in range(1, N + 1)]
    flux_net[N] += residuel
    van_eco = sum(f / (1 + r) ** t for t, f in enumerate(flux_net))
    van_induit = van_eco + sum(ramp(t) * tert[t - 1] / (1 + r) ** t for t in range(1, N + 1))

    filtre_expl = lambda lid, x: x["porteur"] == "Exploitants"  # noqa: E731
    ech_p = _echeancier(couts["par_levier"], Np, filtre=filtre_expl, net=True)
    res_p = (ctx.get("valeur_residuelle") or 0) * _residuel(couts["par_levier"], Np, filtre=filtre_expl, net=True)
    flux_p = [-ech_p[0]] + [ramp(t) * prive[t - 1] - ech_p[t] for t in range(1, Np + 1)]
    flux_p[Np] += res_p
    van_priv = sum(f / (1 + rp) ** t for t, f in enumerate(flux_p))

    # Condition pour un FNTA positif (guide p. 80) : taux d'aide uniforme aux investissements des exploitants qui l'annule
    ech_brut = _echeancier(couts["par_levier"], Np, filtre=filtre_expl, net=False)
    gains_p = sum(ramp(t) * prive[t - 1] / (1 + rp) ** t for t in range(1, Np + 1))
    inv_p = sum(ech_brut[t] / (1 + rp) ** t for t in range(Np + 1))
    aide_equilibre = None
    if inv_p > 0:
        aide_equilibre = 0.0 if gains_p >= inv_p else (1 - gains_p / inv_p if gains_p > 0 else None)

    aides_ech = [0.0] * (N + 1)
    for lid, x in couts["par_levier"].items():
        if x["capex"] > 0 and x["aide_capex"] > 0:
            t, duree = 0, max(int(x["duree"]), 1)
            while t < N:
                aides_ech[t] += x["aide_capex"]
                t += duree
    cout_public = sum(aides_ech[t] / (1 + r) ** t for t in range(N + 1)) + \
        sum(ramp(t) * couts["aide_om"] / (1 + r) ** t for t in range(1, N + 1))

    # Subvention d'équilibre de la retenue (guide INRAE, annexe 6) : taux d'aide à l'investissement qui annule la FNTA des
    # types raccordés (gain d'EBE dû à l'eau de la retenue, avant tarif, moins fonctionnement et annuité d'emprunt du
    # gestionnaire), puis celui qui leur laisse un bénéfice cible de 500 € par exploitation et par an (exemple de l'annexe).
    sub_retenue = subvention_equilibre_retenue(ctx, res, ref, couts)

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
            "flux_net_eco": flux_net, "flux_net_prive": flux_p, "chronique": chron,
            "tri_eco": tri(flux_net), "tri_prive": tri(flux_p), "retour_eco": temps_retour(flux_net, r),
            "retour_prive": temps_retour(flux_p, rp), "aide_equilibre_irrigants": aide_equilibre,
            "quadrant": acb.quadrant(van_eco, van_priv), "subvention_retenue": sub_retenue,
            "erc": couts.get("erc", 0.0), "recuperation": couts.get("recuperation", {}),
            "equite": eq, "capex": couts["capex"], "aides": couts["aide_capex"], "om": couts["om"]}


def subvention_equilibre_retenue(ctx, res, ref, couts, cible_par_expl: float = 500.0) -> Optional[Dict[str, Any]]:
    r = couts["par_levier"].get("retenue")
    if not r or r["capex"] <= 0:
        return None
    raccordes = (res.get("leviers") or {}).get("retenue", {}).get("types_raccordes") or []
    med = res["annees"]["mediane"]["types"]
    n = sum(med[t]["n"] for t in raccordes if t in med)
    if not n:
        return None
    d_ebe = sum(res["types_esp"][t]["ebe"] * med[t]["n"] - ref["types_esp"][t]["ebe"] * ref["annees"]["mediane"]["types"][t]["n"]
                for t in raccordes if t in med)
    recettes = (couts.get("recuperation") or {}).get("retenue", {}).get("recettes", 0.0)
    gain_avant_tarif = d_ebe + recettes          # ce que l'eau de la retenue rapporte aux raccordés, avant de la payer
    hyp = ctx.get("hyp") or {}
    i = float(hyp.get("taux_emprunt_gestionnaire", 0.02))
    nd = int(hyp.get("duree_emprunt_gestionnaire", 20))
    a = acb.annuite_emprunt(1.0, 0.0, i, nd)       # annuité pour 1 € emprunté
    K, om = r["capex"], r["om"]

    def taux(cible_totale):
        s_ = 1 - (gain_avant_tarif - om - cible_totale) / (K * a)
        return None if s_ > 1 else max(s_, 0.0)
    s0, s500 = taux(0.0), taux(cible_par_expl * n)
    return {"types": raccordes, "exploitations": n, "gain_avant_tarif": gain_avant_tarif, "gain_par_expl": gain_avant_tarif / n,
            "om": om, "capex": K, "annuite_sans_aide": K * a, "taux_emprunt": i, "duree_emprunt": nd,
            "aide_equilibre": s0, "aide_benefice_cible": s500, "cible_par_expl": cible_par_expl,
            "aide_prevue": r["aide_capex"] / K}


def cout_efficacite_leviers(ctx, scenario, ref, ref_def: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
    """Chaque levier du scénario évalué seul face à la référence (VAN par action, guide p. 73 et 77)."""
    out = []
    ref_def = ref_def or {"id": "S0", "leviers": {}}
    for lid, p in (scenario.get("leviers") or {}).items():
        sc = {"id": lid, "leviers": {lid: p}}
        res = simuler(ctx, sc)
        ev = evaluer(ctx, res, ref, sc, ref_def)
        out.append({"id": lid, "libelle": ctx["leviers"][lid]["libelle"], "famille": ctx["leviers"][lid]["famille"],
                    "vol_gagne": ev["vol_gagne"], "cout_annuel": ev["cout_annuel"], "cout_m3": ev["cout_m3"],
                    "van_eco": ev["van_eco"], "van_privee": ev["van_privee"], "cout_public": ev["cout_public"],
                    "delta_revenu": ev["delta"]["revenu"], "quadrant": ev["quadrant"],
                    "aide_equilibre_irrigants": ev["aide_equilibre_irrigants"]})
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
        ("Majoration ERC des infrastructures (16 % Sivens / 5 %)", {"valeurs": {"majoration_erc_pct": 16}}, {"valeurs": {"majoration_erc_pct": 5}}),
        ("Baisse de la ressource naturelle en 2050 (35 % / 10 %)", {"valeurs": {"baisse_disponibilite_2050": 0.35}}, {"valeurs": {"baisse_disponibilite_2050": 0.10}}),
        ("Filières : coefficient INSEE 0,22 / G-EAU Adour amont 0,9", {"valeurs": {"multiplicateur_filieres": 0.22}}, {"valeurs": {"multiplicateur_filieres": 0.9}}),
        ("Travail familial libéré valorisé (100 % / 0 %)", {"valeurs": {"valorisation_travail_familial_pct": 100}}, {"valeurs": {"valorisation_travail_familial_pct": 0}}),
    ]
    def van(mod):
        v = dict(valeurs or {}); v.update(mod.get("valeurs", {}))
        r = dict(reference or {}); r.update(mod.get("reference", {}))
        c = contexte(data, v, r)
        rd = {"id": "S0", "leviers": {}}
        ref = simuler(c, rd)
        return evaluer(c, simuler(c, scenario), ref, scenario, rd)["van_eco"]
    centre = van({})
    out = []
    for nom, bas, haut in tests:
        vb, vh = van(bas), van(haut)
        out.append({"parametre": nom, "bas": vb, "haut": vh, "centre": centre, "ecart": abs(vh - vb)})
    out.sort(key=lambda x: -x["ecart"])
    return out
