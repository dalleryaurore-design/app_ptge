# -*- coding: utf-8 -*-
"""Génère la note méthodologique TERRITEAU (Word) à destination des collègues INRAE.

    python docs/livrables/generer_note_methodo.py
Les chiffres du territoire test (périmètre, RPG, RA 2020, CropWat) sont relus dans donnees/ à chaque génération.
"""
import json
import os
import sys

ICI = os.path.dirname(os.path.abspath(__file__))
RACINE = os.path.dirname(os.path.dirname(ICI))
sys.path.insert(0, ICI)
from _outils_docx import (encadre, formule, h, image, nouveau, page_titre, para, puces, numeros, saut,  # noqa: E402
                          sommaire, tableau)

FIG = os.path.join(ICI, "figures")
DON = os.path.join(RACINE, "donnees")


def lire(*p):
    try:
        with open(os.path.join(DON, *p), encoding="utf-8") as f:
            return json.load(f)
    except OSError:
        return None


def n(v, d=0):
    s = f"{v:,.{d}f}".replace(",", " ").replace(".", ",")
    return s.replace("-", "−")


IRR = lire("ra2020", "garonne_amont_irrigation.json")
BES = lire("cropwat", "garonne_amont_besoins.json")
DATE = "décembre 2026"


def chiffres_cropwat():
    """Texte des résultats CropWat (série simulée) ; None si le calcul n'a pas encore été agrégé."""
    if not BES:
        return ("Calcul en cours : les volumes par sous-bassin (année médiane, 1 an sur 5, 1 an sur 10) seront "
                "reportés ici dès que la série 2003–2022 sera simulée."), []
    m, p = BES["meta"], BES["perimetre"]["volume_m3"]
    bes = {}
    for c in ("MIS", "SOJ", "SOG"):
        xs = [v["besoin_mm"][c] for v in BES["communes"].values() if c in v["besoin_mm"]]
        if xs:
            xs.sort(key=lambda s: s["mediane"])
            bes[c] = xs[len(xs) // 2]
    noms = {"MIS": "maïs", "SOJ": "soja", "SOG": "sorgho"}
    txt = (f"Série {m['annees'][0]}–{m['annees'][1]} ({m['n_annees']} campagnes, climat : {m['source_court']}). "
           + " ; ".join(f"besoin net du {noms[c]} (commune médiane) : {n(s['mediane'])} mm en année médiane, "
                        f"{n(s['p80'])} mm une année sur cinq" for c, s in bes.items())
           + f". Volume net théorique sur les surfaces irriguées estimées : {n(p['mediane']/1e6, 1)} Mm³ en année "
           f"médiane, {n(p['p80']/1e6, 1)} Mm³ une année sur cinq (P80) et {n(p['p90']/1e6, 1)} Mm³ une année sur dix (P90).")
    lignes = []
    for code, sb in sorted(BES["sous_bassins"].items(), key=lambda kv: -kv[1]["volume_m3"]["p80"])[:8]:
        v = sb["volume_m3"]
        lignes.append([code, n(v["mediane"] / 1e6, 2), n(v["p80"] / 1e6, 2), n(v["p90"] / 1e6, 2)])
    return txt, lignes


def sections_garonne_amont(d):
    """Abaque provisoire, volume brut, restrictions et climat futur, typologie, volumes prélevables, compte de
    l'irrigation, premiers résultats et comparaison avec l'étude 2020 (relus dans donnees/)."""
    try:
        terr = lire("territoire_garonne_amont.json")
        typo = lire("typologie", "garonne_amont_typologie.json")
        res = lire("resultats", "garonne_amont_reference.json")
        meta = lire("abaques", "garonne_amont", "cropwat_garonne_amont.meta.json")
    except (OSError, ValueError):
        return
    if None in (terr, typo, res, meta):
        return
    tr = terr["territoire"]
    h(d, "6.6 L'abaque provisoire : culture × PRA × stratégie × sol × année", 2)
    para(d, "L'INRAE produira avec OPTIRRIG, pour chaque culture, petite région agricole (PRA), stratégie d'irrigation "
            "(pluviale, résilience, optimisée, confort), type de sol et type d'année (médiane, sèche), le couple "
            "**volume – rendement**. En attendant, l'appli produit le même tableau avec CropWat "
            "(`outils/cropwat_abaque.R`, puis `outils/abaque_construire.py`), au même format "
            "(`donnees/abaques/garonne_amont/cropwat_garonne_amont.csv`) : le fichier OPTIRRIG le remplacera sans "
            "changer le moteur.")
    tableau(d, ["Dimension", "Valeurs provisoires", "Source"], [
        ["Cultures", "Maïs grain (et, par la même réponse à l'eau, maïs fourrage et maïs semence), soja, sorgho, tournesol",
         "Paramètres FAO-56 / FAO-33 ; jeux du package CropWat (soja, tournesol)"],
        ["PRA", f"{len(meta['pra'])} PRA du périmètre", "Grille SAFRAN-PRA (DRAAF PACA SRISE, data.gouv.fr), `donnees/referentiels/safran_grid_pra.csv`"],
        ["Stratégies", "pluviale : aucun apport ; résilience : apport quand l'épuisement du sol dépasse 0,5 RFU + 0,5 RU ; "
                       "optimisée : quand il dépasse la RFU ; confort : quand il dépasse la moitié de la RFU ; chaque apport "
                       "ramène le sol à la capacité au champ",
         "Fonction d'irrigation de CropWat (CW_irrig_fun_factory) ; définitions à remplacer par celles d'OPTIRRIG"],
        ["Sols", "superficiel 50 mm / 0,40 m ; moyen 100 mm / 0,75 m ; profond 175 mm / 1,50 m", "Classes de la fiche de cadrage OPTIRRIG"],
        ["Années", "médiane ; sèche 1 sur 5 (moyenne des années au-delà du 80e centile du déficit avril-septembre ET0 − P) ; "
                   "sèche 1 sur 10 (au-delà du 90e) ; série 2003-2022", "ERA5 (Copernicus) via Open-Meteo, `donnees/climat/garonne_amont_openmeteo.csv`"],
        ["Restrictions", "C0 aucune ; C2 interdiction du 5 au 18 août ; C3 arrêt au 1er août", "Calendriers provisoires, à caler sur les arrêtés sécheresse (VigiEau)"],
        ["Climat futur", "H2 (2041-2070) et H3 (2071-2100) : série observée × rapports mensuels P et ET0", "DRIAS ALADIN63_CNRM-CM5 RCP4.5, cache de app_cout_irrigation_v3, `donnees/climat/garonne_amont_drias_deltas.csv`"],
        ["Rendement", "Ymax × rendement relatif CropWat ; Ymax maïs 10,7, soja 3,8, sorgho 8,0, tournesol 3,2 t/ha",
         "Référentiel app_cout_irrigation_v3 (Agreste 2025, Terres Inovia) ; maïs fourrage 15 t MS et semence 3,6 t : estimations"],
    ], [3, 7.6, 6])
    para(d, "Le moteur lit, pour chaque type d'exploitation, la courbe de sa PRA, de son sol, du type d'année et du "
            "calendrier de restriction ; les couples des quatre stratégies sont réduits à leur **enveloppe concave "
            "croissante** (`moteur/courbes.py`) : une stratégie qui consomme plus sans rapporter plus est écartée. La "
            "courbe portant déjà le type d'année, les anciens facteurs d'année ne s'appliquent plus.")
    h(d, "6.7 Du besoin net au volume brut, restrictions et climat futur", 2)
    para(d, "Le volume prélevé est le volume apporté divisé par l'**efficience du matériel** de chaque type : 0,875 pour "
            "l'enrouleur (Serra-Wittling et Molle, 2017) et 0,92 pour le pivot (Granier et Deumier, 2013), pondérés par "
            "les parts de matériel du type (à valider) : 0,88 à 0,90. Les **restrictions** entrent par le calendrier de "
            "l'année type (C0 en année médiane, C2 en année sèche 1 sur 5, C3 en 1 sur 10). Le **climat futur** est "
            "représenté par les rapports de l'abaque entre climat H2 ou H3 et climat de référence (maïs, sol moyen, "
            "moyenne des PRA) :")
    puces(d, [f"{t['libelle']} : besoin × {n(t['facteur_besoin'], 3)}, rendement en sec × {n(t['facteur_y0'], 3)}"
              for t in terr["trajectoires_climat"]])
    para(d, "La baisse de la ressource elle-même (débits d'étiage, Explore2) n'est pas encore représentée.", italique=True)

    h(d, "6.8 La typologie Garonne Amont (proposition à valider)", 2)
    para(d, "Six types sont construits par `outils/construire_typologie.py` à partir de données publiques ; la fiche de "
            "validation est dans `docs/garonne_amont/fiche_validation_typologie.md`.")
    act = res["actuel"]["annees"]["mediane"]["types"]
    tableau(d, ["Type", "Nombre", "SAU / irrigué (ha)", "Sol", "Accès", "Volume (m³)", "Revenu simulé (€)"], [
        [f"{t['id']} {t['nom']}", n(t["nombre"]), f"{n(sum(t['irrigue'].values()) + sum(t['pluvial'].values()))} / {n(sum(t['irrigue'].values()), 1)}",
         t["sol"], t["source_eau"] or "–", n(t["v_attribue"]), n(act[t["id"]]["revenu"])] for t in terr["types"]],
        [5.2, 1.6, 2.4, 1.8, 2.6, 1.8, 2.2], taille=8.5)
    puces(d, ["**Surface irriguée** : RA 2020 × RPG 2024 par commune ; affectée à T2 dans le périmètre de gestion "
              "collective 230 (Saint-Martory), à T1 dans la vallée (O02, O06, O08), à T3 ailleurs ; dans les communes "
              "d'élevage, une part va à T4, calée sur le poids des exploitations « maïs grain et fourrages » en "
              "Occitanie (5,8 % de la surface irriguée en maïs).",
              "**Taille** : SAU, SAU irriguée et ETP des types régionaux d'irrigants (DRAAF Occitanie, *Typologie des "
              "exploitations irrigantes – RA 2020*, L'Essentiel n° 1, janvier 2024). Nombre = surface irriguée du type / "
              "surface irriguée par exploitation.",
              "**Économie** : aides, charges de structure (charges externes, fermage, impôts, personnel), annuités "
              "(amortissements + frais financiers) et UTA du RICA Occitanie 2021, 2023 et 2024 (DRAAF Occitanie, "
              "SRISET), ramenés à l'hectare. Les ateliers animaux (T4, T6) sont calés sur l'EBE RICA.",
              f"**Volume** : prélèvements BNPE 2018 au prorata de la surface irriguée ({n(typo['controle']['prelevement_moyen_m3_ha'])} m³/ha).",
              "**Sol et PRA** : réserve utile de la grille SAFRAN pondérée par la surface irriguée ; PRA dominante du type."])

    h(d, "6.9 Volumes prélevables", 2)
    para(d, f"Volume actuel pour l'agriculture : **{n(tr['volume_prelevable_actuel_mm3'], 1)} Mm³**, prélèvements "
            "d'irrigation 2018 du périmètre (BNPE, OFB, synthèse communale ; `donnees/prelevements/`). Réduction "
            f"réglementaire : **−{n(tr['reduction_reglementaire_pct'], 1)} %**. {tr['reduction_note']} Sources : arrêté "
            "inter-préfectoral de l'autorisation unique pluriannuelle de l'OUGC Garonne amont (janvier 2024, n° "
            "82-2024-01-03-00004 ; 63,60 → 48,21 Mm³ de 2024 à 2027 en cours d'eau et nappe d'accompagnement) ; OUGC "
            "Canal de Saint-Martory (32 → 27,24 Mm³ à l'horizon 2031). Les volumes de l'AUP ne sont pas ventilés par "
            "périmètre élémentaire : la réduction est donc appliquée en pourcentage.")
    h(d, "6.10 Le compte de l'irrigation de chaque exploitation (méthode app_cout_irrigation_v3)", 2)
    para(d, "Pour chaque type et chaque année simulée, `moteur/financier.py` reprend la chaîne de calcul de "
            "app_cout_irrigation_v3 (`moteur/calcul.py`) avec son référentiel (`donnees/referentiels/irrigation_v3.json`, "
            "extrait par `outils/extraire_referentiel_v3.py` avec la référence de chaque valeur) :")
    puces(d, ["volume prélevé = volume apporté / efficience ;",
              "**énergie** 0,07 €/m³ prélevé (CGEDD et CGAAER, 2020), sauf eau livrée sous pression par l'ASA ;",
              "**redevance** Adour-Garonne : catégorie 2 (ZRE) 2,08 c€/m³, catégorie 1 pour une retenue collinaire, seuil "
              "d'assujettissement 7 000 m³ (délibération DL/CA/25-39) ; comprise dans le tarif de l'ASA ;",
              "**matériel** : CAPEX par hectare (enrouleur 1 700 €, pivot 2 121 €, Chambres d'agriculture 2025) net de "
              "40 % de subvention, annualisé a = i (1 + i)ⁿ / ((1 + i)ⁿ − 1) à 3 % sur 20 ou 25 ans, plus la maintenance "
              "(61 ou 74 €/ha) ; **main-d'œuvre** 57 ou 4 €/ha (Arvalis, 2018) ;",
              "**accès** : forage, station en rivière, retenue (8 €/m³ stocké), ASA (branchement 6 000 €, 180 €/ha et "
              "0,13 €/m³) ; l'ouvrage est supposé amorti pour les irrigants installés (à valider) ;",
              "charges **fixes** et **variables**, coût total **avec et sans subvention**, **gain** = supplément de "
              "rendement × prix, **bilan**, **prix d'équilibre** et gain de rendement minimal."])
    para(d, "Ce compte s'affiche dans AG-EAU-RA (Séance → Comprendre → par type → détail d'une exploitation). C'est une "
            "lecture : l'énergie, la redevance et l'ASA sont déjà dans la marge brute du moteur, l'amortissement dans "
            "les charges de structure et les annuités du RICA ; il n'est pas ajouté une seconde fois au revenu.",
            italique=True)
    comptes = {k: v["compte"] for k, v in act.items() if v["compte"]}
    tableau(d, ["Type", "Coût (€/ha irr.)", "c€/m³", "Gain (€/ha)", "Bilan (€/ha)", "Prix d'équilibre (€/t)", "Sans subvention"], [
        [k, n(c["par_ha"]), n(c["par_m3"] * 100, 1), n(c["gain"] / c["irr_ha"]), n(c["bilan_par_ha"]), n(c["seuil_prix"]),
         n(c["seuil_prix_sans_subvention"])] for k, c in comptes.items()], [2, 2.4, 1.6, 2.2, 2.2, 3, 3], taille=9)

    h(d, "6.11 Premiers résultats et comparaison avec l'étude 2020", 2)
    a, f = res["actuel"]["esp"], res["S0_2050"]["esp"]
    para(d, f"Situation actuelle : {n(a['attribue'] / 1e6, 1)} Mm³ pour un besoin de conduite optimisée de "
            f"{n(a['besoin_v95'] / 1e6, 1)} Mm³ ; revenu agricole total {n(a['revenu'] / 1e6, 1)} M€ ; "
            f"{n(a['nb_sous_seuil'])} exploitations sous le seuil de revenu. Référence 2050 sans PTGE (S0, climat de "
            f"fin de siècle RCP4.5, volume −{n(tr['reduction_reglementaire_pct'], 1)} %) : {n(f['attribue'] / 1e6, 1)} Mm³ "
            f"pour {n(f['besoin_v95'] / 1e6, 1)} Mm³ de besoin ; revenu {n(f['revenu'] / 1e6, 1)} M€ ; "
            f"{n(f['nb_sous_seuil'])} exploitations sous le seuil. Ces chiffres sont provisoires (courbes CropWat, "
            "typologie non validée, prix et charges à arrêter).")
    para(d, "La comparaison avec l'étude Eaucéa 2020 est faite **après** nos calculs ; aucune de ses valeurs n'est "
            "une hypothèse de l'appli (`docs/garonne_amont/comparaison_etude_2020.md`) :")
    tableau(d, ["Grandeur", "Notre analyse", "Étude 2020"], [
        ["Surface irriguée", f"{n(typo['controle']['surface_irriguee_ha'])} ha (RA 2020 × RPG 2024)", "11 558 ha (RGA 2010) ; 12 602 ha (DRAAF 2016)"],
        ["Prélèvements d'irrigation", f"{n(typo['controle']['volume_bnpe_2018_m3'] / 1e6, 1)} Mm³ (BNPE 2018)", "23 à 34 Mm³ (moyennes 2003-2016)"],
        ["Besoin théorique", f"{n(a['besoin_v95'] / 1e6, 1)} Mm³ brut (conduite optimisée, CropWat)", "≈ 25 Mm³ (2 200 m³/ha de maïs)"],
        ["Coût de l'irrigation du maïs", "≈ 320 à 570 €/ha irrigué selon le type", "300 à 500 €/ha"],
        ["Gain de rendement du maïs", f"{n(comptes['T1']['gain_t'] / comptes['T1']['irr_ha'] * 10, 1)} q/ha (T1)" if "T1" in comptes else "–", "28 q/ha"],
        ["Prix d'équilibre du maïs", " / ".join(f"{k} {n(c['seuil_prix'])}" for k, c in comptes.items()) + " €/t", "215 €/t"],
    ], [4, 6.3, 6.3])
    para(d, "Surfaces et gain de rendement concordent. Les volumes diffèrent (une seule année BNPE, contre une moyenne "
            "pluriannuelle). Le besoin sans stress de CropWat dépasse les prélèvements réels : les irrigants apportent "
            "moins qu'une conduite optimisée, ce que les stratégies d'OPTIRRIG devront représenter. Le prix d'équilibre "
            "dépend surtout du coût du matériel (amorti ou non, subventionné ou non) et de l'énergie.")


def main():
    d = nouveau("TERRITEAU – note méthodologique")
    page_titre(d, "Note méthodologique · document de travail",
               "TERRITEAU",
               "Un outil d'analyse socio-économique et de concertation pour les PTGE à composante agricole",
               ["Méthode, contenu de l'application et état d'avancement",
                "À l'attention des collègues de l'INRAE (UMR G-EAU) et du développeur",
                f"Version du {DATE}",
                "Document de travail, à relire et à compléter : les hypothèses marquées « à valider » ne sont pas arrêtées."])
    sommaire(d)

    # ------------------------------------------------------------------------------------------------------------
    h(d, "1. Objet du document et message principal")
    para(d, "Ce document décrit l'application TERRITEAU : ce qu'elle calcule, comment, avec quelles données et "
            "quelles hypothèses, et ce qu'elle permet de faire en atelier. Il s'adresse aux collègues de l'INRAE "
            "qui connaissent le guide d'analyse économique et financière des PTGE et les modèles agronomiques "
            "(CropWat, OPTIRRIG). Il doit leur permettre de vérifier la méthode, de dire ce qui manque ou doit être "
            "corrigé, et de préparer avec le développeur la suite des travaux.")
    encadre(d, "En résumé", [
        "L'application met en œuvre l'**analyse coûts-bénéfices (ACB) du guide INRAE** (Loubier, Garin, Hassenforder, "
        "Lejars) : écart entre un scénario avec projet et un **scénario de référence sans PTGE**, sur 40 ans, du point "
        "de vue de la collectivité (VAN économique) et de celui de chaque acteur (VAN financière, FNTA).",
        "Le calcul part d'**exploitations types** dont les rendements répondent à l'eau par des **courbes "
        "rendement-volume** (abaques OPTIRRIG quand ils existent). L'eau disponible est partagée selon une **règle de "
        "répartition** choisie, puis chaque exploitation l'affecte aux cultures où elle rapporte le plus.",
        "Les résultats sont présentés **séparément**, sans note globale : par acteur, par sous-bassin, par type "
        "d'exploitation et par filière, avec une **analyse multicritère** où chaque collège applique ses propres poids.",
        "Deux espaces : **ANALYSE** pour le bureau d'études (données, hypothèses, scénarios, analyses, rapport) et "
        "**AG-EAU-RA** pour l'animateur (préparation des ateliers, séance, variantes en direct, registre, compte rendu).",
        "Le moteur tourne aujourd'hui sur un **territoire de démonstration fictif** (« Val de Lise »). Le territoire "
        "test réel, **Garonne Amont**, est en cours d'intégration : périmètre, RPG, irrigation RA 2020 et besoins CropWat "
        "sont faits ; la typologie et le raccordement au moteur restent à faire.",
    ])

    # ------------------------------------------------------------------------------------------------------------
    h(d, "2. Le cadre méthodologique")
    h(d, "2.1 Référence : le guide INRAE", 2)
    para(d, "La méthode suit le guide « Analyse économique et financière des PTGE à composante agricole – principes "
            "méthodologiques » (Loubier S., Garin P., Hassenforder E., Lejars C., Irstea/Cirad). L'application en "
            "reprend les notions et les formules, avec les références de pages dans le code. Les exemples de "
            "l'annexe 6 du guide servent de **test de référence** : un test automatique vérifie que le moteur "
            "retrouve les valeurs du guide (VAN, annuités, taux de subvention d'équilibre).")
    para(d, "Les étapes de la démarche PTGE structurent l'outil :")
    numeros(d, ["Périmètre, gouvernance et état des lieux ;", "Diagnostic et scénario de référence ;",
                "Scénarios et programme d'actions ;", "Mise en œuvre, financement et suivi."])

    h(d, "2.2 Le scénario de référence (sans PTGE)", 2)
    para(d, "Toute l'analyse est un **différentiel** entre un scénario et la référence. La référence n'est pas la "
            "situation actuelle : c'est ce qui se passerait sans PTGE à l'horizon choisi (2050 par défaut), donc avec "
            "le changement climatique, la baisse réglementaire du volume prélevable, l'évolution des prix et des "
            "charges, l'adaptation spontanée des exploitants et l'évolution des structures. La situation actuelle "
            "(horizon 2025) sert de point de départ et de base aux seuils des filières et à l'indicateur d'équité.")
    tableau(d, ["Composante de la référence", "Variantes proposées", "Ce qu'elle modifie"], [
        ["Trajectoire climatique", "limite · centrale · stress", "Besoins en eau (V95), rendements en sec (Y0) et maximaux (Ymax), disponibilité de la ressource"],
        ["Marchés agricoles", "défavorable · tendanciel · favorable", "Facteur sur les prix des produits"],
        ["Énergie et intrants", "bas · tendanciel · haut", "Charges opérationnelles et coût de pompage"],
        ["Adaptation spontanée", "faible · modérée · forte", "Part du maïs grain qui passe au sorgho irrigué ou au tournesol en sec, selon le sol"],
        ["Structures", "stabilité · tendance · accélérée", "Baisse du nombre d'exploitations et des emplois agricoles"],
        ["Horizon", "2025 · 2030 · 2040 · 2050 · 2070", "Fraction de la trajectoire appliquée (0 ; 0,25 ; 0,6 ; 1 ; 1,5)"],
        ["Volume prélevable", "baisse réglementaire (20 % en démonstration)", "Volume disponible pour l'agriculture"],
    ], [4.2, 4.6, 7.8])

    h(d, "2.3 La variabilité climatique : trois années types", 2)
    para(d, "Chaque scénario est simulé sur trois années types, pondérées par leur fréquence. Les résultats annuels "
            "présentés comme « moyenne des années » sont l'espérance sur ces trois années.")
    tableau(d, ["Année type", "Poids", "Usage dans l'analyse"], [
        ["Médiane", "0,7", "Résultats courants, coût-efficacité, détail par type"],
        ["Sèche 1 année sur 5", "0,2", "Prélèvements à l'étiage (critère multicritère), répartition de l'eau"],
        ["Sèche 1 année sur 10", "0,1", "Résilience : revenu agricole en année très sèche"],
    ], [4.5, 2, 10.1])
    para(d, "La pondération (0,7 / 0,2 / 0,1) est une hypothèse simple qui approche la distribution par trois points ; "
            "elle est à discuter (voir § 9).", italique=True)

    h(d, "2.4 Les indicateurs de l'analyse coûts-bénéfices", 2)
    para(d, "**VAN économique (point de vue de la collectivité).** Somme actualisée, sur la durée d'analyse "
            "(40 ans, taux de 2,5 %), des écarts annuels de valeur ajoutée agricole et des filières, des transferts liés "
            "à l'eau (redevances, tarifs), moins le fonctionnement des ouvrages et les investissements (renouvellements "
            "compris). Les effets ne sont atteints qu'après la période de déploiement des leviers (montée en charge "
            "linéaire).")
    formule(d, "VAN = Σₜ [ (B − C)projet − (B − C)référence ] / (1 + a)ᵗ        (guide, p. 77)")
    para(d, "Les **effets induits** sur le tertiaire (multiplicateur de 0,24 € par € de valeur ajoutée agricole et "
            "filière) sont présentés à part, dans une « VAN avec effets induits », pour ne pas mélanger effets directs "
            "et indirects. Les **subventions** sont des transferts : elles ne changent pas la VAN économique mais "
            "comptent dans la VAN de chaque acteur.")
    para(d, "**VAN financière des irrigants et FNTA.** Écart d'EBE des exploitations irrigantes, actualisé à 6 % sur "
            "20 ans, moins leurs investissements nets d'aide. Le module générique `acb.py` calcule aussi le **flux net "
            "de trésorerie actualisé** (FNTA) de chaque acteur privé et le **taux de subvention d'équilibre** "
            "(plus petit taux qui rend le FNTA positif, par dichotomie).")
    formule(d, "FNTA = Σₜ₌₁..T [ (B − C)projet − (B − C)référence ] / (1 + i)ᵗ ,  T = 15 à 20 ans        (guide, p. 78)")
    formule(d, "Annuité = I (1 − s) · i (1 + i)ᴰ / ((1 + i)ᴰ − 1)        (annexe 6)")
    para(d, "**Les quatre cas du guide** (p. 31), à partir du signe de la VAN économique et du FNTA privé : "
            "réalisable (souhaitable et rentable), à aider (souhaitable, pas rentable), à dissuader (rentable, pas "
            "souhaitable), non réalisable.")
    para(d, "**Coût public.** Subventions d'investissement (à chaque renouvellement) et aides annuelles, actualisées.")
    para(d, "**Coût-efficacité.** Coût annualisé des leviers (investissement annualisé + fonctionnement) divisé par le "
            "volume « gagné » en année médiane : volume économisé (baisse du besoin V95 et économies d'eau potable) plus "
            "volume mobilisé (retenues, REUT). Chaque levier est aussi évalué seul face à la référence et les leviers "
            "sont classés par coût au m³.")
    para(d, "**Récupération des coûts des retenues.** Recettes du tarif rapportées au fonctionnement, puis au coût "
            "complet (fonctionnement + annuité nette d'aide) ; tarifs d'équilibre correspondants.")
    para(d, "**Analyse distributive.** Qui paie, qui gagne : matrice par acteur (irrigants, non-irrigants, gestionnaire "
            "des retenues, financeurs publics, filières, usagers de l'eau potable, milieux, économie locale), écarts "
            "par sous-bassin et par type d'exploitation, dispersion des écarts de revenu entre types.")
    para(d, "**Sensibilité.** La VAN économique est recalculée en faisant varier une hypothèse à la fois entre une "
            "borne basse et une borne haute (prix, énergie, climat, adaptation spontanée, taux d'actualisation 2 % "
            "à 4,5 %, baisse du volume prélevable 10 % à 30 %), puis présentée en diagramme « tornade ».")

    h(d, "2.5 L'analyse multicritère : pas de note globale", 2)
    para(d, "Neuf critères sont calculés pour chaque scénario. Ils restent séparés. L'outil normalise chaque critère "
            "de 0 (le moins bon des scénarios comparés) à 1 (le meilleur), puis :")
    puces(d, ["donne le **classement propre à chaque collège** (profession agricole, associations environnementales, "
              "collectivités et élus, État et agence de l'eau) à partir des poids que ce collège choisit ;",
              "identifie les **scénarios non dominés** (Pareto) : ceux qu'aucun autre ne bat sur tous les critères à la fois ;",
              "mesure la **robustesse** : le nombre de collèges pour lesquels chaque scénario arrive premier."])
    tableau(d, ["Critère", "Sens", "Unité"], [
        ["Revenu agricole (écart annuel moyen à la référence)", "plus haut = mieux", "M€/an"],
        ["Emplois agricoles et des filières", "plus haut = mieux", "emplois"],
        ["Valeur ajoutée agriculture + filières", "plus haut = mieux", "M€/an"],
        ["Prélèvements dans le milieu à l'étiage (année sèche 1/5)", "plus bas = mieux", "Mm³"],
        ["Consommation nette de l'agriculture", "plus bas = mieux", "Mm³/an"],
        ["Coût public actualisé", "plus bas = mieux", "M€"],
        ["Exploitations sous le seuil de revenu (revenu moyen pluriannuel)", "plus bas = mieux", "exploitations"],
        ["Équité : dispersion entre types des écarts de revenu par rapport à aujourd'hui", "plus bas = mieux", "points de %"],
        ["Résilience : revenu agricole en année sèche 1/10", "plus haut = mieux", "M€"],
    ], [10, 3.5, 3.1])

    # ------------------------------------------------------------------------------------------------------------
    h(d, "3. Architecture de l'application")
    para(d, "L'application est un site web (Python, Flask) qui suit le Système de design de l'État (DSFR). Elle "
            "fonctionne sur un poste ou un serveur, sans base de données : les données du territoire sont dans des "
            "fichiers JSON et CSV, et l'état du projet (valeurs saisies, scénarios, registre, séances) dans un fichier "
            "JSON historisé.")
    tableau(d, ["Élément", "Rôle"], [
        ["**ANALYSE** (analyse)", "Espace du bureau d'études et des experts : projet, carte du territoire, diagnostic, typologie, hypothèses et référence, leviers et scénarios, analyses, rapport et export Excel."],
        ["**AG-EAU-RA** (concertation)", "Espace de l'animateur : état de la démarche, préparation d'un atelier, séance, répartition de l'eau, registre des propositions et engagements, compte rendu."],
        ["`moteur/scenario.py`", "Cœur du calcul : contexte, préparation des types, offre en eau, simulation par année type, agrégation, évaluation (VAN, coût public, coût-efficacité), sensibilité."],
        ["`moteur/exploitation.py`", "Modèle d'exploitation type : allocation de l'eau par tranches de 10 mm, compte de résultat."],
        ["`moteur/courbes.py`", "Courbes rendement-volume : abaques OPTIRRIG ou courbe à trois points."],
        ["`moteur/repartition.py`", "Règles de partage d'un volume entre exploitations types et indicateurs d'équité."],
        ["`moteur/acb.py`", "Fonctions génériques du guide : VAN, VAN par acteur, annuité, FNTA, taux de subvention d'équilibre, quatre cas."],
        ["`moteur/amc.py`", "Critères, normalisation, classements par collège, scénarios non dominés, robustesse."],
        ["`moteur/service.py`", "Calcule ce qu'affichent les écrans (avec cache) : cartes de comparaison, décomposition, acteurs, zooms, règles, variantes."],
        ["`moteur/etat.py`", "État du projet et journal (qui, quoi, quand)."],
        ["`moteur/export_excel.py`", "Classeur Excel avec hypothèses, résultats et formules vivantes pour vérification."],
        ["`outils/`", "Scripts de préparation des données du territoire réel : périmètre (Sandre), RPG, RA 2020, mailles et sols, climat, CropWat."],
        ["`tests/`", "15 tests du moteur et 5 tests de conformité à l'annexe 6 du guide."],
    ], [4.6, 12])
    para(d, "Un calcul complet (situation actuelle, référence, scénarios, évaluations, multicritère) prend environ "
            "0,1 seconde : c'est ce qui permet de recalculer en direct pendant un atelier.")

    # ------------------------------------------------------------------------------------------------------------
    h(d, "4. Le modèle de calcul pas à pas")
    h(d, "4.1 Les exploitations types", 2)
    para(d, "Le territoire est représenté par des exploitations types. Chaque type est décrit par : nombre "
            "d'exploitations, sol (superficiel, moyen, profond), accès à l'eau (individuel, ASA, aucun), assolement "
            "irrigué et en sec (ha), efficience du matériel, volume attribué historique et taux de consommation, main "
            "d'œuvre (UTA totales et familiales), charges de structure, aides, annuités existantes, atelier d'élevage "
            "éventuel, et répartition entre sous-bassins.")
    para(d, "Le territoire de démonstration compte huit types : maïsiculteur de plaine, maïs semence sous contrat, "
            "grandes cultures de coteaux en sol superficiel, polyculture-élevage laitier, viticulture de coteaux, "
            "maraîchage diversifié en circuits courts, grandes cultures de l'amont, céréalier non irrigant.")
    para(d, "Pour un territoire réel, la typologie sera **construite automatiquement à partir du RICA, du RPG et du "
            "recensement agricole, puis validée par le bureau d'études** (et en atelier au niveau « standard »).")

    h(d, "4.2 La réponse des rendements à l'eau : courbes rendement-volume", 2)
    para(d, "C'est l'interface unique entre l'agronomie et l'économie. Deux sources, par ordre de priorité :")
    numeros(d, ["**Abaque OPTIRRIG** (culture × sol × année type × volume plafond → rendement), lu dans "
                "`donnees/abaques/` ; interpolation linéaire entre les volumes simulés. Y0, Ymax et V95 en sont déduits "
                "(V95 = plus petit volume qui donne 95 % du gain maximal).",
                "À défaut, **courbe à trois points** (Y0 rendement en sec, Ymax rendement maximal, V95), de forme concave :"])
    formule(d, "Y(V) = Y0 + (Ymax − Y0) · (1 − e^(−k·V)) ,   k = ln(20) / V95")
    para(d, "La courbe passe exactement par Y(V95) = Y0 + 0,95 (Ymax − Y0) : les premiers m³ rapportent plus que "
            "les derniers. Les courbes sont ensuite **transformées** par le climat (facteurs sur V95, Y0, Ymax), "
            "l'année type et les leviers (pilotage, esquive, sols), avec une sensibilité à la sécheresse propre à "
            "chaque culture. Le volume optimal économique est celui où le gain marginal égale le coût du m³ :")
    formule(d, "prix · dY/dV = coût du m³ prélevé × 10 / efficience")
    para(d, "Un seul abaque est fourni aujourd'hui, **fictif** (maïs grain en sol profond), pour tester la lecture. Les "
            "autres cultures utilisent la courbe à trois points, avec le statut « estimation ».", italique=True)

    h(d, "4.3 L'offre en eau", 2)
    para(d, "Le volume disponible pour l'agriculture est calculé ainsi :")
    numeros(d, ["volume prélevable actuel × (1 − baisse réglementaire) × (1 + ajustement propre au scénario) ;",
                "moins la part « substituée » des retenues (une retenue de substitution remplace des prélèvements "
                "estivaux dans le milieu) ;",
                "× disponibilité de la ressource (trajectoire climatique et année type) ;",
                "plus le volume des retenues × leur fiabilité dans l'année type, plus le volume de REUT."])
    para(d, "Le tarif moyen de l'eau stockée et la surtaxe d'une tarification incitative s'ajoutent au coût variable du m³.")

    h(d, "4.4 La répartition de l'eau entre exploitations", 2)
    para(d, "Toutes les règles reçoivent le même volume total et ne donnent jamais à une exploitation plus que son "
            "besoin théorique (V95). Le surplus est redistribué par niveaux. Ce sont des **hypothèses de travail à "
            "comparer**, pas des recommandations ni des règles de droit.")
    tableau(d, ["Règle", "Principe"], [
        ["Répartition historique", "Au prorata du volume consommé historiquement"],
        ["Au prorata des surfaces irrigables", "Au prorata de la surface irriguée"],
        ["Selon les besoins théoriques", "Au prorata du besoin V95"],
        ["Réduction uniforme", "Au prorata du volume autorisé historique (même baisse en % pour tous)"],
        ["Selon les sols et la vulnérabilité", "Besoin pondéré par le sol (superficiel 1,25 ; moyen 1 ; profond 0,85)"],
        ["Selon la valeur marginale de l'eau", "Chaque m³ va à la tranche qui rapporte le plus, tous types confondus"],
        ["Volume plancher garanti (combinable)", "Socle en % du besoin pour chacun, puis règle de base sur le reste"],
        ["Réallocation en cours de campagne (combinable)", "Les volumes non utilisés vont aux types qui n'ont pas atteint leur optimum"],
        ["Priorités agronomiques (stades critiques)", "Prévue, non encore implémentée"],
    ], [6, 10.6])

    h(d, "4.5 Le modèle d'exploitation", 2)
    para(d, "Pour chaque type, l'eau attribuée est répartie entre les cultures irriguées **par tranches de 10 mm**, "
            "classées par gain net décroissant par m³ (gain de produit moins coût variable de l'eau). Pas de solveur : "
            "l'exploitant s'arrête à son optimum économique (gain marginal = coût du m³) ou quand son volume est "
            "épuisé. La valeur marginale de l'eau est celle de la dernière tranche servie.")
    tableau(d, ["Solde", "Calcul"], [
        ["Marge brute", "Σ cultures [prix × rendement − charges opérationnelles − coût variable de l'eau] × surface"],
        ["EBE", "Marge brute + produit de l'atelier − charges de l'atelier + aides − charges de structure − part fixe ASA − fonctionnement des leviers (net d'aide)"],
        ["Revenu disponible", "EBE − annuités existantes − annuités des investissements des leviers (nets d'aide)"],
        ["Valeur ajoutée", "Production − consommations intermédiaires (charges opérationnelles, eau, atelier, leviers, part fixe, 60 % des charges de structure) ; hors aides"],
        ["Seuil de revenu", "15 000 € par UTA familiale ; un type est « sous le seuil » si son revenu moyen pluriannuel est inférieur"],
    ], [3.4, 13.2])
    para(d, "Le coût variable de l'eau distingue les **coûts réels** (énergie de pompage, part volumétrique de l'ASA) "
            "et les **transferts** (redevance, tarif d'une retenue, tarification incitative). Les transferts pèsent sur "
            "l'exploitant mais ne sont pas une perte pour la collectivité : ils sont réintégrés dans la VAN économique.")

    h(d, "4.6 Agrégation : filières, emplois, hydrologie, sous-bassins", 2)
    puces(d, ["**Filières** : valeur ajoutée et emplois proportionnels aux volumes collectés (coopérative, station de "
              "semences, cave, légumerie) ; un **seuil de viabilité** (part du volume actuel) signale une filière menacée.",
              "**Emplois agricoles** : UTA des types, corrigées de l'évolution des structures.",
              "**Hydrologie** : volume attribué, prélevé, consommé (85 % de l'apport), restitué ; part venant du "
              "stockage ; eau potable (+4 % à l'horizon, moins les fuites évitées) et industrie ; prélèvement total "
              "dans le milieu à l'étiage.",
              "**Sous-bassins** : valeur ajoutée, revenu, prélèvements, emplois et exploitations sous le seuil, au "
              "prorata de la présence de chaque type dans chaque sous-bassin."])
    para(d, "Le moteur **n'est pas un modèle hydrologique** : il ne simule pas les débits. Les résultats d'un "
            "modèle comme MAELIA peuvent être importés, pas recalculés.", italique=True)

    h(d, "4.7 Les leviers", 2)
    para(d, "Un scénario est une combinaison de leviers. Chaque levier a des paramètres par défaut (bibliothèque) "
            "que le scénario peut modifier : taux d'adoption, taux d'aide, durée de déploiement, et des paramètres propres.")
    tableau(d, ["Levier", "Famille", "Effet modélisé", "Coûts"], [
        ["Pilotage de l'irrigation (sondes, OAD, conseil)", "Sobriété", "Baisse du V95", "Investissement par exploitation + fonctionnement à l'ha"],
        ["Matériel efficient (rampes, goutte-à-goutte)", "Efficience", "Efficience vers une cible ; option « gel des surfaces » (sinon effet rebond : du blé passe en maïs irrigué)", "Investissement et fonctionnement à l'ha irrigué"],
        ["Esquive (variétés précoces, semis avancés)", "Pratiques", "Baisse du V95 et de Ymax, hausse de Y0 (maïs)", "–"],
        ["Substitution du maïs grain par le sorgho", "Assolement", "Part du maïs passée en sorgho ; décote de prix si débouché non garanti", "–"],
        ["Soja à la place du maïs grain", "Diversification", "Part du maïs passée en soja", "–"],
        ["Couverts et matière organique", "Sols", "Hausse de Y0, baisse du V95", "Fonctionnement à l'ha de SAU, aide annuelle"],
        ["Retenues de substitution", "Stockage", "Volume stocké × fiabilité ; part substituée retirée du milieu", "Investissement et fonctionnement au m³, tarif, porteur gestionnaire"],
        ["Réutilisation des eaux usées traitées", "Substitution", "Volume supplémentaire", "Investissement global, fonctionnement au m³, tarif"],
        ["Réduction des fuites d'eau potable", "Autres usages", "Baisse des prélèvements AEP", "Investissement global, porté par les collectivités"],
        ["Tarification incitative du m³", "Gouvernance", "Surcoût au m³ prélevé (transfert)", "–"],
    ], [4.4, 2.4, 5.6, 4.2], taille=9)
    para(d, "Le territoire de démonstration propose quatre scénarios : **S0** référence sans PTGE, **S1** sobriété "
            "(pilotage, efficience, tarification, fuites AEP), **S2** transformation agricole (esquive, sorgho, soja, "
            "sols), **S3** stockage ciblé (retenue, efficience).")

    # ------------------------------------------------------------------------------------------------------------
    h(d, "5. Les hypothèses : traçabilité et statut")
    para(d, "Chaque valeur utilisée est une hypothèse documentée : valeur par défaut, valeur retenue par le projet, "
            "source, statut de la donnée et état dans la concertation. **Une estimation n'est jamais présentée comme "
            "une observation.**")
    tableau(d, ["Statut de la donnée (de la plus sûre à la moins sûre)", "État dans la concertation"], [
        ["1. Donnée observée", "Proposée"],
        ["2. Donnée locale renseignée", "À examiner"],
        ["3. Référence régionale", "Contestée"],
        ["4. Référence nationale", "Validée"],
        ["5. Estimation ou approximation", ""],
        ["6. Donnée manquante (valeur par défaut, signalée)", ""],
    ], [9.3, 7.3])
    para(d, "Principales hypothèses économiques (valeurs de démonstration) :")
    tableau(d, ["Hypothèse", "Valeur", "Source indiquée"], [
        ["Taux d'actualisation (collectivité)", "2,5 %", "Taux de référence de l'évaluation socio-économique publique"],
        ["Taux d'actualisation (exploitant)", "6 %", "Hypothèse standard (5 à 10 % dans la note SGPE)"],
        ["Durée d'analyse", "40 ans", "Guide INRAE"],
        ["Horizon de l'exploitant", "20 ans", "Hypothèse standard"],
        ["Multiplicateur tertiaire", "0,24", "Étude Adour amont (UMR G-EAU)"],
        ["Part des charges de structure en consommations intermédiaires", "60 %", "RICA, grandes cultures (arrondi)"],
        ["Énergie de pompage", "0,07 €/m³", "CGEDD-CGAAER (2020)"],
        ["Redevance prélèvement irrigation", "0,012 €/m³", "Barème agence (démonstration)"],
        ["Part de l'apport consommée", "85 %", "Hypothèse standard"],
        ["Baisse du volume prélevable", "20 %", "Étude HMUC fictive"],
        ["Seuil de revenu par UTA familiale", "15 000 €", "Un peu moins d'un SMIC net annuel"],
        ["Prix (maïs grain, soja, sorgho, blé…)", "190, 420, 175, 215 €/t…", "FranceAgriMer, démonstration ; sorgho = 92 % du maïs"],
    ], [7, 3.3, 6.3])
    para(d, "Dans AG-EAU-RA, un participant peut **contester** une hypothèse. L'animateur voit immédiatement si les "
            "conclusions changent avec la valeur proposée (« Les conclusions changent-elles avec cette valeur ? »). "
            "La contestation est enregistrée dans le registre et le journal.")

    # ------------------------------------------------------------------------------------------------------------
    h(d, "6. Le territoire test : Garonne Amont")
    para(d, "Le premier territoire réel est le PTGE Garonne Amont. Les choix de travail sont les suivants :")
    puces(d, ["toutes les données viennent de **sources publiques**, traitées par des scripts reproductibles (`outils/`) ;",
              "l'étude existante du territoire (Eaucéa, 2020) sert **uniquement de comparaison a posteriori**. Aucune "
              "de ses valeurs n'est utilisée comme hypothèse : l'objectif est de vérifier que l'outil retrouve seul "
              "des ordres de grandeur cohérents ;",
              "durée d'analyse de 40 ans ; RPG et RA 2020 d'abord, statistiques SRISE ensuite."])

    h(d, "6.1 Le périmètre", 2)
    para(d, "Le périmètre est construit à partir du référentiel hydrographique (Sandre, BD Carthage) : **périmètre "
            "strict** = sous-secteurs hydrographiques O00 à O09 (Garonne de sa source à la confluence de la Louge et de "
            "la Nère), sans la zone O098 ; **périmètre élargi** = périmètre strict + périmètre de gestion collective du "
            "canal de Saint-Martory (Touch, Louge). Une commune est rattachée si plus de 1 % de sa surface est dans le "
            "périmètre, au sous-bassin où elle a le plus de surface. Résultat : 469 communes dans le périmètre strict, "
            "contre 472 annoncées par le PTGE.")
    if os.path.exists(os.path.join(FIG, "perimetre_garonne_amont.png")):
        image(d, os.path.join(FIG, "perimetre_garonne_amont.png"), 13,
              "Figure 1 – Périmètre strict, périmètre élargi et sous-bassins (Sandre, BD Carthage et PGC)")

    h(d, "6.2 L'assolement : le RPG 2024", 2)
    para(d, "Les parcelles du Registre parcellaire graphique 2024 sont téléchargées (Géoplateforme IGN) et rattachées "
            "à une commune par leur point intérieur. Surface déclarée : 266 398 ha dans le périmètre élargi, "
            "237 645 ha dans le strict. Cultures d'été retenues comme potentiellement irriguées : maïs (16 166 ha), "
            "sorgho (2 245 ha), soja (2 140 ha). Le sarrasin est exclu (code SRS, à ne pas confondre avec le sorgho, "
            "code SOG). **Le RPG ne dit pas quelles parcelles sont irriguées.**")
    if os.path.exists(os.path.join(FIG, "carte_rpg_ete.png")):
        image(d, os.path.join(FIG, "carte_rpg_ete.png"), 12.5, "Figure 2 – Maïs, soja et sorgho par commune (RPG 2024)")

    h(d, "6.3 Les surfaces irriguées : RA 2020", 2)
    if IRR:
        m = IRR.get("meta", {})
    para(d, "L'indicateur communal « part de la SAU irriguée » du recensement agricole 2020 (Agreste, fichier ouvert "
            "sur data.gouv.fr) est appliqué à la surface RPG de chaque commune. Pour les 169 communes sur 523 soumises "
            "au **secret statistique**, la surface irriguée est imputée : surfaces en maïs-soja-sorgho de la commune × "
            "taux d'irrigation de ces cultures observé dans le sous-bassin (ou dans le périmètre si le sous-bassin a "
            "moins de 200 ha connus), plafonné à 100 %. Résultat : **11 737 ha irrigués** (9 284 ha observés, "
            "2 453 ha imputés), soit 62 % des surfaces en maïs-soja-sorgho. Les communes à valeur connue portent 73 % "
            "des cultures d'été. Pour comparaison seulement, l'étude de 2020 annonçait 11 558 ha.")
    if os.path.exists(os.path.join(FIG, "carte_irrigation.png")):
        image(d, os.path.join(FIG, "carte_irrigation.png"), 12.5,
              "Figure 3 – Surface irriguée estimée par commune (RA 2020 × RPG 2024 ; gris = secret statistique)")

    h(d, "6.4 Les besoins en eau : CropWat, en attendant les abaques OPTIRRIG", 2)
    para(d, "Les besoins d'irrigation sont calculés avec le package R **CropWat** (INRAE, UMR G-EAU, D. Dorchies et "
            "al.), qui met en œuvre le bilan hydrique de la FAO (bulletin 56) et la réponse du rendement à l'eau "
            "(bulletins 33 et 66). Le calcul est fait **une fois par maille SAFRAN de 8 km et par culture** (maïs, soja, "
            "sorgho, tournesol) : 124 mailles, chacune avec sa réserve utile et sa profondeur de sol, moyennes pondérées "
            "des classes de la Base de données géographique des sols de France (BDGSF, INRAE). La valeur retenue pour "
            "chaque classe est son milieu : hypothèse à valider.")
    para(d, "**Conduite simulée** : campagne du 1er mars au 15 octobre, sol à la capacité au champ le 1er mars "
            "(recharge hivernale complète) ; irrigation déclenchée quand l'épuisement du sol atteint la réserve "
            "facilement utilisable (RFU), avec une dose qui ramène le sol à la capacité au champ ; aucune restriction. "
            "Une seconde simulation, **sans irrigation**, donne le rendement relatif en sec (1 − Ky (1 − ETa/ETc)), "
            "c'est-à-dire le rapport Y0/Ymax de chaque maille et de chaque année : c'est la passerelle vers les courbes "
            "rendement-volume du moteur, en attendant les abaques OPTIRRIG.")
    para(d, "**Climat** : la référence française est SAFRAN-SIM2 (Météo-France, données ouvertes). Le stockage de "
            "Météo-France n'étant pas joignable depuis le poste de calcul, la série actuelle utilise la réanalyse "
            "**ERA5** (Copernicus, maille de 0,25°, ET0 FAO-56) via Open-Meteo. Le script accepte les fichiers SIM2 "
            "dès qu'ils sont disponibles ; les résultats devront alors être recalculés.")
    para(d, "**Paramètres de cultures** (`donnees/cropwat/cultures_ptge.csv`) : Kc, profondeur racinaire, coefficient p "
            "et Ky de la FAO, durées de phases de FAO-56. **Les dates de semis sont des hypothèses à valider** : maïs "
            "le 20 avril, tournesol le 10 avril, soja le 5 mai, sorgho le 10 mai. Les besoins sont ensuite ramenés aux "
            "communes (pondération par la surface de chaque maille dans la commune) puis multipliés par les surfaces "
            "irriguées estimées et l'assolement d'été du RPG.")
    txt, lignes = chiffres_cropwat()
    if txt:
        encadre(d, "Résultats CropWat", txt)
    if lignes:
        tableau(d, ["Sous-bassin", "Médiane (Mm³)", "1 an sur 5 (Mm³)", "1 an sur 10 (Mm³)"], lignes, [4.6, 4, 4, 4])
    para(d, "Il s'agit d'un **besoin net au champ**, sans stress : le passage au volume brut, les restrictions et "
            "le climat futur sont traités au § 6.7. Les communes les plus irriguées (Saint-Martory, Louge, coteaux du "
            "Gers) sont aussi les plus déficitaires : le besoin moyen par hectare irrigué (≈ 280 mm) est donc bien "
            "supérieur à celui de la commune médiane. Il dépasse nettement les prélèvements observés (19,5 Mm³ bruts en "
            "2018). Pour comparaison seulement, l'étude de 2020 annonçait un besoin théorique de l'ordre de 25 Mm³.",
         italique=True)

    h(d, "6.5 La carte du territoire dans ANALYSE", 2)
    para(d, "L'écran « Carte du territoire » affiche le périmètre et les sous-bassins sur fond Plan IGN, et une carte "
            "par commune de l'indicateur choisi : part de la commune déclarée à la PAC, surfaces en maïs-soja-sorgho et "
            "leur part, part des prairies, part de la SAU irriguée (RA 2020), surface irriguée estimée, besoin net du "
            "maïs en année médiane et quinquennale sèche, volume net théorique. Les classes sont les quartiles des "
            "valeurs non nulles (la classe 0 est séparée) ; le secret statistique est en gris. Un tableau par "
            "sous-bassin reprend SAU, cultures d'été, surface irriguée et volumes.")

    sections_garonne_amont(d)

    # ------------------------------------------------------------------------------------------------------------
    h(d, "7. Ce que l'on peut faire avec l'application")
    h(d, "7.1 ANALYSE : l'espace du bureau d'études", 2)
    tableau(d, ["Écran", "Contenu"], [
        ["Projet", "Périmètre, autres usages, milieux ; niveau d'analyse (rapide, standard, approfondi) ; qualité des données (hypothèses par statut) ; parcours en six étapes."],
        ["Carte du territoire", "Périmètre, sous-bassins et indicateurs communaux (RPG, RA 2020, CropWat)."],
        ["Diagnostic", "Dépendance des exploitations à l'irrigation, situations critiques, exploitations types, filières, sous-bassins."],
        ["Typologie", "Fiches des exploitations types : assolement, résultats actuels."],
        ["Hypothèses et référence", "Choix des composantes de la référence ; référence selon la trajectoire climatique ; bibliothèque d'hypothèses modifiable (avec retour au défaut) ; courbes rendement-volume."],
        ["Leviers et scénarios", "Composer, modifier, supprimer un scénario ; vérifier une variante issue d'AG-EAU-RA ; catalogue des leviers."],
        ["Analyses", "Exploitations, filières, intérêt collectif et intérêt des irrigants, qui paie qui gagne, récupération des coûts des retenues, coût-efficacité de chaque levier, classements par collège, répartition entre types, sensibilité."],
        ["Rapport", "Synthèse ou rapport détaillé imprimable (8 parties) ; export Excel avec formules."],
    ], [4, 12.6])
    h(d, "7.2 AG-EAU-RA : l'espace de l'animateur", 2)
    tableau(d, ["Fonction", "Ce que l'animateur peut faire"], [
        ["Accueil", "Voir où en est la démarche (4 étapes PTGE), le territoire en quatre chiffres, accéder aux actions."],
        ["Préparer un atelier", "Choisir un des 8 ateliers types (diagnostic, référence, scénarios, effets, répartition, actions, financement, suivi). L'outil propose un déroulé, des questions à poser, ce qu'il faut préparer, et récupère automatiquement les résultats utiles ; choisir les scénarios à afficher ; créer la séance."],
        ["Séance", "Afficher les cartes de comparaison des scénarios (valeur ajoutée, revenu, emplois, prélèvements, exploitations sous le seuil, coût public) pour l'année choisie ; explorer d'où vient l'écart de valeur ajoutée, qui gagne et qui paie, l'effet par sous-bassin et par type, le détail d'une exploitation."],
        ["Tester une variante", "Six curseurs (pilotage, sorgho, esquive, volume de retenues, taux d'aide, ajustement du volume prélevable) ; recalcul immédiat ; enregistrement comme variante exploratoire, à vérifier ensuite dans ANALYSE."],
        ["Contester une hypothèse", "Proposer une autre valeur, voir si les conclusions changent, enregistrer la contestation."],
        ["Répartition de l'eau", "Comparer plusieurs règles pour un volume et une année donnés : efficacité, équité, perte de revenu par type, alerte quand les règles divergent fortement pour un type."],
        ["Registre", "Propositions, engagements, réalisations, enjeux du territoire, controverses ouvertes, journal."],
        ["Compte rendu", "Compte rendu de séance en 7 parties, pré-rempli, complété par le relevé de l'animateur, puis validé et imprimable."],
    ], [4, 12.6])
    para(d, "Chaque indicateur a une explication à trois niveaux (**Comprendre** pour tous, **Méthode**, **Expertise**), "
            "et un **mode expert** affiche les détails techniques.")

    # ------------------------------------------------------------------------------------------------------------
    h(d, "8. Vérification et reproductibilité")
    puces(d, ["**Tests automatiques** : 15 tests du moteur (forme des courbes et optimum, cohérence des comptes, "
              "conservation du volume par les règles de répartition, plancher, équité, référence nulle, neutralité des "
              "transferts dans la VAN, formule de la VAN, scénarios non dominés…) et 5 tests qui reproduisent les exemples chiffrés de l'annexe 6 du guide.",
              "**Export Excel** : feuilles Lisez-moi, Hypothèses, Indicateurs, Types, VAN (avec formules vivantes), "
              "Acteurs, Leviers, Répartition, Registre ; un économiste peut refaire les calculs sans lire le code.",
              "**Journal** : chaque modification de l'état du projet est datée et attribuée.",
              "**Données du territoire** : scripts reproductibles, sources datées dans les fichiers de sortie ; les "
              "fichiers volumineux (parcelles RPG) ne sont pas versionnés mais se régénèrent."])

    # ------------------------------------------------------------------------------------------------------------
    h(d, "9. Limites actuelles et points à valider avec l'INRAE")
    tableau(d, ["Sujet", "Limite ou question"], [
        ["Données de démonstration", "Le moteur tourne sur un territoire fictif. Aucune valeur de « Val de Lise » n'est une référence."],
        ["Courbes rendement-volume", "Garonne Amont : abaque CropWat provisoire (quatre stratégies, 12 PRA, 3 sols, 3 années, 3 calendriers, 3 climats). Les stratégies et Ymax sont à remplacer par OPTIRRIG ; maïs fourrage et semence reprennent la réponse du maïs grain."],
        ["Années types", "Tirées de la série 2003-2022 par PRA ; pondérées 0,8 / 0,1 / 0,1 (la sèche 1 sur 5 est la moyenne des années au-delà du 80e centile, qui inclut la 1 sur 10) : à discuter."],
        ["Typologie Garonne Amont", "Six types construits automatiquement (fiche de validation dans docs/garonne_amont/). Règles d'affectation, matériel, accès, charges opérationnelles par culture et volume attribué à valider."],
        ["Volume prélevable", "BNPE 2018 (une seule année) et réduction en pourcentage de l'AUP ; à remplacer par les volumes autorisés de l'OUGC par périmètre élémentaire."],
        ["Ressource future", "La baisse des débits (Explore2) n'est pas représentée : disponibilité = 1."],
        ["Module ACB générique", "`acb.py` (VAN par acteur, FNTA, taux de subvention d'équilibre, quatre cas) est testé mais pas encore branché sur les écrans et le rapport."],
        ["Besoins CropWat", "Besoin net, sans efficience ni restriction ; climat passé seulement (ERA5 en attendant SAFRAN-SIM2) ; dates de semis et réserve utile des sols à valider ; calcul par maille, pas par parcelle. Les abaques OPTIRRIG doivent remplacer la réponse FAO du rendement."],
        ["Surfaces irriguées", "RA 2020 appliqué au RPG 2024 ; 21 % des surfaces imputées (secret statistique). À confronter aux données SRISE / DRAAF et aux volumes de l'OUGC."],
        ["Hydrologie", "Pas de modèle de débit ; la disponibilité est un facteur. Import de résultats MAELIA ou HMUC à prévoir."],
        ["Effets induits", "Multiplicateur tertiaire unique (0,24), à adapter au territoire."],
        ["Non marchand", "Les bénéfices pour les milieux ne sont pas monétarisés (présentés en volumes)."],
        ["Typologie", "Construction automatique à partir du RICA, du RPG et du RA, puis validation : méthode à arrêter ensemble."],
    ], [4, 12.6])

    h(d, "10. Feuille de route")
    para(d, "Fait : abaque provisoire, volume brut, restrictions et climat DRIAS, typologie proposée, volumes "
            "prélevables, branchement du territoire réel, compte de l'irrigation (méthode v3), comparaison avec l'étude 2020.")
    numeros(d, ["Faire valider la typologie en atelier (fiche de validation) et obtenir les volumes de l'OUGC par point de prélèvement ;",
                "remplacer l'abaque CropWat par les abaques OPTIRRIG de l'INRAE (même format de fichier) ;",
                "recalculer le climat avec SAFRAN-SIM2 ; ajouter la baisse de la ressource (Explore2) ;",
                "remplacer les leviers génériques par les fiches-actions du PTGE Garonne Amont et les chiffrer ;",
                "brancher `acb.py` sur les écrans et le rapport (VAN par acteur, FNTA, taux de subvention d'équilibre) ;",
                "finaliser le rapport (Word, PDF, présentation), l'échange de données avec Grist, puis le déploiement."])

    h(d, "Annexe – Sources de données")
    para(d, "Chaque donnée est rangée dans `donnees/` (dossier de l'application) par le script indiqué ; les "
            "sources téléchargées gardent leur référence dans le fichier de sortie (bloc « meta » ou colonne « source »).",
            taille=9)
    tableau(d, ["Donnée", "Source", "Fichier de l'appli (script)", "Où la voir"], [
        ["Sous-bassins, périmètre", "Sandre, BD Carthage 2017 et PGC (WFS)", "perimetres/garonne_amont*.{json,csv,geojson} (construire_perimetre.py)", "ANALYSE › Carte"],
        ["Communes", "Sandre, Commune 2025 (WFS)", "perimetres/garonne_amont_communes.csv", "ANALYSE › Carte"],
        ["Assolement 2024", "IGN Géoplateforme / ASP, RPG 2024 (WFS)", "rpg/garonne_amont_2024_*.json (recuperer_rpg.py)", "Carte ; typologie"],
        ["Part de la SAU irriguée 2020", "Agreste RA 2020, jeu TACCT (data.gouv.fr)", "ra2020/garonne_amont_irrigation.json (integrer_ra2020.py)", "Carte ; typologie"],
        ["OTEX communale 2020", "Agreste RA 2020, jeu TACCT « OTEX 12 postes » (data.gouv.fr)", "referentiels/otex_communes_2020.csv", "Fiche de validation"],
        ["Types régionaux d'irrigants", "DRAAF Occitanie, L'Essentiel n° 1, janvier 2024 (RA 2020)", "referentiels/typologie_irrigantes_occitanie_2020.json", "Fiche de validation"],
        ["Résultats économiques", "DRAAF Occitanie SRISET, RICA 2021, 2023, 2024", "referentiels/rica_occitanie.json", "ANALYSE › Typologie"],
        ["Prélèvements 2018", "BNPE, synthèse communale OFB (WFS data.gouv.fr)", "prelevements/garonne_amont_bnpe_2018.{csv,json} (recuperer_bnpe.py)", "Projet ; typologie"],
        ["Volume prélevable", "Arrêté AUP OUGC Garonne amont (janv. 2024) ; OUGC Canal de Saint-Martory ; fiches OUGC 2020 (DOE)", "territoire_garonne_amont.json (bloc territoire ; construire_territoire.py)", "ANALYSE › Projet ; Hypothèses"],
        ["PRA", "Grille SAFRAN-PRA, DRAAF PACA SRISE (data.gouv.fr)", "referentiels/safran_grid_pra.csv ; cropwat/garonne_amont_communes_pra.csv (pra_preparer.py)", "Abaque"],
        ["Climat journalier", "ERA5 (Copernicus) via Open-Meteo ; SAFRAN-SIM2 à venir", "climat/garonne_amont_openmeteo.csv (climat.py)", "–"],
        ["Climat futur", "DRIAS ALADIN63_CNRM-CM5 RCP4.5 (cache de app_cout_irrigation_v3)", "climat/garonne_amont_drias_deltas.csv (pra_preparer.py)", "Hypothèses › trajectoires"],
        ["Sols", "BDGSF (INRAE) via la grille SAFRAN", "cropwat/garonne_amont_mailles.csv (cropwat_preparer.py)", "Carte"],
        ["Besoins et abaque", "Package R CropWat 0.3.0 (INRAE, FAO-56/33), provisoire ; OPTIRRIG à venir", "cropwat/*, abaques/garonne_amont/cropwat_garonne_amont.csv (cropwat_abaque.R, abaque_construire.py)", "Hypothèses › courbes ; détail d'un type"],
        ["Prix, rendements, coûts d'irrigation", "Référentiel app_cout_irrigation_v3 (FranceAgriMer, Agreste, Chambres d'agriculture 2025, Arvalis, Serra-Wittling 2017, AEAG 2025, CGEDD 2020…)", "referentiels/irrigation_v3.json (extraire_referentiel_v3.py)", "Hypothèses ; compte de l'irrigation"],
        ["Typologie et territoire", "Assemblage des données ci-dessus", "typologie/garonne_amont_typologie.json ; territoire_garonne_amont.json", "Toute l'appli"],
        ["Résultats de référence", "Moteur ANALYSE", "resultats/garonne_amont_reference.json (resultats_territoire.py)", "AG-EAU-RA ; ANALYSE › Analyses"],
        ["Étude 2020 (comparaison seulement)", "Eaucéa, Cadrage socio-économique du PTGA, nov. 2020", "docs/garonne_amont/comparaison_etude_2020.md (fiches_garonne_amont.py)", "–"],
        ["Fond de carte", "IGN, Plan IGN (WMTS)", "–", "Carte"],
        ["Méthode économique", "Guide INRAE (Loubier et al.)", "moteur/", "ACB, VAN, FNTA, annexe 6"],
    ], [3.2, 4.6, 5.4, 3.4], taille=8)

    sortie = os.path.join(ICI, "TERRITEAU_note_methodologique.docx")
    try:
        d.save(sortie)
    except PermissionError:  # fichier ouvert dans Word
        sortie = sortie.replace(".docx", "_" + __import__("datetime").date.today().isoformat() + ".docx")
        d.save(sortie)
    print(sortie)


if __name__ == "__main__":
    main()
