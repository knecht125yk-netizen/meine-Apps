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
