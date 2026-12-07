# -*- coding: utf-8 -*-
"""Contenu pédagogique de l'onglet « Méthode » : comment se monte l'analyse socio-économique d'un PTGE.

Sources (pages citées) :
- INRAE = Loubier S., Garin P., Hassenforder E., Lejars C. (2019), *Analyse économique et financière des PTGE à
  composante agricole – Principes méthodologiques*, Irstea-Cirad UMR G-Eau, avec l'agence de l'eau Adour-Garonne.
- SAGE = Guide méthodologique SAGE (juillet 2008), annexe 4 « Analyse économique et SAGE » (Gest'eau).
- FORUM = forum Gest'eau, sujets « Analyse économique » (consultés le 7 décembre 2026).

Chaque élément indique ce que fait TERRITEAU : « oui », « partiel » ou « non » (honnêteté sur les limites).
"""

INRAE = "Guide INRAE 2019"
SAGE = "Guide SAGE 2008, annexe 4"

# --------------------------------------------------------------------------------------------------------------------
# 1. Comment un bureau d'études monte l'étude (vulgarisation)
# --------------------------------------------------------------------------------------------------------------------
ETAPES_BE = [
    {"num": 0, "titre": "Cadrer", "question": "Que veut-on savoir, sur quel territoire, avec qui ?",
     "fait": ["Rédiger le cahier des charges (CCTP) avec la structure porteuse",
              "Fixer le périmètre, les acteurs, l'« année zéro » et la durée d'analyse",
              "Choisir une analyse simplifiée ou approfondie, proportionnée aux enjeux"],
     "livrable": "Note de cadrage validée en comité de pilotage", "territeau": "projet",
     "source": f"{INRAE}, § 1.1 à 1.3 et § 3.2 (p. 21-23, 40-44)"},
    {"num": 1, "titre": "Décrire le territoire aujourd'hui", "question": "Qui utilise l'eau, et que pèse chaque usage ?",
     "fait": ["Typologie des exploitations (orientation, sols, irrigation) et modèles technico-économiques par type",
              "Filières dépendantes de l'irrigation : produit brut, valeur ajoutée, emplois",
              "Poids économique des autres usages (eau potable, tourisme, hydroélectricité…) et circuits de financement"],
     "livrable": "Diagnostic socio-économique de l'année zéro", "territeau": "donnees",
     "source": f"{INRAE}, § 3.5.1 (p. 48-59) ; {SAGE}, étape 1 (p. 3-4)"},
    {"num": 2, "titre": "Imaginer l'avenir sans projet", "question": "Que se passe-t-il si on ne fait rien de plus ?",
     "fait": ["Changement climatique : besoins des cultures en hausse, ressource disponible en baisse",
              "Réglementation : respect des volumes prélevables, même sans mesure d'accompagnement",
              "Adaptation spontanée des exploitations et des filières (enquêtes auprès des exploitations types)"],
     "livrable": "Scénario de référence (« sans projet »)", "territeau": "hypotheses",
     "source": f"{INRAE}, § 3.5.2 (p. 60-67) et annexe 7 (p. 124) ; {SAGE}, étape 2 (p. 4-5)"},
    {"num": 3, "titre": "Construire les scénarios avec projet", "question": "Quels programmes d'actions comparer ?",
     "fait": ["Prospective avec les acteurs, puis pré-analyse sommaire pour écarter l'irréaliste",
              "Dimensionner et localiser chaque action : pour quelles exploitations, quel volume",
              "Chiffrer les coûts : investissement, fonctionnement, renouvellement, animation, part subventionnée"],
     "livrable": "2 à 4 scénarios contrastés et chiffrés", "territeau": "scenarios",
     "source": f"{INRAE}, § 3.1 et 3.5.3 (p. 38-39, 68-72) ; {SAGE}, étapes 3-4 (p. 5-7)"},
    {"num": 4, "titre": "Comparer coûts et bénéfices", "question": "Le projet crée-t-il plus de richesse qu'il n'en coûte, et pour qui ?",
     "fait": ["Analyse économique (intérêt général) : VAN sur 40 à 50 ans, taux de 2,5 %",
              "Analyse financière (chaque acteur) : flux de trésorerie actualisé (FNTA) sur 15 à 20 ans, taux de 6 à 10 %",
              "Récupération des coûts des ouvrages ; coût-efficacité de chaque action"],
     "livrable": "Tableau de la VAN par acteur et par action", "territeau": "analyses",
     "source": f"{INRAE}, § 2.2 à 2.4 et 3.5.4 (p. 31-36, 73-78) ; {SAGE}, étapes 5 et 7 (p. 7-8)"},
    {"num": 5, "titre": "Tester la solidité", "question": "La conclusion tient-elle si les hypothèses changent ?",
     "fait": ["Sensibilité aux prix (maïs −20 %…), au climat, à l'énergie, aux taux d'aide",
              "Seuils : en deçà de quel volume économisé une action n'est plus intéressante ?"],
     "livrable": "Analyse de sensibilité", "territeau": "analyses",
     "source": f"{INRAE}, § 3.5.4 D (p. 79)"},
    {"num": 6, "titre": "Élargir aux effets non chiffrés", "question": "Que la VAN ne dit-elle pas ?",
     "fait": ["Effets sur l'environnement (débits d'étiage, qualité de l'eau, biodiversité)",
              "Effets sociaux : équité, emplois, cohésion du territoire",
              "Grille multicritère pondérée par les acteurs"],
     "livrable": "Analyse multicritère", "territeau": "analyses",
     "source": f"{INRAE}, chap. 4 (p. 81-84) ; {SAGE}, étape 6 (p. 7-8)"},
    {"num": 7, "titre": "Restituer", "question": "Comment rendre les résultats compréhensibles et discutables ?",
     "fait": ["Rapport détaillé : hypothèses, dates de validation, actions écartées et pourquoi",
              "Atelier de restitution avec tous les financeurs et les services de l'État (DDT, DREAL)"],
     "livrable": "Rapport et atelier de restitution", "territeau": "rapport",
     "source": f"{INRAE}, § 3.5.5 (p. 79-80)"},
]

# Ordres de grandeur sourcés (pour aider l'animateur à dimensionner l'étude)
REPERES_COUT = [
    ("Étude socio-économique de SAGE (nappe astienne, 2014)", "37 k€", "FORUM, sujet « Analyse socio-économique du territoire du SAGE »"),
    ("Étude de 200 000 € sur un territoire de 20 000 ha irrigués et 30 Mm³", "10 €/ha irrigué, 0,7 c€/m³, 400 €/exploitation",
     f"{INRAE}, § 3.2.2 (p. 40-41)"),
    ("Agence RMC (note de cadrage 2017) : travaux < 1 M€ → pas d'analyse ; 1 à 10 M€ → simplifiée ; > 10 M€ → approfondie",
     "seuils indicatifs", f"{INRAE}, § 3.2.4 (p. 41)"),
]

# --------------------------------------------------------------------------------------------------------------------
# 2. Ce que demande la méthode INRAE (schéma)
# --------------------------------------------------------------------------------------------------------------------
QUESTIONS_INRAE = [
    ("Les projets respectent-ils les volumes prélevables ?", "Étude prospective des prélèvements à l'étiage, année après année, "
     "changement climatique compris. Le scénario sans projet doit lui aussi respecter les volumes prélevables.", "annexe 7, p. 124-125"),
    ("Combien chaque scénario coûte-t-il ?", "Investissements, fonctionnement, coûts environnementaux via la séquence "
     "éviter-réduire-compenser. Le scénario sans projet ne coûte rien par définition.", "annexe 7, p. 126"),
    ("Quels bénéfices pour chaque programme d'actions ?", "Supplément de valeur ajoutée agricole et des filières locales, "
     "comparé au scénario sans projet. Les autres bénéfices (apaisement des conflits, environnement) passent par l'analyse multicritère.",
     "annexe 7, p. 126-127"),
]

PHASES_INRAE = [
    ("Phase 1", "Caractériser le secteur agricole à l'année zéro", ["Typologie des exploitations", "Typologie pédoclimatique",
                                                                    "Croisement des typologies", "Filières du territoire"], "p. 48-59"),
    ("Phase 2", "Caractériser le scénario sans projet", ["Réglementation et disponibilité future en eau", "Enquêtes auprès des exploitations types",
                                                         "Besoins en eau", "Modèles technico-économiques", "Flux des filières"], "p. 60-67"),
    ("Phase 3", "Caractériser le scénario avec projet", ["Dimensionner et localiser les actions", "Coûts des actions",
                                                         "Bénéficiaires et transformations induites"], "p. 68-72"),
    ("Phase 4", "Analyse économique et financière", ["VAN (intérêt général)", "FNTA ou TRI (acteurs privés)",
                                                     "Risques et incertitudes"], "p. 73-79"),
    ("Phase 5", "Présentation des résultats", ["Rapport d'étude", "Restitution aux parties prenantes"], "p. 79-80"),
]

# Matrice des 4 cas (INRAE § 2.2, p. 31-32)
CAS = [
    {"cas": 1, "eco": "souhaitable", "fin": "rentable", "verdict": "Réalisable",
     "texte": "Crée de la valeur pour tous. Peut se faire sans aide particulière."},
    {"cas": 2, "eco": "souhaitable", "fin": "non rentable", "verdict": "À aider",
     "texte": "Utile à la collectivité mais perdant pour certains acteurs : trouver des compensations (aides, formation, tarifs différenciés)."},
    {"cas": 3, "eco": "non souhaitable", "fin": "rentable", "verdict": "À dissuader",
     "texte": "Rentable pour quelques-uns, détruit de la valeur pour la collectivité. Vérifier par l'analyse multicritère les bénéfices non chiffrés."},
    {"cas": 4, "eco": "non souhaitable", "fin": "non rentable", "verdict": "Non réalisable",
     "texte": "Ni utile à la collectivité, ni rentable pour les acteurs : à ne pas retenir."},
]

# --------------------------------------------------------------------------------------------------------------------
# 3. Grille à cocher : éléments à prendre en compte
#    t = ce que fait TERRITEAU : (statut, page de l'application ou None, précision)
# --------------------------------------------------------------------------------------------------------------------
GRILLE = [
    ("Cadrage", [
        ("perimetre", "Périmètre hydrologique cohérent et liste des acteurs arrêtés", f"{INRAE} p. 21", ("oui", "donnees", "Sous-bassins et point nodal")),
        ("annee_zero", "Année zéro fixée et validée (situation de départ)", f"{INRAE} p. 23 et annexe 3", ("oui", "donnees", "Situation actuelle")),
        ("proportion", "Niveau d'analyse proportionné (actions irréversibles = analyse approfondie)", f"{INRAE} p. 40-44", ("non", None, "Choix laissé au comité de pilotage")),
        ("calendrier", "Analyse économique menée en même temps que l'analyse technique, pas après coup", f"{SAGE} p. 9", ("non", None, "Question d'organisation de la démarche")),
    ]),
    ("Scénarios", [
        ("sans_projet", "Scénario sans projet : climat, réglementation (volumes prélevables), adaptation spontanée", f"{INRAE} p. 23-24, 60", ("oui", "hypotheses", "Référence S0")),
        ("vp_respectes", "Volumes prélevables respectés dans tous les scénarios, y compris sans projet", f"{INRAE} annexe 7 p. 124", ("oui", "scenarios", "Volume attribué contraint")),
        ("contraste", "Scénarios suffisamment contrastés pour éclairer le choix", "FORUM (SAGE GTI)", ("partiel", "scenarios", "Pas d'alerte si deux scénarios se ressemblent")),
        ("cc", "Changement climatique dans tous les scénarios", f"{INRAE} p. 27 et annexe 4", ("oui", "analyses", "Croisement avec et sans changement climatique")),
        ("actions_localisees", "Actions dimensionnées et localisées (quelles exploitations, quel volume)", f"{INRAE} p. 68", ("partiel", "leviers", "Par type d'exploitation et taux d'adoption")),
    ]),
    ("Coûts", [
        ("investissement", "Investissements, avec renouvellement selon la durée de vie", f"{INRAE} p. 68", ("oui", "analyses", "Échéancier des investissements")),
        ("fonctionnement", "Fonctionnement, entretien, énergie", f"{INRAE} p. 68", ("oui", "analyses", None)),
        ("animation", "Animation, personnel, formation, information", f"{INRAE} p. 68", ("partiel", "scenarios", "Seulement via le programme d'actions lu dans Grist")),
        ("erc", "Majoration des investissements pour la séquence éviter-réduire-compenser (ERC), avec test de sensibilité", f"{INRAE} p. 69-70, 82", ("non", None, "À ajouter (pourcentage à fixer avec l'État et l'agence)")),
        ("indirects", "Coûts indirects : pertes de revenu subies par les usagers", f"{SAGE} p. 6", ("oui", "analyses", "Écarts de revenu par type d'exploitation")),
        ("opportunite", "Coût d'opportunité de l'eau (usage ou territoire qui la valoriserait mieux, hydroélectricité)", f"{INRAE} p. 83", ("non", None, "Lot 4 : prix de pointe de l'électricité")),
    ]),
    ("Bénéfices", [
        ("va_agricole", "Différentiel de valeur ajoutée agricole avec / sans projet", f"{INRAE} p. 74-76", ("oui", "analyses", None)),
        ("va_filieres", "Valeur ajoutée des filières locales dépendantes de l'irrigation", f"{INRAE} p. 71", ("oui", "analyses", "Onglet Filières et territoire")),
        ("emplois", "Emplois agricoles et des filières", f"{INRAE} p. 71, 84", ("oui", "analyses", None)),
        ("autres_usages", "Effets sur les autres usages (eau potable, tourisme, hydroélectricité…)", f"{INRAE} p. 81 ; {SAGE} p. 3-4", ("non", None, "Lot 6")),
        ("etiage", "Effet sur les débits d'étiage (surplus de débit par rapport au scénario sans projet)", f"{INRAE} p. 82", ("oui", "scenarios", "Déficit au point nodal")),
        ("non_marchands", "Bénéfices non marchands (environnement, apaisement des conflits) : qualitatif ou transfert de valeurs", f"{SAGE} p. 7-8 ; {INRAE} p. 82-84", ("partiel", "analyses", "Analyse multicritère, sans monétarisation")),
    ]),
    ("Règles de calcul", [
        ("taux", "Intérêt général : 40 à 50 ans, taux de 2,5 % ; acteurs privés : 15 à 20 ans, taux de 6 à 10 %", f"{INRAE} p. 33-34, 73, 78", ("oui", "hypotheses", "40 ans à 2,5 % ; 20 ans à 6 %")),
        ("subventions", "Subventions = transferts entre acteurs : exclues de la VAN économique, comptées dans la VAN financière", f"{INRAE} p. 33, 76", ("oui", "analyses", None)),
        ("inflation", "Pas d'inflation générale ; seulement les variations de prix relatives (énergie +2 à 3 %/an)", f"{INRAE} p. 73", ("oui", "hypotheses", "Trajectoires des intrants")),
        ("double_compte_irr", "Sans projet : si une exploitation cesse d'irriguer, ôter toutes ses charges d'irrigation", f"{INRAE} p. 74", ("partiel", None, "Charges variables oui ; amortissement du matériel à vérifier")),
        ("double_compte_gest", "Gestionnaire d'ouvrage neutre (équilibre budgétaire) : ne pas compter deux fois ses coûts et la redevance des usagers", f"{INRAE} p. 70", ("oui", "analyses", "Redevances et tarifs réintégrés comme transferts")),
        ("residuel", "Pas de valeur résiduelle ni de coûts de déconstruction (le signaler en multicritère)", f"{INRAE} p. 68-69", ("oui", "hypotheses", "Sauf cadres « programme 5 ou 10 ans »")),
        ("par_acteur", "VAN présentée par catégorie d'acteurs, par action et par secteur", f"{INRAE} p. 73, 77, 80", ("partiel", "analyses", "Par acteur et par levier ; pas par sous-bassin")),
        ("recuperation", "Récupération des coûts des ouvrages (fonctionnement ; amortissement de la part non subventionnée)", f"{INRAE} p. 35-36 ; {SAGE} p. 2-3", ("partiel", "analyses", "Fonctionnement seulement")),
        ("cout_efficacite", "Coût-efficacité de chaque action (€ par m³ économisé ou par m³ de déficit évité)", f"{SAGE} p. 7", ("partiel", "analyses", "€/m³ par levier ; pas encore par m³ de déficit évité")),
    ]),
    ("Incertitudes et restitution", [
        ("sensibilite", "Sensibilité aux paramètres clés (prix des productions, aides, énergie, climat)", f"{INRAE} p. 79", ("oui", "analyses", "Onglet Sensibilité")),
        ("hypotheses_dates", "Hypothèses avec leur source, la date et les acteurs qui les ont validées", f"{INRAE} p. 79 ; {SAGE} p. 6", ("oui", "hypotheses", "Bibliothèque d'hypothèses et Grist")),
        ("actions_ecartees", "Liste des actions évaluées, y compris celles écartées et pourquoi", f"{INRAE} p. 80", ("non", None, None)),
        ("restitution", "Restitution avec tous les financeurs et les services de l'État", f"{INRAE} p. 80", ("non", None, "Module Animation (à venir)")),
        ("vulgarisation", "Version simplifiée pour le public (éviter les mauvaises lectures)", "FORUM (nappe astienne)", ("partiel", "rapport", "Rapport « synthèse »")),
    ]),
]

# --------------------------------------------------------------------------------------------------------------------
# 4. Coûts et bénéfices selon les méthodes (tableau comparatif)
# --------------------------------------------------------------------------------------------------------------------
COMPARATIF = [
    # (élément, guide INRAE 2019, guide SAGE 2008, TERRITEAU)
    ("Point de vue", "Intérêt général (analyse économique) et chaque acteur privé (analyse financière)",
     "Collectivité ; capacité à payer des usagers", "Les deux : VAN collectivité et VAN irrigants"),
    ("Indicateur principal", "VAN de la valeur ajoutée ; FNTA ou TRI pour les acteurs", "Coût-efficacité, coût-bénéfice, coûts disproportionnés",
     "VAN, FNTA, €/m³, déficit au point nodal"),
    ("Investissements", "Oui, avec renouvellement et part subventionnée", "Oui (coûts directs)", "Oui"),
    ("Fonctionnement et entretien", "Oui", "Oui", "Oui"),
    ("Pertes de revenu des usagers", "« Bénéfice négatif » d'un acteur", "Coûts indirects", "Oui, par type d'exploitation"),
    ("Séquence ERC", "Majoration des investissements, à discuter localement", "—", "Non (à ajouter)"),
    ("Valeur résiduelle", "Non (simplicité) ; à mentionner en multicritère", "—", "Non sur 40 ans ; oui en cadre 5 ou 10 ans"),
    ("Valeur ajoutée agricole", "Oui, hors subventions d'exploitation", "Poids économique des usages", "Oui"),
    ("Filières et emplois", "Oui (produit brut, valeur ajoutée, emplois)", "Oui (emplois, chiffre d'affaires)", "Oui"),
    ("Autres usages de l'eau", "Via l'analyse multicritère", "Oui (tourisme, eau potable, hydroélectricité)", "Non (lot 6)"),
    ("Environnement", "Qualitatif ; coût d'évitement ou de remplacement sur les zones à fort enjeu", "Transfert de valeurs, coûts de transport, coûts de traitement évités",
     "Déficit d'étiage ; multicritère"),
    ("Récupération des coûts", "Oui pour les ouvrages (note AFB-agences 2018)", "Oui (pollueur-payeur, utilisateur-payeur)", "Partiel"),
    ("Subventions", "Transfert : hors VAN économique", "—", "Idem"),
    ("Durée et taux", "40-50 ans à 2,5 % ; 15-20 ans à 6-10 %", "—", "40 ans à 2,5 % ; 20 ans à 6 %"),
]

# --------------------------------------------------------------------------------------------------------------------
# 5. Glossaire pour l'animateur
# --------------------------------------------------------------------------------------------------------------------
GLOSSAIRE = [
    ("Analyse économique", "Point de vue de l'intérêt général : le projet crée-t-il plus de richesse qu'il n'en coûte pour l'ensemble du territoire ?"),
    ("Analyse financière", "Point de vue d'un acteur (une exploitation, une filière, un financeur) : y gagne-t-il ?"),
    ("Scénario sans projet (référence)", "Ce qui se passerait sans nouveau programme d'actions : climat, réglementation, adaptation spontanée. Tous les scénarios lui sont comparés."),
    ("Année zéro", "La situation de départ, commune à tous les scénarios."),
    ("Valeur ajoutée (VA)", "Richesse créée par une activité : ce qu'elle produit moins ce qu'elle achète. Elle rémunère les salariés, les exploitants, les prêteurs et l'État."),
    ("Excédent brut d'exploitation (EBE)", "VA moins salaires et impôts liés à la production. Indicateur courant en comptabilité agricole."),
    ("Taux d'actualisation", "Mesure la préférence pour le présent : 1 € dans 20 ans vaut moins que 1 € aujourd'hui. 2,5 %/an pour l'intérêt général ; 6 à 10 % pour un acteur privé."),
    ("VAN (valeur actuelle nette)", "Somme, sur toute la durée d'analyse, des bénéfices moins les coûts, ramenés à aujourd'hui. Positive : le projet est souhaitable pour la collectivité."),
    ("FNTA (flux net de trésorerie actualisé)", "La VAN vue par un acteur privé, sur 15 à 20 ans. Positive : l'acteur a intérêt à s'engager."),
    ("TRI (taux de rentabilité interne)", "Le taux d'actualisation pour lequel la VAN est nulle."),
    ("Coût-efficacité", "Coût d'une action rapporté à son effet (€ par m³ économisé) : sert à classer les actions."),
    ("Récupération des coûts", "Part du coût d'un ouvrage payée par ses usagers (tarifs, redevances)."),
    ("Double compte", "Erreur fréquente : compter deux fois un même coût, par exemple au maître d'ouvrage puis dans la redevance payée par l'irrigant."),
    ("Transfert", "Argent qui passe d'un acteur à un autre (subvention, redevance) sans créer ni détruire de richesse : neutre dans la VAN économique."),
    ("Coût d'opportunité", "Ce que l'eau aurait rapporté dans son meilleur autre usage (par exemple, l'électricité non produite)."),
    ("Séquence ERC", "Éviter, réduire, compenser les atteintes à l'environnement d'un ouvrage."),
    ("Analyse de sensibilité", "Refaire le calcul en changeant une hypothèse (prix, climat) pour voir si la conclusion tient."),
    ("Analyse multicritère", "Comparer les scénarios sur plusieurs critères, chiffrés ou non, pondérés par les acteurs."),
]


def bilan_grille(coches: dict) -> dict:
    """Nombre d'éléments cochés et couverture par TERRITEAU."""
    tous = [x for _, items in GRILLE for x in items]
    return {"total": len(tous), "coches": sum(1 for x in tous if coches.get(x[0])),
            "territeau": {s: sum(1 for x in tous if x[3][0] == s) for s in ("oui", "partiel", "non")}}
