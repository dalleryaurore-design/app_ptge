# -*- coding: utf-8 -*-
"""
Schéma du document Grist national « TERRITEAU – PTGE »
=====================================================
Source unique de la structure : la création des tables (construire.py), les règles d'accès (acces.py), le dictionnaire des
données (docs/grist_dictionnaire.md) et le connecteur de l'application (moteur/grist_ref.py) lisent ce fichier.

Conventions
* Chaque table territoriale porte une colonne ``PTGE`` (référence directe vers la table PTGE), même si elle référence aussi
  un scénario, une séance ou un type : c'est elle que filtrent les règles d'accès et la synchronisation.
* Les tables nationales (``national=True``) n'ont pas de PTGE obligatoire et sont en lecture seule hors SGPE.
* Codes métier stables (``Code``) pour les échanges avec TERRITEAU ; identifiants internes Grist pour les références.
* Unité canonique des volumes : m³ (``Volume_m3``) ; l'affichage en Mm³ est une colonne formule.
* Statut de la donnée (d'où vient-elle) ≠ statut de validation (qu'en a décidé l'instance).
* Versionnement : une donnée validée n'est jamais modifiée ; on crée une nouvelle ligne qui la « remplace » (colonne
  ``Remplace``) et l'ancienne passe à « obsolète » (règle d'accès + journal). Chaque ligne garde ``Version``.
"""
from __future__ import annotations

import json
from typing import Dict, List, Optional

SCHEMA_VERSION = "1.3.0"   # 1.3.0 (09/12/2026) : catalogue national des actions, financeurs du PTGE, filières décrites ; 1.2.0 (07/12/2026) : référentiel de coûts de l'irrigation (v3) ; 1.1.0 (07/12/2026) : programme d'actions, financements, grilles d'aide, bilans hydrologiques

STATUT_DONNEE = ["observée", "locale", "régionale", "nationale", "estimation", "manquante"]
STATUT_VALIDATION = ["proposé", "en cours", "validé", "contesté", "à vérifier", "obsolète", "rejeté"]
BASSINS = ["Adour-Garonne", "Loire-Bretagne", "Rhin-Meuse", "Rhône-Méditerranée", "Corse", "Seine-Normandie",
           "Artois-Picardie", "Outre-mer"]
ETATS_PTGE = ["non démarré", "émergence", "état des lieux et diagnostic", "élaboration", "validé", "mise en œuvre",
              "révision", "achevé", "abandonné"]
ETAPES = ["1", "2", "3", "4"]
STATUT_ETAPE = ["à venir", "en cours", "validé"]


class Col:
    """Une colonne : identifiant, type Grist (Text, Numeric, Int, Bool, Date, DateTime, Choice, ChoiceList, Ref, RefList,
    Attachments), libellé, description (dictionnaire), choix, table cible, formule."""

    def __init__(self, id: str, type: str = "Text", desc: str = "", label: Optional[str] = None, choices=None,
                 ref: Optional[str] = None, formula: Optional[str] = None, required: bool = False, show: str = "",
                 trigger: Optional[str] = None, lien: bool = False):
        self.id, self.type, self.desc, self.label = id, type, desc, label or id.replace("_", " ")
        self.choices, self.ref, self.formula, self.required, self.show = choices, ref, formula, required, show
        self.trigger, self.lien = trigger, lien   # trigger : valeur par défaut calculée à la création de la ligne

    def champs_grist(self) -> Dict:
        t = f"{self.type}:{self.ref}" if self.type in ("Ref", "RefList") else self.type
        f = {"type": t, "label": self.label, "description": self.desc, "untieColIdFromLabel": True}
        opts = {}
        if self.choices:
            opts["choices"] = list(self.choices)
        if self.lien:
            opts["widget"] = "HyperLink"
        if opts:
            f["widgetOptions"] = json.dumps(opts, ensure_ascii=False)
        if self.formula:
            f["isFormula"], f["formula"] = True, self.formula
        elif self.trigger:
            f["isFormula"], f["formula"], f["recalcWhen"] = False, self.trigger, 0   # formule de déclenchement (nouvelles lignes)
        else:
            f["isFormula"] = False   # sinon Grist crée une colonne « vide » (formule sans contenu)
        return f


class Table:
    def __init__(self, id: str, bloc: str, desc: str, cols: List[Col], national: bool = False, ptge: bool = True,
                 cle: str = "", formulaire: str = "", soumissions: bool = False):
        self.id, self.bloc, self.desc, self.national, self.cle, self.formulaire = id, bloc, desc, national, cle, formulaire
        self.soumissions = soumissions
        head = [] if (national or not ptge) else [Col("PTGE", "Ref", "PTGE auquel la ligne est rattachée (obligatoire).", ref="PTGE", required=True)]
        self.cols = head + cols

    @property
    def refs(self):
        return [c for c in self.cols if c.type in ("Ref", "RefList")]


# ---------------------------------------------------------------------------------------------
# Métadonnées communes
# ---------------------------------------------------------------------------------------------
def meta_donnee(table: str, unite: bool = False) -> List[Col]:
    """Métadonnées de toute donnée chiffrée : provenance, statuts, dates, version."""
    m = [Col("Source", "Ref", "Source de référence (table Sources).", ref="Sources"),
         Col("Source_detail", "Text", "Précision sur la source (page, tableau, contact)."),
         Col("Statut_donnee", "Choice", "Nature de la donnée : observée, locale, régionale, nationale, estimation, manquante.", choices=STATUT_DONNEE),
         Col("Statut_validation", "Choice", "Décision de l'instance : proposé, en cours, validé, contesté, à vérifier, obsolète, rejeté. « à vérifier » par défaut à la création.", choices=STATUT_VALIDATION, trigger='"à vérifier"'),
         Col("Annee_reference", "Int", "Année à laquelle se rapporte la valeur."),
         Col("Date_collecte", "Date", "Date de collecte ou de saisie."),
         Col("Date_maj", "DateTime", "Dernière modification (mise à jour par l'application ou la formule de déclenchement)."),
         Col("Auteur", "Text", "Personne ou organisme qui a saisi la valeur."),
         Col("Version", "Int", "Numéro de version de la valeur (1, 2, …)."),
         Col("Remplace", "Ref", "Ligne (version précédente) que cette ligne remplace.", ref=table),
         Col("Commentaire", "Text", "Commentaire libre.")]
    if unite:
        m.insert(0, Col("Unite", "Text", "Unité, si elle n'est pas fixée par le catalogue de l'indicateur."))
    return m


def meta_simple() -> List[Col]:
    return [Col("Source", "Ref", "Source (table Sources).", ref="Sources"), Col("Source_detail", "Text", "Précision sur la source."),
            Col("Statut_validation", "Choice", "Statut de validation (« à vérifier » par défaut à la création).", choices=STATUT_VALIDATION, trigger='"à vérifier"'),
            Col("Date_maj", "DateTime", "Dernière modification."), Col("Commentaire", "Text", "Commentaire libre.")]


T: List[Table] = []

# =============================================================================================
# A. Recensement et suivi
# =============================================================================================
T.append(Table("PTGE", "A. Recensement et suivi", "Registre national des PTGE (une ligne par démarche).", national=True, cle="Code", cols=[
    Col("Code", "Text", "Code national stable (code Gest'eau, ex. PTGE05009). Unique, non modifiable hors SGPE.", required=True),
    Col("Nom", "Text", "Nom du PTGE.", required=True),
    Col("Bassin", "Choice", "Bassin hydrographique.", choices=BASSINS),
    Col("Regions", "ChoiceList", "Régions concernées.", choices=["Auvergne-Rhône-Alpes", "Bourgogne-Franche-Comté", "Bretagne", "Centre-Val de Loire", "Corse",
        "Grand Est", "Hauts-de-France", "Île-de-France", "Normandie", "Nouvelle-Aquitaine", "Occitanie", "Pays de la Loire",
        "Provence-Alpes-Côte d'Azur", "Guadeloupe", "Martinique", "Guyane", "La Réunion", "Mayotte"]),
    Col("Departements", "ChoiceList", "Départements concernés (numéros)."),
    Col("Departement_pilote", "Text", "Département pilote (Gest'eau)."),
    Col("Structure_porteuse", "Text", "Structure(s) porteuse(s)."),
    Col("Animateur", "Text", "Animateur ou animatrice (contact public). Visible des seuls utilisateurs habilités."),
    Col("Prefet_referent", "Text", "Préfet référent."),
    Col("SAGE", "Text", "SAGE sur le territoire."),
    Col("Etape", "Choice", "Étape TERRITEAU : 1 périmètre/état des lieux, 2 diagnostic/référence, 3 scénarios/programme, 4 mise en œuvre.", choices=ETAPES),
    Col("Etat", "Choice", "État d'avancement (nomenclature Gest'eau).", choices=ETATS_PTGE),
    Col("Date_emergence", "Text", "Année ou date d'émergence (texte : formats hétérogènes à la source)."),
    Col("Date_lancement", "Date", "Date de lancement."),
    Col("Date_adoption", "Text", "Adoption par le comité de pilotage ou la CLE (texte source)."),
    Col("Date_validation", "Date", "Approbation par le préfet coordonnateur de bassin."),
    Col("Revision", "Text", "Révision : décision, adoption, approbation."),
    Col("Composante_agricole", "Bool", "Le PTGE comporte un volet agricole (irrigation)."),
    Col("Surface_km2", "Numeric", "Surface du périmètre (km²)."),
    Col("Nb_communes", "Int", "Nombre de communes du périmètre."),
    Col("Lien_fiche", "Text", "URL de la fiche (Gest'eau ou agence de l'eau).", lien=True),
    Col("Site", "Text", "Site internet du PTGE.", lien=True),
    Col("Calculable_TERRITEAU", "Bool", "Un jeu de données suffisant existe pour lancer les calculs."),
    Col("Jeu_donnees_TERRITEAU", "Text", "Identifiant du jeu de données de l'application (ex. garonne_amont)."),
    Col("Document_Grist_ID", "Text", "Document Grist dédié, si l'option « un document par PTGE » est retenue."),
    Col("URL_TERRITEAU", "Text", "Lien d'ouverture dans l'application.", lien=True, formula='"https://app-ptge.onrender.com/ptge/" + ($Code or "")'),
    Col("Date_derniere_synchronisation", "DateTime", "Dernière synchronisation avec TERRITEAU."),
    Col("Statut_synchronisation", "Choice", "Résultat de la dernière synchronisation.", choices=["ok", "erreur", "jamais"]),
    Col("Nb_livrables", "Int", "Nombre de livrables recensés.", formula="len(Livrables.lookupRecords(PTGE=$id))"),
    Col("Renseignement_pct", "Numeric", "Part des blocs de données renseignés (territoire, volumes, typologie, hypothèses, leviers).",
        formula="blocs = [Sous_bassins, Volumes, Types_exploitation, Hypotheses, Leviers_valeurs]\n"
                "return round(100.0 * sum(1 for t in blocs if t.lookupOne(PTGE=$id)) / len(blocs))"),
    Col("Source_recensement", "Text", "Origine de la fiche (ex. export Gest'eau du 6 mars 2026)."),
]))
T.append(Table("Livrables", "A. Recensement et suivi", "Documents produits par chaque PTGE.", formulaire="Dépôt d'un livrable", cols=[
    Col("Etape", "Choice", "Étape de la démarche.", choices=ETAPES),
    Col("Type", "Choice", "Type de livrable.", choices=["site du PTGE", "état des lieux", "diagnostic", "analyse économique et financière", "scénarios",
        "programme d'actions", "compte rendu", "arrêté ou validation", "charte de gouvernance", "document du PTGE", "autre"]),
    Col("Titre", "Text", "Titre du document.", required=True),
    Col("Date", "Date", "Date du document."),
    Col("Auteur_ou_bureau_etudes", "Text", "Auteur ou bureau d'études."),
    Col("URL", "Text", "Adresse publique du document.", lien=True),
    Col("Fichier", "Attachments", "Pièce jointe (si compatible avec la politique de stockage ; sinon URL_stockage)."),
    Col("URL_stockage", "Text", "Emplacement dans le stockage documentaire (fichiers lourds)."),
    Col("Statut", "Choice", "Prévu, à trier (repéré automatiquement), déposé, validé.", choices=["prévu", "à trier", "déposé", "validé"]),
] + meta_simple()))
T.append(Table("Etapes", "A. Recensement et suivi", "Avancement par étape (alimenté par le tableau de bord AGORA).", cols=[
    Col("Numero", "Choice", "Étape 1 à 4.", choices=ETAPES), Col("Statut", "Choice", "À venir, en cours, validé.", choices=STATUT_ETAPE),
    Col("Date_debut", "Date", "Début."), Col("Date_fin", "Date", "Fin ou validation."), Col("Instance", "Text", "Instance qui a validé."),
    Col("Commentaire", "Text", "Commentaire.")]))
T.append(Table("Chantiers", "A. Recensement et suivi", "Chantiers à conduire et livrables attendus par étape.", cols=[
    Col("Etape", "Choice", "Étape.", choices=ETAPES), Col("Libelle", "Text", "Chantier.", required=True), Col("Responsable", "Text", "Responsable."),
    Col("Echeance", "Date", "Échéance."), Col("Statut", "Choice", "À faire, en cours, fait.", choices=["à faire", "en cours", "fait", "abandonné"]),
    Col("Commentaire", "Text", "Commentaire.")]))
T.append(Table("Utilisateurs", "A. Recensement et suivi", "Personnes habilitées. Table d'attributs des règles d'accès (recherche par e-mail).",
               national=True, cle="Email", cols=[
    Col("Email", "Text", "E-mail de connexion (identique au compte Grist et à TERRITEAU).", required=True),
    Col("Nom", "Text", "Nom."), Col("Organisme", "Text", "Organisme."),
    Col("Role_global", "Choice", "SGPE (administration nationale), Technique (compte de service de l'application), administration, autre.",
        choices=["SGPE", "Technique", "administration", "autre"]),
    Col("Actif", "Bool", "Compte actif."),
    Col("PTGE_lecture", "RefList", "PTGE consultables (calculé depuis Droits_PTGE).", ref="PTGE",
        formula="[d.PTGE.id for d in Droits_PTGE.lookupRecords(Utilisateur=$id, Statut=\"actif\") if d.Peut_lire]"),
    Col("PTGE_ecriture", "RefList", "PTGE modifiables (calculé depuis Droits_PTGE).", ref="PTGE",
        formula="[d.PTGE.id for d in Droits_PTGE.lookupRecords(Utilisateur=$id, Statut=\"actif\") if d.Peut_modifier]"),
    Col("PTGE_validation", "RefList", "PTGE où l'utilisateur peut valider (calculé).", ref="PTGE",
        formula="[d.PTGE.id for d in Droits_PTGE.lookupRecords(Utilisateur=$id, Statut=\"actif\") if d.Peut_valider]"),
    Col("Empreinte_code", "Text", "Empreinte (PBKDF2) du code personnel de connexion à TERRITEAU. Jamais le code lui-même ; "
        "lisible du seul SGPE. Générée par : python -m referentiel_grist.codes."),
]))
T.append(Table("Droits_PTGE", "A. Recensement et suivi", "Droits d'un utilisateur sur un PTGE (plusieurs lignes pour un utilisateur multi-PTGE).", cols=[
    Col("Utilisateur", "Ref", "Utilisateur.", ref="Utilisateurs", required=True),
    Col("Role", "Choice", "Rôle sur ce PTGE.", choices=["animateur", "bureau d'études", "lecteur", "administration"]),
    Col("Peut_lire", "Bool", "Lecture."), Col("Peut_modifier", "Bool", "Modification."), Col("Peut_valider", "Bool", "Validation des données."),
    Col("Date_debut", "Date", "Début."), Col("Date_fin", "Date", "Fin."),
    Col("Statut", "Choice", "Actif ou révoqué.", choices=["actif", "révoqué"])]))

# =============================================================================================
# B. Territoire et ressource
# =============================================================================================
T.append(Table("Sous_bassins", "B. Territoire et ressource", "Sous-bassins de calcul du PTGE.", cle="Code", cols=[
    Col("Code", "Text", "Code du sous-bassin (stable dans le PTGE).", required=True), Col("Nom", "Text", "Nom."),
    Col("Description", "Text", "Description (milieux, usages)."),
    Col("Surface_km2", "Numeric", "Surface."), Col("Geometrie_URL", "Text", "Adresse de la géométrie (GeoJSON, PostGIS)."),
    Col("Commentaire", "Text", "Commentaire.")]))
T.append(Table("Sous_bassin_Unites_hydro", "B. Territoire et ressource", "Unités hydrographiques (BD TOPAGE/Carthage) d'un sous-bassin.", cols=[
    Col("Sous_bassin", "Ref", "Sous-bassin.", ref="Sous_bassins"), Col("Code_unite", "Text", "Code de l'unité (zone ou sous-secteur hydrographique)."),
    Col("Nom_unite", "Text", "Nom."), Col("Surface_km2", "Numeric", "Surface."), Col("Referentiel", "Text", "BD TOPAGE, BD Carthage 2017, PGC…")]))
T.append(Table("Communes", "B. Territoire et ressource", "Communes du périmètre.", cle="Code_INSEE", cols=[
    Col("Code_INSEE", "Text", "Code officiel géographique.", required=True), Col("Nom", "Text", "Nom."), Col("Departement", "Text", "Département."),
    Col("Part_perimetre", "Numeric", "Part de la surface communale dans le périmètre (0-1)."), Col("Millesime_COG", "Int", "Millésime du COG."),
    Col("Commentaire", "Text", "Commentaire.")]))
T.append(Table("Commune_Sous_bassin", "B. Territoire et ressource", "Répartition d'une commune entre sous-bassins.", cols=[
    Col("Commune", "Ref", "Commune.", ref="Communes"), Col("Sous_bassin", "Ref", "Sous-bassin.", ref="Sous_bassins"),
    Col("Part", "Numeric", "Part de la commune dans le sous-bassin (0-1).")]))
T.append(Table("Masses_eau", "B. Territoire et ressource", "Masses d'eau du périmètre.", cle="Code_UE", cols=[
    Col("Code_UE", "Text", "Code européen.", required=True), Col("Nom", "Text", "Nom."),
    Col("Type", "Choice", "Superficielle ou souterraine.", choices=["superficielle", "souterraine"]),
    Col("Etat_quantitatif", "Choice", "État quantitatif.", choices=["bon", "médiocre", "inconnu"])] + meta_simple()))
T.append(Table("Masse_eau_Sous_bassin", "B. Territoire et ressource", "Intersections masses d'eau × sous-bassins.", cols=[
    Col("Masse_eau", "Ref", "Masse d'eau.", ref="Masses_eau"), Col("Sous_bassin", "Ref", "Sous-bassin.", ref="Sous_bassins"),
    Col("Part", "Numeric", "Part de la masse d'eau dans le sous-bassin.")]))
T.append(Table("OUGC", "B. Territoire et ressource", "Organismes uniques de gestion collective (référentiel national).", national=True, cle="Code", cols=[
    Col("Code", "Text", "Code (périmètre de gestion collective Sandre).", required=True), Col("Nom", "Text", "Nom."),
    Col("Structure", "Text", "Structure désignée."), Col("Bassin", "Choice", "Bassin.", choices=BASSINS), Col("Lien_site", "Text", "Site."),
    Col("Statut", "Choice", "Actif ou dissous.", choices=["actif", "dissous"])]))
T.append(Table("AUP", "B. Territoire et ressource", "Autorisations uniques pluriannuelles (historisées).", national=True, cols=[
    Col("OUGC", "Ref", "OUGC.", ref="OUGC"), Col("Numero_arrete", "Text", "Numéro de l'arrêté."), Col("Date_signature", "Date", "Signature."),
    Col("Date_debut_validite", "Date", "Début de validité."), Col("Date_fin_validite", "Date", "Fin de validité."),
    Col("Document", "Text", "Lien vers l'arrêté."), Col("Volume_annuel_m3", "Numeric", "Volume annuel autorisé (m³)."),
    Col("Volume_etiage_m3", "Numeric", "Volume d'étiage autorisé (m³)."), Col("Trajectoire", "Text", "Trajectoire de réduction prévue.")] + meta_simple()))
T.append(Table("PTGE_OUGC", "B. Territoire et ressource", "OUGC concernés par chaque PTGE.", cols=[
    Col("OUGC", "Ref", "OUGC.", ref="OUGC"), Col("Date_debut", "Date", "Début."), Col("Date_fin", "Date", "Fin."), Col("Commentaire", "Text", "Commentaire.")]))
T.append(Table("Volumes", "B. Territoire et ressource", "Volumes d'eau (unité canonique m³). Ne jamais confondre prélevable, autorisé, alloué, prélevé, consommé.",
               formulaire="Volumes d'eau", cols=[
    Col("OUGC", "Ref", "OUGC (facultatif).", ref="OUGC"), Col("Sous_bassin", "Ref", "Sous-bassin (facultatif).", ref="Sous_bassins"),
    Col("Masse_eau", "Ref", "Masse d'eau (facultatif).", ref="Masses_eau"),
    Col("Usage", "Choice", "Usage.", choices=["irrigation", "eau potable", "industrie", "énergie", "autre"]),
    Col("Nature", "Choice", "Nature du volume.", choices=["prélevable", "autorisé", "alloué", "prélevé", "apporté", "consommé", "restitué", "substitué"]),
    Col("Origine_ressource", "Choice", "Origine.", choices=["eau superficielle", "nappe d'accompagnement", "nappe profonde", "retenue", "REUT", "autre"]),
    Col("Periode", "Choice", "Période.", choices=["étiage", "hors étiage", "annuel", "mensuel"]),
    Col("Date_debut", "Date", "Début de la période."), Col("Date_fin", "Date", "Fin de la période."), Col("Annee", "Int", "Année."),
    Col("Volume_m3", "Numeric", "Volume en m³ (unité canonique des calculs et des échanges).", required=True),
    Col("Volume_Mm3", "Numeric", "Volume en millions de m³ (affichage).", formula="round($Volume_m3 / 1e6, 3) if $Volume_m3 else None"),
] + meta_donnee("Volumes")))
T.append(Table("Points_nodaux", "B. Territoire et ressource", "Points nodaux et stations de référence.", cle="Code_station", cols=[
    Col("Code_station", "Text", "Code Hydro.", required=True), Col("Nom_station", "Text", "Nom."), Col("Cours_eau", "Text", "Cours d'eau."),
    Col("Sous_bassin", "Ref", "Sous-bassin.", ref="Sous_bassins"), Col("DOE_m3s", "Numeric", "Débit objectif d'étiage."),
    Col("DCR_m3s", "Numeric", "Débit de crise."),
    Col("Indicateur_reference", "Text", "Indicateur de gestion retenu par le PTGE (ex. déficit quinquennal par rapport au DOE)."),
    Col("Defaillance_toleree", "Text", "Règle de défaillance du SDAGE (ex. DOE respecté 4 années sur 5)."),
    Col("Est_reference_PTGE", "Bool", "Point nodal qui sert d'indicateur hydrologique au PTGE (lu par TERRITEAU).")] + meta_simple()))
T.append(Table("Bilans_hydrologiques", "B. Territoire et ressource",
               "Déficits et bilans au point nodal lus dans les études (PGE, HMUC, PTGE) : historique, sans PTGE, avec PTGE, avec et sans "
               "changement climatique. Valeurs d'étude, distinctes des observations brutes.", cols=[
    Col("Station", "Ref", "Point nodal.", ref="Points_nodaux", required=True),
    Col("Indicateur", "Choice", "Indicateur.", choices=["déficit quinquennal (m³)", "déficit moyen (m³)", "déficit décennal (m³)",
        "années de défaillance sur 10", "volume de soutien d'étiage (m³)", "jours sous DOE"]),
    Col("Situation", "Choice", "Situation décrite.", choices=["historique", "sans PTGE", "avec PTGE", "effet du PTGE", "autre"]),
    Col("Climat", "Choice", "Climat de la simulation.", choices=["observé", "actuel", "changement climatique"]),
    Col("Horizon", "Text", "Période ou horizon (ex. 1970-2016, 2030)."),
    Col("Valeur", "Numeric", "Valeur (m³ pour les déficits, unité canonique)."),
    Col("Valeur_Mm3", "Numeric", "Valeur en Mm³ (affichage).", formula='round($Valeur / 1e6, 2) if $Valeur and "m³" in ($Indicateur or "") else None'),
    Col("Methode", "Text", "Modèle ou méthode (ex. modèle du PGE Garonne-Ariège, chronique glissante de 30 ans)."),
    Col("Livrable", "Ref", "Livrable d'où la valeur est tirée.", ref="Livrables"), Col("Page", "Text", "Page, tableau ou figure.")]
    + meta_donnee("Bilans_hydrologiques", unite=True)))
T.append(Table("Observations_hydrologiques", "B. Territoire et ressource", "Séries d'observations (jours sous DOE, déficit, débits) ; jamais écrasées.", cols=[
    Col("Station", "Ref", "Station.", ref="Points_nodaux"),
    Col("Indicateur", "Choice", "Indicateur observé.", choices=["jours sous DOE", "jours sous DCR", "déficit (m³)", "VCN10 (m³/s)", "QMNA5 (m³/s)", "débit moyen (m³/s)"]),
    Col("Date", "Date", "Date ou année (1er janvier)."), Col("Valeur", "Numeric", "Valeur.")] + meta_donnee("Observations_hydrologiques", unite=True)))

# =============================================================================================
# C. Économie agricole
# =============================================================================================
T.append(Table("RICA", "C. Économie agricole", "Références RICA agrégées (format long). Jamais de microdonnées individuelles.", national=True, cols=[
    Col("Region", "Text", "Région."), Col("Annee", "Int", "Exercice."), Col("OTEX", "Text", "Orientation technico-économique."),
    Col("Dimension_economique", "Text", "Classe de dimension économique."),
    Col("Variable", "Choice", "Variable (dictionnaire national).", choices=["produit brut", "chiffre d'affaires", "charges opérationnelles", "charges de structure",
        "EBE", "valeur ajoutée", "revenu disponible", "résultat courant", "aides", "annuités", "endettement", "UTA totale", "UTA familiale", "SAU", "surface irriguée"]),
    Col("Valeur", "Numeric", "Valeur moyenne."), Col("Effectif", "Int", "Nombre d'exploitations de l'échantillon (secret si < seuil)."),
    Col("Methode_agregation", "Text", "Moyenne pondérée, médiane…"), Col("Fichier_source", "Ref", "Fichier importé.", ref="Fichiers_sources"),
    Col("Import", "Ref", "Lot d'import.", ref="Imports")] + meta_donnee("RICA", unite=True)))
T.append(Table("Cultures_ref", "C. Économie agricole", "Références par culture (nationales ou régionales).", national=True, cols=[
    Col("Code_culture", "Text", "Code culture (nomenclature TERRITEAU / RPG).", required=True), Col("Culture", "Text", "Libellé."), Col("Region", "Text", "Région (vide = France)."),
    Col("Annee", "Int", "Année."), Col("Rdt_sec", "Numeric", "Rendement en sec (t/ha)."), Col("Rdt_irrigue", "Numeric", "Rendement irrigué (t/ha)."),
    Col("Prix", "Numeric", "Prix (€/t)."), Col("Charges_op", "Numeric", "Charges opérationnelles (€/ha)."),
    Col("Besoin_eau_m3ha", "Numeric", "Besoin d'irrigation (m³/ha).")] + meta_donnee("Cultures_ref")))
T.append(Table("Abaques_OPTIRRIG", "C. Économie agricole", "Couples volume-rendement (abaques INRAE), réutilisés par le moteur.", national=True, cols=[
    Col("Culture", "Text", "Culture."), Col("PRA", "Text", "Petite région agricole."), Col("Sol", "Text", "Type de sol."), Col("RU_mm", "Numeric", "Réserve utile."),
    Col("Climat", "Text", "Climat ou trajectoire."), Col("Annee_type", "Choice", "Année type.", choices=["médiane", "sèche 1/5", "sèche 1/10", "humide"]),
    Col("Calendrier_restriction", "Text", "Calendrier de restriction."),
    Col("Strategie", "Choice", "Stratégie d'irrigation.", choices=["pluviale", "résilience", "optimisée", "confort"]),
    Col("Volume_mm", "Numeric", "Volume apporté (mm)."), Col("Rendement", "Numeric", "Rendement (t/ha)."), Col("Lot", "Text", "Lot d'abaques (version).")]
    + meta_simple()))
T.append(Table("Types_exploitation", "C. Économie agricole", "Exploitations types (typologie versionnée).", cle="Code", formulaire="Données agricoles", cols=[
    Col("Code", "Text", "Code du type (T1…).", required=True), Col("Nom", "Text", "Nom."), Col("Nombre_exploitations", "Int", "Nombre d'exploitations représentées."),
    Col("SAU", "Numeric", "SAU moyenne (ha)."), Col("Surface_irriguee", "Numeric", "Surface irriguée moyenne (ha)."), Col("UTA", "Numeric", "UTA totales."),
    Col("UTA_familiale", "Numeric", "UTA familiales."), Col("Sous_bassins", "RefList", "Sous-bassins où le type est présent.", ref="Sous_bassins"),
    Col("Sols", "Text", "Sols dominants."), Col("Acces_eau", "Text", "Accès à l'eau (rivière, nappe, retenue, réseau collectif)."),
    Col("Materiel", "Text", "Matériel d'irrigation."), Col("Efficience", "Numeric", "Efficience de l'irrigation (0-1)."),
    Col("Ateliers_elevage", "Text", "Ateliers d'élevage."), Col("Version_typologie", "Text", "Version de la typologie."),
    Col("Date_validation", "Date", "Date de validation."), Col("Parametres_TERRITEAU", "Text", "Paramètres complets du moteur (JSON, lecture seule).")]
    + meta_donnee("Types_exploitation")))
T.append(Table("Assolements", "C. Économie agricole", "Assolement de chaque type.", cols=[
    Col("Type_exploitation", "Ref", "Type.", ref="Types_exploitation"), Col("Culture", "Text", "Code culture."), Col("Annee", "Int", "Année."),
    Col("Surface_totale_ha", "Numeric", "Surface totale (ha)."), Col("Surface_irriguee_ha", "Numeric", "Surface irriguée (ha)."),
    Col("Surface_non_irriguee_ha", "Numeric", "Surface non irriguée.", formula="($Surface_totale_ha or 0) - ($Surface_irriguee_ha or 0)"),
    Col("Part_irriguee", "Numeric", "Part irriguée.", formula="($Surface_irriguee_ha / $Surface_totale_ha) if $Surface_totale_ha else None")]
    + meta_simple()))
T.append(Table("Filieres", "C. Économie agricole", "Filières aval du territoire.", cle="Code", formulaire="Filières", cols=[
    Col("Code", "Text", "Code.", required=True), Col("Libelle", "Text", "Libellé."), Col("Unite", "Text", "Unité de collecte (t, hl…)."),
    Col("Volume_collecte", "Numeric", "Volume collecté (unité)."), Col("Capacite_transformation", "Numeric", "Capacité de transformation."),
    Col("VA_par_unite", "Numeric", "Valeur ajoutée par unité (€)."), Col("Emplois_par_1000", "Numeric", "Emplois pour 1000 unités."),
    Col("Seuil_viabilite", "Numeric", "Seuil de viabilité (part de la collecte actuelle)."),
    Col("Niveau", "Choice", "Filière chiffrée par le modèle ou seulement décrite par l'animateur (partie 1 de l'analyse).",
        choices=["chiffrée par le modèle", "décrite"]),
    Col("Productions", "Text", "Productions concernées (cultures, ateliers d'élevage)."),
    Col("Operateurs", "Text", "Opérateurs aval (coopératives, négoces, transformateurs) : organismes, sans nom de personne."),
    Col("Lien_eau", "Choice", "Dépendance à l'irrigation.", choices=["forte", "moyenne", "faible", "à préciser"])] + meta_donnee("Filieres")))
T.append(Table("Economie_types", "C. Économie agricole", "Résultats économiques observés ou de référence par type.", formulaire="Références économiques", cols=[
    Col("Type_exploitation", "Ref", "Type.", ref="Types_exploitation"), Col("OTEX", "Text", "OTEX de référence."), Col("Annee", "Int", "Année."),
    Col("Produit", "Numeric", "Produit brut (€)."), Col("Charges", "Numeric", "Charges totales (€)."), Col("Marge_brute", "Numeric", "Marge brute (€)."),
    Col("EBE", "Numeric", "EBE (€)."), Col("Revenu_disponible", "Numeric", "Revenu disponible (€)."), Col("VA", "Numeric", "Valeur ajoutée (€)."),
    Col("Aides", "Numeric", "Aides (€)."), Col("Annuites", "Numeric", "Annuités (€)."), Col("UTA", "Numeric", "UTA.")] + meta_donnee("Economie_types")))
T.append(Table("Infrastructures", "C. Économie agricole", "Ouvrages et réseaux (retenues, réseaux collectifs, stations).", cle="Code", formulaire="Infrastructures", cols=[
    Col("Code", "Text", "Code.", required=True), Col("Nom", "Text", "Nom."),
    Col("Type", "Choice", "Type.", choices=["retenue de substitution", "retenue collinaire", "réseau collectif", "canal", "station de pompage", "REUT", "réalimentation", "autre"]),
    Col("Gestionnaire", "Text", "Gestionnaire."), Col("Capacite_m3", "Numeric", "Capacité (m³)."), Col("Volume_mobilisable_m3", "Numeric", "Volume mobilisable (m³)."),
    Col("Investissement_initial", "Numeric", "Investissement (€)."), Col("Annee_investissement", "Int", "Année."), Col("Duree_vie", "Int", "Durée de vie (ans)."),
    Col("Cout_fonctionnement_annuel", "Numeric", "€/an."), Col("Cout_energie", "Numeric", "€/an."), Col("Cout_renouvellement", "Numeric", "€/an."),
    Col("Financement_public", "Numeric", "Part financée par les aides (0-1)."), Col("Contribution_usagers", "Numeric", "Tarif ou contribution (€/m³).")]
    + meta_donnee("Infrastructures")))

# =============================================================================================
# D. Analyse
# =============================================================================================
T.append(Table("Sources", "D. Analyse", "Catalogue des sources de données.", national=True, cle="Code_source", cols=[
    Col("Code_source", "Text", "Code.", required=True), Col("Nom", "Text", "Nom."), Col("Organisme", "Text", "Producteur."),
    Col("Type_donnees", "Text", "Type de données."), Col("Lien", "Text", "Adresse."), Col("Periode_couverte", "Text", "Période."),
    Col("Echelle_geographique", "Text", "Échelle."), Col("Frequence_maj", "Text", "Fréquence."), Col("Format", "Text", "Format."),
    Col("Conditions_acces", "Text", "Licence, secret statistique."), Col("Date_derniere_maj", "Date", "Dernière mise à jour.")]))
T.append(Table("Indicateurs", "D. Analyse", "Catalogue national des indicateurs (résultats comparables entre PTGE).", national=True, cle="Code", cols=[
    Col("Code", "Text", "Code (identique au moteur TERRITEAU).", required=True), Col("Libelle", "Text", "Libellé."), Col("Definition", "Text", "Définition."),
    Col("Unite", "Text", "Unité."), Col("Sens", "Choice", "Plus = mieux ou moins = mieux.", choices=["plus", "moins"]), Col("Formule", "Text", "Formule ou renvoi au code."),
    Col("Thematique", "Text", "Thème."), Col("Sous_thematique", "Text", "Sous-thème."), Col("Echelle", "Text", "Bassin, sous-bassin, type, filière."),
    Col("Frequence", "Text", "Fréquence."), Col("Nature", "Choice", "Observé, simulé, calculé.", choices=["observé", "simulé", "calculé"]),
    Col("Source_prioritaire", "Text", "Source prioritaire."), Col("Methode_agregation", "Text", "Agrégation."),
    Col("Niveau_confidentialite", "Choice", "Public, restreint, confidentiel.", choices=["public", "restreint", "confidentiel"]), Col("Actif", "Bool", "Actif.")]))
T.append(Table("Hypotheses_ref", "D. Analyse", "Catalogue des hypothèses et valeurs nationales par défaut.", national=True, cle="Code", cols=[
    Col("Code", "Text", "Clé du moteur (ex. prix.mais_grain).", required=True), Col("Libelle", "Text", "Libellé."), Col("Categorie", "Text", "Catégorie."),
    Col("Definition", "Text", "Définition."), Col("Valeur_defaut", "Numeric", "Valeur par défaut."), Col("Unite", "Text", "Unité."),
    Col("Valeur_min", "Numeric", "Borne basse (sensibilité)."), Col("Valeur_max", "Numeric", "Borne haute."), Col("Source", "Ref", "Source.", ref="Sources"),
    Col("Source_detail", "Text", "Précision."), Col("Methode", "Text", "Méthode."),
    Col("Statut_donnee", "Choice", "Nature de la valeur par défaut.", choices=STATUT_DONNEE),
    Col("Niveau_confiance", "Choice", "Confiance.", choices=["élevée", "moyenne", "faible"]), Col("Horizon_application", "Text", "Horizon.")]))
T.append(Table("Referentiel_irrigation", "C. Économie agricole",
               "Référentiel de coûts de l'irrigation de la méthode app_cout_irrigation_v3 (SGPE) : matériel, accès à la ressource, "
               "redevances, énergie, références par culture. Une ligne par paramètre, avec sa source bibliographique. "
               "TERRITEAU lit ces valeurs à l'ouverture d'un PTGE (elles remplacent celles du fichier de l'application).",
               national=True, cle="Code", cols=[
    Col("Code", "Text", "Code stable : bloc.objet.paramètre (ex. equipement.Pivot.capex_ha).", required=True),
    Col("Bloc", "Choice", "Famille de paramètres.", choices=["matériel d'irrigation", "accès à la ressource", "redevance", "énergie", "culture"]),
    Col("Objet", "Text", "Équipement, type d'accès, agence, culture."), Col("Parametre", "Text", "Paramètre (clé du moteur)."),
    Col("Libelle", "Text", "Libellé."), Col("Valeur", "Numeric", "Valeur retenue."), Col("Unite", "Text", "Unité."),
    Col("Source", "Ref", "Source (catalogue Sources).", ref="Sources"), Col("Code_source", "Text", "Code de la source (copie stable)."),
    Col("Precision", "Text", "Détail du calcul, valeurs alternatives, anciennes valeurs."),
    Col("Usage_TERRITEAU", "Text", "Où la valeur intervient dans les calculs de TERRITEAU."),
    Col("Statut_validation", "Choice", "Statut.", choices=STATUT_VALIDATION), Col("Date_maj", "DateTime", "Dernière mise à jour.")]))
T.append(Table("Hypotheses", "D. Analyse", "Valeurs locales (PTGE renseigné) ou nationales retenues (PTGE vide). Les valeurs locales priment sans effacer les nationales.",
               ptge=False, cols=[
    Col("PTGE", "Ref", "PTGE (vide = valeur nationale).", ref="PTGE"),
    Col("Hypothese_ref", "Ref", "Hypothèse du catalogue.", ref="Hypotheses_ref"), Col("Cle", "Text", "Clé du moteur (copie stable).", required=True),
    Col("Valeur_numerique", "Numeric", "Valeur."), Col("Valeur_texte", "Text", "Valeur non numérique."),
    Col("Instance", "Text", "Instance qui a validé."), Col("Date", "Date", "Date de la décision.")] + meta_donnee("Hypotheses", unite=True)))
T.append(Table("Leviers", "D. Analyse", "Catalogue national des leviers.", national=True, cle="Code", cols=[
    Col("Code", "Text", "Code (identique au moteur).", required=True), Col("Famille", "Text", "Famille."), Col("Libelle", "Text", "Libellé."),
    Col("Description", "Text", "Description."), Col("Effet_eau", "Text", "Effet sur l'eau."), Col("Effet_agronomique", "Text", "Effet agronomique."),
    Col("Effet_economique", "Text", "Effet économique."), Col("Financeurs", "Text", "Financeurs."), Col("Conditions", "Text", "Conditions."),
    Col("Parametres_defaut", "Text", "Paramètres, effets et coûts par défaut du moteur (JSON)."), Col("Source", "Ref", "Source.", ref="Sources"),
    Col("Source_detail", "Text", "Précision."), Col("Actif", "Bool", "Actif.")]))
T.append(Table("Leviers_valeurs", "D. Analyse", "Valeurs locales d'un levier (coût, effet, paramètre).", formulaire="Paramétrage d'un levier", cols=[
    Col("Levier", "Ref", "Levier.", ref="Leviers", required=True),
    Col("Bloc", "Choice", "Coût, effet ou paramètre.", choices=["couts", "effet", "parametres"]),
    Col("Cle_parametre", "Text", "Clé (ex. capex_m3).", required=True), Col("Valeur_numerique", "Numeric", "Valeur.")]
    + meta_donnee("Leviers_valeurs", unite=True)))
T.append(Table("Scenarios", "D. Analyse", "Scénarios enregistrés (référence, scénarios d'ANALYSE, variantes de séance). La référence n'est jamais écrasée.", cle="Code", cols=[
    Col("Code", "Text", "Code (S0 = référence, S1…, V1… variantes).", required=True), Col("Nom", "Text", "Nom."), Col("Description", "Text", "Description."),
    Col("Scenario_parent", "Ref", "Scénario dont il dérive.", ref="Scenarios"),
    Col("Origine", "Choice", "Origine.", choices=["ANALYSE", "séance AGORA", "import"]),
    Col("Statut_validation", "Choice", "Cycle de vie.", choices=["exploratoire", "proposé", "vérifié", "validé", "abandonné"]),
    Col("Ajustement_VP_pct", "Numeric", "Ajustement du volume prélevable (%)."), Col("Seance", "Ref", "Séance de création.", ref="Seances"),
    Col("Auteur", "Text", "Auteur."), Col("Date_creation", "DateTime", "Création."), Col("Date_modification", "DateTime", "Modification."),
    Col("Version_moteur", "Text", "Version du moteur TERRITEAU."), Col("Version_reference", "Text", "Empreinte des données et hypothèses utilisées."),
    Col("Identifiant_simulation", "Text", "Identifiant de la dernière simulation enregistrée."),
    Col("Definition_complete", "Text", "Définition complète au format du moteur (JSON) pour rejouer le scénario."),
    Col("Lien_TERRITEAU", "Text", "Ouvre le scénario dans l'application (droits vérifiés par l'application).", lien=True,
        formula='"https://app-ptge.onrender.com/ptge/" + ($PTGE.Code or "") + "?scenario=" + ($Code or "")')]))
NATURES_ACTION = ["économie d'eau", "mobilisation de stock existant", "nouveau stockage", "substitution", "solution fondée sur la nature",
                  "restauration des milieux", "connaissance et suivi", "gouvernance et animation", "autre"]
FINANCEURS = ["Agence de l'eau", "Région", "Département", "État", "FEADER", "autre fonds européen", "intercommunalité",
              "maître d'ouvrage", "usagers", "autre"]
T.append(Table("Programme_actions", "D. Analyse",
               "Programme d'actions adopté, lu dans les livrables (fiches-actions) : coûts, maîtres d'ouvrage, effets annoncés. "
               "Source du scénario « PTGE adopté » de TERRITEAU. Saisi « à vérifier ».", cle="Code", cols=[
    Col("Programme", "Text", "Programme (ex. PTGA Garonne Amont 2020-2025) : distingue un programme initial de sa révision.", required=True),
    Col("Code", "Text", "Numéro de la fiche-action (ex. C.1.3).", required=True), Col("Intitule", "Text", "Intitulé de l'action."),
    Col("Axe", "Text", "Axe ou volet du programme."), Col("Sous_axe", "Text", "Sous-axe."),
    Col("Nature", "Choice", "Nature de l'action (sert à la traduire dans le moteur).", choices=NATURES_ACTION),
    Col("Usage", "Choice", "Usage principalement concerné.", choices=["irrigation", "eau potable", "industrie", "hydroélectricité", "milieux", "tous usages"]),
    Col("Levier", "Ref", "Levier du moteur TERRITEAU correspondant (vide si aucun).", ref="Leviers"),
    Col("Type_catalogue", "Ref", "Type d'action du catalogue national.", ref="Catalogue_actions"),
    Col("Maitre_ouvrage", "Text", "Maître(s) d'ouvrage."), Col("Annee_debut", "Int", "Début."), Col("Annee_fin", "Int", "Fin."),
    Col("Cout_bas", "Numeric", "Coût, hypothèse basse (€ HT, sur la durée du programme)."),
    Col("Cout_haut", "Numeric", "Coût, hypothèse haute (€ HT)."),
    Col("Cout_fonctionnement_annuel", "Numeric", "Coût de fonctionnement annuel après le programme (€/an), s'il est connu."),
    Col("Economie_annuelle_m3", "Numeric", "Économie d'eau annuelle annoncée (m³ prélevés en moins)."),
    Col("Economie_etiage_m3", "Numeric", "Dont économie pendant l'étiage (m³)."),
    Col("Mobilisation_stock_m3", "Numeric", "Volume mobilisé sur la ressource (stocks, soutien d'étiage, substitution) (m³)."),
    Col("Reduction_deficit_m3", "Numeric", "Effet annoncé sur le déficit au point nodal (m³)."),
    Col("Point_nodal", "Ref", "Point nodal de l'effet annoncé.", ref="Points_nodaux"),
    Col("Avancement", "Choice", "Avancement.", choices=["prévu", "engagé", "réalisé", "abandonné", "piste à instruire"]),
    Col("Livrable", "Ref", "Livrable d'où l'action est tirée.", ref="Livrables"), Col("Page", "Text", "Page ou tableau."),
    Col("Cout_moyen", "Numeric", "Coût moyen (€ HT).", formula="(($Cout_bas or 0) + ($Cout_haut or $Cout_bas or 0)) / 2 if ($Cout_bas or $Cout_haut) else None")]
    + meta_donnee("Programme_actions")))
T.append(Table("Financements", "D. Analyse", "Plan de financement d'une action : un financeur par ligne (taux potentiel ou acquis).", cols=[
    Col("Action", "Ref", "Action du programme.", ref="Programme_actions", required=True),
    Col("Financeur", "Choice", "Financeur.", choices=FINANCEURS), Col("Nom_financeur", "Text", "Nom (ex. Département de la Haute-Garonne)."),
    Col("Taux", "Numeric", "Taux d'aide (0-1)."), Col("Montant", "Numeric", "Montant (€), s'il est connu."),
    Col("Nature_taux", "Choice", "Nature.", choices=["taux maximum potentiel", "taux retenu", "montant acquis"]),
    Col("Dispositif", "Text", "Dispositif d'aide (ex. AEAG 11e programme, PDR Midi-Pyrénées)."),
    Col("Grille", "Ref", "Ligne de la grille d'aide nationale utilisée.", ref="Grilles_aides")] + meta_donnee("Financements")))
T.append(Table("Financeurs_PTGE", "D. Analyse", "Financeurs associés à la démarche du PTGE (cadrage), saisis par l'animateur.",
               cle="Nom", cols=[
    Col("Nom", "Text", "Organisme (ex. Agence de l'eau Adour-Garonne).", required=True),
    Col("Categorie", "Choice", "Catégorie de financeur.", choices=FINANCEURS),
    Col("Dispositif", "Text", "Dispositifs ou programmes mobilisables (ex. 12e programme, appel à projets)."),
    Col("Role", "Text", "Ce qu'il finance dans la démarche (étude, animation, investissements…).")] + meta_donnee("Financeurs_PTGE")))
DOMAINES_ACTION = ["irrigation", "agronomie", "stockage", "eau_potable", "industrie", "milieux", "gouvernance"]
T.append(Table("Catalogue_actions", "D. Analyse",
               "Catalogue national des types d'actions d'un PTGE, par domaine. Les leviers simulés par TERRITEAU y renvoient (colonne Levier) ; "
               "les actions d'un programme local s'y rattachent (Programme_actions.Type_catalogue).", national=True, cle="Code", cols=[
    Col("Code", "Text", "Code stable (ex. AEP_FUITES).", required=True), Col("Domaine", "Choice", "Domaine du catalogue.", choices=DOMAINES_ACTION),
    Col("Libelle", "Text", "Libellé court."), Col("Description", "Text", "Ce que recouvre l'action."),
    Col("Nature", "Choice", "Nature de l'action.", choices=NATURES_ACTION),
    Col("Usage", "Choice", "Usage concerné.", choices=["irrigation", "eau potable", "industrie", "hydroélectricité", "milieux", "tous usages"]),
    Col("Levier", "Ref", "Levier simulé par TERRITEAU (vide si l'action n'est pas encore simulée).", ref="Leviers"),
    Col("Effet_eau", "Text", "Effet attendu sur l'eau (qualitatif ; les valeurs chiffrées sont dans le levier ou l'action locale)."),
    Col("Effet_economique", "Text", "Effet économique attendu."),
    Col("Benefices_non_marchands", "Text", "Bénéfices non monétarisés (carbone, biodiversité, qualité de l'eau…), à noter dans l'analyse multicritère."),
    Col("Financeurs", "Text", "Financeurs habituels."), Col("Dispositifs", "Text", "Dispositifs d'aide habituels."),
    Col("Conditions", "Text", "Conditions de réussite ou d'éligibilité."),
    Col("Source", "Ref", "Source.", ref="Sources"), Col("Source_detail", "Text", "Précision sur la source."),
    Col("Statut_validation", "Choice", "Statut.", choices=STATUT_VALIDATION), Col("Actif", "Bool", "Proposé dans l'application.")]))
T.append(Table("Grilles_aides", "D. Analyse", "Grilles d'aide des financeurs (taux maximum par type d'action), pour bâtir les plans de financement.",
               national=True, cols=[
    Col("Financeur", "Choice", "Financeur.", choices=FINANCEURS), Col("Nom_financeur", "Text", "Nom (ex. Agence de l'eau Adour-Garonne)."),
    Col("Programme", "Text", "Programme ou règlement (ex. 12e programme 2025-2030).", required=True),
    Col("Bassin", "Choice", "Bassin (agences de l'eau).", choices=BASSINS), Col("Thematique", "Text", "Thématique ou ligne."),
    Col("Type_action", "Text", "Type d'action aidée."), Col("Nature_action", "ChoiceList", "Natures d'action concernées.", choices=NATURES_ACTION),
    Col("Beneficiaires", "Text", "Bénéficiaires éligibles."), Col("Taux_max", "Numeric", "Taux maximum (0-1)."),
    Col("Plafond", "Text", "Plafond ou assiette."), Col("Conditions", "Text", "Conditions d'éligibilité (zone, économie effective…)."),
    Col("Annee_debut", "Int", "Début de validité."), Col("Annee_fin", "Int", "Fin de validité."),
    Col("Source", "Ref", "Source.", ref="Sources"), Col("Source_detail", "Text", "Page, article de la délibération."),
    Col("Statut_validation", "Choice", "Statut.", choices=STATUT_VALIDATION, trigger='"à vérifier"')]))
T.append(Table("Scenario_leviers", "D. Analyse", "Leviers mobilisés par un scénario.", cols=[
    Col("Scenario", "Ref", "Scénario.", ref="Scenarios", required=True), Col("Levier", "Ref", "Levier.", ref="Leviers", required=True),
    Col("Adoption", "Numeric", "Taux d'adoption (0-1)."), Col("Aide", "Numeric", "Taux d'aide (0-1)."), Col("Deploiement", "Numeric", "Durée de déploiement (ans)."),
    Col("Date_debut", "Int", "Année de début."), Col("Parametres_complementaires", "Text", "Autres paramètres (JSON, non structurants).")]))
T.append(Table("Parametres_scenario", "D. Analyse", "Paramètres structurants d'un scénario (une ligne par paramètre).", cols=[
    Col("Scenario", "Ref", "Scénario.", ref="Scenarios", required=True), Col("Cle_parametre", "Text", "Clé (levier.paramètre ou paramètre global)."),
    Col("Valeur", "Numeric", "Valeur."), Col("Unite", "Text", "Unité."), Col("Source", "Ref", "Source.", ref="Sources"),
    Col("Statut_validation", "Choice", "Statut.", choices=STATUT_VALIDATION)]))
T.append(Table("Resultats", "D. Analyse", "Résultats des scénarios enregistrés (écrits par TERRITEAU).", cols=[
    Col("Scenario", "Ref", "Scénario.", ref="Scenarios", required=True), Col("Indicateur", "Ref", "Indicateur.", ref="Indicateurs", required=True),
    Col("Zone", "Text", "Bassin, code du sous-bassin, du type ou de la filière."), Col("Horizon", "Text", "Horizon (2050…)."),
    Col("Annee_type", "Choice", "Année type.", choices=["moyenne", "médiane", "sèche 1/5", "sèche 1/10"]), Col("Valeur", "Numeric", "Valeur."),
    Col("Unite", "Text", "Unité."), Col("Date_calcul", "DateTime", "Date du calcul."), Col("Identifiant_simulation", "Text", "Simulation."),
    Col("Version_moteur", "Text", "Version du moteur."), Col("Version_donnees", "Text", "Empreinte des données."), Col("Version_hypotheses", "Text", "Empreinte des hypothèses.")]))

# =============================================================================================
# E. Concertation
# =============================================================================================
T.append(Table("Seances", "E. Concertation", "Séances et ateliers AGORA.", cle="Code_seance", cols=[
    Col("Code_seance", "Text", "Code.", required=True), Col("Date", "Date", "Date."), Col("Type_atelier", "Text", "Type d'atelier."),
    Col("Objectif", "Text", "Objectif."), Col("Animateur", "Text", "Animateur."), Col("Participants", "Text", "Participants (organismes)."),
    Col("Notes", "Text", "Notes."), Col("CR_valide", "Bool", "Compte rendu validé."), Col("Date_validation", "Date", "Date de validation.")]))
T.append(Table("Seance_scenarios", "E. Concertation", "Scénarios présentés en séance.", cols=[
    Col("Seance", "Ref", "Séance.", ref="Seances"), Col("Scenario", "Ref", "Scénario.", ref="Scenarios"), Col("Ordre_affichage", "Int", "Ordre."),
    Col("Scenario_reference", "Bool", "Sert de référence à la comparaison.")]))
T.append(Table("Enjeux", "E. Concertation", "Enjeux du territoire.", cols=[
    Col("Code", "Text", "Code."), Col("Libelle", "Text", "Libellé.", required=True), Col("Description", "Text", "Description."),
    Col("Statut_validation", "Choice", "Statut.", choices=STATUT_VALIDATION), Col("Instance", "Text", "Instance."), Col("Date_validation", "Date", "Date.")]))
T.append(Table("Contestations", "E. Concertation", "Contestations d'hypothèses ou de scénarios.", formulaire="Proposition ou contestation", soumissions=True, cols=[
    Col("Seance", "Ref", "Séance.", ref="Seances"), Col("Hypothese", "Text", "Clé de l'hypothèse ou code du scénario contesté."), Col("Auteur", "Text", "Auteur."),
    Col("College", "Text", "Collège."), Col("Argument", "Text", "Argument."), Col("Valeur_proposee", "Numeric", "Valeur proposée."),
    Col("Source", "Text", "Source de la valeur proposée."), Col("Statut", "Choice", "Statut.", choices=["ouverte", "close", "rejetée"]),
    Col("Resolution", "Text", "Résolution."), Col("Date", "Date", "Date.")]))
T.append(Table("Propositions", "E. Concertation", "Propositions et engagements.", cols=[
    Col("Titre", "Text", "Titre.", required=True), Col("Description", "Text", "Description."), Col("Porteur", "Text", "Porteur."), Col("Echeance", "Text", "Échéance."),
    Col("Conditions", "Text", "Conditions."), Col("Statut", "Choice", "Statut.", choices=["proposition", "engagement", "réalisé", "abandonné"]),
    Col("Scenario", "Ref", "Scénario.", ref="Scenarios"), Col("Seance", "Ref", "Séance.", ref="Seances"), Col("Date_creation", "Date", "Date.")]))
T.append(Table("Decisions", "E. Concertation", "Décisions des instances.", cols=[
    Col("Objet", "Text", "Objet.", required=True), Col("Instance", "Text", "Instance."), Col("Date_decision", "Date", "Date."), Col("Decision", "Text", "Décision."),
    Col("Scenario_concerne", "Ref", "Scénario.", ref="Scenarios"), Col("Statut_validation", "Choice", "Statut.", choices=STATUT_VALIDATION),
    Col("Document_justificatif", "Ref", "Livrable justificatif.", ref="Livrables")]))
T.append(Table("Journal", "E. Concertation", "Historique des modifications (valeur avant/après), toutes origines.", ptge=False, cols=[
    Col("PTGE", "Ref", "PTGE concerné (vide = national).", ref="PTGE"), Col("Date", "DateTime", "Date."), Col("Auteur", "Text", "Auteur."),
    Col("Action", "Text", "Action."), Col("Table_concernee", "Text", "Table."), Col("Identifiant_enregistrement", "Text", "Code ou identifiant de la ligne."),
    Col("Ancienne_valeur", "Text", "Valeur avant."), Col("Nouvelle_valeur", "Text", "Valeur après."), Col("Source", "Text", "Source de la nouvelle valeur."),
    Col("Motif", "Text", "Motif."), Col("Statut_avant", "Text", "Statut de validation avant."), Col("Statut_apres", "Text", "Statut de validation après."),
    Col("Origine", "Choice", "Origine.", choices=["Grist", "ANALYSE", "AGORA", "import", "synchronisation"])]))

# =============================================================================================
# F. Documents, imports, synchronisation
# =============================================================================================
T.append(Table("Fichiers_sources", "F. Documents et imports", "Fichiers sources (Excel RICA, études, pièces justificatives).", ptge=False, cols=[
    Col("PTGE", "Ref", "PTGE (vide = fichier national).", ref="PTGE"), Col("Titre", "Text", "Titre.", required=True),
    Col("Categorie", "Choice", "Catégorie.", choices=["RICA", "étude", "arrêté", "données hydrologiques", "données agricoles", "autre"]),
    Col("Organisme_source", "Text", "Organisme."), Col("Annee", "Int", "Année."), Col("URL_stockage", "Text", "Emplacement dans le stockage sécurisé."),
    Col("Fichier", "Attachments", "Pièce jointe (fichiers légers)."), Col("Format", "Text", "Format."), Col("Date_import", "DateTime", "Date."),
    Col("Responsable", "Text", "Responsable."), Col("Statut_validation", "Choice", "Statut.", choices=STATUT_VALIDATION),
    Col("Donnees_extraites", "Bool", "Des données ont été extraites."), Col("Empreinte", "Text", "Empreinte SHA-256 du fichier."), Col("Commentaire", "Text", "Commentaire.")]))
T.append(Table("Imports", "F. Documents et imports", "Lots d'import contrôlés (aperçu puis validation).", ptge=False, cols=[
    Col("PTGE", "Ref", "PTGE (vide = national).", ref="PTGE"), Col("Type_import", "Choice", "Type.", choices=["RICA", "volumes", "hypothèses", "leviers", "recensement", "autre"]),
    Col("Fichier_source", "Ref", "Fichier.", ref="Fichiers_sources"), Col("Date_import", "DateTime", "Date."), Col("Utilisateur", "Text", "Utilisateur."),
    Col("Statut", "Choice", "Statut.", choices=["aperçu", "validé", "intégré", "rejeté"]), Col("Nombre_lignes", "Int", "Lignes."),
    Col("Nombre_erreurs", "Int", "Erreurs."), Col("Rapport_controle", "Text", "Rapport de contrôle."), Col("Version_script", "Text", "Version du traitement."),
    Col("Date_validation", "DateTime", "Validation.")]))
T.append(Table("Synchronisations", "F. Documents et imports", "Journal des échanges entre Grist et TERRITEAU.", ptge=False, cols=[
    Col("PTGE", "Ref", "PTGE.", ref="PTGE"), Col("Date", "DateTime", "Date."),
    Col("Sens", "Choice", "Sens.", choices=["Grist vers TERRITEAU", "TERRITEAU vers Grist"]), Col("Type_objet", "Text", "Objet."),
    Col("Identifiant_objet", "Text", "Identifiant."), Col("Statut", "Choice", "Statut.", choices=["ok", "erreur", "conflit", "reprise"]),
    Col("Erreur", "Text", "Erreur."), Col("Nombre_enregistrements", "Int", "Enregistrements."), Col("Version_donnees", "Text", "Version.")]))
T.append(Table("Soumissions", "F. Documents et imports", "Saisies des formulaires publics, à vérifier avant intégration (jamais de modification directe des données validées).",
               ptge=False, cols=[
    Col("PTGE", "Ref", "PTGE déclaré (à contrôler).", ref="PTGE"), Col("Formulaire", "Text", "Formulaire d'origine."),
    Col("Table_cible", "Text", "Table à alimenter."), Col("Contenu", "Text", "Contenu saisi (JSON)."), Col("Auteur", "Text", "Auteur déclaré."),
    Col("Email", "Text", "E-mail déclaré."), Col("Date", "DateTime", "Date."),
    Col("Statut", "Choice", "Statut.", choices=["à vérifier", "intégrée", "rejetée"]), Col("Controle", "Text", "Résultat du contrôle.")]))

TABLES: Dict[str, Table] = {t.id: t for t in T}
TABLES_PTGE = [t.id for t in T if any(c.id == "PTGE" for c in t.cols) and t.id != "PTGE"]
TABLES_NATIONALES = [t.id for t in T if t.national]


def ordre_creation() -> List[str]:
    """Toutes les tables sont créées sans leurs références, puis les références sont ajoutées : l'ordre importe peu."""
    return [t.id for t in T]
