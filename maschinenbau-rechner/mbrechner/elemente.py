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

# Nennmaßbereiche (obere Grenzen in mm): Hauptbereiche für die Grundtoleranzen, Zwischenbereiche für die
# Grundabmaße. Werte nach ISO 286-1 in µm.
_BEREICHE = [3, 6, 10, 18, 30, 50, 80, 120, 180, 250, 315, 400, 500]
_FEIN = [3, 6, 10, 14, 18, 24, 30, 40, 50, 65, 80, 100, 120, 140, 160, 180, 200, 225, 250, 280, 315, 355, 400, 450, 500]
_IT = {
    1: [0.8, 1, 1, 1.2, 1.5, 1.5, 2, 2.5, 3.5, 4.5, 6, 7, 8],
    2: [1.2, 1.5, 1.5, 2, 2.5, 2.5, 3, 4, 5, 7, 8, 9, 10],
    3: [2, 2.5, 2.5, 3, 4, 4, 5, 6, 8, 10, 12, 13, 15],
    4: [3, 4, 4, 5, 6, 7, 8, 10, 12, 14, 16, 18, 20],
    5: [4, 5, 6, 8, 9, 11, 13, 15, 18, 20, 23, 25, 27],
    6: [6, 8, 9, 11, 13, 16, 19, 22, 25, 29, 32, 36, 40],
    7: [10, 12, 15, 18, 21, 25, 30, 35, 40, 46, 52, 57, 63],
    8: [14, 18, 22, 27, 33, 39, 46, 54, 63, 72, 81, 89, 97],
    9: [25, 30, 36, 43, 52, 62, 74, 87, 100, 115, 130, 140, 155],
    10: [40, 48, 58, 70, 84, 100, 120, 140, 160, 185, 210, 230, 250],
    11: [60, 75, 90, 110, 130, 160, 190, 220, 250, 290, 320, 360, 400],
    12: [100, 120, 150, 180, 210, 250, 300, 350, 400, 460, 520, 570, 630],
    13: [140, 180, 220, 270, 330, 390, 460, 540, 630, 720, 810, 890, 970],
    14: [250, 300, 360, 430, 520, 620, 740, 870, 1000, 1150, 1300, 1400, 1550],
    15: [400, 480, 580, 700, 840, 1000, 1200, 1400, 1600, 1850, 2100, 2300, 2500],
    16: [600, 750, 900, 1100, 1300, 1600, 1900, 2200, 2500, 2900, 3200, 3600, 4000],
    17: [1000, 1200, 1500, 1800, 2100, 2500, 3000, 3500, 4000, 4600, 5200, 5700, 6300],
    18: [1400, 1800, 2200, 2700, 3300, 3900, 4600, 5400, 6300, 7200, 8100, 8900, 9700],
}
_N = None
# Grundabmaße der Wellen je Zwischenbereich: a … h → oberes Abmaß es, j … zc → unteres Abmaß ei
_GRUND = {
    "a": [-270, -270, -280, -290, -290, -300, -300, -310, -320, -340, -360, -380, -410, -460, -520, -580, -660, -740,
          -820, -920, -1050, -1200, -1350, -1500, -1650],
    "b": [-140, -140, -150, -150, -150, -160, -160, -170, -180, -190, -200, -220, -240, -260, -280, -310, -340, -380,
          -420, -480, -540, -600, -680, -760, -840],
    "c": [-60, -70, -80, -95, -95, -110, -110, -120, -130, -140, -150, -170, -180, -200, -210, -230, -240, -260, -280,
          -300, -330, -360, -400, -440, -480],
    "cd": [-34, -46, -56] + [_N] * 22,
    "d": [-20, -30, -40, -50, -50, -65, -65, -80, -80, -100, -100, -120, -120, -145, -145, -145, -170, -170, -170,
          -190, -190, -210, -210, -230, -230],
    "e": [-14, -20, -25, -32, -32, -40, -40, -50, -50, -60, -60, -72, -72, -85, -85, -85, -100, -100, -100, -110,
          -110, -125, -125, -135, -135],
    "ef": [-10, -14, -18] + [_N] * 22,
    "f": [-6, -10, -13, -16, -16, -20, -20, -25, -25, -30, -30, -36, -36, -43, -43, -43, -50, -50, -50, -56, -56,
          -62, -62, -68, -68],
    "fg": [-4, -6, -8] + [_N] * 22,
    "g": [-2, -4, -5, -6, -6, -7, -7, -9, -9, -10, -10, -12, -12, -14, -14, -14, -15, -15, -15, -17, -17, -18, -18,
          -20, -20],
    "h": [0] * 25,
    "k": [0, 1, 1, 1, 1, 2, 2, 2, 2, 2, 2, 3, 3, 3, 3, 3, 4, 4, 4, 4, 4, 4, 4, 5, 5],   # nur IT4 … IT7, sonst 0
    "m": [2, 4, 6, 7, 7, 8, 8, 9, 9, 11, 11, 13, 13, 15, 15, 15, 17, 17, 17, 20, 20, 21, 21, 23, 23],
    "n": [4, 8, 10, 12, 12, 15, 15, 17, 17, 20, 20, 23, 23, 27, 27, 27, 31, 31, 31, 34, 34, 37, 37, 40, 40],
    "p": [6, 12, 15, 18, 18, 22, 22, 26, 26, 32, 32, 37, 37, 43, 43, 43, 50, 50, 50, 56, 56, 62, 62, 68, 68],
    "r": [10, 15, 19, 23, 23, 28, 28, 34, 34, 41, 43, 51, 54, 63, 65, 68, 77, 80, 84, 94, 98, 108, 114, 126, 132],
    "s": [14, 19, 23, 28, 28, 35, 35, 43, 43, 53, 59, 71, 79, 92, 100, 108, 122, 130, 140, 158, 170, 190, 208, 232,
          252],
    "t": [_N] * 6 + [41, 48, 54, 66, 75, 91, 104, 122, 134, 146, 166, 180, 196, 218, 240, 268, 294, 330, 360],
    "u": [18, 23, 28, 33, 33, 41, 48, 60, 70, 87, 102, 124, 144, 170, 190, 210, 236, 258, 284, 315, 350, 390, 435,
          490, 540],
    "v": [_N] * 4 + [39, 47, 55, 68, 81, 102, 120, 146, 172, 202, 228, 252, 284, 310, 340, 385, 425, 475, 530, 595,
                     660],
    "x": [20, 28, 34, 40, 45, 54, 64, 80, 97, 122, 146, 178, 210, 248, 280, 310, 350, 385, 425, 475, 525, 590, 660,
          740, 820],
    "y": [_N] * 5 + [63, 75, 94, 114, 144, 174, 214, 254, 300, 340, 380, 425, 470, 520, 580, 650, 730, 820, 920,
                     1000],
    "z": [26, 35, 42, 50, 60, 73, 88, 112, 136, 172, 210, 258, 310, 365, 415, 465, 520, 575, 640, 710, 790, 900, 1000,
          1100, 1250],
    "za": [32, 42, 52, 64, 77, 98, 118, 148, 180, 226, 274, 335, 400, 470, 535, 600, 670, 740, 820, 920, 1000, 1150,
           1300, 1450, 1600],
    "zb": [40, 50, 67, 90, 108, 136, 160, 200, 242, 300, 360, 445, 525, 620, 700, 780, 880, 960, 1050, 1200, 1300,
           1500, 1650, 1850, 2100],
    "zc": [60, 80, 97, 130, 150, 188, 218, 274, 325, 405, 480, 585, 690, 800, 900, 1000, 1150, 1250, 1350, 1550,
           1700, 1900, 2100, 2400, 2600],
}
# Welle j: unteres Abmaß je Toleranzgrad; Bohrung J: oberes Abmaß je Toleranzgrad
_J_WELLE = {
    5: [-2, -2, -2, -3, -3, -4, -4, -5, -5, -7, -7, -9, -9, -11, -11, -11, -13, -13, -13, -16, -16, -18, -18, -20, -20],
    7: [-4, -4, -5, -6, -6, -8, -8, -10, -10, -12, -12, -15, -15, -18, -18, -18, -21, -21, -21, -26, -26, -28, -28,
        -32, -32],
    8: [-6] + [_N] * 24,
}
_J_WELLE[6] = _J_WELLE[5]
_J_BOHRUNG = {
    6: [2, 5, 5, 6, 6, 8, 8, 10, 10, 13, 13, 16, 16, 18, 18, 18, 22, 22, 22, 25, 25, 29, 29, 33, 33],
    7: [4, 6, 8, 10, 10, 12, 12, 14, 14, 18, 18, 22, 22, 26, 26, 26, 30, 30, 30, 36, 36, 39, 39, 43, 43],
    8: [6, 10, 12, 15, 15, 20, 20, 24, 24, 28, 28, 34, 34, 41, 41, 41, 47, 47, 47, 55, 55, 60, 60, 66, 66],
}
OBEN = ["a", "b", "c", "cd", "d", "e", "ef", "f", "fg", "g", "h"]     # Toleranzfeld unterhalb der Nulllinie (Welle)
GRUNDABMASSE_WELLE = OBEN + ["js", "j", "k", "m", "n", "p", "r", "s", "t", "u", "v", "x", "y", "z", "za", "zb", "zc"]
GRUNDABMASSE_BOHRUNG = [b.upper() for b in GRUNDABMASSE_WELLE]
TOLERANZGRADE = list(range(1, 19))


def _ber(d, grenzen):
    if d <= 0 or d > 500:
        raise ValueError("ISO 286 ist hier für Nennmaße über 0 bis 500 mm hinterlegt.")
    return bisect.bisect_left(grenzen, d)


def _it(d, grad):
    if grad not in _IT:
        raise ValueError(f"Toleranzgrad IT{grad} ist nicht hinterlegt (IT1–IT18).")
    return _IT[grad][_ber(d, _BEREICHE)]


def grundtoleranz(d: float, grad: int) -> float:
    """Grundtoleranz ITgrad in µm."""
    return _it(d, grad)


def _klasse(text):
    text = text.strip()
    i = next((i for i, c in enumerate(text) if c.isdigit()), None)
    if i is None or i == 0:
        raise ValueError(f"„{text}“ ist keine Toleranzklasse (z. B. H7 oder g6).")
    return text[:i], int(text[i:])


def _grund(b, d, klasse):
    v = _GRUND[b][_ber(d, _FEIN)]
    if v is None:
        raise ValueError(f"Das Grundabmaß {klasse} ist für Ø{fmt(d)} mm in ISO 286 nicht festgelegt.")
    return v


def _js(it, grad):
    """Grundabmaß js/JS: symmetrisch ±IT/2 (ISO 286-1:2010, ohne Abrundung ungerader IT-Werte)."""
    return it / 2


def welle_abmasse(d: float, klasse: str):
    """(es, ei) in µm nach ISO 286."""
    b, grad = _klasse(klasse)
    if b not in GRUNDABMASSE_WELLE:
        raise ValueError(f"Unbekanntes Grundabmaß „{b}“ für eine Welle (Kleinbuchstaben a … zc).")
    it = _it(d, grad)
    if b == "js":
        return _js(it, grad), -_js(it, grad)
    if b == "j":
        if grad not in _J_WELLE or _J_WELLE[grad][_ber(d, _FEIN)] is None:
            raise ValueError(f"j{grad} ist in ISO 286 nicht festgelegt (Welle j nur j5, j6, j7; j8 nur bis 3 mm).")
        ei = _J_WELLE[grad][_ber(d, _FEIN)]
        return ei + it, ei
    if b in OBEN:
        es = _grund(b, d, klasse)
        return es, es - it
    ei = _grund(b, d, klasse)
    if b == "k" and not 4 <= grad <= 7:
        ei = 0
    return ei + it, ei


def bohrung_abmasse(d: float, klasse: str):
    """(ES, EI) in µm nach ISO 286."""
    B, grad = _klasse(klasse)
    b = B.lower()
    if B != B.upper() or b not in GRUNDABMASSE_WELLE:
        raise ValueError(f"Unbekanntes Grundabmaß „{B}“ für eine Bohrung (Großbuchstaben A … ZC).")
    it = _it(d, grad)
    i = _ber(d, _FEIN)
    if b == "js":
        return _js(it, grad), -_js(it, grad)
    if b in OBEN:                                   # A … H: EI = −es
        EI = -_grund(b, d, klasse)
        return EI + it, EI
    if b == "j":
        if grad not in _J_BOHRUNG:
            raise ValueError(f"J{grad} ist in ISO 286 nicht festgelegt (Bohrung J nur J6, J7, J8).")
        ES = _J_BOHRUNG[grad][i]
        return ES, ES - it
    delta = 0 if d <= 3 or grad < 3 else it - _it(d, grad - 1)   # Δ = ITn − IT(n−1)
    if b in ("k", "m", "n"):
        g = _GRUND[b][i]
        if d <= 3:
            ES = {"k": 0, "m": -2, "n": -4}[b]
        elif grad <= 8:
            ES = -g + delta
            if b == "m" and grad == 6 and 250 < d <= 315:
                ES = -9                                  # Sonderfall der Norm
        else:
            ES = {"k": 0, "m": -g, "n": 0}[b]
        return ES, ES - it
    ES = -_grund(b, d, klasse) + (delta if grad <= 7 else 0)   # P … ZC
    return ES, ES - it


# Bewährte Passungen: (Passung, Kurzbeschreibung, Anwendungsbeispiele) je Gruppe
PASSUNGEN = {
    "Einheitsbohrung – Spielpassungen": [
        ("H11/c11", "sehr großes Spiel", "Gelenke, Scharniere, grobe Teile"),
        ("H8/d9", "großes Spiel", "Distanzbuchsen auf Wellen, Transmissionslager"),
        ("H8/e8", "merkliches Spiel", "Hebellagerungen, Stellringe, mehrfach gelagerte Wellen"),
        ("H8/f7", "größeres Spiel", "Wellen-Gleitlagerungen"),
        ("H7/f7", "kleines Spiel", "Gleitlager allgemein, Schieberäder, Steuerkolben in Zylindern"),
        ("H7/g6", "geringes Spiel", "Aufnahmebolzen in Bohrungen, Wellen in Gleitlagern, verschiebbare Räder"),
        ("H8/h9", "kaum merkliches Spiel", "Distanzbuchsen, Stellringe auf Wellen"),
        ("H7/h6", "ganz geringes Spiel", "Zentrierungen für Lagerdeckel, Wechselräder, Schneidstempel"),
    ],
    "Einheitsbohrung – Übergangspassungen": [
        ("H7/js6", "eher Spiel", "leicht fügbare Naben, Handräder, Riemenscheiben"),
        ("H7/j6", "eher Spiel als Übermaß", "Zahnräder auf Wellen"),
        ("H7/k6", "Spiel oder Übermaß", "Wälzlager-Innenringe, Kupplungen – mit Hammer fügbar"),
        ("H7/m6", "eher Übermaß", "Riemenscheiben, Zahnräder, Kupplungsnaben"),
        ("H7/n6", "eher Übermaß als Spiel", "Bohrbuchsen, Auflagebolzen in Vorrichtungen"),
    ],
    "Einheitsbohrung – Übermaßpassungen": [
        ("H7/p6", "leichtes Übermaß", "Zentrierungen, Buchsen – mit Presse fügbar"),
        ("H7/r6", "geringes Übermaß", "Buchsen in Gehäusen, Kupplungsnaben"),
        ("H7/s6", "reichliches Übermaß", "Gleitlagerbuchsen, Kränze auf Schneckenradkörpern"),
        ("H8/u8", "starkes Übermaß (über 24 mm)", "Kupplungen auf Wellenenden, Buchsen in Radnaben"),
        ("H8/x8", "starkes Übermaß (bis 24 mm)", "festsitzende Zapfen und Bunde, Ankerkörper auf Wellen"),
    ],
    "Einheitswelle – Spielpassungen": [
        ("C11/h11", "sehr großes Spiel", "grobe Teile, Landmaschinen"),
        ("D10/h9", "großes Spiel", "Lager mit großem Spiel, Transmissionen"),
        ("E9/h9", "merkliches Spiel", "mehrfach gelagerte Wellen"),
        ("F8/h9", "größeres Spiel", "Gleitlager"),
        ("F7/h6", "kleines Spiel", "Gleitlager, Kolben"),
        ("G7/h6", "geringes Spiel", "verschiebbare Räder, Kupplungsteile"),
    ],
    "Einheitswelle – Übergangspassungen": [
        ("JS7/h6", "eher Spiel", "Riemenscheiben, Handräder"),
        ("K7/h6", "Spiel oder Übermaß", "Zahnräder, Riemenscheiben auf Wellen"),
        ("M7/h6", "eher Übermaß", "Zahnräder, Kupplungen"),
        ("N7/h6", "eher Übermaß als Spiel", "Bohrbuchsen, Kupplungen"),
    ],
    "Einheitswelle – Übermaßpassungen": [
        ("P7/h6", "leichtes Übermaß", "Lagerbuchsen, Zahnkränze"),
        ("R7/h6", "geringes Übermaß", "Buchsen in Gehäusen"),
        ("S7/h6", "reichliches Übermaß", "Bronzebuchsen, Zahnkränze"),
    ],
}
EIGENE_KLASSEN = "Bohrung und Welle frei wählen"
PASSUNG_TEXT = {f"{k} – {kurz}": (k, kurz, anw) for liste in PASSUNGEN.values() for k, kurz, anw in liste}
# Kurze Namen für die Kategorie-Chips
_CHIP = {"Einheitsbohrung – Spielpassungen": "Spiel · Bohrung H", "Einheitsbohrung – Übergangspassungen": "Übergang · Bohrung H",
         "Einheitsbohrung – Übermaßpassungen": "Übermaß · Bohrung H", "Einheitswelle – Spielpassungen": "Spiel · Welle h",
         "Einheitswelle – Übergangspassungen": "Übergang · Welle h", "Einheitswelle – Übermaßpassungen": "Übermaß · Welle h"}
PASSUNG_GRUPPEN = {_CHIP[g]: [f"{k} – {kurz}" for k, kurz, _ in liste] for g, liste in PASSUNGEN.items()}
PASSUNG_GRUPPEN["Frei wählen"] = [EIGENE_KLASSEN]
PASSUNG_AUSWAHL = [x for liste in PASSUNG_GRUPPEN.values() for x in liste]
EMPFOHLEN = {k: f"{kurz} – {anw}" for k, kurz, anw in PASSUNG_TEXT.values()}


def passung_bilder(d: float = 25) -> dict:
    """Bildkacheln für die Passungsauswahl: Toleranzfeldlage bei Nennmaß d."""
    out = {}
    for text, (k, kurz, anw) in PASSUNG_TEXT.items():
        B, W = k.split("/")
        out[text] = {"titel": k, "text": kurz,
                     "symbol": {"typ": "passung", "B": list(bohrung_abmasse(d, B)), "W": list(welle_abmasse(d, W))}}
    out[EIGENE_KLASSEN] = {"titel": "Frei", "text": "Bohrung und Welle selbst wählen oder eigene Abmaße",
                           "symbol": {"typ": "passung", "B": [18, -6], "W": [8, -14], "frei": True}}
    return out


def _vz(x):
    return ("+" if x > 0 else "") + fmt(x)


def passung(d: float, bohrung: str, welle: str, abmasse_bohrung=None, abmasse_welle=None) -> Rechnung:
    """ISO-Passung. bohrung/welle: Toleranzklasse (z. B. "H7", "g6") oder Name bei eigenen Abmaßen;
    abmasse_*: (oberes, unteres) Abmaß in µm statt Tabellenwert."""
    if abmasse_bohrung:
        ES, EI = abmasse_bohrung
    else:
        ES, EI = bohrung_abmasse(d, bohrung)
    if abmasse_welle:
        es, ei = abmasse_welle
    else:
        es, ei = welle_abmasse(d, welle)
    if ES <= EI or es <= ei:
        raise ValueError("Das obere Abmaß muss größer als das untere Abmaß sein.")
    nb = "eigen" if abmasse_bohrung else bohrung
    nw = "eigen" if abmasse_welle else welle
    k = f"{nb}/{nw}"
    r = Rechnung(f"Passung Ø{fmt(d)} {k}")
    r.eingabe("Nennmaß", "N", d, "mm")
    r.eingabe("Bohrung", "", f"eigene Abmaße {_vz(ES)} / {_vz(EI)} µm" if abmasse_bohrung else bohrung)
    r.eingabe("Welle", "", f"eigene Abmaße {_vz(es)} / {_vz(ei)} µm" if abmasse_welle else welle)
    S = r.schritt
    if not abmasse_bohrung:
        B, gb = _klasse(bohrung)
        S(f"Grundtoleranz Bohrung IT{gb}", rf"T_B = IT{gb}", "T_B", _it(d, gb), "µm")
    S("oberes Abmaß Bohrung", r"ES", "ES", ES, "µm")
    S("unteres Abmaß Bohrung", r"EI = ES - T_B" if not abmasse_bohrung and bohrung[0] not in "ABCDEFGH" else r"EI",
      "EI", EI, "µm")
    if not abmasse_welle:
        _, gw = _klasse(welle)
        S(f"Grundtoleranz Welle IT{gw}", rf"T_W = IT{gw}", "T_W", _it(d, gw), "µm")
    S("oberes Abmaß Welle", r"es", "es", es, "µm")
    S("unteres Abmaß Welle", r"ei = es - T_W" if not abmasse_welle and welle[:1] in "abcdefgh" and welle[:2] != "js" else r"ei",
      "ei", ei, "µm")
    S("Höchstmaß Bohrung", r"G_{oB} = N + ES", "G_oB", d + ES / 1000, "mm")
    S("Mindestmaß Bohrung", r"G_{uB} = N + EI", "G_uB", d + EI / 1000, "mm")
    S("Höchstmaß Welle", r"G_{oW} = N + es", "G_oW", d + es / 1000, "mm")
    S("Mindestmaß Welle", r"G_{uW} = N + ei", "G_uW", d + ei / 1000, "mm")
    Pmax = S("Höchstspiel (negativ = Mindestübermaß)", r"P_{SH} = ES - ei", "P_SH", ES - ei, "µm")
    Pmin = S("Mindestspiel (negativ = Höchstübermaß)", r"P_{SM} = EI - es", "P_SM", EI - es, "µm")
    TP = S("Passtoleranz", r"T_P = (ES - EI) + (es - ei)", "T_P", (ES - EI) + (es - ei), "µm")
    if Pmin >= 0:
        art = "Spielpassung"
        werte = [("Höchstspiel", f"{_vz(Pmax)} µm"), ("Mindestspiel", f"{_vz(Pmin)} µm")]
    elif Pmax <= 0:
        art = "Übermaßpassung"
        werte = [("Höchstübermaß", f"{fmt(-Pmin)} µm"), ("Mindestübermaß", f"{fmt(-Pmax)} µm")]
    else:
        art = "Übergangspassung"
        werte = [("Höchstspiel", f"{_vz(Pmax)} µm"), ("Höchstübermaß", f"{fmt(-Pmin)} µm")]
    r.kennwerte = [("Passungsart", art)] + werte + [("Passtoleranz", f"{fmt(TP)} µm")]
    mm = lambda x: f"{d + x / 1000:.3f} mm".replace(".", ",")
    r.tabelle = {"titel": "Abmaße und Grenzmaße",
                 "spalten": ["", "oberes Abmaß", "unteres Abmaß", "Höchstmaß", "Mindestmaß", "Toleranz T"],
                 "zeilen": [["Bohrung (eigene Abmaße)" if abmasse_bohrung else f"Bohrung {bohrung}", f"{_vz(ES)} µm", f"{_vz(EI)} µm", mm(ES), mm(EI), f"{fmt(ES - EI)} µm"],
                            ["Welle (eigene Abmaße)" if abmasse_welle else f"Welle {welle}", f"{_vz(es)} µm", f"{_vz(ei)} µm", mm(es), mm(ei), f"{fmt(es - ei)} µm"]],
                 "markiert": None}
    if k in EMPFOHLEN:
        r.hinweise.append(f"{k}: {EMPFOHLEN[k]}.")
    if bohrung.startswith("H") and not abmasse_bohrung and bohrung[1:].isdigit():
        r.hinweise.append("System Einheitsbohrung: Die Bohrung hat das Grundabmaß H (EI = 0), die Passungsart "
                          "ergibt sich aus der Welle.")
    elif welle.startswith("h") and not abmasse_welle and welle[1:].isdigit():
        r.hinweise.append("System Einheitswelle: Die Welle hat das Grundabmaß h (es = 0), die Passungsart "
                          "ergibt sich aus der Bohrung.")
    r.hinweise.append("Abmaße nach ISO 286 (1 µm = 0,001 mm), gültig bei 20 °C. Bei Spielpassungen ist P_SM ≥ 0, "
                      "bei Übermaßpassungen P_SH ≤ 0, dazwischen liegt eine Übergangspassung.")
    r.plot = {"typ": "toleranz", "titel": f"Toleranzfelder Ø{fmt(d)} {k}", "art": art, "nennmass": d,
              "bohrung": {"name": "(eigen)" if abmasse_bohrung else bohrung, "oben": ES, "unten": EI},
              "welle": {"name": "(eigen)" if abmasse_welle else welle, "oben": es, "unten": ei},
              "P_SH": Pmax, "P_SM": Pmin}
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
