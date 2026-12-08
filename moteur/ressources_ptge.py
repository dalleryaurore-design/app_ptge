# -*- coding: utf-8 -*-
"""
Ressources pour animer un PTGE, d'après le centre de ressources Gest'eau (OiEau)
================================================================================
Pages lues le 07/12/2026 : https://www.gesteau.fr/presentation/ptge (mise à jour du 06/07/2026),
https://www.gesteau.fr/ptge (étapes détaillées), https://www.gesteau.fr/guides-methodologiques (16/10/2026).
Les descriptions des documents reprennent leurs titres et la présentation de Gest'eau : les documents eux-mêmes
n'ont pas été relus ici. Les rubriques « Partage d'expériences » et « Réunions d'animateurs » de Gest'eau restent à exploiter.
"""

SOURCE = ("Centre de ressources Gest'eau (OiEau) : rubrique PTGE et guides méthodologiques, consultés le 07/12/2026.")

# Étapes de la démarche PTGE selon Gest'eau, avec l'outil TERRITEAU correspondant (point d'entrée, libellé)
ETAPES = [
    {"etat": "Émergence", "sous_etapes": [
        "Constitution d'un groupe de préfiguration", "Définition du périmètre",
        "Préparation de la participation des acteurs et du grand public", "Mise en place des instances de gouvernance",
        "Feuille de route et calendrier"],
     "territeau": [("phase", {"n": 0}, "Analyse › 0. Cadrage")]},
    {"etat": "État des lieux et diagnostic", "sous_etapes": [
        "Porter à connaissance initial de l'État", "État des lieux initial et prospectif", "Diagnostic ressources / besoins"],
     "territeau": [("phase", {"n": 1}, "Analyse › 1. Année zéro"), ("phase", {"n": 2}, "Analyse › 2. Sans projet")]},
    {"etat": "Élaboration et co-construction des scénarios et du programme d'actions", "sous_etapes": [
        "Scénario « sans projet »", "Co-construction de scénarios", "Contenu des programmes d'actions",
        "Analyses économique et financière", "Comparaison et choix du scénario", "Montage financier", "Vérification de l'opérationnalité"],
     "territeau": [("construire_scenario", {}, "Construire un scénario en atelier"), ("seance", {}, "Animer une séance"),
                   ("phase", {"n": 4}, "Analyse › 4. Économique et financière")]},
    {"etat": "Mise en œuvre du programme d'actions", "sous_etapes": [
        "Contractualisation", "Organisation du suivi et des indicateurs", "Mise en œuvre", "Bilans annuels et communication"],
     "territeau": [("registre", {}, "Propositions et engagements")]},
]

GOUVERNANCE = ("Structure porteuse ; comité de pilotage (COPIL), qui émet des avis sur toutes les étapes et productions (la CLE élargie "
               "quand il existe un SAGE) ; comité technique ; instances participatives, éventuellement ouvertes aux citoyens. Le PTGE "
               "n'étant pas un objet juridique, le code de l'environnement n'impose pas de modalité de participation du public.")

# Ressources, par usage pour l'animateur
RESSOURCES = [
    ("Concerter et faciliter", [
        ("Guide de concertation territoriale et de facilitation", "Lisode, 2024",
         "https://www.gesteau.fr/document/guide-de-concertation-territoriale-et-de-facilitation-0"),
        ("Mobilisation des acteurs locaux : analyse des pratiques et recommandations", "OiEau, 2022",
         "https://www.gesteau.fr/document/mobilisation-des-acteurs-locaux-analyse-des-pratiques-et-recommandations"),
        ("État des lieux des démarches participatives pour une gestion intégrée et durable de l'eau", "Contrechamp, Cereg, AFB, 2018",
         "https://www.gesteau.fr/document/etat-des-lieux-des-demarches-participatives-pour-une-gestion-integree-et-durable-de-l%E2%80%99eau-e"),
    ]),
    ("Comprendre les acteurs et les enjeux", [
        ("Une démarche construite avec les territoires : le diagnostic territorial sociologique des enjeux et des acteurs", "AFB, OiEau, 2019",
         "https://www.gesteau.fr/document/une-demarche-construite-avec-les-territoires-le-diagnostic-territorial-sociologique-des"),
        ("Le facteur humain dans la transition : émotions, normes et représentations (résumé, tome 1)", "GIECO, 2026",
         "https://www.gesteau.fr/document/le-facteur-humain-dans-la-transition-emotions-normes-et-representations-resume-tome-1"),
    ]),
    ("Conduire la démarche PTGE", [
        ("Guide d'élaboration et de mise en œuvre des projets de territoire pour la gestion de l'eau", "Ministères de la transition écologique, 2023",
         "https://www.gesteau.fr/document/guide-delaboration-et-de-mise-en-oeuvre-des-projets-de-territoire-pour-la-gestion-de-leau"),
        ("Cahier pratique : PTGE, fédérer autour d'un projet de territoire pour la gestion de l'eau", "Agence de l'eau Adour-Garonne, 2024",
         "https://view.genially.com/662f8b02d480be001478972c"),
        ("Livre blanc : appui méthodologique pour l'élaboration du projet agricole dans un PTGE", "Agence de l'eau Adour-Garonne, GIP Transitions, 2022",
         "https://bonnespratiques-eau.fr/2024/04/24/methodologie-ptge-projet-agricole/"),
        ("Appui à l'aboutissement des PTGE : examen de quinze PTGE et voies de progrès", "CGEDD, CGAAER, 2022",
         "https://agriculture.gouv.fr/appui-laboutissement-de-projets-de-territoire-pour-la-gestion-de-leau-ptge-examen-de-lelaboration"),
    ]),
    ("Économie et prospective", [
        ("Analyse économique et financière des PTGE à composante agricole", "INRAE, Cirad, 2021",
         "https://www.g-eau.fr/index.php/fr/productions/methodes-et-outils/item/1315-l-analyse-economique-des-projets-de-territoire-pour-la-gestion-de-l-eau-ptge-a-composante-agricole"),
        ("Anticiper le changement climatique : prospective appliquée aux PGRE et PTGE", "Agence de l'eau Rhône-Méditerranée-Corse, 2020",
         "https://www.rhone-mediterranee.eaufrance.fr/sites/sierm/files/content/2021-06/202011_STB_RMed_Note_prospective_gestionquanti_2020-VF2.pdf"),
    ]),
]
