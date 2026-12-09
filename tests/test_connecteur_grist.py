# -*- coding: utf-8 -*-
"""Phase 3 – connexion Grist ↔ TERRITEAU, sur un faux serveur Grist en mémoire (aucun accès réseau).

Tests du cahier des charges : 4 (préremplissage), 5 (modification avec historique), 9 (conflits), 10 (données
manquantes), plus l'identification, les droits (l'identifiant du PTGE dans l'URL n'autorise rien) et le parcours complet
dans l'application Flask (ouverture depuis la fiche, lecture seule, refus).
Lancer : python tests/test_connecteur_grist.py [dossier ptge]
"""
import os
import sys

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ICI, ".."))
sys.path.insert(0, ICI)
from faux_grist import FauxGrist  # noqa: E402
from referentiel_grist import connecteur as GC, construire  # noqa: E402

PTGE_DIR = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ICI, "..", "..", "ptge")
ok = 0


def verifie(cond, msg):
    global ok
    assert cond, msg
    ok += 1


g = FauxGrist()
construire.main(["--tout", "--recensement", PTGE_DIR], client=g)
# la colonne ajoutée par la phase 3 existe bien dans le schéma appliqué
verifie("Empreinte_code" in g.t["Utilisateurs"]["cols"], "colonne Empreinte_code créée")

# --- Identification ------------------------------------------------------------------------
CODE = "ABCD-EFGH-JKMN-PQRS"
ids = {r["Email"]: i for i, r in g.t["Utilisateurs"]["rows"].items()}
for em in ("animation.garonne@example.org", "lecteur.ddt@example.org", "bureau.etudes@example.org", "intrus@example.org"):
    g.modifier("Utilisateurs", [{"id": ids[em], "Empreinte_code": GC.empreinte(CODE)}])
verifie(CODE not in str(g.t["Utilisateurs"]["rows"]), "le code n'est jamais stocké en clair")
anim = GC.identifier(g, "Animation.Garonne@example.org ", CODE)
verifie(anim["Email"] == "animation.garonne@example.org", "identification (casse et espaces ignorés)")
for em, code in (("animation.garonne@example.org", "ABCD-EFGH-JKMN-PQRT"), ("intrus@example.org", CODE), ("inconnu@example.org", CODE)):
    try:
        GC.identifier(g, em, code)
        verifie(False, f"{em} aurait dû être refusé")
    except GC.Refus:
        ok += 1
verifie(len(GC.nouveau_code()) == 19, "format du code")

# --- Droits : l'identifiant dans l'URL n'est pas une autorisation -------------------------------
P = {r["Code"]: i for i, r in g.t["PTGE"]["rows"].items()}
lect = GC.utilisateur(g, "lecteur.ddt@example.org")
be = GC.utilisateur(g, "bureau.etudes@example.org")
verifie(GC.droits(g, anim, P["PTGE05009"]) == {"lire": True, "modifier": True, "valider": True, "admin": False}, "animateur")
verifie(not GC.droits(g, anim, P["PTGE05005"])["lire"], "animateur : pas un autre PTGE")
verifie(GC.droits(g, lect, P["PTGE05009"])["lire"] and not GC.droits(g, lect, P["PTGE05009"])["modifier"], "lecteur")
verifie(GC.droits(g, be, P["PTGE05005"])["modifier"] and GC.droits(g, be, P["PTGE06066"])["modifier"]
        and not GC.droits(g, be, P["PTGE05009"])["lire"], "bureau d'études sur deux PTGE seulement")
verifie(GC.droits(g, GC.utilisateur(g, "sgpe.test@example.org"), P["PTGE06066"])["admin"], "SGPE")
verifie(not GC.droits(g, GC.utilisateur(g, "intrus@example.org"), P["PTGE05009"])["lire"], "compte inactif")

# --- Test 4 : préremplissage de Garonne Amont ----------------------------------------------------
gar = P["PTGE05009"]
vp = next(i for i, r in g.t["Volumes"]["rows"].items() if r["PTGE"] == gar and r["Nature"] == "prélevable")
g.modifier("Volumes", [{"id": vp, "Volume_m3": 55_500_000, "Annee": 2024}])
t1 = next(i for i, r in g.t["Types_exploitation"]["rows"].items() if r["PTGE"] == gar and r["Code"] == "T1")
g.modifier("Types_exploitation", [{"id": t1, "Nombre_exploitations": 71}])
d = GC.preremplir(GC.charger(g, "PTGE05009"))
verifie(d["id"] == "garonne_amont" and not d["_grist"]["gabarit_fictif"], "jeu de données du PTGE")
verifie(d["territoire"]["volume_prelevable_actuel_mm3"] == 55.5, "volume prélevable lu dans Grist (m³ → Mm³)")
verifie(sum(t["nombre"] for t in d["types"] if t.get("parent", t["id"]) == "T1") == 71, "nombre d'exploitations lu dans Grist (réparti entre les sous-types de sol)")
verifie(len({t.get("parent", t["id"]) for t in d["types"]}) == 6 and len(d["scenarios"]) >= 4, "typologie (6 types, découpés par sol) et scénarios")
verifie(d["_grist"]["provenance"]["volume_prelevable"]["origine"] == "Grist", "provenance signalée")

# --- Test 10 : données manquantes (Adour amont, données fictives partielles) -----------------------
a = GC.preremplir(GC.charger(g, "PTGE05005"))
verifie(a["_grist"]["gabarit_fictif"] and a["id"] == "PTGE05005", "gabarit fictif, registre propre au PTGE")
verifie(a["territoire"]["nom"].startswith("Adour") and a["territoire"]["volume_prelevable_actuel_mm3"] == 30.0, "fiche et volume de Grist")
verifie(any("FICTIF" in m for m in a["_grist"]["manques"]), "références par défaut clairement signalées")

# --- Test 5 : modification avec historique -------------------------------------------------------
dr = GC.droits(g, anim, gar)
cle = "prix_energie_m3"
j0 = d["_grist"]["jetons"]["hyp:" + cle]
r1 = GC.ecrire_hypothese(g, gar, cle, 0.12, "locale", "Facture EDF 2025 de l'ASA", "Animation (test)", j0, dr)
verifie(r1["statut"] == "ok" and r1["statut_validation"] == "proposé", "nouvelle valeur locale « proposé »")
lignes = [r for r in g.t["Hypotheses"]["rows"].values() if r.get("PTGE") == gar and r.get("Cle") == cle]
jr = [r for r in g.t["Journal"]["rows"].values() if r.get("Identifiant_enregistrement") == cle]
verifie(jr and jr[-1]["Nouvelle_valeur"] == "0.12" and jr[-1]["Auteur"] == "Animation (test)" and jr[-1]["Source"], "journal : après, auteur, source")
avant = jr[-1]["Ancienne_valeur"]
r2 = GC.ecrire_hypothese(g, gar, cle, 0.13, "locale", "Facture 2025 corrigée", "Animation (test)", r1["jeton"], dr)
jr = [r for r in g.t["Journal"]["rows"].values() if r.get("Identifiant_enregistrement") == cle]
verifie(r2["statut"] == "ok" and jr[-1]["Ancienne_valeur"] == "0.12" and jr[-1]["Nouvelle_valeur"] == "0.13", "journal : avant/après")
# valeur validée : jamais modifiée, nouvelle version qui la remplace
rid = r2["id"]
g.modifier("Hypotheses", [{"id": rid, "Statut_validation": "validé"}])
jv = GC.jeton(g.t["Hypotheses"]["rows"][rid] | {"id": rid})
r3 = GC.ecrire_hypothese(g, gar, cle, 0.15, "locale", "Nouveau contrat 2026", "Animation (test)", jv, dr)
verifie(r3["statut"] == "ok" and r3["id"] != rid and r3["version"] == 2, "nouvelle version")
verifie(g.t["Hypotheses"]["rows"][rid]["Valeur_numerique"] == 0.13 and g.t["Hypotheses"]["rows"][rid]["Statut_validation"] == "validé",
        "la version validée est conservée intacte")
verifie(g.t["Hypotheses"]["rows"][r3["id"]]["Remplace"] == rid, "lien Remplace vers la version validée")
d2 = GC.preremplir(GC.charger(g, "PTGE05009"))
verifie(d2["_grist"]["valeurs"][cle]["valeur"] == 0.15 and d2["_grist"]["provenance"]["hyp:" + cle]["version"] == 2, "relecture : version en vigueur")

# --- Test 9 : conflits ---------------------------------------------------------------------------
jeton_commun = d2["_grist"]["jetons"]["hyp:" + cle]
ra = GC.ecrire_hypothese(g, gar, cle, 0.16, "locale", "A", "Utilisateur A", jeton_commun, dr)
rb = GC.ecrire_hypothese(g, gar, cle, 0.17, "locale", "B", "Utilisateur B", jeton_commun, dr)
verifie(ra["statut"] == "ok" and rb["statut"] == "conflit" and rb["actuelle"] == 0.16 and rb["auteur"] == "Utilisateur A", "conflit détecté")
verifie(g.t["Hypotheses"]["rows"][ra["id"]]["Valeur_numerique"] == 0.16, "aucune perte silencieuse : la valeur de A est conservée")
verifie(any(r.get("Statut") == "conflit" for r in g.t["Synchronisations"]["rows"].values()), "conflit tracé dans Synchronisations")
# deux créations simultanées d'une valeur qui n'existait pas
rc = GC.ecrire_levier(g, gar, "pilotage", "couts", "om_ha", 18, "locale", "Devis", "A", "absente", dr)
rd = GC.ecrire_levier(g, gar, "pilotage", "couts", "om_ha", 20, "locale", "Devis", "B", "absente", dr)
verifie(rc["statut"] == "ok" and rd["statut"] == "conflit", "conflit à la création")

# --- Référentiel de coûts de l'irrigation (v3) dans Grist, avec ses sources, relu par le moteur ------
from moteur import financier as FI  # noqa: E402
ri = list(g.t["Referentiel_irrigation"]["rows"].values())
src = {i: r["Code_source"] for i, r in g.t["Sources"]["rows"].items()}
verifie(len(ri) > 150 and all(r.get("Source") and src[r["Source"]] == r["Code_source"] for r in ri if r.get("Code_source")),
        "référentiel v3 versé, chaque valeur reliée à sa source")
verifie(any(src[r["Source"]] == "CDAF_2025" for r in ri if r.get("Source")), "références bibliographiques présentes (CDAF 2025…)")
i_red = next(i for i, r in g.t["Referentiel_irrigation"]["rows"].items() if r["Code"] == "redevance.cat2_superficielle")
g.modifier("Referentiel_irrigation", [{"id": i_red, "Valeur": 2.5}])
GC.preremplir(GC.charger(g, "PTGE05009"))
verifie(abs(FI.couts_eau_type({"acces": "individuel", "source_eau": "Pompage sur cours d'eau", "zre": True}, 0.07)["redevance_m3"] - 0.025) < 1e-9,
        "une valeur modifiée dans Grist est utilisée par le moteur")
g.modifier("Referentiel_irrigation", [{"id": i_red, "Valeur": 2.08}])
GC.preremplir(GC.charger(g, "PTGE05009"))

# --- Scénario créé en Animation, enregistré dans Grist, relu, résultats associés -----------------
sc = {"id": "S9", "nom": "Sobriété et stockage modéré", "description": "Construit en atelier", "origine": "agora", "statut": "propose",
      "nature": "intermediaire", "parent": "S1", "leviers": {"pilotage": {"adoption": 0.5, "aide": 0.4, "deploiement": 5},
                                                             "retenue": {"volume_mm3": 1.5, "aide": 0.7, "tarif_m3": 0.1}}}
rs = GC.ecrire_scenario(g, gar, sc, "Animation (test)", dr)
ligne = g.t["Scenarios"]["rows"][rs["id"]]
verifie(rs["statut"] == "ok" and ligne["Origine"] == "séance AGORA" and ligne["Statut_validation"] == "proposé", "scénario écrit, statut proposé")
verifie(sum(1 for r in g.t["Scenario_leviers"]["rows"].values() if r["Scenario"] == rs["id"]) == 2, "deux leviers écrits")
sc["leviers"].pop("retenue")
GC.ecrire_scenario(g, gar, sc, "Animation (test)", dr)
verifie(sum(1 for r in g.t["Scenario_leviers"]["rows"].values() if r["Scenario"] == rs["id"]) == 1, "leviers remplacés, pas ajoutés")
d3 = GC.preremplir(GC.charger(g, "PTGE05009"))
s9 = next((s for s in d3["scenarios"] if s["id"] == "S9"), None)
verifie(s9 and s9["nom"] == sc["nom"] and list(s9["leviers"]) == ["pilotage"], "scénario relu depuis Grist à l'ouverture")
rr = GC.ecrire_resultats(g, gar, "S9", [("van_collectivite", -3.2, "M€", "bassin"), ("inconnu", 1, "", "")], "2050", "A", dr)
rr2 = GC.ecrire_resultats(g, gar, "S9", [("van_collectivite", -3.0, "M€", "bassin")], "2050", "A", dr)
res9 = [r for r in g.t["Resultats"]["rows"].values() if r["Scenario"] == rs["id"]]
verifie(rr["n"] == 1 and rr["ignores"] == ["inconnu"] and len(res9) == 1 and res9[0]["Valeur"] == -3.0, "résultats écrits puis remplacés")
for interdit in ({"id": "S0", "leviers": {}}, {"id": "S4", "origine": "programme", "leviers": {}}):
    try:
        GC.ecrire_scenario(g, gar, interdit, "A", dr)
        verifie(False, "référence ou programme écrits")
    except GC.Refus:
        ok += 1
g.modifier("Scenarios", [{"id": rs["id"], "Statut_validation": "validé"}])
try:
    GC.ecrire_scenario(g, gar, sc, "A", dr)
    verifie(False, "scénario validé modifié")
except GC.Refus:
    ok += 1
g.modifier("Scenarios", [{"id": rs["id"], "Statut_validation": "proposé"}])

# --- Droits d'écriture appliqués par le connecteur ----------------------------------------------
for qui, ptge in ((lect, gar), (anim, P["PTGE05005"])):
    try:
        GC.ecrire_hypothese(g, ptge, cle, 1, "locale", "x", "x", None, GC.droits(g, qui, ptge))
        verifie(False, "écriture sans droit")
    except GC.Refus:
        ok += 1

# --- Parcours dans l'application -----------------------------------------------------------------
os.environ.update({"GRIST_API_KEY": "test", "GRIST_REF_DOC_ID": "test"})
os.environ.pop("GRIST_DOC_ID", None)            # registre en fichier local pour le test
os.environ.pop("MOT_DE_PASSE", None)
import tempfile  # noqa: E402
import app as A  # noqa: E402
A.E.DOSSIER = tempfile.mkdtemp(prefix="territeau_test_")   # ne jamais toucher aux registres réels du poste
A.referentiel_grist = lambda: g
A.app.config["TESTING"] = True
c = A.app.test_client()
rep = c.get("/ptge/PTGE05009")
verifie(rep.status_code == 302 and "/identification" in rep.headers["Location"], "identification exigée")
rep = c.post("/identification", data={"email": "animation.garonne@example.org", "code": "MAUV-AISC-ODEX-XXXX", "suite": "/ptge/PTGE05009"})
verifie(rep.status_code == 200 and "incorrect" in rep.get_data(as_text=True), "mauvais code refusé")
rep = c.post("/identification", data={"email": "animation.garonne@example.org", "code": CODE, "suite": "/ptge/PTGE05009"})
verifie(rep.status_code == 302 and rep.headers["Location"].endswith("/ptge/PTGE05009"), "identifié")
rep = c.get("/ptge/PTGE05009")
verifie(rep.status_code == 302, "PTGE ouvert")
page = c.get("/analyse/guide/2").get_data(as_text=True)   # l'ancienne page Hypothèses redirige ici (08/12/2026)
verifie("PTGE05009" in page and "Grist (valeur locale)" in page and "Garonne" in page, "page préremplie et provenance affichée")
jet = A._GRIST_PTGE["PTGE05009"]["_grist"]["jetons"]["hyp:redevance_m3"]
rep = c.post("/analyse/hypotheses", data={"cle": "redevance_m3", "valeur": "0,021", "statut": "locale", "source": "Agence de l'eau 2026", "jeton": jet})
verifie(rep.status_code == 302 and "Enregistr" in rep.headers["Location"], "enregistrement depuis l'application")
verifie(any(r.get("Cle") == "redevance_m3" and r.get("Valeur_numerique") == 0.021 and r.get("PTGE") == gar
            for r in g.t["Hypotheses"]["rows"].values()), "valeur écrite dans Grist")
rep = c.post("/analyse/hypotheses", data={"cle": "redevance_m3", "valeur": "0,03", "statut": "locale", "source": "x", "jeton": jet})
verifie("onflit" in rep.headers["Location"], "seconde saisie sur une page périmée : conflit signalé")
verifie(c.get("/ptge/PTGE05005").status_code == 403, "PTGE non rattaché : refus")
c2 = A.app.test_client()
c2.post("/identification", data={"email": "lecteur.ddt@example.org", "code": CODE, "suite": "/"})
c2.get("/ptge/PTGE05009")
verifie(c2.get("/analyse/guide/2").status_code == 200, "lecteur : consultation")
verifie(c2.post("/analyse/hypotheses", data={"cle": "redevance_m3", "valeur": "1", "jeton": "x"}).status_code == 403, "lecteur : écriture refusée")
c3 = A.app.test_client()
verifie(c3.post("/identification", data={"email": "intrus@example.org", "code": CODE}).status_code == 200, "compte inactif refusé")
verifie(c3.get("/ptge/PTGE05009").status_code == 302, "sans identification, pas d'ouverture")
c4 = A.app.test_client()
c4.post("/identification", data={"email": "bureau.etudes@example.org", "code": CODE, "suite": "/"})
verifie(c4.get("/ptge/PTGE05005").status_code == 302, "bureau d'études : ouvre Adour amont")
page = c4.get("/analyse/donnees").get_data(as_text=True)
verifie("fictif" in page and "manquantes" in page, "données manquantes signalées à l'écran")
verifie(c4.get("/").status_code == 200 and c4.get("/analyse/leviers").status_code == 200, "le moteur calcule avec le gabarit")
verifie(c.get("/ptge/inconnu00").status_code == 404, "code inconnu")
print(f"{ok} contrôles de connexion Grist ↔ TERRITEAU réussis")
