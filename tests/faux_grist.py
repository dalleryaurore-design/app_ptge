# -*- coding: utf-8 -*-
"""Faux serveur Grist en mémoire (aucun accès réseau), partagé par les tests du référentiel et du connecteur."""


class FauxGrist:
    def __init__(self):
        self.t = {"_grist_ACLRules": {"cols": {}, "rows": {}}, "_grist_ACLResources": {"cols": {}, "rows": {}}}
        self.colref = 0

    # API utilisée par construire / sync / acces
    def d(self, chemin):
        return chemin

    def tables(self):
        return [k for k in self.t if not k.startswith("_grist")]

    def colonnes(self, table):
        return [{"id": c, "fields": f} for c, f in self.t[table]["cols"].items()]

    def _col(self, table, cid, fields):
        self.colref += 1
        if fields.get("type", "").startswith(("Ref:", "RefList:")):
            assert fields["type"].split(":")[1] in self.t, f"{table}.{cid} : table cible absente"
        self.t[table]["cols"][cid] = {**fields, "colRef": self.colref}

    def requete(self, methode, chemin, corps=None):
        if chemin == "tables" and methode == "POST":
            for tb in corps["tables"]:
                assert tb["id"] not in self.t, f"table {tb['id']} déjà créée"
                self.t[tb["id"]] = {"cols": {}, "rows": {}}
                for c in tb["columns"]:
                    self._col(tb["id"], c["id"], c["fields"])
            return {}
        table = chemin.split("/")[1]
        if chemin.endswith("/columns") and methode == "POST":
            for c in corps["columns"]:
                assert c["id"] not in self.t[table]["cols"], f"{table}.{c['id']} en double"
                self._col(table, c["id"], c["fields"])
            return {}
        if chemin.endswith("/columns") and methode == "PATCH":
            assert len({tuple(sorted(c["fields"])) for c in corps["columns"]}) == 1, "PATCH requires all records to have same fields"
            for c in corps["columns"]:
                assert c["id"] in self.t[table]["cols"], f"{table}.{c['id']} absente"
                if "visibleCol" in c["fields"]:
                    assert c["fields"]["visibleCol"], f"{table}.{c['id']} : colonne affichée introuvable"
                self.t[table]["cols"][c["id"]].update(c["fields"])
            return {}
        raise AssertionError(f"requête non prévue {methode} {chemin}")

    def _verif(self, table, fields):
        cols = self.t[table]["cols"]
        for k in fields:
            assert k in cols, f"{table}.{k} : colonne inconnue"
            assert not cols[k].get("isFormula"), f"{table}.{k} : écriture dans une formule"

    def lire(self, table, filtre=None, limite=0):
        rows = [{"id": i, **r} for i, r in self.t[table]["rows"].items()]
        if filtre:
            rows = [r for r in rows if all(r.get(k) in v for k, v in filtre.items())]
        return rows

    def ajouter(self, table, lignes, lot=500):
        ids = []
        for x in lignes:
            self._verif(table, x)
            i = max(self.t[table]["rows"], default=0) + 1
            self.t[table]["rows"][i] = dict(x)
            ids.append(i)
        return ids

    def modifier(self, table, lignes, lot=500):
        for x in lignes:
            self._verif(table, {k: v for k, v in x.items() if k != "id"})
            self.t[table]["rows"][x["id"]].update({k: v for k, v in x.items() if k != "id"})

    def fusionner(self, table, cle, lignes, lot=500):
        for x in lignes:
            self._verif(table, x)
            r = next((r for r in self.t[table]["rows"].values() if all(r.get(k) == x[k] for k in cle)), None)
            if r:
                r.update(x)
            else:
                self.ajouter(table, [x])

    def actions(self, acts):
        ret = []
        for a in acts:
            op, table = a[0], a[1]
            rows = self.t[table]["rows"]
            if op == "BulkRemoveRecord":
                for i in a[2]:
                    rows.pop(i)
                ret.append(None)
            elif op == "BulkAddRecord":
                n = len(a[2])
                ids = []
                for k in range(n):
                    i = max(rows, default=0) + 1
                    rows[i] = {c: v[k] for c, v in a[3].items()}
                    ids.append(i)
                ret.append(ids)
        return {"retValues": ret}
