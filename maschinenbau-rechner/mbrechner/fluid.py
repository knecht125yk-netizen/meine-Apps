"""Fluidtechnik: Rohrleitungen/Schläuche (Strömung, Druckverlust) und Hydrospeicher."""
from __future__ import annotations

import bisect
import math

from .elemente import _kurve, _linspace, _verlauf
from .rechnung import Rechnung, fmt

PI = math.pi

# Medium: (kinematische Viskosität mm²/s, Dichte kg/m³)
MEDIEN = {"Hydrauliköl HLP 46 (40 °C)": (46.0, 870.0), "Hydrauliköl HLP 46 (20 °C)": (130.0, 880.0),
          "Hydrauliköl HLP 32 (40 °C)": (32.0, 865.0), "Hydrauliköl HLP 68 (40 °C)": (68.0, 875.0),
          "Wasser (20 °C)": (1.0, 998.0), "Wasser-Glykol HFC (40 °C)": (46.0, 1060.0), "Eigene Werte eingeben": None}
LEITUNGEN = {"Druckleitung (bis 100 bar)": (3.0, 5.0), "Druckleitung (über 100 bar)": (5.0, 7.0),
             "Rücklaufleitung": (2.0, 4.0), "Saugleitung": (0.5, 1.5), "Wasserleitung": (1.0, 2.5)}
ROHR_RAUHEIT = {"Stahlrohr nahtlos, neu (k = 0,05 mm)": 0.05, "Präzisionsstahlrohr (k = 0,01 mm)": 0.01,
                "Hydraulikschlauch (k = 0,02 mm)": 0.02, "Kunststoffrohr (k = 0,007 mm)": 0.007,
                "Stahlrohr verzinkt (k = 0,15 mm)": 0.15}


def _lambda(Re, k_d):
    if Re < 2300:
        return 64 / Re
    lam = 0.02
    for _ in range(50):   # Colebrook-White
        lam = (-2 * math.log10(2.51 / (Re * math.sqrt(lam)) + k_d / 3.71)) ** -2
    return lam


def rohrleitung(Q_lmin: float, d: float, L: float, medium: str, nu: float, rho: float, rauheit: str,
                zeta: float, leitung: str) -> Rechnung:
    """Q in l/min, d Innendurchmesser in mm, L in m, ν in mm²/s, ρ in kg/m³."""
    if Q_lmin <= 0 or d <= 0:
        raise ValueError("Volumenstrom und Innendurchmesser müssen größer als 0 sein.")
    if MEDIEN.get(medium):
        nu, rho = MEDIEN[medium]
    k = ROHR_RAUHEIT[rauheit]
    r = Rechnung("Rohrleitung – Strömung und Druckverlust")
    r.eingabe("Volumenstrom", "Q", Q_lmin, "l/min")
    r.eingabe("Innendurchmesser", "d", d, "mm")
    r.eingabe("Leitungslänge", "L", L, "m")
    r.eingabe("Medium", "", f"{medium} (ν = {fmt(nu)} mm²/s, ρ = {fmt(rho)} kg/m³)")
    r.eingabe("Rauheit", "k", k, "mm")
    r.eingabe("Summe Einzelwiderstände (Bögen, Verschraubungen, Ventile)", "Σζ", zeta)
    S = r.schritt
    A = S("Querschnittsfläche", r"A = \frac{\pi\,d^2}{4}", "A", PI * d * d / 4, "mm²")
    v = S("Strömungsgeschwindigkeit", r"v = \frac{Q}{A}", "v", Q_lmin / 60 * 1e6 / A / 1000, "m/s",
          f"v = {fmt(Q_lmin)} l/min / {fmt(A)} mm²")
    Re = S("Reynoldszahl", r"Re = \frac{v\,d}{\nu}", "Re", v * 1000 * d / nu)
    lam = S("Rohrreibungszahl (laminar 64/Re, turbulent Colebrook)", r"\lambda = \frac{64}{Re}" if Re < 2300 else
            r"\frac{1}{\sqrt{\lambda}} = -2\log\left(\frac{2{,}51}{Re\,\sqrt{\lambda}} + \frac{k/d}{3{,}71}\right)", r"\lambda", _lambda(Re, k / d))
    q = rho * v * v / 2
    dpR = S("Druckverlust Rohr", r"\Delta p_R = \lambda\,\frac{L}{d}\,\frac{\rho\,v^2}{2}", r"\Delta p_R", lam * L * 1000 / d * q / 1e5, "bar")
    dpE = S("Druckverlust Einzelwiderstände", r"\Delta p_E = \sum\zeta\,\frac{\rho\,v^2}{2}", r"\Delta p_E", zeta * q / 1e5, "bar")
    dp = S("Gesamtdruckverlust", r"\Delta p = \Delta p_R + \Delta p_E", r"\Delta p", dpR + dpE, "bar")
    Pv = S("Verlustleistung", r"P_V = \Delta p\,Q", "P_V", dp * 1e5 * Q_lmin / 60000 / 1000, "kW")
    vmin, vmax = LEITUNGEN[leitung]
    d_emp = [math.sqrt(4 * Q_lmin / 60000 / (PI * vv)) * 1000 for vv in (vmax, vmin)]
    S(f"empfohlener Innendurchmesser ({leitung}, v = {fmt(vmin)} … {fmt(vmax)} m/s)",
      r"d_{erf} = \sqrt{\frac{4\,Q}{\pi\,v_{zul}}}", "d_erf", d_emp[0], "mm", f"d = {fmt(d_emp[0])} … {fmt(d_emp[1])} mm")
    r.kennwerte = [("Geschwindigkeit", f"{fmt(v)} m/s"), ("Druckverlust", f"{fmt(dp)} bar"),
                   ("Strömung", "laminar" if Re < 2300 else "turbulent"), ("empfohlen d", f"{fmt(d_emp[0])} … {fmt(d_emp[1])} mm")]
    if v > vmax:
        r.hinweise.append(f"Die Geschwindigkeit {fmt(v)} m/s liegt über dem Richtwert für {leitung} "
                          f"({fmt(vmin)} … {fmt(vmax)} m/s) – größeren Durchmesser wählen.")
    elif v < vmin:
        r.hinweise.append(f"Die Geschwindigkeit liegt unter dem Richtwert – die Leitung ist großzügig bemessen.")
    r.hinweise.append("Richtwerte ζ: Rohrbogen 90° ≈ 0,2–0,5, Winkelverschraubung ≈ 1,2, T-Stück ≈ 1,3, "
                      "Kugelhahn offen ≈ 0,1, Rückschlagventil ≈ 2–3. Hydraulikpraxis rechnet laminar oft mit "
                      "λ = 75/Re (kalte Leitungen) – das Ergebnis ist dann etwas höher.")
    Qs = _linspace(Q_lmin * 0.05, Q_lmin * 2, 60)

    def dp_q(Qx):
        vx = Qx / 60 * 1e6 / A / 1000
        Rx = vx * 1000 * d / nu
        return (_lambda(Rx, k / d) * L * 1000 / d + zeta) * rho * vx * vx / 2 / 1e5
    r.plot = _verlauf("Druckverlust über dem Volumenstrom", "Volumenstrom Q in l/min",
                      [{"titel": "Druckverlust Δp", "einheit": "bar", "fuellen": True, "kurven": [_kurve("Δp", Qs, [dp_q(x) for x in Qs])]}],
                      xname="Q", xeinheit="l/min", punkte=[{"x": Q_lmin, "y": dp, "text": "Betriebspunkt"}])
    return r


SPEICHER_GROESSEN = [0.16, 0.32, 0.5, 0.75, 1, 1.4, 2.5, 4, 6, 10, 13, 20, 24, 32, 50]
ZUSTAND = ["isotherm (langsam, > 3 min)", "adiabat (schnell, < 1 min)"]


def hydrospeicher(p1: float, p2: float, dV: float, zustand: str, p0_faktor: float = 0.9) -> Rechnung:
    """Drücke in bar (Überdruck), ΔV in Liter."""
    if not 0 < p1 < p2:
        raise ValueError("Es muss gelten: 0 < minimaler Betriebsdruck p1 < maximaler Betriebsdruck p2.")
    r = Rechnung("Hydrospeicher (Blasen-/Membranspeicher)")
    r.eingabe("minimaler Betriebsdruck", "p_1", p1, "bar")
    r.eingabe("maximaler Betriebsdruck", "p_2", p2, "bar")
    r.eingabe("Nutzvolumen", "ΔV", dV, "l")
    r.eingabe("Zustandsänderung", "", zustand)
    S = r.schritt
    p0 = S("Vorfülldruck (Stickstoff)", r"p_0 = f\,p_1", "p_0", p0_faktor * p1, "bar", f"f = {fmt(p0_faktor)}")
    a0, a1, a2 = p0 + 1, p1 + 1, p2 + 1
    n = 1.0 if zustand == ZUSTAND[0] else 1.4
    S("Polytropenexponent", r"n = 1\ \mathrm{(isotherm)},\ 1{,}4\ \mathrm{(adiabat)}", "n", n)
    V0 = S("erforderliches Speichervolumen", r"V_0 = \frac{\Delta V}{\left(\frac{p_0}{p_1}\right)^{1/n} - \left(\frac{p_0}{p_2}\right)^{1/n}}",
           "V_0", dV / ((a0 / a1) ** (1 / n) - (a0 / a2) ** (1 / n)), "l", "mit Absolutdrücken (Überdruck + 1 bar)")
    i = bisect.bisect_left(SPEICHER_GROESSEN, V0 - 1e-9)
    Vn = SPEICHER_GROESSEN[i] if i < len(SPEICHER_GROESSEN) else None
    r.kennwerte = [("Speichervolumen", f"≥ {fmt(V0)} l"), ("Normgröße", f"{fmt(Vn)} l" if Vn else "> 50 l (mehrere)"),
                   ("Vorfülldruck", f"{fmt(p0)} bar"), ("Druckverhältnis p2/p0", fmt(a2 / a0))]
    if a2 / a0 > 4:
        r.hinweise.append("Druckverhältnis p2/p0 über 4: für Blasenspeicher zu hoch (Blase wird stark verformt) – "
                          "Kolbenspeicher oder höheren Vorfülldruck wählen.")
    r.hinweise.append("Vorfülldruck üblich p0 ≈ 0,9 · p1 (Energiespeicher) bzw. 0,6–0,8 · p_mittel (Pulsationsdämpfung). "
                      "Drücke als Überdruck eingeben; gerechnet wird mit Absolutdruck. Temperatureinfluss auf p0 beachten.")
    Vref = Vn or V0
    ps = _linspace(a0, a2 * 1.05, 60)
    r.plot = _verlauf(f"Ölvolumen im Speicher ({fmt(Vref)} l)", "Druck p in bar (Überdruck)",
                      [{"titel": "Ölvolumen", "einheit": "l", "fuellen": True,
                        "kurven": [_kurve("V_Öl", [p - 1 for p in ps], [Vref * (1 - (a0 / p) ** (1 / n)) for p in ps])]}],
                      xname="p", xeinheit="bar", marken=[{"x": p1, "text": "p1"}, {"x": p2, "text": "p2"}])
    return r
