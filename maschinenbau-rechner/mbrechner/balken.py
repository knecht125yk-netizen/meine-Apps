"""Balkenbiegung nach Euler-Bernoulli: sechs Lagerungen, 40 Standardlastfälle, Eigengewicht.

Gelöst wird allgemein (auch statisch unbestimmt): Biegemoment aus den Lasten und den unbekannten
Auflagerreaktionen, zweimal integriert (E·I·w'' = −M); die Randbedingungen an den Lagern
(Gelenk: w = 0, Einspannung: w = 0 und w' = 0) und das Gleichgewicht liefern die Reaktionen.

Vorzeichen: Durchbiegung w nach unten positiv, Biegemoment M positiv bei Zug unten,
Querkraft Q positiv als Summe der nach oben wirkenden Kräfte links vom Schnitt.
Einheiten intern: N, mm, N·mm.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from .rechnung import Rechnung, fmt

G = 9.81

# ---------------------------------------------------------------------------
# Werkstoffe (Streckgrenze abhängig von der Erzeugnisdicke)
# ---------------------------------------------------------------------------

_STUFEN_BAUSTAHL = [16, 40, 63, 80, 100, 150, 200, 250]


@dataclass
class BalkenWerkstoff:
    name: str
    E: float
    dichte: float            # kg/m³
    stufen: List[float]      # Obergrenzen der Dickenstufen in mm (leer = eine Stufe)
    Re: List[float]          # Streckgrenze je Stufe in N/mm²
    norm: str = ""

    def streckgrenze(self, t: float) -> Tuple[float, str]:
        if not self.stufen:
            return self.Re[0], ""
        unten = 0
        for o, re in zip(self.stufen, self.Re):
            if t <= o:
                return re, (f"bis {fmt(o)} mm" if unten == 0 else f"über {fmt(unten)} bis {fmt(o)} mm")
            unten = o
        return self.Re[-1], f"über {fmt(self.stufen[-1])} mm (Wert der letzten Stufe – Datenblatt prüfen)"


BALKEN_WERKSTOFFE = [
    BalkenWerkstoff("S235JR (Baustahl)", 210000, 7850, _STUFEN_BAUSTAHL, [235, 225, 215, 215, 215, 195, 185, 175], "EN 10025-2"),
    BalkenWerkstoff("S355J2 (Baustahl)", 210000, 7850, _STUFEN_BAUSTAHL, [355, 345, 335, 325, 315, 295, 285, 275], "EN 10025-2"),
    BalkenWerkstoff("E295 (Maschinenbaustahl)", 210000, 7850, _STUFEN_BAUSTAHL, [295, 285, 275, 265, 255, 245, 235, 225], "EN 10025-2"),
    BalkenWerkstoff("C45+N (Vergütungsstahl, normalgeglüht)", 210000, 7850, [16, 100, 250], [340, 305, 275], "EN 10083-2"),
    BalkenWerkstoff("42CrMo4+QT (vergütet)", 210000, 7850, [16, 40, 100, 160, 250], [900, 750, 650, 550, 500], "EN 10083-3"),
    BalkenWerkstoff("X5CrNi18-10 (1.4301, nichtrostend)", 200000, 7900, [], [190], "EN 10088-3, Rp0,2"),
    BalkenWerkstoff("EN AW-6060 T66 (Aluminium)", 70000, 2700, [], [160], "EN 755-2, Rp0,2"),
    BalkenWerkstoff("EN AW-6082 T6 (Aluminium)", 70000, 2700, [], [250], "EN 755-2, Rp0,2"),
]
EIGENER_WERKSTOFF = "Eigene Werte"
WERKSTOFF_NAMEN = [w.name for w in BALKEN_WERKSTOFFE] + [EIGENER_WERKSTOFF]
_WERKSTOFF = {w.name: w for w in BALKEN_WERKSTOFFE}

SICHERHEITEN = {
    "1,2 – Lastannahme gesichert, geringe Schadensfolge": 1.2,
    "1,35 – Lastannahme gesichert, große Schadensfolge": 1.35,
    "1,5 – Standard: Last geschätzt oder große Schadensfolge": 1.5,
    "1,7 – Vordimensionierung, Querschnitt noch offen": 1.7,
    "2,0 – Personengefährdung, unsichere Lastannahme": 2.0,
}
SICHERHEIT_FREI = "Freier Wert"
SICHERHEIT_AUSWAHL = list(SICHERHEITEN) + [SICHERHEIT_FREI]

FZUL_AUTO = "automatisch: L/300, Kragträger L/150"
FZUL = {FZUL_AUTO: None, "L/150": 150, "L/200": 200, "L/300": 300, "L/500": 500, "L/1000": 1000}
FZUL_FREI = "L/k frei wählen"
FZUL_AUSWAHL = list(FZUL) + [FZUL_FREI]

# ---------------------------------------------------------------------------
# Querschnitte
# ---------------------------------------------------------------------------

QUERSCHNITTE = ["Rechteck", "Rundstab", "Rohr", "Rechteckrohr", "I-Profil (parametrisch)",
                "Normprofil (IPE, HEB, I, U, Hohlprofil)", "Direkteingabe I und W"]
NORMPROFIL = QUERSCHNITTE[5]
DIREKT = QUERSCHNITTE[6]
ACHSEN = ["starke Achse (hochkant)", "schwache Achse (flach)"]

def _profile_laden() -> Dict[str, Tuple[str, float, float, float, float, Optional[float]]]:
    """Normprofile: Name → (Reihe, A, Iy, Iz, h, b). Tabelle in balken_profile.py."""
    from .balken_profile import PROFILE
    out = {}
    for name, A, Iy, Iz, h, b in PROFILE:
        if name.startswith("IPE"):
            reihe = "IPE"
        elif name.startswith("HEB"):
            reihe = "HEB (IPB)"
        elif name.startswith("I "):
            reihe = "I (IPN)"
        elif name.startswith("U "):
            reihe = "U (UPN, U-Stahl)"
        elif "10210" in name:
            reihe = "Hohlprofil warmgefertigt (EN 10210)"
        else:
            reihe = "Hohlprofil kaltgefertigt (EN 10219)"
        out[name] = (reihe, A, Iy, Iz, h, b)
    return out


NORMPROFILE = _profile_laden()
NORMPROFIL_GRUPPEN: Dict[str, List[str]] = {}
for _n, _d in NORMPROFILE.items():
    NORMPROFIL_GRUPPEN.setdefault(_d[0], []).append(_n)


def _dicke_normprofil(name: str, h: float) -> float:
    """Maßgebende Erzeugnisdicke für die Streckgrenze (Flanschdicke bzw. Wanddicke)."""
    if "EN 102" in name:
        return float(name.split("x")[2].split(" ")[0].replace(",", "."))
    from .werkstatt import HEB, IPE
    try:
        g = int(name.split(" ")[1])
    except (IndexError, ValueError):
        g = None
    if name.startswith("IPE") and g in IPE:
        return IPE[g][3]
    if name.startswith("HEB") and g in HEB:
        return HEB[g][3]
    return max(4.5, 0.057 * h)   # I (IPN) und U: Flanschdicke ≈ 0,057·h


@dataclass
class BalkenQuerschnitt:
    art: str
    A: float          # mm² (0 = unbekannt)
    I: float          # mm⁴ um die Biegeachse
    W: float          # mm³
    h: float          # Höhe in Lastrichtung (0 = unbekannt)
    dicke: float      # maßgebende Erzeugnisdicke für R_e
    dicke_text: str
    beschreibung: str
    formeln: List[Tuple[str, str, str, float, str]]   # (Text, Formel, Symbol, Wert, Einheit)
    Iz: Optional[float] = None


def querschnitt(art: str, w: dict) -> BalkenQuerschnitt:
    """Querschnittswerte für die Biegung (um die horizontale Achse, Last senkrecht)."""
    pi = math.pi
    if art == "Rechteck":
        b, h = w["qb"], w["h"]
        if b <= 0 or h <= 0:
            raise ValueError("Breite und Höhe müssen größer als 0 sein.")
        A, I, Iz = b * h, b * h ** 3 / 12, h * b ** 3 / 12
        return BalkenQuerschnitt(art, A, I, b * h * h / 6, h, min(b, h), f"t = {fmt(min(b, h))} mm",
                                 f"Rechteck {fmt(b)} × {fmt(h)} mm",
                                 [("Fläche", r"A = b\,h", "A", A, "mm²"),
                                  ("Flächenträgheitsmoment", r"I_y = \frac{b\,h^3}{12}", "I_y", I, "mm⁴"),
                                  ("Widerstandsmoment", r"W_y = \frac{b\,h^2}{6}", "W_y", b * h * h / 6, "mm³")], Iz)
    if art == "Rundstab":
        d = w["d"]
        if d <= 0:
            raise ValueError("Der Durchmesser muss größer als 0 sein.")
        A, I = pi * d * d / 4, pi * d ** 4 / 64
        return BalkenQuerschnitt(art, A, I, pi * d ** 3 / 32, d, d, f"d = {fmt(d)} mm", f"Rundstab Ø{fmt(d)} mm",
                                 [("Fläche", r"A = \frac{\pi\,d^2}{4}", "A", A, "mm²"),
                                  ("Flächenträgheitsmoment", r"I_y = \frac{\pi\,d^4}{64}", "I_y", I, "mm⁴"),
                                  ("Widerstandsmoment", r"W_y = \frac{\pi\,d^3}{32}", "W_y", pi * d ** 3 / 32, "mm³")], I)
    if art == "Rohr":
        D, d = w["D"], w["di"]
        if d >= D or D <= 0 or d < 0:
            raise ValueError("Der Innendurchmesser muss kleiner als der Außendurchmesser sein.")
        A, I = pi * (D * D - d * d) / 4, pi * (D ** 4 - d ** 4) / 64
        t = (D - d) / 2
        return BalkenQuerschnitt(art, A, I, 2 * I / D, D, t, f"Wanddicke t = {fmt(t)} mm",
                                 f"Rohr Ø{fmt(D)} × {fmt(t)} mm",
                                 [("Fläche", r"A = \frac{\pi\,(D^2 - d^2)}{4}", "A", A, "mm²"),
                                  ("Flächenträgheitsmoment", r"I_y = \frac{\pi\,(D^4 - d^4)}{64}", "I_y", I, "mm⁴"),
                                  ("Widerstandsmoment", r"W_y = \frac{2\,I_y}{D}", "W_y", 2 * I / D, "mm³")], I)
    if art == "Rechteckrohr":
        B, H, t = w["B"], w["H"], w["t"]
        if 2 * t >= min(B, H) or t <= 0:
            raise ValueError("Die Wanddicke ist zu groß für die Außenmaße.")
        A = B * H - (B - 2 * t) * (H - 2 * t)
        I = (B * H ** 3 - (B - 2 * t) * (H - 2 * t) ** 3) / 12
        Iz = (H * B ** 3 - (H - 2 * t) * (B - 2 * t) ** 3) / 12
        return BalkenQuerschnitt(art, A, I, 2 * I / H, H, t, f"Wanddicke t = {fmt(t)} mm",
                                 f"Rechteckrohr {fmt(H)} × {fmt(B)} × {fmt(t)} mm",
                                 [("Fläche", r"A = B\,H - (B - 2t)\,(H - 2t)", "A", A, "mm²"),
                                  ("Flächenträgheitsmoment", r"I_y = \frac{B\,H^3 - (B - 2t)\,(H - 2t)^3}{12}", "I_y", I, "mm⁴"),
                                  ("Widerstandsmoment", r"W_y = \frac{2\,I_y}{H}", "W_y", 2 * I / H, "mm³")], Iz)
    if art == "I-Profil (parametrisch)":
        h, b, tf, tw = w["ih"], w["ib"], w["tf"], w["tw"]
        if 2 * tf >= h or tw >= b or min(h, b, tf, tw) <= 0:
            raise ValueError("Die Blechdicken passen nicht zu Höhe und Breite des I-Profils.")
        A = 2 * b * tf + (h - 2 * tf) * tw
        I = (b * h ** 3 - (b - tw) * (h - 2 * tf) ** 3) / 12
        Iz = (2 * tf * b ** 3 + (h - 2 * tf) * tw ** 3) / 12
        return BalkenQuerschnitt(art, A, I, 2 * I / h, h, max(tf, tw), f"Flanschdicke t_f = {fmt(tf)} mm",
                                 f"I-Profil {fmt(h)} × {fmt(b)} × {fmt(tf)}/{fmt(tw)} mm",
                                 [("Fläche", r"A = 2\,b\,t_f + (h - 2t_f)\,t_w", "A", A, "mm²"),
                                  ("Flächenträgheitsmoment", r"I_y = \frac{b\,h^3 - (b - t_w)\,(h - 2t_f)^3}{12}", "I_y", I, "mm⁴"),
                                  ("Widerstandsmoment", r"W_y = \frac{2\,I_y}{h}", "W_y", 2 * I / h, "mm³")], Iz)
    if art == NORMPROFIL:
        name = w["profil"]
        if name not in NORMPROFILE:
            raise ValueError(f"Unbekanntes Profil: {name}")
        reihe, A, Iy, Iz, h, b = NORMPROFILE[name]
        schwach = w.get("achse") == ACHSEN[1] and b is not None
        I, hl = (Iz, b) if schwach else (Iy, h)
        t = _dicke_normprofil(name, h)
        sym = "I_z" if schwach else "I_y"
        return BalkenQuerschnitt(art, A, I, 2 * I / hl, hl, t, f"Erzeugnisdicke ≈ {fmt(t)} mm",
                                 f"{name} ({'schwache' if schwach else 'starke'} Achse)",
                                 [("Fläche (Profiltafel)", r"A", "A", A, "mm²"),
                                  (f"Flächenträgheitsmoment (Profiltafel)", sym, "I", I, "mm⁴"),
                                  ("Widerstandsmoment", r"W = \frac{2\,I}{h}", "W", 2 * I / hl, "mm³")],
                                 Iy if schwach else Iz)
    if art == DIREKT:
        I, W, A, h = w["I_d"], w["W_d"], w.get("A_d", 0) or 0, w.get("h_d", 0) or 0
        if I <= 0 or W <= 0:
            raise ValueError("I und W müssen größer als 0 sein.")
        return BalkenQuerschnitt(art, A, I, W, h, h or 0, "", "Direkteingabe",
                                 [("Flächenträgheitsmoment (vorgegeben)", r"I_y", "I_y", I, "mm⁴"),
                                  ("Widerstandsmoment (vorgegeben)", r"W_y", "W_y", W, "mm³")])
    raise ValueError(f"Unbekannter Querschnitt: {art}")


# ---------------------------------------------------------------------------
# Allgemeiner Balkenlöser
# ---------------------------------------------------------------------------

@dataclass
class Last:
    art: str          # "F" (Einzelkraft), "q" (Streckenlast linear), "M" (Moment)
    x: float = 0.0
    wert: float = 0.0     # F nach unten positiv [N] bzw. Moment rechtsdrehend positiv [N·mm]
    x2: float = 0.0
    q1: float = 0.0       # Streckenlast nach unten positiv [N/mm]
    q2: float = 0.0
    name: str = ""


@dataclass
class Lager:
    x: float
    art: str          # "gelenk" oder "einspannung"
    name: str


def _gauss(A: List[List[float]], b: List[float]) -> List[float]:
    n = len(b)
    M = [row[:] + [bi] for row, bi in zip(A, b)]
    for k in range(n):
        p = max(range(k, n), key=lambda i: abs(M[i][k]))
        if abs(M[p][k]) < 1e-300:
            raise ValueError("Das System ist kinematisch (Lagerung reicht nicht aus).")
        M[k], M[p] = M[p], M[k]
        for i in range(k + 1, n):
            f = M[i][k] / M[k][k]
            if f:
                for j in range(k, n + 1):
                    M[i][j] -= f * M[k][j]
    x = [0.0] * n
    for i in range(n - 1, -1, -1):
        x[i] = (M[i][n] - sum(M[i][j] * x[j] for j in range(i + 1, n))) / M[i][i]
    return x


class _Kraefte:
    """Einzelkräfte (nach oben positiv), Momente (linksdrehend positiv) und Streckenlasten (nach unten positiv)."""

    def __init__(self):
        self.P: List[Tuple[float, float]] = []
        self.C: List[Tuple[float, float]] = []
        self.q: List[Tuple[float, float, float, float]] = []

    def QM(self, x: float, rechts: bool = True) -> Tuple[float, float]:
        """Querkraft und Moment an der Stelle x (rechts = rechtsseitiger Grenzwert)."""
        Q = M = 0.0
        for xi, P in self.P:
            if xi < x or (rechts and xi <= x):
                Q += P
                M += P * (x - xi)
        for xi, C in self.C:
            if xi < x or (rechts and xi <= x):
                M -= C
        for x1, x2, q1, q2 in self.q:
            if x <= x1:
                continue
            t = min(x, x2) - x1
            k = (q2 - q1) / (x2 - x1)
            d = x - x1
            Q -= q1 * t + k * t * t / 2
            M -= q1 * (d * t - t * t / 2) + k * (d * t * t / 2 - t ** 3 / 3)
        return Q, M


@dataclass
class Loesung:
    Lg: float
    EI: float
    lager: List[Lager]
    reaktionen: List[Tuple[float, float]]     # je Lager: (Kraft nach oben [N], Moment linksdrehend [N·mm])
    xs: List[float]
    w: List[float]          # nach unten positiv [mm]
    phi: List[float]        # Neigung w' [–]
    kraefte: "_Kraefte"
    stellen: List[float]    # Stellen mit Sprüngen (Einzellasten, Lager, Momente)

    def QM(self, x, rechts=True):
        return self.kraefte.QM(x, rechts)

    def w_bei(self, x: float) -> float:
        i = _suche(self.xs, x)
        if i >= len(self.xs) - 1:
            return self.w[-1]
        x0, x1 = self.xs[i], self.xs[i + 1]
        h = x1 - x0
        if h <= 0:
            return self.w[i]
        t = (x - x0) / h   # Hermite mit Neigungen
        h00, h10, h01, h11 = 2 * t ** 3 - 3 * t * t + 1, t ** 3 - 2 * t * t + t, -2 * t ** 3 + 3 * t * t, t ** 3 - t * t
        return h00 * self.w[i] + h10 * h * self.phi[i] + h01 * self.w[i + 1] + h11 * h * self.phi[i + 1]

    def phi_bei(self, x: float) -> float:
        i = min(range(len(self.xs)), key=lambda k: abs(self.xs[k] - x))
        return self.phi[i]


def _suche(xs, x):
    lo, hi = 0, len(xs) - 1
    while hi - lo > 1:
        m = (lo + hi) // 2
        if xs[m] <= x:
            lo = m
        else:
            hi = m
    return lo


def loese(Lg: float, lager: List[Lager], lasten: List[Last], EI: float, n: int = 1200) -> Loesung:
    if Lg <= 0:
        raise ValueError("Die Länge muss größer als 0 sein.")
    if EI <= 0:
        raise ValueError("E·I muss größer als 0 sein.")
    last = _Kraefte()
    stellen = {0.0, Lg}
    for l in lasten:
        if l.art == "F":
            last.P.append((l.x, -l.wert))
            stellen.add(l.x)
        elif l.art == "M":
            last.C.append((l.x, -l.wert))   # rechtsdrehend positiv → linksdrehend negativ
            stellen.add(l.x)
        elif l.art == "q" and l.x2 > l.x:
            last.q.append((l.x, l.x2, l.q1, l.q2))
            stellen.update((l.x, l.x2))
    for lg in lager:
        stellen.add(lg.x)
    stellen = sorted(s for s in stellen if -1e-9 <= s <= Lg + 1e-9)
    # Stützstellen: Schlüsselstellen + gleichmäßig verteilte Zwischenpunkte
    xs = []
    for a, b in zip(stellen, stellen[1:]):
        k = max(2, math.ceil((b - a) / Lg * n))
        xs += [a + (b - a) * i / k for i in range(k)]
    xs.append(Lg)

    # Unbekannte: je Lager Kraft, bei Einspannung zusätzlich Moment
    basis: List[_Kraefte] = []
    for lg in lager:
        k = _Kraefte()
        k.P.append((lg.x, 1.0))
        basis.append(k)
        if lg.art == "einspannung":
            k = _Kraefte()
            k.C.append((lg.x, 1.0))
            basis.append(k)
    alle = [last] + basis

    def integrale(kr: _Kraefte):
        """φ = ∫M dx und ψ = ∫φ dx (Trapez mit Endkorrektur, exakt bis Grad 3)."""
        phi, psi = [0.0], [0.0]
        Q0, M0 = kr.QM(xs[0], True)
        for i in range(len(xs) - 1):
            a, b = xs[i], xs[i + 1]
            h = b - a
            Qa, Ma = kr.QM(a, True)
            Qb, Mb = kr.QM(b, False)
            f = h / 2 * (Ma + Mb) + h * h / 12 * (Qa - Qb)
            phi_b = phi[-1] + f
            # ψ: ∫φ mit φ' = M
            psi.append(psi[-1] + h / 2 * (phi[-1] + phi_b) + h * h / 12 * (Ma - Mb))
            phi.append(phi_b)
        return phi, psi

    I_last, *I_basis = [integrale(k) for k in alle]
    idx = {}
    for lg in lager:
        idx[lg.x] = min(range(len(xs)), key=lambda i: abs(xs[i] - lg.x))
    nu = len(basis)
    A: List[List[float]] = []
    rhs: List[float] = []
    # Gleichgewicht: Q und M rechts vom Trägerende = 0
    Qe, Me = last.QM(Lg + 1e-9 * Lg + 1e-9, True)
    A.append([k.QM(Lg * (1 + 1e-9) + 1e-9, True)[0] for k in basis] + [0.0, 0.0]); rhs.append(-Qe)
    A.append([k.QM(Lg * (1 + 1e-9) + 1e-9, True)[1] / Lg for k in basis] + [0.0, 0.0]); rhs.append(-Me / Lg)
    # Verformung: w = c1 + c2·x − ψ/EI ; w' = c2 − φ/EI  (Skalierung: c1 in mm, c2 in mm/mm·Lg)
    for lg in lager:
        i = idx[lg.x]
        A.append([I_basis[j][1][i] / EI for j in range(nu)] + [-1.0, -xs[i] / Lg])
        rhs.append(-I_last[1][i] / EI)
        if lg.art == "einspannung":
            A.append([I_basis[j][0][i] / EI * Lg for j in range(nu)] + [0.0, -1.0])
            rhs.append(-I_last[0][i] / EI * Lg)
    if len(A) != nu + 2:
        raise ValueError("Lagerung nicht lösbar.")
    loes = _gauss(A, rhs)
    R, c1, c2 = loes[:nu], loes[nu], loes[nu + 1] / Lg
    gesamt = _Kraefte()
    gesamt.P, gesamt.C, gesamt.q = list(last.P), list(last.C), list(last.q)
    reaktionen = []
    j = 0
    for lg in lager:
        Fr = R[j]
        gesamt.P.append((lg.x, Fr))
        j += 1
        Cr = 0.0
        if lg.art == "einspannung":
            Cr = R[j]
            gesamt.C.append((lg.x, Cr))
            j += 1
        reaktionen.append((Fr, Cr))
    phi_g = [I_last[0][i] + sum(R[k] * I_basis[k][0][i] for k in range(nu)) for i in range(len(xs))]
    psi_g = [I_last[1][i] + sum(R[k] * I_basis[k][1][i] for k in range(nu)) for i in range(len(xs))]
    w = [c1 + c2 * x - p / EI for x, p in zip(xs, psi_g)]
    ph = [c2 - p / EI for p in phi_g]
    return Loesung(Lg, EI, lager, reaktionen, xs, w, ph, gesamt, stellen)


def extremwerte(s: Loesung):
    """(|M|max, x), (f mit Vorzeichen, x) und Momentennullstellen."""
    kand = []
    for x in s.stellen:
        for rechts in (False, True):
            if (x <= 0 and not rechts) or (x >= s.Lg and rechts):
                continue
            kand.append((abs(s.QM(x, rechts)[1]), x))
    xs = s.xs
    for a, b in zip(xs, xs[1:]):
        Qa, Qb = s.QM(a, True)[0], s.QM(b, False)[0]
        if Qa == 0:
            kand.append((abs(s.QM(a, True)[1]), a))
        if Qa * Qb < 0:
            lo, hi = a, b
            for _ in range(50):
                m = (lo + hi) / 2
                if s.QM(m, True)[0] * Qa > 0:
                    lo = m
                else:
                    hi = m
            kand.append((abs(s.QM(lo, True)[1]), lo))
    Mbest = max(kand, key=lambda k: (round(k[0], 6), -k[1]))
    # größte Durchbiegung: Stützstellen + parabolische Verfeinerung
    i = max(range(len(xs)), key=lambda k: abs(s.w[k]))
    xb = xs[i]
    if 0 < i < len(xs) - 1:
        lo, hi = xs[i - 1], xs[i + 1]
        for _ in range(60):   # Goldener Schnitt auf |w|
            m1, m2 = lo + (hi - lo) * 0.382, lo + (hi - lo) * 0.618
            if abs(s.w_bei(m1)) > abs(s.w_bei(m2)):
                hi = m2
            else:
                lo = m1
        xb = (lo + hi) / 2
    f = s.w_bei(xb)
    if abs(f) < abs(s.w[i]):
        xb, f = xs[i], s.w[i]
    # Wendepunkte (Momentennullstellen im Inneren)
    null = []
    for a, b in zip(xs, xs[1:]):
        Ma, Mb = s.QM(a, True)[1], s.QM(b, False)[1]
        if Ma * Mb < 0 and min(abs(Ma), abs(Mb)) > 1e-9 * (Mbest[0] or 1):
            lo, hi = a, b
            for _ in range(50):
                m = (lo + hi) / 2
                if s.QM(m, True)[1] * Ma > 0:
                    lo = m
                else:
                    hi = m
            null.append(lo)
    return Mbest, (f, xb), null


# ---------------------------------------------------------------------------
# Lagerungen und Lastfälle
# ---------------------------------------------------------------------------

LAGERUNGEN = ["Träger auf 2 Stützen", "Kragträger", "Beidseitig eingespannt", "Eingespannt + gestützt",
              "Überhangträger", "Träger mit zwei Kragarmen"]
_EINFELD = ["Einzellast mittig", "Einzellast außermittig", "Zwei Einzellasten", "Gleichstreckenlast",
            "Dreieckslast 0 → q₀", "Dreieckslast q₀ → 0", "Trapezlast q₁ → q₂"]
LASTFAELLE: Dict[str, List[str]] = {
    LAGERUNGEN[0]: _EINFELD + ["Endmomente M_A / M_B"],
    LAGERUNGEN[1]: ["Einzellast am freien Ende", "Gleichstreckenlast", "Einzellast an Stelle a", "Moment M₀ am freien Ende",
                    "Dreieckslast, max. an Einspannung", "Dreieckslast, max. am freien Ende"],
    LAGERUNGEN[2]: _EINFELD + ["Moment M₀ an Stelle a"],
    LAGERUNGEN[3]: _EINFELD + ["Moment M₀ an Stelle a"],
    LAGERUNGEN[4]: ["Einzellast am Kragarmende", "Einzellast auf dem Kragarm", "Einzellast im Feld",
                    "Gleichstreckenlast über die ganze Länge", "Gleichstreckenlast nur im Feld",
                    "Gleichstreckenlast nur am Kragarm", "Moment M₀ am Kragarmende"],
    LAGERUNGEN[5]: ["Einzellast an beiden Enden", "Einzellast auf beiden Kragarmen", "Gleichstreckenlast über die ganze Länge"],
}
TRENNER = " · "


def fall_name(lagerung: str, lastfall: str) -> str:
    return f"{lagerung}{TRENNER}{lastfall}"


FAELLE = [fall_name(l, f) for l in LAGERUNGEN for f in LASTFAELLE[l]]
FALL_GRUPPEN = {l: [fall_name(l, f) for f in LASTFAELLE[l]] for l in LAGERUNGEN}
STANDARD_FALL = FAELLE[0]


def fall_teile(fall: str) -> Tuple[str, str]:
    l, f = fall.split(TRENNER, 1)
    if l not in LASTFAELLE or f not in LASTFAELLE[l]:
        raise ValueError(f"Unbekannter Lastfall: {fall}")
    return l, f


def benoetigt(fall: str) -> set:
    """Eingaben, die der Lastfall braucht (Schlüssel der Seite)."""
    l, f = fall_teile(fall)
    s = set()
    if f.startswith("Einzellast") or f == "Zwei Einzellasten":
        s.add("F")
    if f == "Zwei Einzellasten":
        s |= {"F2", "a", "b"}
    if f in ("Einzellast außermittig", "Einzellast an Stelle a", "Moment M₀ an Stelle a"):
        s.add("a")
    if "streckenlast" in f.lower() or f.startswith("Dreieckslast"):
        s.add("q")
    if f.startswith("Trapezlast"):
        s |= {"q", "q2"}
    if f.startswith("Moment"):
        s.add("M0")
    if f.startswith("Endmomente"):
        s |= {"MA", "MB"}
    if l in LAGERUNGEN[4:]:
        s.add("ka")
        if f in ("Einzellast auf dem Kragarm", "Einzellast im Feld", "Einzellast auf beiden Kragarmen"):
            s.add("kb")
    return s


def system(fall: str, w: dict) -> Tuple[float, List[Lager], List[Last], float]:
    """(Gesamtlänge, Lager, Lasten, maßgebende Länge L) für einen Lastfall. Werte w in N, mm, N/mm, Nm."""
    l, f = fall_teile(fall)
    L = w["L"]
    if L <= 0:
        raise ValueError("Die Stützweite bzw. Kraglänge muss größer als 0 sein.")
    F, q = w.get("F", 0), w.get("q", 0)
    M0 = w.get("M0", 0) * 1000
    lasten: List[Last] = []
    ka = w.get("ka", 0)
    kb = w.get("kb", 0)

    def lage(x, was, bis):
        if not (0 <= x <= bis):
            raise ValueError(f"{was} muss zwischen 0 und {fmt(bis)} mm liegen.")
        return x

    if l in LAGERUNGEN[4:]:
        if ka <= 0:
            raise ValueError("Die Kragarmlänge a muss größer als 0 sein.")
    if l == LAGERUNGEN[1]:          # Kragträger, Einspannung links
        Lg = L
        lager = [Lager(0, "einspannung", "A")]
        if f == "Einzellast am freien Ende":
            lasten = [Last("F", L, F, name="F")]
        elif f == "Gleichstreckenlast":
            lasten = [Last("q", 0, x2=L, q1=q, q2=q, name="q")]
        elif f == "Einzellast an Stelle a":
            lasten = [Last("F", lage(w["a"], "Der Lastabstand a", L), F, name="F")]
        elif f == "Moment M₀ am freien Ende":
            lasten = [Last("M", L, M0, name="M₀")]
        elif f == "Dreieckslast, max. an Einspannung":
            lasten = [Last("q", 0, x2=L, q1=q, q2=0, name="q")]
        else:
            lasten = [Last("q", 0, x2=L, q1=0, q2=q, name="q")]
        return Lg, lager, lasten, L
    if l in LAGERUNGEN[:4]:
        Lg = L
        links = "einspannung" if l in LAGERUNGEN[2:4] else "gelenk"
        rechts = "einspannung" if l == LAGERUNGEN[2] else "gelenk"
        lager = [Lager(0, links, "A"), Lager(L, rechts, "B")]
        if f == "Einzellast mittig":
            lasten = [Last("F", L / 2, F, name="F")]
        elif f == "Einzellast außermittig":
            lasten = [Last("F", lage(w["a"], "Der Lastabstand a", L), F, name="F")]
        elif f == "Zwei Einzellasten":
            lasten = [Last("F", lage(w["a"], "Der Abstand a", L), F, name="F₁"),
                      Last("F", lage(w["b"], "Der Abstand b", L), w["F2"], name="F₂")]
        elif f == "Gleichstreckenlast":
            lasten = [Last("q", 0, x2=L, q1=q, q2=q, name="q")]
        elif f == "Dreieckslast 0 → q₀":
            lasten = [Last("q", 0, x2=L, q1=0, q2=q, name="q₀")]
        elif f == "Dreieckslast q₀ → 0":
            lasten = [Last("q", 0, x2=L, q1=q, q2=0, name="q₀")]
        elif f == "Trapezlast q₁ → q₂":
            lasten = [Last("q", 0, x2=L, q1=q, q2=w["q2"], name="q")]
        elif f == "Endmomente M_A / M_B":
            # Endmomente als Schnittmomente (positiv = Zug unten)
            lasten = [Last("M", 0, w["MA"] * 1000, name="M_A"), Last("M", L, -w["MB"] * 1000, name="M_B")]
        else:   # Moment an Stelle a
            lasten = [Last("M", lage(w["a"], "Der Abstand a", L), M0, name="M₀")]
        return Lg, lager, lasten, L
    if l == LAGERUNGEN[4]:          # Überhangträger: Lager bei 0 und L, Kragarm bis L + a
        Lg = L + ka
        lager = [Lager(0, "gelenk", "A"), Lager(L, "gelenk", "B")]
        if f == "Einzellast am Kragarmende":
            lasten = [Last("F", Lg, F, name="F")]
        elif f == "Einzellast auf dem Kragarm":
            lasten = [Last("F", L + lage(kb, "Der Lastabstand b", ka), F, name="F")]
        elif f == "Einzellast im Feld":
            lasten = [Last("F", lage(kb, "Der Lastabstand b", L), F, name="F")]
        elif f == "Gleichstreckenlast über die ganze Länge":
            lasten = [Last("q", 0, x2=Lg, q1=q, q2=q, name="q")]
        elif f == "Gleichstreckenlast nur im Feld":
            lasten = [Last("q", 0, x2=L, q1=q, q2=q, name="q")]
        elif f == "Gleichstreckenlast nur am Kragarm":
            lasten = [Last("q", L, x2=Lg, q1=q, q2=q, name="q")]
        else:
            lasten = [Last("M", Lg, M0, name="M₀")]
        return Lg, lager, lasten, L
    # Träger mit zwei Kragarmen: Lager bei a und a + L
    Lg = L + 2 * ka
    lager = [Lager(ka, "gelenk", "A"), Lager(ka + L, "gelenk", "B")]
    if f == "Einzellast an beiden Enden":
        lasten = [Last("F", 0, F, name="F"), Last("F", Lg, F, name="F")]
    elif f == "Einzellast auf beiden Kragarmen":
        b = lage(kb, "Der Lastabstand b", ka)
        lasten = [Last("F", ka - b, F, name="F"), Last("F", ka + L + b, F, name="F")]
    else:
        lasten = [Last("q", 0, x2=Lg, q1=q, q2=q, name="q")]
    return Lg, lager, lasten, L


# Standardwerte (auch für die Bilder der Lastfälle)
STANDARD = {"L": 2000, "F": 5000, "F2": 1200, "a": 1000, "b": 600, "q": 2, "q2": 4, "M0": 500, "MA": 0, "MB": 500,
            "ka": 1000, "kb": 600}


def symbol(fall: str) -> dict:
    """Beschreibung für das kleine Bild eines Lastfalls (gezeichnet von diagramme.js)."""
    w = dict(STANDARD)
    l, f = fall_teile(fall)
    if l in LAGERUNGEN[4:]:
        w["L"], w["ka"], w["kb"] = 2000, 700, 420
    if f == "Endmomente M_A / M_B":
        w["MA"], w["MB"] = 400, 500
    if f in ("Einzellast außermittig", "Einzellast an Stelle a", "Moment M₀ an Stelle a"):
        w["a"] = 1300 if l != LAGERUNGEN[1] else 1200
    if f == "Zwei Einzellasten":
        w["a"], w["b"], w["F2"] = 650, 1400, 5000
    if f == "Trapezlast q₁ → q₂":
        w["q"], w["q2"] = 1.2, 3
    Lg, lager, lasten, _ = system(fall, w)
    s = loese(Lg, lager, lasten, 1.0, n=90)
    n = 24
    xw = [Lg * i / n for i in range(n + 1)]
    wv = [s.w_bei(x) for x in xw]
    m = max(abs(v) for v in wv) or 1
    return {"typ": "balken",
            "lager": [[lg.x / Lg, lg.art] for lg in lager],
            "lasten": [{"art": la.art, "x": la.x / Lg, "x2": la.x2 / Lg, "q1": la.q1, "q2": la.q2,
                        "wert": 1 if la.wert >= 0 else -1} for la in lasten],
            "w": [round(v / m, 3) for v in wv]}


# ---------------------------------------------------------------------------
# Rechnung
# ---------------------------------------------------------------------------

def _seite(s: "Loesung", lg: Lager) -> str:
    if len(s.lager) == 1:
        return "Einspannung links"
    return "links" if lg is s.lager[0] else "rechts"


def _mrad(phi):
    return f"{fmt(abs(phi) * 1000)} mrad = {fmt(math.degrees(abs(phi)), 3)}°"


_LEHRBUCH = {
    (LAGERUNGEN[0], "Einzellast mittig"): (r"M_{max} = \frac{F\,L}{4}", lambda w: w["F"] * w["L"] / 4,
                                           r"f_{max} = \frac{F\,L^3}{48\,E\,I}", lambda w, EI: w["F"] * w["L"] ** 3 / (48 * EI)),
    (LAGERUNGEN[0], "Gleichstreckenlast"): (r"M_{max} = \frac{q\,L^2}{8}", lambda w: w["q"] * w["L"] ** 2 / 8,
                                            r"f_{max} = \frac{5\,q\,L^4}{384\,E\,I}", lambda w, EI: 5 * w["q"] * w["L"] ** 4 / (384 * EI)),
    (LAGERUNGEN[1], "Einzellast am freien Ende"): (r"M_{max} = F\,L", lambda w: w["F"] * w["L"],
                                                   r"f_{max} = \frac{F\,L^3}{3\,E\,I}", lambda w, EI: w["F"] * w["L"] ** 3 / (3 * EI)),
    (LAGERUNGEN[1], "Gleichstreckenlast"): (r"M_{max} = \frac{q\,L^2}{2}", lambda w: w["q"] * w["L"] ** 2 / 2,
                                            r"f_{max} = \frac{q\,L^4}{8\,E\,I}", lambda w, EI: w["q"] * w["L"] ** 4 / (8 * EI)),
    (LAGERUNGEN[2], "Einzellast mittig"): (r"M_{max} = \frac{F\,L}{8}", lambda w: w["F"] * w["L"] / 8,
                                           r"f_{max} = \frac{F\,L^3}{192\,E\,I}", lambda w, EI: w["F"] * w["L"] ** 3 / (192 * EI)),
    (LAGERUNGEN[2], "Gleichstreckenlast"): (r"M_{max} = \frac{q\,L^2}{12}", lambda w: w["q"] * w["L"] ** 2 / 12,
                                            r"f_{max} = \frac{q\,L^4}{384\,E\,I}", lambda w, EI: w["q"] * w["L"] ** 4 / (384 * EI)),
    (LAGERUNGEN[3], "Einzellast mittig"): (r"M_{max} = \frac{3\,F\,L}{16}", lambda w: 3 * w["F"] * w["L"] / 16,
                                           r"f_{max} = \frac{F\,L^3}{48\sqrt{5}\,E\,I}", lambda w, EI: w["F"] * w["L"] ** 3 / (48 * math.sqrt(5) * EI)),
    (LAGERUNGEN[3], "Gleichstreckenlast"): (r"M_{max} = \frac{q\,L^2}{8}", lambda w: w["q"] * w["L"] ** 2 / 8,
                                            r"f_{max} = \frac{q\,L^4}{185\,E\,I}", lambda w, EI: w["q"] * w["L"] ** 4 / (184.6 * EI)),
}


def balkenbiegung(fall: str, werte: dict, qs: BalkenQuerschnitt, werkstoff: str, E: float = 210000,
                  Re_eigen: float = 235, dichte: float = 7850, eigengewicht: bool = True,
                  S_erf: float = 1.5, k_fzul: Optional[float] = None) -> Rechnung:
    """werte: L, F, F2, a, b, q, q2 (N/mm), M0, MA, MB (Nm), ka, kb (mm)."""
    l, f = fall_teile(fall)
    if werkstoff == EIGENER_WERKSTOFF:
        Re, stufe, norm = Re_eigen, "", "eigene Werte"
        if E <= 0 or Re <= 0 or dichte < 0:
            raise ValueError("E-Modul, Streckgrenze und Dichte müssen positiv sein.")
    else:
        ws = _WERKSTOFF[werkstoff]
        E, dichte, norm = ws.E, ws.dichte, ws.norm
        Re, stufe = ws.streckgrenze(qs.dicke) if qs.dicke else (ws.Re[0], "")
    kragtraeger = l == LAGERUNGEN[1]
    k = k_fzul or (150 if kragtraeger else 300)
    if k <= 0:
        raise ValueError("Der Faktor k muss größer als 0 sein.")
    Lg, lager, lasten, L = system(fall, werte)
    r = Rechnung(f"Balkenbiegung – {l}, {f}")
    r.eingabe("Lagerung", "", l)
    r.eingabe("Lastfall", "", f)
    r.eingabe("Stützweite bzw. Kraglänge", "L", L, "mm")
    nb = benoetigt(fall)
    namen = {"F": ("Einzellast", "F", "N"), "F2": ("Einzellast F₂", "F_2", "N"), "a": ("Abstand a", "a", "mm"),
             "b": ("Abstand b", "b", "mm"), "q": ("Streckenlast", "q", "N/mm"), "q2": ("Streckenlast q₂", "q_2", "N/mm"),
             "M0": ("Moment", "M_0", "Nm"), "MA": ("Endmoment links", "M_A", "Nm"), "MB": ("Endmoment rechts", "M_B", "Nm"),
             "ka": ("Kragarmlänge", "a", "mm"), "kb": ("Lastabstand", "b", "mm")}
    for key in ["F", "F2", "a", "b", "q", "q2", "M0", "MA", "MB", "ka", "kb"]:
        if key in nb:
            n, s, e = namen[key]
            r.eingabe(n, s, werte[key], e)
    r.eingabe("Querschnitt", "", qs.beschreibung)
    r.eingabe("Werkstoff", "", werkstoff)
    r.eingabe("E-Modul", "E", E, "N/mm²")
    r.eingabe("Dichte", "ρ", dichte, "kg/m³")
    r.eingabe("Eigengewicht", "", "berücksichtigt" if eigengewicht else "nicht berücksichtigt")
    r.eingabe("erforderliche Sicherheit", "S_erf", S_erf)
    r.eingabe("Durchbiegungskriterium", "", f"L/{fmt(k)}")
    S = r.schritt
    for text, formel, sym, wert, einheit in qs.formeln:
        S(text, formel, sym, wert, einheit)
    I, W = qs.I, qs.W
    EI = E * I
    q_eg = 0.0
    if eigengewicht:
        if qs.A > 0:
            q_eg = S("Eigengewicht als Streckenlast", r"q_{eg} = \rho\,g\,A", "q_eg", dichte * 1e-9 * G * qs.A, "N/mm",
                     f"q = {fmt(dichte)} kg/m³ · 9,81 m/s² · {fmt(qs.A)} mm²")
            lasten = lasten + [Last("q", 0, x2=Lg, q1=q_eg, q2=q_eg, name="q_eg")]
        else:
            r.hinweise.append("Eigengewicht nicht gerechnet: Für die Direkteingabe fehlt die Fläche A.")
    s = loese(Lg, lager, lasten, EI)
    (Mabs, xM), (fmax, xf), null = extremwerte(s)
    # Rundungsreste (z. B. 1e-14 N) als 0 zeigen
    gross = max([abs(F) for F, _ in s.reaktionen] + [1.0])
    s.reaktionen = [(0.0 if abs(F) < 1e-9 * gross else F, 0.0 if abs(C) < 1e-9 * gross * Lg else C) for F, C in s.reaktionen]
    for lg, (Fr, Cr) in zip(s.lager, s.reaktionen):
        seite = _seite(s, lg)
        S(f"Auflagerkraft {lg.name} ({seite})", rf"F_{lg.name}", f"F_{lg.name}", Fr, "N",
          "aus Gleichgewicht" + (" und Verformungsbedingung" if len(s.reaktionen) + sum(1 for x in s.lager if x.art == "einspannung") > 2 else ""))
        if lg.art == "einspannung":
            S(f"Einspannmoment {lg.name} ({seite}, Betrag)", rf"M_{{E,{lg.name}}}", f"M_E{lg.name}", abs(Cr) / 1000, "Nm")
    Mmax = S("größtes Biegemoment (Betrag)", r"|M|_{max}", "M_max", Mabs / 1000, "Nm", f"bei x = {fmt(round(xM))} mm")
    sigma = S("Biegespannung", r"\sigma_b = \frac{|M|_{max}}{W}", r"\sigma_b", Mabs / W, "N/mm²",
              f"σ_b = {fmt(Mabs)} N·mm / {fmt(W)} mm³")
    S("Streckgrenze" + (f" ({stufe})" if stufe else ""), r"R_e", "R_e", Re, "N/mm²", norm)
    S("zulässige Spannung", r"\sigma_{zul} = \frac{R_e}{S_{erf}}", r"\sigma_{zul}", Re / S_erf, "N/mm²")
    f_abs = S("größte Durchbiegung (aus der Biegelinie)", r"E\,I\,w''(x) = -M(x)", "f_max", fmax, "mm",
              f"bei x = {fmt(round(xf))} mm, E·I = {fmt(EI)} N·mm²")
    fzul = S("zulässige Durchbiegung", rf"f_{{zul}} = \frac{{L}}{{{fmt(k)}}}", "f_zul", L / k, "mm")
    lehr = _LEHRBUCH.get((l, f))
    if lehr:
        fm, fn, ff, fnf = lehr
        S("Kontrolle Lehrbuchformel (nur Nutzlast)", fm, "M_LB", fn(werte) / 1000, "Nm")
        S("Kontrolle Lehrbuchformel (nur Nutzlast)", ff, "f_LB", fnf(werte, EI), "mm")
    S_vorh = Re / sigma if sigma > 0 else float("inf")
    r.nachweis("Spannung gegen Streckgrenze", S_vorh, S_erf, r"S = \frac{R_e}{\sigma_b}",
               f"S = {fmt(Re)} / {fmt(sigma)}")
    reserve = fzul / abs(fmax) if fmax else float("inf")
    r.nachweis(f"Durchbiegung gegen L/{fmt(k)}", reserve, 1.0, r"\frac{f_{zul}}{|f_{max}|} \ge 1",
               f"{fmt(fzul)} mm / {fmt(abs(fmax))} mm")
    aus = abs(fmax) / fzul * 100
    r.kennwerte = [("Spannungsnachweis", f"S = {fmt(S_vorh, 3)}"),
                   (f"Durchbiegung gegen L/{fmt(k)}", f"{fmt(round(aus))} % Auslastung"),
                   ("Max. Durchbiegung f_max", f"{fmt(fmax)} mm (x = {fmt(round(xf))} mm)"),
                   ("Zul. Durchbiegung f_zul", f"{fmt(fzul)} mm"),
                   ("Max. Biegemoment |M|_max", f"{fmt(Mmax)} Nm (x = {fmt(round(xM))} mm)"),
                   ("Biegespannung σ_b", f"{fmt(sigma)} N/mm²")]
    # Tabelle der weiteren Kennwerte
    zeilen = []
    for lg, (Fr, Cr) in zip(s.lager, s.reaktionen):
        seite = _seite(s, lg)
        zeilen.append([f"Auflagerkraft {lg.name} ({seite})", f"{fmt(Fr)} N"])
        if lg.art == "einspannung":
            zeilen.append([f"Einspannmoment {lg.name} ({seite}, Betrag)", f"{fmt(abs(Cr) / 1000)} Nm"])
    einzel = [la for la in lasten if la.art == "F"]
    if len(einzel) >= 1 and f in ("Einzellast außermittig", "Einzellast an Stelle a", "Einzellast auf dem Kragarm",
                                  "Einzellast im Feld", "Einzellast auf beiden Kragarmen"):
        zeilen.append(["Durchbiegung unter der Last f_F", f"{fmt(s.w_bei(einzel[-1].x))} mm"])
    for lg in s.lager:
        if lg.art == "gelenk":
            zeilen.append([f"Neigung am Auflager {lg.name}", _mrad(s.phi_bei(lg.x))])
    frei = [x for x in (0.0, Lg) if all(abs(x - lg.x) > 1e-9 for lg in s.lager)]
    if frei:
        zeilen.append(["Neigung am freien Ende", _mrad(max((s.phi_bei(x) for x in frei), key=abs))])
    if l == LAGERUNGEN[2]:
        zeilen.append(["Maximale Neigung im Feld", _mrad(max(s.phi, key=abs))])
    zeilen.append(["Zulässige Spannung R_e/S_erf", f"{fmt(Re / S_erf)} N/mm²"])
    zeilen.append(["Angesetzte Streckgrenze R_e", f"{fmt(Re)} N/mm²"])
    if stufe:
        zeilen.append(["Festigkeitsstufe", f"{stufe} ({qs.dicke_text})"])
    if qs.h:
        zeilen.append(["Höhe in Lastrichtung h", f"{fmt(qs.h)} mm (L/h = {fmt(L / qs.h, 3)})"])
    if null:
        zeilen.append(["Momentennullpunkte (Wendepunkte)", ", ".join(f"x = {fmt(round(x))} mm" for x in null)])
    r.tabelle = {"titel": "Kennwerte", "spalten": ["Größe", "Wert"], "zeilen": zeilen, "markiert": None}
    # Hinweise
    if eigengewicht and q_eg:
        r.hinweise.append(f"Eigengewicht ist mitgerechnet: {fmt(q_eg)} N/mm Streckenlast, Trägermasse "
                          f"{fmt(q_eg * Lg / G)} kg. Alle Ergebnisse gelten für Nutzlast plus Eigengewicht.")
    if 0.9 <= aus / 100 <= 1.0 or 0.9 <= S_erf / S_vorh <= 1.0:
        r.hinweise.append("Ein Nachweis ist zu über 90 % ausgelastet – kaum Reserve.")
    if l in LAGERUNGEN[1:4]:
        r.hinweise.append("Ideale Einspannung angenommen (w = 0 und w' = 0). Reale Einspannungen geben etwas nach – "
                          "die Durchbiegung wird dann größer, das Einspannmoment kleiner.")
    r.hinweise.append("Modell: gerader, prismatischer Balken nach Euler-Bernoulli (Theorie 1. Ordnung, linear-elastisch, "
                      "statische Last, Biegung um eine Hauptachse). Kein Stabilitäts- und kein Ermüdungsnachweis, "
                      "kein baurechtlicher Nachweis. Vorzeichen: Durchbiegung und positives Moment (Zug unten) nach "
                      "unten, Moment M₀ rechtsdrehend positiv.")
    # Diagrammdaten
    pts = sorted(set([Lg * i / 240 for i in range(241)]) | set(s.stellen))
    xs, Q, M, wl = [], [], [], []
    eps = Lg * 1e-6
    for x in pts:
        for xx, rechts in ((x, False), (x, True)) if (0 < x < Lg and x in s.stellen) else ((x, x <= 0),):
            Qv, Mv = s.QM(xx, rechts)
            xs.append(round(xx + (eps if rechts and x in s.stellen and 0 < x < Lg else 0), 6))
            Q.append(round(Qv, 4))
            M.append(round(Mv / 1000, 6))
            wl.append(round(s.w_bei(xx), 6))
    r.plot = {"typ": "biegebalken", "titel": f"{l} – {f}", "Lg": Lg, "L": L,
              "lager": [[lg.x, lg.art, lg.name] for lg in s.lager],
              "lasten": [{"art": la.art, "x": la.x, "x2": la.x2, "q1": la.q1, "q2": la.q2, "wert": la.wert,
                          "name": la.name} for la in lasten],
              "x": xs, "Q": Q, "M": M, "w": wl,
              "M_max": [xM, Mabs / 1000 * (1 if s.QM(xM, True)[1] >= 0 else -1)], "f_max": [xf, fmax],
              "null": null, "fzul": fzul}
    return r
