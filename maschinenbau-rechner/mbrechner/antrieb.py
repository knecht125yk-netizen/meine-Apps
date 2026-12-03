"""Antriebstechnik: Motorauslegung, Massenträgheitsmoment und Hochlauf, Gewinde- und Kugelgewindetrieb."""
from __future__ import annotations

import bisect
import math

from .elemente import _kurve, _linspace, _verlauf
from .rechnung import Rechnung, fmt

PI = math.pi
G = 9.81
IEC_LEISTUNGEN = [0.09, 0.12, 0.18, 0.25, 0.37, 0.55, 0.75, 1.1, 1.5, 2.2, 3, 4, 5.5, 7.5, 11, 15, 18.5, 22, 30, 37,
                  45, 55, 75, 90, 110, 132, 160, 200, 250, 315]

ANTRIEBSARTEN = ["Hubwerk (senkrecht heben)", "Fahrantrieb (Rad, Rollwiderstand)", "Förderband / schiefe Ebene"]


def _naechste(liste, wert):
    i = bisect.bisect_left(liste, wert - 1e-9)
    return liste[i] if i < len(liste) else None


def motor(art: str, m: float, v: float, t_a: float, D: float, eta: float, i_g: float, mu: float = 0.0,
          alpha: float = 0.0, n_mot: float = 1450.0, S_f: float = 1.2, s_weg: float = 0.0) -> Rechnung:
    """m in kg, v in m/s, t_a Beschleunigungszeit in s, D Rad/Trommel-Ø in mm, α Steigung in °.
    i_g = 0 → Getriebeübersetzung aus Motornenndrehzahl n_mot berechnen."""
    if m <= 0 or v <= 0 or D <= 0 or not 0 < eta <= 1:
        raise ValueError("Masse, Geschwindigkeit, Durchmesser und Wirkungsgrad (0…1) müssen größer als 0 sein.")
    r = Rechnung(f"Motorauslegung – {art}")
    r.eingabe("Antriebsart", "", art)
    r.eingabe("bewegte Masse", "m", m, "kg")
    r.eingabe("Geschwindigkeit", "v", v, "m/s")
    r.eingabe("Beschleunigungszeit", "t_a", t_a, "s")
    r.eingabe("Rad-/Trommeldurchmesser", "D", D, "mm")
    r.eingabe("Gesamtwirkungsgrad", "η", eta)
    S = r.schritt
    hub = art.startswith("Hubwerk")
    if hub:
        alpha, mu = 90.0, 0.0
    else:
        r.eingabe("Reibungs- bzw. Rollwiderstandszahl", "μ", mu)
        r.eingabe("Steigung / Neigung", "α", alpha, "°")
    a = S("Beschleunigung", r"a = \frac{v}{t_a}", "a", v / t_a if t_a > 0 else 0, "m/s²")
    al = math.radians(alpha)
    Fs = S("statische Kraft (Gewicht, Reibung, Steigung)", r"F_{st} = m\,g\,(\sin\alpha + \mu\cos\alpha)", "F_st",
           m * G * (math.sin(al) + mu * math.cos(al)), "N")
    Fa = S("Beschleunigungskraft", r"F_a = m\,a", "F_a", m * a, "N")
    Fmax = S("größte Kraft beim Anfahren", r"F_{max} = F_{st} + F_a", "F_max", Fs + Fa, "N")
    Ps = S("Leistung bei konstanter Fahrt", r"P_{st} = \frac{F_{st}\,v}{1000\,\eta}", "P_st", Fs * v / (1000 * eta), "kW")
    Pmax = S("Leistung am Ende des Anfahrens", r"P_{max} = \frac{F_{max}\,v}{1000\,\eta}", "P_max", Fmax * v / (1000 * eta), "kW")
    nr = S("Drehzahl am Rad bzw. an der Trommel", r"n_R = \frac{60\,000\,v}{\pi\,D}", "n_R", 60000 * v / (PI * D), "1/min")
    Mr = S("Drehmoment am Rad (Anfahren)", r"M_R = \frac{F_{max}\,D}{2000}", "M_R", Fmax * D / 2000, "N·m")
    if i_g <= 0:
        i_g = S("erforderliche Getriebeübersetzung", r"i = \frac{n_{Mot}}{n_R}", "i", n_mot / nr)
    else:
        r.eingabe("Getriebeübersetzung", "i", i_g)
        n_mot = S("Motordrehzahl", r"n_{Mot} = i\,n_R", "n_Mot", i_g * nr, "1/min")
    Mm = S("Motormoment beim Anfahren", r"M_{Mot} = \frac{M_R}{i\,\eta}", "M_Mot", Mr / (i_g * eta), "N·m")
    Ms = S("Motormoment bei konstanter Fahrt", r"M_{Mot,st} = \frac{F_{st}\,D}{2000\,i\,\eta}", "M_Mot_st", Fs * D / (2000 * i_g * eta), "N·m")
    Perf = S("erforderliche Motornennleistung", r"P_{erf} = S_f\,P_{st}", "P_erf", S_f * Ps, "kW")
    Pn = _naechste(IEC_LEISTUNGEN, Perf)
    r.kennwerte = [("Leistung konstant", f"{fmt(Ps)} kW"), ("Leistung Anfahren", f"{fmt(Pmax)} kW"),
                   ("Motor-Vorschlag", f"{fmt(Pn)} kW" if Pn else "> 315 kW"),
                   ("Motormoment Anfahren", f"{fmt(Mm)} N·m"), ("Getriebe", f"i = {fmt(i_g)}")]
    if Pn:
        Mn = 9550 * Pn / n_mot
        S("Nennmoment des gewählten Motors", r"M_N = \frac{9550\,P_N}{n_{Mot}}", "M_N", Mn, "N·m", f"P_N = {fmt(Pn)} kW")
        r.nachweis("Anlaufmoment (Kippmoment ≈ 2 · M_N)", 2 * Mn / Mm if Mm > 0 else float("inf"), 1.0,
                   r"S = \frac{2\,M_N}{M_{Mot}}", f"S = 2 · {fmt(Mn)} / {fmt(Mm)}")
        r.hinweise.append(f"Motorleistung aus der IEC-Normreihe: nächste Größe über {fmt(Perf)} kW ist {fmt(Pn)} kW. "
                          f"Asynchronmotoren dürfen kurzzeitig etwa mit dem 1,6- bis 2,5-fachen Nennmoment "
                          f"anlaufen (Datenblatt: M_A/M_N, M_K/M_N).")
    if hub:
        r.hinweise.append("Hubwerk: Bremse auf mindestens das 1,5- bis 2-fache Lastmoment auslegen. Seiltrieb "
                          "(Flaschenzug) über die Übersetzung i bzw. den Trommeldurchmesser berücksichtigen.")
    r.hinweise.append("Massenträgheit von Motor, Kupplung und Getriebe ist nicht enthalten – bei kurzen "
                      "Anfahrzeiten mit der Seite „Massenträgheit & Hochlauf“ ergänzen. Richtwerte μ: Stahlrad "
                      "auf Schiene 0,002–0,005 (+ Lager), Förderband 0,02–0,05, Gleiten Stahl/Stahl 0,1–0,2.")
    # Bewegungsprofil: Anfahren – konstant – Bremsen
    ta = max(t_a, 1e-6)
    s_a = v * ta / 2
    t_k = max((s_weg - 2 * s_a) / v, 0) if s_weg > 0 else max(2 * ta, 1.0)
    T = 2 * ta + t_k
    ts = _linspace(0, T, 121)

    def vt(t):
        return v * t / ta if t < ta else v if t < ta + t_k else max(0.0, v * (T - t) / ta)

    def pt(t):
        f = Fs + (m * a if t < ta else -m * a if t > ta + t_k else 0)
        return f * vt(t) / 1000 / (eta if f >= 0 else 1 / eta)
    r.plot = _verlauf("Bewegungsprofil", "Zeit t in s",
                      [{"titel": "Geschwindigkeit", "einheit": "m/s", "fuellen": True, "kurven": [_kurve("v", ts, [vt(t) for t in ts])]},
                       {"titel": "Leistung an der Motorwelle", "einheit": "kW", "fuellen": True, "grenze": Pn,
                        "grenze_text": f"Motor {fmt(Pn)} kW" if Pn else "",
                        "kurven": [_kurve("P", ts, [pt(t) for t in ts])]}],
                      xname="t", xeinheit="s", marken=[{"x": ta, "text": "Ende Anfahren"}])
    if s_weg > 0:
        r.hinweise.append(f"Bewegungsprofil für den Weg s = {fmt(s_weg)} m: Fahrzeit {fmt(T)} s.")
    return r


# ---------------------------------------------------------------------------
# Massenträgheitsmoment und Hochlaufzeit
# ---------------------------------------------------------------------------

TRAEG_FORMEN = ["Vollzylinder / Scheibe", "Hohlzylinder / Rohr", "Kugel", "Quader (Achse mittig, quer)", "Punktmasse auf Radius"]


def traegheit(form: str, D: float, d: float, L: float, b: float, rho: float, m_pkt: float, J_zus: float, i_g: float,
              n_last: float, M_mot: float, M_last: float) -> Rechnung:
    """Maße in mm, ρ in g/cm³, J_zus in kg·m² (auf der Motorwelle), n_last in 1/min an der Last, Momente in N·m an der Motorwelle."""
    r = Rechnung(f"Massenträgheit & Hochlauf – {form}")
    r.eingabe("Form", "", form)
    S = r.schritt
    Dm, dm, Lm, bm = D / 1000, d / 1000, L / 1000, b / 1000
    if form == "Vollzylinder / Scheibe":
        r.eingabe("Durchmesser / Länge", "D / L", f"{fmt(D)} / {fmt(L)}", "mm")
        m = S("Masse", r"m = \rho\,\frac{\pi\,D^2}{4}\,L", "m", rho * 1000 * PI * Dm ** 2 / 4 * Lm, "kg")
        J = S("Massenträgheitsmoment", r"J = \frac{m\,D^2}{8}", "J", m * Dm ** 2 / 8, "kg·m²")
    elif form == "Hohlzylinder / Rohr":
        if d >= D:
            raise ValueError("Der Innendurchmesser muss kleiner als der Außendurchmesser sein.")
        r.eingabe("Durchmesser außen / innen / Länge", "D / d / L", f"{fmt(D)} / {fmt(d)} / {fmt(L)}", "mm")
        m = S("Masse", r"m = \rho\,\frac{\pi\,(D^2 - d^2)}{4}\,L", "m", rho * 1000 * PI * (Dm ** 2 - dm ** 2) / 4 * Lm, "kg")
        J = S("Massenträgheitsmoment", r"J = \frac{m\,(D^2 + d^2)}{8}", "J", m * (Dm ** 2 + dm ** 2) / 8, "kg·m²")
    elif form == "Kugel":
        r.eingabe("Durchmesser", "D", D, "mm")
        m = S("Masse", r"m = \rho\,\frac{\pi\,D^3}{6}", "m", rho * 1000 * PI * Dm ** 3 / 6, "kg")
        J = S("Massenträgheitsmoment", r"J = \frac{m\,D^2}{10}", "J", m * Dm ** 2 / 10, "kg·m²")
    elif form == "Quader (Achse mittig, quer)":
        r.eingabe("Länge / Breite / Dicke", "L / b / d", f"{fmt(L)} / {fmt(b)} / {fmt(d)}", "mm")
        m = S("Masse", r"m = \rho\,L\,b\,d", "m", rho * 1000 * Lm * bm * dm, "kg")
        J = S("Massenträgheitsmoment (Achse senkrecht zu L·b)", r"J = \frac{m\,(L^2 + b^2)}{12}", "J", m * (Lm ** 2 + bm ** 2) / 12, "kg·m²")
    else:
        r.eingabe("Masse / Radius", "m / r", f"{fmt(m_pkt)} kg / {fmt(D / 2)} mm", "")
        m = m_pkt
        J = S("Massenträgheitsmoment", r"J = m\,r^2", "J", m * (Dm / 2) ** 2, "kg·m²")
    r.eingabe("Dichte", "ρ", rho, "g/cm³")
    r.eingabe("Getriebeübersetzung (Motor → Last)", "i", i_g)
    r.eingabe("Zusatz-Trägheit auf der Motorwelle (Motor, Kupplung)", "J_zus", J_zus, "kg·m²")
    r.eingabe("Lastdrehzahl", "n_L", n_last, "1/min")
    r.eingabe("Motormoment (Hochlauf, mittel)", "M_Mot", M_mot, "N·m")
    r.eingabe("Lastmoment an der Motorwelle", "M_L", M_last, "N·m")
    Jred = S("auf die Motorwelle reduziert", r"J_{red} = \frac{J}{i^2}", "J_red", J / i_g ** 2, "kg·m²")
    Jg = S("Gesamtträgheit an der Motorwelle", r"J_{ges} = J_{red} + J_{zus}", "J_ges", Jred + J_zus, "kg·m²")
    nm = S("Motordrehzahl", r"n_{Mot} = i\,n_L", "n_Mot", i_g * n_last, "1/min")
    w = S("Winkelgeschwindigkeit Motor", r"\omega = \frac{2\pi\,n_{Mot}}{60}", r"\omega", 2 * PI * nm / 60, "1/s")
    E = S("kinetische Energie", r"E = \frac{J_{ges}\,\omega^2}{2}", "E", Jg * w * w / 2, "J")
    Mb = S("Beschleunigungsmoment", r"M_b = M_{Mot} - M_L", "M_b", M_mot - M_last, "N·m")
    if Mb <= 0:
        raise ValueError("Das Motormoment muss größer als das Lastmoment sein, sonst läuft der Antrieb nicht hoch.")
    t = S("Hochlaufzeit", r"t_H = \frac{J_{ges}\,\omega}{M_b}", "t_H", Jg * w / Mb, "s")
    S("Trägheitsverhältnis Last/Motor", r"k_J = \frac{J_{red}}{J_{zus}}", "k_J", Jred / J_zus if J_zus > 0 else float("inf"))
    r.kennwerte = [("Massenträgheit J", f"{fmt(J)} kg·m²"), ("an der Motorwelle", f"{fmt(Jg)} kg·m²"),
                   ("Hochlaufzeit", f"{fmt(t)} s"), ("Masse", f"{fmt(m)} kg")]
    r.hinweise.append("Steiner: liegt die Drehachse um den Abstand e neben dem Schwerpunkt, gilt J = J_s + m · e².")
    r.hinweise.append("Bei Servoantrieben sollte das Trägheitsverhältnis J_Last,red / J_Motor möglichst unter 5 … 10 "
                      "liegen, sonst wird die Regelung schwierig.")
    ts = _linspace(0, t * 1.25, 60)
    r.plot = _verlauf("Hochlauf (konstantes Beschleunigungsmoment)", "Zeit t in s",
                      [{"titel": "Motordrehzahl", "einheit": "1/min", "fuellen": True,
                        "kurven": [_kurve("n", ts, [min(nm, nm * x / t) for x in ts])]}],
                      xname="t", xeinheit="s", marken=[{"x": t, "text": f"t_H = {fmt(t)} s"}])
    return r


# ---------------------------------------------------------------------------
# Gewindetrieb: Trapezgewindespindel und Kugelgewindetrieb
# ---------------------------------------------------------------------------

TRAPEZ = {"Tr 10×2": (10, 2), "Tr 12×3": (12, 3), "Tr 16×4": (16, 4), "Tr 20×4": (20, 4), "Tr 24×5": (24, 5),
          "Tr 28×5": (28, 5), "Tr 32×6": (32, 6), "Tr 36×6": (36, 6), "Tr 40×7": (40, 7), "Tr 44×7": (44, 7),
          "Tr 50×8": (50, 8), "Tr 60×9": (60, 9)}
SPINDELARTEN = ["Trapezgewinde (Gleitmutter)", "Kugelgewindetrieb"]


def gewindetrieb(art: str, F: float, v: float, gewinde: str = "Tr 20×4", mu: float = 0.1, m_mutter: float = 30,
                 p_zul: float = 10, d_kgt: float = 20, P_kgt: float = 5, eta_kgt: float = 0.9, C_kgt: float = 10,
                 L_erf: float = 10000) -> Rechnung:
    """F axial in N, v Verfahrgeschwindigkeit in mm/s, Maße in mm, C in kN."""
    r = Rechnung(f"Gewindetrieb – {art}")
    r.eingabe("Art", "", art)
    r.eingabe("Axialkraft", "F", F, "N")
    r.eingabe("Verfahrgeschwindigkeit", "v", v, "mm/s")
    S = r.schritt
    if art.startswith("Trapez"):
        d, P = TRAPEZ[gewinde]
        r.eingabe("Gewinde", "", gewinde)
        r.eingabe("Reibzahl", "μ", mu)
        r.eingabe("Mutterlänge", "m", m_mutter, "mm")
        d2 = S("Flankendurchmesser", r"d_2 = d - \frac{P}{2}", "d_2", d - P / 2, "mm")
        phi = S("Steigungswinkel", r"\varphi = \arctan\frac{P}{\pi\,d_2}", r"\varphi", math.degrees(math.atan(P / (PI * d2))), "°")
        rho = S("Reibungswinkel (Flankenwinkel 30°)", r"\rho' = \arctan\frac{\mu}{\cos 15^\circ}", r"\rho'",
                math.degrees(math.atan(mu / math.cos(math.radians(15)))), "°")
        M = S("Antriebsmoment (Heben/Vorschub)", r"M = F\,\frac{d_2}{2}\,\tan(\varphi + \rho')", "M",
              F * d2 / 2000 * math.tan(math.radians(phi + rho)), "N·m")
        eta = S("Wirkungsgrad", r"\eta = \frac{\tan\varphi}{\tan(\varphi + \rho')}", r"\eta",
                math.tan(math.radians(phi)) / math.tan(math.radians(phi + rho)))
        S("Rückstellmoment (Senken)", r"M_S = F\,\frac{d_2}{2}\,\tan(\varphi - \rho')", "M_S",
          F * d2 / 2000 * math.tan(math.radians(phi - rho)), "N·m")
        H1 = 0.5 * P
        p = S("Flächenpressung im Gewinde", r"p = \frac{F\,P}{\pi\,d_2\,H_1\,m}", "p", F * P / (PI * d2 * H1 * m_mutter), "N/mm²",
              f"Tragtiefe H1 = 0,5 · P = {fmt(H1)} mm")
        r.nachweis("Flächenpressung Mutter", p_zul / p if p > 0 else float("inf"), 1.0, r"S = \frac{p_{zul}}{p}", f"S = {fmt(p_zul)} / {fmt(p)}")
        selbst = phi < rho
        r.kennwerte = [("Antriebsmoment", f"{fmt(M)} N·m"), ("Wirkungsgrad", f"{fmt(eta * 100)} %"),
                       ("Selbsthemmung", "ja" if selbst else "nein")]
        r.hinweise.append("Selbsthemmend, wenn φ < ρ' – die Last kann die Spindel nicht zurückdrehen (bei "
                          "Erschütterungen trotzdem Bremse vorsehen). Reibzahl Stahl/Bronze geschmiert ≈ 0,08–0,12, "
                          "Stahl/Kunststoff ≈ 0,1–0,15. p_zul: Bronze ≈ 10–15 N/mm² (langsam), Kunststoff ≈ 5 N/mm².")
    else:
        d, P = d_kgt, P_kgt
        r.eingabe("Nenndurchmesser / Steigung", "d / P", f"{fmt(d)} / {fmt(P)}", "mm")
        r.eingabe("Wirkungsgrad", "η", eta_kgt)
        r.eingabe("dynamische Tragzahl", "C", C_kgt, "kN")
        M = S("Antriebsmoment", r"M = \frac{F\,P}{2000\,\pi\,\eta}", "M", F * P / (2000 * PI * eta_kgt), "N·m")
        eta = eta_kgt
        S("Rückdrehmoment (nicht selbsthemmend)", r"M_R = \frac{F\,P\,\eta}{2000\,\pi}", "M_R", F * P * eta_kgt / (2000 * PI), "N·m")
        L10 = S("Lebensdauer in Umdrehungen", r"L_{10} = \left(\frac{C}{F}\right)^3 10^6", "L_10", (C_kgt * 1000 / F) ** 3 * 1e6 if F > 0 else float("inf"), "U")
        n = v * 60 / P
        Lh = S("Lebensdauer in Stunden", r"L_{h} = \frac{L_{10}}{60\,n}", "L_h", L10 / (60 * n) if n > 0 else float("inf"), "h")
        r.nachweis("Lebensdauer", Lh / L_erf, 1.0, r"S = \frac{L_h}{L_{h,erf}}", f"S = {fmt(Lh)} / {fmt(L_erf)}")
        r.kennwerte = [("Antriebsmoment", f"{fmt(M)} N·m"), ("Lebensdauer", f"{fmt(Lh)} h"), ("Selbsthemmung", "nein – Bremse nötig")]
        r.hinweise.append("Kugelgewindetriebe sind nicht selbsthemmend: bei senkrechten Achsen Bremse vorsehen. "
                          "Vorspannung und Hublänge (Lebensdauer bei Kurzhub) nach Herstellerkatalog prüfen.")
    n = S("Spindeldrehzahl", r"n = \frac{60\,v}{P}", "n", 60 * v / P, "1/min")
    Pw = S("Antriebsleistung", r"P_A = \frac{2\pi\,n\,M}{60\,000}", "P_A", 2 * PI * n * M / 60000, "kW")
    r.kennwerte.append(("Drehzahl", f"{fmt(n)} 1/min"))
    r.kennwerte.append(("Leistung", f"{fmt(Pw * 1000)} W"))
    Fs = _linspace(0, max(F, 1) * 1.5, 40)
    k = M / F if F else 0
    r.plot = _verlauf("Antriebsmoment über der Axialkraft", "Axialkraft F in N",
                      [{"titel": "Antriebsmoment", "einheit": "N·m", "fuellen": True, "kurven": [_kurve("M", Fs, [k * f for f in Fs])]}],
                      xname="F", xeinheit="N", punkte=[{"x": F, "y": M, "text": "Betriebspunkt"}])
    return r
