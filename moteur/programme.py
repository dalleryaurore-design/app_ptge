# -*- coding: utf-8 -*-
"""
Programme d'actions adopté et indicateur hydrologique au point nodal
====================================================================
Décision du 7 décembre 2026 (Q1, Q3) : le programme d'actions et le déficit au point nodal sont lus dans les livrables du
PTGE, rangés dans Grist (statut « à vérifier »), puis lus ici. Deux sources possibles, même format normalisé :
* ``depuis_fichier`` : fichier de lecture ``donnees/programmes/<PTGE>_*.json`` (sans Grist) ;
* ``depuis_grist``   : tables Programme_actions, Financements, Points_nodaux, Bilans_hydrologiques.

Traduction dans le moteur (scénario « PTGE adopté ») :
* une action rattachée à un levier agricole du moteur (pilotage, efficience, esquive, sorgho, soja, sols, tarification)
  ou aux fuites d'eau potable devient ce levier ; son effet et son coût sont calculés par le moteur à partir de ses
  propres références (sources primaires), et non repris du livrable (pas de double compte) ;
* les autres actions entrent par leur coût (moyenne des hypothèses basse et haute du livrable, aides plafonnées à 80 %)
  et par leur effet annoncé sur le déficit au point nodal. Leurs bénéfices non marchands ne sont pas monétarisés.

Indicateur hydrologique (déficit quinquennal au point nodal, une défaillance tolérée sur cinq ans) :
    déficit(scénario) = déficit de l'étude à usages actuels (horizon, climat)
                        − efficience × (prélèvement agricole actuel − prélèvement du scénario, année sèche 1/5)
                        − effets annoncés des actions non traduites en leviers
    efficience = part nette × part en amont du point nodal × part temporelle (09/12/2026, remplace le 0,12 d'Eaucéa) :
    * part nette : baisse de l'impact à l'étiage ÷ baisse du prélèvement (bilan de l'eau du moteur : les retours restitués
      pendant l'étiage ne sont pas un gain) ;
    * part en amont : baisse de prélèvement pondérée par ``part_amont_point_nodal`` de chaque sous-bassin ;
    * part temporelle : part des prélèvements de la saison qui tombe les jours sous le DOE, les années sèches 1 sur 5
      (``outils/efficience_point_nodal.py``, débits Hub'Eau). Le résultat reste à confronter au modèle du PGE (SMEAG).
"""
from __future__ import annotations

import json
import os
from typing import Any, Dict, List, Optional

PLAFOND_AIDES = 0.8   # plafond réglementaire des aides publiques pour une maîtrise d'ouvrage publique (décision Q8)
LEVIERS_AGRICOLES = {"pilotage", "efficience", "esquive", "sorgho", "soja", "sols", "tarification"}
LEVIERS_TRADUITS = LEVIERS_AGRICOLES | {"fuites_aep"}
EFFICIENCE_DEFAUT = 0.12
ID_SCENARIO = "S4"


def _taux(fin: List[float]) -> Dict[str, float]:
    brut = sum(fin)
    return {"taux_aide_brut": brut, "taux_aide": min(brut, PLAFOND_AIDES)}


def _action(code, intitule, nature, usage, levier, cb, ch, taux, eco_an, eco_et, stock, deficit, mo, avancement, commentaire):
    cout = ((cb or 0) + (ch if ch is not None else (cb or 0))) / 2 if (cb is not None or ch is not None) else None
    a = {"code": code, "intitule": intitule or "", "nature": nature or "autre", "usage": usage or "", "levier": levier or "",
         "cout_bas": cb, "cout_haut": ch, "cout": cout, "eco_annuelle_m3": eco_an, "eco_etiage_m3": eco_et, "stock_m3": stock,
         "effet_deficit_m3": deficit, "maitre_ouvrage": mo or "", "avancement": avancement or "prévu", "commentaire": commentaire or ""}
    a.update(_taux(taux))
    # une action n'est traduite en levier que si le livrable en fixe l'ambition (coût ou volume) : sinon le moteur
    # appliquerait une adoption par défaut que le programme n'a pas décidée (ex. C.1.1 « déjà chiffrée dans A.3.2 »)
    a["traduite"] = a["levier"] in LEVIERS_TRADUITS and bool(cout or eco_an or eco_et)
    return a


def depuis_fichier(chemin: str) -> Dict[str, Any]:
    with open(chemin, encoding="utf-8") as f:
        p = json.load(f)
    m = lambda v: None if v is None else v * 1e6   # noqa: E731
    actions = [_action(a["Code"], a.get("Intitule"), a.get("Nature"), a.get("Usage"), a.get("Levier"), a.get("Cout_bas"),
                       a.get("Cout_haut"), [f[1] for f in a.get("financements", [])], m(a.get("eco_annuelle_mm3")),
                       m(a.get("eco_etiage_mm3")), m(a.get("stock_mm3")), m(a.get("deficit_mm3")), a.get("Maitre_ouvrage"),
                       a.get("Avancement"), a.get("Commentaire")) for a in p["actions"]]
    pn = p.get("point_nodal") or {}
    bilans = [{"indicateur": b["Indicateur"], "situation": b["Situation"], "climat": b["Climat"], "horizon": str(b["Horizon"]),
               "valeur_m3": b["mm3"] * 1e6, "methode": b.get("Methode", ""), "page": b.get("page", ""), "statut": "à vérifier"}
              for b in p.get("bilans", [])]
    return {"programme": p["programme"], "ptge": p.get("ptge"), "annee_debut": p.get("annee_debut"), "annee_fin": p.get("annee_fin"),
            "source": p["livrable"]["titre"], "origine": "fichier de lecture du livrable", "statut": "à vérifier", "actions": actions,
            "point_nodal": {"nom": pn.get("Nom_station", ""), "doe_m3s": pn.get("DOE_m3s"), "defaillance": pn.get("Defaillance_toleree", ""),
                            "indicateur": pn.get("Indicateur_reference", ""), "bilans": bilans}}


def depuis_grist(actions: List[dict], financements: List[dict], points: List[dict], bilans: List[dict],
                 leviers: Dict[int, str], livrables: Optional[Dict[int, str]] = None) -> Optional[Dict[str, Any]]:
    """Programme en vigueur dans Grist (lignes rejetées et obsolètes écartées). None si le PTGE n'a pas de programme."""
    vivantes = lambda rs: [r for r in rs if r.get("Statut_validation") not in ("rejeté", "obsolète")]   # noqa: E731
    actions = vivantes(actions)
    if not actions:
        return None
    # programme le plus récent (année de début), si plusieurs
    prog = max({a.get("Programme") for a in actions}, key=lambda n: max((a.get("Annee_debut") or 0) for a in actions if a.get("Programme") == n))
    actions = [a for a in actions if a.get("Programme") == prog]
    fin: Dict[int, List[float]] = {}
    for f in vivantes(financements):
        if f.get("Taux") is not None:
            fin.setdefault(f.get("Action"), []).append(f["Taux"])
    out = [_action(a.get("Code"), a.get("Intitule"), a.get("Nature"), a.get("Usage"), leviers.get(a.get("Levier") or 0, ""),
                   a.get("Cout_bas"), a.get("Cout_haut"), fin.get(a["id"], []), a.get("Economie_annuelle_m3"), a.get("Economie_etiage_m3"),
                   a.get("Mobilisation_stock_m3"), a.get("Reduction_deficit_m3"), a.get("Maitre_ouvrage"), a.get("Avancement"),
                   a.get("Commentaire")) for a in sorted(actions, key=lambda a: a.get("Code") or "")]
    statuts = {a.get("Statut_validation") for a in actions}
    pn = next((p for p in vivantes(points) if p.get("Est_reference_PTGE")), None) or (vivantes(points) or [None])[0]
    bl = [{"indicateur": b.get("Indicateur"), "situation": b.get("Situation"), "climat": b.get("Climat"), "horizon": str(b.get("Horizon") or ""),
           "valeur_m3": b.get("Valeur"), "methode": b.get("Methode") or "", "page": b.get("Page") or "", "statut": b.get("Statut_validation")}
          for b in vivantes(bilans) if pn and b.get("Station") == pn["id"] and b.get("Valeur") is not None]
    liv = (livrables or {}).get(actions[0].get("Livrable") or 0, "")
    return {"programme": prog, "annee_debut": min((a.get("Annee_debut") or 9999) for a in actions),
            "annee_fin": max((a.get("Annee_fin") or 0) for a in actions), "source": liv or (actions[0].get("Source_detail") or ""),
            "origine": "Grist", "statut": "validé" if statuts == {"validé"} else "à vérifier", "actions": out,
            "point_nodal": {"nom": (pn or {}).get("Nom_station", ""), "doe_m3s": (pn or {}).get("DOE_m3s"),
                            "defaillance": (pn or {}).get("Defaillance_toleree", ""), "indicateur": (pn or {}).get("Indicateur_reference", ""),
                            "bilans": bl}}


# ---------------------------------------------------------------------------------------------
# Scénario « PTGE adopté »
# ---------------------------------------------------------------------------------------------
def scenario(prog: Dict[str, Any], data: Dict[str, Any]) -> Dict[str, Any]:
    """Scénario du moteur : leviers traduits (paramètres par défaut de la bibliothèque, aide du plan de financement)
    + coûts et effets des autres actions."""
    defauts = {l["id"]: l.get("parametres", {}) for l in data.get("leviers", [])}
    duree = max((prog.get("annee_fin") or 0) - (prog.get("annee_debut") or 0) + 1, 1)
    leviers: Dict[str, Dict[str, Any]] = {}
    for a in prog["actions"]:
        lid = a["levier"]
        if not a["traduite"] or lid not in defauts:
            continue
        q = dict(defauts[lid])
        if "aide" in q and a["taux_aide"]:
            q["aide"] = a["taux_aide"]
        if "deploiement" in q:
            q["deploiement"] = duree
        if lid == "fuites_aep" and a.get("eco_annuelle_m3"):
            q["volume_mm3"] = a["eco_annuelle_m3"] / 1e6
        leviers[lid] = q
    hors = [a for a in prog["actions"] if not a["traduite"]]
    cout = sum(a["cout"] or 0 for a in hors)
    nb_nc = sum(1 for a in hors if a["cout"] is None)
    desc = (f"Programme d'actions adopté ({prog['programme']}), lu dans le livrable « {prog['source']} » ({prog['origine']}, statut "
            f"« {prog['statut']} »). {len(prog['actions'])} actions : {len(prog['actions']) - len(hors)} traduites en leviers du moteur "
            f"({', '.join(sorted(leviers)) or 'aucune'}), {len(hors)} prises par leur coût ({f'{cout / 1e6:.1f}'.replace('.', ',')} M€ HT"
            + (f", {nb_nc} non chiffrées" if nb_nc else "") + ") et leur effet annoncé sur le déficit au point nodal.")
    return {"id": ID_SCENARIO, "nom": "PTGE adopté (" + prog["programme"] + ")", "description": desc, "origine": "programme",
            "statut": "propose", "leviers": leviers, "programme": prog,
            "a_valider": "Paramètres des leviers traduits : valeurs par défaut de la bibliothèque, à remplacer par des sources primaires (lot 5)."}


NATURES_INFRASTRUCTURE = ("nouveau stockage", "substitution")


def couts(prog: Optional[Dict[str, Any]], duree_analyse: float = 40, majoration_erc: float = 0.0) -> Optional[Dict[str, Any]]:
    """Coût des actions non traduites en leviers : investissement unique (durée = durée d'analyse, donc pas de
    renouvellement), aides plafonnées à 80 %. Les infrastructures (nouveau stockage, substitution) sont majorées pour la
    séquence éviter-réduire-compenser (guide INRAE p. 69-70)."""
    if not prog:
        return None
    hors = [a for a in prog["actions"] if not a["traduite"] and a["cout"]]
    m = lambda a: 1 + (majoration_erc if a.get("nature") in NATURES_INFRASTRUCTURE else 0.0)  # noqa: E731
    capex = sum(a["cout"] * m(a) for a in hors)
    return {"capex": capex, "aide_capex": sum(a["cout"] * m(a) * a["taux_aide"] for a in hors), "om": 0.0, "aide_om": 0.0,
            "erc": sum(a["cout"] * (m(a) - 1) for a in hors),
            "duree": duree_analyse, "porteur": "Maîtres d'ouvrage du programme"}


# ---------------------------------------------------------------------------------------------
# Déficit au point nodal
# ---------------------------------------------------------------------------------------------
def _bilan(pn, situation, climat, indicateur="déficit quinquennal (m³)"):
    return [b for b in pn.get("bilans", []) if b["indicateur"] == indicateur and b["situation"] == situation and b["climat"] == climat]


def deficit_reference(pn: Dict[str, Any], fh: float, horizons: Dict[str, float]) -> Optional[Dict[str, Any]]:
    """Déficit quinquennal à usages actuels : historique (fh = 0), puis interpolé vers la valeur « sans PTGE, changement
    climatique » du livrable. Au-delà de l'horizon de cette valeur, elle est conservée (le livrable ne projette pas plus loin).
    Historique retenu : la chronique la plus longue (celle du PGE), c'est-à-dire celle qui commence le plus tôt."""
    hist = _bilan(pn, "historique", "observé")
    if not hist:
        return None
    h = min(hist, key=lambda b: b["horizon"])
    cc = _bilan(pn, "sans PTGE", "changement climatique")
    if not cc or fh <= 0:
        return {"valeur": h["valeur_m3"], "note": f"Déficit historique {h['horizon']} ({h['page']})."}
    c = cc[0]
    fh_c = horizons.get(c["horizon"][:4], horizons.get("2030", 0.25))
    k = min(fh / fh_c, 1.0) if fh_c else 1.0
    v = h["valeur_m3"] + (c["valeur_m3"] - h["valeur_m3"]) * k
    note = (f"Interpolé entre le déficit historique {h['horizon']} et le déficit {c['horizon']} sans PTGE avec changement climatique ({c['page']})")
    if fh > fh_c:
        note += f" ; au-delà de {c['horizon']}, valeur {c['horizon']} conservée (aucune projection dans le livrable)"
    return {"valeur": v, "note": note + "."}


def composantes_efficience(ctx, a_act: Dict[str, Any], a_sc: Dict[str, Any]) -> Dict[str, float]:
    """Efficience d'une baisse de prélèvement agricole sur le déficit au point nodal, en trois facteurs. Une valeur saisie
    pour ``efficience_deficit_agricole`` (hypothèse locale) la remplace, pour comparer à une étude."""
    hyp = ctx.get("hyp") or {}
    sbs = {x["id"]: x for x in ctx["data"]["territoire"].get("sous_bassins", [])}
    ha, hr = a_act["hydro"], a_sc["hydro"]
    dp = ha["preleve_milieu_agri"] - hr["preleve_milieu_agri"]
    di = ha["impact_etiage_agri"] - hr["impact_etiage_agri"]
    nette = min(max(di / dp, 0.0), 1.0) if abs(dp) > 1e3 else (ha["impact_etiage_agri"] / ha["preleve_milieu_agri"] if ha["preleve_milieu_agri"] else 1.0)
    amont = lambda k: float(hyp.get(f"part_amont_point_nodal.{k}", sbs.get(k, {}).get("part_amont_point_nodal", 1.0)))  # noqa: E731
    d_sb = {k: max(a_act["sous_bassins"][k]["preleve"] - a_sc["sous_bassins"].get(k, {}).get("preleve", 0.0), 0.0)
            for k in a_act.get("sous_bassins", {})}   # sous-bassins où le prélèvement baisse
    poids = d_sb if sum(d_sb.values()) > 1e3 else {k: v["preleve"] for k, v in a_act.get("sous_bassins", {}).items()}
    tot = sum(poids.values())
    part_amont = sum(amont(k) * v for k, v in poids.items()) / tot if tot else 1.0
    temporelle = float(hyp.get("part_prelevements_jours_deficit", 0.12))
    eff = nette * part_amont * temporelle
    forcee = hyp.get("efficience_deficit_agricole")
    return {"nette": nette, "amont": part_amont, "temporelle": temporelle, "calculee": eff,
            "efficience": float(forcee) if forcee not in (None, "") else eff, "forcee": forcee not in (None, "")}


def deficit(ctx, res: Dict[str, Any], actuel: Dict[str, Any], prog: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    data = ctx["data"]
    pn = data.get("point_nodal")
    if not pn:
        return None
    fh = data["horizons"][str(res["horizon"])]
    sans_cc = ctx["reference"].get("climat") == "sans_cc"
    base = deficit_reference(pn, 0.0 if sans_cc else fh, data["horizons"])   # sans changement climatique : déficit historique
    if base is None:
        return None
    if sans_cc:
        base["note"] = base["note"].rstrip(".") + " ; climat théorique sans changement climatique : déficit historique conservé."
    annee = "seche5" if "seche5" in res["annees"] else "mediane"
    ha, hr = actuel["annees"][annee]["hydro"], res["annees"][annee]["hydro"]
    d_agri = ha["preleve_milieu_agri"] - hr["preleve_milieu_agri"]
    comp = composantes_efficience(ctx, actuel["annees"][annee], res["annees"][annee])
    eff = comp["efficience"]
    effet_agri = eff * d_agri
    actions = []
    if prog:
        for a in prog["actions"]:
            if not a["traduite"] and a.get("effet_deficit_m3"):
                actions.append({"code": a["code"], "intitule": a["intitule"], "effet": a["effet_deficit_m3"], "nature": a["nature"]})
    effet_actions = sum(a["effet"] for a in actions)
    v = base["valeur"] - effet_agri - effet_actions
    return {"point": pn.get("nom", ""), "doe_m3s": pn.get("doe_m3s"), "defaillance": pn.get("defaillance", ""),
            "reference_usages_actuels": base["valeur"], "note_reference": base["note"],
            "baisse_prelevements_agricoles": d_agri, "efficience": eff, "efficience_detail": comp, "effet_agricole": effet_agri,
            "effet_actions": effet_actions, "actions": sorted(actions, key=lambda a: -a["effet"]),
            "deficit": max(v, 0.0), "marge": max(-v, 0.0), "respect": v <= 0,
            "annee": annee}


def programme_du_territoire(data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Programme d'actions adopté du territoire (porté par le scénario « PTGE adopté »)."""
    return next((s["programme"] for s in data.get("scenarios", []) if s.get("origine") == "programme" and s.get("programme")), None)


def sous_programme(data: Dict[str, Any], codes: List[str]) -> Optional[Dict[str, Any]]:
    """Actions du programme choisies dans un scénario construit en atelier (catalogue des actions, y compris hors
    agriculture : eau potable, industrie, gouvernance, observatoires, canaux, milieux). Seules les actions non traduites en
    leviers sont prises ici (coût du livrable, effet annoncé sur le déficit) ; les autres passent par leur levier."""
    prog = programme_du_territoire(data)
    if not prog or not codes:
        return None
    acts = [a for a in prog["actions"] if a["code"] in set(codes) and not a["traduite"]]
    return dict(prog, actions=acts, partiel=True) if acts else None


def charger_fichier(data: Dict[str, Any], dossier_donnees: str) -> None:
    """Jeu de données avec ``programme_fichier`` : ajoute le point nodal et le scénario « PTGE adopté »."""
    nom = data.get("programme_fichier")
    if not nom:
        return
    chemin = os.path.join(dossier_donnees, "programmes", nom)
    if not os.path.exists(chemin):
        return
    appliquer(data, depuis_fichier(chemin))


def appliquer(data: Dict[str, Any], prog: Dict[str, Any]) -> None:
    data["point_nodal"] = prog["point_nodal"]
    sc = scenario(prog, data)
    data["scenarios"] = [s for s in data.get("scenarios", []) if s.get("origine") != "programme"] + [sc]


def synchroniser(etat: Dict[str, Any], data: Dict[str, Any]) -> Dict[str, Any]:
    """Le scénario du programme est une donnée du PTGE : le registre suit toujours sa définition courante."""
    progs = [s for s in data.get("scenarios", []) if s.get("origine") == "programme"]
    autres = [s for s in etat.get("scenarios", []) if s.get("origine") != "programme"]
    etat["scenarios"] = autres + json.loads(json.dumps(progs))
    return etat
