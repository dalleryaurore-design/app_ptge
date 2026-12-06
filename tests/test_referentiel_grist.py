# -*- coding: utf-8 -*-
"""Construction complète du référentiel sur un faux serveur Grist en mémoire (aucun accès réseau).

Vérifie : création des 47 tables en deux passes, références résolues, recensement importé, catalogues, chargement de
Garonne Amont, données de démonstration, règles d'accès, idempotence (deuxième passage sans doublon).
Lancer : python tests/test_referentiel_grist.py [dossier ptge]
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from referentiel_grist import construire  # noqa: E402
from referentiel_grist.schema import T  # noqa: E402

PTGE_DIR = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..", "..", "ptge")

from faux_grist import FauxGrist  # noqa: E402



from referentiel_grist.client import Grist  # noqa: E402
_l = list(Grist._lots([{"a": 1}, {"a": 2, "b": 3}, {"a": 4}], 500))
assert sorted(len(x) for x in _l) == [1, 2] and all(len({tuple(sorted(y)) for y in x}) == 1 for x in _l), "lots homogènes"

g = FauxGrist()
g.t["Sources"] = {"cols": {}, "rows": {}}   # comme le document de démonstration : une table déjà créée
for c in [c for c in T[0].cols][:0]:
    pass
args = ["--tout", "--recensement", PTGE_DIR]
construire.main(args, client=g)
n_tables = len(g.tables())
n_ptge, n_liv = len(g.t["PTGE"]["rows"]), len(g.t["Livrables"]["rows"])
compte = {t: len(g.t[t]["rows"]) for t in g.tables()}
construire.main(args, client=g)   # idempotence
compte2 = {t: len(g.t[t]["rows"]) for t in g.tables()}
diff = {t: (compte[t], compte2[t]) for t in compte if compte[t] != compte2[t] and t not in ("Journal", "Synchronisations")}
assert n_tables == len(T), (n_tables, len(T))
assert n_ptge == 137, n_ptge
assert not diff, f"doublons au second passage : {diff}"
assert len(g.t["_grist_ACLRules"]["rows"]) > 100
gar = next(i for i, r in g.t["PTGE"]["rows"].items() if r["Code"] == "PTGE05009")
assert any(r["PTGE"] == gar for r in g.t["Types_exploitation"]["rows"].values())
assert all(r.get("Sous_bassin") for r in g.t["Sous_bassin_Unites_hydro"]["rows"].values())
print(f"{n_tables} tables, {n_ptge} PTGE, {n_liv} livrables, {compte['Types_exploitation']} types, {compte['Scenarios']} scénarios, "
      f"{compte['Scenario_leviers']} leviers de scénario, {len(g.t['_grist_ACLRules']['rows'])} règles ; second passage sans doublon")
