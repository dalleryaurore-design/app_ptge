# -*- coding: utf-8 -*-
"""Cours « Comprendre l'analyse économique de TERRITEAU » : explication pas à pas de la méthode, des hypothèses et des
formules, pour l'animation du PTGE (lecteur non spécialiste), avec les réponses aux questions qu'un économiste de
l'irrigation peut poser.

Tous les chiffres sont recalculés par le moteur (même référence que la note méthodologique : _note_calculs.calculer).
Usage : python docs/livrables/generer_cours_methode.py   puis   powershell -File docs/livrables/convertir_pdf.ps1 <docx>
Variable COURS_MC=0 pour sauter le Monte-Carlo (plus rapide).
"""
import math
import os
import sys

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ICI)
import _note_calculs as N  # noqa: E402
from _outils_docx import (BLEU, GRIS, encadre, formule, h, image, numeros, nouveau, page_titre, para, puces,  # noqa: E402
                          saut, sommaire, tableau, _ombre, _riche)
from docx.enum.table import WD_TABLE_ALIGNMENT  # noqa: E402
from docx.enum.text import WD_ALIGN_PARAGRAPH  # noqa: E402
from docx.oxml import OxmlElement  # noqa: E402
from docx.oxml.ns import qn  # noqa: E402
from docx.shared import Pt, RGBColor  # noqa: E402

from moteur import exploitation, scenario as S  # noqa: E402

SORTIE = os.path.join(ICI, "TERRITEAU_cours_methode.docx")
TITRE = "TERRITEAU – Comprendre l'analyse économique (cours)"


# ---------------------------------------------------------------------------------------------------------------------
# Mise en forme
# ---------------------------------------------------------------------------------------------------------------------
def n(v, d=0):
    if v is None:
        return "–"
    s = f"{v:,.{d}f}".replace(",", " ").replace(".", ",")
    return s.replace("-", "−")


def m(v, d=1):
    """Montant en M€."""
    return n(v / 1e6, d) if v is not None else "–"


def pc(v, d=0):
    return n(v * 100, d) + " %" if v is not None else "–"


def _boite(d, titre, lignes, fond, bord, formules=False):
    t = d.add_table(rows=1, cols=1)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    c = t.rows[0].cells[0]
    cs = OxmlElement("w:cantSplit"); cs.set(qn("w:val"), "true"); t.rows[0]._tr.get_or_add_trPr().append(cs)
    _ombre(c, fond)
    tcPr = c._tc.get_or_add_tcPr(); b = OxmlElement("w:tcBorders")
    for cote in ("top", "left", "bottom", "right"):
        e = OxmlElement(f"w:{cote}")
        e.set(qn("w:val"), "single"); e.set(qn("w:sz"), "18" if cote == "left" else "4"); e.set(qn("w:color"), bord)
        b.append(e)
    tcPr.append(b)
    p = c.paragraphs[0]; r = p.add_run(titre); r.bold = True; r.font.color.rgb = RGBColor.from_string(bord)
    for it in lignes:
        q = c.add_paragraph()
        if formules and it.startswith("="):
            q.alignment = WD_ALIGN_PARAGRAPH.CENTER
            r = q.add_run(it[1:]); r.font.name = "Cambria Math"; r.italic = True; r.font.size = Pt(11.5)
        else:
            _riche(q, it)
            for r in q.runs:
                r.font.size = Pt(10.5)
        q.paragraph_format.space_after = Pt(2)
    d.add_paragraph().paragraph_format.space_after = Pt(2)


def bref(d, lignes):
    _boite(d, "En bref", lignes if isinstance(lignes, list) else [lignes], "EEF2FF", "000091")


def fbox(d, titre, lignes):
    """Encadré de formules : une ligne qui commence par « = » est une formule centrée."""
    _boite(d, "Formule – " + titre, lignes, "F4F4F4", "444444", formules=True)


def exemple(d, titre, lignes):
    _boite(d, "Exemple chiffré – " + titre, lignes, "E6F4EA", "18753C")


def expert(d, paires):
    """Questions qu'un économiste peut poser, avec la réponse à donner."""
    lignes = []
    for q, r in paires:
        lignes.append(f"**« {q} »**")
        lignes.append(r)
    _boite(d, "Si un chercheur vous demande…", lignes, "FFF4E5", "B34000")


def attention(d, texte):
    _boite(d, "Attention", [texte], "FDECEC", "C9191E")


# ---------------------------------------------------------------------------------------------------------------------
# Figures propres au cours
# ---------------------------------------------------------------------------------------------------------------------
def figures_cours(R, X):
    plt = N._plt()
    out = {}
    # 1. courbe de réponse du maïs de T1
    fig, ax = plt.subplots(figsize=(7.2, 3.4))
    st = X["strategies"]
    noms = {"pluvial": "pluviale", "resilience": "résilience", "optimisee": "optimisée", "confort": "confort"}
    for k, (v, y) in st.items():
        ax.scatter([v], [y], s=40, color=N.ROUGE if k == "resilience" else N.BLEU, zorder=3)
        ax.annotate(noms.get(k, k), (v, y), textcoords="offset points", xytext=(5, -12 if k != "pluvial" else 6), fontsize=8)
    pts = X["points"]
    xs = [p[0] for p in pts] + [320]; ys = [p[1] for p in pts] + [pts[-1][1]]
    ax.plot(xs, ys, color=N.BLEU, lw=2, label="courbe retenue aujourd'hui (enveloppe concave)")
    p2 = X["points_2050_sec10"]
    xs2 = [p[0] for p in p2] + [320]; ys2 = [p[1] for p in p2] + [p2[-1][1]]
    ax.plot(xs2, ys2, color=N.ROUGE, lw=1.5, ls="--", label="2050, année sèche 1/10 (climat et restriction C3)")
    ax.axvline(X["v95"], color=N.GRIS, lw=0.8, ls=":")
    ax.text(X["v95"] + 3, ys[0] + 0.3, "V95", color=N.GRIS, fontsize=8)
    ax.set_xlabel("Eau apportée à la parcelle (mm ; 1 mm = 10 m³/ha)"); ax.set_ylabel("Rendement (t/ha)")
    ax.set_xlim(0, 320); ax.legend(fontsize=8, frameon=False, loc="lower right")
    p = os.path.join(N.FIG, "cours_courbe_T1.png"); fig.savefig(p, dpi=200, bbox_inches="tight"); plt.close(fig)
    out["courbe"] = p
    # 2. besoin et volume attribué par type (2050 sans projet, année médiane)
    import numpy as np
    ty = [t for t in X["s0_types"].values() if t["besoin_v95"] > 0]
    x = np.arange(len(ty)); w = 0.38
    fig, ax = plt.subplots(figsize=(7.2, 3))
    ax.bar(x - w / 2, [t["besoin_v95"] / 1e3 for t in ty], w, color="#9AA5E6", label="besoin au V95 (m³ prélevés)")
    ax.bar(x + w / 2, [t["volume_alloue"] / 1e3 for t in ty], w, color=N.BLEU, label="volume attribué (règle uniforme)")
    ax.set_xticks(x); ax.set_xticklabels([f"{k}\n{t['court']}" for k, t in zip([k for k, t in X['s0_types'].items() if t['besoin_v95'] > 0], ty)], fontsize=8)
    ax.set_ylabel("milliers de m³ par exploitation"); ax.legend(fontsize=8, frameon=False)
    p = os.path.join(N.FIG, "cours_repartition.png"); fig.savefig(p, dpi=200, bbox_inches="tight"); plt.close(fig)
    out["repartition"] = p
    # 3. actualisation
    fig, ax = plt.subplots(figsize=(7, 2.8))
    ts = list(range(0, 41))
    ax.plot(ts, [1 / 1.025 ** t for t in ts], color=N.BLEU, lw=2, label="2,5 % (collectivité)")
    ax.plot(ts[:21], [1 / 1.06 ** t for t in ts[:21]], color=N.VERT, lw=2, label="6 % (irrigants, sur 20 ans)")
    for t, r, c in ((20, 0.025, N.BLEU), (40, 0.025, N.BLEU), (20, 0.06, N.VERT)):
        v = 1 / (1 + r) ** t
        ax.scatter([t], [v], color=c, s=18); ax.annotate(f"{v:.2f} €".replace(".", ","), (t, v), xytext=(4, 4), textcoords="offset points", fontsize=8)
    ax.set_xlabel("années après l'année zéro"); ax.set_ylabel("valeur aujourd'hui de 1 €")
    ax.set_ylim(0, 1.05); ax.legend(fontsize=8, frameon=False)
    p = os.path.join(N.FIG, "cours_actualisation.png"); fig.savefig(p, dpi=200, bbox_inches="tight"); plt.close(fig)
    out["actualisation"] = p
    # 4. chronique des flux de S2
    ev = R["C"]["ev"]["S2"]
    f = ev["flux_net_eco"]; r = 0.025
    cum, c = [], 0.0
    for t, v in enumerate(f):
        c += v / (1 + r) ** t; cum.append(c / 1e6)
    a0 = R["ctx"]["annee_zero"]
    fig, ax = plt.subplots(figsize=(7.4, 3))
    ax.bar([a0 + t for t in range(len(f))], [v / 1e6 for v in f], color="#9AA5E6", label="flux net de l'année (M€ courants)")
    ax2 = ax.twinx(); ax2.plot([a0 + t for t in range(len(f))], cum, color=N.BLEU, lw=2, label="cumul actualisé = VAN partielle")
    ax2.spines["right"].set_visible(True)
    ax.set_ylabel("M€ par an"); ax2.set_ylabel("M€ cumulés actualisés")
    h1, l1 = ax.get_legend_handles_labels(); h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, fontsize=8, frameon=False, loc="upper left")
    p = os.path.join(N.FIG, "cours_chronique_S2.png"); fig.savefig(p, dpi=200, bbox_inches="tight"); plt.close(fig)
    out["chronique"] = p
    return out


# ---------------------------------------------------------------------------------------------------------------------
# Valeurs de l'exemple T1
# ---------------------------------------------------------------------------------------------------------------------
def exemple_T1(R):
    D, ET, C = R["D"], R["ET"], R["C"]
    ctx = S.contexte(D, ET.get("valeurs"), dict(ET.get("reference") or {}))
    an = {a["id"]: a for a in ctx["annees"]}
    off = S.offre_eau(ctx, {}, an["mediane"], "2025")
    fiche = next(t for t in D["types"] if t["id"] == "T1")
    tp = S.preparer_type(ctx, fiche, {}, an["mediane"], "2025", off)
    mais = next(c for c in tp["irrigue"] if c["culture"] == "mais_grain")
    cb = mais["courbe"]
    tp10 = S.preparer_type(ctx, fiche, {}, an["seche10"], "2050", off)
    cb10 = next(c for c in tp10["irrigue"] if c["culture"] == "mais_grain")["courbe"]
    tr = exploitation.tranches(tp["irrigue"])
    sim = C["actuel"]["annees"]["mediane"]["types"]["T1"]
    lm = next(l for l in sim["lignes"] if l["culture"] == "mais_grain")
    s0 = C["res"]["S0"]["annees"]["mediane"]["types"]
    return {"fiche": fiche, "mais": mais, "points": cb.points, "strategies": cb.strategies, "y0": cb.y0, "ymax": cb.ymax,
            "v95": cb.v95, "points_2050_sec10": cb10.points, "y0_10": cb10.y0, "tranche": tr[0], "n_tranches": len(tr),
            "sim": sim, "lm": lm, "s0_types": s0, "s0_T1": s0["T1"], "ctx": ctx}


# ---------------------------------------------------------------------------------------------------------------------
# Document
# ---------------------------------------------------------------------------------------------------------------------
def main():
    mc_n = int(os.environ.get("COURS_MC", "60"))
    print("Calculs…")
    R = N.calculer(monte_carlo_n=mc_n)
    X = exemple_T1(R)
    print("Figures…")
    F = N.figures(R)
    F.update(figures_cours(R, X))
    D, C, ctx = R["D"], R["C"], R["ctx"]
    hyp = ctx["hyp"]
    ev = C["ev"]
    A, S0 = C["actuel"]["esp"], C["res"]["S0"]["esp"]
    sim, lm, fiche, mais = X["sim"], X["lm"], X["fiche"], X["mais"]
    s0T1 = X["s0_T1"]
    ha_m = lm["ha"]
    pente = (X["points"][1][1] - X["points"][0][1]) / (X["points"][1][0] - X["points"][0][0])   # t/ha par mm
    m3_par_mm = 10 / mais["efficience"]
    brut_m3 = mais["prix"] * pente / m3_par_mm
    seuil = sim["seuil_revenu"]
    sd = ctx["dispersion_revenu"] * abs(sim["ebe"])
    z = (seuil - sim["revenu"]) / sd
    cr = {l["id"]: l for l in R["croisement"]["lignes"]}
    cl_cc, cl_scc = [c for c, _ in R["croisement"]["climats"]][:2]
    hz = D["horizons"]
    vp = ctx["vp_actuel"]
    red = ctx["reduction_reglementaire_pct"]
    h0 = C["res"]["S0"]["annees"]["mediane"]["hydro"]
    ha0 = C["actuel"]["annees"]["mediane"]["hydro"]
    ch2 = ev["S2"]["chronique"]
    rec3 = ev["S3"]["recuperation"].get("retenue") or {}
    amc = C["amc"]
    pn = D.get("point_nodal") or {}
    bil = {(b["situation"], b["climat"], b["horizon"]): b["valeur_m3"] for b in pn.get("bilans", [])}
    def0 = cr["S0"]["climats"][cl_cc]["deficit"]
    fb = next(c["facteur_besoin"] for c in D["trajectoires_climat"] if c["id"] == ctx["reference"]["climat"])
    eff_pn = float(hyp.get("efficience_deficit_agricole", 0.12))
    d_agri = (C["actuel"]["annees"]["seche5"]["hydro"]["preleve_milieu_agri"]
              - C["res"]["S0"]["annees"]["seche5"]["hydro"]["preleve_milieu_agri"])
    enc2 = (R["risques"]["S2"] or {}).get("encadrement") or {}
    mc2 = (R["risques"]["S2"] or {}).get("monte_carlo")
    mc4 = (R["risques"]["S4"] or {}).get("monte_carlo")
    prix_pts = R["prix"].get("points", [])
    p_zero = None
    for a, b in zip(prix_pts, prix_pts[1:]):
        if a["van_eco"] > 0 >= b["van_eco"]:
            p_zero = a["prix"] + (b["prix"] - a["prix"]) * a["van_eco"] / (a["van_eco"] - b["van_eco"])

    d = nouveau(TITRE)
    page_titre(d, "PTGE Garonne Amont · outil TERRITEAU 0.9",
               "Comprendre l'analyse économique de TERRITEAU",
               "Cours pas à pas : la méthode, les hypothèses et les formules, expliquées sans prérequis",
               ["Public : animation du PTGE, membres du comité, et toute personne amenée à présenter les résultats.",
                "Objectif : pouvoir expliquer chaque chiffre de l'outil, d'où il vient, ce qu'il suppose, "
                "et répondre aux questions d'un économiste de l'irrigation.",
                "Chiffres recalculés par le moteur le 8 décembre 2026 (territoire Garonne Amont, registre initial, "
                "référence par défaut). Document de travail, sans valeur de décision.",
                "Compagnon de la note méthodologique destinée à l'INRAE : la note dit ce que fait l'outil et pose les "
                "questions ; ce cours explique pourquoi et comment."])

    # ---------------------------------------------------------------- mode d'emploi
    para(d, "Comment lire ce document", taille=14, couleur=BLEU).runs[0].bold = True
    para(d, "Chaque chapitre explique une brique du raisonnement. Les mêmes encadrés reviennent partout :")
    tableau(d, ["Encadré", "Ce qu'il contient", "Pour qui"],
            [["**En bref** (bleu)", "L'idée en deux ou trois phrases, sans jargon.", "Tout le monde"],
             ["**Formule** (gris)", "Le calcul exact fait par l'outil, avec la signification de chaque lettre.", "Pour répondre précisément"],
             ["**Exemple chiffré** (vert)", "Le calcul refait à la main sur une exploitation réelle du modèle : "
              "T1, « grandes cultures irriguées de la vallée de la Garonne ».", "Pour comprendre et vérifier"],
             ["**Si un chercheur vous demande…** (orange)", "Les questions probables d'un économiste, avec une réponse "
              "honnête : ce que fait l'outil, pourquoi, et ce qui reste discutable.", "Pour la discussion avec l'INRAE"],
             ["**Attention** (rouge)", "Un piège d'interprétation ou une limite importante.", "Avant de citer un chiffre"]],
            [4, 8.5, 4])
    para(d, "Il n'est pas nécessaire de tout lire d'un coup. Pour une présentation en comité, les chapitres 1, 8 et 11 "
            "suffisent ; la fiche des formules (annexe A) et le glossaire (annexe B) servent de pense-bête.")
    sommaire(d)

    # ================================================================ 1
    h(d, "1. La question posée et la logique d'ensemble")
    bref(d, ["TERRITEAU compare plusieurs **programmes d'actions** possibles pour le PTGE (sobriété, transformation "
             "agricole, stockage, programme adopté) à un **avenir sans programme**.",
             "Pour chacun, il calcule ce que gagne ou perd **la société** (valeur créée), **les irrigants** (leur "
             "trésorerie), **les finances publiques** (les aides), et ce que deviennent l'eau et les exploitations.",
             "La méthode suit le guide de l'INRAE pour l'analyse économique et financière des projets de territoire "
             "pour la gestion de l'eau (Loubier, Garin, Hassenforder, Lejars, 2019)."])

    h(d, "1.1 Ce qu'on cherche à savoir", 2)
    para(d, "Un PTGE doit dire comment partager une eau qui va manquer davantage, et quelles actions financer. Les "
            "questions concrètes sont : un programme crée-t-il plus de richesse qu'il ne coûte ? Qui paie, qui gagne ? "
            "Combien d'exploitations passent sous un revenu jugé minimal ? Le débit de la Garonne est-il mieux tenu ? "
            "L'outil ne répond pas « oui ou non » : il **éclaire** le choix en donnant des ordres de grandeur comparables.")

    h(d, "1.2 Le principe central : comparer « avec » et « sans » programme, pas « avant » et « après »", 2)
    para(d, "C'est l'idée la plus importante du cours, et la plus souvent mal comprise. Entre aujourd'hui et 2050, le "
            "climat change, le volume prélevable baisse, des exploitations disparaissent : beaucoup de choses "
            "changent **quoi qu'on fasse**. Le programme ne doit être ni accusé de ces pertes, ni crédité de ce qui "
            "serait arrivé de toute façon.")
    para(d, "On construit donc un **scénario de référence S0** (« sans programme ») qui contient tout ce qui arrive de "
            "toute façon, et on mesure chaque programme par son **écart** à S0, à la même date.")
    exemple(d, "avant/après contre avec/sans", [
        f"Revenu agricole total du territoire aujourd'hui : **{m(A['revenu'])} M€/an**. En 2050 sans programme (S0) : "
        f"**{m(S0['revenu'])} M€/an**. En 2050 avec le scénario S2 : **{m(S0['revenu'] + ev['S2']['delta']['revenu'])} M€/an**.",
        f"Lecture « avant/après » (fausse) : S2 fait perdre {m(A['revenu'] - S0['revenu'] - ev['S2']['delta']['revenu'])} M€/an. "
        f"Lecture « avec/sans » (juste) : S2 fait **gagner {m(ev['S2']['delta']['revenu'])} M€/an** par rapport à ce qui se passerait "
        f"sans lui. La baisse de {m(A['revenu'] - S0['revenu'])} M€/an vient du climat et de la baisse du volume prélevable, pas du programme."])

    h(d, "1.3 La chaîne de calcul en cinq maillons", 2)
    image(d, F["chaine"], 16, "Figure 1 – Chaîne de calcul de TERRITEAU : des données publiques à l'évaluation.")
    numeros(d, [
        "**La plante et l'eau** (chapitre 2) : pour chaque culture, combien de rendement donne chaque millimètre d'eau.",
        "**Les années et le climat** (chapitre 3) : une année normale, une sèche, une très sèche ; et leur évolution d'ici 2070.",
        "**L'exploitation type** (chapitre 4) : six exploitations représentatives ; chacune répartit son eau entre ses cultures "
        "et on calcule son compte de résultat.",
        "**Le territoire** (chapitres 5 et 6) : le volume prélevable est partagé entre exploitations ; on additionne, on ajoute "
        "les filières, l'emploi et l'hydrologie.",
        "**L'évaluation** (chapitres 8 à 10) : on compare chaque programme à la référence, année par année sur 40 ans, et "
        "on en tire la valeur actuelle nette, le coût public, le risque et l'analyse multicritère."])

    h(d, "1.4 Trois points de vue, plus l'analyse multicritère", 2)
    tableau(d, ["Point de vue", "Question", "Indicateur principal", "Conventions"],
            [["La société (analyse économique)", "Le programme crée-t-il plus de richesse qu'il n'en consomme ?",
              "VAN économique", f"{pc(ctx['taux_actualisation_collectif'], 1)}, {n(ctx['duree_analyse'])} ans"],
             ["Les irrigants (analyse financière)", "Les exploitants ont-ils intérêt à s'engager ?",
              "VAN des irrigants (FNTA)", f"{pc(ctx['taux_actualisation_prive'])}, {n(ctx['duree_analyse_privee'])} ans"],
             ["Les financeurs publics", "Combien coûtent les aides ?", "Coût public actualisé, aide d'équilibre", "même taux que la société"],
             ["Le comité (analyse multicritère)", "Que gagne et perd chacun, hors argent ?",
              "9 critères, sans note unique", "poids par collège"]],
            [3.6, 5.2, 4, 3.6])
    para(d, "Ces points de vue peuvent diverger, et c'est normal : un programme peut être bon pour la société et mauvais "
            "pour les irrigants (ils supportent les coûts, d'autres profitent des gains), ou l'inverse quand les aides sont "
            "fortes. L'intérêt de l'analyse est justement de montrer ces écarts.")
    expert(d, [
        ("Votre analyse est-elle une analyse coûts-bénéfices complète ?",
         "Non, et l'outil le dit. Les bénéfices marchands (production agricole, filières) sont monétarisés ; les bénéfices "
         "environnementaux (débit d'étiage, milieux) ne le sont pas : ils sont donnés en unités physiques (déficit au point "
         "nodal, prélèvements à l'étiage) et pris en compte dans l'analyse multicritère. C'est la démarche du guide INRAE : "
         "analyse économique des effets marchands, complétée par une analyse multicritère."),
        ("Pourquoi ne pas comparer avant et après ?",
         "Parce que l'écart avant/après mélange l'effet du programme et l'effet du climat, de la réglementation et des "
         "tendances. Seul l'écart avec/sans programme, à date égale, isole l'effet propre du programme (principe du "
         "contrefactuel, guide INRAE p. 23).")])

    # ================================================================ 2
    saut(d)
    h(d, "2. Première brique : la plante et l'eau (courbes de réponse)")
    bref(d, ["Pour chaque culture, une **courbe de réponse** dit quel rendement on obtient selon la quantité d'eau "
             "apportée. Les premiers millimètres rapportent beaucoup, les derniers peu : c'est la loi des **rendements "
             "décroissants**.",
             "Ces courbes sont aujourd'hui produites avec le logiciel **CropWat** (FAO) de façon provisoire ; elles seront "
             "remplacées par les **abaques OPTIRRIG** de l'INRAE, au même format."])

    h(d, "2.1 Trois chiffres pour décrire une courbe", 2)
    puces(d, [
        "**Y0, le rendement pluvial** : le rendement sans irrigation (t/ha).",
        "**Ymax, le rendement maximal** : le plafond atteint quand l'eau ne manque plus.",
        "**V95, le besoin d'irrigation** : le volume apporté (en mm) qui permet d'obtenir 95 % du gain possible "
        "(Ymax − Y0). Au-delà, on gagne très peu : V95 sert de mesure du « besoin » d'une culture."])
    para(d, "Rappel d'unités : **1 mm d'eau sur 1 hectare = 10 m³**. Un maïs qui reçoit 200 mm reçoit donc 2 000 m³/ha.")

    h(d, "2.2 D'où viennent les courbes : l'abaque par stratégie", 2)
    para(d, "Un abaque est un grand tableau. Pour chaque combinaison **culture × petite région agricole (PRA) × sol × "
            "type d'année × calendrier de restriction × climat**, il donne le couple (volume apporté, rendement obtenu) de "
            "quatre **stratégies d'irrigation** :")
    tableau(d, ["Stratégie", "Ce que fait l'irrigant", "Exemple : maïs de T1 aujourd'hui (année médiane)"],
            [["Pluviale", "N'irrigue pas", f"0 mm → {n(X['strategies']['pluvial'][1], 2)} t/ha"],
             ["Résilience", "Irrigue peu, aux stades sensibles seulement",
              f"{n(X['strategies']['resilience'][0])} mm → {n(X['strategies']['resilience'][1], 2)} t/ha"],
             ["Optimisée", "Couvre le besoin sans excès", f"{n(X['strategies']['optimisee'][0])} mm → {n(X['strategies']['optimisee'][1], 2)} t/ha"],
             ["Confort", "Irrigue largement, par sécurité", f"{n(X['strategies']['confort'][0])} mm → {n(X['strategies']['confort'][1], 2)} t/ha"]],
            [2.8, 5.8, 7.8])
    para(d, f"L'abaque CropWat de Garonne Amont compte {n((R['meta_abaque'] or {}).get('lignes', 0))} lignes, sur "
            f"{len((R['meta_abaque'] or {}).get('pra', []))} PRA, trois sols, trois types d'année et trois calendriers de "
            "restriction. Il a été calculé sur le climat observé 2003-2022 ; le rendement maximal de chaque culture vient "
            "du référentiel du calculateur de coût de l'irrigation (Agreste, Terres Inovia, Arvalis).")

    h(d, "2.3 De quatre points à une courbe : l'enveloppe concave", 2)
    para(d, "Les quatre points sont classés par volume, puis l'outil ne garde que leur **enveloppe concave croissante** : "
            "on écarte une stratégie qui consomme plus sans rapporter plus, ou qui se trouve **sous la droite** reliant ses "
            "deux voisines. Entre deux points gardés, le rendement varie en ligne droite.")
    image(d, F["courbe"], 14.5, "Figure 2 – Courbe de réponse du maïs grain de T1 (PRA 31389, sol moyen). Le point "
          "« résilience » (rouge) est sous la droite pluviale–optimisée : il est écarté. En pointillé, la même culture en "
          "2050, année sèche 1/10 : rendement pluvial plus bas, et l'arrêt de l'irrigation au 1er août plafonne le gain.")
    fbox(d, "courbe de réponse", [
        "=Y(V) = Y_i + (Y_{i+1} − Y_i) × (V − V_i) / (V_{i+1} − V_i)    pour V_i ≤ V ≤ V_{i+1}",
        "=V95 = plus petit V tel que Y(V) − Y0 ≥ 0,95 × (Ymax − Y0)",
        "Les (V_i, Y_i) sont les points de l'enveloppe concave. Au-delà du dernier point, le rendement reste égal à Ymax.",
        "**Courbe de secours** (si une combinaison manque dans l'abaque) : Y(V) = Y0 + (Ymax − Y0) × (1 − e^(−k·V)), avec "
        "k = ln(20) / V95, qui passe exactement par 95 % du gain à V95."])
    exemple(d, "le maïs de T1", [
        f"Points gardés : (0 mm ; {n(X['points'][0][1], 2)} t/ha) et ({n(X['points'][1][0], 1)} mm ; {n(X['points'][1][1], 2)} t/ha). "
        f"Le point « résilience » ({n(X['strategies']['resilience'][0])} mm ; {n(X['strategies']['resilience'][1], 2)} t/ha) est sous la "
        f"droite : à {n(X['strategies']['resilience'][0])} mm, la droite donne {n(X['points'][0][1] + pente * X['strategies']['resilience'][0], 2)} t/ha.",
        f"Pente : ({n(X['points'][1][1], 2)} − {n(X['points'][0][1], 2)}) / {n(X['points'][1][0], 1)} = **{n(pente * 1000, 1)} kg de maïs par mm** et par hectare.",
        f"V95 = {n(X['v95'], 0)} mm, soit environ {n(round(X['v95'] * 10, -1))} m³ apportés par hectare."])
    expert(d, [
        ("Pourquoi l'enveloppe concave ? Vous perdez de l'information.",
         "Pour deux raisons. D'abord, un irrigant rationnel ne choisit pas une stratégie dominée. Ensuite, un point sous la "
         "corde n'est jamais le meilleur choix à volume donné : en irriguant une partie des hectares en « optimisée » et le "
         "reste en pluvial, on obtient en moyenne le rendement de la corde, qui est plus élevé. C'est la convexification par "
         "mélange de parcelles. L'information n'est pas perdue : les quatre points bruts restent dans l'abaque et sont "
         "affichés dans l'outil."),
        ("Une courbe linéaire par morceaux, c'est grossier.",
         "Oui, avec quatre stratégies la courbe a au plus trois segments. Les abaques OPTIRRIG pourront donner plus de "
         "stratégies (donc plus de points) sans changer le code. Conséquence à connaître : sur un segment, la valeur de "
         "chaque m³ est constante, ce qui rend l'allocation de l'eau très « tout ou rien » entre cultures."),
        ("CropWat n'est pas un modèle de culture dynamique.",
         "C'est vrai : CropWat calcule un bilan hydrique et une baisse de rendement par le coefficient de sensibilité de la "
         "FAO (Ky). Il est utilisé à titre provisoire, au format exact attendu des abaques OPTIRRIG, qui simulent la "
         "croissance et les calendriers de restriction de façon plus réaliste. Le remplacement est prévu et ne demande "
         "que de déposer le fichier.")])

    h(d, "2.4 Eau apportée, eau prélevée, eau consommée", 2)
    para(d, "Il faut distinguer trois volumes, car l'outil passe sans cesse de l'un à l'autre :")
    puces(d, [
        "**Eau apportée** à la parcelle : ce que reçoit la plante (en mm), ce que lisent les courbes.",
        f"**Eau prélevée** dans la rivière ou la nappe : apportée / efficience du matériel. Une efficience de "
        f"{n(mais['efficience'] * 100, 1)} % (T1) veut dire que pour apporter 1 mm (10 m³/ha), il faut prélever "
        f"{n(m3_par_mm, 2)} m³/ha. C'est ce volume prélevé qui est limité par la réglementation.",
        f"**Eau consommée** (évaporée ou transpirée, donc perdue pour la rivière) : {pc(ctx['part_consommee'])} de l'eau "
        "apportée ; le reste retourne au milieu par drainage."])
    fbox(d, "conversion des volumes", [
        "=V_prélevé (m³) = V_apporté (mm) × 10 × surface (ha) / efficience",
        "=V_consommé = V_apporté × part consommée",
        f"Part consommée = {n(ctx['part_consommee'], 2)} (hypothèse standard). Efficience : moyenne du parc de matériel du type "
        "(enrouleur, pivot, goutte-à-goutte), d'après le référentiel du calculateur de coût de l'irrigation."])

    # ================================================================ 3
    saut(d)
    h(d, "3. Deuxième brique : les années types et le climat")
    bref(d, ["Toutes les années ne se ressemblent pas : l'outil calcule **trois années types** (normale, sèche, très sèche) "
             "et fait leur moyenne pondérée.",
             "Le climat futur modifie les courbes de réponse (besoin en eau plus élevé, rendement pluvial plus faible) de "
             "façon **progressive** entre aujourd'hui et 2070."])

    h(d, "3.1 Trois années types", 2)
    tableau(d, ["Année type", "Définition", "Poids", "Restriction d'irrigation"],
            [[a["libelle"], {"mediane": "année médiane du déficit climatique avril-septembre",
                             "seche5": "moyenne des années au-delà du 80e centile du déficit (1 année sur 5)",
                             "seche10": "moyenne des années au-delà du 90e centile (1 année sur 10)"}.get(a["id"], ""),
              n(a["poids"], 1), {"C0": "aucune (C0)", "C2": "interdiction du 5 au 18 août (C2)",
                                 "C3": "arrêt au 1er août (C3)"}.get(a.get("calendrier", "C0"), a.get("calendrier", ""))]
             for a in D["annees_types"]],
            [3.2, 7, 1.4, 4.8])
    para(d, "Le déficit climatique est la différence entre l'évapotranspiration de référence (ET0, la « demande » de "
            "l'atmosphère) et la pluie, d'avril à septembre, calculé par PRA sur 2003-2022 (réanalyse ERA5). Les années "
            "sèches sont propres à chaque PRA. Les calendriers de restriction sont provisoires : ils seront calés sur les "
            "arrêtés sécheresse (VigiEau).")
    fbox(d, "moyenne pluriannuelle (espérance)", [
        "=X̄ = Σ_a p_a × X_a = 0,8 × X_médiane + 0,1 × X_sèche 1/5 + 0,1 × X_sèche 1/10",
        "X est n'importe quel résultat (revenu, valeur ajoutée, volume prélevé…). C'est cette moyenne qui entre dans "
        "l'évaluation économique. Les résultats de chaque année type restent affichés (la résilience en année 1/10 est un "
        "critère de l'analyse multicritère)."])
    expert(d, [
        ("Vos poids 0,8 / 0,1 / 0,1 sont-ils cohérents avec les définitions ?",
         "Approximativement. L'année « sèche 1/10 » représente les 10 % d'années les plus sèches ; l'année « sèche 1/5 » "
         "est construite comme la moyenne des années au-delà du 80e centile, ce qui recouvre en partie la classe 1/10, mais "
         "elle est pondérée comme la tranche 80e-90e centile (10 %). L'année médiane représente les 80 % restants, y compris "
         "les années humides, ce qui surestime un peu les besoins de ces années et sous-estime leurs rendements pluviaux. "
         "C'est une simplification assumée, posée comme question à l'INRAE (une distribution complète des années "
         "d'OPTIRRIG serait préférable)."),
        ("L'irrigant connaît-il l'année à l'avance ?",
         "Dans le modèle, oui : chaque année type est calculée comme si l'exploitant savait quelle année il allait vivre "
         "(décision « parfaite » à l'intérieur de l'année). C'est une limite classique des modèles par années types ; les "
         "stratégies de l'abaque (résilience, optimisée, confort) et les calendriers de restriction en atténuent l'effet. "
         "L'aversion au risque n'est pas représentée.")])

    h(d, "3.2 Le climat futur : des facteurs appliqués progressivement", 2)
    para(d, "Le changement climatique est représenté par des **facteurs multiplicatifs** sur les courbes : un facteur "
            "sur le besoin en eau (V95), un sur le rendement pluvial (Y0), un sur le rendement maximal (Ymax) et un sur la "
            "disponibilité de la ressource. Ils viennent du rapport entre l'abaque CropWat calculé sur un climat futur "
            "(climat observé corrigé des écarts mensuels DRIAS, modèle ALADIN63-CNRM-CM5, RCP4.5) et l'abaque sur climat "
            "observé.")
    tableau(d, ["Trajectoire", "Besoin (V95)", "Rendement pluvial (Y0)", "Ymax", "Disponibilité"],
            [[c["libelle"], n(c["facteur_besoin"], 3), n(c["facteur_y0"], 3), n(c["facteur_ymax"], 2), n(c["disponibilite"], 2)]
             for c in D["trajectoires_climat"]], [7.2, 2.2, 3, 1.6, 2.4])
    para(d, "Ces facteurs décrivent l'effet **complet** d'une trajectoire. Pour une année donnée, on n'en applique qu'une "
            "fraction, la **fraction d'horizon** fh, qui vaut 0 aujourd'hui et 1 à l'horizon de référence (2050) :")
    tableau(d, ["Année"] + [k for k in hz], [["fh"] + [n(v, 3) for v in hz.values()]], [2.2] + [2] * len(hz))
    fbox(d, "progression d'un facteur", [
        "=f(x, fh) = 1 + (x − 1) × fh",
        "=fh(année) interpolée en ligne droite entre deux années du tableau",
        "Pour le rendement pluvial, l'effet est modulé par la sensibilité de la culture à la sécheresse s (1 pour le maïs) :",
        "=facteur Y0 = 1 − (1 − f(x_Y0, fh)) × s"])
    exemple(d, "le besoin en eau du maïs avec la trajectoire par défaut", [
        f"Trajectoire par défaut : « {next(c['libelle'] for c in D['trajectoires_climat'] if c['id'] == ctx['reference']['climat'])} », "
        f"facteur besoin {n(next(c['facteur_besoin'] for c in D['trajectoires_climat'] if c['id'] == ctx['reference']['climat']), 3)}.",
        f"En 2040 (fh = {n(hz['2040'], 2)}) : 1 + {n(fb - 1, 3)} × {n(hz['2040'], 2)} = {n(1 + (fb - 1) * hz['2040'], 3)}, soit +{n((fb - 1) * 100 * hz['2040'], 1)} % de besoin. "
        f"En 2050 : +{n((fb - 1) * 100, 1)} %. En 2070 (fh = {n(hz['2070'], 1)}) : +{n((fb - 1) * 100 * hz['2070'], 1)} %.",
        f"Pour T1 en année médiane, V95 du maïs passe de {n(X['v95'])} mm aujourd'hui à "
        f"{n(next(l['v95_mm'] for l in s0T1['lignes'] if l['culture'] == 'mais_grain'))} mm en 2050."])
    attention(d, "Par défaut, l'outil applique **dès 2050** les écarts climatiques calculés pour la **fin du siècle** "
                 "(2071-2100) : c'est un choix prudent (pessimiste). La trajectoire « milieu de siècle » (2041-2070) est "
                 "disponible et testée dans l'analyse de sensibilité. La baisse de la ressource elle-même (débits, "
                 "Explore2) n'est pas encore représentée : disponibilité = 1 pour toutes les trajectoires.")
    expert(d, [
        ("Un seul modèle climatique, ce n'est pas suffisant.",
         "D'accord : un couple de modèles (ALADIN63 / CNRM-CM5) et un scénario d'émissions (RCP4.5). L'incertitude "
         "climatique est encadrée par quatre trajectoires (sans changement, milieu de siècle, fin de siècle, stress = écarts "
         "de fin de siècle × 1,5) et chaque programme est aussi évalué « sans changement climatique » (chapitre 9). Un "
         "ensemble multi-modèles serait une amélioration."),
        ("Pourquoi une progression linéaire du climat ?",
         "Par simplicité, et parce que l'évaluation n'utilise que quelques années « ancres » (chapitre 8). Une progression "
         "linéaire du réchauffement à l'échelle de quelques décennies est une approximation courante.")])

    # ================================================================ 4
    saut(d)
    h(d, "4. Troisième brique : l'exploitation type")
    bref(d, ["Le territoire compte environ 1 500 exploitations ; on ne les modélise pas une par une. On les regroupe en "
             "**six exploitations types** qui se ressemblent (système, sol, accès à l'eau).",
             "Chaque exploitation type **répartit son eau** entre ses cultures de façon à gagner le plus possible, puis on "
             "calcule son **compte de résultat** : marge, excédent brut, revenu, valeur ajoutée."])

    h(d, "4.1 La typologie", 2)
    rows = []
    for t in D["types"]:
        rows.append([t["id"], t["nom"], n(t["nombre"]), t["sol"], n(sum(t["irrigue"].values()), 1),
                     n(sum(t["irrigue"].values()) + sum(t["pluvial"].values()), 0), t.get("source_eau") or "–",
                     n(t["v_attribue"]) if t["v_attribue"] else "–"])
    tableau(d, ["Type", "Description", "Nombre", "Sol", "Irrigué (ha)", "SAU (ha)", "Accès à l'eau", "Volume (m³)"], rows,
            [1.1, 5, 1.4, 1.6, 1.6, 1.4, 2.6, 1.8], taille=8.5)
    para(d, "Sources : recensement agricole 2020 (orientation des communes, part irriguée), RICA Occitanie 2021-2024 "
            "(charges, aides, annuités par orientation), RPG 2024 (assolements), BNPE (volumes). Les nombres "
            "d'exploitations, assolements et volumes sont à valider en comité ; le RICA ne distingue pas finement "
            "irrigants et non-irrigants (question posée au SRISE de la DRAAF).")
    expert(d, [
        ("L'agrégation par types moyens biaise les résultats.",
         "C'est le biais d'agrégation connu : une exploitation moyenne réagit plus « en douceur » que des exploitations "
         "réelles très différentes. L'outil en corrige une partie pour le seuil de revenu (dispersion des revenus à "
         "l'intérieur de chaque type, § 4.6), pas pour les décisions. Six types est un compromis entre réalisme et "
         "possibilité de valider les données en comité.")])

    h(d, "4.2 Comment l'exploitant répartit son eau : les tranches de 10 mm", 2)
    para(d, "Chaque culture irriguée est découpée en **tranches de 10 mm**. Pour chaque tranche, on calcule ce que "
            "rapporte chaque m³ prélevé, une fois payé le coût variable de l'eau. L'exploitant prend les tranches de la "
            "plus rentable à la moins rentable, jusqu'à ce que : (a) une tranche ne rapporte plus rien (il a atteint son "
            "**optimum économique**), ou (b) son volume autorisé est épuisé (il est **contraint**).")
    fbox(d, "valeur nette d'une tranche", [
        "=valeur nette (€/m³) = p × [Y(v + Δv) − Y(v)] / (Δv × 10 / e) − c",
        "p : prix de la culture (€/t) ; Y : courbe de réponse (t/ha) ; Δv = 10 mm ; e : efficience ; "
        "c : coût variable de l'eau (€/m³ prélevé).",
        "La dernière tranche prise donne la **valeur marginale de l'eau** : ce que rapporterait un m³ de plus. C'est "
        "elle qui dit si l'eau manque (valeur > 0 avec un volume épuisé) et combien vaut un m³ pour ce type."])
    exemple(d, "la valeur d'un m³ pour le maïs de T1 (aujourd'hui, année médiane)", [
        f"Gain par mm et par hectare : {n(mais['prix'])} €/t × {n(pente, 5)} t/ha = {n(mais['prix'] * pente, 2)} €.",
        f"Volume prélevé pour 1 mm : 10 / {n(mais['efficience'], 3)} = {n(m3_par_mm, 2)} m³/ha.",
        f"Valeur brute du m³ : {n(mais['prix'] * pente, 2)} / {n(m3_par_mm, 2)} = {n(brut_m3, 3)} €/m³ ; "
        f"moins le coût variable {n(mais['cvar'], 4)} €/m³ → **{n(X['tranche']['net_m3'], 3)} €/m³ net**.",
        f"Comme la courbe n'a qu'un segment, toutes les tranches du maïs valent la même chose. Le maïs passe avant le soja et "
        f"le sorgho (dont les m³ rapportent moins) : avec ses {n(fiche['v_attribue'])} m³, T1 apporte "
        f"{n(lm['apport_mm'], 0)} mm à son maïs (besoin V95 : {n(lm['v95_mm'], 0)} mm), qui fait {n(lm['rendement'], 2)} t/ha. "
        f"Le soja et le sorgho restent en pluvial. T1 est contraint : un m³ de plus lui rapporterait {n(sim['valeur_marginale'], 2)} €."])
    expert(d, [
        ("Pourquoi pas un programme linéaire, comme dans les modèles d'exploitation classiques ?",
         "Pour une contrainte d'eau unique et des courbes concaves séparables (le rendement d'une culture ne dépend que "
         "de son eau), prendre les tranches par valeur décroissante donne exactement l'optimum du programme "
         "mathématique : c'est la règle d'égalisation des valeurs marginales. La méthode est transparente et "
         "vérifiable à la main. En revanche, l'**assolement est fixé** : l'exploitant ne change pas ses surfaces de "
         "lui-même face au manque d'eau (sauf l'adaptation spontanée de la référence et les leviers d'assolement). Un "
         "programme linéaire avec choix d'assolement serait l'étape suivante."),
        ("Les prix sont-ils fixes ?",
         "Oui : le territoire est « preneur de prix » (sa production ne pèse pas sur les cours mondiaux). Les prix sont "
         "des moyennes olympiques FranceAgriMer 2020/21-2024/25 (on retire la meilleure et la plus mauvaise campagne), "
         "et trois trajectoires de marché (−15 %, tendanciel, +15 %) sont testées.")])

    h(d, "4.3 Le coût de l'eau : coûts réels et transferts", 2)
    para(d, "Le coût variable de l'eau (par m³ prélevé) dépend de la source : énergie de pompage, redevance de l'agence de "
            "l'eau, part volumétrique de l'ASA, tarif d'une retenue ou de la REUT, éventuelle tarification incitative.")
    tableau(d, ["Poste", "Valeur", "Nature pour la société"],
            [["Énergie de pompage", f"{n(ctx['prix_energie_m3'], 2)} €/m³ (× facteur énergie de la trajectoire)", "coût réel"],
             ["Part volumétrique ASA (eau sous pression)", f"{n(D['eau']['asa_part_volumetrique_m3'], 2)} €/m³", "coût réel"],
             ["Redevance de l'agence de l'eau", "barème Adour-Garonne : 2,08 c€/m³ en ZRE (eaux superficielles)", "**transfert**"],
             ["Tarif d'une retenue ou de la REUT", "selon le levier (0,10 €/m³ par défaut)", "**transfert** (vers le gestionnaire)"],
             ["Surcoût de tarification incitative", "selon le levier", "**transfert**"],
             ["Part fixe ASA", f"{n(D['eau']['asa_part_fixe_ha'])} €/ha irrigué", "coût réel (fixe)"]],
            [5.5, 6.5, 4.4])
    para(d, "La distinction est essentielle : une redevance est un **coût pour l'exploitant** (elle réduit son revenu) mais "
            "**pas pour la société** (l'argent passe de l'agriculteur à l'agence, rien n'est détruit). L'évaluation "
            "économique rajoute donc les transferts (chapitre 8).")
    exemple(d, "le coût variable de T1", [
        f"T1 pompe en rivière, en zone de répartition des eaux : énergie {n(mais['cvar_reel'], 3)} €/m³ + redevance "
        f"{n(mais['cvar'] - mais['cvar_reel'], 4)} €/m³ = **{n(mais['cvar'], 4)} €/m³**.",
        f"Sur l'année : {n(sim['eau_reel'])} € de coûts réels et {n(sim['eau_transfert'])} € de redevance."])

    h(d, "4.4 Le compte de résultat de l'exploitation type", 2)
    para(d, "Une fois l'eau répartie, on calcule le compte de résultat comme le ferait un centre de gestion, au format de "
            "l'annexe 5 du guide INRAE :")
    fbox(d, "soldes de gestion", [
        "=Produit = Σ_cultures  prix × rendement × surface   (+ produit de l'atelier d'élevage)",
        "=Marge brute = Produit − charges opérationnelles − coût variable de l'eau",
        "=EBE = Marge brute + aides − charges de structure − coûts fixes d'irrigation − charges des leviers",
        "=Revenu disponible = EBE − annuités d'emprunt − annuités des investissements d'irrigation et des leviers (nettes d'aides)",
        "=Valeur ajoutée = Produit − consommations intermédiaires   (hors aides)",
        "Consommations intermédiaires : charges opérationnelles, eau, part « achats » des charges de structure "
        f"({pc(ctx['part_ci_structure'])}), entretien du matériel. La VA ne compte pas les aides : c'est la richesse "
        "créée par l'activité, avant sa répartition (salaires, fermages, intérêts, revenu de l'exploitant)."])
    s = sim
    exemple(d, "le compte de T1 aujourd'hui (année médiane, en € par exploitation)", [
        f"Produit {n(s['produit'])} − charges opérationnelles {n(s['charges_ope'])} − eau {n(s['eau_reel'] + s['eau_transfert'])} "
        f"= **marge brute {n(s['marge_brute'])}**.",
        f"+ aides {n(s['aides'])} − charges de structure {n(s['charges_structure'])} − entretien du matériel d'irrigation "
        f"{n(s['maintenance_irrigation_base'])} − main-d'œuvre salariée d'irrigation {n(s['mo_irrigation_salariee'])} "
        f"+ correction du double compte RICA {n(s['rica_irrigation_ebe'])} = **EBE {n(s['ebe'])}**.",
        f"− annuités RICA {n(fiche['annuites'])} − renouvellement du matériel d'irrigation {n(s['annuite_irrigation'])} + correction "
        f"{n(s['rica_irrigation_annuite'])} = **revenu disponible {n(s['revenu'])}**, soit {n(s['revenu'] / fiche['uta_familiale'])} € "
        f"par actif familial ({n(fiche['uta_familiale'], 1)} UTA familiale).",
        f"Valeur ajoutée : **{n(s['va'])}**."])

    h(d, "4.5 Le coût complet de l'eau et le « double compte » du RICA", 2)
    para(d, "Les charges de structure et les annuités des types viennent du RICA (moyennes par orientation). Or "
            "l'exploitation moyenne du RICA irrigue déjà un peu : ses charges contiennent donc déjà une part d'irrigation "
            "(énergie, entretien, amortissement du matériel). L'outil calcule par ailleurs le coût complet de "
            "l'irrigation de chaque type (référentiel du calculateur de coût de l'irrigation : matériel, durée de vie, "
            "entretien, main-d'œuvre, accès). Pour ne pas compter deux fois, il **retire** la part d'irrigation de "
            "l'exploitation moyenne du RICA, calculée avec le même référentiel.")
    fbox(d, "coût complet de l'eau d'un type (€/an)", [
        "=Coût complet = coût variable + part fixe + entretien + main-d'œuvre (salariée et familiale) + annuités matériel et accès",
        f"Correction RICA : irrigation d'une exploitation moyenne qui irrigue {pc(hyp.get('irrigation_rica_part_sau_gc', 0.1))} de sa SAU "
        f"(grandes cultures) en prélevant {n(ctx['prelevement_rica_m3_ha'])} m³/ha, avec un parc 70 % enrouleurs / 30 % pivots. "
        "Ces valeurs sont des estimations à valider."])
    exemple(d, "T1", [f"Coût complet de l'eau de T1 : **{n(s['cout_complet_eau'])} €/an**, soit "
                      f"{n(s['cout_complet_eau'] / s['volume_preleve'], 3)} €/m³ prélevé et {n(s['cout_complet_eau'] / s['irr_ha'])} €/ha irrigué."])

    h(d, "4.6 Le seuil de revenu et le nombre d'exploitations en difficulté", 2)
    para(d, f"Un indicateur social important est le nombre d'exploitations dont le revenu passe sous un seuil, fixé à "
            f"**{n(ctx['seuil_revenu_par_uta_familiale'])} € par actif familial** (un peu moins d'un SMIC net annuel ; à "
            "discuter en comité). Comme toutes les exploitations d'un type n'ont pas exactement le revenu moyen, on suppose "
            "que leurs revenus se répartissent selon une loi normale (en cloche) autour de la moyenne.")
    fbox(d, "part des exploitations d'un type sous le seuil", [
        "=part = Φ( (seuil − revenu moyen) / σ ),     σ = d × EBE moyen",
        f"Φ : fonction de répartition de la loi normale ; d = {n(ctx['dispersion_revenu'], 1)} (dispersion, estimation à valider "
        "sur les quartiles du RICA). Le nombre d'exploitations sous le seuil = Σ_types n × part, calculé sur le revenu moyen "
        "pluriannuel (une seule année sèche sous le seuil relève de la résilience, pas de la viabilité)."])
    exemple(d, "T1", [
        f"Seuil : {n(ctx['seuil_revenu_par_uta_familiale'])} × {n(fiche['uta_familiale'], 1)} = {n(seuil)} €. Revenu moyen (année "
        f"médiane) : {n(s['revenu'])} €. σ = {n(ctx['dispersion_revenu'], 1)} × {n(s['ebe'])} = {n(sd)} €.",
        f"(seuil − revenu) / σ = {n(z, 3)} → Φ = {pc(0.5 * (1 + math.erf(z / math.sqrt(2))))} des exploitations de T1 sous le seuil.",
        f"Sur tout le territoire : **{n(A['nb_sous_seuil'])}** exploitations sous le seuil aujourd'hui, **{n(S0['nb_sous_seuil'])}** "
        "en 2050 sans programme."])
    attention(d, "Ce chiffre est très sensible au seuil choisi et à la dispersion d. Il sert à **comparer** des scénarios, "
                 "pas à annoncer un nombre de faillites.")

    # ================================================================ 5
    saut(d)
    h(d, "5. Quatrième brique : du volume prélevable aux exploitations")
    bref(d, ["On part du volume que l'agriculture a le droit de prélever, on le réduit selon la réglementation et le "
             "climat, on ajoute l'eau des éventuels nouveaux ouvrages, puis on le **partage** entre exploitations selon "
             "une règle de répartition."])
    h(d, "5.1 L'offre en eau", 2)
    fbox(d, "volume disponible pour l'agriculture", [
        "=VP_cible = VP_actuel × (1 − réduction réglementaire) × (1 + ajustement du scénario) − part substituée par une retenue",
        "=Volume naturel = VP_cible × f(disponibilité climatique, fh) × disponibilité de l'année type",
        "=Volume total = volume naturel + volume de la retenue × fiabilité de l'année + volume de REUT",
        f"VP_actuel = {n(vp / 1e6, 2)} Mm³ (prélèvements d'irrigation 2018 du périmètre, BNPE). Réduction réglementaire : "
        f"**{n(red, 1)} %** (moyenne des réductions des deux organismes uniques, Garonne amont −24,2 % et Saint-Martory "
        "−14,9 %, pondérée par leurs prélèvements). Fiabilité d'une retenue : 95 % en année médiane, 80 % en sèche 1/5, "
        "60 % en sèche 1/10 (valeurs génériques à valider)."])
    exemple(d, "2050 sans programme", [
        f"{n(vp / 1e6, 2)} Mm³ × (1 − {n(red / 100, 3)}) = **{n(h0['vp_cible'] / 1e6, 2)} Mm³** disponibles, alors que le besoin "
        f"au V95 de toutes les exploitations atteint **{n(h0['besoin_v95'] / 1e6, 1)} Mm³** (climat 2050) : l'eau ne couvre "
        f"que {pc(h0['vp_cible'] / h0['besoin_v95'])} du besoin."])

    h(d, "5.2 Les règles de répartition", 2)
    para(d, "Toutes les règles reçoivent le même volume total. Une exploitation ne reçoit jamais plus que son besoin "
            "(V95) : le surplus est redistribué aux autres selon la même règle.")
    tableau(d, ["Règle", "Chaque type reçoit au prorata de…", "Idée"],
            [["**Uniforme** (par défaut)", "son volume autorisé historique", "même pourcentage de baisse pour tous"],
             ["Historique", "son volume consommé historique", "droits acquis"],
             ["Surfaces", "sa surface irriguée", "égalité à l'hectare"],
             ["Besoins", "son besoin au V95", "couvrir le même % du besoin"],
             ["Sols", "son besoin × coefficient de sol (superficiel 1,25 ; moyen 1 ; profond 0,85)", "solidarité envers les sols séchants"],
             ["Valeur", "— chaque m³ va à la tranche qui rapporte le plus, tous types confondus", "efficacité économique maximale"],
             ["Options", "plancher garanti (part minimale du besoin) ; réallocation en cours de campagne des volumes non utilisés", "combinables"]],
            [3.4, 7, 6])
    image(d, F["repartition"], 14, "Figure 3 – Besoin au V95 et volume attribué par exploitation, 2050 sans programme, "
          "année médiane, règle uniforme.")
    expert(d, [
        ("La règle « valeur » maximise la richesse : pourquoi ne pas la retenir ?",
         "Parce que le choix d'une règle n'est pas qu'économique : il touche à l'équité et aux droits. L'outil compare les "
         "règles (perte de revenu par type, part de l'effort, valeur marginale de l'eau) pour éclairer la négociation ; "
         "la règle « valeur » donne la borne haute de ce qu'une répartition peut rapporter. Les règles sont des hypothèses "
         "de travail, pas des propositions de droit."),
        ("Les valeurs marginales différentes entre types ne signalent-elles pas une inefficacité ?",
         "Si : quand la valeur d'un m³ diffère d'un type à l'autre, un échange d'eau rapporterait à la société. L'écart "
         "mesure le coût de la règle choisie par rapport à l'optimum ; l'outil l'affiche. Il n'y a pas de marché de l'eau "
         "dans le modèle (ni en droit français).")])

    # ================================================================ 6
    h(d, "6. Cinquième brique : le territoire, les filières et l'hydrologie")
    bref(d, ["Les résultats des exploitations types sont **multipliés par leur nombre** et additionnés. On y ajoute "
             "l'aval (filières), l'emploi et un bilan d'eau."])
    fbox(d, "agrégation", [
        "=X_territoire = Σ_types  n_type × X_type",
        "=VA filière = production livrée (t) × VA par tonne        Emplois filière = production / 1 000 × emplois pour 1 000 t",
        "=Effet induit (tertiaire) = multiplicateur × (VA agricole + VA des filières)",
        f"Coopérative grandes cultures : {n(D['filieres']['coop_gc']['va_par_unite'])} € de VA par tonne collectée, "
        f"{n(D['filieres']['coop_gc']['emplois_par_1000'], 2)} emploi pour 1 000 t (valeurs génériques à valider). Multiplicateur "
        f"tertiaire {n(ctx['multiplicateur_tertiaire'], 2)} (étude Adour amont, UMR G-EAU) : **hors** VAN de base, montré en variante."])
    expert(d, [
        ("N'y a-t-il pas double compte entre la VA agricole et la VA des filières ?",
         "Non pour les filières directes : la VA de la coopérative (collecte, séchage, stockage) est créée par une autre "
         "activité que la production agricole, et la VA agricole est déjà nette des achats. En revanche, les effets "
         "induits (dépenses des ménages, commerces) sont discutables : ils supposent que les ressources ne seraient pas "
         "employées ailleurs. C'est pourquoi le multiplicateur tertiaire n'entre que dans une VAN « avec effets "
         "induits », présentée à part.")])
    para(d, "Le bilan d'eau distingue, pour l'année d'étiage, ce que l'agriculture prélève, ce qu'elle consomme et ce "
            "qu'elle restitue, ce qui vient d'un stockage, et les prélèvements des autres usages (eau potable, en hausse de "
            "4 % à l'horizon ; industrie).")
    h(d, "6.1 Le déficit au point nodal", 2)
    para(d, f"L'indicateur hydrologique est le **déficit quinquennal** à **{pn.get('nom', 'Marquefave')}** : le volume "
            f"qui manque pour tenir le débit objectif d'étiage ({n(pn.get('doe_m3s'))} m³/s) quatre années sur cinq. L'outil "
            "n'a pas de modèle hydrologique ; il part des chiffres de l'étude du PTGA (Eaucéa, 2020) et les corrige des "
            "baisses de prélèvement calculées.")
    fbox(d, "déficit au point nodal", [
        "=Déficit(scénario) = déficit de référence (horizon, climat) − ε × (prélèvement agricole actuel − prélèvement du "
        "scénario, année sèche 1/5) − effets annoncés des actions non traduites",
        f"Déficit de référence : historique {n(bil.get(('historique', 'observé', '1970-2016'), 0) / 1e6, 1)} Mm³ aujourd'hui, "
        f"interpolé jusqu'à {n(bil.get(('sans PTGE', 'changement climatique', '2030'), 0) / 1e6)} Mm³ (« sans PTGE avec changement "
        "climatique », 2030) puis conservé. ε : part d'un m³ économisé qui se retrouve au point nodal."])
    exemple(d, "2050 sans programme", [
        f"Le prélèvement agricole en année sèche baisse de {n(d_agri / 1e6, 2)} Mm³ par rapport à aujourd'hui (réduction du "
        f"volume prélevable). Déficit = {n(bil.get(('sans PTGE', 'changement climatique', '2030'), 0) / 1e6)} − {n(eff_pn, 2)} × "
        f"{n(d_agri / 1e6, 2)} = **{n(def0 / 1e6, 2)} Mm³**. Avec le programme adopté (S4) : "
        f"**{n(cr['S4']['climats'][cl_cc]['deficit'] / 1e6, 1)} Mm³**."])
    attention(d, f"Le coefficient ε = {n(eff_pn, 2)} est repris de l'étude Eaucéa (p. 73 : une économie agricole de "
                 "1 000 m³ réduit le déficit de 70 à 170 m³), alors que cette étude devait servir à la comparaison et non "
                 "de donnée d'entrée. C'est une question explicite posée à l'INRAE.")

    # ================================================================ 7
    saut(d)
    h(d, "7. Les scénarios et les leviers")
    bref(d, ["Un **levier** est une action élémentaire (pilotage de l'irrigation, sorgho à la place du maïs, retenue…). "
             "Un **scénario** est un ensemble de leviers. Chaque levier modifie quelque chose de précis dans le modèle : "
             "une courbe, un assolement, une efficience, ou l'offre en eau."])
    h(d, "7.1 Ce que contient la référence S0", 2)
    puces(d, [
        f"le climat (trajectoire « {ctx['reference']['climat']} ») qui progresse jusqu'à l'horizon {ctx['reference']['horizon']} ;",
        f"la baisse du volume prélevable de {n(red, 1)} % ;",
        "les prix et charges tendanciels (énergie +5 % à l'horizon) ;",
        "une **adaptation spontanée modérée** : sans aide, une part du maïs passe au sorgho (30 % sur sols superficiels, "
        "10 % sur sols moyens, à l'horizon) ;",
        "l'évolution des structures : 20 % d'exploitations en moins, dont la moitié des emplois est conservée par l'agrandissement."])
    para(d, "Tout cela n'est **pas** crédité aux programmes. Plus la référence est « adaptée », moins les programmes "
            "ont de mérite propre : l'intensité de l'adaptation spontanée est donc testée en sensibilité.")
    h(d, "7.2 La bibliothèque des leviers", 2)
    eff_txt = {"pilotage": "besoin V95 × (1 − 15 % × adoption)", "efficience": "conversion d'une part du parc vers le pivot : efficience ↑",
               "esquive": "maïs : V95 −15 %, Ymax −3 %, Y0 +8 % (× adoption)", "sorgho": "part du maïs remplacée par le sorgho irrigué",
               "soja": "part du maïs remplacée par le soja", "sols": "Y0 +6 %, V95 −4 % (× adoption)",
               "retenue": "volume stocké ajouté à l'offre (× fiabilité), part substituée retirée du milieu",
               "reut": "volume d'eaux usées traitées ajouté à l'offre", "fuites_aep": "prélèvement d'eau potable réduit",
               "tarification": "surcoût par m³ prélevé (transfert)"}
    rows = []
    for l in D["leviers"]:
        c = l.get("couts") or {}
        cout = ", ".join(f"{k.replace('_', ' ')} {n(v, 2) if isinstance(v, float) and v < 10 else n(v)}" for k, v in c.items()) or "aucun"
        rows.append([l["libelle"], eff_txt.get(l["id"], ""), cout])
    tableau(d, ["Levier", "Effet dans le modèle", "Coûts (référence)"], rows, [5.4, 6.2, 4.8], taille=8.5)
    fbox(d, "un exemple de transformation : le pilotage", [
        "=V95_avec levier = V95 × (1 − r × a)",
        "r : réduction du besoin permise par le levier (15 %) ; a : taux d'adoption dans le scénario. Le même principe "
        "s'applique aux autres leviers agronomiques, sur Y0, Ymax ou V95."])
    para(d, "Chaque levier a aussi un **rythme de déploiement** (nombre d'années pour atteindre son plein effet) : les "
            "bénéfices montent en ligne droite pendant cette période (« rampe »).")
    h(d, "7.3 Les quatre programmes comparés", 2)
    rows = []
    for sid in ("S1", "S2", "S3", "S4"):
        sc = R["sc"][sid]
        lv = ", ".join(D_l["libelle"].split(" (")[0] for D_l in D["leviers"] if D_l["id"] in (sc.get("leviers") or {}))
        rows.append([sid, sc["nom"], N_c(lv)])
    tableau(d, ["", "Scénario", "Leviers"], rows, [1, 4, 11.4])
    para(d, "S4 traduit le programme d'actions adopté (PTGA 2020, 32 actions) : les actions qui correspondent à un levier "
            "du moteur deviennent ce levier (pilotage, fuites d'eau potable) ; les autres entrent par leur coût (moyenne des "
            "hypothèses basse et haute du livrable, aides plafonnées à 80 %) et par leur effet annoncé sur le déficit au "
            "point nodal. Leurs bénéfices non marchands ne sont pas monétarisés.")

    # ================================================================ 8
    saut(d)
    h(d, "8. L'évaluation économique : le cœur du calcul")
    bref(d, ["Pour chaque année de 2027 à 2066, on calcule l'**écart** entre le programme et la référence : ce que la "
             "société gagne (valeur ajoutée en plus), moins ce qu'elle dépense (investissements, entretien des ouvrages).",
             "On ramène ensuite tous ces écarts à leur **valeur d'aujourd'hui** (actualisation) et on les additionne : "
             "c'est la **valeur actuelle nette (VAN)**. Positive : le programme crée plus de richesse qu'il n'en coûte."])

    h(d, "8.1 Le bénéfice annuel pour la société", 2)
    fbox(d, "bénéfice économique de l'année t", [
        "=B_t = ΔVA agricole + Δtransferts d'eau + ΔVA des filières − entretien des ouvrages − Δrenouvellement du matériel d'irrigation",
        "Δ = (valeur avec programme) − (valeur de la référence), en moyenne pluriannuelle des années types.",
        "Les **transferts d'eau** (redevances, tarifs, surcoût de tarification) sont rajoutés car ils ont été retirés de la "
        "VA agricole alors qu'ils ne sont pas un coût pour la société. Les **aides** ne sont pas dans la VA : ce sont aussi "
        "des transferts. L'entretien des leviers à la charge des exploitants est déjà dans leur VA ; seul celui des "
        "ouvrages collectifs (retenue, REUT, réseaux) est retiré ici."])
    expert(d, [
        ("Pourquoi la valeur ajoutée et pas le revenu ou le surplus ?",
         "La VA mesure la richesse créée par l'activité, quel que soit qui la reçoit ; le revenu de l'exploitant n'en est "
         "qu'une part et dépend des aides, des fermages et des emprunts, qui sont des transferts. C'est la convention du "
         "guide INRAE. Avec des prix fixes, la variation de VA est la variation de surplus du producteur net des "
         "consommations intermédiaires ; il n'y a pas de surplus du consommateur à compter (pas d'effet prix)."),
        ("Le travail familial libéré par certains leviers n'a-t-il pas une valeur ?",
         "Si, mais la VA rémunère déjà le travail : compter en plus le temps libéré serait un double compte dans le cadre "
         "du guide (p. 71). Il est donc à 0 % par défaut, et valorisé à 100 % en test de sensibilité.")])

    h(d, "8.2 Une chronique année par année", 2)
    para(d, "Le climat et la référence évoluent : le bénéfice d'un programme n'est pas le même en 2030 et en 2060. "
            "L'outil simule le programme et la référence à quelques **années ancres** (2026, 2040, 2050, 2070) et "
            "interpole en ligne droite entre elles ; après la dernière ancre, la valeur est conservée.")
    exemple(d, "la chronique de S2 (transformation agricole)", [
        "Bénéfice annuel B_t aux ancres : " + " ; ".join(f"{a['annee']} : {m(a['eco'], 2)} M€" for a in ch2["ancres"]) + ".",
        "Le levier le plus lent de S2 (sols) met 10 ans à se déployer : en année 1 on ne compte que 1/10 du bénéfice, en "
        f"année 2 deux dixièmes, etc. Flux des premières années (M€) : "
        + ", ".join(m(v, 2) for v in ev["S2"]["flux_net_eco"][:11]) + "."])

    h(d, "8.3 Les investissements et leurs renouvellements", 2)
    para(d, "Un investissement est compté l'année où il est fait (année zéro), puis **renouvelé** à la fin de sa durée de "
            "vie (pilotage tous les 7 ans, matériel tous les 15 à 25 ans, retenue 40 ans). Les investissements "
            f"d'infrastructure sont majorés de **{n(hyp.get('majoration_erc_pct', 0))} %** pour la séquence éviter-réduire-"
            "compenser (guide p. 69-70, pourcentage à définir localement ; testé entre 5 % et 16 %, le cas de Sivens). "
            "Sur l'analyse de long terme, aucune valeur résiduelle n'est comptée en fin de période (guide p. 68-69).")

    h(d, "8.4 L'actualisation et la VAN", 2)
    para(d, "Un euro dans 20 ans vaut moins qu'un euro aujourd'hui : on préfère le présent, et l'argent d'aujourd'hui "
            "pourrait être placé ou utilisé ailleurs. Le **taux d'actualisation** traduit cette préférence.")
    image(d, F["actualisation"], 13.5, "Figure 4 – Valeur aujourd'hui d'un euro reçu plus tard.")
    fbox(d, "valeur actuelle nette économique", [
        "=F_0 = − I_0        F_t = ρ(t) × B_t − I_t   (t = 1 … N)",
        "=VAN = Σ_{t=0}^{N}  F_t / (1 + r)^t",
        f"r = {pc(ctx['taux_actualisation_collectif'], 1)} (taux de référence de l'évaluation publique) ; N = {n(ctx['duree_analyse'])} ans "
        f"(année zéro {ctx['annee_zero']}) ; I_t : investissements et renouvellements de l'année ; ρ(t) = min(1, t / durée de "
        "déploiement) : la rampe de montée en charge.",
        "**TRI** (taux de rentabilité interne) : le taux r qui annule la VAN. **Délai de retour** : première année où le "
        "cumul actualisé des flux devient positif."])
    image(d, F["chronique"], 15, "Figure 5 – S2 : flux nets annuels et cumul actualisé (la dernière valeur du cumul est la VAN).")
    exemple(d, "S2", [f"VAN économique de S2 = **{m(ev['S2']['van_eco'])} M€**. S2 n'a pas d'investissement (ses leviers "
                      "sont des changements de pratiques, avec un coût annuel pour les couverts de sol) : tous ses flux sont "
                      "positifs dès la première année, le TRI n'existe donc pas (il faudrait un flux négatif) et le délai "
                      f"de retour est d'{n(ev['S2']['retour_eco'])} an."])
    expert(d, [
        ("Pourquoi 2,5 % ?",
         "C'est le taux du registre des hypothèses, repris des recommandations publiques françaises pour l'évaluation "
         "socio-économique (France Stratégie). Il est discutable comme tout taux ; l'analyse de sensibilité le fait varier "
         "de 2 % à 4,5 %. Un taux bas favorise les programmes dont les bénéfices sont lointains (retenue, sols)."),
        ("Et la valeur résiduelle des ouvrages ?",
         "Non comptée sur l'analyse de 40 ans, comme le recommande le guide (ni valeur résiduelle ni coûts de "
         "déconstruction). Elle est comptée seulement dans les cadres « programme sur 5 ou 10 ans », sinon un ouvrage de 40 "
         "ans serait imputé à 5 ans de bénéfices."),
        ("Le risque est-il dans le taux ?",
         "Non : le taux est sans prime de risque. Le risque est traité à part (années types, sensibilité, Monte-Carlo, "
         "chapitre 9).")])

    h(d, "8.5 Le point de vue des irrigants (analyse financière)", 2)
    para(d, "La même logique est appliquée à la trésorerie des irrigants, avec leurs propres conventions : un taux plus "
            "élevé (coût de leur argent, risque), une durée plus courte, leurs seuls investissements, nets des aides.")
    fbox(d, "VAN des irrigants (flux nets de trésorerie actualisés, FNTA)", [
        "=F^p_t = ρ(t) × [ΔEBE des irrigants − Δannuités du matériel d'irrigation] − I^p_t × (1 − taux d'aide)",
        "=VAN_irrigants = Σ_{t=0}^{20} F^p_t / (1,06)^t",
        "Seuls les types irrigants (aujourd'hui ou dans le scénario) et les investissements portés par les exploitants comptent.",
        "**Aide d'équilibre** : le taux d'aide uniforme qui rendrait la VAN des irrigants nulle :",
        "=s* = 1 − G / I     G = Σ ρ(t) ΔEBE_t / (1,06)^t ;  I = Σ I^p_t / (1,06)^t (investissements bruts)",
        "s* = 0 si les gains couvrent déjà les investissements ; non défini si les gains sont nuls ou négatifs."])
    exemple(d, "S3 (stockage ciblé)", [
        f"VAN des irrigants de S3 : {m(ev['S3']['van_privee'])} M€ avec les aides prévues. Pour que les irrigants rentrent "
        f"dans leurs frais sur leurs propres investissements, il faudrait une aide de **{pc(ev['S3']['aide_equilibre_irrigants'])}**."])

    h(d, "8.6 Le coût pour les finances publiques", 2)
    fbox(d, "coût public actualisé", [
        "=Coût public = Σ_t aides à l'investissement_t / (1 + r)^t + Σ_t ρ(t) × aides au fonctionnement / (1 + r)^t",
        "Les aides sont versées à chaque investissement et renouvellement ; même taux que l'analyse économique."])
    para(d, f"Exemple : le coût public de S2 ({m(ev['S2']['cout_public'])} M€) vient entièrement de l'aide de 50 % aux "
            "couverts de sol, versée chaque année pendant 40 ans. Le coût public n'est pas retranché une deuxième fois de "
            "la VAN économique : pour la société, une aide est un transfert, le coût réel est la dépense qu'elle finance.")

    h(d, "8.7 Coût-efficacité et récupération des coûts", 2)
    fbox(d, "coût par m³ gagné", [
        "=a(r, n) = r (1 + r)^n / ((1 + r)^n − 1)        (facteur d'annuité)",
        "=Coût annuel = Σ_leviers  investissement × a(r, durée de vie) + entretien annuel",
        "=Coût par m³ = Coût annuel / (baisse du besoin V95 + économies d'eau potable + volume mobilisé par retenue ou REUT)",
        "Calculé en année médiane. Chaque levier est aussi évalué seul face à la référence."])
    fbox(d, "récupération des coûts d'un ouvrage (retenue, REUT)", [
        "=Taux de fonctionnement = recettes des usagers / entretien",
        "=Taux complet = recettes / (entretien + annuité de la part non subventionnée)",
        "=Tarif d'équilibre complet = (entretien + annuité non subventionnée) / volume livré"])
    if rec3:
        exemple(d, "la retenue de S3", [
            f"Recettes {n(rec3['recettes'] / 1e3)} k€/an pour {n(rec3['volume_livre'] / 1e6, 2)} Mm³ livrés à {n(rec3['tarif'], 2)} €/m³ ; "
            f"entretien {n(rec3['om'] / 1e3)} k€/an ; annuité de la part non subventionnée {n(rec3['ccf_non_subventionnee'] / 1e3)} k€/an.",
            f"Taux de fonctionnement {pc(rec3['taux_fonctionnement'])} ; taux complet **{pc(rec3['taux_complet'])}** ; tarif "
            f"d'équilibre complet {n(rec3['tarif_equilibre_complet'], 3)} €/m³."])

    h(d, "8.8 Qui gagne, qui perd : l'équité", 2)
    fbox(d, "dispersion des écarts de revenu", [
        "=e_type = (revenu avec programme − revenu de la référence) / produit brut de la référence × 100",
        "=Équité = écart-type des e_type, pondéré par le nombre d'exploitations",
        "Le produit brut sert de base (plutôt que le revenu, qui peut être proche de zéro)."])

    # ================================================================ 9
    saut(d)
    h(d, "9. Le risque et la robustesse des résultats")
    bref(d, ["Presque toutes les hypothèses sont incertaines. Plutôt que de donner un chiffre unique, l'outil montre "
             "**comment la VAN bouge** quand on change les hypothèses : une à une, toutes ensemble, au hasard, et sans "
             "changement climatique."])
    h(d, "9.1 Une hypothèse à la fois (diagramme en tornade)", 2)
    para(d, "Chaque hypothèse est mise à sa borne basse puis haute, les autres restant à leur valeur centrale. Les barres "
            "les plus longues désignent les hypothèses qui comptent le plus.")
    image(d, F["tornade"], 14, "Figure 6 – Sensibilité de la VAN économique de S2.")
    if p_zero:
        exemple(d, "le prix du maïs et S2", [
            f"S2 remplace du maïs par du sorgho et du soja. Si le prix du maïs monte, ce remplacement devient moins "
            f"intéressant : la VAN de S2 **baisse** quand le prix du maïs monte, et s'annule vers **{n(p_zero)} €/t** "
            f"(contre {n(R['prix']['base'])} €/t retenus, soit +{pc(p_zero / R['prix']['base'] - 1)}). C'est le point le plus fragile de S2."])
    h(d, "9.2 Toutes les hypothèses ensemble : pessimiste et optimiste", 2)
    para(d, "Le scénario pessimiste réunit, pour chaque hypothèse incertaine du registre, la borne qui fait baisser la VAN ; "
            "l'optimiste, celle qui la fait monter. C'est un encadrement volontairement large : il est peu probable que tout "
            "aille mal (ou bien) en même temps.")
    if enc2:
        exemple(d, "S2", [f"VAN économique : pessimiste **{m(enc2['pessimiste']['van_eco'])} M€**, centrale "
                          f"{m(enc2['moyen']['van_eco'])} M€, optimiste {m(enc2['optimiste']['van_eco'])} M€."])
    h(d, "9.3 Au hasard : le Monte-Carlo", 2)
    fbox(d, "tirages de Monte-Carlo", [
        "Pour chaque tirage k, chaque hypothèse incertaine h est tirée dans une **loi triangulaire** (min, valeur retenue, max) :",
        "=x_h^(k) ~ Triangulaire(min_h, mode_h, max_h)      VAN^(k) = VAN(x^(k))",
        "=P(VAN > 0) ≈ (nombre de tirages où VAN > 0) / K",
        "On lit aussi la médiane et les déciles (10 % et 90 %). Les conventions (taux, durées, seuils) ne sont pas tirées : "
        "ce sont des choix, pas des incertitudes."])
    if mc2:
        image(d, F["mc"], 15, f"Figure 7 – Distribution des VAN sur {mc2['n']} tirages (S2 et S4).")
        exemple(d, "S2 et S4", [
            f"S2 : VAN économique positive dans **{pc(mc2['van_eco']['prob_positive'])}** des tirages (médiane "
            f"{m(mc2['van_eco']['p50'])} M€, 1 chance sur 10 sous {m(mc2['van_eco']['p10'])} M€).",
            (f"S4 : VAN économique positive dans **{pc(mc4['van_eco']['prob_positive'])}** des tirages (médiane "
             f"{m(mc4['van_eco']['p50'])} M€). Normal : ses bénéfices principaux (débit de la Garonne) ne sont pas monétarisés." if mc4 else "")])
    expert(d, [
        ("Vos tirages sont indépendants : or les prix agricoles sont corrélés entre eux.",
         "Exact, et signalé comme limite : tirer le prix du maïs haut et celui du sorgho bas en même temps crée des "
         "combinaisons peu réalistes. Une matrice de corrélation (ou des tirages de trajectoires de marché complètes) "
         f"serait une amélioration. Le nombre de tirages ({mc2['n'] if mc2 else 60}) est aussi modeste : il suffit pour la "
         "probabilité d'une VAN positive à quelques points près, pas pour les queues de distribution."),
        ("Les bornes min et max viennent d'où ?",
         "Du registre des hypothèses : pour les prix, le minimum et le maximum des cinq dernières campagnes "
         "FranceAgriMer ; pour les estimations, des fourchettes à dire d'expert, marquées « à valider ».")])
    h(d, "9.4 Avec et sans changement climatique", 2)
    para(d, "Chaque programme est évalué deux fois : avec la trajectoire climatique retenue et dans un climat théorique "
            "sans changement. Un programme qui ne vaut que sous changement climatique est un pari sur le climat ; un "
            "programme bon dans les deux cas est « sans regret ».")
    image(d, F["nodal"], 13, "Figure 8 – Déficit quinquennal à Marquefave, avec et sans changement climatique.")
    tableau(d, ["Scénario", "VAN éco. avec CC (M€)", "VAN éco. sans CC (M€)", "Déficit avec CC (Mm³)", "Déficit sans CC (Mm³)"],
            [[sid, m(cr[sid]["climats"][cl_cc]["van_eco"]), m(cr[sid]["climats"][cl_scc]["van_eco"]),
              n(cr[sid]["climats"][cl_cc]["deficit"] / 1e6, 1), n(cr[sid]["climats"][cl_scc]["deficit"] / 1e6, 1)]
             for sid in ("S0", "S1", "S2", "S3", "S4")], [2, 3.6, 3.6, 3.6, 3.6])

    # ================================================================ 10
    h(d, "10. L'analyse multicritère")
    bref(d, ["L'argent ne dit pas tout. L'analyse multicritère met côte à côte **neuf critères** (économiques, sociaux, "
             "environnementaux), **sans les fusionner en une note unique** : chaque collège d'acteurs a ses propres poids."])
    tableau(d, ["Critère", "Sens", "Unité"], [[c[1], "plus = mieux" if c[2] > 0 else "moins = mieux", c[3]] for c in R["criteres"]],
            [10, 3, 3.4])
    fbox(d, "normalisation et classement par collège", [
        "=score_s,c = (x_s,c − min_c) / (max_c − min_c)   (inversé si « moins = mieux »)",
        "=note_s,collège = Σ_c w_collège,c × score_s,c / Σ_c w_collège,c",
        "Le score va de 0 (le moins bon des scénarios comparés) à 1 (le meilleur) : il dépend donc des scénarios mis en "
        "comparaison. **Non dominé** (Pareto) : aucun autre scénario n'est au moins aussi bon partout et meilleur sur un "
        "critère. **Robustesse** : nombre de collèges qui classent le scénario premier."])
    exemple(d, "résultat actuel", [
        "Classement par collège : " + " ; ".join(f"{v['libelle']} : {' > '.join(v['ordre'])}" for v in amc["classements"].values()) + ".",
        f"Scénarios non dominés : {', '.join(amc['non_domines'])}"
        + (" (aucun n'est dominé : chacun fait mieux que tous les autres sur au moins un critère, d'où l'importance des poids)"
           if len(amc['non_domines']) == len(amc['valeurs']) else "") + f". Premiers pour le plus grand nombre de collèges ({max(amc['robustesse'].values())} chacun) : "
        + ", ".join(s for s, k in amc["robustesse"].items() if k == max(amc["robustesse"].values())) + "."])
    attention(d, "Les poids des collèges sont des **valeurs d'exemple** reprises du démonstrateur ; ils doivent être "
                 "fixés par les collèges eux-mêmes. Tant que ce n'est pas fait, les classements ne sont qu'une illustration.")
    expert(d, [
        ("La normalisation min-max n'est pas neutre.",
         "C'est vrai : ajouter ou retirer un scénario change les scores des autres, et un écart minime sur un critère peut "
         "valoir autant qu'un écart énorme sur un autre. C'est pourquoi l'outil affiche toujours les valeurs brutes, ne "
         "calcule pas de note globale, et donne l'ensemble de Pareto, qui ne dépend pas des poids ni de la normalisation.")])

    # ================================================================ 11
    saut(d)
    h(d, "11. Les résultats pour Garonne Amont en une page")
    image(d, F["scenarios"], 15.5, "Figure 9 – VAN économique, VAN des irrigants et coût public par scénario.")
    rows = []
    for sid in ("S1", "S2", "S3", "S4"):
        e = ev[sid]
        rows.append([sid, R["sc"][sid]["nom"], m(e["van_eco"]), m(e["van_privee"]), m(e["cout_public"]),
                     n(e["cout_m3"], 2) if e["cout_m3"] is not None else "–", m(e["delta"]["revenu"], 2),
                     n(e["delta"]["nb_sous_seuil"]), n(cr[sid]["climats"][cl_cc]["deficit"] / 1e6, 1)])
    tableau(d, ["", "Scénario", "VAN éco. (M€)", "VAN irrig. (M€)", "Coût public (M€)", "€/m³", "Δ revenu (M€/an)",
                "Δ sous seuil", "Déficit (Mm³)"], rows, [0.9, 3.6, 1.7, 1.7, 1.7, 1.2, 1.9, 1.6, 1.6], taille=8.5)
    para(d, f"Référence S0 en 2050 : déficit {n(def0 / 1e6, 1)} Mm³, revenu {m(S0['revenu'])} M€/an, "
            f"{n(S0['nb_sous_seuil'])} exploitations sous le seuil.")
    numeros(d, [
        f"**S2 (transformation agricole)** est le seul programme à VAN économique positive ({m(ev['S2']['van_eco'])} M€), grâce au "
        "sorgho, au soja et à l'esquive ; mais ses leviers reposent sur des paramètres génériques non calés localement, et "
        "il dépend du prix du maïs. Il ne réduit pas le déficit au point nodal (l'eau économisée est réutilisée).",
        f"**S4 (programme adopté)** réduit fortement le déficit ({n(cr['S4']['climats'][cl_cc]['deficit'] / 1e6, 1)} Mm³ contre "
        f"{n(def0 / 1e6, 1)}), et le résorbe sans changement climatique, pour une VAN économique de {m(ev['S4']['van_eco'])} M€ : "
        "c'est le prix des bénéfices hydrologiques non monétarisés.",
        f"**S1 (sobriété)** et **S3 (stockage)** ont des VAN négatives ({m(ev['S1']['van_eco'])} et {m(ev['S3']['van_eco'])} M€) ; "
        f"S3 demanderait une aide de {pc(ev['S3']['aide_equilibre_irrigants'])} pour être neutre pour les irrigants.",
        "Les classements multicritères dépendent des poids : profession agricole et collectivités placent S2 en tête, "
        "associations environnementales et État placent S4 en tête."])
    image(d, F["revenus"], 15, "Figure 10 – Revenu par exploitation type : aujourd'hui, 2050 sans programme, 2050 avec S2.")

    # ================================================================ 12
    h(d, "12. Les hypothèses principales et leur statut")
    para(d, "Toutes les hypothèses sont dans un **registre** consultable dans l'outil, avec leur source et leur statut. "
            "Les principales :")
    rows = []
    for hh in D["hypotheses"]:
        if hh["cle"] in ("courbes", "typologie"):
            continue
        src = str(hh.get("source", ""))
        statut = "à valider" if ("ESTIMATION" in src or "valider" in src.lower()) else "sourcée"
        rows.append([hh.get("libelle", hh["cle"]), n(hh["valeur"], 3 if isinstance(hh["valeur"], float) and hh["valeur"] < 1 else 0)
                     + (" " + hh.get("unite", "") if hh.get("unite") else ""),
                     (src[:110] + " …") if len(src) > 110 else src, statut])
    tableau(d, ["Hypothèse", "Valeur", "Source", "Statut"], rows, [4.6, 2.2, 7.8, 1.8], taille=8)

    # ================================================================ 13
    h(d, "13. Ce que le modèle ne fait pas (limites)")
    tableau(d, ["Limite", "Conséquence", "Piste"],
            [["Courbes de réponse provisoires (CropWat)", "gains de l'irrigation approximatifs", "abaques OPTIRRIG de l'INRAE"],
             ["Assolement fixé (sauf leviers et adaptation spontanée)", "l'adaptation des exploitants au manque d'eau est sous-estimée",
              "choix d'assolement optimisé"],
             ["Trois années types, décision « parfaite » dans l'année", "risque intra-annuel et aversion au risque absents",
              "distribution complète d'années ; prime de risque"],
             ["Six types moyens", "biais d'agrégation", "typologie affinée avec le SRISE"],
             ["Pas de modèle hydrologique ; ε repris d'Eaucéa", "déficit au point nodal indicatif", "modèle de débit ou coefficient calé"],
             ["Ressource (Explore2) non représentée", "baisse des débits non prise en compte dans l'offre", "facteur de disponibilité"],
             ["Bénéfices environnementaux non monétarisés", "VAN défavorable aux programmes hydrologiques", "analyse multicritère, coût-efficacité"],
             ["Paramètres des leviers génériques", "VAN de S2 incertaine", "références locales (Arvalis, chambres)"],
             ["Monte-Carlo sans corrélations", "dispersion mal estimée", "corrélations entre prix"],
             ["Poids des collèges d'exemple", "classements multicritères illustratifs", "atelier de pondération"],
             ["Calcul par acteur (acb.py) non branché aux écrans", "pas encore de bilan détaillé par acteur", "à brancher"]],
            [5.2, 5.6, 5.6], taille=8.5)

    # ================================================================ 14
    saut(d)
    h(d, "14. Foire aux questions d'un économiste de l'irrigation")
    para(d, "Questions complémentaires à celles des encadrés orange, avec une réponse courte.")
    faq = [
        ("Votre modèle est-il calé sur des données observées ?",
         "Partiellement : les comptes des types reprennent les moyennes du RICA par orientation, et les volumes la BNPE. Il "
         "n'y a pas encore de calage formel (comparer revenus simulés et observés, ou volumes simulés et déclarés) : c'est "
         "une étape à faire avec les données du SRISE."),
        ("Les aides PAC sont-elles touchées par les scénarios ?",
         "Non : elles sont constantes et sortent de la VA. Elles comptent dans le revenu des exploitants, donc dans le seuil "
         "de revenu, mais pas dans la VAN économique."),
        ("Comment traitez-vous l'inflation ?",
         "Tout est en euros constants (prix réels) : pas d'inflation dans les flux, et un taux d'actualisation réel."),
        ("Y a-t-il un effet rebond de l'efficience ?",
         "Il est représenté en option : si les surfaces ne sont pas gelées, une part du blé passe en maïs irrigué après "
         "conversion du matériel. Par défaut, les surfaces irriguées sont gelées (condition des aides)."),
        ("Pourquoi la VAN des irrigants de S4 est-elle positive alors que la VAN économique est négative ?",
         "Parce que les coûts des actions non agricoles (ouvrages, eau potable, milieux) sont portés par d'autres acteurs, "
         "et largement subventionnés, tandis que les irrigants profitent du pilotage. C'est un transfert, pas une "
         "création de richesse."),
        ("Pourquoi le revenu de 2050 est-il si bas, même sans programme ?",
         f"Trois effets s'additionnent : climat plus sec (besoins +12 %, rendements pluviaux plus faibles), volume prélevable "
         f"réduit de {n(red, 1)} %, coûts de l'énergie en hausse. Le revenu agricole total passe de {m(A['revenu'])} à "
         f"{m(S0['revenu'])} M€/an. C'est la référence : aucun programme n'en est responsable."),
        ("Que vaut un m³ d'eau d'irrigation sur le territoire ?",
         f"La valeur marginale d'un m³ pour les irrigants contraints est de l'ordre de 0,15 à 0,25 €/m³ en 2050 (T1 : "
         f"{n(s0T1['valeur_marginale'], 2)} €/m³). Un ouvrage dont le coût complet dépasse ce niveau ne peut pas être "
         "financé par les seuls irrigants."),
        ("Pourquoi ne pas utiliser un taux d'actualisation décroissant dans le temps ?",
         "Ce serait possible (certaines recommandations le prévoient pour le très long terme) ; sur 40 ans l'écart est "
         "faible et l'analyse de sensibilité à 2 % le couvre en partie."),
        ("Les leviers sont-ils additifs ?",
         "Non : ils sont simulés ensemble, donc leurs interactions sont prises en compte (par exemple, le pilotage réduit "
         "le besoin d'une surface de maïs que le sorgho a déjà réduite). C'est pourquoi la somme des VAN par levier "
         "(évalués seuls) n'est pas égale à la VAN du scénario."),
    ]
    for q, r in faq:
        para(d, f"**{q}**")
        para(d, r)

    # ================================================================ Annexes
    saut(d)
    h(d, "Annexe A – Fiche des formules")
    tableau(d, ["Grandeur", "Formule"],
            [["Volume prélevé", "V_apporté (mm) × 10 × ha / efficience"],
             ["Courbe de réponse", "Y(V) linéaire par morceaux sur l'enveloppe concave des stratégies ; secours : Y0 + (Ymax − Y0)(1 − e^(−ln20·V/V95))"],
             ["Valeur nette d'une tranche", "p × ΔY / (Δv × 10 / e) − c"],
             ["Facteur progressif", "f(x, fh) = 1 + (x − 1) × fh"],
             ["Moyenne pluriannuelle", "X̄ = 0,8 X_méd + 0,1 X_1/5 + 0,1 X_1/10"],
             ["Marge brute", "Produit − charges opérationnelles − coût variable de l'eau"],
             ["EBE", "MB + aides − charges de structure − coûts fixes d'irrigation − charges des leviers"],
             ["Revenu disponible", "EBE − annuités (RICA, matériel d'irrigation, leviers nets d'aides)"],
             ["Valeur ajoutée", "Produit − consommations intermédiaires (hors aides)"],
             ["Part sous le seuil", "Φ((seuil − revenu) / (d × EBE))"],
             ["Offre en eau", "VP × (1 − réduction) × disponibilité + retenue × fiabilité + REUT"],
             ["Bénéfice annuel", "ΔVA + Δtransferts + ΔVA filières − entretien ouvrages − Δrenouvellement"],
             ["VAN économique", "Σ_{t=0}^{40} [ρ(t) B_t − I_t] / 1,025^t"],
             ["VAN irrigants", "Σ_{t=0}^{20} [ρ(t)(ΔEBE − Δannuités) − I^p_t(1 − aide)] / 1,06^t"],
             ["Aide d'équilibre", "s* = 1 − G / I"],
             ["Annuité", "a(r, n) = r(1 + r)^n / ((1 + r)^n − 1)"],
             ["Coût par m³", "Σ (I × a(r, n) + entretien) / volume gagné"],
             ["Déficit au point nodal", "déficit de référence − ε × Δprélèvement agricole (1/5) − effets des actions"],
             ["Score multicritère", "(x − min) / (max − min), note = Σ w × score / Σ w"]],
            [4.2, 12.2], taille=9)

    h(d, "Annexe B – Glossaire")
    gl = [("Abaque", "Tableau de résultats de simulation (rendement selon l'eau apportée) pour toutes les combinaisons de culture, sol, région, année, climat."),
          ("Actualisation", "Conversion d'un montant futur en valeur d'aujourd'hui, avec un taux d'actualisation."),
          ("Année zéro", f"Année de mise en œuvre commune à tous les scénarios ({ctx['annee_zero']})."),
          ("AUP", "Autorisation unique de prélèvement, délivrée à l'organisme unique de gestion collective (OUGC)."),
          ("DOE", "Débit objectif d'étiage : débit à respecter au point nodal 4 années sur 5."),
          ("EBE", "Excédent brut d'exploitation : ce qui reste avant remboursement des emprunts et rémunération de l'exploitant."),
          ("Efficience", "Part de l'eau prélevée qui arrive réellement à la plante."),
          ("FNTA", "Flux nets de trésorerie actualisés : la VAN vue par les irrigants."),
          ("PRA", "Petite région agricole (découpage statistique de l'Agreste)."),
          ("RICA", "Réseau d'information comptable agricole : comptes moyens d'exploitations par orientation."),
          ("Rampe", "Montée progressive de l'effet d'un levier pendant son déploiement."),
          ("Référence (S0)", "Scénario sans programme : ce qui se passe de toute façon."),
          ("TRI", "Taux de rentabilité interne : taux d'actualisation qui annule la VAN."),
          ("Transfert", "Paiement d'un acteur à un autre (aide, redevance, tarif) : ni gain ni perte pour la société."),
          ("V95", "Volume d'irrigation donnant 95 % du gain de rendement maximal ; mesure du besoin."),
          ("Valeur ajoutée", "Richesse créée : production moins consommations intermédiaires."),
          ("Valeur marginale de l'eau", "Gain apporté par un m³ supplémentaire."),
          ("VAN", "Valeur actuelle nette : somme actualisée des gains moins des coûts.")]
    tableau(d, ["Terme", "Définition"], [[f"**{a}**", b] for a, b in gl], [3.4, 13], taille=9)

    h(d, "Annexe C – Ordres de grandeur utiles")
    tableau(d, ["Repère", "Valeur"],
            [["1 mm sur 1 ha", "10 m³"],
             ["1 Mm³", "1 million de m³ = 100 mm sur 1 000 ha"],
             ["Débit de 1 m³/s pendant 1 jour", "86 400 m³"],
             [f"Prélèvement agricole actuel (périmètre)", f"{n(A['preleve_agri'] / 1e6, 2)} Mm³ ; besoin au V95 {n(A['besoin_v95'] / 1e6, 1)} Mm³"],
             ["Valeur d'1 € dans 20 ans", "0,61 € à 2,5 % ; 0,31 € à 6 %"],
             ["Valeur d'1 € par an pendant 40 ans", f"{n(sum(1 / 1.025 ** t for t in range(1, 41)), 1)} € à 2,5 %"],
             ["Exploitations du territoire", f"{n(sum(t['nombre'] for t in D['types']))}, dont {n(sum(t['nombre'] for t in D['types'] if t['irrigue']))} irrigantes"]],
            [7, 9.4])

    d.save(SORTIE)
    print(SORTIE)


def N_c(t):
    return t if len(t) < 160 else t[:157].rsplit(" ", 1)[0] + " …"


if __name__ == "__main__":
    main()
