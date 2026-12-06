# -*- coding: utf-8 -*-
"""Client REST Grist minimal (sans dépendance), côté serveur uniquement.

Variables d'environnement (jamais dans le dépôt) :
* ``GRIST_SERVEUR``   : https://grist.numerique.gouv.fr (cible) ou https://docs.getgrist.com (démonstration) ;
* ``GRIST_API_KEY``   : clé du compte technique ;
* ``GRIST_REF_DOC_ID``: identifiant du document « TERRITEAU – PTGE ».
"""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict, List, Optional


class ErreurGrist(RuntimeError):
    pass


class Grist:
    def __init__(self, doc_id: Optional[str] = None, serveur: Optional[str] = None, cle: Optional[str] = None):
        self.serveur = (serveur or os.environ.get("GRIST_SERVEUR") or "https://grist.numerique.gouv.fr").rstrip("/")
        self.cle = cle or os.environ.get("GRIST_API_KEY")
        self.doc = doc_id or os.environ.get("GRIST_REF_DOC_ID")
        if not self.cle:
            raise ErreurGrist("GRIST_API_KEY absente : la définir dans l'environnement (jamais dans le code).")

    @classmethod
    def disponible(cls) -> bool:
        return bool(os.environ.get("GRIST_API_KEY") and os.environ.get("GRIST_REF_DOC_ID"))

    # -- bas niveau ---------------------------------------------------------------------------
    def requete(self, methode: str, chemin: str, corps: Any = None, essais: int = 3) -> Any:
        url = f"{self.serveur}/api/{chemin.lstrip('/')}"
        data = json.dumps(corps).encode("utf-8") if corps is not None else None
        for i in range(essais):
            req = urllib.request.Request(url, method=methode, data=data, headers={
                "Authorization": f"Bearer {self.cle}", "Content-Type": "application/json"})
            try:
                with urllib.request.urlopen(req, timeout=60) as r:
                    txt = r.read().decode("utf-8")
                return json.loads(txt) if txt else {}
            except urllib.error.HTTPError as e:
                msg = e.read().decode("utf-8", "replace")[:500]
                if e.code in (429, 502, 503, 504) and i < essais - 1:   # quota ou indisponibilité : reprise
                    time.sleep(2 ** i)
                    continue
                raise ErreurGrist(f"{methode} {chemin} -> {e.code} {msg}") from None
            except urllib.error.URLError as e:
                if i < essais - 1:
                    time.sleep(2 ** i)
                    continue
                raise ErreurGrist(f"{methode} {chemin} -> {e.reason}") from None

    def d(self, chemin: str) -> str:
        return f"docs/{self.doc}/{chemin}"

    # -- tables et colonnes -------------------------------------------------------------------
    def tables(self) -> List[str]:
        return [t["id"] for t in self.requete("GET", self.d("tables"))["tables"]]

    def colonnes(self, table: str) -> List[Dict[str, Any]]:
        return self.requete("GET", self.d(f"tables/{table}/columns?hidden=true"))["columns"]

    # -- enregistrements ----------------------------------------------------------------------
    def lire(self, table: str, filtre: Optional[Dict[str, list]] = None, limite: int = 0) -> List[Dict[str, Any]]:
        q = []
        if filtre:
            q.append("filter=" + urllib.parse.quote(json.dumps(filtre)))
        if limite:
            q.append(f"limit={limite}")
        recs = self.requete("GET", self.d(f"tables/{table}/records" + ("?" + "&".join(q) if q else "")))["records"]
        return [{"id": r["id"], **r["fields"]} for r in recs]

    @staticmethod
    def _lots(lignes: List[Dict[str, Any]], taille: int):
        """Grist exige les mêmes champs pour toutes les lignes d'un envoi : regroupement par jeu de colonnes."""
        groupes: Dict[tuple, list] = {}
        for x in lignes:
            groupes.setdefault(tuple(sorted(x)), []).append(x)
        for g in groupes.values():
            for i in range(0, len(g), taille):
                yield g[i:i + taille]

    def ajouter(self, table: str, lignes: List[Dict[str, Any]], lot: int = 500) -> List[int]:
        ids = []
        for paquet in self._lots(lignes, lot):
            r = self.requete("POST", self.d(f"tables/{table}/records"), {"records": [{"fields": x} for x in paquet]})
            ids += [x["id"] for x in r["records"]]
        return ids

    def modifier(self, table: str, lignes: List[Dict[str, Any]], lot: int = 500) -> None:
        for paquet in self._lots(lignes, lot):
            self.requete("PATCH", self.d(f"tables/{table}/records"),
                         {"records": [{"id": x["id"], "fields": {k: v for k, v in x.items() if k != "id"}} for x in paquet]})

    def fusionner(self, table: str, cle: List[str], lignes: List[Dict[str, Any]], lot: int = 500) -> None:
        """Ajoute ou met à jour selon la clé métier (PUT /records : add_or_update)."""
        for paquet in self._lots(lignes, lot):
            self.requete("PUT", self.d(f"tables/{table}/records"), {"records": [
                {"require": {k: x[k] for k in cle}, "fields": {k: v for k, v in x.items() if k not in cle}} for x in paquet]})

    def actions(self, actions: list) -> Any:
        return self.requete("POST", self.d("apply"), actions)
