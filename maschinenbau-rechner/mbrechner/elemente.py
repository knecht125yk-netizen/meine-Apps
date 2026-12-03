"""Weitere Maschinenelemente: Wälzlager, ISO-Passungen, Pressverband, Schweißnähte, Federn,
Riemen- und Kettentriebe.

Die Tabellenwerte (ISO 286, Lagerfaktoren, Festigkeiten) sind übliche Richtwerte aus Norm und
Fachliteratur. Für die endgültige Auslegung immer Herstellerkatalog bzw. Norm prüfen.
"""
from __future__ import annotations

import bisect
import math
from typing import List

from .rechnung import Rechnung, fmt

PI = math.pi


def _verlauf(titel, xlabel, felder, xname="x", xeinheit="", **k):
    d = {"typ": "verlauf", "titel": titel, "xlabel": xlabel, "felder": felder, "xname": xname, "xeinheit": xeinheit}
    d.update(k)
    return d


def _kurve(name, xs, ys, **k):
    d = {"name": name, "x": [round(x, 6) for x in xs], "y": [round(y, 6) if y is not None and math.isfinite(y) else None for y in ys]}
    d.update(k)
    return d


def _linspace(a, b, n=81):
    return [a + (b - a) * i / (n - 1) for i in range(n)]


# ---------------------------------------------------------------------------
# Wälzlager (DIN ISO 281)
# ---------------------------------------------------------------------------

LAGERARTEN = ["Rillenkugellager", "Schrägkugellager / Vierpunktlager", "Zylinderrollenlager",
              "Kegelrollenlager", "Pendelrollenlager", "Axial-Rillenkugellager"]
ZUVERLAESSIGKEIT = {"90 % (Standard L10)": 1.0, "95 %": 0.64, "96 %": 0.55, "97 %": 0.47, "98 %": 0.37, "99 %": 0.25}
# Rillenkugellager: f0·Fa/C0 → (e, Y) für Fa/Fr > e, X = 0,56 (vereinfacht ohne f0: Fa/C0)
_RILLEN = [(0.014, 0.19, 2.30), (0.028, 0.22, 1.99), (0.056, 0.26, 1.71), (0.084, 0.28, 1.55), (0.11, 0.30, 1.45),
           (0.17, 0.34, 1.31), (0.28, 0.38, 1.15), (0.42, 0.42, 1.04), (0.56, 0.44, 1.00)]


def _rillen_eY(fa_c0):
    if fa_c0 <= _RILLEN[0][0]:
        return _RILLEN[0][1:]
    for (a, e1, y1), (b, e2, y2) in zip(_RILLEN, _RILLEN[1:]):
        if fa_c0 <= b:
            u = (fa_c0 - a) / (b - a)
            return e1 + (e2 - e1) * u, y1 + (y2 - y1) * u
    return _RILLEN[-1][1:]


def waelzlager(art: str, C: float, C0: float, Fr: float, Fa: float, n: float, L_erf: float,
               zuverl: str = "90 % (Standard L10)", e_kat: float = 0.3, Y_kat: float = 2.0, a_iso: float = 1.0,
               s0_erf: float = 1.0) -> Rechnung:
    """C, C0 in kN, Fr/Fa in kN, n in 1/min, L_erf in Stunden."""
    if C <= 0 or n <= 0:
        raise ValueError("Tragzahl C und Drehzahl n müssen größer als 0 sein.")
    r = Rechnung(f"Wälzlager – {art}")
    r.eingabe("Lagerart", "", art)
    r.eingabe("dynamische Tragzahl", "C", C, "kN")
    r.eingabe("statische Tragzahl", "C_0", C0, "kN")
    r.eingabe("Radialkraft", "F_r", Fr, "kN")
    r.eingabe("Axialkraft", "F_a", Fa, "kN")
    r.eingabe("Drehzahl", "n", n, "1/min")
    r.eingabe("geforderte Lebensdauer", "L_h,erf", L_erf, "h")
    r.eingabe("Erlebenswahrscheinlichkeit", "", zuverl)
    kugel = art in ("Rillenkugellager", "Schrägkugellager / Vierpunktlager", "Axial-Rillenkugellager")
    p = 3.0 if kugel else 10 / 3
    S = r.schritt
    S("Lebensdauerexponent", r"p = 3\ \mathrm{(Kugel)},\ \frac{10}{3}\ \mathrm{(Rolle)}", "p", p)
    if art == "Rillenkugellager":
        e, Y = _rillen_eY(Fa / C0 if C0 > 0 else 0)
        S("Verhältnis Axialkraft zu C0", r"\frac{F_a}{C_0}", "Fa/C0", Fa / C0 if C0 else 0)
        S("Grenzwert e (Tabelle)", r"e = f\left(\frac{F_a}{C_0}\right)", "e", e)
        X = 0.56
    elif art == "Zylinderrollenlager":
        e, X, Y = float("inf"), 1.0, 0.0
        if Fa > 0:
            r.hinweise.append("Zylinderrollenlager (Bauform NU/N) nehmen keine Axialkraft auf – Fa wird nicht "
                              "berücksichtigt. Bauformen NJ/NUP nur geringe Axialkräfte.")
    elif art == "Axial-Rillenkugellager":
        e, X, Y = 0.0, 0.0, 1.0
        if Fr > 0:
            r.hinweise.append("Axial-Rillenkugellager nehmen keine Radialkraft auf – nur Fa wird berücksichtigt.")
    else:
        e, X, Y = e_kat, (0.4 if art != "Schrägkugellager / Vierpunktlager" else 0.35), Y_kat
        if art == "Pendelrollenlager":
            X = 0.67
        r.hinweise.append(f"Für {art} e und Y aus dem Herstellerkatalog übernehmen (eingegeben: e = {fmt(e_kat)}, "
                          f"Y = {fmt(Y_kat)}). Bei Kegelrollen- und Schrägkugellagern die inneren Axialkräfte "
                          f"der Lagerpaarung berücksichtigen.")
    if art == "Axial-Rillenkugellager":
        P = S("dynamisch äquivalente Belastung", r"P = F_a", "P", Fa, "kN")
    elif Fr > 0 and Fa / Fr <= e:
        P = S("dynamisch äquivalente Belastung (Fa/Fr ≤ e)", r"P = F_r", "P", Fr, "kN")
    else:
        if art == "Pendelrollenlager":
            pass
        P = S("dynamisch äquivalente Belastung (Fa/Fr > e)", r"P = X\,F_r + Y\,F_a", "P", X * Fr + Y * Fa, "kN",
              f"P = {fmt(X)} · {fmt(Fr)} + {fmt(Y)} · {fmt(Fa)}")
    if P <= 0:
        raise ValueError("Die Lagerbelastung ist 0 – bitte Radial- oder Axialkraft eingeben.")
    L10 = S("nominelle Lebensdauer in Mio. Umdrehungen", r"L_{10} = \left(\frac{C}{P}\right)^p", "L_10",
            (C / P) ** p, "Mio. U")
    L10h = S("nominelle Lebensdauer in Stunden", r"L_{10h} = \frac{10^6\,L_{10}}{60\,n}", "L_10h", L10 * 1e6 / (60 * n), "h")
    a1 = ZUVERLAESSIGKEIT[zuverl]
    Lnm = S("erweiterte Lebensdauer", r"L_{nm} = a_1\,a_{ISO}\,L_{10h}", "L_nmh", a1 * a_iso * L10h, "h",
            f"L = {fmt(a1)} · {fmt(a_iso)} · {fmt(L10h)} h")
    r.nachweis("Lebensdauer", Lnm / L_erf, 1.0, r"S = \frac{L_{nm}}{L_{h,erf}}", f"S = {fmt(Lnm)} h / {fmt(L_erf)} h")
    if C0 > 0:
        P0 = Fa if art == "Axial-Rillenkugellager" else max(Fr, (0.6 * Fr + 0.5 * Fa) if kugel else (Fr + 0.9 * Fa if art != "Zylinderrollenlager" else Fr))
        S("statisch äquivalente Belastung", r"P_0 = \max(F_r,\ X_0\,F_r + Y_0\,F_a)", "P_0", P0, "kN")
        r.nachweis("statische Tragsicherheit", C0 / P0, s0_erf, r"s_0 = \frac{C_0}{P_0}", f"s0 = {fmt(C0)} / {fmt(P0)}")
    C_erf = S("erforderliche dynamische Tragzahl", r"C_{erf} = P\,\left(\frac{60\,n\,L_{h,erf}}{10^6\,a_1\,a_{ISO}}\right)^{1/p}",
              "C_erf", P * (60 * n * L_erf / (1e6 * a1 * a_iso)) ** (1 / p), "kN")
    r.kennwerte = [("Lebensdauer", f"{fmt(Lnm)} h"), ("in Jahren (8 h/Tag, 250 Tage)", fmt(Lnm / 2000)),
                   ("äquivalente Last P", f"{fmt(P)} kN"), ("erforderlich C", f"≥ {fmt(C_erf)} kN")]
    r.hinweise.append("Richtwerte für die geforderte Lebensdauer: Haushaltsgeräte 300–3.000 h, Elektromotoren "
                      "10.000–30.000 h, Werkzeugmaschinen 20.000–40.000 h, Dauerbetrieb 24 h 40.000–100.000 h.")
    r.hinweise.append("a_ISO berücksichtigt Schmierung und Verschmutzung (1 = ohne genaue Angabe; gute Schmierung "
                      "und Sauberkeit ergeben Werte > 1). Werte aus Herstellerkatalog.")
    xs = _linspace(0.2 * P, 2.5 * P, 80)
    ys = [a1 * a_iso * (C / x) ** p * 1e6 / (60 * n) for x in xs]
    r.plot = _verlauf("Lebensdauer über der Lagerbelastung", "äquivalente Belastung P in kN",
                      [{"titel": "Lebensdauer L_nm", "einheit": "h", "log": True, "grenze": L_erf,
                        "grenze_text": f"gefordert {fmt(L_erf)} h", "kurven": [_kurve("Lebensdauer", xs, ys)]}],
                      xname="P", xeinheit="kN", punkte=[{"x": P, "y": Lnm, "text": "Betriebspunkt"}])
    return r


# ---------------------------------------------------------------------------
# ISO-Passungen (ISO 286)
# ---------------------------------------------------------------------------

_BEREICHE = [3, 6, 10, 18, 30, 50, 80, 120, 180, 250, 315, 400, 500]
_IT = {
    4: [3, 4, 4, 5, 6, 7, 8, 10, 12, 14, 16, 18, 20],
    5: [4, 5, 6, 8, 9, 11, 13, 15, 18, 20, 23, 25, 27],
    6: [6, 8, 9, 11, 13, 16, 19, 22, 25, 29, 32, 36, 40],
    7: [10, 12, 15, 18, 21, 25, 30, 35, 40, 46, 52, 57, 63],
    8: [14, 18, 22, 27, 33, 39, 46, 54, 63, 72, 81, 89, 97],
    9: [25, 30, 36, 43, 52, 62, 74, 87, 100, 115, 130, 140, 155],
    10: [40, 48, 58, 70, 84, 100, 120, 140, 160, 185, 210, 230, 250],
    11: [60, 75, 90, 110, 130, 160, 190, 220, 250, 290, 320, 360, 400],
    12: [100, 120, 150, 180, 210, 250, 300, 350, 400, 460, 520, 570, 630],
}
# Grundabmaße der Wellen in µm: a–h → es (oberes Abmaß), k–s → ei (unteres Abmaß)
_WELLE = {
    "d": [-20, -30, -40, -50, -65, -80, -100, -120, -145, -170, -190, -210, -230],
    "e": [-14, -20, -25, -32, -40, -50, -60, -72, -85, -100, -110, -125, -135],
    "f": [-6, -10, -13, -16, -20, -25, -30, -36, -43, -50, -56, -62, -68],
    "g": [-2, -4, -5, -6, -7, -9, -10, -12, -14, -15, -17, -18, -20],
    "h": [0] * 13,
    "k": [0, 1, 1, 1, 2, 2, 2, 3, 3, 4, 4, 4, 5],
    "m": [2, 4, 6, 7, 8, 9, 11, 13, 15, 17, 20, 21, 23],
    "n": [4, 8, 10, 12, 15, 17, 20, 23, 27, 31, 34, 37, 40],
    "p": [6, 12, 15, 18, 22, 26, 32, 37, 43, 50, 56, 62, 68],
}
# feinere Stufung (Bereichsgrenzen) für c, r, s
_FEIN = [3, 6, 10, 18, 30, 40, 50, 65, 80, 100, 120, 140, 160, 180, 200, 225, 250, 280, 315, 355, 400, 450, 500]
_WELLE_FEIN = {
    "c": [-60, -70, -80, -95, -110, -120, -130, -140, -150, -170, -180, -200, -210, -230, -240, -260, -280, -300,
          -330, -360, -400, -440, -480],
    "r": [10, 15, 19, 23, 28, 34, 34, 41, 43, 51, 54, 63, 65, 68, 77, 80, 84, 94, 98, 108, 114, 126, 132],
    "s": [14, 19, 23, 28, 35, 43, 43, 53, 59, 71, 79, 92, 100, 108, 122, 130, 140, 158, 170, 190, 208, 232, 252],
}
BOHRUNGEN = ["H6", "H7", "H8", "H9", "H11", "G6", "G7", "F7", "F8", "E8", "E9", "D9", "D10", "C11", "JS6", "JS7",
             "K6", "K7", "M6", "M7", "N6", "N7", "N9", "P6", "P7", "R7", "S7"]
WELLEN = ["h5", "h6", "h7", "h8", "h9", "h11", "g5", "g6", "f6", "f7", "e7", "e8", "d9", "d10", "c11", "js5", "js6",
          "k5", "k6", "m5", "m6", "n5", "n6", "p6", "r6", "s6", "s7"]
# Empfohlene Passungen (Einheitsbohrung) mit kurzer Anwendung
EMPFOHLEN = {
    "H7/s6": "Presspassung – Bronzebuchsen, Zahnkränze, ohne Zusatzsicherung",
    "H7/r6": "Presspassung – Lagerbuchsen, Kupplungsnaben, Ringe",
    "H7/p6": "Übermaßpassung leicht – Zentrierungen, Buchsen",
    "H7/n6": "Übergang (meist Übermaß) – Zahnräder, Kupplungen mit Passfeder",
    "H7/m6": "Übergang – Riemenscheiben, Zahnräder, gut zu fügen",
    "H7/k6": "Übergang (meist Spiel) – Wälzlager-Innenring, Kupplungen, mit Hammer fügbar",
    "H7/js6": "Übergang – leicht fügbare Naben, Handräder",
    "H7/h6": "Gleitpassung – Zentrierungen, Wechselräder, verschiebbare Teile",
    "H7/g6": "Spielpassung eng – Gleitlager genau, Kolben, verschiebbare Räder",
    "H7/f7": "Spielpassung – Gleitlager, Hebel, Kolbenschieber",
    "H8/f7": "Spielpassung – Gleitlager allgemein",
    "H8/e8": "Spielpassung reichlich – mehrfach gelagerte Wellen",
    "H8/d9": "Spielpassung weit – Lager in Landmaschinen, Transmissionen",
    "H11/c11": "Spielpassung sehr weit – Gelenke, Scharniere, grobe Teile",
}
EIGENE_KLASSEN = "Bohrung und Welle frei wählen"


def _ber(d, grenzen):
    if d <= 0 or d > 500:
        raise ValueError("ISO 286 ist hier für Nennmaße über 0 bis 500 mm hinterlegt.")
    return bisect.bisect_left(grenzen, d)


def _it(d, grad):
    if grad not in _IT:
        raise ValueError(f"Toleranzgrad IT{grad} ist nicht hinterlegt (IT4–IT12).")
    return _IT[grad][_ber(d, _BEREICHE)]


def _klasse(text):
    i = next(i for i, c in enumerate(text) if c.isdigit())
    return text[:i], int(text[i:])


def welle_abmasse(d: float, klasse: str):
    """(es, ei) in µm."""
    b, grad = _klasse(klasse)
    it = _it(d, grad)
    if b == "js":
        return it / 2, -it / 2
    if b in _WELLE_FEIN:
        g = _WELLE_FEIN[b][_ber(d, _FEIN)]
    else:
        g = _WELLE[b][_ber(d, _BEREICHE)]
    if b == "k" and not 4 <= grad <= 7:
        g = 0
    if b in ("c", "d", "e", "f", "g", "h"):
        return g, g - it
    return g + it, g


def bohrung_abmasse(d: float, klasse: str):
    """(ES, EI) in µm."""
    B, grad = _klasse(klasse)
    b = B.lower()
    it = _it(d, grad)
    if b == "js":
        return it / 2, -it / 2
    if b in ("c", "d", "e", "f", "g", "h"):
        EI = -welle_abmasse(d, b + str(grad))[0]
        return EI + it, EI
    ei_welle = (_WELLE_FEIN[b][_ber(d, _FEIN)] if b in _WELLE_FEIN else _WELLE[b][_ber(d, _BEREICHE)])
    if b == "k":
        ei_welle = _WELLE["k"][_ber(d, _BEREICHE)]
    delta = 0 if d <= 3 or grad - 1 not in _IT else it - _it(d, grad - 1)
    if b in ("k", "m", "n"):
        if grad <= 8:
            ES = -ei_welle + delta
        else:
            ES = 0 if b in ("k", "n") else -ei_welle
        if b == "k" and grad > 8:
            ES = 0
    else:   # p, r, s
        ES = -ei_welle + (delta if grad <= 7 else 0)
    return ES, ES - it


def passung(d: float, bohrung: str, welle: str) -> Rechnung:
    ES, EI = bohrung_abmasse(d, bohrung)
    es, ei = welle_abmasse(d, welle)
    r = Rechnung(f"Passung Ø{fmt(d)} {bohrung}/{welle}")
    r.eingabe("Nennmaß", "N", d, "mm")
    r.eingabe("Toleranzklasse Bohrung", "", bohrung)
    r.eingabe("Toleranzklasse Welle", "", welle)
    S = r.schritt
    S("oberes Abmaß Bohrung", r"ES", "ES", ES, "µm")
    S("unteres Abmaß Bohrung", r"EI", "EI", EI, "µm")
    S("oberes Abmaß Welle", r"es", "es", es, "µm")
    S("unteres Abmaß Welle", r"ei", "ei", ei, "µm")
    S("Höchstmaß Bohrung", r"G_{oB} = N + ES", "G_oB", d + ES / 1000, "mm")
    S("Mindestmaß Bohrung", r"G_{uB} = N + EI", "G_uB", d + EI / 1000, "mm")
    S("Höchstmaß Welle", r"G_{oW} = N + es", "G_oW", d + es / 1000, "mm")
    S("Mindestmaß Welle", r"G_{uW} = N + ei", "G_uW", d + ei / 1000, "mm")
    Pmax = S("Höchstspiel (negativ = Mindestübermaß)", r"P_{SH} = ES - ei", "P_SH", ES - ei, "µm")
    Pmin = S("Mindestspiel (negativ = Höchstübermaß)", r"P_{SM} = EI - es", "P_SM", EI - es, "µm")
    S("Passtoleranz", r"T_P = T_B + T_W = (ES - EI) + (es - ei)", "T_P", (ES - EI) + (es - ei), "µm")
    if Pmin >= 0:
        art = "Spielpassung"
    elif Pmax <= 0:
        art = "Übermaßpassung"
    else:
        art = "Übergangspassung"
    v = lambda x: ("+" if x > 0 else "") + fmt(x)
    r.kennwerte = [("Passungsart", art), (f"Bohrung {bohrung}", f"{v(ES)} / {v(EI)} µm"),
                   (f"Welle {welle}", f"{v(es)} / {v(ei)} µm"),
                   ("Spiel" if art == "Spielpassung" else "Übermaß" if art == "Übermaßpassung" else "Spiel … Übermaß",
                    f"{fmt(Pmin)} … {fmt(Pmax)} µm" if art == "Spielpassung" else
                    f"{fmt(-Pmax)} … {fmt(-Pmin)} µm" if art == "Übermaßpassung" else
                    f"Spiel ≤ {fmt(Pmax)} µm, Übermaß ≤ {fmt(-Pmin)} µm")]
    r.tabelle = {"titel": "Grenzmaße", "spalten": ["", "oberes Abmaß", "unteres Abmaß", "Höchstmaß", "Mindestmaß"],
                 "zeilen": [[f"Bohrung {bohrung}", f"{v(ES)} µm", f"{v(EI)} µm", f"{d + ES / 1000:.3f} mm".replace(".", ","),
                             f"{d + EI / 1000:.3f} mm".replace(".", ",")],
                            [f"Welle {welle}", f"{v(es)} µm", f"{v(ei)} µm", f"{d + es / 1000:.3f} mm".replace(".", ","),
                             f"{d + ei / 1000:.3f} mm".replace(".", ",")]], "markiert": None}
    k = f"{bohrung}/{welle}"
    if k in EMPFOHLEN:
        r.hinweise.append(f"{k}: {EMPFOHLEN[k]}.")
    r.hinweise.append("Abmaße nach ISO 286-2 (Werte in µm = 1/1000 mm). Höchstspiel positiv = Spiel, negativ = Übermaß.")
    # Toleranzfeld-Skizze (x: Breite beliebig, y: µm)
    alle = [ES, EI, es, ei, 0]
    spann = max(alle) - min(alle) or 10
    breite = spann * 1.4
    fl = [{"pfade": [[[0, EI], [breite, EI], [breite, ES], [0, ES]]], "ton": 0.75, "rand": True},
          {"pfade": [[[breite * 1.3, ei], [breite * 2.3, ei], [breite * 2.3, es], [breite * 1.3, es]]], "ton": 0.35, "rand": True}]
    pkt = [{"p": [breite * 0.05, ES], "text": f"Bohrung {bohrung}"}, {"p": [breite * 1.35, es], "text": f"Welle {welle}"},
           {"p": [-breite * 0.5, 0], "text": "Nulllinie"}]
    from .geometrie import _mass, _skizze
    masse_ = [_mass([0, EI], [0, ES], f"{v(ES)}/{v(EI)}", breite * 0.15), _mass([breite * 2.3, ei], [breite * 2.3, es], f"{v(es)}/{v(ei)}", -breite * 0.15)]
    r.plot = _skizze(f"Toleranzfelder (µm) – {art}", [f"Ø{fmt(d)} {k}", art, f"Spiel {fmt(Pmin)} … {fmt(Pmax)} µm"],
                     flaechen=fl, hilfs=[[[-breite * 0.6, 0], [breite * 2.9, 0]]], masse=masse_, punkte=pkt)
    return r


# ---------------------------------------------------------------------------
# Pressverband (DIN 7190, elastisch, vereinfacht)
# ---------------------------------------------------------------------------

def pressverband(DF: float, DaA: float, DiI: float, lF: float, U_min: float, U_max: float, EA: float, nuA: float,
                 ReA: float, EI: float, nuI: float, ReI: float, mu: float, RzA: float, RzI: float, alphaA: float,
                 Mt_erf: float = 0.0, S_r: float = 1.5, quelle: str = "") -> Rechnung:
    """Maße in mm, Übermaße/Rauheit in µm, E/Re in N/mm², Mt in N·m, α in 1/K."""
    if not (DiI < DF < DaA):
        raise ValueError("Es muss gelten: Innendurchmesser Welle < Fugendurchmesser < Außendurchmesser Nabe.")
    if U_max < U_min:
        raise ValueError("Das Höchstübermaß muss größer als das Mindestübermaß sein.")
    r = Rechnung("Pressverband (DIN 7190, vereinfacht)")
    for t, s, w, e in [("Fugendurchmesser", "D_F", DF, "mm"), ("Außendurchmesser Nabe", "D_aA", DaA, "mm"),
                       ("Innendurchmesser Welle (0 = voll)", "D_iI", DiI, "mm"), ("Fugenlänge", "l_F", lF, "mm"),
                       ("Übermaß", "U", f"{fmt(U_min)} … {fmt(U_max)}" + (f" ({quelle})" if quelle else ""), "µm"),
                       ("Haftbeiwert", "μ", mu, ""), ("Rauheit Nabe / Welle", "Rz", f"{fmt(RzA)} / {fmt(RzI)}", "µm")]:
        r.eingabe(t, s, w, e)
    S = r.schritt
    QA = S("Durchmesserverhältnis Nabe", r"Q_A = \frac{D_F}{D_{aA}}", "Q_A", DF / DaA)
    QI = S("Durchmesserverhältnis Welle", r"Q_I = \frac{D_{iI}}{D_F}", "Q_I", DiI / DF)
    K = S("Hilfsgröße (Nachgiebigkeit)",
          r"K = \frac{1}{E_A}\left(\frac{1 + Q_A^2}{1 - Q_A^2} + \nu_A\right) + \frac{1}{E_I}\left(\frac{1 + Q_I^2}{1 - Q_I^2} - \nu_I\right)",
          "K", (1 + QA ** 2) / (1 - QA ** 2) / EA + nuA / EA + ((1 + QI ** 2) / (1 - QI ** 2) - nuI) / EI, "mm²/N")
    G = S("Glättung beim Fügen", r"G = 0{,}8\,(Rz_A + Rz_I)", "G", 0.8 * (RzA + RzI), "µm")
    if U_min - G <= 0:
        raise ValueError("Das Mindestübermaß ist kleiner als die Glättung – es bleibt kein wirksames Übermaß.")
    pmin = S("kleinster Fugendruck", r"p_{min} = \frac{(U_{min} - G)/1000}{D_F\,K}", "p_min", (U_min - G) / 1000 / (DF * K), "N/mm²")
    pmax = S("größter Fugendruck", r"p_{max} = \frac{(U_{max} - G)/1000}{D_F\,K}", "p_max", (U_max - G) / 1000 / (DF * K), "N/mm²")
    Mt = S("übertragbares Drehmoment (mit p_min)", r"M_t = \frac{\pi\,D_F^2\,l_F\,\mu\,p_{min}}{2\cdot 1000}", "M_t",
           PI * DF ** 2 * lF * mu * pmin / 2000, "N·m")
    Fax = S("übertragbare Axialkraft (mit p_min)", r"F_{ax} = \pi\,D_F\,l_F\,\mu\,p_{min}", "F_ax", PI * DF * lF * mu * pmin, "N")
    sA = S("Vergleichsspannung Nabe innen (p_max)", r"\sigma_{vA} = \frac{2\,p_{max}}{1 - Q_A^2}", r"\sigma_vA", 2 * pmax / (1 - QA ** 2), "N/mm²")
    sI = S("Vergleichsspannung Welle (p_max)", r"\sigma_{vI} = \frac{2\,p_{max}}{1 - Q_I^2}", r"\sigma_vI",
           2 * pmax / (1 - QI ** 2) if DiI > 0 else pmax, "N/mm²")
    if DiI <= 0:
        r.hinweise.append("Vollwelle: Vergleichsspannung in der Welle σvI = p_max.")
    r.nachweis("Nabe gegen Fließen", ReA / sA, 1.1, r"S = \frac{R_{eA}}{\sigma_{vA}}", f"S = {fmt(ReA)} / {fmt(sA)}")
    r.nachweis("Welle gegen Fließen", ReI / sI, 1.1, r"S = \frac{R_{eI}}{\sigma_{vI}}", f"S = {fmt(ReI)} / {fmt(sI)}")
    if Mt_erf > 0:
        r.nachweis("Rutschsicherheit (Drehmoment)", Mt / Mt_erf, S_r, r"S_R = \frac{M_t}{M_{t,erf}}", f"S = {fmt(Mt)} / {fmt(Mt_erf)}")
    spiel = 0.001 * DF   # Fügespiel ≈ 1 ‰ von DF
    dT = S("Fügetemperatur der Nabe (Übertemperatur)", r"\Delta T = \frac{U_{max}/1000 + S_{\ddot{u}}}{\alpha_A\,D_F}", r"\Delta T",
           (U_max / 1000 + spiel) / (alphaA * DF), "K", f"Fügespiel S_ü ≈ 0,001 · D_F = {fmt(spiel)} mm")
    r.kennwerte = [("Drehmoment übertragbar", f"{fmt(Mt)} N·m"), ("Axialkraft", f"{fmt(Fax / 1000)} kN"),
                   ("Fugendruck", f"{fmt(pmin)} … {fmt(pmax)} N/mm²"), ("Erwärmen der Nabe um", f"{fmt(dT)} K")]
    r.hinweise.append("Haftbeiwerte (Längs-/Querpressverband, trocken): Stahl/Stahl 0,1 … 0,15 (Querpress-, "
                      "Schrumpfverband bis 0,2), Stahl/Grauguss 0,1 … 0,14. Geölt etwa halb so groß.")
    r.hinweise.append("Rein elastische Rechnung. Plastifiziert die Nabe (S < 1), ist eine elastisch-plastische "
                      "Auslegung nach DIN 7190 nötig. Fliehkräfte bei hohen Drehzahlen sind nicht berücksichtigt.")
    us = _linspace(max(G, 0), U_max * 1.3, 60)
    r.plot = _verlauf("Fugendruck und Drehmoment über dem Übermaß", "Übermaß U in µm",
                      [{"titel": "übertragbares Drehmoment", "einheit": "N·m", "fuellen": True,
                        "grenze": Mt_erf if Mt_erf > 0 else None, "grenze_text": "erforderlich",
                        "kurven": [_kurve("M_t", us, [PI * DF ** 2 * lF * mu * max(0, (u - G) / 1000 / (DF * K)) / 2000 for u in us])]},
                       {"titel": "Vergleichsspannung Nabe", "einheit": "N/mm²", "grenze": ReA, "grenze_text": "Re Nabe",
                        "kurven": [_kurve("σ_vA", us, [2 * max(0, (u - G) / 1000 / (DF * K)) / (1 - QA ** 2) for u in us])]}],
                      xname="U", xeinheit="µm", marken=[{"x": U_min, "text": "U_min"}, {"x": U_max, "text": "U_max"}])
    return r


# ---------------------------------------------------------------------------
# Schweißnähte (vereinfacht nach EN 1993-1-8)
# ---------------------------------------------------------------------------

NAHTARTEN = ["Kehlnaht beidseitig", "Kehlnaht einseitig", "Stumpfnaht (durchgeschweißt)"]
SCHWEISS_STAHL = {"S235": (235, 360, 0.80), "S275": (275, 430, 0.85), "S355": (355, 490, 0.90)}   # fy, fu, βw


def schweissnaht(art: str, a: float, l: float, F_N: float, F_Q: float, M_b: float, stahl: str = "S235",
                 gamma_M2: float = 1.25) -> Rechnung:
    """a, l in mm, Kräfte in N, M_b in N·m (Biegung um die Nahtachse quer zur Länge)."""
    if a <= 0 or l <= 0:
        raise ValueError("Nahtdicke a und Nahtlänge l müssen größer als 0 sein.")
    fy, fu, bw = SCHWEISS_STAHL[stahl]
    r = Rechnung(f"Schweißnaht – {art}")
    r.eingabe("Nahtart", "", art)
    r.eingabe("Nahtdicke (Kehlnaht: a-Maß, Stumpfnaht: Blechdicke)", "a", a, "mm")
    r.eingabe("Nahtlänge (je Naht)", "l", l, "mm")
    r.eingabe("Normalkraft", "F_N", F_N, "N")
    r.eingabe("Querkraft (in Nahtrichtung)", "F_Q", F_Q, "N")
    r.eingabe("Biegemoment", "M_b", M_b, "N·m")
    r.eingabe("Stahl", "", f"{stahl} (fy = {fy}, fu = {fu} N/mm²)")
    S = r.schritt
    n = 2 if art == NAHTARTEN[0] else 1
    S("Anzahl Nähte", r"n", "n", n)
    Aw = S("tragende Nahtfläche", r"A_w = n\,a\,l", "A_w", n * a * l, "mm²")
    Ww = S("Widerstandsmoment der Nähte", r"W_w = \frac{n\,a\,l^2}{6}", "W_w", n * a * l * l / 6, "mm³")
    sig = S("Normalspannung (Zug/Druck + Biegung)", r"\sigma_w = \frac{F_N}{A_w} + \frac{M_b}{W_w}", r"\sigma_w",
            abs(F_N) / Aw + abs(M_b) * 1000 / Ww, "N/mm²")
    tau = S("Schubspannung", r"\tau_w = \frac{F_Q}{A_w}", r"\tau_w", abs(F_Q) / Aw, "N/mm²")
    if art.startswith("Kehlnaht"):
        res = S("resultierende Nahtspannung", r"\sigma_{res} = \sqrt{\sigma_w^2 + \tau_w^2}", r"\sigma_res",
                math.hypot(sig, tau), "N/mm²")
        fvw = S("Schweißnaht-Scherfestigkeit (Bemessungswert)", r"f_{vw,d} = \frac{f_u}{\sqrt{3}\,\beta_w\,\gamma_{M2}}",
                "f_vwd", fu / (math.sqrt(3) * bw * gamma_M2), "N/mm²", f"f = {fu} / (√3 · {fmt(bw)} · {fmt(gamma_M2)})")
        r.nachweis("Kehlnaht (vereinfachtes Verfahren)", fvw / res if res else float("inf"), 1.0,
                   r"S = \frac{f_{vw,d}}{\sigma_{res}}", f"S = {fmt(fvw)} / {fmt(res)}")
        if a < 3:
            r.hinweise.append("Kehlnähte sollten mindestens a = 3 mm dick sein.")
        r.hinweise.append("Richtwert Kehlnahtdicke: a ≤ 0,7 · t_min (dünneres Blech). Nahtlänge l ≥ 30 mm und ≥ 6 · a.")
        r.hinweise.append("Vereinfachtes Verfahren nach EN 1993-1-8, 4.5.3.3: die Spannungen werden unabhängig von "
                          "der Richtung mit der Scherfestigkeit der Naht verglichen (auf der sicheren Seite). "
                          "Die Einwirkungen sind als Bemessungswerte (mit Teilsicherheitsbeiwerten) einzugeben.")
    else:
        res = S("Vergleichsspannung", r"\sigma_v = \sqrt{\sigma_w^2 + 3\,\tau_w^2}", r"\sigma_v", math.sqrt(sig ** 2 + 3 * tau ** 2), "N/mm²")
        fd = S("Bemessungswert der Streckgrenze", r"f_{y,d} = \frac{f_y}{\gamma_{M0}}", "f_yd", fy / 1.0, "N/mm²")
        r.nachweis("Stumpfnaht (wie Grundwerkstoff)", fd / res if res else float("inf"), 1.0,
                   r"S = \frac{f_{y,d}}{\sigma_v}", f"S = {fmt(fd)} / {fmt(res)}")
        r.hinweise.append("Durchgeschweißte Stumpfnähte mit passendem Zusatzwerkstoff tragen wie der Grundwerkstoff "
                          "(EN 1993-1-8, 4.7.1). Nicht durchgeschweißte Stumpfnähte wie Kehlnähte rechnen.")
    r.kennwerte = [("Nahtspannung", f"{fmt(res)} N/mm²"), ("Auslastung", f"{fmt(res / (fvw if art.startswith('Kehl') else fd) * 100)} %"),
                   ("Nahtfläche", f"{fmt(Aw)} mm²")]
    # Skizze: Blech mit Nähten (Ansicht)
    from .geometrie import _mass, _skizze
    t = max(a * 3, 8)
    fl = [{"pfade": [[[-l * 0.15, -t], [l * 1.15, -t], [l * 1.15, 0], [-l * 0.15, 0]]], "ton": 0.85, "rand": True},
          {"pfade": [[[0, 0], [l, 0], [l, l * 0.6], [0, l * 0.6]]], "ton": 0.6, "rand": True}]
    if art.startswith("Kehlnaht"):
        fl.append({"pfade": [[[0, 0], [l, 0], [l, a * 1.4], [0, a * 1.4]]], "ton": 0.1})
    r.plot = _skizze(f"{art}: a = {fmt(a)} mm, l = {fmt(l)} mm", [art, f"σ = {fmt(res)} N/mm²"],
                     flaechen=fl, masse=[_mass([0, l * 0.6], [l, l * 0.6], f"l = {fmt(l)}", l * 0.12)],
                     punkte=[{"p": [l * 0.4, a * 1.6], "text": f"Naht a = {fmt(a)}"}])
    return r


# ---------------------------------------------------------------------------
# Schraubenfedern (DIN EN 13906-1)
# ---------------------------------------------------------------------------

FEDERARTEN = ["Druckfeder", "Zugfeder"]
G_FEDERSTAHL = 81500.0


def rm_federdraht(d: float) -> float:
    """Mindestzugfestigkeit patentierter Federstahldraht SH/DH (Näherung an EN 10270-1)."""
    return 2230 * max(d, 0.3) ** -0.17


def feder(art: str, d: float, D: float, n: float, L0: float, s: float, F0: float = 0.0, G: float = G_FEDERSTAHL) -> Rechnung:
    """d Drahtdurchmesser, D mittlerer Windungsdurchmesser (mm), n federnde Windungen, s Federweg (mm)."""
    if d <= 0 or D <= d or n <= 0:
        raise ValueError("Es muss gelten: 0 < Drahtdurchmesser d < mittlerer Windungsdurchmesser D und n > 0.")
    r = Rechnung(f"Schraubenfeder – {art}")
    r.eingabe("Federart", "", art)
    r.eingabe("Drahtdurchmesser", "d", d, "mm")
    r.eingabe("mittlerer Windungsdurchmesser", "D", D, "mm")
    r.eingabe("federnde Windungen", "n", n)
    r.eingabe("unbelastete Länge", "L_0", L0, "mm")
    r.eingabe("Federweg", "s", s, "mm")
    if art == "Zugfeder":
        r.eingabe("innere Vorspannkraft", "F_0", F0, "N")
    S = r.schritt
    w = S("Wickelverhältnis", r"w = \frac{D}{d}", "w", D / d)
    R = S("Federrate", r"R = \frac{G\,d^4}{8\,D^3\,n}", "R", G * d ** 4 / (8 * D ** 3 * n), "N/mm")
    F = S("Federkraft", r"F = F_0 + R\,s" if art == "Zugfeder" else r"F = R\,s", "F", (F0 if art == "Zugfeder" else 0) + R * s, "N")
    k = S("Spannungskorrekturfaktor (Bergsträsser)", r"k = \frac{w + 0{,}5}{w - 0{,}75}", "k", (w + 0.5) / (w - 0.75))
    tau = S("unkorrigierte Schubspannung", r"\tau = \frac{8\,D\,F}{\pi\,d^3}", r"\tau", 8 * D * F / (PI * d ** 3), "N/mm²")
    tk = S("korrigierte Schubspannung", r"\tau_k = k\,\tau", r"\tau_k", k * tau, "N/mm²")
    Rm = S("Mindestzugfestigkeit Federdraht (SH)", r"R_m \approx 2230\,d^{-0{,}17}", "R_m", rm_federdraht(d), "N/mm²")
    if art == "Druckfeder":
        tzul = S("zulässige Schubspannung (statisch)", r"\tau_{zul} = 0{,}5\,R_m", r"\tau_zul", 0.5 * Rm, "N/mm²")
        r.nachweis("Schubspannung (statisch, ohne Korrektur)", tzul / tau, 1.0, r"S = \frac{\tau_{zul}}{\tau}", f"S = {fmt(tzul)} / {fmt(tau)}")
        nt = n + 2
        Lc = S("Blocklänge (angelegte, geschliffene Enden)", r"L_c = n_t\,d = (n + 2)\,d", "L_c", nt * d, "mm")
        Sa = S("Mindestabstand der Windungen (Summe)", r"S_a = \left(0{,}0015\,\frac{D^2}{d} + 0{,}1\,d\right) n", "S_a",
               (0.0015 * D * D / d + 0.1 * d) * n, "mm")
        sn = S("größter nutzbarer Federweg", r"s_n = L_0 - L_c - S_a", "s_n", L0 - Lc - Sa, "mm")
        L = S("Länge im Betriebspunkt", r"L = L_0 - s", "L", L0 - s, "mm")
        if L0 <= Lc:
            raise ValueError("Die unbelastete Länge L0 ist kleiner als die Blocklänge – Feder so nicht möglich.")
        if s > sn:
            r.hinweise.append(f"ACHTUNG: Der Federweg s = {fmt(s)} mm ist größer als der nutzbare Federweg "
                              f"s_n = {fmt(sn)} mm – die Feder läuft (fast) auf Block.")
        lam = L0 / D
        S("Schlankheitsgrad", r"\lambda = \frac{L_0}{D}", r"\lambda", lam)
        if lam > 2.6:
            r.hinweise.append("L0/D > 2,6: Knickgefahr bei Druckfedern (je nach Lagerung) – Führung über Dorn oder "
                              "Hülse vorsehen oder Knicksicherheit nach EN 13906-1 prüfen.")
        smax = max(sn, s) * 1.05
    else:
        tzul = S("zulässige Schubspannung (statisch)", r"\tau_{zul} = 0{,}45\,R_m", r"\tau_zul", 0.45 * Rm, "N/mm²")
        r.nachweis("Schubspannung (statisch, ohne Korrektur)", tzul / tau, 1.0, r"S = \frac{\tau_{zul}}{\tau}", f"S = {fmt(tzul)} / {fmt(tau)}")
        S("Länge im Betriebspunkt", r"L = L_0 + s", "L", L0 + s, "mm")
        smax = s * 1.6 or 10
        r.hinweise.append("Bei Zugfedern sind die Ösen oft die höchstbelastete Stelle – Ösenform nach EN 13906-2 "
                          "bzw. Herstellerangaben prüfen.")
    if w < 4 or w > 16:
        r.hinweise.append("Wickelverhältnis w = D/d sollte zwischen 4 und 16 liegen (fertigungsgerecht).")
    r.hinweise.append(f"Schubmodul G = {fmt(G)} N/mm² (Federstahl). Bei schwingender Belastung ist ein Dauer- bzw. "
                      "Zeitfestigkeitsnachweis mit τ_k nach EN 13906-1 nötig.")
    r.kennwerte = [("Federrate", f"{fmt(R)} N/mm"), ("Federkraft", f"{fmt(F)} N"), ("Schubspannung τk", f"{fmt(tk)} N/mm²")]
    xs = _linspace(0, smax, 50)
    off = F0 if art == "Zugfeder" else 0
    r.plot = _verlauf("Federkennlinie", "Federweg s in mm",
                      [{"titel": "Federkraft", "einheit": "N", "fuellen": True,
                        "kurven": [_kurve("F", xs, [off + R * x for x in xs])],
                        "grenze": off + R * (sn if art == "Druckfeder" else smax), "grenze_text": "nutzbar (s_n)" if art == "Druckfeder" else ""},
                       {"titel": "Schubspannung (korrigiert)", "einheit": "N/mm²", "grenze": tzul, "grenze_text": "τ_zul",
                        "kurven": [_kurve("τ_k", xs, [k * 8 * D * (off + R * x) / (PI * d ** 3) for x in xs])]}],
                      xname="s", xeinheit="mm", punkte=[{"x": s, "y": F, "text": "Betriebspunkt"}])
    return r


# ---------------------------------------------------------------------------
# Riemen- und Kettentriebe
# ---------------------------------------------------------------------------

ZUGMITTEL = ["Keilriemen / Flachriemen", "Zahnriemen", "Rollenkette"]
KETTEN = {"06B (3/8″, p = 9,525)": 9.525, "08B (1/2″, p = 12,7)": 12.7, "10B (5/8″, p = 15,875)": 15.875,
          "12B (3/4″, p = 19,05)": 19.05, "16B (1″, p = 25,4)": 25.4, "20B (1 1/4″, p = 31,75)": 31.75,
          "24B (1 1/2″, p = 38,1)": 38.1}
VORSPANN = {"Keilriemen / Flachriemen": 1.75, "Zahnriemen": 1.2, "Rollenkette": 1.05}


def zugmittel(art: str, P_kW: float, n1: float, a_soll: float, d1: float = 100, d2: float = 200, z1: int = 19,
              z2: int = 38, teilung: float = 12.7) -> Rechnung:
    if n1 <= 0 or a_soll <= 0:
        raise ValueError("Drehzahl und Achsabstand müssen größer als 0 sein.")
    r = Rechnung(f"Zugmitteltrieb – {art}")
    r.eingabe("Art", "", art)
    r.eingabe("Leistung", "P", P_kW, "kW")
    r.eingabe("Drehzahl treibend", "n_1", n1, "1/min")
    r.eingabe("gewünschter Achsabstand", "a", a_soll, "mm")
    S = r.schritt
    if art == "Keilriemen / Flachriemen":
        r.eingabe("Durchmesser Scheiben (Wirk-Ø)", "d_1 / d_2", f"{fmt(d1)} / {fmt(d2)}", "mm")
    else:
        r.eingabe("Zähnezahlen", "z_1 / z_2", f"{z1} / {z2}")
        r.eingabe("Teilung", "p", teilung, "mm")
        d1 = S("Teilkreis-Ø klein", r"d_1 = \frac{p}{\sin(180^\circ / z_1)}" if art == "Rollenkette" else r"d_1 = \frac{p\,z_1}{\pi}",
               "d_1", teilung / math.sin(PI / z1) if art == "Rollenkette" else teilung * z1 / PI, "mm")
        d2 = S("Teilkreis-Ø groß", r"d_2 = \frac{p}{\sin(180^\circ / z_2)}" if art == "Rollenkette" else r"d_2 = \frac{p\,z_2}{\pi}",
               "d_2", teilung / math.sin(PI / z2) if art == "Rollenkette" else teilung * z2 / PI, "mm")
    if abs(d2 - d1) >= 2 * a_soll:
        raise ValueError("Der Achsabstand ist zu klein für diese Scheiben- bzw. Raddurchmesser.")
    i = S("Übersetzung", r"i = \frac{d_2}{d_1}" if art == "Keilriemen / Flachriemen" else r"i = \frac{z_2}{z_1}", "i",
          d2 / d1 if art == "Keilriemen / Flachriemen" else z2 / z1)
    n2 = S("Abtriebsdrehzahl", r"n_2 = \frac{n_1}{i}", "n_2", n1 / i, "1/min")
    if art == "Keilriemen / Flachriemen":
        L = S("Riemenlänge (Wirklänge)", r"L = 2a + \frac{\pi}{2}(d_1 + d_2) + \frac{(d_2 - d_1)^2}{4a}", "L",
              2 * a_soll + PI / 2 * (d1 + d2) + (d2 - d1) ** 2 / (4 * a_soll), "mm")
        a = a_soll
        r.hinweise.append("Riemen mit der nächsten Normlänge wählen und den Achsabstand anpassen (Spannweg vorsehen).")
    else:
        X = S("Glieder- bzw. Zähnezahl (rechnerisch)",
              r"X = \frac{2a}{p} + \frac{z_1 + z_2}{2} + \left(\frac{z_2 - z_1}{2\pi}\right)^2\frac{p}{a}", "X",
              2 * a_soll / teilung + (z1 + z2) / 2 + ((z2 - z1) / (2 * PI)) ** 2 * teilung / a_soll)
        Xg = math.ceil(X)
        if art == "Rollenkette" and Xg % 2:
            Xg += 1
        Xg = S("gewählt (Kette: gerade Gliederzahl)", r"X_{gew}", "X_gew", Xg)
        A = Xg - (z1 + z2) / 2
        B = 2 * ((z2 - z1) / (2 * PI)) ** 2
        a = S("Achsabstand für X_gew", r"a = \frac{p}{4}\left(X - \frac{z_1 + z_2}{2} + \sqrt{\left(X - \frac{z_1 + z_2}{2}\right)^2 - 8\left(\frac{z_2 - z_1}{2\pi}\right)^2}\right)",
              "a_gew", teilung / 4 * (A + math.sqrt(max(0.0, A * A - 4 * B))), "mm")
        L = S("Länge", r"L = X_{gew}\,p", "L", Xg * teilung, "mm")
    beta = S("Umschlingungswinkel kleines Rad", r"\beta_1 = 180^\circ - 2\arcsin\frac{d_2 - d_1}{2a}", r"\beta_1",
             180 - 2 * math.degrees(math.asin((d2 - d1) / (2 * a))), "°")
    v = S("Geschwindigkeit", r"v = \frac{\pi\,d_1\,n_1}{60\,000}", "v", PI * d1 * n1 / 60000, "m/s")
    Ft = S("Umfangskraft", r"F_t = \frac{1000\,P}{v}", "F_t", 1000 * P_kW / v, "N")
    M1 = S("Drehmoment treibend", r"M_1 = \frac{F_t\,d_1}{2000}", "M_1", Ft * d1 / 2000, "N·m")
    S("Drehmoment getrieben (ohne Verluste)", r"M_2 = M_1\,i", "M_2", M1 * i, "N·m")
    fw = VORSPANN[art]
    Fw = S("Wellenbelastung (Richtwert)", r"F_W \approx f_W\,F_t", "F_W", fw * Ft, "N", f"f_W = {fmt(fw)}")
    r.kennwerte = [("Übersetzung", fmt(i)), ("Abtrieb", f"{fmt(n2)} 1/min"), ("Länge", f"{fmt(L)} mm"),
                   ("Wellenbelastung", f"≈ {fmt(Fw)} N")]
    if beta < 120 and art != "Rollenkette":
        r.hinweise.append("Umschlingungswinkel unter 120°: Leistung des Riemens stark vermindert – größeren "
                          "Achsabstand oder Spannrolle vorsehen.")
    if art == "Rollenkette":
        if z1 < 17:
            r.hinweise.append("Kleinstes Kettenrad mit weniger als 17 Zähnen: unruhiger Lauf (Polygoneffekt).")
        if v > 12:
            r.hinweise.append("Kettengeschwindigkeit über 12 m/s: Druckumlauf- oder Ölbadschmierung nötig.")
        r.hinweise.append("Leistungsfähigkeit der Kette aus dem Leistungsdiagramm des Herstellers (DIN ISO 10823) prüfen.")
    else:
        r.hinweise.append("Anzahl bzw. Breite der Riemen aus den Leistungstabellen des Herstellers bestimmen. "
                          "f_W: Keilriemen 1,5–2, Flachriemen 2–3, Zahnriemen 1,1–1,3.")
    # Skizze
    from .geometrie import _bogen, _mass, _skizze
    r1, r2 = d1 / 2, d2 / 2
    g = math.asin((r2 - r1) / a)
    o1 = [r1 * math.cos(PI / 2 + g), r1 * math.sin(PI / 2 + g)]
    o2 = [a + r2 * math.cos(PI / 2 + g), r2 * math.sin(PI / 2 + g)]
    u1 = [r1 * math.cos(-PI / 2 - g), r1 * math.sin(-PI / 2 - g)]
    u2 = [a + r2 * math.cos(-PI / 2 - g), r2 * math.sin(-PI / 2 - g)]
    fl = [{"pfade": [_bogen(0, 0, r1, 0, 360, 72)], "ton": 0.55, "rand": True},
          {"pfade": [_bogen(a, 0, r2, 0, 360, 96)], "ton": 0.55, "rand": True}]
    lin = [[o1, o2], [u1, u2], _bogen(0, 0, r1, 90 + math.degrees(g), 270 - math.degrees(g)),
           _bogen(a, 0, r2, -90 - math.degrees(g), 90 + math.degrees(g))]
    r.plot = _skizze(f"{art}: i = {fmt(i)}", [f"i = {fmt(i)}", f"n2 = {fmt(n2)} 1/min", f"L = {fmt(L)} mm"],
                     flaechen=fl, linien=lin, hilfs=[[[-r1 * 1.2, 0], [a + r2 * 1.2, 0]]],
                     masse=[_mass([0, 0], [a, 0], f"a = {fmt(a)}", -max(r1, r2) - 0.08 * a)],
                     punkte=[{"p": [0, 0], "text": f"n1 = {fmt(n1)}"}, {"p": [a, 0], "text": f"n2 = {fmt(n2)}"}])
    return r
