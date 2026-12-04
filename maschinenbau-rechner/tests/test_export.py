import io

import pytest
from matplotlib import mathtext
from matplotlib.font_manager import FontProperties

from mbrechner import formeln as f
from mbrechner.export import als_docx, als_pdf
from mbrechner.profile import berechne
from mbrechner.werkstoffe import werkstoff

S235 = werkstoff("S235JR")


def alle_rechnungen():
    q = berechne("Rechteck", {"b": 20, "h": 40})
    rund = berechne("Rund", {"d": 30})
    rs = [f.biegung(lf, 1000 if "Einzel" in lf else 2, 1000, 300, q, S235) for lf in f.LASTFAELLE]
    rs += [f.knickung(k, 1000, 5000, rund, S235) for k in (1, 2, 3, 4)]
    rs += [f.knickung(2, 300, 5000, rund, werkstoff("EN AW-6082 T6"))]
    rs += [f.zug_druck(-1000, 500, q, S235), f.torsion(100, 500, rund, S235),
           f.schub(f.SCHUBARTEN[0], 1000, rund, S235, 2), f.schub(f.SCHUBARTEN[1], 1000, q, S235),
           f.schub(f.SCHUBARTEN[1], 1000, berechne("I-Profil", {"h": 200, "b": 100, "s": 5.6, "t": 8.5}), S235),
           f.flaechenpressung(f.PRESSUNGSARTEN[0], 1000, 10, 20, 100),
           f.flaechenpressung(f.PRESSUNGSARTEN[1], 1000, 10, 20, 100),
           f.vergleichsspannung(100, 20, 30, S235), f.schraube("M10", "8.8", 1000, 2000, 2),
           f.welle(5, 1000, 30, 30, S235), f.passfeder(40, 200, 50),
           f.sicherheitsnachweis(100, f.GRENZEN[1], S235, 2),
           f.zahnrad(5.5, 1450, 2, 20, 61, 25, 0, "16MnCr5 (einsatzgehärtet)", "42CrMo4 (vergütet)"),
           f.zahnrad(10, 1000, 3, 25, 50, 40, 15, "C45E (vergütet)", "C45E (vergütet)"),
           f.zylinder("Pneumatik", 6, 50, 20, 100, 3000, f.RICHTUNGEN[0], 0.9),
           f.zylinder("Hydraulik", 160, 63, 36, 300, 50000, f.RICHTUNGEN[1], 0.95, Q_lmin=40)]
    rs += [f.querschnittswerte(p, berechne(p, {"b": 20, "h": 40, "d": 20, "D": 40, "s": 5, "t": 8}).masse)
           for p in ("Rechteck", "Rund", "Rohr", "I-Profil", "U-Profil")]
    return rs


def test_alle_formeln_sind_gueltiges_mathtext():
    for r in alle_rechnungen():
        formeln = [s.formel for s in r.schritte] + [n.formel for n in r.nachweise]
        for latex in formeln:
            mathtext.math_to_image(f"${latex}$", io.BytesIO(), prop=FontProperties(size=12), format="png")


@pytest.mark.parametrize("idx", [0, 4, 9, 13, 16, 21, 22, 23, 24])
def test_export_pdf_und_docx(tmp_path, idx):
    r = alle_rechnungen()[idx]
    als_pdf(r, str(tmp_path / "r.pdf"))
    als_docx(r, str(tmp_path / "r.docx"))
    assert (tmp_path / "r.pdf").read_bytes()[:4] == b"%PDF"
    assert (tmp_path / "r.docx").stat().st_size > 5000


def test_export_hohe_skizze(tmp_path):
    """Lange, schlanke Körper ergeben hohe Skizzen – sie müssen trotzdem auf die Seite passen."""
    from mbrechner import geometrie as geo
    w = dict(D=20, d=10, a=20, b=20, h=2000, t=2, sw=10)
    for form in geo.KOERPER:
        r = geo.koerper(form, w, "Stahl – 7,85 g/cm³")
        als_pdf(r, str(tmp_path / "k.pdf"))
        als_docx(r, str(tmp_path / "k.docx"))


def _testbild(fmt="PNG", groesse=(300, 200)):
    from PIL import Image
    buf = io.BytesIO()
    Image.new("RGB", groesse, (37, 99, 235)).save(buf, fmt)
    return buf.getvalue()


def _test_pdf():
    from reportlab.pdfgen import canvas
    buf = io.BytesIO()
    c = canvas.Canvas(buf)
    for i in range(2):
        c.drawString(100, 700, f"Datenblatt Seite {i + 1}")
        c.showPage()
    c.save()
    return buf.getvalue()


def test_export_angaben_und_anhaenge(tmp_path):
    """Projekt, Bauteil, Bearbeiter erscheinen im Bericht; Bilder werden eingefügt, PDFs angehängt,
    andere Dateien in das PDF eingebettet (Word: nur aufgelistet)."""
    from pypdf import PdfReader
    r = alle_rechnungen()[0]
    anh = [("foto.jpg", _testbild("JPEG", (400, 900))), ("skizze.png", _testbild()),
           ("datenblatt.pdf", _test_pdf()), ("liste.xlsx", b"PK\x03\x04 beliebige Datei")]
    pdf = tmp_path / "a.pdf"
    als_pdf(r, str(pdf), "Anlage 7", None, "Pos. 12 – Konsole", "Max Muster", anh)
    reader = PdfReader(str(pdf))
    text = "".join(p.extract_text() for p in reader.pages)
    for s in ("Anlage 7", "Pos. 12 – Konsole", "Max Muster", "Bauteil / Position", "Anlagen", "foto.jpg",
              "Datenblatt Seite 2"):
        assert s in text, s
    assert "liste.xlsx" in reader.attachments
    docx = tmp_path / "a.docx"
    als_docx(r, str(docx), "Anlage 7", None, "Pos. 12", "Max Muster", anh)
    from docx import Document
    d = Document(str(docx))
    alles = "\n".join(p.text for p in d.paragraphs) + "".join(c.text for t in d.tables for row in t.rows for c in row.cells)
    assert "Max Muster" in alles and "Pos. 12" in alles and "datenblatt.pdf" in alles
    assert len(d.inline_shapes) >= 3   # Formeln/Diagramm + 2 Bilder


def test_export_kaputtes_bild_wird_datei(tmp_path):
    r = alle_rechnungen()[0]
    als_pdf(r, str(tmp_path / "b.pdf"), anhaenge=[("kaputt.png", b"kein Bild")])
    from pypdf import PdfReader
    assert "kaputt.png" in PdfReader(str(tmp_path / "b.pdf")).attachments
