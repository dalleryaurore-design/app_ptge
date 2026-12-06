# -*- coding: utf-8 -*-
"""
Collecte des livrables publiés sur le site de chaque PTGE (catalogue issu de recenser_ptge.py).

    python outils/collecter_livrables.py <dossier_ptge> [--telecharger]

Pour chaque PTGE qui a un site : lit la page d'accueil et les pages du même site dont l'adresse évoque le PTGE ou des documents
(un niveau), repère les liens vers des documents (PDF, Word, ODT), en déduit le type de livrable d'après le titre, les ajoute
à ``_recensement/livrables.csv`` (sans doublon) et, avec --telecharger, les range dans ``<bassin>/<ptge>/`` (25 Mo au plus).
Les documents téléchargés ne sont jamais ouverts ni exécutés par ce script.
"""
from __future__ import annotations

import csv
import html
import json
import os
import re
import sys
import urllib.parse
import urllib.request

ICI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENTETES = {"User-Agent": "Mozilla/5.0 (compatible; recensement-ptge/1.0)"}
DOCS = re.compile(r"\.(pdf|docx?|odt)(\?|$)", re.I)
PAGES = re.compile(r"ptge|projet[-_ ]?de[-_ ]?territoire|projet[-_]?territoire|document|telecharg|ressource|publication|gestion[-_]quantitative", re.I)
TYPES = [  # (type de livrable, mots du titre ou de l'adresse), dans l'ordre de priorité
    ("analyse économique et financière", r"[eé]conomi|financi|co[uû]ts?[-_ ]b[eé]n[eé]f|socio"),
    ("programme d'actions", r"programme|plan[-_ ]d.actions|fiches?[-_ ]actions?|actions"),
    ("diagnostic", r"diagnostic"),
    ("état des lieux", r"[eé]tat[-_ ]des[-_ ]lieux|edl"),
    ("scénarios", r"sc[eé]nario|prospective"),
    ("arrêté ou validation", r"arr[eê]t[eé]|approbation|validation|avis"),
    ("compte rendu", r"compte[-_ ]rendu|cr[-_ ]|copil|comit[eé]|r[eé]union|s[eé]ance"),
    ("charte ou gouvernance", r"charte|gouvernance|r[eè]glement"),
    ("document du PTGE", r"ptge|projet[-_ ]de[-_ ]territoire"),
]
MAX_OCTETS = 25 * 1024 * 1024


def lire(url: str, octets: bool = False, limite: int = 3_000_000):
    url = urllib.parse.quote(url, safe=":/?&=%#+,;@~!$'()*")   # espaces et accents dans les adresses de certains sites
    req = urllib.request.Request(url, headers=ENTETES)
    with urllib.request.urlopen(req, timeout=25) as r:
        data = r.read(limite + 1)
        if octets:
            return data, r.headers.get("Content-Type", "")
        return data[:limite].decode(r.headers.get_content_charset() or "utf-8", errors="replace")


def liens(page: str, base: str):
    for m in re.finditer(r'<a\b[^>]*href=["\']([^"\'#]+)["\'][^>]*>(.*?)</a>', page, re.I | re.S):
        href = urllib.parse.urljoin(base, html.unescape(m.group(1).strip()))
        texte = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", m.group(2)))).strip()
        if href.startswith("http"):
            yield href, texte


def type_de(texte: str, url: str) -> str:
    t = f"{texte} {urllib.parse.unquote(url)}"
    for nom, motif in TYPES:
        if re.search(motif, t, re.I):
            return nom
    return "autre document"


def nom_fichier(url: str) -> str:
    n = os.path.basename(urllib.parse.unquote(urllib.parse.urlparse(url).path)) or "document.pdf"
    return re.sub(r"[^\w.\-]+", "_", n)[:120]


def main(dossier: str, telecharger: bool) -> None:
    cat = json.load(open(os.path.join(ICI, "donnees", "ptge", "catalogue.json"), encoding="utf-8"))["ptge"]
    rec = os.path.join(dossier, "_recensement", "livrables.csv")
    existants = list(csv.DictReader(open(rec, encoding="utf-8-sig"), delimiter=";")) if os.path.isfile(rec) else []
    vus = {x["URL"] for x in existants}
    nouveaux, journal = [], []
    for p in cat:
        site = p.get("site")
        if not site:
            continue
        hote = urllib.parse.urlparse(site).netloc
        a_lire, lus, docs = [site], set(), {}
        while a_lire and len(lus) < 12:
            u = a_lire.pop(0)
            if u in lus:
                continue
            lus.add(u)
            try:
                page = lire(u)
            except Exception as x:  # noqa: BLE001 - site injoignable : noté dans le journal
                journal.append(f"{p['code']} {p['nom']} : {u} injoignable ({type(x).__name__})")
                continue
            for href, texte in liens(page, u):
                if DOCS.search(href):
                    docs.setdefault(href, texte)
                elif urllib.parse.urlparse(href).netloc == hote and u == site and PAGES.search(href + " " + texte) and href not in lus:
                    a_lire.append(href)
        retenus = 0
        for href, texte in docs.items():
            if href in vus:
                continue
            ty = type_de(texte, href)
            if ty == "autre document" and not PAGES.search(href + " " + texte):
                continue  # document sans lien apparent avec le PTGE (mentions légales, lettres d'information…)
            vus.add(href)
            retenus += 1
            local = ""
            if telecharger:
                try:
                    data, _ = lire(href, octets=True, limite=MAX_OCTETS)
                    if len(data) <= MAX_OCTETS:
                        dest = os.path.join(dossier, p["dossier_local"], nom_fichier(href))
                        with open(dest, "wb") as f:
                            f.write(data)
                        local = os.path.relpath(dest, dossier).replace(os.sep, "/")
                    else:
                        journal.append(f"{p['code']} : {href} trop lourd, non téléchargé")
                except Exception as x:  # noqa: BLE001
                    journal.append(f"{p['code']} : {href} non téléchargé ({type(x).__name__})")
            nouveaux.append({"PTGE": p["code"], "Nom_PTGE": p["nom"], "Etape": "", "Type": ty, "Titre": texte or nom_fichier(href),
                             "Date": "", "Auteur": p.get("porteur", ""), "URL": href, "Dossier_local": local or p["dossier_local"],
                             "Statut": "à trier"})
        journal.append(f"{p['code']} {p['nom']} : {len(lus)} pages lues, {retenus} documents retenus")
        print(journal[-1], flush=True)
    champs = ["PTGE", "Nom_PTGE", "Etape", "Type", "Titre", "Date", "Auteur", "URL", "Dossier_local", "Statut"]
    with open(rec, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=champs, delimiter=";")
        w.writeheader()
        w.writerows(existants + nouveaux)
    with open(os.path.join(dossier, "_recensement", "journal_collecte.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(journal) + "\n")
    print(f"{len(nouveaux)} documents ajoutés à {rec}")


ESSENTIELS = {"analyse économique et financière", "programme d'actions", "diagnostic", "état des lieux", "scénarios", "document du PTGE"}


def telecharger_essentiels(dossier: str) -> None:
    """Télécharge, depuis livrables.csv, les livrables des types essentiels pas encore rangés ; le reste reste en lien."""
    rec = os.path.join(dossier, "_recensement", "livrables.csv")
    lignes = list(csv.DictReader(open(rec, encoding="utf-8-sig"), delimiter=";"))
    n, taille = 0, 0
    for x in lignes:
        if x["Statut"] == "déposé" and x["Type"] != "site du PTGE":
            x["Statut"] = "à trier"          # repéré automatiquement : type et pertinence à confirmer
        if x["Type"] not in ESSENTIELS or not DOCS.search(x["URL"]) or x["Dossier_local"].lower().endswith((".pdf", ".doc", ".docx", ".odt")):
            continue
        dest = os.path.join(dossier, x["Dossier_local"], nom_fichier(x["URL"]))
        try:
            data, _ = lire(x["URL"], octets=True, limite=MAX_OCTETS)
            if len(data) > MAX_OCTETS:
                print("trop lourd :", x["URL"])
                continue
            with open(dest, "wb") as f:
                f.write(data)
            x["Dossier_local"] = os.path.relpath(dest, dossier).replace(os.sep, "/")
            n, taille = n + 1, taille + len(data)
        except Exception as e:  # noqa: BLE001
            print("échec :", x["URL"], type(e).__name__)
    with open(rec, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(lignes[0].keys()), delimiter=";")
        w.writeheader()
        w.writerows(lignes)
    print(f"{n} documents téléchargés ({taille / 1e6:.0f} Mo)")


if __name__ == "__main__":
    if "--essentiels" in sys.argv:
        telecharger_essentiels(sys.argv[1])
    else:
        main(sys.argv[1], "--telecharger" in sys.argv)
