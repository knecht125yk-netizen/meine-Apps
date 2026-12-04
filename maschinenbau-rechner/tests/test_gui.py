"""Rauchtest der Desktop-Oberfläche (ohne Bildschirm)."""
import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
QtWidgets = pytest.importorskip("PySide6.QtWidgets")
from PySide6.QtCore import QStandardPaths  # noqa: E402


@pytest.fixture(scope="module")
def app():
    QStandardPaths.setTestModeEnabled(True)   # Einstellungen nicht im echten Benutzerordner
    a = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    yield a


def _fenster():
    from mbrechner import gui
    return gui.Hauptfenster()


def test_animierte_diagramme_und_standard(app):
    from mbrechner import animation
    f = _fenster()
    assert animation.verfuegbar()
    for seite in f.rechenseiten:
        assert seite.rechnung is not None, seite.titel
        if seite.rechnung.plot:
            assert seite.dia is not None and seite.dia.bild() is not None, seite.titel
        else:
            assert seite.dia_karte.isHidden(), seite.titel   # keine leere Diagrammkarte

    zyl = next(s for s in f.rechenseiten if s.titel == "Pneumatikzylinder")
    zyl.widgets["g"].setCurrentText("Ø 80 (Stange Ø 25)")
    zyl.widgets["p"].setzen(7.0)
    zyl.als_standard()
    zyl.widgets["p"].setzen(3.0)
    zyl.zuruecksetzen()
    assert zyl.widgets["p"].wert() == 7.0
    # Klick im Diagramm wählt eine Baugröße
    zyl._diagramm_aktion({"typ": "auswahl", "key": "g", "wert": "Ø 100 (Stange Ø 25)"})
    assert zyl.widgets["g"].currentText() == "Ø 100 (Stange Ø 25)"
    # andere Baureihe → nur deren Baugrößen, nächstgelegene wird gewählt
    zyl.widgets["reihe"].setCurrentText("Festo DSNU · SMC C85 (ISO 6432, rund)")
    zyl.aktualisieren()
    assert zyl.widgets["g"].count() == 6 and zyl.widgets["g"].currentText() == "Ø 25 (Stange Ø 10)"
    zyl.widgets["reihe"].setCurrentText("Festo DSBC · SMC CP96/C96 (ISO 15552)")
    zyl.aktualisieren()
    zyl.widgets["g"].setCurrentText("Ø 100 (Stange Ø 25)")
    zyl.aktualisieren()
    f._alles_merken()
    f.close()

    f2 = _fenster()   # Neustart: letzte Werte und eigener Standard sind wieder da
    zyl2 = next(s for s in f2.rechenseiten if s.titel == "Pneumatikzylinder")
    assert zyl2.widgets["g"].currentText() == "Ø 100 (Stange Ø 25)"
    assert f2.einst.hat_eigenen_standard(zyl2.seite)
    f2.einst.standard_loeschen(zyl2.seite)
    f2.einst.daten["seiten"].clear()
    f2.einst_speichern()
    f2.close()


def test_startseite_und_export_auswahl(app, tmp_path, monkeypatch):
    from mbrechner import gui
    f = _fenster()
    assert f.stack.currentWidget() is f.startseite          # Start mit der Startseite
    f.zeige("Hydraulikzylinder")
    seite = f.stack.currentWidget()
    assert seite.titel == "Hydraulikzylinder" and seite.rechnung.export_auswahl
    assert "Rechenweg anzeigen" in seite.ausgabe.toHtml()   # Rechenweg zunächst eingeklappt
    seite._link(gui.QUrl("rechenweg:umschalten"))
    assert "Rechenweg ausblenden" in seite.ausgabe.toHtml()
    assert seite._legenden                                    # Formel-Erklärungen vorhanden
    # Export-Dialog: Angaben eintragen, ein Bild anhängen, nur ausgewählte Teile
    from PIL import Image
    bild = str(tmp_path / "foto.png")
    Image.new("RGB", (60, 40), "red").save(bild)
    seite._anhaenge = [bild]

    def ausfuellen(dlg):
        for e, text in zip(dlg.findChildren(gui.QLineEdit), ("Halle 3", "Pos. 7", "Max Muster")):
            e.setText(text)
        for c in dlg.findChildren(gui.QCheckBox):
            c.setChecked(c.property("teil") in ("eingaben", "tabelle"))
        return gui.QDialog.Accepted

    monkeypatch.setattr(gui.QDialog, "exec", ausfuellen)
    ziel = str(tmp_path / "h.pdf")
    monkeypatch.setattr(gui.QFileDialog, "getSaveFileName", lambda *a, **k: (ziel, ""))
    monkeypatch.setattr(gui.QMessageBox, "question", lambda *a, **k: gui.QMessageBox.No)
    seite.exportieren("pdf")
    assert open(ziel, "rb").read(4) == b"%PDF"
    from pypdf import PdfReader
    text = "".join(p.extract_text() for p in PdfReader(ziel).pages)
    assert "Pos. 7" in text and "Max Muster" in text and "foto.png" in text and "Rechenweg" not in text
    assert f.einst.angaben()["bearbeiter"] == "Max Muster"
    f.einst.daten["seiten"].clear()
    f.einst_speichern()
    f.close()
