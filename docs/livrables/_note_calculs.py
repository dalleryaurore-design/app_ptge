# -*- coding: utf-8 -*-
"""Calculs et figures de la note méthodologique TERRITEAU (generer_note_methodo.py).

Tous les chiffres sont recalculés par le moteur à chaque génération : territoire Garonne Amont, registre initial
(aucune valeur locale saisie), référence par défaut (climat de fin de siècle RCP4.5, horizon 2050, règle uniforme).
"""
import json
import os
import sys

ICI = os.path.dirname(os.path.abspath(__file__))
RACINE = os.path.dirname(os.path.dirname(ICI))
sys.path.insert(0, RACINE)
from moteur import etat as E, financier, methodologie as M, scenario as S, service  # noqa: E402
from moteur.amc import CRITERES  # noqa: E402

FIG = os.path.join(ICI, "figures")
DON = os.path.join(RACINE, "donnees")
BLEU, ROUGE, VERT, GRIS = "#000091", "#C9191E", "#18753C", "#666666"


def lire(*p):
    try:
        with open(os.path.join(DON, *p), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def calculer(monte_carlo_n=60):
    D = S.charger_donnees("garonne_amont")
    ET = E.initial(D)
    C = service.calculer(D, ET)
    sc = {s["id"]: s for s in ET["scenarios"]}
    ctx = service.ctx_de(D, ET)
    R = {"D": D, "ET": ET, "C": C, "sc": sc, "ctx": ctx}
    # compte de l'irrigation (méthode v3) par type, situation actuelle et 2050 sans projet, année médiane
    fiches = {t["id"]: t for t in D["types"]}
    R["comptes"] = {}
    for k, t in C["actuel"]["annees"]["mediane"]["types"].items():
        try:
            c = financier.compte_type(t, fiches[k])
        except Exception:  # noqa: BLE001
            c = None
        if c:
            R["comptes"][k] = c
    R["sensibilite"] = {sid: S.sensibilite(D, ET.get("valeurs"), ET.get("reference"), sc[sid]) for sid in ("S2", "S4")}
    R["croisement"] = service.croisement_climat(D, ET)
    R["leviers"] = {sid: S.cout_efficacite_leviers(ctx, sc[sid], C["res"]["S0"], sc["S0"]) for sid in ("S1", "S2", "S3", "S4")}
    R["prix"] = service.sensibilite_prix(D, ET, "S2")
    R["regles"] = service.comparer_regles(D, ET, "S0", "seche5")
    R["risques"] = {sid: service.risques(D, ET, sid, monte_carlo=bool(monte_carlo_n), n=monte_carlo_n or 0)
                    for sid in ("S2", "S4")}
    R["grille"] = M.bilan_grille(ET.get("grille_methode") or {})
    R["programme"] = lire("programmes", "PTGE05009_ptga_2020.json")
    R["typo"] = lire("typologie", "garonne_amont_typologie.json")
    R["meta_abaque"] = lire("abaques", "garonne_amont", "cropwat_garonne_amont.meta.json")
    R["criteres"] = CRITERES
    return R


# ---------------------------------------------------------------------------------------------------------------------
# Figures
# ---------------------------------------------------------------------------------------------------------------------
def _plt():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.family": "Calibri", "font.size": 10, "axes.spines.top": False,
                         "axes.spines.right": False})
    return plt


def fig_chaine():
    plt = _plt()
    from matplotlib.patches import FancyBboxPatch
    etapes = [("Données publiques", "RPG, RA 2020, RICA,\nBNPE, AUP, Gest'eau", "#EEF2FF"),
              ("Courbes Y(V)", "abaque culture × PRA\n× sol × année × climat\n(CropWat → OPTIRRIG)", "#DDE5FF"),
              ("Exploitations types", "assolement, eau par\ntranches de 10 mm,\ncompte annexe 5", "#FFF4E5"),
              ("Territoire", "répartition de l'eau,\nfilières, emplois,\nhydrologie, point nodal", "#E6F4EA"),
              ("Évaluation", "VAN éco. (40 ans, 2,5 %)\nFNTA irrigants (20 ans, 6 %)\nAMC, risque", "#F2F2F2")]
    fig, ax = plt.subplots(figsize=(10, 2.6))
    ax.set_xlim(0, 10); ax.set_ylim(0, 2.6); ax.axis("off")
    for i, (t, s, c) in enumerate(etapes):
        x = 0.1 + i * 2
        ax.add_patch(FancyBboxPatch((x, 0.35), 1.7, 1.9, boxstyle="round,pad=0.03", fc=c, ec=BLEU, lw=1.2))
        ax.text(x + 0.85, 1.95, t, ha="center", va="center", fontweight="bold", color=BLEU, fontsize=10)
        ax.text(x + 0.85, 1.1, s, ha="center", va="center", fontsize=8.5)
        if i < 4:
            ax.annotate("", xy=(x + 1.98, 1.3), xytext=(x + 1.78, 1.3), arrowprops=dict(arrowstyle="-|>", color=BLEU))
    ax.text(5, 0.08, "Chaque scénario est comparé au scénario sans projet (S0), année par année, de 2026 à 2066.",
            ha="center", fontsize=8.5, style="italic", color=GRIS)
    p = os.path.join(FIG, "note_chaine.png"); fig.savefig(p, dpi=200, bbox_inches="tight"); plt.close(fig)
    return p


def fig_scenarios(R):
    plt = _plt()
    ev = R["C"]["ev"]
    ids = [s for s in ("S1", "S2", "S3", "S4") if s in ev]
    import numpy as np
    x = np.arange(len(ids)); w = 0.27
    fig, ax = plt.subplots(figsize=(8, 3.4))
    for j, (k, lib, col) in enumerate((("van_eco", "VAN économique (40 ans, 2,5 %)", BLEU),
                                       ("van_privee", "VAN des irrigants (20 ans, 6 %)", VERT),
                                       ("cout_public", "Coût public actualisé", "#B34000"))):
        v = [ev[s][k] / 1e6 for s in ids]
        b = ax.bar(x + (j - 1) * w, v, w, label=lib, color=col)
        for r, val in zip(b, v):
            ax.text(r.get_x() + r.get_width() / 2, val + (1 if val >= 0 else -1), f"{val:.1f}".replace(".", ","),
                    ha="center", va="bottom" if val >= 0 else "top", fontsize=8)
    ax.axhline(0, color="black", lw=0.8)
    ax.set_xticks(x); ax.set_xticklabels([f"{s}\n{R['sc'][s]['nom'][:28]}" for s in ids], fontsize=8.5)
    ax.set_ylabel("M€"); ax.legend(fontsize=8, frameon=False, loc="upper right")
    p = os.path.join(FIG, "note_scenarios.png"); fig.savefig(p, dpi=200, bbox_inches="tight"); plt.close(fig)
    return p


def fig_tornade(R, sid="S2"):
    plt = _plt()
    t = [x for x in R["sensibilite"][sid] if x["ecart"] > 1][::-1]
    c = t[0]["centre"] / 1e6 if t else 0
    fig, ax = plt.subplots(figsize=(7.5, 0.45 * len(t) + 1))
    for i, x in enumerate(t):
        lo, hi = x["bas"] / 1e6, x["haut"] / 1e6
        ax.barh(i, lo - c, left=c, color="#F4A3A6" if lo < c else "#A8D5B5")
        ax.barh(i, hi - c, left=c, color="#A8D5B5" if hi > c else "#F4A3A6")
    ax.axvline(c, color="black", lw=0.8)
    ax.set_yticks(range(len(t))); ax.set_yticklabels([x["parametre"] for x in t], fontsize=8.5)
    ax.set_xlabel(f"VAN économique de {sid} (M€) ; trait = valeur centrale {c:.1f} M€".replace(".", ","))
    p = os.path.join(FIG, f"note_tornade_{sid}.png"); fig.savefig(p, dpi=200, bbox_inches="tight"); plt.close(fig)
    return p


def fig_monte_carlo(R):
    plt = _plt()
    fig, axs = plt.subplots(1, 2, figsize=(9, 3))
    for ax, sid in zip(axs, ("S2", "S4")):
        mc = (R["risques"][sid] or {}).get("monte_carlo")
        if not mc:
            ax.axis("off"); continue
        ax.hist([v / 1e6 for v in mc["van_eco"]["valeurs"]], bins=14, color=BLEU, alpha=0.8, label="VAN économique")
        ax.hist([v / 1e6 for v in mc["van_privee"]["valeurs"]], bins=14, color=VERT, alpha=0.6, label="VAN des irrigants")
        ax.axvline(0, color="black", lw=0.8)
        ax.set_title(f"{sid} – {mc['n']} tirages", fontsize=10); ax.set_xlabel("M€")
        ax.legend(fontsize=7.5, frameon=False)
    p = os.path.join(FIG, "note_monte_carlo.png"); fig.savefig(p, dpi=200, bbox_inches="tight"); plt.close(fig)
    return p


def fig_revenus_types(R):
    plt = _plt()
    import numpy as np
    a = R["C"]["actuel"]["annees"]["mediane"]["types"]
    s0 = R["C"]["res"]["S0"]["annees"]["mediane"]["types"]
    s2 = R["C"]["res"]["S2"]["annees"]["mediane"]["types"]
    ids = list(a)
    x = np.arange(len(ids)); w = 0.27
    fig, ax = plt.subplots(figsize=(8, 3.2))
    for j, (src, lib, col) in enumerate(((a, "Aujourd'hui", "#7F7FC8"), (s0, "2050 sans projet (S0)", ROUGE),
                                         (s2, "2050 avec S2", VERT))):
        ax.bar(x + (j - 1) * w, [src[k]["revenu"] / 1e3 for k in ids], w, label=lib, color=col)
    ax.axhline(0, color="black", lw=0.8)
    ax.set_xticks(x); ax.set_xticklabels([f"{k}\n{a[k]['court']}" for k in ids], fontsize=8)
    ax.set_ylabel("k€ par exploitation"); ax.legend(fontsize=8, frameon=False)
    p = os.path.join(FIG, "note_revenus_types.png"); fig.savefig(p, dpi=200, bbox_inches="tight"); plt.close(fig)
    return p


def fig_point_nodal(R):
    plt = _plt()
    import numpy as np
    lignes = R["croisement"]["lignes"]
    ids = [l["id"] for l in lignes]
    cl = [c for c, _ in R["croisement"]["climats"]]
    x = np.arange(len(ids)); w = 0.38
    fig, ax = plt.subplots(figsize=(7.5, 3))
    for j, (c, col, lib) in enumerate(((cl[0], BLEU, "avec changement climatique"), (cl[1], "#9AA5E6", "sans changement climatique"))):
        v = [l["climats"][c]["deficit"] / 1e6 for l in lignes]
        b = ax.bar(x + (j - 0.5) * w, v, w, color=col, label=lib)
        for r, val in zip(b, v):
            ax.text(r.get_x() + r.get_width() / 2, val + 0.4, f"{val:.1f}".replace(".", ","), ha="center", fontsize=7.5)
    ax.set_xticks(x); ax.set_xticklabels(ids)
    ax.set_ylabel("Mm³"); ax.set_title("Déficit quinquennal à Marquefave (DOE 25 m³/s)", fontsize=10)
    ax.legend(fontsize=8, frameon=False)
    p = os.path.join(FIG, "note_point_nodal.png"); fig.savefig(p, dpi=200, bbox_inches="tight"); plt.close(fig)
    return p


def figures(R):
    os.makedirs(FIG, exist_ok=True)
    return {"chaine": fig_chaine(), "scenarios": fig_scenarios(R), "tornade": fig_tornade(R, "S2"),
            "mc": fig_monte_carlo(R), "revenus": fig_revenus_types(R), "nodal": fig_point_nodal(R)}
