# -*- coding: utf-8 -*-
"""
État du projet (registres, variantes, valeurs saisies)
======================================================
Un registre par territoire : valeurs locales, scénarios, contestations, propositions, séances, journal. Chaque
modification ajoute une entrée au journal (qui, quoi, quand) : rien n'est écrasé sans trace.

Deux lieux d'enregistrement :

* **Grist** si les variables d'environnement ``GRIST_API_KEY`` et ``GRIST_DOC_ID`` sont définies (déploiement :
  le disque de Render est effacé à chaque redémarrage). Table ``Registres`` (une ligne par territoire : Territoire,
  Contenu = registre JSON, Mis_a_jour, Version) et table ``Journal`` (une ligne par action, lisible dans Grist).
  ``GRIST_SERVEUR`` vaut par défaut https://docs.getgrist.com. La clé n'est jamais écrite dans le dépôt.
* sinon un **fichier** ``etat/projet_<territoire>.json`` (poste local).

Le registre d'un territoire réel démarre vide ; seul le territoire fictif de démonstration est pré-rempli.
"""
from __future__ import annotations

import copy
import datetime as dt
import json
import os
import threading
import time
import urllib.parse
import urllib.request
from typing import Any, Dict, Optional

from . import programme as P

ICI = os.path.dirname(os.path.abspath(__file__))
DOSSIER = os.path.join(ICI, "..", "etat")
_VERROU = threading.Lock()
_CACHE: Dict[str, Dict[str, Any]] = {}     # territoire -> {"e": registre, "t": heure de lecture, "row": id Grist}
DUREE_CACHE = 20.0                          # s : relecture de Grist au plus toutes les 20 s (modifs faites dans Grist)
REFERENCE_DEFAUT = {"climat": "central", "marche": "tendanciel", "intrants": "tendanciel", "adaptation": "moderee",
                    "structures": "tendance", "horizon": "2050", "regle": "uniforme", "allocation": "proportionnelle"}


def maintenant() -> str:
    return dt.datetime.now().strftime("%Y-%m-%d %H:%M")


def _territoire(data: Dict[str, Any]) -> str:
    return data.get("id") or "gabarit"


def fichier(territoire: str) -> str:
    return os.path.join(DOSSIER, f"projet_{territoire}.json")


# ---------------------------------------------------------------------------------------------
# Registre initial
# ---------------------------------------------------------------------------------------------
def initial(data: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "version": 1, "territoire": _territoire(data), "niveau": "standard", "reference": dict(REFERENCE_DEFAUT),
        "valeurs": {}, "statuts_valeurs": {}, "scenarios": copy.deepcopy(data["scenarios"]),
        "enjeux": copy.deepcopy(data["enjeux"]),
        "hypotheses_registre": {h["cle"]: {"etat": "a_examiner", "instance": "", "date": ""} for h in data["hypotheses"]},
        "contestations": [], "propositions": [], "seances": [],
        "journal": [{"date": maintenant(), "auteur": "application", "action": "Registre du territoire créé"}],
    }


# ---------------------------------------------------------------------------------------------
# Grist (API REST, sans dépendance)
# ---------------------------------------------------------------------------------------------
def grist_actif() -> bool:
    return bool(os.environ.get("GRIST_API_KEY") and os.environ.get("GRIST_DOC_ID"))


def _grist(methode: str, chemin: str, corps: Optional[dict] = None) -> dict:
    serveur = os.environ.get("GRIST_SERVEUR", "https://docs.getgrist.com").rstrip("/")
    url = f"{serveur}/api/docs/{os.environ['GRIST_DOC_ID']}/{chemin}"
    req = urllib.request.Request(url, method=methode, data=json.dumps(corps).encode("utf-8") if corps is not None else None,
                                 headers={"Authorization": f"Bearer {os.environ['GRIST_API_KEY']}",
                                          "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=20) as r:
        txt = r.read().decode("utf-8")
    return json.loads(txt) if txt else {}


def _grist_lire(territoire: str):
    f = urllib.parse.quote(json.dumps({"Territoire": [territoire]}))
    recs = _grist("GET", f"tables/Registres/records?filter={f}").get("records", [])
    if not recs:
        return None, None
    r = recs[0]
    return json.loads(r["fields"]["Contenu"]), r["id"]


def _grist_ecrire(territoire: str, e: Dict[str, Any], row: Optional[int]) -> int:
    champs = {"Territoire": territoire, "Contenu": json.dumps(e, ensure_ascii=False), "Mis_a_jour": maintenant(),
              "Version": len(e.get("journal", []))}
    if row:
        _grist("PATCH", "tables/Registres/records", {"records": [{"id": row, "fields": champs}]})
        return row
    return _grist("POST", "tables/Registres/records", {"records": [{"fields": champs}]})["records"][0]["id"]


def _grist_journal(territoire: str, entree: Dict[str, str]) -> None:
    try:
        _grist("POST", "tables/Journal/records", {"records": [{"fields": {
            "Territoire": territoire, "Date": entree["date"], "Auteur": entree["auteur"], "Action": entree["action"]}}]})
    except Exception:  # le journal lisible est secondaire : le registre JSON garde le journal complet
        pass


# ---------------------------------------------------------------------------------------------
# Interface utilisée par l'application
# ---------------------------------------------------------------------------------------------
def charger(data: Dict[str, Any]) -> Dict[str, Any]:
    t = _territoire(data)
    with _VERROU:
        c = _CACHE.get(t)
        if c and (not grist_actif() or time.time() - c["t"] < DUREE_CACHE):
            return P.synchroniser(copy.deepcopy(c["e"]), data)
        if grist_actif():
            e, row = _grist_lire(t)
            if e is None:
                e = initial(data)
                row = _grist_ecrire(t, e, None)
        else:
            row = None
            if os.path.exists(fichier(t)):
                with open(fichier(t), encoding="utf-8") as f:
                    e = json.load(f)
            else:
                e = initial(data)
                _ecrire_fichier(t, e)
        e.setdefault("territoire", t)
        _CACHE[t] = {"e": e, "t": time.time(), "row": row}
        return P.synchroniser(copy.deepcopy(e), data)


def _ecrire_fichier(t: str, e: Dict[str, Any]) -> None:
    os.makedirs(DOSSIER, exist_ok=True)
    tmp = fichier(t) + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(e, f, ensure_ascii=False, indent=1)
    os.replace(tmp, fichier(t))


def _ecrire(t: str, e: Dict[str, Any]) -> None:
    row = _CACHE.get(t, {}).get("row")
    if grist_actif():
        row = _grist_ecrire(t, e, row)
    else:
        _ecrire_fichier(t, e)
    _CACHE[t] = {"e": copy.deepcopy(e), "t": time.time(), "row": row}


def enregistrer(e: Dict[str, Any], action: str, auteur: str = "utilisateur") -> None:
    t = e.get("territoire") or "gabarit"
    entree = {"date": maintenant(), "auteur": auteur, "action": action}
    with _VERROU:
        e.setdefault("journal", []).append(entree)
        _ecrire(t, e)
    if grist_actif():
        _grist_journal(t, entree)


def reinitialiser(data: Dict[str, Any]) -> Dict[str, Any]:
    t = _territoire(data)
    with _VERROU:
        e = initial(data)
        e["territoire"] = t
        _ecrire(t, e)
        return copy.deepcopy(e)


def prochain_id(liste) -> int:
    return max([x.get("id", 0) for x in liste if isinstance(x.get("id"), int)] or [0]) + 1
