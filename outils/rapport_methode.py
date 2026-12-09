# -*- coding: utf-8 -*-
"""
Rapport méthodologique de TERRITEAU (PDF) : hypothèses, chaîne de données, équations, contrôles, limites
======================================================================================================
Les tableaux (hypothèses, types, cultures, leviers, résultats) sont relus dans les données et recalculés par le
moteur à chaque génération : le rapport suit l'état du modèle.

    python outils/rapport_methode.py [chemin_du_pdf]
"""
from __future__ import annotations

import datetime as dt
import json
import os
import sys
from xml.sax.saxutils import escape

ICI = os.path.dirname(os.path.abspath(__file__))
RACINE = os.path.dirname(ICI)
DON = os.path.join(RACINE, "donnees")
sys.path.insert(0, RACINE)

from reportlab.lib import colors  # noqa: E402
from reportlab.lib.enums import TA_JUSTIFY  # noqa: E402
from reportlab.lib.pagesizes import A4  # noqa: E402
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet  # noqa: E402
from reportlab.lib.units import cm  # noqa: E402
from reportlab.pdfbase import pdfmetrics  # noqa: E402
from reportlab.pdfbase.ttfonts import TTFont  # noqa: E402
from reportlab.platypus import (KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table,  # noqa: E402
                                TableStyle)
from reportlab.platypus.tableofcontents import TableOfContents  # noqa: E402

F = "C:/Windows/Fonts/"
pdfmetrics.registerFont(TTFont("DV", F + "DejaVuSans.ttf"))
pdfmetrics.registerFont(TTFont("DVB", F + "DejaVuSans-Bold.ttf"))
pdfmetrics.registerFont(TTFont("DVI", F + "DejaVuSans-Oblique.ttf"))
pdfmetrics.registerFont(TTFont("DVBI", F + "DejaVuSans-BoldOblique.ttf"))
from reportlab.pdfbase.pdfmetrics import registerFontFamily  # noqa: E402
registerFontFamily("DV", normal="DV", bold="DVB", italic="DVI", boldItalic="DVBI")

BLEU = colors.HexColor("#000091")
GRIS = colors.HexColor("#f0efec")
ss = getSampleStyleSheet()
S = {
    "corps": ParagraphStyle("corps", parent=ss["Normal"], fontName="DV", fontSize=9.2, leading=13, alignment=TA_JUSTIFY, spaceAfter=5),
    "puce": ParagraphStyle("puce", parent=ss["Normal"], fontName="DV", fontSize=9.2, leading=13, leftIndent=14, bulletIndent=4, spaceAfter=2),
    "h1": ParagraphStyle("h1", parent=ss["Heading1"], fontName="DVB", fontSize=15, leading=19, textColor=BLEU, spaceBefore=6, spaceAfter=8, keepWithNext=1),
    "h2": ParagraphStyle("h2", parent=ss["Heading2"], fontName="DVB", fontSize=11.5, leading=15, textColor=BLEU, spaceBefore=8, spaceAfter=4, keepWithNext=1),
    "h3": ParagraphStyle("h3", parent=ss["Heading3"], fontName="DVB", fontSize=9.8, leading=13, spaceBefore=6, spaceAfter=3, keepWithNext=1),
    "eq": ParagraphStyle("eq", parent=ss["Normal"], fontName="DV", fontSize=9.2, leading=14, leftIndent=18, spaceBefore=3, spaceAfter=6,
                         backColor=colors.HexColor("#f6f6fb"), borderPadding=(4, 6, 4, 6)),
    "note": ParagraphStyle("note", parent=ss["Normal"], fontName="DVI", fontSize=8.2, leading=11, textColor=colors.HexColor("#444444"), spaceAfter=6),
    "cell": ParagraphStyle("cell", parent=ss["Normal"], fontName="DV", fontSize=7.2, leading=9),
    "cellb": ParagraphStyle("cellb", parent=ss["Normal"], fontName="DVB", fontSize=7.2, leading=9, textColor=colors.white),
    "toc": ParagraphStyle("toc", parent=ss["Heading1"], fontName="DVB", fontSize=15, leading=19, textColor=BLEU, spaceAfter=8),
    "titre": ParagraphStyle("titre", parent=ss["Title"], fontName="DVB", fontSize=22, leading=28, textColor=BLEU),
    "sous": ParagraphStyle("sous", parent=ss["Normal"], fontName="DV", fontSize=12, leading=17),
    "alerte": ParagraphStyle("alerte", parent=ss["Normal"], fontName="DV", fontSize=9, leading=12.5, backColor=colors.HexColor("#fbebeb"),
                             borderPadding=(5, 6, 5, 6), spaceBefore=4, spaceAfter=8),
}


class Doc(SimpleDocTemplate):
    def afterFlowable(self, f):
        if isinstance(f, Paragraph) and f.style.name in ("h1", "h2"):
            niveau = 0 if f.style.name == "h1" else 1
            texte = f.getPlainText()
            cle = f"s{id(f)}"
            self.canv.bookmarkPage(cle)
            self.canv.addOutlineEntry(texte, cle, level=niveau, closed=niveau > 0)
            self.notify("TOCEntry", (niveau, texte, self.page, cle))


E: list = []


def h1(t): E.append(Paragraph(t, S["h1"]))
def h2(t): E.append(Paragraph(t, S["h2"]))
def h3(t): E.append(Paragraph(t, S["h3"]))
def p(t): E.append(Paragraph(t, S["corps"]))
def eq(t): E.append(Paragraph(t, S["eq"]))
def note(t): E.append(Paragraph(t, S["note"]))
def alerte(t): E.append(Paragraph(t, S["alerte"]))


def puces(items):
    for x in items:
        E.append(Paragraph(x, S["puce"], bulletText="•"))
    E.append(Spacer(1, 4))


def c(x):
    return Paragraph(escape(str(x)) if not isinstance(x, Paragraph) else x, S["cell"]) if not isinstance(x, Paragraph) else x


def tableau(entete, lignes, largeurs, titre=None):

    data = [[Paragraph(escape(h), S["cellb"]) for h in entete]] + [[c(v) for v in l] for l in lignes]
    t = Table(data, colWidths=[w * cm for w in largeurs], repeatRows=1)
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), BLEU), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                           ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#bbbbbb")),
                           ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, GRIS]),
                           ("LEFTPADDING", (0, 0), (-1, -1), 3), ("RIGHTPADDING", (0, 0), (-1, -1), 3)]))
    if titre:
        E.append(Paragraph(f"<b>{titre}</b>", S["note"]))
    E.append(t)
    E.append(Spacer(1, 8))


def n(x, d=0):
    if x is None:
        return "–"
    s = f"{x:,.{d}f}".replace(",", " ").replace(".", ",")
    return s


def kv(d):
    """Dictionnaire lisible : « clé = valeur ; … » ; vide → « – »."""
    if not d:
        return "–"
    def v(x):
        if isinstance(x, dict):
            return "(" + ", ".join(f"{a} {v(b)}" for a, b in x.items()) + ")"
        if isinstance(x, bool):
            return "oui" if x else "non"
        if isinstance(x, list):
            return ", ".join(map(str, x))
        return str(x).replace(".", ",") if isinstance(x, float) else str(x)
    return " ; ".join(f"{a} = {v(b)}" for a, b in d.items())


def lire(f):
    with open(f, encoding="utf-8") as h:
        return json.load(h)


# ---------------------------------------------------------------------------------------------------------------------
def construire(sortie):
    from moteur import scenario as SC, service
    D = SC.charger_donnees("garonne_amont")
    etat = lire(os.path.join(RACINE, "etat", "projet_garonne_amont.json"))
    calc = service.calculer(D, etat)
    H = {h["cle"]: h for h in D["hypotheses"]}
    act = calc["actuel"]
    aujourd = dt.date.today().strftime("%d/%m/%Y")

    # ---------------------------------------------------------------- page de titre
    E.append(Spacer(1, 3 * cm))
    E.append(Paragraph("TERRITEAU", S["titre"]))
    E.append(Paragraph("Rapport méthodologique : hypothèses, chaîne de données, équations et contrôles", S["sous"]))
    E.append(Spacer(1, 0.6 * cm))
    E.append(Paragraph("Analyse économique et financière des projets de territoire pour la gestion de l'eau (PTGE) "
                       "selon le guide INRAE (Loubier, Garin, Hassenforder, Lejars, 2019). Cas d'application : PTGE Garonne Amont "
                       "(PTGE05009) ; second territoire ouvert : PTGE Isle (PTGE05012).", S["corps"]))
    E.append(Spacer(1, 0.4 * cm))
    E.append(Paragraph(f"Version du {aujourd}. Document de travail destiné à la relecture scientifique (UMR G-EAU). "
                       "Les tableaux sont produits automatiquement à partir des fichiers de données et du moteur de calcul "
                       "(outils/rapport_methode.py) : chaque valeur citée est celle qu'utilise le modèle à cette date.", S["note"]))
    E.append(Spacer(1, 0.6 * cm))
    alerte("<b>Statut des résultats.</b> Le modèle est un prototype. Une partie des hypothèses sont des estimations ou des "
           "valeurs génériques à remplacer (registre en annexe, colonne « statut »). Les chiffres de ce rapport servent à "
           "vérifier la méthode, pas à décider : aucune conclusion sur les scénarios ne doit en être tirée avant la "
           "validation des hypothèses signalées et le remplacement des abaques CropWat par les abaques OPTIRRIG.")
    E.append(PageBreak())
    toc = TableOfContents()
    toc.levelStyles = [ParagraphStyle("t0", fontName="DVB", fontSize=9.5, leading=13, leftIndent=0),
                       ParagraphStyle("t1", fontName="DV", fontSize=8.5, leading=11, leftIndent=14)]
    E.append(Paragraph("Sommaire", S["toc"]))
    E.append(toc)
    E.append(PageBreak())

    # ---------------------------------------------------------------- 1
    h1("1. Objet, cadre et principes")
    h2("1.1 Ce que calcule TERRITEAU")
    p("TERRITEAU applique la démarche du guide INRAE (2019) à un PTGE : il compare des scénarios d'actions à un scénario "
      "de référence « sans nouveau programme », sur un horizon long (40 ans, horizon de simulation 2050), et en tire une "
      "analyse coûts-bénéfices pour la collectivité (VAN économique), une analyse financière pour les irrigants (VAN "
      "financière, ou flux net de trésorerie actualisé, FNTA), une analyse coût-efficacité (€ par m³ gagné), une analyse "
      "distributive (par type d'exploitation, sous-bassin et acteur) et une analyse multicritère.")
    p("Le cœur du modèle est un <b>modèle de simulation</b> (et non d'optimisation, comme le recommande le guide p. 70) : "
      "des exploitations types reçoivent un volume d'eau, le répartissent entre leurs cultures irriguées selon une règle "
      "explicite, et en tirent rendements, produit, charges, excédent brut d'exploitation (EBE), revenu et valeur ajoutée "
      "(VA). Le calcul est mené pour trois années types pondérées (médiane, sèche 1 sur 5, sèche 1 sur 10), à l'année zéro "
      "et à plusieurs horizons, puis agrégé au territoire.")
    h2("1.2 Principes de construction")
    puces([
        "<b>Différentiel avec / sans projet</b> : tous les indicateurs économiques sont des écarts entre un scénario et la "
        "référence, à hypothèses de contexte identiques (climat, prix, intrants, structures).",
        "<b>Traçabilité</b> : chaque paramètre est une entrée du registre des hypothèses, avec valeur, unité, source, statut "
        "(locale, nationale, estimation, à remplacer), bornes basse et haute et niveau de confiance. Les valeurs modifiées "
        "par l'animateur ou le bureau d'études sont journalisées.",
        "<b>Données publiques d'abord</b> : la chaîne n'utilise que des données ouvertes (Sandre, BNPE, RPG, RA 2020, RICA, "
        "SAA, Hub'Eau, ERA5, DRIAS, FranceAgriMer) et les livrables publiés du PTGE. Les études antérieures du territoire "
        "(Eaucéa 2020 pour Garonne Amont) ne servent qu'à comparer après coup.",
        "<b>Une valeur absente vaut « à renseigner », jamais zéro</b> dans l'interface.",
        "<b>Séparation des transferts et des coûts réels</b> : redevances, tarifs d'eau et aides sont des transferts entre "
        "acteurs ; ils comptent dans les comptes privés, pas dans le bilan collectif.",
    ])
    h2("1.3 Organisation du code et reproductibilité")
    p("Application Flask ; moteur de calcul en Python pur (dossier <i>moteur/</i>) ; scripts de construction des données "
      "(dossier <i>outils/</i>, Python et R) ; données dans <i>donnees/</i> ; registre du projet dans <i>etat/</i> ou dans Grist. "
      "Le même état du registre donne toujours les mêmes résultats (calcul déterministe, cache par empreinte des "
      "hypothèses). Les calculs de Monte-Carlo utilisent une graine fixe.")
    tableau(["Module", "Rôle"], [
        ["moteur/scenario.py", "Contexte, préparation des types, offre en eau, simulation par année type, agrégation, VAN, FNTA, coût-efficacité, subvention d'équilibre"],
        ["moteur/exploitation.py", "Allocation de l'eau entre cultures, compte de résultat, bilan de l'eau d'une exploitation"],
        ["moteur/courbes.py", "Courbes volume-rendement (abaques par stratégie, rendements relatifs × Ymax, repli à 3 points)"],
        ["moteur/repartition.py", "Règles de répartition du volume entre types ; indicateurs d'équité"],
        ["moteur/financier.py", "Coût complet de l'irrigation (référentiel app_cout_irrigation_v3) : énergie, redevance, matériel, accès"],
        ["moteur/programme.py", "Programme d'actions adopté, déficit au point nodal et son efficience"],
        ["moteur/acb.py", "Fonctions génériques : VAN, FNTA, annuité d'emprunt, cas souhaitable / rentable"],
        ["moteur/risques.py", "Scénarios optimiste / pessimiste et Monte-Carlo"],
        ["moteur/amc.py, qualitatif.py", "Analyse multicritère par collège ; grille des effets non monétarisés"],
        ["moteur/reconciliation.py, elevage.py", "Comparaison simulé / déclaré (BNPE) ; eau d'abreuvement"],
        ["outils/*.py, *.R", "Chaîne de données : périmètre, BNPE, RPG, RA 2020, climat, CropWat, abaques, typologie, territoire"],
    ], [4.5, 12.5])

    # ---------------------------------------------------------------- 2
    h1("2. Chaîne de données")
    p("La chaîne est la même pour tout PTGE ; ce qui est propre à un territoire (sous-bassins, OUGC et volumes prélevables, "
      "règles d'affectation de la typologie, noms des types, enjeux) est dans <i>donnees/configurations/&lt;id&gt;.json</i>. "
      "Le tableau suit l'ordre d'exécution.")
    tableau(["Étape", "Script", "Source", "Produit et traitement"], [
        ["Périmètre", "construire_perimetre.py", "Sandre : zones hydrographiques BD Carthage 2017, périmètres de gestion collective (PGC), communes 2025",
         "Périmètre strict = union des zones hydrographiques des sous-secteurs listés ; élargi = + PGC ; sous-bassins = sous-secteurs ; part de chaque commune dans le périmètre (seuil 1 %)"],
        ["Prélèvements 2018", "recuperer_bnpe.py", "BNPE, synthèse communale OFB 2018 (WFS)", "Volumes par usage (irrigation, AEP, industrie, canaux) rattachés à la commune de l'ouvrage, sommés par sous-bassin"],
        ["Prélèvements annuels", "recuperer_bnpe_hubeau.py", "API Hub'Eau « prélèvements » (BNPE), usage IRR", "Chroniques annuelles par ouvrage 2012-2024, par sous-bassin"],
        ["Assolement", "recuperer_rpg.py", "RPG 2024 (IGN, WFS Géoplateforme)", "Parcelles rattachées à une commune et un sous-bassin par un point intérieur ; surfaces par groupe de cultures"],
        ["Surface irriguée", "integrer_ra2020.py", "RA 2020, part irriguée de la SAU par commune (TACCT, data.gouv.fr)", "Part × SAU du RPG ; communes sous secret statistique : imputées (voir 3.2)"],
        ["Mailles et sols", "cropwat_preparer.py", "Grille SAFRAN 8 km ; BDGSF (INRAE) via le cache RADIS", "Réserve utile et profondeur par maille : moyenne pondérée des milieux de classe"],
        ["PRA, deltas DRIAS", "pra_preparer.py", "Grille SAFRAN-PRA (DRAAF PACA SRISE) ; DRIAS ALADIN63_CNRM-CM5 RCP4.5", "PRA de chaque maille et commune ; rapports mensuels P et ET0 (H2/H1, H3/H1)"],
        ["Climat journalier", "climat.py", "ERA5 via Open-Meteo (repli de SAFRAN-SIM2)", "Pluie et ET0 FAO-56 journalières 2003-2022 par maille, du 1er mars au 15 octobre"],
        ["Bilan hydrique", "cropwat_lancer.R, cropwat_abaque.R", "Package R CropWat (INRAE G-EAU, FAO-56)", "Saisons simulées par maille × culture × sol × stratégie × calendrier × climat"],
        ["Abaque", "abaque_construire.py", "Saisons CropWat", "Couples (volume, rendement) par culture × PRA × sol × stratégie × type d'année × calendrier × climat"],
        ["Calendrier", "cropwat_calendrier.R", "CropWat", "Répartition mensuelle de l'irrigation par culture"],
        ["Typologie", "construire_typologie.py", "RA 2020, OTEX communales, RPG, typologie DRAAF Occitanie des irrigants, RICA Occitanie", "Six types d'exploitations (voir 3)"],
        ["Territoire", "construire_territoire.py", "Tout ce qui précède + configuration + référentiels", "Fichier territoire_&lt;id&gt;.json lu par le moteur"],
        ["Compléments", "complements_territoire.py", "SAA Occitanie 2017-2021, références maïs semence", "Maïs semence ; Ymax calé (ymax.csv)"],
        ["Point nodal", "efficience_point_nodal.py", "Hub'Eau hydrométrie (débits journaliers)", "Part des prélèvements effectués les jours sous le DOE"],
    ], [2.2, 3.2, 5.0, 6.6])
    note("Tous les scripts prennent l'identifiant du territoire en argument ; docs/OUVRIR_UN_PTGE.md décrit la procédure complète.")

    # ---------------------------------------------------------------- 3
    h1("3. Typologie des exploitations")
    h2("3.1 Principe")
    p("Le guide (p. 51-56) demande une typologie qui représente les systèmes de production et leur exposition à l'eau, "
      "extrapolée à toute la surface du territoire. TERRITEAU construit six types à partir de données publiques : quatre "
      "types irrigants (T1 à T4) et deux non irrigants (T5, T6). Les types non irrigants sont nécessaires parce que "
      "certains leviers (couverts, assolements) et la viabilité du territoire les concernent aussi.")
    h2("3.2 Surface irriguée par commune")
    p("Le RA 2020 publie, par commune du siège, la part de la SAU irriguée. Elle est appliquée à la surface déclarée à la "
      "PAC (RPG) localisée dans la commune. Environ 28 % des communes françaises sont sous secret statistique : pour elles, "
      "la surface irriguée est estimée par les surfaces de maïs, soja et sorgho de la commune multipliées par le ratio "
      "« irrigué / maïs-soja-sorgho » observé sur les communes connues du même sous-bassin (ou du périmètre si le "
      "sous-bassin a trop peu de communes connues). Chaque valeur garde sa méthode (observée ou imputée).")
    alerte("<b>Biais connus.</b> (i) Le RA rattache l'exploitation à la commune de son siège, le RPG la parcelle à sa commune : "
           "les deux ne coïncident pas aux limites du périmètre. (ii) L'imputation suppose que l'irrigation suit les cultures "
           "d'été ; elle ignore vergers, légumes et semences. (iii) Le RPG 2024 et le RA 2020 ne sont pas de la même année.")
    h2("3.3 Règles d'affectation aux types")
    puces([
        "La surface irriguée d'une commune va au type de grandes cultures de son sous-bassin : T2 si le sous-bassin est dans "
        "la liste T2 de la configuration (Garonne Amont : PGC 230, canal de Saint-Martory), T1 s'il est dans la liste T1 "
        "(vallée : O02, O06, O08), sinon T3 (coteaux).",
        "Dans les communes dont l'OTEX dominante est d'élevage ou de polyculture-élevage, une part <i>q</i> de la surface "
        "irriguée va au type T4 (polyculture-élevage avec maïs irrigué). <i>q</i> est calé pour que T4 pèse dans la surface "
        "irriguée du territoire ce que pèsent les exploitations « maïs grain et fourrages » dans la surface irriguée en maïs "
        "d'Occitanie (5,8 %, typologie DRAAF des irrigants, RA 2020).",
        "Nombre d'exploitations d'un type = surface irriguée du type ÷ surface irriguée moyenne d'une exploitation du type "
        "régional correspondant (T1 ↔ « maïs-soja », T2 ↔ « maïs et autres grandes cultures », T3 ↔ « maïs », T4 ↔ « maïs "
        "grain et fourrages »).",
        "Assolement irrigué : maïs, soja et sorgho au prorata des surfaces RPG de ces cultures dans les communes du type ; "
        "assolement sec : blé 60 %, tournesol 30 %, prairie 10 % de la SAU non irriguée (ESTIMATION). T4 : moitié maïs grain, "
        "moitié maïs fourrage.",
        "Terres labourables restantes (RPG) → T5 grandes cultures en sec ; prairies restantes → T6 élevage herbivore ; les "
        "estives collectives ne sont pas affectées.",
        "Classe de sol du type : réserve utile moyenne pondérée par la surface irriguée (&lt; 75 mm superficiel, 75 à 125 mm "
        "moyen, &gt; 125 mm profond).",
        "Résultats économiques (aides, charges de structure, annuités, UTA) : moyenne RICA Occitanie 2021, 2023 et 2024 de "
        "l'orientation correspondante, ramenée à l'hectare puis à la SAU du type.",
        "Volume attribué : prélèvements d'irrigation BNPE 2018 du périmètre répartis entre types au prorata de la surface irriguée.",
        "Maïs semence (09/12/2026) : 20 % du maïs irrigué de T1 et T2 (ESTIMATION ; Occitanie ≈ 23 %, Agreste Occitanie "
        "Études n° 310).",
        "Atelier d'élevage (T4, T6) : produit net calé pour que l'EBE de l'année médiane égale l'EBE RICA de l'orientation "
        "(moyenne 2021-2023-2024, ramenée à la SAU), le fourrage autoconsommé étant racheté au prix de substitution.",
    ])
    lignes = []
    for t in D["types"]:
        irr = ", ".join(f"{k} {n(v, 1)}" for k, v in t["irrigue"].items()) or "–"
        plu = ", ".join(f"{k} {n(v, 1)}" for k, v in t["pluvial"].items()) or "–"
        lignes.append([f"{t['id']} {t['court']}", n(t["nombre"]), t["sol"], irr, plu, n(t["v_attribue"]), n(t["efficience"], 3),
                       n(t["aides"]), n(t["charges_structure"]), n(t["annuites"]), n(t["uta"], 2)])
    tableau(["Type", "Nb", "Sol", "Irrigué (ha/expl.)", "Sec (ha/expl.)", "Volume attribué (m³)", "Effic.", "Aides €", "Ch. struct. €",
             "Annuités €", "UTA"], lignes, [2.6, 0.9, 1.4, 3.2, 3.0, 1.4, 0.9, 1.1, 1.2, 1.1, 0.8],
            "Tableau 3.1 – Exploitations types de Garonne Amont (données du modèle)")
    h2("3.4 Points de robustesse à vérifier")
    puces([
        "Sensibilité des résultats au nombre de types : six types résument des exploitations hétérogènes ; la dispersion "
        "intra-type n'est prise en compte que par une loi normale autour du revenu moyen (section 5.6).",
        "Transposition de références régionales (Occitanie) à un territoire : à remplacer par un échantillon RICA local ou des "
        "enquêtes (la DRAAF peut produire des extractions par petite région).",
        "Le volume attribué par type est un volume déclaré (BNPE) réparti au prorata des surfaces, pas le volume du plan "
        "annuel de répartition de l'OUGC, qui reste à obtenir.",
    ])

    # ---------------------------------------------------------------- 4
    h1("4. Climat, bilan hydrique et courbes de réponse à l'eau")
    h2("4.1 Climat")
    p("Série de référence : ERA5 (Copernicus) via l'API d'archives d'Open-Meteo, 2003-2022, pluie et ET0 FAO-56 "
      "Penman-Monteith journalières au point représentatif de chaque maille SAFRAN. SAFRAN-SIM2 (Météo-France), "
      "référence française, n'a pas pu être téléchargé depuis le poste (refus TLS du stockage) : à substituer. ERA5 a une "
      "résolution de 0,25° : plusieurs mailles SAFRAN partagent le même climat, elles sont simulées une seule fois.")
    p("Climats futurs : méthode des deltas. La série observée est multipliée, mois par mois, par les rapports DRIAS "
      "(ALADIN63_CNRM-CM5, RCP4.5) de pluie et d'ET0 entre 2041-2070 (H2) ou 2071-2100 (H3) et 2021-2050 (H1). "
      "Un seul couple modèle-scénario : la dispersion entre modèles n'est pas représentée.")
    alerte("<b>Écart à corriger.</b> La TRACC (décret 2026-23) fixe +2,7 °C en France en 2050 et +4 °C en 2100, ce qui "
           "correspond plutôt au RCP8.5. Le modèle associe 2050 au climat H2 et 2070 au climat H3 d'un RCP4.5 : le "
           "réchauffement est probablement sous-estimé. À remplacer par les projections DRIAS-2020 / Explore2 par niveau "
           "de réchauffement.")
    h2("4.2 Bilan hydrique CropWat")
    p("Le bilan est calculé par le package R CropWat (INRAE, UMR G-EAU ; méthode FAO-56 à coefficient cultural simple, "
      "réservoir sol à une couche). Campagne du 1er mars au 15 octobre ; sol à la capacité au champ le 1er mars "
      "(recharge hivernale supposée complète). Le rendement relatif suit la relation FAO-33 :")
    eq("Y / Y<sub>max</sub> = 1 − K<sub>y</sub> · (1 − ET<sub>a</sub> / ET<sub>c</sub>)")
    p("où ET<sub>a</sub> est l'évapotranspiration réelle et ET<sub>c</sub> l'évapotranspiration maximale sur le cycle. "
      "Paramètres de cultures (tableau 4.1) : coefficients FAO de CAWET, durées des phases FAO-56 (tableau 11), dates de "
      "semis du Sud-Ouest à valider.")
    import csv
    lc = []
    with open(os.path.join(DON, "cropwat", "cultures_ptge.csv"), encoding="utf-8") as h:
        for r in csv.DictReader(h, delimiter=";"):
            lc.append([r["name"], f"{r['Lini']}/{r['Ldev']}/{r['Lmid']}/{r['Lend']}", f"{r['Kini']}/{r['Kmax']}/{r['Kend']}",
                       f"{r['Zini']}→{r['Zend']}", f"{r['p_ini']}/{r['p_mid']}/{r['p_end']}", r["Ytot"], r["sowing_date"].replace("_", "/")])
    tableau(["Culture", "Durées des phases (j)", "Kc ini/max/fin", "Racines (m)", "p (RFU/RU)", "Ky total", "Semis (mm/jj)"], lc,
            [4.2, 2.6, 2.3, 1.8, 2.2, 1.4, 1.8], "Tableau 4.1 – Paramètres des cultures (donnees/cropwat/cultures_ptge.csv)")
    h2("4.3 Plan de l'abaque provisoire")
    p("L'abaque reproduit le plan attendu des abaques OPTIRRIG (fiche de cadrage) :")
    puces([
        "<b>Sols</b> : superficiel (RU 50 mm, 0,40 m), moyen (100 mm, 0,75 m), profond (175 mm, 1,50 m).",
        "<b>Stratégies</b> : pluviale (aucune irrigation, Y<sub>0</sub>) ; résilience (déclenchement à mi-chemin entre la RFU "
        "et la RU, dose jusqu'à la capacité au champ) ; optimisée (déclenchement quand l'épuisement atteint la RFU) ; "
        "confort (déclenchement à la moitié de la RFU).",
        "<b>Calendriers de restriction</b> : C0 aucune restriction ; C2 interdiction du 5 au 18 août ; C3 arrêt au 1er août "
        "(provisoires, à caler sur les arrêtés sécheresse VigiEau).",
        "<b>Types d'années</b>, par PRA, d'après le déficit climatique avril-septembre (ET0 − P) : médiane des 20 années ; "
        "sèche 1 sur 5 = moyenne des années au-delà du 80e centile ; sèche 1 sur 10 = au-delà du 90e.",
        "<b>Agrégation</b> : chaque PRA reçoit les climats de ses mailles, pondérés par la part de chaque maille dans le périmètre.",
    ])
    h2("4.4 Des couples simulés à la courbe volume-rendement")
    p("Pour une culture × PRA × sol × type d'année × calendrier × climat, les couples (volume, rendement) des stratégies sont "
      "classés par volume et réduits à leur <b>enveloppe concave croissante</b> : un m³ supplémentaire ne rapporte jamais plus "
      "que le précédent, et une stratégie qui consomme plus sans rapporter plus est écartée. Le rendement est interpolé "
      "linéairement entre les points. Entre deux climats d'ancrage (section 4.6), les couples sont interpolés linéairement. "
      "À défaut d'abaque (blé, prairie), une courbe à trois points est utilisée :")
    eq("Y(V) = Y<sub>0</sub> + (Y<sub>max</sub> − Y<sub>0</sub>) · (1 − e<sup>−kV</sup>),   k = ln(20) / V<sub>95</sub>")
    p("V<sub>95</sub> est le plus petit volume qui donne 95 % du gain de rendement maximal.")
    h2("4.5 Calage du rendement maximal sur la statistique agricole")
    p("Le rendement absolu = rendement relatif CropWat × Y<sub>max</sub>. Avec Y<sub>max</sub> = 10,7 t/ha (référence "
      "initiale), le rendement simulé du maïs grain irrigué en situation actuelle était de 8,75 t/ha, contre 10,47 t/ha "
      "observés (statistique agricole annuelle, Occitanie, moyenne 2017-2021 ; Insee Conjoncture Occitanie n° 37, 2023). "
      "Y<sub>max</sub> est donc calé, par itération, pour que le rendement simulé moyen (années types pondérées, types "
      "irrigants, surfaces) égale le rendement observé :")
    eq("Y<sub>max</sub><sup>(k+1)</sup> = Y<sub>max</sub><sup>(k)</sup> · Y<sub>observé</sub> / Ŷ<sub>simulé</sub>(Y<sub>max</sub><sup>(k)</sup>)")
    p("Résultat (typologie croisée avec les sols, 09/12/2026) : maïs grain 12,64 t/ha (simulé 10,47), maïs semence 4,24 t/ha (cible 3,39, simulé 3,39). Soja et sorgho ne "
      "sont pas recalés : le soja irrigué simulé (3,33 t/ha) dépasse déjà la moyenne régionale de tout le soja (2,59 t/ha) "
      "et le sorgho (7,24 t/ha) est plausible ; la statistique publiée ne donne pas le sorgho.")
    alerte("<b>Conséquence à discuter.</b> Ce calage corrige un biais de niveau, pas de forme : si CropWat sous-estime surtout "
           "les rendements des années humides ou des sols profonds, la pente de la courbe (valeur marginale de l'eau) reste "
           "biaisée. Il a un effet fort sur les résultats : le scénario de transformation agricole (substitution du maïs) "
           "passe d'une VAN positive à une VAN négative. Les abaques OPTIRRIG calés localement doivent le remplacer.")
    h2("4.6 Trajectoires climatiques")
    lt = [[x["id"], x["libelle"], kv(x.get("ancres")), n(x["facteur_besoin"], 3), n(x["facteur_y0"], 3)]
          for x in D["trajectoires_climat"]]
    tableau(["Id", "Libellé", "Ancres (horizon → climat de l'abaque)", "Facteur besoin*", "Facteur Y0*"], lt, [1.4, 6.6, 5.0, 1.8, 1.8],
            "Tableau 4.2 – Trajectoires climatiques (* facteurs globaux, utilisés seulement pour les cultures hors abaque)")
    p("Fraction d'horizon (interpolation des facteurs entre 2025 et 2050) : " +
      ", ".join(f"{k} : {n(v, 3)}" for k, v in D["horizons"].items()) + ".")

    # ---------------------------------------------------------------- 5
    h1("5. Modèle d'exploitation")
    h2("5.1 Besoin complet d'une culture")
    p("Pour chaque culture irriguée, le volume apporté est découpé en tranches de 10 mm. Le gain net d'une tranche par m³ "
      "prélevé est :")
    eq("g = p · [Y(v + Δv) − Y(v)] / (10 · Δv / e) − c<sub>var</sub>")
    p("où p est le prix (€/t), Y la courbe (t/ha), Δv = 10 mm, e l'efficience du matériel (apporté / prélevé), c<sub>var</sub> "
      "le coût variable du m³ prélevé pour l'exploitant (énergie, part volumétrique d'ASA, redevance, tarif d'une retenue, "
      "tarification incitative). Le <b>besoin complet</b> d'une culture est la somme des tranches de gain net positif : "
      "l'irrigant s'arrête à l'optimum économique (gain marginal = coût du m³).")
    h2("5.2 Allocation sous contrainte de volume")
    p("Si le volume V<sub>i</sub> de l'exploitation ne couvre pas la somme des besoins B<sub>c</sub>, deux règles sont "
      "proposées (l'allocation « optimale » par tranches les plus rentables a été retirée le 09/12/2026 : elle suppose un "
      "exploitant parfaitement informé et surestime les gains) :")
    eq("Réduction proportionnelle :  v<sub>c</sub> = r · B<sub>c</sub>,   r = min(1, V<sub>i</sub> / Σ<sub>c</sub> B<sub>c</sub>)")
    p("Priorité par culture : les cultures prioritaires (maïs semence, maïs fourrage) reçoivent leur besoin complet d'abord ; "
      "le reste est réparti en réduction proportionnelle. La stratégie par défaut est la réduction proportionnelle.")
    h2("5.3 Coût de l'eau")
    p("Le coût variable distingue les coûts réels (énergie = prix de l'électricité × kWh/m³ du matériel et du relevage ; "
      "part volumétrique d'ASA) et les transferts (redevance de l'agence selon la catégorie ZRE et l'origine ; tarif d'une "
      "retenue ; tarification incitative). Les coûts fixes viennent du référentiel app_cout_irrigation_v3 : entretien et "
      "main-d'œuvre d'irrigation (par hectare et par matériel), annuités du matériel (CAPEX × facteur d'annualisation "
      "a = i(1+i)<sup>n</sup> / ((1+i)<sup>n</sup> − 1)) et de l'accès à la ressource, part fixe d'ASA.")
    eq_r = financier_tableau()
    tableau(["Matériel", "CAPEX €/ha", "Efficience", "Main-d'œuvre €/ha", "Entretien (% annuité)", "Durée (ans)", "kWh/m³", "Pertes évaporées"],
            eq_r, [3.6, 1.7, 1.6, 2.0, 2.2, 1.5, 1.4, 2.0], "Tableau 5.1 – Matériels d'irrigation (référentiel v3 ; efficiences Serra-Wittling et Molle 2017)")
    p("<b>Correction de double compte.</b> Les charges de structure et annuités des types viennent du RICA, qui contient déjà "
      "l'irrigation de l'exploitation moyenne de l'échantillon. Cette part est recalculée avec le même référentiel (SAU "
      "irriguée moyenne du RICA × prélèvement moyen par hectare) et retirée. Elle est identique dans tous les scénarios et "
      "ne change donc pas la VAN.")
    h2("5.4 Compte de résultat")
    eq("MB = Σ<sub>c</sub> S<sub>c</sub> [p<sub>c</sub> Y<sub>c</sub>(v<sub>c</sub>) − CO<sub>c</sub>] − C<sup>eau var</sup><br/>"
       "EBE = MB + produit atelier − charges atelier + aides − charges de structure − part fixe ASA − fonctionnement des "
       "leviers − entretien et main-d'œuvre salariée d'irrigation + correction RICA<br/>"
       "Revenu = EBE − annuités existantes − annuités des leviers (nettes d'aides) − annuités d'irrigation + correction RICA<br/>"
       "VA = production − consommations intermédiaires (charges opérationnelles, eau réelle, atelier, fonctionnement des "
       "leviers, part des charges de structure, part fixe, entretien), hors aides")
    p(f"Part des charges de structure comptée en consommations intermédiaires : {n(H.get('part_ci_structure', {}).get('valeur'), 2)} "
      f"(registre). Les aides PAC sont exclues de la VA (guide p. 71).")
    h2("5.5 Bilan de l'eau d'une exploitation")
    eq("prélevé P = apporté A / e ;   pertes = P − A ;   ET<sub>irr</sub> = A · part<sub>ET</sub>(culture, sol, climat)<br/>"
       "pertes évaporées = (P − A) · π<sub>matériel</sub> ;   retours = P − ET<sub>irr</sub> − pertes évaporées<br/>"
       "retours à l'étiage = retours · ρ<sub>sous-bassin</sub> ;   consommation nette = ET<sub>irr</sub> + pertes évaporées")
    p("part<sub>ET</sub> (part de l'apport qui devient évapotranspiration) est lue dans le bilan CropWat. π et ρ sont des "
      "hypothèses (tableau en annexe) : ρ = 0,4 (montagne), 0,5 (vallée), 0,2 (coteaux), 0,3 (Saint-Martory), ESTIMATIONS "
      "à valider avec le SMEAG et le BRGM.")
    h2("5.6 Viabilité")
    p("Seuil de revenu = seuil par UTA familiale × UTA familiales du type. Les revenus d'un type sont supposés distribués "
      "normalement autour du revenu moyen, avec un écart-type égal à une fraction δ de l'EBE moyen (δ = "
      f"{n(H.get('dispersion_revenu_type', {}).get('valeur'), 2)}, ESTIMATION) :")
    eq("part sous le seuil = Φ((seuil − revenu) / (δ · |EBE|))")
    p("La viabilité porte sur le revenu moyen pluriannuel (années types pondérées) ; une année sèche isolée relève de la "
      "résilience (critère distinct).")
    p("<b>Couverture du besoin</b> (indicateur de la mission CGAAER-IGEDD, § 2.6) : probabilité que l'apport atteigne 95 % du "
      "besoin à l'optimum économique, d'après les années types (risque faible ≥ 0,9 ; moyen ≥ 0,8 ; fort ≥ 0,7 ; extrême "
      "au-delà), et taux moyen de couverture du besoin. La mission retient qu'un système irrigué n'est équilibré que si le "
      "rendement cible est atteint au moins 8 années sur 10.")

    h2("5.7 Exemple détaillé : compte d'une exploitation T1, année médiane, situation actuelle")
    t1 = act["annees"]["mediane"]["types"]["T1"]
    lt = [[l["libelle"], n(l["ha"], 1), "oui" if l["irrigue"] else "non", n(l.get("besoin_mm"), 0) if l["irrigue"] else "–",
           n(l["apport_mm"], 0), n(l["rendement"], 2), n(l["produit"]), n(l["charges_ope"]), n(l["eau"]), n(l["marge_brute"])]
          for l in t1["lignes"]]
    tableau(["Culture", "ha", "Irr.", "Besoin (mm)", "Apport (mm)", "Rdt (t/ha)", "Produit €", "Charges op. €", "Eau €", "Marge brute €"], lt,
            [3.2, 1.0, 0.9, 1.5, 1.5, 1.4, 1.8, 1.9, 1.6, 2.0], "Tableau 5.2 – Lignes de culture de T1 (une exploitation)")
    comp = [("Volume attribué (m³)", t1.get("volume_alloue")), ("Volume prélevé (m³)", t1["volume_preleve"]),
            ("Volume apporté (m³)", t1["volume_apporte"]), ("Consommation nette (m³)", t1["volume_consomme"]),
            ("Retours à l'étiage (m³)", t1["retours_etiage"]), ("Marge brute", t1["marge_brute"]),
            ("Aides", t1["aides"]), ("Charges de structure", -t1["charges_structure"]),
            ("Entretien et main-d'œuvre d'irrigation (base)", -(t1["maintenance_irrigation_base"] + t1["mo_irrigation_salariee"])),
            ("Correction RICA (irrigation déjà comptée)", t1["rica_irrigation_ebe"]), ("EBE", t1["ebe"]),
            ("Annuités d'irrigation (matériel, accès)", -t1["annuite_irrigation"]), ("Revenu disponible", t1["revenu"]),
            ("Valeur ajoutée", t1["va"]), ("Coût complet de l'eau", t1["cout_complet_eau"]),
            ("Valeur marginale de l'eau (€/m³)", t1["valeur_marginale"]), ("Seuil de revenu", t1["seuil_revenu"]),
            ("Part des exploitations sous le seuil", t1["part_sous_seuil"])]
    tableau(["Poste", "Valeur"], [[a, n(b, 3 if abs(b or 0) < 10 else 0)] for a, b in comp], [9, 4],
            "Tableau 5.3 – Compte de T1 (€ par exploitation, sauf mention)")
    p("Ce tableau permet de refaire le calcul à la main : produit et charges par culture, coût de l'eau, passage de la marge "
      "brute à l'EBE et au revenu. L'apport est inférieur au besoin parce que le volume attribué ne couvre pas le besoin complet "
      "(réduction proportionnelle).")

    # ---------------------------------------------------------------- 6
    h1("6. Du territoire aux exploitations : offre en eau et répartition")
    h2("6.1 Volume disponible")
    eq("VP<sub>cible</sub> = VP<sub>actuel</sub> · min(1, (1 − réduction) · u<sub>max</sub> / u<sub>0</sub>) · (1 + ajustement du scénario) − volume substitué<br/>"
       "naturel = VP<sub>cible</sub> · [1 − β · κ<sub>trajectoire</sub> · f<sub>h</sub>] · disponibilité(année) ;   total = naturel + retenue · fiabilité(année) + REUT")
    p("u<sub>0</sub> est le rapport consommation / volumes autorisés l'année de référence et u<sub>max</sub> la part maximale de "
      "l'autorisé effectivement consommée (75 à 80 %, foisonnement : CGAAER-IGEDD 2026, § 2.2). La réduction réglementaire "
      "porte sur les autorisations : elle ne réduit la consommation que lorsque (1 − réduction) · u<sub>max</sub> passe sous u<sub>0</sub>. "
      "β est la baisse de la disponibilité naturelle en 2050 (hors retenues), κ le coefficient de la trajectoire climatique "
      "(central 1 ; stress 1,5 ; limite 0,5 ; sans changement climatique 0), f<sub>h</sub> la fraction d'horizon (1,5 en 2070).")
    p(f"Garonne Amont : VP actuel = prélèvements d'irrigation 2018 du périmètre ({n(D['territoire']['volume_prelevable_actuel_mm3'], 2)} Mm³, BNPE) ; "
      f"réduction réglementaire {n(D['territoire']['reduction_reglementaire_pct'], 1)} % = " + escape(D["territoire"]["reduction_note"]) +
      " " + f"Baisse de la disponibilité naturelle en 2050 : β = {n(H.get('baisse_disponibilite_2050', {}).get('valeur'), 2)} "
      "(ESTIMATION, ordre de grandeur de l'étude Garonne 2050 et de l'étude G-EAU Adour amont, à remplacer par Explore2). "
      f"u<sub>0</sub> = {n(H.get('taux_utilisation_autorise', {}).get('valeur'), 2)} (non connu pour le périmètre : égal au plafond, "
      "la baisse de l'autorisé s'applique alors entièrement à la consommation).")
    h2("6.2 Répartition entre types")
    p("Le volume commun (naturel + REUT) est réparti entre types par une règle de base, avec remplissage par niveaux : une "
      "exploitation ne reçoit jamais plus que son besoin D (V<sub>95</sub>), le surplus est redistribué aux autres. Règles "
      "disponibles : historique (prorata des consommations), surfaces, besoins, uniforme (prorata des volumes attribués : "
      "même baisse en % pour tous, règle par défaut), sols (besoin × coefficient de sol), valeur (marginale) ; options : "
      "plancher garanti, réallocation en cours de campagne. L'eau d'une retenue va aux seuls types raccordés, au prorata "
      "du besoin que leur part du volume commun laisse non couvert ; ils paient le tarif au m³ utilisé.")
    h2("6.3 Années types")
    lt = [[a["id"], a["libelle"], n(a["poids"], 2), a["calendrier"], n(a["fiabilite_retenue"], 2)] for a in D["annees_types"]]
    tableau(["Id", "Année type", "Poids", "Calendrier de restriction", "Fiabilité d'une retenue"], lt, [2, 5, 1.6, 4, 3.4])
    alerte("<b>Écart au guide.</b> Le guide (p. 63) demande aussi une année humide. Sans elle, la pondération 0,8 / 0,1 / 0,1 "
           "donne à l'eau une valeur moyenne probablement trop élevée. À ajouter, avec des poids issus de la distribution "
           "du déficit climatique.")

    # ---------------------------------------------------------------- 7
    h1("7. Scénario de référence et scénarios d'actions")
    h2("7.1 Référence « sans nouveau programme »")
    ref = etat["reference"]
    p(f"Réglages de la référence : climat « {ref['climat']} », marchés « {ref['marche']} », intrants « {ref['intrants']} », "
      f"adaptation spontanée « {ref['adaptation']} », structures « {ref['structures']} », horizon {ref['horizon']}, règle de "
      f"répartition « {ref['regle']} ». Elle intègre ce qui arrivera de toute façon : climat, baisse du volume prélevable, "
      "évolution des prix et des intrants, adaptation spontanée des assolements, baisse du nombre d'exploitations. "
      "L'adaptation suit depuis le 09/12/2026 les règles par classe de sol de l'étude G-EAU Adour amont : une part du maïs "
      "grain irrigué passe au sorgho irrigué, au tournesol en sec, au maïs précoce (courbe du maïs transformée par les "
      "effets de l'esquive) ou n'est plus cultivée (sols superficiels). Les prix bas et hauts encadrent la série "
      "FranceAgriMer 2020-2025 (maïs 155 à 262 €/t, soit −14 % et +45 % autour du prix olympique de 181 €/t).")
    lt = []
    for k in ("marches", "intrants", "structures"):
        for x in D[k]:
            lt.append([k, x["libelle"], kv({a: b for a, b in x.items() if a not in ("id", "libelle")})])
    for x in D["adaptations"]:
        lt.append(["adaptations", x["libelle"], kv(x["substitution"])])
    tableau(["Bloc", "Variante", "Paramètres (à l'horizon 2050)"], lt, [2.4, 5.6, 9.0], "Tableau 7.1 – Hypothèses de contexte (valeurs génériques à valider)")
    h2("7.2 Leviers")
    ll = [[l["libelle"], kv(l.get("effet")), kv(l.get("couts")), kv(l.get("parametres")), l.get("source", "")] for l in D["leviers"]]
    tableau(["Levier", "Effet", "Coûts", "Réglages par défaut", "Source"], ll, [3.4, 2.8, 2.8, 3.6, 4.4], "Tableau 7.2 – Catalogue des leviers")
    note("Effet « – » : l'effet du levier passe par ses réglages (volume, substitution de cultures) ou par le moteur (prix). "
         "Unités : réduction et baisses en fraction ; coûts en € (par exploitation, par ha ou par m³ selon la clé) ; durées en "
         "années. Les sources qualifiées de « valeurs de démonstration » sont à remplacer en priorité.")
    p("Mécanismes : le pilotage et l'esquive réduisent V<sub>95</sub> ; l'esquive baisse aussi Y<sub>max</sub> et relève "
      "Y<sub>0</sub> ; la conversion du matériel change l'efficience du parc (référentiel v3) et son coût ; sorgho et soja "
      "remplacent une part du maïs grain ; les couverts relèvent Y<sub>0</sub> et réduisent V<sub>95</sub> ; la retenue ajoute "
      "un volume (fiabilité selon l'année) et peut se substituer à des prélèvements d'été ; la REUT ajoute un volume ; la "
      "réduction des fuites diminue les prélèvements d'eau potable. Chaque levier a une adoption, une aide et une durée de "
      "déploiement (montée en charge linéaire).")
    h2("7.3 Actions du programme adopté")
    p("Les 32 actions du programme de Garonne Amont (2020) sont lues dans le livrable. Une action qui correspond à un levier "
      "du moteur devient ce levier (effet et coût recalculés par le moteur, pas repris du livrable : pas de double compte). "
      "Les autres entrent par leur coût (moyenne des hypothèses basse et haute du livrable, aides plafonnées à 80 %) et par "
      "leur effet annoncé sur le déficit au point nodal ; leurs bénéfices non marchands ne sont pas monétarisés.")
    ls = []
    for s in etat["scenarios"]:
        ls.append([s["id"], s["nom"], ", ".join(f"{k} ({', '.join(f'{a}={b}' for a, b in v.items())})" for k, v in (s.get("leviers") or {}).items()) or "–"])
    tableau(["Id", "Scénario", "Leviers et réglages"], ls, [1, 4, 12], "Tableau 7.3 – Scénarios du projet")

    # ---------------------------------------------------------------- 8
    h1("8. Hydrologie et effet sur le point nodal")
    h2("8.1 Bilan du territoire")
    eq("impact à l'étiage = (P<sub>agri</sub> − P<sub>stockage</sub>) − retours<sub>étiage</sub> · (P<sub>agri</sub> − P<sub>stockage</sub>) / P<sub>agri</sub><br/>"
       "prélèvement total dans le milieu = P<sub>agri</sub> − P<sub>stockage</sub> + AEP · (1 + croissance · f<sub>h</sub>) − fuites évitées + industrie")
    h2("8.2 Déficit quinquennal au point nodal (Marquefave)")
    p("Le déficit de référence est lu dans le livrable (bilan historique, puis interpolation vers la valeur « sans PTGE, avec "
      "changement climatique »). L'effet d'une baisse du prélèvement agricole ΔP (année sèche 1 sur 5) sur ce déficit est le "
      "produit de trois parts :")
    eq("ΔD = ΔP · η<sub>net</sub> · η<sub>amont</sub> · τ<sub>DOE</sub><br/>"
       "η<sub>net</sub> = ΔI<sub>étiage</sub> / ΔP  (retours restitués déduits) ;  η<sub>amont</sub> = Σ<sub>sb</sub> a<sub>sb</sub> ΔP<sub>sb</sub> / Σ<sub>sb</sub> ΔP<sub>sb</sub> ;  "
       "τ<sub>DOE</sub> = Σ<sub>j : Q<sub>j</sub> &lt; DOE</sub> P<sub>j</sub> / P<sub>saison</sub>")
    p("a<sub>sb</sub> est la part des prélèvements du sous-bassin située en amont du point nodal (coteaux : 0,4, ESTIMATION, "
      "la Louge et la Nère confluant en aval ; autres : 1). τ<sub>DOE</sub> est calculé par outils/efficience_point_nodal.py : "
      "débits moyens journaliers de la Garonne à Marquefave (Hub'Eau, station O0800010, 2007-2025, doublons de pagination "
      "supprimés, années d'au moins 330 jours), DOE 25 m³/s, années dont le déficit encadre le quinquennal (2007, 2009, "
      "2023, 2025), prélèvements répartis par jour selon le calendrier mensuel CropWat des cultures pondéré par les surfaces "
      f"(juin 16 %, juillet 49 %, août 33 %). Résultat τ = {n(H.get('part_prelevements_jours_deficit', {}).get('valeur'), 2)} "
      f"({n(H.get('part_prelevements_jours_deficit', {}).get('min'), 2)} à {n(H.get('part_prelevements_jours_deficit', {}).get('max'), 2)}). "
      "Ce calcul remplace la valeur 0,12 de l'étude Eaucéa.")
    alerte("<b>Limite.</b> Les débits observés sont déjà influencés par les prélèvements et le soutien d'étiage : τ est une "
           "approximation. Un modèle hydrologique (modèle du PGE Garonne-Ariège, MAELIA, GR) permettrait de calculer l'effet "
           "d'un m³ non prélevé sur les débits désinfluencés.")

    # ---------------------------------------------------------------- 9
    h1("9. Analyse économique (collectivité)")
    h2("9.1 Flux différentiels")
    eq("F<sub>t</sub> = ΔVA<sub>agri</sub> + ΔT<sub>eau</sub> + ΔVA<sub>filières</sub> − OM<sub>ouvrages</sub> − ΔR<sub>irrigation</sub> + v · ΔTF")
    p("ΔT<sub>eau</sub> réintègre les transferts d'eau retirés de la VA (redevance, tarif) ; OM<sub>ouvrages</sub> est le "
      "fonctionnement des ouvrages collectifs ; ΔR le renouvellement du parc d'irrigation (annuité équivalente brute) ; "
      "ΔTF le travail familial libéré, valorisé au taux v (0 % par défaut : la VA rémunère déjà le travail ; variante en "
      "sensibilité).")
    h2("9.2 Chronique")
    p("Le différentiel change avec le climat : scénario et référence sont simulés à l'année zéro et aux horizons 2040, 2050 "
      "et 2070 ; entre deux points, interpolation linéaire ; au-delà du dernier point, valeur conservée. La montée en "
      "puissance λ<sub>t</sub> = min(1, t / durée de déploiement) s'applique aux bénéfices.")
    h2("9.3 VAN économique")
    eq("VAN<sub>éco</sub> = −K<sub>0</sub> + Σ<sub>t=1..N</sub> [λ<sub>t</sub> F<sub>t</sub> − K<sub>t</sub>] / (1 + r)<sup>t</sup>")
    p(f"r = {n(H.get('taux_actualisation_collectif', {}).get('valeur', 0.025) * 100, 1)} %, N = {n(H.get('duree_analyse', {}).get('valeur', 40))} ans "
      "(guide, France Stratégie). K<sub>t</sub> : investissements, renouvelés à la fin de leur durée de vie, majorés pour la "
      "séquence éviter-réduire-compenser (ERC) s'il s'agit d'infrastructures (10 % par défaut dans le registre ; 16 % au barrage de "
      "Sivens, 5 % en variante basse). Pas de valeur résiduelle sur 40 ans (guide p. 68-69) ; elle n'est comptée que dans "
      "les cadres de 5 et 10 ans. L'effet induit sur le reste de l'économie (multiplicateur 0,24 de la VA agricole et des "
      "filières, INSEE 2017 repris par le guide) est affiché à part (VAN avec induit).")
    h2("9.4 Filières")
    f = D["filieres"]["coop_gc"]
    p(f"VA des filières = VA par unité produite × production : coopérative grandes cultures {f['va_par_unite']} €/t, "
      f"{f['emplois_par_1000']} emploi par 1 000 t, seuil de viabilité {int(f['seuil_part'] * 100)} % de la collecte actuelle "
      "(valeurs génériques à valider). Ce choix donne un effet filière faible. Variante (hypothèse multiplicateur_filieres) : "
      "VA des filières = coefficient × VA agricole, testée en sensibilité avec 0,22 (INSEE 2017) et 0,9 (G-EAU Adour amont, "
      "facteur 1,9 ; coefficients recommandés par la mission CGAAER-IGEDD). Emplois équivalents : ΔVA totale (agriculture, "
      "filières, reste de l'économie) / 30 000 € par emploi (méthode G-EAU).")
    h2("9.5 Coût public, coût-efficacité, récupération des coûts")
    eq("coût public = Σ<sub>t</sub> aides<sub>t</sub> / (1 + r)<sup>t</sup> ;   c<sub>m³</sub> = [Σ<sub>l</sub> K<sub>l</sub> a(r, d<sub>l</sub>) + OM] / (V<sub>évité</sub> + V<sub>mobilisé</sub>)")
    p("V<sub>évité</sub> = baisse du besoin V<sub>95</sub> à l'année médiane + fuites évitées ; V<sub>mobilisé</sub> = retenue + "
      "REUT. L'économie d'eau de l'efficience est comptée à besoin constant : elle ne crée pas d'eau redistribuable. "
      "Récupération des coûts d'un ouvrage (note AFB-AEAG-AERMC 2018) : recettes / fonctionnement, et recettes / "
      "(fonctionnement + annuité d'emprunt du gestionnaire sur la part non subventionnée, 2 % sur 20 ans, annexe 6).")

    # ---------------------------------------------------------------- 10
    h1("10. Analyse financière (irrigants) et annexe 6 du guide")
    eq("FNTA = Σ<sub>t=1..T</sub> [λ<sub>t</sub> ΔEBE<sub>irrigants,t</sub> − ΔA<sub>irrigation,t</sub> − K<sup>net</sup><sub>t</sub>] / (1 + i)<sup>t</sup>")
    p(f"i = {n(H.get('taux_actualisation_prive', {}).get('valeur', 0.06) * 100, 1)} %, T = {n(H.get('duree_analyse_privee', {}).get('valeur', 20))} ans "
      "(l'annexe 6 du guide prend 8 % : à tester en sensibilité). K<sup>net</sup> : investissements des exploitants nets des aides.")
    h2("10.1 Cas du guide (p. 31)")
    p("Chaque scénario et chaque action sont classés : cas 1 « réalisable » (VAN éco ≥ 0 et FNTA ≥ 0), cas 2 « souhaitable "
      "mais non rentable » (subvention justifiée), cas 3 « rentable mais non souhaitable » (à dissuader), cas 4 « non "
      "réalisable ».")
    h2("10.2 Aide d'équilibre des irrigants")
    eq("s* = 1 − G / I   si G &lt; I   (G : gains actualisés des irrigants ; I : investissements bruts actualisés)")
    h2("10.3 Subvention d'équilibre d'une retenue")
    eq("A(s) = K (1 − s) · i(1 + i)<sup>n</sup> / ((1 + i)<sup>n</sup> − 1)  ;   s<sub>0</sub> : G<sub>avant tarif</sub> − OM − A(s<sub>0</sub>) = 0 ;   "
       "s<sub>500</sub> : G<sub>avant tarif</sub> − OM − A(s) = 500 € × n<sub>raccordés</sub>")
    p("G<sub>avant tarif</sub> = gain d'EBE des types raccordés dû à l'eau de la retenue, avant paiement du tarif (ΔEBE + "
      "recettes du gestionnaire). Le bénéfice cible de 500 € par exploitation et par an reprend l'exemple de l'annexe 6.")

    # ---------------------------------------------------------------- 11
    h1("11. Risque, sensibilité et multicritère")
    h2("11.1 Sensibilité une à une")
    p("VAN économique recalculée avec chaque hypothèse à ses bornes : prix agricoles bas et hauts (−14 % / +45 %), énergie et intrants, "
      "climat (trajectoires « stress » et « limite »), adaptation spontanée (forte / faible), taux d'actualisation (4,5 % / "
      "2 %), baisse du volume prélevable (10 % / 30 %), baisse de la ressource naturelle (35 % / 10 %), coefficient filières "
      "(0,22 / 0,9), majoration ERC (16 % / 5 %), travail familial valorisé (100 % / 0 %).")
    from moteur import scenario as SC2
    sc4 = next((x for x in etat["scenarios"] if x["id"] == "S4"), None)
    if sc4:
        se = SC2.sensibilite(D, etat.get("valeurs"), etat.get("reference"), sc4)
        tableau(["Hypothèse (borne basse / haute)", "VAN basse M€", "VAN haute M€", "Amplitude M€"],
                [[x["parametre"], n(x["bas"] / 1e6, 1), n(x["haut"] / 1e6, 1), n(x["ecart"] / 1e6, 1)] for x in se],
                [9, 2.5, 2.5, 2.5], f"Tableau 11.0 – Sensibilité de la VAN économique du programme adopté (S4 ; valeur centrale {n(se[0]['centre'] / 1e6, 1)} M€)")
    h2("11.2 Optimiste, pessimiste, Monte-Carlo : méthode")
    p("Les hypothèses du registre qui ont des bornes (hors conventions : taux, durées, seuils) sont testées seules à leurs "
      "bornes ; le scénario pessimiste réunit pour chacune la borne défavorable, l'optimiste la favorable (encadrement "
      "volontairement large). Monte-Carlo : tirages indépendants dans des lois triangulaires (min, valeur retenue, max), "
      "distribution des VAN et probabilité qu'elles soient positives. Les corrélations entre hypothèses ne sont pas "
      "représentées (limite).")
    h2("11.3 Résultats de l'encadrement et du Monte-Carlo")
    from moteur import risques as RK
    for sid in ("S4", "S2"):
        scd = next((x for x in etat["scenarios"] if x["id"] == sid), None)
        if not scd:
            continue
        enc = RK.encadrement(D, etat, scd)
        mc = RK.monte_carlo(D, etat, scd, n=100)
        p(f"<b>{escape(scd['nom'])}</b> : VAN économique {n(enc['moyen']['van_eco'] / 1e6, 1)} M€ (valeurs retenues), "
          f"{n(enc['pessimiste']['van_eco'] / 1e6, 1)} M€ (pessimiste), {n(enc['optimiste']['van_eco'] / 1e6, 1)} M€ (optimiste). "
          f"Monte-Carlo (100 tirages, {len(mc['hypotheses'])} hypothèses) : P10 {n(mc['van_eco']['p10'] / 1e6, 1)}, médiane "
          f"{n(mc['van_eco']['p50'] / 1e6, 1)}, P90 {n(mc['van_eco']['p90'] / 1e6, 1)} M€ ; probabilité d'une VAN positive "
          f"{n(mc['van_eco']['prob_positive'] * 100, 0)} % (FNTA positif : {n(mc['van_privee']['prob_positive'] * 100, 0)} %).")
        lt = [[x.get("libelle", x["cle"]), f"{x['min']} à {x['max']}", n(x["van_bas"] / 1e6, 1), n(x["van_haut"] / 1e6, 1), n(x["effet"] / 1e6, 1)]
              for x in enc["tests"][:12]]
        tableau(["Hypothèse", "Bornes", "VAN borne basse M€", "VAN borne haute M€", "Amplitude M€"], lt, [7, 3, 2.3, 2.3, 2.2],
                f"Tableau – Les 12 hypothèses les plus influentes sur la VAN économique ({sid})")
    sans_bornes = [h for h in D["hypotheses"] if h.get("statut") == "estimation" and (h.get("min") is None or h.get("max") is None)]
    alerte("<b>Portée de l'incertitude représentée.</b> Le tirage ne porte que sur les hypothèses du registre qui ont des bornes ; "
           "ce sont surtout des prix. Les hypothèses agronomiques et hydrologiques les plus incertaines n'y entrent pas : "
           "rendement maximal calé, effets des leviers (réduction du besoin, gains de rendement), coefficients des filières, "
           "assolements secs, paramètres CropWat. " + (f"{len(sans_bornes)} estimations du registre n'ont pas de bornes : "
           + ", ".join(escape(h.get('libelle', h['cle'])) for h in sans_bornes[:15]) + ("…" if len(sans_bornes) > 15 else "") + "." if sans_bornes else "")
           + " La probabilité d'une VAN positive est donc conditionnelle à ces hypothèses : à élargir avant usage.")
    h2("11.4 Multicritère et équité")
    p("Neuf critères restent séparés : revenu agricole, emplois, VA agriculture et filières, prélèvements à l'étiage (année "
      "sèche), consommation nette, coût public, exploitations sous le seuil, dispersion des écarts de revenu entre types, "
      "revenu en année sèche 1 sur 10. Chaque collège (profession agricole, associations environnementales, collectivités, "
      "État et agence) a ses poids ; l'outil donne le classement de chaque collège et l'ensemble des scénarios non dominés, "
      "sans score global. Équité : écart-type, pondéré par le nombre d'exploitations, des écarts de revenu en % du produit "
      "brut de référence.")
    lc = [[x["libelle"]] + [str(x["poids"].get(k, "")) for k in ("revenu", "emplois", "va", "prelevements", "consommation", "cout_public", "sous_seuil", "equite", "resilience")]
          for x in D["colleges"]]
    tableau(["Collège", "Revenu", "Emplois", "VA", "Prél.", "Conso.", "Coût publ.", "Sous seuil", "Équité", "Résil."], lc,
            [4.4] + [1.4] * 9, "Tableau 11.1 – Poids des collèges (valeurs génériques à valider en comité)")
    p("Effets non monétarisés (guide chap. 4) : grille qualitative scénario × enjeu, de −2 à +2, proposée à partir des leviers "
      "et corrigée en atelier avec justification ; les notes ne sont pas additionnées.")

    # ---------------------------------------------------------------- 12
    h1("12. Contrôles de cohérence")
    h2("12.1 Simulé et déclaré (guide p. 62)")
    from moteur import reconciliation as RC
    rc = RC.tableau(D, calc)
    if rc:
        lr = []
        for l in rc["lignes"] + [dict(rc["total"], nom="Périmètre")]:
            dcl = l["declare"]
            lr.append([l["nom"], n(dcl.get("basse", 0) / 1e6, 1), n(dcl.get("moyenne", 0) / 1e6, 1), f"{n(dcl.get('haute', 0) / 1e6, 1)} ({dcl.get('annee_max')})",
                       n(l["simule_median"] / 1e6, 1), n(l["besoin_sec"] / 1e6, 1), f"{n(l['ecart'] * 100, 0)} %" if l["ecart"] is not None else "–"])
        tableau(["Sous-bassin", "Déclaré bas", "Déclaré médian", "Déclaré haut", "Simulé (médiane)", "Besoin optimum (sèche 1/5)", "Écart"], lr,
                [5, 1.7, 1.8, 2.2, 2, 2.4, 1.6], f"Tableau 12.1 – Prélèvements d'irrigation (Mm³/an) ; déclaré : BNPE {rc['total']['declare'].get('periode')}")
        p("Le simulé est 16 % sous le déclaré médian : c'est attendu, puisque le volume prélevable simulé (BNPE 2018) est sous "
          "la médiane 2012-2024. L'écart de Saint-Martory (−31 %) est à expliquer : volumes du canal déclarés en « canaux » ou "
          "en irrigation, surfaces desservies hors périmètre.")
    h2("12.2 Rendements et EBE")
    p("Rendement du maïs simulé = observé SAA (calage, 4.5). EBE des ateliers d'élevage = EBE RICA de l'orientation "
      "(calage). Les types de grandes cultures ne sont pas calés sur l'EBE : leur écart à l'EBE RICA est un contrôle.")
    lt = [[tid, n(x["revenu"]), n(x["ebe"]), n(x["va"]), n(x.get("volume_preleve", 0)), "oui" if x["sous_seuil"] else "non"]
          for tid, x in act["types_esp"].items()]
    tableau(["Type", "Revenu €/expl.", "EBE €/expl.", "VA €/expl.", "Prélevé m³/expl.", "Sous le seuil"], lt, [2, 2.8, 2.8, 2.8, 3, 2.4],
            "Tableau 12.2 – Situation actuelle (moyenne des années types pondérées)")
    h2("12.3 Tests automatisés")
    p("Huit fichiers de tests vérifient le moteur et la connexion à Grist : conservation des "
      "volumes, monotonie des courbes, VAN nulle d'un scénario identique à la référence, invariance de la VAN à la "
      "correction RICA, formules de l'annexe 5 et 6, cadres de 5 et 10 ans, valeur résiduelle, prix olympiques, contrôle "
      "d'accès, import idempotent du programme. Ils sont relancés à chaque modification.")

    # ---------------------------------------------------------------- 13
    h1("13. Résultats actuels (à titre de vérification)")
    lr = []
    for s in etat["scenarios"]:
        ev = calc["ev"].get(s["id"])
        if not ev:
            continue
        lr.append([s["nom"], n(ev["van_eco"] / 1e6, 1), n(ev["van_induit"] / 1e6, 1), n(ev["van_privee"] / 1e6, 1), n(ev["cout_public"] / 1e6, 1),
                   n(ev["vol_gagne"] / 1e6, 2), n(ev["cout_m3"], 2) if ev["cout_m3"] else "–", ev["quadrant"]["libelle"]])
    tableau(["Scénario", "VAN éco M€", "VAN avec induit", "FNTA irrigants M€", "Coût public M€", "Eau gagnée Mm³", "€/m³", "Cas du guide"], lr,
            [4.2, 1.6, 1.8, 2, 1.8, 1.8, 1.4, 2.4], "Tableau 13.1 – Indicateurs par scénario (horizon 2050, référence centrale)")
    lt = [[tid, n(x.get("taux_couverture", 0) * 100, 0) + " %", n(x.get("couverture_besoin", 0), 1), x.get("risque_eau", "")]
          for tid, x in act["types_esp"].items()]
    tableau(["Type", "Part du besoin couverte", "Probabilité de couverture", "Risque (classes CGAAER)"], lt, [2, 4, 4, 4],
            "Tableau 13.2 – Couverture du besoin à l'optimum économique, situation actuelle")
    p("Même l'année médiane, le volume attribué (prélèvements BNPE 2018) ne couvre qu'environ deux tiers du besoin à "
      "l'optimum économique simulé : soit le besoin CropWat est surestimé (paramètres FAO, climat ERA5), soit 2018 sous-estime "
      "les prélèvements habituels, soit les irrigants s'arrêtent avant l'optimum. Les classes de risque, calées par la mission "
      "sur des besoins observés, ne sont donc pas encore interprétables ; le taux de couverture l'est davantage.")
    lr = [[s["nom"], n(calc["ev"][s["id"]]["delta"]["emplois_equivalents_va"], 0), n(calc["ev"][s["id"]]["delta"]["emplois_agri"], 1)]
          for s in etat["scenarios"] if calc["ev"].get(s["id"])]
    tableau(["Scénario", "Emplois équivalents (ΔVA / 30 k€)", "Δ UTA agricoles"], lr, [7, 4.5, 4.5],
            "Tableau 13.3 – Emplois : deux méthodes (horizon 2050)")
    p("Les UTA agricoles ne dépendent que du nombre d'exploitations, identique dans tous les scénarios : cette méthode ne voit "
      "pas l'effet des actions sur l'emploi. Les emplois équivalents (méthode G-EAU) le traduisent par la valeur ajoutée créée "
      "ou perdue dans l'agriculture, les filières et le reste de l'économie.")
    sr = (calc["ev"].get("S3") or {}).get("subvention_retenue")
    if sr:
        p(f"Retenue du scénario de stockage : aide qui annule la FNTA des raccordés {n(sr['aide_equilibre'] * 100, 0)} % ; pour leur "
          f"laisser 500 € par exploitation et par an {n(sr['aide_benefice_cible'] * 100, 0)} % ; aide prévue {n(sr['aide_prevue'] * 100, 0)} %.")
    alerte("Ces chiffres dépendent fortement d'hypothèses non validées (Ymax, leviers génériques, filières, retours à "
           "l'étiage). Ils servent à vérifier que les mécanismes produisent des ordres de grandeur cohérents.")

    # ---------------------------------------------------------------- 14
    h1("14. Second territoire : PTGE Isle")
    isle_section()

    comparaison()

    # ---------------------------------------------------------------- 16
    h1("16. Limites et questions de robustesse")
    puces([
        "<b>Courbes de réponse à l'eau</b> : CropWat sur climat ERA5, paramètres FAO génériques, dates de semis à valider, "
        "Ymax calé sur une moyenne régionale. C'est l'hypothèse la plus influente ; les abaques OPTIRRIG calés localement "
        "doivent la remplacer.",
        "<b>Climat futur</b> : un seul modèle, RCP4.5, méthode des deltas (pas de changement de variabilité). La TRACC demande "
        "un réchauffement plus fort.",
        "<b>Ressource</b> : la baisse de l'hydrologie naturelle est un coefficient unique par horizon (β), pas une ressource "
        "simulée ; à remplacer par les débits Explore2 / DRIAS-Eau au point nodal.",
        "<b>Hydrologie</b> : effet sur le point nodal par trois parts (nette, amont, temporelle) au lieu d'un modèle "
        "hydrologique ; retours à l'étiage estimés.",
        "<b>Typologie</b> : six types, références régionales (RICA, DRAAF Occitanie), assolements secs forfaitaires.",
        "<b>Assolements exogènes</b> : les surfaces sont fixées par scénario ; pas de substitution endogène des cultures "
        "en réponse au prix de l'eau (une programmation mathématique positive le permettrait).",
        "<b>Année humide absente</b>, poids des années types forfaitaires.",
        "<b>Filières</b> : VA par unité produite générique au lieu des coefficients du guide.",
        "<b>Incertitude</b> : tirages indépendants (pas de corrélations), lois triangulaires.",
        "<b>Effets hors territoire</b> (aval, filières extérieures) non délimités.",
    ])

    # ---------------------------------------------------------------- annexe
    E.append(PageBreak())
    h1("Annexe A. Registre des hypothèses (Garonne Amont)")
    p("Statut : <b>locale</b> (donnée du territoire), <b>nationale</b> (référence publiée), <b>estimation</b> (valeur "
      "argumentée à confirmer), autres (valeur générique). Les bornes servent à la sensibilité et au Monte-Carlo.")
    lh = []
    for h in sorted(D["hypotheses"], key=lambda x: (x.get("categorie", ""), x["cle"])):
        v = h.get("valeur")
        vs = n(v, 4).rstrip("0").rstrip(",") if isinstance(v, (int, float)) and not isinstance(v, bool) else str(v)
        b = f"{h.get('min', '–')} à {h.get('max', '–')}" if h.get("min") is not None else "–"
        lh.append([h.get("categorie", ""), h.get("libelle", h["cle"]), f"{vs} {h.get('unite', '')}", h.get("statut", ""), b, h.get("source", "")])
    tableau(["Catégorie", "Hypothèse", "Valeur", "Statut", "Bornes", "Source"], lh, [1.8, 3.6, 2.0, 1.5, 1.6, 6.5])
    h1("Annexe B. Cultures")
    lc = [[k, cu["libelle"], n(cu["prix"]), n(cu["charges_ope"]), kv(cu.get("courbes")),
           cu.get("source_prix", "")[:220]] for k, cu in D["cultures"].items()]
    tableau(["Clé", "Culture", "Prix €/t", "Charges €/ha", "Courbes de repli (Y0, Ymax, V95) par sol", "Source du prix"], lc, [1.8, 2.6, 1.3, 1.4, 4.4, 5.5])
    h1("Annexe C. Références")
    puces([
        "Loubier S., Garin P., Hassenforder E., Lejars C. (2019). Analyse économique et financière des PTGE à composante agricole. Principes méthodologiques. Irstea-Cirad, UMR G-EAU, AEAG.",
        "Allen R.G., Pereira L.S., Raes D., Smith M. (1998). Crop evapotranspiration. FAO Irrigation and Drainage Paper 56.",
        "Doorenbos J., Kassam A.H. (1979). Yield response to water. FAO Irrigation and Drainage Paper 33.",
        "Dorchies D. et al. CropWat, package R (INRAE, UMR G-EAU).",
        "Serra-Wittling C., Molle B. (2017). Évaluation des économies d'eau à la parcelle réalisables par la modernisation des systèmes d'irrigation. Irstea.",
        "Insee (2023). Bilan économique 2022, Occitanie, Agriculture (Insee Conjoncture Occitanie n° 37), figure 2 : https://www.insee.fr/fr/statistiques/7622667",
        "Agreste Occitanie (2023). L'irrigation en Occitanie (Études n° 310, RA 2020) ; DRAAF Occitanie (2024), L'Essentiel n° 1, typologie des exploitations irrigantes.",
        "RICA Occitanie 2021, 2023, 2024 (DRAAF Occitanie, SRISET). FranceAgriMer, prix payés aux producteurs.",
        "Hub'Eau : API hydrométrie et prélèvements (OFB, BNPE). Sandre : BD Carthage, PGC, communes. IGN : RPG 2024.",
        "DRIAS (Météo-France), EURO-CORDEX ALADIN63_CNRM-CM5 RCP4.5 ; ERA5 (Copernicus) via Open-Meteo.",
        "Décret et arrêté n° 2026-23 du 23 janvier 2026 (TRACC). France Stratégie (2017), taux d'actualisation.",
        "Note AFB-AEAG-AERMC (2018) sur la récupération des coûts ; Chambre d'agriculture des Landes (2021) et Réussir (2025) : maïs semence.",
    ])

    doc = Doc(sortie, pagesize=A4, leftMargin=1.8 * cm, rightMargin=1.8 * cm, topMargin=1.7 * cm, bottomMargin=1.6 * cm,
              title="TERRITEAU – rapport méthodologique", author="TERRITEAU")

    def pied(canv, d):
        canv.saveState()
        canv.setFont("DV", 7.5)
        canv.setFillColor(colors.HexColor("#666666"))
        canv.drawString(1.8 * cm, 1.0 * cm, f"TERRITEAU – rapport méthodologique – {aujourd}")
        canv.drawRightString(A4[0] - 1.8 * cm, 1.0 * cm, f"{d.page}")
        canv.restoreState()
    doc.multiBuild(E, onFirstPage=pied, onLaterPages=pied)
    return sortie


def comparaison():
    h1("15. Comparaison avec les études existantes")
    p("Deux études du bassin Adour-Garonne servent de point de comparaison : le rapport de la mission CGAAER-IGEDD sur la "
      "trajectoire de retour à l'équilibre du sous-bassin de l'Adour (juillet 2026, rapports n° 25119 et 016557-01), qui "
      "analyse l'application du guide par l'UMR G-EAU au PTGE Adour amont (2021, 2024) et l'étude des chambres d'agriculture "
      "(2026) ; l'étude socio-économique de l'agriculture irriguée du bassin Adour-Garonne des chambres régionales "
      "d'agriculture de Nouvelle-Aquitaine et d'Occitanie (2022).")
    h2("15.1 Étude G-EAU Adour amont (validée par la mission CGAAER-IGEDD)")
    p("La mission juge la méthode G-EAU « robuste ». TERRITEAU en suit les principes : comparaison avec et sans projet, "
      "référence intégrant climat et adaptation, typologie croisée avec sols, climat et accès à la ressource, trois niveaux "
      "de prix, effet induit 0,24, analyses économique (2,5 %) et financière (taux privé, 15 à 25 ans, aides déduites), "
      "quatre cas du guide, coût du m³ libéré, bénéfices non monétarisés tenus à part.")
    tableau(["Point", "G-EAU Adour amont", "TERRITEAU (09/12/2026)", "Statut"], [
        ["Disponibilité de l'eau", "−30 % à 40-50 ans, sauf retenues", "β = 0,20 en 2050 (Garonne), 0,27 (Isle), hors retenues ; prolongé en 2070", "Aligné le 09/12/2026"],
        ["Effet du climat sur les cultures", "Coefficients : besoins +10 %, rendements en sec −5 %", "CropWat + deltas DRIAS RCP4.5 par culture et par sol", "Plus fin ; réchauffement probablement sous-estimé"],
        ["Adaptation des irrigants", "Règles par classe de RFU : abandon, maïs précoce, blé ou tournesol en sec ; semences épargnées", "Mêmes catégories (sorgho, tournesol sec, maïs précoce, abandon) par classe de sol ; maïs semence prioritaire", "Aligné ; parts à valider"],
        ["Filières", "Coefficient 1,9 (VA agricole + filières)", "VA par tonne collectée ; variante coefficient 0,22 / 0,9 en sensibilité", "Écart signalé"],
        ["Emplois", "ΔVA / 30 k€ par emploi", "UTA par type et ratios filières ; emplois équivalents ΔVA / 30 k€ ajoutés", "Deux méthodes"],
        ["Prix", "Bas, moyen, haut (VA de 1 à 5)", "−14 % / +45 % autour du prix olympique (FranceAgriMer 2020-2025)", "Élargi le 09/12/2026"],
        ["Horizon", "50 ans", "40 ans (chronique 2025-2070)", "La mission doute des projections à 50 ans"],
    ], [3, 4.4, 6.2, 3.4], "Tableau 15.1 – TERRITEAU et l'étude G-EAU Adour amont")
    h2("15.2 Enseignements de la mission sur la répartition des volumes")
    puces([
        "Les volumes consommés plafonnent à 75-80 % des volumes attribués (foisonnement 20-25 %). TERRITEAU part des "
        "prélèvements déclarés ; une baisse de l'autorisé passe désormais par le taux d'utilisation (section 6.1).",
        "Les trois scénarios de répartition d'Irrigadour correspondent aux règles du moteur : baisse proportionnelle des quotas "
        "historiques (règle « uniforme »), redistribution des volumes non utilisés (option de réallocation), référence au "
        "maximum consommé (proche de la règle « historique »).",
        "Indicateur de risque : besoin couvert au moins 8 années sur 10 (ajouté, section 5.6).",
        "La mission juge peu crédible une perte de revenu égale à la perte de chiffre d'affaires (adaptation des charges de "
        "25 %). Dans TERRITEAU, les charges opérationnelles par hectare ne baissent pas quand l'eau manque : hypothèse "
        "pessimiste à long terme, défendable à court terme.",
    ])
    h2("15.3 Étude socio-économique des chambres régionales d'agriculture (2022)")
    p("Étude descriptive (2015-2018) et non évaluation de scénarios : statistique publique et comptes de l'agriculture "
      "(volet macroéconomique), environ 7 600 exploitations Cerfrance et 26 000 dossiers fiscaux (volet microéconomique), "
      "panorama des entreprises de l'aval et monographies (fruits, fruits à coque, semences), diagnostics agraires dans "
      "cinq territoires (dont l'Adour amont et le Girou).")
    puces([
        "<b>Définitions</b> : VA hors aides, EBE et revenu disponible = EBE − annuités, identiques à TERRITEAU. Les diagnostics "
        "agraires calculent une VA nette des dépréciations réelles ; TERRITEAU une VA brute.",
        "<b>Typologie</b> : par intensité du lien à l'irrigation (six classes, par exemple plus de 5 % de la SAU en vergers ou "
        "légumes = lien très fort) ; TERRITEAU type par sous-bassin et orientation (OTEX).",
        "<b>Valeur de l'eau</b> : chiffre d'affaires moyen par m³ (5,3 €/m³ pour les exploitations fortement liées à "
        "l'irrigation, 2,4 €/m³ pour les moyennement fortes). TERRITEAU calcule une marge du dernier m³ (≈ 0,65 €/m³ pour T1) : "
        "concepts différents, à ne pas comparer directement.",
        "<b>Données utiles</b> : besoins des fruits à coque à dire d'experts (noix 1 500 m³/ha, noisette 2 000 m³/ha), marge brute "
        "du noyer 4 600 €/ha soit 3,07 €/m³ ; échantillon Cerfrance de 524 exploitations en Dordogne, meilleure référence que "
        "le RICA d'Occitanie pour l'Isle.",
    ])


def financier_tableau():
    r = lire(os.path.join(DON, "referentiels", "irrigation_v3.json"))["equipement"]
    out = []
    for m, v in r.items():
        if m == "Général" or not isinstance(v, dict):
            continue
        g = lambda k: (v.get(k) or {}).get("valeur") if isinstance(v.get(k), dict) else v.get(k)  # noqa: E731
        out.append([m, g("capex_ha"), g("efficience"), g("mo_eur_ha"), g("maintenance_pct"), g("duree_vie"), g("energie_kwh_m3"), g("part_pertes_evaporees")])
    return out


def isle_section():
    f = os.path.join(DON, "territoire_isle.json")
    p("Le PTGE de l'Isle (Dordogne, porté par EPIDOR, programme adopté en juillet 2025) est le PTGE dont les livrables "
      "publiés sont les plus complets dans le recensement (rapport de phase 1 et annexes, synthèse des enjeux, synthèses "
      "des groupes techniques, cadre du programme et tableau des actions, plaquette). Il a été ouvert avec la chaîne "
      "générique, sans modification du moteur, pour tester la transposabilité de la méthode.")
    h2("14.1 Données assemblées")
    puces([
        "Périmètre : sous-secteurs hydrographiques P60 à P66 (Isle de sa source au confluent de la Dronne, et Auvézère), "
        "3 742 km², 219 communes (Dordogne 171, Haute-Vienne 18, Corrèze 16, Gironde 14) ; ces sous-secteurs sont à plus "
        "de 99 % dans le contour Gest'eau du PTGE. Les périmètres de gestion de l'OUGC Dordogne (Isle amont 71, Auvézère 72, "
        "Isle moyenne 73) sont inclus.",
        "Prélèvements d'irrigation déclarés : 8,6 Mm³ en 2018 (BNPE) ; 8,3 à 10,7 Mm³ par an en 2022-2024 (Hub'Eau).",
        "Surface irriguée estimée : 7 043 ha (RA 2020 × RPG 2024, dont 2 442 ha imputés pour les communes sous secret).",
        "Volumes autorisés en été (AUP de l'OUGC Dordogne, arrêté de prolongation de 2023) : Isle amont 1,92 Mm³, Isle "
        "moyenne 9,18 Mm³, Auvézère 1,84 Mm³ (dont 0,69 Mm³ en retenues déconnectées), soit 12,94 Mm³. La nouvelle AUP "
        "(avis de l'IGEDD de 2026) n'a pas pu être lue : aucune réduction future n'est appliquée, hypothèse à remplacer.",
        "Point nodal : DOE à Saint-Laurent-des-Hommes, respecté 5,7 années sur 10 sur 2002-2022 (synthèse des enjeux, "
        "octobre 2023) ; baisse projetée des débits en 2050 : −27 % en été, −8 % en automne.",
        "Mailles SAFRAN : 87 ; réserve utile médiane 119 mm (75 à 200 mm), plus élevée qu'à Garonne Amont. Climat ERA5 2003-2022 "
        "(16 points) : pluie annuelle médiane 521 mm et ET0 797 mm sur la saison simulée.",
        "Typologie : T1 vallée de l'Isle (P64 à P66), T3 amont et Auvézère, T4 polyculture-élevage (14 exploitations, part "
        "calée à 5,8 %), T5 et T6 ; pas de T2 (pas de réseau collectif de type canal). Le fichier des OTEX communales a été "
        "étendu aux 219 communes de l'Isle (même source TACCT, valeurs de Garonne Amont inchangées).",
    ])
    if os.path.exists(f):
        d = lire(f)
        lt = [[f"{t['id']} {t['court']}", n(t["nombre"]), t["sol"], ", ".join(f"{k} {n(v, 1)}" for k, v in t["irrigue"].items()) or "–",
               n(t["v_attribue"])] for t in d["types"]]
        tableau(["Type", "Nombre", "Sol", "Irrigué (ha/expl.)", "Volume attribué (m³)"], lt, [5, 1.6, 2, 6, 2.4], "Tableau 14.1 – Types de l'Isle")
        from moteur import scenario as SC, service, etat as ET
        di = SC.charger_donnees("isle")
        ei = ET.initial(di)   # état initial en mémoire : rien n'est écrit
        ci = service.calculer(di, ei)
        ai = ci["actuel"]
        lt = [[tid, n(x["revenu"]), n(x["ebe"]), n(x.get("volume_preleve", 0)), n(x.get("taux_couverture", 0) * 100, 0) + " %"]
              for tid, x in ai["types_esp"].items()]
        tableau(["Type", "Revenu €/expl.", "EBE €/expl.", "Prélevé m³/expl.", "Part du besoin couverte"], lt, [2.5, 3.5, 3.5, 3.5, 4],
                "Tableau 14.2 – Isle : situation actuelle (Ymax CropWat 10,7 t/ha, non calé)")
        lr = [[s["nom"], n(ci["ev"][s["id"]]["van_eco"] / 1e6, 1), n(ci["ev"][s["id"]]["van_privee"] / 1e6, 1), ci["ev"][s["id"]]["quadrant"]["libelle"]]
              for s in ei["scenarios"] if ci["ev"].get(s["id"])]
        tableau(["Scénario générique", "VAN éco M€", "FNTA M€", "Cas du guide"], lr, [7, 3, 3, 4],
                "Tableau 14.3 – Isle : scénarios génériques du gabarit (leviers non adaptés au territoire)")
        alerte("<b>Diagnostic de la transposition.</b> Les prélèvements déclarés (BNPE 2018 : 8,6 Mm³ pour 6 525 ha irrigués "
               "affectés aux types, soit 1 320 m³/ha) ne couvrent qu'environ 40 % du besoin à l'optimum simulé par CropWat. Le calage "
               "du rendement maximal sur la statistique d'Occitanie donnerait 15,3 t/ha pour le maïs, valeur invraisemblable : il n'a "
               "pas été retenu. Trois explications à départager : surface irriguée surestimée (imputation RA 2020 × RPG), "
               "prélèvements non déclarés dans la BNPE (retenues déconnectées : 3 Mm³ autorisés par l'AUP), besoin CropWat trop "
               "élevé pour la vallée de l'Isle. Les résultats de l'Isle ne sont pas interprétables avant cette vérification ; les "
               "scénarios sont ceux du gabarit, pas le programme de l'Isle.")
    else:
        alerte("Le calcul CropWat de l'Isle (climat Open-Meteo, limité en débit) n'était pas terminé à la génération de ce "
               "rapport : la typologie et les résultats seront ajoutés à la prochaine génération.")
    h2("14.2 Ce que la transposition révèle")
    puces([
        "<b>Cultures absentes</b> : l'agriculture de l'Isle repose aussi sur l'arboriculture (pommes du Limousin, noix, "
        "châtaignes ; environ 2 500 ha de vergers en amont, 1 000 à 1 500 m³/ha/an), les fraises, les truffières, le "
        "maraîchage et l'élevage bovin. Le moteur ne connaît que les grandes cultures et la prairie : il faut des "
        "paramètres CropWat ou OPTIRRIG pour les cultures pérennes, et des types arboricoles.",
        "<b>Références régionales</b> : le RICA et la typologie des irrigants utilisés sont ceux d'Occitanie ; l'Isle est en "
        "Nouvelle-Aquitaine. Les valeurs ont été gardées faute de mieux et sont signalées : à remplacer par le RICA "
        "Nouvelle-Aquitaine.",
        "<b>Programme sans coûts</b> : le tableau des actions de l'Isle (mai 2024) donne axe, maître d'ouvrage, état "
        "d'avancement et enjeux, mais pas de coûts ni d'effets chiffrés : il ne peut pas entrer dans la VAN sans chiffrage.",
        "<b>Ressources de substitution</b> : retenues déconnectées et collinaires, sources et forages remis en service, "
        "raccordement aux réseaux collectifs alimentés par l'Isle ; le levier « retenue » du moteur ne représente qu'une "
        "partie de ces options.",
    ])


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(RACINE), "Rapports_2026-12", "TERRITEAU_rapport_methodologique.pdf")
    print(construire(out))
