"""Geometrie: Flächen (Fläche, Umfang) und Körper (Volumen, Oberfläche, Masse).

Zu jeder Form gibt es eine maßstäbliche Skizze (Plot-Typ „skizze“). Körper werden als
Parallelprojektion von schräg oben gezeichnet – sichtbare Kanten durchgezogen, verdeckte
gestrichelt, die Flächen schattiert.
"""
from __future__ import annotations

import math
from typing import Dict, List

from .rechnung import Rechnung, fmt

PI = math.pi

# ---------------------------------------------------------------------------
# Formen und ihre Eingaben (Schlüssel → Bezeichnung)
# ---------------------------------------------------------------------------

FLAECHEN: Dict[str, Dict[str, str]] = {
    "Kreis": {"D": "Durchmesser D"},
    "Kreisring": {"D": "Außendurchmesser D", "d": "Innendurchmesser d"},
    "Quadrat": {"a": "Seitenlänge a"},
    "Rechteck": {"a": "Länge a", "b": "Breite b"},
    "Dreieck (Grundseite & Höhe)": {"a": "Grundseite g", "h": "Höhe h"},
    "Dreieck (drei Seiten)": {"a": "Seite a", "b": "Seite b", "c": "Seite c (Grundseite)"},
    "Rechtwinkliges Dreieck": {"a": "Kathete a", "b": "Kathete b"},
    "Trapez (gleichschenklig)": {"a": "Grundseite a (unten)", "c": "Seite c (oben)", "h": "Höhe h"},
    "Parallelogramm": {"a": "Grundseite a", "b": "Seite b", "h": "Höhe h"},
    "Raute": {"a": "Diagonale e", "b": "Diagonale f"},
    "Kreisausschnitt (Sektor)": {"r": "Radius r", "alpha": "Winkel α"},
    "Kreisabschnitt (Segment)": {"r": "Radius r", "alpha": "Mittelpunktswinkel α"},
    "Ellipse": {"a": "Länge (große Achse) a", "b": "Breite (kleine Achse) b"},
    "Langloch": {"a": "Gesamtlänge L", "b": "Breite B"},
    "Regelmäßiges Vieleck": {"n": "Eckenzahl n", "a": "Seitenlänge a"},
    "Sechskant (Schlüsselweite)": {"sw": "Schlüsselweite SW"},
}

KOERPER: Dict[str, Dict[str, str]] = {
    "Zylinder / Rundstab": {"D": "Durchmesser D", "h": "Länge / Höhe h"},
    "Rohr (Hohlzylinder)": {"D": "Außendurchmesser D", "d": "Innendurchmesser d", "h": "Länge h"},
    "Quader / Platte / Flachstahl": {"a": "Länge a", "b": "Breite b", "h": "Höhe / Dicke h"},
    "Würfel": {"a": "Kantenlänge a"},
    "Rechteckrohr / Vierkantrohr": {"a": "Außenmaß a", "b": "Außenmaß b", "t": "Wandstärke t", "h": "Länge h"},
    "Sechskantstab (Schlüsselweite)": {"sw": "Schlüsselweite SW", "h": "Länge h"},
    "Kugel": {"D": "Durchmesser D"},
    "Kegel": {"D": "Grundkreis-Ø D", "h": "Höhe h"},
    "Kegelstumpf": {"D": "großer Durchmesser D", "d": "kleiner Durchmesser d", "h": "Höhe h"},
    "Pyramide (rechteckig)": {"a": "Grundseite a", "b": "Grundseite b", "h": "Höhe h"},
    "Ring / Torus (z. B. O-Ring)": {"D": "mittlerer Ringdurchmesser D", "d": "Schnurstärke d"},
}

EIGENE_DICHTE = "Eigene Dichte eingeben"
DICHTEN = {
    "Stahl – 7,85 g/cm³": 7.85, "Edelstahl – 7,9 g/cm³": 7.9, "Gusseisen (GJL) – 7,2 g/cm³": 7.2,
    "Aluminium – 2,7 g/cm³": 2.7, "Messing – 8,5 g/cm³": 8.5, "Kupfer – 8,9 g/cm³": 8.9,
    "Bronze – 8,8 g/cm³": 8.8, "Titan – 4,5 g/cm³": 4.5, "POM – 1,41 g/cm³": 1.41,
    "PA 6 – 1,14 g/cm³": 1.14, "PE – 0,95 g/cm³": 0.95, "PVC – 1,4 g/cm³": 1.4, "PTFE – 2,2 g/cm³": 2.2,
    "Holz (Fichte) – 0,47 g/cm³": 0.47, "Holz (Buche) – 0,72 g/cm³": 0.72, "Beton – 2,4 g/cm³": 2.4,
    "Glas – 2,5 g/cm³": 2.5, "Wasser – 1,0 g/cm³": 1.0, EIGENE_DICHTE: None,
}


def _pos(werte: dict, *keys):
    for k in keys:
        if werte[k] <= 0:
            raise ValueError("Alle Maße müssen größer als 0 sein.")


def _flaeche_text(A_mm2: float) -> str:
    if A_mm2 >= 1e6:
        return f"{fmt(A_mm2 / 1e6)} m²"
    return f"{fmt(A_mm2 / 100)} cm²"


def _volumen_text(V_mm3: float) -> str:
    if V_mm3 >= 1e9:
        return f"{fmt(V_mm3 / 1e9)} m³"
    if V_mm3 >= 1e6:
        return f"{fmt(V_mm3 / 1e6)} dm³ (Liter)"
    return f"{fmt(V_mm3 / 1e3)} cm³"


def _masse_text(m_kg: float) -> str:
    if m_kg >= 1000:
        return f"{fmt(m_kg / 1000)} t"
    if m_kg < 1:
        return f"{fmt(m_kg * 1000)} g"
    return f"{fmt(m_kg)} kg"


# ---------------------------------------------------------------------------
# Skizzen-Bausteine (2D)
# ---------------------------------------------------------------------------

def _bogen(cx, cy, r, w0, w1, n=None):
    """Kreisbogen von w0 bis w1 (Grad, gegen den Uhrzeigersinn)."""
    n = n or max(8, int(abs(w1 - w0) / 4))
    return [[cx + r * math.cos(math.radians(w0 + (w1 - w0) * i / n)),
             cy + r * math.sin(math.radians(w0 + (w1 - w0) * i / n))] for i in range(n + 1)]


def _mass(von, bis, text, abstand):
    return {"von": [float(von[0]), float(von[1])], "bis": [float(bis[0]), float(bis[1])], "text": text,
            "abstand": float(abstand)}


def _skizze(titel, info, flaechen=(), linien=(), verdeckt=(), hilfs=(), masse=(), punkte=(), raum=False):
    return {"typ": "skizze", "titel": titel, "info": list(info), "raum": raum,
            "flaechen": list(flaechen), "linien": [list(map(list, l)) for l in linien],
            "verdeckt": [list(map(list, l)) for l in verdeckt], "hilfs": [list(map(list, l)) for l in hilfs],
            "masse": list(masse), "punkte": list(punkte)}


# ---------------------------------------------------------------------------
# Flächen
# ---------------------------------------------------------------------------

def flaeche(form: str, w: dict) -> Rechnung:
    if form not in FLAECHEN:
        raise ValueError(f"Unbekannte Form: {form}")
    felder = FLAECHEN[form]
    _pos(w, *[k for k in felder])
    r = Rechnung(f"Fläche – {form}")
    r.eingabe("Form", "", form)
    for k, label in felder.items():
        r.eingabe(label, "", w[k], "°" if k == "alpha" else ("" if k == "n" else "mm"))
    m = lambda x: fmt(x)
    S = r.schritt
    extra = []          # weitere Kennwerte (Bezeichnung, Text)
    hilfs, masse_, punkte, linien = [], [], [], []
    U = None
    if form == "Kreis":
        D = w["D"]
        A = S("Fläche", r"A = \frac{\pi\,D^2}{4}", "A", PI * D * D / 4, "mm²")
        U = S("Umfang", r"U = \pi\,D", "U", PI * D, "mm")
        S("Radius", r"r = \frac{D}{2}", "r", D / 2, "mm")
        umriss = [_bogen(0, 0, D / 2, 0, 360, 96)]
        masse_ = [_mass([-D / 2, 0], [D / 2, 0], f"D = {m(D)}", 0)]
        hilfs = [[[-D / 2 * 1.15, 0], [D / 2 * 1.15, 0]], [[0, -D / 2 * 1.15], [0, D / 2 * 1.15]]]
    elif form == "Kreisring":
        D, d = w["D"], w["d"]
        if d >= D:
            raise ValueError("Der Innendurchmesser d muss kleiner als der Außendurchmesser D sein.")
        A = S("Fläche", r"A = \frac{\pi\,(D^2 - d^2)}{4}", "A", PI * (D * D - d * d) / 4, "mm²")
        U = S("Umfang außen", r"U_a = \pi\,D", "U_a", PI * D, "mm")
        S("Umfang innen", r"U_i = \pi\,d", "U_i", PI * d, "mm")
        S("Wandstärke", r"s = \frac{D - d}{2}", "s", (D - d) / 2, "mm")
        umriss = [_bogen(0, 0, D / 2, 0, 360, 96), _bogen(0, 0, d / 2, 0, 360, 96)]
        masse_ = [_mass([-D / 2, -D / 2], [D / 2, -D / 2], f"D = {m(D)}", -D * 0.12),
                  _mass([-d / 2, 0], [d / 2, 0], f"d = {m(d)}", 0)]
        hilfs = [[[-D / 2 * 1.15, 0], [D / 2 * 1.15, 0]], [[0, -D / 2 * 1.15], [0, D / 2 * 1.15]]]
    elif form == "Quadrat":
        a = w["a"]
        A = S("Fläche", r"A = a^2", "A", a * a, "mm²")
        U = S("Umfang", r"U = 4\,a", "U", 4 * a, "mm")
        S("Diagonale", r"e = a\,\sqrt{2}", "e", a * math.sqrt(2), "mm")
        umriss = [[[0, 0], [a, 0], [a, a], [0, a]]]
        hilfs = [[[0, 0], [a, a]]]
        masse_ = [_mass([0, 0], [a, 0], f"a = {m(a)}", -a * 0.12)]
    elif form == "Rechteck":
        a, b = w["a"], w["b"]
        A = S("Fläche", r"A = a\,b", "A", a * b, "mm²")
        U = S("Umfang", r"U = 2\,(a + b)", "U", 2 * (a + b), "mm")
        S("Diagonale", r"e = \sqrt{a^2 + b^2}", "e", math.hypot(a, b), "mm")
        umriss = [[[0, 0], [a, 0], [a, b], [0, b]]]
        hilfs = [[[0, 0], [a, b]]]
        k = max(a, b) * 0.1
        masse_ = [_mass([0, 0], [a, 0], f"a = {m(a)}", -k), _mass([a, 0], [a, b], f"b = {m(b)}", -k)]
    elif form == "Dreieck (Grundseite & Höhe)":
        g, h = w["a"], w["h"]
        A = S("Fläche", r"A = \frac{g\,h}{2}", "A", g * h / 2, "mm²")
        umriss = [[[0, 0], [g, 0], [g / 2, h]]]
        hilfs = [[[g / 2, 0], [g / 2, h]]]
        k = max(g, h) * 0.1
        masse_ = [_mass([0, 0], [g, 0], f"g = {m(g)}", -k), _mass([g / 2, 0], [g / 2, h], f"h = {m(h)}", 0)]
        r.hinweise.append("Die Fläche hängt nur von Grundseite und Höhe ab – die Spitze darf irgendwo auf der "
                          "Höhe h liegen. Für den Umfang werden alle drei Seiten benötigt (Form „drei Seiten“).")
    elif form == "Dreieck (drei Seiten)":
        a, b, c = w["a"], w["b"], w["c"]
        if a + b <= c or a + c <= b or b + c <= a:
            raise ValueError("Mit diesen Seiten gibt es kein Dreieck: jede Seite muss kürzer sein als die "
                             "Summe der beiden anderen.")
        s = S("halber Umfang", r"s = \frac{a + b + c}{2}", "s", (a + b + c) / 2, "mm")
        A = S("Fläche (Satz des Heron)", r"A = \sqrt{s\,(s - a)\,(s - b)\,(s - c)}", "A",
              math.sqrt(max(0.0, s * (s - a) * (s - b) * (s - c))), "mm²")
        U = S("Umfang", r"U = a + b + c", "U", a + b + c, "mm")
        hc = S("Höhe auf c", r"h_c = \frac{2\,A}{c}", "h_c", 2 * A / c, "mm")
        al = S("Winkel α (gegenüber a)", r"\alpha = \arccos\frac{b^2 + c^2 - a^2}{2\,b\,c}", r"\alpha",
               math.degrees(math.acos((b * b + c * c - a * a) / (2 * b * c))), "°")
        be = S("Winkel β (gegenüber b)", r"\beta = \arccos\frac{a^2 + c^2 - b^2}{2\,a\,c}", r"\beta",
               math.degrees(math.acos((a * a + c * c - b * b) / (2 * a * c))), "°")
        S("Winkel γ (gegenüber c)", r"\gamma = 180^\circ - \alpha - \beta", r"\gamma", 180 - al - be, "°")
        x = (b * b + c * c - a * a) / (2 * c)
        umriss = [[[0, 0], [c, 0], [x, hc]]]
        hilfs = [[[x, 0], [x, hc]]] + ([[[0, 0], [x, 0]]] if x < 0 else []) + ([[[c, 0], [x, 0]]] if x > c else [])
        k = max(a, b, c) * 0.1
        masse_ = [_mass([0, 0], [c, 0], f"c = {m(c)}", -k), _mass([c, 0], [x, hc], f"a = {m(a)}", -k * 0.8),
                  _mass([x, hc], [0, 0], f"b = {m(b)}", -k * 0.8)]
        punkte = [{"p": [0, 0], "text": "A"}, {"p": [c, 0], "text": "B"}, {"p": [x, hc], "text": "C"}]
    elif form == "Rechtwinkliges Dreieck":
        a, b = w["a"], w["b"]
        c = S("Hypotenuse (Pythagoras)", r"c = \sqrt{a^2 + b^2}", "c", math.hypot(a, b), "mm")
        A = S("Fläche", r"A = \frac{a\,b}{2}", "A", a * b / 2, "mm²")
        U = S("Umfang", r"U = a + b + c", "U", a + b + c, "mm")
        S("Winkel α (gegenüber a)", r"\alpha = \arctan\frac{a}{b}", r"\alpha", math.degrees(math.atan2(a, b)), "°")
        S("Winkel β (gegenüber b)", r"\beta = 90^\circ - \alpha", r"\beta", 90 - math.degrees(math.atan2(a, b)), "°")
        S("Höhe auf c", r"h_c = \frac{a\,b}{c}", "h_c", a * b / c, "mm")
        umriss = [[[0, 0], [b, 0], [b, a]]]
        q = min(a, b) * 0.12
        linien = [[[b - q, 0], [b - q, q], [b, q]]]
        k = max(a, b) * 0.1
        masse_ = [_mass([0, 0], [b, 0], f"b = {m(b)}", -k), _mass([b, 0], [b, a], f"a = {m(a)}", -k),
                  _mass([b, a], [0, 0], f"c = {m(c)}", -k * 0.6)]
    elif form == "Trapez (gleichschenklig)":
        a, c, h = w["a"], w["c"], w["h"]
        A = S("Fläche", r"A = \frac{(a + c)\,h}{2}", "A", (a + c) * h / 2, "mm²")
        d = S("Schenkellänge", r"d = \sqrt{h^2 + \left(\frac{a - c}{2}\right)^2}", "d",
              math.hypot(h, (a - c) / 2), "mm")
        U = S("Umfang", r"U = a + c + 2\,d", "U", a + c + 2 * d, "mm")
        S("Mittellinie", r"m = \frac{a + c}{2}", "m", (a + c) / 2, "mm")
        o = (a - c) / 2
        umriss = [[[0, 0], [a, 0], [a - o, h], [o, h]]]
        k = max(a, c, h) * 0.1
        masse_ = [_mass([0, 0], [a, 0], f"a = {m(a)}", -k), _mass([a - o, h], [o, h], f"c = {m(c)}", -k),
                  _mass([max(a, a - o), 0], [max(a, a - o), h], f"h = {m(h)}", -k)]
    elif form == "Parallelogramm":
        a, b, h = w["a"], w["b"], w["h"]
        if h > b:
            raise ValueError("Die Höhe h darf nicht größer als die Seite b sein.")
        A = S("Fläche", r"A = a\,h", "A", a * h, "mm²")
        U = S("Umfang", r"U = 2\,(a + b)", "U", 2 * (a + b), "mm")
        al = S("Winkel α", r"\alpha = \arcsin\frac{h}{b}", r"\alpha", math.degrees(math.asin(h / b)), "°")
        o = math.sqrt(max(0.0, b * b - h * h))
        umriss = [[[0, 0], [a, 0], [a + o, h], [o, h]]]
        hilfs = [[[o, 0], [o, h]]]
        k = max(a, b) * 0.1
        masse_ = [_mass([0, 0], [a, 0], f"a = {m(a)}", -k), _mass([o, 0], [o, h], f"h = {m(h)}", 0),
                  _mass([a, 0], [a + o, h], f"b = {m(b)}", -k)]
    elif form == "Raute":
        e, f = w["a"], w["b"]
        A = S("Fläche", r"A = \frac{e\,f}{2}", "A", e * f / 2, "mm²")
        s = S("Seitenlänge", r"a = \sqrt{\left(\frac{e}{2}\right)^2 + \left(\frac{f}{2}\right)^2}", "a",
              math.hypot(e / 2, f / 2), "mm")
        U = S("Umfang", r"U = 4\,a", "U", 4 * s, "mm")
        umriss = [[[-e / 2, 0], [0, -f / 2], [e / 2, 0], [0, f / 2]]]
        hilfs = [[[-e / 2, 0], [e / 2, 0]], [[0, -f / 2], [0, f / 2]]]
        k = max(e, f) * 0.1
        masse_ = [_mass([-e / 2, 0], [e / 2, 0], f"e = {m(e)}", -f / 2 - k),
                  _mass([0, -f / 2], [0, f / 2], f"f = {m(f)}", -e / 2 - k)]
    elif form in ("Kreisausschnitt (Sektor)", "Kreisabschnitt (Segment)"):
        rr, al = w["r"], w["alpha"]
        if al > 360:
            raise ValueError("Der Winkel α darf höchstens 360° betragen.")
        rad = math.radians(al)
        bog = S("Bogenlänge", r"b = \frac{\pi\,r\,\alpha}{180^\circ}", "b", PI * rr * al / 180, "mm")
        sehne = S("Sehnenlänge", r"s = 2\,r\,\sin\frac{\alpha}{2}", "s", 2 * rr * math.sin(rad / 2), "mm")
        w0, w1 = 90 - al / 2, 90 + al / 2
        if form.startswith("Kreisausschnitt"):
            A = S("Fläche", r"A = \frac{\pi\,r^2\,\alpha}{360^\circ}", "A", PI * rr * rr * al / 360, "mm²")
            U = S("Umfang", r"U = 2\,r + b", "U", 2 * rr + bog, "mm")
            umriss = [[[0, 0]] + _bogen(0, 0, rr, w0, w1)]
            masse_ = [_mass([0, 0], _bogen(0, 0, rr, w0, w0, 1)[0], f"r = {m(rr)}", -rr * 0.08)]
        else:
            hs = S("Höhe des Abschnitts", r"h = r\,\left(1 - \cos\frac{\alpha}{2}\right)", "h",
                   rr * (1 - math.cos(rad / 2)), "mm")
            A = S("Fläche", r"A = \frac{r^2}{2}\,\left(\hat{\alpha} - \sin\alpha\right)", "A",
                  rr * rr / 2 * (rad - math.sin(rad)), "mm²")
            U = S("Umfang", r"U = b + s", "U", bog + sehne, "mm")
            umriss = [_bogen(0, 0, rr, w0, w1)]
            hilfs = [[[0, 0], _bogen(0, 0, rr, w0, w0, 1)[0]], [[0, 0], _bogen(0, 0, rr, w1, w1, 1)[0]],
                     [[0, rr * math.cos(rad / 2)], [0, rr]]]
            masse_ = [_mass(_bogen(0, 0, rr, w0, w0, 1)[0], _bogen(0, 0, rr, w1, w1, 1)[0], f"s = {m(sehne)}",
                            rr * 0.12 if al < 180 else -rr * 0.12)]
            r.hinweise.append("α̂ ist der Winkel im Bogenmaß: α̂ = α · π / 180°.")
        punkte = [{"p": [0, 0], "text": "M"}]
        linien = [_bogen(0, 0, rr * 0.25, w0, w1)]
        punkte.append({"p": [0, rr * 0.33], "text": f"α = {m(al)}°"})
    elif form == "Ellipse":
        a, b = w["a"], w["b"]
        ha, hb = max(a, b) / 2, min(a, b) / 2
        A = S("Fläche", r"A = \frac{\pi\,a\,b}{4}", "A", PI * a * b / 4, "mm²")
        lam = (ha - hb) / (ha + hb)
        U = S("Umfang (Näherung nach Ramanujan)",
              r"U \approx \frac{\pi\,(a + b)}{2}\,\left(1 + \frac{3\lambda^2}{10 + \sqrt{4 - 3\lambda^2}}\right)", "U",
              PI * (ha + hb) * (1 + 3 * lam * lam / (10 + math.sqrt(4 - 3 * lam * lam))), "mm")
        r.hinweise.append("λ = (a − b) / (a + b). Der Umfang einer Ellipse lässt sich nicht exakt in "
                          "geschlossener Form angeben; die Näherung von Ramanujan ist auf < 0,01 % genau.")
        umriss = [[[a / 2 * math.cos(2 * PI * i / 96), b / 2 * math.sin(2 * PI * i / 96)] for i in range(96)]]
        hilfs = [[[-a / 2 * 1.12, 0], [a / 2 * 1.12, 0]], [[0, -b / 2 * 1.2], [0, b / 2 * 1.2]]]
        masse_ = [_mass([-a / 2, 0], [a / 2, 0], f"a = {m(a)}", -b / 2 - max(a, b) * 0.1),
                  _mass([0, -b / 2], [0, b / 2], f"b = {m(b)}", 0)]
    elif form == "Langloch":
        L, B = w["a"], w["b"]
        if L < B:
            raise ValueError("Die Gesamtlänge L muss mindestens so groß wie die Breite B sein.")
        A = S("Fläche", r"A = (L - B)\,B + \frac{\pi\,B^2}{4}", "A", (L - B) * B + PI * B * B / 4, "mm²")
        U = S("Umfang", r"U = 2\,(L - B) + \pi\,B", "U", 2 * (L - B) + PI * B, "mm")
        S("Mittenabstand der Rundungen", r"l_m = L - B", "l_m", L - B, "mm")
        rr = B / 2
        umriss = [_bogen(L - rr, 0, rr, -90, 90) + _bogen(rr, 0, rr, 90, 270)]
        hilfs = [[[rr, -B * 0.7], [rr, B * 0.7]], [[L - rr, -B * 0.7], [L - rr, B * 0.7]], [[-B * 0.1, 0], [L + B * 0.1, 0]]]
        masse_ = [_mass([0, 0], [L, 0], f"L = {m(L)}", -B * 0.75), _mass([L * 0.5, -rr], [L * 0.5, rr], f"B = {m(B)}", 0)]
    elif form == "Regelmäßiges Vieleck":
        n, a = round(w["n"]), w["a"]
        if n < 3:
            raise ValueError("Ein Vieleck hat mindestens 3 Ecken.")
        A = S("Fläche", r"A = \frac{n\,a^2}{4\,\tan\frac{180^\circ}{n}}", "A", n * a * a / (4 * math.tan(PI / n)), "mm²")
        U = S("Umfang", r"U = n\,a", "U", n * a, "mm")
        ru = S("Umkreisradius", r"r_u = \frac{a}{2\,\sin\frac{180^\circ}{n}}", "r_u", a / (2 * math.sin(PI / n)), "mm")
        ri = S("Inkreisradius", r"r_i = \frac{a}{2\,\tan\frac{180^\circ}{n}}", "r_i", a / (2 * math.tan(PI / n)), "mm")
        S("Innenwinkel", r"\beta = \frac{(n - 2)\cdot 180^\circ}{n}", r"\beta", (n - 2) * 180 / n, "°")
        start = -90 - 180 / n
        umriss = [[[ru * math.cos(math.radians(start + 360 * i / n)), ru * math.sin(math.radians(start + 360 * i / n))]
                   for i in range(n)]]
        p0, p1 = umriss[0][0], umriss[0][1]
        hilfs = [_bogen(0, 0, ru, 0, 360, 96), _bogen(0, 0, ri, 0, 360, 96), [[0, 0], [0, -ri]]]
        masse_ = [_mass(p0, p1, f"a = {m(a)}", -ru * 0.12)]
        punkte = [{"p": [0, 0], "text": "M"}]
    elif form == "Sechskant (Schlüsselweite)":
        sw = w["sw"]
        a = S("Seitenlänge", r"a = \frac{s_w}{\sqrt{3}}", "a", sw / math.sqrt(3), "mm")
        e = S("Eckmaß", r"e = \frac{2\,s_w}{\sqrt{3}}", "e", 2 * sw / math.sqrt(3), "mm")
        A = S("Fläche", r"A = \frac{\sqrt{3}}{2}\,s_w^2", "A", math.sqrt(3) / 2 * sw * sw, "mm²")
        U = S("Umfang", r"U = 6\,a", "U", 6 * a, "mm")
        umriss = [[[e / 2 * math.cos(PI / 3 * i), e / 2 * math.sin(PI / 3 * i)] for i in range(6)]]
        hilfs = [_bogen(0, 0, e / 2, 0, 360, 96)]
        masse_ = [_mass([-e / 2, 0], [e / 2, 0], f"e = {m(e)}", -sw / 2 - e * 0.1),
                  _mass([sw / 2 * 0.0 + e / 4, -sw / 2], [e / 4, sw / 2], f"SW = {m(sw)}", -e * 0.35)]
    else:  # pragma: no cover
        raise ValueError(form)

    r.kennwerte = [("Fläche", f"{fmt(A)} mm²"), ("Fläche", _flaeche_text(A))]
    if U is not None:
        r.kennwerte.append(("Umfang", f"{fmt(U)} mm"))
    info = [form, f"A = {fmt(A)} mm²"] + ([f"U = {fmt(U)} mm"] if U is not None else [])
    r.plot = _skizze(form, info, flaechen=[{"pfade": umriss, "ton": 0.75, "rand": True}], linien=linien,
                     hilfs=hilfs, masse=masse_, punkte=punkte)
    return r


# ---------------------------------------------------------------------------
# Körper: Netz aus Flächen → Parallelprojektion mit verdeckten Kanten
# ---------------------------------------------------------------------------

ERHEBUNG = math.radians(24)     # Blick von schräg oben
DREHUNG = math.radians(32)      # Drehung um die Hochachse (für eckige Körper)
LICHT = (-0.45, -0.55, 0.70)


class _Netz:
    def __init__(self, drehung=DREHUNG):
        self.punkte: List[tuple] = []
        self._index = {}
        self.flaechen = []   # (indizes, gruppe, normale, innen)
        self.cd, self.sd = math.cos(drehung), math.sin(drehung)

    def _gedreht(self, p):
        x, y, z = p
        return (x * self.cd - y * self.sd, x * self.sd + y * self.cd, z)

    def punkt(self, p):
        k = tuple(round(c, 6) for c in p)
        if k not in self._index:
            self._index[k] = len(self.punkte)
            self.punkte.append(self._gedreht(p))
        return self._index[k]

    def flaeche(self, pts, gruppe, ref, innen=False):
        idx = []
        for p in pts:
            i = self.punkt(p)
            if not idx or idx[-1] != i:
                idx.append(i)
        if len(idx) > 1 and idx[0] == idx[-1]:
            idx.pop()
        if len(idx) < 3:
            return
        P = [self.punkte[i] for i in idx]
        n = [0.0, 0.0, 0.0]
        for i in range(len(P)):   # Newell
            a, b = P[i], P[(i + 1) % len(P)]
            n[0] += (a[1] - b[1]) * (a[2] + b[2])
            n[1] += (a[2] - b[2]) * (a[0] + b[0])
            n[2] += (a[0] - b[0]) * (a[1] + b[1])
        lg = math.sqrt(sum(c * c for c in n)) or 1
        n = [c / lg for c in n]
        mitte = [sum(p[k] for p in P) / len(P) for k in range(3)]
        rg = self._gedreht(ref)
        richtung = sum(n[k] * (mitte[k] - rg[k]) for k in range(3))
        if (richtung < 0) != innen:
            n = [-c for c in n]
        self.flaechen.append((idx, gruppe, n, innen))

    @staticmethod
    def proj(p):
        return [p[0], p[2] * math.cos(ERHEBUNG) + p[1] * math.sin(ERHEBUNG)]

    def proj3(self, p):
        return self.proj(self._gedreht(p))

    def zeichnung(self):
        sicht = (0.0, -math.cos(ERHEBUNG), math.sin(ERHEBUNG))
        vorne = [sum(n[k] * sicht[k] for k in range(3)) > 1e-9 for _, _, n, _ in self.flaechen]
        kanten = {}
        for fi, (idx, *_r) in enumerate(self.flaechen):
            for i in range(len(idx)):
                a, b = idx[i], idx[(i + 1) % len(idx)]
                kanten.setdefault((min(a, b), max(a, b)), []).append(fi)
        linien, verdeckt = [], []
        for (a, b), fl in kanten.items():
            seg = [self.proj(self.punkte[a]), self.proj(self.punkte[b])]
            gruppen = {self.flaechen[f][1] for f in fl}
            innen = all(self.flaechen[f][3] for f in fl)
            if len(gruppen) > 1 or len(fl) < 2:      # harte Kante
                if any(vorne[f] and not self.flaechen[f][3] for f in fl):
                    linien.append(seg)
                else:
                    verdeckt.append(seg)
            elif len({vorne[f] for f in fl}) > 1:      # Umrisslinie einer gekrümmten Fläche
                (verdeckt if innen else linien).append(seg)
        flaechen = []
        tiefe = lambda f: sum(self.punkte[i][1] for i in self.flaechen[f][0]) / len(self.flaechen[f][0])
        lg = math.sqrt(sum(c * c for c in LICHT))
        reihen = sorted(range(len(self.flaechen)), key=lambda f: (not self.flaechen[f][3], -tiefe(f)))
        for f in reihen:
            idx, _, n, innen = self.flaechen[f]
            if not vorne[f]:
                continue
            hell = max(0.0, sum(n[k] * LICHT[k] for k in range(3)) / lg)
            flaechen.append({"pfade": [[self.proj(self.punkte[i]) for i in idx]],
                             "ton": round((0.25 + 0.6 * hell) * (0.55 if innen else 1.0), 3)})
        return flaechen, _verbinden(linien), _verbinden(verdeckt)


def _verbinden(segmente):
    """Einzelne Kantenstücke zu Linienzügen zusammenfassen (kleinere Datenmenge)."""
    rund = lambda p: (round(p[0], 4), round(p[1], 4))
    offen = [list(s) for s in segmente]
    zuege = []
    while offen:
        zug = offen.pop()
        gefunden = True
        while gefunden:
            gefunden = False
            for i, s in enumerate(offen):
                if rund(s[0]) == rund(zug[-1]):
                    zug.append(s[1])
                elif rund(s[1]) == rund(zug[-1]):
                    zug.append(s[0])
                elif rund(s[1]) == rund(zug[0]):
                    zug.insert(0, s[0])
                elif rund(s[0]) == rund(zug[0]):
                    zug.insert(0, s[1])
                else:
                    continue
                offen.pop(i)
                gefunden = True
                break
        zuege.append([[round(p[0], 3), round(p[1], 3)] for p in zug])
    return zuege


def _kreis3(r, z, n=64):
    return [(r * math.cos(2 * PI * i / n), r * math.sin(2 * PI * i / n), z) for i in range(n)]


def _mantel(netz, unten, oben, gruppe, ref, innen=False):
    n = len(unten)
    for i in range(n):
        j = (i + 1) % n
        netz.flaeche([unten[i], unten[j], oben[j], oben[i]], gruppe, ref, innen)


def _koerper_netz(form, w):
    """Netz eines Körpers aufbauen (Ursprung: Mitte der Grundfläche, z nach oben)."""
    netz = _Netz(DREHUNG if form in ("Quader / Platte / Flachstahl", "Würfel", "Rechteckrohr / Vierkantrohr",
                                     "Pyramide (rechteckig)", "Sechskantstab (Schlüsselweite)") else 0.0)
    if form in ("Zylinder / Rundstab", "Kegel", "Kegelstumpf"):
        D, h = w["D"], w["h"]
        d = 0.0 if form == "Kegel" else (D if form.startswith("Zylinder") else w["d"])
        unten, oben = _kreis3(D / 2, 0), _kreis3(d / 2, h)
        ref = (0, 0, h / 3)
        _mantel(netz, unten, oben, "mantel", ref)
        netz.flaeche(unten, "boden", ref)
        if d > 0:
            netz.flaeche(oben, "deckel", ref)
    elif form == "Rohr (Hohlzylinder)":
        D, d, h = w["D"], w["d"], w["h"]
        au, ao, iu, io = _kreis3(D / 2, 0), _kreis3(D / 2, h), _kreis3(d / 2, 0), _kreis3(d / 2, h)
        ref = (0, 0, h / 2)
        _mantel(netz, au, ao, "aussen", ref)
        for i in range(len(au)):
            j = (i + 1) % len(au)
            netz.flaeche([au[i], au[j], iu[j], iu[i]], "boden", (0, 0, h))
            netz.flaeche([ao[i], ao[j], io[j], io[i]], "deckel", (0, 0, 0))
            netz.flaeche([iu[i], iu[j], io[j], io[i]], "innen", (iu[i][0] * 2, iu[i][1] * 2, h / 2), innen=True)
    elif form in ("Quader / Platte / Flachstahl", "Würfel", "Rechteckrohr / Vierkantrohr", "Sechskantstab (Schlüsselweite)"):
        if form == "Würfel":
            a = b = h = w["a"]
        elif form == "Sechskantstab (Schlüsselweite)":
            a = b = 0
            h = w["h"]
        else:
            a, b, h = w["a"], w["b"], w["h"]
        if form == "Sechskantstab (Schlüsselweite)":
            e = 2 * w["sw"] / math.sqrt(3)
            basis = [(e / 2 * math.cos(PI / 3 * i), e / 2 * math.sin(PI / 3 * i)) for i in range(6)]
        else:
            basis = [(-a / 2, -b / 2), (a / 2, -b / 2), (a / 2, b / 2), (-a / 2, b / 2)]
        unten = [(x, y, 0) for x, y in basis]
        oben = [(x, y, h) for x, y in basis]
        ref = (0, 0, h / 2)
        if form == "Rechteckrohr / Vierkantrohr":
            t = w["t"]
            ib = [(-a / 2 + t, -b / 2 + t), (a / 2 - t, -b / 2 + t), (a / 2 - t, b / 2 - t), (-a / 2 + t, b / 2 - t)]
            iu, io = [(x, y, 0) for x, y in ib], [(x, y, h) for x, y in ib]
            for i in range(4):
                j = (i + 1) % 4
                netz.flaeche([unten[i], unten[j], oben[j], oben[i]], f"s{i}", ref)
                netz.flaeche([unten[i], unten[j], iu[j], iu[i]], "boden", (0, 0, h))
                netz.flaeche([oben[i], oben[j], io[j], io[i]], "deckel", (0, 0, 0))
                mx, my = (ib[i][0] + ib[j][0]), (ib[i][1] + ib[j][1])
                netz.flaeche([iu[i], iu[j], io[j], io[i]], f"i{i}", (mx, my, h / 2), innen=True)
        else:
            for i in range(len(basis)):
                j = (i + 1) % len(basis)
                netz.flaeche([unten[i], unten[j], oben[j], oben[i]], f"s{i}", ref)
            netz.flaeche(unten, "boden", ref)
            netz.flaeche(oben, "deckel", ref)
    elif form == "Pyramide (rechteckig)":
        a, b, h = w["a"], w["b"], w["h"]
        basis = [(-a / 2, -b / 2, 0), (a / 2, -b / 2, 0), (a / 2, b / 2, 0), (-a / 2, b / 2, 0)]
        ref = (0, 0, h / 4)
        for i in range(4):
            netz.flaeche([basis[i], basis[(i + 1) % 4], (0, 0, h)], f"s{i}", ref)
        netz.flaeche(basis, "boden", ref)
    return netz


def _koerper_skizze(form, w, info):
    m = fmt
    ce, se = math.cos(ERHEBUNG), math.sin(ERHEBUNG)
    if form == "Kugel":
        R = w["D"] / 2
        umriss = [[R * math.cos(2 * PI * i / 96), R * math.sin(2 * PI * i / 96)] for i in range(96)]
        vorne = [[R * math.cos(PI + PI * i / 48), R * math.sin(PI + PI * i / 48) * se] for i in range(49)]
        hinten = [[R * math.cos(PI * i / 48), R * math.sin(PI * i / 48) * se] for i in range(49)]
        fl = [{"pfade": [umriss], "ton": 0.7, "kugel": True}]
        return _skizze(form, info, flaechen=fl, linien=[umriss + [umriss[0]], vorne], verdeckt=[hinten],
                       masse=[_mass([-R, 0], [R, 0], f"D = {m(w['D'])}", -R * 1.25)], raum=True)
    if form == "Ring / Torus (z. B. O-Ring)":
        D, d = w["D"], w["d"]
        if d >= D:
            raise ValueError("Die Schnurstärke d muss kleiner als der mittlere Ringdurchmesser D sein.")
        Ra, Ri = D / 2 + d / 2, D / 2 - d / 2
        aus = [[Ra * math.cos(2 * PI * i / 96), (Ra * se) * math.sin(2 * PI * i / 96) * 1 +
                (d / 2 * ce) * math.sin(2 * PI * i / 96)] for i in range(96)]
        hi = max(Ri * se - d / 2 * ce, Ri * se * 0.25)
        ein = [[Ri * math.cos(2 * PI * i / 96), hi * math.sin(2 * PI * i / 96)] for i in range(96)]
        mitte = [[D / 2 * math.cos(2 * PI * i / 96), D / 2 * se * math.sin(2 * PI * i / 96)] for i in range(97)]
        return _skizze(form, info, flaechen=[{"pfade": [aus, ein], "ton": 0.7}],
                       linien=[aus + [aus[0]], ein + [ein[0]]], hilfs=[mitte],
                       masse=[_mass([-D / 2, 0], [D / 2, 0], f"D = {m(D)}", -(Ra * se + d / 2 * ce) - D * 0.1),
                              _mass([Ri, 0], [Ra, 0], f"d = {m(d)}", 0)], raum=True)
    netz = _koerper_netz(form, w)
    flaechen, linien, verdeckt = netz.zeichnung()
    P = netz.proj3
    masse_ = []
    if form in ("Zylinder / Rundstab", "Kegel", "Kegelstumpf", "Rohr (Hohlzylinder)"):
        D, h = w["D"], w["h"]
        k = max(D, h) * 0.08
        masse_.append(_mass(P((-D / 2, 0, 0)), P((D / 2, 0, 0)), f"D = {m(D)}", -(D / 2 * se) - k))
        masse_.append(_mass(P((D / 2, 0, 0)), P((D / 2, 0, h)), f"h = {m(h)}", -k * 1.4))
        if form in ("Kegelstumpf", "Rohr (Hohlzylinder)"):
            d = w["d"]
            masse_.append(_mass(P((-d / 2, 0, h)), P((d / 2, 0, h)), f"d = {m(d)}", 0))
    elif form in ("Quader / Platte / Flachstahl", "Würfel", "Rechteckrohr / Vierkantrohr", "Pyramide (rechteckig)"):
        a = w["a"]
        b = a if form == "Würfel" else w["b"]
        h = a if form == "Würfel" else w["h"]
        k = max(a, b, h) * 0.09
        masse_.append(_mass(P((-a / 2, -b / 2, 0)), P((a / 2, -b / 2, 0)), f"a = {m(a)}", -k))
        if form != "Würfel":
            masse_.append(_mass(P((a / 2, -b / 2, 0)), P((a / 2, b / 2, 0)), f"b = {m(b)}", -k))
        if form != "Pyramide (rechteckig)":
            masse_.append(_mass(P((-a / 2, -b / 2, 0)), P((-a / 2, -b / 2, h)), f"h = {m(h)}", k))
        else:
            masse_.append(_mass(P((0, 0, 0)), P((0, 0, h)), f"h = {m(h)}", 0))
            verdeckt.append([P((0, 0, 0)), P((0, 0, h))])
        if form == "Rechteckrohr / Vierkantrohr":
            t = w["t"]
            masse_.append(_mass(P((-a / 2, -b / 2, h)), P((-a / 2 + t, -b / 2, h)), f"t = {m(t)}", k))
    elif form == "Sechskantstab (Schlüsselweite)":
        sw, h = w["sw"], w["h"]
        e = 2 * sw / math.sqrt(3)
        k = max(e, h) * 0.09
        masse_.append(_mass(P((e / 4, -sw / 2, h)), P((e / 4, sw / 2, h)), f"SW = {m(sw)}", 0))
        masse_.append(_mass(P((e / 2, 0, 0)), P((e / 2, 0, h)), f"h = {m(h)}", -k))
    return _skizze(form, info, flaechen=flaechen, linien=linien, verdeckt=verdeckt, masse=masse_, raum=True)


def koerper(form: str, w: dict, dichte_name: str, rho_eigen: float = 7.85, anzahl: int = 1) -> Rechnung:
    if form not in KOERPER:
        raise ValueError(f"Unbekannter Körper: {form}")
    felder = KOERPER[form]
    _pos(w, *felder)
    r = Rechnung(f"Körper – {form}")
    r.eingabe("Körper", "", form)
    for k, label in felder.items():
        r.eingabe(label, "", w[k], "mm")
    rho = DICHTEN.get(dichte_name) or rho_eigen
    r.eingabe("Werkstoff / Dichte", "ρ", f"{dichte_name.split(' – ')[0]}, {fmt(rho)} g/cm³"
              if dichte_name != EIGENE_DICHTE else f"{fmt(rho)} g/cm³")
    r.eingabe("Stückzahl", "n", anzahl)
    S = r.schritt
    O = M = None
    if form == "Zylinder / Rundstab":
        D, h = w["D"], w["h"]
        V = S("Volumen", r"V = \frac{\pi\,D^2}{4}\,h", "V", PI * D * D / 4 * h, "mm³")
        M = S("Mantelfläche", r"M = \pi\,D\,h", "M", PI * D * h, "mm²")
        O = S("Oberfläche", r"O = M + 2\cdot\frac{\pi\,D^2}{4}", "O", M + PI * D * D / 2, "mm²")
    elif form == "Rohr (Hohlzylinder)":
        D, d, h = w["D"], w["d"], w["h"]
        if d >= D:
            raise ValueError("Der Innendurchmesser d muss kleiner als der Außendurchmesser D sein.")
        V = S("Volumen", r"V = \frac{\pi\,(D^2 - d^2)}{4}\,h", "V", PI * (D * D - d * d) / 4 * h, "mm³")
        S("Wandstärke", r"s = \frac{D - d}{2}", "s", (D - d) / 2, "mm")
        M = S("Mantelfläche außen", r"M = \pi\,D\,h", "M", PI * D * h, "mm²")
        O = S("Oberfläche (außen, innen, Stirnflächen)", r"O = \pi\,(D + d)\,h + 2\cdot\frac{\pi\,(D^2 - d^2)}{4}", "O",
              PI * (D + d) * h + PI * (D * D - d * d) / 2, "mm²")
        S("Innenvolumen (Füllmenge)", r"V_i = \frac{\pi\,d^2}{4}\,h", "V_i", PI * d * d / 4 * h, "mm³")
    elif form in ("Quader / Platte / Flachstahl", "Würfel"):
        a = w["a"]
        b = a if form == "Würfel" else w["b"]
        h = a if form == "Würfel" else w["h"]
        if form == "Würfel":
            V = S("Volumen", r"V = a^3", "V", a ** 3, "mm³")
            O = S("Oberfläche", r"O = 6\,a^2", "O", 6 * a * a, "mm²")
            S("Raumdiagonale", r"e = a\,\sqrt{3}", "e", a * math.sqrt(3), "mm")
        else:
            V = S("Volumen", r"V = a\,b\,h", "V", a * b * h, "mm³")
            O = S("Oberfläche", r"O = 2\,(a\,b + a\,h + b\,h)", "O", 2 * (a * b + a * h + b * h), "mm²")
            S("Raumdiagonale", r"e = \sqrt{a^2 + b^2 + h^2}", "e", math.sqrt(a * a + b * b + h * h), "mm")
    elif form == "Rechteckrohr / Vierkantrohr":
        a, b, t, h = w["a"], w["b"], w["t"], w["h"]
        if 2 * t >= min(a, b):
            raise ValueError("Die Wandstärke t ist zu groß: 2 · t muss kleiner als a und b sein.")
        A = S("Querschnittsfläche", r"A = a\,b - (a - 2t)\,(b - 2t)", "A", a * b - (a - 2 * t) * (b - 2 * t), "mm²")
        V = S("Volumen", r"V = A\,h", "V", A * h, "mm³")
        O = S("Oberfläche (außen, innen, Stirnflächen)", r"O = 2\,(a + b)\,h + 2\,(a + b - 4t)\,h + 2\,A", "O",
              2 * (a + b) * h + 2 * (a + b - 4 * t) * h + 2 * A, "mm²")
        r.hinweise.append("Scharfkantig gerechnet. Gewalzte bzw. gekantete Rohre haben Eckradien und sind "
                          "dadurch etwas leichter (Tabellenwerte des Herstellers beachten).")
    elif form == "Sechskantstab (Schlüsselweite)":
        sw, h = w["sw"], w["h"]
        A = S("Querschnittsfläche", r"A = \frac{\sqrt{3}}{2}\,s_w^2", "A", math.sqrt(3) / 2 * sw * sw, "mm²")
        a = S("Seitenlänge", r"a = \frac{s_w}{\sqrt{3}}", "a", sw / math.sqrt(3), "mm")
        S("Eckmaß", r"e = \frac{2\,s_w}{\sqrt{3}}", "e", 2 * sw / math.sqrt(3), "mm")
        V = S("Volumen", r"V = A\,h", "V", A * h, "mm³")
        O = S("Oberfläche", r"O = 2\,A + 6\,a\,h", "O", 2 * A + 6 * a * h, "mm²")
    elif form == "Kugel":
        D = w["D"]
        V = S("Volumen", r"V = \frac{\pi\,D^3}{6}", "V", PI * D ** 3 / 6, "mm³")
        O = S("Oberfläche", r"O = \pi\,D^2", "O", PI * D * D, "mm²")
    elif form == "Kegel":
        D, h = w["D"], w["h"]
        V = S("Volumen", r"V = \frac{\pi\,D^2\,h}{12}", "V", PI * D * D * h / 12, "mm³")
        s = S("Mantellinie", r"s = \sqrt{h^2 + \left(\frac{D}{2}\right)^2}", "s", math.hypot(h, D / 2), "mm")
        M = S("Mantelfläche", r"M = \frac{\pi\,D\,s}{2}", "M", PI * D * s / 2, "mm²")
        O = S("Oberfläche", r"O = M + \frac{\pi\,D^2}{4}", "O", M + PI * D * D / 4, "mm²")
    elif form == "Kegelstumpf":
        D, d, h = w["D"], w["d"], w["h"]
        V = S("Volumen", r"V = \frac{\pi\,h}{12}\,\left(D^2 + D\,d + d^2\right)", "V",
              PI * h / 12 * (D * D + D * d + d * d), "mm³")
        s = S("Mantellinie", r"s = \sqrt{h^2 + \left(\frac{D - d}{2}\right)^2}", "s", math.hypot(h, (D - d) / 2), "mm")
        M = S("Mantelfläche", r"M = \frac{\pi\,s\,(D + d)}{2}", "M", PI * s * (D + d) / 2, "mm²")
        O = S("Oberfläche", r"O = M + \frac{\pi\,(D^2 + d^2)}{4}", "O", M + PI * (D * D + d * d) / 4, "mm²")
    elif form == "Pyramide (rechteckig)":
        a, b, h = w["a"], w["b"], w["h"]
        V = S("Volumen", r"V = \frac{a\,b\,h}{3}", "V", a * b * h / 3, "mm³")
        ha = S("Höhe der Seitenfläche über a", r"h_a = \sqrt{h^2 + \left(\frac{b}{2}\right)^2}", "h_a", math.hypot(h, b / 2), "mm")
        hb = S("Höhe der Seitenfläche über b", r"h_b = \sqrt{h^2 + \left(\frac{a}{2}\right)^2}", "h_b", math.hypot(h, a / 2), "mm")
        M = S("Mantelfläche", r"M = a\,h_a + b\,h_b", "M", a * ha + b * hb, "mm²")
        O = S("Oberfläche", r"O = M + a\,b", "O", M + a * b, "mm²")
    elif form == "Ring / Torus (z. B. O-Ring)":
        D, d = w["D"], w["d"]
        if d >= D:
            raise ValueError("Die Schnurstärke d muss kleiner als der mittlere Ringdurchmesser D sein.")
        V = S("Volumen", r"V = \frac{\pi^2\,D\,d^2}{4}", "V", PI * PI * D * d * d / 4, "mm³")
        O = S("Oberfläche", r"O = \pi^2\,D\,d", "O", PI * PI * D * d, "mm²")
        S("Innendurchmesser", r"d_i = D - d", "d_i", D - d, "mm")
    else:  # pragma: no cover
        raise ValueError(form)

    m1 = S("Masse je Stück", r"m = \rho\,V", "m", V * rho * 1e-6, "kg",
           f"m = {fmt(rho)} g/cm³ · {fmt(V / 1000)} cm³")
    mg = S("Gesamtmasse", r"m_{ges} = n\,m", "m_ges", m1 * anzahl, "kg") if anzahl != 1 else m1
    r.kennwerte = [("Volumen", _volumen_text(V)), ("Masse je Stück", _masse_text(m1))]
    if anzahl != 1:
        r.kennwerte.append((f"Masse für {anzahl} Stück", _masse_text(mg)))
    if O is not None:
        r.kennwerte.append(("Oberfläche", _flaeche_text(O)))
    r.kennwerte.append(("Gewichtskraft", f"{fmt(mg * 9.81)} N"))
    r.hinweise.append("Einheiten: Maße in mm, Dichte in g/cm³ (= kg/dm³ = t/m³). 1 dm³ = 1 Liter. "
                      "Gewichtskraft mit g = 9,81 m/s².")
    info = [form, f"V = {_volumen_text(V)}", f"m = {_masse_text(m1)}" + (f" · {anzahl} Stück = {_masse_text(mg)}" if anzahl != 1 else "")]
    r.plot = _koerper_skizze(form, w, info)
    return r
