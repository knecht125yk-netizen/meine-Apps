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
        assert seite.dia is not None and seite.dia.bild() is not None, seite.titel

    zyl = next(s for s in f.rechenseiten if s.titel == "Pneumatikzylinder")
    zyl.widgets["g"].setCurrentText("Ø 80 / Kolbenstange Ø 25")
    zyl.widgets["p"].setzen(7.0)
    zyl.als_standard()
    zyl.widgets["p"].setzen(3.0)
    zyl.zuruecksetzen()
    assert zyl.widgets["p"].wert() == 7.0
    # Klick im Diagramm wählt eine Baugröße
    zyl._diagramm_aktion({"typ": "auswahl", "key": "g", "wert": "Ø 100 / Kolbenstange Ø 25"})
    assert zyl.widgets["g"].currentText() == "Ø 100 / Kolbenstange Ø 25"
    f._alles_merken()
    f.close()

    f2 = _fenster()   # Neustart: letzte Werte und eigener Standard sind wieder da
    zyl2 = next(s for s in f2.rechenseiten if s.titel == "Pneumatikzylinder")
    assert zyl2.widgets["g"].currentText() == "Ø 100 / Kolbenstange Ø 25"
    assert f2.einst.hat_eigenen_standard(zyl2.seite)
    f2.einst.standard_loeschen(zyl2.seite)
    f2.einst.daten["seiten"].clear()
    f2.einst_speichern()
    f2.close()
