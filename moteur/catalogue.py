# -*- coding: utf-8 -*-
"""
Catalogue unique des leviers et des actions (décision du 09/12/2026)
===================================================================
Les leviers simulés par le modèle (table nationale Leviers de Grist, valeurs locales dans Leviers_valeurs) et les actions
du programme adopté (fiches-actions du livrable) sont présentés dans un même catalogue, rangé par domaine. Chaque fiche
donne la nature de l'action, ses coûts, ses économies d'eau, ses effets économiques, les financeurs et les sources.

Le catalogue a vocation à devenir national (table Grist alimentée à partir de sources établies, complétée ou modifiée
par l'animateur de chaque PTGE) ; en attendant, il assemble les deux sources existantes.
"""
from __future__ import annotations

from typing import Any, Dict, List

# domaine : (icône DSFR, libellé, description)
DOMAINES = {
    "irrigation": ("fr-icon-drop-line", "Économies d'eau en irrigation", "Pilotage, matériel, sobriété des irrigants"),
    "agronomie": ("fr-icon-plant-line", "Agronomie et assolements", "Variétés, cultures moins consommatrices, sols"),
    "stockage": ("fr-icon-flood-line", "Stockage et substitution", "Retenues, réutilisation des eaux usées, transferts"),
    "eau_potable": ("fr-icon-home-4-line", "Eau potable", "Fuites des réseaux, économies des ménages et des collectivités"),
    "industrie": ("fr-icon-building-line", "Industrie et énergie", "Process industriels, hydroélectricité"),
    "milieux": ("fr-icon-leaf-line", "Milieux et aménagement", "Zones humides, cours d'eau, aménagement du territoire"),
    "gouvernance": ("fr-icon-team-line", "Gouvernance et gestion", "Règles de partage, tarification, suivi, connaissance"),
}

DOMAINE_LEVIER = {"pilotage": "irrigation", "efficience": "irrigation", "esquive": "agronomie", "sorgho": "agronomie",
                  "soja": "agronomie", "sols": "agronomie", "retenue": "stockage", "reut": "stockage",
                  "fuites_aep": "eau_potable", "tarification": "gouvernance"}

# Leviers dont l'essentiel des bénéfices n'est pas marchand : le cas du guide (calculé sur les seuls effets marchands)
# ne suffit pas à conclure ; leurs bénéfices sont appréciés dans l'analyse multicritère (partie 5).
NON_MARCHANDS = {"sols": "Bénéfices surtout non marchands : stockage de carbone, moindre érosion, qualité de l'eau (nitrates), "
                         "vie du sol, réserve utile à long terme. Ils ne sont pas dans la VAN : voir l'analyse multicritère (partie 5)."}

# Substitutions de cultures : la culture remplacée et la culture qui la remplace (marge brute comparée)
SUBSTITUTIONS = {"sorgho": ("mais_grain", "sorgho"), "soja": ("mais_grain", "soja")}


def _domaine_action(a: Dict[str, Any]) -> str:
    usage = (a.get("usage") or "").lower()
    axe = (a.get("axe") or "").upper()
    if usage == "eau potable":
        return "eau_potable"
    if usage in ("industrie", "hydroélectricité"):
        return "industrie"
    if usage == "milieux" or axe.startswith("D"):
        return "milieux"
    if axe.startswith("C"):
        return "stockage"
    if axe.startswith("B"):
        return "gouvernance"
    return "irrigation"


def marges_par_ha(res_s0: Dict[str, Any]) -> Dict[str, float]:
    """Marge brute par hectare irrigué de chaque culture dans le scénario sans projet, année médiane (moyenne pondérée
    par les surfaces des exploitations types) : produit − charges opérationnelles − coût variable de l'eau."""
    tot: Dict[str, List[float]] = {}
    for t in res_s0["annees"]["mediane"]["types"].values():
        for l in t["lignes"]:
            if not l.get("irrigue") or not l.get("ha"):
                continue
            x = tot.setdefault(l["culture"], [0.0, 0.0])
            x[0] += l["marge_brute"] * t["n"]
            x[1] += l["ha"] * t["n"]
    return {c: v[0] / v[1] for c, v in tot.items() if v[1]}


def _fiche_levier(l, litterature, cultures, marges, locaux, param_levier) -> Dict[str, Any]:
    lit = litterature.get(l["id"], {})
    eco = []
    if l["id"] in SUBSTITUTIONS:
        avant, apres = SUBSTITUTIONS[l["id"]]
        if avant in marges and apres in marges:
            fm = lambda v, s="": format(v, s + ",.0f").replace(",", "\u202f")  # noqa: E731
            eco.append(f"Marge brute simulée par ha irrigué (sans projet, année médiane) : {cultures[avant]['libelle'].lower()} "
                       f"{fm(marges[avant])} €/ha, {cultures[apres]['libelle'].lower()} {fm(marges[apres])} €/ha, "
                       f"soit {fm(marges[apres] - marges[avant], '+')} €/ha pour chaque hectare substitué, avant l'effet de l'eau "
                       "libérée sur les autres cultures. Cette différence entre dans la valeur ajoutée et la VAN.")
    if l.get("eco"):
        eco.append(l["eco"])
    return {
        "id": f"lev-{l['id']}", "type": "levier", "levier": l["id"], "libelle": l["libelle"], "nature": l.get("famille", ""),
        "description": [("Eau", l.get("hydro")), ("Agronomie", l.get("agro"))],
        "couts": [param_levier(k, v) for k, v in (l.get("couts") or {}).items()] or [("Coût direct", "aucun")],
        "cout_litt": lit.get("cout"), "source_cout": lit.get("source_cout") or l.get("source"),
        "eau": (f"{lit['gain']['bas']} à {lit['gain']['haut']} % (valeur centrale {lit['gain']['centre']} %)" if lit.get("gain") else None),
        "eau_effet": [param_levier(k, v) for k, v in (l.get("effet") or {}).items()],
        "source_eau": lit.get("source_gain"), "eco": eco, "non_marchand": NON_MARCHANDS.get(l["id"]),
        "financeurs": l.get("financeurs") if l.get("financeurs") not in (None, "", "–") else None,
        "aide": (l.get("parametres") or {}).get("aide"), "conditions": l.get("conditions"),
        "reglages": [param_levier(k, v) for k, v in (l.get("parametres") or {}).items()],
        "manques": lit.get("manque") or [], "local": l["id"] in (locaux or {}), "origine": "levier simulé (référentiel national)",
        "actions_locales": []}


def _action_locale(a, axe) -> Dict[str, Any]:
    eau = []
    for k, lib in (("eco_annuelle_m3", "Économie annuelle"), ("eco_etiage_m3", "Économie à l'étiage"), ("stock_m3", "Stock mobilisé"),
                   ("effet_deficit_m3", "Baisse du déficit au point nodal")):
        if a.get(k):
            eau.append((lib, f"{a[k] / 1e6:.2f} Mm³".replace(".", ",")))
    cout = None
    if a.get("cout_bas") or a.get("cout_haut"):
        b, h = (a.get("cout_bas") or 0) / 1e3, (a.get("cout_haut") or a.get("cout_bas") or 0) / 1e3
        cout = (f"{b:,.0f} k€ HT" if b == h else f"{b:,.0f} – {h:,.0f} k€ HT").replace(",", "\u202f")
    return {"code": a["code"], "intitule": a["intitule"], "axe": f"{axe}{' · ' + a['sous_axe'] if a.get('sous_axe') else ''}",
            "cout": cout, "eau": eau, "maitre_ouvrage": a.get("maitre_ouvrage"), "avancement": a.get("avancement"),
            "financements": " · ".join(f"{f[0]} {f[1] * 100:.0f} %" for f in a.get("financements") or []) or None,
            "levier": a.get("levier") if a.get("traduite") else None}


def _fiche_action(a, axe) -> Dict[str, Any]:
    x = _action_locale(a, axe)
    return {
        "id": f"act-{a['code']}", "type": "action", "code": a["code"], "libelle": a["intitule"], "nature": a.get("nature") or "",
        "description": [("Axe du programme", x["axe"]), ("Usage", a.get("usage")), ("Avancement", a.get("avancement"))],
        "couts": [("Investissement", x["cout"])] if x["cout"] else [("Coût", "non chiffré")], "cout_litt": None,
        "source_cout": "Fiche-action du programme adopté (livrable)", "eau": None, "eau_effet": x["eau"] or [("Effet", "non quantifié")],
        "source_eau": "Fiche-action du programme adopté", "eco": [], "non_marchand": None, "financeurs": x["financements"],
        "aide": a.get("taux_aide"), "conditions": None, "reglages": [], "maitre_ouvrage": a.get("maitre_ouvrage"),
        "levier_lie": x["levier"], "manques": [] if x["cout"] else ["coût non chiffré"], "local": True,
        "origine": "action du programme adopté (sans type au catalogue national)", "actions_locales": []}


def construire(leviers: List[Dict[str, Any]], actions_axes, litterature: Dict[str, Any], cultures: Dict[str, Any],
               res_s0: Dict[str, Any], locaux: Dict[str, Any], param_levier, types: List[Dict[str, Any]] = None,
               rattachement: Dict[str, str] = None) -> List[Dict[str, Any]]:
    """Catalogue par domaine : [{id, icone, libelle, description, fiches}] dans l'ordre de DOMAINES ; domaines vides omis.

    Avec ``types`` (table nationale Catalogue_actions), chaque fiche est un type d'action : sa description nationale, le levier
    qui le simule (coûts, effets, réglages) et les actions du programme local qui s'y rattachent (``rattachement`` : code de
    fiche-action -> code du type). Les leviers et actions sans type gardent leur propre fiche."""
    marges = marges_par_ha(res_s0)
    fiches: Dict[str, List[Dict[str, Any]]] = {k: [] for k in DOMAINES}
    lev = {l["id"]: l for l in leviers}
    par_type: Dict[str, List[Dict[str, Any]]] = {}
    seules = []
    for axe, acts in actions_axes or []:
        for a in acts:
            ty = (rattachement or {}).get(a["code"])
            if types and ty:
                par_type.setdefault(ty, []).append(_action_locale(a, axe))
            else:
                seules.append((a, axe))
    vus = set()
    for ty in [t for t in (types or []) if t.get("Actif", True)]:
        l = lev.get(ty.get("Levier") or "")
        if l:
            f = _fiche_levier(l, litterature, cultures, marges, locaux, param_levier)
            vus.add(l["id"])
            f["description"] = [("Ce que recouvre l'action", ty.get("Description"))] + f["description"]
            f["eco"] = [x for x in [ty.get("Effet_economique")] if x] + f["eco"]
            f["origine"] = "type d'action national, simulé par un levier"
        else:
            f = {"id": f"typ-{ty['Code']}", "type": "type", "levier": None, "libelle": ty.get("Libelle"), "nature": ty.get("Nature") or "",
                 "description": [("Ce que recouvre l'action", ty.get("Description")), ("Eau", ty.get("Effet_eau"))],
                 "couts": [], "cout_litt": None, "source_cout": "Fiches-actions du programme local", "eau": None, "eau_effet": [],
                 "source_eau": "Fiches-actions du programme local", "eco": [x for x in [ty.get("Effet_economique")] if x],
                 "non_marchand": None, "financeurs": None, "aide": None, "conditions": None, "reglages": [], "manques": [],
                 "local": False, "origine": "type d'action national, pas encore simulé par le modèle"}
        f["id"] = f"typ-{ty['Code']}"
        f["code_type"] = ty["Code"]
        f["libelle"] = ty.get("Libelle") or f["libelle"]
        nm = ty.get("Benefices_non_marchands")
        if nm and not f.get("non_marchand"):
            f["non_marchand"] = f"Bénéfices non marchands : {nm}"
        fin = ty.get("Financeurs")
        f["financeurs"] = " · ".join(x for x in [fin, (f"dispositifs : {ty['Dispositifs']}" if ty.get("Dispositifs") not in (None, "", "—") else None)] if x) or f["financeurs"]
        f["conditions"] = ty.get("Conditions") or f.get("conditions")
        f["actions_locales"] = par_type.get(ty["Code"], [])
        if not f["couts"]:
            f["couts"] = [(f"Action {x['code']}", x["cout"]) for x in f["actions_locales"] if x["cout"]] or [("Coût", "non chiffré au catalogue")]
        if not f["eau_effet"] and not f["eau"]:
            f["eau_effet"] = [(f"{lib} ({x['code']})", v) for x in f["actions_locales"] for lib, v in x["eau"]] or [("Effet", "non quantifié")]
        dom = ty.get("Domaine") if ty.get("Domaine") in DOMAINES else DOMAINE_LEVIER.get(ty.get("Levier") or "", "irrigation")
        fiches[dom].append(f)
    for l in leviers:
        if l["id"] not in vus:
            fiches[DOMAINE_LEVIER.get(l["id"], "irrigation")].append(_fiche_levier(l, litterature, cultures, marges, locaux, param_levier))
    for a, axe in seules:
        fiches[_domaine_action(a)].append(_fiche_action(a, axe))
    return [{"id": k, "icone": DOMAINES[k][0], "libelle": DOMAINES[k][1], "description": DOMAINES[k][2], "fiches": v}
            for k, v in fiches.items() if v]
