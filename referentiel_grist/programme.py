# -*- coding: utf-8 -*-
"""
Import d'un programme d'actions et des bilans hydrologiques lus dans un livrable de PTGE
=====================================================================================
Circuit décidé le 7 décembre 2026 : livrable d'étude → fichier de lecture (donnees/programmes/<PTGE>_*.json, avec page
et écarts relevés) → Grist (statut « à vérifier ») → TERRITEAU. Rien n'est validé par l'import : une personne habilitée
contrôle chaque ligne dans Grist.

    python -m referentiel_grist.programme --fichier donnees/programmes/PTGE05009_ptga_2020.json --plan   # contrôle, sans écrire
    python -m referentiel_grist.programme --fichier donnees/programmes/PTGE05009_ptga_2020.json          # import (clé dans l'environnement)

Idempotent : les actions et les bilans sont fusionnés sur leur clé (PTGE, programme, code ; PTGE, station, indicateur,
situation, climat, horizon). Une ligne déjà « validée » n'est pas modifiée : elle est signalée. Les financements d'une
action ne sont ajoutés que si l'action n'en a pas encore.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
from typing import Dict, List, Tuple

from .schema import FINANCEURS, NATURES_ACTION, TABLES

MM3 = 1e6
AUTEUR = "programme.py (lecture de livrable)"


def charger(fichier: str) -> dict:
    with open(fichier, encoding="utf-8") as f:
        return json.load(f)


def controler(p: dict) -> List[str]:
    """Erreurs bloquantes du fichier de lecture (choix hors liste, totaux incohérents…)."""
    err = []
    usages = TABLES["Programme_actions"].cols
    choix_usage = next(c.choices for c in usages if c.id == "Usage")
    choix_av = next(c.choices for c in usages if c.id == "Avancement")
    codes = set()
    for a in p.get("actions", []):
        c = a.get("Code")
        if not c or c in codes:
            err.append(f"action sans code ou en double : {c}")
        codes.add(c)
        if a.get("Nature") not in NATURES_ACTION:
            err.append(f"{c} : nature inconnue « {a.get('Nature')} »")
        if a.get("Usage") and a["Usage"] not in choix_usage:
            err.append(f"{c} : usage inconnu « {a['Usage']} »")
        if a.get("Avancement") and a["Avancement"] not in choix_av:
            err.append(f"{c} : avancement inconnu « {a['Avancement']} »")
        if (a.get("Cout_bas") or 0) > (a.get("Cout_haut") or a.get("Cout_bas") or 0):
            err.append(f"{c} : coût bas supérieur au coût haut")
        for f in a.get("financements", []):
            if f[0] not in FINANCEURS:
                err.append(f"{c} : financeur inconnu « {f[0]} »")
            if not 0 <= f[1] <= 1:
                err.append(f"{c} : taux hors de 0-1 ({f[1]})")
    choix = {k: next(c.choices for c in TABLES["Bilans_hydrologiques"].cols if c.id == k) for k in ("Indicateur", "Situation", "Climat")}
    for b in p.get("bilans", []):
        for k, liste in choix.items():
            if b.get(k) not in liste:
                err.append(f"bilan {b.get('Horizon')} : {k} inconnu « {b.get(k)} »")
    return err


def synthese(p: dict) -> Dict[str, float]:
    """Totaux à comparer avec ceux du livrable (contrôle de lecture)."""
    a = p.get("actions", [])
    s = lambda k: round(sum(x.get(k) or 0 for x in a), 2)   # noqa: E731
    return {"actions": len(a), "cout_bas_M€": round(sum(x.get("Cout_bas") or 0 for x in a) / 1e6, 2),
            "cout_haut_M€": round(sum(x.get("Cout_haut") or x.get("Cout_bas") or 0 for x in a) / 1e6, 2),
            "economie_annuelle_Mm3": s("eco_annuelle_mm3"), "economie_etiage_Mm3": s("eco_etiage_mm3"),
            "mobilisation_stocks_Mm3": s("stock_mm3"), "reduction_deficit_Mm3": s("deficit_mm3"),
            "actions_avec_taux_cumules_sup_80pct": sum(1 for x in a if sum(f[1] for f in x.get("financements", [])) > 0.8 + 1e-9)}


def _m3(v):
    return None if v is None else round(v * MM3)


def lignes_actions(p: dict, ptge_id: int, livrable_id, station_id, leviers: Dict[str, int]) -> List[dict]:
    out = []
    for a in p["actions"]:
        x = {"PTGE": ptge_id, "Programme": p["programme"], "Code": a["Code"], "Intitule": a.get("Intitule"), "Axe": a.get("Axe"),
             "Sous_axe": a.get("Sous_axe"), "Nature": a.get("Nature"), "Usage": a.get("Usage"), "Maitre_ouvrage": a.get("Maitre_ouvrage"),
             "Annee_debut": a.get("Annee_debut", p.get("annee_debut")), "Annee_fin": a.get("Annee_fin", p.get("annee_fin")),
             "Cout_bas": a.get("Cout_bas"), "Cout_haut": a.get("Cout_haut"),
             "Economie_annuelle_m3": _m3(a.get("eco_annuelle_mm3")), "Economie_etiage_m3": _m3(a.get("eco_etiage_mm3")),
             "Mobilisation_stock_m3": _m3(a.get("stock_mm3")), "Reduction_deficit_m3": _m3(a.get("deficit_mm3")),
             "Point_nodal": station_id if a.get("deficit_mm3") is not None else None,
             "Avancement": a.get("Avancement", "prévu"), "Livrable": livrable_id,
             "Page": p["lecture"]["couts_financements_maitres_ouvrage"] + (" ; effets : " + p["lecture"]["effets_hydrologiques"]
                                                                          if any(a.get(k) is not None for k in ("eco_annuelle_mm3", "stock_mm3", "deficit_mm3")) else ""),
             "Levier": leviers.get(a.get("Levier") or "") or None,
             "Statut_donnee": "estimation", "Statut_validation": "à vérifier", "Source_detail": p["livrable"]["titre"],
             "Annee_reference": p.get("annee_debut"), "Auteur": AUTEUR, "Version": 1, "Commentaire": a.get("Commentaire")}
        out.append({k: v for k, v in x.items() if v is not None})
    return out


def lignes_financements(p: dict, ptge_id: int, actions_ids: Dict[str, int]) -> List[dict]:
    out = []
    for a in p["actions"]:
        for f in a.get("financements", []):
            x = {"PTGE": ptge_id, "Action": actions_ids[a["Code"]], "Financeur": f[0], "Taux": f[1],
                 "Nom_financeur": f[2] if len(f) > 2 else None, "Nature_taux": "taux maximum potentiel",
                 "Dispositif": p.get("dispositifs", "AEAG 11e programme ; Région Occitanie ; guide des subventions du CD31"),
                 "Statut_donnee": "estimation", "Statut_validation": "à vérifier", "Source_detail": p["livrable"]["titre"] + ", "
                 + p["lecture"]["couts_financements_maitres_ouvrage"], "Auteur": AUTEUR, "Version": 1}
            out.append({k: v for k, v in x.items() if v is not None})
    return out


def lignes_bilans(p: dict, ptge_id: int, station_id: int, livrable_id) -> List[dict]:
    out = []
    for b in p.get("bilans", []):
        x = {"PTGE": ptge_id, "Station": station_id, "Indicateur": b["Indicateur"], "Situation": b["Situation"], "Climat": b["Climat"],
             "Horizon": b["Horizon"], "Valeur": _m3(b["mm3"]), "Unite": "m³", "Methode": b.get("Methode"), "Livrable": livrable_id,
             "Page": b.get("page"), "Statut_donnee": "estimation", "Statut_validation": "à vérifier",
             "Source_detail": p["livrable"]["titre"], "Auteur": AUTEUR, "Version": 1}
        out.append({k: v for k, v in x.items() if v is not None})
    return out


def _epoch(iso: str):
    try:
        return int(dt.datetime.fromisoformat(iso).replace(tzinfo=dt.timezone.utc).timestamp())
    except Exception:  # noqa: BLE001
        return None


def _fusion_prudente(g, table: str, cle: List[str], lignes: List[dict]) -> Tuple[int, List[str]]:
    """Fusionne sans toucher aux lignes validées (renvoie le nombre écrit et la liste des lignes laissées telles quelles)."""
    existantes = g.lire(table, {"PTGE": [lignes[0]["PTGE"]]}) if lignes else []
    figees = {tuple(r.get(k) for k in cle) for r in existantes if r.get("Statut_validation") == "validé"}
    a_ecrire = [x for x in lignes if tuple(x.get(k) for k in cle) not in figees]
    if a_ecrire:
        g.fusionner(table, cle, a_ecrire)
    return len(a_ecrire), [" / ".join(str(x.get(k)) for k in cle[1:]) for x in lignes if tuple(x.get(k) for k in cle) in figees]


def importer(g, p: dict) -> List[str]:
    msgs = []
    ptge = g.lire("PTGE", {"Code": [p["ptge"]]})
    if not ptge:
        raise ValueError(f"PTGE {p['ptge']} absent du référentiel")
    pid = ptge[0]["id"]
    # livrable : retrouvé par son titre, sinon créé (statut « déposé »)
    liv = next((r for r in g.lire("Livrables", {"PTGE": [pid]}) if (r.get("Titre") or "").strip().lower() == p["livrable"]["titre"].lower()), None)
    if liv:
        lid = liv["id"]
    else:
        lid = g.ajouter("Livrables", [{k: v for k, v in {
            "PTGE": pid, "Titre": p["livrable"]["titre"], "Type": p["livrable"].get("type", "autre"), "Etape": "3",
            "Auteur_ou_bureau_etudes": p["livrable"].get("auteur"), "Date": _epoch(p["livrable"].get("date", "")),
            "URL": p["livrable"].get("url"), "Statut": "déposé", "Source_detail": "Ajouté par l'import du programme d'actions"}.items() if v is not None}])[0]
        msgs.append("livrable ajouté")
    # point nodal
    pn = dict(p["point_nodal"])
    pn.pop("page", None)
    pn.update({"PTGE": pid, "Est_reference_PTGE": True, "Statut_validation": "à vérifier",
               "Source_detail": p["livrable"]["titre"] + ", " + p["point_nodal"].get("page", "")})
    _fusion_prudente(g, "Points_nodaux", ["PTGE", "Code_station"], [pn])
    sid = next(r["id"] for r in g.lire("Points_nodaux", {"PTGE": [pid]}) if r.get("Code_station") == pn["Code_station"])
    # actions
    leviers = {r.get("Code"): r["id"] for r in g.lire("Leviers")}
    manquants = sorted({a["Levier"] for a in p["actions"] if a.get("Levier") and a["Levier"] not in leviers})
    if manquants:
        msgs.append("leviers absents du catalogue (lancer construire --catalogues) : " + ", ".join(manquants))
    la = lignes_actions(p, pid, lid, sid, leviers)
    n, figees = _fusion_prudente(g, "Programme_actions", ["PTGE", "Programme", "Code"], la)
    msgs.append(f"{n} actions écrites" + (f", {len(figees)} validées laissées telles quelles" if figees else ""))
    ids = {r["Code"]: r["id"] for r in g.lire("Programme_actions", {"PTGE": [pid]}) if r.get("Programme") == p["programme"]}
    deja = {r.get("Action") for r in g.lire("Financements", {"PTGE": [pid]})}
    lf = [x for x in lignes_financements(p, pid, ids) if x["Action"] not in deja]
    if lf:
        g.ajouter("Financements", lf)
    msgs.append(f"{len(lf)} lignes de financement ajoutées")
    lb = lignes_bilans(p, pid, sid, lid)
    n, figees = _fusion_prudente(g, "Bilans_hydrologiques", ["PTGE", "Station", "Indicateur", "Situation", "Climat", "Horizon"], lb)
    msgs.append(f"{n} bilans hydrologiques écrits" + (f", {len(figees)} validés laissés tels quels" if figees else ""))
    g.ajouter("Journal", [{"PTGE": pid, "Action": "Import du programme d'actions", "Table_concernee": "Programme_actions",
                           "Identifiant_enregistrement": p["programme"], "Source": p["livrable"]["titre"], "Origine": "import",
                           "Statut_apres": "à vérifier", "Auteur": AUTEUR, "Date": dt.datetime.now(dt.timezone.utc).timestamp()}])
    return msgs


def main(argv=None, client=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--fichier", required=True)
    ap.add_argument("--plan", action="store_true", help="contrôle et totaux, sans rien écrire")
    a = ap.parse_args(argv)
    p = charger(a.fichier)
    err = controler(p)
    for k, v in synthese(p).items():
        print(f"  {k} : {v}")
    if err:
        print("Erreurs :\n  " + "\n  ".join(err))
        raise SystemExit(1)
    if a.plan:
        print("Fichier valide : rien n'a été écrit (option --plan).")
        return
    from .client import Grist
    g = client or Grist()
    for m in importer(g, p):
        print(" ", m)
    print("Import terminé : les lignes sont « à vérifier » dans Grist (pages Programme d'actions et Bilans hydrologiques).")


if __name__ == "__main__":
    main()
