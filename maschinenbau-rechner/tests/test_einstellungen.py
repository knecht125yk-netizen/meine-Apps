import json

import pytest

from mbrechner.einstellungen import FORMAT, Einstellungen, pruefen, slug, werkswerte
from mbrechner.seiten import seiten

SEITEN = seiten()
ZYL = next(s for s in SEITEN if s.titel == "Pneumatikzylinder")
KNICK = next(s for s in SEITEN if s.titel == "Knickung")


def test_slug_wie_web():
    assert slug("Zug / Druck") == "zug-druck"
    assert slug("Flächenträgheitsmomente") == "flaechentraegheitsmomente"
    assert slug("Zahnräder") == "zahnraeder"


def test_pruefen_verwirft_ungueltiges():
    w = pruefen(ZYL, {"p": 7.5, "F": -5, "g": "gibt es nicht", "unbekannt": 1, "eta": True})
    std = werkswerte(ZYL)
    assert w["p"] == 7.5            # gültig
    assert w["F"] == std["F"]       # außerhalb der Grenzen
    assert w["g"] == std["g"]       # keine gültige Option
    assert w["eta"] == std["eta"]   # bool ist keine Zahl
    assert "unbekannt" not in w


def test_profil_werte():
    w = pruefen(KNICK, {"querschnitt": {"profil": "Rund", "alle": {"Rund": {"d": 42}, "Rohr": {"D": "x"}}}})
    assert w["querschnitt"]["profil"] == "Rund"
    assert w["querschnitt"]["alle"]["Rund"]["d"] == 42
    assert w["querschnitt"]["alle"]["Rohr"]["D"] == werkswerte(KNICK)["querschnitt"]["alle"]["Rohr"]["D"]


def test_standard_und_werte_dauerhaft(tmp_path):
    pfad = str(tmp_path / "a" / "einstellungen.json")
    e = Einstellungen(pfad, SEITEN)
    assert not e.hat_eigenen_standard(ZYL)
    eigen = dict(werkswerte(ZYL), p=8.0, g="Ø 80 (Stange Ø 25)")
    e.standard_speichern(ZYL, eigen)
    e.werte_merken(ZYL, dict(eigen, F=1234.0))
    e.projekt = "Halle 3"
    e.angaben_setzen({"bauteil": "Pos. 7", "bearbeiter": "M. Muster", "fremd": "x"})
    e.speichern()

    neu = Einstellungen(pfad, SEITEN)            # „Programm neu gestartet“
    assert neu.hat_eigenen_standard(ZYL)
    assert neu.standard(ZYL)["g"] == "Ø 80 (Stange Ø 25)"
    assert neu.werte(ZYL)["F"] == 1234.0
    assert neu.projekt == "Halle 3"
    assert neu.angaben() == {"projekt": "Halle 3", "bauteil": "Pos. 7", "bearbeiter": "M. Muster"}
    neu.standard_loeschen(ZYL)
    assert neu.standard(ZYL) == werkswerte(ZYL)


def test_sichern_und_laden(tmp_path):
    a = Einstellungen(str(tmp_path / "a.json"), SEITEN)
    a.standard_speichern(ZYL, dict(werkswerte(ZYL), p=5.0))
    a.exportieren(str(tmp_path / "backup.json"))
    b = Einstellungen(str(tmp_path / "b.json"), SEITEN)
    assert b.importieren(str(tmp_path / "backup.json")) == 1
    assert b.standard(ZYL)["p"] == 5.0
    (tmp_path / "falsch.json").write_text(json.dumps({"format": "etwas anderes"}))
    with pytest.raises(ValueError):
        b.importieren(str(tmp_path / "falsch.json"))


def test_kaputte_datei_wird_ignoriert(tmp_path):
    pfad = tmp_path / "e.json"
    pfad.write_text("{kaputt")
    e = Einstellungen(str(pfad), SEITEN)
    assert e.werte(ZYL) == werkswerte(ZYL)
    assert e.daten["format"] == FORMAT
