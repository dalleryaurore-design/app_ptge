# -*- coding: utf-8 -*-
"""
TERRITEAU – prototype d'outil d'aide à la décision pour les PTGE
======================================================================
AGORA (concertation) est le point d'entrée de l'animateur ; ANALYSE (analyse) est l'espace des
bureaux d'études et des experts. Les deux espaces utilisent le même moteur (moteur/), les mêmes
données et les mêmes hypothèses.

Lancement :  python app.py   puis   http://127.0.0.1:5050
Gabarit fictif (donnees/territoire_gabarit.json) : schéma de données pour ouvrir un PTGE depuis Grist et pour les tests.
"""
from __future__ import annotations

import csv
import hmac
import io
import json
from urllib.parse import quote
import os
import re
import time
import secrets
import urllib.request

from flask import Flask, abort, g, jsonify, redirect, render_template, request, send_file, session, url_for

from moteur import accueil as accueil_mod, etat as E, expertise as X, export_excel, financier, guide_inrae as GI, programme as P, referentiel as R, scenario as S, service, textes
from moteur.financier import MATERIELS_CIBLES
from moteur.amc import CRITERES
from referentiel_grist import connecteur as GC
from referentiel_grist.client import ErreurGrist, Grist

VERSION = "TERRITEAU 0.9 (moteur à chronique annuelle, 07/12/2026)"

ICI = os.path.dirname(os.path.abspath(__file__))
app = Flask(__name__)
app.jinja_env.add_extension("jinja2.ext.loopcontrols")
app.secret_key = os.environ.get("SECRET_KEY") or os.urandom(32)

# Accès en écriture : si MOT_DE_PASSE est défini (déploiement), toute modification du registre exige une connexion ;
# la consultation et les recalculs sans enregistrement restent libres.
MOT_DE_PASSE = os.environ.get("MOT_DE_PASSE", "")
LECTURE_LIBRE = {"api_variante", "connexion", "identification", "static"}
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax",
                  SESSION_COOKIE_SECURE=bool(os.environ.get("RENDER") or os.environ.get("SESSION_SECURISEE")))


_BRUT: dict = {}


def donnees_brutes(pid: str) -> dict:
    if pid not in _BRUT:
        _BRUT[pid] = S.charger_donnees(pid)
    return _BRUT[pid]


# ---------------------------------------------------------------------------------------------
# Référentiel national Grist (côté serveur : la clé du compte technique ne quitte jamais le serveur)
# ---------------------------------------------------------------------------------------------
_GRIST_PTGE: dict = {}          # code national -> données préremplies (cache mémoire, rechargé à chaque ouverture)
_ECHECS: dict = {}              # e-mail -> (nombre d'échecs, heure du premier) : limite les essais de code
MAX_ECHECS, DUREE_BLOCAGE = 5, 900


def referentiel_grist():
    return Grist() if Grist.disponible() else None


def lien_grist():
    """PTGE ouvert depuis le référentiel national : {code, ptge_id, droits} (droits vérifiés à l'ouverture)."""
    return session.get("grist")


def charger_ptge_grist(code: str) -> dict:
    cl = referentiel_grist()
    data = GC.preremplir(GC.charger(cl, code))
    _GRIST_PTGE[code] = data
    return data


FORMULAIRES_DEF = [("territoire", "Description du territoire", "surface, masses d'eau, point nodal, structure porteuse"),
                   ("volumes", "Volumes d'eau", "prélevable, autorisé, prélevé… en m³, avec sa source"),
                   ("agricoles", "Données agricoles", "exploitations types : SAU, irrigation, matériel, efficience"),
                   ("economie", "Références économiques", "produit, charges, EBE, revenu par type"),
                   ("infrastructures", "Infrastructures", "retenues, réseaux collectifs, coûts"),
                   ("livrables", "Dépôt d'un livrable", "études, comptes rendus, arrêtés")]


def formulaires() -> list:
    """Liens de partage des formulaires Grist, lus dans la variable GRIST_FORMULAIRES (JSON {clé: adresse}) : jamais dans
    le dépôt public, pour ne pas les exposer à des envois indésirables. Seules les adresses https sont retenues."""
    try:
        liens = json.loads(os.environ.get("GRIST_FORMULAIRES") or "{}")
    except ValueError:
        return []
    return [{"cle": k, "titre": t, "objet": o, "url": liens[k]} for k, t, o in FORMULAIRES_DEF
            if isinstance(liens.get(k), str) and liens[k].startswith("https://")]


def auteur() -> str:
    u = session.get("utilisateur") or {}
    return u.get("nom") or u.get("email") or "utilisateur"


def ptges():
    """PTGE proposés dans le sélecteur : le catalogue, chaque entrée marquée calculable ou non."""
    cat = R.catalogue() or [{"id": t, "nom": t, "donnees": t} for t in S.TERRITOIRES]
    return [dict(p, calculable=p.get("donnees") in S.TERRITOIRES) for p in cat]


@app.before_request
def choisir_ptge():
    """Le PTGE consulté est choisi dans l'en-tête (?ptge=…) et gardé dans la session ; défaut : TERRITEAU_TERRITOIRE."""
    if request.endpoint == "static":
        return
    demande = request.args.get("ptge")
    cat = {p["id"]: p for p in ptges()}
    if demande in cat and cat[demande]["calculable"]:
        session["ptge"] = demande
        session.pop("grist", None)          # retour au sélecteur : on quitte le PTGE ouvert depuis Grist
    brut = None
    lien = lien_grist()
    if lien:
        brut = _GRIST_PTGE.get(lien["code"])
        if brut is None:                    # redémarrage du serveur : on relit Grist
            try:
                brut = charger_ptge_grist(lien["code"])
            except (ErreurGrist, LookupError) as x:
                session.pop("grist", None)
                g.alerte_grist = f"Le référentiel Grist est momentanément inaccessible ({x}) : données locales affichées."
    if brut is None:
        pid = session.get("ptge")
        pid = cat[pid]["donnees"] if pid in cat and cat[pid]["calculable"] else S.territoire_actif()
        brut = donnees_brutes(pid)
    g.e = GC.aligner(E.charger(brut), brut)
    g.data = R.donnees_effectives(brut, g.e)
    g.ref = R.construire(g.data, g.e)


def D() -> dict:
    return g.data


def connecte() -> bool:
    lien = lien_grist()
    if lien:   # PTGE du référentiel : seuls les droits de modification lus dans Grist autorisent l'écriture
        return bool(session.get("utilisateur")) and bool(lien["droits"].get("modifier"))
    return not MOT_DE_PASSE or session.get("connecte") is True


@app.before_request
def proteger_ecriture():
    if request.method == "POST" and request.endpoint not in LECTURE_LIBRE and not connecte():
        if request.path.startswith("/api/"):
            return jsonify({"erreur": "connexion requise"}), 401
        if lien_grist():
            return render_template("base.html", page="", espace="", erreur="Vous consultez ce PTGE en lecture seule : "
                                   "vos droits dans le référentiel ne permettent pas de le modifier."), 403
        return redirect(url_for("connexion", suite=request.referrer or url_for("accueil")))


# =============================================================================================
# Ouverture d'un PTGE depuis sa fiche Grist (« Ouvrir dans TERRITEAU »)
# =============================================================================================
def _suite_sure(suite: str) -> str:
    return suite if suite.startswith("/") and not suite.startswith("//") else url_for("accueil")


@app.route("/identification", methods=["GET", "POST"])
def identification():
    """Identification des personnes habilitées dans le référentiel : e-mail + code personnel (remis par le SGPE)."""
    suite = _suite_sure(request.values.get("suite") or url_for("accueil"))
    cl = referentiel_grist()
    if cl is None:
        return render_template("base.html", page="", espace="", erreur="Le référentiel national n'est pas configuré sur ce serveur."), 503
    erreur = ""
    if request.method == "POST":
        email = (request.form.get("email") or "").strip().lower()
        n, t0 = _ECHECS.get(email, (0, time.time()))
        if n >= MAX_ECHECS and time.time() - t0 < DUREE_BLOCAGE:
            erreur = "Trop d'essais : réessayez dans quelques minutes."
        else:
            try:
                u = GC.identifier(cl, email, request.form.get("code", ""))
                _ECHECS.pop(email, None)
                session.clear()
                session["utilisateur"] = {"id": u["id"], "email": email, "nom": u.get("Nom") or email, "role": u.get("Role_global")}
                return redirect(suite)
            except GC.Refus as x:
                _ECHECS[email] = (n + 1 if time.time() - t0 < DUREE_BLOCAGE else 1, t0 if time.time() - t0 < DUREE_BLOCAGE else time.time())
                erreur = str(x)
            except ErreurGrist:
                erreur = "Le référentiel est momentanément inaccessible. Réessayez dans un instant."
    return render_template("identification.html", page="", espace="", suite=suite, erreur_connexion=erreur)


@app.route("/ptge/<code>")
def ouvrir_ptge(code):
    """Le code national est un identifiant, jamais une preuve d'autorisation : les droits sont relus dans Grist."""
    if not re.fullmatch(r"[A-Za-z0-9_-]{3,40}", code):
        abort(404)
    cl = referentiel_grist()
    if cl is None:
        return render_template("base.html", page="", espace="", erreur="Le référentiel national n'est pas configuré sur ce serveur."), 503
    u = session.get("utilisateur")
    if not u:
        return redirect(url_for("identification", suite=request.full_path.rstrip("?")))
    try:
        p = GC.fiche(cl, code)
        uu = GC.utilisateur(cl, u["email"])
        d = GC.droits(cl, uu, p["id"]) if uu else {"lire": False}
        if not d.get("lire"):
            return render_template("base.html", page="", espace="", erreur=f"Vous n'êtes pas rattaché·e au PTGE {code} : "
                                   "demandez l'accès au SGPE."), 403
        data = charger_ptge_grist(code)
    except LookupError:
        abort(404)
    except ErreurGrist:
        return render_template("base.html", page="", espace="", erreur="Le référentiel est momentanément inaccessible. Réessayez dans un instant."), 503
    session["grist"] = {"code": code, "ptge_id": p["id"], "droits": d}
    session.pop("ptge", None)
    GC.tracer_ouverture(cl, p["id"], auteur(), len(data["_grist"]["manques"]))
    scen = request.args.get("scenario")
    if scen and any(s["id"] == scen for s in data["scenarios"]):
        return redirect(url_for("scenarios", edit=scen))
    return redirect(url_for("donnees") if data["_grist"]["manques"] else url_for("accueil"))


@app.route("/ptge/quitter")
def quitter_ptge():
    session.pop("grist", None)
    return redirect(url_for("accueil"))


@app.route("/deconnexion-referentiel")
def deconnexion_referentiel():
    session.pop("grist", None)
    session.pop("utilisateur", None)
    return redirect(url_for("accueil"))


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
    return GC.aligner(E.charger(D()), D())


def couleur(sid, i=0):
    return COULEURS.get(sid, PALETTE[i % len(PALETTE)])


# filtres des graphiques : couleur d'un scénario d'après son numéro ; euros → M€ arrondis
app.jinja_env.filters["couleur_sid"] = lambda sid: couleur(sid, int(sid[1:]) if str(sid)[1:].isdigit() else 0)
app.jinja_env.filters["mega"] = lambda v: round(v / 1e6, 2) if isinstance(v, (int, float)) else None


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


def date_grist(v):
    """Date d'une cellule Grist (secondes depuis 1970) ou texte ISO -> « novembre 2020 » ou date lisible."""
    import datetime as _dt
    if isinstance(v, (int, float)):
        d = _dt.datetime.utcfromtimestamp(v)
        return f"{accueil_mod.MOIS[d.month - 1]} {d.year}"
    return accueil_mod.date_fr(v) if isinstance(v, str) and v.count("-") == 2 else (v or "")


app.jinja_env.filters["date_grist"] = date_grist


def reference_apa(l) -> str:
    """Référence bibliographique d'un livrable au format APA (7e éd.) : Auteur. (Année, mois). *Titre*. Commanditaire.
    L'auteur « X pour Y » donne l'auteur X et le commanditaire Y. Renvoie du HTML (titre en italique)."""
    from markupsafe import Markup, escape
    aut = (l.get("auteur") or "").strip()
    auteur, _, comm = aut.partition(" pour ")
    d = l.get("date")
    if isinstance(d, (int, float)):
        import datetime as _dt
        d = _dt.datetime.utcfromtimestamp(d).strftime("%Y-%m")
    d = str(d or "")
    annee = d[:4] if d[:4].isdigit() else "s.d."
    mois = accueil_mod.MOIS[int(d[5:7]) - 1] if len(d) >= 7 and d[5:7].isdigit() else ""
    date = f"{annee}, {mois}" if mois else annee
    ref = f"{escape(auteur or 'Auteur inconnu')}. ({date}). <em>{escape(l.get('titre') or '')}</em> [Rapport]."
    if comm:
        ref += f" {escape(comm[0].upper() + comm[1:])}."
    return Markup(ref)


app.jinja_env.filters["apa"] = reference_apa


def catalogue_actions() -> list:
    """Actions du programme adopté rangées par axe, pour le catalogue et les formulaires de scénario."""
    prog = P.programme_du_territoire(D())
    if not prog:
        return []
    axes = {}
    brut = {}
    try:
        import json as _j
        f = os.path.join(S.DONNEES, "programmes", D().get("programme_fichier") or "")
        brut = {a["Code"]: a for a in _j.load(open(f, encoding="utf-8"))["actions"]} if os.path.isfile(f) else {}
    except Exception:   # noqa: BLE001
        brut = {}
    for a in prog["actions"]:
        b = brut.get(a["code"], {})
        x = dict(a, axe=b.get("Axe") or "Autres actions", sous_axe=b.get("Sous_axe", ""), financements=b.get("financements", []))
        axes.setdefault(x["axe"], []).append(x)
    return [(k, v) for k, v in axes.items()]


# Paramètres des leviers en clair : libellé, unité, format (part = affichée en %)
PARAMS_LEVIER = {
    "reduction_v95": ("Baisse du besoin en eau des cultures", "%", "part"),
    "efficience_cible": ("Efficience du matériel visée", "%", "part"),
    "baisse_ymax": ("Baisse du rendement maximal", "%", "part"),
    "hausse_y0": ("Hausse du rendement sans irrigation", "%", "part"),
    "capex_expl": ("Investissement par exploitation", "€", 0),
    "capex_ha": ("Investissement par hectare équipé", "€/ha", 0),
    "capex_m3": ("Investissement par m³ stocké", "€/m³", 2),
    "capex_total": ("Investissement total", "€", 0),
    "om_ha": ("Fonctionnement et entretien par hectare", "€/ha/an", 0),
    "om_m3": ("Fonctionnement par m³", "€/m³", 2),
    "om_an": ("Fonctionnement annuel", "€/an", 0),
    "duree": ("Durée de vie", "ans", 0),
    "adoption": ("Part des exploitations concernées qui adoptent", "%", "part"),
    "aide": ("Taux d'aide publique", "%", "part"),
    "deploiement": ("Durée du déploiement", "ans", 0),
    "volume_mm3": ("Volume", "Mm³", 1),
    "tarif_m3": ("Tarif payé par l'irrigant", "€/m³", 2),
    "substitution": ("Part du volume en substitution de prélèvements", "%", "part"),
    "surcout_m3": ("Surcoût de l'eau", "€/m³", 2),
    "debouche_garanti": ("Débouché garanti", "", "oui"),
    "gel_surfaces": ("Surfaces irriguées gelées", "", "oui"),
    "materiel_cible": ("Matériel visé", "", "texte"),
    "types_raccordes": ("Types d'exploitation raccordés", "", "liste"),
}


def param_levier(k, v):
    """(libellé, valeur formatée avec son unité) d'un paramètre de levier."""
    lib, unite, fmt = PARAMS_LEVIER.get(k, (k.replace("_", " ").capitalize(), "", 2))
    if fmt == "part":
        txt = nombre(v * 100, 0) + " %" if isinstance(v, (int, float)) else str(v)
    elif fmt == "oui":
        txt = "oui" if v else "non"
    elif fmt == "liste":
        txt = ", ".join(v) if isinstance(v, (list, tuple)) else str(v)
    elif fmt == "texte" or not isinstance(v, (int, float)):
        txt = str(v)
    else:
        txt = nombre(v, fmt) + (" " + unite if unite else "")
    return lib, txt


app.jinja_env.filters["param_levier"] = lambda v, k: param_levier(k, v)
app.jinja_env.globals["param_levier"] = param_levier
IRRIGATION = os.path.normpath(os.path.join(ICI, ".."))


_LIVRABLES_GRIST: dict = {}     # code PTGE -> (heure, livrables lus dans Grist)


def _code_ptge() -> str:
    """Code national du PTGE affiché : ouvert depuis Grist, sinon celui du catalogue pour le jeu de données courant."""
    if D().get("_grist"):
        return D()["_grist"].get("code") or ""
    pid = D().get("id")
    return next((p.get("code") or "" for p in R.catalogue() if p.get("donnees") == pid), "")


def livrables_courants() -> list:
    """Livrables du PTGE : Grist fait foi (lu à chaque consultation, cache 5 min), sinon la copie locale du jeu de données.
    Avant le 09/12/2026, la copie locale était seule lue hors ouverture depuis Grist : un lien ou un fichier ajouté dans Grist
    n'apparaissait donc pas (bouton « Télécharger l'analyse » en erreur sur le serveur, où la copie locale n'existe pas)."""
    locaux = D().get("livrables") or []
    code = _code_ptge()
    if not (code and Grist.disponible()):
        return locaux
    h, lv = _LIVRABLES_GRIST.get(code, (0, None))
    if lv is None or time.time() - h > 300:
        try:
            cl = Grist()
            p = cl.lire("PTGE", {"Code": [code]})
            lv = []
            if p:
                for r in cl.lire("Livrables", {"PTGE": [p[0]["id"]]}):
                    pj = r.get("Fichier") or []
                    pj = [x for x in pj if isinstance(x, int)] if isinstance(pj, list) else []
                    lv.append({"id": f"g{r['id']}", "type": r.get("Type") or "", "titre": r.get("Titre") or "", "date": r.get("Date"),
                               "auteur": r.get("Auteur_ou_bureau_etudes") or "", "url": r.get("URL") or "",
                               "pieces": pj, "fichier": bool(pj), "statut": r.get("Statut") or ""})
            _LIVRABLES_GRIST[code] = (time.time(), lv)
        except (ErreurGrist, LookupError, OSError):
            return locaux
    if not lv:
        return locaux
    # une analyse économique locale sans équivalent dans Grist reste proposée
    types_g = {x["type"] for x in lv}
    return lv + [x for x in locaux if x.get("type") not in types_g]


_LIGNES_GRIST: dict = {}   # (table, code PTGE) -> (heure, lignes)


def _id_ptge_grist(cl, code: str):
    p = cl.lire("PTGE", {"Code": [code]})
    return p[0]["id"] if p else None


def lignes_grist_ptge(table: str):
    """Lignes d'une table territoriale Grist pour le PTGE courant (cache 5 min) ; None si Grist n'est pas joignable."""
    code = _code_ptge()
    if not (code and Grist.disponible()):
        return None
    h, rows = _LIGNES_GRIST.get((table, code), (0, None))
    if rows is None or time.time() - h > 300:
        try:
            cl = Grist()
            pid = _id_ptge_grist(cl, code)
            rows = cl.lire(table, {"PTGE": [pid]}) if pid else []
        except (ErreurGrist, LookupError, OSError, KeyError):
            return None
        _LIGNES_GRIST[(table, code)] = (time.time(), rows)
    return rows


def ecrire_grist_ptge(table: str, ajout: dict = None, retirer: int = None) -> bool:
    """Ajoute une ligne (rattachée au PTGE courant, « à vérifier ») ou passe une ligne en « obsolète » (jamais supprimée).
    Renvoie False si Grist n'est pas joignable : l'appelant enregistre alors dans l'état local."""
    code = _code_ptge()
    if not (code and Grist.disponible()):
        return False
    try:
        cl = Grist()
        if ajout is not None:
            pid = _id_ptge_grist(cl, code)
            if not pid:
                return False
            cl.ajouter(table, [dict(ajout, PTGE=pid, Statut_validation="à vérifier", Auteur="TERRITEAU (animateur)", Version=1,
                                    Date_collecte=time.strftime("%Y-%m-%d"))])
        if retirer is not None:
            cl.modifier(table, [{"id": retirer, "Statut_validation": "obsolète"}])
    except (ErreurGrist, LookupError, OSError, KeyError):
        return False
    _LIGNES_GRIST.pop((table, code), None)
    return True


GI.LECTEUR_GRIST = lignes_grist_ptge
_CATALOGUE_GRIST: dict = {}


def catalogue_national():
    """Types d'actions du catalogue national (table Grist Catalogue_actions, cache 5 min ; copie locale hors connexion)
    et rattachement des fiches-actions du programme local (Programme_actions.Type_catalogue, sinon copie locale)."""
    from moteur import catalogue_national as CN
    types, ratt = CN.TYPES, (CN.RATTACHEMENT if _code_ptge() == "PTGE05009" else {})
    if not Grist.disponible():
        return types, ratt
    h, x = _CATALOGUE_GRIST.get("t", (0, None))
    if x is None or time.time() - h > 300:
        try:
            cl = Grist()
            lev = {r["id"]: r.get("Code") for r in cl.lire("Leviers")}
            x = [dict(r, Levier=lev.get(r.get("Levier"))) for r in cl.lire("Catalogue_actions")]
            _CATALOGUE_GRIST["t"] = (time.time(), x)
        except (ErreurGrist, LookupError, OSError, KeyError):
            x = None
    if x:
        types = x
        pa = lignes_grist_ptge("Programme_actions")
        if pa:
            code_type = {r["id"]: r.get("Code") for r in x}
            ratt = {r.get("Code"): code_type.get(r.get("Type_catalogue")) for r in pa if r.get("Type_catalogue")}
    return types, ratt


@app.route("/livrable/<lid>/telecharger")
def telecharger_livrable(lid):
    """Fichier d'un livrable : lien public, sinon pièce jointe Grist relayée par le serveur (la clé ne quitte jamais le serveur),
    sinon copie locale (dossier Irrigation/ptge, hors dépôt)."""
    l = next((x for x in livrables_courants() if str(x.get("id")) == lid), None)
    if not l:
        abort(404)
    if l.get("url", "").startswith(("https://", "http://")):
        return redirect(l["url"])
    if l.get("pieces") and Grist.disponible():
        cl = Grist()
        try:
            piece = l["pieces"][0]
            meta = cl.requete("GET", cl.d(f"attachments/{piece}"))
            req = urllib.request.Request(f"{cl.serveur}/api/{cl.d(f'attachments/{piece}/download')}",
                                         headers={"Authorization": f"Bearer {cl.cle}"})
            with urllib.request.urlopen(req, timeout=120) as r:
                contenu = r.read()
            nom = meta.get("fileName") or f"{l.get('titre') or 'livrable'}.pdf"
            return send_file(io.BytesIO(contenu), as_attachment=True, download_name=nom)
        except (ErreurGrist, OSError):
            abort(502)
    rel = l.get("fichier_local") or ""
    chemin = os.path.normpath(os.path.join(IRRIGATION, rel))
    if not rel or not chemin.startswith(os.path.join(IRRIGATION, "ptge") + os.sep) or not os.path.isfile(chemin):
        abort(404)
    return send_file(chemin, as_attachment=True, download_name=os.path.basename(chemin))


@app.context_processor
def contexte_global():
    if "data" not in g:          # pages d'erreur rendues hors cycle normal
        choisir_ptge()
    e = etat()
    return {"MATERIELS_CIBLES": MATERIELS_CIBLES, "PARAMS_LEVIER": PARAMS_LEVIER, "ACTIONS_PROGRAMME": catalogue_actions(), "TYPES_IRRIGANTS": [t for t in D()["types"] if sum(float(v) for v in t["irrigue"].values()) > 0],
            "TERRITOIRE": D()["territoire"], "TERRITOIRE_ID": D().get("id", "gabarit"), "PROTEGE": bool(MOT_DE_PASSE),
            "REF": g.ref, "PTGES": ptges(), "GRIST": E.grist_actif(), "VALIDATION": R.VALIDATION, "statut_norm": R.statut,
            "CONNECTE": connecte(), "STATUTS": textes.STATUTS, "CONFIANCE": textes.CONFIANCE,
            "ETATS_HYP": textes.ETATS_HYPOTHESE, "EXPL": textes.EXPLICATIONS, "STATUT_CALCUL": accueil_mod.statut_calcul(D()),
            "couleur": couleur, "ANNEES": service.ANNEES, "LIEN_GRIST": lien_grist(), "GRIST_PTGE": D().get("_grist"),
            "UTILISATEUR": session.get("utilisateur"), "ALERTE_GRIST": g.get("alerte_grist"), "GUIDE": GI,
            "REFERENTIEL": Grist.disponible(), "FORMULAIRES": {x["cle"]: x["url"] for x in formulaires()},
            "PEUT_MODIFIER": connecte(), "CHAMPS_TYPE": R.champs_type, "LIRE_CHAMP": R.lire_champ,
            "FINANCEURS": lambda e_: GI.financeurs_ptge(D(), e_), "FINANCEURS_TYPES": GI.FINANCEURS_TYPES, "LIENS_EAU": GI.LIENS_EAU,
            "FILIERES": lambda e_: GI.filieres_ptge(D(), e_), "NON_MARCHANDS": __import__("moteur.catalogue", fromlist=["x"]).NON_MARCHANDS}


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
    h = next((x for x in D()["hypotheses"] if x["cle"] == cle), None)
    return h["libelle"] if h else cle


app.jinja_env.globals["libelle_hyp"] = libelle_hyp


# =============================================================================================
# AGORA
# =============================================================================================
# =============================================================================================
# ACCUEIL
# =============================================================================================
@app.route("/")
def accueil():
    """Titre, démarche (Gest'eau puis Grist), carte du périmètre Gest'eau, synthèse du territoire (sources en gouttes
    d'information), statu quo et scénarios analysés (PTGE calculable seulement), prochaines étapes."""
    e = etat()
    statut = accueil_mod.statut_calcul(D())
    calc = service.calculer(D(), e)
    pid = D().get("id", "gabarit")
    gest = accueil_mod.fiche_gesteau(D())
    carte = accueil_mod.perimetre_gesteau(gest)
    carte_source = (f"Gest'eau – Sandre, extraction le {gest['date_court'] if gest else ''}. "
                    "Périmètre descriptif, sans valeur réglementaire.")
    if not carte and os.path.isfile(os.path.join(PERIMETRES, pid + ".geojson")):
        carte = pid + ".geojson"
        carte_source = ("Contour reconstitué faute de contour Gest'eau : zones hydrographiques BD Carthage et périmètre de gestion "
                        "collective de l'OUGC (Sandre). Périmètre descriptif, sans valeur réglementaire.")
    rep = accueil_mod.reperes(D(), g.ref, calc)
    usages = next(b for b in rep if b["id"] == "usages")["repartition"]
    g_usages = graphique("doughnut", [u[0] for u in usages], [{"data": [round(u[1], 1) for u in usages],
                         "backgroundColor": ["#000091", "#7F7F7F", "#18753C", "#C3992A"][:len(usages)]}], ratio=1.9,
                         extra={"plugins": {"legend": {"display": True, "position": "right"}}}) if usages else None
    manques = accueil_mod.a_completer(D(), g.ref)
    return render_template("accueil.html", page="accueil", espace="accueil", e=e, statut=statut, reperes=rep, g_usages=g_usages,
                           sans=accueil_mod.sans_programme(calc, statut, e["reference"]["horizon"]), gesteau=gest,
                           manques=manques, carte=carte, carte_source=carte_source,
                           scenarios=accueil_mod.scenarios_analyses(calc, e, statut),
                           etapes=accueil_mod.prochaines_etapes(gest, manques, e))

# =============================================================================================
# ANIMATION (espace participatif, ex-AGORA)
# =============================================================================================
@app.route("/animation")
def animation():
    """Animation : cinq séances types, séances préparées ou tenues, registre unique des suites."""
    e = etat()
    from moteur import animation as AN, ressources_ptge as RP
    return render_template("animation.html", page="animation", espace="agora", e=e, AN=AN, RP=RP, resume=AN.resume(e),
                           avance=R.avancement(g.ref, e, e["scenarios"], libelle_hyp))


@app.post("/agora/etape")
def maj_etape():
    """Statut d'une étape, d'un chantier ou d'un livrable (enregistré dans le registre, donc dans Grist)."""
    e = etat()
    n = request.form["etape"]
    s = e.setdefault("etapes", {}).setdefault(n, {})
    if request.form.get("statut"):
        s["statut"] = request.form["statut"]
        if request.form["statut"] == "en_cours":
            e.setdefault("referentiel", {})["etape"] = int(n)
    if request.form.get("chantier"):
        s.setdefault("chantiers", {})[request.form["chantier"]] = request.form.get("etat", "fait")
    if request.form.get("nouveau_chantier"):
        s.setdefault("chantiers_ajoutes", []).append(request.form["nouveau_chantier"])
    if request.form.get("livrable"):
        s.setdefault("livrables", {})[request.form["livrable"]] = {"statut": request.form.get("etat", "fait"),
                                                                     "lien": request.form.get("lien", "")}
    E.enregistrer(e, f"Avancement de l'étape {n} mis à jour")
    return redirect(url_for("animation") + f"#etape-{n}")


# ---------------------------------------------------------------------------------------------
# Atelier « Construire la future gestion de l'eau » (parcours en cinq étapes)
# ---------------------------------------------------------------------------------------------
@app.route("/animation/atelier-gestion")
def atelier_gestion():
    from moteur import atelier_gestion as AG
    e = etat()
    reg = AG.registre(e)
    etape = request.args.get("etape") or next((x["id"] for x in AG.ETAPES if AG.avancement(e)[x["id"]] != "valide"), "etat_lieux")
    if etape not in {x["id"] for x in AG.ETAPES}:
        etape = "etat_lieux"
    calc = service.calculer(D(), e)
    ctx = {"page": "atelier_gestion", "espace": "agora", "e": e, "AG": AG, "etape": etape, "statuts": AG.avancement(e),
           "reg": reg, "calc": calc, "mode": request.args.get("mode")}
    if etape == "etat_lieux":
        sl = AG.slides(e, D(), g.ref, calc, tout=connecte())
        ctx["slides"] = sl
        visibles = [x for x in sl if not x["masquee"]]
        k = request.args.get("slide", type=int) or 1
        ctx["k"] = max(1, min(k, len(visibles))) if visibles else 0
        ctx["visibles"] = visibles
    elif etape == "types":
        ctx["types"] = D()["types"]
        ctx["act_types"] = calc["actuel"]["annees"]["mediane"]["types"]
    elif etape == "tendanciel":
        opts = {cle: [x["id"] for x in D()[bloc]] for cle, bloc, _, _ in AG.HYP_VARIABLES}
        regl = {cle: request.args[cle] for cle, *_ in AG.HYP_VARIABLES if request.args.get(cle) in opts[cle]}
        base = service.tendanciel_variante(D(), e, {})
        ctx["base"] = AG.indicateurs_tendanciel(base["actuel"], base["S0"])
        ctx["regl"] = regl
        if regl and any(regl[k] != e["reference"].get(k) for k in regl):
            v = service.tendanciel_variante(D(), e, regl)
            ctx["variante"] = AG.indicateurs_tendanciel(v["actuel"], v["S0"])
        ctx["hyp_ref"] = [(cle, lib, expl, D()[bloc], e["reference"].get(cle)) for cle, bloc, lib, expl in AG.HYP_VARIABLES]
        ctx["climat"] = next((x["libelle"] for x in D()["trajectoires_climat"] if x["id"] == e["reference"]["climat"]), "")
    elif etape in ("scenarios", "comparer"):
        ctx["scen"] = [s for s in service.scenarios_ordonnes(e) if s["id"] in calc["res"]]
        ctx["cartes"] = service.cartes(calc, e)
    return render_template("animation_atelier_gestion.html", **ctx)


@app.post("/animation/atelier-gestion/action")
def atelier_gestion_action():
    """Écritures de l'atelier : réaction, diapositive (ajout, modification, masquage), validation d'un type, statut d'étape,
    application d'une variante du tendanciel à la référence. Réservé à l'animateur connecté."""
    from moteur import atelier_gestion as AG
    if not connecte():
        abort(403)
    e = etat()
    reg = AG.registre(e)
    f = request.form
    quoi, etape = f.get("quoi"), f.get("etape", "etat_lieux")
    retour = {"etape": etape}
    if quoi == "commenter" and f.get("texte", "").strip():
        reg["commentaires"].setdefault(f["cible"], []).append({"texte": f["texte"].strip(), "nature": f.get("nature", "remarque"),
                                                              "qui": f.get("qui", "").strip(), "date": E.maintenant(), "auteur": auteur()})
        msg = "Réaction notée"
    elif quoi == "slide_ajouter" and f.get("titre", "").strip():
        sid = "aj-" + str(len(reg["slides_ajoutees"]) + 1)
        reg["slides_ajoutees"].append({"id": sid, "bloc": f.get("bloc") or "Synthèse HMUC", "titre": f["titre"].strip(), "chiffre": f.get("chiffre", "").strip(),
                                       "unite": f.get("unite", "").strip(), "texte": f.get("texte", "").strip(), "source": f.get("source", "").strip(), "auto": False})
        msg = "Diapositive ajoutée"
    elif quoi == "slide_modifier":
        reg["slides_modif"][f["id"]] = {k: f.get(k, "").strip() for k in ("titre", "chiffre", "unite", "texte", "source")}
        msg = "Diapositive modifiée"
    elif quoi in ("slide_masquer", "slide_afficher"):
        m_ = reg["slides_masquees"]
        if quoi == "slide_masquer" and f["id"] not in m_:
            m_.append(f["id"])
        elif quoi == "slide_afficher" and f["id"] in m_:
            m_.remove(f["id"])
        msg = "Diapositive " + ("masquée" if quoi == "slide_masquer" else "affichée")
    elif quoi == "type":
        t = reg["types"].setdefault(f["type"], {})
        t["statut"] = f.get("statut", "a_revoir")
        t["date"] = E.maintenant()
        if f.get("texte", "").strip():
            reg["commentaires"].setdefault("type:" + f["type"], []).append({"texte": f["texte"].strip(), "nature": "remarque",
                                                                            "qui": f.get("qui", "").strip(), "date": E.maintenant(), "auteur": auteur()})
        msg = f"Type {f['type']} : {'validé' if t['statut'] == 'valide' else 'à revoir'}"
    elif quoi == "statut_etape":
        reg["statuts"][etape] = f.get("statut", "en_cours")
        msg = "Statut de l'étape mis à jour"
    elif quoi == "appliquer_variante":
        regl = {cle: f[cle] for cle, *_ in AG.HYP_VARIABLES if f.get(cle)}
        reg["variantes"].append({"reglages": regl, "avant": {k: e["reference"].get(k) for k in regl}, "date": E.maintenant(), "auteur": auteur(),
                                 "motif": f.get("motif", "").strip()})
        e["reference"].update(regl)
        msg = "Hypothèses du tendanciel modifiées pour tous les scénarios"
    else:
        msg = "Rien à enregistrer"
    E.enregistrer(e, f"Atelier gestion de l'eau : {msg}", auteur())
    for k in ("slide",):
        if f.get(k):
            retour[k] = f[k]
    return redirect(url_for("atelier_gestion", **retour) + (f.get("ancre") or ""))


@app.route("/agora/preparer")
def preparer():
    """Préparation d'une séance : titre, date, objectif, participants, scénarios, indicateurs, sujets à arbitrer."""
    e = etat()
    from moteur import animation as AN
    sid = request.args.get("seance", type=int)
    se = next((s for s in e["seances"] if s["id"] == sid), None) if sid else None
    st = AN.seance_type(se["type"] if se else request.args.get("type", "scenarios"))
    ouverts = [x for x in AN.registre(e) if x["type"] in ("question", "hypothese", "proposition") and x["statut"] in AN.OUVERTS]
    return render_template("agora_preparer.html", page="preparer", espace="agora", e=e, AN=AN, st=st, se=se, ouverts=ouverts,
                           colleges=D()["colleges"], scenarios=service.scenarios_ordonnes(e))


@app.post("/agora/seance")
def creer_seance():
    e = etat()
    from moteur import animation as AN
    st = AN.seance_type(request.form.get("type"))
    sid = request.form.get("seance", type=int)
    se = next((s for s in e["seances"] if s["id"] == sid), None) if sid else None
    champs = {"type": st["id"], "titre": (request.form.get("titre") or st["titre"]).strip()[:160],
              "date": request.form.get("date") or E.maintenant()[:10], "objectif": request.form.get("objectif", "").strip()[:600],
              "participants": request.form.getlist("participants"), "participants_libre": request.form.get("participants_libre", "").strip()[:400],
              "scenarios": request.form.getlist("scenarios") or ["S0"], "indicateurs": request.form.getlist("indicateurs") or st["indicateurs"],
              "sujets": [l.strip() for l in request.form.get("sujets", "").splitlines() if l.strip()][:15]}
    if se:
        se.update(champs)
        E.enregistrer(e, f"Séance {se['id']} modifiée", auteur())
    else:
        se = dict(champs, id=E.prochain_id(e["seances"]), statut="preparee", notes="", accords="", desaccords="", compte_rendu_valide=False)
        e["seances"].append(se)
        E.enregistrer(e, f"Séance {se['id']} préparée ({st['titre']})", auteur())
    return redirect(url_for("animation", _anchor="seances"))


@app.route("/agora/animer/<int:sid>")
def animer(sid):
    """Interface de séance, pensée pour être projetée : six étapes."""
    e = etat()
    from moteur import animation as AN, qualitatif as QL
    se = next((s for s in e["seances"] if s["id"] == sid), None)
    if not se:
        abort(404)
    etape = request.args.get("etape", 1, type=int)
    etape = etape if 1 <= etape <= 6 else 1
    calc = service.calculer(D(), e)
    noms = {s["id"]: s["nom"] for s in e["scenarios"]}
    variantes = [s for s in e["scenarios"] if s.get("origine") == "agora" and s.get("seance") == sid]
    ids = [x for x in se.get("scenarios") or [] if x in calc["res"]] + [v["id"] for v in variantes if v["id"] in calc["res"]]
    ind = se.get("indicateurs") or AN.seance_type(se["type"])["indicateurs"]
    ctx = {"page": "seance", "espace": "agora", "e": e, "se": se, "AN": AN, "etape": etape, "calc": calc, "noms": noms, "ids": ids,
           "ind": ind, "st": AN.seance_type(se["type"]), "variantes": variantes, "plein_ecran": True,
           "participants": [c["libelle"] for c in D()["colleges"] if c["id"] in (se.get("participants") or [])]}
    if se.get("statut") == "preparee":
        se["statut"] = "en_cours"
        E.enregistrer(e, f"Séance {sid} ouverte", auteur())
    if etape == 1:
        ctx["territoire"] = next((x for x in GI.chiffres(0, D(), e, calc, g.ref) if x.get("id") == "territoire"), None)
    elif etape == 2:
        a = calc["actuel"]["esp"]
        ctx["chiffres"] = [("fr-icon-drop-line", "Eau prélevée par l'irrigation", a["preleve_agri"] / 1e6, "Mm³/an", 1),
                           ("fr-icon-money-euro-circle-line", "Valeur ajoutée agricole et des filières", (a["va"] + a["va_filieres"]) / 1e6, "M€/an", 1),
                           ("fr-icon-team-line", "Emplois agricoles et des filières", a["emplois_agri"] + a["emplois_filieres"], "emplois", 0),
                           ("fr-icon-error-warning-line", "Exploitations sous le seuil de revenu", a["nb_sous_seuil"], "", 0)]
        comp = next((x for x in GI.chiffres(2, D(), e, calc, g.ref) if x.get("id") == "comparaison"), None)
        ctx["comparaison"] = comp
        ref = e["reference"]
        lib = lambda liste, k: next((x["libelle"] for x in D()[liste] if x["id"] == ref.get(k)), ref.get(k))  # noqa: E731
        ctx["hypotheses"] = [("Climat", "TRACC, horizon 2050 (+2,7 °C en France)"), ("Prix agricoles", lib("marches", "marche")),
                             ("Énergie et intrants", lib("intrants", "intrants")), ("Adaptation spontanée des exploitations", lib("adaptations", "adaptation")),
                             ("Évolution du nombre d'exploitations", lib("structures", "structures")),
                             ("Taux d'actualisation", f"{calc['ctx']['taux_actualisation_collectif'] * 100:.1f} % (société), {calc['ctx']['taux_actualisation_prive'] * 100:.0f} % (exploitants)".replace(".", ","))]
        ctx["enjeux"] = e.get("enjeux") or []
    elif etape == 3:
        lab = [noms.get(i, i) for i in ids if i != "S0"]
        cartes = service.cartes(calc, e, "esp", ids)
        ctx["cartes"] = [c for c in cartes if c["id"] != "S0"]
        g_ = []
        for cle, lib_ in AN.INDICATEURS:
            if cle not in ind or cle == "milieux":
                continue
            vals = [next((l["delta"] for l in c["lignes"] if l["cle"] == cle), None) for c in ctx["cartes"]]
            if all(v is None for v in vals):
                continue
            unite = next((l["unite"] for c in ctx["cartes"] for l in c["lignes"] if l["cle"] == cle), "")
            g_.append({"titre": f"{lib_} ({unite})" if unite else lib_, "cfg": graphique("bar", lab, [{"label": lib_, "data": [round(v or 0, 2) for v in vals],
                       "backgroundColor": [couleur(c["id"], i) for i, c in enumerate(ctx["cartes"])]}], legende=False, ratio=1.5)})
        ctx["graphes"] = g_
        if "milieux" in ind:
            ctx["qualitatif"] = QL.grille(e, [c["id"] for c in ctx["cartes"]])
            ctx["QL"] = QL
    elif etape == 4:
        sc = request.args.get("scenario") or next((i for i in ids if i != "S0"), "S0")
        niveau = request.args.get("niveau", "type")
        ctx.update({"sc": sc, "niveau": niveau})
        if niveau == "sous_bassin":
            ctx["sbs"] = service.zoom_sous_bassins(calc, sc)
        elif niveau == "filiere":
            a_, b_ = calc["res"][sc]["annees"]["mediane"]["filieres"], calc["res"]["S0"]["annees"]["mediane"]["filieres"]
            ctx["filieres"] = [dict(a_[k], id=k, d_va=a_[k]["va"] - b_[k]["va"], d_volume=a_[k]["volume"] - b_[k]["volume"]) for k in a_]
        else:
            ctx["types"] = service.zoom_types(calc, sc)
            ctx["g_types"] = graphique("bar", [t["court"] for t in ctx["types"]],
                                       [{"label": "Écart de revenu par exploitation (€/an)", "data": [round(t["d_revenu"]) for t in ctx["types"]],
                                         "backgroundColor": ["#18753C" if t["d_revenu"] >= 0 else "#CE0500" for t in ctx["types"]]}],
                                       horizontal=True, legende=False, ratio=2.2)
    elif etape == 6:
        ctx["items"] = [x for x in AN.registre(e) if x.get("seance") == sid]
    return render_template("agora_animer.html", **ctx)


@app.post("/agora/animer/<int:sid>/note")
def animer_note(sid):
    """Enregistre en séance : une correction ou un désaccord sur le diagnostic, un élément du registre, les accords et désaccords."""
    e = etat()
    from moteur import animation as AN
    se = next((s for s in e["seances"] if s["id"] == sid), None)
    if not se:
        abort(404)
    etape = request.form.get("etape", 6, type=int)
    if "accords" in request.form or "desaccords" in request.form:
        se["accords"] = request.form.get("accords", "")[:3000]
        se["desaccords"] = request.form.get("desaccords", "")[:3000]
        E.enregistrer(e, f"Séance {sid} : accords et désaccords enregistrés", auteur())
    if request.form.get("description", "").strip():
        AN.ajouter(e, request.form.get("type", "question"), request.form["description"], origine=se["titre"],
                   argument=request.form.get("argument", ""), responsable=request.form.get("responsable", ""),
                   echeance=request.form.get("echeance", ""), seance=sid, date=se.get("date", ""))
        E.enregistrer(e, f"Séance {sid} : élément ajouté au registre", auteur())
    if request.form.get("terminer"):
        se["statut"] = "terminee"
        E.enregistrer(e, f"Séance {sid} terminée", auteur())
        return redirect(url_for("compte_rendu", sid=sid))
    return redirect(url_for("animer", sid=sid, etape=etape, _anchor="saisie"))


@app.route("/agora/seance/<int:sid>/compte-rendu", methods=["GET", "POST"])
def compte_rendu(sid):
    e = etat()
    from moteur import animation as AN
    se = next((s for s in e["seances"] if s["id"] == sid), None)
    if not se:
        abort(404)
    if request.method == "POST":
        se["compte_rendu_valide"] = bool(request.form.get("valider"))
        se["statut"] = "terminee"
        E.enregistrer(e, f"Compte rendu de la séance {sid} {'validé' if se['compte_rendu_valide'] else 'rouvert'}", auteur())
        return redirect(url_for("compte_rendu", sid=sid))
    noms = {s["id"]: s["nom"] for s in e["scenarios"]}
    variantes = [s for s in e["scenarios"] if s.get("origine") == "agora" and s.get("seance") == sid]
    cr = AN.compte_rendu(e, se, variantes, noms)
    lib_col = {c["id"]: c["libelle"] for c in D()["colleges"]}
    return render_template("agora_compte_rendu.html", page="seance", espace="agora", e=e, se=se, cr=cr, AN=AN, lib_col=lib_col,
                           st=AN.seance_type(se["type"]))


@app.route("/agora/seance")
@app.route("/agora/seance/<int:sid>")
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
    calc = service.calculer(D(), e)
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
                fiche = next((t for t in D()["types"] if t["id"] == ctx["tid"]), {})
                ctx["detail"]["recit"] = fiche.get("recit", "")
                ctx["detail"]["compte"] = financier.compte_type(ctx["detail"]["a"], fiche)
    elif onglet == "sujets":
        ctx["demarche"] = etape_demarche(e)
        ctx["hyps"] = {h["cle"]: h for h in D()["hypotheses"]}
    return render_template("agora_seance.html", **ctx)


@app.post("/api/variante")
def api_variante():
    e = etat()
    corps = request.get_json(force=True)
    sc = service.variante(D(), e, corps.get("base", "S1"), corps.get("reglages", {}))
    return jsonify(service.evaluer_variante(D(), e, sc))


@app.post("/agora/variante")
def enregistrer_variante():
    e = etat()
    reglages = json.loads(request.form.get("reglages") or "{}")
    base = request.form.get("base", "S1")
    sc = service.variante(D(), e, base, reglages)
    n = sum(1 for s in e["scenarios"] if s.get("origine") == "agora") + 1
    sc["id"] = f"V{n}"
    sc["nom"] = request.form.get("nom") or f"Variante {n} (de {base})"
    sc["description"] = request.form.get("description") or "Variante construite en séance, exploratoire tant que le bureau d'études ne l'a pas vérifiée."
    sc["origine"], sc["statut"], sc["parent"] = "agora", "exploratoire", base
    sc["seance"] = int(request.form.get("seance") or 0)
    e["scenarios"].append(sc)
    if lien_grist():
        _scenario_vers_grist(sc)
    E.enregistrer(e, f"Variante {sc['id']} enregistrée en séance")
    if request.form.get("retour"):
        return redirect(_suite_sure(request.form["retour"]))
    return redirect(url_for("seance", sid=sc["seance"], onglet="comparer") if sc["seance"] else url_for("scenarios"))


# ---------------------------------------------------------------------------------------------
# Circuit des scénarios : Animation construit, Grist enregistre, Analyse examine (décision du 07/12/2026)
# ---------------------------------------------------------------------------------------------
NATURES_SCENARIO = [("minimal", "Changement minimal", "ajustements à système constant (pilotage, matériel)"),
                    ("intermediaire", "Changement intermédiaire", "combinaison d'économies, d'évolution des cultures et d'un peu de stockage"),
                    ("maximal", "Changement maximal", "transformation profonde des systèmes ou des ressources")]


def _scenario_vers_grist(sc: dict) -> str:
    """Écrit un scénario dans Grist si le PTGE est ouvert depuis le référentiel. Renvoie un message pour l'écran."""
    lien = lien_grist()
    if not lien:
        return "Enregistré dans le registre de l'application (PTGE non ouvert depuis le référentiel Grist)."
    try:
        res = GC.ecrire_scenario(referentiel_grist(), lien["ptge_id"], sc, auteur(), lien["droits"],
                                 service._cle(D().get("hypotheses"), etat().get("valeurs")))
    except (GC.Refus, ErreurGrist, LookupError) as x:
        return f"Non enregistré dans Grist : {x}"
    sc["statut_grist"] = res["statut_validation"]
    return f"Enregistré dans Grist ({res['action'].lower()}, statut « {res['statut_validation']} », {res['n_leviers']} leviers)."


def _leviers_du_formulaire(f) -> dict:
    lev = {}
    for l in D()["leviers"]:
        if f.get(f"on_{l['id']}"):
            p = {}
            for k, v0 in l["parametres"].items():
                raw = f.get(f"{l['id']}__{k}")
                if isinstance(v0, list):   # cases à cocher (types raccordés à la retenue)
                    p[k] = f.getlist(f"{l['id']}__{k}")
                elif isinstance(v0, bool):
                    p[k] = bool(raw)
                elif isinstance(v0, str):   # choix dans une liste (matériel cible du levier efficience)
                    p[k] = raw or v0
                elif raw not in (None, ""):
                    x = float(raw.replace(",", ".").replace(" ", ""))
                    p[k] = x / 100.0 if k in ("adoption", "aide", "substitution") else x
            lev[l["id"]] = p
    return lev


def _familles_scenarios(e) -> list:
    """Scénarios rangés par provenance : référence, construits automatiquement, programme du PTGE (Grist), créés en atelier."""
    sc = service.scenarios_ordonnes(e)
    return [("Référence (statu quo)", "ce qui se passe sans PTGE : climat, volume prélevable réduit, adaptation spontanée",
             [s for s in sc if s["id"] == "S0"]),
            ("Construits automatiquement", "trois scénarios contrastés proposés par TERRITEAU",
             [s for s in sc if s["id"] != "S0" and s.get("origine") == "boussole" and not s.get("cree_atelier")]),
            ("Plan d'actions du PTGE", "programme adopté, lu dans les livrables puis dans Grist",
             [s for s in sc if s.get("origine") == "programme"]),
            ("Créés en atelier", "construits dans Animation, enregistrés dans Grist, examinés dans Analyse",
             [s for s in sc if s.get("origine") == "agora" or s.get("cree_atelier")])]


@app.route("/animation/scenario", methods=["GET", "POST"])
def construire_scenario():
    e = etat()
    if request.method == "POST":
        ids = [int(s["id"][1:]) for s in e["scenarios"] if s["id"][:1] == "S" and s["id"][1:].isdigit()]
        sid = request.form.get("id") or f"S{max(ids, default=0) + 1}"
        sc = next((s for s in e["scenarios"] if s["id"] == sid), None)
        if sc is not None and (sc["id"] == "S0" or sc.get("origine") == "programme"):
            return redirect(url_for("construire_scenario", message="La référence et le programme adopté ne se modifient pas ici."))
        base = request.form.get("base") or ""
        if sc is None:
            parent = next((s for s in e["scenarios"] if s["id"] == base), None)
            sc = {"id": sid, "origine": "agora", "cree_atelier": True, "leviers": {}}
            if parent and parent["id"] != "S0":
                sc["leviers"] = json.loads(json.dumps(parent.get("leviers") or {}))
                sc["parent"] = parent["id"]
            e["scenarios"].append(sc)
        sc["nom"] = request.form.get("nom") or sid
        sc["description"] = request.form.get("description", "")
        sc["nature"] = request.form.get("nature") or "intermediaire"
        sc["ajustement_vp_pct"] = float(request.form.get("ajustement_vp_pct") or 0)
        sc["statut"] = "propose"
        sc["seance"] = int(request.form.get("seance") or 0) or sc.get("seance")
        # modification : les leviers du formulaire font foi ; création : seulement si des leviers ont été cochés
        if request.form.get("leviers_saisis") and (request.form.get("id") or any(k.startswith("on_") for k in request.form)):
            sc["leviers"] = _leviers_du_formulaire(request.form)
        if request.form.get("leviers_saisis"):
            sc["actions_programme"] = request.form.getlist("actions_programme")
        msg = _scenario_vers_grist(sc)
        E.enregistrer(e, f"Scénario {sid} construit en Animation : {sc['nom']}", auteur())
        return redirect(url_for("construire_scenario", ouvert=sid, message=f"Scénario {sid} « {sc['nom']} » enregistré. {msg} "
                                "Il est maintenant disponible dans Analyse, partie 3 « Avec projet », pour examen."))
    calc = service.calculer(D(), e)
    return render_template("animation_scenario.html", page="construire_scenario", espace="agora", e=e, calc=calc,
                           familles=_familles_scenarios(e), leviers=D()["leviers"], natures=NATURES_SCENARIO,
                           ouvert=request.args.get("ouvert"), message=request.args.get("message"), grist=bool(lien_grist()),
                           seances=e.get("seances") or [])


@app.route("/analyse/scenario/<sid>")
def examen_scenario(sid):
    """Fiche d'examen d'un scénario : coûts et bénéfices, VAN, TRI, cas du guide, récupération des coûts."""
    e = etat()
    calc = service.calculer(D(), e)
    sc = next((s for s in e["scenarios"] if s["id"] == sid), None)
    if sc is None or sid not in calc["res"]:
        return redirect(url_for("phase", n=3))
    ctx = {"page": "examen_scenario", "espace": "boussole", "e": e, "calc": calc, "s": sc, "sid": sid,
           "message": request.args.get("message"), "grist": bool(lien_grist()), "examen": GI.examen(sid, D(), e, calc)}
    if sid != "S0":
        ctx["acteurs"] = service.acteurs(calc, sid)
        ctx["leviers_ce"] = S.cout_efficacite_leviers(calc["ctx"], sc, calc["res"]["S0"],
                                                      next(s for s in e["scenarios"] if s["id"] == "S0"))
        if request.args.get("risques"):
            ctx["risques"] = service.risques(D(), e, sid, monte_carlo=request.args.get("risques") == "mc")
        ctx["comptes"] = [(t["court"], financier.compte_resultat(calc["res"][sid]["annees"]["mediane"]["types"][tid],
                                                                 next(x for x in D()["types"] if x["id"] == tid), calc["ctx"]["part_ci_structure"]),
                           financier.compte_resultat(calc["res"]["S0"]["annees"]["mediane"]["types"][tid],
                                                     next(x for x in D()["types"] if x["id"] == tid), calc["ctx"]["part_ci_structure"]))
                          for tid, t in calc["res"][sid]["annees"]["mediane"]["types"].items()]
        ctx["g_chron"] = _graphique_chronique(ctx["examen"], calc["ctx"]) if ctx["examen"].get("chronique") else None
    return render_template("analyse_scenario.html", **ctx)


def _graphique_chronique(ex, c):
    ch = ex["chronique"]
    ev = ex["ev"]
    cum, s = [], 0.0
    for t, f in enumerate(ev["flux_net_eco"]):
        s += f / (1 + c["taux_actualisation_collectif"]) ** t
        cum.append(round(s / 1e6, 2))
    an = [ex["annee_zero"]] + ch["annees"][:len(ev["flux_net_eco"]) - 1]
    return graphique("bar", an, [
        {"type": "bar", "label": "Flux net économique de l'année (M€)", "data": [round(f / 1e6, 2) for f in ev["flux_net_eco"]],
         "backgroundColor": "#6a6af4"},
        {"type": "line", "label": "VAN cumulée (M€)", "data": cum, "borderColor": "#e1000f", "pointRadius": 0, "yAxisID": "y"}],
        titre_y="M€", ratio=2.8)


@app.post("/analyse/scenario/<sid>")
def examiner_scenario(sid):
    e = etat()
    sc = next((s for s in e["scenarios"] if s["id"] == sid), None)
    if sc is None:
        return redirect(url_for("phase", n=3))
    msgs = []
    if request.form.get("verifier") and sc.get("origine") != "programme" and sid != "S0":
        sc["statut"] = "verifie"
        msgs.append("Scénario marqué « vérifié ».")
        msgs.append(_scenario_vers_grist(sc))
        E.enregistrer(e, f"Scénario {sid} vérifié en Analyse", auteur())
    if request.form.get("resultats"):
        lien = lien_grist()
        if not lien:
            msgs.append("Résultats non enregistrés : le PTGE n'est pas ouvert depuis le référentiel Grist.")
        else:
            calc = service.calculer(D(), e)
            try:
                if sc.get("origine") != "programme" and sid != "S0":
                    _scenario_vers_grist(sc)
                res = GC.ecrire_resultats(referentiel_grist(), lien["ptge_id"], sid, GI.resultats_grist(sid, calc),
                                          calc["res"][sid]["horizon"], auteur(), lien["droits"],
                                          ident_simulation=service._cle(D().get("hypotheses"), e.get("valeurs"), e.get("reference"), sc),
                                          version_moteur=VERSION, version_donnees=service._cle(D().get("types")))
                msgs.append(f"{res['n']} résultats enregistrés dans Grist (table Resultats)."
                            + (f" Indicateurs absents du catalogue : {', '.join(res['ignores'])}." if res["ignores"] else ""))
            except (GC.Refus, ErreurGrist, LookupError) as x:
                msgs.append(f"Résultats non enregistrés dans Grist : {x}")
    return redirect(url_for("examen_scenario", sid=sid, message=" ".join(msgs) or None))


@app.post("/agora/contester")
def contester():
    e = etat()
    cle = request.form["cle"]
    e["contestations"].append({"id": E.prochain_id(e["contestations"]), "cle": cle, "auteur": request.form.get("auteur", ""),
                               "college": request.form.get("college", ""), "argument": request.form.get("argument", ""),
                               "valeur_proposee": request.form.get("valeur") or None, "source": request.form.get("source", ""),
                               "date": E.maintenant()[:10], "statut": "ouverte", "resolution": ""})
    e["hypotheses_registre"].setdefault(cle, {"etat": "contestee", "instance": "", "date": ""})["etat"] = "contestee"
    E.enregistrer(e, f"Hypothèse contestée : {cle}")
    return redirect(request.form.get("retour") or url_for("animation"))


@app.post("/agora/hypothese")
def statut_hypothese():
    e = etat()
    cle, etat_ = request.form["cle"], request.form["etat"]
    e["hypotheses_registre"][cle] = {"etat": etat_, "instance": request.form.get("instance", ""), "date": E.maintenant()[:10]}
    if etat_ == "validee":
        for c in e["contestations"]:
            if c["cle"] == cle and c["statut"] == "ouverte":
                c["statut"], c["resolution"] = "close", request.form.get("resolution") or "Hypothèse validée par l'instance"
    E.enregistrer(e, f"Hypothèse {cle} : {etat_}")
    return redirect(request.form.get("retour") or url_for("animation"))


@app.route("/api/controverse/<int:cid>")
def effet_controverse(cid):
    """Effet de la valeur contestée sur les résultats : les conclusions changent-elles ?"""
    e = etat()
    c = next((x for x in e["contestations"] if x["id"] == cid), None)
    if not c or c.get("valeur_proposee") in (None, ""):
        return jsonify({"disponible": False})
    calc = service.calculer(D(), e)
    e2 = json.loads(json.dumps(e))
    e2["valeurs"][c["cle"]] = float(c["valeur_proposee"])
    calc2 = service.calculer(D(), e2)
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


@app.route("/agora/repartition")
def repartition():
    e = etat()
    sid = request.args.get("scenario", "S0")
    annee = request.args.get("annee", "seche5")
    vol = request.args.get("volume", type=float)
    choix = request.args.getlist("regle") or ["historique", "besoins", "uniforme"]
    plancher = request.args.get("plancher", type=float)
    realloc = request.args.get("reallocation") == "1"
    base_comb = request.args.get("base_comb", "uniforme")
    regles = [{"base": b} for b in choix]
    if plancher:
        regles.append({"base": base_comb, "plancher": plancher / 100.0})
    if realloc:
        regles.append({"base": base_comb, "reallocation": True})
    rep = service.comparer_regles(D(), e, sid, annee, vol, regles)
    pts = [{"label": r["nom"], "data": [{"x": round(r["perte_totale"] / 1e6, 3), "y": round(r["equite"]["perte_max_pct"], 2)}],
            "backgroundColor": PALETTE[i % len(PALETTE)], "pointRadius": 9} for i, r in enumerate(rep["regles"])]
    g_arb = graphique("scatter", [], pts, ratio=1.15, extra={"scales": {
        "x": {"title": {"display": True, "text": "Perte totale de revenu (M€) – efficacité : plus c'est à gauche, mieux c'est"}},
        "y": {"title": {"display": True, "text": "Perte du type le plus touché (% du produit)"}}}})
    types = [t["court"] for t in rep["regles"][0]["types"]] if rep["regles"] else []
    g_types = graphique("bar", types, [{"label": r["nom"], "data": [round(t["perte_pct"], 1) for t in r["types"]],
                                        "backgroundColor": PALETTE[i % len(PALETTE)]} for i, r in enumerate(rep["regles"])],
                        titre_y="Perte de revenu (% du produit brut)", ratio=2.4)
    return render_template("agora_repartition.html", page="repartition", espace="agora", e=e, rep=rep, regles_def=D()["regles_repartition"],
                           choix=choix, plancher=plancher, realloc=realloc, base_comb=base_comb, sid=sid, annee=annee,
                           g_arb=g_arb, g_types=g_types, scenarios=service.scenarios_ordonnes(e))


@app.route("/agora/registre")
def registre():
    """Registre unique : questions ouvertes, hypothèses contestées, propositions, décisions, actions."""
    e = etat()
    from moteur import animation as AN
    filtre = request.args.get("type")
    items = [x for x in AN.registre(e) if not filtre or x["type"] == filtre]
    return render_template("agora_registre.html", page="registre", espace="agora", e=e, AN=AN, items=list(reversed(items)), filtre=filtre,
                           seances={s["id"]: s["titre"] for s in e["seances"]})


@app.post("/agora/registre")
def registre_ajout():
    e = etat()
    from moteur import animation as AN
    if request.form.get("type") == "decision":      # une décision ne se saisit pas directement : validation d'une proposition
        return redirect(url_for("registre", message="decision"))
    if request.form.get("description", "").strip():
        AN.ajouter(e, request.form.get("type", "question"), request.form["description"], origine=request.form.get("origine", ""),
                   argument=request.form.get("argument", ""), responsable=request.form.get("responsable", ""),
                   echeance=request.form.get("echeance", ""), date=E.maintenant()[:10])
        E.enregistrer(e, "Registre : élément ajouté", auteur())
    return redirect(url_for("registre"))


@app.post("/agora/registre/<int:rid>")
def registre_maj(rid):
    e = etat()
    from moteur import animation as AN
    x = next((r for r in AN.registre(e) if r["id"] == rid), None)
    if not x:
        abort(404)
    if request.form.get("valider_instance"):
        d = AN.valider_en_instance(e, rid, request.form.get("instance", ""), request.form.get("date") or E.maintenant()[:10],
                                   request.form.get("libelle_decision", ""))
        if d:
            E.enregistrer(e, f"Registre : élément {rid} validé par {d['origine']} (décision {d['id']})", auteur())
        return redirect(url_for("registre", _anchor=f"r-{rid}"))
    statut = request.form.get("statut")
    if statut in AN.TYPES_REGISTRE[x["type"]][1] and statut != "Retenue par l'instance":
        x["statut"] = statut
    for k in ("responsable", "echeance"):
        if k in request.form:
            x[k] = request.form[k].strip()[:120]
    E.enregistrer(e, f"Registre : élément {rid} mis à jour", auteur())
    return redirect(url_for("registre", _anchor=f"r-{rid}"))


@app.post("/agora/proposition")
def proposition():
    e = etat()
    e["propositions"].append({"id": E.prochain_id(e["propositions"]), "titre": request.form["titre"],
                              "porteur": request.form.get("porteur", ""), "echeance": request.form.get("echeance", ""),
                              "conditions": request.form.get("conditions", ""), "statut": request.form.get("statut", "proposition"),
                              "scenario": request.form.get("scenario", ""), "seance": int(request.form.get("seance") or 0),
                              "date": E.maintenant()[:10]})
    E.enregistrer(e, f"Proposition ajoutée : {request.form['titre']}")
    return redirect(request.form.get("retour") or url_for("registre"))


@app.post("/agora/proposition/<int:pid>")
def maj_proposition(pid):
    e = etat()
    p = next((x for x in e["propositions"] if x["id"] == pid), None)
    if p:
        p["statut"] = request.form.get("statut", p["statut"])
        E.enregistrer(e, f"Proposition {pid} : {p['statut']}")
    return redirect(url_for("registre"))


@app.post("/agora/enjeu")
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


@app.route("/agora/seance/<int:sid>/synthese", methods=["GET", "POST"])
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
    calc = service.calculer(D(), e)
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
    """Ancien tableau de bord de l'Analyse, masqué (refonte du 08/12/2026) : redirigé vers 0. Cadrage ; ?ancienne=1 le rouvre."""
    if not request.args.get("ancienne"):
        return redirect(url_for("phase", n=0))
    e = etat()
    hyp = D()["hypotheses"]
    stats = {}
    for h in hyp:
        st = e.get("statuts_valeurs", {}).get(h["cle"], h["statut"])
        stats[st] = stats.get(st, 0) + 1
    return render_template("boussole_projet.html", page="projet", espace="boussole", e=e, stats=stats, n_hyp=len(hyp),
                           manques=accueil_mod.a_completer(D(), g.ref))


LIBELLES_DONNEES = {"capex_expl": "investissement par exploitation (€)", "capex_ha": "investissement (€/ha)", "capex_m3": "investissement (€/m³)",
                    "capex_total": "investissement total (€)", "om_ha": "entretien (€/ha/an)", "om_m3": "fonctionnement (€/m³)",
                    "duree": "durée de vie (ans)", "reduction_v95": "réduction du besoin (part)", "efficience_cible": "efficience cible",
                    "baisse_ymax": "baisse du rendement maximal (part)", "hausse_y0": "hausse du rendement en sec (part)",
                    "adoption": "adoption (part)", "aide": "taux d'aide (part)", "deploiement": "déploiement (ans)", "volume_mm3": "volume (Mm³)",
                    "tarif_m3": "tarif (€/m³)", "substitution": "part substituée", "surcout_m3": "surcoût (€/m³)"}


def _nombre(txt):
    return float(str(txt).replace(" ", "").replace(" ", "").replace(",", "."))


@app.route("/analyse/donnees")
def donnees():
    return render_template("boussole_donnees.html", page="donnees", espace="boussole", e=etat(), formulaires=formulaires(),
                           message=request.args.get("message"), erreurs=request.args.getlist("erreur"))


@app.post("/analyse/referentiel")
def maj_referentiel():
    e = etat()
    r = e.setdefault("referentiel", {})
    for k in ("structure_porteuse", "date_typologie", "statut_typologie"):
        if k in request.form:
            r[k] = request.form[k].strip()
    for k in ("ougc", "masses_eau"):
        if k in request.form:
            r[k] = [x.strip() for x in request.form[k].split(";") if x.strip()]
    E.enregistrer(e, "Référentiel du PTGE modifié")
    return redirect(url_for("donnees", message="Référentiel enregistré."))


def _appliquer_ligne(e, cle, valeur, statut, source):
    """Une donnée importée ou saisie : hypothèse (clé du registre des hypothèses) ou levier (levier.<id>.<bloc>.<clé>)."""
    if cle.startswith("levier."):
        _, lid, bloc, k = cle.split(".", 3)
        lev = next((l for l in D()["leviers"] if l["id"] == lid), None)
        if lev is None or bloc not in ("couts", "effet", "parametres") or k not in (lev.get(bloc) or {}):
            raise ValueError(f"levier ou donnée inconnue : {cle}")
        x = e.setdefault("leviers_locaux", {}).setdefault(lid, {})
        x.setdefault(bloc, {})[k] = _nombre(valeur)
        x["statut"], x["source"] = statut or "locale", source
    else:
        if not any(h["cle"] == cle for h in D()["hypotheses"]):
            raise ValueError(f"hypothèse inconnue : {cle}")
        e["valeurs"][cle] = _nombre(valeur)
        e.setdefault("statuts_valeurs", {})[cle] = statut or "locale"
        e.setdefault("sources_valeurs", {})[cle] = source


@app.post("/analyse/importer")
def importer():
    e = etat()
    f = request.files.get("fichier")
    if not f:
        return redirect(url_for("donnees", message="Aucun fichier."))
    texte = f.read().decode("utf-8-sig", errors="replace")
    ok, erreurs = 0, []
    for i, l in enumerate(csv.DictReader(io.StringIO(texte), delimiter=";"), start=2):
        try:
            if not (l.get("cle") or "").strip() or (l.get("valeur") or "").strip() == "":
                continue
            _appliquer_ligne(e, l["cle"].strip(), l["valeur"], (l.get("statut") or "").strip(), (l.get("source") or "").strip())
            ok += 1
        except (ValueError, KeyError) as x:
            erreurs.append(f"ligne {i} : {x}")
    if ok:
        E.enregistrer(e, f"Import de {ok} données ({f.filename})")
    return redirect(url_for("donnees", message=f"{ok} données importées, {len(erreurs)} lignes refusées.", erreur=erreurs[:20]))


@app.route("/analyse/modele_import.csv")
def modele_import():
    """Modèle d'import prérempli avec les valeurs en vigueur (hypothèses et leviers)."""
    e = etat()
    out = io.StringIO()
    w = csv.writer(out, delimiter=";")
    w.writerow(["cle", "valeur", "statut", "source", "libelle"])
    for h in D()["hypotheses"]:
        if isinstance(h.get("valeur"), (int, float)):
            w.writerow([h["cle"], e["valeurs"].get(h["cle"], h["valeur"]), e.get("statuts_valeurs", {}).get(h["cle"], h["statut"]),
                        e.get("sources_valeurs", {}).get(h["cle"], h.get("source", "")), h["libelle"]])
    for l in D()["leviers"]:
        for bloc in ("couts", "effet", "parametres"):
            for k, v in (l.get(bloc) or {}).items():
                if isinstance(v, (int, float)) and not isinstance(v, bool):
                    w.writerow([f"levier.{l['id']}.{bloc}.{k}", v, l.get("statut", ""), l.get("source", ""),
                                f"{l['libelle']} – {LIBELLES_DONNEES.get(k, k)}"])
    return send_file(io.BytesIO(out.getvalue().encode("utf-8-sig")), as_attachment=True, mimetype="text/csv",
                     download_name=f"territeau_{D().get('id')}_donnees.csv")


@app.route("/analyse/leviers")
def leviers():
    e = etat()
    brut = donnees_brutes((D().get("_grist") or {}).get("jeu") or D().get("id"))
    origine = {l["id"]: {b: l.get(b) or {} for b in ("couts", "effet", "parametres")} for l in brut["leviers"]}
    return render_template("boussole_leviers.html", page="leviers", espace="boussole", e=e, leviers=D()["leviers"],
                           locaux=e.get("leviers_locaux", {}), origine=origine, LIBELLES=LIBELLES_DONNEES,
                           ouvert=request.args.get("ouvert"), message=request.args.get("message"))


@app.post("/analyse/levier")
def maj_levier():
    e = etat()
    lid = request.form["id"]
    lien = lien_grist()
    if lien:
        if request.form.get("retablir"):
            return redirect(url_for("leviers", ouvert=lid, message="Dans le référentiel, une valeur locale ne s'efface pas : "
                                    "la personne habilitée à valider la passe à « obsolète » dans Grist."))
        st, src = request.form.get("statut", "locale"), request.form.get("source", "")
        lev = next(l for l in D()["leviers"] if l["id"] == lid)
        try:
            jetons_form = json.loads(request.form.get("jetons") or "{}")
        except ValueError:
            jetons_form = {}
        faits, conflits = [], []
        for cle, val in request.form.items():
            if "__" not in cle or not val.strip():
                continue
            bloc, k = cle.split("__", 1)
            v = _nombre(val)
            if (lev.get(bloc) or {}).get(k) == v:
                continue                 # inchangée : rien à écrire
            cj = f"lev:{lid}.{bloc}.{k}"
            try:
                res = GC.ecrire_levier(referentiel_grist(), lien["ptge_id"], lid, bloc, k, v, STATUT_GRIST.get(st, "locale"), src, auteur(),
                                       # jeton de la page affichée (ligne absente si elle n'existait pas à l'affichage)
                                       jetons_form.get(cj, "absente") if "jetons" in request.form
                                       else D()["_grist"]["jetons"].get(cj, "absente"), lien["droits"])
            except (GC.Refus, ErreurGrist, LookupError) as x:
                return redirect(url_for("leviers", ouvert=lid, message=f"Non enregistré dans Grist : {x}"))
            if res["statut"] == "conflit":
                conflits.append(f"{LIBELLES_DONNEES.get(k, k)} (valeur actuelle dans Grist : {res['actuelle']}, par {res['auteur'] or 'inconnu'})")
                continue
            _apres_ecriture_grist(cj, res, levier=(lid, bloc, k, v), statut=st, source=src)
            x = e.setdefault("leviers_locaux", {}).setdefault(lid, {})
            x.setdefault(bloc, {})[k] = v
            x["statut"], x["source"] = st, src
            faits.append(f"{LIBELLES_DONNEES.get(k, k)} = {v}")
        if faits:
            E.enregistrer(e, f"Levier {lid} enregistré dans Grist : " + ", ".join(faits), auteur())
        msg = (f"Enregistré dans Grist : {', '.join(faits)}." if faits else "Aucune valeur modifiée.")
        if conflits:
            msg += " Conflit, non enregistré (valeur modifiée par ailleurs depuis l'ouverture) : " + " ; ".join(conflits) + ". Rechargez la page."
        return redirect(url_for("leviers", ouvert=lid, message=msg))
    if request.form.get("retablir"):
        e.get("leviers_locaux", {}).pop(lid, None)
        E.enregistrer(e, f"Levier {lid} : valeurs d'origine rétablies")
        return redirect(url_for("leviers", ouvert=lid))
    x = {"statut": request.form.get("statut", "locale"), "source": request.form.get("source", "")}
    for cle, val in request.form.items():
        if "__" in cle and val.strip():
            bloc, k = cle.split("__", 1)
            x.setdefault(bloc, {})[k] = _nombre(val)
    if any(b in x for b in ("couts", "effet", "parametres")):
        e.setdefault("leviers_locaux", {})[lid] = x
    else:
        e.get("leviers_locaux", {}).pop(lid, None)
    E.enregistrer(e, f"Données locales du levier {lid}")
    return redirect(url_for("leviers", ouvert=lid))


@app.route("/analyse/diagnostic")
def diagnostic():
    e = etat()
    calc = service.calculer(D(), e)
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
        if (next(x for x in D()["types"] if x["id"] == k)["annuites"] / max(t["ebe"], 1)) > 0.45:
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
    if not request.args.get("ancienne"):   # masquée : la carte est dans 1. Année zéro
        return redirect(url_for("phase", n=1) + "#t-carte")
    cc = contexte_carte()
    if cc is None:
        return render_template("base.html", page="carte", espace="boussole",
                               erreur=f"Pas encore de cartographie pour le PTGE {g.ref['nom']} : importez le périmètre dans « Données et territoire ».")
    return render_template("boussole_carte.html", page="carte", espace="boussole", **cc)


def contexte_carte():
    """Données de la carte du territoire (périmètre Sandre, communes, RPG, RA 2020, besoins) ; None sans cartographie."""
    if not os.path.isfile(os.path.join(PERIMETRES, D().get("id", "gabarit") + ".geojson")):
        return None
    conf = perimetre_conf(D().get("id"))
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
    return dict(conf=conf, sbs=sbs, per=per, nb=nb, rpg_fichier=rpg_fichier, rpg_sb=rpg_sb, irr=irr,
                irr_fichier=irr_fichier if irr else None, bes=bes, bes_fichier=bes_fichier if bes else None)


@app.route("/donnees/perimetre/<fichier>")
def perimetre_geojson(fichier):
    """Fichiers cartographiques servis à la page carte (périmètres, agrégats RPG)."""
    if os.path.basename(fichier) != fichier:
        abort(404)
    if fichier.startswith("PTGE") and fichier.endswith(".geojson"):   # contours Gest'eau (outils/perimetres_gesteau.py)
        dossier, mime = os.path.join(PERIMETRES, "gesteau"), "application/geo+json"
    elif fichier.endswith(".geojson"):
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
    if not request.args.get("ancienne"):   # masquée : les fiches des types sont dans 1. Année zéro
        return redirect(url_for("phase", n=1) + "#t-types")
    e = etat()
    calc = service.calculer(D(), e)
    return render_template("boussole_typologie.html", page="typologie", espace="boussole", e=e, types=D()["types"],
                           act=calc["actuel"]["annees"]["mediane"]["types"], cultures=D()["cultures"])


@app.route("/analyse/hypotheses")
def hypotheses():
    if not request.args.get("ancienne"):   # masquée : hypothèses, trajectoires et courbes sont dans 2. Sans projet
        m = request.args.get("message")
        return redirect(url_for("phase", n=2, message=m) if m else url_for("phase", n=2))
    e = etat()
    return render_template("boussole_hypotheses.html", page="hypotheses", espace="boussole", e=e, hyp=D()["hypotheses"], cadres=S.CADRES,
                           data=D(), g_traj=graphe_trajectoires(e), cultures=D()["cultures"], message=request.args.get("message"))


def graphe_trajectoires(e):
    """Valeur ajoutée de la référence sans projet selon les trois trajectoires climatiques (2025 à 2050)."""
    yrs = [2025, 2030, 2040, 2050]
    traj = []
    for i, (cid, lib) in enumerate((("limite", "Réchauffement limité"), ("central", "Trajectoire centrale"), ("stress", "Stress climatique"))):
        vals = []
        for y in yrs:
            ctx = S.contexte(D(), e.get("valeurs"), dict(e["reference"], climat=cid))
            r = S.simuler(ctx, {"id": "S0", "leviers": {}}, horizon=str(y))
            vals.append(round((r["esp"]["va"] + r["esp"]["va_filieres"]) / 1e6, 2))
        traj.append({"label": lib, "data": vals, "borderColor": PALETTE[i], "backgroundColor": PALETTE[i], "tension": 0.2,
                     "borderDash": [] if cid == e["reference"]["climat"] else [6, 4]})
    return graphique("line", [str(y) for y in yrs], traj, titre_y="VA agriculture + filières (M€/an)", ratio=1.7)


STATUT_GRIST = {"observee": "observée", "locale": "locale", "regionale": "régionale", "nationale": "nationale",
                "estimation": "estimation", "manquante": "manquante"}


def _apres_ecriture_grist(cle_jeton: str, res: dict, valeurs: dict = None, levier: tuple = None, statut="locale", source=""):
    """Met à jour le cache du PTGE ouvert après une écriture réussie (sans relire tout Grist)."""
    gr = D()["_grist"]
    gr["jetons"][cle_jeton] = res["jeton"]
    gr["provenance"][cle_jeton] = {"origine": "Grist (valeur locale)", "statut": res["statut_validation"], "version": res["version"],
                                   "auteur": auteur()}
    if valeurs is not None:
        gr["valeurs"][cle_jeton[4:]] = valeurs
    if levier:
        lid, bloc, k, v = levier
        x = gr["leviers_locaux"].setdefault(lid, {})
        x.setdefault(bloc, {})[k] = v
        x["statut"], x["source"] = statut, source


@app.post("/analyse/hypotheses")
def maj_hypothese():
    e = etat()
    suite = request.form.get("suite")
    page = (lambda **kw: _suite_sure(suite) + ("?message=" + quote(kw["message"]) if kw.get("message") else "")) if suite else (lambda **kw: url_for("phase", n=2, **kw))
    cle = request.form["cle"]
    lien = lien_grist()
    if lien:
        retour = page() + "#h-" + cle.replace(".", "-")
        if request.form.get("retablir"):
            return redirect(page(message="Dans le référentiel, une valeur locale ne s'efface pas : la personne "
                                    "habilitée à valider la passe à « obsolète » dans Grist, et la référence s'applique de nouveau.") + "#h-" + cle.replace(".", "-"))
        v = float(request.form["valeur"].replace(",", ".").replace(" ", ""))
        st, src = request.form.get("statut", "locale"), request.form.get("source", "")
        h = next((x for x in D()["hypotheses"] if x["cle"] == cle), {})
        try:
            res = GC.ecrire_hypothese(referentiel_grist(), lien["ptge_id"], cle, v, STATUT_GRIST.get(st, "locale"), src, auteur(),
                                      request.form.get("jeton") or D()["_grist"]["jetons"].get("hyp:" + cle), lien["droits"], h.get("unite", ""))
        except (GC.Refus, ErreurGrist) as x:
            return redirect(page(message=f"Non enregistré dans Grist : {x}") + "#h-" + cle.replace(".", "-"))
        if res["statut"] == "conflit":
            return redirect(page(message=(
                f"Conflit : cette valeur a été modifiée par ailleurs depuis l'ouverture de la page (valeur actuelle dans Grist : "
                f"{res['actuelle']}, par {res['auteur'] or 'inconnu'}, statut {res['statut_validation'] or '–'}). Votre saisie ({v}) "
                "n'a pas été enregistrée : rechargez la page, vérifiez, puis saisissez de nouveau si besoin.")) + "#h-" + cle.replace(".", "-"))
        _apres_ecriture_grist("hyp:" + cle, res, {"valeur": v, "statut": st, "source": src})
        e["valeurs"][cle] = v
        e.setdefault("statuts_valeurs", {})[cle] = st
        e.setdefault("sources_valeurs", {})[cle] = src
        E.enregistrer(e, f"Valeur locale enregistrée dans Grist : {cle} = {v} ({res['action']})", auteur())
        return redirect(page(message=f"Enregistré dans Grist : {res['action']}, statut « {res['statut_validation']} ».") + "#h-" + cle.replace(".", "-"))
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
    return redirect(page() + "#h-" + cle.replace(".", "-"))


@app.post("/analyse/reference")
def maj_reference():
    e = etat()
    for k in ("climat", "marche", "intrants", "adaptation", "structures", "horizon", "regle", "cadre", "allocation"):
        if request.form.get(k):
            e["reference"][k] = request.form[k]
    E.enregistrer(e, "Paramètres de la référence modifiés")
    return redirect(_suite_sure(request.form["suite"]) if request.form.get("suite") else url_for("phase", n=2))


@app.route("/analyse/scenarios")
def scenarios():
    e = etat()
    calc = service.calculer(D(), e)
    return render_template("boussole_scenarios.html", page="scenarios", espace="boussole", e=e, leviers=D()["leviers"],
                           scenarios=service.scenarios_ordonnes(e), calc=calc, edit=request.args.get("edit"))


@app.post("/analyse/scenario")
def maj_scenario():
    e = etat()
    sid = request.form.get("id") or f"S{E.prochain_id([{'id': int(s['id'][1:])} for s in e['scenarios'] if s['id'][1:].isdigit()])}"
    sc = next((s for s in e["scenarios"] if s["id"] == sid), None)
    if sc and sc.get("origine") == "programme":   # donnée du PTGE (livrable → Grist) : se corrige dans Grist
        return redirect(url_for("scenarios"))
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
    for l in D()["leviers"]:
        if request.form.get(f"on_{l['id']}"):
            p = {}
            for k, v0 in l["parametres"].items():
                raw = request.form.get(f"{l['id']}__{k}")
                if isinstance(v0, list):
                    p[k] = request.form.getlist(f"{l['id']}__{k}")
                elif isinstance(v0, bool):
                    p[k] = bool(raw)
                elif isinstance(v0, str):
                    p[k] = raw or v0
                elif raw not in (None, ""):
                    x = float(raw.replace(",", "."))
                    p[k] = x / 100.0 if k in ("adoption", "aide", "substitution") else x
            lev[l["id"]] = p
    if sid != "S0":
        sc["leviers"] = lev
        sc["actions_programme"] = request.form.getlist("actions_programme")
        if lien_grist():
            _scenario_vers_grist(sc)
    E.enregistrer(e, f"Scénario {sid} enregistré")
    return redirect(url_for("scenarios"))


@app.route("/analyse/analyses")
def analyses():
    e = etat()
    calc = service.calculer(D(), e)
    onglet = request.args.get("onglet", "hydrologie")
    if onglet == "amc":   # le multicritère est dans la partie 5 « Autres effets » (chapitre 4 du guide)
        return redirect(url_for("phase", n=5) + "#t-matrice")
    ids = [s["id"] for s in service.scenarios_ordonnes(e) if s["id"] in calc["res"]]
    sc = request.args.get("scenario") or (ids[1] if len(ids) > 1 else "S0")
    ctx = {"page": "analyses", "espace": "boussole", "e": e, "calc": calc, "onglet": onglet, "ids": ids, "sc": sc,
           "noms": {s["id"]: s["nom"] for s in e["scenarios"]}}
    if onglet == "hydrologie":
        ctx["hydro"] = service.tableau_hydrologie(calc, ids)
        pn = [h for h in ctx["hydro"] if h["deficit"] is not None]
        if pn:
            ctx["g_deficit"] = graphique("bar", [h["id"] for h in pn], [{"label": "Déficit à l'étiage (Mm³, 1 année sur 5)",
                                         "data": [round(h["deficit"], 1) for h in pn],
                                         "backgroundColor": [couleur(h["id"], i) for i, h in enumerate(pn)]}], legende=False, ratio=2.6)
    elif onglet == "exploitations":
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
        ctx["colleges"] = D()["colleges"]
    elif onglet == "sensibilite":
        if sc != "S0":
            sens = S.sensibilite(D(), e.get("valeurs"), e["reference"], next(s for s in e["scenarios"] if s["id"] == sc))
            ctx["sens"] = sens
            ctx["g_sens"] = graphique("bar", [x["parametre"] for x in sens], [
                {"label": "Hypothèse basse", "data": [round((x["bas"] - x["centre"]) / 1e6, 2) for x in sens], "backgroundColor": "#CE614A"},
                {"label": "Hypothèse haute", "data": [round((x["haut"] - x["centre"]) / 1e6, 2) for x in sens], "backgroundColor": "#000091"}],
                horizontal=True, ratio=2.0)
            ctx["prix"] = service.sensibilite_prix(D(), e, sc)
        ctx["croise"] = service.croisement_climat(D(), e)
    return render_template("boussole_analyses.html", **ctx)


@app.post("/analyse/cadrage")
def maj_cadrage():
    """Année zéro (paramétrable par PTGE) et coût de l'étude économique (proportionnalité, guide p. 40-41)."""
    e = etat()
    az = request.form.get("annee_zero", "").strip()
    if az.isdigit() and 2020 <= int(az) <= 2045:
        e["reference"]["annee_zero"] = int(az)
    ce = request.form.get("cout_etude", "").replace(" ", "").replace(",", ".")
    e["cout_etude"] = float(ce) if ce else None
    E.enregistrer(e, f"Cadrage : année zéro {e['reference'].get('annee_zero', S.ANNEE_DEBUT_ANALYSE)}, coût de l'étude {e['cout_etude'] or 'non renseigné'}", auteur())
    return redirect(url_for("phase", n=0))


@app.post("/analyse/financeurs")
def maj_financeurs():
    """Financeurs associés à la démarche (cadrage), saisis par l'animateur : dans Grist si le PTGE y est relié, sinon dans l'état."""
    rid = request.form.get("retirer", "")
    nom = request.form.get("nom", "").strip()[:120]
    x = {"nom": nom, "type": request.form.get("type", "")[:80], "dispositif": request.form.get("dispositif", "").strip()[:160],
         "source": request.form.get("source", "").strip()[:200]}
    if rid.startswith("g") and rid[1:].isdigit():
        ecrire_grist_ptge("Financeurs_PTGE", retirer=int(rid[1:]))
    elif nom and ecrire_grist_ptge("Financeurs_PTGE", ajout={"Nom": x["nom"], "Categorie": x["type"], "Dispositif": x["dispositif"],
                                                               "Source_detail": x["source"], "Statut_donnee": "locale"}):
        pass
    else:
        e = etat()
        fin = list(e.get("financeurs") or [])
        if not fin:   # première saisie : on part de la liste affichée (préremplissage)
            fin = [{k: f.get(k) for k in ("nom", "type", "dispositif", "source")} for f in GI.financeurs_ptge(D(), e, grist=[])
                   if f.get("origine") == "analyse économique"]
        if rid.isdigit() and int(rid) < len(fin):
            y = fin.pop(int(rid))
            e["financeurs"] = fin
            E.enregistrer(e, f"Financeur retiré : {y.get('nom')}", auteur())
        elif nom:
            fin.append(dict(x, origine="saisi"))
            e["financeurs"] = fin
            E.enregistrer(e, f"Financeur ajouté : {nom}", auteur())
    return redirect(url_for("phase", n=0, _anchor="d-financeurs"))


@app.post("/analyse/filieres")
def maj_filieres():
    """Filières décrites (partie 1, année zéro), saisies par l'animateur : dans Grist si le PTGE y est relié, sinon dans l'état."""
    rid = request.form.get("retirer", "")
    lib = request.form.get("libelle", "").strip()[:120]
    x = {"libelle": lib, "cultures": request.form.get("cultures", "").strip()[:160], "operateurs": request.form.get("operateurs", "").strip()[:200],
         "lien_eau": request.form.get("lien_eau", ""), "source": request.form.get("source", "").strip()[:200]}
    if rid.startswith("g") and rid[1:].isdigit():
        ecrire_grist_ptge("Filieres", retirer=int(rid[1:]))
    elif lib and ecrire_grist_ptge("Filieres", ajout={"Code": "d_" + secrets.token_hex(3), "Libelle": lib, "Niveau": "décrite",
                                                        "Productions": x["cultures"], "Operateurs": x["operateurs"], "Lien_eau": x["lien_eau"],
                                                        "Source_detail": x["source"], "Statut_donnee": "locale"}):
        pass
    else:
        e = etat()
        fil = list(e.get("filieres_saisies") or [])
        if not fil:   # première saisie : on part des filières préremplies
            fil = [{k: f.get(k) for k in ("libelle", "cultures", "operateurs", "lien_eau", "source")}
                   for f in GI.filieres_ptge(D(), e, grist=[]) if f.get("origine") == "analyse économique"]
        if rid.isdigit() and int(rid) < len(fil):
            y = fil.pop(int(rid))
            e["filieres_saisies"] = fil
            E.enregistrer(e, f"Filière retirée : {y.get('libelle')}", auteur())
        elif lib:
            fil.append(x)
            e["filieres_saisies"] = fil
            E.enregistrer(e, f"Filière ajoutée : {lib}", auteur())
    return redirect(url_for("phase", n=1, _anchor="filieres"))


@app.post("/analyse/poids-copil")
def maj_poids_copil():
    e = etat()
    if request.form.get("effacer"):
        e.pop("poids_copil", None)
    else:
        p = {}
        for cid, *_ in CRITERES:
            v = request.form.get(cid, "").replace(",", ".").strip()
            if v:
                p[cid] = float(v)
        e["poids_copil"] = p or None
    E.enregistrer(e, "Pondération multicritère du COPIL enregistrée", auteur())
    return redirect(url_for("phase", n=5))


@app.post("/analyse/effets-qualitatifs")
def maj_effets_qualitatifs():
    """Appréciation qualitative d'un scénario sur un enjeu non marchand (−2 à +2) et sa justification."""
    if not connecte():
        abort(403)
    e = etat()
    sid, eid = request.form.get("scenario", ""), request.form.get("enjeu", "")
    d = e.setdefault("effets_qualitatifs", {}).setdefault(sid, {})
    if request.form.get("effacer"):
        d.pop(eid, None)
    else:
        try:
            note = max(-2, min(2, int(request.form.get("note", "0"))))
        except ValueError:
            note = 0
        d[eid] = {"note": note, "justif": request.form.get("justif", "").strip(), "auteur": auteur(), "date": E.maintenant()[:10]}
    E.enregistrer(e, f"Effet qualitatif {sid} / {eid} mis à jour", auteur())
    return redirect(url_for("phase", n=5) + "#t-qualitatif")


@app.post("/analyse/actions-ecartees")
def action_ecartee():
    e = etat()
    e.setdefault("actions_ecartees", []).append({"action": request.form.get("action", "").strip(), "motif": request.form.get("motif", "").strip(),
                                                 "date": E.maintenant()[:10], "auteur": auteur()})
    E.enregistrer(e, f"Action écartée : {request.form.get('action', '')}", auteur())
    return redirect(url_for("phase", n=6))


@app.route("/analyse/guide/<int:n>")
def phase(n):
    """Sous-onglet de l'analyse calqué sur une partie du guide INRAE 2019 : ce que demande le guide, chiffres du PTGE, à compléter."""
    if n not in range(len(GI.PHASES)):
        return redirect(url_for("phase", n=0))
    e = etat()
    calc = service.calculer(D(), e)
    ctx = {"page": "phase", "espace": "boussole", "e": e, "calc": calc, "phase_num": n, "ph": GI.PHASES[n],
           "groupes": GI.chiffres(n, D(), e, calc, g.ref), "manques": GI.a_completer(n, D(), e, calc, g.ref), "CRITERES": CRITERES,
        "message": request.args.get("message")}
    if n == 0:
        ctx["livrables"] = sorted(livrables_courants(), key=lambda x: x.get("type") != "analyse économique et financière")
    if n == 1:
        ctx["carte"] = contexte_carte()
        ctx["types"] = D()["types"]
        ctx["act_types"] = calc["actuel"]["annees"]["mediane"]["types"]
        ctx["cultures"] = D()["cultures"]
        ctx["SRC_TYPE"] = GI.SOURCES_TYPE
        vb = next((x for x in ctx["groupes"] if x.get("id") == "volumes_bnpe"), {})
        ch = vb.get("chronique")
        from moteur import reconciliation as RC
        ctx["reconc"] = RC.tableau(D(), calc)
        ctx["g_reconc"] = []
        if ctx["reconc"]:
            r6 = lambda v: round(v / 1e6, 2) if v is not None else None  # noqa: E731
            for l in ctx["reconc"]["lignes"] + [dict(ctx["reconc"]["total"], nom="Périmètre du PTGE")]:
                dcl = l.get("declare") or {}
                ctx["g_reconc"].append((l["nom"], graphique("bar", ["Basse", "Médiane", "Haute"], [
                    {"label": "Déclaré (BNPE)", "data": [r6(dcl.get("basse")), r6(dcl.get("moyenne")), r6(dcl.get("haute"))], "backgroundColor": "#9A9AFF"},
                    {"label": "Simulé (TERRITEAU)", "data": [None, r6(l["simule_median"]), r6(l["simule_sec10"])], "backgroundColor": "#000091"}],
                    titre_y="Mm³/an", ratio=1.6)))
        from moteur import elevage as EL
        ctx["elevage"] = {h: EL.eau_elevage(D(), calc["ctx"]["hyp"], h) for h in ("2025", e["reference"]["horizon"])}
        ctx["g_bnpe"] = graphique("bar", ch["annees"], [{"label": "Déclaré (BNPE)", "data": [round(v, 1) for v in ch["valeurs"]],
                                  "backgroundColor": "#000091"}], titre_y="Mm³ prélevés pour l'irrigation", legende=False, ratio=2.6) if ch else None
    if n == 2:
        ctx["data"] = D()
        ctx["cadres"] = S.CADRES
        ctx["hyp"] = D()["hypotheses"]
        ctx["cultures"] = D()["cultures"]
        comp = next((x for x in ctx["groupes"] if x.get("id") == "comparaison"), None)
        ctx["barres"] = GI.barres_sans_projet(comp, e["reference"]["horizon"]) if comp else []
        ctx["g_traj"] = graphe_trajectoires(e)
    if n == 3:
        ctx["leviers"] = D()["leviers"]
        ctx["litterature"] = GI.litterature_leviers()
        ctx["locaux"] = e.get("leviers_locaux") or {}
        ctx["scen"] = GI.synthese_scenarios(D(), e, calc)
        from moteur import catalogue as CAT
        types, ratt = catalogue_national()
        ctx["catalogue"] = CAT.construire(D()["leviers"], catalogue_actions(), ctx["litterature"], D()["cultures"], calc["res"]["S0"],
                                          ctx["locaux"], param_levier, types=types, rattachement=ratt)
    noms = {s["id"]: s["nom"] for s in e["scenarios"]}
    ids = [s["id"] for s in e["scenarios"] if s["id"] != "S0" and s["id"] in calc["res"]]
    if n in (4, 5, 6):
        ctx["EXPL_ECO"] = GI.EXPL_ECO
    if n == 4:
        ctx.update(_page_economie(e, calc, noms, ids))
    if n == 5:
        from moteur import qualitatif as QL
        ctx["criteres"] = GI.barres_criteres(calc, ids, noms)
        ctx["ids_amc"] = ["S0"] + ids
        ctx["noms"] = noms
        ctx["colleges"] = D()["colleges"]
        ctx["QL"] = QL
        ctx["qualitatif"] = QL.grille(e, ids)
    if n == 6:
        ctx["fnta"] = [{"id": sid, "nom": noms[sid], "v": (calc["ev"][sid] or {}).get("van_privee")} for sid in ids]
        from moteur import methodologie as MT
        ctx["bilan"] = MT.bilan_grille(e.get("grille_methode") or {})
        reg = [v.get("etat") for v in (e.get("hypotheses_registre") or {}).values()]
        ctx["n_hyp"] = [(textes.ETATS_HYPOTHESE[k][0], textes.ETATS_HYPOTHESE[k][1], reg.count(k)) for k in textes.ETATS_HYPOTHESE]
    return render_template("analyse_phase.html", **ctx)


BLOCS_ECO = [("societe", "Pour la société", "VAN économique"), ("irrigants", "Pour les irrigants", "VAN financière"),
             ("acteurs", "Pour chaque acteur et exploitation type", "gains et pertes"),
             ("public", "Coût public et coût-efficacité", "aides, coût par action"),
             ("eau", "Impact sur la ressource en eau", "eau gagnée par action"),
             ("sensibilite", "Sensibilité et robustesse", "hypothèses testées")]


def _cascade(etiquettes, valeurs, total_lib, couleurs=("#18753C", "#CE0500"), titre_y=""):
    """Graphique en cascade (barres flottantes Chart.js) : chaque action, puis le total."""
    barres, col, cumul = [], [], 0.0
    for v in valeurs:
        barres.append([round(cumul, 3), round(cumul + v, 3)])
        col.append(couleurs[0] if v >= 0 else couleurs[1])
        cumul += v
    barres.append([0, round(cumul, 3)])
    col.append("#000091")
    return graphique("bar", list(etiquettes) + [total_lib], [{"label": titre_y, "data": barres, "backgroundColor": col}],
                     legende=False, titre_y=titre_y, ratio=2.2)


def _page_economie(e, calc, noms, ids):
    """Partie 4 : scénarios à comparer, encadrés de synthèse (société, irrigants, acteurs, coût public, eau, sensibilité) et
    détail d'un encadré sur la même page (?bloc=…)."""
    choix = [x for x in request.args.getlist("sc") if x in ids] or ids
    focus = request.args.get("focus") if request.args.get("focus") in choix else (choix[0] if choix else None)
    bloc = request.args.get("bloc") if request.args.get("bloc") in {b[0] for b in BLOCS_ECO} else None
    out = {"choix": choix, "focus": focus, "bloc": bloc, "BLOCS_ECO": BLOCS_ECO, "ids_eco": ids,
           "lien_eco": lambda **kw: url_for("phase", n=4, sc=choix, focus=focus, **kw)}
    if not choix:
        return out
    col = lambda sid: couleur(sid, ids.index(sid) if sid in ids else 0)  # noqa: E731
    ev = {sid: calc["ev"][sid] or {} for sid in choix}
    m6 = lambda v: round((v or 0) / 1e6, 2)  # noqa: E731
    out["g_van"] = graphique("bar", [noms.get(s, s) for s in choix], [{"label": "VAN économique (M€)", "data": [m6(ev[s].get("van_eco")) for s in choix],
                                     "backgroundColor": [col(s) for s in choix]}], legende=False, titre_y="M€", ratio=2.0)
    out["g_fnta"] = graphique("bar", [noms.get(s, s) for s in choix], [{"label": "VAN financière des irrigants (M€)", "data": [m6(ev[s].get("van_privee")) for s in choix],
                                      "backgroundColor": [col(s) for s in choix]}], legende=False, titre_y="M€", ratio=2.0)
    # revenu par exploitation type : écart à la référence (€ par exploitation et par an, moyenne des années)
    tids = list(calc["res"]["S0"]["types_esp"])
    t0 = calc["res"]["S0"]["annees"]["mediane"]["types"]
    out["types_eco"] = [{"id": t, "court": t0[t]["court"], "n": t0[t]["n"],
                         "d": {s: calc["res"][s]["types_esp"][t]["revenu"] - calc["res"]["S0"]["types_esp"][t]["revenu"] for s in choix}} for t in tids]
    out["g_types"] = graphique("bar", [x["court"] for x in out["types_eco"]],
                               [{"label": noms.get(s, s), "data": [round(x["d"][s]) for x in out["types_eco"]], "backgroundColor": col(s)} for s in choix],
                               titre_y="€ par exploitation et par an", ratio=2.2)
    # cascades du scénario mis en avant : coût public et eau gagnée par action
    if focus:
        el = service.effets_leviers(D(), e, calc, focus)
        out["effets"] = el
        L = el["leviers"]
        if L:
            et = [x["libelle"] for x in L] + (["Interactions"] if abs(el["interaction_vol"]) > 1e3 else [])
            vv = [x["vol_gagne"] / 1e6 for x in L] + ([el["interaction_vol"] / 1e6] if abs(el["interaction_vol"]) > 1e3 else [])
            out["g_eau"] = _cascade(et, vv, "Scénario", titre_y="Mm³ par an (année médiane)")
            et = [x["libelle"] for x in L] + (["Interactions"] if abs(el["interaction_cout"]) > 1e3 else [])
            cc = [x["cout_public"] / 1e6 for x in L] + ([el["interaction_cout"] / 1e6] if abs(el["interaction_cout"]) > 1e3 else [])
            out["g_cout"] = _cascade(et, cc, "Scénario", couleurs=("#B34000", "#18753C"), titre_y="Coût public actualisé (M€)")
        hm, hr = calc["res"][focus]["annees"]["seche5"]["hydro"], calc["res"]["S0"]["annees"]["seche5"]["hydro"]
        out["eau_focus"] = {"preleve": (hm["preleve_agri"] - hr["preleve_agri"]) / 1e6,
                            "milieu": (hm["preleve_milieu_total"] - hr["preleve_milieu_total"]) / 1e6,
                            "etiage": (hm["impact_etiage_agri"] - hr["impact_etiage_agri"]) / 1e6,
                            "stock": hm["depuis_stockage"] / 1e6}
        rt = calc["res"][focus]["couts"].get("retenue")
        if rt:   # coût de la retenue, lisible : qui paie, combien
            med = calc["res"][focus]["annees"]["mediane"]["types"]
            out["retenue_focus"] = {"global": rt, "types": [{"court": x["court"], "n": x["n"], "att": x.get("retenue_attribuee", 0.0),
                                                             "livre": x.get("retenue_livree", 0.0), "cout": x.get("cout_retenue", 0.0)}
                                                            for x in med.values() if x.get("retenue_attribuee")]}
    if bloc == "acteurs":
        out["acteurs_eco"] = {s: service.acteurs(calc, s) for s in choix}
    if bloc == "sensibilite" and focus:
        sens = service.sensibilite_memo(D(), e, focus)
        out["sens"] = sens
        out["g_sens"] = graphique("bar", [x["parametre"] for x in sens], [
            {"label": "Hypothèse basse", "data": [round((x["bas"] - x["centre"]) / 1e6, 2) for x in sens], "backgroundColor": "#CE614A"},
            {"label": "Hypothèse haute", "data": [round((x["haut"] - x["centre"]) / 1e6, 2) for x in sens], "backgroundColor": "#000091"}],
            horizontal=True, ratio=2.0)
    if bloc == "societe" and focus:
        ex = GI.examen(focus, D(), e, calc)
        out["g_chron"] = _graphique_chronique(ex, calc["ctx"]) if ex.get("chronique") else None
    return out


@app.route("/methode")
def methode():
    """Onglet Méthode : comment se monte l'analyse socio-économique d'un PTGE (guide INRAE 2019, guide SAGE 2008)."""
    from moteur import methodologie as MT
    e = etat()
    coches = e.get("grille_methode") or {}
    return render_template("methode.html", page="methode", espace="boussole", e=e, MT=MT, coches=coches,
                           bilan=MT.bilan_grille(coches),
                           onglet={"inrae": "parcours", "comparatif": "parcours"}.get(request.args.get("onglet"), request.args.get("onglet", "parcours")))


@app.post("/methode/grille")
def maj_grille_methode():
    from moteur import methodologie as MT
    e = etat()
    ids = [x[0] for _, items in MT.GRILLE for x in items]
    e["grille_methode"] = {i: bool(request.form.get(i)) for i in ids}
    E.enregistrer(e, "Grille méthodologique mise à jour")
    return redirect(url_for("methode", onglet="grille"))

@app.route("/analyse/rapport")
def rapport():
    e = etat()
    calc = service.calculer(D(), e)
    niveau = request.args.get("niveau", "synthese")
    ids = [s["id"] for s in service.scenarios_ordonnes(e) if s["id"] in calc["res"]]
    return render_template("rapport.html", page="rapport", espace="boussole", e=e, calc=calc, niveau=niveau, ids=ids,
                           cartes=service.cartes(calc, e), noms={s["id"]: s["nom"] for s in e["scenarios"]},
                           acteurs={sid: service.acteurs(calc, sid) for sid in ids if sid != "S0"},
                           hyp=D()["hypotheses"], data=D(), criteres=CRITERES, demarche=etape_demarche(e),
                           rep=service.comparer_regles(D(), e, "S0", "seche5", None,
                                                       [{"base": b} for b in ("historique", "besoins", "uniforme")]))


@app.route("/export/excel")
def export():
    e = etat()
    calc = service.calculer(D(), e)
    flux = export_excel.classeur(D(), e, calc)
    return send_file(io.BytesIO(flux), as_attachment=True, download_name=f"territeau_{D().get('id', 'gabarit')}.xlsx",
                     mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")


@app.route("/analyse/expertise")
def expertise():
    """Données à expertiser : tableau des estimations, organismes à contacter, saisie qui va dans Grist (via maj_hypothese)."""
    e = etat()
    return render_template("expertise.html", page="expertise", espace="boussole", e=e, lignes=X.lignes(D(), e),
                           nationales=X.referentiel_estimations(), lien=lien_grist(), message=request.args.get("message"))


@app.post("/analyse/type/<tid>")
def maj_type(tid):
    """Modifie les paramètres d'une fiche de type ; garde l'historique des valeurs (avant, après, qui, quand, source)."""
    e = etat()
    t = next((x for x in D()["types"] if x["id"] == tid), None)
    if t is None:
        abort(404)
    modifs = e.setdefault("types_modifs", {}).setdefault(tid, {})
    hist = e.setdefault("historique_types", [])
    src = request.form.get("source", "")
    if request.form.get("retablir"):
        champ = request.form["retablir"]
        avant = modifs.pop(champ, None)
        hist.append({"date": E.maintenant(), "auteur": auteur(), "type": tid, "champ": champ, "avant": avant, "apres": "référence",
                     "source": "Valeur de référence rétablie"})
        E.enregistrer(e, f"Fiche {tid} : {champ} rétabli à la valeur de référence", auteur())
        return redirect(url_for("phase", n=1) + "#type-" + tid)
    changes = []
    for champ, lib, _ in R.champs_type(t):
        brut = (request.form.get("c:" + champ) or "").strip()
        if not brut:
            continue
        try:
            v = float(brut.replace(",", ".").replace(" ", ""))
        except ValueError:
            continue
        avant = R.lire_champ(t, champ)
        if avant is not None and abs(float(avant) - v) < 1e-9:
            continue
        modifs[champ] = v
        hist.append({"date": E.maintenant(), "auteur": auteur(), "type": tid, "champ": champ, "avant": avant, "apres": v, "source": src})
        changes.append(f"{lib} {avant} → {v}")
    if changes:
        E.enregistrer(e, f"Fiche {tid} modifiée : " + " ; ".join(changes) + (f" (source : {src})" if src else ""), auteur())
    return redirect(url_for("phase", n=1) + "#type-" + tid)


@app.post("/reinitialiser")
def reinitialiser():
    E.reinitialiser(D())
    return redirect(url_for("accueil"))


@app.errorhandler(404)
def introuvable(_):
    return render_template("base.html", page="", espace="", erreur="Page introuvable."), 404


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 5050)), debug=False)
