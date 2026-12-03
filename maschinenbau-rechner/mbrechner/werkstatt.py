"""Werkstatt: Schnittwerte, Blech biegen (DIN 6935), Wärmeausdehnung und Gewichte von Profilen/Blechen."""
from __future__ import annotations

import math

from .elemente import _kurve, _linspace, _verlauf
from .rechnung import Rechnung, fmt

PI = math.pi

# ---------------------------------------------------------------------------
# Schnittwerte
# ---------------------------------------------------------------------------

VERFAHREN = ["Drehen", "Fräsen", "Bohren"]
SCHNEIDSTOFFE = ["Hartmetall (HM)", "Schnellarbeitsstahl (HSS)"]
# Werkstoff: (kc1.1 N/mm², mc, vc HM Drehen/Fräsen, vc HM Bohren, vc HSS Drehen/Fräsen, vc HSS Bohren) – Richtwerte m/min
ZERSPAN = {
    "Baustahl S235 / S355": (1780, 0.17, 220, 100, 35, 25),
    "Vergütungsstahl C45": (2220, 0.14, 180, 90, 28, 20),
    "Vergütungsstahl 42CrMo4": (2500, 0.26, 150, 70, 20, 15),
    "Edelstahl 1.4301": (2350, 0.21, 140, 60, 15, 10),
    "Grauguss EN-GJL-250": (1150, 0.25, 160, 90, 25, 20),
    "Aluminium-Legierung": (700, 0.25, 500, 250, 120, 80),
    "Messing CuZn": (780, 0.18, 250, 120, 60, 50),
    "Kunststoff (POM, PA)": (300, 0.2, 300, 150, 100, 60),
}


def schnittwerte(verfahren: str, werkstoff: str, schneidstoff: str, D: float, vc: float, f: float, z: int, ap: float,
                 ae: float, L: float, eta: float = 0.8) -> Rechnung:
    """D in mm, vc m/min (0 = Richtwert), f mm/U (Drehen/Bohren) bzw. fz mm/Zahn (Fräsen), ap/ae/L in mm."""
    kc11, mc, vd, vb, hd, hb = ZERSPAN[werkstoff]
    hm = schneidstoff.startswith("Hart")
    richt = (vd if verfahren != "Bohren" else vb) if hm else (hd if verfahren != "Bohren" else hb)
    r = Rechnung(f"Schnittwerte – {verfahren}")
    r.eingabe("Verfahren", "", verfahren)
    r.eingabe("Werkstoff", "", werkstoff)
    r.eingabe("Schneidstoff", "", schneidstoff)
    r.eingabe("Durchmesser (Werkstück bzw. Werkzeug)", "D", D, "mm")
    S = r.schritt
    if vc <= 0:
        vc = richt
        r.hinweise.append(f"Schnittgeschwindigkeit aus Richtwert: {fmt(richt)} m/min ({werkstoff}, {schneidstoff}).")
    r.eingabe("Schnittgeschwindigkeit", "v_c", vc, "m/min")
    n = S("Drehzahl", r"n = \frac{1000\,v_c}{\pi\,D}", "n", 1000 * vc / (PI * D), "1/min")
    if verfahren == "Fräsen":
        r.eingabe("Vorschub je Zahn / Zähnezahl", "f_z / z", f"{fmt(f)} / {z}", "")
        vf = S("Vorschubgeschwindigkeit", r"v_f = f_z\,z\,n", "v_f", f * z * n, "mm/min")
        Q = S("Zeitspanvolumen", r"Q = \frac{a_p\,a_e\,v_f}{1000}", "Q", ap * ae * vf / 1000, "cm³/min")
        phi = math.acos(max(-1.0, 1 - 2 * min(ae, D) / D))
        hm_ = S("mittlere Spanungsdicke", r"h_m = f_z\,\frac{a_e}{D}\,\frac{360^\circ}{\pi\,\varphi_s}", "h_m",
                f * (min(ae, D) / D) / (phi / 2) if phi > 0 else f, "mm")
        kc = S("spezifische Schnittkraft", r"k_c = \frac{k_{c1.1}}{h_m^{m_c}}", "k_c", kc11 / max(hm_, 1e-3) ** mc, "N/mm²")
        Pc = S("Schnittleistung", r"P_c = \frac{Q\,k_c}{60\,000}", "P_c", Q * kc / 60000, "kW")
    else:
        r.eingabe("Vorschub je Umdrehung", "f", f, "mm/U")
        vf = S("Vorschubgeschwindigkeit", r"v_f = f\,n", "v_f", f * n, "mm/min")
        if verfahren == "Drehen":
            r.eingabe("Schnitttiefe", "a_p", ap, "mm")
            Q = S("Zeitspanvolumen", r"Q = a_p\,f\,v_c", "Q", ap * f * vc, "cm³/min")
            h = f * math.sin(math.radians(90))
            kc = S("spezifische Schnittkraft", r"k_c = \frac{k_{c1.1}}{h^{m_c}},\ h \approx f", "k_c", kc11 / max(h, 1e-3) ** mc, "N/mm²")
            Fc = S("Schnittkraft", r"F_c = a_p\,f\,k_c", "F_c", ap * f * kc, "N")
            Pc = S("Schnittleistung", r"P_c = \frac{F_c\,v_c}{60\,000}", "P_c", Fc * vc / 60000, "kW")
        else:
            Q = S("Zeitspanvolumen", r"Q = \frac{\pi\,D^2}{4}\,\frac{v_f}{1000}", "Q", PI * D * D / 4 * vf / 1000 / 1000, "cm³/min")
            h = f / 2 * math.sin(math.radians(59))
            kc = S("spezifische Schnittkraft", r"k_c = \frac{k_{c1.1}}{h^{m_c}},\ h = \frac{f}{2}\sin 59^\circ", "k_c", kc11 / max(h, 1e-3) ** mc, "N/mm²")
            Mc = S("Schnittmoment", r"M_c = \frac{D^2\,f\,k_c}{8000}", "M_c", D * D * f * kc / 8000, "N·m")
            Pc = S("Schnittleistung", r"P_c = \frac{M_c\,n}{9550}", "P_c", Mc * n / 9550, "kW")
            S("Vorschubkraft (Richtwert)", r"F_f \approx 0{,}63\,\frac{D}{2}\,f\,k_c", "F_f", 0.63 * D / 2 * f * kc, "N")
    Pa = S("Antriebsleistung der Maschine", r"P_a = \frac{P_c}{\eta}", "P_a", Pc / eta, "kW", f"η = {fmt(eta)}")
    th = S("Hauptnutzungszeit", r"t_h = \frac{L}{v_f}", "t_h", L / vf if vf > 0 else float("inf"), "min")
    r.kennwerte = [("Drehzahl", f"{fmt(n)} 1/min"), ("Vorschub", f"{fmt(vf)} mm/min"), ("Leistung Maschine", f"{fmt(Pa)} kW"),
                   ("Zeit", f"{fmt(th * 60)} s" if th < 1 else f"{fmt(th)} min")]
    r.hinweise.append("Alle Schnittwerte sind Richtwerte für gute Bedingungen. Werkzeughersteller-Angaben haben Vorrang. "
                      "Bei instabiler Aufspannung, langen Werkzeugen oder ohne Kühlung vc und f reduzieren.")
    r.hinweise.append(f"Werkstoff-Kennwerte: kc1.1 = {kc11} N/mm², mc = {mc}. Richtwerte f: Schlichten 0,05–0,15, "
                      f"Schruppen 0,2–0,5 mm/U; Bohren HSS f ≈ 0,01 · D … 0,02 · D; Fräsen fz 0,05–0,2 mm.")
    Ds = _linspace(max(D * 0.2, 1), D * 2, 60)
    r.plot = _verlauf(f"Drehzahl über dem Durchmesser (v_c = {fmt(vc)} m/min)", "Durchmesser D in mm",
                      [{"titel": "Drehzahl", "einheit": "1/min", "kurven": [_kurve("n", Ds, [1000 * vc / (PI * x) for x in Ds])]}],
                      xname="D", xeinheit="mm", punkte=[{"x": D, "y": n, "text": f"{fmt(n)} 1/min"}])
    return r


# ---------------------------------------------------------------------------
# Blech biegen – gestreckte Länge nach DIN 6935
# ---------------------------------------------------------------------------

BIEGEFORMEN = ["L-Winkel (1 Biegung)", "U-Profil (2 Biegungen)", "Z-Profil (2 Biegungen)"]


def _ausgleich(t, rr, beta):
    """Ausgleichswert v nach DIN 6935 (β = Öffnungswinkel zwischen den Schenkeln)."""
    k = min(1.0, 0.65 + 0.5 * math.log10(rr / t)) if rr / t < 5 else 1.0
    if beta <= 90:
        v = PI * (180 - beta) / 180 * (rr + k * t / 2) - 2 * (rr + t)
    elif beta <= 165:
        v = PI * (180 - beta) / 180 * (rr + k * t / 2) - 2 * (rr + t) * math.tan(math.radians((180 - beta) / 2))
    else:
        v = 0.0
    return k, v


def blech_biegen(form: str, t: float, rr: float, beta: float, a: float, b: float, c: float = 0.0) -> Rechnung:
    """t Blechdicke, r Innenradius, β Öffnungswinkel (90° = rechter Winkel), a, b, c Außenmaße der Schenkel (mm)."""
    if t <= 0 or rr < 0 or not 0 < beta < 180:
        raise ValueError("Blechdicke > 0, Radius ≥ 0 und Öffnungswinkel zwischen 0° und 180° eingeben.")
    rr = max(rr, 0.01)
    r = Rechnung(f"Blech biegen – {form}")
    r.eingabe("Form", "", form)
    r.eingabe("Blechdicke", "s", t, "mm")
    r.eingabe("Innenradius", "r", rr, "mm")
    r.eingabe("Öffnungswinkel", "β", beta, "°")
    r.eingabe("Schenkellängen (Außenmaße)", "a / b" + (" / c" if form != BIEGEFORMEN[0] else ""),
              f"{fmt(a)} / {fmt(b)}" + (f" / {fmt(c)}" if form != BIEGEFORMEN[0] else ""), "mm")
    S = r.schritt
    S("Verhältnis Radius zu Blechdicke", r"\frac{r}{s}", "r/s", rr / t)
    k, v = _ausgleich(t, rr, beta)
    S("Korrekturfaktor (Lage der neutralen Faser)", r"k = 0{,}65 + 0{,}5\,\log\frac{r}{s}\ \ (r/s < 5),\ \mathrm{sonst}\ 1", "k", k)
    if beta <= 90:
        S("Ausgleichswert je Biegung", r"v = \pi\,\frac{180^\circ - \beta}{180^\circ}\left(r + \frac{s}{2}k\right) - 2\,(r + s)", "v", v, "mm")
    else:
        S("Ausgleichswert je Biegung", r"v = \pi\,\frac{180^\circ - \beta}{180^\circ}\left(r + \frac{s}{2}k\right) - 2\,(r + s)\tan\frac{180^\circ - \beta}{2}", "v", v, "mm")
    nb = 1 if form == BIEGEFORMEN[0] else 2
    summe = a + b + (c if nb == 2 else 0)
    L = S("gestreckte Länge (Zuschnitt)", r"L = a + b + \ldots + n\,v", "L", summe + nb * v, "mm",
          f"L = {fmt(summe)} + {nb} · ({fmt(v)})")
    rmin = t
    r.kennwerte = [("Zuschnittlänge", f"{fmt(summe + nb * v)} mm"), ("Ausgleich je Biegung", f"{fmt(v)} mm"), ("k-Faktor", fmt(k))]
    if rr < rmin:
        r.hinweise.append("Innenradius kleiner als die Blechdicke – Rissgefahr; Mindestbiegeradien nach DIN 6935 bzw. "
                          "Werkstoffdatenblatt (Baustahl quer zur Walzrichtung etwa r ≥ 1 · s, Aluminium oft 1–3 · s).")
    r.hinweise.append("Maße a, b, c sind Außenmaße bis zum Schnittpunkt der Schenkelaußenseiten (wie in der Zeichnung "
                      "bemaßt). Der Ausgleichswert v ist negativ, weil das Blech beim Biegen um die Ecke „spart“.")
    # Skizze des Profils (Mittellinie vereinfacht, scharfkantig)
    from .geometrie import _mass, _skizze
    w = math.radians(180 - beta)
    p0, p1 = [0.0, 0.0], [a, 0.0]
    p2 = [a + b * math.cos(w), b * math.sin(w)]
    pts = [p0, p1, p2]
    if nb == 2:
        w2 = w + (math.radians(180 - beta) if form.startswith("U") else -math.radians(180 - beta))
        pts.append([p2[0] + c * math.cos(w2), p2[1] + c * math.sin(w2)])
    sp = max(a, b, c) * 0.08
    r.plot = _skizze(f"{form}: L = {fmt(summe + nb * v)} mm", [f"Zuschnitt L = {fmt(summe + nb * v)} mm", f"v = {fmt(v)} mm",
                                                                f"r = {fmt(rr)} mm, s = {fmt(t)} mm"],
                     linien=[pts], masse=[_mass(p0, p1, f"a = {fmt(a)}", -sp), _mass(p1, p2, f"b = {fmt(b)}", -sp)] +
                     ([_mass(p2, pts[3], f"c = {fmt(c)}", -sp)] if nb == 2 else []))
    return r


# ---------------------------------------------------------------------------
# Wärmeausdehnung
# ---------------------------------------------------------------------------

AUSDEHNUNG = {  # α in 10^-6 1/K, E in N/mm²
    "Stahl (unlegiert)": (11.5, 210000), "Edelstahl austenitisch (1.4301)": (16.0, 200000), "Gusseisen": (10.5, 110000),
    "Aluminium": (23.5, 70000), "Kupfer": (16.8, 120000), "Messing": (18.5, 100000), "Titan": (8.6, 110000),
    "Invar": (1.5, 140000), "PA 6": (80.0, 2500), "POM": (110.0, 2800), "PE-HD": (200.0, 1000),
    "Glas": (9.0, 70000), "Beton": (12.0, 30000), "Granit (Hartgestein)": (7.0, 50000),
}


def waermeausdehnung(werkstoff: str, L: float, T1: float, T2: float, alpha_eigen: float = 12.0, E_eigen: float = 210000,
                     werkstoff2: str = "") -> Rechnung:
    al, E = AUSDEHNUNG.get(werkstoff, (alpha_eigen, E_eigen))
    r = Rechnung(f"Wärmeausdehnung – {werkstoff}")
    r.eingabe("Werkstoff", "", werkstoff)
    r.eingabe("Länge bzw. Durchmesser bei T1", "L_1", L, "mm")
    r.eingabe("Temperatur vorher / nachher", "T_1 / T_2", f"{fmt(T1)} / {fmt(T2)}", "°C")
    S = r.schritt
    dT = S("Temperaturdifferenz", r"\Delta T = T_2 - T_1", r"\Delta T", T2 - T1, "K")
    S("Längenausdehnungskoeffizient", r"\alpha", r"\alpha", al, "10⁻⁶/K")
    dL = S("Längenänderung", r"\Delta L = \alpha\,L_1\,\Delta T", r"\Delta L", al * 1e-6 * L * dT, "mm")
    S("Länge bei T2", r"L_2 = L_1 + \Delta L", "L_2", L + dL, "mm")
    sig = S("Wärmespannung bei vollständig behinderter Dehnung", r"\sigma = E\,\alpha\,\Delta T", r"\sigma", E * al * 1e-6 * dT, "N/mm²",
            f"E = {fmt(E)} N/mm²")
    r.kennwerte = [("Längenänderung", f"{fmt(dL)} mm"), ("in µm", f"{fmt(dL * 1000)} µm"), ("Spannung, wenn behindert", f"{fmt(sig)} N/mm²")]
    if werkstoff2 and werkstoff2 in AUSDEHNUNG and werkstoff2 != werkstoff:
        al2 = AUSDEHNUNG[werkstoff2][0]
        d2 = al2 * 1e-6 * L * dT
        S(f"Längenänderung {werkstoff2} (Vergleich)", r"\Delta L_2 = \alpha_2\,L_1\,\Delta T", r"\Delta L_2", d2, "mm")
        S("Unterschied (z. B. Spiel/Übermaß-Änderung einer Paarung)", r"\Delta L - \Delta L_2", "dLdiff", dL - d2, "mm")
        r.kennwerte.append((f"Unterschied zu {werkstoff2}", f"{fmt((dL - d2) * 1000)} µm"))
    r.hinweise.append("Mittlere Ausdehnungskoeffizienten zwischen 20 und 100 °C. Bei Messungen gilt die "
                      "Bezugstemperatur 20 °C (ISO 1) – ein 100-mm-Stahlteil wächst je Kelvin um rund 1,2 µm.")
    Ts = _linspace(min(T1, T2) - 20, max(T1, T2) + 20, 50)
    kurven = [_kurve(werkstoff, Ts, [al * 1e-6 * L * (t - T1) for t in Ts])]
    if werkstoff2 and werkstoff2 in AUSDEHNUNG and werkstoff2 != werkstoff:
        kurven.append(_kurve(werkstoff2, Ts, [AUSDEHNUNG[werkstoff2][0] * 1e-6 * L * (t - T1) for t in Ts]))
    r.plot = _verlauf("Längenänderung über der Temperatur", "Temperatur in °C",
                      [{"titel": "Längenänderung ΔL", "einheit": "mm", "kurven": kurven}],
                      xname="T", xeinheit="°C", punkte=[{"x": T2, "y": dL, "text": f"{fmt(dL)} mm"}])
    return r


# ---------------------------------------------------------------------------
# Profilstahl und Bleche – Gewicht und Querschnittswerte
# ---------------------------------------------------------------------------

# (h, b, tw, tf, r) in mm nach EN 10365
IPE = {80: (80, 46, 3.8, 5.2, 5), 100: (100, 55, 4.1, 5.7, 7), 120: (120, 64, 4.4, 6.3, 7), 140: (140, 73, 4.7, 6.9, 7),
       160: (160, 82, 5.0, 7.4, 9), 180: (180, 91, 5.3, 8.0, 9), 200: (200, 100, 5.6, 8.5, 12), 220: (220, 110, 5.9, 9.2, 12),
       240: (240, 120, 6.2, 9.8, 15), 270: (270, 135, 6.6, 10.2, 15), 300: (300, 150, 7.1, 10.7, 15),
       330: (330, 160, 7.5, 11.5, 18), 360: (360, 170, 8.0, 12.7, 18), 400: (400, 180, 8.6, 13.5, 21),
       450: (450, 190, 9.4, 14.6, 21), 500: (500, 200, 10.2, 16.0, 21), 550: (550, 210, 11.1, 17.2, 24), 600: (600, 220, 12.0, 19.0, 24)}
HEA = {100: (96, 100, 5, 8, 12), 120: (114, 120, 5, 8, 12), 140: (133, 140, 5.5, 8.5, 12), 160: (152, 160, 6, 9, 15),
       180: (171, 180, 6, 9.5, 15), 200: (190, 200, 6.5, 10, 18), 220: (210, 220, 7, 11, 18), 240: (230, 240, 7.5, 12, 21),
       260: (250, 260, 7.5, 12.5, 24), 280: (270, 280, 8, 13, 24), 300: (290, 300, 8.5, 14, 27), 320: (310, 300, 9, 15.5, 27),
       340: (330, 300, 9.5, 16.5, 27), 360: (350, 300, 10, 17.5, 27), 400: (390, 300, 11, 19, 27), 450: (440, 300, 11.5, 21, 27),
       500: (490, 300, 12, 23, 27)}
HEB = {100: (100, 100, 6, 10, 12), 120: (120, 120, 6.5, 11, 12), 140: (140, 140, 7, 12, 12), 160: (160, 160, 8, 13, 15),
       180: (180, 180, 8.5, 14, 15), 200: (200, 200, 9, 15, 18), 220: (220, 220, 9.5, 16, 18), 240: (240, 240, 10, 17, 21),
       260: (260, 260, 10, 17.5, 24), 280: (280, 280, 10.5, 18, 24), 300: (300, 300, 11, 19, 27), 320: (320, 300, 11.5, 20.5, 27),
       340: (340, 300, 12, 21.5, 27), 360: (360, 300, 12.5, 22.5, 27), 400: (400, 300, 13.5, 24, 27), 450: (450, 300, 14, 26, 27),
       500: (500, 300, 14.5, 28, 27)}
# UPN (geneigte Flansche): h, b, A cm², Iy cm⁴, Wy cm³, Iz cm⁴ – Tabellenwerte (Richtwerte)
UPN = {80: (80, 45, 11.0, 106, 26.5, 19.4), 100: (100, 50, 13.5, 206, 41.2, 29.3), 120: (120, 55, 17.0, 364, 60.7, 43.2),
       140: (140, 60, 20.4, 605, 86.4, 62.7), 160: (160, 65, 24.0, 925, 116, 85.3), 180: (180, 70, 28.0, 1350, 150, 114),
       200: (200, 75, 32.2, 1910, 191, 148), 220: (220, 80, 37.4, 2690, 245, 197), 240: (240, 85, 42.3, 3600, 300, 248),
       260: (260, 90, 48.3, 4820, 371, 317), 280: (280, 95, 53.3, 6280, 448, 399), 300: (300, 100, 58.8, 8030, 535, 495)}
REIHEN = {"IPE": IPE, "HEA (IPB l)": HEA, "HEB (IPB)": HEB, "UPN (U-Stahl)": UPN}
PROFILARTEN = list(REIHEN) + ["Flachstahl", "Rundstahl", "Vierkantstahl", "Rundrohr", "Vierkant-/Rechteckrohr",
                              "Winkel gleichschenklig", "Blech / Platte"]
DICHTE_STAHL = {"Stahl (7,85)": 7.85, "Edelstahl (7,9)": 7.9, "Aluminium (2,7)": 2.7}


def profil_groessen(art):
    if art in REIHEN:
        k = art.split(" ")[0]
        return [f"{k} {g}" for g in REIHEN[art]]
    return []


def _i_profil(h, b, tw, tf, rr):
    A = 2 * b * tf + (h - 2 * tf) * tw + (4 - PI) * rr * rr
    Iy = (b * h ** 3 - (b - tw) * (h - 2 * tf) ** 3) / 12
    # Ausrundungen (Näherung: 4 Zwickel mit Fläche 0,2146 r² in Abstand h/2 − tf − 0,2234 r)
    az = 0.2146 * rr * rr
    e = h / 2 - tf - 0.2234 * rr
    Iy += 4 * az * e * e
    Iz = (2 * tf * b ** 3 + (h - 2 * tf) * tw ** 3) / 12 + 4 * az * (tw / 2 + 0.2234 * rr) ** 2
    return A, Iy, Iz, Iy / (h / 2), Iz / (b / 2)


def profil_gewicht(art: str, groesse: str, a: float, b: float, t: float, L: float, anzahl: int, dichte: str) -> Rechnung:
    """Maße in mm, L in m."""
    rho = DICHTE_STAHL[dichte]
    r = Rechnung(f"Profil – {groesse if art in REIHEN else art}")
    r.eingabe("Profil", "", groesse if art in REIHEN else art)
    S = r.schritt
    Iy = Wy = Iz = None
    if art in REIHEN:
        g = int(groesse.split(" ")[-1])
        if art.startswith("UPN"):
            h, bb, Acm, Iycm, Wycm, Izcm = UPN[g]
            A = S("Querschnittsfläche (Tabellenwert)", r"A", "A", Acm * 100, "mm²")
            Iy, Wy, Iz = Iycm * 1e4, Wycm * 1e3, Izcm * 1e4
            r.eingabe("Höhe / Breite", "h / b", f"{h} / {bb}", "mm")
        else:
            h, bb, tw, tf, rr = REIHEN[art][g]
            r.eingabe("h / b / s / t / r", "", f"{fmt(h)} / {fmt(bb)} / {fmt(tw)} / {fmt(tf)} / {fmt(rr)}", "mm")
            A0, Iy, Iz, Wy, Wz = _i_profil(h, bb, tw, tf, rr)
            A = S("Querschnittsfläche", r"A = 2\,b\,t + (h - 2t)\,s + (4 - \pi)\,r^2", "A", A0, "mm²")
        S("Flächenträgheitsmoment um y", r"I_y", "I_y", Iy / 1e4, "cm⁴")
        S("Widerstandsmoment um y", r"W_y", "W_y", Wy / 1e3, "cm³")
        S("Flächenträgheitsmoment um z", r"I_z", "I_z", Iz / 1e4, "cm⁴")
        U = None
    else:
        r.eingabe("Maße a / b / t", "", f"{fmt(a)} / {fmt(b)} / {fmt(t)}", "mm")
        if art == "Flachstahl":
            A = S("Querschnittsfläche", r"A = a\,t", "A", a * t, "mm²")
        elif art == "Rundstahl":
            A = S("Querschnittsfläche", r"A = \frac{\pi\,a^2}{4}", "A", PI * a * a / 4, "mm²")
        elif art == "Vierkantstahl":
            A = S("Querschnittsfläche", r"A = a^2", "A", a * a, "mm²")
        elif art == "Rundrohr":
            if 2 * t >= a:
                raise ValueError("Die Wandstärke ist zu groß für den Durchmesser.")
            A = S("Querschnittsfläche", r"A = \frac{\pi\,(a^2 - (a - 2t)^2)}{4}", "A", PI * (a * a - (a - 2 * t) ** 2) / 4, "mm²")
        elif art == "Vierkant-/Rechteckrohr":
            if 2 * t >= min(a, b):
                raise ValueError("Die Wandstärke ist zu groß für die Außenmaße.")
            A = S("Querschnittsfläche (scharfkantig)", r"A = a\,b - (a - 2t)(b - 2t)", "A", a * b - (a - 2 * t) * (b - 2 * t), "mm²")
        elif art == "Winkel gleichschenklig":
            A = S("Querschnittsfläche", r"A = t\,(2a - t)", "A", t * (2 * a - t), "mm²")
        else:
            A = S("Fläche des Blechs (a × b)", r"A_B = a\,b", "A_B", a * b, "mm²")
    if art == "Blech / Platte":
        mq = S("Flächengewicht", r"m'' = \rho\,t", "m_fl", rho * t, "kg/m²")
        m1 = S("Masse je Stück", r"m = \rho\,a\,b\,t", "m", rho * a * b * t * 1e-6, "kg")
        r.kennwerte = [("Flächengewicht", f"{fmt(mq)} kg/m²"), ("Masse je Blech", f"{fmt(m1)} kg")]
    else:
        r.eingabe("Länge", "L", L, "m")
        mL = S("Metergewicht", r"m' = \rho\,A", "m_L", rho * A / 1000, "kg/m")
        m1 = S("Masse je Stück", r"m = m'\,L", "m", rho * A / 1000 * L, "kg")
        r.kennwerte = [("Metergewicht", f"{fmt(mL)} kg/m"), ("Masse je Stück", f"{fmt(m1)} kg"), ("Fläche A", f"{fmt(A / 100)} cm²")]
        if Wy:
            r.kennwerte.append(("W_y", f"{fmt(Wy / 1000)} cm³"))
        r.hinweise.append(f"Eigengewicht als Streckenlast: q = {fmt(mL * 9.81 / 1000)} N/mm (für die Seite „Träger“).")
    r.eingabe("Stückzahl / Werkstoff", "n", f"{anzahl} · {dichte}")
    if anzahl != 1:
        mg = S("Gesamtmasse", r"m_{ges} = n\,m", "m_ges", m1 * anzahl, "kg")
        r.kennwerte.append(("Gesamt", f"{fmt(mg)} kg"))
    if art in REIHEN:
        r.hinweise.append("Querschnittswerte aus den Nennmaßen berechnet (I-Profile, mit Ausrundungen genähert) bzw. "
                          "Tabellenwerte (UPN). Abweichungen zu Herstellertabellen < 1–2 %. Für Nachweise die Werte "
                          "aus EN 10365 bzw. dem Profilkatalog verwenden.")
    else:
        r.hinweise.append("Scharfkantig gerechnet; gewalzte Profile und Rohre mit Radien sind etwas leichter.")
    # Skizze des Querschnitts
    from .geometrie import _bogen, _skizze
    if art in REIHEN and not art.startswith("UPN"):
        h, bb, tw, tf, _ = REIHEN[art][g]
        pf = [[[-bb / 2, -h / 2], [bb / 2, -h / 2], [bb / 2, -h / 2 + tf], [tw / 2, -h / 2 + tf], [tw / 2, h / 2 - tf],
               [bb / 2, h / 2 - tf], [bb / 2, h / 2], [-bb / 2, h / 2], [-bb / 2, h / 2 - tf], [-tw / 2, h / 2 - tf],
               [-tw / 2, -h / 2 + tf], [-bb / 2, -h / 2 + tf]]]
    elif art.startswith("UPN"):
        h, bb = UPN[g][:2]
        tw, tf = h * 0.07, h * 0.1
        pf = [[[0, -h / 2], [bb, -h / 2], [bb, -h / 2 + tf * 0.8], [tw, -h / 2 + tf * 1.2], [tw, h / 2 - tf * 1.2],
               [bb, h / 2 - tf * 0.8], [bb, h / 2], [0, h / 2]]]
    elif art == "Rundstahl":
        pf = [_bogen(0, 0, a / 2, 0, 360, 72)]
    elif art == "Rundrohr":
        pf = [_bogen(0, 0, a / 2, 0, 360, 72), _bogen(0, 0, a / 2 - t, 0, 360, 72)]
    elif art == "Vierkant-/Rechteckrohr":
        pf = [[[0, 0], [a, 0], [a, b], [0, b]], [[t, t], [a - t, t], [a - t, b - t], [t, b - t]]]
    elif art == "Vierkantstahl":
        pf = [[[0, 0], [a, 0], [a, a], [0, a]]]
    elif art == "Winkel gleichschenklig":
        pf = [[[0, 0], [a, 0], [a, t], [t, t], [t, a], [0, a]]]
    elif art == "Flachstahl":
        pf = [[[0, 0], [a, 0], [a, t], [0, t]]]
    else:
        pf = [[[0, 0], [a, 0], [a, b], [0, b]]]
    r.plot = _skizze(r.titel.replace("Profil – ", ""), [r.titel, f"m = {fmt(m1)} kg"], flaechen=[{"pfade": pf, "ton": 0.6, "rand": True}])
    return r
