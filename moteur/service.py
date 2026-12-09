# -*- coding: utf-8 -*-
"""
Couche de service : calcule tout ce qu'affichent ANALYSE et AGORA à partir de l'état du projet,
avec un cache (les mêmes hypothèses donnent toujours les mêmes résultats).
"""
from __future__ import annotations

import hashlib
import json
from collections import OrderedDict
from typing import Any, Dict, List, Optional

from . import financier as F
from . import amc, programme as P, repartition, scenario as S

_CACHE: "OrderedDict[str, Any]" = OrderedDict()


def fr(v, d=2, signe=False) -> str:
    """Nombre au format français (virgule décimale, espace des milliers, vrai signe moins)."""
    s = f"{v:+,.{d}f}" if signe else f"{v:,.{d}f}"
    return s.replace(",", " ").replace(".", ",").replace("-", "−")
ANNEES = [("esp", "Moyenne des années"), ("mediane", "Année médiane"), ("seche5", "Année sèche 1/5"), ("seche10", "Année sèche 1/10")]


def _cle(*objs) -> str:
    return hashlib.sha1(json.dumps(objs, sort_keys=True, default=str).encode()).hexdigest()


def _memo(cle, f):
    if cle in _CACHE:
        _CACHE.move_to_end(cle)
        return _CACHE[cle]
    v = f()
    _CACHE[cle] = v
    if len(_CACHE) > 60:
        _CACHE.popitem(last=False)
    return v


def ctx_de(data, etat):
    return S.contexte(data, etat.get("valeurs"), etat.get("reference"))


def calculer(data, etat) -> Dict[str, Any]:
    """Situation actuelle, référence, scénarios, évaluations et analyse multicritère."""
    cle = _cle("tout", data.get("id"), data.get("_surcharges"), data.get("_types_modifs"), etat.get("valeurs"), etat.get("reference"), etat.get("scenarios"),
               etat.get("colleges"), etat.get("poids_copil"), F.empreinte())

    def f():
        ctx = ctx_de(data, etat)
        actuel = S.simuler(ctx, {"id": "actuel", "nom": "Situation actuelle", "leviers": {}}, horizon="2025")
        scen = etat["scenarios"]
        ref_def = next((s for s in scen if s["id"] == "S0"), {"id": "S0", "nom": "Référence", "leviers": {}})
        ref = S.simuler(ctx, ref_def)
        res, ev = {"S0": ref}, {"S0": None}
        for s in scen:
            if s["id"] == "S0":
                continue
            res[s["id"]] = S.simuler(ctx, s)
            ev[s["id"]] = S.evaluer(ctx, res[s["id"]], ref, s, ref_def)
        # seuils des filières par rapport à la situation actuelle
        base = actuel["annees"]["mediane"]["filieres"]
        for r in list(res.values()) + [actuel]:
            for a in r["annees"].values():
                for fid, x in a["filieres"].items():
                    b = base[fid]["volume"]
                    x["part_actuel"] = x["volume"] / b if b else 1.0
                    x["sous_seuil"] = x["part_actuel"] < x["seuil_part"]
        # équité : dispersion entre types des écarts de revenu par rapport à la situation actuelle
        # (et non à la référence, sinon la référence aurait par construction une dispersion nulle)
        poids = {tid: t["n"] for tid, t in actuel["annees"]["mediane"]["types"].items()}
        for r in res.values():
            dist = {tid: (r["types_esp"][tid]["revenu"] - a["revenu"]) / a["produit"] * 100 if a["produit"] else 0.0
                    for tid, a in actuel["types_esp"].items()}
            r["ecarts_vs_actuel_pct"] = dist
            r["equite_vs_actuel"] = repartition.indicateurs_equite(dist, poids)["ecart_type_pct"]
        # indicateur hydrologique : déficit au point nodal (si le PTGE en a un, lu dans ses livrables)
        for r in res.values():
            r["point_nodal"] = P.deficit(ctx, r, actuel, r.get("programme"))
        tab = {sid: amc.valeurs(res[sid], ev[sid]) for sid in res}
        scores = amc.normaliser(tab)
        colleges = list(etat.get("colleges") or data["colleges"])
        if etat.get("poids_copil"):   # pondération arrêtée par le COPIL (guide p. 81 et 84), à côté de celles des collèges
            colleges.append({"id": "copil", "libelle": "COPIL (pondération arrêtée)", "poids": etat["poids_copil"]})
        return {"ctx": ctx, "actuel": actuel, "res": res, "ev": ev,
                "amc": {"valeurs": tab, "scores": scores, "classements": amc.classements(scores, colleges),
                        "non_domines": amc.non_domines(tab), "robustesse": amc.robustesse(scores, colleges)}}
    return _memo(cle, f)


def scenarios_ordonnes(etat) -> List[Dict[str, Any]]:
    return sorted(etat["scenarios"], key=lambda s: (s["id"] != "S0", s.get("origine") == "agora", s["id"]))


# ---------------------------------------------------------------------------------------------
# Indicateurs clés (cartes de comparaison)
# ---------------------------------------------------------------------------------------------
INDICATEURS = [
    # clé, libellé, unité, fonction(res, ev, annee) -> valeur, sens, explication
    ("va_tot", "Valeur ajoutée agriculture + filières", "M€/an", 1, "va"),
    ("revenu", "Revenu des exploitations", "M€/an", 1, "revenu"),
    ("emplois", "Emplois agricoles et filières", "emplois", 1, "va_filieres"),
    ("prelev", "Prélèvements dans le milieu à l'étiage", "Mm³", -1, "preleve"),
    ("sous_seuil", "Exploitations sous le seuil de revenu", "", -1, "sous_seuil"),
    ("cout_public", "Coût public (durée d'analyse, actualisé)", "M€", -1, "cout_public"),
    ("deficit", "Déficit d'étiage au point nodal (1 année sur 5)", "Mm³", -1, "deficit"),
]


def _val(r, annee):
    if annee == "esp":
        e = r["esp"]
        return {"va_tot": (e["va"] + e["va_filieres"]) / 1e6, "revenu": e["revenu"] / 1e6,
                "emplois": e["emplois_agri"] + e["emplois_filieres"], "prelev": e["preleve_milieu_total"] / 1e6,
                "sous_seuil": e["nb_sous_seuil"]}
    a = r["annees"][annee]
    return {"va_tot": (a["tot"]["va"] + a["va_filieres"]) / 1e6, "revenu": a["tot"]["revenu"] / 1e6,
            "emplois": a["emplois_agri"] + a["emplois_filieres"], "prelev": a["hydro"]["preleve_milieu_total"] / 1e6,
            "sous_seuil": a["nb_sous_seuil"]}


def cartes(calc, etat, annee="esp", ids=None) -> List[Dict[str, Any]]:
    ref = _val(calc["res"]["S0"], annee)
    out = []
    for s in scenarios_ordonnes(etat):
        if ids and s["id"] not in ids:
            continue
        if s["id"] not in calc["res"]:
            continue
        v = _val(calc["res"][s["id"]], annee)
        ev = calc["ev"].get(s["id"])
        v["cout_public"] = ev["cout_public"] / 1e6 if ev else 0.0
        ref_cp = 0.0
        lignes = []
        pn, pn0 = calc["res"][s["id"]].get("point_nodal"), calc["res"]["S0"].get("point_nodal")
        if pn and pn0:
            v["deficit"], ref["deficit"] = pn["deficit"] / 1e6, pn0["deficit"] / 1e6
        for cle, lib, unite, sens, expl in INDICATEURS:
            if cle not in v:
                continue
            r0 = ref_cp if cle == "cout_public" else ref[cle]
            d = v[cle] - r0
            ton = "neutre"
            if s["id"] != "S0" and abs(d) > 1e-6 * max(1, abs(r0)):
                ton = "bon" if d * sens > 0 else "mauvais"
            lignes.append({"cle": cle, "libelle": lib, "unite": unite, "valeur": v[cle], "delta": d, "ton": ton, "expl": expl})
        out.append({"id": s["id"], "nom": s["nom"], "description": s.get("description", ""), "origine": s.get("origine"),
                    "statut": s.get("statut"), "lignes": lignes, "ev": ev,
                    "non_domine": s["id"] in calc["amc"]["non_domines"]})
    return out


def tableau_hydrologie(calc, ids) -> List[Dict[str, Any]]:
    """Onglet « Hydrologie et volumes » : volumes de l'année sèche 1 sur 5 (ou médiane) et déficit au point nodal."""
    out = []
    act = calc["actuel"]["annees"]
    for sid in ["actuel"] + list(ids):
        r = calc["actuel"] if sid == "actuel" else calc["res"][sid]
        an = "seche5" if "seche5" in r["annees"] else "mediane"
        h = r["annees"][an]["hydro"]
        pn = r.get("point_nodal")
        if sid == "actuel" and calc["ctx"]["data"].get("point_nodal"):     # aujourd'hui : déficit historique du livrable
            hist = P.deficit_reference(calc["ctx"]["data"]["point_nodal"], 0.0, {})
            pn = {"deficit": hist["valeur"], "respect": hist["valeur"] <= 0} if hist else None
        out.append({"id": sid, "annee": an, "besoin": h["besoin_v95"] / 1e6, "attribue": h["attribue"] / 1e6,
                    "preleve_agri": h["preleve_agri"] / 1e6, "consomme_agri": h["consomme_agri"] / 1e6,
                    "depuis_stockage": h["depuis_stockage"] / 1e6, "aep": h["aep"] / 1e6, "industrie": h["industrie"] / 1e6,
                    "preleve_total": h["preleve_milieu_total"] / 1e6,
                    "d_preleve_agri": (h["preleve_agri"] - act[an]["hydro"]["preleve_agri"]) / 1e6,
                    "deficit": pn["deficit"] / 1e6 if pn else None, "respect": pn["respect"] if pn else None})
    return out


# ---------------------------------------------------------------------------------------------
# Explorer les effets
# ---------------------------------------------------------------------------------------------
def decomposition_va(calc, sid, annee="mediane") -> List[Dict[str, Any]]:
    """Décomposition de l'écart de valeur ajoutée agricole (scénario − référence), en M€."""
    a, b = calc["res"][sid]["annees"][annee], calc["res"]["S0"]["annees"][annee]
    ctx = calc["ctx"]
    etapes = []
    cultures = sorted(set(a["cultures"]) | set(b["cultures"]))
    for c in cultures:
        d = a["cultures"].get(c, {}).get("produit", 0.0) - b["cultures"].get(c, {}).get("produit", 0.0)
        if abs(d) > 1e3:
            lib = (a["cultures"].get(c) or b["cultures"].get(c))["libelle"]
            etapes.append({"libelle": "Production : " + lib.lower(), "valeur": d / 1e6})
    ta, tb = a["tot"], b["tot"]
    for lib, k, signe in [("Atelier d'élevage", "atelier_produit", 1), ("Charges opérationnelles", "charges_ope", -1),
                          ("Coût de l'eau", "eau_reel", -1), ("Redevances et tarifs de l'eau", "eau_transfert", -1),
                          ("Charges des leviers", "leviers_om", -1), ("Fourrage et atelier", "atelier_charges", -1),
                          ("Part fixe ASA", "part_fixe", -1)]:
        d = signe * (ta[k] - tb[k])
        if abs(d) > 1e3:
            etapes.append({"libelle": lib, "valeur": d / 1e6})
    d_struct = -ctx["part_ci_structure"] * (ta["charges_structure"] - tb["charges_structure"])
    if abs(d_struct) > 1e3:
        etapes.append({"libelle": "Charges de structure", "valeur": d_struct / 1e6})
    return etapes


def acteurs(calc, sid) -> List[Dict[str, Any]]:
    """Matrice des coûts et bénéfices par acteur (écarts annuels à la référence, sauf mention)."""
    r, ref, ev = calc["res"][sid], calc["res"]["S0"], calc["ev"].get(sid)
    if not ev:
        return []
    c = r["couts"]
    irr = [t for t, x in r["annees"]["mediane"]["types"].items() if x["irr_ha"] > 0]
    d_ebe_irr = sum(r["types_esp"][t]["ebe"] * r["annees"]["mediane"]["types"][t]["n"] - ref["types_esp"][t]["ebe"] * ref["annees"]["mediane"]["types"][t]["n"] for t in irr)
    non = [t for t in r["types_esp"] if t not in irr]
    d_ebe_non = sum(r["types_esp"][t]["ebe"] * r["annees"]["mediane"]["types"][t]["n"] - ref["types_esp"][t]["ebe"] * ref["annees"]["mediane"]["types"][t]["n"] for t in non)
    expl = {k: v for k, v in c["par_levier"].items() if v["porteur"] == "Exploitants"}
    inv_expl = sum(v["capex"] - v["aide_capex"] for v in expl.values())
    aides_expl = sum(v["aide_capex"] for v in expl.values())
    lignes = [
        {"acteur": "Exploitations irrigantes", "couts": f"Investissements à leur charge : {fr(inv_expl/1e6, 2)} M€ ; fonctionnement des leviers et tarifs de l'eau inclus dans l'EBE",
         "benefices": f"Écart d'EBE : {fr(d_ebe_irr/1e6, 2, True)} M€/an (aides reçues : {fr(aides_expl/1e6, 2)} M€)", "solde": d_ebe_irr / 1e6, "monetaire": True},
        {"acteur": "Exploitations non irrigantes", "couts": "Aucun coût direct", "benefices": f"Écart d'EBE : {fr(d_ebe_non/1e6, 2, True)} M€/an",
         "solde": d_ebe_non / 1e6, "monetaire": True},
    ]
    if c["retenue"]:
        rt = c["retenue"]
        lignes.append({"acteur": "Gestionnaire des retenues", "couts": f"Fonctionnement {fr(rt['om']/1e6, 2)} M€/an ; annuité nette {fr(rt['annuite_nette']/1e6, 2)} M€/an",
                       "benefices": f"Recettes du tarif {fr(rt['recettes']/1e6, 2)} M€/an ; récupération des coûts de fonctionnement {fr(rt['taux_fonctionnement']*100, 0)} %, coût complet {fr(rt['taux_complet']*100, 0)} %",
                       "solde": (rt["recettes"] - rt["om"] - rt["annuite_nette"]) / 1e6, "monetaire": True})
    lignes.append({"acteur": "Financeurs publics (agence, région, FEADER)", "couts": f"Subventions : {fr(c['aide_capex']/1e6, 2)} M€ d'investissement, {fr(c['aide_om']/1e6, 2)} M€/an d'aides annuelles ; coût public actualisé {fr(ev['cout_public']/1e6, 1)} M€",
                   "benefices": "Atteinte des objectifs de gestion de l'eau (voir milieux)", "solde": -ev["cout_public"] / 1e6, "monetaire": True})
    lignes.append({"acteur": "Filières (collecte, transformation)", "couts": "Adaptation des outils si les volumes changent",
                   "benefices": f"Écart de valeur ajoutée : {fr(ev['delta']['va_filieres']/1e6, 2, True)} M€/an", "solde": ev["delta"]["va_filieres"] / 1e6, "monetaire": True})
    if "fuites_aep" in c["par_levier"]:
        v = c["par_levier"]["fuites_aep"]
        lignes.append({"acteur": "Collectivités et usagers de l'eau potable", "couts": f"Investissement net {fr((v['capex']-v['aide_capex'])/1e6, 2)} M€ (prix de l'eau)",
                       "benefices": "Sécurisation de l'eau potable à l'étiage", "solde": None, "monetaire": False})
    s5, s5r = r["annees"]["seche5"]["hydro"], ref["annees"]["seche5"]["hydro"]
    lignes.append({"acteur": "Milieux aquatiques", "couts": "–",
                   "benefices": f"Prélèvements à l'étiage en année sèche 1/5 : {fr((s5['preleve_milieu_total']-s5r['preleve_milieu_total'])/1e6, 2, True)} Mm³ (non monétarisé)",
                   "solde": None, "monetaire": False})
    lignes.append({"acteur": "Économie locale (effets induits)", "couts": "–", "benefices": f"Écart d'activité tertiaire induite : {fr(ev['delta']['tertiaire']/1e6, 2, True)} M€/an (présenté à part de la VAN)",
                   "solde": ev["delta"]["tertiaire"] / 1e6, "monetaire": True})
    return lignes


def zoom_sous_bassins(calc, sid, annee="mediane"):
    a, b = calc["res"][sid]["annees"][annee]["sous_bassins"], calc["res"]["S0"]["annees"][annee]["sous_bassins"]
    return [{"id": k, "nom": a[k]["nom"], "va": a[k]["va"] / 1e6, "d_va": (a[k]["va"] - b[k]["va"]) / 1e6,
             "revenu": a[k]["revenu"] / 1e6, "d_revenu": (a[k]["revenu"] - b[k]["revenu"]) / 1e6,
             "preleve": a[k]["preleve"] / 1e6, "d_preleve": (a[k]["preleve"] - b[k]["preleve"]) / 1e6,
             "emplois": a[k]["emplois"], "exploitations": a[k]["exploitations"], "sous_seuil": a[k]["sous_seuil"],
             "d_sous_seuil": a[k]["sous_seuil"] - b[k]["sous_seuil"]} for k in a]


def zoom_types(calc, sid, annee="mediane", sous_bassin: Optional[str] = None):
    a, b = calc["res"][sid]["annees"][annee]["types"], calc["res"]["S0"]["annees"][annee]["types"]
    out = []
    for tid, t in a.items():
        if sous_bassin and t["sous_bassins"].get(sous_bassin, 0) <= 0:
            continue
        r0 = b[tid]
        out.append({"id": tid, "nom": t["nom"], "court": t["court"], "n": t["n"], "sol": t["sol"],
                    "revenu": t["revenu"], "d_revenu": t["revenu"] - r0["revenu"],
                    "d_revenu_pct": (t["revenu"] - r0["revenu"]) / abs(r0["revenu"]) * 100 if r0["revenu"] else 0.0,
                    "ebe": t["ebe"], "va": t["va"], "seuil": t["seuil_revenu"], "sous_seuil": t["sous_seuil"],
                    "sous_seuil_ref": r0["sous_seuil"], "preleve": t["volume_preleve"], "alloue": t["volume_alloue"] or 0.0,
                    "besoin": t["besoin_v95"], "valeur_marginale": t["valeur_marginale"],
                    "part_sb": t["sous_bassins"].get(sous_bassin, 1.0) if sous_bassin else 1.0})
    return out


def detail_type(calc, sid, tid, annee="mediane"):
    a, b = calc["res"][sid]["annees"][annee]["types"][tid], calc["res"]["S0"]["annees"][annee]["types"][tid]
    lb = {l["culture"] + ("_i" if l["irrigue"] else "_p"): l for l in b["lignes"]}
    lignes = []
    for l in a["lignes"]:
        r0 = lb.get(l["culture"] + ("_i" if l["irrigue"] else "_p"))
        lignes.append(dict(l, ref_ha=r0["ha"] if r0 else 0.0, ref_marge=r0["marge_brute"] if r0 else 0.0,
                           ref_rendement=r0["rendement"] if r0 else None, ref_apport=r0["apport_mm"] if r0 else None))
    return {"a": a, "b": b, "lignes": lignes}


# ---------------------------------------------------------------------------------------------
# Répartition
# ---------------------------------------------------------------------------------------------
def comparer_regles(data, etat, sid="S0", annee_id="seche5", volume_mm3: Optional[float] = None,
                    regles: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
    cle = _cle("rep", data.get("id"), data.get("_surcharges"), data.get("_types_modifs"), etat.get("valeurs"), etat.get("reference"), etat.get("scenarios"), sid, annee_id, volume_mm3, regles)

    def f():
        ctx = ctx_de(data, etat)
        sc = next((s for s in etat["scenarios"] if s["id"] == sid), {"leviers": {}})
        lev = S.params_leviers(ctx, sc.get("leviers"))
        annee = next(a for a in ctx["annees"] if a["id"] == annee_id)
        hor = ctx["reference"]["horizon"]
        aj = float(sc.get("ajustement_vp_pct", 0) or 0)
        off = S.offre_eau(ctx, lev, annee, hor, aj)
        V = volume_mm3 * 1e6 if volume_mm3 else off["total"]
        libre = S.simuler_annee(ctx, lev, annee, hor, {"sans_contrainte": True}, None, aj)
        regs = regles or [{"base": b} for b in ("historique", "surfaces", "besoins", "uniforme")]
        lib = {r["id"]: r["libelle"] for r in data["regles_repartition"]}
        out = []
        for rg in regs:
            a = S.simuler_annee(ctx, lev, annee, hor, rg, V, aj)
            nom = lib.get(rg["base"], rg["base"])
            if rg.get("plancher"):
                nom += f" + plancher {fr(rg['plancher']*100, 0)} %"
            if rg.get("reallocation"):
                nom += " + réallocation"
            types = []
            pertes_pct, poids = {}, {}
            perte_tot = 0.0
            vol_tot = sum((t["volume_alloue"] or 0) * t["n"] for t in a["types"].values() if t["irr_ha"] > 0)
            for tid, t in a["types"].items():
                if t["irr_ha"] <= 0:
                    continue
                l0 = libre["types"][tid]
                perte = l0["revenu"] - t["revenu"]
                pct = perte / l0["produit"] * 100 if l0["produit"] else 0.0  # en % du produit brut sans contrainte
                pertes_pct[tid], poids[tid] = pct, t["n"]
                perte_tot += perte * t["n"]
                types.append({"id": tid, "court": t["court"], "n": t["n"], "alloue": t["volume_alloue"] or 0.0,
                              "preleve": t["volume_preleve"], "consomme": t["volume_consomme"], "besoin": t["besoin_v95"],
                              "couverture": (t["volume_alloue"] or 0) / t["besoin_v95"] * 100 if t["besoin_v95"] else 0.0,
                              "revenu": t["revenu"], "perte": perte, "perte_pct": pct, "sous_seuil": t["sous_seuil"],
                              "valeur_marginale": t["valeur_marginale"],
                              "part_volume": (t["volume_alloue"] or 0) * t["n"] / vol_tot * 100 if vol_tot else 0.0})
            for x in types:
                x["part_effort"] = x["perte"] * x["n"] / perte_tot * 100 if perte_tot > 0 else 0.0
            eq = repartition.indicateurs_equite(pertes_pct, poids)
            h = a["hydro"]
            out.append({"regle": rg, "nom": nom, "types": types, "perte_totale": perte_tot, "marge_totale": a["tot"]["marge_brute"],
                        "revenu_total": a["tot"]["revenu"], "equite": eq, "nb_sous_seuil": sum(t["n"] * t.get("part_sous_seuil", 1.0 if t["sous_seuil"] else 0.0) for t in types),
                        "types_penalises": sum(1 for t in types if t["perte_pct"] > 25),
                        "attribue": h["attribue"], "preleve": h["preleve_agri"], "consomme": h["consomme_agri"],
                        "non_utilise": h["attribue"] - h["preleve_agri"]})
        # situations où les règles divergent
        div = []
        if out:
            for t in out[0]["types"]:
                vals = [next(x["perte_pct"] for x in o["types"] if x["id"] == t["id"]) for o in out]
                if max(vals) - min(vals) > 15:
                    div.append({"id": t["id"], "court": t["court"], "min": min(vals), "max": max(vals)})
        return {"volume": V, "volume_defaut": off["total"], "besoin_total": libre["hydro"]["besoin_v95"],
                "optimum_total": libre["hydro"]["preleve_agri"], "annee": annee, "regles": out, "divergences": div}
    return _memo(cle, f)


# ---------------------------------------------------------------------------------------------
# Variante en séance
# ---------------------------------------------------------------------------------------------
def variante(data, etat, base_id: str, reglages: Dict[str, Any]) -> Dict[str, Any]:
    """Scénario dérivé d'un scénario existant par quelques réglages simples (curseurs d'AGORA)."""
    base = next((s for s in etat["scenarios"] if s["id"] == base_id), etat["scenarios"][0])
    sc = json.loads(json.dumps(base))
    lev = sc.setdefault("leviers", {})
    if "ajustement_vp_pct" in reglages:
        sc["ajustement_vp_pct"] = float(reglages["ajustement_vp_pct"])
    if "retenue_mm3" in reglages:
        v = float(reglages["retenue_mm3"])
        if v > 0:
            lev.setdefault("retenue", {}).update({"volume_mm3": v})
        else:
            lev.pop("retenue", None)
    for lid, cle in (("pilotage", "pilotage"), ("sorgho", "sorgho"), ("esquive", "esquive")):
        if cle in reglages:
            a = float(reglages[cle]) / 100.0
            if a > 0:
                lev.setdefault(lid, {}).update({"adoption": a})
            else:
                lev.pop(lid, None)
    if "aide_pct" in reglages:
        for p in lev.values():
            p["aide"] = float(reglages["aide_pct"]) / 100.0
    sc["id"], sc["nom"] = "VAR", "Variante"
    if sc.get("origine") == "programme":   # une variante du programme adopté est une variante de séance, pas le programme
        sc["origine"] = "agora"
    return sc


def evaluer_variante(data, etat, sc) -> Dict[str, Any]:
    calc = calculer(data, etat)
    ctx = calc["ctx"]
    r = S.simuler(ctx, sc)
    ev = S.evaluer(ctx, r, calc["res"]["S0"], sc, next((s for s in etat["scenarios"] if s["id"] == "S0"), {"id": "S0", "leviers": {}}))
    v = _val(r, "esp")
    return {"indicateurs": {**v, "cout_public": ev["cout_public"] / 1e6, "van_eco": ev["van_eco"] / 1e6,
                            "van_privee": ev["van_privee"] / 1e6, "cout_m3": ev["cout_m3"]},
            "ref": {**_val(calc["res"]["S0"], "esp"), "cout_public": 0.0},
            "types": [{"court": t["court"], "d_pct": ev["ecarts_revenu_pct"][tid]} for tid, t in r["annees"]["mediane"]["types"].items()],
            "scenario": sc}


# ---------------------------------------------------------------------------------------------
# Croisement avec et sans changement climatique ; sensibilité au prix d'une culture (lot 3, 07/12/2026)
# ---------------------------------------------------------------------------------------------
def croisement_climat(data, etat) -> Dict[str, Any]:
    """Chaque scénario calculé avec le climat de la référence et sans changement climatique (décision Q4). Les écarts
    sont toujours mesurés à la référence S0 du même climat."""
    climats = [etat["reference"].get("climat", "central")]
    if "sans_cc" not in climats and any(t["id"] == "sans_cc" for t in data["trajectoires_climat"]):
        climats.append("sans_cc")
    lib = {t["id"]: t["libelle"] for t in data["trajectoires_climat"]}
    lignes = {}
    for cl in climats:
        e2 = json.loads(json.dumps(etat))
        e2["reference"]["climat"] = cl
        calc = calculer(data, e2)
        for s in scenarios_ordonnes(e2):
            if s["id"] not in calc["res"]:
                continue
            r, ev = calc["res"][s["id"]], calc["ev"].get(s["id"])
            pn = r.get("point_nodal")
            lignes.setdefault(s["id"], {"id": s["id"], "nom": s["nom"], "climats": {}})["climats"][cl] = {
                "van_eco": ev["van_eco"] if ev else None, "van_privee": ev["van_privee"] if ev else None,
                "d_revenu": ev["delta"]["revenu"] if ev else 0.0, "revenu": r["esp"]["revenu"],
                "prelev": r["esp"]["preleve_milieu_total"], "deficit": pn["deficit"] if pn else None,
                "respect": pn["respect"] if pn else None}
    return {"climats": [(c, lib.get(c, c)) for c in climats], "lignes": list(lignes.values())}


def sensibilite_prix(data, etat, sid: str, cle: str = "prix.mais_grain",
                     facteurs=(0.7, 0.85, 1.0, 1.15, 1.3)) -> Dict[str, Any]:
    """VAN et revenus d'un scénario selon le prix d'une culture (une seule hypothèse varie ; la référence S0 est
    recalculée au même prix). Répond à la critique du CGAAER (2026) : ne jamais présenter un seul jeu de prix."""
    ctx0 = ctx_de(data, etat)
    base = float(ctx0["hyp"].get(cle) or 0)
    sc = next((s for s in etat["scenarios"] if s["id"] == sid), None)
    if not base or sc is None:
        return {"cle": cle, "base": base, "points": []}
    pts = []
    for k in facteurs:
        v = dict(etat.get("valeurs") or {})
        v[cle] = round(base * k, 2)
        ctx = S.contexte(data, v, etat.get("reference"))
        rd = {"id": "S0", "leviers": {}}
        ref = S.simuler(ctx, rd)
        res = S.simuler(ctx, sc) if sid != "S0" else ref
        ev = S.evaluer(ctx, res, ref, sc, rd) if sid != "S0" else None
        pts.append({"facteur": k, "prix": v[cle], "revenu_ref": ref["esp"]["revenu"], "revenu": res["esp"]["revenu"],
                    "nb_sous_seuil": res["esp"]["nb_sous_seuil"], "van_eco": ev["van_eco"] if ev else None,
                    "van_privee": ev["van_privee"] if ev else None})
    signes = {(p["van_eco"] or 0) > 0 for p in pts if p["van_eco"] is not None}
    return {"cle": cle, "base": base, "points": pts, "robuste": len(signes) <= 1}

# ---------------------------------------------------------------------------------------------
# Risque (guide INRAE p. 79) : encadrement optimiste / pessimiste et Monte-Carlo, à la demande (mis en cache)
# ---------------------------------------------------------------------------------------------
def risques(data, etat, sid: str, monte_carlo: bool = False, n: int = 100) -> Dict[str, Any]:
    from . import risques as K
    sc = next((s for s in etat["scenarios"] if s["id"] == sid), None)
    if sc is None or sid == "S0":
        return {}
    base = (data.get("id"), data.get("_surcharges"), data.get("_types_modifs"), data.get("_types_modifs"), etat.get("valeurs"), etat.get("reference"), sc)
    out = {"encadrement": _memo(_cle("encadrement", *base), lambda: K.encadrement(data, etat, sc))}
    if monte_carlo:
        out["monte_carlo"] = _memo(_cle("monte_carlo", n, *base), lambda: K.monte_carlo(data, etat, sc, n))
    return out

def effets_leviers(data, etat, calc, sid: str) -> Dict[str, Any]:
    """Chaque action d'un scénario évaluée seule face à la référence (eau gagnée, coût public, VAN), avec la part due aux
    interactions entre actions (écart entre le scénario complet et la somme des actions seules). Mis en cache."""
    sc = next((x for x in etat["scenarios"] if x["id"] == sid), None)
    if not sc or sid == "S0" or not sc.get("leviers"):
        return {"leviers": [], "interaction_vol": 0.0, "interaction_cout": 0.0}
    ref_def = next((x for x in etat["scenarios"] if x["id"] == "S0"), {"id": "S0", "leviers": {}})

    def f():
        lv = S.cout_efficacite_leviers(calc["ctx"], sc, calc["res"]["S0"], ref_def)
        ev = calc["ev"][sid]
        return {"leviers": lv, "interaction_vol": ev["vol_gagne"] - sum(x["vol_gagne"] for x in lv),
                "interaction_cout": ev["cout_public"] - sum(x["cout_public"] for x in lv)}
    return _memo(_cle("effets_leviers", sid, sc, etat.get("valeurs"), etat.get("reference")), f)


def sensibilite_memo(data, etat, sid: str):
    sc = next(x for x in etat["scenarios"] if x["id"] == sid)
    return _memo(_cle("sensibilite", sid, sc, etat.get("valeurs"), etat.get("reference")),
                 lambda: S.sensibilite(data, etat.get("valeurs"), etat["reference"], sc))


def tendanciel_variante(data, etat, reglages: Dict[str, str]) -> Dict[str, Any]:
    """Situation actuelle et scénario sans projet avec des hypothèses de référence modifiées (atelier « Construire la future
    gestion de l'eau », étape 3). Seuls la situation actuelle et S0 sont recalculés. Mis en cache."""
    ref = dict(etat.get("reference") or {}, **reglages)

    def f():
        ctx = S.contexte(data, etat.get("valeurs"), ref)
        actuel = S.simuler(ctx, {"id": "actuel", "leviers": {}}, horizon="2025")
        s0 = S.simuler(ctx, next((x for x in etat["scenarios"] if x["id"] == "S0"), {"id": "S0", "leviers": {}}))
        return {"actuel": actuel, "S0": s0, "reference": ref}
    return _memo(_cle("tendanciel", data.get("id"), data.get("_surcharges"), data.get("_types_modifs"), etat.get("valeurs"), ref,
                     etat.get("scenarios"), F.empreinte()), f)
