# -*- coding: utf-8 -*-
"""Génère le script oral de présentation de TERRITEAU (Word).

    python docs/livrables/generer_script_oral.py
"""
import os
import sys

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ICI)
from _outils_docx import (GRIS, didascalie, encadre, h, nouveau, numeros, page_titre, para, puces,  # noqa: E402
                          sommaire, tableau)

DATE = "décembre 2026"


def dire(d, *paragraphes):
    for t in paragraphes:
        para(d, t)


def questions(d, items):
    encadre(d, "Questions à poser au groupe", items, fond="FFF6E5", bord="B34000")


def main():
    d = nouveau("TERRITEAU – script de présentation")
    page_titre(d, "Script de présentation · document de travail",
               "Présenter TERRITEAU",
               "Ce que je dis pour expliquer comment j'ai construit l'application, comment elle fonctionne et comment "
               "l'enrichir ensemble",
               ["Pour une séance de travail avec les collègues de l'INRAE et le développeur",
                "Durée totale visée : environ 1 h 10 de présentation et démonstration, puis 40 min d'échange",
                f"Version du {DATE}",
                "Le texte en romain est à dire ; ▸ les lignes en vert sont des indications de mise en scène (écran à "
                "montrer, geste) ; les encadrés orange sont les questions à poser au groupe."])
    sommaire(d)

    h(d, "Déroulé et minutage")
    tableau(d, ["Partie", "Contenu", "Durée"], [
        ["1", "Ouverture : pourquoi on est là", "3 min"],
        ["2", "Le problème que l'outil cherche à résoudre", "5 min"],
        ["3", "Comment j'ai construit l'application", "8 min"],
        ["4", "Ce que prend en compte l'analyse économique", "15 min"],
        ["5", "Démonstration de ANALYSE (bureau d'études)", "10 min"],
        ["6", "Démonstration d'AG-EAU-RA : ce que l'animateur peut faire", "12 min"],
        ["7", "Le territoire test Garonne Amont", "7 min"],
        ["8", "Limites, chantiers et répartition du travail", "8 min"],
        ["9", "Conclusion", "2 min"],
        ["", "Échange libre", "40 min"],
    ], [1.5, 12, 3.1])
    encadre(d, "Avant la séance", [
        "Lancer l'application (`python app.py`) et ouvrir deux onglets : ANALYSE et AG-EAU-RA.",
        "Cliquer sur « Réinitialiser la démonstration » sur l'accueil d'AG-EAU-RA pour partir d'un état propre.",
        "Ouvrir la carte du territoire Garonne Amont, avec l'indicateur « Surface irriguée estimée » sélectionné.",
        "Avoir sous la main la note méthodologique (PDF) et l'export Excel.",
        "Rappeler en début de séance que le territoire « Val de Lise » est **fictif** : aucun chiffre de la "
        "démonstration n'est une référence.",
    ])

    # ------------------------------------------------------------------------------------------------------------
    h(d, "1. Ouverture : pourquoi on est là (3 min)")
    didascalie(d, "À l'écran : page d'accueil d'AG-EAU-RA.")
    dire(d,
         "Merci d'être là. L'objectif de cette séance n'est pas de vous présenter un produit fini, mais de vous "
         "montrer où j'en suis, de vous expliquer les choix que j'ai faits, et surtout de travailler ensemble sur ce "
         "qu'il faut corriger, compléter ou abandonner.",
         "L'application s'appelle TERRITEAU. Elle sert à faire l'analyse socio-économique d'un PTGE à "
         "composante agricole, selon votre guide, et à mettre cette analyse au service de la concertation. Deux noms, "
         "parce qu'il y a deux publics : ANALYSE pour celui qui fait l'analyse, AG-EAU-RA pour celui qui anime les "
         "ateliers.",
         "Je vais faire en trois temps : d'abord le pourquoi et le comment de la construction, ensuite le cœur "
         "économique, c'est-à-dire ce que l'outil prend en compte et ce qu'il ne prend pas en compte, enfin une "
         "démonstration et l'état du territoire test, Garonne Amont. Je garde une bonne demi-heure à la fin pour "
         "vos remarques et pour qu'on se répartisse le travail avec le développeur.")

    # ------------------------------------------------------------------------------------------------------------
    h(d, "2. Le problème que l'outil cherche à résoudre (5 min)")
    dire(d,
         "Dans un PTGE, l'analyse économique arrive souvent tard, sous la forme d'un rapport épais, quand les "
         "scénarios sont déjà presque arrêtés. Elle est difficile à discuter en atelier : les participants voient un "
         "chiffre de VAN, mais ne savent pas d'où il vient, qui gagne, qui perd, et ce qui changerait si on modifiait "
         "une hypothèse.",
         "Votre guide pose très bien les principes : comparer un scénario avec projet à un scénario de référence sans "
         "projet, raisonner sur une longue durée, distinguer le point de vue de la collectivité et celui de chaque "
         "acteur, regarder la répartition des effets. Mais entre les principes et un atelier avec des irrigants, des "
         "associations, des élus et l'agence de l'eau, il manque un outil.",
         "Je me suis donc fixé quatre exigences :")
    numeros(d, ["**appliquer le guide fidèlement**, au point de retrouver ses exemples chiffrés ;",
                "**recalculer en direct**, en une fraction de seconde, pour pouvoir tester une idée pendant l'atelier ;",
                "**montrer qui paie et qui gagne**, et jamais seulement un chiffre global ;",
                "**rendre chaque hypothèse visible et contestable**, avec sa source et son statut."])
    dire(d, "Tout le reste découle de ces quatre exigences.")

    # ------------------------------------------------------------------------------------------------------------
    h(d, "3. Comment j'ai construit l'application (8 min)")
    h(d, "3.1 Partir du guide, pas de l'interface", 2)
    dire(d,
         "J'ai commencé par le guide, pas par les écrans. J'ai repris ses formules (VAN, FNTA, annuité d'emprunt, "
         "taux de subvention d'équilibre, les quatre cas « souhaitable / rentable ») et je les ai programmées dans un "
         "module à part, avec un test automatique pour chaque exemple de l'annexe 6. Si quelqu'un modifie le code et "
         "que l'outil ne retrouve plus les chiffres du guide, le test échoue. C'est notre garde-fou méthodologique.")
    h(d, "3.2 Un moteur léger plutôt qu'un modèle lourd", 2)
    dire(d,
         "Deuxième choix : le moteur doit être léger. Je n'ai pas branché de solveur d'optimisation ni de modèle "
         "hydrologique. J'ai repris la logique de la note méthodologique SGPE : l'eau est affectée par tranches de "
         "10 mm, dans l'ordre de ce qu'elles rapportent. C'est transparent, on peut l'expliquer à un agriculteur, et "
         "un calcul complet prend un dixième de seconde.",
         "Ce moteur ne remplace pas vos modèles : il les utilise. La réponse des rendements à l'eau vient des abaques "
         "OPTIRRIG quand ils existent ; les besoins en eau viennent de CropWat, le package de l'UMR G-EAU qui applique la méthode FAO ; les résultats d'un modèle hydrologique "
         "comme MAELIA pourront être importés. L'application est la couche économique et de concertation "
         "au-dessus de ces modèles.")
    h(d, "3.3 Deux espaces, un seul moteur", 2)
    dire(d,
         "Troisième choix : séparer le travail d'analyse et le travail d'animation, mais avec le même moteur et les "
         "mêmes données. Le bureau d'études prépare et vérifie dans ANALYSE. L'animateur montre et fait réagir dans "
         "AG-EAU-RA. Quand un participant propose une variante en atelier, elle est enregistrée comme « exploratoire », et "
         "c'est le bureau d'études qui la vérifie ensuite. Il n'y a donc jamais deux versions des chiffres.")
    h(d, "3.4 Un territoire fictif pour mettre au point, puis un territoire réel", 2)
    dire(d,
         "Pour mettre au point le moteur, j'ai construit un territoire entièrement fictif, le « Val de Lise » : huit "
         "exploitations types, trois sous-bassins, quatre filières, quatre scénarios. Il est volontairement réaliste "
         "dans sa structure, mais aucun chiffre n'est une référence. Je le dis à chaque fois, et l'application "
         "l'affiche avec un badge « fictif ».",
         "Ensuite, je suis passé à un territoire réel, Garonne Amont, avec une règle stricte : **uniquement des "
         "données publiques, traitées par des scripts que n'importe qui peut relancer**. Et une deuxième règle : l'étude "
         "existante sur ce territoire ne sert qu'à **comparer** à la fin. Je ne prends aucune de ses valeurs comme "
         "hypothèse. Je veux savoir si l'outil retrouve seul des ordres de grandeur cohérents.")
    h(d, "3.5 La technique, en deux phrases", 2)
    dire(d,
         "C'est un site web en Python, avec le framework Flask, qui respecte le système de design de l'État. Pas de "
         "base de données pour l'instant : les données du territoire sont des fichiers JSON et CSV, et l'état du "
         "projet est un fichier historisé, où chaque modification est datée.")
    didascalie(d, "Si le développeur est présent : lui montrer l'arborescence moteur/, outils/, donnees/, templates/, tests/.")
    questions(d, ["Le choix d'un moteur sans solveur vous paraît-il acceptable pour l'usage en concertation ?",
                  "Y a-t-il d'autres exemples chiffrés du guide (ou d'études réelles) qu'on devrait transformer en tests ?"])

    # ------------------------------------------------------------------------------------------------------------
    h(d, "4. Ce que prend en compte l'analyse économique (15 min)")
    dire(d, "C'est la partie la plus importante pour vous, parce que c'est là que vous pouvez corriger la méthode. "
            "Je vais la dérouler dans l'ordre du calcul.")
    h(d, "4.1 Tout est un écart à une référence", 2)
    dire(d,
         "Premier principe, celui du guide : on ne mesure jamais un scénario dans l'absolu. On mesure l'écart entre "
         "ce scénario et un **scénario de référence sans PTGE**.",
         "Et la référence n'est pas la situation actuelle. C'est ce qui se passerait de toute façon à l'horizon 2050 : "
         "le climat change, le volume prélevable baisse (20 % dans la démonstration), les prix et les charges "
         "évoluent, une partie des exploitants s'adapte spontanément (par exemple une partie du maïs passe au sorgho "
         "ou au tournesol en sec, plus ou moins selon le sol), et le nombre d'exploitations diminue.",
         "Chacune de ces composantes a trois variantes, et c'est un choix qu'on discute en atelier : c'est d'ailleurs "
         "l'objet de l'atelier type « Discuter et valider le scénario de référence ». Si la référence est trop "
         "pessimiste, tous les projets paraissent formidables ; si elle est trop optimiste, aucun ne passe. C'est "
         "souvent là que se joue le résultat.")
    h(d, "4.2 La variabilité du climat : trois années types", 2)
    dire(d,
         "Chaque scénario est calculé pour trois années : une année médiane, une année sèche qui revient une fois "
         "sur cinq, et une année très sèche qui revient une fois sur dix, pondérées 70, 20 et 10 %. Les moyennes que "
         "l'outil affiche sont pondérées ainsi. Mais certains critères regardent exprès les années sèches : les "
         "prélèvements à l'étiage sont lus en année quinquennale sèche, la résilience en année décennale.")
    h(d, "4.3 De l'eau au rendement : les courbes rendement-volume", 2)
    dire(d,
         "Pour chaque culture et chaque type de sol, une courbe dit combien on récolte selon le volume d'eau apporté. "
         "Si on a un abaque OPTIRRIG, on l'utilise. Sinon, on a une courbe à trois points : le rendement en sec, le "
         "rendement maximal, et le volume qui permet d'atteindre 95 % du gain. La courbe est concave : les premiers "
         "millimètres rapportent plus que les derniers.",
         "Le climat, l'année et certains leviers déforment ces courbes : le pilotage réduit le volume nécessaire, "
         "l'esquive réduit le besoin du maïs mais aussi son rendement maximal, les couverts et la matière organique "
         "relèvent le rendement en sec.")
    didascalie(d, "Montrer dans ANALYSE > Hypothèses > Courbes rendement-volume.")
    h(d, "4.4 Combien d'eau, et pour qui : offre et répartition", 2)
    dire(d,
         "L'eau disponible pour l'agriculture, c'est le volume prélevable après la baisse réglementaire, ajusté par "
         "le climat et l'année, plus ce que les retenues et la réutilisation des eaux usées apportent. Une retenue de "
         "substitution retire d'autant les prélèvements d'été dans la rivière.",
         "Ce volume est ensuite partagé entre les exploitations types selon une **règle de répartition** : "
         "historique, au prorata des surfaces, des besoins, réduction uniforme, modulation selon les sols, ou selon la "
         "valeur de l'eau ; on peut ajouter un plancher garanti ou une réallocation en cours de campagne. J'insiste : "
         "ce sont des hypothèses à comparer, pas des recommandations ni du droit.")
    h(d, "4.5 Ce que fait chaque exploitation", 2)
    dire(d,
         "Chaque exploitation type reçoit son volume et l'affecte à ses cultures par tranches de 10 mm, en commençant "
         "par celles qui rapportent le plus par mètre cube. Elle s'arrête quand l'eau suivante coûte plus qu'elle ne "
         "rapporte, ou quand son volume est épuisé. On obtient ainsi les rendements, puis un compte de résultat "
         "complet : marge brute, EBE, revenu disponible, valeur ajoutée. On compare le revenu à un seuil (15 000 € par "
         "actif familial dans la démonstration) pour compter les exploitations en difficulté.",
         "Un point de méthode qui compte beaucoup : **je distingue les coûts réels des transferts**. L'énergie de "
         "pompage est un coût réel. La redevance, le tarif d'une retenue ou une tarification incitative sont des "
         "transferts : ils pèsent sur l'irrigant, mais l'argent ne disparaît pas pour la collectivité. Dans la VAN "
         "économique, ils sont donc neutres. Un test vérifie cette neutralité.")
    h(d, "4.6 Au-delà de l'exploitation : filières, emplois, eau, territoire", 2)
    dire(d,
         "Les volumes produits alimentent des filières (coopérative, station de semences, cave, légumerie) avec leur "
         "valeur ajoutée, leurs emplois et un seuil en dessous duquel l'outil signale qu'elles sont menacées. On "
         "suit aussi l'eau : attribuée, prélevée, consommée, restituée, la part qui vient du stockage, l'eau potable "
         "et l'industrie. Et tout est décliné par sous-bassin.",
         "Les effets induits sur le commerce et les services sont calculés avec un multiplicateur, mais **présentés à "
         "part** : je ne les mélange pas à la VAN principale, comme le recommande le guide.")
    h(d, "4.7 Les indicateurs de décision", 2)
    tableau(d, ["Indicateur", "Ce que je dis pour l'expliquer"], [
        ["VAN économique", "Est-ce que, pour la société dans son ensemble, le scénario crée plus de valeur qu'il ne coûte, sur 40 ans, au taux de 2,5 % ?"],
        ["VAN des irrigants / FNTA", "Est-ce que les irrigants y gagnent, avec leur propre taux (6 %) et leur horizon (20 ans), une fois payée leur part des investissements ?"],
        ["Les quatre cas du guide", "Souhaitable et rentable : réalisable. Souhaitable mais pas rentable : à aider. Rentable mais pas souhaitable : à dissuader. Ni l'un ni l'autre : à abandonner."],
        ["Taux de subvention d'équilibre", "Quel taux d'aide rend le projet juste rentable pour l'acteur privé ? (fonction prête, pas encore à l'écran)"],
        ["Coût public", "Combien les financeurs publics mettent, en valeur actualisée."],
        ["Coût-efficacité", "Combien coûte chaque m³ économisé ou mobilisé, levier par levier."],
        ["Récupération des coûts", "Le tarif d'une retenue couvre-t-il son fonctionnement ? son coût complet ?"],
        ["Qui paie, qui gagne", "Le tableau par acteur : irrigants, non-irrigants, gestionnaire, financeurs, filières, eau potable, milieux, économie locale."],
    ], [4.4, 12.2])
    h(d, "4.8 L'analyse multicritère : pas de note unique", 2)
    dire(d,
         "Enfin, neuf critères : revenu, emplois, valeur ajoutée, prélèvements à l'étiage, consommation d'eau, coût "
         "public, exploitations sous le seuil, équité entre types, résilience en année très sèche. **L'outil ne fait "
         "pas de note globale.** Chaque collège met ses propres poids et voit son classement. L'outil montre aussi les "
         "scénarios « non dominés », ceux qu'aucun autre ne bat partout, et combien de collèges placent chaque scénario "
         "en tête. C'est souvent plus utile en atelier qu'un classement unique : on voit où sont les désaccords.",
         "Et une analyse de sensibilité : la VAN est recalculée en faisant varier une hypothèse à la fois (prix, "
         "énergie, climat, adaptation spontanée, taux d'actualisation, baisse du volume prélevable). On voit tout de "
         "suite quelles hypothèses font basculer la conclusion.")
    h(d, "4.9 Ce que l'analyse ne prend pas en compte, aujourd'hui", 2)
    puces(d, ["les débits des rivières : ce n'est pas un modèle hydrologique ;",
              "la valeur monétaire des milieux : les bénéfices écologiques sont présentés en volumes, pas en euros ;",
              "l'effet des scénarios sur les prix agricoles (le territoire est « preneur de prix ») ;",
              "les comportements stratégiques et l'incertitude au sein d'une campagne, au-delà de la réallocation simplifiée."])
    questions(d, ["La pondération 70 / 20 / 10 des années types vous convient-elle, ou faut-il partir directement de "
                  "la série CropWat année par année ?",
                  "La séparation coûts réels / transferts est-elle bien conforme à votre lecture du guide ?",
                  "Faut-il monétariser certains bénéfices environnementaux, et avec quelles valeurs de référence ?",
                  "Quels critères manquent dans l'analyse multicritère ?"])

    # ------------------------------------------------------------------------------------------------------------
    h(d, "5. Démonstration de ANALYSE (10 min)")
    dire(d, "Je vous montre maintenant l'espace du bureau d'études. Il suit un parcours en six étapes.")
    didascalie(d, "ANALYSE > Projet. Montrer le périmètre, le niveau d'analyse et l'encadré « Qualité des données ».")
    dire(d,
         "La page Projet résume le territoire et propose trois niveaux d'analyse : rapide (quelques jours, données "
         "publiques et références par défaut), standard (quelques semaines, typologie validée en atelier, prix et "
         "coûts ajustés), approfondi (quelques mois, enquêtes, abaques OPTIRRIG locaux, résultats hydrologiques). "
         "L'encadré « Qualité des données » compte les hypothèses par statut : observée, locale, régionale, nationale, "
         "estimation, manquante. Une estimation n'est jamais présentée comme une observation.")
    didascalie(d, "ANALYSE > Diagnostic, puis Typologie.")
    dire(d,
         "Le diagnostic répond à la question : qui dépend de l'eau, et à quel point ? Exploitations, filières et "
         "sous-bassins en situation critique. La typologie présente chaque exploitation type avec son assolement et "
         "ses résultats.")
    didascalie(d, "ANALYSE > Hypothèses. Changer la trajectoire climatique, recalculer, puis modifier un prix et revenir au défaut.")
    dire(d,
         "Ici, on règle la référence et on modifie n'importe quelle hypothèse. Chaque hypothèse affiche sa valeur par "
         "défaut, sa source, son statut. On peut toujours revenir au défaut. Le graphique montre la référence selon "
         "la trajectoire climatique.")
    didascalie(d, "ANALYSE > Scénarios. Ouvrir S1, montrer les leviers et leurs paramètres, puis le catalogue.")
    dire(d,
         "Un scénario est une combinaison de leviers : pilotage, matériel efficient, esquive, sorgho, soja, sols, "
         "retenues, réutilisation des eaux usées, fuites d'eau potable, tarification. Pour chacun : taux d'adoption, "
         "taux d'aide, durée de déploiement. C'est aussi ici qu'on vérifie et qu'on valide les variantes venues "
         "d'AG-EAU-RA.")
    didascalie(d, "ANALYSE > Analyses. Parcourir : intérêt collectif / irrigants, qui paie qui gagne, coût-efficacité, collèges, sensibilité.")
    dire(d,
         "L'écran Analyses rassemble tous les indicateurs dont je vous ai parlé. Je vous montre en particulier le "
         "tableau « qui paie, qui gagne », le classement des leviers par coût au m³, les classements par collège et le "
         "graphique de sensibilité.")
    didascalie(d, "ANALYSE > Rapport, puis Export Excel. Ouvrir la feuille VAN du classeur.")
    dire(d,
         "Enfin, le rapport, en version synthèse ou détaillée, imprimable en PDF, et l'export Excel. J'insiste sur "
         "l'Excel : les formules y sont vivantes. Un économiste peut refaire le calcul de la VAN sans lire une ligne de "
         "code. C'est notre deuxième garde-fou.")

    # ------------------------------------------------------------------------------------------------------------
    h(d, "6. Démonstration d'AG-EAU-RA : ce que l'animateur peut faire (12 min)")
    dire(d, "Passons à l'animateur. Il ne fait pas de calcul lui-même : il prépare, il montre, il fait réagir, et il "
            "garde la trace de ce qui se dit.")
    didascalie(d, "AG-EAU-RA > Accueil.")
    dire(d,
         "L'accueil montre où en est la démarche, dans les quatre étapes d'un PTGE, et le territoire en quatre chiffres.")
    didascalie(d, "AG-EAU-RA > Préparer un atelier. Choisir « Comparer les scénarios ».")
    dire(d,
         "L'animateur choisit un des huit ateliers types : partager le diagnostic, valider la référence, comparer les "
         "scénarios, discuter les effets économiques, négocier les règles de répartition, choisir les actions, "
         "discuter les financements, suivre les engagements. Pour chacun, l'outil propose un déroulé, les questions à "
         "poser aux participants, ce qu'il faut préparer, et il récupère automatiquement les résultats utiles. "
         "L'animateur choisit les scénarios à afficher et crée la séance.")
    didascalie(d, "Créer la séance et l'ouvrir. Montrer les cartes de comparaison ; changer d'année (médiane, sèche 1/5).")
    dire(d,
         "En séance, chaque scénario est une carte avec six indicateurs : valeur ajoutée, revenu, emplois, "
         "prélèvements à l'étiage, exploitations sous le seuil, coût public, chacun avec son écart à la référence en "
         "vert ou en rouge. On peut passer de la moyenne à l'année sèche. Chaque indicateur a une explication à trois "
         "niveaux : Comprendre, Méthode, Expertise. On ne laisse personne avec un chiffre qu'il ne comprend pas.")
    didascalie(d, "Cliquer sur un scénario : décomposition de la valeur ajoutée, qui gagne qui paie, zoom sous-bassin, puis un type.")
    dire(d,
         "On peut ensuite descendre : d'où vient l'écart de valeur ajoutée, culture par culture ; qui gagne et qui "
         "paie ; ce qui se passe dans un sous-bassin ; et jusqu'au détail d'une exploitation type, culture par culture. "
         "C'est souvent là que les agriculteurs réagissent : « ce n'est pas comme ça chez moi ». Et c'est très bien : "
         "c'est comme ça qu'on améliore la typologie.")
    didascalie(d, "Ouvrir « Tester une variante ». Monter le pilotage à 80 %, ajouter 2 Mm³ de retenue, baisser l'aide à 30 %.")
    dire(d,
         "Le moment clé : un participant dit « et si on faisait plus de pilotage et une petite retenue ? ». "
         "L'animateur bouge les curseurs (pilotage, sorgho, esquive, volume de retenues, taux d'aide, ajustement du "
         "volume prélevable) et le résultat se recalcule immédiatement. Si l'idée est intéressante, on l'enregistre "
         "comme variante exploratoire, et le bureau d'études la vérifiera.")
    didascalie(d, "Section « Hypothèses et sujets » : contester le prix du maïs, cliquer sur « Les conclusions changent-elles avec cette valeur ? ».")
    dire(d,
         "Autre moment clé : quelqu'un conteste une hypothèse, par exemple le prix du maïs. L'animateur saisit la "
         "valeur proposée et l'outil dit tout de suite si la conclusion change. Souvent elle ne change pas, et le "
         "débat se déplace vers ce qui compte vraiment. Si elle change, on le note : c'est une controverse ouverte, "
         "à instruire.")
    didascalie(d, "AG-EAU-RA > Répartition. Comparer historique, surfaces, besoins, uniforme en année sèche 1/5.")
    dire(d,
         "L'écran Répartition pose la question « comment partager un volume limité ? ». Pour un même volume et une même "
         "année, il compare les règles : efficacité (revenu total), équité (dispersion des pertes), perte de revenu par "
         "type d'exploitation, et il alerte quand les règles divergent fortement pour un type. C'est un support pour "
         "négocier, pas pour trancher.")
    didascalie(d, "AG-EAU-RA > Registre, puis Compte rendu de la séance.")
    dire(d,
         "Enfin, le registre garde les propositions, les engagements, les réalisations, les enjeux du territoire, les "
         "controverses et le journal. Et le compte rendu de séance se pré-remplit en sept parties : objet, acquis, "
         "scénarios examinés, sujets en discussion, propositions et engagements, points restant à discuter, relevé de "
         "l'animateur. L'animateur complète et valide.")
    questions(d, ["Les huit ateliers types correspondent-ils à ce que vous voyez sur le terrain ?",
                  "Quels curseurs faudrait-il ajouter à la variante en séance ?",
                  "Qui doit pouvoir valider une variante ou une hypothèse : le bureau d'études, le comité de pilotage ?"])

    # ------------------------------------------------------------------------------------------------------------
    h(d, "7. Le territoire test Garonne Amont (7 min)")
    didascalie(d, "ANALYSE > Carte du territoire. Montrer le périmètre, puis les indicateurs un par un.")
    dire(d,
         "Voici où en est le territoire réel. Quatre briques sont faites, toutes à partir de données publiques.",
         "**Le périmètre**, reconstruit à partir du référentiel hydrographique du Sandre : le bassin de la Garonne "
         "jusqu'à la confluence de la Louge et de la Nère, plus le périmètre du canal de Saint-Martory. On trouve 469 "
         "communes, pour 472 annoncées par le PTGE.",
         "**L'assolement**, avec le RPG 2024 : environ 266 000 ha déclarés dans le périmètre élargi, dont 16 000 ha de "
         "maïs, 2 200 de sorgho et 2 100 de soja. Le RPG ne dit pas ce qui est irrigué.",
         "**Les surfaces irriguées**, avec le recensement agricole 2020 : la part irriguée de chaque commune, appliquée "
         "à sa surface agricole. Un tiers des communes sont sous secret statistique ; pour elles, j'impute à partir des "
         "cultures d'été et du taux observé dans le sous-bassin. On arrive à environ 11 700 ha irrigués. Pour "
         "comparaison seulement, l'étude de 2020 en annonçait 11 600 : on est dans le même ordre de grandeur sans "
         "l'avoir utilisée.",
         "**Les besoins en eau**, avec CropWat : un bilan hydrique FAO par maille SAFRAN et par culture, irrigué dès que "
         "la réserve facilement utilisable est épuisée, avec la réserve utile des sols de chaque maille. Une "
         "seconde simulation sans irrigation donne le rendement en sec, ce qui fournit déjà un premier point des "
         "courbes rendement-volume. Le calcul tourne sur 2003–2022 : il donnera l'année médiane, l'année sèche une "
         "fois sur cinq et une fois sur dix, qui deviendront nos trois années types. Pour le climat, j'utilise pour "
         "l'instant la réanalyse ERA5 ; je passerai à SAFRAN dès que j'aurai les fichiers de Météo-France.",
         "Et c'est là que je compte sur vous : CropWat donne le besoin et une réponse du rendement simplifiée, celle de "
         "la FAO. **Les abaques OPTIRRIG** doivent la remplacer : l'outil est déjà prêt à les lire, culture par culture "
         "et sol par sol.",
         "Ce qui reste à faire : la typologie des exploitations, le passage du besoin net au volume prélevé, les "
         "volumes prélevables, puis le raccordement de tout cela au moteur.")
    questions(d, ["Les dates de semis retenues pour CropWat (maïs 20 avril, tournesol 10 avril, soja 5 mai, sorgho 10 mai) "
                  "sont-elles plausibles pour le territoire ?",
                  "Quelles données d'efficience et de restriction utiliser pour passer au volume brut ?",
                  "Avez-vous accès à des données SRISE / DRAAF ou OUGC pour vérifier les surfaces irriguées ?"])

    # ------------------------------------------------------------------------------------------------------------
    h(d, "8. Limites, chantiers et répartition du travail (8 min)")
    dire(d, "Je termine par ce qui ne va pas encore, parce que c'est là que j'ai besoin de vous.")
    tableau(d, ["Chantier", "Ce qu'il faut faire", "Qui (proposition)"], [
        ["Abaques OPTIRRIG", "Produire les abaques culture × sol × année type pour Garonne Amont", "INRAE"],
        ["CropWat", "Valider les paramètres de culture, les dates de semis et la réserve utile ; climat SAFRAN-SIM2 ; efficience, restrictions, DRIAS", "INRAE + moi"],
        ["Typologie", "Méthode de construction automatique (RICA, RPG, RA, SRISE) puis validation", "INRAE + moi, bureau d'études"],
        ["Méthode ACB", "Relire les formules, la référence, les années types, la neutralité des transferts", "INRAE"],
        ["Module ACB générique", "Brancher VAN par acteur, FNTA, taux de subvention d'équilibre sur les écrans et le rapport", "Développeur"],
        ["Territoire réel", "Raccorder les données Garonne Amont au moteur ; volumes prélevables", "Développeur + moi"],
        ["Hydrologie", "Format d'import des résultats MAELIA / HMUC", "INRAE + développeur"],
        ["Données partagées", "Échange avec Grist pour que chacun puisse saisir et relire les hypothèses", "Développeur"],
        ["Déploiement", "Mise en ligne, comptes, sauvegardes", "Développeur"],
        ["Rapport", "Rapport Word et PDF, présentation, versions synthèse et détaillée", "Moi + développeur"],
    ], [3.6, 9, 4])
    dire(d,
         "Pour le développeur, deux règles de travail que je propose : toute modification du moteur garde les tests "
         "au vert, en particulier ceux de l'annexe 6 ; et toute nouvelle donnée arrive avec un script reproductible, "
         "sa source et sa date.",
         "Pour les collègues de l'INRAE, je propose de relire la note méthodologique d'ici notre prochaine séance, en "
         "annotant directement le document, et de nous concentrer d'abord sur trois points : la référence, les années "
         "types, et la typologie.")

    # ------------------------------------------------------------------------------------------------------------
    h(d, "9. Conclusion (2 min)")
    dire(d,
         "Pour résumer : TERRITEAU applique votre guide, recalcule en direct, montre qui paie et qui gagne, et "
         "rend chaque hypothèse visible et contestable. Le moteur fonctionne sur un territoire fictif, et le territoire "
         "réel avance avec des données publiques et des scripts reproductibles.",
         "Ce dont j'ai besoin maintenant, c'est votre regard critique sur la méthode, vos modèles pour remplacer mes "
         "hypothèses par des valeurs solides, et une répartition claire du travail avec le développeur. Merci, je vous "
         "laisse la parole.")

    # ------------------------------------------------------------------------------------------------------------
    h(d, "Annexe A – Questions probables et éléments de réponse")
    tableau(d, ["Question", "Élément de réponse"], [
        ["« Pourquoi pas un vrai modèle d'optimisation ? »",
         "Pour la transparence et la vitesse : l'allocation par tranches de 10 mm donne, à 10 mm près, le même optimum qu'un solveur tant que les courbes sont concaves, s'explique en atelier et recalcule en 0,1 s."],
        ["« Vos chiffres de démonstration sont-ils réalistes ? »",
         "Ils sont plausibles dans leur structure mais fictifs. Ils servent à tester le moteur, pas à conclure."],
        ["« Pourquoi ne pas reprendre les chiffres de l'étude existante ? »",
         "Pour tester l'outil de façon indépendante : l'étude sert de point de comparaison à la fin, pas d'hypothèse."],
        ["« Les subventions n'apparaissent pas dans la VAN économique ? »",
         "Non, ce sont des transferts entre acteurs ; elles apparaissent dans la VAN des acteurs et dans le coût public."],
        ["« Et l'environnement ? »",
         "Présenté en volumes (prélèvements à l'étiage, consommation) dans l'analyse multicritère ; pas monétarisé à ce stade."],
        ["« Pourquoi pas de note globale ? »",
         "Parce que la pondération des critères est un choix politique propre à chaque collège ; l'outil montre les classements de chacun et les scénarios non dominés."],
        ["« Qui peut modifier les hypothèses ? »",
         "Le bureau d'études dans ANALYSE ; en atelier, on peut proposer et contester, la modification est tracée et vérifiée."],
        ["« Que se passe-t-il si le climat est pire que prévu ? »",
         "On change la trajectoire de la référence (limite, centrale, stress) et l'analyse de sensibilité montre l'effet sur la VAN."],
    ], [5.6, 11])

    h(d, "Annexe B – Glossaire")
    tableau(d, ["Terme", "Définition courte"], [
        ["ACB", "Analyse coûts-bénéfices : comparaison actualisée des coûts et bénéfices d'un projet et d'une référence."],
        ["VAN", "Valeur actualisée nette : somme des écarts annuels (avec − sans projet), actualisés."],
        ["FNTA", "Flux net de trésorerie actualisé d'un acteur privé, sur son horizon et à son taux."],
        ["V95", "Volume d'eau qui permet d'atteindre 95 % du gain de rendement maximal."],
        ["Y0 / Ymax", "Rendement en sec / rendement maximal irrigué."],
        ["EBE", "Excédent brut d'exploitation."],
        ["RFU", "Réserve facilement utilisable du sol ; CropWat déclenche l'irrigation quand elle est épuisée."],
        ["P80 / P90", "Valeur dépassée une année sur cinq / une année sur dix."],
        ["RPG", "Registre parcellaire graphique : parcelles déclarées à la PAC."],
        ["RA 2020", "Recensement agricole 2020 (Agreste)."],
        ["SAFRAN", "Réanalyse climatique de Météo-France, maille de 8 km."],
        ["CropWat", "Package R de l'INRAE (UMR G-EAU) qui applique le bilan hydrique FAO-56 et la réponse du rendement à l'eau (FAO-33/66)."],
        ["OPTIRRIG", "Modèle INRAE de simulation des rendements selon les stratégies d'irrigation (abaques)."],
        ["Non dominé", "Scénario qu'aucun autre ne bat sur tous les critères à la fois."],
    ], [3.2, 13.4])
    para(d, "Ce script est un support : il est fait pour être raccourci, réordonné et complété après la séance.",
         italique=True, taille=9.5, couleur=GRIS)

    sortie = os.path.join(ICI, "TERRITEAU_script_presentation.docx")
    d.save(sortie)
    print(sortie)


if __name__ == "__main__":
    main()
