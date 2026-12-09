# -*- coding: utf-8 -*-
"""
Catalogue national des types d'actions d'un PTGE (09/12/2026)
=============================================================
Copie locale de la table Grist nationale ``Catalogue_actions`` (source de vérité une fois importée ; lue par l'application,
cette liste sert de secours hors connexion et pour l'import initial : ``python -m referentiel_grist.construire --catalogues``).

Chaque type d'action : domaine, nature, usage, levier simulé par TERRITEAU (s'il existe), effets attendus en clair,
bénéfices non marchands (à noter plus tard dans l'analyse multicritère), financeurs et dispositifs habituels.
Les valeurs chiffrées (coûts, économies d'eau) ne sont pas ici : elles viennent du levier (référentiel national, valeurs
locales) ou de l'action du programme local. Statut : « à vérifier » (première version tirée du PTGA Garonne Amont 2020
et des leviers du moteur).

``RATTACHEMENT`` relie les fiches-actions d'un programme local à un type du catalogue.
"""
from __future__ import annotations

from typing import Dict, List

_AE = "Agence de l'eau"
TYPES: List[Dict[str, str]] = [
    # --- eau potable
    {"Code": "AEP_SENSIB", "Domaine": "eau_potable", "Libelle": "Sensibilisation aux économies d'eau potable", "Nature": "économie d'eau",
     "Usage": "eau potable", "Description": "Campagnes auprès des ménages, des collectivités et des établissements publics ; kits hydro-économes.",
     "Effet_eau": "Baisse de la consommation domestique, difficile à mesurer.", "Effet_economique": "Baisse des factures ; coût d'animation.",
     "Benefices_non_marchands": "Culture commune de l'eau, acceptabilité des restrictions.",
     "Financeurs": f"{_AE}, collectivités compétentes en eau potable", "Dispositifs": "Programme d'intervention de l'agence de l'eau (sensibilisation)"},
    {"Code": "AEP_FUITES", "Domaine": "eau_potable", "Libelle": "Rendement des réseaux d'eau potable", "Nature": "économie d'eau",
     "Usage": "eau potable", "Levier": "fuites_aep",
     "Description": "Gestion patrimoniale, recherche de fuites, sectorisation et renouvellement des canalisations.",
     "Effet_eau": "Moins de prélèvements pour un même volume distribué.", "Effet_economique": "Investissement des services d'eau, en partie répercuté sur le prix de l'eau.",
     "Financeurs": f"{_AE}, Département, État", "Dispositifs": "Programme d'intervention de l'agence de l'eau (services d'eau), aides départementales à l'eau potable",
     "Conditions": "Plan d'actions de réduction des pertes ; rendement inférieur au seuil réglementaire pour certaines aides."},
    # --- industrie et énergie
    {"Code": "IND_ECO", "Domaine": "industrie", "Libelle": "Économies d'eau industrielles", "Nature": "économie d'eau", "Usage": "industrie",
     "Description": "Diagnostics, recyclage et circuits fermés dans les principaux sites consommateurs.",
     "Effet_eau": "Baisse des prélèvements industriels.", "Effet_economique": "Investissement des entreprises, économies de charges.",
     "Financeurs": f"{_AE}, Région", "Dispositifs": "Programme d'intervention de l'agence de l'eau (activités économiques)"},
    {"Code": "HYDRO_STOCKS", "Domaine": "industrie", "Libelle": "Mobilisation des stocks hydroélectriques", "Nature": "mobilisation de stock existant",
     "Usage": "hydroélectricité",
     "Description": "Conventions de soutien d'étiage avec les concessionnaires, gestion expérimentale des lâchers, coopération transfrontalière.",
     "Effet_eau": "Débits d'étiage soutenus à l'aval.", "Effet_economique": "Indemnisation de la production électrique perdue.",
     "Financeurs": f"{_AE}, établissement public de bassin, usagers bénéficiaires", "Dispositifs": "Conventions de soutien d'étiage"},
    # --- irrigation
    {"Code": "IRR_CONSEIL", "Domaine": "irrigation", "Libelle": "Conseil et diagnostics d'économies d'eau agricoles", "Nature": "économie d'eau",
     "Usage": "irrigation", "Description": "Observatoire des pratiques, diagnostics d'exploitation, réseaux d'agriculteurs et de conseillers.",
     "Effet_eau": "Prépare et accélère l'adoption des autres leviers.", "Effet_economique": "Coût d'animation ; gains indirects.",
     "Financeurs": f"{_AE}, Région, chambres d'agriculture", "Dispositifs": "Animation agricole de l'agence de l'eau, FEADER (conseil)"},
    {"Code": "IRR_PILOTAGE", "Domaine": "irrigation", "Libelle": "Pilotage de l'irrigation", "Nature": "économie d'eau", "Usage": "irrigation",
     "Levier": "pilotage", "Description": "Sondes, bilans hydriques et outils d'aide à la décision pour apporter la juste dose au bon moment.",
     "Effet_eau": "Baisse des apports sans perte de rendement.", "Effet_economique": "Équipement et abonnement ; économies d'eau et d'énergie.",
     "Financeurs": f"{_AE}, Région (FEADER)", "Dispositifs": "Aides aux investissements hydro-économes"},
    {"Code": "IRR_MATERIEL", "Domaine": "irrigation", "Libelle": "Matériel d'irrigation plus efficient", "Nature": "économie d'eau",
     "Usage": "irrigation", "Levier": "efficience",
     "Description": "Remplacement des enrouleurs par des rampes, pivots ou goutte-à-goutte ; régulation des réseaux collectifs.",
     "Effet_eau": "Prélèvement évité à besoin des cultures constant.", "Effet_economique": "Investissement important ; baisse de l'énergie et de la main-d'œuvre.",
     "Financeurs": f"{_AE}, Région (FEADER)", "Dispositifs": "Aides aux investissements hydro-économes (économie effective exigée)",
     "Conditions": "Économie d'eau effective minimale exigée par la réglementation européenne pour les aides en zone en déséquilibre."},
    {"Code": "IRR_CANAL", "Domaine": "irrigation", "Libelle": "Gestion des canaux et réseaux collectifs", "Nature": "économie d'eau",
     "Usage": "irrigation", "Description": "Contrat de canal, modernisation et gestion fine des prises d'eau et des lâchers.",
     "Effet_eau": "Baisse des pertes de transport.", "Effet_economique": "Investissement du gestionnaire ; redevances des usagers.",
     "Financeurs": f"{_AE}, Région, Département", "Dispositifs": "Programme d'intervention de l'agence de l'eau"},
    # --- agronomie
    {"Code": "AGR_ESQUIVE", "Domaine": "agronomie", "Libelle": "Variétés précoces et décalage des semis (esquive)", "Nature": "économie d'eau",
     "Usage": "irrigation", "Levier": "esquive", "Description": "Variétés plus précoces et semis avancés pour éviter le pic de besoin d'août.",
     "Effet_eau": "Baisse du besoin d'irrigation en fin d'été.", "Effet_economique": "Léger recul du rendement potentiel, moindres charges d'irrigation.",
     "Financeurs": "aucun en général (changement de pratique)", "Dispositifs": "—"},
    {"Code": "AGR_SORGHO", "Domaine": "agronomie", "Libelle": "Substitution du maïs par le sorgho", "Nature": "économie d'eau",
     "Usage": "irrigation", "Levier": "sorgho", "Description": "Remplacement d'une partie du maïs grain irrigué par du sorgho, moins exigeant en eau.",
     "Effet_eau": "Besoin en eau plus faible par hectare substitué.", "Effet_economique": "Différence de marge brute par hectare ; débouchés à organiser.",
     "Benefices_non_marchands": "Diversification de l'assolement.", "Financeurs": "Région (filières), opérateurs aval", "Dispositifs": "Aides aux filières"},
    {"Code": "AGR_SOJA", "Domaine": "agronomie", "Libelle": "Développement du soja et des légumineuses", "Nature": "économie d'eau",
     "Usage": "irrigation", "Levier": "soja", "Description": "Légumineuses en remplacement d'une partie du maïs.",
     "Effet_eau": "Besoin en eau plus faible, décalé dans la saison.", "Effet_economique": "Marge comparable selon les prix ; azote économisé sur la culture suivante.",
     "Benefices_non_marchands": "Moins d'engrais azotés, autonomie protéique.",
     "Financeurs": "État (plan protéines), Région, opérateurs aval", "Dispositifs": "Plan protéines végétales, aides couplées PAC"},
    {"Code": "AGR_SOLS", "Domaine": "agronomie", "Libelle": "Couverts et matière organique des sols", "Nature": "solution fondée sur la nature",
     "Usage": "irrigation", "Levier": "sols", "Description": "Couverts d'interculture, apports organiques, travail du sol réduit pour retenir l'eau.",
     "Effet_eau": "Réserve utile accrue, rendement en sec amélioré à long terme.", "Effet_economique": "Coût d'implantation ; gains de rendement modestes.",
     "Benefices_non_marchands": "Carbone stocké, moindre érosion, nitrates, vie du sol.",
     "Financeurs": f"Région (FEADER), {_AE}", "Dispositifs": "Mesures agro-environnementales et climatiques (MAEC), paiements pour services environnementaux"},
    {"Code": "AGR_FILIERES", "Domaine": "agronomie", "Libelle": "Filières et projets alimentaires territoriaux", "Nature": "autre",
     "Usage": "irrigation", "Description": "Débouchés locaux pour des cultures moins consommatrices en eau ; lien avec les projets alimentaires territoriaux.",
     "Effet_eau": "Indirect : rend possibles les changements d'assolement.", "Effet_economique": "Valeur ajoutée locale.",
     "Financeurs": "État (projets alimentaires territoriaux), Région", "Dispositifs": "Appels à projets PAT"},
    # --- stockage et substitution
    {"Code": "STK_EXISTANTS", "Domaine": "stockage", "Libelle": "Optimisation des retenues existantes", "Nature": "mobilisation de stock existant",
     "Usage": "irrigation", "Description": "Connaissance, remise en état et gestion concertée des retenues collinaires existantes.",
     "Effet_eau": "Volume mobilisable accru sans nouvel ouvrage.", "Effet_economique": "Coûts de travaux et de gestion modérés.",
     "Financeurs": f"{_AE}, Département", "Dispositifs": "Programme d'intervention de l'agence de l'eau"},
    {"Code": "STK_GRAVIERES", "Domaine": "stockage", "Libelle": "Substitution dans les gravières", "Nature": "substitution", "Usage": "irrigation",
     "Description": "Prélèvements d'étiage reportés sur des plans d'eau de gravières.",
     "Effet_eau": "Moins de prélèvements en rivière à l'étiage ; effet sur la nappe à vérifier.", "Effet_economique": "Pompage et conventions avec les propriétaires.",
     "Financeurs": _AE, "Dispositifs": "Expérimentations"},
    {"Code": "STK_RETENUE", "Domaine": "stockage", "Libelle": "Retenues de substitution", "Nature": "nouveau stockage", "Usage": "irrigation",
     "Levier": "retenue", "Description": "Stockage hivernal pour remplacer des prélèvements d'été, en contrepartie d'engagements de sobriété.",
     "Effet_eau": "Prélèvements d'étiage remplacés par du stock.", "Effet_economique": "Investissement lourd ; coût du m³ stocké pour les irrigants raccordés.",
     "Financeurs": f"{_AE}, Région (FEADER), Département, irrigants", "Dispositifs": "Aides aux retenues de substitution dans le cadre d'un PTGE validé",
     "Conditions": "Volumes substitués, engagements de sobriété et analyse économique et financière (instruction PTGE)."},
    {"Code": "STK_REUT", "Domaine": "stockage", "Libelle": "Réutilisation des eaux usées traitées", "Nature": "substitution", "Usage": "tous usages",
     "Levier": "reut", "Description": "Eaux usées traitées utilisées pour l'irrigation ou l'arrosage d'espaces verts.",
     "Effet_eau": "Substitution d'une partie des prélèvements ; moins d'eau rendue au milieu à l'aval.", "Effet_economique": "Traitement complémentaire et réseau.",
     "Financeurs": f"{_AE}, collectivités", "Dispositifs": "Appels à projets sobriété et réutilisation"},
    {"Code": "STK_RECHARGE", "Domaine": "stockage", "Libelle": "Recharge de nappe", "Nature": "solution fondée sur la nature", "Usage": "tous usages",
     "Description": "Infiltration des eaux de crue ou pluviales pour recharger les nappes.",
     "Effet_eau": "Soutien des débits par la nappe, à évaluer site par site.", "Effet_economique": "Coûts d'ouvrages modestes à moyens.",
     "Benefices_non_marchands": "Désimperméabilisation, îlots de fraîcheur en ville.", "Financeurs": f"{_AE}, collectivités", "Dispositifs": "Programme d'intervention de l'agence de l'eau"},
    # --- milieux
    {"Code": "MIL_ZH", "Domaine": "milieux", "Libelle": "Zones humides", "Nature": "restauration des milieux", "Usage": "milieux",
     "Description": "Inventaire, préservation, restauration et gestion des zones humides.",
     "Effet_eau": "Soutien des débits d'étiage, à quantifier localement.", "Effet_economique": "Acquisition ou conventions de gestion.",
     "Benefices_non_marchands": "Biodiversité, épuration, écrêtement des crues.", "Financeurs": f"{_AE}, Département, Région", "Dispositifs": "Programme d'intervention de l'agence de l'eau (milieux)"},
    {"Code": "MIL_COURS", "Domaine": "milieux", "Libelle": "Restauration des cours d'eau", "Nature": "restauration des milieux", "Usage": "milieux",
     "Description": "Espace de mobilité, continuité sédimentaire et écologique, recharge en matériaux.",
     "Effet_eau": "Meilleure résilience des milieux aux étiages.", "Effet_economique": "Travaux portés par les syndicats de rivière.",
     "Benefices_non_marchands": "Biodiversité, paysages, prévention des inondations.", "Financeurs": f"{_AE}, Région, Département, État", "Dispositifs": "Programme d'intervention de l'agence de l'eau (milieux)"},
    # --- gouvernance et gestion
    {"Code": "GOUV_INSTANCES", "Domaine": "gouvernance", "Libelle": "Instances de concertation et de suivi", "Nature": "gouvernance et animation",
     "Usage": "tous usages", "Description": "Comité de pilotage, instance de concertation, suivi des engagements du programme.",
     "Effet_eau": "Indirect.", "Effet_economique": "Coût d'animation.", "Financeurs": f"{_AE}, porteur du PTGE", "Dispositifs": "Aides à l'animation des PTGE"},
    {"Code": "GOUV_COMM", "Domaine": "gouvernance", "Libelle": "Communication et pédagogie", "Nature": "gouvernance et animation",
     "Usage": "tous usages", "Description": "Information du public, valorisation pédagogique des sites et des actions.",
     "Effet_eau": "Indirect.", "Effet_economique": "Coût d'animation.", "Financeurs": f"{_AE}, collectivités", "Dispositifs": "—"},
    {"Code": "GOUV_SUIVI", "Domaine": "gouvernance", "Libelle": "Observatoires et connaissance", "Nature": "connaissance et suivi",
     "Usage": "tous usages", "Description": "Suivi hydrologique et thermique, observatoires des sources et des prélèvements.",
     "Effet_eau": "Indirect : décisions mieux fondées.", "Effet_economique": "Coût de suivi.", "Financeurs": f"{_AE}, État, collectivités", "Dispositifs": "—"},
    {"Code": "GOUV_TARIF", "Domaine": "gouvernance", "Libelle": "Tarification incitative de l'eau", "Nature": "gouvernance et animation",
     "Usage": "irrigation", "Levier": "tarification", "Description": "Tarif ou redevance progressifs pour inciter à la sobriété.",
     "Effet_eau": "Baisse des consommations selon l'élasticité au prix.", "Effet_economique": "Transfert entre usagers et gestionnaire.",
     "Financeurs": "sans objet", "Dispositifs": "—"},
]

# Fiche-action d'un programme local -> type du catalogue (PTGA Garonne Amont 2020-2025)
RATTACHEMENT = {
    "A.1.1": "AEP_SENSIB", "A.1.2": "AEP_FUITES", "A.2.1": "IND_ECO", "A.3.1": "IRR_CONSEIL", "A.3.2": "IRR_CONSEIL", "A.3.3": "IRR_CONSEIL",
    "A.3.4": "IRR_PILOTAGE", "A.3.5": "AGR_FILIERES", "B.1.1": "GOUV_INSTANCES", "B.1.2": "GOUV_COMM", "B.2.1": "GOUV_INSTANCES",
    "B.2.2": "HYDRO_STOCKS", "B.2.3": "HYDRO_STOCKS", "C.1.1": "AGR_SOLS", "C.1.2": "STK_GRAVIERES", "C.1.3": "HYDRO_STOCKS",
    "C.1.4": "STK_EXISTANTS", "C.1.5": "STK_EXISTANTS", "C.2.1": "STK_RECHARGE", "C.2.2": "MIL_ZH", "C.2.3": "MIL_ZH", "C.2.4": "GOUV_COMM",
    "C.3.1": "STK_RETENUE", "D.1.1": "GOUV_SUIVI", "D.1.2": "GOUV_SUIVI", "D.2.1": "STK_REUT", "D.2.2": "STK_RECHARGE", "D.2.3": "IRR_CANAL",
    "D.2.4": "IRR_CANAL", "D.3.1": "MIL_COURS", "D.3.2": "MIL_COURS", "D.3.3": "MIL_COURS",
}

# Filières et financeurs décrits par l'analyse socio-économique du PTGA Garonne Amont (Eaucéa, 2020), pour le préremplissage
FILIERES_GARONNE = [
    {"libelle": "Grandes cultures exportées (maïs grain)", "cultures": "maïs grain irrigué", "operateurs": "coopératives et négoces de grains",
     "lien_eau": "forte", "source": "Analyse socio-économique PTGA (2020), p. 31 : 70 % du maïs exporté, surtout vers l'Espagne"},
    {"libelle": "Maïs semence", "cultures": "maïs semence", "operateurs": "établissements semenciers et stations de semences",
     "lien_eau": "forte", "source": "Analyse socio-économique PTGA (2020), p. 41 : semences citées parmi les productions dépendantes de l'irrigation"},
    {"libelle": "Volailles et foie gras", "cultures": "maïs grain (alimentation animale)", "operateurs": "groupements de producteurs, abattoirs",
     "lien_eau": "moyenne", "source": "Analyse socio-économique PTGA (2020), p. 31 : lien maïs – volailles – foie gras"},
    {"libelle": "Protéagineux et sorgho", "cultures": "soja (4 000 ha), sorgho (1 000 ha), pois chiche, lentille", "operateurs": "coopératives, transformateurs",
     "lien_eau": "moyenne", "source": "Analyse socio-économique PTGA (2020), p. 31"},
    {"libelle": "Légumes, arboriculture et circuits courts", "cultures": "légumes, fruits", "operateurs": "projet alimentaire territorial toulousain, marchés de gros",
     "lien_eau": "forte", "source": "Analyse socio-économique PTGA (2020), p. 41"},
    {"libelle": "Élevage bovin et ovin", "cultures": "maïs fourrage, prairies", "operateurs": "groupements de producteurs (broutards), abattoirs",
     "lien_eau": "faible", "source": "Analyse socio-économique PTGA (2020), p. 31"},
]
FINANCEURS_GARONNE = [
    {"nom": "Agence de l'eau Adour-Garonne", "type": "Agence de l'eau", "dispositif": "11e programme d'intervention (2019-2024), puis 12e programme",
     "source": "Analyse socio-économique PTGA (2020), p. 59"},
    {"nom": "Région Occitanie", "type": "Région", "dispositif": "Trois dispositifs régionaux cités par l'étude",
     "source": "Analyse socio-économique PTGA (2020), p. 59"},
    {"nom": "Département de la Haute-Garonne", "type": "Département", "dispositif": "Guide des aides départementales",
     "source": "Analyse socio-économique PTGA (2020), p. 59"},
    {"nom": "Union européenne (FEADER)", "type": "FEADER", "dispositif": "Programme de développement rural, géré par la Région",
     "source": "Analyse socio-économique PTGA (2020), p. 59 ; aides publiques plafonnées à 80 %"},
]


def par_code() -> Dict[str, Dict[str, str]]:
    return {t["Code"]: t for t in TYPES}
