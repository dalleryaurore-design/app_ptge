# -*- coding: utf-8 -*-
"""
Données à expertiser
====================
Liste des valeurs du modèle qui reposent sur une estimation, avec l'organisme à solliciter et son rôle (jamais de nom
de personne : décision du 08/12/2026, pas de données personnelles dans Grist). Chaque ligne porte une clé
d'hypothèse du PTGE : la valeur saisie dans la page « Données à expertiser » suit le même chemin que les autres
hypothèses (registre local, ou table Hypotheses de Grist avec versions et journal quand le PTGE est ouvert depuis le
référentiel). Clés reconnues par le moteur (scenario.contexte) : hypothèses, ``prix.<culture>``, ``charges.<culture>``,
``retours_etiage.<sous-bassin>``.

Les valeurs du référentiel national de coûts de l'irrigation (Referentiel_irrigation) marquées ESTIMATION sont
listées à part : elles valent pour tous les PTGE et se corrigent dans Grist par la personne habilitée.
"""
from __future__ import annotations

from typing import Any, Dict, List

from . import financier

CONTACTS = {
    "ca": ("Chambre régionale d'agriculture d'Occitanie", "Conseiller irrigation ou économie des exploitations"),
    "ca_elevage": ("Chambre d'agriculture (département)", "Conseiller élevage et fourrages"),
    "srise": ("DRAAF Occitanie – SRISE", "Chargé d'études RICA et recensement agricole"),
    "smeag": ("SMEAG (PGE Garonne-Ariège)", "Chargé de mission gestion d'étiage"),
    "brgm": ("BRGM Occitanie", "Hydrogéologue régional"),
    "ougc": ("OUGC du bassin (organisme unique de gestion collective)", "Responsable du plan annuel de répartition"),
    "agence": ("Agence de l'eau Adour-Garonne", "Service redevances, délégation territoriale"),
    "inrae": ("INRAE (équipe OPTIRRIG)", "Responsable des abaques volume-rendement"),
    "be": ("Bureau d'études du PTGE", "Chef de projet de l'analyse économique"),
}

# (clé, libellé, unité, pourquoi c'est à expertiser, contact)
HYPOTHESES = [
    ("part_prelevements_jours_deficit", "Part des prélèvements d'irrigation qui tombe les jours sous le DOE", "",
     "Calculée sur les débits observés (influencés) et un calendrier type ; à confronter au modèle du PGE et aux calendriers réels", "smeag"),
    ("prix_electricite_kwh", "Prix de l'électricité payé par les irrigants", "€/kWh",
     "Prix moyen national non résidentiel (Eurostat) ; les contrats d'irrigation (heures creuses d'été) peuvent être plus bas", "ca"),
    ("irrigation_rica_part_sau_gc", "Part irriguée de la SAU de l'exploitation RICA grandes cultures", "",
     "Sert à retirer l'irrigation déjà comptée dans les charges du RICA (double compte)", "srise"),
    ("irrigation_rica_part_sau_pcpe", "Part irriguée de la SAU de l'exploitation RICA polyculture-élevage", "", "Idem", "srise"),
    ("prelevement_rica_m3_ha", "Prélèvement moyen par hectare irrigué de l'échantillon RICA", "m³/ha", "Idem", "srise"),
    ("dispersion_revenu_type", "Dispersion des revenus dans un type (écart-type / EBE)", "",
     "À remplacer par les quartiles de revenu du RICA par orientation", "srise"),
    ("seuil_revenu_par_uta_familiale", "Seuil de revenu par travailleur familial", "€/UTA", "Seuil de viabilité à justifier", "srise"),
    ("reduction_reglementaire_pct", "Baisse réglementaire du volume prélevable", "%", "AUP et révision des volumes", "ougc"),
]


def lignes(data: Dict[str, Any], etat: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Lignes du tableau : valeur de référence, valeur locale saisie (s'il y en a), source, contact."""
    hyp = {h["cle"]: h for h in data.get("hypotheses", [])}
    val = etat.get("valeurs") or {}
    out = []

    def ajouter(cle, theme, lib, unite, defaut, source, pourquoi, contact):
        org, role = CONTACTS[contact]
        out.append({"cle": cle, "theme": theme, "libelle": lib, "unite": unite, "defaut": defaut, "locale": val.get(cle),
                    "source": source or "", "pourquoi": pourquoi, "organisme": org, "role": role,
                    "statut": (etat.get("statuts_valeurs") or {}).get(cle)})

    for cle, lib, unite, pq, ct in HYPOTHESES:
        h = hyp.get(cle)
        if h is None and cle != "prix_electricite_kwh":
            continue
        ajouter(cle, "Hypothèses", (h or {}).get("libelle") or lib, (h or {}).get("unite", unite),
                (h or {}).get("valeur"), (h or {}).get("source", ""), pq, ct)
    for c, cu in data.get("cultures", {}).items():
        if "ESTIMATION" in str(cu.get("source_charges", "")).upper():
            ajouter(f"charges.{c}", "Cultures", f"Charges opérationnelles : {cu['libelle']}", "€/ha", cu.get("charges_ope"),
                    cu.get("source_charges"), "Indice de culture estimé (charges RICA de l'exploitation réparties par culture)", "ca")
        if c in ("mais_fourrage", "prairie") or "ESTIMATION" in str(cu.get("source_prix", "")).upper():
            ajouter(f"prix.{c}", "Cultures", f"Prix : {cu['libelle']}", "€/t" + (" MS" if "MS" in str(cu.get("unite", "")) else ""),
                    cu.get("prix"), cu.get("source_prix"), "Barèmes hors Occitanie", "ca_elevage")
    for sb in data.get("territoire", {}).get("sous_bassins", []):
        if "part_retours_etiage" in sb:
            ajouter(f"retours_etiage.{sb['id']}", "Eau", f"Part des retours d'irrigation restituée à l'étiage : {sb['nom']}", "",
                    sb["part_retours_etiage"], sb.get("source_retours"), "Dépend de la connexion nappe-rivière du sous-bassin", "brgm")
    return out


def referentiel_estimations() -> List[Dict[str, Any]]:
    """Valeurs nationales du référentiel de coûts de l'irrigation marquées ESTIMATION (à corriger dans Grist)."""
    R = financier.referentiel()
    out = []
    for bloc in ("equipement", "acces", "energie"):
        items = R[bloc].items() if bloc != "energie" else [("", R[bloc])]
        for objet, params in items:
            for p, x in (params or {}).items():
                if isinstance(x, dict) and x.get("ref") == "ESTIMATION":
                    out.append({"code": ".".join(z for z in (bloc, objet, p) if z), "libelle": x.get("libelle") or p,
                                "valeur": x.get("valeur"), "unite": x.get("unite", ""), "precision": x.get("precision", "")})
    return out
