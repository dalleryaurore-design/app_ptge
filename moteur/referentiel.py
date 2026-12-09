# -*- coding: utf-8 -*-
"""
Référentiel unique d'un PTGE
============================
Toutes les pages lisent ici le périmètre, les sous-bassins, les communes, les masses d'eau, les OUGC, les types
d'exploitations, les filières, les indicateurs et le vocabulaire des statuts de validation. Aucun écran ne doit
recompter ces éléments ni écrire un nombre en dur : il affiche ``REF``.

Sources, par ordre de priorité :
1. le registre du projet (``etat``), qui reçoit les corrections de l'animateur et du bureau d'études (et Grist) ;
2. le fichier du territoire (``donnees/territoire_<id>.json``) ;
3. la cartographie du périmètre (``donnees/perimetres/<id>.geojson`` et ``<id>_communes.csv``), si elle existe.
"""
from __future__ import annotations

import csv
import json
import os
from typing import Any, Dict, List, Optional

ICI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PERIMETRES = os.path.join(ICI, "donnees", "perimetres")

# ---------------------------------------------------------------------------------------------
# Vocabulaire unique des statuts de validation (hypothèses, enjeux, scénarios, étapes, livrables, typologie)
# ---------------------------------------------------------------------------------------------
VALIDATION = {
    "valide": ("Validé", "success"),
    "en_cours": ("En cours", "new"),
    "a_examiner": ("À examiner", "info"),
    "propose": ("Proposé", "info"),
    "conteste": ("Contesté", "error"),
    "exploratoire": ("Exploratoire", "new"),
    "verifie": ("Vérifié", "success"),
    "a_venir": ("À venir", ""),
    "a_faire": ("À faire", "warning"),
    "fait": ("Fait", "success"),
}
_SYNONYMES = {"validee": "valide", "validé": "valide", "valider": "valide", "proposee": "propose", "proposition": "propose",
              "contestee": "conteste", "ouverte": "conteste", "en débat": "propose", "termine": "valide", "terminee": "valide",
              "engagement": "valide", "faite": "valide", "courante": "en_cours", "verifiee": "verifie"}


def statut(code: Optional[str]) -> str:
    """Code de statut normalisé (les anciens codes restent lisibles)."""
    c = (code or "a_venir").strip().lower()
    return _SYNONYMES.get(c, c if c in VALIDATION else "propose")


def libelle_statut(code: Optional[str]):
    return VALIDATION[statut(code)]


# ---------------------------------------------------------------------------------------------
# Étapes d'un PTGE (instruction du 7 mai 2019, guide INRAE) : arbitrages, chantiers et livrables types
# ---------------------------------------------------------------------------------------------
ETAPES = [
    {"num": 1, "titre": "Périmètre, gouvernance et état des lieux",
     "chantiers": ["Arrêter le périmètre et la structure porteuse", "Installer le comité de pilotage et le comité de concertation",
                   "Réunir les données (prélèvements, volumes prélevables, assolements, économie agricole)"],
     "livrables": ["Arrêté ou délibération de périmètre", "Composition des instances", "État des lieux ressources-besoins"]},
    {"num": 2, "titre": "Diagnostic et scénario de référence",
     "chantiers": ["Valider la typologie des exploitations", "Valider les hypothèses de la référence (climat, prix, adaptation)",
                   "Partager et valider les enjeux"],
     "livrables": ["Diagnostic socio-économique", "Scénario de référence validé", "Liste des enjeux validée"]},
    {"num": 3, "titre": "Scénarios et programme d'actions",
     "chantiers": ["Composer et comparer les scénarios", "Analyse économique et financière (guide INRAE)",
                   "Arbitrer le programme d'actions et la répartition de l'eau"],
     "livrables": ["Analyse coûts-avantages et multicritère", "Programme d'actions chiffré", "Plan de financement", "Règles de répartition"]},
    {"num": 4, "titre": "Mise en œuvre, financement et suivi",
     "chantiers": ["Signer les engagements des maîtres d'ouvrage", "Mettre en place les indicateurs de suivi", "Bilan à mi-parcours"],
     "livrables": ["PTGE validé par le préfet", "Tableau de bord de suivi", "Bilans annuels"]},
]


def _lire_perimetre(pid: str) -> Dict[str, Any]:
    """Surfaces, unités hydrographiques et communes tirées de la cartographie (si elle existe)."""
    out: Dict[str, Any] = {"surfaces": {}, "unites": [], "communes": None, "conf": {}}
    conf_f = os.path.join(PERIMETRES, pid + ".json")
    if os.path.isfile(conf_f):
        with open(conf_f, encoding="utf-8") as f:
            out["conf"] = json.load(f)
    geo_f = os.path.join(PERIMETRES, pid + ".geojson")
    if os.path.isfile(geo_f):
        with open(geo_f, encoding="utf-8") as f:
            geo = json.load(f)
        for ft in geo["features"]:
            p = ft["properties"]
            if p.get("nature") == "perimetre":
                out["surfaces"][p["code"]] = p.get("surface_km2")
            elif p.get("nature") == "sous_bassin":
                out["unites"].append({"code": p["code"], "nom": p["nom"], "surface_km2": p.get("surface_km2")})
    com_f = os.path.join(PERIMETRES, pid + "_communes.csv")
    if os.path.isfile(com_f):
        with open(com_f, encoding="utf-8") as f:
            com = list(csv.DictReader(f, delimiter=";"))
        out["communes"] = {"elargi": len(com), "strict": sum(1 for c in com if float(c["part_strict"]) >= 0.01),
                           "liste": [{"code": c["code"], "nom": c["nom"], "dep": c["codeDepartement"], "unite": c["sous_bassin"]} for c in com]}
    return out


_CACHE: Dict[str, Dict[str, Any]] = {}


def construire(data: Dict[str, Any], etat: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Référentiel du PTGE chargé. Le registre (etat["referentiel"]) peut compléter ou corriger les champs descriptifs."""
    pid = data.get("id", "gabarit")
    if pid not in _CACHE:
        _CACHE[pid] = _lire_perimetre(pid)
    geo = _CACHE[pid]
    t = data["territoire"]
    loc = (etat or {}).get("referentiel", {})

    unites = geo["unites"]
    sbs = []
    for s in t["sous_bassins"]:
        codes = s.get("codes", [])
        u = [x for x in unites if x["code"] in codes]
        sbs.append({"id": s["id"], "nom": s["nom"], "description": s.get("description", ""), "codes": codes, "unites": u,
                    "surface_km2": sum(x["surface_km2"] or 0 for x in u) or None})
    ougc = loc.get("ougc") or [x.strip() for x in str(t.get("ougc", "")).split(";") if x.strip()]
    masses = loc.get("masses_eau") or t.get("masses_eau") or []
    types = [{"id": x["id"], "court": x["court"], "nom": x["nom"], "nombre": x["nombre"], "sous_bassins": list(x.get("sous_bassins", {}))}
             for x in data["types"]]
    filieres = [{"id": k, "libelle": v["libelle"], "unite": v.get("unite", "")} for k, v in data["filieres"].items()]
    surf = geo["surfaces"]
    surface = loc.get("surface_km2") or t.get("surface_km2") or surf.get("elargi") or surf.get("strict")
    statut_typo = statut(loc.get("statut_typologie") or t.get("statut_typologie") or "propose")
    from .amc import CRITERES  # import tardif : amc dépend du moteur
    return {
        "id": pid,
        "nom": loc.get("nom") or t["nom"],
        "fictif": pid == "gabarit",
        "structure_porteuse": loc.get("structure_porteuse") or t.get("structure_porteuse", ""),
        "perimetre": loc.get("perimetre") or t.get("perimetre") or geo["conf"].get("description", ""),
        "departements": geo["conf"].get("departements", loc.get("departements", [])),
        "surface_km2": surface,
        "surfaces": surf,
        "etape": int(loc.get("etape") or t.get("etape_ptge") or 1),
        "sous_bassins": sbs,
        "n_sous_bassins": len(sbs),
        "unites_hydro": unites,
        "n_unites_hydro": len(unites),
        "communes": geo["communes"],
        "n_communes": (geo["communes"] or {}).get("elargi"),
        "masses_eau": masses,
        "n_masses_eau": len(masses) or None,
        "ougc": ougc,
        "n_ougc": len(ougc),
        "types": types,
        "n_types": len(types),
        "n_exploitations": sum(x["nombre"] for x in types),
        "statut_typologie": statut_typo,
        "date_typologie": loc.get("date_typologie") or t.get("date_typologie", ""),
        "filieres": filieres,
        "n_filieres": len(filieres),
        "indicateurs": [{"id": c[0] if isinstance(c, (list, tuple)) else c.get("id"),
                         "libelle": c[1] if isinstance(c, (list, tuple)) else c.get("libelle")} for c in CRITERES],
        "n_leviers": len(data.get("leviers", [])),
        "volume_prelevable_mm3": t.get("volume_prelevable_actuel_mm3"),
        "reduction_pct": t.get("reduction_reglementaire_pct"),
        "sources": geo["conf"].get("sources", []),
    }


# Paramètres des fiches de type modifiables par l'animateur ou le bureau d'études (08/12/2026) : chaque modification est
# gardée dans le registre (etat["types_modifs"]) et tracée dans etat["historique_types"] (avant, après, qui, quand, source)
CHAMPS_TYPE = [
    ("nombre", "Nombre d'exploitations", ""), ("uta", "Travail total (UTA)", "UTA"),
    ("uta_familiale", "Travail familial (UTA)", "UTA"), ("efficience", "Efficience de l'irrigation", "0-1"),
    ("v_attribue", "Volume attribué", "m³"), ("charges_structure", "Charges de structure", "€/an"),
    ("aides", "Aides (PAC…)", "€/an"), ("annuites", "Annuités", "€/an"),
    ("taux_subvention_materiel", "Taux de subvention du matériel d'irrigation", "0-1"),
    ("taux_subvention_acces", "Taux de subvention de l'accès à la ressource", "0-1"),
]


def champs_type(t: Dict[str, Any]) -> List[tuple]:
    """Champs modifiables d'un type : champs simples, parts du parc de matériel, surfaces par culture."""
    out = list(CHAMPS_TYPE)
    out += [(f"materiel.{m}", f"Part du parc : {m}", "0-1") for m in (t.get("materiel") or {})]
    out += [(f"irrigue.{c}", f"Surface irriguée : {c}", "ha") for c in (t.get("irrigue") or {})]
    out += [(f"pluvial.{c}", f"Surface en sec : {c}", "ha") for c in (t.get("pluvial") or {})]
    return out


def lire_champ(t: Dict[str, Any], champ: str):
    if "." in champ:
        a, b = champ.split(".", 1)
        return (t.get(a) or {}).get(b)
    return t.get(champ)


def appliquer_types_modifs(data: Dict[str, Any], tm: Dict[str, Dict[str, float]]) -> Dict[str, Any]:
    import copy
    d = dict(data)
    d["types"] = copy.deepcopy(data["types"])
    for t in d["types"]:
        for champ, v in (tm.get(t["id"]) or {}).items():
            if "." in champ:
                a, b = champ.split(".", 1)
                t.setdefault(a, {})[b] = v
            else:
                t[champ] = int(round(v)) if champ == "nombre" else v
        if tm.get(t["id"]):
            t["modifie_localement"] = True
    d["_types_modifs"] = tm
    return d


def donnees_effectives(data: Dict[str, Any], etat: Dict[str, Any]) -> Dict[str, Any]:
    """Données du territoire + valeurs saisies dans ANALYSE (formulaires ou import), enregistrées dans le registre
    (donc dans Grist en déploiement) : paramètres, effets et coûts des leviers (etat["leviers_locaux"])."""
    sur = etat.get("leviers_locaux") or {}
    tm = etat.get("types_modifs") or {}
    if tm:
        data = appliquer_types_modifs(data, tm)
    if not sur:
        return data
    import copy
    d = dict(data)
    d["leviers"] = copy.deepcopy(data["leviers"])
    for l in d["leviers"]:
        x = sur.get(l["id"])
        if not x:
            continue
        for bloc in ("parametres", "effet", "couts"):
            l.setdefault(bloc, {}).update(x.get(bloc, {}))
        for k in ("statut", "source"):
            if x.get(k):
                l[k] = x[k]
        l["a_valider"] = x.get("note") or "Valeur saisie localement dans ANALYSE"
    d["_surcharges"] = sur
    return d


def catalogue() -> List[Dict[str, Any]]:
    """Catalogue des PTGE (donnees/ptge/catalogue.json) : ceux qui ont un jeu de données sont calculables."""
    f = os.path.join(ICI, "donnees", "ptge", "catalogue.json")
    if not os.path.isfile(f):
        return []
    with open(f, encoding="utf-8") as h:
        return json.load(h)["ptge"]


def avancement(ref: Dict[str, Any], etat: Dict[str, Any], scenarios: List[Dict[str, Any]], hyp_libelles) -> List[Dict[str, Any]]:
    """Avancement par étape : statut, arbitrages restants (tirés du registre), chantiers et livrables."""
    courant = ref["etape"]
    suivi = etat.get("etapes", {})
    reg = etat.get("hypotheses_registre", {})
    arb = {1: [], 2: [], 3: [], 4: []}
    arb[1] += [f"Enjeu à valider : {x['libelle']}" for x in etat.get("enjeux", []) if statut(x.get("statut")) != "valide"]
    if ref["statut_typologie"] != "valide":
        arb[2].append(f"Typologie ({ref['n_types']} types) à valider")
    arb[2] += [f"Hypothèse {libelle_statut(v['etat'])[0].lower()} : {hyp_libelles(k)}" for k, v in reg.items() if statut(v.get("etat")) != "valide"]
    s0 = next((s for s in scenarios if s["id"] == "S0"), None)
    if s0 and statut(s0.get("statut")) != "valide":
        arb[2].append("Scénario de référence à valider")
    arb[2] += [f"Controverse ouverte : {hyp_libelles(c['cle'])}" for c in etat.get("contestations", []) if c.get("statut") == "ouverte"]
    arb[3] += [f"Scénario {s['id']} {libelle_statut(s.get('statut'))[0].lower()} : {s.get('nom', '')}" for s in scenarios
               if s["id"] != "S0" and statut(s.get("statut")) not in ("valide", "verifie")]
    arb[4] += [f"Proposition sans engagement : {p['titre']}" for p in etat.get("propositions", []) if p.get("statut") == "proposition"]
    out = []
    for et in ETAPES:
        n = et["num"]
        s = suivi.get(str(n), {})
        # Une étape antérieure n'est « validée » que si plus rien n'y reste à arbitrer (ou si l'instance l'a validée explicitement) :
        # le tableau de bord ne peut pas afficher « validé » à côté d'hypothèses encore à examiner.
        defaut = ("valide" if not arb[n] else "en_cours") if n < courant else "en_cours" if n == courant else "a_venir"
        st = statut(s.get("statut") or defaut)
        liv_etat = s.get("livrables", {})
        ch_etat = s.get("chantiers", {})
        out.append({"num": n, "titre": et["titre"], "statut": st, "libelle": libelle_statut(st),
                    "arbitrages": arb[n],
                    "chantiers": [{"libelle": c, "statut": statut(ch_etat.get(c, "fait" if st == "valide" else "a_faire"))}
                                  for c in et["chantiers"] + s.get("chantiers_ajoutes", [])],
                    "livrables": [{"libelle": l, "statut": statut(liv_etat.get(l, {}).get("statut", "fait" if st == "valide" else "a_faire")),
                                   "lien": liv_etat.get(l, {}).get("lien", "")} for l in et["livrables"]]})
    return out
