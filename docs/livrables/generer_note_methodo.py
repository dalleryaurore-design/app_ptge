# -*- coding: utf-8 -*-
"""Génère la note méthodologique TERRITEAU (Word) à destination des chercheurs de l'INRAE, pour relecture et retours.

    python docs/livrables/generer_note_methodo.py
    powershell -NoProfile -ExecutionPolicy Bypass -File docs/livrables/convertir_pdf.ps1 <docx produit>

Tous les résultats sont recalculés par le moteur à chaque génération (_note_calculs.py) : territoire Garonne Amont,
registre initial, référence par défaut. Les figures sont écrites dans docs/livrables/figures/note_*.png.
Variable d'environnement NOTE_MC=0 pour sauter le Monte-Carlo (génération plus rapide).
"""
import datetime as dt
import os
import sys

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ICI)
from _outils_docx import (encadre, formule, h, image, nouveau, page_titre, para, puces, numeros, saut,  # noqa: E402
                          sommaire, tableau)
import _note_calculs as NC  # noqa: E402

FIG = NC.FIG
DATE = "8 décembre 2026"
VERSION = "TERRITEAU 0.9 (moteur à chronique annuelle)"


def n(v, d=0):
    if v is None:
        return "–"
    s = f"{v:,.{d}f}".replace(",", " ").replace(".", ",")
    return s.replace("-", "−")


def m(v, d=1):
    """Montant en M€ (ou Mm³) à partir d'unités."""
    return n(None if v is None else v / 1e6, d)


def coupe(t, k):
    return t if len(t) <= k else t[:k].rsplit(" ", 1)[0] + " …"


def joli(v):
    return "oui" if v is True else "non" if v is False else n(v, 2).rstrip("0").rstrip(",") if isinstance(v, float) else str(v)


def pc(v, d=0):
    return "–" if v is None else n(v * 100, d) + " %"


# ---------------------------------------------------------------------------------------------------------------------
# Questions posées à l'INRAE : citées dans le texte et reprises dans la grille de retours (partie 12)
# ---------------------------------------------------------------------------------------------------------------------
Q = [
    # code, thème, renvoi, titre court, ce que fait TERRITEAU aujourd'hui, question
    ("A1", "Agronomie", "4.2", "Format des abaques",
     "Abaque culture × PRA × stratégie (pluviale, résilience, optimisée, confort) × sol (3 classes) × année type × "
     "calendrier de restriction × climat → (volume apporté, rendement). Produit provisoirement par CropWat.",
     "Ce format correspond-il à ce qu'OPTIRRIG peut produire ? Préférez-vous livrer un rendement relatif et des Ymax "
     "séparés (fichier ymax.csv prévu) ? Quelles dimensions faut-il ajouter ou retirer (date de semis, variété) ?"),
    ("A2", "Agronomie", "4.2", "Nombre de points et forme de la courbe",
     "Enveloppe concave des 4 couples, interpolation linéaire. Pour le maïs de T1, deux points seulement sont gardés : "
     "la valeur marginale de l'eau est constante (≈ 0,23 €/m³) jusqu'au plafond.",
     "OPTIRRIG peut-il simuler des volumes plafonds saisonniers (par ex. 0 à 300 mm par pas de 25 mm) avec une "
     "conduite optimisée sous quota ? Sinon, quelle forme fonctionnelle ajuster (exponentielle, quadratique) ?"),
    ("A3", "Agronomie", "4.2", "Stratégies sous quota",
     "Les stratégies sont des règles de déclenchement (épuisement de la RFU). L'économie raisonne en volume "
     "attribué par l'OUGC.",
     "Comment passer d'une règle de déclenchement à une réponse au volume attribué ? Faut-il un calendrier "
     "d'apports optimisé par OPTIRRIG pour chaque quota ?"),
    ("A4", "Agronomie", "2.3", "Années types et pondération",
     "Trois années (médiane 0,8 ; sèche 1/5 0,1 ; sèche 1/10 0,1). La sèche 1/5 est la moyenne des années au-delà "
     "du 80e centile du déficit climatique, donc elle inclut la 1/10. Pas d'année humide.",
     "Cette pondération est-elle défendable ? Faut-il passer à une série chronologique (20 à 30 campagnes) et "
     "calculer l'espérance sur la série, ou ajouter une année humide (guide p. 63) ?"),
    ("A5", "Agronomie", "2.2", "Climat futur",
     "Facteurs moyens (besoin ×1,121 ; rendement en sec ×0,936) tirés de l'abaque maïs en sol moyen, appliqués à "
     "toutes les cultures. Horizon 2050 = fin de siècle RCP4.5 ; montée linéaire par fraction d'horizon.",
     "Faut-il des abaques par horizon (H2, H3, TRACC +2,7 °C / +4 °C) et par culture ? Quelle chaîne climatique "
     "recommandez-vous (Explore2, DRIAS-2020) et combien de modèles ?"),
    ("A6", "Agronomie", "7.1", "Effets des leviers agronomiques",
     "Esquive : besoin −15 %, Ymax −3 %, Y0 +8 % ; couverts : besoin −4 %, Y0 +6 % ; sorgho et soja : courbes "
     "de l'abaque. Valeurs génériques reprises du démonstrateur.",
     "OPTIRRIG peut-il simuler ces leviers (variétés précoces, semis avancés, réserve utile) pour remplacer les "
     "facteurs ? Quelles références locales citer en attendant ?"),
    ("B1", "Typologie", "6.3", "Construction de la typologie",
     "Six types construits automatiquement (typologie DRAAF des irrigants, RA 2020, RPG 2024, RICA Occitanie), "
     "non validés. Le guide recommande environ 5 types couvrant 90 % de la SAU irriguée et une typologie "
     "pédoclimatique croisée (p. 45-56).",
     "La méthode est-elle acceptable pour une première itération ? L'INRAE peut-il obtenir du SRISE (DRAAF) les "
     "surfaces irriguées et les comptes par type (guide p. 50) ?"),
    ("B2", "Typologie", "6.4", "Volume par type",
     "BNPE 2018 (une année) réparti au prorata des surfaces irriguées (≈ 1 660 m³/ha).",
     "Avez-vous accès à des volumes OUGC agrégés par type ou par périmètre élémentaire ? Une moyenne "
     "pluriannuelle BNPE est-elle préférable ?"),
    ("B3", "Typologie", "4.7", "Double compte de l'irrigation dans le RICA",
     "Les charges RICA moyennes contiennent déjà l'irrigation de l'échantillon. On la retire avec 10 % de SAU "
     "irriguée, 1 700 m³/ha et un parc 70/30 (estimations). Effet sur le revenu, pas sur la VAN.",
     "La correction vous paraît-elle juste ? Le SRISE peut-il fournir la part irriguée de l'échantillon RICA ?"),
    ("B4", "Typologie", "4.8", "Seuil de revenu et dispersion",
     "Seuil 15 000 € par UTA familiale ; revenus d'un type supposés normaux, écart-type = 0,5 × EBE.",
     "Quelle dispersion retenir (quartiles du RICA par OTEX) ? Quel seuil (SMIC, revenu de référence) ?"),
    ("C1", "Économie", "2.4", "Chronique annuelle",
     "Scénario et référence simulés en 2026, 2040, 2050, 2070 ; interpolation linéaire entre ces années ; valeur "
     "constante après 2070 ; montée en charge linéaire des leviers.",
     "Ce schéma suffit-il (guide p. 63 et annexe 5 p. 118) ou faut-il simuler chaque année ?"),
    ("C2", "Économie", "2.5", "Contenu du flux économique",
     "Flux = ΔVA agricole + ΔVA filières + transferts réintégrés − fonctionnement des ouvrages − renouvellement brut "
     "du matériel. Aides PAC hors VA ; travail familial libéré non valorisé (0 %) ; 60 % des charges de structure "
     "sont des consommations intermédiaires.",
     "Ces conventions sont-elles conformes à votre lecture du guide ? Faut-il valoriser le travail libéré ?"),
    ("C3", "Économie", "2.5", "Taux et durées",
     "2,5 % sur 40 ans (collectivité) ; 6 % sur 20 ans (irrigants) ; pas de valeur résiduelle sur 40 ans (guide "
     "p. 68-69), valeur résiduelle dans les cadres « programme 5 ou 10 ans ».",
     "Retenez-vous ces valeurs ? Faut-il un taux décroissant au-delà de 30 ans (France Stratégie) ?"),
    ("C4", "Économie", "4.9", "Filières et effets induits",
     "VA de la collecte 22 €/t, 0,35 emploi pour 1 000 t ; effets induits 0,24 € par € de VA, montrés à part.",
     "Avez-vous des références de VA « sortie de filière » (guide p. 57, 64-65) pour la Garonne amont ?"),
    ("C5", "Économie", "2.5", "Dénominateur du coût par m³",
     "Volume gagné = baisse du besoin V95 en année médiane + eau nouvelle mobilisée.",
     "Faut-il plutôt rapporter le coût au prélèvement évité en année sèche, ou au déficit évité au point nodal ?"),
    ("C6", "Économie", "9.2", "Prix agricoles",
     "Prix constants (euros 2025), moyenne olympique FranceAgriMer 2020/21-2024/25 ; pas de lien prix-rendement.",
     "Quel jeu de prix recommandez-vous pour 40 ans ? Faut-il des prix régionaux ou des primes de contrat ?"),
    ("C7", "Économie", "2.5", "FNTA par acteur",
     "VAN financière agrégée des irrigants ; le module acb.py (FNTA par acteur, taux de subvention d'équilibre, "
     "quatre cas) est testé sur l'annexe 6 mais pas encore branché par type.",
     "Le FNTA par type d'exploitation et par filière est-il prioritaire pour vous ?"),
    ("C8", "Économie", "11", "Non marchand et autres usages",
     "Bénéfices pour les milieux non monétarisés ; coût d'opportunité hydroélectrique prévu (prix de pointe), pas "
     "encore calculé.",
     "Quelles valeurs de référence (transfert de bénéfices) utiliser, ou faut-il rester en analyse multicritère ?"),
    ("D1", "Hydrologie", "4.10", "Indicateur au point nodal",
     "Déficit quinquennal à Marquefave tiré des études (PGE, livrable PTGA) ; une économie agricole compte pour "
     "12 % (7 à 17 %) sur le déficit, valeur reprise de l'étude Eaucéa 2020.",
     "Comment remplacer cette efficience par une source primaire (MAELIA, modèle du PGE) ?"),
    ("D2", "Hydrologie", "4.3", "Ressource future",
     "La disponibilité de la ressource vaut 1 : la baisse des débits (Explore2) n'est pas représentée ; seul le "
     "volume prélevable baisse (−20,4 %).",
     "Faut-il un facteur de disponibilité par année type et par horizon, et d'où le tirer ?"),
    ("E1", "Risque", "9.3", "Monte-Carlo",
     "Lois triangulaires indépendantes sur 14 hypothèses ; pas de corrélation entre les prix.",
     "Faut-il corréler les prix (maïs, sorgho, blé) ? Quelle matrice ou quelles séries utiliser ?"),
    ("E2", "AMC", "2.6", "Analyse multicritère",
     "9 critères normalisés de 0 à 1 entre les scénarios comparés ; poids par collège (valeurs d'exemple) ; pas "
     "de note globale ; scénarios non dominés.",
     "La normalisation relative est-elle acceptable ? Faut-il des seuils d'indifférence ou une autre méthode ?"),
]
QD = {q[0]: q for q in Q}


def question(d, code):
    q = QD[code]
    encadre(d, f"Question {code} pour l'INRAE – {q[3]}", [f"__Aujourd'hui :__ {q[4]}", f"**Question :** {q[5]}"],
            fond="FFF4E5", bord="B34000")


# ---------------------------------------------------------------------------------------------------------------------
def chiffres_cropwat():
    BES = NC.lire("cropwat", "garonne_amont_besoins.json")
    if not BES:
        return None, []
    mt, p = BES["meta"], BES["perimetre"]["volume_m3"]
    bes = {}
    for c in ("MIS", "SOJ", "SOG"):
        xs = [v["besoin_mm"][c] for v in BES["communes"].values() if c in v["besoin_mm"]]
        if xs:
            xs.sort(key=lambda s: s["mediane"])
            bes[c] = xs[len(xs) // 2]
    noms = {"MIS": "maïs", "SOJ": "soja", "SOG": "sorgho"}
    txt = (f"Série {mt['annees'][0]}–{mt['annees'][1]} ({mt['n_annees']} campagnes, climat : {mt['source_court']}). "
           + " ; ".join(f"besoin net du {noms[c]} (commune médiane) : {n(s['mediane'])} mm en année médiane, "
                        f"{n(s['p80'])} mm une année sur cinq" for c, s in bes.items())
           + f". Volume net théorique sur les surfaces irriguées estimées : {n(p['mediane']/1e6, 1)} Mm³ en année "
           f"médiane, {n(p['p80']/1e6, 1)} Mm³ une année sur cinq et {n(p['p90']/1e6, 1)} Mm³ une année sur dix.")
    lignes = []
    for code, sb in sorted(BES["sous_bassins"].items(), key=lambda kv: -kv[1]["volume_m3"]["p80"])[:8]:
        v = sb["volume_m3"]
        lignes.append([code, n(v["mediane"] / 1e6, 2), n(v["p80"] / 1e6, 2), n(v["p90"] / 1e6, 2)])
    return txt, lignes


def main():
    mc_n = int(os.environ.get("NOTE_MC", "60"))
    R = NC.calculer(mc_n)
    F = NC.figures(R)
    D, ET, C = R["D"], R["ET"], R["C"]
    tr = D["territoire"]
    A = C["actuel"]["esp"]
    S0 = C["res"]["S0"]["esp"]
    EV = C["ev"]
    ids = [s for s in ("S1", "S2", "S3", "S4") if s in EV]
    TA = C["actuel"]["annees"]["mediane"]["types"]
    T1 = TA["T1"]
    mais = next(l for l in T1["lignes"] if l["culture"] == "mais_grain")
    hyp = {x["cle"]: x for x in D["hypotheses"]}
    nb_expl = sum(t["nombre"] for t in D["types"])

    d = nouveau("TERRITEAU – note méthodologique")
    page_titre(d, "Note méthodologique · document de travail pour relecture",
               "TERRITEAU",
               "Analyse économique et financière des PTGE à composante agricole : méthode, données, résultats sur la "
               "Garonne amont et questions pour l'INRAE",
               [f"{VERSION}",
                "À l'attention des chercheurs de l'INRAE (UMR G-EAU et équipe OPTIRRIG)",
                f"Version du {DATE} – remplace la note de décembre 2026 (version du 6/12)",
                "Valeurs provisoires : la typologie, plusieurs hypothèses et les leviers génériques restent à valider."])

    encadre(d, "Ce que nous attendons de votre relecture", [
        "Vérifier que la méthode respecte le guide INRAE (Loubier, Garin, Hassenforder, Lejars, 2019) et signaler "
        "les écarts.",
        f"Répondre aux **{len(Q)} questions** signalées dans le texte par un encadré orange (codes A1 à E2) ; elles sont "
        "reprises dans la **grille de retours de la partie 12**, à remplir directement dans ce fichier Word "
        "(suivi des modifications ou commentaires bienvenus).",
        "Indiquer les données ou références que l'INRAE peut fournir : abaques OPTIRRIG et Ymax, accès SRISE, "
        "références de leviers, modèles hydrologiques.",
        "Tous les chiffres de cette note sont produits par le moteur le jour de la génération ; chacun peut être "
        "refait à la main à partir des formules (annexe A) ou retrouvé dans le code (annexe C).",
    ], fond="FFF4E5", bord="B34000")
    sommaire(d)
    saut(d)

    # =================================================================================================================
    h(d, "1. Objet, statut et message principal")
    para(d, "TERRITEAU est une application web qui réalise l'**analyse économique et financière d'un projet de "
            "territoire pour la gestion de l'eau (PTGE)** selon le guide INRAE, et qui sert de support à la "
            "concertation. Elle a deux espaces : **ANALYSE**, pour le bureau d'études, qui suit les phases du guide "
            "(cadrage, année zéro, sans projet, avec projet, analyse économique et financière, autres effets, "
            "restitution) ; **ANIMATION** (anciennement AGORA), pour l'animateur du PTGE, qui prépare les ateliers, "
            "montre les résultats et teste des variantes en direct.")
    para(d, "Cette note décrit la méthode telle qu'elle est codée au 8 décembre 2026, l'applique au PTGE **Garonne "
            "Amont** (territoire test) et liste les questions sur lesquelles nous avons besoin de l'avis de l'INRAE. "
            "Elle remplace la note du 6 décembre, qui décrivait un moteur à un seul horizon et un territoire de "
            "démonstration.")
    encadre(d, "En résumé", [
        "**Méthode** : différence entre un futur avec programme d'actions et un **futur sans programme (S0)**, "
        f"année par année de {C['ctx']['annee_zero']} à {C['ctx']['annee_zero'] + 40} ; VAN économique à 2,5 % sur "
        "40 ans, VAN financière des irrigants (FNTA) à 6 % sur 20 ans ; coût public, coût par m³, analyse "
        "distributive, analyse multicritère sans note globale, sensibilité et Monte-Carlo.",
        f"**Agronomie** : {nb_expl} exploitations résumées en {len(D['types'])} types ; rendements calculés par des "
        "courbes rendement-volume tirées d'un **abaque au format OPTIRRIG**, produit provisoirement avec CropWat ; "
        "l'eau est allouée par tranches de 10 mm à la culture qui la valorise le mieux.",
        f"**Garonne amont aujourd'hui** (moyenne des années types) : revenu agricole {m(A['revenu'])} M€/an, "
        f"{n(A['nb_sous_seuil'])} exploitations sur {nb_expl} sous le seuil de revenu, prélèvement "
        f"{m(A['preleve_agri'], 2)} Mm³ pour un besoin de {m(A['besoin_v95'], 1)} Mm³.",
        f"**Sans projet en 2050** (climat RCP4.5 fin de siècle, volume prélevable −{n(tr['reduction_reglementaire_pct'], 1)} %) : "
        f"revenu {m(S0['revenu'])} M€/an, {n(S0['nb_sous_seuil'])} exploitations sous le seuil.",
        "**Scénarios** : " + " ; ".join(f"{s} {R['sc'][s]['nom'].split('(')[0].strip()} : VAN économique {m(EV[s]['van_eco'])} M€, "
                                        f"VAN des irrigants {m(EV[s]['van_privee'])} M€" for s in ids) + ".",
        "**Limites principales** : courbes CropWat provisoires, leviers génériques non calés localement, typologie "
        "non validée, indicateur hydrologique repris d'une étude. Les résultats ne sont pas encore publiables.",
    ])
    image(d, F["chaine"], 16, "Figure 1 – Chaîne de calcul de TERRITEAU")

    # =================================================================================================================
    h(d, "2. Le cadre méthodologique")
    h(d, "2.1 Référence : le guide INRAE", 2)
    para(d, "La méthode suit le guide « Analyse économique et financière des PTGE à composante agricole – principes "
            "méthodologiques » (Loubier S., Garin P., Hassenforder E., Lejars C., Irstea-Cirad UMR G-Eau, avec "
            "l'agence de l'eau Adour-Garonne, 2019), cité « guide » avec ses pages. L'espace ANALYSE reprend ses sept "
            "phases (`moteur/guide_inrae.py`). Pour chaque phase, l'écran affiche ce que demande le guide, les "
            "chiffres du PTGE et ce qui manque encore.")
    g = R["grille"]["territeau"]
    para(d, f"L'onglet « Méthode » contient une grille de **{R['grille']['total']} exigences** tirées du guide INRAE, "
            f"du guide SAGE (2008) et du forum Gest'eau. TERRITEAU en couvre {g['oui']} entièrement, "
            f"{g['partiel']} en partie, et {g['non']} pas encore (partie 11). Les exemples de l'annexe 6 du guide "
            "servent de **test de référence** (`tests/test_guide_annexe6.py`).")

    h(d, "2.2 Le scénario de référence (sans projet, S0)", 2)
    para(d, "Toute l'analyse est un **différentiel** entre un scénario et la référence (guide p. 23, 48 et 63). La "
            "référence n'est pas la situation actuelle : c'est le futur sans programme d'actions, avec le changement "
            "climatique, la baisse du volume prélevable, l'évolution des prix et des charges, l'adaptation spontanée "
            "et l'évolution des structures. La situation actuelle (« année zéro ») sert de point de départ.")
    tableau(d, ["Composante", "Variantes", "Valeur par défaut", "Ce qu'elle modifie"], [
        ["Trajectoire climatique", " · ".join(t["id"] for t in D["trajectoires_climat"]),
         "central : DRIAS RCP4.5, 2071-2100", "Besoin (V95), rendement en sec (Y0) et maximal (Ymax), disponibilité"],
        ["Marchés agricoles", " · ".join(D["marches"]) if isinstance(D["marches"], dict) else "3 variantes", "tendanciel (facteur 1)", "Prix des produits"],
        ["Énergie et intrants", " · ".join(D["intrants"]) if isinstance(D["intrants"], dict) else "3 variantes", "tendanciel", "Charges opérationnelles, énergie"],
        ["Adaptation spontanée", " · ".join(D["adaptations"]) if isinstance(D["adaptations"], dict) else "3 variantes", "modérée",
         "Part du maïs qui passe au sorgho ou au tournesol selon le sol"],
        ["Structures", " · ".join(D["structures"]) if isinstance(D["structures"], dict) else "3 variantes", "tendance",
         "Nombre d'exploitations et emplois (−20 % d'exploitations en 2050)"],
        ["Volume prélevable", f"{n(hyp['reduction_reglementaire_pct']['min'])} à {n(hyp['reduction_reglementaire_pct']['max'])} %",
         f"−{n(tr['reduction_reglementaire_pct'], 1)} %", "Volume disponible pour l'agriculture"],
    ], [3.4, 4.4, 3.6, 5.2], taille=8.5)
    para(d, "La trajectoire est atteinte progressivement par une **fraction d'horizon** : "
            + ", ".join(f"{a} : {n(v, 2)}" for a, v in D["horizons"].items())
            + ". Un facteur x de la trajectoire devient, une année donnée, 1 + (x − 1) × fraction. La trajectoire "
            "« sans changement climatique » sert au croisement demandé par le comité (chaque scénario avec et sans "
            "changement climatique, partie 9.4).")
    question(d, "A5")

    h(d, "2.3 La variabilité climatique : trois années types", 2)
    tableau(d, ["Année type", "Poids", "Calendrier de restriction", "Fiabilité d'une retenue", "Usage"], [
        [a["libelle"], n(a["poids"], 1), a["calendrier"], n(a.get("fiabilite_retenue"), 2),
         {"mediane": "Résultats courants, compte des exploitations, coût par m³",
          "seche5": "Prélèvements à l'étiage, répartition de l'eau, déficit au point nodal",
          "seche10": "Résilience : revenu agricole en année très sèche"}.get(a["id"], "")] for a in D["annees_types"]
    ], [3.4, 1.4, 3, 2.6, 6.2], taille=9)
    para(d, "Chaque calcul est refait pour les trois années ; la « moyenne pluriannuelle » est la moyenne pondérée "
            "0,8 × médiane + 0,1 × sèche 1/5 + 0,1 × sèche 1/10. Les courbes de l'abaque sont propres à chaque type "
            "d'année et à son calendrier de restriction : C0 aucune, C2 interdiction du 5 au 18 août, C3 arrêt au "
            "1er août (calendriers provisoires, à caler sur les arrêtés sécheresse). La note du 6 décembre indiquait "
            "par erreur des poids 0,7 / 0,2 / 0,1 dans une partie : les poids appliqués sont bien 0,8 / 0,1 / 0,1.")
    para(d, "**Pourquoi plusieurs années types ?** Le revenu et le déficit d'étiage dépendent surtout des mauvaises "
            "années : une moyenne seule masquerait la perte de revenu et les restrictions d'une année sèche, qui "
            "justifient souvent les projets. Avec OPTIRRIG, le type d'année est déjà dans l'abaque (couples "
            "volume-rendement par année) ; avec CropWat, TERRITEAU le reconstruit à partir des quantiles des 20 "
            "campagnes simulées.")
    question(d, "A4")

    h(d, "2.3 bis Le climat futur : la TRACC lue dans les abaques", 2)
    para(d, "Chaque horizon lit directement les couples volume-rendement de l'abaque pour son climat, culture par "
            "culture, sol par sol et PRA par PRA. Il n'y a plus de facteur unique calculé sur le maïs en sol moyen. "
            "La trajectoire de référence est la TRACC (décret n° 2026-23 et arrêté du 23 janvier 2026) : +2 °C en "
            "2030, +2,7 °C en 2050, +4 °C en 2100 par rapport à l'ère préindustrielle. Entre deux ancres, les "
            "couples de chaque stratégie sont interpolés en ligne droite.")
    tableau(d, ["Trajectoire", "2025", "2050", "2070"], [
        [t["libelle"][:70], *[str((t.get("ancres") or {}).get(a, "–")).replace("{", "").replace("}", "").replace("'", "")
                              for a in ("2025", "2050", "2070")]] for t in D["trajectoires_climat"]
    ], [9, 2, 3.4, 2.2], taille=8.5)
    para(d, "« ref » = série observée 2003-2022 (ERA5) ; « H2 » et « H3 » = même série corrigée des écarts DRIAS "
            "(ALADIN63-CNRM-CM5, RCP4.5) vers 2041-2070 et 2071-2100. **Hypothèse à remplacer** : la correspondance "
            "entre RCP4.5 et les niveaux de réchauffement de la TRACC sera remplacée par les projections DRIAS par "
            "niveau de réchauffement dès qu'elles seront dans l'abaque. Le blé et la prairie, hors abaque, gardent "
            "un facteur global.")

    h(d, "2.4 L'année zéro et la chronique annuelle", 2)
    para(d, f"L'analyse commence en **{C['ctx']['annee_zero']}** (année zéro) et dure {C['ctx']['duree_analyse']} ans. "
            "Le différentiel change chaque année avec le climat (guide p. 63 et annexe 5 p. 118). Le moteur simule "
            "le scénario et la référence à l'année zéro et aux horizons 2040, 2050 et 2070, puis :")
    puces(d, ["entre deux années simulées, le bénéfice est **interpolé en ligne droite** ;",
              "après 2070, il reste constant ;",
              "chaque levier monte en charge linéairement sur sa durée de déploiement : montée(t) = min(1 ; t / durée) ;",
              "les investissements ont lieu l'année 0 et sont **renouvelés** à la fin de chaque durée de vie, dans la "
              "limite de la période d'analyse."])
    formule(d, "flux net(t) = montée(t) × bénéfice(t) − investissements(t) − fonctionnement(t)")
    para(d, "Deux cadres plus courts sont disponibles (« programme sur 5 ans » et « sur 10 ans », horizons 2031 et "
            "2036). Seuls ces cadres comptent une valeur résiduelle des investissements non amortis. Sur 40 ans, "
            "le guide (p. 68-69) recommande de ne pas la compter.")
    question(d, "C1")

    h(d, "2.5 Les indicateurs de l'analyse coûts-bénéfices", 2)
    para(d, "**VAN économique (point de vue de la collectivité).** Elle compte la valeur ajoutée créée et le coût "
            "réel des ressources. Les aides, redevances et tarifs sont des **transferts** entre acteurs : ils "
            "s'annulent et sont réintégrés dans le flux.")
    formule(d, "bénéfice(t) = ΔVA agricole + ΔVA filières + Δtransferts − Δfonctionnement des ouvrages − Δrenouvellement du matériel")
    formule(d, "VAN = Σ (t = 0 → 40) flux net(t) / (1 + 2,5 %)ᵗ        (guide p. 77)")
    para(d, "Les **effets induits** sur le commerce et les services (0,24 € par € de VA agricole et filière) sont "
            "présentés à part (« VAN avec effets induits ») : le guide (p. 72) met en garde contre le double compte.")
    para(d, "**VAN financière des irrigants (FNTA).** Écart d'EBE des exploitations irrigantes, moins leurs annuités "
            "d'irrigation et leurs investissements nets d'aide, actualisé à 6 % sur 20 ans (guide p. 78-80). Le moteur "
            "calcule aussi le **TRI** (taux qui annule la VAN), le **temps de retour** et le **taux d'aide "
            "d'équilibre** des irrigants :")
    formule(d, "taux d'aide d'équilibre = 1 − gains actualisés des irrigants / investissements actualisés des irrigants")
    para(d, "**Coût public.** Aides à l'investissement (à chaque renouvellement) et aides au fonctionnement, "
            "actualisées à 2,5 % sur 40 ans. C'est un transfert : il n'entre pas dans la VAN économique, mais dans "
            "l'analyse multicritère et le plan de financement.")
    para(d, "**Coût par m³.** Coût annuel des actions (investissements annualisés à 2,5 % + fonctionnement) divisé "
            "par le volume gagné en année médiane. Ce volume est la somme de deux termes : le volume économisé "
            "(baisse du besoin V95, fuites d'eau potable évitées) et le volume mobilisé (retenues, réutilisation). "
            "Chaque levier est aussi évalué seul face à la référence (VAN par action, guide p. 73 et 77).")
    para(d, "**Récupération des coûts des retenues** (note AFB-AEAG-AERMC 2018) : recettes du tarif rapportées au "
            "fonctionnement (taux 1), puis au coût complet avec l'annuité de la part non aidée (taux 2). Le moteur "
            "en déduit les tarifs d'équilibre.")
    para(d, "**Les quatre cas du guide** (p. 31) : souhaitable et rentable, souhaitable mais à aider, rentable mais à "
            "dissuader, non réalisable. Ils sont déduits du signe de la VAN économique et du FNTA.")
    para(d, "**Majoration ERC.** Les investissements d'infrastructure (retenues) sont majorés de "
            f"{n(hyp['majoration_erc_pct']['valeur'])} % pour la séquence éviter-réduire-compenser (guide p. 69-70), "
            f"testée de {n(hyp['majoration_erc_pct']['min'])} à {n(hyp['majoration_erc_pct']['max'])} %.")
    question(d, "C2")
    question(d, "C3")
    question(d, "C5")
    question(d, "C7")

    h(d, "2.6 L'analyse multicritère : pas de note globale", 2)
    para(d, "Neuf critères sont calculés pour chaque scénario et restent séparés. Chaque critère est ramené de 0 (le "
            "moins bon des scénarios comparés) à 1 (le meilleur). L'outil donne ensuite le **classement propre à "
            "chaque collège**, selon ses propres poids, puis les **scénarios non dominés** (Pareto). Il indique aussi "
            "la **robustesse** : le nombre de collèges qui placent chaque scénario en tête.")
    tableau(d, ["Critère", "Sens", "Unité"],
            [[c[1], "plus haut = mieux" if c[2] > 0 else "plus bas = mieux", c[3]] for c in R["criteres"]], [10, 3.5, 3.1])
    question(d, "E2")

    h(d, "2.7 Le risque", 2)
    puces(d, ["**Tornade** : la VAN est recalculée en faisant varier une hypothèse à la fois entre ses bornes (prix, "
              "énergie et intrants, climat, adaptation spontanée, taux d'actualisation, baisse du volume prélevable, "
              "ERC, travail familial).",
              "**Encadrement** : un scénario pessimiste réunit toutes les bornes défavorables, un optimiste toutes "
              "les bornes favorables (`moteur/risques.py`) ; c'est un encadrement volontairement large.",
              "**Monte-Carlo** : tirages indépendants dans une loi triangulaire (borne basse, valeur retenue, borne "
              "haute) pour chaque hypothèse incertaine du registre. Les conventions de calcul (taux, durées, seuils) "
              "en sont exclues : ce sont des choix, pas des incertitudes.",
              "**Croisement climatique** : chaque scénario est évalué avec et sans changement climatique."])

    # =================================================================================================================
    h(d, "3. Architecture, vérification et reproductibilité")
    para(d, "L'application est écrite en Python (Flask). Son interface suit le Système de design de l'État (DSFR). "
            "Elle n'a pas de base de données : les données du territoire sont des fichiers JSON et CSV, l'état du "
            "projet (valeurs saisies, scénarios, registre, séances) un fichier JSON historisé. Les référentiels "
            "partagés (coûts, programme d'actions, points nodaux, résultats) peuvent être lus et écrits dans "
            "**Grist**.")
    tableau(d, ["Module", "Rôle"], [
        ["`moteur/scenario.py`", "Contexte, préparation des types (trajectoire, année type, leviers), offre en eau, simulation, agrégation, coûts des actions, chronique, évaluation (VAN, TRI, FNTA, coût public, coût par m³, aide d'équilibre), sensibilité."],
        ["`moteur/exploitation.py`", "Exploitation type : allocation de l'eau par tranches de 10 mm, compte de résultat, seuil de revenu."],
        ["`moteur/courbes.py`", "Lecture des abaques, enveloppe concave, Y0, Ymax, V95, rendements maximaux INRAE (ymax.csv)."],
        ["`moteur/financier.py`", "Coût complet de l'irrigation (méthode app_cout_irrigation_v3), annuités, compte de résultat de l'annexe 5."],
        ["`moteur/repartition.py`", "Règles de partage d'un volume entre types, réallocation, indicateurs d'équité."],
        ["`moteur/programme.py`", "Programme d'actions adopté (fichier ou Grist), traduction en leviers, indicateur au point nodal."],
        ["`moteur/risques.py`", "Encadrement optimiste / pessimiste, Monte-Carlo."],
        ["`moteur/acb.py`", "Fonctions génériques du guide (VAN par acteur, FNTA, annuité, taux de subvention d'équilibre, quatre cas), testées sur l'annexe 6, **pas encore appelées par les écrans**."],
        ["`moteur/amc.py`", "Critères, normalisation, classements par collège, non dominés, robustesse."],
        ["`moteur/guide_inrae.py`, `methodologie.py`", "Structure de l'espace ANALYSE selon le guide ; onglet Méthode (grille de 35 éléments, glossaire)."],
        ["`moteur/service.py`", "Calcul de tout ce qu'affichent les écrans, avec cache ; croisement climatique, sensibilité aux prix, risque."],
        ["`moteur/export_excel.py`", "Classeur avec hypothèses, résultats et formules vivantes pour vérification."],
        ["`outils/`", "Préparation reproductible des données : périmètre, RPG, RA 2020, BNPE, CropWat, abaque, typologie, territoire."],
    ], [4.6, 12], taille=9)
    para(d, "**Contrôles automatiques** (tous réussis à la date de la note) :")
    puces(d, ["`tests/test_moteur.py` : 15 tests (forme des courbes, cohérence des comptes, conservation du volume par "
              "les règles, neutralité des transferts dans la VAN, non dominés…) ;",
              "`tests/test_guide_annexe6.py` : 5 tests qui reproduisent les exemples chiffrés de l'annexe 6 du guide ;",
              "`tests/test_annexe5_v3.py` : 43 contrôles (VA par soustraction = VA par addition, compte de l'irrigation "
              "v3, TRI, ERC, récupération des coûts, prix FranceAgriMer, Ymax INRAE, risque) ;",
              "`tests/test_cadres_climat.py` : 29 contrôles (croisement climatique, cadres 5 et 10 ans, valeur "
              "résiduelle, prix du maïs) ; tests de l'échange avec Grist."])
    para(d, "Un calcul complet (actuel, référence, quatre scénarios, évaluations, multicritère) prend quelques secondes, "
            "ce qui permet de recalculer en atelier. L'export Excel permet à un économiste de refaire les calculs sans "
            "lire le code.")

    # =================================================================================================================
    h(d, "4. Le modèle de calcul pas à pas (fil rouge : l'exploitation type T1)")
    para(d, "T1 représente les grandes cultures irriguées de la vallée de la Garonne : "
            f"{n(T1['n'])} exploitations de {n(T1['sau'], 1)} ha de SAU dont {n(T1['irr_ha'], 1)} ha irrigués, sol moyen, "
            "pompage en rivière en zone de répartition des eaux. Tous les nombres ci-dessous sont ceux de la "
            "situation actuelle, en année médiane.")
    h(d, "4.1 Les exploitations types", 2)
    para(d, "Chaque type est décrit par : nombre d'exploitations ; petite région agricole (PRA) et sol ; accès à "
            "l'eau et matériel (parts d'enrouleurs et de pivots, efficience) ; assolement irrigué et en sec ; volume "
            "attribué ; travail (UTA totales et familiales) ; charges de structure, aides et annuités tirées du RICA "
            "et ramenées à l'hectare ; atelier d'élevage éventuel ; répartition entre sous-bassins.")
    tableau(d, ["Type", "Nb", "SAU (ha)", "Irrigué (ha)", "Sol", "Accès", "Efficience", "Volume (m³)", "UTA fam."], [
        [f"{t['id']} {t['court'] if 'court' in t else ''}", n(t["nombre"]),
         n(sum(t["irrigue"].values()) + sum(t["pluvial"].values()), 1), n(sum(t["irrigue"].values()), 1),
         t["sol"], (t.get("source_eau") or "aucun")[:24], n(t.get("efficience"), 3) if sum(t["irrigue"].values()) else "–",
         n(t["v_attribue"]), n(t.get("uta_familiale"), 2)] for t in D["types"]
    ], [3.6, 1.1, 1.6, 1.7, 1.6, 3, 1.6, 1.9, 1.5], taille=8.5)

    h(d, "4.2 La réponse du rendement à l'eau : l'abaque et la courbe", 2)
    para(d, "C'est l'interface entre l'agronomie et l'économie. Pour chaque culture, PRA, sol, type d'année, "
            "calendrier de restriction et climat, l'abaque donne quatre couples (eau apportée, rendement) : sans "
            "irrigation, stratégie « résilience », « optimisée », « confort ». TERRITEAU garde leur **enveloppe "
            "concave croissante** : un millimètre de plus ne rapporte jamais plus que le précédent, et une stratégie "
            "qui consomme plus sans rapporter plus est écartée. Il interpole ensuite en ligne droite.")
    tableau(d, ["Maïs grain, PRA 31389, sol moyen, année médiane", "Eau (mm)", "Rendement (t/ha)", "Retenu ?"], [
        ["Sans irrigation", "0", "6,149", "oui"],
        ["Résilience", "192,0", "9,971", "non : sous la droite"],
        ["Optimisée", "227,3", "10,7", "oui"],
        ["Confort", "281,3", "10,7", "non : même rendement, plus d'eau"],
    ], [7, 2.4, 3, 4.2], taille=9)
    formule(d, "Y(V) = 6,149 + 0,020 02 × V   (V en mm, jusqu'à 227,3 mm) ;   V95 = 215,9 mm")
    para(d, f"V95 est le volume qui donne 95 % du gain maximal permis par l'irrigation : c'est le **besoin** du type. "
            f"Dans le moteur : Y0 = {n(mais['y0'], 3)} t/ha, Ymax = {n(mais['ymax'], 1)} t/ha, V95 = {n(mais['v95_mm'], 1)} mm "
            f"(source : {mais['source_courbe']}).")
    para(d, "**Abaque provisoire.** En attendant OPTIRRIG, l'abaque est produit avec le package R CropWat (INRAE, "
            "UMR G-EAU) : bilan hydrique FAO-56 et réponse du rendement FAO-33 (Ky), climat ERA5 2003-2022, "
            "stratégies définies par des seuils d'épuisement de la réserve (résilience : 0,5 RFU + 0,5 RU ; optimisée : "
            "RFU ; confort : 0,5 RFU), trois classes de sol (50, 100 et 175 mm de réserve utile). Le fichier OPTIRRIG "
            "le remplacera **sans changer le moteur** (même format : `donnees/abaques/garonne_amont/`).")
    para(d, "**Rendements maximaux de l'INRAE.** Les abaques OPTIRRIG donneront un rendement relatif ; l'INRAE "
            "fournira les Ymax simulés (`ymax.csv` : culture, PRA, sol, Ymax). TERRITEAU calcule alors rendement = "
            "rendement relatif × Ymax ; ce calcul est déjà testé. Pour l'instant, Ymax du maïs = 10,7 t/ha "
            "(référentiel app_cout_irrigation_v3, Agreste 2025).")
    question(d, "A1")
    question(d, "A2")
    question(d, "A3")

    h(d, "4.3 L'offre en eau", 2)
    numeros(d, [f"volume prélevable actuel ({m(tr['volume_prelevable_actuel_mm3'] * 1e6, 2)} Mm³, BNPE 2018) × "
                f"(1 − baisse réglementaire × fraction d'horizon) × (1 + ajustement propre au scénario) ;",
                "moins la part « substituée » des retenues (une retenue de substitution remplace des prélèvements "
                "d'été dans le milieu) ;",
                "× disponibilité de la ressource (aujourd'hui 1 : voir question D2) ;",
                "plus le volume des retenues × leur fiabilité dans l'année type, plus la réutilisation des eaux usées."])
    question(d, "D2")

    h(d, "4.4 Le partage de l'eau entre exploitations", 2)
    para(d, "La règle de partage est choisie par le comité. La règle par défaut, « réduction uniforme », répartit au "
            "prorata du volume attribué aujourd'hui (même baisse pour tous). Aucune règle ne donne à un type plus que "
            "son besoin V95 : le surplus est redistribué. Ce sont des **hypothèses de travail à comparer**, pas des "
            "recommandations.")
    tableau(d, ["Règle", "Principe"], [
        ["Répartition historique", "Au prorata du volume consommé historiquement"],
        ["Au prorata des surfaces irrigables", "Au prorata de la surface irriguée"],
        ["Selon les besoins théoriques", "Au prorata du besoin V95"],
        ["Réduction uniforme (défaut)", "Au prorata du volume autorisé historique"],
        ["Selon les sols", "Besoin pondéré par le sol (superficiel 1,25 ; moyen 1 ; profond 0,85)"],
        ["Selon la valeur marginale de l'eau", "Chaque m³ va à la tranche qui rapporte le plus, tous types confondus"],
        ["Volume plancher (combinable)", "Socle en % du besoin pour chacun, puis règle de base sur le reste"],
        ["Réallocation en cours de campagne", "Les volumes non utilisés vont aux types qui n'ont pas atteint leur optimum"],
    ], [6, 10.6], taille=9)

    h(d, "4.5 L'eau dans l'exploitation : les tranches de 10 mm", 2)
    para(d, "L'exploitant découpe l'irrigation de chaque culture en tranches de 10 mm et compare, pour chaque tranche, "
            "le gain et le coût par m³ prélevé. Il irrigue d'abord les tranches les plus rentables et s'arrête quand "
            "son volume est épuisé ou quand la tranche suivante ne rapporte plus. Il n'y a pas de solveur.")
    t1d = next(t for t in D["types"] if t["id"] == "T1")
    cv1 = NC.financier.couts_eau_type(t1d, hyp["prix_energie_m3"]["valeur"], prix_kwh=hyp.get("prix_electricite_kwh", {}).get("valeur"),
                               agence=D["territoire"].get("agence_eau"))
    formule(d, f"m³ prélevés pour 1 mm sur 1 ha = 10 / efficience = 10 / {n(t1d['efficience'], 3)} = {n(10 / t1d['efficience'], 2)} m³")
    formule(d, f"coût variable du m³ = électricité {n(hyp.get('prix_electricite_kwh', {}).get('valeur', 0), 3)} €/kWh × "
               f"{n(cv1.get('kwh_m3', 0), 3)} kWh/m³ + redevance {n(cv1['redevance_m3'], 4)} €/m³ = "
               f"{n(cv1['energie_m3'] + cv1['redevance_m3'], 3)} €/m³")
    para(d, f"Le maïs rapporte plus par m³ que le soja : il est servi en premier. Apport au maïs : "
            f"{n(mais['apport_mm'], 1)} mm pour un besoin de {n(mais['v95_mm'], 1)} mm (T1 est rationné) ; rendement "
            f"{n(mais['rendement'], 2)} t/ha. Valeur marginale de l'eau de T1 : {n(T1['valeur_marginale'], 3)} €/m³.")

    para(d, "**Si le volume ne couvre pas le besoin.** TERRITEAU calcule d'abord le besoin complet de chaque "
            "culture (optimum économique sans contrainte de volume), puis applique l'une des trois stratégies, au "
            "choix du comité dans les hypothèses du scénario sans projet :")
    puces(d, ["**optimale** (par défaut) : les tranches les plus rentables d'abord, toutes cultures confondues ; "
              "c'est la borne haute, ce que ferait un exploitant parfaitement informé ;",
              "**réduction proportionnelle** : chaque culture reçoit la même part de son besoin ; c'est la borne basse, "
              "proche des pratiques quand l'exploitant n'arbitre pas ;",
              "**priorité par culture** : les cultures sous contrat ou qui nourrissent le troupeau (semences, maïs "
              "fourrage) d'abord, puis les tranches les plus rentables."])
    para(d, "Recommandation : garder l'optimale pour la référence et tester la réduction proportionnelle en "
            "sensibilité. L'écart entre les deux mesure la valeur de l'arbitrage entre cultures ; il est souvent "
            "plus grand que l'écart entre scénarios pour les types rationnés (T1, T2). Les enquêtes d'exploitations "
            "types diront laquelle décrit le mieux chaque type.")

    h(d, "4.6 Le compte de l'exploitation (annexe 5 du guide)", 2)
    eau = (T1.get("eau_reel") or 0) + (T1.get("eau_transfert") or 0)
    tableau(d, ["Solde (T1, € par exploitation)", "Montant", "Calcul"], [
        ["Produit", n(T1["produit"]), "Σ surface × rendement × prix (+ atelier d'élevage)"],
        ["− charges opérationnelles", n(T1["charges_ope"]), "surface × charge à l'hectare (RICA × indice de culture)"],
        ["− eau (variable)", n(eau), "m³ prélevés × (énergie 0,07 + redevance 0,020 8)"],
        ["= Marge brute", n(T1["marge_brute"]), ""],
        ["+ aides − charges de structure", n(T1["aides"] - T1["charges_structure"]), "RICA Occitanie 2021-2023-2024, par ha de SAU"],
        ["= EBE", n(T1["ebe"]), "après entretien et main-d'œuvre d'irrigation, correction RICA (4.7)"],
        ["= Revenu disponible", n(T1["revenu"]), "EBE − annuités RICA − annuités d'irrigation + correction RICA"],
        ["Valeur ajoutée", n(T1["va"]), "production − consommations intermédiaires (60 % des charges de structure) ; hors aides"],
    ], [5.2, 2.4, 9], taille=9)
    para(d, "Un contrôle automatique vérifie que la VA calculée par soustraction égale la VA calculée par addition "
            "(EBE − aides + charges qui ne sont pas des consommations intermédiaires + salaires).", italique=True)

    h(d, "4.7 Le coût complet de l'eau et le double compte RICA", 2)
    para(d, "Le coût complet de l'irrigation reprend la méthode d'app_cout_irrigation_v3 (SGPE) : énergie, "
            "redevance, part fixe et part volumétrique d'ASA, entretien, main-d'œuvre salariée et familiale, annuités "
            "du matériel (aide de 40 % déduite, annualisation à 3 %) et de l'accès (supposé amorti pour un irrigant "
            "installé). Depuis le 8 décembre, le matériel est compté **à l'hectare** (pivot : 70 000 € pour 33 ha, soit "
            "2 121 €/ha) : un type moyen représente des exploitations dont les unités sont partagées ou d'occasion, et "
            "les unités entières surdimensionnaient les petites surfaces. L'énergie vaut le prix de l'électricité "
            "(Eurostat, 0,209 €/kWh hors TVA en 2025) × la consommation du matériel (pivot 0,43 kWh/m³, enrouleur "
            "0,54), plus le relevage d'un forage et le remplissage pompé d'une retenue. La redevance suit le barème "
            "de l'agence de l'eau du territoire (les six barèmes 2026 sont dans le référentiel).")
    co = R["comptes"]
    if co:
        tableau(d, ["Type", "Coût total (€/an)", "€/m³", "€/ha irr.", "Gain de rendement (€)", "Bilan (€)", "Prix d'équilibre (€/t)", "Sans subvention"], [
            [k, n(c.get("total")), n(c.get("par_m3"), 3), n(c.get("par_ha")), n(c.get("gain")), n(c.get("bilan")),
             n(c.get("seuil_prix")), n(c.get("seuil_prix_sans_subvention"))] for k, c in co.items()
        ], [1.3, 2.4, 1.5, 1.7, 2.6, 2, 2.6, 2.4], taille=8.5)
    para(d, "**Charges opérationnelles et indice de culture.** Le RICA ne publie que les approvisionnements de "
            "l'exploitation entière (semences, engrais, produits phytosanitaires, carburant). TERRITEAU les répartit "
            "par culture avec un **indice de culture** : rapport entre les charges de la culture et celles du blé "
            "(maïs grain 1,6 ; maïs fourrage 1,4 ; soja et sorgho 0,9 ; tournesol 0,7 ; prairie 0,3). Ces indices sont "
            "des estimations, comparées aux marges brutes des chambres d'agriculture (maïs irrigué 1 138 €/ha "
            "irrigation comprise dans les Landes en 2024) ; ils sont dans la liste des données à expertiser.")
    para(d, "**Double compte.** Les charges de structure et annuités de T1 viennent du RICA « grandes cultures », "
            "dont l'exploitation moyenne irrigue déjà en partie. TERRITEAU retire cette irrigation moyenne, "
            f"calculée avec le même référentiel : {pc(hyp['irrigation_rica_part_sau_gc']['valeur'])} de SAU irriguée, "
            f"{n(hyp['prelevement_rica_m3_ha']['valeur'])} m³/ha, parc 70 % enrouleurs / 30 % pivots. Cette "
            "correction change le niveau des revenus, pas la VAN (vérifié par un test).")
    question(d, "B3")

    h(d, "4.8 Le seuil de revenu", 2)
    para(d, f"Seuil : {n(hyp['seuil_revenu_par_uta_familiale']['valeur'])} € par UTA familiale (à arrêter en comité). "
            "Les revenus d'un type sont supposés suivre une loi normale centrée sur le revenu du type, d'écart-type "
            f"{n(hyp['dispersion_revenu_type']['valeur'], 1)} × EBE. On compte la part sous le seuil, sur le revenu "
            "moyen pluriannuel :")
    formule(d, "part sous le seuil = Φ((seuil × UTA familiales − revenu) / (0,5 × EBE))")
    para(d, f"T1 : seuil 18 000 €, revenu {n(T1['revenu'])} €, part sous le seuil {pc(T1.get('part_sous_seuil'))} en "
            "année médiane.")
    question(d, "B4")

    h(d, "4.9 Du type au territoire", 2)
    puces(d, ["**Territoire** : somme des types × nombre d'exploitations, par année type puis moyenne pondérée.",
              "**Filières** : VA de la collecte-stockage-séchage de 22 € par tonne de grain et 0,35 emploi pour "
              "1 000 t (valeurs génériques). Un seuil de viabilité (75 % du volume actuel) signale une filière menacée.",
              "**Emplois agricoles** : UTA × nombre d'exploitations, corrigés de l'évolution des structures.",
              f"**Hydrologie** : volume attribué, prélevé, consommé ({pc(hyp['part_consommee']['valeur'])} de l'apport), "
              "restitué ; eau potable et industrie ; prélèvement total à l'étiage.",
              "**Sous-bassins** : résultats au prorata de la présence de chaque type dans chaque sous-bassin."])
    question(d, "C4")

    h(d, "4.10 L'indicateur hydrologique au point nodal", 2)
    pn = C["res"]["S0"].get("point_nodal") or {}
    para(d, f"Décision du comité du 7 décembre : le déficit au point nodal est **lu dans les études du PTGE** (PGE, "
            f"HMUC), rangé dans Grist puis lu par l'application. Pour la Garonne amont : {pn.get('point', 'Marquefave')}, "
            f"débit objectif d'étiage {n(pn.get('doe_m3s'))} m³/s, {pn.get('defaillance', '')}.")
    formule(d, "déficit(scénario) = déficit de l'étude (horizon, climat) − efficience × Δprélèvement agricole (année sèche 1/5) − effets annoncés des actions non traduites")
    para(d, f"L'efficience vaut {n(hyp['efficience_deficit_agricole']['valeur'], 2)} (fourchette "
            f"{n(hyp['efficience_deficit_agricole']['min'], 2)} à {n(hyp['efficience_deficit_agricole']['max'], 2)}) : "
            "1 000 m³ prélevés en moins réduisent le déficit de 120 m³. Cette valeur vient de l'étude Eaucéa (2020, "
            "p. 73), qui ne devait servir qu'à la comparaison : c'est un écart à corriger. "
            f"{pn.get('note_reference', '')}")
    question(d, "D1")

    h(d, "4.11 Le bilan de l'eau : prélevé, apporté, consommé, restitué", 2)
    hs = C["res"]["S0"]["annees"]["mediane"]["hydro"]
    para(d, "Le taux forfaitaire de 85 % d'eau consommée est remplacé par un bilan :")
    tableau(d, ["Poste", "Calcul", "S0, année médiane (Mm³)"], [
        ["Prélevé", "volume sorti du milieu ou des retenues", n(hs["preleve_agri"] / 1e6, 2)],
        ["Apporté à la parcelle", "prélevé × efficience du matériel", n(hs["apporte_agri"] / 1e6, 2)],
        ["Évapotranspiration supplémentaire", "apporté × part ET (bilan CropWat culture × sol × climat : 0,44 à 0,69)", n(hs["et_irrigation_agri"] / 1e6, 2)],
        ["Pertes de distribution", "prélevé − apporté", n(hs["pertes_agri"] / 1e6, 2)],
        ["dont évaporées", "pertes × part évaporée du matériel (canon 0,7 ; pivot 0,5 ; goutte-à-goutte 0)", n(hs["pertes_evaporees_agri"] / 1e6, 2)],
        ["Consommé", "ET supplémentaire + pertes évaporées", n(hs["consomme_agri"] / 1e6, 2)],
        ["Retours au milieu", "prélevé − consommé (drainage, ruissellement)", n(hs["retours_agri"] / 1e6, 2)],
        ["Retours pendant l'étiage", "retours × part du sous-bassin (vallée 0,5 ; canal 0,3 ; coteaux 0,2)", n(hs["retours_etiage_agri"] / 1e6, 2)],
        ["Effet net à l'étiage", "prélèvement dans le milieu − retours pendant l'étiage", n(hs["impact_etiage_agri"] / 1e6, 2)],
    ], [4.2, 8.4, 3], taille=8.5)
    para(d, "La part évapotranspirée vient de CropWat : pour chaque maille, campagne, culture, sol et climat, la même "
            "saison est simulée en sec et irriguée ; (ETR irriguée − ETR en sec) / volume apporté "
            "(`outils/bilan_eau_construire.py`). Elle est plus faible en sol profond, où l'eau apportée draine "
            "davantage. Les parts évaporées et les retours à l'étiage sont des estimations, à valider avec le SMEAG "
            "et le BRGM ; OPTIRRIG fournira son propre bilan.")

    # =================================================================================================================
    h(d, "5. Les hypothèses : registre, statut et sources")
    para(d, "Chaque valeur utilisée est une hypothèse documentée : valeur, bornes, statut (nationale, régionale, "
            "locale, estimation) et source, visibles dans les infobulles de l'application. **Une estimation n'est "
            "jamais présentée comme une observation.** Dans ANIMATION, un participant peut contester une hypothèse ; "
            "l'animateur voit tout de suite si les conclusions changent avec la valeur proposée.")
    tableau(d, ["Hypothèse", "Valeur", "Bornes", "Statut", "Source"], [
        [x["libelle"], f"{n(x['valeur'], 3 if isinstance(x['valeur'], float) and x['valeur'] < 1 else 0) if isinstance(x['valeur'], (int, float)) else x['valeur']} {x.get('unite') or ''}".strip(),
         "–" if x.get("min") is None else f"{n(x['min'], 3 if x['min'] < 1 else 0)} – {n(x['max'], 3 if x['max'] < 1 else 0)}",
         x.get("statut") or "", coupe(x.get("source") or "", 170)] for x in D["hypotheses"]
    ], [4.4, 1.9, 2.1, 1.7, 6.5], taille=7.5)
    para(d, "Les prix sont en euros constants 2025 : pas d'inflation générale. Les prix de vente sont des moyennes "
            "olympiques FranceAgriMer 2020/21-2024/25 (prix payés aux producteurs, France, fin de campagne) ; les "
            "bornes sont le minimum et le maximum de ces cinq campagnes.", italique=True)
    question(d, "C6")

    # =================================================================================================================
    h(d, "6. Le territoire test : Garonne Amont")
    para(d, "Choix de travail : toutes les données viennent de **sources publiques** traitées par des scripts "
            "reproductibles (`outils/`). L'étude Eaucéa de 2020 n'a été lue qu'après nos calculs et sert **seulement "
            "de comparaison** (partie 10). Le programme d'actions adopté et le déficit au point nodal sont des "
            "**données du PTGE**, lues dans ses livrables.")
    h(d, "6.1 Périmètre", 2)
    para(d, "Périmètre strict = sous-secteurs hydrographiques O00 à O09 (BD Carthage) sans O098 : 5 666 km², 469 "
            "communes (472 annoncées par le PTGE). Périmètre élargi = + périmètre de gestion collective du canal de "
            "Saint-Martory (Touch, Louge) : 6 244 km², 523 communes, 11 sous-bassins.")
    if os.path.exists(os.path.join(FIG, "perimetre_garonne_amont.png")):
        image(d, os.path.join(FIG, "perimetre_garonne_amont.png"), 12,
              "Figure 2 – Périmètre strict, périmètre élargi et sous-bassins (Sandre, BD Carthage et PGC)")
    h(d, "6.2 Assolement et surfaces irriguées", 2)
    para(d, "RPG 2024 (Géoplateforme, WFS) : 93 543 parcelles, 266 398 ha déclarés ; maïs 16 166 ha, sorgho 2 245 ha, "
            "soja 2 140 ha. Le RPG ne dit pas quelles parcelles sont irriguées : la part irriguée communale du RA 2020 "
            "(Agreste, fichier ouvert TACCT) est appliquée à la surface RPG. Pour les 169 communes sur 523 sous secret "
            "statistique, la surface est imputée à partir du sous-bassin. Résultat : **≈ 11 740 ha irrigués** (21 % "
            "imputés). Limite : la part RA est rapportée au siège de l'exploitation, la surface RPG à la parcelle.")
    if os.path.exists(os.path.join(FIG, "carte_irrigation.png")):
        image(d, os.path.join(FIG, "carte_irrigation.png"), 11,
              "Figure 3 – Surface irriguée estimée par commune (RA 2020 × RPG 2024 ; gris = secret statistique)")
    h(d, "6.3 Définition des exploitations types (guide INRAE, p. 45-56)", 2)
    para(d, "Le guide demande des types qui « répondent différemment » aux scénarios : même accès à l'eau, même "
            "assolement, même sensibilité économique. La typologie se construit en quatre temps, que TERRITEAU "
            "automatise pour tout PTGE à partir de données nationales, avant validation locale.")
    numeros(d, [
        "**Critères de partition** (dans l'ordre) : orientation de production (OTEX communale du RA 2020 : grandes "
        "cultures, polyculture-élevage, élevage herbivore) ; accès à l'eau (prélèvement individuel en rivière ou en "
        "nappe, réseau collectif ou ASA, retenue collinaire), lu dans la BNPE et les périmètres de gestion "
        "collective ; pédoclimat (réserve utile du sol : < 75, 75-125, > 125 mm ; PRA) ; dépendance à l'irrigation "
        "(part irriguée de la SAU).",
        "**Affectation des surfaces** : chaque hectare irrigué du RA 2020 et du RPG 2024 est attribué à un type selon "
        "sa commune et son unité hydrographique. Garonne amont : vallée (O02, O06, O08) → T1 ; périmètre de "
        "Saint-Martory (PGC 230) → T2 ; coteaux → T3 ; communes d'élevage → T4, calé sur 5,8 % du maïs irrigué "
        "(typologie DRAAF « maïs grain et fourrages ») ; le reste des terres labourables en sec → T5 ; le reste "
        "des prairies → T6.",
        "**Exploitation moyenne de chaque type** : nombre = surface irriguée du type / surface irriguée moyenne de "
        "l'exploitation type régionale (DRAAF Occitanie, L'Essentiel n° 1, 2024) ; assolement au prorata des "
        "surfaces ; économie (charges de structure, aides, annuités, UTA) à l'hectare depuis le RICA Occitanie de "
        "l'orientation, × SAU.",
        "**Volume** : volume BNPE 2018 du périmètre réparti au prorata des surfaces irriguées "
        "(v = V_BNPE × S_irr,type / S_irr,totale / n). Chaque type a donc le même volume par hectare ; la "
        "différence vient de l'assolement et de l'efficience. À remplacer par les volumes OUGC par point de "
        "prélèvement quand le plan annuel de répartition sera fourni."])
    para(d, "**Pourquoi six types.** Quatre types irrigants qui diffèrent par l'accès à l'eau (T1 pompage, T2 canal, "
            "T3 retenue) ou par l'usage de l'irrigation (T4 sécurité fourragère), et deux types non irrigants (T5, T6) "
            "nécessaires pour le compte du territoire et les effets de report (assolements, foncier). Le guide conseille "
            "de ne garder que des types dont la réponse diffère : si T3 et T1 répondent pareil aux scénarios en atelier, "
            "ils seront fusionnés.")
    para(d, "**Pourquoi le RICA ne distingue pas irrigants et non-irrigants.** Les tableaux publics du RICA sont "
            "ventilés par orientation (OTEX), taille économique et région, pas par accès à l'eau ; l'échantillon "
            "(≈ 7 000 exploitations en France, quelques centaines en Occitanie) est trop petit pour un croisement "
            "« irrigant × orientation × région » publiable sous le secret statistique. Les coûts d'irrigation y sont "
            "dispersés entre approvisionnements (énergie), charges externes (redevance, ASA, entretien) et "
            "amortissements. D'où la correction du double compte (partie 4.7) et la demande au SRISE d'un "
            "traitement sur mesure (exploitations RICA avec surface irriguée > 0).")
    para(d, "**Validation.** Fiche de validation `docs/garonne_amont/fiche_validation_typologie.md` ; enquêtes de 2 à "
            "3 exploitations par type (kit `docs/kits/kit_enquete_exploitations_types.xlsx`) ; relecture par le SRISE, "
            "l'OUGC, la chambre d'agriculture et les ASA. Les fiches de type sont modifiables dans l'application, "
            "avec l'historique des valeurs. Les tables de données de chaque type sont en annexe E.")
    para(d, "Six types sont construits par `outils/construire_typologie.py`. Les données utilisées sont la typologie "
            "régionale des irrigants (DRAAF Occitanie, RA 2020) pour la taille et le travail, le RA 2020 et le RPG "
            "2024 pour l'affectation des surfaces irriguées, et l'OTEX communale. Le RICA Occitanie 2021, 2023 et "
            "2024 donne les charges de structure, les aides et les annuités à l'hectare. La surface irriguée va à T2 "
            "dans le périmètre de Saint-Martory, à T1 dans la vallée et à T3 ailleurs. Une part va à T4 dans les "
            "communes d'élevage. Fiche de validation : `docs/garonne_amont/fiche_validation_typologie.md`.")
    question(d, "B1")
    h(d, "6.4 Volumes prélevables", 2)
    para(d, f"Volume actuel : **{n(tr['volume_prelevable_actuel_mm3'], 2)} Mm³** (prélèvements d'irrigation BNPE 2018 du "
            f"périmètre), réparti entre types au prorata des surfaces irriguées. Baisse réglementaire : "
            f"**−{n(tr['reduction_reglementaire_pct'], 1)} %**, moyenne des réductions des AUP des deux OUGC (Garonne amont "
            "−24,2 %, de 63,60 à 48,21 Mm³ de 2024 à 2027 ; Canal de Saint-Martory −14,9 %), pondérée par les "
            "prélèvements du périmètre.")
    question(d, "B2")
    h(d, "6.5 Besoins en eau (CropWat)", 2)
    txt, lignes = chiffres_cropwat()
    para(d, "Besoins calculés par maille SAFRAN de 8 km et par culture (124 mailles), sol à la capacité au champ le "
            "1er mars, irrigation déclenchée à la RFU, sans restriction ; dates de semis à valider (maïs 20 avril, "
            "tournesol 10 avril, soja 5 mai, sorgho 10 mai) ; climat ERA5 via Open-Meteo, en attendant SAFRAN-SIM2.")
    if txt:
        encadre(d, "Résultats CropWat", txt)
    if lignes:
        tableau(d, ["Sous-bassin", "Médiane (Mm³)", "1 an sur 5 (Mm³)", "1 an sur 10 (Mm³)"], lignes, [4.6, 4, 4, 4], taille=9)
    para(d, f"Le besoin brut de conduite optimisée ({m(A['besoin_v95'], 1)} Mm³) dépasse nettement les prélèvements "
            f"observés ({m(A['preleve_agri'], 2)} Mm³) : les irrigants apportent moins que la conduite optimisée. "
            "Les stratégies d'OPTIRRIG devront représenter ce rationnement.", italique=True)

    # =================================================================================================================
    h(d, "7. Les scénarios")
    h(d, "7.1 La bibliothèque de leviers", 2)
    para(d, "Un scénario est une combinaison de leviers. Chaque levier a des paramètres par défaut (taux d'adoption, "
            "taux d'aide, durée de déploiement, paramètres propres), des effets et des coûts, avec un statut et une "
            "source. Les valeurs ci-dessous sont **génériques**, reprises du démonstrateur : la décision du 7 décembre "
            "prévoit de les remplacer par des sources primaires (étude des économies d'eau en agriculture de l'agence "
            "Adour-Garonne, 2016-2018).")
    tableau(d, ["Levier", "Paramètres par défaut", "Effets", "Coûts"], [
        [l.get("libelle") or l["id"],
         ", ".join(f"{k} {joli(v)}" for k, v in (l.get("parametres") or {}).items()).replace("_", " "),
         ", ".join(f"{k} {v}" for k, v in (l.get("effet") or {}).items()) or "–",
         ", ".join(f"{k} {v}" for k, v in (l.get("couts") or {}).items()) or "–"] for l in D["leviers"]
    ], [4, 4.6, 4.2, 3.8], taille=7.5)
    question(d, "A6")
    h(d, "7.2 Les quatre scénarios évalués", 2)
    lev = lambda s: "; ".join(f"{k} ({', '.join(f'{a} {joli(b)}' for a, b in p.items())})".replace("_", " ") for k, p in (R["sc"][s].get("leviers") or {}).items())  # noqa: E731
    tableau(d, ["Scénario", "Contenu", "Leviers et paramètres", "Statut"], [
        [f"**{s}** {R['sc'][s]['nom']}", coupe(R["sc"][s].get("description") or "", 200), lev(s),
         "donnée du PTGE" if s == "S4" else "repris du démonstrateur, à valider"] for s in ids
    ], [3.4, 5.4, 5.6, 2.2], taille=7.5)
    if R["sc"]["S1"].get("ajustement_vp_pct"):
        para(d, f"S1 rend {n(-R['sc']['S1']['ajustement_vp_pct'])} % du volume prélevable au milieu.", italique=True)

    h(d, "7.3 Le scénario S4 : le programme adopté (PTGA 2020-2025)", 2)
    P = R["programme"]
    if P:
        import collections
        ax = collections.OrderedDict()
        for a in P["actions"]:
            c = ax.setdefault(a["Axe"], [0, 0.0, 0.0, []])
            c[0] += 1
            c[1] += ((a.get("Cout_bas") or 0) + (a.get("Cout_haut") or 0)) / 2
            c[2] += a.get("deficit_mm3") or 0
            if a.get("Levier") and a["Levier"] in (R["sc"]["S4"].get("leviers") or {}):
                c[3].append(f"{a['Code']} → {a['Levier']}")
            elif a.get("Levier"):
                c[3].append(f"({a['Code']} non traduite)")
        para(d, f"Le programme ({len(P['actions'])} actions) est lu dans le livrable « {P['livrable']['titre']} » "
                f"({P['livrable']['auteur']}, {P['livrable']['date'][:4]}) : coûts et financements en annexe VIII, "
                "effets hydrologiques p. 75. Il est rangé dans Grist au statut « à vérifier ». Règles de traduction "
                "validées le 7 décembre :")
        puces(d, ["une action qui correspond à un levier du moteur **et** dont le livrable fixe l'ambition devient ce "
                  "levier : son effet et son coût sont calculés par le moteur avec ses propres références (pas de "
                  "double compte) ;",
                  "les autres actions entrent par leur coût (moyenne des hypothèses basse et haute) et par leur effet "
                  "annoncé sur le déficit au point nodal ; leurs bénéfices non marchands ne sont pas monétarisés ;",
                  "aides plafonnées à 80 % ; C.1.1 (couverts) et D.2.1 (réutilisation) ne sont pas traduites : le "
                  "livrable n'en fixe pas l'ambition (coût ou volume)."])
        tableau(d, ["Axe", "Actions", "Coût (M€ HT, 5 ans)", "Effet annoncé sur le déficit (Mm³)", "Traduites en leviers"], [
            [k, n(v[0]), n(v[1] / 1e6, 2), n(v[2], 1), ", ".join(v[3]) or "–"] for k, v in ax.items()
        ], [5.2, 1.6, 2.6, 3.2, 4], taille=8.5)
        tableau(d, ["Déficit quinquennal à Marquefave (livrable)", "Climat", "Horizon", "Mm³", "Méthode"], [
            [b["Situation"], b["Climat"], b["Horizon"], n(b["mm3"], 1), coupe(b["Methode"], 130)] for b in P["bilans"]
        ], [3.6, 2.6, 1.8, 1.2, 7.4], taille=8)

    # =================================================================================================================
    h(d, "8. Résultats provisoires sur la Garonne amont")
    h(d, "8.1 Aujourd'hui et sans projet en 2050", 2)
    tableau(d, ["Indicateur (moyenne des années types)", "Aujourd'hui", "2050 sans projet (S0)", "Écart"], [
        ["Produit agricole (M€/an)", m(A["produit"]), m(S0["produit"]), m(S0["produit"] - A["produit"])],
        ["Marge brute (M€/an)", m(A["marge_brute"]), m(S0["marge_brute"]), m(S0["marge_brute"] - A["marge_brute"])],
        ["EBE (M€/an)", m(A["ebe"]), m(S0["ebe"]), m(S0["ebe"] - A["ebe"])],
        ["Revenu disponible (M€/an)", m(A["revenu"]), m(S0["revenu"]), m(S0["revenu"] - A["revenu"])],
        ["Valeur ajoutée agricole (M€/an)", m(A["va"]), m(S0["va"]), m(S0["va"] - A["va"])],
        ["Exploitations sous le seuil", n(A["nb_sous_seuil"]), n(S0["nb_sous_seuil"]), n(S0["nb_sous_seuil"] - A["nb_sous_seuil"])],
        ["Emplois agricoles (UTA)", n(A["emplois_agri"]), n(S0["emplois_agri"]), n(S0["emplois_agri"] - A["emplois_agri"])],
        ["Prélèvement agricole (Mm³)", m(A["preleve_agri"], 2), m(S0["preleve_agri"], 2), m(S0["preleve_agri"] - A["preleve_agri"], 2)],
        ["Besoin V95 (Mm³)", m(A["besoin_v95"], 2), m(S0["besoin_v95"], 2), m(S0["besoin_v95"] - A["besoin_v95"], 2)],
    ], [7, 3, 3.6, 3], taille=9)
    image(d, F["revenus"], 15, "Figure 4 – Revenu disponible par exploitation et par type (année médiane)")
    para(d, "Les types irrigués spécialisés (T1, T2, T4) passent à un revenu négatif ou presque nul en 2050 sans "
            "projet : la perte vient du rationnement (moins d'eau pour un besoin plus fort) et de la baisse des "
            "rendements en sec. T2 (canal de Saint-Martory) paie l'eau le plus cher (part fixe d'ASA due même sans "
            "irriguer).")

    h(d, "8.2 Les scénarios face à la référence", 2)
    tableau(d, ["Indicateur", *ids], [
        ["VAN économique (M€, 40 ans, 2,5 %)", *[m(EV[s]["van_eco"]) for s in ids]],
        ["VAN avec effets induits (M€)", *[m(EV[s]["van_induit"]) for s in ids]],
        ["VAN des irrigants (M€, 20 ans, 6 %)", *[m(EV[s]["van_privee"]) for s in ids]],
        ["TRI économique", *[pc(EV[s].get("tri_eco"), 1) for s in ids]],
        ["Coût public actualisé (M€)", *[m(EV[s]["cout_public"]) for s in ids]],
        ["Investissements initiaux (M€)", *[m(EV[s]["capex"]) for s in ids]],
        ["Volume gagné (Mm³, année médiane)", *[m(EV[s]["vol_gagne"], 2) for s in ids]],
        ["Coût par m³ gagné (€/m³)", *[n(EV[s]["cout_m3"], 2) for s in ids]],
        ["Aide d'équilibre des irrigants", *[pc(EV[s].get("aide_equilibre_irrigants")) for s in ids]],
        ["Revenu agricole 2050 (M€/an)", *[m(C["res"][s]["esp"]["revenu"]) for s in ids]],
        ["Exploitations sous le seuil 2050", *[n(C["res"][s]["esp"]["nb_sous_seuil"]) for s in ids]],
        ["Prélèvement agricole 2050 (Mm³)", *[m(C["res"][s]["esp"]["preleve_agri"], 2) for s in ids]],
        ["Déficit à Marquefave (Mm³, sèche 1/5)", *[m((C["res"][s].get("point_nodal") or {}).get("deficit"), 1) for s in ids]],
    ], [6, 2.65, 2.65, 2.65, 2.65], taille=8.5)
    image(d, F["scenarios"], 14.5, "Figure 5 – VAN économique, VAN des irrigants et coût public par scénario")
    puces(d, [f"**S2** (transformation agricole) est le seul scénario dont la VAN économique est positive "
              f"({m(EV['S2']['van_eco'])} M€). Il n'a pas d'investissement lourd : sa VAN vient de leviers agronomiques "
              "génériques (esquive, sorgho, soja, couverts), dont les effets ne sont pas calés localement.",
              f"**S3** (stockage) : VAN économique {m(EV['S3']['van_eco'])} M€ ; les irrigants équilibreraient leur trésorerie "
              f"avec une aide de {pc(EV['S3'].get('aide_equilibre_irrigants'))} sur leurs investissements.",
              f"**S4** (programme adopté) : VAN économique {m(EV['S4']['van_eco'])} M€ (les bénéfices hydrologiques et non "
              f"marchands ne sont pas monétarisés), VAN des irrigants {m(EV['S4']['van_privee'])} M€, et c'est le seul "
              f"scénario qui réduise nettement le déficit au point nodal "
              f"({m((C['res']['S4'].get('point_nodal') or {}).get('deficit'), 1)} Mm³ contre "
              f"{m((C['res']['S0'].get('point_nodal') or {}).get('deficit'), 1)} sans projet).",
              f"**S1** (sobriété) : VAN économique {m(EV['S1']['van_eco'])} M€ ; la tarification incitative est un transfert "
              "(neutre pour la collectivité) qui pèse sur les irrigants."])

    h(d, "8.3 Une année après l'autre : la chronique de S2", 2)
    fe = EV["S2"]["flux_net_eco"]
    fp = EV["S2"]["flux_net_prive"]
    a0 = C["ctx"]["annee_zero"]
    tableau(d, ["t", "Année", "Flux économique (€)", "Facteur 1/1,025ᵗ", "Valeur actualisée (€)", "Flux des irrigants (€)"], [
        [str(t), str(a0 + t), n(fe[t]), n(1 / 1.025 ** t, 4), n(fe[t] / 1.025 ** t), n(fp[t]) if t < len(fp) else "–"]
        for t in (0, 1, 2, 3, 5, 10, 20, 30, 40) if t < len(fe)
    ], [1, 1.6, 3.4, 2.8, 3.4, 3.4], taille=8.5)
    para(d, f"Somme des 41 années : VAN économique = {m(EV['S2']['van_eco'], 2)} M€. Le TRI n'existe pas pour S2 : "
            "aucun flux n'est négatif.", italique=True)

    h(d, "8.4 Coût et efficacité de chaque levier", 2)
    rows = []
    for sid in ("S1", "S3", "S4"):
        for l in R["leviers"].get(sid) or []:
            rows.append([sid, l["libelle"][:60], m(l["vol_gagne"], 2), n(l["cout_m3"], 2) if l["cout_m3"] is not None else "–",
                         m(l["van_eco"]), m(l["van_privee"]), m(l["cout_public"])])
    tableau(d, ["Sc.", "Levier évalué seul", "Vol. gagné (Mm³)", "€/m³", "VAN éco. (M€)", "VAN irrigants (M€)", "Coût public (M€)"],
            rows, [1, 5.6, 2, 1.4, 2.1, 2.3, 2.2], taille=8)
    para(d, "Le pilotage de l'irrigation est le levier le moins cher par m³ et le seul à VAN positive. La réduction "
            "des fuites d'eau potable gagne de l'eau à un coût raisonnable, mais sans bénéfice marchand compté. La "
            "conversion du matériel vers le pivot coûte près de 0,9 €/m³ gagné.")

    h(d, "8.5 Analyse multicritère et répartition de l'eau", 2)
    amc = C["amc"]
    tableau(d, ["Collège (poids d'exemple)", "Classement", "Premier"], [
        [v["libelle"], " > ".join(v["ordre"]), v["ordre"][0]] for v in amc["classements"].values()
    ], [6, 7.6, 3], taille=9)
    para(d, f"Scénarios non dominés : {', '.join(amc['non_domines'])}. Robustesse (nombre de collèges qui placent le "
            f"scénario en tête) : " + ", ".join(f"{k} {v}" for k, v in amc["robustesse"].items()) + ". Les poids des "
            "collèges sont des valeurs d'exemple : ils doivent être choisis par les collèges eux-mêmes.")
    rg = R["regles"]
    if isinstance(rg, dict) and rg.get("regles"):
        para(d, f"Comparaison des règles de partage en année sèche 1/5 sans projet : {m(rg['volume'], 2)} Mm³ "
                f"disponibles pour un besoin de {m(rg['besoin_total'], 2)} Mm³. Perte de marge brute totale selon la règle : "
                + " ; ".join(f"{r['nom']} {m(r['perte_totale'], 2)} M€" for r in rg["regles"]) + ".")

    # =================================================================================================================
    h(d, "9. Robustesse des résultats")
    h(d, "9.1 Sensibilité, une hypothèse à la fois", 2)
    image(d, F["tornade"], 14, "Figure 6 – Sensibilité de la VAN économique de S2 (bornes basse et haute de chaque hypothèse)")
    tableau(d, ["Hypothèse testée", "S2 bas", "S2 haut", "S4 bas", "S4 haut"], [
        [a["parametre"], m(a["bas"]), m(a["haut"]),
         m(next((b["bas"] for b in R["sensibilite"]["S4"] if b["parametre"] == a["parametre"]), None)),
         m(next((b["haut"] for b in R["sensibilite"]["S4"] if b["parametre"] == a["parametre"]), None))]
        for a in R["sensibilite"]["S2"]
    ], [6.6, 2.5, 2.5, 2.5, 2.5], taille=8.5)
    h(d, "9.2 Le prix du maïs", 2)
    pr = R["prix"]
    tableau(d, ["Prix du maïs (€/t)", "Revenu S0 (M€)", "Revenu S2 (M€)", "Sous le seuil (S2)", "VAN éco. S2 (M€)", "VAN irrigants S2 (M€)"], [
        [n(p["prix"], 1), m(p["revenu_ref"]), m(p["revenu"]), n(p["nb_sous_seuil"]), m(p["van_eco"]), m(p["van_privee"])]
        for p in pr["points"]
    ], [3, 2.6, 2.6, 2.6, 2.8, 3], taille=8.5)
    para(d, "La VAN de S2 baisse quand le prix du maïs monte : S2 remplace du maïs par du sorgho et du soja, et ce "
            "remplacement coûte d'autant plus que le maïs se vend cher. À +30 % (235 €/t), elle devient nulle. Le "
            "classement des scénarios dépend donc du prix du maïs.")
    h(d, "9.3 Encadrement et Monte-Carlo", 2)
    rk = R["risques"]
    lignes_r = []
    for sid in ("S2", "S4"):
        e = (rk.get(sid) or {}).get("encadrement") or {}
        mc = (rk.get(sid) or {}).get("monte_carlo") or {}
        ve = mc.get("van_eco") or {}
        lignes_r.append([sid, m(e.get("pessimiste", {}).get("van_eco")), m(e.get("optimiste", {}).get("van_eco")),
                         m(ve.get("p10")), m(ve.get("p50")), m(ve.get("p90")), pc(ve.get("prob_positive"))])
    tableau(d, ["Sc.", "Pessimiste", "Optimiste", "P10", "Médiane", "P90", "Prob. VAN > 0"], lignes_r,
            [1.2, 2.5, 2.5, 2.4, 2.4, 2.4, 2.6], taille=9)
    if os.environ.get("NOTE_MC", "60") != "0":
        image(d, F["mc"], 15.5, "Figure 7 – Distribution des VAN par Monte-Carlo (lois triangulaires indépendantes)")
    para(d, "Dans S2, ce sont les prix du sorgho et du maïs qui pèsent le plus. La probabilité d'une VAN positive "
            "dépend des bornes des prix (minimum et maximum des cinq dernières campagnes) et de l'hypothèse "
            "d'indépendance entre les tirages.")
    question(d, "E1")
    h(d, "9.4 Avec et sans changement climatique", 2)
    cr = R["croisement"]
    c0, c1 = [c for c, _ in cr["climats"]]
    tableau(d, ["Scénario", "VAN éco. avec CC", "VAN éco. sans CC", "Revenu avec CC", "Revenu sans CC",
                "Déficit avec CC (Mm³)", "Déficit sans CC (Mm³)"], [
        [l["id"], m(l["climats"][c0]["van_eco"]), m(l["climats"][c1]["van_eco"]), m(l["climats"][c0]["revenu"]),
         m(l["climats"][c1]["revenu"]), m(l["climats"][c0]["deficit"]), m(l["climats"][c1]["deficit"])] for l in cr["lignes"]
    ], [1.8, 2.4, 2.4, 2.3, 2.3, 2.7, 2.7], taille=8.5)
    image(d, F["nodal"], 13, "Figure 8 – Déficit quinquennal au point nodal, avec et sans changement climatique")
    para(d, "Sans changement climatique, le programme adopté (S4) résorbe le déficit, comme l'annonce le livrable "
            "(13,2 − 24 Mm³ < 0). Avec le changement climatique, il reste un déficit d'environ 15 Mm³ (16 Mm³ dans le "
            "livrable). Les VAN changent peu d'un climat à l'autre, parce qu'elles mesurent des écarts entre deux "
            "futurs qui subissent le même climat.")

    # =================================================================================================================
    h(d, "10. Comparaison avec l'étude Eaucéa 2020")
    para(d, "La comparaison a été faite **après** nos calculs ; seuls le programme d'actions, les déficits au point "
            "nodal et l'efficience de 12 % (à remplacer, question D1) viennent de l'étude.")
    tp = (R["typo"] or {}).get("controle", {})
    T1c = co.get("T1") if co else None
    tableau(d, ["Grandeur", "TERRITEAU", "Étude 2020", "Lecture"], [
        ["Surface irriguée", f"{n(tp.get('surface_irriguee_ha'))} ha (RA 2020 × RPG 2024)", "11 558 ha (RGA 2010) ; 12 602 ha (DRAAF 2016)", "concordant"],
        ["Prélèvements d'irrigation", f"{m(A['preleve_agri'], 1)} Mm³ (BNPE 2018)", "23 à 34 Mm³ (moyennes 2003-2016)", "une seule année contre une moyenne"],
        ["Besoin théorique", f"{m(A['besoin_v95'], 1)} Mm³ brut (CropWat, conduite optimisée)", "≈ 25 Mm³ (2 200 m³/ha de maïs)", "ordre de grandeur proche"],
        ["Coût de l'irrigation", " ; ".join(f"{k} {n(c.get('par_ha'))}" for k, c in (co or {}).items()) + " €/ha irrigué", "300 à 500 €/ha", "concordant"],
        ["Gain de rendement du maïs", f"{n(T1c['gain_t'] / T1c['irr_ha'] * 10, 1)} q/ha (T1)" if T1c and T1c.get("gain_t") else "–", "28 q/ha", "concordant"],
        ["Prix d'équilibre du maïs", " / ".join(f"{k} {n(c.get('seuil_prix'))}" for k, c in (co or {}).items()) + " €/t", "215 €/t", "plus bas : matériel amorti et subventionné"],
        ["Déficit à Marquefave, sans PTGE, CC", f"{m((C['res']['S0'].get('point_nodal') or {}).get('deficit'), 1)} Mm³", "40 Mm³ (2030)", "repris de l'étude"],
        ["Déficit avec le PTGE, CC", f"{m((C['res']['S4'].get('point_nodal') or {}).get('deficit'), 1)} Mm³", "16 Mm³", "écart = effet agricole calculé"],
    ], [3.6, 5, 4.4, 3.6], taille=8.5)
    para(d, "Surfaces, coûts et gains de rendement concordent. Les volumes diffèrent : nous n'avons qu'une année "
            "BNPE, l'étude une moyenne pluriannuelle. Notre prix d'équilibre est plus bas parce que le matériel est "
            "supposé amorti pour les irrigants installés et subventionné à 40 % au renouvellement. Le rapport "
            "« Garonne amont : résultats et comparaison avec Eaucéa » (décembre 2026) détaille cette comparaison.")

    # =================================================================================================================
    h(d, "11. Limites, par effet attendu sur les résultats")
    para(d, "Priorité 1 : peut changer le classement des scénarios ou le diagnostic. Priorité 2 : change le niveau "
            "des résultats. Priorité 3 : précision.")
    tableau(d, ["Prio.", "Limite", "Effet", "Piste"], [
        ["1", "Courbes CropWat provisoires ; enveloppe linéaire pour le maïs (valeur marginale constante)", "rendements, besoins, valeur de l'eau", "abaques OPTIRRIG + Ymax INRAE (A1-A3)"],
        ["1", "Leviers génériques repris du démonstrateur (adoption, effets, coûts)", "toute la VAN de S2", "étude AEAG 2016-2018, Arvalis, chambres (A6)"],
        ["1", "Typologie non validée ; volumes par type = BNPE 2018 au prorata", "répartition de l'effort entre types", "atelier ; données OUGC et SRISE (B1, B2)"],
        ["1", "Prix constants, sans corrélation ni lien prix-rendement", "signe de la VAN de S2", "jeux de prix, corrélations (C6, E1)"],
        ["2", "Matériel dimensionné en unités entières pour un type moyen", "annuités surestimées (T3)", "coût à l'hectare pour les types"],
        ["2", "Correction RICA, dispersion des revenus, seuil", "niveau des revenus, nb sous le seuil", "SRISE (B3, B4)"],
        ["2", "VA des filières et emplois génériques", "VAN (≈ 0,1 M€/an pour S2)", "enquête coopératives (C4)"],
        ["2", "Efficience de 12 % reprise de l'étude Eaucéa", "déficit au point nodal", "source primaire (D1)"],
        ["2", "FNTA agrégé ; acb.py non branché par acteur", "lecture distributive", "FNTA par type (C7)"],
        ["3", "Trois années types ; pas d'année humide", "risque et résilience", "série chronologique (A4)"],
        ["3", "Disponibilité de la ressource = 1 ; pas de modèle de débit", "volumes futurs", "Explore2, MAELIA (D2)"],
        ["3", "Énergie au forfait (0,07 €/m³)", "coût variable", "kWh/m³ par matériel × prix"],
        ["3", "Bénéfices non marchands, hydroélectricité, autres usages absents de la VAN", "VAN économique incomplète", "AMC ou transfert de valeurs (C8)"],
    ], [1.1, 6.4, 4, 5.1], taille=8.5)
    para(d, "Exigences du guide non couvertes : périmètre et acteurs hors territoire (p. 21), leviers de changement "
            "maximal (p. 25), pré-analyse sommaire (p. 38-39), typologie pédoclimatique (p. 51-56), réconciliation "
            "besoins / volumes déclarés avec hypothèses basse, moyenne et haute (p. 62), coûts immatériels "
            "(animation, études, p. 68).")

    # =================================================================================================================
    h(d, "12. Questions pour l'INRAE et grille de retours")
    para(d, "Les questions sont classées par thème. Merci d'indiquer votre avis, les données ou références que vous "
            "pouvez fournir, et la priorité que vous donnez à chaque point (1 = à traiter avant toute restitution, "
            "2 = avant la version finale, 3 = plus tard). Des colonnes vides sont prévues à cet effet.")
    for theme in dict.fromkeys(q[1] for q in Q):
        h(d, f"12.{list(dict.fromkeys(q[1] for q in Q)).index(theme) + 1} {theme}", 2)
        for q in [q for q in Q if q[1] == theme]:
            para(d, f"**{q[0]} – {q[3]}** (voir § {q[2]}). {q[5]}")
    h(d, f"12.{len(dict.fromkeys(q[1] for q in Q)) + 1} Grille de retours", 2)
    tableau(d, ["N°", "Question", "Avis de l'INRAE", "Données / références proposées", "Prio."], [
        [q[0], q[3], "", "", ""] for q in Q
    ] + [["+", "Autre remarque", "", "", ""], ["+", "Autre remarque", "", "", ""]], [1, 4.2, 5.6, 4.4, 1.4], taille=9)
    para(d, "Relecteur : ………………………………  Date : …………………  Contact : ………………………………", taille=10)

    # =================================================================================================================
    h(d, "13. Feuille de route")
    para(d, "Fait depuis la note du 6 décembre : territoire réel branché, chronique annuelle (année zéro 2026), prix "
            "FranceAgriMer, correction du double compte RICA, compte de l'irrigation v3, programme adopté (S4) et "
            "point nodal, croisement climatique, cadres 5 et 10 ans, encadrement et Monte-Carlo, onglet Méthode.")
    numeros(d, ["valider la typologie en atelier et obtenir les données OUGC et SRISE ;",
                "remplacer l'abaque CropWat par les abaques OPTIRRIG et les Ymax de l'INRAE (même format) ;",
                "remplacer les paramètres des leviers génériques par des sources primaires ;",
                "remplacer l'efficience de 12 % par un modèle ou une étude primaire ; ajouter la disponibilité "
                "future de la ressource ;",
                "brancher `acb.py` : FNTA par type et par filière, quatre cas par action et par acteur ;",
                "intégrer les retours de l'INRAE, puis produire le rapport de restitution."])

    # =================================================================================================================
    saut(d)
    h(d, "Annexe A. Formules récapitulatives")
    tableau(d, ["Grandeur", "Formule"], [
        ["Volume prélevé", "eau apportée (mm) × 10 × ha / efficience"],
        ["Rendement irrigué", "interpolation sur l'enveloppe concave de l'abaque ; INRAE : rendement relatif × Ymax"],
        ["V95", "plus petit volume qui donne Y0 + 0,95 (Ymax − Y0)"],
        ["Gain net d'une tranche", "prix × ΔY / (10 / efficience) − coût variable du m³"],
        ["Coût variable de l'eau", "m³ × (énergie + redevance [+ part volumétrique ASA, tarif retenue, surcoût incitatif])"],
        ["Marge brute", "produit − charges opérationnelles − coût variable de l'eau"],
        ["EBE", "marge brute + aides − charges de structure − part fixe ASA − fonctionnement des leviers − entretien et main-d'œuvre d'irrigation + irrigation RICA retirée"],
        ["Revenu disponible", "EBE − annuités RICA − annuités nettes des leviers − annuités d'irrigation + annuités RICA retirées"],
        ["Valeur ajoutée", "production − consommations intermédiaires (charges opérationnelles, eau, atelier, leviers, part fixe, 60 % des charges de structure, entretien) ; hors aides"],
        ["Annuité", "I × i (1 + i)ⁿ / ((1 + i)ⁿ − 1)"],
        ["Part sous le seuil", "Φ((seuil − revenu) / (0,5 × EBE))"],
        ["Moyenne pluriannuelle", "0,8 × médiane + 0,1 × sèche 1/5 + 0,1 × sèche 1/10"],
        ["Facteur d'horizon", "1 + (x − 1) × fraction d'horizon"],
        ["Flux économique", "montée × (ΔVA + ΔVA filières + Δtransferts − Δfonctionnement − Δrenouvellement) − investissements"],
        ["Flux des irrigants", "montée × ΔEBE irrigants − annuités d'irrigation nettes − investissements nets d'aide"],
        ["VAN", "Σ flux(t) / (1 + r)ᵗ ; r = 2,5 % sur 40 ans (société), 6 % sur 20 ans (irrigants)"],
        ["TRI", "taux r tel que VAN = 0"],
        ["Aide d'équilibre", "1 − gains actualisés / investissements actualisés (irrigants)"],
        ["Coût par m³", "(Σ investissements × annuité à 2,5 % + fonctionnement) / volume gagné"],
        ["Récupération des coûts", "taux 1 = recettes / fonctionnement ; taux 2 = recettes / (fonctionnement + annuité non aidée)"],
        ["Déficit au point nodal", "déficit de l'étude − efficience × Δprélèvement (sèche 1/5) − effets des actions non traduites"],
    ], [4, 12.6], taille=8.5)

    h(d, "Annexe B. Sources de données")
    tableau(d, ["Donnée", "Source", "Fichier de l'appli (script)"], [
        ["Périmètre, sous-bassins, communes", "Sandre, BD Carthage 2017, PGC, Commune 2025 (WFS)", "perimetres/ (construire_perimetre.py)"],
        ["Assolement 2024", "IGN Géoplateforme / ASP, RPG 2024 (WFS)", "rpg/ (recuperer_rpg.py)"],
        ["Part de la SAU irriguée 2020", "Agreste RA 2020, jeu TACCT (data.gouv.fr)", "ra2020/ (integrer_ra2020.py)"],
        ["Types régionaux d'irrigants", "DRAAF Occitanie, L'Essentiel n° 1, janvier 2024", "referentiels/typologie_irrigantes_occitanie_2020.json"],
        ["Résultats économiques", "DRAAF Occitanie SRISET, RICA 2021, 2023, 2024", "referentiels/rica_occitanie.json"],
        ["Prélèvements 2018", "BNPE, OFB", "prelevements/ (recuperer_bnpe.py)"],
        ["Volume prélevable", "Arrêtés AUP OUGC Garonne amont (2024) et Canal de Saint-Martory", "territoire_garonne_amont.json"],
        ["Prix agricoles", "FranceAgriMer, prix moyens payés aux producteurs, 2020/21-2025/26", "referentiels/prix_franceagrimer.json"],
        ["Coûts d'irrigation", "Référentiel app_cout_irrigation_v3 (Chambres 2025, Arvalis, CGEDD-CGAAER 2020, AEAG DL/CA/25-39)", "referentiels/irrigation_v3.json"],
        ["Climat", "ERA5 via Open-Meteo ; DRIAS ALADIN63_CNRM-CM5 RCP4.5", "climat/"],
        ["Sols et PRA", "BDGSF (INRAE) via la grille SAFRAN ; grille SAFRAN-PRA (DRAAF PACA)", "cropwat/, referentiels/safran_grid_pra.csv"],
        ["Abaque", "Package R CropWat (INRAE, FAO-56/33), provisoire ; OPTIRRIG à venir", "abaques/garonne_amont/ (cropwat_abaque.R, abaque_construire.py)"],
        ["Programme adopté, point nodal", "Eaucéa pour le CD31 (2020), annexe VIII et p. 72-77 ; Grist", "programmes/PTGE05009_ptga_2020.json"],
        ["Catalogue des PTGE", "Gest'eau, export du 07/12/2026 (139 PTGE)", "ptge/catalogue.json"],
    ], [4, 6.6, 6], taille=8.5)

    h(d, "Annexe C. Où trouver chaque calcul dans le code")
    tableau(d, ["Calcul", "Fichier (dossier app_ptge)"], [
        ["Compte de l'exploitation, tranches d'eau, seuil", "moteur/exploitation.py"],
        ["Préparation des types, coût complet, correction RICA", "moteur/scenario.py (preparer_type, couts_fixes_irrigation)"],
        ["Coût de l'irrigation (méthode v3), annexe 5", "moteur/financier.py"],
        ["Courbes rendement-eau, Ymax INRAE", "moteur/courbes.py"],
        ["Offre en eau, répartition", "moteur/scenario.py (offre_eau), moteur/repartition.py"],
        ["Coûts des actions, chronique, VAN, TRI, FNTA, récupération des coûts", "moteur/scenario.py (couts_actions, chronique, evaluer)"],
        ["Programme adopté, point nodal", "moteur/programme.py"],
        ["Sensibilité, risque, croisement climatique", "moteur/scenario.py (sensibilite), moteur/risques.py, moteur/service.py"],
        ["Analyse multicritère", "moteur/amc.py"],
        ["Fonctions génériques du guide (annexe 6)", "moteur/acb.py"],
        ["Contrôles", "tests/test_moteur.py, test_guide_annexe6.py, test_annexe5_v3.py, test_cadres_climat.py"],
        ["Cette note", "docs/livrables/generer_note_methodo.py, _note_calculs.py"],
    ], [7, 9.6], taille=9)

    h(d, "Annexe D. Glossaire")
    tableau(d, ["Terme", "Définition"], [
        ["AUP, OUGC", "Autorisation unique de prélèvement, délivrée à l'organisme unique de gestion collective qui répartit l'eau entre irrigants"],
        ["BNPE", "Banque nationale des prélèvements quantitatifs en eau (OFB)"],
        ["DOE", "Débit objectif d'étiage, fixé au point nodal par le SDAGE"],
        ["EBE", "Excédent brut d'exploitation : ce qui reste après les charges courantes, avant annuités"],
        ["Efficience", "Part de l'eau prélevée qui arrive à la plante (enrouleur 0,875 ; pivot 0,92)"],
        ["ERC", "Éviter, réduire, compenser"],
        ["FNTA", "Flux net de trésorerie actualisé : VAN du point de vue d'un acteur"],
        ["PRA", "Petite région agricole : maille des abaques"],
        ["RICA", "Réseau d'information comptable agricole"],
        ["TRI", "Taux de rentabilité interne : taux qui annule la VAN"],
        ["UTA", "Unité de travail annuel"],
        ["V95", "Volume qui donne 95 % du gain de rendement maximal permis par l'irrigation"],
        ["VA", "Valeur ajoutée : production moins consommations intermédiaires"],
        ["VAN", "Valeur actuelle nette : somme des gains moins les coûts, chaque année ramenée à aujourd'hui"],
        ["ZRE", "Zone de répartition des eaux : ressource en déficit chronique"],
    ], [3, 13.6], taille=9)

    saut(d)
    h(d, "Annexe E. Données de la typologie Garonne amont")
    para(d, "Valeurs de la situation actuelle, par exploitation moyenne de chaque type (registre initial).")
    tableau(d, ["Type", "Nb", "PRA", "Sol", "Accès / source", "Matériel", "Sous-bassins"], [
        [t["id"], n(t["nombre"]), t.get("pra", ""), t["sol"], f"{t['acces']} / {t.get('source_eau') or '–'}",
         ", ".join(f"{k} {pc(v)}" for k, v in (t.get("materiel") or {}).items()) or "–",
         ", ".join(f"{k} {pc(v)}" for k, v in t["sous_bassins"].items())] for t in D["types"]
    ], [1.2, 1.1, 1.5, 1.6, 4, 3.6, 3.6], taille=8)
    tableau(d, ["Type", "Assolement irrigué (ha)", "Assolement en sec (ha)", "Volume attribué (m³)"], [
        [t["id"], ", ".join(f"{D['cultures'][c]['libelle']} {n(v, 1)}" for c, v in t["irrigue"].items()) or "–",
         ", ".join(f"{D['cultures'][c]['libelle']} {n(v, 1)}" for c, v in t["pluvial"].items()) or "–", n(t["v_attribue"])]
        for t in D["types"]
    ], [1.2, 6, 6.4, 3], taille=8)
    tableau(d, ["Type", "UTA", "UTA fam.", "Charges de structure (€)", "Aides (€)", "Annuités (€)", "Modèle RICA"], [
        [t["id"], n(t["uta"], 1), n(t["uta_familiale"], 1), n(t["charges_structure"]), n(t["aides"]), n(t["annuites"]),
         t.get("modele_regional", "")] for t in D["types"]
    ], [1.2, 1.2, 1.5, 3.2, 2.2, 2.2, 4.5], taille=8)
    tableau(d, ["Culture", "Prix", "Charges opérationnelles (€/ha)", "Indice", "Source du prix"], [
        [c["libelle"], n(c["prix"]), n(c["charges_ope"]), n(c.get("indice_charges"), 1), str(c.get("source_prix", ""))[:90]]
        for c in D["cultures"].values()
    ], [3, 1.4, 2.6, 1.4, 8.2], taille=8)

    sortie = os.path.join(ICI, "TERRITEAU_note_methodologique.docx")
    try:
        d.save(sortie)
    except PermissionError:  # fichier ouvert dans Word
        sortie = sortie.replace(".docx", "_" + dt.date.today().isoformat() + ".docx")
        d.save(sortie)
    print(sortie)


if __name__ == "__main__":
    main()
