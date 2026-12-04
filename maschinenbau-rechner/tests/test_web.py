"""Tests für die Web-Brücke (läuft im Browser in Pyodide, hier mit normalem Python geprüft)."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "web"))
import bruecke  # noqa: E402


def _standard(p, masse):
    if p["typ"] == "profil":
        name = p["std"]
        return {"profil": name, "masse": {m["key"]: m["std"] for m in masse[name]}}
    return p["std"]


def test_meta_vollstaendig():
    meta = json.loads(bruecke.meta())
    titel = [s["titel"] for s in meta["seiten"]]
    assert "Zahnräder" in titel and "Biegung" in titel
    assert all(s["gruppe"] for s in meta["seiten"])
    assert len(meta["werkstoffe"]) >= 10


@pytest.mark.parametrize("index", range(len(bruecke.SEITEN)))
def test_jede_seite_rechnet_mit_standardwerten(index):
    meta = json.loads(bruecke.meta())
    seite = meta["seiten"][index]
    roh = {p["key"]: _standard(p, meta["masse"]) for p in seite["params"]}
    d = json.loads(bruecke.rechne(index, json.dumps(roh)))
    assert d["ok"], d
    assert d["schritte"] and set(d["sichtbar"]) == set(roh)
    if d["hat_plot"]:
        assert bruecke.plot_svg().lstrip().startswith(("<?xml", "<svg"))


def test_fehler_wird_gemeldet():
    meta = json.loads(bruecke.meta())
    i = [s["titel"] for s in meta["seiten"]].index("Torsion")
    roh = {p["key"]: _standard(p, meta["masse"]) for p in meta["seiten"][i]["params"]}
    roh["querschnitt"] = {"profil": "Rohr", "masse": {"D": 30, "d": 40}}
    d = json.loads(bruecke.rechne(i, json.dumps(roh)))
    assert not d["ok"] and d["fehler"]


def test_export_im_speicher(tmp_path):
    meta = json.loads(bruecke.meta())
    i = [s["titel"] for s in meta["seiten"]].index("Zahnräder")
    roh = {p["key"]: _standard(p, meta["masse"]) for p in meta["seiten"][i]["params"]}
    assert json.loads(bruecke.rechne(i, json.dumps(roh)))["ok"]
    name, daten = bruecke.exportiere("pdf", "Test")
    assert name.endswith(".pdf") and daten[:4] == b"%PDF"


def test_alle_rechenmodule_im_webpaket():
    """Jedes Modul der Rechenlogik muss in der Web-Bauliste stehen (sonst scheitert der Import im Browser)."""
    import bauen
    projekt = Path(__file__).resolve().parents[1] / "mbrechner"
    nur_desktop = {"gui.py", "animation.py", "einstellungen.py"}
    fehlend = {p.name for p in projekt.glob("*.py")} - nur_desktop - {Path(d).name for d in bauen.PYTHON_DATEIEN}
    assert not fehlend, f"in web/bauen.py fehlen: {sorted(fehlend)}"
