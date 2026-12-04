"""Festigkeitsberechnungen – reine Logik ohne GUI (testbar).

Einheitensystem: Kräfte in N, Längen in mm, Spannungen in N/mm² (= MPa),
Momente werden in N·m eingegeben und intern in N·mm umgerechnet.
"""
from __future__ import annotations

import math
from typing import Dict, List, Optional

from .profile import Querschnitt, berechne as profil_berechnen, FORMELN as PROFIL_FORMELN
from .rechnung import Rechnung, fmt
from .werkstoffe import Werkstoff

# ---------------------------------------------------------------------------
# Hilfen
# ---------------------------------------------------------------------------

def _querschnitt_eingaben(r: Rechnung, q: Querschnitt):
    r.eingabe("Querschnitt", "", q.bezeichnung())


def _werkstoff_eingaben(r: Rechnung, w: Werkstoff, mit_E=True):
    r.eingabe("Werkstoff", "", w.name)
    r.eingabe("Streckgrenze", "Re", w.Re, "N/mm²")
    if mit_E:
        r.eingabe("Elastizitätsmodul", "E", w.E, "N/mm²")


def _linspace(a, b, n=201):
    return [a + (b - a) * k / (n - 1) for k in range(n)]


# ---------------------------------------------------------------------------
# Zug / Druck
# ---------------------------------------------------------------------------

def zug_druck(F: float, l: float, q: Querschnitt, w: Werkstoff, S_erf: float = 1.5) -> Rechnung:
    """F > 0: Zug, F < 0: Druck."""
    r = Rechnung("Zug / Druck")
    r.eingabe("Kraft (Zug +, Druck −)", "F", F, "N")
    r.eingabe("Stablänge", "l", l, "mm")
    _querschnitt_eingaben(r, q)
    _werkstoff_eingaben(r, w)
    r.eingabe("erforderliche Sicherheit", "S_erf", S_erf)

    A = r.schritt("Querschnittsfläche", PROFIL_FORMELN[q.profil]["A"], "A", q.A, "mm²")
    sigma = r.schritt("Normalspannung", r"\sigma = \frac{F}{A}", r"\sigma", F / A, "N/mm²",
                      f"σ = {fmt(F)} N / {fmt(A)} mm²")
    eps = r.schritt("Dehnung", r"\varepsilon = \frac{\sigma}{E}", r"\varepsilon", sigma / w.E, "",
                    f"ε = {fmt(sigma)} / {fmt(w.E)}")
    r.schritt("Längenänderung", r"\Delta l = \frac{F\,l}{E\,A}", r"\Delta l", F * l / (w.E * A), "mm",
              f"Δl = {fmt(F)} · {fmt(l)} / ({fmt(w.E)} · {fmt(A)})")
    S = w.Re / abs(sigma) if sigma else float("inf")
    r.nachweis("Sicherheit gegen Fließen", S, S_erf, r"S_F = \frac{R_e}{|\sigma|}",
               f"S = {fmt(w.Re)} / {fmt(abs(sigma))}")
    if F < 0:
        r.hinweise.append("Druckbelastung: Bei schlanken Stäben zusätzlich den Knicknachweis führen.")
    r.plot = {"typ": "stab", "F": F, "l": l, "dl": F * l / (w.E * A), "sigma": sigma, "Re": w.Re}
    return r


# ---------------------------------------------------------------------------
# Biegung
# ---------------------------------------------------------------------------

LASTFAELLE = [
    "Einfeldträger – Einzellast",
    "Einfeldträger – Streckenlast",
    "Kragträger – Einzellast am Ende",
    "Kragträger – Streckenlast",
]


def biegung(lastfall: str, last: float, l: float, a: float, q: Querschnitt, w: Werkstoff,
            S_erf: float = 1.5) -> Rechnung:
    """Biegung um die y-Achse.

    lastfall: Eintrag aus LASTFAELLE
    last:     Einzellast F in N bzw. Streckenlast q in N/mm (= kN/m)
    l:        Stützweite bzw. Kraglänge in mm
    a:        Lastangriffspunkt vom linken Auflager (nur Einfeldträger – Einzellast)
    """
    if lastfall not in LASTFAELLE:
        raise ValueError(f"Unbekannter Lastfall: {lastfall}")
    if l <= 0:
        raise ValueError("Länge muss größer als 0 sein.")
    r = Rechnung(f"Biegung – {lastfall}")
    E, I, W = w.E, q.Iy, q.Wy
    einzel = "Einzellast" in lastfall
    if einzel:
        r.eingabe("Einzellast", "F", last, "N")
    else:
        r.eingabe("Streckenlast", "q", last, "N/mm")
    r.eingabe("Länge", "l", l, "mm")
    if lastfall == LASTFAELLE[0]:
        a = min(max(a, 0.0), l)
        r.eingabe("Lastabstand vom linken Lager", "a", a, "mm")
    _querschnitt_eingaben(r, q)
    _werkstoff_eingaben(r, w)
    r.eingabe("erforderliche Sicherheit", "S_erf", S_erf)

    r.schritt("Flächenträgheitsmoment", PROFIL_FORMELN[q.profil]["Iy"], "I_y", I, "mm⁴")
    r.schritt("Widerstandsmoment", PROFIL_FORMELN[q.profil]["Wy"], "W_y", W, "mm³")

    xs = _linspace(0, l)
    F = qq = last
    if lastfall == LASTFAELLE[0]:
        b = l - a
        FA = F * b / l
        FB = F * a / l
        r.schritt("Auflagerkraft links", r"F_A = \frac{F\,b}{l}", "F_A", FA, "N",
                  f"F_A = {fmt(F)} · {fmt(b)} / {fmt(l)}")
        r.schritt("Auflagerkraft rechts", r"F_B = \frac{F\,a}{l}", "F_B", FB, "N")
        M = r.schritt("max. Biegemoment (unter der Last)", r"M_{max} = \frac{F\,a\,b}{l}", "M_max",
                      F * a * b / l, "N·mm", f"M = {fmt(F)} · {fmt(a)} · {fmt(b)} / {fmt(l)}")

        def wx(x):
            if x <= a:
                return F * b * x * (l ** 2 - b ** 2 - x ** 2) / (6 * E * I * l)
            return F * a * (l - x) * (l ** 2 - a ** 2 - (l - x) ** 2) / (6 * E * I * l)

        Ms = [FA * x if x <= a else FA * x - F * (x - a) for x in xs]
        g = max(a, b)
        k = min(a, b)
        fmax = F * k * (l ** 2 - k ** 2) ** 1.5 / (9 * math.sqrt(3) * E * I * l)
        r.schritt("Durchbiegung unter der Last", r"f_F = \frac{F\,a^2\,b^2}{3\,E\,I\,l}", "f_F",
                  F * a ** 2 * b ** 2 / (3 * E * I * l), "mm")
        r.schritt("max. Durchbiegung", r"f_{max} = \frac{F\,k\,(l^2-k^2)^{3/2}}{9\sqrt{3}\,E\,I\,l}"
                  r",\ k=\min(a,b)", "f_max", fmax, "mm",
                  f"k = {fmt(k)} mm (größerer Abschnitt {fmt(g)} mm)")
    elif lastfall == LASTFAELLE[1]:
        FA = qq * l / 2
        r.schritt("Auflagerkräfte", r"F_A = F_B = \frac{q\,l}{2}", "F_A", FA, "N")
        M = r.schritt("max. Biegemoment (Feldmitte)", r"M_{max} = \frac{q\,l^2}{8}", "M_max",
                      qq * l ** 2 / 8, "N·mm", f"M = {fmt(qq)} · {fmt(l)}² / 8")

        def wx(x):
            return qq * x * (l ** 3 - 2 * l * x ** 2 + x ** 3) / (24 * E * I)

        Ms = [FA * x - qq * x ** 2 / 2 for x in xs]
        r.schritt("max. Durchbiegung", r"f_{max} = \frac{5\,q\,l^4}{384\,E\,I}", "f_max",
                  5 * qq * l ** 4 / (384 * E * I), "mm",
                  f"f = 5 · {fmt(qq)} · {fmt(l)}⁴ / (384 · {fmt(E)} · {fmt(I)})")
    elif lastfall == LASTFAELLE[2]:
        r.schritt("Einspannkraft", r"F_A = F", "F_A", F, "N")
        M = r.schritt("max. Biegemoment (Einspannung)", r"M_{max} = F\,l", "M_max", F * l, "N·mm",
                      f"M = {fmt(F)} · {fmt(l)}")

        def wx(x):  # x ab Einspannung
            return F * x ** 2 * (3 * l - x) / (6 * E * I)

        Ms = [-F * (l - x) for x in xs]
        r.schritt("max. Durchbiegung (freies Ende)", r"f_{max} = \frac{F\,l^3}{3\,E\,I}", "f_max",
                  F * l ** 3 / (3 * E * I), "mm",
                  f"f = {fmt(F)} · {fmt(l)}³ / (3 · {fmt(E)} · {fmt(I)})")
    else:
        r.schritt("Einspannkraft", r"F_A = q\,l", "F_A", qq * l, "N")
        M = r.schritt("max. Biegemoment (Einspannung)", r"M_{max} = \frac{q\,l^2}{2}", "M_max",
                      qq * l ** 2 / 2, "N·mm", f"M = {fmt(qq)} · {fmt(l)}² / 2")

        def wx(x):
            return qq * x ** 2 * (6 * l ** 2 - 4 * l * x + x ** 2) / (24 * E * I)

        Ms = [-qq * (l - x) ** 2 / 2 for x in xs]
        r.schritt("max. Durchbiegung (freies Ende)", r"f_{max} = \frac{q\,l^4}{8\,E\,I}", "f_max",
                  qq * l ** 4 / (8 * E * I), "mm",
                  f"f = {fmt(qq)} · {fmt(l)}⁴ / (8 · {fmt(E)} · {fmt(I)})")

    sigma = r.schritt("max. Biegespannung", r"\sigma_b = \frac{M_{max}}{W_y}", r"\sigma_b",
                      abs(M) / W, "N/mm²", f"σ_b = {fmt(abs(M))} N·mm / {fmt(W)} mm³")
    S = w.Re / sigma if sigma else float("inf")
    r.nachweis("Sicherheit gegen Fließen", S, S_erf, r"S_F = \frac{R_e}{\sigma_b}",
               f"S = {fmt(w.Re)} / {fmt(sigma)}")
    f = r.wert("f_max")
    r.hinweise.append(f"Durchbiegungsverhältnis f/l = 1/{fmt(l / f) if f else '∞'} "
                      "(übliche Grenzen: Maschinenbau 1/1000 … 1/3000, Stahlbau 1/300).")
    r.plot = {"typ": "biegung", "lastfall": lastfall, "l": l, "a": a, "x": xs,
              "w": [wx(x) for x in xs], "M": Ms, "sigma": sigma, "Re": w.Re, "S_erf": S_erf}
    return r


# ---------------------------------------------------------------------------
# Knickung
# ---------------------------------------------------------------------------

EULERFAELLE = {
    1: ("Fall 1: unten eingespannt, oben frei", 2.0),
    2: ("Fall 2: beidseitig gelenkig", 1.0),
    3: ("Fall 3: eingespannt – gelenkig", 0.7),
    4: ("Fall 4: beidseitig eingespannt", 0.5),
}


def knickung(eulerfall: int, l: float, F: float, q: Querschnitt, w: Werkstoff,
             S_erf: float = 3.0) -> Rechnung:
    """Knicknachweis nach Euler (elastisch) bzw. Tetmajer / Johnson (unelastisch)."""
    name, beta = EULERFAELLE[eulerfall]
    r = Rechnung(f"Knickung – Euler {name}")
    r.eingabe("Druckkraft", "F", F, "N")
    r.eingabe("Stablänge", "l", l, "mm")
    r.eingabe("Eulerfall", "", name)
    _querschnitt_eingaben(r, q)
    _werkstoff_eingaben(r, w)
    r.eingabe("erforderliche Sicherheit", "S_erf", S_erf)

    lk = r.schritt("Knicklänge", r"l_k = \beta \cdot l", "l_k", beta * l, "mm",
                   f"l_k = {fmt(beta)} · {fmt(l)}")
    A = r.schritt("Querschnittsfläche", PROFIL_FORMELN[q.profil]["A"], "A", q.A, "mm²")
    Imin = r.schritt("kleinstes Flächenträgheitsmoment", r"I_{min} = \min(I_y, I_z)", "I_min",
                     q.I_min, "mm⁴")
    i = r.schritt("Trägheitsradius", r"i = \sqrt{\frac{I_{min}}{A}}", "i", math.sqrt(Imin / A), "mm",
                  f"i = √({fmt(Imin)} / {fmt(A)})")
    lam = r.schritt("Schlankheitsgrad", r"\lambda = \frac{l_k}{i}", r"\lambda", lk / i, "",
                    f"λ = {fmt(lk)} / {fmt(i)}")

    if w.tetmajer:
        ta, tb, lam0 = w.tetmajer
        r.schritt("Grenzschlankheit (Tetmajer-Tabelle)", r"\lambda_0", r"\lambda_0", lam0, "")
    else:
        lam0 = math.pi * math.sqrt(2 * w.E / w.Re)
        r.schritt("Grenzschlankheit (Johnson)", r"\lambda_0 = \pi \sqrt{\frac{2\,E}{R_e}}",
                  r"\lambda_0", lam0, "")

    if lam >= lam0:
        bereich = "elastisch (Euler)"
        sK = r.schritt("Knickspannung nach Euler", r"\sigma_K = \frac{\pi^2\,E}{\lambda^2}",
                       r"\sigma_K", math.pi ** 2 * w.E / lam ** 2, "N/mm²",
                       f"σ_K = π² · {fmt(w.E)} / {fmt(lam)}²")
    elif w.tetmajer:
        bereich = "unelastisch (Tetmajer)"
        sK = ta - tb * lam
        sK = r.schritt("Knickspannung nach Tetmajer", rf"\sigma_K = {fmt(ta)} - {fmt(tb)}\,\lambda",
                       r"\sigma_K", sK, "N/mm²", f"σ_K = {fmt(ta)} − {fmt(tb)} · {fmt(lam)}")
    else:
        bereich = "unelastisch (Johnson-Parabel)"
        sK = r.schritt("Knickspannung nach Johnson",
                       r"\sigma_K = R_e - \frac{R_e^2}{4\pi^2 E}\,\lambda^2", r"\sigma_K",
                       w.Re - w.Re ** 2 / (4 * math.pi ** 2 * w.E) * lam ** 2, "N/mm²")
    if sK > w.Re:
        sK = r.schritt("Begrenzung auf Quetschgrenze", r"\sigma_K = R_e", r"\sigma_{K,eff}", w.Re,
                       "N/mm²", "kurzer Stab: Fließen maßgebend")
        bereich += ", begrenzt durch Fließen"
    FK = r.schritt("Knickkraft", r"F_K = \sigma_K \cdot A", "F_K", sK * A, "N",
                   f"F_K = {fmt(sK)} · {fmt(A)}")
    r.schritt("vorhandene Druckspannung", r"\sigma_d = \frac{F}{A}", r"\sigma_d", F / A, "N/mm²")
    S = FK / F if F else float("inf")
    r.nachweis("Sicherheit gegen Knicken", S, S_erf, r"S_K = \frac{F_K}{F}",
               f"S = {fmt(FK)} / {fmt(F)}")
    r.hinweise.append(f"Bereich: {bereich}. Euler gilt nur für λ ≥ λ0 = {fmt(lam0)}.")
    # Knickspannungslinie für Diagramm
    lams = _linspace(1, max(250, lam * 1.3), 300)
    linie = []
    for L in lams:
        if L >= lam0:
            s = math.pi ** 2 * w.E / L ** 2
        elif w.tetmajer:
            s = ta - tb * L
        else:
            s = w.Re - w.Re ** 2 / (4 * math.pi ** 2 * w.E) * L ** 2
        linie.append(min(s, w.Re))
    r.plot = {"typ": "knickung", "lam": lam, "sK": sK, "lam0": lam0, "lams": lams, "linie": linie,
              "euler": [math.pi ** 2 * w.E / L ** 2 for L in lams], "Re": w.Re, "fall": eulerfall,
              "F": F, "FK": FK, "l": l, "S_erf": S_erf}
    return r


# ---------------------------------------------------------------------------
# Torsion
# ---------------------------------------------------------------------------

def torsion(Mt: float, l: float, q: Querschnitt, w: Werkstoff, S_erf: float = 1.5) -> Rechnung:
    """Torsion von Kreis- und Kreisringquerschnitten. Mt in N·m."""
    if q.profil not in ("Rund", "Rohr"):
        raise ValueError("Torsion ist nur für Rund- und Rohrquerschnitte hinterlegt.")
    r = Rechnung("Torsion")
    r.eingabe("Torsionsmoment", "M_t", Mt, "N·m")
    r.eingabe("Länge", "l", l, "mm")
    _querschnitt_eingaben(r, q)
    _werkstoff_eingaben(r, w)
    r.eingabe("Querkontraktionszahl", "ν", w.nu)
    r.eingabe("erforderliche Sicherheit", "S_erf", S_erf)
    Mt_Nmm = Mt * 1000
    Wt = r.schritt("Torsionswiderstandsmoment", PROFIL_FORMELN[q.profil]["Wt"], "W_t", q.Wt, "mm³")
    Ip = r.schritt("polares Flächenträgheitsmoment", PROFIL_FORMELN[q.profil]["Ip"], "I_p", q.Ip, "mm⁴")
    G = r.schritt("Schubmodul", r"G = \frac{E}{2\,(1+\nu)}", "G", w.G, "N/mm²")
    tau = r.schritt("Torsionsspannung", r"\tau_t = \frac{M_t}{W_t}", r"\tau_t", Mt_Nmm / Wt, "N/mm²",
                    f"τ = {fmt(Mt_Nmm)} N·mm / {fmt(Wt)} mm³")
    phi = r.schritt("Verdrehwinkel", r"\varphi = \frac{M_t\,l}{G\,I_p}", r"\varphi",
                    Mt_Nmm * l / (G * Ip), "rad")
    r.schritt("Verdrehwinkel in Grad", r"\varphi° = \varphi \cdot \frac{180}{\pi}", r"\varphi°",
              math.degrees(phi), "°")
    tF = r.schritt("Schubfließgrenze (GEH)", r"\tau_F = \frac{R_e}{\sqrt{3}}", r"\tau_F",
                   w.Re / math.sqrt(3), "N/mm²")
    S = tF / abs(tau) if tau else float("inf")
    r.nachweis("Sicherheit gegen Fließen", S, S_erf, r"S_F = \frac{\tau_F}{\tau_t}",
               f"S = {fmt(tF)} / {fmt(abs(tau))}")
    D = q.masse.get("D", q.masse.get("d"))
    r.plot = {"typ": "torsion", "D": D, "d": q.masse.get("d") if q.profil == "Rohr" else 0, "tau": tau,
              "phi_grad": math.degrees(phi), "l": l, "Mt": Mt, "tauF": tF}
    return r


# ---------------------------------------------------------------------------
# Schub / Abscheren
# ---------------------------------------------------------------------------

SCHUBARTEN = ["Abscheren (Bolzen, Niet, Stift)", "Querkraftschub im Biegeträger"]


def schub(art: str, F: float, q: Querschnitt, w: Werkstoff, n: int = 1, S_erf: float = 1.5) -> Rechnung:
    r = Rechnung(f"Schub – {art}")
    r.eingabe("Querkraft", "F", F, "N")
    _querschnitt_eingaben(r, q)
    _werkstoff_eingaben(r, w, mit_E=False)
    r.eingabe("erforderliche Sicherheit", "S_erf", S_erf)
    A = r.schritt("Querschnittsfläche", PROFIL_FORMELN[q.profil]["A"], "A", q.A, "mm²")
    if art == SCHUBARTEN[0]:
        r.eingabe("Anzahl Scherflächen", "n", n)
        tau = r.schritt("Abscherspannung", r"\tau_a = \frac{F}{n \cdot A}", r"\tau", F / (n * A),
                        "N/mm²", f"τ = {fmt(F)} / ({n} · {fmt(A)})")
    else:
        if q.profil in ("I-Profil", "U-Profil"):
            As = (q.masse["h"] - 2 * q.masse["t"]) * q.masse["s"]
            r.schritt("Stegfläche", r"A_{Steg} = (h - 2t)\,s", "A_Steg", As, "mm²")
            tau = r.schritt("Schubspannung im Steg (Näherung)", r"\tau_{max} \approx \frac{F}{A_{Steg}}",
                            r"\tau", F / As, "N/mm²")
        else:
            kappa, txt = {"Rechteck": (1.5, r"\frac{3}{2}"), "Rund": (4 / 3, r"\frac{4}{3}"),
                          "Rohr": (2.0, "2")}[q.profil]
            r.schritt("mittlere Schubspannung", r"\tau_m = \frac{F}{A}", r"\tau_m", F / A, "N/mm²")
            tau = r.schritt("max. Schubspannung (Schwerachse)", rf"\tau_{{max}} = {txt} \cdot \frac{{F}}{{A}}",
                            r"\tau", kappa * F / A, "N/mm²")
    tF = r.schritt("Schubfließgrenze (GEH)", r"\tau_F = \frac{R_e}{\sqrt{3}}", r"\tau_F",
                   w.Re / math.sqrt(3), "N/mm²")
    S = tF / abs(tau) if tau else float("inf")
    r.nachweis("Sicherheit gegen Fließen", S, S_erf, r"S = \frac{\tau_F}{\tau}",
               f"S = {fmt(tF)} / {fmt(abs(tau))}")
    r.plot = {"typ": "querschnitt", "umriss": q.umriss, "titel": q.bezeichnung()}
    return r


# ---------------------------------------------------------------------------
# Flächenpressung
# ---------------------------------------------------------------------------

PRESSUNGSARTEN = ["Ebene Fläche (b × l)", "Bolzen / Lager (projizierte Fläche d × l)"]


def flaechenpressung(art: str, F: float, b_oder_d: float, l: float, p_zul: float) -> Rechnung:
    r = Rechnung(f"Flächenpressung – {art}")
    r.eingabe("Kraft", "F", F, "N")
    sym = "b" if art == PRESSUNGSARTEN[0] else "d"
    r.eingabe("Breite" if sym == "b" else "Durchmesser", sym, b_oder_d, "mm")
    r.eingabe("Länge", "l", l, "mm")
    r.eingabe("zulässige Flächenpressung", "p_zul", p_zul, "N/mm²")
    if sym == "b":
        A = r.schritt("Kontaktfläche", r"A = b \cdot l", "A", b_oder_d * l, "mm²")
    else:
        A = r.schritt("projizierte Fläche", r"A_{proj} = d \cdot l", "A", b_oder_d * l, "mm²")
    p = r.schritt("Flächenpressung", r"p = \frac{F}{A}", "p", F / A, "N/mm²", f"p = {fmt(F)} / {fmt(A)}")
    r.schritt("erforderliche Länge", r"l_{erf} = \frac{F}{" + sym + r" \cdot p_{zul}}", "l_erf",
              F / (b_oder_d * p_zul), "mm")
    r.nachweis("Pressungsnachweis (p ≤ p_zul)", p_zul / p if p else float("inf"), 1.0,
               r"\frac{p_{zul}}{p} \geq 1", f"{fmt(p_zul)} / {fmt(p)}")
    r.hinweise.append("Richtwerte p_zul (ruhend): Stahl/Stahl 100–150, Stahl/GG 70–90, "
                      "Stahl/Bronze 20–40, Stahl/Alu 30–60 N/mm².")
    r.plot = {"typ": "pressung", "art": sym, "p": p, "p_zul": p_zul}
    return r


# ---------------------------------------------------------------------------
# Vergleichsspannung (von Mises)
# ---------------------------------------------------------------------------

def vergleichsspannung(sx: float, sy: float, tau: float, w: Werkstoff, S_erf: float = 1.5) -> Rechnung:
    r = Rechnung("Vergleichsspannung nach von Mises (GEH)")
    r.eingabe("Normalspannung x", "σx", sx, "N/mm²")
    r.eingabe("Normalspannung y", "σy", sy, "N/mm²")
    r.eingabe("Schubspannung", "τxy", tau, "N/mm²")
    _werkstoff_eingaben(r, w, mit_E=False)
    r.eingabe("erforderliche Sicherheit", "S_erf", S_erf)
    sv = r.schritt("Vergleichsspannung",
                   r"\sigma_v = \sqrt{\sigma_x^2 + \sigma_y^2 - \sigma_x\,\sigma_y + 3\,\tau^2}",
                   r"\sigma_v", math.sqrt(sx ** 2 + sy ** 2 - sx * sy + 3 * tau ** 2), "N/mm²",
                   f"σv = √({fmt(sx)}² + {fmt(sy)}² − {fmt(sx)}·{fmt(sy)} + 3·{fmt(tau)}²)")
    m = (sx + sy) / 2
    R = math.sqrt(((sx - sy) / 2) ** 2 + tau ** 2)
    r.schritt("Hauptspannung 1", r"\sigma_1 = \frac{\sigma_x+\sigma_y}{2} + \sqrt{\left(\frac{\sigma_x-\sigma_y}{2}\right)^2 + \tau^2}",
              r"\sigma_1", m + R, "N/mm²")
    r.schritt("Hauptspannung 2", r"\sigma_2 = \frac{\sigma_x+\sigma_y}{2} - \sqrt{\left(\frac{\sigma_x-\sigma_y}{2}\right)^2 + \tau^2}",
              r"\sigma_2", m - R, "N/mm²")
    r.schritt("Hauptspannungswinkel", r"\varphi_0 = \frac{1}{2}\arctan\frac{2\tau}{\sigma_x-\sigma_y}",
              r"\varphi_0", math.degrees(0.5 * math.atan2(2 * tau, sx - sy)), "°")
    S = w.Re / sv if sv else float("inf")
    r.nachweis("Sicherheit gegen Fließen", S, S_erf, r"S_F = \frac{R_e}{\sigma_v}",
               f"S = {fmt(w.Re)} / {fmt(sv)}")
    r.plot = {"typ": "mohr", "sx": sx, "sy": sy, "tau": tau, "m": m, "R": R}
    return r


# ---------------------------------------------------------------------------
# Schrauben
# ---------------------------------------------------------------------------

# Regelgewinde ISO 262: Name -> (d, P, d2, d3, As)
GEWINDE = {
    "M3": (3, 0.5, 2.675, 2.387, 5.03),
    "M4": (4, 0.7, 3.545, 3.141, 8.78),
    "M5": (5, 0.8, 4.480, 4.019, 14.2),
    "M6": (6, 1.0, 5.350, 4.773, 20.1),
    "M8": (8, 1.25, 7.188, 6.466, 36.6),
    "M10": (10, 1.5, 9.026, 8.160, 58.0),
    "M12": (12, 1.75, 10.863, 9.853, 84.3),
    "M14": (14, 2.0, 12.701, 11.546, 115.0),
    "M16": (16, 2.0, 14.701, 13.546, 157.0),
    "M20": (20, 2.5, 18.376, 16.933, 245.0),
    "M24": (24, 3.0, 22.051, 20.319, 353.0),
    "M30": (30, 3.5, 27.727, 25.706, 561.0),
}

# Festigkeitsklasse -> (Rm, Rp0,2)
FESTIGKEITSKLASSEN = {
    "4.6": (400, 240), "5.6": (500, 300), "8.8": (800, 640), "10.9": (1000, 900), "12.9": (1200, 1080),
}


def schraube(gewinde: str, klasse: str, FA: float, FQ: float, n: int = 1, mu_T: float = 0.15,
             i: int = 1, alpha_A: float = 1.6, mu_G: float = 0.12, mu_K: float = 0.12,
             nu: float = 0.9) -> Rechnung:
    """Vereinfachte Schraubenauslegung (angelehnt an VDI 2230, ohne Setzen/Kraftverhältnis).

    FA: axiale Betriebskraft gesamt (N), FQ: Querkraft gesamt (N), n: Anzahl Schrauben,
    i: Anzahl Trennfugen, mu_T: Reibzahl Trennfuge, alpha_A: Anziehfaktor.
    """
    d, P, d2, d3, As = GEWINDE[gewinde]
    Rm, Rp = FESTIGKEITSKLASSEN[klasse]
    r = Rechnung(f"Schraubenverbindung {gewinde} – {klasse}")
    r.eingabe("Gewinde", "", f"{gewinde} (P = {fmt(P)} mm, As = {fmt(As)} mm²)")
    r.eingabe("Festigkeitsklasse", "", f"{klasse} (Rm = {Rm}, Rp0,2 = {Rp} N/mm²)")
    r.eingabe("axiale Betriebskraft gesamt", "F_A", FA, "N")
    r.eingabe("Querkraft gesamt", "F_Q", FQ, "N")
    r.eingabe("Anzahl Schrauben", "n", n)
    r.eingabe("Anzahl Trennfugen", "i", i)
    r.eingabe("Reibzahl Trennfuge", "μ_T", mu_T)
    r.eingabe("Anziehfaktor", "α_A", alpha_A)
    r.eingabe("Reibzahl Gewinde / Kopf", "μ_G / μ_K", f"{fmt(mu_G)} / {fmt(mu_K)}")

    FAe = r.schritt("Axialkraft je Schraube", r"F_{A,1} = \frac{F_A}{n}", "F_A1", FA / n, "N")
    FQe = r.schritt("Querkraft je Schraube", r"F_{Q,1} = \frac{F_Q}{n}", "F_Q1", FQ / n, "N")
    FK = r.schritt("erforderliche Klemmkraft (Reibschluss)", r"F_{K,erf} = \frac{F_{Q,1}}{\mu_T \cdot i}",
                   "F_Kerf", FQe / (mu_T * i), "N", f"F_K = {fmt(FQe)} / ({fmt(mu_T)} · {i})")
    FMmin = r.schritt("Mindest-Montagevorspannkraft", r"F_{M,min} = F_{K,erf} + F_{A,1}", "F_Mmin",
                      FK + FAe, "N")
    FMmax = r.schritt("maximale Montagevorspannkraft", r"F_{M,max} = \alpha_A \cdot F_{M,min}", "F_Mmax",
                      alpha_A * FMmin, "N", f"F_M,max = {fmt(alpha_A)} · {fmt(FMmin)}")
    d0 = (d2 + d3) / 2
    k = 1.5 * d2 / d0 * (P / (math.pi * d2) + 1.155 * mu_G)
    FMzul = r.schritt("zulässige Montagevorspannkraft (ν = 0,9)",
                      r"F_{M,zul} = \frac{A_s\,\nu\,R_{p0,2}}{\sqrt{1 + 3\left[\frac{3}{2}\frac{d_2}{d_0}\left(\frac{P}{\pi d_2} + 1{,}155\,\mu_G\right)\right]^2}}",
                      "F_Mzul", As * nu * Rp / math.sqrt(1 + 3 * k ** 2), "N")
    DKm = 1.3 * d
    r.schritt("Anziehdrehmoment",
              r"M_A = F_{M,zul}\,(0{,}16\,P + 0{,}58\,d_2\,\mu_G + \frac{D_{Km}}{2}\,\mu_K)",
              "M_A", FMzul * (0.16 * P + 0.58 * d2 * mu_G + DKm / 2 * mu_K) / 1000, "N·m",
              f"mit D_Km ≈ 1,3·d = {fmt(DKm)} mm")
    r.schritt("Spannung im Spannungsquerschnitt (Montage)", r"\sigma_M = \frac{F_{M,max}}{A_s}",
              r"\sigma_M", FMmax / As, "N/mm²")
    r.nachweis("Montagevorspannkraft F_M,max ≤ F_M,zul", FMzul / FMmax if FMmax else float("inf"), 1.0,
               r"\frac{F_{M,zul}}{F_{M,max}} \geq 1", f"{fmt(FMzul)} / {fmt(FMmax)}")
    r.hinweise.append("Vereinfachte Auslegung (Kraftverhältnis Φ = 0, kein Setzen, keine Temperatur). "
                      "Für kritische Verbindungen VDI 2230 vollständig anwenden.")
    r.plot = {"typ": "balken", "titel": "Vorspannkräfte", "werte": {
        "F_K,erf": FK, "F_M,min": FMmin, "F_M,max": FMmax, "F_M,zul": FMzul}, "einheit": "N",
        "grenze": FMzul}
    return r


# ---------------------------------------------------------------------------
# Wellen
# ---------------------------------------------------------------------------

def welle(P_kW: float, n_min: float, Mb: float, d: float, w: Werkstoff, alpha0: float = 0.7,
          S_erf: float = 2.0) -> Rechnung:
    """Vollwelle unter Biegung und Torsion. Mb in N·m, d in mm, n in 1/min."""
    r = Rechnung("Welle – Biegung und Torsion")
    r.eingabe("Leistung", "P", P_kW, "kW")
    r.eingabe("Drehzahl", "n", n_min, "1/min")
    r.eingabe("Biegemoment", "M_b", Mb, "N·m")
    r.eingabe("Wellendurchmesser", "d", d, "mm")
    _werkstoff_eingaben(r, w, mit_E=False)
    r.eingabe("Anstrengungsverhältnis", "α0", alpha0)
    r.eingabe("erforderliche Sicherheit", "S_erf", S_erf)
    Mt = r.schritt("Torsionsmoment", r"M_t = 9550 \cdot \frac{P}{n}", "M_t", 9550 * P_kW / n_min, "N·m",
                   f"M_t = 9550 · {fmt(P_kW)} / {fmt(n_min)}")
    sb = r.schritt("Biegespannung", r"\sigma_b = \frac{32\,M_b}{\pi\,d^3}", r"\sigma_b",
                   32 * Mb * 1000 / (math.pi * d ** 3), "N/mm²")
    tt = r.schritt("Torsionsspannung", r"\tau_t = \frac{16\,M_t}{\pi\,d^3}", r"\tau_t",
                   16 * Mt * 1000 / (math.pi * d ** 3), "N/mm²")
    sv = r.schritt("Vergleichsspannung (GEH)", r"\sigma_v = \sqrt{\sigma_b^2 + 3\,(\alpha_0\,\tau_t)^2}",
                   r"\sigma_v", math.sqrt(sb ** 2 + 3 * (alpha0 * tt) ** 2), "N/mm²")
    szul = r.schritt("zulässige Spannung", r"\sigma_{zul} = \frac{R_e}{S_{erf}}", r"\sigma_zul",
                     w.Re / S_erf, "N/mm²")
    Mv = r.schritt("Vergleichsmoment", r"M_v = \sqrt{M_b^2 + 0{,}75\,(\alpha_0\,M_t)^2}", "M_v",
                   math.sqrt(Mb ** 2 + 0.75 * (alpha0 * Mt) ** 2), "N·m")
    r.schritt("erforderlicher Durchmesser", r"d_{erf} = \sqrt[3]{\frac{32\,M_v}{\pi\,\sigma_{zul}}}", "d_erf",
              (32 * Mv * 1000 / (math.pi * szul)) ** (1 / 3), "mm")
    S = w.Re / sv if sv else float("inf")
    r.nachweis("Sicherheit gegen Fließen (statisch)", S, S_erf, r"S_F = \frac{R_e}{\sigma_v}",
               f"S = {fmt(w.Re)} / {fmt(sv)}")
    r.hinweise.append("Statischer Nachweis. Für Dauerfestigkeit Kerbwirkung (Absätze, Nuten) "
                      "nach DIN 743 berücksichtigen.")
    r.plot = {"typ": "balken", "titel": "Spannungen in der Welle",
              "werte": {"σ_b": sb, "τ_t": tt, "σ_v": sv, "σ_zul": szul}, "einheit": "N/mm²",
              "grenze": szul}
    return r


# ---------------------------------------------------------------------------
# Passfedern DIN 6885 Form A
# ---------------------------------------------------------------------------

# (d_von, d_bis, b, h, t1)
PASSFEDERN = [
    (6, 8, 2, 2, 1.2), (8, 10, 3, 3, 1.8), (10, 12, 4, 4, 2.5), (12, 17, 5, 5, 3.0),
    (17, 22, 6, 6, 3.5), (22, 30, 8, 7, 4.0), (30, 38, 10, 8, 5.0), (38, 44, 12, 8, 5.0),
    (44, 50, 14, 9, 5.5), (50, 58, 16, 10, 6.0), (58, 65, 18, 11, 7.0), (65, 75, 20, 12, 7.5),
    (75, 85, 22, 14, 9.0), (85, 95, 25, 14, 9.0), (95, 110, 28, 16, 10.0), (110, 130, 32, 18, 11.0),
]


def passfeder_masse(d: float):
    for von, bis, b, h, t1 in PASSFEDERN:
        if von < d <= bis:
            return b, h, t1
    raise ValueError("Wellendurchmesser außerhalb 6 … 130 mm (DIN 6885).")


def passfeder(d: float, Mt: float, l: float, p_zul: float = 90.0, anzahl: int = 1) -> Rechnung:
    """Passfeder DIN 6885 Form A (rundstirnig). Mt in N·m, Längen in mm."""
    b, h, t1 = passfeder_masse(d)
    r = Rechnung("Passfeder DIN 6885 Form A")
    r.eingabe("Wellendurchmesser", "d", d, "mm")
    r.eingabe("Torsionsmoment", "M_t", Mt, "N·m")
    r.eingabe("Passfederlänge", "l", l, "mm")
    r.eingabe("Anzahl Passfedern", "n", anzahl)
    r.eingabe("zulässige Flächenpressung (Nabe)", "p_zul", p_zul, "N/mm²")
    r.eingabe("Passfeder b × h, Nuttiefe t1", "", f"{fmt(b)} × {fmt(h)} mm, t1 = {fmt(t1)} mm")
    if l <= b:
        raise ValueError("Passfederlänge muss größer als die Breite b sein.")
    phi = 1.0 if anzahl == 1 else 0.75
    ltr = r.schritt("tragende Länge (Form A)", r"l_{tr} = l - b", "l_tr", l - b, "mm")
    r.schritt("Traganteil", r"\varphi = 1\ (n=1),\ 0{,}75\ (n=2)", r"\varphi", phi)
    p = r.schritt("Flächenpressung an der Nabe",
                  r"p = \frac{2\,M_t}{d\,(h - t_1)\,l_{tr}\,n\,\varphi}", "p",
                  2 * Mt * 1000 / (d * (h - t1) * ltr * anzahl * phi), "N/mm²",
                  f"p = 2 · {fmt(Mt * 1000)} / ({fmt(d)} · {fmt(h - t1)} · {fmt(ltr)} · {anzahl} · {fmt(phi)})")
    r.schritt("erforderliche Passfederlänge",
              r"l_{erf} = \frac{2\,M_t}{d\,(h-t_1)\,p_{zul}\,n\,\varphi} + b", "l_erf",
              2 * Mt * 1000 / (d * (h - t1) * p_zul * anzahl * phi) + b, "mm")
    r.nachweis("Pressungsnachweis (p ≤ p_zul)", p_zul / p if p else float("inf"), 1.0,
               r"\frac{p_{zul}}{p} \geq 1", f"{fmt(p_zul)} / {fmt(p)}")
    r.hinweise.append("Richtwerte p_zul Nabe: Stahl/Stahlguss ≈ 90–150 N/mm², Grauguss ≈ 50–80 N/mm².")
    r.plot = {"typ": "passfeder", "d": d, "b": b, "h": h, "t1": t1}
    return r


# ---------------------------------------------------------------------------
# Zahnräder – Stirnradpaar, vereinfacht nach DIN 3990
# ---------------------------------------------------------------------------

# Zahnradwerkstoff -> (E, ν, σ_Hlim, σ_Flim) in N/mm²; Richtwerte Qualität MQ,
# Stahl mit E = 206000 N/mm² wie in DIN 3990 (ergibt Z_E = 189,8 für Stahl/Stahl)
ZAHNRADWERKSTOFFE = {
    "EN-GJL-250 (Grauguss)": (110000, 0.25, 360, 70),
    "EN-GJS-600 (Sphäroguss)": (169000, 0.28, 560, 220),
    "E335 (normalgeglüht)": (206000, 0.30, 470, 210),
    "C45E (vergütet)": (206000, 0.30, 600, 220),
    "42CrMo4 (vergütet)": (206000, 0.30, 730, 300),
    "34CrNiMo6 (vergütet)": (206000, 0.30, 800, 320),
    "42CrMo4 (flamm-/induktionsgehärtet)": (206000, 0.30, 1100, 350),
    "31CrMoV9 (nitriert)": (206000, 0.30, 1200, 400),
    "16MnCr5 (einsatzgehärtet)": (206000, 0.30, 1470, 430),
    "18CrNiMo7-6 (einsatzgehärtet)": (206000, 0.30, 1500, 500),
}


# Moduln nach DIN 780, Reihe 1
MODULREIHE = [0.5, 0.6, 0.8, 1, 1.25, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10, 12, 16, 20, 25]


def zahnrad(P_kW: float, n1: float, m: float, z1: int, z2: int, b: float, beta_grad: float,
            wst1: str, wst2: str, K_A: float = 1.25, K_v: float = 1.1,
            SF_erf: float = 1.5, SH_erf: float = 1.2) -> Rechnung:
    """Stirnradpaar mit Evolventen-Nullverzahnung (x = 0, α_n = 20°).

    P in kW, n1 (Ritzel) in 1/min, Normalmodul m und Zahnbreite b in mm, β in Grad.
    """
    z1, z2 = int(z1), int(z2)
    if z1 < 6 or z2 < 6:
        raise ValueError("Zähnezahlen müssen mindestens 6 sein.")
    if not 0 <= beta_grad <= 45:
        raise ValueError("Schrägungswinkel β muss zwischen 0° und 45° liegen.")
    E1, nu1, sH1, sF1 = ZAHNRADWERKSTOFFE[wst1]
    E2, nu2, sH2, sF2 = ZAHNRADWERKSTOFFE[wst2]

    r = Rechnung("Zahnräder – Stirnradpaar")
    r.eingabe("Leistung", "P", P_kW, "kW")
    r.eingabe("Drehzahl Ritzel", "n_1", n1, "1/min")
    r.eingabe("Normalmodul", "m_n", m, "mm")
    r.eingabe("Zähnezahl Ritzel / Rad", "z_1 / z_2", f"{z1} / {z2}")
    r.eingabe("Zahnbreite", "b", b, "mm")
    r.eingabe("Schrägungswinkel", "β", beta_grad, "°")
    r.eingabe("Normaleingriffswinkel", "α_n", 20, "°")
    r.eingabe("Werkstoff Ritzel", "", f"{wst1} (σ_Hlim = {fmt(sH1)}, σ_Flim = {fmt(sF1)} N/mm²)")
    r.eingabe("Werkstoff Rad", "", f"{wst2} (σ_Hlim = {fmt(sH2)}, σ_Flim = {fmt(sF2)} N/mm²)")
    r.eingabe("Anwendungsfaktor / Dynamikfaktor", "K_A / K_v", f"{fmt(K_A)} / {fmt(K_v)}")
    r.eingabe("erf. Sicherheit Fuß / Flanke", "S_F / S_H", f"{fmt(SF_erf)} / {fmt(SH_erf)}")

    beta = math.radians(beta_grad)
    an = math.radians(20)

    # -- Geometrie ----------------------------------------------------------
    u = r.schritt("Übersetzung", r"u = i = \frac{z_2}{z_1}", "u", z2 / z1, "", f"u = {z2} / {z1}")
    n2 = r.schritt("Drehzahl Rad", r"n_2 = \frac{n_1}{u}", "n_2", n1 / u, "1/min")
    mt = r.schritt("Stirnmodul", r"m_t = \frac{m_n}{\cos\beta}", "m_t", m / math.cos(beta), "mm")
    at = math.atan(math.tan(an) / math.cos(beta))
    r.schritt("Stirneingriffswinkel", r"\alpha_t = \arctan\left(\frac{\tan\alpha_n}{\cos\beta}\right)",
              r"\alpha_t", math.degrees(at), "°")
    d1 = r.schritt("Teilkreisdurchmesser Ritzel", r"d_1 = m_t\,z_1", "d_1", mt * z1, "mm",
                   f"d1 = {fmt(mt)} · {z1}")
    d2 = r.schritt("Teilkreisdurchmesser Rad", r"d_2 = m_t\,z_2", "d_2", mt * z2, "mm",
                   f"d2 = {fmt(mt)} · {z2}")
    da1 = r.schritt("Kopfkreisdurchmesser Ritzel", r"d_{a1} = d_1 + 2\,m_n", "d_a1", d1 + 2 * m, "mm")
    da2 = r.schritt("Kopfkreisdurchmesser Rad", r"d_{a2} = d_2 + 2\,m_n", "d_a2", d2 + 2 * m, "mm")
    df1 = r.schritt("Fußkreisdurchmesser Ritzel", r"d_{f1} = d_1 - 2{,}5\,m_n", "d_f1", d1 - 2.5 * m, "mm")
    df2 = r.schritt("Fußkreisdurchmesser Rad", r"d_{f2} = d_2 - 2{,}5\,m_n", "d_f2", d2 - 2.5 * m, "mm")
    db1, db2 = d1 * math.cos(at), d2 * math.cos(at)
    a = r.schritt("Achsabstand", r"a = \frac{d_1 + d_2}{2}", "a", (d1 + d2) / 2, "mm")
    eps_a = r.schritt("Profilüberdeckung",
                      r"\varepsilon_\alpha = \frac{\sqrt{d_{a1}^2 - d_{b1}^2} + \sqrt{d_{a2}^2 - d_{b2}^2}"
                      r" - 2\,a\,\sin\alpha_t}{2\,\pi\,m_t\,\cos\alpha_t}",
                      r"\varepsilon_\alpha",
                      (math.sqrt(da1 ** 2 - db1 ** 2) + math.sqrt(da2 ** 2 - db2 ** 2) - 2 * a * math.sin(at))
                      / (2 * math.pi * mt * math.cos(at)), "",
                      f"mit d_b = d · cos α_t: d_b1 = {fmt(db1)} mm, d_b2 = {fmt(db2)} mm")
    eps_b = r.schritt("Sprungüberdeckung", r"\varepsilon_\beta = \frac{b\,\sin\beta}{\pi\,m_n}",
                      r"\varepsilon_\beta", b * math.sin(beta) / (math.pi * m), "")

    # -- Kräfte -------------------------------------------------------------
    T1 = r.schritt("Drehmoment Ritzel", r"T_1 = 9550 \cdot \frac{P}{n_1}", "T_1", 9550 * P_kW / n1, "N·m",
                   f"T1 = 9550 · {fmt(P_kW)} / {fmt(n1)}")
    r.schritt("Drehmoment Rad (verlustfrei)", r"T_2 = T_1\,u", "T_2", T1 * u, "N·m")
    Ft = r.schritt("Umfangskraft", r"F_t = \frac{2\,T_1}{d_1}", "F_t", 2 * T1 * 1000 / d1, "N",
                   f"Ft = 2 · {fmt(T1 * 1000)} N·mm / {fmt(d1)} mm")
    Fr = r.schritt("Radialkraft", r"F_r = F_t\,\tan\alpha_t", "F_r", Ft * math.tan(at), "N")
    Fa = r.schritt("Axialkraft", r"F_a = F_t\,\tan\beta", "F_a", Ft * math.tan(beta), "N")
    v = r.schritt("Umfangsgeschwindigkeit", r"v = \frac{\pi\,d_1\,n_1}{60000}", "v",
                  math.pi * d1 * n1 / 60000, "m/s")
    K = K_A * K_v

    # -- Zahnfuß ------------------------------------------------------------
    zn1 = z1 / math.cos(beta) ** 3
    zn2 = z2 / math.cos(beta) ** 3
    r.schritt("Ersatzzähnezahl Ritzel", r"z_{n1} = \frac{z_1}{\cos^3\beta}", "z_n1", zn1, "")
    r.schritt("Ersatzzähnezahl Rad", r"z_{n2} = \frac{z_2}{\cos^3\beta}", "z_n2", zn2, "")
    YFS1 = r.schritt("Kopffaktor Ritzel (x = 0)", r"Y_{FS1} = 3{,}47 + \frac{13{,}2}{z_{n1}}", "Y_FS1",
                     3.47 + 13.2 / zn1, "")
    YFS2 = r.schritt("Kopffaktor Rad (x = 0)", r"Y_{FS2} = 3{,}47 + \frac{13{,}2}{z_{n2}}", "Y_FS2",
                     3.47 + 13.2 / zn2, "")
    Ye = r.schritt("Überdeckungsfaktor (Fuß)", r"Y_\varepsilon = 0{,}25 + \frac{0{,}75}{\varepsilon_\alpha}",
                   r"Y_\varepsilon", 0.25 + 0.75 / eps_a, "")
    Yb = r.schritt("Schrägenfaktor (Fuß)",
                   r"Y_\beta = 1 - \varepsilon_\beta\,\frac{\beta}{120^\circ}\quad(\varepsilon_\beta \leq 1,\ \beta \leq 30^\circ)",
                   r"Y_\beta", 1 - min(eps_b, 1.0) * min(beta_grad, 30) / 120, "")
    basis = Ft / (b * m) * Ye * Yb * K
    sF1v = r.schritt("Zahnfußspannung Ritzel",
                     r"\sigma_{F1} = \frac{F_t}{b\,m_n}\,Y_{FS1}\,Y_\varepsilon\,Y_\beta\,K_A\,K_v",
                     r"\sigma_F1", basis * YFS1, "N/mm²",
                     f"σF1 = {fmt(Ft)} / ({fmt(b)} · {fmt(m)}) · {fmt(YFS1)} · {fmt(Ye)} · {fmt(Yb)} · {fmt(K)}")
    sF2v = r.schritt("Zahnfußspannung Rad",
                     r"\sigma_{F2} = \sigma_{F1}\,\frac{Y_{FS2}}{Y_{FS1}}", r"\sigma_F2", basis * YFS2, "N/mm²")

    # -- Zahnflanke ---------------------------------------------------------
    ZE = r.schritt("Elastizitätsfaktor",
                   r"Z_E = \sqrt{\frac{1}{\pi\left(\frac{1-\nu_1^2}{E_1} + \frac{1-\nu_2^2}{E_2}\right)}}",
                   "Z_E", math.sqrt(1 / (math.pi * ((1 - nu1 ** 2) / E1 + (1 - nu2 ** 2) / E2))), "√(N/mm²)")
    bb = math.atan(math.tan(beta) * math.cos(at))
    ZH = r.schritt("Zonenfaktor (x = 0)",
                   r"Z_H = \sqrt{\frac{2\,\cos\beta_b}{\cos^2\alpha_t\,\tan\alpha_t}}", "Z_H",
                   math.sqrt(2 * math.cos(bb) / (math.cos(at) ** 2 * math.tan(at))), "",
                   f"mit β_b = arctan(tan β · cos α_t) = {fmt(math.degrees(bb))}°")
    if eps_b < 1:
        Ze_wert = math.sqrt((4 - eps_a) / 3 * (1 - eps_b) + eps_b / eps_a)
        Ze_formel = (r"Z_\varepsilon = \sqrt{\frac{4 - \varepsilon_\alpha}{3}\,(1 - \varepsilon_\beta)"
                     r" + \frac{\varepsilon_\beta}{\varepsilon_\alpha}}")
    else:
        Ze_wert = math.sqrt(1 / eps_a)
        Ze_formel = r"Z_\varepsilon = \sqrt{\frac{1}{\varepsilon_\alpha}}\quad(\varepsilon_\beta \geq 1)"
    Ze = r.schritt("Überdeckungsfaktor (Flanke)", Ze_formel, r"Z_\varepsilon", Ze_wert, "")
    Zb = r.schritt("Schrägenfaktor (Flanke)", r"Z_\beta = \sqrt{\cos\beta}", r"Z_\beta",
                   math.sqrt(math.cos(beta)), "")
    sH = r.schritt("Flankenpressung (Hertz)",
                   r"\sigma_H = Z_E\,Z_H\,Z_\varepsilon\,Z_\beta\,\sqrt{\frac{F_t}{b\,d_1}\,\frac{u+1}{u}\,K_A\,K_v}",
                   r"\sigma_H",
                   ZE * ZH * Ze * Zb * math.sqrt(Ft / (b * d1) * (u + 1) / u * K), "N/mm²")

    # -- Nachweise ----------------------------------------------------------
    inf = float("inf")
    SF1 = 2 * sF1 / sF1v if sF1v else inf
    SF2 = 2 * sF2 / sF2v if sF2v else inf
    SH1 = sH1 / sH if sH else inf
    SH2 = sH2 / sH if sH else inf
    r.nachweis("Zahnfuß Ritzel", SF1, SF_erf, r"S_{F1} = \frac{\sigma_{Flim1}\,Y_{ST}}{\sigma_{F1}}",
               f"S = {fmt(sF1)} · 2 / {fmt(sF1v)}")
    r.nachweis("Zahnfuß Rad", SF2, SF_erf, r"S_{F2} = \frac{\sigma_{Flim2}\,Y_{ST}}{\sigma_{F2}}",
               f"S = {fmt(sF2)} · 2 / {fmt(sF2v)}")
    r.nachweis("Zahnflanke Ritzel (Grübchen)", SH1, SH_erf, r"S_{H1} = \frac{\sigma_{Hlim1}}{\sigma_H}",
               f"S = {fmt(sH1)} / {fmt(sH)}")
    r.nachweis("Zahnflanke Rad (Grübchen)", SH2, SH_erf, r"S_{H2} = \frac{\sigma_{Hlim2}}{\sigma_H}",
               f"S = {fmt(sH2)} / {fmt(sH)}")

    # -- Hinweise -----------------------------------------------------------
    if zn1 < 17:
        r.hinweise.append(f"Ersatzzähnezahl z_n1 = {fmt(zn1)} < 17: Unterschnitt am Ritzel. "
                          "Profilverschiebung (x > 0) oder mehr Zähne vorsehen.")
    if eps_a < 1.1:
        r.hinweise.append(f"Profilüberdeckung ε_α = {fmt(eps_a)} < 1,1: kein sicherer Eingriff.")
    if b / d1 > 1.2:
        r.hinweise.append(f"Breitenverhältnis b/d1 = {fmt(b / d1)} > 1,2: hohe Breitenlastverteilung (K_Hβ) zu erwarten.")
    if math.gcd(z1, z2) > 1:
        r.hinweise.append(f"z1 und z2 haben den gemeinsamen Teiler {math.gcd(z1, z2)}: "
                          "teilerfremde Zähnezahlen verteilen den Verschleiß gleichmäßiger.")
    if v > 20:
        r.hinweise.append(f"Umfangsgeschwindigkeit {fmt(v)} m/s: K_v prüfen, hohe Verzahnungsqualität und "
                          "Einspritzschmierung nötig.")
    r.hinweise.append("Vereinfacht nach DIN 3990 (Nullverzahnung, Y_ST = 2, K_Fα = K_Hα = K_Fβ = K_Hβ = 1, "
                      "Lebensdauer- und Schmierfaktoren = 1). Werkstoffwerte sind Richtwerte der Qualität MQ.")
    r.hinweise.append("Übliche Mindestsicherheiten: Zahnfuß S_F ≥ 1,4…2,0, Zahnflanke S_H ≥ 1,0…1,3.")

    r.plot = {"typ": "zahnrad", "z1": z1, "z2": z2, "mn": m, "d1": d1, "d2": d2, "a": a, "n1": n1, "n2": n2,
              "beta": beta_grad, "Ft": Ft, "v": v,
              "sicherheiten": {"S_F1": SF1, "S_F2": SF2, "S_H1": SH1, "S_H2": SH2},
              "erf": {"S_F1": SF_erf, "S_F2": SF_erf, "S_H1": SH_erf, "S_H2": SH_erf}}
    return r


# ---------------------------------------------------------------------------
# Pneumatik- und Hydraulikzylinder (doppeltwirkend)
# ---------------------------------------------------------------------------

# Kolben-Ø -> Kolbenstangen-Ø in mm
# Pneumatik: ISO 6432 (Ø 8 … 25) und ISO 15552 (Ø 32 … 320)
PNEUMATIK_BAUGROESSEN = {
    8: 4, 10: 4, 12: 6, 16: 6, 20: 8, 25: 10, 32: 12, 40: 16, 50: 20, 63: 20, 80: 25,
    100: 25, 125: 32, 160: 40, 200: 40, 250: 50, 320: 63,
}
# Hydraulik: Kolben-Ø nach ISO 3320, typische Kolbenstange (Flächenverhältnis φ ≈ 1,4 … 1,6)
HYDRAULIK_BAUGROESSEN = {
    25: 12, 32: 18, 40: 22, 50: 28, 63: 36, 80: 45, 100: 56, 125: 70, 140: 80, 160: 90,
    180: 100, 200: 110, 220: 125, 250: 140, 280: 160, 320: 180,
}
# Baureihen: Kolben-Ø -> Kolbenstangen-Ø. Die Normreihen legen Kolben und Stange fest, die
# genannten Hersteller-Baureihen sind danach gebaut. Werte ohne Norm sind Richtwerte.
EIGENE_ABMESSUNGEN = "Eigene Abmessungen eingeben"
PNEUMATIK_BAUREIHEN = {
    "Festo DSBC · SMC CP96/C96 (ISO 15552)": {
        32: 12, 40: 16, 50: 20, 63: 20, 80: 25, 100: 25, 125: 32, 160: 40, 200: 40, 250: 50, 320: 63},
    "Festo ADN · SMC C55 (ISO 21287, kompakt)": {
        20: 10, 25: 10, 32: 12, 40: 12, 50: 16, 63: 16, 80: 20, 100: 25},
    "Festo DSNU · SMC C85 (ISO 6432, rund)": {8: 4, 10: 4, 12: 6, 16: 6, 20: 8, 25: 10},
    "SMC CQ2 (kompakt, dickere Stange – Richtwerte)": {
        12: 6, 16: 8, 20: 10, 25: 12, 32: 16, 40: 16, 50: 20, 63: 20, 80: 25, 100: 30},
    EIGENE_ABMESSUNGEN: {},
}
HYDRAULIK_BAUREIHEN = {
    "Rexroth CDT3 · Parker HMI (ISO 6020-2, Stange klein)": {
        25: 12, 32: 14, 40: 18, 50: 22, 63: 28, 80: 36, 100: 45, 125: 56, 160: 70, 200: 90},
    "Rexroth CDT3 · Parker HMI (ISO 6020-2, Stange groß)": {
        25: 18, 32: 22, 40: 28, 50: 36, 63: 45, 80: 56, 100: 70, 125: 90, 160: 110, 200: 140},
    "ISO 3320 typisch (φ ≈ 1,4 … 1,6 – Richtwerte)": HYDRAULIK_BAUGROESSEN,
    EIGENE_ABMESSUNGEN: {},
}
# Referenz für die Übersicht bei eigenen Abmessungen
_REFERENZ = {False: "Festo DSBC · SMC CP96/C96 (ISO 15552)",
             True: "Rexroth CDT3 · Parker HMI (ISO 6020-2, Stange klein)"}


def baureihen(medium: str) -> dict:
    return HYDRAULIK_BAUREIHEN if medium.lower().startswith("hyd") else PNEUMATIK_BAUREIHEN


def groessen_texte(medium: str, baureihe: str):
    """Auswahltexte der Baugrößen einer Baureihe, z. B. „Ø 50 (Stange Ø 20)“."""
    return [groesse_text(D, d) for D, d in baureihen(medium).get(baureihe, {}).items()]


def alle_groessen_texte(medium: str):
    texte = []
    for reihe in baureihen(medium):
        for t in groessen_texte(medium, reihe):
            if t not in texte:
                texte.append(t)
    return texte


def groesse_text(D: int, d: int) -> str:
    return f"Ø {D} (Stange Ø {d})"


def groesse_lesen(text: str):
    """„Ø 50 (Stange Ø 20)“ → (50, 20)."""
    import re
    m = re.match(r"Ø\s*(\d+(?:[.,]\d+)?)\s*\(Stange Ø\s*(\d+(?:[.,]\d+)?)\)", text or "")
    if not m:
        raise ValueError("Bitte eine Baugröße wählen.")
    return float(m.group(1).replace(",", ".")), float(m.group(2).replace(",", "."))


RICHTUNGEN = ["Ausfahren (Druckkraft)", "Einfahren (Zugkraft)"]
P_ATM = 1.013  # bar


def baugroesse_text(D: int, d: int) -> str:
    return f"Ø {D} / Kolbenstange Ø {d}"


def _zylinderkraft(p_bar, D, d, eta):
    AK = math.pi * D ** 2 / 4
    AR = math.pi * (D ** 2 - d ** 2) / 4
    return AK, AR, 0.1 * p_bar * AK * eta, 0.1 * p_bar * AR * eta


def zylinder(medium: str, p_bar: float, D: float, d: float, hub: float, F_erf: float, richtung: str,
             eta: float, S_erf: float = 1.2, spiele_min: float = 10.0, Q_lmin: float = 20.0,
             baureihe: Optional[str] = None) -> Rechnung:
    """Doppeltwirkender Pneumatik- oder Hydraulikzylinder.

    p in bar (Überdruck), Durchmesser und Hub in mm, Kräfte in N, η = Wirkungsgrad (Reibung).
    Pneumatik: spiele_min = Doppelhübe pro Minute (Luftverbrauch).
    Hydraulik: Q_lmin = Förderstrom in l/min (Geschwindigkeiten, Leistung).
    """
    hydraulik = medium.lower().startswith("hyd")
    if d >= D:
        raise ValueError("Kolbenstange muss kleiner als der Kolben sein.")
    if not 0 < eta <= 1:
        raise ValueError("Wirkungsgrad η muss zwischen 0 und 1 liegen.")
    if p_bar <= 0:
        raise ValueError("Der Druck muss größer als 0 sein.")
    aus = richtung == RICHTUNGEN[0]
    r = Rechnung(f"{'Hydraulik' if hydraulik else 'Pneumatik'}zylinder – Ø {D:g}")
    if baureihe:
        r.eingabe("Baureihe", "", baureihe)
    r.eingabe("Betriebsdruck (Überdruck)", "p", p_bar, "bar")
    r.eingabe("Kolbendurchmesser", "D", D, "mm")
    r.eingabe("Kolbenstangendurchmesser", "d", d, "mm")
    r.eingabe("Hub", "h", hub, "mm")
    r.eingabe("erforderliche Kraft", "F_erf", F_erf, "N")
    r.eingabe("Kraftrichtung", "", richtung)
    r.eingabe("Wirkungsgrad (Reibung)", "η", eta)
    r.eingabe("Sicherheitszuschlag", "S", S_erf)
    if hydraulik:
        r.eingabe("Förderstrom der Pumpe", "Q", Q_lmin, "l/min")
    else:
        r.eingabe("Doppelhübe pro Minute", "n", spiele_min, "1/min")

    AK = r.schritt("Kolbenfläche", r"A_K = \frac{\pi\,D^2}{4}", "A_K", math.pi * D ** 2 / 4, "mm²",
                   f"A_K = π · {fmt(D)}² / 4")
    AR = r.schritt("Kolbenringfläche (Stangenseite)", r"A_R = \frac{\pi\,(D^2 - d^2)}{4}", "A_R",
                   math.pi * (D ** 2 - d ** 2) / 4, "mm²", f"A_R = π · ({fmt(D)}² − {fmt(d)}²) / 4")
    r.schritt("Flächenverhältnis", r"\varphi = \frac{A_K}{A_R}", r"\varphi", AK / AR, "")
    p = r.schritt("Druck in N/mm²", r"p = \frac{p_{bar}}{10}", "p_Nmm", p_bar / 10, "N/mm²",
                  "1 bar = 0,1 N/mm²")
    F_aus = r.schritt("Kraft beim Ausfahren (Druckkraft)", r"F_{aus} = p\,A_K\,\eta", "F_aus",
                      p * AK * eta, "N", f"F_aus = {fmt(p)} · {fmt(AK)} · {fmt(eta)}")
    F_ein = r.schritt("Kraft beim Einfahren (Zugkraft)", r"F_{ein} = p\,A_R\,\eta", "F_ein",
                      p * AR * eta, "N", f"F_ein = {fmt(p)} · {fmt(AR)} · {fmt(eta)}")
    F1 = F_aus if aus else F_ein
    sym = "F_{aus}" if aus else "F_{ein}"
    n_roh = S_erf * F_erf / F1
    n = r.schritt("benötigte Anzahl Zylinder", rf"n = \left\lceil \frac{{S\,F_{{erf}}}}{{{sym}}} \right\rceil",
                  "n", max(1, math.ceil(n_roh - 1e-9)), "Stück",
                  f"n = ⌈{fmt(S_erf)} · {fmt(F_erf)} / {fmt(F1)}⌉ = ⌈{fmt(n_roh)}⌉")
    Fges = r.schritt("Gesamtkraft aller Zylinder", rf"F_{{ges}} = n\,{sym}", "F_ges", n * F1, "N")
    r.schritt("Auslastung", r"\eta_{last} = \frac{F_{erf}}{F_{ges}}", "Auslastung",
              F_erf / Fges * 100, "%")
    r.schritt("erforderlicher Druck (mit n Zylindern)",
              rf"p_{{erf}} = \frac{{S\,F_{{erf}}}}{{n\,A\,\eta}} \cdot 10", "p_erf",
              S_erf * F_erf / (n * (AK if aus else AR) * eta) * 10, "bar")

    plot = {"typ": "zylinder", "hydraulik": hydraulik, "D": D, "d": d, "hub": hub, "p": p_bar,
            "F_aus": F_aus, "F_ein": F_ein, "F_erf": F_erf, "S": S_erf, "n": n, "aus": aus}
    if hydraulik:
        Q = Q_lmin * 1e6 / 60   # mm³/s
        v_aus = r.schritt("Ausfahrgeschwindigkeit", r"v_{aus} = \frac{Q}{n\,A_K}", "v_aus",
                          Q / (n * AK) / 1000, "m/s", f"Q = {fmt(Q_lmin)} l/min auf {n} Zylinder verteilt")
        v_ein = r.schritt("Einfahrgeschwindigkeit", r"v_{ein} = \frac{Q}{n\,A_R}", "v_ein",
                          Q / (n * AR) / 1000, "m/s")
        t_aus = r.schritt("Ausfahrzeit", r"t_{aus} = \frac{h}{v_{aus}}", "t_aus", hub / (v_aus * 1000), "s")
        t_ein = r.schritt("Einfahrzeit", r"t_{ein} = \frac{h}{v_{ein}}", "t_ein", hub / (v_ein * 1000), "s")
        r.schritt("hydraulische Leistung", r"P = \frac{p_{bar}\,Q}{600}", "P", p_bar * Q_lmin / 600, "kW",
                  f"P = {fmt(p_bar)} bar · {fmt(Q_lmin)} l/min / 600")
        r.schritt("Ölvolumen je Doppelhub (alle Zylinder)", r"V = n\,(A_K + A_R)\,h", "V_oel",
                  n * (AK + AR) * hub / 1e6, "l")
        plot.update({"v_aus": v_aus, "v_ein": v_ein, "t_aus": t_aus, "t_ein": t_ein})
        if p_bar > 350:
            r.hinweise.append("Druck über 350 bar: nur mit dafür ausgelegten Komponenten (Hochdruckhydraulik).")
        if v_aus > 0.5:
            r.hinweise.append(f"Ausfahrgeschwindigkeit {fmt(v_aus)} m/s > 0,5 m/s: Endlagendämpfung prüfen.")
        r.hinweise.append("Bei langem Hub und Druckkraft die Kolbenstange auf Knickung nachweisen "
                          "(Seite „Knickung“, Rund-Querschnitt mit d, Werkstoff z. B. C45E).")
    else:
        V = r.schritt("Luftverbrauch je Doppelhub und Zylinder",
                      r"V = (A_K + A_R)\,h\,\frac{p + p_{atm}}{p_{atm}}", "V_dh",
                      (AK + AR) * hub * (p_bar + P_ATM) / P_ATM / 1e6, "Nl",
                      f"V = ({fmt(AK)} + {fmt(AR)}) · {fmt(hub)} · ({fmt(p_bar)} + 1,013) / 1,013 (Normliter)")
        r.schritt("Luftverbrauch gesamt", r"\dot V = n\,V\,n_{DH}", "V_min", n * V * spiele_min, "Nl/min",
                  f"{n} Zylinder · {fmt(V)} Nl · {fmt(spiele_min)} Doppelhübe/min")
        plot.update({"spiele": spiele_min})
        if p_bar > 10:
            r.hinweise.append("Pneumatik arbeitet üblicherweise mit 4 … 8 bar, Standardzylinder bis ca. 10 bar.")
        r.hinweise.append("Für gleichmäßige, schnelle Bewegungen Pneumatikzylinder nur bis ca. 70 % "
                          "auslasten (Sicherheitszuschlag S ≈ 1,4).")

    r.nachweis(f"Kraftnachweis ({'Ausfahren' if aus else 'Einfahren'})", Fges / F_erf if F_erf else float("inf"),
               S_erf, rf"S = \frac{{n\,{sym}}}{{F_{{erf}}}}", f"S = {n} · {fmt(F1)} / {fmt(F_erf)}")
    if n > 4:
        r.hinweise.append(f"{n} Zylinder nötig: eine größere Baugröße oder ein höherer Druck ist meist günstiger "
                          "(siehe Übersicht).")
    if aus is False:
        r.hinweise.append("Zugkraft wirkt auf die kleinere Ringfläche – Einfahren ist schwächer als Ausfahren.")

    # Übersicht über die Baugrößen der Baureihe beim gleichen Druck
    reihen = HYDRAULIK_BAUREIHEN if hydraulik else PNEUMATIK_BAUREIHEN
    reihe = baureihe if baureihe in reihen and reihen[baureihe] else _REFERENZ[hydraulik]
    tabelle = dict(reihen[reihe])
    if D not in tabelle:   # eigene Abmessungen: zur Einordnung mit aufnehmen
        tabelle[D] = d
        tabelle = dict(sorted(tabelle.items()))
    zeilen, groessen = [], []
    for Di, di in tabelle.items():
        _, _, fa, fe = _zylinderkraft(p_bar, Di, di, eta)
        fi = fa if aus else fe
        ni = max(1, math.ceil(S_erf * F_erf / fi - 1e-9))
        zeilen.append([f"Ø {Di:g}", f"Ø {di:g}", fmt(round(fa)), fmt(round(fe)), str(ni)])
        groessen.append({"D": Di, "d": di, "F_aus": fa, "F_ein": fe, "n": ni})
    markiert = list(tabelle).index(D) if D in tabelle else None
    r.tabelle = {"titel": f"Kräfte je Baugröße bei {fmt(p_bar)} bar – {reihe.split(' (')[0]}"
                          f" (Anzahl für {fmt(F_erf)} N {'Druck' if aus else 'Zug'}, S = {fmt(S_erf)})",
                 "spalten": ["Kolben", "Stange", "F aus [N]", "F ein [N]", "Anzahl"],
                 "zeilen": zeilen, "markiert": markiert}
    plot["groessen"] = groessen
    plot["klickbar"] = bool(baureihe and reihen.get(baureihe))
    r.plot = plot
    # Wichtigste Ergebnisse als Kacheln, Rechenweg zunächst eingeklappt
    r.kennwerte = [("Kraft Ausfahren", f"{fmt(round(F_aus))} N"), ("Kraft Einfahren", f"{fmt(round(F_ein))} N"),
                   ("benötigte Zylinder", f"{n} Stück")]
    if hydraulik:
        r.kennwerte.append(("Geschwindigkeit aus / ein", f"{fmt(plot['v_aus'])} / {fmt(plot['v_ein'])} m/s"))
    else:
        r.kennwerte.append(("Luftverbrauch", f"{fmt(r.wert('V_min'))} Nl/min"))
    r.rechenweg_zu = True
    r.export_auswahl = True
    return r


# ---------------------------------------------------------------------------
# Einheiten umrechnen: Kraft / Gewicht und Druck
# ---------------------------------------------------------------------------

G_NORM = 9.80665
# Weitere Größen: Einheit → Faktor zur Basiseinheit (erste Einheit mit Faktor 1), dazu Standardeinheit und
# die Einheiten, die als Kacheln oben gezeigt werden.
EINHEITEN = {
    "Länge": ({"mm (Millimeter)": 1e-3, "µm (Mikrometer)": 1e-6, "cm (Zentimeter)": 1e-2, "dm (Dezimeter)": 0.1,
               "m (Meter)": 1.0, "km (Kilometer)": 1e3, "in (Zoll)": 0.0254, "ft (Fuß)": 0.3048, "yd (Yard)": 0.9144,
               "mi (Meile)": 1609.344, "sm (Seemeile)": 1852.0, "mil / thou (1/1000 Zoll)": 2.54e-5},
              "m", "mm (Millimeter)", ["mm (Millimeter)", "m (Meter)", "in (Zoll)", "ft (Fuß)"]),
    "Fläche": ({"mm²": 1e-6, "cm²": 1e-4, "dm²": 1e-2, "m²": 1.0, "ha (Hektar)": 1e4, "km²": 1e6,
                "in² (Quadratzoll)": 6.4516e-4, "ft² (Quadratfuß)": 0.09290304},
               "m²", "mm²", ["mm²", "cm²", "m²", "in² (Quadratzoll)"]),
    "Volumen": ({"l (Liter = dm³)": 1e-3, "ml (Milliliter = cm³)": 1e-6, "mm³": 1e-9, "m³": 1.0,
                 "in³ (Kubikzoll)": 1.6387064e-5, "ft³ (Kubikfuß)": 0.028316846592,
                 "gal (US-Gallone)": 3.785411784e-3, "gal (UK-Gallone)": 4.54609e-3},
                "m³", "l (Liter = dm³)", ["l (Liter = dm³)", "ml (Milliliter = cm³)", "m³", "gal (US-Gallone)"]),
    "Masse": ({"kg (Kilogramm)": 1.0, "mg (Milligramm)": 1e-6, "g (Gramm)": 1e-3, "t (Tonne)": 1e3,
               "lb (Pfund)": 0.45359237, "oz (Unze)": 0.028349523125},
              "kg", "kg (Kilogramm)", ["g (Gramm)", "kg (Kilogramm)", "t (Tonne)", "lb (Pfund)"]),
    "Zeit": ({"s (Sekunde)": 1.0, "ms (Millisekunde)": 1e-3, "min (Minute)": 60.0, "h (Stunde)": 3600.0,
              "d (Tag)": 86400.0, "Woche": 604800.0, "Jahr (365 Tage)": 31536000.0},
             "s", "h (Stunde)", ["s (Sekunde)", "min (Minute)", "h (Stunde)", "d (Tag)"]),
    "Geschwindigkeit": ({"m/s": 1.0, "mm/s": 1e-3, "m/min": 1 / 60, "km/h": 1 / 3.6, "mph (Meilen/h)": 0.44704,
                         "ft/min": 0.00508, "ft/s": 0.3048, "kn (Knoten)": 1852 / 3600},
                        "m/s", "m/min", ["m/s", "m/min", "mm/s", "km/h"]),
    "Beschleunigung": ({"m/s²": 1.0, "mm/s²": 1e-3, "g (Erdbeschleunigung)": G_NORM, "ft/s²": 0.3048},
                       "m/s²", "m/s²", ["m/s²", "mm/s²", "g (Erdbeschleunigung)"]),
    "Drehzahl / Frequenz": ({"1/min (U/min)": 1 / 60, "1/s (U/s)": 1.0, "Hz (Hertz)": 1.0,
                             "rad/s (Winkelgeschwindigkeit ω)": 1 / (2 * math.pi), "°/s": 1 / 360},
                            "1/s", "1/min (U/min)", ["1/min (U/min)", "1/s (U/s)", "rad/s (Winkelgeschwindigkeit ω)"]),
    "Drehmoment": ({"N·m": 1.0, "N·mm": 1e-3, "N·cm": 1e-2, "kN·m": 1e3, "kp·m": G_NORM,
                    "lbf·ft": 1.3558179483314, "lbf·in": 0.1129848290276},
                   "N·m", "N·m", ["N·m", "N·mm", "kN·m", "lbf·ft"]),
    "Leistung": ({"W (Watt)": 1.0, "kW (Kilowatt)": 1e3, "MW (Megawatt)": 1e6, "PS": 735.49875,
                  "hp (mechanisch)": 745.69987158227, "kcal/h": 1.163, "BTU/h": 0.29307107017, "N·m/s": 1.0},
                 "W", "kW (Kilowatt)", ["W (Watt)", "kW (Kilowatt)", "PS", "hp (mechanisch)"]),
    "Energie / Arbeit": ({"J (Joule = N·m = W·s)": 1.0, "kJ": 1e3, "MJ": 1e6, "Wh": 3600.0, "kWh": 3.6e6,
                          "cal": 4.1868, "kcal": 4186.8, "BTU": 1055.05585262, "kp·m": G_NORM},
                         "J", "kWh", ["J (Joule = N·m = W·s)", "kJ", "Wh", "kWh"]),
    "Temperatur": ({"°C (Celsius)": None, "K (Kelvin)": None, "°F (Fahrenheit)": None},
                   "K", "°C (Celsius)", ["°C (Celsius)", "K (Kelvin)", "°F (Fahrenheit)"]),
    "Winkel": ({"° (Grad)": math.pi / 180, "rad (Radiant)": 1.0, "gon (Neugrad)": math.pi / 200,
                "′ (Winkelminute)": math.pi / 10800, "″ (Winkelsekunde)": math.pi / 648000,
                "Umdrehung (360°)": 2 * math.pi},
               "rad", "° (Grad)", ["° (Grad)", "rad (Radiant)", "gon (Neugrad)"]),
    "Volumenstrom": ({"l/min": 1 / 60000, "l/s": 1e-3, "l/h": 1 / 3.6e6, "m³/h": 1 / 3600, "m³/s": 1.0,
                      "m³/min": 1 / 60, "cm³/s": 1e-6, "gal/min (US)": 3.785411784e-3 / 60},
                     "m³/s", "l/min", ["l/min", "l/s", "m³/h", "gal/min (US)"]),
    "Dichte": ({"kg/m³": 1.0, "g/cm³": 1e3, "kg/dm³": 1e3, "t/m³": 1e3, "g/l": 1.0,
                "lb/in³": 27679.904710191, "lb/ft³": 16.018463373960},
               "kg/m³", "g/cm³", ["kg/m³", "g/cm³", "lb/ft³"]),
    "Viskosität (kinematisch)": ({"mm²/s (= cSt)": 1e-6, "m²/s": 1.0, "St (Stokes)": 1e-4, "cm²/s": 1e-4},
                                 "m²/s", "mm²/s (= cSt)", ["mm²/s (= cSt)", "m²/s", "St (Stokes)"]),
    "Viskosität (dynamisch)": ({"Pa·s": 1.0, "mPa·s (= cP)": 1e-3, "P (Poise)": 0.1, "N·s/m²": 1.0},
                               "Pa·s", "mPa·s (= cP)", ["Pa·s", "mPa·s (= cP)", "P (Poise)"]),
    "Flächenträgheitsmoment": ({"mm⁴": 1.0, "cm⁴": 1e4, "m⁴": 1e12, "in⁴": 416231.4256},
                               "mm⁴", "cm⁴", ["mm⁴", "cm⁴", "m⁴", "in⁴"]),
}
UMRECHNUNG_ARTEN = ["Kraft / Gewicht", "Druck"] + list(EINHEITEN)
# Kraft- und Masseneinheiten: (Bezeichnung, ist Masse?, Faktor in N bzw. kg)
KRAFT_EINHEITEN = {
    "N (Newton)": (False, 1.0), "kN (Kilonewton)": (False, 1e3), "MN (Meganewton)": (False, 1e6),
    "daN (Dekanewton)": (False, 10.0), "kp (Kilopond)": (False, G_NORM), "lbf (Pound-force)": (False, 4.4482216152605),
    "kg (Kilogramm)": (True, 1.0), "g (Gramm)": (True, 1e-3), "t (Tonne)": (True, 1e3),
    "lb (Pfund, Masse)": (True, 0.45359237),
}
# Druckeinheiten: Faktor in Pa
DRUCK_EINHEITEN = {
    "bar": 1e5, "mbar": 100.0, "Pa (Pascal)": 1.0, "kPa": 1e3, "MPa": 1e6, "N/mm²": 1e6,
    "psi": 6894.757293168, "at (kp/cm²)": 98066.5, "atm (physikalisch)": 101325.0,
}


def _kurz(einheit: str) -> str:
    return einheit.split(" (")[0]


def _temperatur_in_k(wert: float, einheit: str) -> float:
    if einheit.startswith("K"):
        return wert
    if einheit.startswith("°F"):
        return (wert - 32) * 5 / 9 + 273.15
    return wert + 273.15


def _k_in_temperatur(k: float, einheit: str) -> float:
    if einheit.startswith("K"):
        return k
    if einheit.startswith("°F"):
        return (k - 273.15) * 9 / 5 + 32
    return k - 273.15


def _umrechnung_allgemein(r: Rechnung, art: str, wert: float, einheit: str):
    tabelle, basis, _, kacheln = EINHEITEN[art]
    if einheit not in tabelle:
        einheit = EINHEITEN[art][2]
    r.eingabe("Wert", "", wert, _kurz(einheit))
    if art == "Temperatur":
        if einheit.startswith("°F"):
            K = r.schritt("Temperatur in Kelvin", r"T = (\vartheta_F - 32) \cdot \frac{5}{9} + 273{,}15", "T", _temperatur_in_k(wert, einheit), "K")
        elif einheit.startswith("°C"):
            K = r.schritt("Temperatur in Kelvin", r"T = \vartheta + 273{,}15", "T", _temperatur_in_k(wert, einheit), "K")
        else:
            K = wert
        if K < -1e-9:
            raise ValueError("Die Temperatur liegt unter dem absoluten Nullpunkt (0 K = −273,15 °C).")
        r.schritt("Temperatur in °C", r"\vartheta = T - 273{,}15", "t_C", K - 273.15, "°C")
        r.schritt("Temperatur in °F", r"\vartheta_F = \vartheta \cdot \frac{9}{5} + 32", "t_F", (K - 273.15) * 9 / 5 + 32, "°F")
        umrechnen = lambda e: _k_in_temperatur(K, e)
        r.hinweise.append("Temperaturdifferenzen: 1 K = 1 °C, 1 °F = 5/9 K. Der Nullpunkt der Kelvin-Skala ist "
                          "−273,15 °C (absoluter Nullpunkt).")
    else:
        f = tabelle[einheit]
        si = r.schritt(f"Wert in der Basiseinheit {basis}", r"x_{SI} = x \cdot f", "x_SI", wert * f, basis,
                       f"{fmt(wert)} {_kurz(einheit)} · {fmt(f)}")
        umrechnen = lambda e: si / tabelle[e]
    r.tabelle = {"titel": "Alle Einheiten", "spalten": ["Einheit", "Wert"],
                 "zeilen": [[e, fmt(umrechnen(e), 6)] for e in tabelle], "markiert": list(tabelle).index(einheit)}
    lang = lambda e: e.split(" (", 1)[1].rstrip(")") if " (" in e else art
    r.kennwerte = [(lang(e), f"{fmt(umrechnen(e), 6)} {_kurz(e)}") for e in kacheln if e != einheit][:3]
    r.kennwerte.insert(0, ("Eingabe", f"{fmt(wert, 6)} {_kurz(einheit)}"))
    hinweise = {
        "Drehzahl / Frequenz": "ω = 2·π·n: 1 U/min = 2·π/60 rad/s ≈ 0,1047 rad/s. Hz und 1/s sind gleichwertig.",
        "Leistung": "1 PS = 735,49875 W (metrisch), 1 hp = 745,7 W (mechanisch, angloamerikanisch). P = M · ω.",
        "Energie / Arbeit": "1 kWh = 3,6 MJ. 1 J = 1 N·m = 1 W·s.",
        "Drehmoment": "1 N·m = 1000 N·mm. M = F · r (Kraft mal Hebelarm).",
        "Volumen": "1 l = 1 dm³ = 1000 cm³, 1 m³ = 1000 l.",
        "Volumenstrom": "1 m³/h = 16,67 l/min. Q = v · A (Geschwindigkeit mal Querschnitt).",
        "Viskosität (kinematisch)": "ν = η / ρ. Hydrauliköl ISO VG 46 hat bei 40 °C etwa 46 mm²/s.",
        "Viskosität (dynamisch)": "η = ν · ρ. Wasser bei 20 °C: ca. 1 mPa·s.",
        "Länge": "1 Zoll (in) = 25,4 mm, 1 ft = 12 in = 304,8 mm.",
        "Winkel": "Vollkreis = 360° = 2·π rad = 400 gon.",
        "Dichte": "1 g/cm³ = 1 kg/dm³ = 1000 kg/m³. Stahl ca. 7,85 g/cm³.",
    }
    if art in hinweise:
        r.hinweise.append(hinweise[art])


def umrechnung(art: str, wert: float, einheit_kraft: str, einheit_druck: str, g: float = 9.81,
               einheit: str = "") -> Rechnung:
    """Einheiten umrechnen: Kraft ↔ Gewicht (Masse), Druck und viele weitere Größen (siehe EINHEITEN)."""
    r = Rechnung(f"Umrechnung – {art}")
    if art == UMRECHNUNG_ARTEN[0]:
        masse, faktor = KRAFT_EINHEITEN[einheit_kraft]
        r.eingabe("Wert", "", wert, einheit_kraft.split(" ")[0])
        r.eingabe("Erdbeschleunigung", "g", g, "m/s²")
        if masse:
            m = r.schritt("Masse in kg", r"m = m_{ein} \cdot f", "m", wert * faktor, "kg",
                          f"m = {fmt(wert)} {einheit_kraft.split(' ')[0]} · {fmt(faktor)}")
            F = r.schritt("Gewichtskraft", r"F_G = m \cdot g", "F_G", m * g, "N", f"F = {fmt(m)} kg · {fmt(g)} m/s²")
        else:
            F = r.schritt("Kraft in N", r"F = F_{ein} \cdot f", "F", wert * faktor, "N",
                          f"F = {fmt(wert)} {einheit_kraft.split(' ')[0]} · {fmt(faktor)}")
            m = r.schritt("entsprechende Masse", r"m = \frac{F}{g}", "m", F / g, "kg", f"m = {fmt(F)} N / {fmt(g)} m/s²")
        zeilen = []
        for name, (ist_masse, f) in KRAFT_EINHEITEN.items():
            v = m / f if ist_masse else F / f
            zeilen.append([name, fmt(v), "Masse" if ist_masse else "Kraft"])
        r.tabelle = {"titel": f"Alle Einheiten (Gewichtskraft mit g = {fmt(g)} m/s²)",
                     "spalten": ["Einheit", "Wert", "Art"], "zeilen": zeilen,
                     "markiert": list(KRAFT_EINHEITEN).index(einheit_kraft)}
        r.kennwerte = [("Kraft", f"{fmt(F)} N"), ("Kraft", f"{fmt(F / 1e3)} kN"), ("Masse", f"{fmt(m)} kg"),
                       ("Masse", f"{fmt(m / 1e3)} t")]
        r.hinweise.append("Masse (kg) und Gewichtskraft (N) hängen über F = m · g zusammen. Normfallbeschleunigung "
                          "g = 9,80665 m/s²; in der Praxis wird oft mit 9,81 m/s² gerechnet. 1 kp = 9,80665 N.")
    elif art in EINHEITEN:
        _umrechnung_allgemein(r, art, wert, einheit or EINHEITEN[art][2])
    else:
        faktor = DRUCK_EINHEITEN[einheit_druck]
        r.eingabe("Wert", "", wert, einheit_druck.split(" ")[0])
        pa = r.schritt("Druck in Pascal", r"p = p_{ein} \cdot f", "p_Pa", wert * faktor, "Pa",
                       f"p = {fmt(wert)} {einheit_druck.split(' ')[0]} · {fmt(faktor)}")
        r.schritt("Druck in bar", r"p_{bar} = \frac{p}{10^5}", "p_bar", pa / 1e5, "bar")
        r.schritt("Druck in N/mm²", r"p_{N/mm^2} = \frac{p}{10^6}", "p_N", pa / 1e6, "N/mm²")
        zeilen = [[name, fmt(pa / f)] for name, f in DRUCK_EINHEITEN.items()]
        r.tabelle = {"titel": "Alle Einheiten", "spalten": ["Einheit", "Wert"], "zeilen": zeilen,
                     "markiert": list(DRUCK_EINHEITEN).index(einheit_druck)}
        r.kennwerte = [("Druck", f"{fmt(pa / 1e5)} bar"), ("Druck", f"{fmt(pa / 1e6)} MPa = N/mm²"),
                       ("Druck", f"{fmt(pa / DRUCK_EINHEITEN['psi'])} psi")]
        r.hinweise.append("1 bar = 0,1 MPa = 0,1 N/mm² = 10⁵ Pa. Pneumatik- und Hydraulikdrücke sind meist "
                          "Überdrücke (gegenüber der Umgebung).")
    return r


# ---------------------------------------------------------------------------
# Querschnittswerte und allgemeiner Sicherheitsnachweis
# ---------------------------------------------------------------------------

def querschnittswerte(profil: str, masse: Dict[str, float]) -> Rechnung:
    q = profil_berechnen(profil, masse)
    r = Rechnung(f"Querschnittswerte – {profil}")
    for k, v in q.masse.items():
        r.eingabe(f"Maß {k}", k, v, "mm")
    f = PROFIL_FORMELN[profil]
    r.schritt("Fläche", f["A"], "A", q.A, "mm²")
    r.schritt("Flächenträgheitsmoment um y", f["Iy"], "I_y", q.Iy, "mm⁴")
    r.schritt("Flächenträgheitsmoment um z", f.get("Iz", f["Iy"]), "I_z", q.Iz, "mm⁴")
    r.schritt("Widerstandsmoment um y", f["Wy"], "W_y", q.Wy, "mm³")
    r.schritt("Widerstandsmoment um z", r"W_z = \frac{I_z}{e_{z,max}}", "W_z", q.Wz, "mm³")
    r.schritt("Trägheitsradius (min.)", r"i_{min} = \sqrt{\frac{I_{min}}{A}}", "i_min", q.i_min, "mm")
    if q.Ip:
        r.schritt("polares Flächenträgheitsmoment", f["Ip"], "I_p", q.Ip, "mm⁴")
        r.schritt("Torsionswiderstandsmoment", f["Wt"], "W_t", q.Wt, "mm³")
    if profil == "U-Profil":
        r.schritt("Schwerpunktabstand vom Steg", r"e = \frac{\sum A_i\,x_i}{A}", "e", q.ez, "mm")
    r.plot = {"typ": "querschnitt", "umriss": q.umriss, "titel": q.bezeichnung()}
    r.kennwerte = [("Fläche A", f"{fmt(q.A)} mm²"), ("I_y / I_z", f"{fmt(q.Iy)} / {fmt(q.Iz)} mm⁴"),
                   ("W_y / W_z", f"{fmt(q.Wy)} / {fmt(q.Wz)} mm³")]
    return r


GRENZEN = ["Streckgrenze Re (Fließen)", "Zugfestigkeit Rm (Bruch)"]


def sicherheitsnachweis(sigma: float, grenze: str, w: Werkstoff, S_erf: float) -> Rechnung:
    r = Rechnung("Sicherheitsnachweis")
    r.eingabe("vorhandene Spannung", "σ_vorh", sigma, "N/mm²")
    r.eingabe("Werkstoff", "", w.name)
    r.eingabe("Grenzspannung", "", grenze)
    r.eingabe("erforderliche Sicherheit", "S_erf", S_erf)
    g = w.Re if grenze == GRENZEN[0] else w.Rm
    sym = "R_e" if grenze == GRENZEN[0] else "R_m"
    r.schritt("Grenzspannung", rf"\sigma_{{grenz}} = {sym}", r"\sigma_grenz", g, "N/mm²")
    r.schritt("zulässige Spannung", r"\sigma_{zul} = \frac{\sigma_{grenz}}{S_{erf}}", r"\sigma_zul",
              g / S_erf, "N/mm²")
    r.schritt("Auslastung", r"\eta = \frac{\sigma_{vorh}}{\sigma_{zul}}", r"\eta",
              abs(sigma) / (g / S_erf) * 100, "%")
    S = g / abs(sigma) if sigma else float("inf")
    r.nachweis("Sicherheit", S, S_erf, r"S = \frac{\sigma_{grenz}}{\sigma_{vorh}}",
               f"S = {fmt(g)} / {fmt(abs(sigma))}")
    r.hinweise.append("Übliche Sicherheiten: gegen Fließen 1,2–2,0; gegen Bruch 2,0–4,0; "
                      "gegen Knicken 3–5 (Euler) bzw. 2–4 (Tetmajer).")
    r.plot = {"typ": "balken", "titel": "Spannungsvergleich",
              "werte": {"σ_vorh": abs(sigma), "σ_zul": g / S_erf, "σ_grenz": g}, "einheit": "N/mm²",
              "grenze": g / S_erf}
    return r
