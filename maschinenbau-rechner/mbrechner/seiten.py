"""Seitendefinitionen des Maschinenbau-Rechners – ohne GUI-Abhängigkeit.

Wird von der Desktop-Oberfläche (PySide6) und der Web-Version (Pyodide im Browser)
gemeinsam genutzt. Jede Seite beschreibt ihre Eingaben und die Rechenfunktion.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Sequence

from . import formeln as fm
from . import geometrie as geo
from . import statik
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
    # Bezeichnung/Einheit, die von anderen Eingaben abhängen (z. B. Maße je Form, Lasteinheit)
    label_von: Optional[Callable[[dict], str]] = None
    einheit_von: Optional[Callable[[dict], str]] = None


@dataclass
class Auswahl:
    key: str
    label: str
    optionen: Sequence[str]            # alle möglichen Einträge (zum Prüfen gespeicherter Werte)
    std: Optional[str] = None
    sichtbar: Optional[Callable[[dict], bool]] = None
    # Einträge, die abhängig von anderen Eingaben angeboten werden (z. B. Baugrößen einer Baureihe)
    optionen_von: Optional[Callable[[dict], Sequence[str]]] = None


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

def _eigene(w):
    return w.get("reihe") == fm.EIGENE_ABMESSUNGEN


def _zylinder_params(medium: str) -> list:
    hyd = medium == "Hydraulik"
    reihen = list(fm.baureihen(medium))
    reihe_std = reihen[0]
    groesse_std = fm.groesse_text(63, 28) if hyd else fm.groesse_text(50, 20)
    params = [
        Auswahl("reihe", "Baureihe", reihen, reihe_std),
        Auswahl("g", "Baugröße", fm.alle_groessen_texte(medium), groesse_std,
                sichtbar=lambda w: not _eigene(w),
                optionen_von=lambda w: fm.groessen_texte(medium, w["reihe"])),
        Zahl("D", "Kolben-Ø D", "mm", 63 if hyd else 50, 4, 500, 1, sichtbar=_eigene),
        Zahl("d", "Kolbenstangen-Ø d", "mm", 28 if hyd else 20, 1, 400, 1, sichtbar=_eigene),
    ]
    if hyd:
        params += [Zahl("p", "Betriebsdruck p", "bar", 160, 5, 400, 0, log=True),
                   Zahl("F", "erforderliche Kraft F_erf", "N", 50000, 10, 1e7, 0, log=True)]
    else:
        params += [Zahl("p", "Betriebsdruck p", "bar", 6, 0.5, 16, 1),
                   Zahl("F", "erforderliche Kraft F_erf", "N", 3000, 1, 1e6, 0, log=True)]
    params += [
        Auswahl("r", "Kraftrichtung", fm.RICHTUNGEN),
        Zahl("hub", "Hub h", "mm", 300 if hyd else 100, 1, 5000 if hyd else 3000, 0, log=True),
        Zahl("eta", "Wirkungsgrad η", "", 0.95 if hyd else 0.9, 0.5, 1.0, 2),
        Zahl("S", "Sicherheitszuschlag S", "", 1.1 if hyd else 1.2, 1.0, 10, 2),
    ]
    params.append(Zahl("Q", "Förderstrom Q", "l/min", 40, 0.5, 2000, 1, log=True) if hyd else
                  Zahl("n", "Doppelhübe pro Minute", "1/min", 10, 0.1, 600, 1, log=True))
    return params


def _zylinder_rechnen(medium: str, w: dict):
    if _eigene(w):
        D, d = w["D"], w["d"]
    else:
        g = w["g"]
        if g not in fm.groessen_texte(medium, w["reihe"]):   # Baugröße passt nicht zur Baureihe
            g = fm.groessen_texte(medium, w["reihe"])[0]
        D, d = fm.groesse_lesen(g)
    zusatz = {"Q_lmin": w["Q"]} if medium == "Hydraulik" else {"spiele_min": w["n"]}
    return fm.zylinder(medium, w["p"], D, d, w["hub"], w["F"], w["r"], w["eta"], w["S"],
                       baureihe=w["reihe"], **zusatz)


def _auflager_params() -> list:
    E = lambda w: w["einheit"]
    lasten = lambda i: (lambda w: w["anz"] != "keine" and int(w["anz"]) >= i)
    params = [
        Auswahl("annahme", "Rahmen", statik.ANNAHMEN),
        Auswahl("zug", "Auflager", statik.ZUG),
        Auswahl("einheit", "Einheit der Lasten", list(statik.LAST_EINHEITEN), "kg"),
        Zahl("a", "Auflagerabstand a (x)", "mm", 1200, 1, 50000, 0, log=True),
        Zahl("b", "Auflagerabstand b (y)", "mm", 800, 1, 50000, 0, log=True),
        Zahl("G", "Eigengewicht G", "kg", 400, 0, 1e7, 1, einheit_von=E),
        Zahl("xG", "Schwerpunkt G: x", "mm", 600, -50000, 50000, 0),
        Zahl("yG", "Schwerpunkt G: y", "mm", 400, -50000, 50000, 0),
        Auswahl("anz", "Anzahl Zusatzlasten", ["keine", "1", "2", "3"], "1"),
    ]
    for i, (F, x, y) in enumerate([(200, 950, 300), (150, 300, 600), (100, 600, 650)], 1):
        params += [
            Zahl(f"F{i}", f"Last {i}: F{i}", "kg", F, -1e7, 1e7, 1, sichtbar=lasten(i), einheit_von=E),
            Zahl(f"x{i}", f"Last {i}: Lage x{i}", "mm", x, -50000, 50000, 0, sichtbar=lasten(i)),
            Zahl(f"y{i}", f"Last {i}: Lage y{i}", "mm", y, -50000, 50000, 0, sichtbar=lasten(i)),
        ]
    params.append(Zahl("Rzul", "zul. Last je Auflager", "kg", 0, 0, 1e7, 1, einheit_von=E))
    return params


def _auflager_rechnen(w: dict):
    n = 0 if w["anz"] == "keine" else int(w["anz"])
    lasten = [("Eigengewicht G", w["G"], w["xG"], w["yG"])]
    lasten += [(f"Last {i}", w[f"F{i}"], w[f"x{i}"], w[f"y{i}"]) for i in range(1, n + 1)]
    r = statik.vier_punkte(w["a"], w["b"], lasten, w["annahme"], w["zug"], w["einheit"], w["Rzul"])
    r.plot["ziel"] = {"x": "x1", "y": "y1", "name": "Last 1"} if n else {"x": "xG", "y": "yG", "name": "Eigengewicht G"}
    return r


_FLAECHEN_STD = {"D": 100, "d": 60, "a": 100, "b": 60, "c": 80, "h": 50, "r": 50, "alpha": 90, "n": 6, "sw": 24}
_KOERPER_STD = {"D": 60, "d": 40, "a": 200, "b": 100, "h": 200, "t": 5, "sw": 24}


def _form_zahl(key, std, formen):
    return Zahl(key, f"Maß {key}", "°" if key == "alpha" else ("" if key == "n" else "mm"), std,
                3 if key == "n" else (0.1 if key == "alpha" else 0.01),
                100 if key == "n" else (360 if key == "alpha" else 1e6),
                0 if key == "n" else 1, log=key not in ("n", "alpha"),
                sichtbar=lambda w: key in formen[w["form"]],
                label_von=lambda w: formen[w["form"]].get(key, key))


def _flaechen_params() -> list:
    return [Auswahl("form", "Form", list(geo.FLAECHEN), "Kreis")] + [
        _form_zahl(k, v, geo.FLAECHEN) for k, v in _FLAECHEN_STD.items()]


def _koerper_params() -> list:
    return [Auswahl("form", "Körper", list(geo.KOERPER))] + [
        _form_zahl(k, v, geo.KOERPER) for k, v in _KOERPER_STD.items()] + [
        Auswahl("dichte", "Werkstoff (Dichte)", list(geo.DICHTEN)),
        Zahl("rho", "Dichte ρ", "g/cm³", 7.85, 0.01, 25, 3, sichtbar=lambda w: w["dichte"] == geo.EIGENE_DICHTE),
        Zahl("anzahl", "Stückzahl n", "", 1, 1, 100000, 0, log=True),
    ]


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
            Profil(), Material(), Zahl("S", "erf. Sicherheit S", "", 1.5, 1, 10, 2),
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
            Profil(std="Rund"), Material(), Zahl("S", "erf. Sicherheit S", "", 1.5, 1, 10, 2),
        ], lambda w: fm.zug_druck(w["F"], w["l"], w["querschnitt"], w["werkstoff"], w["S"])),
        ("Torsion", "Torsionsspannung und Verdrehwinkel für Voll- und Hohlwellen.", [
            Zahl("Mt", "Torsionsmoment Mt", "N·m", 100, 0.1, 1e5, 1, log=True),
            Zahl("l", "Länge l", "mm", 500, 1, 10000, 0, log=True),
            Profil(nur=["Rund", "Rohr"], std="Rund"), Material(std="E335"),
            Zahl("S", "erf. Sicherheit S", "", 1.5, 1, 10, 2),
        ], lambda w: fm.torsion(w["Mt"], w["l"], w["querschnitt"], w["werkstoff"], w["S"])),
        ("Schub / Abscheren", "Abscherung von Bolzen/Stiften und Querkraftschub in Trägern.", [
            Auswahl("art", "Art", fm.SCHUBARTEN),
            Zahl("F", "Querkraft F", "N", 5000, 1, 1e6, 0, log=True),
            Zahl("n", "Anzahl Scherflächen n", "", 1, 1, 10, 0, sichtbar=lambda w: w["art"] == fm.SCHUBARTEN[0]),
            Profil(std="Rund"), Material(), Zahl("S", "erf. Sicherheit S", "", 1.5, 1, 10, 2),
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
            Material(), Zahl("S", "erf. Sicherheit S", "", 1.5, 1, 10, 2),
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
            Zahl("S", "erf. Sicherheit S", "", 2.0, 1, 10, 2),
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
            Zahl("SF", "erf. Sicherheit Fuß SF", "", 1.5, 1, 10, 2),
            Zahl("SH", "erf. Sicherheit Flanke SH", "", 1.2, 0.8, 10, 2),
        ], lambda w: fm.zahnrad(w["P"], w["n1"], float(w["m"]), round(w["z1"]), round(w["z2"]), w["b"],
                                w["beta"], w["w1"], w["w2"], w["KA"], w["Kv"], w["SF"], w["SH"])),
        ("Flächenträgheitsmomente", "Querschnittswerte für Rechteck, Rund, Rohr, I- und U-Profil.", [
            Profil(),
        ], lambda w: fm.querschnittswerte(w["querschnitt"].profil, w["querschnitt"].masse)),
        ("Pneumatikzylinder", "Doppeltwirkende Pneumatikzylinder (Festo, SMC u. a.): Kräfte je Baugröße, "
                              "benötigte Anzahl und Luftverbrauch.", _zylinder_params("Pneumatik"),
         lambda w: _zylinder_rechnen("Pneumatik", w)),
        ("Hydraulikzylinder", "Doppeltwirkende Hydraulikzylinder (Rexroth, Parker, HEISS u. a.): Kräfte je "
                              "Baugröße, benötigte Anzahl, Geschwindigkeiten und Leistung.", _zylinder_params("Hydraulik"),
         lambda w: _zylinder_rechnen("Hydraulik", w)),
        ("Einheiten umrechnen", "Gewicht (kg, t …) in Kraft (N, kN …) umrechnen und umgekehrt, außerdem Druckeinheiten.", [
            Auswahl("art", "Was umrechnen?", fm.UMRECHNUNG_ARTEN),
            Zahl("wert", "Wert", "", 100, 0.001, 1e9, 3, log=True),
            Auswahl("ek", "Einheit", list(fm.KRAFT_EINHEITEN), "kg (Kilogramm)",
                    sichtbar=lambda w: w["art"] == fm.UMRECHNUNG_ARTEN[0]),
            Auswahl("ep", "Einheit", list(fm.DRUCK_EINHEITEN), "bar",
                    sichtbar=lambda w: w["art"] == fm.UMRECHNUNG_ARTEN[1]),
            Zahl("g", "Erdbeschleunigung g", "m/s²", 9.81, 9.7, 9.9, 5,
                 sichtbar=lambda w: w["art"] == fm.UMRECHNUNG_ARTEN[0]),
        ], lambda w: fm.umrechnung(w["art"], w["wert"], w["ek"], w["ep"], w["g"])),
        ("Auflagerkräfte (4 Auflager)", "Rahmen, Maschine oder Platte auf vier Füßen: Auflagerkräfte aus "
                                        "Eigengewicht und Zusatzlasten – mit Abheben und Kippen.",
         _auflager_params(), _auflager_rechnen),
        ("Flächen", "Fläche, Umfang und weitere Maße von Kreis, Ring, Rechteck, Dreieck, Trapez, Ellipse, "
                    "Langloch, Sechskant und mehr.", _flaechen_params(), lambda w: geo.flaeche(w["form"], w)),
        ("Körper (Volumen & Masse)", "Volumen, Oberfläche und Gewicht von Rundstab, Rohr, Platte, Vierkantrohr, "
                                     "Kugel, Kegel, O-Ring und mehr – für viele Werkstoffe.", _koerper_params(),
         lambda w: geo.koerper(w["form"], w, w["dichte"], w["rho"], int(round(w["anzahl"])))),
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
    "Statik": ["Auflagerkräfte (4 Auflager)"],
    "Maschinenelemente": ["Schrauben", "Wellen", "Passfedern", "Zahnräder"],
    "Fluidtechnik": ["Pneumatikzylinder", "Hydraulikzylinder"],
    "Geometrie": ["Flächen", "Körper (Volumen & Masse)"],
    "Hilfsmittel": ["Einheiten umrechnen"],
    "Querschnitte & Werkstoffe": ["Flächenträgheitsmomente"],
}


@dataclass
class Seite:
    titel: str
    beschreibung: str
    params: list
    rechne: Callable[[dict], Rechnung]
    gruppe: str = ""


def slug(titel: str) -> str:
    """Kurzname einer Seite: „Zug / Druck“ → „zug-druck“ (wie in der Web-Version)."""
    import re
    t = titel.lower()
    for a, b in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("ß", "ss")):
        t = t.replace(a, b)
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")


def _mit_kontext(fn, kontext):
    def rechne(w):
        r = fn(w)
        r.kontext = kontext
        return r
    return rechne


def seiten() -> List[Seite]:
    """Alle Rechenseiten in Navigationsreihenfolge (nach Gruppen sortiert)."""
    nach_titel = {t: Seite(t, b, p, _mit_kontext(fn, slug(t))) for t, b, p, fn in _roh()}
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


def optionen(seite: Seite, werte: dict) -> Dict[str, List[str]]:
    """Aktuell anzubietende Einträge der Auswahlfelder mit abhängigen Optionen."""
    return {p.key: list(p.optionen_von(werte)) for p in seite.params
            if isinstance(p, Auswahl) and p.optionen_von}


def sichtbarkeit(seite: Seite, werte: dict) -> Dict[str, bool]:
    return {p.key: bool(p.sichtbar(werte)) if p.sichtbar else True for p in seite.params}


def beschriftungen(seite: Seite, werte: dict) -> Dict[str, dict]:
    """Bezeichnungen und Einheiten der Zahlenfelder, die von anderen Eingaben abhängen."""
    out = {}
    for p in seite.params:
        if isinstance(p, Zahl) and (p.label_von or p.einheit_von):
            out[p.key] = {"label": p.label_von(werte) if p.label_von else p.label,
                          "einheit": p.einheit_von(werte) if p.einheit_von else p.einheit}
    return out
