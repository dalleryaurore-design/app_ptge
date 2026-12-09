# -*- coding: utf-8 -*-
"""Export Excel : hypothèses (avec statut), résultats, formules vivantes pour la vérification."""
from __future__ import annotations

import io
from typing import Any, Dict

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from . import service, textes

BLEU = PatternFill("solid", fgColor="000091")
GRIS = PatternFill("solid", fgColor="EEEEEE")
BLANC = Font(color="FFFFFF", bold=True)


def _entete(ws, cols, ligne=1):
    for j, c in enumerate(cols, 1):
        x = ws.cell(row=ligne, column=j, value=c)
        x.fill, x.font = BLEU, BLANC
        x.alignment = Alignment(wrap_text=True, vertical="top")
    ws.freeze_panes = ws.cell(row=ligne + 1, column=1)


def _largeurs(ws, l):
    for j, w in enumerate(l, 1):
        ws.column_dimensions[get_column_letter(j)].width = w


def classeur(data: Dict[str, Any], e: Dict[str, Any], calc: Dict[str, Any]) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "Lisez-moi"
    lignes = [
        "TERRITEAU – export de l'analyse",
        f"Territoire : {data['territoire']['nom']} – {data['territoire']['avertissement']}",
        "Onglets : Hypothèses (valeur, statut, source, confiance) ; Indicateurs (scénarios comparés) ; Types (compte de résultat par type,",
        "scénario et année, avec formules : marge brute, EBE, revenu) ; VAN (flux annuels et fonction VAN du tableur) ; Acteurs ; Leviers ;",
        "Répartition (règles comparées, année sèche 1/5) ; Registre (contestations, propositions, engagements).",
        "Les cellules en formule se recalculent si vous modifiez les valeurs saisies (colonnes grisées).",
        f"Référence : climat {e['reference']['climat']}, marchés {e['reference']['marche']}, intrants {e['reference']['intrants']}, "
        f"adaptation {e['reference']['adaptation']}, structures {e['reference']['structures']}, horizon {e['reference']['horizon']}, "
        f"règle de répartition {e['reference']['regle']}.",
    ]
    for i, t in enumerate(lignes, 1):
        ws.cell(row=i, column=1, value=t).font = Font(bold=(i == 1), size=13 if i == 1 else 11)
    ws.column_dimensions["A"].width = 140

    # Hypothèses
    ws = wb.create_sheet("Hypothèses")
    _entete(ws, ["Clé", "Libellé", "Catégorie", "Valeur utilisée", "Valeur par défaut", "Unité", "Statut", "Source", "Année",
                 "Échelle", "Méthode", "Confiance", "Min", "Max", "État dans le registre"])
    for i, h in enumerate(data["hypotheses"], 2):
        st = e.get("statuts_valeurs", {}).get(h["cle"], h["statut"])
        reg = e["hypotheses_registre"].get(h["cle"], {}).get("etat", "")
        vals = [h["cle"], h["libelle"], h.get("categorie"), e["valeurs"].get(h["cle"], h["valeur"]), h["valeur"], h.get("unite"),
                textes.STATUTS.get(st, {}).get("libelle", st), e.get("sources_valeurs", {}).get(h["cle"]) or h.get("source"), h.get("annee"),
                h.get("echelle"), h.get("methode"), textes.CONFIANCE.get(h.get("confiance"), h.get("confiance")), h.get("min"), h.get("max"),
                textes.ETATS_HYPOTHESE.get(reg, ("",))[0]]
        for j, v in enumerate(vals, 1):
            ws.cell(row=i, column=j, value=v)
    _largeurs(ws, [26, 44, 12, 12, 12, 8, 26, 60, 8, 12, 24, 16, 8, 8, 16])
    r = len(data["hypotheses"]) + 3
    ws.cell(row=r, column=1, value="Courbes rendement-volume (Y0, Ymax en unité/ha ; V95 en mm)").font = Font(bold=True)
    _entete(ws, ["Culture", "Sol", "Y0", "Ymax", "V95", "Prix", "Charges op."], r + 1)
    k = r + 2
    for cid, c in data["cultures"].items():
        for sol, (y0, ym, v) in c["courbes"].items():
            for j, val in enumerate([c["libelle"], sol, y0, ym, v, c["prix"], c["charges_ope"]], 1):
                ws.cell(row=k, column=j, value=val)
            k += 1
    ws.freeze_panes = "A2"

    # Indicateurs
    ws = wb.create_sheet("Indicateurs")
    ids = [s["id"] for s in service.scenarios_ordonnes(e) if s["id"] in calc["res"]]
    noms = {s["id"]: s["nom"] for s in e["scenarios"]}
    _entete(ws, ["Indicateur", "Année", "Situation actuelle"] + [f"{i} {noms.get(i, '')}" for i in ids])
    rows = []
    for aid, alib in service.ANNEES:
        for cle, lib, unite, *_ in service.INDICATEURS:
            if cle in ("cout_public", "deficit"):   # coût public : ligne dédiée ci-dessous ; déficit : ligne dédiée (année 1/5)
                continue
            rows.append([f"{lib} ({unite})", alib, service._val(calc["actuel"], aid)[cle]] + [service._val(calc["res"][i], aid)[cle] for i in ids])
    if calc["res"]["S0"].get("point_nodal"):
        pn = calc["res"]["S0"]["point_nodal"]
        rows.append([f"Déficit d'étiage à {pn['point']}, 1 année sur 5 (Mm³)", "sèche 1/5", None]
                    + [(calc["res"][i]["point_nodal"]["deficit"] / 1e6 if calc["res"][i].get("point_nodal") else None) for i in ids])
    for lib, f in [("VAN économique (M€)", lambda ev: ev["van_eco"] / 1e6), ("VAN y compris effets induits (M€)", lambda ev: ev["van_induit"] / 1e6),
                   ("VAN financière des irrigants (M€)", lambda ev: ev["van_privee"] / 1e6), ("Coût public actualisé (M€)", lambda ev: ev["cout_public"] / 1e6),
                   ("Investissements (M€)", lambda ev: ev["capex"] / 1e6), ("Coût par m³ gagné (€/m³)", lambda ev: ev["cout_m3"]),
                   ("Volume gagné en année médiane (Mm³)", lambda ev: ev["vol_gagne"] / 1e6)]:
        rows.append([lib, f"{int(calc['ctx']['duree_analyse'])} ans", None] + [(f(calc["ev"][i]) if calc["ev"].get(i) else None) for i in ids])
    for i, row in enumerate(rows, 2):
        for j, v in enumerate(row, 1):
            c = ws.cell(row=i, column=j, value=round(v, 4) if isinstance(v, float) else v)
            if j > 2 and isinstance(v, float):
                c.number_format = "#,##0.00"
    _largeurs(ws, [58, 22, 18] + [20] * len(ids))

    # Types avec formules
    ws = wb.create_sheet("Types")
    cols = ["Scénario", "Année", "Type", "Nombre", "Volume attribué (m³)", "Volume prélevé (m³)", "Produit (€)", "Charges op. (€)",
            "Eau (€)", "Marge brute (€)", "Atelier produit (€)", "Atelier charges (€)", "Aides (€)", "Charges structure (€)",
            "Part fixe ASA (€)", "Charges leviers (€)", "EBE (€)", "Annuités totales (€)", "Revenu (€)", "Seuil (€)", "Sous le seuil", "Valeur marginale (€/m³)"]
    _entete(ws, cols)
    i = 2
    for sid in ["actuel"] + ids:
        res = calc["actuel"] if sid == "actuel" else calc["res"][sid]
        for aid, alib in service.ANNEES[1:]:
            for tid, t in res["annees"][aid]["types"].items():
                ann = t["ebe"] - t["revenu"]
                vals = ["Situation actuelle" if sid == "actuel" else sid, alib, t["nom"], t["n"], t["volume_alloue"] or 0, t["volume_preleve"],
                        t["produit_cultures"], t["charges_ope"], t["eau_reel"] + t["eau_transfert"], f"=G{i}-H{i}-I{i}",
                        t["atelier_produit"], t["atelier_charges"], t["aides"], t["charges_structure"], t["part_fixe"], t["leviers_om"],
                        f"=J{i}+K{i}-L{i}+M{i}-N{i}-O{i}-P{i}", ann, f"=Q{i}-R{i}", t["seuil_revenu"], f'=IF(S{i}<T{i},"oui","non")',
                        round(t["valeur_marginale"], 4)]
                for j, v in enumerate(vals, 1):
                    c = ws.cell(row=i, column=j, value=round(v, 2) if isinstance(v, float) else v)
                    if j >= 5 and j != 21:
                        c.number_format = "#,##0"
                for j in (5, 7, 8, 9, 11, 12, 13, 14, 15, 16, 18, 20):
                    ws.cell(row=i, column=j).fill = GRIS
                i += 1
    _largeurs(ws, [18, 20, 36] + [14] * 19)

    # VAN avec formules
    ws = wb.create_sheet("VAN")
    ctx = calc["ctx"]
    ws["A1"], ws["B1"] = "Taux d'actualisation (collectivité)", ctx["taux_actualisation_collectif"]
    ws["A2"], ws["B2"] = "Durée (ans)", int(ctx["duree_analyse"])
    ws["B1"].fill = ws["B2"].fill = GRIS
    ligne = 4
    N = int(ctx["duree_analyse"])
    for sid in ids:
        ev = calc["ev"].get(sid)
        if not ev:
            continue
        ws.cell(row=ligne, column=1, value=f"{sid} – {noms.get(sid, '')}").font = Font(bold=True)
        ch = ev.get("chronique") or {}
        flux = ch.get("eco") or [ev["flux_eco"]] * N
        a0 = ctx.get("annee_zero", 2026)
        ws.cell(row=ligne + 1, column=1, value="Durée de montée en charge (ans)")
        ws.cell(row=ligne + 1, column=2, value=ev["deploiement"]).fill = GRIS
        ws.cell(row=ligne + 2, column=1, value="Rang de l'année (0 = année zéro)")
        ws.cell(row=ligne + 3, column=1, value="Année civile")
        ws.cell(row=ligne + 4, column=1, value="Flux économique de l'année à plein régime (€, chronique interpolée)")
        ws.cell(row=ligne + 5, column=1, value="Investissements (€, renouvellements et majoration ERC compris)")
        ws.cell(row=ligne + 6, column=1, value="Valeur résiduelle (€, cadres courts seulement)")
        ws.cell(row=ligne + 7, column=1, value="Flux net (€)")
        from .scenario import _echeancier
        ech = _echeancier(calc["res"][sid]["couts"]["par_levier"], N)
        for t in range(0, N + 1):
            col = get_column_letter(t + 2)
            ws.cell(row=ligne + 2, column=t + 2, value=t)
            ws.cell(row=ligne + 3, column=t + 2, value=a0 + t)
            ws.cell(row=ligne + 4, column=t + 2, value=round(flux[t - 1], 0) if t > 0 else 0).fill = GRIS
            ws.cell(row=ligne + 5, column=t + 2, value=round(ech[t], 0)).fill = GRIS
            ws.cell(row=ligne + 6, column=t + 2, value=round(ev["valeur_residuelle"], 0) if t == N else 0).fill = GRIS
            ws.cell(row=ligne + 7, column=t + 2,
                    value=f"=MIN(1,{col}{ligne+2}/$B${ligne+1})*{col}{ligne+4}-{col}{ligne+5}+{col}{ligne+6}" if t > 0 else f"=-{col}{ligne+5}")
        last = get_column_letter(N + 2)
        ws.cell(row=ligne + 8, column=1, value="VAN économique (€) – formule du tableur").font = Font(bold=True)
        ws.cell(row=ligne + 8, column=2, value=f"=B{ligne+7}+NPV($B$1,C{ligne+7}:{last}{ligne+7})").number_format = "#,##0"
        ws.cell(row=ligne + 9, column=1, value="VAN calculée par l'application (€), pour contrôle")
        ws.cell(row=ligne + 9, column=2, value=round(ev["van_eco"], 0)).number_format = "#,##0"
        ws.cell(row=ligne + 10, column=1, value="TRI économique – formule du tableur")
        ws.cell(row=ligne + 10, column=2, value=f"=IFERROR(IRR(B{ligne+7}:{last}{ligne+7}),\"non défini\")").number_format = "0.0%"
        ligne += 13
    ws.column_dimensions["A"].width = 52

    # Acteurs
    ws = wb.create_sheet("Acteurs")
    _entete(ws, ["Scénario", "Acteur", "Coûts supportés", "Bénéfices", "Solde annuel (M€)"])
    i = 2
    for sid in ids:
        for l in service.acteurs(calc, sid):
            for j, v in enumerate([sid, l["acteur"], l["couts"], l["benefices"], l["solde"]], 1):
                ws.cell(row=i, column=j, value=round(v, 3) if isinstance(v, float) else v)
            i += 1
    _largeurs(ws, [10, 36, 70, 70, 16])

    # Leviers (coûts par scénario)
    ws = wb.create_sheet("Leviers")
    _entete(ws, ["Scénario", "Levier", "Porteur", "Investissement (€)", "dont aide (€)", "Fonctionnement (€/an)", "dont aide (€/an)", "Durée de vie (ans)"])
    i = 2
    for sid in ids:
        for lid, d in calc["res"][sid]["couts"]["par_levier"].items():
            lib = next((l["libelle"] for l in data["leviers"] if l["id"] == lid), lid)
            for j, v in enumerate([sid, lib, d["porteur"], d["capex"], d["aide_capex"], d["om"], d["aide_om"], d["duree"]], 1):
                ws.cell(row=i, column=j, value=round(v, 0) if isinstance(v, float) else v)
            i += 1
    _largeurs(ws, [10, 50, 26, 18, 16, 18, 16, 12])

    # Répartition
    ws = wb.create_sheet("Répartition")
    rep = service.comparer_regles(data, e, "S0", "seche5", None, [{"base": b} for b in ("historique", "surfaces", "besoins", "uniforme", "sols", "valeur")])
    ws["A1"] = f"Volume total réparti : {rep['volume']/1e6:.2f} Mm³ (année sèche 1/5, référence) ; besoin théorique {rep['besoin_total']/1e6:.2f} Mm³"
    _entete(ws, ["Règle", "Type", "Nombre", "Volume attribué (m³/expl.)", "Couverture du besoin (%)", "Volume prélevé (m³)", "Revenu (€)",
                 "Perte vs sans contrainte (€)", "Perte (% du produit)", "Part de l'effort (%)", "Part du volume (%)"], 2)
    i = 3
    for r in rep["regles"]:
        for t in r["types"]:
            for j, v in enumerate([r["nom"], t["court"], t["n"], t["alloue"], t["couverture"], t["preleve"], t["revenu"], t["perte"],
                                   t["perte_pct"], t["part_effort"], t["part_volume"]], 1):
                ws.cell(row=i, column=j, value=round(v, 1) if isinstance(v, float) else v)
            i += 1
    _largeurs(ws, [44, 24, 10, 16, 14, 16, 14, 16, 14, 14, 14])

    # Registre
    ws = wb.create_sheet("Registre")
    _entete(ws, ["Type", "Objet", "Auteur / porteur", "Contenu", "Statut", "Date"])
    i = 2
    for c in e["contestations"]:
        for j, v in enumerate(["Contestation", c["cle"], c["auteur"], f"{c['argument']} (valeur proposée : {c.get('valeur_proposee')}; source : {c.get('source')})",
                               c["statut"], c["date"]], 1):
            ws.cell(row=i, column=j, value=v)
        i += 1
    for p in e["propositions"]:
        for j, v in enumerate([p["statut"].capitalize(), p["titre"], p["porteur"], f"Échéance {p['echeance']} ; conditions : {p['conditions']}", p["statut"], p["date"]], 1):
            ws.cell(row=i, column=j, value=v)
        i += 1
    _largeurs(ws, [14, 50, 30, 90, 12, 12])

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
