# -*- coding: utf-8 -*-
"""Génère le rapport de relecture TERRITEAU (Word puis PDF) : description détaillée de l'application, écran par
écran, avec les données utilisées et les calculs, à destination des pairs.

    python docs/livrables/generer_rapport_relecture.py
    powershell -File docs/livrables/convertir_pdf.ps1 <docx produit>

Les captures d'écran sont lues dans docs/captures/territeau/ ; les chiffres sont recalculés par le moteur à chaque
génération (territoire Garonne Amont, registre initial : aucune valeur locale saisie).
"""
import datetime as dt
import os
import sys

ICI = os.path.dirname(os.path.abspath(__file__))
RACINE = os.path.dirname(os.path.dirname(ICI))
sys.path.insert(0, ICI)
sys.path.insert(0, RACINE)
from _outils_docx import (encadre, formule, h, image, nouveau, page_titre, para, puces, numeros, saut,  # noqa: E402
                          sommaire, tableau)
from moteur import etat as E, scenario as S, service  # noqa: E402
from moteur.amc import CRITERES  # noqa: E402

CAPT = os.path.join(RACINE, "docs", "captures", "territeau")
TMP = os.path.join(ICI, "figures", "captures_rognees")
DATE = "décembre 2026"

D = S.charger_donnees("garonne_amont")
ETAT = E.initial(D)
CALC = service.calculer(D, ETAT)
HYP = {x["cle"]: x for x in D["hypotheses"]}


def n(v, d=0, signe=False):
    if v is None:
        return "–"
    s = f"{v:+,.{d}f}" if signe else f"{v:,.{d}f}"
    return s.replace(",", " ").replace(".", ",").replace("-", "−")


def capture(d, nom, legende, largeur=14.5):
    """Capture d'écran sans l'en-tête commun (logo, menus, bandeau), pour gagner de la place."""
    src = os.path.join(CAPT, nom + ".png")
    if not os.path.exists(src):
        para(d, f"[Capture manquante : {nom}]", italique=True)
        return
    chemin = src
    try:
        from PIL import Image
        os.makedirs(TMP, exist_ok=True)
        im = Image.open(src)
        haut = 240 if im.height > 600 else 0
        chemin = os.path.join(TMP, nom + ".png")
        im.crop((0, haut, im.width, im.height)).save(chemin)
    except Exception:  # sans Pillow : capture entière
        pass
    image(d, chemin, largeur, legende)


def fiche_ecran(d, titre, adresse, capt, legende, but, contenu, actions, donnees, calculs, code):
    h(d, titre, 2)
    para(d, f"Adresse : `{adresse}`", taille=9.5)
    if capt:
        capture(d, capt, legende)
    para(d, "**À quoi sert l'écran.** " + but)
    para(d, "**Ce qu'on y voit.**")
    puces(d, contenu)
    if actions:
        para(d, "**Ce qu'on peut y faire.**")
        puces(d, actions)
    para(d, "**Données utilisées.** " + donnees)
    para(d, "**Calculs.** " + calculs)
    para(d, f"Code : {code}", taille=9, italique=True)


# =============================================================================================
def main():
    d = nouveau("TERRITEAU – description de l'application pour relecture")
    page_titre(d, "SGPE · document de travail pour relecture par les pairs",
               "TERRITEAU", "Description détaillée de l'application : écrans, fonctions, données et calculs",
               [f"Version du {DATE} · territoire test : PTGE Garonne Amont",
                "Modules : ANALYSE (analyse socio-économique) et AG-EAU-RA (concertation)",
                "Méthode : guide INRAE d'analyse économique et financière des PTGE (Loubier, Garin, Hassenforder, Lejars)",
                "Code source : github.com/dalleryaurore-design/app_ptge",
                "Prototype : les données de Garonne Amont sont assemblées à partir de sources publiques ; la typologie, "
                "plusieurs paramètres et les courbes de réponse à l'eau sont provisoires et à valider."])
    sommaire(d)

    # -----------------------------------------------------------------------------------------
    h(d, "Comment lire ce rapport")
    para(d, "Ce rapport décrit l'application telle qu'elle fonctionne aujourd'hui, pour que des pairs puissent en "
            "vérifier la logique, les données et les calculs sans avoir à lire le code. Il complète la note "
            "méthodologique (choix de méthode, sources détaillées, comparaison avec l'étude de 2020).")
    puces(d, [
        "**Partie 1** présente l'application, ses deux modules et son fonctionnement technique.",
        "**Partie 2** décrit la chaîne de calcul de bout en bout ; **partie 3** les données du territoire test ; "
        "**partie 4** chaque calcul, avec ses formules.",
        "**Parties 5 et 6** passent en revue chaque écran : capture, usage, contenu, actions possibles, données et "
        "calculs mobilisés, et l'endroit du code où les trouver.",
        "**Partie 7** décrit l'enregistrement et les droits ; **partie 8** donne les résultats actuels sur Garonne "
        "Amont ; **partie 9** liste les points d'attention identifiés et les questions posées aux relecteurs.",
    ])
    encadre(d, "Ce que nous attendons de la relecture", [
        "La chaîne de calcul est-elle cohérente avec le guide INRAE (référence sans projet, ACB, analyse financière, "
        "analyse multicritère et distributive) ?",
        "Les formules sont-elles justes, et les hypothèses par défaut défendables ?",
        "Les résultats actuels sur Garonne Amont sont-ils plausibles ? Sinon, quelle donnée ou quel calcul en est la cause ?",
        "Les écrans permettent-ils à des non-spécialistes de comprendre et de discuter les résultats ?",
    ])
    para(d, "Les chiffres cités dans ce rapport sont recalculés par le moteur à chaque génération du document, avec "
            "les hypothèses par défaut (aucune valeur locale saisie, référence : climat « fin de siècle », prix et "
            "intrants tendanciels, adaptation modérée, horizon 2050, réduction uniforme). Les captures d'écran ont été "
            "prises sur la même configuration, avec une séance d'exemple.", italique=True, taille=10)
    saut(d)

    # -----------------------------------------------------------------------------------------
    h(d, "1. Présentation de l'application")
    h(d, "1.1 Objet", 2)
    para(d, "TERRITEAU aide à conduire l'analyse socio-économique d'un projet de territoire pour la gestion de l'eau "
            "(PTGE) à composante agricole, selon le guide de l'INRAE (Loubier et al.). Elle répond à trois questions :")
    numeros(d, [
        "**Que se passe-t-il sans PTGE ?** Un scénario de référence intègre le changement climatique, la baisse "
        "réglementaire du volume prélevable, l'évolution des prix et l'adaptation spontanée des exploitations.",
        "**Que changent les scénarios d'actions ?** Chaque scénario combine des leviers (sobriété, efficience, "
        "changement d'assolement, stockage, réutilisation…) ; l'application en calcule les effets par rapport à la "
        "référence, pour les exploitations, les filières, les finances publiques et les milieux.",
        "**Qui gagne, qui paie, et comment partager l'eau ?** Bilan par acteur, analyse multicritère par collège, "
        "comparaison de règles de répartition d'un volume limité.",
    ])
    h(d, "1.2 Deux modules, un même moteur et un même registre", 2)
    tableau(d, ["Module", "Pour qui", "Rôle", "Écrans"], [
        ["**ANALYSE**", "Animateur du PTGE, bureau d'études, services de l'État",
         "Construire et documenter l'analyse : territoire, typologie, hypothèses, scénarios, analyses détaillées, rapport.",
         "Projet · Carte · Diagnostic · Typologie · Hypothèses et référence · Leviers et scénarios · Analyses (5 onglets) · Rapport et exports"],
        ["**AG-EAU-RA**", "Participants des ateliers de concertation (comité de territoire, collèges)",
         "Présenter les résultats simplement, tester des variantes en séance, tracer les contestations, propositions et engagements.",
         "Tableau de bord · Préparer un atelier · Séance (4 onglets) · Répartition de l'eau · Registre · Compte rendu"],
    ], [2.6, 3.6, 5.0, 5.4], taille=9)
    para(d, "Les deux modules lisent les mêmes données et appellent le même moteur de calcul. Une valeur modifiée dans "
            "ANALYSE (par exemple un prix) change immédiatement les résultats présentés dans AG-EAU-RA ; une variante "
            "construite en séance dans AG-EAU-RA apparaît dans ANALYSE comme scénario « exploratoire », à vérifier par "
            "le bureau d'études.")
    h(d, "1.3 Fonctionnement technique", 2)
    tableau(d, ["Élément", "Choix", "Fichiers"], [
        ["Application web", "Python 3, Flask ; pages HTML avec le système de design de l'État (DSFR) ; graphiques Chart.js ; carte Leaflet",
         "`app.py`, `templates/`, `static/`"],
        ["Moteur de calcul", "Python pur, sans solveur ni dépendance : chaque calcul est lisible et reproductible",
         "`moteur/` (voir tableau 2)"],
        ["Données du territoire", "Un fichier JSON par territoire, construit par des scripts à partir des sources publiques",
         "`donnees/territoire_garonne_amont.json` ; scripts dans `outils/`"],
        ["Courbes rendement-volume", "Abaque par culture × petite région agricole × sol × année type × stratégie d'irrigation",
         "`donnees/abaques/garonne_amont/` ; `moteur/courbes.py`"],
        ["Registre du projet", "Ce qui est saisi par les utilisateurs (valeurs locales, scénarios, séances, contestations, propositions, journal)",
         "Grist en ligne ; `etat/projet_<territoire>.json` en local (`moteur/etat.py`)"],
        ["Mise en ligne", "Render (offre gratuite), un processus ; consultation libre, modification protégée par mot de passe",
         "`render.yaml`, `requirements.txt`"],
        ["Tests", "15 tests du moteur (conservation des volumes, monotonie, cohérence des VAN…)", "`tests/test_moteur.py`"],
    ], [3.2, 8.0, 5.4], taille=9)
    h(d, "1.4 Statut des données et niveau de confiance", 2)
    para(d, "Chaque hypothèse porte un statut, affiché partout où elle est utilisée, et un niveau de confiance (élevée, "
            "moyenne, faible). Le statut suit le rang suivant, du plus solide au plus fragile :")
    tableau(d, ["Rang", "Statut", "Sens"], [
        ["1", "Donnée observée", "Mesure ou statistique propre au territoire"],
        ["2", "Donnée locale renseignée", "Valeur saisie par le projet (remplace la valeur par défaut)"],
        ["3", "Référence régionale", "Valeur régionale (Occitanie, Adour-Garonne)"],
        ["4", "Référence nationale", "Valeur nationale (France Stratégie, FranceAgriMer…)"],
        ["5", "Estimation ou approximation", "Hypothèse de travail à confirmer"],
        ["6", "Donnée manquante", "Valeur par défaut faute de mieux"],
    ], [1.5, 4.5, 10.6], taille=9)
    para(d, "Dans le registre de la concertation, chaque hypothèse a en outre un état : à examiner, contestée ou "
            "validée (avec l'instance et la date de validation).")
    saut(d)

    # -----------------------------------------------------------------------------------------
    h(d, "2. La chaîne de calcul en un coup d'œil")
    para(d, "Pour chaque scénario (référence S0 comprise), le moteur enchaîne les étapes suivantes. Toutes sont "
            "détaillées dans la partie 4.")
    numeros(d, [
        "**Contexte** : lecture des données du territoire et des hypothèses ; les valeurs saisies par le projet "
        "remplacent les valeurs par défaut (`scenario.contexte`).",
        "**Préparation de chaque exploitation type** : assolement après adaptation spontanée et leviers, courbes "
        "rendement-volume transformées par le climat, l'année type et les leviers, coût variable de l'eau, coûts des "
        "leviers (`scenario.preparer_type`).",
        "**Offre en eau** : volume prélevable de l'année, après baisse réglementaire, disponibilité et ressources "
        "nouvelles (retenues, réutilisation) (`scenario.offre_eau`).",
        "**Répartition** du volume entre exploitations types selon la règle choisie (`repartition.repartir`).",
        "**Simulation de chaque exploitation** : l'eau attribuée est apportée par tranches de 10 mm aux cultures où "
        "elle rapporte le plus ; compte de résultat (marge brute, EBE, revenu, valeur ajoutée) (`exploitation.simuler`).",
        "**Agrégation** : territoire, sous-bassins, filières, effets induits, bilan hydrologique (`scenario.agreger`).",
        "**Années types** : les étapes 3 à 6 sont refaites pour l'année médiane, l'année sèche 1 sur 5 et l'année "
        "sèche 1 sur 10, puis moyennées avec leurs poids (`scenario.simuler`).",
        "**Évaluation** par rapport à la référence : VAN économique (collectivité), VAN financière (irrigants), coût "
        "public, coût par m³ gagné, équité (`scenario.evaluer`).",
        "**Analyse multicritère** : neuf critères, normalisation, classement par collège, scénarios non dominés "
        "(`amc`) ; **bilan par acteur** (`service.acteurs`).",
    ])
    para(d, "La situation actuelle est le même calcul à l'horizon 2025, sans levier. Les résultats sont mis en cache : "
            "ils ne sont recalculés que si les hypothèses, la référence ou les scénarios changent (`service.calculer`).")
    tableau(d, ["Fichier du moteur", "Contenu"], [
        ["`moteur/scenario.py`", "Contexte, préparation des types, offre en eau, simulation par année type, agrégation, coûts des actions, évaluation, sensibilité"],
        ["`moteur/exploitation.py`", "Modèle d'exploitation type : tranches d'irrigation, compte de résultat"],
        ["`moteur/courbes.py`", "Courbes rendement-volume : lecture des abaques, enveloppe concave, courbe à trois points, transformations"],
        ["`moteur/repartition.py`", "Règles de répartition, plancher, réallocation, indicateurs d'équité"],
        ["`moteur/financier.py`", "Compte de l'irrigation d'une exploitation (méthode app_cout_irrigation_v3)"],
        ["`moteur/acb.py`", "Fonctions d'analyse coûts-bénéfices génériques (VAN, annuité, FNTA, taux de subvention d'équilibre)"],
        ["`moteur/amc.py`", "Critères, normalisation, classements par collège, scénarios non dominés, robustesse"],
        ["`moteur/service.py`", "Calcul complet et mise en cache ; indicateurs des cartes, décomposition, bilan par acteur, zooms, répartition, variantes"],
        ["`moteur/export_excel.py`", "Classeur Excel (hypothèses, indicateurs, types, VAN, acteurs, leviers, répartition, registre)"],
        ["`moteur/etat.py`", "Registre du projet (Grist ou fichier), journal"],
        ["`moteur/textes.py`", "Libellés, explications à trois niveaux, types d'ateliers, étapes du PTGE"],
    ], [4.2, 12.4], taille=9)
    saut(d)

    # -----------------------------------------------------------------------------------------
    T = D["territoire"]
    h(d, "3. Les données du territoire test (Garonne Amont)")
    para(d, "Toutes les données sont dans `donnees/territoire_garonne_amont.json`, construit par "
            "`outils/construire_territoire.py` à partir des fichiers intermédiaires (typologie, abaque, référentiels). "
            "La note méthodologique détaille chaque source ; on en donne ici ce qui est nécessaire pour relire les calculs.")
    h(d, "3.1 Territoire et eau", 2)
    tableau(d, ["Donnée", "Valeur", "Source"], [
        ["Périmètre", "Garonne en amont de Muret, élargie au périmètre de l'OUGC Canal de Saint-Martory ; 5 666 km² (strict) à 6 244 km² (élargi), 523 communes",
         "Sandre (zones hydrographiques, communes)"],
        ["Sous-bassins de restitution", " ; ".join(s["nom"] for s in T["sous_bassins"]), "Regroupement des zones hydrographiques"],
        ["Volume prélevable actuel (agriculture)", f"{n(T['volume_prelevable_actuel_mm3'], 2)} Mm³", "Prélèvements d'irrigation 2018 dans le périmètre (BNPE, OFB)"],
        ["Baisse réglementaire à l'horizon", f"{n(T['reduction_reglementaire_pct'], 1)} %", T["reduction_note"]],
        ["Eau potable / industrie", f"{n(T['aep_total_mm3'], 1)} / {n(T['industrie_mm3'], 1)} Mm³", "BNPE 2018 (eau potable : prises de l'agglomération toulousaine à vérifier)"],
        ["Jours sous le DOE", f"{T['milieux']['jours_sous_doe_actuel']} jours/an", T["milieux"]["jours_sous_doe_note"]],
        ["Coûts de l'eau", f"énergie {n(HYP['prix_energie_m3']['valeur'], 2)} €/m³ ; redevance {n(HYP['redevance_m3']['valeur']*100, 2)} c€/m³ ; ASA {n(D['eau']['asa_part_fixe_ha'])} €/ha + {n(D['eau']['asa_part_volumetrique_m3'], 2)} €/m³",
         "Référentiel app_cout_irrigation_v3 ; Agence de l'eau Adour-Garonne"],
    ], [4.0, 6.6, 6.0], taille=8.5)

    h(d, "3.2 Typologie des exploitations", 2)
    para(d, "Six exploitations types représentent les exploitations du périmètre. Chaque type est simulé comme une "
            "exploitation moyenne, puis multiplié par son nombre d'exploitations. La typologie est construite par "
            "`outils/construire_typologie.py` (RA 2020, RICA Occitanie, RPG 2024, typologie régionale des irrigants de "
            "la DRAAF) ; elle doit être validée en atelier.")
    lignes = []
    for t in D["types"]:
        irr = sum(t["irrigue"].values())
        sau = irr + sum(t["pluvial"].values())
        lignes.append([f"{t['id']} {t['court']}", n(t["nombre"]), n(sau), n(irr), t["sol"], t["acces"],
                       n(t["efficience"], 2) if irr else "–", n(t["v_attribue"]) if irr else "–",
                       n(t["uta"], 1), n(t["charges_structure"]), n(t["aides"]), n(t["annuites"])])
    tableau(d, ["Type", "Nb", "SAU (ha)", "Irrigué (ha)", "Sol", "Accès", "Effic.", "Volume (m³)", "UTA",
                "Ch. struct. (€)", "Aides (€)", "Annuités (€)"], lignes,
            [3.0, 1.0, 1.2, 1.3, 1.4, 1.6, 1.1, 1.6, 0.9, 1.5, 1.3, 1.4], taille=7.5)
    para(d, "Assolements, atelier d'élevage, matériel, sous-bassins et récit de chaque type : écran ANALYSE › "
            "Typologie (5.4).", taille=9.5, italique=True)

    h(d, "3.3 Cultures et courbes de réponse à l'eau", 2)
    lc = []
    for cid, c in D["cultures"].items():
        cb = c["courbes"]
        lc.append([c["libelle"], n(c["prix"]), n(c["charges_ope"]), c["filiere"] or "–",
                   " / ".join(f"{n(cb[s][0], 1)}–{n(cb[s][1], 1)} t, {n(cb[s][2])} mm" for s in ("superficiel", "moyen", "profond"))])
    tableau(d, ["Culture", "Prix (€/t)", "Charges op. (€/ha)", "Filière", "Y0–Ymax, V95 (sol superficiel / moyen / profond)"],
            lc, [3.0, 1.6, 2.0, 1.8, 8.2], taille=8)
    para(d, "Prix : moyenne olympique FranceAgriMer sur 5 campagnes (référentiel v3) ; charges opérationnelles : RICA "
            "Occitanie × indice de charges, à valider. Les courbes à trois points ne servent qu'en secours : le moteur "
            "utilise d'abord l'**abaque CropWat** (`donnees/abaques/garonne_amont/cropwat_garonne_amont.csv`), qui "
            "donne pour chaque culture × PRA × sol × année type × calendrier de restriction × climat un couple "
            "(volume, rendement) par stratégie : pluviale, résilience, optimisée, confort. Cet abaque est provisoire : il "
            "sera remplacé par les abaques OPTIRRIG de l'INRAE, au même format.")

    h(d, "3.4 Années types et trajectoires climatiques", 2)
    tableau(d, ["Année type", "Poids", "Calendrier de restriction", "Fiabilité des retenues", "Disponibilité"], [
        [a.get("libelle", a["id"]), n(a["poids"], 1), {"C0": "aucune", "C2": "interdiction 5–18 août", "C3": "arrêt au 1er août"}.get(a.get("calendrier"), "–"),
         n(a["fiabilite_retenue"], 2), n(a["disponibilite"], 2)] for a in D["annees_types"]
    ], [4.0, 1.5, 4.6, 3.2, 3.0], taille=9)
    tableau(d, ["Trajectoire", "Libellé", "Besoin en eau", "Rendement en sec (Y0)", "Ymax", "Disponibilité"], [
        [c["id"], c["libelle"], "× " + n(c["facteur_besoin"], 3), "× " + n(c["facteur_y0"], 3), "× " + n(c["facteur_ymax"], 2), "× " + n(c["disponibilite"], 2)]
        for c in D["trajectoires_climat"]
    ], [1.8, 6.4, 2.1, 2.6, 1.5, 2.2], taille=8.5)
    para(d, "Les facteurs climatiques sont les rapports « climat futur / climat de référence » tirés de l'abaque CropWat "
            "(DRIAS RCP4.5) ; la trajectoire « stress » extrapole ×1,5 les écarts de fin de siècle. Ils s'appliquent "
            f"progressivement selon l'horizon (fraction : {', '.join(f'{k} → {n(v, 2)}' for k, v in D['horizons'].items())}). "
            "La disponibilité naturelle est fixée à 1 tant que les débits Explore2 ne sont pas intégrés.")

    h(d, "3.5 Contexte de la référence", 2)
    tableau(d, ["Dimension", "Options (valeur par défaut en gras)"], [
        ["Prix agricoles", " ; ".join(("**" if m["id"] == "tendanciel" else "") + f"{m['libelle']} (×{n(m['facteur_prix'], 2)})" + ("**" if m["id"] == "tendanciel" else "") for m in D["marches"])],
        ["Énergie et intrants", " ; ".join(("**" if m["id"] == "tendanciel" else "") + f"{m['libelle']} (charges ×{n(m['facteur_charges'], 2)}, énergie ×{n(m['facteur_energie'], 2)})" + ("**" if m["id"] == "tendanciel" else "") for m in D["intrants"])],
        ["Adaptation spontanée", " ; ".join(("**" if m["id"] == "moderee" else "") + m["libelle"] + ("**" if m["id"] == "moderee" else "") for m in D["adaptations"]) +
         " – part du maïs grain irrigué remplacée par du sorgho irrigué ou du tournesol en sec, selon le sol (modérée : 30 % en sol superficiel, 10 % en sol moyen)"],
        ["Évolution des structures", " ; ".join(("**" if m["id"] == "tendance" else "") + f"{m['libelle']} (−{n(m['baisse_exploitations']*100)} %)" + ("**" if m["id"] == "tendance" else "") for m in D["structures"]) +
         " – agit sur les emplois agricoles (la moitié des emplois des exploitations disparues est conservée par agrandissement)"],
        ["Horizon", "2025 (situation actuelle) · 2030 · 2040 · **2050** · 2070"],
        ["Règle de répartition par défaut", "**Réduction uniforme** (au prorata du volume autorisé historique)"],
    ], [3.6, 13.0], taille=8.5)

    h(d, "3.6 Bibliothèque d'hypothèses", 2)
    para(d, "Ces valeurs sont modifiables dans ANALYSE › Hypothèses (5.5) ; une valeur saisie devient « donnée locale » "
            "et est tracée dans le journal.")
    tableau(d, ["Hypothèse", "Valeur", "Statut", "Confiance", "Source"], [
        [x["libelle"], f"{x['valeur']} {x.get('unite') or ''}".strip(), x["statut"], x.get("confiance", ""), (x.get("source") or "")[:150]]
        for x in D["hypotheses"]
    ], [4.2, 1.9, 1.8, 1.6, 7.1], taille=7.5)

    h(d, "3.7 Leviers d'action", 2)
    para(d, "Dix leviers, regroupés par familles du guide. Les paramètres par défaut sont ceux de la bibliothèque ; "
            "chaque scénario peut les modifier (taux d'adoption, taux d'aide, durée de déploiement, volume…).")
    ll = []
    for l in D["leviers"]:
        par = ", ".join(f"{k} {v}" for k, v in l["parametres"].items())
        eff = ", ".join(f"{k} {v}" for k, v in (l.get("effet") or {}).items()) or "–"
        co = ", ".join(f"{k} {v}" for k, v in (l.get("couts") or {}).items()) or "–"
        ll.append([l["libelle"], par, eff, co])
    tableau(d, ["Levier", "Paramètres par défaut", "Effet", "Coûts"], ll, [4.6, 4.4, 3.8, 3.8], taille=7.5)
    para(d, "Les effets et coûts des leviers sont des valeurs génériques reprises du démonstrateur (note "
            "méthodologique SGPE, annexes) : ils sont à confronter aux références locales.", italique=True, taille=9.5)

    h(d, "3.8 Scénarios", 2)
    noms_lev = {l["id"]: l["libelle"] for l in D["leviers"]}
    tableau(d, ["Scénario", "Description", "Leviers (adoption, aide)"], [
        [f"{s['id']} – {s['nom']}", s.get("description", ""),
         ("; ".join(f"{noms_lev[k].split(' (')[0]}" + (f" ({n(p['adoption']*100)} %" + (f", aide {n(p['aide']*100)} %" if p.get('aide') else "") + ")" if "adoption" in p else
                                                       f" ({n(p['volume_mm3'], 1)} Mm³)" if "volume_mm3" in p else "")
                   for k, p in s["leviers"].items()) or "aucun")
         + (f" ; {n(abs(s['ajustement_vp_pct']))} % du volume prélevable rendu au milieu" if s.get("ajustement_vp_pct") else "")]
        for s in D["scenarios"]
    ], [3.4, 6.2, 7.0], taille=8.5)

    h(d, "3.9 Filières, collèges, règles et enjeux", 2)
    f = D["filieres"]["coop_gc"]
    para(d, f"**Filière.** Une filière est modélisée : {f['libelle']} – {n(f['va_par_unite'])} € de valeur ajoutée et "
            f"{n(f['emplois_par_1000'], 2)} emploi par 1 000 t collectées ; seuil de viabilité à {n(f['seuil_part']*100)} % "
            "du volume actuel (valeur générique, à valider). Le maïs fourrage et les prairies sont autoconsommés par "
            "l'élevage et n'alimentent pas de filière.")
    para(d, "**Collèges.** Poids donnés à chaque critère de l'analyse multicritère (valeurs génériques, à faire fixer "
            "par chaque collège) :")
    crit = [c[0] for c in CRITERES]
    tableau(d, ["Collège", "Revenu", "Emplois", "VA", "Prélève-ments étiage", "Consom-mation", "Coût public", "Sous le seuil", "Équité", "Rési-lience"],
            [[c["libelle"]] + [n(c["poids"].get(k, 0), 1) for k in crit] for c in D["colleges"]],
            [3.2] + [1.49] * 9, taille=7)
    para(d, "**Règles de répartition** comparées : " + " ; ".join(r["libelle"] for r in D["regles_repartition"]) +
            " (la dernière est prévue en version 2).")
    para(d, "**Enjeux proposés** : " + " ; ".join(x["libelle"] for x in D["enjeux"]) + ".")
    saut(d)

    # -----------------------------------------------------------------------------------------
    h(d, "4. Les calculs en détail")
    h(d, "4.1 Courbes rendement-volume", 2)
    para(d, "La courbe donne le rendement Y (t/ha) en fonction du volume V apporté à la parcelle (mm). Trois sources, par "
            "ordre de priorité (`courbes.courbe`) :")
    numeros(d, [
        "**Abaque par stratégie** : les couples (V, Y) des quatre stratégies pour la culture, la PRA du type, le sol, "
        "l'année type et son calendrier de restriction. Les points sont classés par volume et réduits à leur "
        "**enveloppe concave croissante** (une stratégie qui consomme plus sans rapporter plus est écartée ; le m³ "
        "suivant ne rapporte jamais plus que le précédent). Entre deux points, interpolation linéaire. Si le "
        "calendrier n'existe pas, on prend C0 ; si la PRA manque, une autre PRA (signalé dans la source de la "
        "courbe) ; sous restriction, le point pluvial est emprunté au calendrier C0.",
        "**Ancien format** (plafond de volume) du démonstrateur.",
        "**Courbe à trois points** (Y0 rendement en sec, Ymax rendement maximal, V95) :",
    ])
    formule(d, "Y(V) = Y0 + (Ymax − Y0) · (1 − e^(−k·V)),   k = ln 20 / V95")
    para(d, "V95 est le plus petit volume qui atteint 95 % du gain maximal. Les **transformations** multiplient les "
            "volumes par un facteur fV et appliquent fY0 au bas de la courbe et fYmax au haut, avec interpolation entre "
            "les deux :")
    formule(d, "Y'(V·fV) = Y0·fY0 + t · (Ymax·fYmax − Y0·fY0),   t = (Y(V) − Y0) / (Ymax − Y0)")
    para(d, "Pour chaque culture irriguée d'un type (`scenario.preparer_type`, fonction `facteurs`), avec fh la fraction "
            "d'horizon, s la sensibilité de la culture à la sécheresse et f(x) = 1 + (x − 1)·fh :")
    puces(d, [
        "fY0 = [1 − (1 − f(climat_Y0))·s] × [1 − (1 − année_Y0)·s] × (1 + esquive·adoption) × (1 + sols·adoption)",
        "fV = f(climat_besoin) × année_besoin × (1 − 15 %·adoption pilotage) × (1 − esquive·adoption) × (1 − sols·adoption)",
        "fYmax = f(climat_Ymax) × année_Ymax × (1 − baisse esquive·adoption)",
        "Les facteurs d'année ne s'appliquent pas aux courbes d'abaque propres à l'année type (elles la décrivent déjà) ; "
        "les facteurs climatiques s'appliquent toujours.",
    ])

    h(d, "4.2 Préparation d'une exploitation type", 2)
    puces(d, [
        "**Adaptation spontanée** (référence) : une part du maïs grain irrigué passe au sorgho irrigué ou au tournesol "
        "en sec, selon le sol, au prorata de l'horizon.",
        "**Leviers d'assolement** : sorgho et soja remplacent une part (adoption) du maïs grain restant. Si le débouché "
        "du sorgho n'est pas garanti, son prix baisse de 10 % au prorata de la surface substituée.",
        "**Efficience** : e' = e + (0,92 − e)·adoption si le levier matériel efficient est retenu. Option « gel des "
        "surfaces » désactivée : effet rebond, 10 % du blé (× adoption) passe en maïs irrigué.",
        "**Coût variable du m³ prélevé** : coût réel = énergie × facteur énergie (+ part volumétrique ASA si accès "
        "collectif) ; transferts = redevance + tarif moyen des ressources nouvelles + surcoût de tarification "
        "incitative. L'exploitant paie les deux ; la collectivité ne compte que le coût réel.",
        "**Coûts des leviers à l'exploitation** : pilotage (1 500 € par exploitation + 15 €/ha irrigué/an, 7 ans), "
        "matériel efficient (1 800 €/ha + 20 €/ha/an, 15 ans), couverts et sols (60 €/ha de SAU/an, aidés) ; annuité "
        "nette d'aide au taux d'actualisation privé.",
        "**Emplois** : UTA × (1 − baisse du nombre d'exploitations × fh × 0,5).",
    ])

    h(d, "4.3 Offre en eau", 2)
    formule(d, "VP = VP_actuel × (1 − baisse réglementaire) × (1 + ajustement du scénario) − part substituée des retenues")
    formule(d, "Disponible = VP × disponibilité climat × disponibilité de l'année + retenues × fiabilité + REUT")
    para(d, "VP_actuel est la somme des volumes autorisés des types (19,46 Mm³). La baisse réglementaire ne s'applique "
            "qu'aux horizons futurs. Une retenue de substitution réduit d'autant le volume prélevable d'été pour sa "
            "part « substituée » (50 % par défaut). Le tarif moyen des ressources nouvelles est la moyenne pondérée des "
            "tarifs des retenues et de la REUT.")

    h(d, "4.4 Répartition du volume entre exploitations types", 2)
    para(d, "Toutes les règles reçoivent le même volume V et ne donnent jamais à une exploitation plus que son besoin "
            "théorique D (somme des V95 de ses cultures, ramenée au volume prélevé par l'efficience) ; le surplus est "
            "redistribué entre les autres (remplissage par niveaux, `repartition._remplir`).")
    tableau(d, ["Règle", "Volume attribué à chaque exploitation, au prorata de"], [
        ["Répartition historique", "volume consommé historique C"],
        ["Au prorata des surfaces", "surface irriguée S"],
        ["Selon les besoins théoriques", "besoin D"],
        ["Réduction uniforme (défaut)", "volume autorisé historique H"],
        ["Selon les sols", "D × coefficient de sol (superficiel 1,25 ; moyen 1 ; profond 0,85)"],
        ["Selon la valeur marginale", "chaque tranche de 10 mm va à l'exploitation où elle rapporte le plus, tous types confondus"],
        ["Plancher garanti (combinable)", "chaque type reçoit d'abord p % de son besoin (réduit si V ne suffit pas), le reste selon la règle de base"],
        ["Réallocation (combinable)", "les volumes attribués non utilisés sont redistribués aux types dont l'optimum n'est pas atteint, au prorata du manque"],
    ], [5.0, 11.6], taille=9)

    h(d, "4.5 Modèle d'exploitation type", 2)
    para(d, "Pas de solveur (note SGPE, annexes E et F). Chaque culture irriguée est découpée en tranches de 10 mm "
            "(`exploitation.tranches`). Pour chaque tranche :")
    formule(d, "gain net par m³ = prix × ΔY / (Δmm × 10 / efficience) − coût variable du m³")
    para(d, "Les tranches de toutes les cultures sont classées par gain net décroissant ; l'exploitant les remplit dans "
            "cet ordre jusqu'à épuisement de son volume ou jusqu'à ce que le gain net devienne nul (optimum "
            "économique). La **valeur marginale de l'eau** est le gain net de la dernière tranche servie (ou de la "
            "première refusée si le volume est épuisé). Puis :")
    tableau(d, ["Grandeur", "Calcul"], [
        ["Volume apporté / prélevé", "apport (mm) × 10 × ha ; prélevé = apporté / efficience"],
        ["Volume consommé", "apporté × part consommée (0,85) ; le reste retourne au milieu"],
        ["Produit", "Σ prix × rendement × ha (cultures) + produit de l'atelier d'élevage"],
        ["Marge brute", "produit des cultures − charges opérationnelles − coût réel de l'eau − transferts (redevance, tarifs)"],
        ["EBE", "marge brute + produit de l'atelier − charges de l'atelier (dont fourrage acheté) + aides − charges de structure − part fixe ASA − charges annuelles des leviers"],
        ["Revenu disponible", "EBE − annuités existantes − annuités des investissements des leviers (nettes d'aide)"],
        ["Valeur ajoutée", "production − consommations intermédiaires (charges opérationnelles, eau, atelier, leviers, part fixe, 60 % des charges de structure) ; hors aides"],
        ["Seuil de revenu", f"{n(HYP['seuil_revenu_par_uta_familiale']['valeur'])} € × UTA familiale ; l'exploitation est « sous le seuil » si son revenu est inférieur"],
    ], [3.8, 12.8], taille=9)

    h(d, "4.6 Agrégation à l'échelle du territoire", 2)
    puces(d, [
        "Totaux = Σ types (résultat par exploitation × nombre d'exploitations).",
        "**Filières** : volume collecté = Σ production des cultures rattachées ; VA = volume × VA unitaire ; emplois = "
        "volume × emplois pour 1 000 t. Une filière est « sous le seuil » si son volume passe sous 75 % du volume actuel.",
        f"**Effets induits** (tertiaire) = {n(HYP['multiplicateur_tertiaire']['valeur'], 2)} × (VA agricole + VA des filières), "
        "présentés à part de la VAN.",
        "**Bilan hydrologique** : prélèvements agricoles (dont part issue du stockage), consommation, restitution, eau "
        "potable (+4 % à l'horizon, moins les fuites évitées), industrie ; prélèvements totaux dans le milieu.",
        "**Sous-bassins** : chaque type est réparti entre sous-bassins selon ses parts ; VA, revenu, prélèvements, "
        "emplois et exploitations sous le seuil par sous-bassin.",
    ])

    h(d, "4.7 Années types et viabilité", 2)
    para(d, "Chaque indicateur est calculé pour l'année médiane (poids 0,8), l'année sèche 1/5 (0,1) et l'année sèche "
            "1/10 (0,1). La « moyenne des années » est l'espérance pondérée. La **viabilité** compare le revenu moyen "
            "pluriannuel au seuil ; une seule année sèche sous le seuil relève de la **résilience** (critère distinct : "
            "revenu agricole en année sèche 1/10).")

    h(d, "4.8 Évaluation d'un scénario par rapport à la référence", 2)
    para(d, f"Avec r = {n(HYP['taux_actualisation_collectif']['valeur']*100, 1)} % (collectivité), N = {n(HYP['duree_analyse']['valeur'])} ans, "
            f"rp = {n(HYP['taux_actualisation_prive']['valeur']*100)} % et Np = {n(HYP['duree_analyse_privee']['valeur'])} ans (exploitant), et une montée en "
            "charge linéaire des effets sur la durée de déploiement la plus longue des leviers (`ramp(t) = min(1, t/déploiement)`) :")
    formule(d, "flux économique annuel = ΔVA agricole + Δtransferts d'eau + ΔVA filières − fonctionnement des ouvrages")
    formule(d, "VAN économique = Σ(t=1..N) ramp(t)·flux / (1+r)^t − Σ(t=0..N) investissements(t) / (1+r)^t")
    formule(d, "VAN financière des irrigants = Σ(t=1..Np) ramp(t)·ΔEBE irrigants / (1+rp)^t − Σ invest. nets d'aide portés par les exploitants / (1+rp)^t")
    puces(d, [
        "Les transferts d'eau (redevance, tarifs) sont réintégrés dans le flux économique : ce sont des transferts entre "
        "acteurs, pas des coûts pour la collectivité.",
        "Les investissements sont renouvelés à la fin de leur durée de vie (échéancier sur N ans).",
        "**VAN avec effets induits** = VAN économique + effets tertiaires actualisés (présentée à part).",
        "**Coût public** = aides à l'investissement (renouvellements compris) + aides annuelles, actualisées.",
        "**Coût par m³ gagné** (année médiane) = (Σ investissements annualisés + fonctionnement) / (baisse du besoin "
        "théorique + fuites évitées + volume des retenues et de la REUT).",
        "**Équité** : écart de revenu de chaque type en % de son produit brut ; moyenne, écart-type pondéré par le "
        "nombre d'exploitations et perte maximale. Dans l'analyse multicritère, l'écart est mesuré par rapport à la "
        "situation actuelle (sinon la référence aurait par construction une dispersion nulle).",
        "**Quadrant du guide** : la position (VAN financière, VAN économique) indique si un scénario est souhaitable "
        "pour la collectivité et rentable pour les irrigants.",
    ])

    h(d, "4.9 Bilan par acteur et récupération des coûts", 2)
    para(d, "Le tableau « Qui paie, qui gagne ? » (`service.acteurs`) donne, en écart annuel à la référence : l'EBE des "
            "exploitations irrigantes et non irrigantes, les investissements et aides, le bilan du gestionnaire des "
            "retenues (recettes du tarif, fonctionnement, annuité nette), le coût public, la VA des filières, les "
            "prélèvements à l'étiage (non monétarisés) et l'activité induite. Pour les retenues, l'application calcule "
            "le taux de récupération des coûts de fonctionnement et du coût complet, et les tarifs d'équilibre.")

    h(d, "4.10 Compte de l'irrigation d'une exploitation (méthode app_cout_irrigation_v3)", 2)
    para(d, "Pour un type et un scénario (`financier.compte_type`), à partir de la surface irriguée, du volume prélevé "
            "simulé, du matériel et de la source d'eau du type, avec le référentiel `donnees/referentiels/irrigation_v3.json` :")
    tableau(d, ["Poste", "Calcul"], [
        ["Énergie", "volume prélevé × 0,07 €/m³ (sauf ASA : comprise dans la part volumétrique ; retenue : + pompage de remplissage)"],
        ["Redevance", "volume × taux Adour-Garonne (catégorie 2 en ZRE, catégorie 1 pour une retenue collinaire) au-delà du seuil de 7 000 m³ ; incluse dans le tarif ASA"],
        ["Matériel", "CAPEX €/ha × surface, net de 40 % de subvention, annualisé à 3 % sur la durée de vie + maintenance €/ha"],
        ["Main-d'œuvre", "€/ha selon le matériel"],
        ["Accès à l'eau", "ouvrage (forage, station, branchement, stockage) annualisé si non amorti ; ASA : 180 €/ha + 0,13 €/m³"],
        ["Résultats", "total, €/ha, €/m³, part des coûts fixes, aide publique annuelle, coût sans subvention, gain de l'irrigation (supplément de produit), bilan, prix de vente d'équilibre (avec et sans subvention)"],
    ], [3.0, 13.6], taille=9)

    h(d, "4.11 Analyse multicritère", 2)
    tableau(d, ["Critère", "Sens", "Unité"], [[c[1], "↑ mieux" if c[2] > 0 else "↓ mieux", c[3]] for c in CRITERES],
            [10.6, 2.4, 3.6], taille=9)
    puces(d, [
        "**Normalisation** : pour chaque critère, score de 0 (le moins bon des scénarios comparés) à 1 (le meilleur).",
        "**Classement par collège** : moyenne des scores pondérée par les poids du collège (3.9). Il n'y a pas de note globale unique.",
        "**Scénarios non dominés** (Pareto) : aucun autre scénario n'est au moins aussi bon partout et meilleur sur un critère.",
        "**Robustesse** : nombre de collèges pour lesquels chaque scénario arrive premier.",
    ])

    h(d, "4.12 Sensibilité, variante en séance, effet d'une controverse", 2)
    puces(d, [
        "**Sensibilité** (`scenario.sensibilite`) : VAN économique du scénario recalculée en faisant varier une hypothèse à "
        "la fois (prix ±15 %, énergie et intrants, climat limité ou stress, adaptation faible ou forte, taux "
        "d'actualisation 2 % ou 4,5 %, baisse du volume prélevable 10 % ou 30 %), la référence étant recalculée avec la "
        "même hypothèse ; diagramme en tornade.",
        "**Variante en séance** (`service.variante`) : copie d'un scénario modifiée par six curseurs (volume rendu au "
        "milieu, volume de retenues, adoption du pilotage, du sorgho et de l'esquive, taux d'aide) ; recalcul immédiat ; "
        "enregistrée comme scénario « exploratoire » V1, V2…",
        "**Effet d'une controverse** (`/api/controverse/<id>`) : la valeur proposée par un contestataire remplace "
        "l'hypothèse, tout est recalculé, et l'écran indique si le classement des scénarios par VAN change.",
    ])
    saut(d)

    # -----------------------------------------------------------------------------------------
    h(d, "5. Les écrans du module ANALYSE")
    para(d, "En haut de chaque écran : le nom de l'application, les deux modules, le menu du module, et un bandeau qui "
            "rappelle le statut des données (document de travail) et, en ligne, l'état de connexion. Un interrupteur "
            "« Mode expert » affiche les détails techniques (formules, sources, valeurs intermédiaires).")
    fiche_ecran(d, "5.1 Projet", "/analyse", "b01_projet", "ANALYSE › Projet",
                "Point d'entrée du bureau d'études : périmètre, niveau d'analyse, qualité des données et parcours.",
                ["Périmètre et structure porteuse, OUGC, étape du PTGE.",
                 "Niveau d'analyse (simplifié, standard, approfondi), qui règle le détail des écrans.",
                 "Qualité des données : nombre d'hypothèses par statut (observée, locale, régionale, nationale, estimation, manquante).",
                 "Parcours en étapes vers les autres écrans ; description du moteur de calcul."],
                ["Changer le niveau d'analyse (enregistré dans le registre)."],
                "Bloc « territoire » et liste des hypothèses du fichier du territoire ; statuts des valeurs saisies.",
                "Comptage des hypothèses par statut.", "`app.py: projet()`, `templates/boussole_projet.html`")
    fiche_ecran(d, "5.2 Carte du territoire", "/analyse/carte", "b02_carte", "ANALYSE › Carte du territoire",
                "Montrer le périmètre réel, les sous-bassins et les indicateurs par commune.",
                ["Carte (fond Plan IGN) : périmètre strict et élargi, zones hydrographiques, communes.",
                 "Indicateur au choix par commune : cultures du RPG 2024, part de la SAU irriguée (RA 2020), besoins en eau CropWat.",
                 "Tableau des sous-bassins (surface, surface déclarée à la PAC), chiffres RPG, RA 2020 et CropWat par sous-bassin."],
                ["Choisir l'indicateur affiché ; activer ou masquer les couches ; zoomer."],
                "`donnees/perimetres/` (Sandre), `donnees/rpg/` (RPG 2024), `donnees/ra2020/` (RA 2020), `donnees/cropwat/` (besoins).",
                "Aucun calcul du moteur : agrégats préparés par les scripts `outils/`.", "`app.py: carte()`, `perimetre_geojson()`, `templates/boussole_carte.html`")
    fiche_ecran(d, "5.3 Diagnostic", "/analyse/diagnostic", "b03_diagnostic", "ANALYSE › Diagnostic",
                "Répondre à « qui dépend de l'eau, et à quel point ? » dans la situation actuelle.",
                ["Graphique : part du produit issue des cultures irriguées et part de la VA agricole, par type.",
                 "Situations critiques : types dont plus de la moitié du produit vient de l'irrigation, sous le seuil une année sèche sur dix, "
                 "qui passent sous le seuil dans la référence, à forte valeur du m³ (> 0,20 €/m³) ou à capacité financière limitée (annuités > 45 % de l'EBE).",
                 "Tableau des types (revenu, seuil, valeur du m³, revenu en année sèche 1/10), filières, sous-bassins."],
                None, "Situation actuelle (horizon 2025) et référence S0, année médiane et sèche 1/10.",
                "Ceux du moteur (4.5 à 4.7) ; règles de détection des situations critiques ci-dessus.", "`app.py: diagnostic()`, `templates/boussole_diagnostic.html`")
    fiche_ecran(d, "5.4 Typologie", "/analyse/typologie", "b04_typologie", "ANALYSE › Typologie",
                "Décrire chaque exploitation type, pour la faire valider en atelier.",
                ["Une fiche par type : récit, nombre, SAU, sol, PRA, accès à l'eau, matériel et efficience, volume autorisé, assolement irrigué et en sec, atelier d'élevage, main-d'œuvre, charges, aides, annuités.",
                 "Résultats de la situation actuelle : marge brute, EBE, revenu, VA, volume prélevé, valeur du m³."],
                None, "Bloc « types » du fichier du territoire ; cultures.", "Simulation de la situation actuelle (année médiane).",
                "`app.py: typologie()`, `templates/boussole_typologie.html`")
    fiche_ecran(d, "5.5 Hypothèses et référence", "/analyse/hypotheses", "b05_hypotheses", "ANALYSE › Hypothèses et référence",
                "Fixer le scénario de référence et documenter chaque hypothèse.",
                ["Paramètres de la référence : trajectoire climatique, prix, énergie et intrants, adaptation spontanée, évolution des structures, horizon, règle de répartition par défaut.",
                 "Graphique : VA agriculture + filières de la référence de 2025 à 2050 pour les trois trajectoires climatiques.",
                 "Bibliothèque d'hypothèses : valeur, statut, confiance, plage plausible, état dans le registre, source, méthode, échelle.",
                 "Courbes rendement-volume de chaque culture et de chaque sol (points de l'abaque et courbe retenue)."],
                ["Modifier la référence (« Recalculer la référence »).",
                 "Saisir une valeur locale pour une hypothèse, avec son statut et sa source ; rétablir la valeur par défaut."],
                "Bloc « hypotheses », trajectoires, marchés, intrants, adaptations, structures ; abaque.",
                "Simulation de S0 pour chaque trajectoire et chaque horizon (2025, 2030, 2040, 2050).", "`app.py: hypotheses()`, `maj_hypothese()`, `maj_reference()`, `templates/boussole_hypotheses.html`")
    fiche_ecran(d, "5.6 Leviers et scénarios", "/analyse/scenarios", "b06_scenarios", "ANALYSE › Leviers et scénarios",
                "Construire et documenter les scénarios d'actions.",
                ["Catalogue des leviers par famille (effets, coûts, paramètres).",
                 "Scénarios : leviers activés et paramètres, origine (bureau d'études ou séance), statut (proposé, exploratoire, vérifié), premiers résultats."],
                ["Créer, modifier ou supprimer un scénario : activer des leviers et régler adoption, aide, déploiement, volumes ; part du volume prélevable rendue au milieu.",
                 "Marquer comme « vérifiée » une variante construite en séance."],
                "Bloc « leviers » et scénarios du registre.", "Simulation complète de chaque scénario (partie 4).",
                "`app.py: scenarios()`, `maj_scenario()`, `templates/boussole_scenarios.html`")
    h(d, "5.7 Analyses (cinq onglets)", 2)
    para(d, "Adresse : `/analyse/analyses?onglet=…`", taille=9.5)
    para(d, "**Exploitations** : revenu, EBE, VA, volume prélevé et position par rapport au seuil de chaque type, pour "
            "chaque scénario et l'année choisie ; graphique du revenu par type.")
    capture(d, "b07_analyses_exploitations", "Analyses › Exploitations")
    para(d, "**Filières et territoire** : volumes collectés, VA et emplois des filières, seuil de viabilité ; "
            "bilan hydrologique ; effets induits.")
    capture(d, "b09_analyses_territoire", "Analyses › Filières et territoire")
    para(d, "**Financements et coût-efficacité** : quadrant VAN financière des irrigants / VAN économique ; tableau VAN, "
            "coût public, investissements, aides, fonctionnement, volume gagné, coût par m³ ; bilan par acteur ; "
            "récupération des coûts des retenues ; coût-efficacité de chaque levier du scénario évalué seul.")
    capture(d, "b08_analyses_financier", "Analyses › Financements et coût-efficacité (scénario S1)")
    para(d, "**Multicritère et répartition des effets** : valeurs des neuf critères (meilleur score sur fond vert), "
            "scénarios non dominés, classement par collège, robustesse, écart de revenu de chaque type par rapport à "
            "aujourd'hui et dispersion.")
    capture(d, "b10_analyses_amc", "Analyses › Multicritère et répartition des effets")
    para(d, "**Sensibilité** : diagramme en tornade de l'écart de VAN économique pour chaque hypothèse testée (4.12).")
    capture(d, "b11_analyses_sensibilite", "Analyses › Sensibilité (scénario S1)")
    para(d, "Code : `app.py: analyses()`, `templates/boussole_analyses.html`.", taille=9, italique=True)
    fiche_ecran(d, "5.8 Rapport et exports", "/analyse/rapport · /export/excel", "b12_rapport", "ANALYSE › Rapport et exports",
                "Produire la synthèse ou le rapport détaillé, et un classeur Excel vérifiable.",
                ["Rapport en huit parties : principaux enseignements, comparaison des scénarios, qui paie qui gagne, répartition de l'eau en année sèche, état de la concertation, hypothèses, analyse multicritère, méthode.",
                 "Deux niveaux : synthèse ou détaillé ; impression en PDF depuis le navigateur.",
                 "Export Excel : feuilles Lisez-moi, Hypothèses, Indicateurs, Types, VAN (avec formules vivantes pour vérifier l'actualisation), Acteurs, Leviers, Répartition, Registre."],
                ["Choisir le niveau ; imprimer ; télécharger le classeur."],
                "Toutes les données et tous les résultats du projet.", "Ceux du moteur ; aucun calcul propre.",
                "`app.py: rapport()`, `export()`, `templates/rapport.html`, `moteur/export_excel.py`")
    saut(d)

    # -----------------------------------------------------------------------------------------
    h(d, "6. Les écrans du module AG-EAU-RA")
    para(d, "AG-EAU-RA présente les mêmes résultats à un public non spécialiste : peu d'indicateurs, toujours en écart à "
            "la référence, avec une explication à trois niveaux (point d'interrogation à côté de chaque indicateur : "
            "comprendre, calcul, limites).")
    fiche_ecran(d, "6.1 Tableau de bord", "/", "a01_accueil", "AG-EAU-RA › Tableau de bord",
                "Voir où en est la démarche et ce qui reste à discuter.",
                ["Les quatre étapes du PTGE et l'étape en cours.",
                 "Déjà validé, reste à discuter (hypothèses à examiner ou contestées, enjeux), scénarios disponibles, engagements.",
                 "Le territoire en quatre chiffres : volume prélevé par l'agriculture, VA agriculture + filières, emplois, exploitations sous le seuil – aujourd'hui et dans la référence.",
                 "Que voulez-vous faire ? Accès aux types d'ateliers."],
                None, "Registre du projet ; résultats de la situation actuelle et de S0 (moyenne des années).",
                "Aucun calcul propre.", "`app.py: accueil()`, `etape_demarche()`, `templates/agora_accueil.html`")
    fiche_ecran(d, "6.2 Préparer un atelier", "/ageaura/preparer", "a02_preparer", "AG-EAU-RA › Préparer un atelier",
                "Aider l'animateur à préparer une séance.",
                ["Huit types d'ateliers : diagnostic et enjeux, scénario de référence, comparaison des scénarios, effets économiques et financiers, règles de répartition, choix des actions, financements, suivi des engagements.",
                 "Pour chacun : objectif, déroulé proposé, questions à poser, ce qu'il faut préparer, ce qui est récupéré automatiquement, scénarios montrés.",
                 "Liste des séances passées et en cours."],
                ["Créer une séance (titre, date, scénarios montrés) : elle s'ouvre sur l'onglet adapté."],
                "Types d'ateliers (`moteur/textes.py`) ; registre.", "Aucun.", "`app.py: preparer()`, `creer_seance()`, `templates/agora_preparer.html`")
    fiche_ecran(d, "6.3 Séance – Comparer les scénarios", "/ageaura/seance/<n>?onglet=comparer", "a03_seance_comparer",
                "Séance › Comparer les scénarios",
                "Comparer d'un coup d'œil les scénarios retenus pour la séance.",
                ["Une carte par scénario : six indicateurs (VA, revenu, emplois, prélèvements à l'étiage, exploitations sous le seuil, coût public) avec l'écart à la référence (vert favorable, rouge défavorable), VAN économique, coût par m³ gagné, mention « non dominé ».",
                 "Choix de l'année : moyenne des années, médiane, sèche 1/5, sèche 1/10.",
                 "Trois graphiques d'écarts à la référence."],
                ["Tester une variante : six curseurs, résultat recalculé en direct, enregistrement comme scénario exploratoire."],
                "Résultats des scénarios ; registre.", "Cartes (`service.cartes`) ; variantes (4.12).",
                "`app.py: seance()`, `api_variante()`, `enregistrer_variante()`, `templates/agora_seance.html`")
    fiche_ecran(d, "6.4 Séance – Comprendre les effets", "/ageaura/seance/<n>?onglet=comprendre", "a04_seance_comprendre_bassin",
                "Séance › Comprendre les effets – bassin et acteurs (scénario S1)",
                "Expliquer d'où viennent les écarts, en zoomant du bassin à l'exploitation.",
                ["**Bassin et acteurs** : cascade de l'écart de VA agricole (production par culture, atelier, charges, eau, leviers, structure) ; tableau « qui gagne, qui paie ».",
                 "**Sous-bassins** : VA, revenu, prélèvements, emplois, exploitations sous le seuil et écarts ; types présents dans un sous-bassin.",
                 "**Filières** : volumes et VA, écarts.",
                 "**Exploitations types** : écart de revenu par type, valeur du m³ ; détail d'un type (assolement, apport d'eau, rendement, marge brute par culture, référence → scénario) et compte de l'irrigation (méthode v3)."],
                ["Choisir le scénario, l'année et le niveau de zoom ; ouvrir le détail d'un type."],
                "Résultats des scénarios et de S0 ; fiche du type ; référentiel v3.",
                "Décomposition (`service.decomposition_va`), bilan par acteur, zooms ; compte de l'irrigation (4.10).",
                "`app.py: seance()`, `service.zoom_*`, `service.detail_type`, `financier.compte_type`")
    capture(d, "a05_seance_comprendre_sb", "Séance › Comprendre les effets – sous-bassins")
    capture(d, "a06_seance_comprendre_type", "Séance › Comprendre les effets – exploitations types et détail du type T2")
    fiche_ecran(d, "6.5 Séance – Sujets en discussion", "/ageaura/seance/<n>?onglet=sujets", "a07_seance_sujets",
                "Séance › Sujets en discussion",
                "Tracer les désaccords sur les hypothèses et les décisions prises.",
                ["Hypothèses par état (à examiner, contestée, validée), avec valeur, source et confiance.",
                 "Controverses ouvertes : auteur, collège, argument, valeur proposée, source ; effet de la valeur proposée sur les résultats."],
                ["Contester une hypothèse (argument, valeur proposée, source).",
                 "Valider une hypothèse (instance, date) : les contestations ouvertes sont closes.",
                 "Tester l'effet d'une controverse : le classement des scénarios change-t-il ?"],
                "Hypothèses ; registre.", "Recalcul complet avec la valeur contestée (4.12).",
                "`app.py: contester()`, `statut_hypothese()`, `effet_controverse()`")
    fiche_ecran(d, "6.6 Répartition de l'eau", "/ageaura/repartition", "a08_repartition", "AG-EAU-RA › Répartition de l'eau",
                "Discuter « qui supporte l'effort ? » quand le volume ne suffit pas.",
                ["Choix du scénario, de l'année (sèche 1/5 par défaut) et du volume à répartir ; besoin théorique et volume utilisé sans contrainte.",
                 "Graphique efficacité / équité : perte totale de revenu (M€) et perte du type le plus touché (% du produit), un point par règle.",
                 "Perte de revenu par type et par règle ; indicateurs par règle (perte totale, moyenne, maximale, dispersion, types perdant plus de 25 %, exploitations sous le seuil, volumes attribué, prélevé, consommé, non utilisé) ; types pour lesquels les règles divergent fortement (> 15 points).",
                 "Fiches des règles."],
                ["Cocher les règles à comparer ; combiner une règle de base avec un plancher garanti ou une réallocation."],
                "Résultats d'une année type ; règles de répartition.",
                "Pour chaque règle : simulation de l'année avec le même volume ; perte = revenu sans contrainte de volume − revenu avec la règle ; en % du produit sans contrainte (4.4).",
                "`app.py: repartition()`, `service.comparer_regles`, `templates/agora_repartition.html`")
    fiche_ecran(d, "6.7 Registre", "/ageaura/registre", "a09_registre", "AG-EAU-RA › Registre",
                "Garder la mémoire de la concertation.",
                ["Propositions et engagements (porteur, échéance, conditions, scénario, séance), réalisés.",
                 "Enjeux du territoire et leur statut ; controverses ouvertes ; journal de toutes les modifications (date, auteur, action)."],
                ["Ajouter une proposition ; la faire passer à « engagement » puis « réalisé » ; proposer ou valider un enjeu."],
                "Registre du projet.", "Aucun.", "`app.py: registre()`, `proposition()`, `maj_proposition()`, `enjeu()`")
    fiche_ecran(d, "6.8 Compte rendu de séance", "/ageaura/seance/<n>/synthese", "a10_synthese", "AG-EAU-RA › Compte rendu",
                "Produire le compte rendu de la séance, à valider.",
                ["Sept parties : objet, ce qui était acquis, scénarios examinés (avec variantes), sujets en discussion, propositions et engagements, points restant à discuter, relevé de l'animateur."],
                ["Rédiger le relevé ; valider le compte rendu (la séance passe à « terminée »)."],
                "Registre ; résultats des scénarios de la séance.", "Aucun calcul propre.", "`app.py: synthese()`, `templates/agora_synthese.html`")
    saut(d)

    # -----------------------------------------------------------------------------------------
    h(d, "7. Enregistrement, droits et traçabilité")
    puces(d, [
        "**Registre** : un par territoire, avec valeurs locales, paramètres de la référence, scénarios et variantes, "
        "statut des hypothèses, contestations, propositions, enjeux, séances et journal. Le registre de Garonne Amont "
        "part vide ; seul le territoire fictif de démonstration est pré-rempli.",
        "**Lieu d'enregistrement** : en ligne, un document Grist privé (table « Registres », une ligne par territoire ; "
        "table « Journal », une ligne par action, lisible dans Grist) ; sur un poste, un fichier `etat/projet_<territoire>.json`. "
        "La clé d'accès à Grist n'est jamais dans le code.",
        "**Journal** : toute modification ajoute une entrée (date, auteur, action) ; rien n'est écrasé sans trace.",
        "**Droits** : consultation et recalculs libres ; toute modification demande le mot de passe du projet (session "
        "signée). Les données personnelles ne sont pas collectées ; le nom de l'auteur d'une contestation est saisi librement.",
        "**Reproductibilité** : les données du territoire sont versionnées avec le code et reconstruites par les scripts "
        "`outils/` ; les résultats ne dépendent que des données, des hypothèses et des scénarios du registre.",
    ])
    capture(d, "a09_registre", "Le registre et le journal", 12)
    saut(d)

    # -----------------------------------------------------------------------------------------
    h(d, "8. Résultats actuels sur Garonne Amont")
    para(d, "Hypothèses par défaut, horizon 2050, moyenne pondérée des trois années types. Ces résultats dépendent de "
            "données encore provisoires (partie 9) : ils servent à vérifier le fonctionnement, pas à conclure.")
    act, res, ev = CALC["actuel"], CALC["res"], CALC["ev"]
    ids = [s["id"] for s in service.scenarios_ordonnes(ETAT) if s["id"] in res]
    noms = {s["id"]: s["nom"] for s in ETAT["scenarios"]}

    def ind(r):
        e = r["esp"]
        return [n(e["preleve_agri"] / 1e6, 2), n(e["besoin_v95"] / 1e6, 1), n(e["consomme_agri"] / 1e6, 2),
                n(e["preleve_milieu_total"] / 1e6, 1), n((e["va"] + e["va_filieres"]) / 1e6, 2), n(e["revenu"] / 1e6, 2),
                n(e["emplois_agri"] + e["emplois_filieres"]), n(e["nb_sous_seuil"])]
    tableau(d, ["", "Prélevé agri (Mm³)", "Besoin V95 (Mm³)", "Consommé (Mm³)", "Prélevé milieu total (Mm³)",
                "VA agri + filières (M€/an)", "Revenu (M€/an)", "Emplois", "Expl. sous le seuil"],
            [["Situation actuelle (2025)"] + ind(act)] + [[f"{sid} {noms.get(sid, '')}"] + ind(res[sid]) for sid in ids],
            [3.6, 1.6, 1.6, 1.6, 1.8, 1.8, 1.5, 1.4, 1.7], taille=7.5)
    tableau(d, ["Scénario", "VAN éco. (M€)", "VAN avec induits (M€)", "VAN irrigants (M€)", "Coût public (M€)",
                "Investissements (M€)", "Volume gagné (Mm³)", "Coût par m³ (€)"],
            [[f"{sid} {noms.get(sid, '')}", n(ev[sid]["van_eco"] / 1e6, 1), n(ev[sid]["van_induit"] / 1e6, 1),
              n(ev[sid]["van_privee"] / 1e6, 1), n(ev[sid]["cout_public"] / 1e6, 1), n(ev[sid]["capex"] / 1e6, 1),
              n(ev[sid]["vol_gagne"] / 1e6, 2), n(ev[sid]["cout_m3"], 2)] for sid in ids if sid != "S0"],
            [3.6, 1.8, 2.0, 1.9, 1.8, 2.0, 1.8, 1.7], taille=8)
    am = CALC["amc"]
    para(d, "Scénarios non dominés : " + ", ".join(am["non_domines"]) + ". Premier pour chaque collège : " +
            " ; ".join(f"{c['libelle']} → {c['ordre'][0]}" for c in am["classements"].values()) + ".")
    h(d, "Résultats par exploitation type (année médiane)", 2)
    la = []
    for tid, t in act["annees"]["mediane"]["types"].items():
        r0 = res["S0"]["annees"]["mediane"]["types"][tid]
        mg = next((l for l in t["lignes"] if l["culture"] == "mais_grain" and l["irrigue"]), None)
        la.append([f"{tid} {t['court']}", n(t["n"]), n(t["ebe"]), n(t["revenu"]), n(r0["revenu"]), n(t["seuil_revenu"]),
                   n(t["volume_preleve"]) if t["irr_ha"] else "–", n(t["besoin_v95"]) if t["irr_ha"] else "–",
                   n(t["valeur_marginale"], 2) if t["irr_ha"] else "–",
                   f"{n(mg['apport_mm'])} mm, {n(mg['rendement'], 1)} t" if mg else "–"])
    tableau(d, ["Type", "Nb", "EBE actuel (€)", "Revenu actuel (€)", "Revenu S0 2050 (€)", "Seuil (€)", "Prélevé (m³)",
                "Besoin V95 (m³)", "Valeur du m³ (€)", "Maïs grain actuel"], la,
            [2.8, 0.9, 1.6, 1.6, 1.6, 1.3, 1.5, 1.6, 1.4, 2.3], taille=7.5)
    saut(d)

    # -----------------------------------------------------------------------------------------
    h(d, "9. Points d'attention et questions aux relecteurs")
    para(d, "Ces points ont été relevés en préparant ce rapport. Certains relèvent des données (à corriger avec les "
            "partenaires), d'autres de choix de modélisation (à discuter).")
    t_act = act["annees"]["mediane"]["types"]
    neg = [f"{t['court']} ({n(t['revenu'])} €)" for t in t_act.values() if t["revenu"] < 0]
    sous_ref = res["S0"]["esp"]["nb_sous_seuil"]
    tous = sum(t["n"] for t in t_act.values())
    soja0 = all(l["apport_mm"] < 1 for t in t_act.values() for l in t["lignes"] if l["irrigue"] and l["culture"] in ("soja", "sorgho"))
    h(d, "9.1 Données et calage", 2)
    puces(d, [
        f"**Revenus négatifs dès la situation actuelle** pour : {', '.join(neg) or 'aucun type'}. Les charges de "
        "structure, aides et annuités viennent du RICA (moyennes régionales par orientation) et les charges "
        "opérationnelles d'un indice à valider ; le produit dépend de l'abaque provisoire. Le calage des comptes des "
        "types irrigués est à revoir avec les données de gestion locales (centres de gestion, Chambre d'agriculture).",
        "**Rendements du maïs grain irrigué** simulés entre 7 et 10 t/ha selon le type (tableau 8), en dessous des "
        "rendements irrigués habituels de la vallée. L'abaque CropWat provisoire est en cause ou le volume attribué ; "
        "à comparer aux références Arvalis et aux abaques OPTIRRIG dès leur livraison.",
        ("**Soja et sorgho irrigués ne reçoivent pas d'eau** dans les simulations (apport 0 mm) : l'eau va d'abord au "
         "maïs, dont le gain par m³ est plus élevé, et le volume attribué ne suffit pas à aller plus loin. C'est "
         "cohérent avec la règle d'allocation, mais ces surfaces sont déclarées irriguées : faut-il imposer un apport "
         "minimal, ou les compter comme sèches ?") if soja0 else
        "Vérifier la répartition de l'eau entre cultures irriguées d'un même type (tableau 8).",
        f"**L'indicateur « exploitations sous le seuil » sature** : dans la référence 2050, {n(sous_ref)} exploitations "
        f"sur {n(tous)} sont sous le seuil, soit tous les types, y compris les types non irrigants (grandes cultures en "
        "sec, élevage herbivore). Il ne distingue donc plus les scénarios. Le seuil (15 000 € par UTA familiale) et le "
        "calage des types non irrigants sont à discuter.",
        "**Paramètres génériques repris du démonstrateur** : effets et coûts des leviers, filière (VA par tonne, seuil "
        "de 75 %), poids des collèges, part consommée (0,85), multiplicateur tertiaire. Ils sont signalés « à valider ».",
        "**Prélèvements totaux dans le milieu** dominés par l'eau potable (≈ 100 Mm³, dont des prises de l'agglomération "
        "toulousaine) et l'industrie (≈ 38 Mm³) : à vérifier sur le périmètre exact, car ils écrasent les écarts "
        "agricoles dans l'indicateur « prélèvements à l'étiage ».",
        "**Volume prélevable actuel** = prélèvements BNPE 2018 (19,5 Mm³), faute d'AUP propre au périmètre du PTGE.",
    ])
    h(d, "9.2 Choix de modélisation", 2)
    puces(d, [
        "**Climat et horizon** : à l'horizon 2050, la trajectoire par défaut (« central ») applique les écarts de "
        "**fin de siècle** (2071-2100) en totalité ; la trajectoire « milieu de siècle » serait plus cohérente avec "
        "2050. Les libellés du graphique de la référence (« réchauffement limité », « trajectoire centrale », "
        "« stress ») diffèrent de ceux des données (milieu de siècle, fin de siècle, stress) : à harmoniser.",
        "**Disponibilité naturelle** fixée à 1 pour toutes les années et trajectoires (débits Explore2 non intégrés) : "
        "seule la baisse réglementaire réduit l'offre ; les restrictions agissent par les calendriers de l'abaque.",
        "**Exploitation moyenne par type** : les effets de seuil à l'intérieur d'un type (hétérogénéité) ne sont pas "
        "représentés ; le nombre d'exploitations sous le seuil passe donc par paliers d'un type entier.",
        "**Allocation par tranches de 10 mm sans solveur** : optimum économique myope, sans anticipation de la "
        "saison ; les calendriers de restriction sont portés par l'abaque.",
        "**VAN** : effets constants après la montée en charge, pas de dérive des prix au-delà de l'horizon ; coût "
        "d'opportunité des fonds publics non appliqué ; bénéfices pour les milieux non monétarisés.",
        "**Équité** mesurée en % du produit brut (base stable même si le revenu est faible ou négatif).",
    ])
    h(d, "9.3 Questions posées aux relecteurs", 2)
    numeros(d, [
        "La définition de la référence (climat, baisse réglementaire, adaptation spontanée, structures) vous paraît-elle conforme au guide ?",
        "Le flux économique (ΔVA + transferts + ΔVA filières − fonctionnement des ouvrages, investissements renouvelés) est-il complet ? Faut-il un coût d'opportunité des fonds publics ?",
        "Le modèle d'exploitation (tranches de 10 mm, arrêt à l'optimum, compte de résultat) est-il suffisant à ce stade, en attendant OPTIRRIG ?",
        "Comment caler les comptes des types irrigués, dont le revenu ressort négatif ?",
        "Quel seuil de revenu retenir, et faut-il le différencier selon les orientations ?",
        "Quelle trajectoire climatique associer à chaque horizon ?",
        "Les règles de répartition comparées couvrent-elles les options discutées dans les OUGC ?",
        "Les écrans d'AG-EAU-RA sont-ils compréhensibles par les participants des ateliers ? Que faut-il simplifier ?",
    ])
    saut(d)

    # -----------------------------------------------------------------------------------------
    h(d, "Annexe A – Correspondance écrans, adresses et code")
    tableau(d, ["Écran", "Adresse", "Fonction (app.py)", "Gabarit"], [
        ["Tableau de bord", "/", "accueil", "agora_accueil.html"],
        ["Préparer un atelier", "/ageaura/preparer", "preparer, creer_seance", "agora_preparer.html"],
        ["Séance (4 onglets)", "/ageaura/seance/<n>", "seance, api_variante, enregistrer_variante, contester, statut_hypothese, effet_controverse", "agora_seance.html"],
        ["Répartition de l'eau", "/ageaura/repartition", "repartition", "agora_repartition.html"],
        ["Registre", "/ageaura/registre", "registre, proposition, maj_proposition, enjeu", "agora_registre.html"],
        ["Compte rendu", "/ageaura/seance/<n>/synthese", "synthese", "agora_synthese.html"],
        ["Projet", "/analyse", "projet, niveau", "boussole_projet.html"],
        ["Carte", "/analyse/carte", "carte, perimetre_geojson", "boussole_carte.html"],
        ["Diagnostic", "/analyse/diagnostic", "diagnostic", "boussole_diagnostic.html"],
        ["Typologie", "/analyse/typologie", "typologie", "boussole_typologie.html"],
        ["Hypothèses et référence", "/analyse/hypotheses", "hypotheses, maj_hypothese, maj_reference", "boussole_hypotheses.html"],
        ["Leviers et scénarios", "/analyse/scenarios", "scenarios, maj_scenario", "boussole_scenarios.html"],
        ["Analyses", "/analyse/analyses", "analyses", "boussole_analyses.html"],
        ["Rapport, export", "/analyse/rapport, /export/excel", "rapport, export", "rapport.html"],
        ["Connexion", "/connexion, /deconnexion", "connexion, deconnexion", "connexion.html"],
    ], [3.4, 4.2, 5.6, 3.4], taille=8)
    para(d, "Les gabarits gardent les préfixes historiques `agora_` et `boussole_` (noms internes, invisibles à l'écran).",
            taille=9, italique=True)

    h(d, "Annexe B – Glossaire")
    tableau(d, ["Terme", "Définition"], [
        ["PTGE", "Projet de territoire pour la gestion de l'eau"],
        ["OUGC / AUP", "Organisme unique de gestion collective / autorisation unique pluriannuelle de prélèvement"],
        ["Volume prélevable", "Volume que l'agriculture peut prélever dans le milieu en période d'étiage"],
        ["V95", "Volume d'irrigation qui atteint 95 % du gain de rendement maximal"],
        ["Abaque", "Tableau (volume, rendement) par culture, région, sol, année type et stratégie d'irrigation"],
        ["PRA", "Petite région agricole"],
        ["Efficience", "Part du volume prélevé qui atteint la culture"],
        ["Valeur marginale de l'eau", "Gain net procuré par le dernier m³ utilisé (€/m³)"],
        ["EBE", "Excédent brut d'exploitation"],
        ["VA", "Valeur ajoutée : production moins consommations intermédiaires"],
        ["VAN", "Valeur actuelle nette : somme des flux futurs actualisés moins les investissements"],
        ["Référence (S0)", "Scénario sans PTGE : ce qui se passerait sans nouveau programme d'actions"],
        ["Non dominé", "Scénario qu'aucun autre ne surpasse sur tous les critères à la fois"],
        ["Collège", "Groupe d'acteurs de la concertation, avec ses propres priorités"],
        ["DOE", "Débit d'objectif d'étiage"],
        ["REUT", "Réutilisation des eaux usées traitées"],
        ["UTA", "Unité de travail annuel"],
    ], [3.6, 13.0], taille=9)

    sortie = os.path.join(ICI, "TERRITEAU_rapport_relecture.docx")
    try:
        d.save(sortie)
    except PermissionError:
        sortie = sortie.replace(".docx", "_" + dt.date.today().isoformat() + ".docx")
        d.save(sortie)
    print(sortie)


if __name__ == "__main__":
    main()
