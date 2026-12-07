# -*- coding: utf-8 -*-
"""Structure de l'espace Analyse calquée sur le guide INRAE (Loubier, Garin, Hassenforder, Lejars, 2019,
« Analyse économique et financière des PTGE à composante agricole », Irstea-Cirad UMR G-Eau, avec l'AEAG).

Sept sous-onglets : 0 Cadrage, 1 Année zéro, 2 Sans projet, 3 Avec projet, 4 Analyse économique et financière,
5 Autres effets, 6 Restitution. Chacun : ce que demande le guide (pages citées), les chiffres du PTGE, à compléter,
et les rubriques de l'application qui le traitent. Une valeur absente vaut None (« à renseigner »), jamais 0.
"""
from __future__ import annotations

import json
import os
from typing import Any, Dict, List, Optional

from . import financier as F, scenario as S
from .programme import deficit_reference

ICI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = "Guide INRAE 2019"

PHASES: List[Dict[str, Any]] = [
    {"num": 0, "id": "cadrage", "titre": "Cadrage", "partie": "Chapitre 1 et § 3.2",
     "question": "Que compare-t-on, sur quel territoire, avec qui, sur quelle durée ?",
     "recommandations": [
         ("Le périmètre combine bassin et ressource ; les acteurs pris en compte sont ceux directement impactés, indirectement impactés (filières) et les financeurs, y compris hors du territoire.", "p. 21"),
         ("On compare toujours les scénarios avec projet au scénario sans projet, jamais à la situation actuelle.", "p. 22"),
         ("L'année zéro est l'année de mise en œuvre du projet ; elle est la même pour tous les scénarios.", "p. 23"),
         ("Intérêt général : 40 à 50 ans, taux d'actualisation de 2,5 % ; acteurs privés : 15 à 20 ans, 6 à 10 %.", "p. 33-34, 73, 78"),
         ("L'analyse est proportionnée aux enjeux : actions irréversibles (stockage, transfert, infrastructures) = analyse approfondie ; exprimer le coût de l'étude en €/ha irrigué, c€/m³ et €/exploitation.", "p. 40-44"),
         ("Le changement climatique s'impose à tous les scénarios ; l'ignorer est une faute méthodologique grave.", "p. 27"),
     ],
     "rubriques": [("projet", {}, "Périmètre et acteurs"), ("donnees", {}, "Données et sources (import, formulaires Grist)"),
                   ("hypotheses", {"_ancre": "ref-cadre"}, "Durée, taux, horizon et cadre d'analyse")]},
    {"num": 1, "id": "annee_zero", "titre": "Année zéro", "partie": "§ 3.5.1, phase 1",
     "question": "À quoi ressemble le secteur agricole au départ de l'analyse ?",
     "recommandations": [
         ("Aucune dynamique propre au secteur agricole entre aujourd'hui et l'année zéro, sauf les efforts de réduction des prélèvements déjà engagés.", "p. 48-49"),
         ("Typologie des exploitations construite par requête au recensement agricole (SRISE), complétée par le RPG, l'OUGC, les redevances et les chambres d'agriculture ; paramètres discutés avec les acteurs.", "p. 49-51"),
         ("La typologie doit représenter une part suffisante de la surface irriguée et prendre en compte les exploitations les plus vulnérables.", "p. 51, 55"),
         ("Typologie pédoclimatique : classes de réserve utile × zones de déficit climatique de printemps et d'été.", "p. 51-54"),
         ("Croisement des typologies : effectifs par zone pédoclimatique, en contrôlant l'écart à la surface irriguée théorique.", "p. 55-56"),
         ("Caractériser les filières liées à l'irrigation : productions, opérateurs, circuits courts.", "p. 57"),
     ],
     "rubriques": [("carte", {}, "Carte du territoire (RPG, RA 2020, besoins)"), ("typologie", {}, "Typologie des exploitations"),
                   ("diagnostic", {}, "Diagnostic : dépendance à l'irrigation, filières")]},
    {"num": 2, "id": "sans_projet", "titre": "Sans projet", "partie": "§ 1.3 et § 3.5.2, phase 2",
     "question": "Que devient le territoire si l'on ne fait rien de plus ?",
     "recommandations": [
         ("Les évolutions réglementaires (volumes prélevables) sont intégrées au scénario sans projet ; le COPIL les fixe avec l'agence de l'eau et l'État.", "p. 23, 60"),
         ("Sans projet ne veut pas dire sans évolution : climat, prix, adaptation spontanée des exploitations.", "p. 24"),
         ("Enquêtes auprès des exploitations types (2 à 3 par type) : pratiques, formation du revenu, adaptation à une baisse des autorisations.", "p. 60-61"),
         ("Besoins en eau actuels et futurs, en années sèches, moyennes et humides ; volume reconstitué confronté aux volumes déclarés (redevances, OUGC).", "p. 62-63"),
         ("Modèles technico-économiques de simulation (plutôt que d'optimisation) pour chaque type.", "p. 63"),
         ("Filières : flux, enjeux liés à l'irrigation, volumes et valeurs, réintroduits dans le simulateur.", "p. 64-66"),
     ],
     "rubriques": [("hypotheses", {}, "Hypothèses et trajectoire tendancielle"), ("analyses", {"onglet": "hydrologie"}, "Besoins et volumes, déficit au point nodal"),
                   ("diagnostic", {}, "Exploitations fragilisées sans projet")]},
    {"num": 3, "id": "avec_projet", "titre": "Avec projet", "partie": "§ 1.4 et § 3.5.3, phase 3",
     "question": "Quels programmes d'actions compare-t-on, et combien coûtent-ils ?",
     "recommandations": [
         ("Scénarios de changement minimal (actions « classiques ») et de changement maximal (futur souhaité, backcasting) ; prévoir un marché à options selon leur nombre.", "p. 25-26"),
         ("Dimensionner et localiser chaque action : quelles exploitations, quel volume.", "p. 68"),
         ("Coûts : investissement, fonctionnement, personnel, animation, durée de vie et renouvellement, part subventionnée.", "p. 68"),
         ("Ni valeur résiduelle, ni coût de démantèlement ; majorer les investissements pour la séquence éviter-réduire-compenser (ERC), avec un test de sensibilité.", "p. 68-70"),
         ("Gestionnaire d'ouvrage neutre : sa part de financement est imputée à l'usager (pas de double compte).", "p. 70"),
         ("Bénéficiaires identifiés et simulés sur les exploitations types ; effets sur les filières (produit brut, valeur ajoutée, emplois).", "p. 71-72"),
     ],
     "rubriques": [("scenarios", {}, "Examiner les scénarios"), ("leviers", {}, "Catalogue des leviers : coûts et effets")]},
    {"num": 4, "id": "economique", "titre": "Analyse économique et financière", "court": "Économie et finances", "partie": "Chapitre 2 et § 3.5.4, phase 4",
     "question": "Le projet crée-t-il plus de richesse qu'il n'en coûte, et pour qui ?",
     "recommandations": [
         ("Analyse économique (intérêt général) : VAN des différentiels de valeur ajoutée, subventions exclues (transferts), sur 40-50 ans à 2,5 %.", "p. 33, 73-77"),
         ("Pas d'inflation générale ; seulement les hausses relatives (énergie +2 à 3 %/an).", "p. 73"),
         ("VAN détaillée par acteur, par action et par secteur ; une action à VAN négative est à retirer du programme.", "p. 73, 77"),
         ("Analyse financière (chaque acteur) : flux net de trésorerie actualisé sur 15-20 ans à 6-10 %, ou TRI, ou temps de retour.", "p. 34, 78"),
         ("Croiser les deux : réalisable, à aider, à dissuader, non réalisable.", "p. 31-32"),
         ("Récupération des coûts des ouvrages (fonctionnement ; amortissement de la part non subventionnée).", "p. 35-36"),
         ("Risques : scénarios optimiste, moyen, pessimiste ; sensibilité (prix −20 %…) ; Monte-Carlo.", "p. 79"),
     ],
     "rubriques": [("analyses", {"onglet": "financier"}, "VAN, financements et coût-efficacité"), ("analyses", {"onglet": "exploitations"}, "Revenu des exploitations"),
                   ("analyses", {"onglet": "territoire"}, "Filières et économie territoriale"), ("analyses", {"onglet": "hydrologie"}, "Volumes prélevables respectés ?"),
                   ("analyses", {"onglet": "sensibilite"}, "Sensibilité et robustesse")]},
    {"num": 5, "id": "autres_effets", "titre": "Autres effets", "partie": "Chapitre 4",
     "question": "Que la VAN ne dit-elle pas ?",
     "recommandations": [
         ("Autres secteurs (eau potable, hydroélectricité, tourisme…), attractivité et emplois induits.", "p. 81"),
         ("Effets environnementaux : surplus de débit d'étiage par rapport au scénario sans projet ; qualité de l'eau, sols, biodiversité ; volumes d'intrants.", "p. 82-83"),
         ("Coût d'évitement ou de remplacement sur les zones à fort enjeu ; coût d'opportunité de l'eau.", "p. 83"),
         ("Effets sociaux : équité, cohésion du territoire, tensions.", "p. 84"),
         ("Grille multicritère pondérée par les parties prenantes ou le COPIL.", "p. 81, 84"),
     ],
     "rubriques": [("analyses", {"onglet": "amc"}, "Multicritère et répartition des effets"), ("analyses", {"onglet": "hydrologie"}, "Déficit d'étiage")]},
    {"num": 6, "id": "restitution", "titre": "Restitution", "partie": "§ 3.5.5, phase 5",
     "question": "Comment rendre les résultats compréhensibles et discutables ?",
     "recommandations": [
         ("Paramètres et hypothèses avec leur date de validation et les acteurs qui les ont validés ; origine des données.", "p. 79"),
         ("Liste exhaustive des actions évaluées, y compris celles écartées et pourquoi ; description du scénario sans projet.", "p. 80"),
         ("VAN par catégorie d'acteurs et par secteur ; conditions pour que chaque FNTA soit positif ; analyses de sensibilité.", "p. 80"),
         ("Effets non monétarisés : emplois, vulnérabilité, intrants, filières locales, circuits courts.", "p. 80"),
         ("Restitution avec tous les acteurs, les financeurs, la DDT(M) et la DREAL.", "p. 80"),
     ],
     "rubriques": [("rapport", {}, "Synthèse et rapport technique"), ("export", {}, "Export Excel (formules)")]},
]

# Page de l'application -> sous-onglet (pour la navigation)
PAGE_PHASE = {"projet": 0, "donnees": 0, "carte": 1, "typologie": 1, "diagnostic": 1, "hypotheses": 2,
              "leviers": 3, "scenarios": 3, "examen_scenario": 3, "analyses": 4, "rapport": 6}


for _p in PHASES:
    _p.setdefault("court", _p["titre"])


def phase_de_page(page: str, onglet: Optional[str] = None) -> Optional[int]:
    if page == "analyses" and onglet == "amc":
        return 5
    if page == "phase":
        return None
    return PAGE_PHASE.get(page)


def _m(v):
    return None if v is None else v / 1e6


def _si_theorique(pid: str) -> Optional[float]:
    f = os.path.join(ICI, "donnees", "ra2020", pid + "_irrigation.json")
    if not os.path.isfile(f):
        return None
    with open(f, encoding="utf-8") as h:
        x = json.load(h)
    return sum((c.get("irr_ha_est") or 0) for c in x.get("communes", {}).values()) or None


IRREVERSIBLES = ("retenue", "reut")       # stockage, substitution de ressource : actions quasi irréversibles (p. 40)


def fr(v, d=0, signe=False) -> Optional[str]:
    if v is None:
        return None
    s = f"{v:+,.{d}f}" if signe else f"{v:,.{d}f}"
    return s.replace(",", " ").replace(".", ",").replace("-", "−")


def pct(v, d=0) -> Optional[str]:
    return None if v is None else fr(v * 100, d) + " %"


def _json(chemin: str) -> Optional[Dict[str, Any]]:
    f = os.path.join(ICI, "donnees", *chemin.split("/"))
    if not os.path.isfile(f):
        return None
    with open(f, encoding="utf-8") as h:
        return json.load(h)


# --- Partie 0 : proportionnalité (guide p. 40-44) ---------------------------------------------------
SEUILS_RMC = [(1e6, "pas d'analyse économique exigée"), (10e6, "analyse simplifiée"), (float("inf"), "analyse approfondie")]
REPERES_COUT_ETUDE = "repère du guide : une étude de 200 k€ représente environ 10 €/ha irrigué, 0,7 c€/m³ et 400 €/exploitation (p. 40-41)"


def proportionnalite(data, etat, calc, sc_irr) -> Dict[str, Any]:
    act = calc["actuel"]["annees"]["mediane"]
    si = sum(ty["n"] * sum(l["ha"] for l in ty["lignes"] if l["irrigue"]) for ty in act["types"].values())
    n_irr = sum(ty["n"] for ty in act["types"].values() if any(l["irrigue"] for l in ty["lignes"]))
    vol = calc["actuel"]["esp"]["preleve_agri"]
    ce = etat.get("cout_etude")
    montants = {sid: (ev or {}).get("capex") for sid, ev in calc["ev"].items() if ev}
    m_max = max([v for v in montants.values() if v] or [0])
    niveau = next(lib for s, lib in SEUILS_RMC if m_max < s)
    return {"titre": "Proportionnalité de l'analyse", "lignes": [
        ("Scénarios avec actions quasi irréversibles (stockage, substitution)", ", ".join(sc_irr) or "aucun", "", None,
         "analyse approfondie recommandée" if sc_irr else None),
        ("Montant d'investissement du scénario le plus coûteux", _m(m_max) or None, "M€", 1,
         f"seuils de l'agence Rhône-Méditerranée-Corse : moins de 1 M€, 1 à 10 M€, plus de 10 M€ → {niveau}"),
        ("Coût de l'étude économique", ce, "€", 0, None if ce else "à saisir ci-dessous"),
        ("… par hectare irrigué", ce / si if ce and si else None, "€/ha", 1, REPERES_COUT_ETUDE),
        ("… par m³ prélevé en un an", ce / vol * 100 if ce and vol else None, "c€/m³", 2, None),
        ("… par exploitation irrigante", ce / n_irr if ce and n_irr else None, "€", 0, None),
    ]}


# --- Partie 1 : représentativité de la typologie et déficit climatique par sous-bassin (p. 51-56) -----
def representativite(data) -> Dict[str, Any]:
    pid = data.get("id", "")
    ra = (_json(f"ra2020/{pid}_irrigation.json") or {}).get("sous_bassins", {})
    cw = (_json(f"cropwat/{pid}_besoins.json") or {}).get("sous_bassins", {})
    rangs = []
    for sb in data["territoire"].get("sous_bassins", []):
        si_t = sum(t["nombre"] * sum(t["irrigue"].values()) * (t.get("sous_bassins") or {}).get(sb["id"], 0) for t in data["types"])
        si_th = sum((ra.get(c) or {}).get("irr_ha_est") or 0 for c in sb.get("codes", [])) or None
        vol = sum(((cw.get(c) or {}).get("volume_m3") or {}).get("mediane") or 0 for c in sb.get("codes", []))
        mm = vol / si_th / 10 if si_th and vol else None
        classe = None if mm is None else f"{int(mm // 30) * 30}-{int(mm // 30) * 30 + 30} mm"
        rangs.append([sb["nom"], fr(si_t), fr(si_th), pct(si_t / si_th) if si_th else None, fr(mm), classe])
    return {"titre": "Représentativité et déficit climatique d'été par sous-bassin", "grille": {
        "entetes": [("Sous-bassin", False), ("Irrigué, types (ha)", True), ("Irrigué, RA 2020 (ha)", True),
                    ("Représentativité", True), ("Besoin d'été (mm)", True), ("Classe de déficit", False)],
        "rangs": rangs},
        "note": "Surface théorique : recensement agricole 2020 par commune, secret statistique imputé. Besoin d'été : bilan CropWat "
                "(ETc − pluie efficace) des cultures irriguées, médiane de 20 ans, ramené à la surface irriguée théorique. "
                "Le guide croise ces classes avec la réserve utile des sols ; le déficit de printemps reste à calculer."}


# --- Partie 1 : comptes des exploitations types au format de l'annexe 5 (p. 116-120) ---------------------
LIGNES_ANNEXE5 = [("produit_ventes", "Produit brut (cultures et atelier)"), ("charges_ope", "− Charges opérationnelles hors eau"),
                  ("eau_variable", "− Irrigation volumétrique (énergie, redevance, tarifs)"), ("part_fixe", "− Irrigation forfaitaire (part fixe ASA)"),
                  ("atelier_charges", "− Charges de l'atelier d'élevage"), ("marge_brute", "= Marge brute"),
                  ("charges_structure", "− Charges de structure"), ("aides", "+ Aides PAC"), ("ebe", "= Excédent brut d'exploitation"),
                  ("annuites", "− Annuités d'emprunt"), ("revenu", "= Revenu disponible"),
                  ("structure_non_ci", "Charges de structure hors consommations intermédiaires (fermage, charges sociales, personnel)"),
                  ("va_additive", "Valeur ajoutée = EBE − aides + charges hors CI"), ("va", "Valeur ajoutée = production − consommations intermédiaires")]


def comptes_annexe5(data, calc) -> Dict[str, Any]:
    types = calc["actuel"]["annees"]["mediane"]["types"]
    cr = {tid: F.compte_resultat(x, next(t for t in data["types"] if t["id"] == tid), calc["ctx"]["part_ci_structure"]) for tid, x in types.items()}
    rangs = [[lib] + [fr(cr[tid][cle]) for tid in types] for cle, lib in LIGNES_ANNEXE5]
    return {"titre": "Comptes des exploitations types au format de l'annexe 5 (€ par exploitation, année médiane actuelle)", "grille": {
        "entetes": [("Solde", False)] + [(x["court"], True) for x in types.values()], "rangs": rangs},
        "note": "Cascade des soldes intermédiaires de gestion de l'annexe 5. Charges et aides : RICA grandes cultures Occitanie par type ; "
                "coût de l'eau selon la source de chaque type (méthode app_cout_irrigation_v3 : énergie, redevance par catégorie, tarifs). "
                "Les deux calculs de la valeur ajoutée coïncident. Les annuités du RICA tiennent lieu d'amortissements et de frais financiers."}


# --- Partie 2 : volume reconstitué confronté aux volumes déclarés (p. 62-63) ---------------------------
def volumes_bnpe(data, calc) -> Dict[str, Any]:
    sbs = calc["actuel"]["annees"]["mediane"].get("sous_bassins", {})
    rangs, tm, tb = [], 0.0, 0.0
    for sb in data["territoire"].get("sous_bassins", []):
        m = (sbs.get(sb["id"]) or {}).get("preleve")
        b = sb.get("irrigation_bnpe_2018_mm3")
        mm3 = m / 1e6 if m is not None else None
        tm += mm3 or 0
        tb += b or 0
        rangs.append([sb["nom"], fr(mm3, 1), fr(b, 1), pct((mm3 - b) / b) if b and mm3 is not None else None])
    rangs.append(["Total", fr(tm, 1), fr(tb, 1), pct((tm - tb) / tb) if tb else None])
    return {"titre": "Volume reconstitué et volume déclaré par sous-bassin", "grille": {
        "entetes": [("Sous-bassin", False), ("Prélevé modélisé (Mm³)", True), ("Déclaré BNPE 2018 (Mm³)", True), ("Écart", True)],
        "rangs": rangs},
        "note": "Prélevé modélisé : année médiane actuelle. BNPE : prélèvements déclarés pour les redevances. Un écart de plus de 20 % appelle une vérification des surfaces, "
                "des doses ou des déclarations (guide p. 62-63). 2018 n'est pas une année médiane."}


# --- Partie 4 : récupération des coûts (§ 2.4, p. 35-36) --------------------------------------------
def recuperation(calc, ids, noms) -> Dict[str, Any]:
    rangs = []
    for sid in ids:
        for lid, r in ((calc["ev"][sid] or {}).get("recuperation") or {}).items():
            rangs.append([f"{sid} {noms.get(sid, '')}", r["libelle"], fr(r["tarif"], 3), fr(_m(r["recettes"]), 2), fr(_m(r["om"]), 2),
                          fr(_m(r["ccf_non_subventionnee"]), 2), pct(r["taux_fonctionnement"]), pct(r["taux_complet"]),
                          fr(r["tarif_equilibre_complet"], 3)])
    return {"titre": "Récupération des coûts des ouvrages", "grille": {
        "entetes": [("Scénario", False), ("Ouvrage", False), ("Tarif (€/m³)", True), ("Recettes des usagers (M€/an)", True),
                    ("Coûts d'exploitation (M€/an)", True), ("Charges financières et CCF de la part non subventionnée (M€/an)", True),
                    ("Taux 1 : fonctionnement", True), ("Taux 2 : fonctionnement et amortissement", True), ("Tarif d'équilibre, taux 2 (€/m³)", True)],
        "rangs": rangs},
        "note": "Formules de la note AFB-AEAG-AERMC de septembre 2018 reprises par le guide (p. 35) : taux 1 = recettes / coûts "
                "d'exploitation ; taux 2 = recettes / (coûts d'exploitation + charges financières + consommation de capital fixe de la "
                "part non subventionnée), cette dernière calculée comme l'annuité de la part non subventionnée au taux d'actualisation "
                "collectif. Le taux prescrit par l'instruction du Gouvernement est de 100 % ; en dessous, voir la page 35 du guide."
                if rangs else "Aucun scénario ne comporte d'ouvrage dont les usagers paient l'eau (retenue, réutilisation)."}


# --- Partie 5 : intrants (p. 82-83) ----------------------------------------------------------------
def depense_phyto(res) -> float:
    tot = 0.0
    for ty in res["annees"]["mediane"]["types"].values():
        for l in ty["lignes"]:
            d = F.detail_charges_ope(l["culture"], l["charges_ope"] / l["ha"] if l["ha"] else 0.0)
            if d:
                tot += d[2] * l["ha"] * ty["n"]
    return tot


def intrants(data, calc, ids, noms) -> Dict[str, Any]:
    p0 = depense_phyto(calc["res"]["S0"])
    rangs = []
    for sid in ids:
        p = depense_phyto(calc["res"][sid])
        rangs.append([f"{sid} {noms.get(sid, '')}", fr(_m(p), 2), fr(_m(p - p0), 2, True) if sid != "S0" else "", pct((p - p0) / p0) if p0 and sid != "S0" else ""])
    return {"titre": "Produits phytosanitaires (dépenses estimées)", "grille": {
        "entetes": [("Scénario", False), ("Dépenses (M€/an)", True), ("Écart à la référence (M€/an)", True), ("Écart", True)], "rangs": rangs},
        "note": "Charges opérationnelles du RICA réparties selon la structure indicative de l'annexe 5 du guide (phytosanitaires : "
                "14 à 21 % selon la culture). Indicateur de pression, à remplacer par l'IFT ou les ventes BNVD si elles sont disponibles."}


# --- Partie 6 : actions écartées, FNTA, validation des hypothèses (p. 79-80) ---------------------------
def actions_ecartees(data, etat) -> Dict[str, Any]:
    rangs = [[a.get("action"), a.get("motif"), a.get("date") or ""] for a in etat.get("actions_ecartees") or []]
    utilises = {lid for s in etat["scenarios"] for lid in (s.get("leviers") or {})}
    for s in etat["scenarios"]:
        for a in ((s.get("programme") or {}).get("actions") or []):
            if a.get("levier"):
                utilises.add(a["levier"])
    for l in data["leviers"]:
        if l["id"] not in utilises:
            rangs.append([f"Levier « {l['libelle']} »", "jamais retenu dans un scénario : motif à préciser", ""])
    prog = next((s.get("programme") for s in etat["scenarios"] if s.get("origine") == "programme"), None)
    for a in (prog or {}).get("actions", []):
        if a.get("avancement") in ("piste à instruire", "abandonné", "abandonnée"):
            rangs.append([f"{a['code']} {a['intitule']}", f"programme : {a['avancement']}", ""])
    return {"titre": "Actions écartées ou non retenues", "grille": {
        "entetes": [("Action", False), ("Motif", False), ("Date", False)], "rangs": rangs},
        "note": "Le guide demande la liste exhaustive des actions évaluées, y compris celles écartées et pourquoi (p. 80). "
                "Ajoutez une action et son motif avec le formulaire ci-dessous.", "formulaire": "actions_ecartees"}


def conditions_fnta(calc, ids, noms) -> Dict[str, Any]:
    rangs = []
    for sid in ids:
        ev = calc["ev"][sid] or {}
        rt = calc["res"][sid]["couts"].get("retenue") or {}
        ae = ev.get("aide_equilibre_irrigants")
        cond = ("positif sans aide supplémentaire" if (ev.get("van_privee") or 0) >= 0 else
                f"aide de {pct(ae)} des investissements des exploitants" if ae is not None else
                "aucune aide à l'investissement ne suffit : gains annuels négatifs")
        rangs.append([f"{sid} {noms.get(sid, '')}", fr(_m(ev.get("van_privee")), 1), cond,
                      fr(rt.get("tarif_equilibre_complet"), 3) if rt.get("tarif_equilibre_complet") else ""])
    return {"titre": "Conditions pour un flux net de trésorerie actualisé positif", "grille": {
        "entetes": [("Scénario", False), ("FNTA des irrigants (M€)", True), ("Condition pour qu'il soit positif", False),
                    ("Tarif d'équilibre de la retenue (€/m³)", True)], "rangs": rangs},
        "note": "Taux d'aide uniforme sur les investissements portés par les exploitants qui annule leur FNTA (guide p. 80). "
                "Les autres acteurs (gestionnaire, financeurs, filières) : voir la matrice par acteur de chaque fiche de scénario."}


def validation_hypotheses(data, etat) -> Dict[str, Any]:
    reg = etat.get("hypotheses_registre") or {}
    lib = {h["cle"]: h.get("libelle", h["cle"]) for h in data["hypotheses"]}
    from .textes import ETATS_HYPOTHESE
    ordre = {k: i for i, k in enumerate(ETATS_HYPOTHESE)}
    rangs = [[lib.get(k, k), ETATS_HYPOTHESE.get(v.get("etat"), (v.get("etat") or "",))[0], v.get("instance") or None, v.get("date") or None]
             for k, v in sorted(reg.items(), key=lambda kv: (ordre.get(kv[1].get("etat"), 9), lib.get(kv[0], kv[0])))]
    return {"titre": "Validation des hypothèses (date et instance)", "grille": {
        "entetes": [("Hypothèse", False), ("État", False), ("Instance", False), ("Date", False)], "rangs": rangs},
        "note": "Reprises telles quelles dans le rapport technique. Les hypothèses sans instance ni date sont à faire valider."}


def chiffres(n: int, data: Dict[str, Any], etat: Dict[str, Any], calc: Dict[str, Any], ref: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Groupes de chiffres du PTGE pour le sous-onglet n : [{titre, lignes: [(libellé, valeur, unité, décimales, note)]}]."""
    ctx = calc["ctx"]
    act, s0 = calc["actuel"], calc["res"]["S0"]
    t = data["territoire"]
    noms = {s["id"]: s["nom"] for s in etat["scenarios"]}
    ids = [s["id"] for s in etat["scenarios"] if s["id"] != "S0" and s["id"] in calc["res"]]
    if n == 0:
        sc_irr = [sid for sid in ids for s in etat["scenarios"] if s["id"] == sid and any(k in IRREVERSIBLES for k in s.get("leviers", {}))]
        prog = next((s for s in etat["scenarios"] if s.get("origine") == "programme"), None)
        return [
            {"titre": "Territoire et acteurs", "lignes": [
                ("Surface du périmètre", ref.get("surface_km2"), "km²", 0, None),
                ("Communes", ref.get("n_communes"), "", 0, None),
                ("Sous-bassins", ref.get("n_sous_bassins") or None, "", 0, None),
                ("Acteurs directement impactés : exploitations agricoles", ref.get("n_exploitations") or None, "", 0, f"{ref.get('n_types')} types"),
                ("Acteurs indirectement impactés : filières", ref.get("n_filieres") or None, "", 0, None),
                ("Gestionnaires collectifs (OUGC)", ref.get("n_ougc") or None, "", 0, "; ".join(ref.get("ougc") or [])),
                ("Financeurs", len({f for s in [prog] if s for f in (s.get("financeurs") or [])}) or None, "", 0, "lus dans le programme d'actions (Grist)"),
            ]},
            {"titre": "Règles de calcul", "lignes": [
                ("Année zéro", ctx["annee_zero"], "", None, "paramétrable par PTGE (formulaire ci-dessous)"),
                ("Durée d'analyse, intérêt général", ctx["duree_analyse"], "ans", 0, "guide : 40 à 50 ans"),
                ("Taux d'actualisation, intérêt général", ctx["taux_actualisation_collectif"] * 100, "%", 1, "guide : 2,5 %"),
                ("Durée d'analyse, acteurs privés", ctx["duree_analyse_privee"], "ans", 0, "guide : 15 à 20 ans"),
                ("Taux d'actualisation, acteurs privés", ctx["taux_actualisation_prive"] * 100, "%", 1, "guide : 6 à 10 %"),
                ("Horizon de la référence", etat["reference"]["horizon"], "", None, None),
                ("Trajectoire climatique", next((x["libelle"] for x in data["trajectoires_climat"] if x["id"] == etat["reference"]["climat"]), None), "", None, None),
            ]},
            proportionnalite(data, etat, calc, sc_irr),
        ]
    if n == 1:
        a = act["annees"]["mediane"]
        si = sum(ty["n"] * sum(l["ha"] for l in ty["lignes"] if l["irrigue"]) for ty in a["types"].values())
        sau = sum(ty["n"] * sum(l["ha"] for l in ty["lignes"]) for ty in a["types"].values())
        si_th = _si_theorique(data.get("id", ""))
        sols = sorted({ty.get("sol") for ty in data["types"] if ty.get("sol")})
        pra = sorted({str(ty.get("pra")) for ty in data["types"] if ty.get("pra")})
        return [
            {"titre": "Typologie des exploitations", "lignes": [
                ("Types d'exploitation", len(data["types"]), "", 0, {"propose": "proposée, à valider en atelier", "valide": "validée"}.get(ref.get("statut_typologie"), ref.get("statut_typologie"))),
                ("Exploitations représentées", ref.get("n_exploitations"), "", 0, None),
                ("SAU des types", sau, "ha", 0, None),
                ("Surface irriguée des types", si, "ha", 0, None),
                ("Surface irriguée théorique (RA 2020 × RPG)", si_th, "ha", 0, "estimation à remplacer par la requête SRISE"),
                ("Représentativité (surface irriguée des types / théorique)", si / si_th * 100 if si_th else None, "%", 0, "guide : part suffisante, écart contrôlé"),
            ]},
            {"titre": "Typologie pédoclimatique", "lignes": [
                ("Classes de sol utilisées", ", ".join(sols) or None, "", None, None),
                ("Petites régions agricoles (climat)", ", ".join(pra) or None, "", None, None),
            ]},
            representativite(data),
            comptes_annexe5(data, calc),
            {"titre": "Situation de départ", "lignes": [
                ("Volume prélevé par l'irrigation", _m(act["esp"]["preleve_agri"]), "Mm³/an", 1, None),
                ("Valeur ajoutée agricole", _m(act["esp"]["va"]), "M€/an", 1, None),
                ("Valeur ajoutée des filières liées", _m(act["esp"]["va_filieres"]), "M€/an", 1, None),
                ("Emplois agricoles et des filières", act["esp"]["emplois_agri"] + act["esp"]["emplois_filieres"], "emplois", 0, None),
                ("Exploitations sous le seuil de revenu", act["esp"]["nb_sous_seuil"], "", 0, None),
            ]},
        ]
    if n == 2:
        pn = data.get("point_nodal")
        hist = deficit_reference(pn, 0.0, {}) if pn else None
        p0 = s0.get("point_nodal")
        h = etat["reference"]["horizon"]
        return [
            {"titre": "Réglementation et climat", "lignes": [
                ("Volume prélevable actuel (irrigation)", t.get("volume_prelevable_actuel_mm3") or ref.get("volume_prelevable_mm3"), "Mm³", 1, None),
                ("Baisse réglementaire intégrée", t.get("reduction_reglementaire_pct"), "%", 1, "volumes prélevables"),
                ("Trajectoire climatique", next((x["libelle"] for x in data["trajectoires_climat"] if x["id"] == etat["reference"]["climat"]), None), "", None, None),
                ("Adaptation spontanée des exploitations", {"aucune": "aucune", "moderee": "modérée", "forte": "forte"}.get(etat["reference"].get("adaptation"), etat["reference"].get("adaptation")), "", None, None),
            ]},
            {"titre": f"Aujourd'hui → sans projet en {h}", "comparaison": True, "lignes": [
                ("Besoin des cultures, année sèche 1 sur 5", (_m(act["annees"]["seche5"]["hydro"]["besoin_v95"]), _m(s0["annees"]["seche5"]["hydro"]["besoin_v95"])), "Mm³", 1, None),
                ("Prélevé par l'irrigation, année sèche 1 sur 5", (_m(act["annees"]["seche5"]["hydro"]["preleve_agri"]), _m(s0["annees"]["seche5"]["hydro"]["preleve_agri"])), "Mm³", 1, None),
                ("Déficit au point nodal (1 année sur 5)", (_m(hist["valeur"]) if hist else None, _m(p0["deficit"]) if p0 else None), "Mm³", 1, "historique → projeté"),
                ("Valeur ajoutée agricole", (_m(act["esp"]["va"]), _m(s0["esp"]["va"])), "M€/an", 1, None),
                ("Valeur ajoutée des filières", (_m(act["esp"]["va_filieres"]), _m(s0["esp"]["va_filieres"])), "M€/an", 1, None),
                ("Emplois agricoles et des filières", (act["esp"]["emplois_agri"] + act["esp"]["emplois_filieres"], s0["esp"]["emplois_agri"] + s0["esp"]["emplois_filieres"]), "emplois", 0, None),
                ("Exploitations sous le seuil de revenu", (act["esp"]["nb_sous_seuil"], s0["esp"]["nb_sous_seuil"]), "", 0, None),
            ]},
            volumes_bnpe(data, calc),
        ]
    if n == 3:
        lignes = []
        for sid in ids:
            ev = calc["ev"][sid] or {}
            s = next(x for x in etat["scenarios"] if x["id"] == sid)
            lignes.append({"id": sid, "nom": noms.get(sid), "origine": s.get("origine"), "statut": s.get("statut"),
                           "n_leviers": len(s.get("leviers", {})) or len((s.get("programme") or {}).get("actions", [])),
                           "capex": _m(ev.get("capex")), "aides": _m(ev.get("aides")), "om": _m(ev.get("om")),
                           "cout_public": _m(ev.get("cout_public")), "vol": _m(ev.get("vol_gagne")), "erc": _m(ev.get("erc"))})
        return [{"titre": "Scénarios avec projet et leurs coûts", "tableau": lignes, "erc_pct": ctx["majoration_erc"] * 100}]
    if n == 4:
        lignes = []
        for sid in ids:
            ev = calc["ev"][sid] or {}
            ve, vp = ev.get("van_eco"), ev.get("van_privee")
            cas = None if ve is None or vp is None else (1 if ve >= 0 and vp >= 0 else 2 if ve >= 0 else 3 if vp >= 0 else 4)
            pn = calc["res"][sid].get("point_nodal")
            lignes.append({"id": sid, "nom": noms.get(sid), "van_eco": _m(ve), "van_privee": _m(vp), "cas": cas,
                           "cout_m3": (ev["cout_public"] / ev["vol_gagne"] / ctx["duree_analyse"]) if ev.get("vol_gagne") else None,
                           "deficit": _m(pn["deficit"]) if pn else None, "respect": pn["respect"] if pn else None,
                           "tri_eco": ev.get("tri_eco"), "retour_eco": ev.get("retour_eco"), "tri_prive": ev.get("tri_prive"),
                           "retour_prive": ev.get("retour_prive"), "aide_eq": ev.get("aide_equilibre_irrigants")})
        return [{"titre": "Résultats par scénario", "tableau_eco": lignes}, recuperation(calc, ids, noms)]
    if n == 5:
        lignes = []
        for sid in ["S0"] + ids:
            v = calc["amc"]["valeurs"][sid]
            pn = calc["res"][sid].get("point_nodal")
            lignes.append({"id": sid, "nom": noms.get(sid), "emplois": v.get("emplois"), "equite": v.get("equite"),
                           "deficit": _m(pn["deficit"]) if pn else None, "consommation": v.get("consommation"),
                           "sous_seuil": v.get("sous_seuil")})
        rob = calc["amc"]["robustesse"]
        copil = calc["amc"]["classements"].get("copil")
        return [{"titre": "Effets non monétarisés par scénario", "tableau_amc": lignes,
                 "robustesse": ", ".join(f"{k} premier pour {v} collège(s)" for k, v in rob.items() if v) or None,
                 "copil": " > ".join(copil["ordre"]) if copil else None},
                intrants(data, calc, ["S0"] + ids, noms)]
    if n == 6:
        return [actions_ecartees(data, etat), conditions_fnta(calc, ids, noms), validation_hypotheses(data, etat)]
    return []


def a_completer(n: int, data: Dict[str, Any], etat: Dict[str, Any], calc: Dict[str, Any], ref: Dict[str, Any]) -> List[str]:
    """Ce que le guide demande et que TERRITEAU ne fournit pas encore pour ce sous-onglet (honnêteté sur les limites)."""
    out = {
        0: ["Liste nominative des acteurs par catégorie (impactés directs, indirects, financeurs)"],
        1: ["Requête SRISE/DRAAF au recensement agricole pour la typologie",
            "Effectifs des types par zone pédoclimatique (réserve utile × déficit) : la répartition des types par sous-bassin en tient lieu",
            "Déficit climatique de printemps (le déficit d'été est calculé par sous-bassin)"],
        2: ["Résultats d'enquêtes auprès des exploitations types (2 à 3 par type)",
            "Volumes déclarés à l'OUGC et volumes des redevances (la BNPE 2018 est utilisée)",
            "Hypothèses basse, moyenne et haute de prélèvements"],
        3: ["Typologie des actions techniquement proches (réserves) et marché à options",
            "Majoration ERC à arrêter avec l'État et l'agence de l'eau (valeur provisoire)"],
        4: ["VAN par secteur (eau potable, hydroélectricité, tourisme) : lots 4 et 6",
            "Corrélations entre hypothèses dans le Monte-Carlo (tirages indépendants)",
            "Hausse relative des prix de l'énergie (+2 à 3 %/an) dans la chronique"],
        5: ["Effets sur les autres usages (lot 6) et coût d'opportunité hydroélectrique (lot 4)",
            "Indicateur de fréquence de traitement (IFT) à la place des dépenses phytosanitaires"],
        6: ["Restitution avec les financeurs, la DDT(M) et la DREAL : à inscrire dans Animation"],
    }[n]
    if n == 0 and not etat.get("cout_etude"):
        out.insert(0, "Coût de l'étude économique (à saisir ci-dessous)")
    if n == 2 and not data.get("point_nodal"):
        out.insert(0, "Point nodal, DOE et bilan hydrologique (PGE, étude HMUC)")
    if n == 5 and not etat.get("poids_copil"):
        out.insert(0, "Pondération des critères par le COPIL (formulaire ci-dessous)")
    return out


# ---------------------------------------------------------------------------------------------
# Fiche d'examen d'un scénario (partie 3 → 4) et résultats écrits dans Grist
# ---------------------------------------------------------------------------------------------
def examen(sid: str, data, etat, calc) -> Dict[str, Any]:
    """Coûts et bénéfices d'un scénario face à la référence, au format du guide (p. 68-80)."""
    if sid == "S0" or not calc["ev"].get(sid):
        return {}
    ev, r = calc["ev"][sid], calc["res"][sid]
    ctx = calc["ctx"]
    couts = [{"libelle": ctx["leviers"].get(lid, {}).get("libelle", "Actions du programme non traduites" if lid == "programme" else lid),
              "porteur": c["porteur"], "capex": c["capex"], "aide": c["aide_capex"], "erc": c.get("erc", 0.0), "om": c["om"],
              "aide_om": c.get("aide_om", 0.0), "duree": c["duree"]} for lid, c in r["couts"]["par_levier"].items()]
    d = ev["delta"]
    benef = [("Valeur ajoutée agricole", d["va"]), ("Valeur ajoutée des filières", d["va_filieres"]),
             ("Transferts liés à l'eau (tarifs et redevances payés par les irrigants)", d["eau_transfert"]),
             ("Fonctionnement des ouvrages (gestionnaire neutre, p. 70)", -r["couts"]["om_ouvrages"]),
             ("= Flux économique annuel à l'horizon", ev["flux_eco"]),
             ("Excédent brut d'exploitation des irrigants", ev["delta_ebe_irrigants"]),
             ("Emplois induits (tertiaire, hors VAN économique)", d["tertiaire"])]
    ve, vp = ev["van_eco"], ev["van_privee"]
    cas = 1 if ve >= 0 and vp >= 0 else 2 if ve >= 0 else 3 if vp >= 0 else 4
    ch = ev.get("chronique") or {}
    return {"couts": couts, "benefices": benef, "cas": cas, "ev": ev, "chronique": ch,
            "ancres": ch.get("ancres") or [], "annee_zero": ctx["annee_zero"]}


def resultats_grist(sid: str, calc) -> List[tuple]:
    """Indicateurs écrits dans la table Resultats : codes du catalogue national Indicateurs (catalogues.py)."""
    r, ev = calc["res"][sid], calc["ev"].get(sid) or {}
    pn = r.get("point_nodal")
    out = [("van_collectivite", _m(ev.get("van_eco")), "M€", "bassin"), ("van_financiere", _m(ev.get("van_privee")), "M€", "bassin"),
           ("volume_preleve_irrigation", _m(r["esp"]["preleve_agri"]), "Mm³", "bassin"),
           ("deficit_doe", _m(pn["deficit"]) if pn else None, "Mm³", pn["point"] if pn else "")]
    from .amc import CRITERES
    v = calc["amc"]["valeurs"].get(sid) or {}
    out += [(cid, v.get(cid), unite, "bassin") for cid, _lib, _sens, unite in CRITERES]
    return out