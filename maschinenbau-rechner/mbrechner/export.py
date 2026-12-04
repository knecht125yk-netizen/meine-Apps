"""Export einer Rechnung als PDF (reportlab) und Word (python-docx).

Mit ``teile`` lässt sich wählen, welche Abschnitte exportiert werden (siehe TEILE).
Jede Seite trägt Logo und Programmname im Kopf und „Seite X von Y“ in der Fußzeile.
"""
from __future__ import annotations

import datetime as _dt
import io
from pathlib import Path
from typing import Iterable, Optional

from . import COPYRIGHT, NAME
from .legende import anzeige_teile, erklaerungen
from .rechnung import Rechnung, fmt

PROGRAMM = NAME
LOGO = Path(__file__).with_name("logo.png")

# Exportierbare Abschnitte: (Schlüssel, Bezeichnung)
TEILE = [
    ("eingaben", "Eingaben"),
    ("ergebnis", "Ergebnis (Kennwerte und Nachweis)"),
    ("rechenweg", "Rechenweg"),
    ("tabelle", "Übersichtstabelle"),
    ("diagramm", "Diagramm / Skizze"),
    ("hinweise", "Hinweise"),
    ("formelzeichen", "Formelzeichen-Erklärung"),
]
ALLE_TEILE = [k for k, _ in TEILE]


def verfuegbare_teile(r: Rechnung):
    """Nur Abschnitte, die diese Rechnung auch hat."""
    da = {"eingaben": bool(r.eingaben), "ergebnis": bool(r.nachweise or r.kennwerte),
          "rechenweg": bool(r.schritte), "tabelle": bool(r.tabelle), "diagramm": bool(r.plot),
          "hinweise": bool(r.hinweise), "formelzeichen": bool(_formelzeichen(r))}
    return [(k, t) for k, t in TEILE if da[k]]


def _datum():
    return _dt.datetime.now().strftime("%d.%m.%Y %H:%M")


def _bildgroesse(png: bytes):
    from PIL import Image
    with Image.open(io.BytesIO(png)) as im:
        return im.size


def _formelzeichen(r: Rechnung):
    """Alle Formelzeichen der Rechnung mit Erklärung, ohne Doppelte."""
    gesehen, out = set(), []
    for x in list(r.schritte) + list(r.nachweise):
        for key, _, text in erklaerungen(x.formel, r.kontext):
            if key not in gesehen:
                gesehen.add(key)
                out.append((anzeige_teile(key), text))
    return out


def _auswahl(teile: Optional[Iterable[str]]):
    return set(ALLE_TEILE if teile is None else teile)


# ---------------------------------------------------------------------------
# Angaben (Projekt, Bauteil, Bearbeiter) und Anhänge
# ---------------------------------------------------------------------------

ANGABEN = [("projekt", "Projekt"), ("bauteil", "Bauteil / Position"), ("bearbeiter", "Bearbeiter")]
BILD_ENDUNGEN = (".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp", ".tif", ".tiff")
MAX_ANHANG_BYTES = 25 * 1024 * 1024


def _angaben_zeilen(angaben: dict):
    """[(Bezeichnung, Text)] der ausgefüllten Angaben plus Datum."""
    zeilen = [(t, str(angaben.get(k, "")).strip()) for k, t in ANGABEN if str(angaben.get(k, "")).strip()]
    return zeilen + [("Datum", _datum())]


def _kopfzeile(angaben: dict) -> str:
    return " · ".join(x for x in (str(angaben.get("projekt", "")).strip(), str(angaben.get("bauteil", "")).strip()) if x)


def _bild_vorbereiten(daten: bytes):
    """Bild öffnen, nach EXIF drehen (Handyfotos), verkleinern. Liefert (Bytes, Breite, Höhe) oder None."""
    try:
        from PIL import Image, ImageOps
        with Image.open(io.BytesIO(daten)) as im:
            im = ImageOps.exif_transpose(im)
            im.thumbnail((2000, 2000))
            foto = im.mode in ("RGB", "CMYK", "L") and (im.format or "").upper() != "PNG"
            buf = io.BytesIO()
            if foto or im.mode in ("RGB", "CMYK"):
                im.convert("RGB").save(buf, "JPEG", quality=88)
            else:
                im.convert("RGBA").save(buf, "PNG")
            return buf.getvalue(), im.size[0], im.size[1]
    except Exception:
        return None


def _pdf_seiten(daten: bytes) -> int:
    """Seitenzahl einer PDF-Datei (0 = nicht lesbar)."""
    try:
        from pypdf import PdfReader
        reader = PdfReader(io.BytesIO(daten))
        if reader.is_encrypted:
            return 0
        return len(reader.pages)
    except Exception:
        return 0


def anhaenge_ordnen(anhaenge, fuer_pdf: bool = True):
    """Anhänge (Name, Bytes) einteilen: Bild, PDF (Seiten anhängen) oder sonstige Datei."""
    out = []
    for name, daten in anhaenge or []:
        name = str(name)[:120] or "Anhang"
        if len(daten) > MAX_ANHANG_BYTES:
            raise ValueError(f"Der Anhang „{name}“ ist größer als 25 MB.")
        eintrag = {"name": name, "daten": daten, "art": "datei"}
        if name.lower().endswith(BILD_ENDUNGEN):
            bild = _bild_vorbereiten(daten)
            if bild:
                eintrag.update(art="bild", bild=bild[0], breite=bild[1], hoehe=bild[2])
        elif name.lower().endswith(".pdf") and fuer_pdf:
            n = _pdf_seiten(daten)
            if n:
                eintrag.update(art="pdf", seiten=n)
        out.append(eintrag)
    return out


def _pdf_ergaenzen(pfad: str, anlagen):
    """PDF-Anhänge als Seiten anfügen, sonstige Dateien in das PDF einbetten."""
    if not any(a["art"] in ("pdf", "datei") for a in anlagen):
        return
    from pypdf import PdfReader, PdfWriter
    writer = PdfWriter(clone_from=pfad)
    for a in anlagen:
        if a["art"] == "pdf":
            writer.append(PdfReader(io.BytesIO(a["daten"])))
    for a in anlagen:
        if a["art"] == "datei":
            writer.add_attachment(a["name"], a["daten"])
    with open(pfad, "wb") as f:
        writer.write(f)


# ---------------------------------------------------------------------------
# PDF
# ---------------------------------------------------------------------------

def als_pdf(r: Rechnung, pfad: str, projekt: str = "", teile: Optional[Iterable[str]] = None,
            bauteil: str = "", bearbeiter: str = "", anhaenge=None):
    """PDF-Bericht. anhaenge: Liste (Dateiname, Bytes) – Bilder werden eingefügt, PDFs angehängt,
    andere Dateien in das PDF eingebettet."""
    from .darstellung import diagramm_png, formel_png   # erst hier: matplotlib wird im Browser spät geladen
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.pdfgen import canvas as rl_canvas
    from reportlab.platypus import (Image, KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table,
                                    TableStyle)
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    teile = _auswahl(teile)
    angaben = {"projekt": projekt, "bauteil": bauteil, "bearbeiter": bearbeiter}
    kopfzeile = _kopfzeile(angaben)
    anlagen = anhaenge_ordnen(anhaenge, fuer_pdf=True)
    font, font_b = "Helvetica", "Helvetica-Bold"
    # Unicode-Schrift (für σ, τ, ², ≥ …) – DejaVu liegt matplotlib bei
    try:
        import matplotlib
        import os
        fdir = os.path.join(matplotlib.get_data_path(), "fonts", "ttf")
        pdfmetrics.registerFont(TTFont("DejaVu", os.path.join(fdir, "DejaVuSans.ttf")))
        pdfmetrics.registerFont(TTFont("DejaVu-Bold", os.path.join(fdir, "DejaVuSans-Bold.ttf")))
        font, font_b = "DejaVu", "DejaVu-Bold"
    except Exception:
        pass

    blau = colors.HexColor("#2563eb")
    st = getSampleStyleSheet()
    normal = ParagraphStyle("n", parent=st["Normal"], fontName=font, fontSize=9.5, leading=12)
    klein = ParagraphStyle("k", parent=normal, fontSize=8, textColor=colors.grey)
    h1 = ParagraphStyle("h1", parent=st["Heading1"], fontName=font_b, fontSize=16, spaceAfter=4)
    h2 = ParagraphStyle("h2", parent=st["Heading2"], fontName=font_b, fontSize=12, spaceBefore=10,
                        spaceAfter=4, textColor=blau)

    def formelbild(latex, max_b=110 * mm, hoehe_skala=0.24):
        png = formel_png(latex, 15, 200)
        w, h = _bildgroesse(png)
        b = w * hoehe_skala * mm / 2.0
        hh = h * hoehe_skala * mm / 2.0
        if b > max_b:
            hh *= max_b / b
            b = max_b
        return Image(io.BytesIO(png), width=b, height=hh)

    def tabellenstil(kopf=True):
        s = [("FONT", (0, 0), (-1, -1), font, 9), ("GRID", (0, 0), (-1, -1), 0.3, colors.lightgrey),
             ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]
        if kopf:
            s += [("FONT", (0, 0), (-1, 0), font_b, 9), ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#eff6ff"))]
        return s

    nr = [0]

    def ueberschrift(text):
        nr[0] += 1
        return Paragraph(f"{nr[0]}. {text}", h2)

    elemente = [Paragraph(r.titel, h1)]
    zeilen = _angaben_zeilen(angaben)
    kopf = Table([[Paragraph(f"<font size=7.5 color='#64748b'>{k}</font><br/>{_xml(v)}", normal) for k, v in zeilen]],
                 colWidths=[170 * mm / len(zeilen)] * len(zeilen))
    kopf.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
                              ("INNERGRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
                              ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f8fafc")),
                              ("VALIGN", (0, 0), (-1, -1), "TOP")]))
    elemente += [kopf, Spacer(1, 6)]

    if "eingaben" in teile and r.eingaben:
        elemente.append(ueberschrift("Eingaben"))
        daten = [["Größe", "Symbol", "Wert"]] + [[e.name, e.symbol, e.text()] for e in r.eingaben]
        t = Table(daten, colWidths=[75 * mm, 25 * mm, 70 * mm])
        t.setStyle(TableStyle(tabellenstil()))
        elemente.append(t)

    if "ergebnis" in teile and (r.kennwerte or r.nachweise):
        elemente.append(ueberschrift("Ergebnis"))
        if r.kennwerte:
            zellen = [[Paragraph(f"<font size=8 color='#64748b'>{k}</font><br/><b>{v}</b>", normal)
                       for k, v in r.kennwerte]]
            t = Table(zellen, colWidths=[170 * mm / len(r.kennwerte)] * len(r.kennwerte))
            t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#eff6ff")),
                                   ("BOX", (0, 0), (-1, -1), 0.3, colors.HexColor("#bfdbfe")),
                                   ("INNERGRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#bfdbfe")),
                                   ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
            elemente += [t, Spacer(1, 6)]
        for n in r.nachweise:
            farbe = "#16a34a" if n.erfuellt else "#dc2626"
            zeilen = [[Paragraph(f"<b>{n.beschreibung}</b>", normal), ""],
                      [formelbild(n.formel), Paragraph(f"<font color='{farbe}'><b>{n.text()}</b></font>", normal)]]
            if n.eingesetzt:
                zeilen.append([Paragraph(n.eingesetzt, klein), ""])
            tb = Table(zeilen, colWidths=[80 * mm, 90 * mm])
            tb.setStyle(TableStyle([("SPAN", (0, 0), (1, 0)), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                                    ("BOX", (0, 0), (-1, -1), 0.8, colors.HexColor(farbe))]))
            elemente += [KeepTogether(tb), Spacer(1, 4)]

    if "rechenweg" in teile and r.schritte:
        elemente.append(ueberschrift("Rechenweg"))
        for i, s in enumerate(r.schritte, 1):
            zeilen = [[Paragraph(f"<b>{nr[0]}.{i} {s.beschreibung}</b>", normal), ""],
                      [formelbild(s.formel), Paragraph(f"<b>{s.ergebnis_text()}</b>", normal)]]
            if s.eingesetzt:
                zeilen.append([Paragraph(s.eingesetzt, klein), ""])
            tb = Table(zeilen, colWidths=[120 * mm, 50 * mm])
            tb.setStyle(TableStyle([("SPAN", (0, 0), (1, 0)), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                                    ("ALIGN", (1, 1), (1, 1), "RIGHT"),
                                    ("LINEBELOW", (0, -1), (-1, -1), 0.3, colors.lightgrey),
                                    ("BOTTOMPADDING", (0, -1), (-1, -1), 5)]))
            elemente.append(KeepTogether(tb))

    if "tabelle" in teile and r.tabelle:
        tab = r.tabelle
        elemente.append(ueberschrift(tab["titel"]))
        daten = [tab["spalten"]] + tab["zeilen"]
        breite = 170 * mm / len(tab["spalten"])
        tt = Table(daten, colWidths=[breite] * len(tab["spalten"]), repeatRows=1)
        stil = [("FONT", (0, 0), (-1, -1), font, 8.5), ("FONT", (0, 0), (-1, 0), font_b, 8.5),
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#eff6ff")),
                ("ALIGN", (2 if len(tab["spalten"]) > 3 else 1, 0), (-1, -1), "RIGHT"),
                ("LINEBELOW", (0, 0), (-1, -1), 0.3, colors.lightgrey)]
        if tab.get("markiert") is not None:
            z = tab["markiert"] + 1
            stil += [("BACKGROUND", (0, z), (-1, z), colors.HexColor("#dbeafe")),
                     ("FONT", (0, z), (-1, z), font_b, 8.5)]
        tt.setStyle(TableStyle(stil))
        elemente.append(tt)

    if "diagramm" in teile and r.plot:
        png = diagramm_png(r.plot)
        if png:
            elemente.append(ueberschrift("Diagramm / Skizze"))
            w, h = _bildgroesse(png)
            b = 165 * mm
            hoehe = b * h / w
            if hoehe > 150 * mm:   # hohe Skizzen (z. B. lange Stäbe) auf die Seite begrenzen
                b, hoehe = b * 150 * mm / hoehe, 150 * mm
            elemente.append(Image(io.BytesIO(png), width=b, height=hoehe))

    if "hinweise" in teile and r.hinweise:
        elemente.append(ueberschrift("Hinweise"))
        for h in r.hinweise:
            elemente.append(Paragraph("• " + h, normal))

    zeichen = _formelzeichen(r) if "formelzeichen" in teile else []
    if zeichen:
        elemente.append(ueberschrift("Formelzeichen"))
        t = Table([["Zeichen", "Bedeutung"]] +
                  [[Paragraph(f"{b}<sub>{i}</sub>" if i else b, normal), Paragraph(txt, normal)]
                   for (b, i), txt in zeichen],
                  colWidths=[30 * mm, 140 * mm], repeatRows=1)
        t.setStyle(TableStyle(tabellenstil()))
        elemente.append(t)

    if anlagen:
        elemente.append(ueberschrift("Anlagen"))
        for i, a in enumerate(anlagen, 1):
            name = _xml(a["name"])
            if a["art"] == "bild":
                b, hoehe = 165 * mm, 165 * mm * a["hoehe"] / a["breite"]
                if hoehe > 190 * mm:
                    b, hoehe = b * 190 * mm / hoehe, 190 * mm
                elemente.append(KeepTogether([Paragraph(f"<b>Anlage {i}:</b> {name}", normal), Spacer(1, 3),
                                              Image(io.BytesIO(a["bild"]), width=b, height=hoehe), Spacer(1, 8)]))
            elif a["art"] == "pdf":
                elemente.append(Paragraph(f"<b>Anlage {i}:</b> {name} – {a['seiten']} "
                                          f"{'Seite folgt' if a['seiten'] == 1 else 'Seiten folgen'} im Anschluss an "
                                          f"diesen Bericht.", normal))
            else:
                elemente.append(Paragraph(f"<b>Anlage {i}:</b> {name} – als Datei in dieses PDF eingebettet "
                                          f"(im PDF-Programm über „Anhänge“ bzw. das Büroklammer-Symbol öffnen).", normal))
            elemente.append(Spacer(1, 3))

    titel = r.titel

    class SeitenCanvas(rl_canvas.Canvas):
        """Merkt sich alle Seiten und zeichnet Kopf/Fuß erst am Ende – für „Seite X von Y“."""

        def __init__(self, *a, **k):
            super().__init__(*a, **k)
            self._seiten = []

        def showPage(self):
            self._seiten.append(dict(self.__dict__))
            self._startPage()

        def save(self):
            gesamt = len(self._seiten)
            for zustand in self._seiten:
                self.__dict__.update(zustand)
                self._kopf_fuss(gesamt)
                super().showPage()
            super().save()

        def _kopf_fuss(self, gesamt):
            b, h = A4
            self.saveState()
            if LOGO.exists():
                self.drawImage(str(LOGO), 20 * mm, h - 17 * mm, 8 * mm, 8 * mm, mask="auto")
            self.setFont(font_b, 11)
            self.setFillColor(colors.HexColor("#0f172a"))
            self.drawString(30.5 * mm, h - 13.5 * mm, PROGRAMM)
            self.setFont(font, 8)
            self.setFillColor(colors.grey)
            if kopfzeile:
                self.drawRightString(b - 20 * mm, h - 13.5 * mm, kopfzeile[:90])
            self.setStrokeColor(colors.HexColor("#e2e8f0"))
            self.line(20 * mm, h - 19.5 * mm, b - 20 * mm, h - 19.5 * mm)
            self.line(20 * mm, 14 * mm, b - 20 * mm, 14 * mm)
            self.setFont(font, 7.5)
            self.drawString(20 * mm, 10 * mm, f"{PROGRAMM} · {COPYRIGHT} · {titel}")
            self.drawRightString(b - 20 * mm, 10 * mm, f"Seite {self._pageNumber} von {gesamt}")
            self.restoreState()

    doc = SimpleDocTemplate(pfad, pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm,
                            topMargin=25 * mm, bottomMargin=20 * mm, title=r.titel, author=PROGRAMM)
    doc.build(elemente, canvasmaker=SeitenCanvas)
    _pdf_ergaenzen(pfad, anlagen)


def _xml(text: str) -> str:
    return str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


# ---------------------------------------------------------------------------
# Word
# ---------------------------------------------------------------------------

def _feld(absatz, befehl: str):
    """Word-Feld (z. B. PAGE, NUMPAGES) in einen Absatz einfügen."""
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    feld = OxmlElement("w:fldSimple")
    feld.set(qn("w:instr"), befehl)
    lauf = OxmlElement("w:r")
    t = OxmlElement("w:t")
    t.text = "1"
    lauf.append(t)
    feld.append(lauf)
    absatz._p.append(feld)


def als_docx(r: Rechnung, pfad: str, projekt: str = "", teile: Optional[Iterable[str]] = None,
             bauteil: str = "", bearbeiter: str = "", anhaenge=None):
    """Word-Bericht. Bilder aus ``anhaenge`` werden eingefügt, andere Dateien nur aufgelistet."""
    from .darstellung import diagramm_png, formel_png
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
    from docx.shared import Cm, Pt, RGBColor

    teile = _auswahl(teile)
    angaben = {"projekt": projekt, "bauteil": bauteil, "bearbeiter": bearbeiter}
    kopfzeile = _kopfzeile(angaben)
    anlagen = anhaenge_ordnen(anhaenge, fuer_pdf=False)
    doc = Document()
    stil = doc.styles["Normal"]
    stil.font.name = "Calibri"
    stil.font.size = Pt(10)
    grau = RGBColor(0x64, 0x74, 0x8b)
    for s in doc.sections:
        s.left_margin = s.right_margin = Cm(2)
        # Kopf: Logo + Name, rechts Projekt
        kopf = s.header.paragraphs[0]
        kopf.paragraph_format.tab_stops.add_tab_stop(Cm(17), WD_TAB_ALIGNMENT.RIGHT)
        if LOGO.exists():
            kopf.add_run().add_picture(str(LOGO), height=Cm(0.7))
        lauf = kopf.add_run(f"  {PROGRAMM}")
        lauf.bold = True
        lauf.font.size = Pt(11)
        if kopfzeile:
            lauf = kopf.add_run(f"\t{kopfzeile}")
            lauf.font.size = Pt(8)
            lauf.font.color.rgb = grau
        # Fuß: Programm · Copyright · Titel, rechts Seite X von Y
        fuss = s.footer.paragraphs[0]
        fuss.paragraph_format.tab_stops.add_tab_stop(Cm(17), WD_TAB_ALIGNMENT.RIGHT)
        for text, feld in ((f"{PROGRAMM} · {COPYRIGHT} · {r.titel}\tSeite ", "PAGE"), (" von ", "NUMPAGES")):
            lauf = fuss.add_run(text)
            lauf.font.size = Pt(8)
            lauf.font.color.rgb = grau
            _feld(fuss, feld)

    doc.add_heading(r.titel, level=1)
    zeilen = _angaben_zeilen(angaben)
    t = doc.add_table(rows=2, cols=len(zeilen))
    t.style = "Table Grid"
    for i, (k, v) in enumerate(zeilen):
        lauf = t.rows[0].cells[i].paragraphs[0].add_run(k)
        lauf.font.size = Pt(7.5)
        lauf.font.color.rgb = grau
        t.rows[1].cells[i].paragraphs[0].add_run(v).font.size = Pt(9.5)
    doc.add_paragraph()

    nr = [0]

    def ueberschrift(text):
        nr[0] += 1
        doc.add_heading(f"{nr[0]}. {text}", level=2)

    def formel(par, latex):
        png = formel_png(latex, 15, 200)
        w, h = _bildgroesse(png)
        hoehe = Cm(h / 200 * 2.54 * 0.9)
        breite = Cm(w / 200 * 2.54 * 0.9)
        if breite > Cm(13):
            hoehe = int(hoehe * Cm(13) / breite)
            breite = Cm(13)
        par.add_run().add_picture(io.BytesIO(png), width=breite, height=hoehe)

    if "eingaben" in teile and r.eingaben:
        ueberschrift("Eingaben")
        t = doc.add_table(rows=1, cols=3)
        t.style = "Light Grid Accent 1"
        for zelle, text in zip(t.rows[0].cells, ["Größe", "Symbol", "Wert"]):
            zelle.text = text
        for e in r.eingaben:
            z = t.add_row().cells
            z[0].text, z[1].text, z[2].text = e.name, e.symbol, e.text()

    if "ergebnis" in teile and (r.kennwerte or r.nachweise):
        ueberschrift("Ergebnis")
        if r.kennwerte:
            t = doc.add_table(rows=2, cols=len(r.kennwerte))
            t.style = "Light Grid Accent 1"
            for i, (k, v) in enumerate(r.kennwerte):
                t.rows[0].cells[i].text = k
                t.rows[1].cells[i].text = v
                for run in t.rows[1].cells[i].paragraphs[0].runs:
                    run.bold = True
        for n in r.nachweise:
            p = doc.add_paragraph()
            p.add_run(n.beschreibung).bold = True
            p = doc.add_paragraph()
            formel(p, n.formel)
            run = p.add_run("    " + n.text())
            run.bold = True
            run.font.color.rgb = RGBColor(0x16, 0xa3, 0x4a) if n.erfuellt else RGBColor(0xdc, 0x26, 0x26)
            if n.eingesetzt:
                doc.add_paragraph(n.eingesetzt).runs[0].font.size = Pt(8)

    if "rechenweg" in teile and r.schritte:
        ueberschrift("Rechenweg")
        for i, s in enumerate(r.schritte, 1):
            p = doc.add_paragraph()
            p.add_run(f"{nr[0]}.{i} {s.beschreibung}").bold = True
            p = doc.add_paragraph()
            formel(p, s.formel)
            run = p.add_run(f"    =  {s.ergebnis_text()}")
            run.bold = True
            if s.eingesetzt:
                p = doc.add_paragraph(s.eingesetzt)
                p.runs[0].font.size = Pt(8)
                p.runs[0].font.color.rgb = RGBColor(0x60, 0x60, 0x60)

    if "tabelle" in teile and r.tabelle:
        tab = r.tabelle
        ueberschrift(tab["titel"])
        t = doc.add_table(rows=1, cols=len(tab["spalten"]))
        t.style = "Light Grid Accent 1"
        for zelle, text in zip(t.rows[0].cells, tab["spalten"]):
            zelle.text = text
        for i, zeile in enumerate(tab["zeilen"]):
            zellen = t.add_row().cells
            for zelle, text in zip(zellen, zeile):
                zelle.text = text
                if i == tab.get("markiert"):
                    for run in zelle.paragraphs[0].runs:
                        run.bold = True

    if "diagramm" in teile and r.plot:
        png = diagramm_png(r.plot)
        if png:
            ueberschrift("Diagramm / Skizze")
            w, h = _bildgroesse(png)
            if 16 * h / w > 15:   # hohe Skizzen auf die Seite begrenzen
                doc.add_picture(io.BytesIO(png), height=Cm(15))
            else:
                doc.add_picture(io.BytesIO(png), width=Cm(16))
            doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER

    if "hinweise" in teile and r.hinweise:
        ueberschrift("Hinweise")
        for h in r.hinweise:
            doc.add_paragraph(h, style="List Bullet")

    zeichen = _formelzeichen(r) if "formelzeichen" in teile else []
    if zeichen:
        ueberschrift("Formelzeichen")
        t = doc.add_table(rows=1, cols=2)
        t.style = "Light Grid Accent 1"
        t.rows[0].cells[0].text, t.rows[0].cells[1].text = "Zeichen", "Bedeutung"
        for (b, i), txt in zeichen:
            c = t.add_row().cells
            absatz = c[0].paragraphs[0]
            absatz.add_run(b)
            if i:
                absatz.add_run(i).font.subscript = True
            c[1].text = txt

    if anlagen:
        ueberschrift("Anlagen")
        for i, a in enumerate(anlagen, 1):
            p = doc.add_paragraph()
            p.add_run(f"Anlage {i}: ").bold = True
            p.add_run(a["name"])
            if a["art"] == "bild":
                if 16 * a["hoehe"] / a["breite"] > 20:
                    doc.add_picture(io.BytesIO(a["bild"]), height=Cm(20))
                else:
                    doc.add_picture(io.BytesIO(a["bild"]), width=Cm(16))
                doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
            else:
                lauf = p.add_run(" – Datei kann in Word nicht eingebettet werden, bitte separat beilegen "
                                 "(im PDF-Export wird sie mitgeliefert).")
                lauf.font.size = Pt(8.5)
                lauf.font.color.rgb = grau

    doc.save(pfad)


def text_zusammenfassung(r: Rechnung) -> str:
    """Kurze Klartext-Zusammenfassung (z. B. für die Zwischenablage)."""
    zeilen = [r.titel, ""]
    zeilen += [f"{e.name} {e.symbol}: {e.text()}" for e in r.eingaben]
    zeilen.append("")
    zeilen += [f"{s.beschreibung}: {s.symbol.strip(chr(92))} = {s.ergebnis_text()}" for s in r.schritte]
    zeilen += [f"{n.beschreibung}: {n.text()}" for n in r.nachweise]
    return "\n".join(zeilen)


__all__ = ["als_pdf", "als_docx", "text_zusammenfassung", "fmt", "TEILE", "verfuegbare_teile", "ANGABEN",
           "anhaenge_ordnen", "BILD_ENDUNGEN"]
