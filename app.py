# -*- coding: utf-8 -*-
"""
TERRITEAU – prototype d'outil d'aide à la décision pour les PTGE
======================================================================
AG-EAU-RA (concertation) est le point d'entrée de l'animateur ; ANALYSE (analyse) est l'espace des
bureaux d'études et des experts. Les deux espaces utilisent le même moteur (moteur/), les mêmes
données et les mêmes hypothèses.

Lancement :  python app.py   puis   http://127.0.0.1:5050
Démonstration : territoire et données fictifs (donnees/territoire_demo.json).
"""
from __future__ import annotations

import csv
import hmac
import io
import json
import os

from flask import Flask, abort, jsonify, redirect, render_template, request, send_file, session, url_for

from moteur import etat as E, export_excel, financier, scenario as S, service, textes
from moteur.amc import CRITERES

ICI = os.path.dirname(os.path.abspath(__file__))
app = Flask(__name__)
app.jinja_env.add_extension("jinja2.ext.loopcontrols")
app.secret_key = os.environ.get("SECRET_KEY") or os.urandom(32)
DATA = S.charger_donnees()

# Accès en écriture : si MOT_DE_PASSE est défini (déploiement), toute modification du registre exige une connexion ;
# la consultation et les recalculs sans enregistrement restent libres.
MOT_DE_PASSE = os.environ.get("MOT_DE_PASSE", "")
LECTURE_LIBRE = {"api_variante", "connexion", "static"}


def connecte() -> bool:
    return not MOT_DE_PASSE or session.get("connecte") is True


@app.before_request
def proteger_ecriture():
    if request.method == "POST" and request.endpoint not in LECTURE_LIBRE and not connecte():
        if request.path.startswith("/api/"):
            return jsonify({"erreur": "connexion requise"}), 401
        return redirect(url_for("connexion", suite=request.referrer or url_for("accueil")))


@app.route("/connexion", methods=["GET", "POST"])
def connexion():
    suite = request.values.get("suite") or url_for("accueil")
    if not suite.startswith("/") or suite.startswith("//"):
        suite = url_for("accueil")
    erreur = ""
    if request.method == "POST":
        if MOT_DE_PASSE and hmac.compare_digest(request.form.get("mot_de_passe", ""), MOT_DE_PASSE):
            session["connecte"] = True
            return redirect(suite)
        erreur = "Mot de passe incorrect."
    return render_template("connexion.html", page="", espace="", suite=suite, erreur_connexion=erreur)


@app.route("/deconnexion")
def deconnexion():
    session.pop("connecte", None)
    return redirect(url_for("accueil"))

COULEURS = {"S0": "#666666", "S1": "#000091", "S2": "#18753C", "S3": "#C3992A", "VAR": "#CE614A"}
PALETTE = ["#000091", "#18753C", "#C3992A", "#CE614A", "#6A6AF4", "#009081", "#A558A0", "#7F7F7F"]


def etat():
    return E.charger(DATA)


def couleur(sid, i=0):
    return COULEURS.get(sid, PALETTE[i % len(PALETTE)])


# ---------------------------------------------------------------------------------------------
# Filtres d'affichage
# ---------------------------------------------------------------------------------------------
def nombre(v, dec=0, signe=False):
    if v is None:
        return "–"
    try:
        s = f"{v:+,.{dec}f}" if signe else f"{v:,.{dec}f}"
    except (TypeError, ValueError):
        return str(v)
    return s.replace(",", " ").replace(".", ",").replace("-", "−")


app.jinja_env.filters["n"] = nombre
app.jinja_env.filters["mill"] = lambda v, d=2, s=False: nombre(None if v is None else v / 1e6, d, s)
app.jinja_env.filters["pct"] = lambda v, d=0, s=False: (nombre(v * 100, d, s) + " %") if v is not None else "–"
app.jinja_env.filters["fleche"] = lambda v: "" if v is None or abs(v) < 1e-9 else ("▲ " if v > 0 else "▼ ")
app.jinja_env.filters["tojs"] = lambda v: json.dumps(v, ensure_ascii=False)


@app.context_processor
def contexte_global():
    e = etat()
    return {"TERRITOIRE": DATA["territoire"], "TERRITOIRE_ID": DATA.get("id", "demo"), "PROTEGE": bool(MOT_DE_PASSE),
            "CONNECTE": connecte(), "STATUTS": textes.STATUTS, "CONFIANCE": textes.CONFIANCE,
            "ETATS_HYP": textes.ETATS_HYPOTHESE, "EXPL": textes.EXPLICATIONS, "NIVEAU": e.get("niveau", "standard"),
            "couleur": couleur, "ANNEES": service.ANNEES}


def graphique(type_, labels, datasets, horizontal=False, empile=False, titre_y="", legende=True, ratio=2.2, extra=None):
    """Configuration Chart.js sérialisée (lue par static/js/app.js)."""
    cfg = {"type": type_, "data": {"labels": labels, "datasets": datasets},
           "options": {"responsive": True, "maintainAspectRatio": True, "aspectRatio": ratio,
                       "indexAxis": "y" if horizontal else "x",
                       "plugins": {"legend": {"display": legende, "position": "bottom"}},
                       "scales": {} if type_ in ("pie", "doughnut", "radar") else {
                           "x": {"stacked": empile, "grid": {"display": not horizontal}},
                           "y": {"stacked": empile, "title": {"display": bool(titre_y), "text": titre_y}}}}}
    if extra:
        cfg["options"].update(extra)
    return json.dumps(cfg, ensure_ascii=False)


def etape_demarche(e):
    """Où en est la démarche : ce qui est validé, à discuter, disponible, à faire."""
    reg = e["hypotheses_registre"]
    valides = [k for k, v in reg.items() if v["etat"] == "validee"]
    a_discuter = [k for k, v in reg.items() if v["etat"] in ("a_examiner", "contestee")]
    enjeux_val = [x for x in e["enjeux"] if x["statut"] == "valide"]
    enjeux_deb = [x for x in e["enjeux"] if x["statut"] != "valide"]
    ref_validee = next((s for s in e["scenarios"] if s["id"] == "S0"), {}).get("statut") == "valide"
    return {"valides": valides, "a_discuter": a_discuter, "enjeux_val": enjeux_val, "enjeux_deb": enjeux_deb,
            "ref_validee": ref_validee, "controverses": [c for c in e["contestations"] if c["statut"] == "ouverte"],
            "engagements": [p for p in e["propositions"] if p["statut"] == "engagement"],
            "propositions": [p for p in e["propositions"] if p["statut"] == "proposition"]}


def libelle_hyp(cle):
    h = next((x for x in DATA["hypotheses"] if x["cle"] == cle), None)
    return h["libelle"] if h else cle


app.jinja_env.globals["libelle_hyp"] = libelle_hyp


# =============================================================================================
# AG-EAU-RA
# =============================================================================================
@app.route("/")
def accueil():
    e = etat()
    calc = service.calculer(DATA, e)
    act, ref = calc["actuel"]["esp"], calc["res"]["S0"]["esp"]
    kpi = [
        {"libelle": "Volume prélevé par l'agriculture", "actuel": act["preleve_agri"] / 1e6, "ref": ref["preleve_agri"] / 1e6, "unite": "Mm³/an", "expl": "preleve"},
        {"libelle": "Valeur ajoutée agriculture + filières", "actuel": (act["va"] + act["va_filieres"]) / 1e6, "ref": (ref["va"] + ref["va_filieres"]) / 1e6, "unite": "M€/an", "expl": "va"},
        {"libelle": "Emplois agricoles et des filières", "actuel": act["emplois_agri"] + act["emplois_filieres"], "ref": ref["emplois_agri"] + ref["emplois_filieres"], "unite": "emplois", "expl": "va_filieres"},
        {"libelle": "Exploitations sous le seuil de revenu", "actuel": act["nb_sous_seuil"], "ref": ref["nb_sous_seuil"], "unite": "en moyenne", "expl": "sous_seuil"},
    ]
    cartes = service.cartes(calc, e)
    return render_template("agora_accueil.html", page="accueil", espace="agora", kpi=kpi, demarche=etape_demarche(e),
                           e=e, cartes=cartes, etapes=textes.ETAPES_PTGE, ateliers=textes.ATELIERS)


@app.route("/ageaura/preparer")
def preparer():
    e = etat()
    choix = request.args.get("type")
    atelier = next((a for a in textes.ATELIERS if a["id"] == choix), None)
    return render_template("agora_preparer.html", page="preparer", espace="agora", ateliers=textes.ATELIERS, atelier=atelier,
                           e=e, demarche=etape_demarche(e))


@app.post("/ageaura/seance")
def creer_seance():
    e = etat()
    a = next((x for x in textes.ATELIERS if x["id"] == request.form.get("type")), textes.ATELIERS[2])
    sid = E.prochain_id(e["seances"])
    scen = request.form.getlist("scenarios") or a["scenarios"] or ["S0"]
    e["seances"].append({"id": sid, "type": a["id"], "titre": request.form.get("titre") or a["titre"],
                         "date": request.form.get("date") or E.maintenant()[:10], "scenarios": scen, "notes": "",
                         "statut": "en_cours", "compte_rendu_valide": False})
    E.enregistrer(e, f"Séance {sid} créée ({a['titre']})")
    return redirect(url_for("seance", sid=sid, onglet=a["ecran"] if a["ecran"] in ("comparer", "comprendre", "sujets") else "comparer"))


@app.route("/ageaura/seance")
@app.route("/ageaura/seance/<int:sid>")
def seance(sid=None):
    e = etat()
    if sid is None:
        en_cours = [s for s in e["seances"] if s["statut"] == "en_cours"]
        if not (en_cours or e["seances"]):
            return redirect(url_for("preparer"))
        sid = (en_cours or e["seances"])[-1]["id"]
        return redirect(url_for("seance", sid=sid, **request.args.to_dict()))
    se = next((s for s in e["seances"] if s["id"] == sid), None)
    if not se:
        abort(404)
    calc = service.calculer(DATA, e)
    onglet = request.args.get("onglet", "comparer")
    annee = request.args.get("annee", "esp")
    ids = [x for x in se["scenarios"] if x in calc["res"]] or list(calc["res"])
    variantes = [s["id"] for s in e["scenarios"] if s.get("origine") == "agora" and s.get("seance") == sid]
    ids_aff = ids + [v for v in variantes if v not in ids]
    cartes = service.cartes(calc, e, annee, ids_aff)
    ctx = {"page": "seance", "espace": "agora", "e": e, "se": se, "onglet": onglet, "annee": annee, "cartes": cartes,
           "calc": calc, "ids": ids_aff}
    if onglet == "comparer":
        lab = [c["nom"] for c in cartes]
        g = []
        for cle, titre in (("va_tot", "Valeur ajoutée (écart à la référence, M€/an)"), ("prelev", "Prélèvements à l'étiage (écart, Mm³)"),
                           ("sous_seuil", "Exploitations sous le seuil (écart)")):
            vals = [next(l["delta"] for l in c["lignes"] if l["cle"] == cle) for c in cartes]
            g.append({"titre": titre, "cfg": graphique("bar", lab, [{"label": titre, "data": [round(v, 2) for v in vals],
                                                                     "backgroundColor": [couleur(c["id"], i) for i, c in enumerate(cartes)]}],
                                                       legende=False, ratio=1.6)})
        ctx["graphes"] = g
    elif onglet == "comprendre":
        sc = request.args.get("scenario") or next((i for i in ids_aff if i != "S0"), "S0")
        niveau = request.args.get("niveau", "bassin")
        an = annee if annee != "esp" else "mediane"
        ctx.update({"sc": sc, "niveau": niveau, "an": an, "sb": request.args.get("sb"), "tid": request.args.get("type")})
        if niveau == "bassin":
            etapes = service.decomposition_va(calc, sc, an) if sc != "S0" else []
            ctx["decomp"] = etapes
            if etapes:
                cumul, barres, col = 0.0, [], []
                for x in etapes:  # barres flottantes [début, fin] : cascade exacte, positifs et négatifs
                    barres.append([round(cumul, 3), round(cumul + x["valeur"], 3)])
                    col.append("#18753C" if x["valeur"] >= 0 else "#CE0500")
                    cumul += x["valeur"]
                labels = [x["libelle"] for x in etapes] + ["Écart total de VA agricole"]
                barres.append([0, round(cumul, 3)]); col.append("#000091")
                ctx["g_cascade"] = graphique("bar", labels, [{"label": "M€/an", "data": barres, "backgroundColor": col}],
                                             horizontal=True, legende=False, ratio=1.3)
                ctx["ecart_total"] = cumul
            ctx["acteurs"] = service.acteurs(calc, sc) if sc != "S0" else []
        elif niveau == "sous_bassin":
            ctx["sbs"] = service.zoom_sous_bassins(calc, sc, an)
            ctx["types"] = service.zoom_types(calc, sc, an, ctx["sb"]) if ctx["sb"] else None
        elif niveau == "filiere":
            a, b = calc["res"][sc]["annees"][an]["filieres"], calc["res"]["S0"]["annees"][an]["filieres"]
            ctx["filieres"] = [dict(a[k], id=k, d_va=a[k]["va"] - b[k]["va"], d_volume=a[k]["volume"] - b[k]["volume"]) for k in a]
        elif niveau == "type":
            types = service.zoom_types(calc, sc, an)
            ctx["types"] = types
            ctx["g_types"] = graphique("bar", [t["court"] for t in types],
                                       [{"label": "Écart de revenu par exploitation (€)", "data": [round(t["d_revenu"]) for t in types],
                                         "backgroundColor": ["#18753C" if t["d_revenu"] >= 0 else "#CE0500" for t in types]}],
                                       horizontal=True, legende=False, ratio=1.8)
            if ctx["tid"]:
                ctx["detail"] = service.detail_type(calc, sc, ctx["tid"], an)
                fiche = next((t for t in DATA["types"] if t["id"] == ctx["tid"]), {})
                ctx["detail"]["recit"] = fiche.get("recit", "")
                ctx["detail"]["compte"] = financier.compte_type(ctx["detail"]["a"], fiche)
    elif onglet == "sujets":
        ctx["demarche"] = etape_demarche(e)
        ctx["hyps"] = {h["cle"]: h for h in DATA["hypotheses"]}
    return render_template("agora_seance.html", **ctx)


@app.post("/api/variante")
def api_variante():
    e = etat()
    corps = request.get_json(force=True)
    sc = service.variante(DATA, e, corps.get("base", "S1"), corps.get("reglages", {}))
    return jsonify(service.evaluer_variante(DATA, e, sc))


@app.post("/ageaura/variante")
def enregistrer_variante():
    e = etat()
    reglages = json.loads(request.form.get("reglages") or "{}")
    base = request.form.get("base", "S1")
    sc = service.variante(DATA, e, base, reglages)
    n = sum(1 for s in e["scenarios"] if s.get("origine") == "agora") + 1
    sc["id"] = f"V{n}"
    sc["nom"] = request.form.get("nom") or f"Variante {n} (de {base})"
    sc["description"] = request.form.get("description") or "Variante construite en séance, exploratoire tant que le bureau d'études ne l'a pas vérifiée."
    sc["origine"], sc["statut"], sc["parent"] = "agora", "exploratoire", base
    sc["seance"] = int(request.form.get("seance") or 0)
    e["scenarios"].append(sc)
    E.enregistrer(e, f"Variante {sc['id']} enregistrée en séance")
    return redirect(url_for("seance", sid=sc["seance"], onglet="comparer") if sc["seance"] else url_for("scenarios"))


@app.post("/ageaura/contester")
def contester():
    e = etat()
    cle = request.form["cle"]
    e["contestations"].append({"id": E.prochain_id(e["contestations"]), "cle": cle, "auteur": request.form.get("auteur", ""),
                               "college": request.form.get("college", ""), "argument": request.form.get("argument", ""),
                               "valeur_proposee": request.form.get("valeur") or None, "source": request.form.get("source", ""),
                               "date": E.maintenant()[:10], "statut": "ouverte", "resolution": ""})
    e["hypotheses_registre"].setdefault(cle, {"etat": "contestee", "instance": "", "date": ""})["etat"] = "contestee"
    E.enregistrer(e, f"Hypothèse contestée : {cle}")
    return redirect(request.form.get("retour") or url_for("accueil"))


@app.post("/ageaura/hypothese")
def statut_hypothese():
    e = etat()
    cle, etat_ = request.form["cle"], request.form["etat"]
    e["hypotheses_registre"][cle] = {"etat": etat_, "instance": request.form.get("instance", ""), "date": E.maintenant()[:10]}
    if etat_ == "validee":
        for c in e["contestations"]:
            if c["cle"] == cle and c["statut"] == "ouverte":
                c["statut"], c["resolution"] = "close", request.form.get("resolution") or "Hypothèse validée par l'instance"
    E.enregistrer(e, f"Hypothèse {cle} : {etat_}")
    return redirect(request.form.get("retour") or url_for("accueil"))


@app.route("/api/controverse/<int:cid>")
def effet_controverse(cid):
    """Effet de la valeur contestée sur les résultats : les conclusions changent-elles ?"""
    e = etat()
    c = next((x for x in e["contestations"] if x["id"] == cid), None)
    if not c or c.get("valeur_proposee") in (None, ""):
        return jsonify({"disponible": False})
    calc = service.calculer(DATA, e)
    e2 = json.loads(json.dumps(e))
    e2["valeurs"][c["cle"]] = float(c["valeur_proposee"])
    calc2 = service.calculer(DATA, e2)
    lignes = []
    for sid in calc["res"]:
        if sid == "S0":
            continue
        a, b = calc["ev"][sid], calc2["ev"][sid]
        lignes.append({"id": sid, "van": a["van_eco"] / 1e6, "van_alt": b["van_eco"] / 1e6,
                       "prelev": calc["amc"]["valeurs"][sid]["prelevements"], "prelev_alt": calc2["amc"]["valeurs"][sid]["prelevements"]})
    ordre = sorted(lignes, key=lambda x: -x["van"])
    ordre2 = sorted(lignes, key=lambda x: -x["van_alt"])
    return jsonify({"disponible": True, "lignes": lignes, "classement_change": [x["id"] for x in ordre] != [x["id"] for x in ordre2]})


@app.route("/ageaura/repartition")
def repartition():
    e = etat()
    sid = request.args.get("scenario", "S0")
    annee = request.args.get("annee", "seche5")
    vol = request.args.get("volume", type=float)
    choix = request.args.getlist("regle") or ["historique", "besoins", "uniforme", "valeur"]
    plancher = request.args.get("plancher", type=float)
    realloc = request.args.get("reallocation") == "1"
    base_comb = request.args.get("base_comb", "uniforme")
    regles = [{"base": b} for b in choix]
    if plancher:
        regles.append({"base": base_comb, "plancher": plancher / 100.0})
    if realloc:
        regles.append({"base": base_comb, "reallocation": True})
    rep = service.comparer_regles(DATA, e, sid, annee, vol, regles)
    pts = [{"label": r["nom"], "data": [{"x": round(r["perte_totale"] / 1e6, 3), "y": round(r["equite"]["perte_max_pct"], 2)}],
            "backgroundColor": PALETTE[i % len(PALETTE)], "pointRadius": 9} for i, r in enumerate(rep["regles"])]
    g_arb = graphique("scatter", [], pts, ratio=1.15, extra={"scales": {
        "x": {"title": {"display": True, "text": "Perte totale de revenu (M€) – efficacité : plus c'est à gauche, mieux c'est"}},
        "y": {"title": {"display": True, "text": "Perte du type le plus touché (% du produit)"}}}})
    types = [t["court"] for t in rep["regles"][0]["types"]] if rep["regles"] else []
    g_types = graphique("bar", types, [{"label": r["nom"], "data": [round(t["perte_pct"], 1) for t in r["types"]],
                                        "backgroundColor": PALETTE[i % len(PALETTE)]} for i, r in enumerate(rep["regles"])],
                        titre_y="Perte de revenu (% du produit brut)", ratio=2.4)
    return render_template("agora_repartition.html", page="repartition", espace="agora", e=e, rep=rep, regles_def=DATA["regles_repartition"],
                           choix=choix, plancher=plancher, realloc=realloc, base_comb=base_comb, sid=sid, annee=annee,
                           g_arb=g_arb, g_types=g_types, scenarios=service.scenarios_ordonnes(e))


@app.route("/ageaura/registre")
def registre():
    e = etat()
    return render_template("agora_registre.html", page="registre", espace="agora", e=e, demarche=etape_demarche(e),
                           scenarios=service.scenarios_ordonnes(e))


@app.post("/ageaura/proposition")
def proposition():
    e = etat()
    e["propositions"].append({"id": E.prochain_id(e["propositions"]), "titre": request.form["titre"],
                              "porteur": request.form.get("porteur", ""), "echeance": request.form.get("echeance", ""),
                              "conditions": request.form.get("conditions", ""), "statut": request.form.get("statut", "proposition"),
                              "scenario": request.form.get("scenario", ""), "seance": int(request.form.get("seance") or 0),
                              "date": E.maintenant()[:10]})
    E.enregistrer(e, f"Proposition ajoutée : {request.form['titre']}")
    return redirect(request.form.get("retour") or url_for("registre"))


@app.post("/ageaura/proposition/<int:pid>")
def maj_proposition(pid):
    e = etat()
    p = next((x for x in e["propositions"] if x["id"] == pid), None)
    if p:
        p["statut"] = request.form.get("statut", p["statut"])
        E.enregistrer(e, f"Proposition {pid} : {p['statut']}")
    return redirect(url_for("registre"))


@app.post("/ageaura/enjeu")
def enjeu():
    e = etat()
    if request.form.get("id"):
        x = next((x for x in e["enjeux"] if x["id"] == request.form["id"]), None)
        if x:
            x["statut"] = request.form.get("statut", x["statut"])
            x["instance"] = request.form.get("instance", x.get("instance", ""))
    else:
        e["enjeux"].append({"id": f"E{len(e['enjeux']) + 1}", "libelle": request.form["libelle"], "statut": "propose", "instance": ""})
    E.enregistrer(e, "Registre des enjeux mis à jour")
    return redirect(request.form.get("retour") or url_for("registre"))


@app.route("/ageaura/seance/<int:sid>/synthese", methods=["GET", "POST"])
def synthese(sid):
    e = etat()
    se = next((s for s in e["seances"] if s["id"] == sid), None)
    if not se:
        abort(404)
    if request.method == "POST":
        se["notes"] = request.form.get("notes", "")
        if request.form.get("valider"):
            se["compte_rendu_valide"], se["statut"] = True, "terminee"
        E.enregistrer(e, f"Compte rendu de la séance {sid} {'validé' if se['compte_rendu_valide'] else 'modifié'}")
        return redirect(url_for("synthese", sid=sid))
    calc = service.calculer(DATA, e)
    atelier = next((a for a in textes.ATELIERS if a["id"] == se["type"]), None)
    cartes = service.cartes(calc, e, "esp", se["scenarios"] + [s["id"] for s in e["scenarios"] if s.get("seance") == sid])
    return render_template("agora_synthese.html", page="seance", espace="agora", e=e, se=se, atelier=atelier, cartes=cartes,
                           demarche=etape_demarche(e), variantes=[s for s in e["scenarios"] if s.get("seance") == sid],
                           props=[p for p in e["propositions"] if p.get("seance") == sid],
                           contest=[c for c in e["contestations"] if c["date"] >= se["date"]])


# =============================================================================================
# ANALYSE
# =============================================================================================
@app.route("/analyse")
def projet():
    e = etat()
    hyp = DATA["hypotheses"]
    stats = {}
    for h in hyp:
        st = e.get("statuts_valeurs", {}).get(h["cle"], h["statut"])
        stats[st] = stats.get(st, 0) + 1
    return render_template("boussole_projet.html", page="projet", espace="boussole", e=e, stats=stats, n_hyp=len(hyp))


@app.post("/analyse/niveau")
def niveau():
    e = etat()
    e["niveau"] = request.form.get("niveau", "standard")
    E.enregistrer(e, f"Niveau d'analyse : {e['niveau']}")
    return redirect(url_for("projet"))


@app.route("/analyse/diagnostic")
def diagnostic():
    e = etat()
    calc = service.calculer(DATA, e)
    act = calc["actuel"]["annees"]["mediane"]
    types = list(act["types"].values())
    tot_va = sum(t["va"] * t["n"] for t in types) or 1
    dep = []
    for t in types:
        irr = sum(l["produit"] for l in t["lignes"] if l["irrigue"])
        dep.append({"court": t["court"], "nom": t["nom"], "n": t["n"], "part_va": t["va"] * t["n"] / tot_va * 100,
                    "part_irrigue": irr / t["produit"] * 100 if t["produit"] else 0, "revenu": t["revenu"],
                    "seuil": t["seuil_revenu"], "vm": t["valeur_marginale"],
                    "revenu_sec10": calc["actuel"]["annees"]["seche10"]["types"][[k for k, v in act["types"].items() if v is t][0]]["revenu"]})
    critiques = []
    for k, t in act["types"].items():
        s10 = calc["actuel"]["annees"]["seche10"]["types"][k]
        ref = calc["res"]["S0"]["annees"]["mediane"]["types"][k]
        motifs = []
        irr = sum(l["produit"] for l in t["lignes"] if l["irrigue"])
        if t["produit"] and irr / t["produit"] > 0.5:
            motifs.append("plus de la moitié du produit vient des cultures irriguées")
        if s10["sous_seuil"]:
            motifs.append("sous le seuil de revenu une année sèche sur dix")
        if ref["sous_seuil"] and not t["sous_seuil"]:
            motifs.append("passe sous le seuil dans la référence sans PTGE")
        if t["valeur_marginale"] > 0.2:
            motifs.append(f"forte valeur du m³ ({t['valeur_marginale']:.2f} €/m³)")
        if (DATA["types"][int(k[1:]) - 1]["annuites"] / max(t["ebe"], 1)) > 0.45:
            motifs.append("capacité financière limitée (annuités > 45 % de l'EBE)")
        if motifs:
            critiques.append({"court": t["court"], "n": t["n"], "motifs": motifs})
    g_dep = graphique("bar", [d["court"] for d in dep], [
        {"label": "Part du produit issue de l'irrigation (%)", "data": [round(d["part_irrigue"], 1) for d in dep], "backgroundColor": "#000091"},
        {"label": "Part de la VA agricole du territoire (%)", "data": [round(d["part_va"], 1) for d in dep], "backgroundColor": "#C3992A"}], ratio=2.4)
    fil = calc["actuel"]["annees"]["mediane"]["filieres"]
    h = calc["actuel"]["annees"]["mediane"]["hydro"]
    return render_template("boussole_diagnostic.html", page="diagnostic", espace="boussole", e=e, dep=dep, critiques=critiques,
                           g_dep=g_dep, fil=fil, h=h, calc=calc, sbs=service.zoom_sous_bassins(calc, "S0", "mediane"),
                           act_sbs=calc["actuel"]["annees"]["mediane"]["sous_bassins"])


PERIMETRES = os.path.join(ICI, "donnees", "perimetres")
RPG = os.path.join(ICI, "donnees", "rpg")
RA2020 = os.path.join(ICI, "donnees", "ra2020")
CROPWAT = os.path.join(ICI, "donnees", "cropwat")


def perimetre_conf(ident="garonne_amont"):
    with open(os.path.join(PERIMETRES, ident + ".json"), encoding="utf-8") as f:
        return json.load(f)


@app.route("/analyse/carte")
def carte():
    """Carte du territoire : périmètre réel du PTGE (Sandre), sous-bassins et communes.
    Indicateurs par commune : RPG, irrigation (RA 2020), besoins en eau (CropWat) ; BNPE et résultats de scénarios à venir."""
    conf = perimetre_conf()
    with open(os.path.join(PERIMETRES, conf["id"] + ".geojson"), encoding="utf-8") as f:
        geo = json.load(f)
    sbs = [x["properties"] for x in geo["features"] if x["properties"]["nature"] == "sous_bassin"]
    per = {x["properties"]["code"]: x["properties"] for x in geo["features"] if x["properties"]["nature"] == "perimetre"}
    with open(os.path.join(PERIMETRES, conf["id"] + "_communes.csv"), encoding="utf-8") as f:
        com = list(csv.DictReader(f, delimiter=";"))
    nb = {"elargi": len(com), "strict": sum(1 for c in com if float(c["part_strict"]) >= 0.01),
          "strict50": sum(1 for c in com if float(c["part_strict"]) >= 0.5)}
    rpg = sorted(f for f in os.listdir(RPG) if f.startswith(conf["id"] + "_") and f.endswith("_communes.json")) if os.path.isdir(RPG) else []
    rpg_fichier = rpg[-1] if rpg else None          # année la plus récente disponible
    rpg_sb = None
    if rpg_fichier:
        with open(os.path.join(RPG, rpg_fichier.replace("_communes", "_sous_bassins")), encoding="utf-8") as f:
            rpg_sb = json.load(f)
    irr_fichier = conf["id"] + "_irrigation.json"
    irr = None
    if os.path.isfile(os.path.join(RA2020, irr_fichier)):
        with open(os.path.join(RA2020, irr_fichier), encoding="utf-8") as f:
            irr = json.load(f)
    bes_fichier = conf["id"] + "_besoins.json"
    bes = None
    if os.path.isfile(os.path.join(CROPWAT, bes_fichier)):
        with open(os.path.join(CROPWAT, bes_fichier), encoding="utf-8") as f:
            bes = json.load(f)
        bes.pop("communes", None)                   # le détail communal est chargé par la carte, pas par le gabarit
    return render_template("boussole_carte.html", page="carte", espace="boussole", conf=conf, sbs=sbs, per=per, nb=nb,
                           rpg_fichier=rpg_fichier, rpg_sb=rpg_sb, irr=irr, irr_fichier=irr_fichier if irr else None,
                           bes=bes, bes_fichier=bes_fichier if bes else None)


@app.route("/donnees/perimetre/<fichier>")
def perimetre_geojson(fichier):
    """Fichiers cartographiques servis à la page carte (périmètres, agrégats RPG)."""
    if os.path.basename(fichier) != fichier:
        abort(404)
    if fichier.endswith(".geojson"):
        dossier, mime = PERIMETRES, "application/geo+json"
    elif fichier.endswith(("_communes.json", "_sous_bassins.json")):
        dossier, mime = RPG, "application/json"
    elif fichier.endswith("_irrigation.json"):
        dossier, mime = RA2020, "application/json"
    elif fichier.endswith("_besoins.json"):
        dossier, mime = CROPWAT, "application/json"
    else:
        abort(404)
    chemin = os.path.join(dossier, fichier)
    if not os.path.isfile(chemin):
        abort(404)
    return send_file(chemin, mimetype=mime, max_age=3600)


@app.route("/analyse/typologie")
def typologie():
    e = etat()
    calc = service.calculer(DATA, e)
    return render_template("boussole_typologie.html", page="typologie", espace="boussole", e=e, types=DATA["types"],
                           act=calc["actuel"]["annees"]["mediane"]["types"], cultures=DATA["cultures"])


@app.route("/analyse/hypotheses")
def hypotheses():
    e = etat()
    calc = service.calculer(DATA, e)
    yrs = [2025, 2030, 2040, 2050]
    traj = []
    for i, (cid, lib) in enumerate((("limite", "Réchauffement limité"), ("central", "Trajectoire centrale"), ("stress", "Stress climatique"))):
        vals = []
        for y in yrs:
            ctx = S.contexte(DATA, e.get("valeurs"), dict(e["reference"], climat=cid))
            r = S.simuler(ctx, {"id": "S0", "leviers": {}}, horizon=str(y))
            vals.append(round((r["esp"]["va"] + r["esp"]["va_filieres"]) / 1e6, 2))
        traj.append({"label": lib, "data": vals, "borderColor": PALETTE[i], "backgroundColor": PALETTE[i], "tension": 0.2,
                     "borderDash": [] if cid == e["reference"]["climat"] else [6, 4]})
    g_traj = graphique("line", [str(y) for y in yrs], traj, titre_y="VA agriculture + filières (M€/an)", ratio=1.7)
    return render_template("boussole_hypotheses.html", page="hypotheses", espace="boussole", e=e, hyp=DATA["hypotheses"],
                           data=DATA, g_traj=g_traj, cultures=DATA["cultures"])


@app.post("/analyse/hypotheses")
def maj_hypothese():
    e = etat()
    cle = request.form["cle"]
    if request.form.get("retablir"):
        e["valeurs"].pop(cle, None)
        e.setdefault("statuts_valeurs", {}).pop(cle, None)
        E.enregistrer(e, f"Valeur par défaut rétablie : {cle}")
    else:
        v = float(request.form["valeur"].replace(",", "."))
        e["valeurs"][cle] = v
        e.setdefault("statuts_valeurs", {})[cle] = request.form.get("statut", "locale")
        e.setdefault("sources_valeurs", {})[cle] = request.form.get("source", "")
        E.enregistrer(e, f"Valeur locale saisie : {cle} = {v}")
    return redirect(url_for("hypotheses") + "#h-" + cle.replace(".", "-"))


@app.post("/analyse/reference")
def maj_reference():
    e = etat()
    for k in ("climat", "marche", "intrants", "adaptation", "structures", "horizon", "regle"):
        if request.form.get(k):
            e["reference"][k] = request.form[k]
    E.enregistrer(e, "Paramètres de la référence modifiés")
    return redirect(url_for("hypotheses"))


@app.route("/analyse/scenarios")
def scenarios():
    e = etat()
    calc = service.calculer(DATA, e)
    return render_template("boussole_scenarios.html", page="scenarios", espace="boussole", e=e, leviers=DATA["leviers"],
                           scenarios=service.scenarios_ordonnes(e), calc=calc, edit=request.args.get("edit"))


@app.post("/analyse/scenario")
def maj_scenario():
    e = etat()
    sid = request.form.get("id") or f"S{E.prochain_id([{'id': int(s['id'][1:])} for s in e['scenarios'] if s['id'][1:].isdigit()])}"
    sc = next((s for s in e["scenarios"] if s["id"] == sid), None)
    if request.form.get("supprimer") and sc and sid != "S0":
        e["scenarios"].remove(sc)
        E.enregistrer(e, f"Scénario {sid} supprimé")
        return redirect(url_for("scenarios"))
    if not sc:
        sc = {"id": sid, "origine": "boussole", "statut": "propose", "leviers": {}}
        e["scenarios"].append(sc)
    sc["nom"] = request.form.get("nom") or sid
    sc["description"] = request.form.get("description", "")
    sc["ajustement_vp_pct"] = float(request.form.get("ajustement_vp_pct") or 0)
    if sc.get("origine") == "agora" and request.form.get("verifier"):
        sc["statut"] = "verifie"
    lev = {}
    for l in DATA["leviers"]:
        if request.form.get(f"on_{l['id']}"):
            p = {}
            for k, v0 in l["parametres"].items():
                raw = request.form.get(f"{l['id']}__{k}")
                if isinstance(v0, bool):
                    p[k] = bool(raw)
                elif raw not in (None, ""):
                    x = float(raw.replace(",", "."))
                    p[k] = x / 100.0 if k in ("adoption", "aide", "substitution") else x
            lev[l["id"]] = p
    if sid != "S0":
        sc["leviers"] = lev
    E.enregistrer(e, f"Scénario {sid} enregistré")
    return redirect(url_for("scenarios"))


@app.route("/analyse/analyses")
def analyses():
    e = etat()
    calc = service.calculer(DATA, e)
    onglet = request.args.get("onglet", "exploitations")
    ids = [s["id"] for s in service.scenarios_ordonnes(e) if s["id"] in calc["res"]]
    sc = request.args.get("scenario") or (ids[1] if len(ids) > 1 else "S0")
    ctx = {"page": "analyses", "espace": "boussole", "e": e, "calc": calc, "onglet": onglet, "ids": ids, "sc": sc,
           "noms": {s["id"]: s["nom"] for s in e["scenarios"]}}
    if onglet == "exploitations":
        an = request.args.get("annee", "mediane")
        ctx["an"] = an
        ctx["tab"] = {sid: calc["res"][sid]["annees"][an]["types"] for sid in ids}
        tids = list(calc["res"]["S0"]["annees"][an]["types"])
        ctx["tids"] = tids
        ctx["g"] = graphique("bar", [calc["res"]["S0"]["annees"][an]["types"][t]["court"] for t in tids],
                             [{"label": ctx["noms"].get(sid, sid), "data": [round(calc["res"][sid]["annees"][an]["types"][t]["revenu"]) for t in tids],
                               "backgroundColor": couleur(sid, i)} for i, sid in enumerate(ids)], titre_y="Revenu disponible (€ / exploitation)", ratio=2.6)
    elif onglet == "financier":
        ctx["acteurs"] = {sid: service.acteurs(calc, sid) for sid in ids if sid != "S0"}
        pts = [{"label": ctx["noms"].get(sid, sid), "data": [{"x": round(calc["ev"][sid]["van_privee"] / 1e6, 2), "y": round(calc["ev"][sid]["van_eco"] / 1e6, 2)}],
                "backgroundColor": couleur(sid, i), "pointRadius": 9} for i, sid in enumerate(ids) if sid != "S0"]
        ctx["g_quad"] = graphique("scatter", [], pts, ratio=1.3, extra={"scales": {
            "x": {"title": {"display": True, "text": "VAN financière des irrigants (M€)"}},
            "y": {"title": {"display": True, "text": "VAN économique pour la collectivité (M€)"}}}})
        ctx["leviers_ce"] = S.cout_efficacite_leviers(calc["ctx"], next(s for s in e["scenarios"] if s["id"] == sc), calc["res"]["S0"]) if sc != "S0" else []
    elif onglet == "territoire":
        ctx["fil"] = {sid: calc["res"][sid]["annees"]["mediane"]["filieres"] for sid in ids}
    elif onglet == "amc":
        ctx["criteres"] = CRITERES
        ctx["colleges"] = DATA["colleges"]
    elif onglet == "sensibilite":
        if sc != "S0":
            sens = S.sensibilite(DATA, e.get("valeurs"), e["reference"], next(s for s in e["scenarios"] if s["id"] == sc))
            ctx["sens"] = sens
            ctx["g_sens"] = graphique("bar", [x["parametre"] for x in sens], [
                {"label": "Hypothèse basse", "data": [round((x["bas"] - x["centre"]) / 1e6, 2) for x in sens], "backgroundColor": "#CE614A"},
                {"label": "Hypothèse haute", "data": [round((x["haut"] - x["centre"]) / 1e6, 2) for x in sens], "backgroundColor": "#000091"}],
                horizontal=True, ratio=2.0)
    return render_template("boussole_analyses.html", **ctx)


@app.route("/analyse/rapport")
def rapport():
    e = etat()
    calc = service.calculer(DATA, e)
    niveau = request.args.get("niveau", "synthese")
    ids = [s["id"] for s in service.scenarios_ordonnes(e) if s["id"] in calc["res"]]
    return render_template("rapport.html", page="rapport", espace="boussole", e=e, calc=calc, niveau=niveau, ids=ids,
                           cartes=service.cartes(calc, e), noms={s["id"]: s["nom"] for s in e["scenarios"]},
                           acteurs={sid: service.acteurs(calc, sid) for sid in ids if sid != "S0"},
                           hyp=DATA["hypotheses"], data=DATA, criteres=CRITERES, demarche=etape_demarche(e),
                           rep=service.comparer_regles(DATA, e, "S0", "seche5", None,
                                                       [{"base": b} for b in ("historique", "besoins", "uniforme", "valeur")]))


@app.route("/export/excel")
def export():
    e = etat()
    calc = service.calculer(DATA, e)
    flux = export_excel.classeur(DATA, e, calc)
    return send_file(io.BytesIO(flux), as_attachment=True, download_name=f"territeau_{DATA.get('id', 'demo')}.xlsx",
                     mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")


@app.post("/reinitialiser")
def reinitialiser():
    E.reinitialiser(DATA)
    return redirect(url_for("accueil"))


@app.errorhandler(404)
def introuvable(_):
    return render_template("base.html", page="", espace="", erreur="Page introuvable."), 404


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 5050)), debug=False)
