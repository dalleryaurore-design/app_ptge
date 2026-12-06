# -*- coding: utf-8 -*-
"""Petites aides python-docx communes aux deux livrables (note méthodologique et script oral)."""
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

BLEU = RGBColor(0x00, 0x00, 0x91)
GRIS = RGBColor(0x55, 0x55, 0x55)
POLICE = "Calibri"


def nouveau(titre_doc: str) -> Document:
    d = Document()
    s = d.sections[0]
    s.page_height, s.page_width = Cm(29.7), Cm(21.0)
    s.left_margin = s.right_margin = Cm(2.2)
    s.top_margin, s.bottom_margin = Cm(2.0), Cm(2.0)
    st = d.styles
    n = st["Normal"]
    n.font.name, n.font.size = POLICE, Pt(11)
    n.element.rPr.rFonts.set(qn("w:eastAsia"), POLICE)
    n.paragraph_format.space_after = Pt(6)
    n.paragraph_format.line_spacing = 1.12
    for niv, taille, avant in ((1, 16, 18), (2, 13, 12), (3, 11.5, 10)):
        h = st[f"Heading {niv}"]
        h.font.name, h.font.size, h.font.bold = POLICE, Pt(taille), True
        h.font.color.rgb = BLEU if niv < 3 else RGBColor(0x16, 0x16, 0x16)
        rpr = h.element.get_or_add_rPr()
        rf = rpr.find(qn("w:rFonts"))
        if rf is None:
            rf = OxmlElement("w:rFonts"); rpr.append(rf)
        for a in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
            rf.set(qn(a), POLICE)
        h.paragraph_format.space_before, h.paragraph_format.space_after = Pt(avant), Pt(6)
        h.paragraph_format.keep_with_next = True
    for nom in ("List Bullet", "List Number", "List Bullet 2"):
        st[nom].font.name, st[nom].font.size = POLICE, Pt(11)
        st[nom].paragraph_format.space_after = Pt(3)
    d.core_properties.title = titre_doc
    d.core_properties.author = ""
    pied(d, titre_doc)
    return d


def _champ(run, code):
    f1 = OxmlElement("w:fldChar"); f1.set(qn("w:fldCharType"), "begin")
    it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = code
    f2 = OxmlElement("w:fldChar"); f2.set(qn("w:fldCharType"), "separate")
    t = OxmlElement("w:t"); t.text = "1"
    f3 = OxmlElement("w:fldChar"); f3.set(qn("w:fldCharType"), "end")
    for e in (f1, it, f2, t, f3):
        run._r.append(e)


def pied(d, texte):
    p = d.sections[0].footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(texte + "  ·  page "); r.font.size = Pt(8.5); r.font.color.rgb = GRIS
    r2 = p.add_run(); r2.font.size = Pt(8.5); r2.font.color.rgb = GRIS
    _champ(r2, "PAGE")


def sommaire(d, titre="Sommaire"):
    p = d.add_paragraph(); r = p.add_run(titre); r.bold = True; r.font.size = Pt(14); r.font.color.rgb = BLEU
    p = d.add_paragraph()
    _champ(p.add_run(), 'TOC \\o "1-2" \\h \\z \\u')
    saut(d)


def saut(d):
    d.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


def page_titre(d, surtitre, titre, sous_titre, lignes):
    for _ in range(5):
        d.add_paragraph()
    p = d.add_paragraph(); r = p.add_run(surtitre.upper()); r.font.size = Pt(10); r.bold = True; r.font.color.rgb = GRIS
    p = d.add_paragraph(); r = p.add_run(titre); r.font.size = Pt(26); r.bold = True; r.font.color.rgb = BLEU
    p.paragraph_format.space_after = Pt(4)
    p = d.add_paragraph(); r = p.add_run(sous_titre); r.font.size = Pt(14); r.font.color.rgb = RGBColor(0x33, 0x33, 0x33)
    bordure_bas(p)
    d.add_paragraph()
    for l in lignes:
        p = d.add_paragraph(); r = p.add_run(l); r.font.size = Pt(10.5); r.font.color.rgb = GRIS
        p.paragraph_format.space_after = Pt(2)
    saut(d)


def bordure_bas(p, couleur="000091"):
    pPr = p._p.get_or_add_pPr()
    b = OxmlElement("w:pBdr"); e = OxmlElement("w:bottom")
    for k, v in (("w:val", "single"), ("w:sz", "8"), ("w:space", "4"), ("w:color", couleur)):
        e.set(qn(k), v)
    b.append(e); pPr.append(b)


def h(d, texte, niv=1):
    return d.add_heading(texte, level=niv)


def _riche(p, texte):
    """**gras** et _italique_ simples dans un paragraphe."""
    import re
    for morceau in re.split(r"(\*\*[^*]+\*\*|__[^_]+__|`[^`]+`)", texte):
        if morceau.startswith("**"):
            p.add_run(morceau[2:-2]).bold = True
        elif morceau.startswith("__"):
            p.add_run(morceau[2:-2]).italic = True
        elif morceau.startswith("`"):
            r = p.add_run(morceau[1:-1]); r.font.name = "Consolas"; r.font.size = Pt(9.5)
            r.font.color.rgb = RGBColor(0x33, 0x33, 0x66)
        elif morceau:
            p.add_run(morceau)
    return p


def para(d, texte, style=None, italique=False, taille=None, couleur=None):
    p = d.add_paragraph(style=style)
    _riche(p, texte)
    for r in p.runs:
        if italique:
            r.italic = True
        if taille:
            r.font.size = Pt(taille)
        if couleur:
            r.font.color.rgb = couleur
    return p


def puces(d, items, style="List Bullet"):
    for it in items:
        para(d, it, style=style)


def numeros(d, items):
    """Liste numérotée qui repart à 1 (numérotation écrite, pas de liste Word partagée)."""
    for i, it in enumerate(items, 1):
        p = d.add_paragraph()
        p.paragraph_format.left_indent = Cm(0.9)
        p.paragraph_format.first_line_indent = Cm(-0.6)
        p.paragraph_format.space_after = Pt(3)
        p.add_run(f"{i}.\t")
        p.paragraph_format.tab_stops.add_tab_stop(Cm(0.9))
        _riche(p, it)


def formule(d, texte):
    p = d.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(texte); r.font.name = "Cambria Math"; r.font.size = Pt(11); r.italic = True
    return p


def _ombre(cell, hexa):
    tcPr = cell._tc.get_or_add_tcPr()
    s = OxmlElement("w:shd"); s.set(qn("w:val"), "clear"); s.set(qn("w:color"), "auto"); s.set(qn("w:fill"), hexa)
    tcPr.append(s)


def tableau(d, entetes, lignes, largeurs_cm=None, taille=9.5):
    t = d.add_table(rows=1, cols=len(entetes))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for j, e in enumerate(entetes):
        c = t.rows[0].cells[j]; c.text = ""
        r = c.paragraphs[0].add_run(e); r.bold = True; r.font.size = Pt(taille); r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        _ombre(c, "000091")
    for i, l in enumerate(lignes):
        cells = t.add_row().cells
        for j, v in enumerate(l):
            cells[j].text = ""
            p = cells[j].paragraphs[0]
            _riche(p, str(v))
            for r in p.runs:
                r.font.size = Pt(taille)
            if i % 2:
                _ombre(cells[j], "F0F2FA")
    # en-tête répétée
    trPr = t.rows[0]._tr.get_or_add_trPr(); th = OxmlElement("w:tblHeader"); th.set(qn("w:val"), "true"); trPr.append(th)
    if largeurs_cm:
        for row in t.rows:
            for j, w in enumerate(largeurs_cm):
                row.cells[j].width = Cm(w)
    for row in t.rows:
        cs = OxmlElement("w:cantSplit"); cs.set(qn("w:val"), "true"); row._tr.get_or_add_trPr().append(cs)
        for c in row.cells:
            for p in c.paragraphs:
                p.paragraph_format.space_after = Pt(1)
    d.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


def encadre(d, titre, texte_ou_liste, fond="EEF2FF", bord="000091"):
    t = d.add_table(rows=1, cols=1)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    c = t.rows[0].cells[0]
    _ombre(c, fond)
    tcPr = c._tc.get_or_add_tcPr(); b = OxmlElement("w:tcBorders")
    for cote in ("top", "left", "bottom", "right"):
        e = OxmlElement(f"w:{cote}")
        e.set(qn("w:val"), "single"); e.set(qn("w:sz"), "18" if cote == "left" else "4"); e.set(qn("w:color"), bord)
        b.append(e)
    tcPr.append(b)
    p = c.paragraphs[0]; r = p.add_run(titre); r.bold = True; r.font.color.rgb = RGBColor.from_string(bord)
    items = texte_ou_liste if isinstance(texte_ou_liste, list) else [texte_ou_liste]
    for it in items:
        q = c.add_paragraph(); _riche(q, ("• " if isinstance(texte_ou_liste, list) else "") + it)
        q.paragraph_format.space_after = Pt(2)
    d.add_paragraph().paragraph_format.space_after = Pt(2)


def image(d, chemin, largeur_cm, legende):
    d.add_picture(chemin, width=Cm(largeur_cm))
    d.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    p = para(d, legende, italique=True, taille=9, couleur=GRIS)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER


def didascalie(d, texte):
    """Indication de mise en scène pour le script oral : [À l'écran : …]."""
    p = d.add_paragraph()
    r = p.add_run("▸ " + texte); r.italic = True; r.font.size = Pt(9.5); r.font.color.rgb = RGBColor(0x18, 0x75, 0x3C)
    p.paragraph_format.left_indent = Cm(0.6)
    return p
