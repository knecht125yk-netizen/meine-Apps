"""Seitendefinitionen des Maschinenbau-Rechners – ohne GUI-Abhängigkeit.

Wird von der Desktop-Oberfläche (PySide6) und der Web-Version (Pyodide im Browser)
gemeinsam genutzt. Jede Seite beschreibt ihre Eingaben und die Rechenfunktion.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Sequence

from . import formeln as fm
from .profile import PROFILE, berechne as profil_berechnen
from .rechnung import Rechnung
from .werkstoffe import werkstoff

# ---------------------------------------------------------------------------
# Parameter-Beschreibungen
# ---------------------------------------------------------------------------


@dataclass
class Zahl:
    key: str
    label: str
    einheit: str
    std: float
    min: float
    max: float
    nachkomma: int = 1
    log: bool = False
    sichtbar: Optional[Callable[[dict], bool]] = None


@dataclass
class Auswahl:
    key: str
    label: str
    optionen: Sequence[str]
    std: Optional[str] = None
    sichtbar: Optional[Callable[[dict], bool]] = None


@dataclass
class Profil:
    key: str = "querschnitt"
    nur: Sequence[str] = field(default_factory=lambda: list(PROFILE))
    std: str = "Rechteck"
    sichtbar: Optional[Callable[[dict], bool]] = None


@dataclass
class Material:
    key: str = "werkstoff"
    std: str = "S235JR"
    sichtbar: Optional[Callable[[dict], bool]] = None


# ---------------------------------------------------------------------------
# Seitendefinitionen
# ---------------------------------------------------------------------------

PNEU = {fm.baugroesse_text(D, d): (D, d) for D, d in fm.PNEUMATIK_BAUGROESSEN.items()}
HYD = {fm.baugroesse_text(D, d): (D, d) for D, d in fm.HYDRAULIK_BAUGROESSEN.items()}
PNEU_STD = fm.baugroesse_text(50, 20)
HYD_STD = fm.baugroesse_text(63, 36)


def _roh():
    LF = fm.LASTFAELLE
    euler_namen = [v[0] for v in fm.EULERFAELLE.values()]
    return [
        ("Biegung", "Biegespannung, Durchbiegung und Biegelinie für Einfeld- und Kragträger.", [
            Auswahl("lastfall", "Lastfall", LF),
            Zahl("F", "Einzellast F", "N", 1000, 1, 1e6, 0, log=True, sichtbar=lambda w: "Einzellast" in w["lastfall"]),
            Zahl("q", "Streckenlast q", "N/mm", 2, 0.01, 1000, 2, log=True, sichtbar=lambda w: "Strecken" in w["lastfall"]),
            Zahl("l", "Länge l", "mm", 1000, 10, 20000, 0, log=True),
            Zahl("a", "Lastabstand a", "mm", 500, 0, 20000, 0, sichtbar=lambda w: w["lastfall"] == LF[0]),
            Profil(), Material(), Zahl("S", "erf. Sicherheit S", "", 1.5, 1, 5, 2),
        ], lambda w: fm.biegung(w["lastfall"], w["F"] if "Einzellast" in w["lastfall"] else w["q"],
                                w["l"], w["a"], w["querschnitt"], w["werkstoff"], w["S"])),
        ("Knickung", "Euler (elastisch) und Tetmajer/Johnson (unelastisch) mit Schlankheitsgrad.", [
            Auswahl("fall", "Eulerfall", euler_namen, euler_namen[1]),
            Zahl("l", "Stablänge l", "mm", 1500, 10, 20000, 0, log=True),
            Zahl("F", "Druckkraft F", "N", 10000, 1, 5e6, 0, log=True),
            Profil(std="Rohr"), Material(), Zahl("S", "erf. Sicherheit S", "", 3.0, 1, 10, 2),
        ], lambda w: fm.knickung(euler_namen.index(w["fall"]) + 1, w["l"], w["F"], w["querschnitt"],
                                 w["werkstoff"], w["S"])),
        ("Zug / Druck", "Normalspannung, Dehnung und Längenänderung. Druck = negative Kraft.", [
            Zahl("F", "Kraft F (Zug +, Druck −)", "N", 10000, -1e6, 1e6, 0),
            Zahl("l", "Länge l", "mm", 1000, 1, 20000, 0, log=True),
            Profil(std="Rund"), Material(), Zahl("S", "erf. Sicherheit S", "", 1.5, 1, 5, 2),
        ], lambda w: fm.zug_druck(w["F"], w["l"], w["querschnitt"], w["werkstoff"], w["S"])),
        ("Torsion", "Torsionsspannung und Verdrehwinkel für Voll- und Hohlwellen.", [
            Zahl("Mt", "Torsionsmoment Mt", "N·m", 100, 0.1, 1e5, 1, log=True),
            Zahl("l", "Länge l", "mm", 500, 1, 10000, 0, log=True),
            Profil(nur=["Rund", "Rohr"], std="Rund"), Material(std="E335"),
            Zahl("S", "erf. Sicherheit S", "", 1.5, 1, 5, 2),
        ], lambda w: fm.torsion(w["Mt"], w["l"], w["querschnitt"], w["werkstoff"], w["S"])),
        ("Schub / Abscheren", "Abscherung von Bolzen/Stiften und Querkraftschub in Trägern.", [
            Auswahl("art", "Art", fm.SCHUBARTEN),
            Zahl("F", "Querkraft F", "N", 5000, 1, 1e6, 0, log=True),
            Zahl("n", "Anzahl Scherflächen n", "", 1, 1, 10, 0, sichtbar=lambda w: w["art"] == fm.SCHUBARTEN[0]),
            Profil(std="Rund"), Material(), Zahl("S", "erf. Sicherheit S", "", 1.5, 1, 5, 2),
        ], lambda w: fm.schub(w["art"], w["F"], w["querschnitt"], w["werkstoff"], int(w["n"]), w["S"])),
        ("Flächenpressung", "Pressung an ebenen Flächen und projizierten Flächen (Bolzen, Lager).", [
            Auswahl("art", "Art", fm.PRESSUNGSARTEN),
            Zahl("F", "Kraft F", "N", 10000, 1, 1e6, 0, log=True),
            Zahl("b", "Breite b / Durchmesser d", "mm", 20, 0.5, 1000, 1, log=True),
            Zahl("l", "Länge l", "mm", 30, 0.5, 2000, 1, log=True),
            Zahl("pzul", "zulässige Pressung p_zul", "N/mm²", 100, 1, 1000, 0, log=True),
        ], lambda w: fm.flaechenpressung(w["art"], w["F"], w["b"], w["l"], w["pzul"])),
        ("Vergleichsspannung", "Von-Mises-Vergleichsspannung (GEH) mit Hauptspannungen und Mohrschem Kreis.", [
            Zahl("sx", "Normalspannung σx", "N/mm²", 120, -1000, 1000, 1),
            Zahl("sy", "Normalspannung σy", "N/mm²", 0, -1000, 1000, 1),
            Zahl("tau", "Schubspannung τ", "N/mm²", 40, -600, 600, 1),
            Material(), Zahl("S", "erf. Sicherheit S", "", 1.5, 1, 5, 2),
        ], lambda w: fm.vergleichsspannung(w["sx"], w["sy"], w["tau"], w["werkstoff"], w["S"])),
        ("Schrauben", "Vorspannkraft, Klemmkraft für Reibschluss und Anziehdrehmoment (vereinfacht nach VDI 2230).", [
            Auswahl("g", "Gewinde", list(fm.GEWINDE.keys()), "M10"),
            Auswahl("k", "Festigkeitsklasse", list(fm.FESTIGKEITSKLASSEN.keys()), "8.8"),
            Zahl("FA", "axiale Betriebskraft (gesamt)", "N", 5000, 0, 1e6, 0),
            Zahl("FQ", "Querkraft (gesamt)", "N", 3000, 0, 1e6, 0),
            Zahl("n", "Anzahl Schrauben", "", 2, 1, 50, 0),
            Zahl("i", "Anzahl Trennfugen", "", 1, 1, 6, 0),
            Zahl("muT", "Reibzahl Trennfuge μT", "", 0.15, 0.05, 0.6, 2),
            Zahl("aA", "Anziehfaktor αA", "", 1.6, 1.0, 4.0, 2),
            Zahl("muG", "Reibzahl Gewinde/Kopf μG", "", 0.12, 0.06, 0.25, 2),
        ], lambda w: fm.schraube(w["g"], w["k"], w["FA"], w["FQ"], int(w["n"]), w["muT"], int(w["i"]),
                                 w["aA"], w["muG"], w["muG"])),
        ("Wellen", "Vollwelle unter Biegung und Torsion, Vergleichsspannung und Mindestdurchmesser.", [
            Zahl("P", "Leistung P", "kW", 7.5, 0.01, 5000, 2, log=True),
            Zahl("n", "Drehzahl n", "1/min", 1450, 1, 30000, 0, log=True),
            Zahl("Mb", "Biegemoment Mb", "N·m", 40, 0, 1e5, 1),
            Zahl("d", "Wellendurchmesser d", "mm", 30, 3, 500, 1, log=True),
            Material(std="E335"),
            Zahl("a0", "Anstrengungsverhältnis α0", "", 0.7, 0.5, 1.0, 2),
            Zahl("S", "erf. Sicherheit S", "", 2.0, 1, 5, 2),
        ], lambda w: fm.welle(w["P"], w["n"], w["Mb"], w["d"], w["werkstoff"], w["a0"], w["S"])),
        ("Passfedern", "Passfeder DIN 6885 Form A – Maße werden automatisch aus dem Wellendurchmesser gewählt.", [
            Zahl("d", "Wellendurchmesser d", "mm", 40, 6.1, 130, 1),
            Zahl("Mt", "Torsionsmoment Mt", "N·m", 200, 0.1, 50000, 1, log=True),
            Zahl("l", "Passfederlänge l", "mm", 50, 5, 500, 0),
            Zahl("pzul", "zulässige Pressung p_zul", "N/mm²", 90, 10, 300, 0),
            Auswahl("anz", "Anzahl Passfedern", ["1", "2"]),
        ], lambda w: fm.passfeder(w["d"], w["Mt"], w["l"], w["pzul"], int(w["anz"]))),
        ("Zahnräder", "Stirnradpaar (gerade oder schräg verzahnt): Geometrie, Kräfte, Zahnfuß- und "
                      "Flankentragfähigkeit, vereinfacht nach DIN 3990.", [
            Zahl("P", "Leistung P", "kW", 5.5, 0.01, 5000, 2, log=True),
            Zahl("n1", "Drehzahl Ritzel n1", "1/min", 1450, 1, 30000, 0, log=True),
            Auswahl("m", "Normalmodul mn", [f"{x:g}" for x in fm.MODULREIHE], "2"),
            Zahl("z1", "Zähnezahl Ritzel z1", "", 20, 6, 200, 0),
            Zahl("z2", "Zähnezahl Rad z2", "", 61, 6, 400, 0),
            Zahl("b", "Zahnbreite b", "mm", 25, 1, 1000, 1, log=True),
            Zahl("beta", "Schrägungswinkel β", "°", 0, 0, 45, 1),
            Auswahl("w1", "Werkstoff Ritzel", list(fm.ZAHNRADWERKSTOFFE), "16MnCr5 (einsatzgehärtet)"),
            Auswahl("w2", "Werkstoff Rad", list(fm.ZAHNRADWERKSTOFFE), "42CrMo4 (flamm-/induktionsgehärtet)"),
            Zahl("KA", "Anwendungsfaktor KA", "", 1.25, 1.0, 3.0, 2),
            Zahl("Kv", "Dynamikfaktor Kv", "", 1.1, 1.0, 2.0, 2),
            Zahl("SF", "erf. Sicherheit Fuß SF", "", 1.5, 1, 5, 2),
            Zahl("SH", "erf. Sicherheit Flanke SH", "", 1.2, 0.8, 3, 2),
        ], lambda w: fm.zahnrad(w["P"], w["n1"], float(w["m"]), round(w["z1"]), round(w["z2"]), w["b"],
                                w["beta"], w["w1"], w["w2"], w["KA"], w["Kv"], w["SF"], w["SH"])),
        ("Flächenträgheitsmomente", "Querschnittswerte für Rechteck, Rund, Rohr, I- und U-Profil.", [
            Profil(),
        ], lambda w: fm.querschnittswerte(w["querschnitt"].profil, w["querschnitt"].masse)),
        ("Pneumatikzylinder", "Doppeltwirkende Pneumatikzylinder (ISO 6432 / ISO 15552): Kräfte, benötigte "
                              "Anzahl je Baugröße und Luftverbrauch.", [
            Auswahl("g", "Baugröße", list(PNEU), PNEU_STD),
            Zahl("p", "Betriebsdruck p", "bar", 6, 0.5, 16, 1),
            Zahl("F", "erforderliche Kraft F_erf", "N", 3000, 1, 1e6, 0, log=True),
            Auswahl("r", "Kraftrichtung", fm.RICHTUNGEN),
            Zahl("hub", "Hub h", "mm", 100, 1, 3000, 0, log=True),
            Zahl("eta", "Wirkungsgrad η", "", 0.9, 0.5, 1.0, 2),
            Zahl("S", "Sicherheitszuschlag S", "", 1.2, 1.0, 3.0, 2),
            Zahl("n", "Doppelhübe pro Minute", "1/min", 10, 0.1, 600, 1, log=True),
        ], lambda w: fm.zylinder("Pneumatik", w["p"], *PNEU[w["g"]], w["hub"], w["F"], w["r"], w["eta"],
                                 w["S"], spiele_min=w["n"])),
        ("Hydraulikzylinder", "Doppeltwirkende Hydraulikzylinder (ISO 3320): Kräfte, benötigte Anzahl je "
                              "Baugröße, Geschwindigkeiten und Leistung.", [
            Auswahl("g", "Baugröße", list(HYD), HYD_STD),
            Zahl("p", "Betriebsdruck p", "bar", 160, 5, 400, 0, log=True),
            Zahl("F", "erforderliche Kraft F_erf", "N", 50000, 10, 1e7, 0, log=True),
            Auswahl("r", "Kraftrichtung", fm.RICHTUNGEN),
            Zahl("hub", "Hub h", "mm", 300, 1, 5000, 0, log=True),
            Zahl("eta", "Wirkungsgrad η", "", 0.95, 0.5, 1.0, 2),
            Zahl("S", "Sicherheitszuschlag S", "", 1.1, 1.0, 3.0, 2),
            Zahl("Q", "Förderstrom Q", "l/min", 40, 0.5, 2000, 1, log=True),
        ], lambda w: fm.zylinder("Hydraulik", w["p"], *HYD[w["g"]], w["hub"], w["F"], w["r"], w["eta"],
                                 w["S"], Q_lmin=w["Q"])),
        ("Sicherheitsnachweis", "Allgemeiner Nachweis: vorhandene Spannung gegen Werkstoffkennwert.", [
            Zahl("s", "vorhandene Spannung σ", "N/mm²", 120, 0.1, 2000, 1, log=True),
            Auswahl("g", "Grenzwert", fm.GRENZEN), Material(),
            Zahl("S", "erf. Sicherheit S", "", 1.5, 1, 10, 2),
        ], lambda w: fm.sicherheitsnachweis(w["s"], w["g"], w["werkstoff"], w["S"])),
    ]


# ---------------------------------------------------------------------------
# Gruppierung für die Navigation
# ---------------------------------------------------------------------------

GRUPPEN = {
    "Grundbeanspruchungen": ["Zug / Druck", "Biegung", "Torsion", "Schub / Abscheren", "Flächenpressung"],
    "Festigkeit & Stabilität": ["Knickung", "Vergleichsspannung", "Sicherheitsnachweis"],
    "Maschinenelemente": ["Schrauben", "Wellen", "Passfedern", "Zahnräder"],
    "Fluidtechnik": ["Pneumatikzylinder", "Hydraulikzylinder"],
    "Querschnitte & Werkstoffe": ["Flächenträgheitsmomente"],
}


@dataclass
class Seite:
    titel: str
    beschreibung: str
    params: list
    rechne: Callable[[dict], Rechnung]
    gruppe: str = ""


def seiten() -> List[Seite]:
    """Alle Rechenseiten in Navigationsreihenfolge (nach Gruppen sortiert)."""
    nach_titel = {t: Seite(t, b, p, fn) for t, b, p, fn in _roh()}
    out = []
    for gruppe, titel in GRUPPEN.items():
        for t in titel:
            s = nach_titel.pop(t)
            s.gruppe = gruppe
            out.append(s)
    for s in nach_titel.values():   # nicht zugeordnete Seiten ans Ende
        s.gruppe = "Weitere"
        out.append(s)
    return out


def werte_umwandeln(seite: Seite, roh: dict) -> dict:
    """Rohwerte (Zahlen, Texte, Profilname + Maße, Werkstoffname) in Rechenobjekte umwandeln.

    Profil: ``{"profil": "Rohr", "masse": {"D": 40, "d": 30}}``, Werkstoff: Name als Text.
    """
    werte = {}
    for p in seite.params:
        v = roh[p.key]
        if isinstance(p, Profil):
            werte[p.key] = profil_berechnen(v["profil"], {k: float(x) for k, x in v["masse"].items()})
        elif isinstance(p, Material):
            werte[p.key] = werkstoff(v)
        elif isinstance(p, Zahl):
            werte[p.key] = float(v)
        else:
            werte[p.key] = v
    return werte


def sichtbarkeit(seite: Seite, werte: dict) -> Dict[str, bool]:
    return {p.key: bool(p.sichtbar(werte)) if p.sichtbar else True for p in seite.params}
