"""Seitendefinitionen des Maschinenbau-Rechners – ohne GUI-Abhängigkeit.

Wird von der Desktop-Oberfläche (PySide6) und der Web-Version (Pyodide im Browser)
gemeinsam genutzt. Jede Seite beschreibt ihre Eingaben und die Rechenfunktion.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Sequence

from . import formeln as fm
from . import antrieb, elemente as el, fluid, werkstatt as ws
from . import geometrie as geo
from . import statik
from . import balken as bk
from .profile import PROFILE, berechne as profil_berechnen
from .rechnung import Rechnung, fmt
from .werkstoffe import WERKSTOFFE, werkstoff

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
    # Einträge in Gruppen mit Überschrift anzeigen: {Gruppe: [Einträge]} (Reihenfolge wie optionen)
    gruppen: Optional[Dict[str, List[str]]] = None
    # Auswahl als Kacheln mit Bild: {Eintrag: {"text": Beschriftung, "titel": fett (optional),
    # "symbol": Zeichenbeschreibung für diagramme.js}} – Gruppen werden dann als Reiter gezeigt
    bilder: Optional[Dict[str, dict]] = None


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


def _einheit_key(art: str) -> str:
    return "e_" + slug(art).replace("-", "_")


def _umrechnung_rechnen(w):
    art = w["art"]
    if art == "Temperatur":
        return fm.umrechnung(art, w["temp"], w["ek"], w["ep"], w["g"], w[_einheit_key(art)])
    return fm.umrechnung(art, w["wert"], w["ek"], w["ep"], w["g"], w[_einheit_key(art)] if art in fm.EINHEITEN else "")


AUFLAGER_LASTEN_MAX = 20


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
        Auswahl("anz", "Anzahl Zusatzlasten", ["keine"] + [str(i) for i in range(1, AUFLAGER_LASTEN_MAX + 1)], "1"),
    ]
    std = [(200, 950, 300), (150, 300, 600), (100, 600, 650)]
    # weitere Lasten auf einem Raster verteilt, damit sie sich nicht überdecken
    std += [(50, 100 + (i % 6) * 200, 150 + (i // 6) * 200) for i in range(AUFLAGER_LASTEN_MAX - len(std))]
    for i, (F, x, y) in enumerate(std, 1):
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


def _lasten_params(n_max=4, std=((5000, 500), (3000, 1500), (2000, 2200), (1000, 2600))):
    sicht = lambda i: (lambda w: w["anz"] != "keine" and int(w["anz"]) >= i)
    out = [Auswahl("anz", "Anzahl Einzellasten", ["keine"] + [str(i) for i in range(1, n_max + 1)], "2")]
    for i, (F, x) in enumerate(std[:n_max], 1):
        out += [Zahl(f"F{i}", f"Einzellast F{i}", "N", F, -1e7, 1e7, 0, sichtbar=sicht(i)),
                Zahl(f"x{i}", f"Lage x{i}", "mm", x, 0, 100000, 0, sichtbar=sicht(i))]
    return out


def _traeger_rechnen(w):
    n = 0 if w["anz"] == "keine" else int(w["anz"])
    lasten = [(w[f"F{i}"], w[f"x{i}"]) for i in range(1, n + 1)]
    return statik.traeger(w["L"], w["lagerung"], w["xA"], w["xB"], w["xC"], w["q"], lasten, w["querschnitt"],
                          w["werkstoff"], w["S"])


def _schwerpunkt_params():
    sicht = lambda i: (lambda w: int(w["anz"]) >= i)
    std = [(120, 0, 0, 0), (40, 600, 200, 300), (25, 900, 500, 150), (10, 300, 600, 500), (5, 100, 100, 800), (5, 700, 700, 100)]
    out = [Auswahl("anz", "Anzahl Teile", [str(i) for i in range(2, 7)], "3")]
    for i, (m, x, y, z) in enumerate(std, 1):
        v = sicht(i) if i > 2 else None
        out += [Zahl(f"m{i}", f"Teil {i}: Masse", "kg", m, -1e6, 1e6, 2, sichtbar=v),
                Zahl(f"x{i}", f"Teil {i}: x", "mm", x, -1e5, 1e5, 0, sichtbar=v),
                Zahl(f"y{i}", f"Teil {i}: y", "mm", y, -1e5, 1e5, 0, sichtbar=v),
                Zahl(f"z{i}", f"Teil {i}: z", "mm", z, -1e5, 1e5, 0, sichtbar=v)]
    return out


_FREI = lambda w: w["art"] == el.EIGENE_KLASSEN
_IT_GRADE = [f"IT{g}" for g in el.TOLERANZGRADE]


def _passung_rechnen(w):
    if not _FREI(w):
        k = el.PASSUNG_TEXT.get(w["art"], (w["art"].split(" ")[0],))[0]
        B, W = k.split("/")
        return el.passung(w["d"], B, W)
    eigen_b = w["b_art"] == "Eigene Abmaße"
    eigen_w = w["w_art"] == "Eigene Abmaße"
    B = "Bohrung" if eigen_b else w["b_ga"] + w["b_it"][2:]
    W = "Welle" if eigen_w else w["w_ga"] + w["w_it"][2:]
    return el.passung(w["d"], B, W, (w["ES"], w["EI"]) if eigen_b else None, (w["es"], w["ei"]) if eigen_w else None)


def _passung_params():
    frei_klasse = lambda teil: (lambda w: _FREI(w) and w[f"{teil}_art"] == "Toleranzklasse")
    frei_eigen = lambda teil: (lambda w: _FREI(w) and w[f"{teil}_art"] == "Eigene Abmaße")
    return [
        Zahl("d", "Nennmaß", "mm", 25, 1, 500, 1, log=True),
        Auswahl("art", "Passung", el.PASSUNG_AUSWAHL, "H7/g6 – geringes Spiel", gruppen=el.PASSUNG_GRUPPEN,
               bilder=el.passung_bilder()),
        Auswahl("b_art", "Bohrung", ["Toleranzklasse", "Eigene Abmaße"], sichtbar=_FREI),
        Auswahl("b_ga", "Bohrung: Grundabmaß", el.GRUNDABMASSE_BOHRUNG, "H", sichtbar=frei_klasse("b")),
        Auswahl("b_it", "Bohrung: Toleranzgrad", _IT_GRADE, "IT7", sichtbar=frei_klasse("b")),
        Zahl("ES", "Bohrung: oberes Abmaß ES", "µm", 21, -5000, 5000, 1, sichtbar=frei_eigen("b")),
        Zahl("EI", "Bohrung: unteres Abmaß EI", "µm", 0, -5000, 5000, 1, sichtbar=frei_eigen("b")),
        Auswahl("w_art", "Welle", ["Toleranzklasse", "Eigene Abmaße"], sichtbar=_FREI),
        Auswahl("w_ga", "Welle: Grundabmaß", el.GRUNDABMASSE_WELLE, "g", sichtbar=frei_klasse("w")),
        Auswahl("w_it", "Welle: Toleranzgrad", _IT_GRADE, "IT6", sichtbar=frei_klasse("w")),
        Zahl("es", "Welle: oberes Abmaß es", "µm", -7, -5000, 5000, 1, sichtbar=frei_eigen("w")),
        Zahl("ei", "Welle: unteres Abmaß ei", "µm", -20, -5000, 5000, 1, sichtbar=frei_eigen("w")),
    ]


_WST = [w.name for w in WERKSTOFFE]


def _pressverband_rechnen(w):
    from .werkstoffe import werkstoff
    wa, wi = werkstoff(w["wa"]), werkstoff(w["wi"])
    if w["uquelle"] == "Übermaß aus ISO-Passung":
        B, W = w["passung"].split("/")
        ES, EI = el.bohrung_abmasse(w["DF"], B)
        es, ei = el.welle_abmasse(w["DF"], W)
        umin, umax, q = ei - ES, es - EI, w["passung"]
        if umin <= 0:
            raise ValueError(f"Die Passung {q} ergibt bei Ø{fmt(w['DF'])} kein sicheres Übermaß (U_min = {fmt(umin)} µm).")
    else:
        umin, umax, q = w["Umin"], w["Umax"], ""
    return el.pressverband(w["DF"], w["DaA"], w["DiI"], w["lF"], umin, umax, wa.E, wa.nu, wa.Re, wi.E, wi.nu, wi.Re,
                           w["mu"], w["RzA"], w["RzI"], 11.5e-6 if wa.E > 150000 else 23e-6, w["Mt"], w["Sr"], q)


def _profil_vorhanden(w):
    return w["art"] in ws.REIHEN


# --------------------------------------------------------------------------- Balkenbiegung
_BIEGUNG_BILDER = None


def _biegung_bilder():
    global _BIEGUNG_BILDER
    if _BIEGUNG_BILDER is None:
        _BIEGUNG_BILDER = {f: {"text": bk.fall_teile(f)[1], "symbol": bk.symbol(f)} for f in bk.FAELLE}
    return _BIEGUNG_BILDER


def _bfall(w):
    return bk.fall_teile(w["fall"])


def _braucht(key):
    return lambda w: key in bk.benoetigt(w["fall"])


def _bezug(w):
    l = _bfall(w)[0]
    return "vom eingespannten linken Ende" if l in bk.LAGERUNGEN[1:4] else "vom linken Lager"


def _label_a(w):
    f = _bfall(w)[1]
    if f == "Zwei Einzellasten":
        return f"Abstand a der Last F₁ {_bezug(w)}"
    if f.startswith("Moment"):
        return f"Abstand a des Moments {_bezug(w)}"
    return f"Lastabstand a {_bezug(w)}"


def _label_kb(w):
    return "Lastabstand b vom linken Lager" if _bfall(w)[1] == "Einzellast im Feld" else "Lastabstand b vom Lager nach außen"


def _label_q(w):
    f = _bfall(w)[1]
    if f.startswith("Trapezlast"):
        return "Streckenlast q₁ am linken Ende"
    if f.startswith("Dreieckslast"):
        return "Streckenlast q₀ (Größtwert)"
    return "Streckenlast q"


def _biegung_qs(w):
    return bk.querschnitt(w["qtyp"], w)


def _biegung_rechnen(w):
    S = bk.SICHERHEITEN.get(w["s_art"], w["S"])
    k = bk.FZUL.get(w["fzul"], w["k"]) if w["fzul"] != bk.FZUL_FREI else w["k"]
    werte = {key: w[key] for key in bk.STANDARD}
    return bk.balkenbiegung(w["fall"], werte, _biegung_qs(w), w["bw"], w["E"], w["Re"], w["rho"],
                            w["eg"] == "mitrechnen", S, k)


def _biegung_params():
    Q = lambda *arten: (lambda w: w["qtyp"] in arten)
    eigen = lambda w: w["bw"] == bk.EIGENER_WERKSTOFF
    return [
        Auswahl("fall", "Lagerung und Lastfall", bk.FAELLE, bk.STANDARD_FALL, gruppen=bk.FALL_GRUPPEN,
                bilder=_biegung_bilder()),
        Zahl("L", "Stützweite L", "mm", 2000, 10, 50000, 0, log=True,
             label_von=lambda w: "Kraglänge L" if _bfall(w)[0] == bk.LAGERUNGEN[1] else "Stützweite L"),
        Zahl("ka", "Kragarmlänge a", "mm", 1000, 1, 50000, 0, log=True, sichtbar=_braucht("ka")),
        Zahl("F", "Einzellast F", "N", 5000, -1e7, 1e7, 0, sichtbar=_braucht("F"),
             label_von=lambda w: "Einzellast F₁" if _bfall(w)[1] == "Zwei Einzellasten" else "Einzellast F"),
        Zahl("F2", "Einzellast F₂", "N", 1200, -1e7, 1e7, 0, sichtbar=_braucht("F2")),
        Zahl("a", "Lastabstand a", "mm", 1000, 0, 50000, 0, sichtbar=_braucht("a"), label_von=_label_a),
        Zahl("b", "Abstand b der Last F₂", "mm", 600, 0, 50000, 0, sichtbar=_braucht("b"),
             label_von=lambda w: f"Abstand b der Last F₂ {_bezug(w)}"),
        Zahl("kb", "Lastabstand b", "mm", 600, 0, 50000, 0, sichtbar=_braucht("kb"), label_von=_label_kb),
        Zahl("q", "Streckenlast q", "N/mm", 2, -1e4, 1e4, 3, sichtbar=_braucht("q"), label_von=_label_q),
        Zahl("q2", "Streckenlast q₂ am rechten Ende", "N/mm", 4, -1e4, 1e4, 3, sichtbar=_braucht("q2")),
        Zahl("M0", "Moment M₀ (rechtsdrehend)", "Nm", 500, -1e7, 1e7, 1, sichtbar=_braucht("M0")),
        Zahl("MA", "Endmoment M_A", "Nm", 0, -1e7, 1e7, 1, sichtbar=_braucht("MA")),
        Zahl("MB", "Endmoment M_B", "Nm", 500, -1e7, 1e7, 1, sichtbar=_braucht("MB")),
        Auswahl("eg", "Eigengewicht des Trägers", ["mitrechnen", "nicht mitrechnen"], "mitrechnen"),
        Auswahl("qtyp", "Querschnitt", bk.QUERSCHNITTE, "Rundstab"),
        Zahl("qb", "Breite b", "mm", 60, 0.1, 5000, 1, sichtbar=Q("Rechteck")),
        Zahl("h", "Höhe h", "mm", 120, 0.1, 5000, 1, sichtbar=Q("Rechteck")),
        Zahl("d", "Durchmesser d", "mm", 65, 0.1, 5000, 1, sichtbar=Q("Rundstab")),
        Zahl("D", "Außendurchmesser D", "mm", 60, 0.1, 5000, 1, sichtbar=Q("Rohr")),
        Zahl("di", "Innendurchmesser d", "mm", 50, 0, 5000, 1, sichtbar=Q("Rohr")),
        Zahl("B", "Außenbreite B", "mm", 60, 0.1, 5000, 1, sichtbar=Q("Rechteckrohr")),
        Zahl("H", "Außenhöhe H", "mm", 100, 0.1, 5000, 1, sichtbar=Q("Rechteckrohr")),
        Zahl("t", "Wanddicke t", "mm", 4, 0.1, 500, 1, sichtbar=Q("Rechteckrohr")),
        Zahl("ih", "Höhe h", "mm", 100, 1, 5000, 1, sichtbar=Q("I-Profil (parametrisch)")),
        Zahl("ib", "Flanschbreite b", "mm", 55, 1, 5000, 1, sichtbar=Q("I-Profil (parametrisch)")),
        Zahl("tf", "Flanschdicke t_f", "mm", 5.7, 0.1, 500, 1, sichtbar=Q("I-Profil (parametrisch)")),
        Zahl("tw", "Stegdicke t_w", "mm", 4.1, 0.1, 500, 1, sichtbar=Q("I-Profil (parametrisch)")),
        Auswahl("profil", "Normprofil", list(bk.NORMPROFILE), "IPE 200", sichtbar=Q(bk.NORMPROFIL),
                gruppen=bk.NORMPROFIL_GRUPPEN),
        Auswahl("achse", "Biegung um die", bk.ACHSEN, sichtbar=lambda w: w["qtyp"] == bk.NORMPROFIL
                and bk.NORMPROFILE.get(w["profil"], (0,) * 6)[5] is not None),
        Zahl("I_d", "Flächenträgheitsmoment I_y", "mm⁴", 306796, 1, 1e13, 0, log=True, sichtbar=Q(bk.DIREKT)),
        Zahl("W_d", "Widerstandsmoment W_y", "mm³", 12272, 1, 1e11, 0, log=True, sichtbar=Q(bk.DIREKT)),
        Zahl("A_d", "Fläche A (0 = ohne Eigengewicht)", "mm²", 1963.5, 0, 1e8, 1, sichtbar=Q(bk.DIREKT)),
        Zahl("h_d", "Höhe h (0 = unbekannt)", "mm", 50, 0, 1e5, 1, sichtbar=Q(bk.DIREKT)),
        Auswahl("bw", "Werkstoff", bk.WERKSTOFF_NAMEN, "S355J2 (Baustahl)"),
        Zahl("E", "E-Modul", "N/mm²", 210000, 1000, 1e6, 0, log=True, sichtbar=eigen),
        Zahl("Re", "Streckgrenze R_e bzw. R_p0,2", "N/mm²", 235, 1, 5000, 0, log=True, sichtbar=eigen),
        Zahl("rho", "Dichte ρ", "kg/m³", 7850, 0, 25000, 0, sichtbar=eigen),
        Auswahl("s_art", "Erforderliche Sicherheit S_erf", bk.SICHERHEIT_AUSWAHL, bk.SICHERHEIT_AUSWAHL[2]),
        Zahl("S", "Wert S_erf", "", 1.5, 1, 10, 2, sichtbar=lambda w: w["s_art"] == bk.SICHERHEIT_FREI),
        Auswahl("fzul", "Durchbiegungskriterium f_zul", bk.FZUL_AUSWAHL, bk.FZUL_AUTO),
        Zahl("k", "Faktor k (f_zul = L/k)", "", 300, 1, 100000, 0, log=True, sichtbar=lambda w: w["fzul"] == bk.FZUL_FREI),
    ]


def _roh():
    LF = fm.LASTFAELLE
    euler_namen = [v[0] for v in fm.EULERFAELLE.values()]
    return [
        ("Biegung", "Balkenbiegung nach Euler-Bernoulli: sechs Lagerungen mit 40 Lastfällen, Auflagerkräfte, "
                    "Querkraft-, Momenten- und Biegelinie, Neigung, Spannungs- und Durchbiegungsnachweis – "
                    "Eigengewicht des Trägers wahlweise mitgerechnet.", _biegung_params(), _biegung_rechnen),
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
        ("Einheiten umrechnen", "Kraft/Gewicht, Druck, Länge, Fläche, Volumen, Masse, Drehzahl, Drehmoment, Leistung, "
                                "Energie, Temperatur, Geschwindigkeit, Volumenstrom, Viskosität und mehr umrechnen.", [
            Auswahl("art", "Was umrechnen?", fm.UMRECHNUNG_ARTEN),
            Zahl("wert", "Wert", "", 100, 0.001, 1e9, 3, log=True, sichtbar=lambda w: w["art"] != "Temperatur"),
            Zahl("temp", "Temperatur", "", 20, -459.67, 10000, 2, sichtbar=lambda w: w["art"] == "Temperatur"),
            Auswahl("ek", "Einheit", list(fm.KRAFT_EINHEITEN), "kg (Kilogramm)",
                    sichtbar=lambda w: w["art"] == fm.UMRECHNUNG_ARTEN[0]),
            Auswahl("ep", "Einheit", list(fm.DRUCK_EINHEITEN), "bar",
                    sichtbar=lambda w: w["art"] == fm.UMRECHNUNG_ARTEN[1]),
        ] + [Auswahl(_einheit_key(a), "Einheit", list(d[0]), d[2], sichtbar=(lambda a: lambda w: w["art"] == a)(a))
             for a, d in fm.EINHEITEN.items()] + [
            Zahl("g", "Erdbeschleunigung g", "m/s²", 9.81, 9.7, 9.9, 5,
                 sichtbar=lambda w: w["art"] == fm.UMRECHNUNG_ARTEN[0]),
        ], _umrechnung_rechnen),
        ("Auflagerkräfte (4 Auflager)", "Rahmen, Maschine oder Platte auf vier Füßen: Auflagerkräfte aus "
                                        "Eigengewicht und bis zu 20 Zusatzlasten – mit Abheben und Kippen.",
         _auflager_params(), _auflager_rechnen),
        ("Träger mit mehreren Lasten", "Einfeldträger mit Kragarm oder Durchlaufträger über drei Lager: bis zu vier "
                                        "Einzellasten und Streckenlast, Querkraft, Moment und Biegelinie.", [
            Zahl("L", "Trägerlänge L", "mm", 3000, 10, 100000, 0, log=True),
            Auswahl("lagerung", "Lagerung", statik.LAGERUNGEN),
            Zahl("xA", "Lager A bei x", "mm", 0, 0, 100000, 0),
            Zahl("xB", "Lager B bei x", "mm", 2000, 0, 100000, 0),
            Zahl("xC", "Lager C bei x", "mm", 3000, 0, 100000, 0, sichtbar=lambda w: w["lagerung"] == statik.LAGERUNGEN[1]),
            Zahl("q", "Streckenlast q (ganze Länge)", "N/mm", 0.3, 0, 1000, 2),
        ] + _lasten_params() + [Profil(std="I-Profil"), Material(), Zahl("S", "erf. Sicherheit S", "", 1.5, 1, 10, 2)],
         _traeger_rechnen),
        ("Schwerpunkt", "Gesamtschwerpunkt und Gesamtmasse aus bis zu sechs Teilen (Massen oder Flächen).",
         _schwerpunkt_params(), lambda w: statik.schwerpunkt(
             [(f"Teil {i}", w[f"m{i}"], w[f"x{i}"], w[f"y{i}"], w[f"z{i}"]) for i in range(1, int(w["anz"]) + 1)])),
        ("Anschlagmittel", "Seil-, Ketten- und Hebebandkräfte bei 1 bis 4 Strängen und Neigungswinkel, "
                           "erforderliche Tragfähigkeit (EN 818-4 / EN 1492).", [
            Zahl("m", "Lastmasse m", "kg", 2000, 1, 1e6, 0, log=True),
            Auswahl("n", "Anzahl Stränge", statik.STRAENGE, "2 Stränge"),
            Zahl("beta", "Neigungswinkel β zur Senkrechten", "°", 45, 0, 60, 0, sichtbar=lambda w: w["n"] != "1 Strang"),
            Zahl("wll", "Tragfähigkeit je Strang WLL (0 = ohne)", "kg", 0, 0, 1e6, 0),
        ], lambda w: statik.anschlag(w["m"], w["n"], w["beta"], w["wll"])),
        ("Wälzlager", "Nominelle und erweiterte Lebensdauer (DIN ISO 281), äquivalente Belastung, statische "
                      "Tragsicherheit und erforderliche Tragzahl.", [
            Auswahl("art", "Lagerart", el.LAGERARTEN),
            Zahl("C", "dynamische Tragzahl C", "kN", 14, 0.1, 10000, 2, log=True),
            Zahl("C0", "statische Tragzahl C0", "kN", 7.8, 0.1, 20000, 2, log=True),
            Zahl("Fr", "Radialkraft Fr", "kN", 2, 0, 5000, 3),
            Zahl("Fa", "Axialkraft Fa", "kN", 0.5, 0, 5000, 3),
            Zahl("e", "Grenzwert e (Katalog)", "", 0.37, 0.05, 2, 2, sichtbar=lambda w: w["art"] in el.LAGERARTEN[1:2] + el.LAGERARTEN[3:5]),
            Zahl("Y", "Axialfaktor Y (Katalog)", "", 1.6, 0.3, 5, 2, sichtbar=lambda w: w["art"] in el.LAGERARTEN[1:2] + el.LAGERARTEN[3:5]),
            Zahl("n", "Drehzahl n", "1/min", 1500, 1, 50000, 0, log=True),
            Zahl("L", "geforderte Lebensdauer", "h", 20000, 100, 500000, 0, log=True),
            Auswahl("zuv", "Erlebenswahrscheinlichkeit", list(el.ZUVERLAESSIGKEIT)),
            Zahl("aiso", "Lebensdauerbeiwert a_ISO", "", 1.0, 0.1, 50, 2, log=True),
            Zahl("s0", "erf. statische Sicherheit s0", "", 1.0, 0.5, 10, 2),
        ], lambda w: el.waelzlager(w["art"], w["C"], w["C0"], w["Fr"], w["Fa"], w["n"], w["L"], w["zuv"], w["e"], w["Y"],
                                   w["aiso"], w["s0"])),
        ("Passungen", "Passungsrechner nach ISO 286: Grenzabmaße, Höchst- und Mindestmaße, Spiel bzw. Übermaß und "
                      "Toleranzfelder – bewährte Passungen oder alle Toleranzklassen A … ZC / a … zc, IT1 … IT18, "
                      "auch mit eigenen Abmaßen.", _passung_params(), _passung_rechnen),
        ("Pressverband", "Zylindrischer Pressverband (DIN 7190, elastisch): Fugendruck, übertragbares Moment, "
                         "Spannungen in Welle und Nabe, Fügetemperatur.", [
            Zahl("DF", "Fugendurchmesser D_F", "mm", 40, 2, 1000, 1, log=True),
            Zahl("DaA", "Außendurchmesser Nabe D_aA", "mm", 80, 3, 2000, 1, log=True),
            Zahl("DiI", "Innendurchmesser Welle (0 = voll)", "mm", 0, 0, 900, 1),
            Zahl("lF", "Fugenlänge l_F", "mm", 40, 1, 2000, 1, log=True),
            Auswahl("uquelle", "Übermaß", ["Übermaß aus ISO-Passung", "Übermaß direkt eingeben"]),
            Auswahl("passung", "Passung", ["H7/s6", "H7/r6", "H7/p6"],
                    sichtbar=lambda w: w["uquelle"] == "Übermaß aus ISO-Passung"),
            Zahl("Umin", "Mindestübermaß", "µm", 20, 0, 2000, 0, sichtbar=lambda w: w["uquelle"] != "Übermaß aus ISO-Passung"),
            Zahl("Umax", "Höchstübermaß", "µm", 60, 0, 3000, 0, sichtbar=lambda w: w["uquelle"] != "Übermaß aus ISO-Passung"),
            Auswahl("wa", "Werkstoff Nabe", _WST, "S355J2"), Auswahl("wi", "Werkstoff Welle", _WST, "C45E (vergütet)"),
            Zahl("mu", "Haftbeiwert μ", "", 0.12, 0.03, 0.4, 2),
            Zahl("RzA", "Rauheit Nabe Rz", "µm", 6.3, 0.4, 40, 1),
            Zahl("RzI", "Rauheit Welle Rz", "µm", 4, 0.4, 40, 1),
            Zahl("Mt", "erforderliches Drehmoment (0 = ohne)", "N·m", 200, 0, 1e6, 0),
            Zahl("Sr", "erf. Rutschsicherheit", "", 1.5, 1, 10, 2),
        ], _pressverband_rechnen),
        ("Schweißnähte", "Kehl- und Stumpfnähte unter Normalkraft, Querkraft und Biegung – vereinfachter Nachweis "
                         "nach EN 1993-1-8.", [
            Auswahl("art", "Nahtart", el.NAHTARTEN),
            Zahl("a", "Nahtdicke a", "mm", 4, 1, 50, 1),
            Zahl("l", "Nahtlänge l (je Naht)", "mm", 100, 5, 5000, 0, log=True),
            Zahl("FN", "Normalkraft F_N", "N", 20000, -1e7, 1e7, 0),
            Zahl("FQ", "Querkraft F_Q", "N", 15000, -1e7, 1e7, 0),
            Zahl("Mb", "Biegemoment M_b", "N·m", 500, -1e6, 1e6, 0),
            Auswahl("stahl", "Stahlsorte", list(el.SCHWEISS_STAHL)),
            Zahl("gM2", "Teilsicherheitsbeiwert γM2", "", 1.25, 1, 3, 2),
        ], lambda w: el.schweissnaht(w["art"], w["a"], w["l"], w["FN"], w["FQ"], w["Mb"], w["stahl"], w["gM2"])),
        ("Federn", "Zylindrische Druck- und Zugfedern (EN 13906-1): Federrate, Kraft, Schubspannung, Blocklänge "
                   "und Federkennlinie.", [
            Auswahl("art", "Federart", el.FEDERARTEN),
            Zahl("d", "Drahtdurchmesser d", "mm", 2, 0.1, 30, 2, log=True),
            Zahl("D", "mittlerer Windungs-Ø D", "mm", 16, 1, 300, 1, log=True),
            Zahl("n", "federnde Windungen n", "", 8, 1, 100, 1, log=True),
            Zahl("L0", "unbelastete Länge L0", "mm", 60, 2, 2000, 1, log=True),
            Zahl("s", "Federweg s", "mm", 15, 0, 1000, 1),
            Zahl("F0", "innere Vorspannkraft F0", "N", 5, 0, 10000, 1, sichtbar=lambda w: w["art"] == "Zugfeder"),
        ], lambda w: el.feder(w["art"], w["d"], w["D"], w["n"], w["L0"], w["s"], w["F0"])),
        ("Riemen- & Kettentrieb", "Keilriemen, Zahnriemen und Rollenketten: Übersetzung, Länge bzw. Gliederzahl, "
                                  "Achsabstand, Umschlingung, Kräfte.", [
            Auswahl("art", "Art", el.ZUGMITTEL),
            Zahl("P", "Leistung P", "kW", 3, 0.01, 2000, 2, log=True),
            Zahl("n1", "Drehzahl treibend n1", "1/min", 1450, 1, 20000, 0, log=True),
            Zahl("a", "Achsabstand a", "mm", 400, 10, 10000, 0, log=True),
            Zahl("d1", "Wirk-Ø treibend d1", "mm", 100, 10, 3000, 0, log=True, sichtbar=lambda w: w["art"] == el.ZUGMITTEL[0]),
            Zahl("d2", "Wirk-Ø getrieben d2", "mm", 200, 10, 3000, 0, log=True, sichtbar=lambda w: w["art"] == el.ZUGMITTEL[0]),
            Zahl("z1", "Zähnezahl treibend z1", "", 19, 8, 150, 0, sichtbar=lambda w: w["art"] != el.ZUGMITTEL[0]),
            Zahl("z2", "Zähnezahl getrieben z2", "", 38, 8, 300, 0, sichtbar=lambda w: w["art"] != el.ZUGMITTEL[0]),
            Auswahl("kette", "Kette", list(el.KETTEN), "10B (5/8″, p = 15,875)", sichtbar=lambda w: w["art"] == "Rollenkette"),
            Zahl("p", "Teilung Zahnriemen p", "mm", 8, 2, 30, 2, sichtbar=lambda w: w["art"] == "Zahnriemen"),
        ], lambda w: el.zugmittel(w["art"], w["P"], w["n1"], w["a"], w["d1"], w["d2"], int(round(w["z1"])), int(round(w["z2"])),
                                  el.KETTEN[w["kette"]] if w["art"] == "Rollenkette" else w["p"])),
        ("Motorauslegung", "Leistung, Drehmoment und Getriebeübersetzung für Hubwerke, Fahrantriebe und Förderbänder "
                           "– mit Motorvorschlag aus der IEC-Reihe und Bewegungsprofil.", [
            Auswahl("art", "Antrieb", antrieb.ANTRIEBSARTEN),
            Zahl("m", "bewegte Masse m", "kg", 1000, 0.1, 1e6, 1, log=True),
            Zahl("v", "Geschwindigkeit v", "m/s", 0.5, 0.001, 20, 3, log=True),
            Zahl("ta", "Beschleunigungszeit t_a", "s", 1, 0.05, 60, 2, log=True),
            Zahl("D", "Rad-/Trommel-Ø D", "mm", 200, 10, 3000, 0, log=True),
            Zahl("mu", "Reibungs-/Rollwiderstandszahl μ", "", 0.02, 0, 1, 3, sichtbar=lambda w: not w["art"].startswith("Hub")),
            Zahl("alpha", "Steigung α", "°", 0, 0, 89, 1, sichtbar=lambda w: not w["art"].startswith("Hub")),
            Zahl("eta", "Gesamtwirkungsgrad η", "", 0.85, 0.3, 1, 2),
            Zahl("nmot", "Motordrehzahl", "1/min", 1450, 100, 6000, 0),
            Zahl("i", "Getriebe i (0 = berechnen)", "", 0, 0, 1000, 2),
            Zahl("Sf", "Leistungszuschlag", "", 1.2, 1, 3, 2),
            Zahl("s", "Verfahrweg (0 = ohne)", "m", 0, 0, 10000, 2),
        ], lambda w: antrieb.motor(w["art"], w["m"], w["v"], w["ta"], w["D"], w["eta"], w["i"], w["mu"], w["alpha"],
                                   w["nmot"], w["Sf"], w["s"])),
        ("Massenträgheit & Hochlauf", "Massenträgheitsmoment von Zylinder, Rohr, Kugel, Quader, reduziert über ein "
                                      "Getriebe, kinetische Energie und Hochlaufzeit.", [
            Auswahl("form", "Körper", antrieb.TRAEG_FORMEN),
            Zahl("D", "Durchmesser D (Punktmasse: 2·Radius)", "mm", 300, 1, 10000, 0, log=True),
            Zahl("d", "Innen-Ø d bzw. Dicke", "mm", 100, 0.1, 10000, 1, log=True,
                 sichtbar=lambda w: w["form"] in antrieb.TRAEG_FORMEN[1:2] + antrieb.TRAEG_FORMEN[3:4]),
            Zahl("L", "Länge L", "mm", 50, 0.1, 20000, 1, log=True,
                 sichtbar=lambda w: w["form"] in antrieb.TRAEG_FORMEN[:2] + antrieb.TRAEG_FORMEN[3:4]),
            Zahl("b", "Breite b", "mm", 100, 0.1, 20000, 1, log=True, sichtbar=lambda w: w["form"] == antrieb.TRAEG_FORMEN[3]),
            Zahl("mp", "Masse", "kg", 10, 0.001, 1e6, 3, log=True, sichtbar=lambda w: w["form"] == antrieb.TRAEG_FORMEN[4]),
            Zahl("rho", "Dichte ρ", "g/cm³", 7.85, 0.1, 25, 2, sichtbar=lambda w: w["form"] != antrieb.TRAEG_FORMEN[4]),
            Zahl("i", "Getriebeübersetzung i", "", 10, 1, 1000, 2, log=True),
            Zahl("Jz", "Zusatz-Trägheit (Motor)", "kg·m²", 0.005, 0, 100, 4),
            Zahl("nL", "Drehzahl der Last", "1/min", 145, 1, 30000, 0, log=True),
            Zahl("MM", "Motormoment (Hochlauf)", "N·m", 20, 0.01, 1e5, 2, log=True),
            Zahl("ML", "Lastmoment an der Motorwelle", "N·m", 5, 0, 1e5, 2),
        ], lambda w: antrieb.traegheit(w["form"], w["D"], w["d"], w["L"], w["b"], w["rho"], w["mp"], w["Jz"], w["i"],
                                       w["nL"], w["MM"], w["ML"])),
        ("Gewindetrieb", "Trapezgewindespindel und Kugelgewindetrieb: Antriebsmoment, Wirkungsgrad, Selbsthemmung, "
                         "Flächenpressung bzw. Lebensdauer.", [
            Auswahl("art", "Art", antrieb.SPINDELARTEN),
            Zahl("F", "Axialkraft F", "N", 5000, 1, 1e7, 0, log=True),
            Zahl("v", "Verfahrgeschwindigkeit v", "mm/s", 20, 0.01, 5000, 2, log=True),
            Auswahl("g", "Gewinde", list(antrieb.TRAPEZ), "Tr 20×4", sichtbar=lambda w: w["art"].startswith("Trapez")),
            Zahl("mu", "Reibzahl μ", "", 0.1, 0.01, 0.5, 3, sichtbar=lambda w: w["art"].startswith("Trapez")),
            Zahl("m", "Mutterlänge", "mm", 30, 2, 1000, 0, sichtbar=lambda w: w["art"].startswith("Trapez")),
            Zahl("pzul", "zul. Flächenpressung", "N/mm²", 10, 1, 100, 1, sichtbar=lambda w: w["art"].startswith("Trapez")),
            Zahl("dk", "Nenn-Ø Kugelgewinde", "mm", 20, 4, 200, 0, sichtbar=lambda w: not w["art"].startswith("Trapez")),
            Zahl("Pk", "Steigung P", "mm", 5, 1, 100, 1, sichtbar=lambda w: not w["art"].startswith("Trapez")),
            Zahl("etak", "Wirkungsgrad η", "", 0.9, 0.5, 0.99, 2, sichtbar=lambda w: not w["art"].startswith("Trapez")),
            Zahl("Ck", "dyn. Tragzahl C", "kN", 12, 0.5, 2000, 1, log=True, sichtbar=lambda w: not w["art"].startswith("Trapez")),
            Zahl("Lk", "geforderte Lebensdauer", "h", 10000, 100, 200000, 0, log=True, sichtbar=lambda w: not w["art"].startswith("Trapez")),
        ], lambda w: antrieb.gewindetrieb(w["art"], w["F"], w["v"], w["g"], w["mu"], w["m"], w["pzul"], w["dk"], w["Pk"],
                                          w["etak"], w["Ck"], w["Lk"])),
        ("Rohrleitungen", "Hydraulik- und Wasserleitungen: Strömungsgeschwindigkeit, Reynoldszahl, Druckverlust und "
                          "empfohlener Innendurchmesser.", [
            Zahl("Q", "Volumenstrom Q", "l/min", 40, 0.1, 10000, 1, log=True),
            Zahl("d", "Innendurchmesser d", "mm", 12, 1, 1000, 1, log=True),
            Zahl("L", "Leitungslänge L", "m", 5, 0.1, 10000, 1, log=True),
            Auswahl("medium", "Medium", list(fluid.MEDIEN)),
            Zahl("nu", "kinematische Viskosität ν", "mm²/s", 46, 0.1, 5000, 1, log=True,
                 sichtbar=lambda w: w["medium"] == "Eigene Werte eingeben"),
            Zahl("rho", "Dichte ρ", "kg/m³", 870, 500, 2000, 0, sichtbar=lambda w: w["medium"] == "Eigene Werte eingeben"),
            Auswahl("k", "Leitung (Rauheit)", list(fluid.ROHR_RAUHEIT), "Hydraulikschlauch (k = 0,02 mm)"),
            Zahl("zeta", "Summe Einzelwiderstände Σζ", "", 2, 0, 200, 1),
            Auswahl("art", "Leitungsart (Richtwert v)", list(fluid.LEITUNGEN)),
        ], lambda w: fluid.rohrleitung(w["Q"], w["d"], w["L"], w["medium"], w["nu"], w["rho"], w["k"], w["zeta"], w["art"])),
        ("Hydrospeicher", "Blasen- und Membranspeicher: erforderliches Volumen aus Nutzvolumen und Drücken, "
                          "isotherm oder adiabat.", [
            Zahl("p1", "minimaler Betriebsdruck p1", "bar", 100, 1, 1000, 0, log=True),
            Zahl("p2", "maximaler Betriebsdruck p2", "bar", 180, 1, 1000, 0, log=True),
            Zahl("dV", "Nutzvolumen ΔV", "l", 1.5, 0.01, 500, 2, log=True),
            Auswahl("z", "Zustandsänderung", fluid.ZUSTAND),
            Zahl("f", "Vorfüllfaktor p0/p1", "", 0.9, 0.3, 0.97, 2),
        ], lambda w: fluid.hydrospeicher(w["p1"], w["p2"], w["dV"], w["z"], w["f"])),
        ("Schnittwerte", "Drehen, Fräsen, Bohren: Drehzahl, Vorschubgeschwindigkeit, Zeitspanvolumen, Schnittkraft "
                         "und Leistung – mit Richtwerten je Werkstoff.", [
            Auswahl("verf", "Verfahren", ws.VERFAHREN),
            Auswahl("wst", "Werkstoff", list(ws.ZERSPAN)),
            Auswahl("ss", "Schneidstoff", ws.SCHNEIDSTOFFE),
            Zahl("D", "Durchmesser D", "mm", 50, 0.5, 2000, 1, log=True),
            Zahl("vc", "Schnittgeschwindigkeit (0 = Richtwert)", "m/min", 0, 0, 2000, 0),
            Zahl("f", "Vorschub f bzw. fz", "mm", 0.2, 0.005, 3, 3, log=True),
            Zahl("z", "Zähnezahl z", "", 4, 1, 50, 0, sichtbar=lambda w: w["verf"] == "Fräsen"),
            Zahl("ap", "Schnitttiefe ap", "mm", 2, 0.05, 50, 2, sichtbar=lambda w: w["verf"] != "Bohren"),
            Zahl("ae", "Arbeitseingriff ae", "mm", 20, 0.1, 500, 1, sichtbar=lambda w: w["verf"] == "Fräsen"),
            Zahl("L", "Bearbeitungslänge L", "mm", 100, 1, 10000, 0, log=True),
            Zahl("eta", "Wirkungsgrad Maschine η", "", 0.8, 0.4, 1, 2),
        ], lambda w: ws.schnittwerte(w["verf"], w["wst"], w["ss"], w["D"], w["vc"], w["f"], int(round(w["z"])), w["ap"],
                                     w["ae"], w["L"], w["eta"])),
        ("Blech biegen", "Gestreckte Länge (Zuschnitt) von Biegeteilen nach DIN 6935 mit Ausgleichswert und k-Faktor.", [
            Auswahl("form", "Biegeteil", ws.BIEGEFORMEN),
            Zahl("t", "Blechdicke s", "mm", 2, 0.1, 50, 2, log=True),
            Zahl("r", "Innenradius r", "mm", 2, 0, 500, 1),
            Zahl("beta", "Öffnungswinkel β (90° = rechtwinklig)", "°", 90, 1, 179, 0),
            Zahl("a", "Schenkel a (außen)", "mm", 50, 1, 10000, 1, log=True),
            Zahl("b", "Schenkel b (außen)", "mm", 30, 1, 10000, 1, log=True),
            Zahl("c", "Schenkel c (außen)", "mm", 50, 1, 10000, 1, log=True, sichtbar=lambda w: w["form"] != ws.BIEGEFORMEN[0]),
        ], lambda w: ws.blech_biegen(w["form"], w["t"], w["r"], w["beta"], w["a"], w["b"], w["c"])),
        ("Wärmeausdehnung", "Längen- und Durchmesseränderung bei Temperaturänderung, Wärmespannung und Vergleich "
                            "zweier Werkstoffe.", [
            Auswahl("w1", "Werkstoff", list(ws.AUSDEHNUNG)),
            Zahl("L", "Länge bzw. Durchmesser", "mm", 1000, 0.1, 1e6, 1, log=True),
            Zahl("T1", "Temperatur vorher T1", "°C", 20, -200, 1000, 1),
            Zahl("T2", "Temperatur nachher T2", "°C", 80, -200, 1000, 1),
            Auswahl("w2", "Vergleich mit", ["kein Vergleich"] + list(ws.AUSDEHNUNG), "kein Vergleich"),
        ], lambda w: ws.waermeausdehnung(w["w1"], w["L"], w["T1"], w["T2"], werkstoff2=w["w2"])),
        ("Profile & Bleche (Gewicht)", "Metergewicht und Masse von IPE, HEA, HEB, UPN, Flach-, Rund-, Vierkantstahl, "
                                       "Rohren, Winkeln und Blechen – mit Querschnittswerten.", [
            Auswahl("art", "Profil", ws.PROFILARTEN),
            Auswahl("g", "Größe", [g for a in ws.REIHEN for g in ws.profil_groessen(a)], "IPE 200",
                    sichtbar=_profil_vorhanden, optionen_von=lambda w: ws.profil_groessen(w["art"]) or ["IPE 200"]),
            Zahl("a", "Maß a", "mm", 50, 0.5, 10000, 1, log=True, sichtbar=lambda w: not _profil_vorhanden(w),
                 label_von=lambda w: {"Rundstahl": "Durchmesser d", "Rundrohr": "Außendurchmesser D",
                                      "Blech / Platte": "Länge a"}.get(w["art"], "Breite / Schenkel a")),
            Zahl("b", "Maß b", "mm", 30, 0.5, 10000, 1, log=True,
                 sichtbar=lambda w: w["art"] in ("Vierkant-/Rechteckrohr", "Blech / Platte"),
                 label_von=lambda w: "Breite b"),
            Zahl("t", "Dicke t", "mm", 5, 0.1, 500, 2, log=True,
                 sichtbar=lambda w: w["art"] in ("Flachstahl", "Rundrohr", "Vierkant-/Rechteckrohr", "Winkel gleichschenklig", "Blech / Platte"),
                 label_von=lambda w: "Wandstärke t" if "rohr" in w["art"] else "Dicke t"),
            Zahl("L", "Länge L", "m", 6, 0.01, 100, 2, sichtbar=lambda w: w["art"] != "Blech / Platte"),
            Zahl("n", "Stückzahl", "", 1, 1, 100000, 0, log=True),
            Auswahl("rho", "Werkstoff", list(ws.DICHTE_STAHL)),
        ], lambda w: ws.profil_gewicht(w["art"], w["g"], w["a"], w["b"], w["t"], w["L"], int(round(w["n"])), w["rho"])),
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
    "Statik": ["Auflagerkräfte (4 Auflager)", "Träger mit mehreren Lasten", "Schwerpunkt", "Anschlagmittel"],
    "Maschinenelemente": ["Schrauben", "Wellen", "Passfedern", "Zahnräder", "Wälzlager", "Passungen", "Pressverband",
                          "Schweißnähte", "Federn", "Riemen- & Kettentrieb"],
    "Antriebstechnik": ["Motorauslegung", "Massenträgheit & Hochlauf", "Gewindetrieb"],
    "Fluidtechnik": ["Pneumatikzylinder", "Hydraulikzylinder", "Rohrleitungen", "Hydrospeicher"],
    "Werkstatt": ["Schnittwerte", "Blech biegen", "Wärmeausdehnung", "Profile & Bleche (Gewicht)"],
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
