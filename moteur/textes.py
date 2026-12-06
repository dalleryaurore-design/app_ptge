# -*- coding: utf-8 -*-
"""Textes de l'interface : statuts des données, explications à trois niveaux, types d'ateliers."""

STATUTS = {
    "observee": {"libelle": "Donnée observée", "badge": "success", "rang": 1},
    "locale": {"libelle": "Donnée locale renseignée", "badge": "success", "rang": 2},
    "regionale": {"libelle": "Référence régionale", "badge": "info", "rang": 3},
    "nationale": {"libelle": "Référence nationale", "badge": "info", "rang": 4},
    "estimation": {"libelle": "Estimation ou approximation", "badge": "warning", "rang": 5},
    "manquante": {"libelle": "Donnée manquante (valeur par défaut)", "badge": "error", "rang": 6},
}
CONFIANCE = {"elevee": "Confiance élevée", "moyenne": "Confiance moyenne", "faible": "Confiance faible"}
ETATS_HYPOTHESE = {"validee": ("Validée", "success"), "a_examiner": ("À examiner", "info"),
                   "contestee": ("Contestée", "error"), "proposee": ("Proposée", "new")}

# Explications à trois niveaux : comprendre, méthode, expertise
EXPLICATIONS = {
    "va": {
        "titre": "Valeur ajoutée agricole",
        "comprendre": "La richesse créée par les exploitations du territoire : ce qu'elles produisent moins ce qu'elles achètent pour produire. Elle rémunère le travail, le capital et l'impôt. On la compare toujours à la référence sans PTGE.",
        "methode": "VA = production (cultures et atelier d'élevage) − charges opérationnelles − coût de l'eau − charges des leviers − part fixe ASA − 60 % des charges de structure (part des consommations intermédiaires, RICA). Les aides sont exclues. Somme sur les exploitations types × nombre d'exploitations, moyenne pondérée des années types (médiane 70 %, sèche 1/5 20 %, sèche 1/10 10 %).",
        "expertise": "Onglet « Types » de l'export Excel : produit, charges et VA par type et par année ; formules vivantes. Code : moteur/exploitation.py, fonction simuler.",
    },
    "revenu": {
        "titre": "Revenu disponible agricole",
        "comprendre": "Ce qui reste aux exploitants pour vivre et investir, après les charges et le remboursement des emprunts. C'est l'indicateur de viabilité des exploitations.",
        "methode": "EBE = marge brute + atelier + aides − charges de structure − part fixe ASA − charges des leviers (nettes d'aides). Revenu = EBE − annuités existantes − annuités des investissements des leviers (nettes de subvention, taux privé). Seuil de viabilité : 15 000 € par UTA familiale (hypothèse à discuter), comparé au revenu moyen pluriannuel (années types pondérées).",
        "expertise": "Onglet « Types » de l'export : EBE, revenu, seuil par type et par année.",
    },
    "preleve": {
        "titre": "Prélèvements et consommation",
        "comprendre": "Le volume pompé n'est pas le volume perdu pour la rivière : une partie retourne au milieu (drainage). Une économie de prélèvement n'est pas une économie équivalente pour la ressource.",
        "methode": "Volume prélevé = volume apporté à la parcelle ÷ efficience du matériel. Volume consommé = volume apporté × part consommée (85 %, hypothèse contestée en séance). Prélèvement à l'étiage dans le milieu = prélèvement agricole − eau issue des retenues et de la REUT + eau potable + industrie.",
        "expertise": "Onglets « Indicateurs » (prélèvements par année type) et « Types » (volumes attribués et prélevés par exploitation type) de l'export Excel.",
    },
    "van_eco": {
        "titre": "Valeur actuelle nette économique (collectivité)",
        "comprendre": "Le programme crée-t-il plus de richesse qu'il n'en coûte, pour la société dans son ensemble ? Positive : oui. Les subventions n'y comptent pas : elles passent d'une poche à l'autre.",
        "methode": "VAN = Σ montée en charge(t) × [ΔVA agricole + Δtransferts liés à l'eau (redevance, tarifs) + ΔVA des filières − fonctionnement des ouvrages] ÷ (1 + 2,5 %)^t − investissements bruts (renouvellements compris), sur la durée d'analyse (40 ans par défaut, guide INRAE). Effets induits sur le tertiaire présentés à part.",
        "expertise": "Onglet « VAN » de l'export : flux annuels et formule VAN du tableur, recalculables.",
    },
    "van_privee": {
        "titre": "Valeur actuelle nette financière (irrigants)",
        "comprendre": "Les irrigants ont-ils intérêt à s'engager ? Cette fois les aides comptent, car elles réduisent ce qu'ils paient.",
        "methode": "VAN = Σ montée en charge(t) × ΔEBE des exploitations irrigantes ÷ (1 + 6 %)^t − investissements à leur charge nets de subvention, sur 20 ans.",
        "expertise": "Onglet « VAN » de l'export.",
    },
    "cout_m3": {
        "titre": "Coût par m³ économisé ou mobilisé",
        "comprendre": "Combien coûte, chaque année, un mètre cube gagné pour le territoire. Permet de classer les actions entre elles (coût-efficacité).",
        "methode": "Coût annuel = investissements annualisés (2,5 %, durée de vie de chaque équipement) + fonctionnement. Volume gagné en année médiane = baisse du besoin des cultures (V95) + volume mobilisé (retenues × remplissage, REUT) + économies d'eau potable.",
        "expertise": "Onglet « Leviers » de l'export ; chaque levier est aussi évalué seul face à la référence.",
    },
    "cout_public": {
        "titre": "Coût public",
        "comprendre": "Ce que paient les financeurs publics (agence de l'eau, région, FEADER) en subventions, sur la durée de l'analyse.",
        "methode": "Somme actualisée (2,5 %) des subventions d'investissement, renouvellements compris, et des aides annuelles (paiements pour services environnementaux).",
        "expertise": "Onglet « Acteurs » de l'export.",
    },
    "sous_seuil": {
        "titre": "Exploitations sous le seuil de revenu",
        "comprendre": "Combien d'exploitations ne dégagent pas un revenu suffisant pour rémunérer le travail familial. C'est un indicateur d'équité et de vulnérabilité, pas de rentabilité.",
        "methode": "Une exploitation type est sous le seuil si son revenu disponible moyen pluriannuel (médiane 70 %, sèche 1/5 20 %, sèche 1/10 10 %) est inférieur à 15 000 € × UTA familiales. Une année sèche isolée sous le seuil relève de la résilience, mesurée à part. Toutes les exploitations d'un type sont comptées ensemble (limite de l'approche par types).",
        "expertise": "Onglet « Types » de l'export, colonne « sous seuil ».",
    },
    "va_filieres": {
        "titre": "Valeur ajoutée des filières",
        "comprendre": "La richesse créée en aval par la collecte, la transformation et la vente des productions du territoire. On additionne des valeurs ajoutées, jamais des chiffres d'affaires successifs.",
        "methode": "VA filière = volume collecté × VA par unité de l'opérateur. Un outil passe « sous le seuil » si son volume tombe sous une part de son volume actuel (75 % par défaut) : la perte n'est alors plus proportionnelle (risque de fermeture).",
        "expertise": "Onglet « Indicateurs » de l'export (valeur ajoutée et emplois des filières) ; écran ANALYSE · Analyses · Filières et territoire.",
    },
    "valeur_marginale": {
        "titre": "Valeur marginale de l'eau",
        "comprendre": "Ce que rapporterait un mètre cube de plus à l'exploitation. Élevée : l'eau manque et vaut cher ; proche de zéro : l'exploitation est à son optimum.",
        "methode": "Gain net de la dernière tranche de 10 mm irriguée (ou de la prochaine, si le volume est épuisé), en € par m³ prélevé, après énergie, redevance et tarifs.",
        "expertise": "Courbes rendement-volume (Y0, Ymax, V95) par culture et sol ; remplacées par les abaques OPTIRRIG dès leur livraison.",
    },
}

# Types d'ateliers (AG-EAU-RA, préparer une séance)
ATELIERS = [
    {"id": "diagnostic", "titre": "Partager le diagnostic et les enjeux", "etape": 1, "duree": "2 h 30",
     "objectif": "Partager une même lecture du territoire et valider la liste des enjeux.",
     "deroule": ["Accueil, rappel de la démarche et des acquis (15 min)", "Le territoire en quatre chiffres : tableau de bord (15 min)",
                 "Tables thématiques : chacun complète ou corrige les constats (45 min)", "Restitution et priorisation des enjeux (45 min)",
                 "Validation des enjeux et suite (30 min)"],
     "preparer": ["Tableau de bord à jour", "Fiches des exploitations types", "Liste des enjeux proposés", "Formulaire de collecte des chiffres locaux"],
     "scenarios": [], "questions": ["Les constats correspondent-ils à ce que vous observez ?", "Quels enjeux manquent ?", "Quelles données locales pouvez-vous apporter ?"],
     "ecran": "accueil"},
    {"id": "reference", "titre": "Discuter et valider le scénario de référence", "etape": 2, "duree": "2 h 30",
     "objectif": "S'accorder sur ce que devient le territoire sans nouveau programme d'actions.",
     "deroule": ["Rappel des acquis (15 min)", "Présentation des hypothèses de la référence, une à une (30 min)",
                 "Questions et contestations tracées (45 min)", "Effet des hypothèses contestées sur les résultats (30 min)", "Validation (30 min)"],
     "preparer": ["Hypothèses de référence et leur statut", "Trajectoires centrale et de stress", "Hypothèses contestées et leur effet"],
     "scenarios": ["S0"], "questions": ["L'adaptation spontanée retenue est-elle réaliste ?", "Quelle période de référence pour les prix ?", "Quel climat retenir comme central ?"],
     "ecran": "sujets"},
    {"id": "scenarios", "titre": "Comparer les scénarios", "etape": 3, "duree": "3 h",
     "objectif": "Comprendre les conséquences de deux ou trois scénarios et les faire évoluer.",
     "deroule": ["Rappel des acquis et des controverses (15 min)", "Présentation des scénarios (30 min)", "Questions, zoom sur les effets (30 min)",
                 "Sous-groupes : tester une variante (45 min)", "Plénière : qui gagne, qui perd (40 min)", "Propositions et suite (20 min)"],
     "preparer": ["Deux ou trois scénarios calculés", "Fiches leviers", "Variantes possibles à tester"],
     "scenarios": ["S0", "S1", "S2", "S3"], "questions": ["Quel scénario vous paraît le plus réaliste ?", "Qui supporte l'effort ?", "Quelles conditions pour qu'il soit acceptable ?"],
     "ecran": "comparer"},
    {"id": "effets", "titre": "Discuter les effets économiques et financiers", "etape": 3, "duree": "2 h 30",
     "objectif": "Approfondir les effets sur les exploitations, les filières et les finances publiques.",
     "deroule": ["Rappel (15 min)", "Effets par type d'exploitation (40 min)", "Effets sur les filières et seuils (30 min)", "Qui paie, qui bénéficie (40 min)", "Synthèse (25 min)"],
     "preparer": ["Scénarios comparés", "Décomposition des écarts", "Matrice des coûts et bénéfices par acteur"],
     "scenarios": ["S0", "S1", "S2", "S3"], "questions": ["Les résultats par type vous semblent-ils plausibles ?", "Quelles filières sont menacées ?"],
     "ecran": "comprendre"},
    {"id": "repartition", "titre": "Négocier les règles de répartition", "etape": 3, "duree": "3 h",
     "objectif": "Comparer plusieurs règles de partage d'un même volume et en discuter les effets.",
     "deroule": ["Rappel du volume disponible et des contraintes (15 min)", "Présentation de trois règles simples (30 min)",
                 "Effets par type et équité (45 min)", "Règles combinées : plancher, réallocation (45 min)", "Propositions (45 min)"],
     "preparer": ["Volume total disponible par année type", "Fiches des règles", "Besoins par type"],
     "scenarios": ["S0"], "questions": ["Quelle règle vous paraît juste ?", "Quel effort chacun peut-il supporter ?", "Un plancher garanti est-il nécessaire ?"],
     "ecran": "repartition"},
    {"id": "actions", "titre": "Choisir les actions", "etape": 3, "duree": "3 h",
     "objectif": "Retenir un programme d'actions cohérent.",
     "deroule": ["Rappel (15 min)", "Coût-efficacité des leviers (30 min)", "Analyse multicritère par collège (60 min)", "Construction du programme (60 min)", "Engagements provisoires (15 min)"],
     "preparer": ["Coût-efficacité par levier", "Analyse multicritère", "Scénarios non dominés"],
     "scenarios": ["S1", "S2", "S3"], "questions": ["Quelles actions font consensus ?", "Lesquelles restent en débat ?"],
     "ecran": "comparer"},
    {"id": "financement", "titre": "Discuter les financements", "etape": 4, "duree": "2 h",
     "objectif": "Répartir les coûts entre financeurs et bénéficiaires.",
     "deroule": ["Rappel (10 min)", "Coût complet et reste à charge par acteur (40 min)", "Récupération des coûts des ouvrages (30 min)", "Pistes de financement (40 min)"],
     "preparer": ["Matrice des coûts par acteur", "Récupération des coûts", "Taux d'aide minimal"],
     "scenarios": ["S1", "S3"], "questions": ["Qui finance quoi ?", "Le tarif couvre-t-il le fonctionnement ?"],
     "ecran": "comprendre"},
    {"id": "suivi", "titre": "Suivre les engagements", "etape": 4, "duree": "1 h 30",
     "objectif": "Faire le point annuel sur les engagements pris.",
     "deroule": ["Rappel des engagements (15 min)", "Point par engagement (45 min)", "Écarts et ajustements (30 min)"],
     "preparer": ["Registre des engagements", "Indicateurs de suivi"],
     "scenarios": [], "questions": ["Qu'est-ce qui a avancé ?", "Qu'est-ce qui bloque ?"],
     "ecran": "registre"},
]

ETAPES_PTGE = [
    (1, "Périmètre, gouvernance et état des lieux"),
    (2, "Diagnostic et scénario de référence"),
    (3, "Scénarios et programme d'actions"),
    (4, "Mise en œuvre, financement et suivi"),
]
