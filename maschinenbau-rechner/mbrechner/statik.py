"""Statik: Auflagerkräfte eines Rahmens / einer Platte auf vier Auflagern.

Vier Auflager in den Ecken eines Rechtecks a × b (A links vorne im Ursprung, B rechts vorne,
C rechts hinten, D links hinten). Die Lagerung ist einfach statisch unbestimmt, daher braucht
es eine Annahme über die Steifigkeit:

* Steifer Rahmen auf gleich nachgiebigen Auflagern (Platte bleibt eben):
  R_i = F/4 ± F·e_x/(2a) ± F·e_y/(2b)
* Weicher (verwindungsweicher) Rahmen – jede Last wird über das Hebelgesetz
  in beiden Richtungen auf die vier Ecken verteilt:
  R_A = Σ F_i (1 − x_i/a)(1 − y_i/b) usw.

Können die Auflager keinen Zug aufnehmen und ergibt sich beim steifen Rahmen eine negative
Auflagerkraft, hebt diese Ecke ab und der Rahmen trägt statisch bestimmt auf drei Auflagern.
"""
from __future__ import annotations

import math

from typing import List, Tuple

from .rechnung import Rechnung, fmt

ANNAHMEN = ["Steifer Rahmen (Platte bleibt eben)", "Weicher Rahmen (Hebelgesetz je Richtung)"]
ZUG = ["Auflager nehmen nur Druck auf", "Auflager verankert (auch Zug möglich)"]
LAST_EINHEITEN = {"kg": 9.81, "N": 1.0, "kN": 1000.0}
NAMEN = ["A", "B", "C", "D"]


def ecken(a: float, b: float):
    return [(0.0, 0.0), (a, 0.0), (a, b), (0.0, b)]


def _drei_punkte(punkte, F, xs, ys):
    """Statisch bestimmte Lagerung auf drei Punkten: ΣF, ΣMx, ΣMy (Cramersche Regel)."""
    (x1, y1), (x2, y2), (x3, y3) = punkte
    det = (x2 - x1) * (y3 - y1) - (x3 - x1) * (y2 - y1)
    if abs(det) < 1e-12:
        raise ValueError("Die drei Auflager liegen auf einer Linie.")
    # baryzentrische Koordinaten des Lastschwerpunkts
    l2 = ((xs - x1) * (y3 - y1) - (x3 - x1) * (ys - y1)) / det
    l3 = ((x2 - x1) * (ys - y1) - (xs - x1) * (y2 - y1)) / det
    l1 = 1 - l2 - l3
    return [F * l1, F * l2, F * l3]


def vier_punkte(a: float, b: float, lasten: List[Tuple[str, float, float, float]], annahme: str = ANNAHMEN[0],
                zug: str = ZUG[0], einheit: str = "kg", R_zul: float = 0.0) -> Rechnung:
    """lasten: Liste (Name, Last in »einheit«, x, y) mit x/y in mm ab Auflager A."""
    if a <= 0 or b <= 0:
        raise ValueError("Die Auflagerabstände a und b müssen größer als 0 sein.")
    lasten = [l for l in lasten if l[1] != 0]
    if not lasten:
        raise ValueError("Mindestens eine Last muss ungleich 0 sein.")
    f = LAST_EINHEITEN[einheit]
    steif = annahme == ANNAHMEN[0]
    nur_druck = zug == ZUG[0]
    r = Rechnung("Auflagerkräfte – vier Auflager")
    r.eingabe("Annahme", "", annahme)
    r.eingabe("Auflager", "", zug)
    r.eingabe("Auflagerabstand in x (A → B)", "a", a, "mm")
    r.eingabe("Auflagerabstand in y (A → D)", "b", b, "mm")
    for name, F, x, y in lasten:
        r.eingabe(f"{name}: Last / Lage", "", f"{fmt(F)} {einheit} bei x = {fmt(x)} mm, y = {fmt(y)} mm")
    if R_zul > 0:
        r.eingabe("zulässige Last je Auflager", "R_zul", R_zul, einheit)

    F_ges = sum(l[1] for l in lasten)
    if F_ges <= 0:
        raise ValueError("Die Summe der Lasten muss nach unten wirken (größer als 0 sein).")
    r.schritt("Gesamtlast", r"F_{ges} = \sum F_i", "F_ges", F_ges, einheit,
              " + ".join(fmt(l[1]) for l in lasten))
    xs = sum(l[1] * l[2] for l in lasten) / F_ges
    ys = sum(l[1] * l[3] for l in lasten) / F_ges
    r.schritt("Lage der Resultierenden in x", r"x_s = \frac{\sum F_i\,x_i}{F_{ges}}", "x_s", xs, "mm")
    r.schritt("Lage der Resultierenden in y", r"y_s = \frac{\sum F_i\,y_i}{F_{ges}}", "y_s", ys, "mm")
    innen = -1e-9 <= xs <= a + 1e-9 and -1e-9 <= ys <= b + 1e-9

    E = ecken(a, b)
    abgehoben = None
    if steif:
        ex, ey = xs - a / 2, ys - b / 2
        r.schritt("Ausmittigkeit in x (zur Mitte)", r"e_x = x_s - \frac{a}{2}", "e_x", ex, "mm")
        r.schritt("Ausmittigkeit in y (zur Mitte)", r"e_y = y_s - \frac{b}{2}", "e_y", ey, "mm")
        vz = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
        R = []
        for n, (sx, sy) in zip(NAMEN, vz):
            op = lambda s: "+" if s > 0 else "-"
            R.append(r.schritt(
                f"Auflagerkraft {n}",
                rf"R_{n} = \frac{{F_{{ges}}}}{{4}} {op(sx)} \frac{{F_{{ges}}\,e_x}}{{2a}} {op(sy)} \frac{{F_{{ges}}\,e_y}}{{2b}}",
                f"R_{n}", F_ges / 4 + sx * F_ges * ex / (2 * a) + sy * F_ges * ey / (2 * b), einheit))
        if nur_druck and min(R) < -1e-9 * F_ges:
            k = R.index(min(R))
            if innen:
                abgehoben = NAMEN[k]
                rest = [i for i in range(4) if i != k]
                R3 = _drei_punkte([E[i] for i in rest], F_ges, xs, ys)
                R = [0.0] * 4
                for i, v in zip(rest, R3):
                    R[i] = v
                for i in rest:
                    r.schritt(f"Auflagerkraft {NAMEN[i]} (Auflager {abgehoben} abgehoben)",
                              r"\sum F = 0,\ \sum M_x = 0,\ \sum M_y = 0", f"R_{NAMEN[i]}'", R[i], einheit)
    else:
        R = [0.0] * 4
        for i, n in enumerate(NAMEN):
            fx = (lambda x: 1 - x / a) if i in (0, 3) else (lambda x: x / a)
            fy = (lambda y: 1 - y / b) if i in (0, 1) else (lambda y: y / b)
            R[i] = sum(F * fx(x) * fy(y) for _, F, x, y in lasten)
            tx = r"\left(1 - \frac{x_i}{a}\right)" if i in (0, 3) else r"\frac{x_i}{a}"
            ty = r"\left(1 - \frac{y_i}{b}\right)" if i in (0, 1) else r"\frac{y_i}{b}"
            r.schritt(f"Auflagerkraft {n}", rf"R_{n} = \sum F_i\,{tx}\,{ty}", f"R_{n}", R[i], einheit)

    R_max = max(R)
    r.schritt("größte Auflagerkraft", r"R_{max} = \max(R_A,\ R_B,\ R_C,\ R_D)", "R_max", R_max, einheit)
    if R_zul > 0:
        r.nachweis("Tragfähigkeit der Auflager", R_zul / R_max if R_max > 0 else float("inf"), 1.0,
                   r"S = \frac{R_{zul}}{R_{max}}", f"S = {fmt(R_zul)} / {fmt(R_max)}")

    # Ergebnisse
    zug_da = min(R) < -1e-9 * F_ges
    r.kennwerte = [(f"Auflager {n}", f"{fmt(v)} {einheit}") for n, v in zip(NAMEN, R)]
    zeilen = []
    for n, (x, y), v in zip(NAMEN, E, R):
        N = v * f
        zeilen.append([n, f"{fmt(x)} / {fmt(y)}", fmt(N), fmt(N / 1000), fmt(N / 9.81),
                       f"{fmt(v / F_ges * 100)} %"])
    r.tabelle = {"titel": "Auflagerkräfte (positiv = Druck auf das Auflager)",
                 "spalten": ["Auflager", "Lage x / y in mm", "Kraft in N", "in kN", "in kg", "Anteil"],
                 "zeilen": zeilen, "markiert": R.index(R_max)}
    if not innen:
        r.hinweise.append("ACHTUNG: Die Resultierende aller Lasten liegt außerhalb der Auflagerfläche – "
                          "ohne Verankerung kippt der Rahmen! Die angegebenen Werte gelten nur mit verankerten "
                          "(zugfesten) Auflagern.")
    if abgehoben:
        r.hinweise.append(f"Auflager {abgehoben} würde Zug erhalten und hebt ab. Der Rahmen trägt deshalb nur "
                          f"auf drei Auflagern (statisch bestimmt). Soll {abgehoben} mittragen, Auflager "
                          f"unterfüttern bzw. nivellieren oder verankern.")
    elif zug_da:
        neg = ", ".join(n for n, v in zip(NAMEN, R) if v < 0)
        r.hinweise.append(f"Negative Auflagerkraft bei {neg}: dort entsteht Zug (Abheben). "
                          "Das Auflager muss verankert werden, sonst hebt es ab.")
    if steif:
        r.hinweise.append("Annahme steifer Rahmen: alle vier Auflager sind gleich nachgiebig und der Rahmen "
                          "verformt sich nicht – typisch für verwindungssteife Grundrahmen und Maschinen. "
                          "Bei vier Auflagern ist die Verteilung statisch unbestimmt: Ungenaue Höhen "
                          "(nicht nivelliert) verschieben die Lasten stark – im Grenzfall tragen nur zwei "
                          "diagonal gegenüberliegende Auflager.")
    else:
        r.hinweise.append("Annahme weicher Rahmen: jede Last wird mit dem Hebelgesetz erst in x-, dann in "
                          "y-Richtung auf die vier Ecken verteilt – typisch für verwindungsweiche Rahmen "
                          "und Stahlbau-Roste.")
    r.hinweise.append(f"Umrechnung mit g = 9,81 m/s² (1 kg ≙ 9,81 N). Koordinaten x/y ab Auflager A.")
    r.plot = {"typ": "auflager", "a": a, "b": b, "einheit": einheit, "steif": steif, "nur_druck": nur_druck,
              "R_zul": R_zul,
              "R": R, "abgehoben": abgehoben, "xs": xs, "ys": ys, "F": F_ges,
              "lasten": [{"name": n, "F": F, "x": x, "y": y} for n, F, x, y in lasten]}
    return r


# ---------------------------------------------------------------------------
# Träger mit mehreren Lasten (2 Lager oder Durchlaufträger über 3 Lager)
# ---------------------------------------------------------------------------

from .elemente import _kurve, _verlauf  # noqa: E402
from .formeln import _querschnitt_eingaben, _werkstoff_eingaben  # noqa: E402

LAGERUNGEN = ["2 Lager (Einfeldträger, auch mit Kragarm)", "3 Lager (Durchlaufträger, 2 Felder)"]


def _statisch_bestimmt(L, xa, xb, q, lasten):
    """Auflagerkräfte bei zwei Lagern; lasten = [(F, x)] nach unten positiv, q in N/mm über die ganze Länge."""
    mom = sum(F * (x - xa) for F, x in lasten) + q * L * (L / 2 - xa)
    Rb = mom / (xb - xa)
    Ra = sum(F for F, _ in lasten) + q * L - Rb
    return Ra, Rb


def _schnitt(xs, L, q, kraefte):
    """Q(x) und M(x) [N, N·mm] aus allen Kräften (Lagerkräfte nach oben negativ eingegeben)."""
    Q, M = [], []
    for x in xs:
        Q.append(-sum(F for F, xf in kraefte if xf <= x + 1e-9) - q * x)
        M.append(-sum(F * (x - xf) for F, xf in kraefte if xf <= x) - q * x * x / 2)
    return Q, M


def _biegelinie(xs, M, EI, lager):
    """w(x) nach unten positiv aus w'' = −M/EI mit w = 0 an zwei Lagern."""
    phi, w = [0.0], [0.0]
    for i in range(1, len(xs)):
        h = xs[i] - xs[i - 1]
        phi.append(phi[-1] - (M[i] + M[i - 1]) / 2 * h / EI)
        w.append(w[-1] + (phi[-1] + phi[-2]) / 2 * h)
    def bei(x):
        for i in range(1, len(xs)):
            if xs[i] >= x:
                u = (x - xs[i - 1]) / ((xs[i] - xs[i - 1]) or 1)
                return w[i - 1] + (w[i] - w[i - 1]) * u
        return w[-1]
    (x1, x2) = lager
    w1, w2 = bei(x1), bei(x2)
    k = (w2 - w1) / (x2 - x1)
    return [wi - (w1 + k * (x - x1)) for wi, x in zip(w, xs)]


def traeger(L: float, lagerung: str, xA: float, xB: float, xC: float, q: float, lasten, quer, werk, S_erf: float = 1.5) -> Rechnung:
    """L, x in mm; q in N/mm; lasten = [(F in N, x in mm)]."""
    drei = lagerung == LAGERUNGEN[1]
    lager = sorted([xA, xB, xC] if drei else [xA, xB])
    if any(not 0 <= x <= L for x in lager) or len(set(round(x, 6) for x in lager)) < len(lager):
        raise ValueError("Die Lager müssen auf dem Träger (0 … L) an verschiedenen Stellen liegen.")
    for F, x in lasten:
        if not 0 <= x <= L:
            raise ValueError("Alle Lasten müssen auf dem Träger liegen (0 ≤ x ≤ L).")
    r = Rechnung(f"Träger – {'Durchlaufträger' if drei else 'Einfeldträger'}")
    r.eingabe("Trägerlänge", "L", L, "mm")
    r.eingabe("Lagerung", "", lagerung)
    r.eingabe("Lagerstellen", "x", " / ".join(fmt(x) for x in lager), "mm")
    if q:
        r.eingabe("Streckenlast (ganze Länge)", "q", q, "N/mm")
    for i, (F, x) in enumerate(lasten, 1):
        r.eingabe(f"Einzellast F{i} bei x = {fmt(x)} mm", f"F_{i}", F, "N")
    _querschnitt_eingaben(r, quer)
    _werkstoff_eingaben(r, werk)
    EI = werk.E * quer.Iy
    xs = sorted(set([L * i / 600 for i in range(601)] + [x for _, x in lasten] + lager))
    namen = "ABC"
    S = r.schritt
    if not drei:
        Ra, Rb = _statisch_bestimmt(L, lager[0], lager[1], q, lasten)
        R = [Ra, Rb]
        S("Auflagerkraft B (Momente um A)", r"F_B = \frac{\sum F_i\,(x_i - x_A) + q\,L\,(L/2 - x_A)}{x_B - x_A}", "F_B", Rb, "N")
        S("Auflagerkraft A", r"F_A = \sum F_i + q\,L - F_B", "F_A", Ra, "N")
    else:
        a, b, c = lager
        _, M0 = _schnitt(xs, L, q, [(F, x) for F, x in lasten] + [(-v, xl) for v, xl in zip(_statisch_bestimmt(L, a, c, q, lasten), (a, c))])
        w0 = _biegelinie(xs, M0, EI, (a, c))
        R1 = _statisch_bestimmt(L, a, c, 0, [(1.0, b)])
        _, M1 = _schnitt(xs, L, 0, [(1.0, b), (-R1[0], a), (-R1[1], c)])
        w1 = _biegelinie(xs, M1, EI, (a, c))
        ib = xs.index(b)
        Rb = w0[ib] / w1[ib]
        Ra, Rc = _statisch_bestimmt(L, a, c, q, lasten + [(-Rb, b)])
        R = [Ra, Rb, Rc]
        S("Mittlere Lagerkraft aus Verträglichkeit (Durchbiegung am Mittellager = 0)",
          r"F_B = \frac{w_{0,B}}{\delta_{BB}}", "F_B", Rb, "N",
          f"w0,B = {fmt(w0[ib])} mm (ohne Lager B), δBB = {fmt(w1[ib])} mm/N")
        S("Auflagerkraft A", r"F_A = \frac{\sum F_i\,(x_C - x_i) + q\,L\,(x_C - L/2) - F_B\,(x_C - x_B)}{x_C - x_A}", "F_A", Ra, "N")
        S("Auflagerkraft C", r"F_C = \sum F_i + q\,L - F_A - F_B", "F_C", Rc, "N")
    kraefte = [(F, x) for F, x in lasten] + [(-v, xl) for v, xl in zip(R, lager)]
    Qs, Ms = _schnitt(xs, L, q, kraefte)
    ws = _biegelinie(xs, Ms, EI, (lager[0], lager[-1]))
    i_m = max(range(len(xs)), key=lambda i: abs(Ms[i]))
    Mmax = abs(Ms[i_m])
    S("größtes Biegemoment", r"M_{max} = \max|M(x)|", "M_max", Mmax / 1000, "N·m", f"bei x = {fmt(xs[i_m])} mm")
    S("größte Querkraft", r"Q_{max} = \max|Q(x)|", "Q_max", max(abs(v) for v in Qs), "N")
    sb = S("Biegespannung", r"\sigma_b = \frac{M_{max}}{W_y}", r"\sigma_b", Mmax / quer.Wy, "N/mm²")
    i_w = max(range(len(xs)), key=lambda i: abs(ws[i]))
    f = S("größte Durchbiegung", r"f_{max} = \max|w(x)|", "f_max", abs(ws[i_w]), "mm", f"bei x = {fmt(xs[i_w])} mm")
    r.nachweis("Biegespannung gegen Fließen", werk.Re / sb if sb else float("inf"), S_erf, r"S = \frac{R_e}{\sigma_b}",
               f"S = {fmt(werk.Re)} / {fmt(sb)}")
    feld = max(lager[i + 1] - lager[i] for i in range(len(lager) - 1))
    r.kennwerte = [(f"Lager {n}", f"{fmt(v)} N") for n, v in zip(namen, R)] + [
        ("M_max", f"{fmt(Mmax / 1000)} N·m"), ("Durchbiegung", f"{fmt(f)} mm (L/{fmt(feld / f) if f > 0 else '∞'})")]
    r.hinweise.append("Konstanter Querschnitt, Biegung um die y-Achse, Eigengewicht nicht automatisch enthalten "
                      "(als Streckenlast q eingeben: Stahl-Träger q ≈ kg/m · 0,00981 N/mm). Übliche Grenze für die "
                      "Durchbiegung: L/300 (Stahlbau), Maschinenbau oft L/1000 oder strenger.")
    if any(v < 0 for v in R):
        r.hinweise.append("Ein Lager erhält eine negative Kraft (abhebend) – es muss Zug aufnehmen können.")
    step = max(1, len(xs) // 300)
    sel = list(range(0, len(xs), step)) + [len(xs) - 1]
    X = [xs[i] for i in sel]
    r.plot = _verlauf("Querkraft, Moment und Biegelinie", "x in mm", [
        {"titel": "Querkraft Q", "einheit": "N", "fuellen": True, "kurven": [_kurve("Q", X, [Qs[i] for i in sel])]},
        {"titel": "Biegemoment M", "einheit": "N·m", "fuellen": True, "kurven": [_kurve("M", X, [Ms[i] / 1000 for i in sel], farbe=1)]},
        {"titel": "Biegelinie (Durchbiegung)", "einheit": "mm", "fuellen": True, "kurven": [_kurve("w", X, [-ws[i] for i in sel], farbe=2)]},
    ], xname="x", xeinheit="mm", marken=[{"x": x, "text": f"Lager {n}"} for n, x in zip(namen, lager)])
    return r


# ---------------------------------------------------------------------------
# Gesamtschwerpunkt aus mehreren Teilen
# ---------------------------------------------------------------------------

def schwerpunkt(teile) -> Rechnung:
    """teile = [(Name, m in kg, x, y, z in mm)]."""
    teile = [t for t in teile if t[1] != 0]
    if not teile:
        raise ValueError("Mindestens ein Teil braucht eine Masse.")
    r = Rechnung("Gesamtschwerpunkt")
    for n, m, x, y, z in teile:
        r.eingabe(n, "", f"m = {fmt(m)} kg bei x = {fmt(x)}, y = {fmt(y)}, z = {fmt(z)} mm")
    S = r.schritt
    mg = S("Gesamtmasse", r"m_{ges} = \sum m_i", "m_ges", sum(t[1] for t in teile), "kg")
    if mg <= 0:
        raise ValueError("Die Gesamtmasse muss größer als 0 sein.")
    xs = S("Schwerpunkt x", r"x_s = \frac{\sum m_i\,x_i}{m_{ges}}", "x_s", sum(t[1] * t[2] for t in teile) / mg, "mm")
    ys = S("Schwerpunkt y", r"y_s = \frac{\sum m_i\,y_i}{m_{ges}}", "y_s", sum(t[1] * t[3] for t in teile) / mg, "mm")
    zs = S("Schwerpunkt z", r"z_s = \frac{\sum m_i\,z_i}{m_{ges}}", "z_s", sum(t[1] * t[4] for t in teile) / mg, "mm")
    r.kennwerte = [("Gesamtmasse", f"{fmt(mg)} kg"), ("x_s", f"{fmt(xs)} mm"), ("y_s", f"{fmt(ys)} mm"), ("z_s", f"{fmt(zs)} mm")]
    r.tabelle = {"titel": "Teile", "spalten": ["Teil", "m in kg", "x", "y", "z", "m·x", "m·y", "m·z"],
                 "zeilen": [[n, fmt(m), fmt(x), fmt(y), fmt(z), fmt(m * x), fmt(m * y), fmt(m * z)] for n, m, x, y, z in teile],
                 "markiert": None}
    r.hinweise.append("Statt Massen können auch Flächen (Flächenschwerpunkt) oder Volumen eingegeben werden – "
                      "die Rechnung ist dieselbe. Ausschnitte/Bohrungen mit negativem Wert eingeben.")
    from .geometrie import _bogen, _skizze
    mmax = max(abs(t[1]) for t in teile)
    alle = [(t[2], t[3]) for t in teile] + [(xs, ys)]
    spann = max(max(p[0] for p in alle) - min(p[0] for p in alle), max(p[1] for p in alle) - min(p[1] for p in alle)) or 100
    fl, pk = [], []
    for n, m, x, y, z in teile:
        rr = spann * 0.04 + spann * 0.08 * math.sqrt(abs(m) / mmax)
        fl.append({"pfade": [_bogen(x, y, rr, 0, 360, 48)], "ton": 0.75 if m > 0 else 0.05, "rand": True})
        pk.append({"p": [x - rr, y + rr * 1.05], "text": f"{n} ({fmt(m)} kg)"})
    k = spann * 0.08
    pk.append({"p": [xs + k * 0.3, ys - k * 0.9], "text": "S"})
    r.plot = _skizze("Draufsicht x-y (Kreisgröße ~ Masse)", [f"S = ({fmt(xs)} | {fmt(ys)} | {fmt(zs)}) mm", f"m = {fmt(mg)} kg"],
                     flaechen=fl, linien=[[[xs - k, ys - k], [xs + k, ys + k]], [[xs - k, ys + k], [xs + k, ys - k]]],
                     hilfs=[[[xs, ys - 2 * k], [xs, ys + 2 * k]], [[xs - 2 * k, ys], [xs + 2 * k, ys]]], punkte=pk)
    return r


# ---------------------------------------------------------------------------
# Anschlagmittel (Seile, Ketten, Hebebänder)
# ---------------------------------------------------------------------------

STRAENGE = ["1 Strang", "2 Stränge", "3 Stränge", "4 Stränge"]


def anschlag(m: float, straenge: str, beta: float, wll: float = 0.0) -> Rechnung:
    """m in kg, β Neigungswinkel zur Senkrechten in °, wll Tragfähigkeit eines Einzelstrangs in kg (0 = ohne Prüfung)."""
    n = STRAENGE.index(straenge) + 1
    if n == 1:
        beta = 0.0
    if beta > 60:
        raise ValueError("Neigungswinkel über 60° sind für Anschlagmittel nicht zulässig.")
    r = Rechnung(f"Anschlagmittel – {straenge}")
    r.eingabe("Lastmasse", "m", m, "kg")
    r.eingabe("Anzahl Stränge", "n", n)
    r.eingabe("Neigungswinkel zur Senkrechten", "β", beta, "°")
    S = r.schritt
    FG = S("Gewichtskraft", r"F_G = m\,g", "F_G", m * 9.81, "N")
    ntr = S("tragende Stränge (rechnerisch, EN 818-4)", r"n_{tr} = \min(n, 3)\ \mathrm{bzw.}\ 2", "n_tr", 1 if n == 1 else 2 if n == 2 else 3)
    Fs = S("Strangkraft (gleichmäßig verteilt)", r"F_S = \frac{F_G}{n_{tr}\,\cos\beta}", "F_S", FG / (ntr * math.cos(math.radians(beta))), "N")
    if n == 1:
        Mf = 1.0
    elif n == 2:
        Mf = 1.4 if beta <= 45 else 1.0
    else:
        Mf = 2.1 if beta <= 45 else 1.5
    S("Neigungsfaktor (Tragfähigkeitsfaktor)", r"M = n_{tr}\cdot\cos 45^\circ\ \mathrm{bzw.}\ \cos 60^\circ", "M", Mf)
    werf = S("erforderliche Tragfähigkeit je Strang", r"WLL_{erf} = \frac{m}{M}", "WLL_erf", m / Mf, "kg")
    if wll > 0:
        r.eingabe("Tragfähigkeit Einzelstrang (WLL)", "WLL", wll, "kg")
        r.nachweis("Tragfähigkeit Anschlagmittel", wll * Mf / m, 1.0, r"S = \frac{M\,WLL}{m}", f"S = {fmt(Mf)} · {fmt(wll)} / {fmt(m)}")
    r.kennwerte = [("Strangkraft", f"{fmt(Fs / 1000)} kN"), ("entspricht", f"{fmt(Fs / 9.81)} kg je Strang"),
                   ("WLL je Strang erforderlich", f"≥ {fmt(werf)} kg")]
    r.hinweise.append("Tragfähigkeitsfaktoren nach EN 818-4 / EN 1492: 2 Stränge 1,4 (β ≤ 45°) bzw. 1,0 (45–60°); "
                      "3 und 4 Stränge 2,1 bzw. 1,5 – bei 4 Strängen tragen rechnerisch nur 3. Bei unsymmetrischer "
                      "Last oder ungleichen Stranglängen nur 2 tragende Stränge ansetzen.")
    r.hinweise.append("Schnürgang (Würgen) vermindert die Tragfähigkeit auf etwa 80 %. Kanten schützen.")
    from .geometrie import _mass, _skizze
    h = 1000.0
    w = h * math.tan(math.radians(beta)) if n > 1 else 0
    box = [[-max(w, 300) * 1.1, -300], [max(w, 300) * 1.1, -300], [max(w, 300) * 1.1, 0], [-max(w, 300) * 1.1, 0]]
    lin = [[[0, h], [0, h + 150]]] + ([[[0, h], [-w, 0]], [[0, h], [w, 0]]] if n > 1 else [[[0, h], [0, 0]]])
    r.plot = _skizze(f"{straenge}, β = {fmt(beta)}°", [f"Strangkraft {fmt(Fs / 1000)} kN", f"WLL ≥ {fmt(werf)} kg"],
                     flaechen=[{"pfade": [box], "ton": 0.6, "rand": True}], linien=lin,
                     hilfs=[[[0, 0], [0, h]]], punkte=[{"p": [10, h * 0.5], "text": f"β = {fmt(beta)}°"},
                                                       {"p": [-100, -180], "text": f"m = {fmt(m)} kg"},
                                                       {"p": [w * 0.55 + 20, h * 0.45], "text": f"F_S = {fmt(Fs / 1000)} kN"}])
    return r
