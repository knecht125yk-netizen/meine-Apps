"""Erklärungen der Formelzeichen und Abkürzungen (für Tooltips und Export).

``erklaerungen(latex, kontext)`` zerlegt eine Formel in ihre Formelzeichen und liefert zu
jedem eine kurze Erklärung. Manche Zeichen bedeuten je nach Seite etwas anderes (h ist beim
Profil die Höhe, beim Zylinder der Hub) – dafür gibt es seitenbezogene Einträge in KONTEXT.
Der Kontext ist der Kurzname der Seite (siehe einstellungen.slug).
"""
from __future__ import annotations

import re
from typing import Dict, List, Tuple

GRIECH = {
    "alpha": "α", "beta": "β", "gamma": "γ", "delta": "δ", "Delta": "Δ", "varepsilon": "ε", "epsilon": "ε",
    "eta": "η", "lambda": "λ", "mu": "μ", "nu": "ν", "sigma": "σ", "tau": "τ", "varphi": "φ", "phi": "φ",
    "pi": "π", "rho": "ρ", "theta": "θ", "omega": "ω",
}
_AKZENT = re.compile(r"\\dot\s*$")
_TOKEN = re.compile(r"(\\[A-Za-z]+|[A-Za-z])((?:_(?:\{[^{}]*\}|\\[A-Za-z]+|[A-Za-z0-9]))?)")

# Allgemeine Bedeutungen
ALLGEMEIN: Dict[str, str] = {
    # Grundgrößen
    "F": "Kraft", "A": "Querschnittsfläche", "l": "Länge", "b": "Breite", "h": "Höhe", "d": "Durchmesser",
    "D": "Außendurchmesser", "s": "Stegdicke (Profil)", "t": "Flanschdicke (Profil)", "a": "Abstand",
    "e": "Schwerpunktabstand", "E": "Elastizitätsmodul (E-Modul)", "G": "Schubmodul", "nu": "Querkontraktionszahl (Poissonzahl)",
    "pi": "Kreiszahl π ≈ 3,1416", "Delta": "Änderung, Differenz (z. B. Δl = Längenänderung)",
    "n": "Anzahl", "i": "Trägheitsradius", "q": "Streckenlast (Kraft je Länge)", "I": "Flächenträgheitsmoment",
    "k": "kleinerer Lastabstand, k = min(a, b)", "p": "Flächenpressung", "P": "Leistung", "f": "Umrechnungsfaktor",
    "g": "Erdbeschleunigung", "m": "Masse", "v": "Geschwindigkeit", "Q": "Förderstrom (Volumenstrom)",
    "V": "Volumen", "dotV": "Volumenstrom", "u": "Übersetzungsverhältnis",
    # Spannungen und Festigkeit
    "sigma": "Normalspannung", "tau": "Schubspannung", "varepsilon": "Dehnung", "R_e": "Streckgrenze des Werkstoffs",
    "R_m": "Zugfestigkeit des Werkstoffs", "R_p02": "0,2-%-Dehngrenze (Schraube)", "sigma_b": "Biegespannung",
    "sigma_d": "vorhandene Druckspannung", "sigma_v": "Vergleichsspannung", "sigma_zul": "zulässige Spannung",
    "sigma_grenz": "Grenzspannung (Re oder Rm)", "sigma_vorh": "vorhandene Spannung", "sigma_K": "Knickspannung",
    "sigma_x": "Normalspannung in x-Richtung", "sigma_y": "Normalspannung in y-Richtung", "sigma_1": "größte Hauptspannung",
    "sigma_2": "kleinste Hauptspannung", "sigma_M": "Montagespannung im Spannungsquerschnitt",
    "tau_t": "Torsionsspannung", "tau_F": "Schubfließgrenze (τF = Re/√3)", "tau_a": "Abscherspannung",
    "tau_m": "mittlere Schubspannung", "tau_max": "größte Schubspannung",
    "S": "Sicherheit", "S_F": "Sicherheit gegen Fließen", "S_K": "Sicherheit gegen Knicken", "S_erf": "erforderliche Sicherheit",
    "eta": "Auslastung (vorhandene / zulässige Spannung)",
    # Querschnittswerte
    "I_y": "Flächenträgheitsmoment um die y-Achse", "I_z": "Flächenträgheitsmoment um die z-Achse",
    "I_min": "kleinstes Flächenträgheitsmoment", "I_p": "polares Flächenträgheitsmoment", "W_y": "Widerstandsmoment um y",
    "W_z": "Widerstandsmoment um z", "W_t": "Torsionswiderstandsmoment", "i_min": "kleinster Trägheitsradius",
    "e_zmax": "größter Randabstand", "A_i": "Teilfläche", "x_i": "Schwerpunktabstand der Teilfläche",
    "A_Steg": "Stegfläche", "A_proj": "projizierte Fläche (d · l)",
    # Biegung
    "M_max": "größtes Biegemoment", "f_max": "größte Durchbiegung", "f_F": "Durchbiegung unter der Last",
    "F_A": "Auflagerkraft links", "F_B": "Auflagerkraft rechts", "M_b": "Biegemoment",
    # Torsion / Wellen
    "M_t": "Torsionsmoment (Drehmoment)", "M_v": "Vergleichsmoment", "varphi": "Verdrehwinkel",
    "alpha_0": "Anstrengungsverhältnis (Biegung/Torsion)", "d_erf": "erforderlicher Durchmesser",
    "varphi_0": "Winkel der Hauptspannungsrichtung",
    # Knickung
    "l_k": "Knicklänge", "beta": "Knicklängenbeiwert (Eulerfall)", "lambda": "Schlankheitsgrad",
    "lambda_0": "Grenzschlankheit (Übergang Euler/Tetmajer)", "F_K": "Knickkraft",
    # Flächenpressung / Passfeder
    "p_zul": "zulässige Flächenpressung", "l_erf": "erforderliche Länge", "l_tr": "tragende Passfederlänge",
    "t_1": "Nuttiefe in der Welle",
}

KONTEXT: Dict[str, Dict[str, str]] = {
    "biegung": {"b": "Breite (Rechteck) bzw. Abstand der Last", "a": "Lastabstand bzw. Kragarmlänge",
                "F": "Einzellast", "I": "Flächenträgheitsmoment um die Biegeachse", "W": "Widerstandsmoment um die Biegeachse",
                "B": "Außenbreite des Rechteckrohrs", "H": "Außenhöhe des Rechteckrohrs", "L": "Stützweite bzw. Kraglänge",
                "M": "Biegemoment", "M_EA": "Einspannmoment am Lager A", "M_EB": "Einspannmoment am Lager B",
                "rho": "Dichte des Werkstoffs", "w": "Durchbiegung (nach unten positiv)", "x": "Stelle entlang des Balkens",
                "F_A": "Auflagerkraft A", "F_B": "Auflagerkraft B", "q": "Streckenlast", "q_eg": "Eigengewicht als Streckenlast",
                "t": "Wanddicke", "d": "Durchmesser (Rundstab) bzw. Innendurchmesser (Rohr)", "D": "Außendurchmesser",
                "h": "Höhe in Lastrichtung", "t_f": "Flanschdicke", "t_w": "Stegdicke", "f_zul": "zulässige Durchbiegung L/k",
                "M_LB": "Biegemoment nach Lehrbuchformel (nur Nutzlast)", "f_LB": "Durchbiegung nach Lehrbuchformel (nur Nutzlast)"},
    "schub-abscheren": {"n": "Anzahl der Scherflächen"},
    "flaechenpressung": {"A": "gepresste Fläche", "b": "Breite", "d": "Bolzen- bzw. Lagerdurchmesser", "l": "tragende Länge"},
    "knickung": {"F": "Druckkraft", "l": "Stablänge", "i": "Trägheitsradius"},
    "torsion": {"l": "Wellenlänge"},
    "sicherheitsnachweis": {"S": "vorhandene Sicherheit"},
    "schrauben": {
        "n": "Anzahl der Schrauben", "i": "Anzahl der Trennfugen", "P": "Gewindesteigung",
        "nu": "Ausnutzung der Dehngrenze beim Anziehen (ν = 0,9)", "A_s": "Spannungsquerschnitt der Schraube",
        "D_Km": "wirksamer Reibdurchmesser unter dem Kopf", "F_A": "axiale Betriebskraft (gesamt)",
        "F_A1": "axiale Betriebskraft je Schraube", "F_Q": "Querkraft (gesamt)", "F_Q1": "Querkraft je Schraube",
        "F_Kerf": "erforderliche Klemmkraft", "F_Mmin": "Mindest-Montagevorspannkraft",
        "F_Mmax": "maximale Montagevorspannkraft", "F_Mzul": "zulässige Montagevorspannkraft",
        "M_A": "Anziehdrehmoment", "alpha_A": "Anziehfaktor (Streuung des Anziehverfahrens)",
        "d_0": "Durchmesser für den Spannungsquerschnitt, d0 = (d2 + d3)/2", "d_2": "Flankendurchmesser des Gewindes",
        "mu_G": "Reibzahl im Gewinde", "mu_K": "Reibzahl unter dem Kopf", "mu_T": "Reibzahl in der Trennfuge",
    },
    "wellen": {"d": "Wellendurchmesser", "n": "Drehzahl", "P": "übertragene Leistung"},
    "passfedern": {"b": "Passfederbreite", "h": "Passfederhöhe", "l": "Passfederlänge", "d": "Wellendurchmesser",
                   "n": "Anzahl der Passfedern", "varphi": "Traganteil (1 Passfeder: 1, zwei: 0,75)",
                   "p": "Flächenpressung an der Nabe"},
    "zahnraeder": {
        "P": "Leistung", "a": "Achsabstand", "b": "Zahnbreite", "beta": "Schrägungswinkel", "i": "Übersetzung",
        "u": "Zähnezahlverhältnis z2/z1", "v": "Umfangsgeschwindigkeit am Teilkreis", "m_n": "Normalmodul",
        "m_t": "Stirnmodul", "alpha_n": "Normaleingriffswinkel (20°)", "alpha_t": "Stirneingriffswinkel",
        "z_1": "Zähnezahl Ritzel", "z_2": "Zähnezahl Rad", "z_n1": "Ersatzzähnezahl Ritzel", "z_n2": "Ersatzzähnezahl Rad",
        "n_1": "Drehzahl Ritzel", "n_2": "Drehzahl Rad", "T_1": "Drehmoment am Ritzel", "T_2": "Drehmoment am Rad",
        "d_1": "Teilkreisdurchmesser Ritzel", "d_2": "Teilkreisdurchmesser Rad", "d_a1": "Kopfkreisdurchmesser Ritzel",
        "d_a2": "Kopfkreisdurchmesser Rad", "d_f1": "Fußkreisdurchmesser Ritzel", "d_f2": "Fußkreisdurchmesser Rad",
        "d_b1": "Grundkreisdurchmesser Ritzel", "d_b2": "Grundkreisdurchmesser Rad",
        "F_t": "Umfangskraft (Tangentialkraft)", "F_r": "Radialkraft", "F_a": "Axialkraft",
        "varepsilon_alpha": "Profilüberdeckung", "varepsilon_beta": "Sprungüberdeckung",
        "K_A": "Anwendungsfaktor (Stöße aus Antrieb/Abtrieb)", "K_v": "Dynamikfaktor (innere Zusatzkräfte)",
        "Y_FS1": "Kopffaktor Ritzel (Zahnform + Spannungskorrektur)", "Y_FS2": "Kopffaktor Rad",
        "Y_varepsilon": "Überdeckungsfaktor (Zahnfuß)", "Y_beta": "Schrägenfaktor (Zahnfuß)",
        "Y_ST": "Spannungskorrekturfaktor des Prüfrads (= 2)", "Z_E": "Elastizitätsfaktor",
        "Z_H": "Zonenfaktor", "Z_varepsilon": "Überdeckungsfaktor (Flanke)", "Z_beta": "Schrägenfaktor (Flanke)",
        "E_1": "E-Modul Ritzel", "E_2": "E-Modul Rad", "nu_1": "Querkontraktionszahl Ritzel", "nu_2": "Querkontraktionszahl Rad",
        "sigma_F1": "Zahnfußspannung Ritzel", "sigma_F2": "Zahnfußspannung Rad", "sigma_H": "Flankenpressung (Hertz)",
        "sigma_Flim1": "Zahnfuß-Dauerfestigkeit Ritzel", "sigma_Flim2": "Zahnfuß-Dauerfestigkeit Rad",
        "sigma_Hlim1": "Flanken-Dauerfestigkeit Ritzel", "sigma_Hlim2": "Flanken-Dauerfestigkeit Rad",
        "S_F1": "Sicherheit Zahnfuß Ritzel", "S_F2": "Sicherheit Zahnfuß Rad",
        "S_H1": "Sicherheit Flanke Ritzel (Grübchen)", "S_H2": "Sicherheit Flanke Rad (Grübchen)",
    },
}
_ZYLINDER = {
    "D": "Kolbendurchmesser", "d": "Kolbenstangendurchmesser", "h": "Hub", "n": "Anzahl der Zylinder",
    "p": "Betriebsdruck in N/mm²", "p_bar": "Betriebsdruck in bar", "p_erf": "erforderlicher Druck",
    "p_atm": "Luftdruck der Umgebung (1,013 bar)", "A": "wirksame Fläche (Kolben- bzw. Ringfläche)",
    "A_K": "Kolbenfläche (Ausfahren)", "A_R": "Kolbenringfläche, Stangenseite (Einfahren)",
    "varphi": "Flächenverhältnis A_K / A_R", "eta": "Wirkungsgrad (Reibung der Dichtungen)",
    "eta_last": "Auslastung der Zylinder", "F_aus": "Kraft beim Ausfahren (Druckkraft)",
    "F_ein": "Kraft beim Einfahren (Zugkraft)", "F_erf": "erforderliche Kraft", "F_ges": "Gesamtkraft aller Zylinder",
    "S": "Sicherheitszuschlag auf die Kraft", "n_DH": "Doppelhübe pro Minute",
    "V": "Luftverbrauch je Doppelhub (Normliter)", "dotV": "Luftverbrauch aller Zylinder pro Minute",
    "Q": "Förderstrom der Pumpe",
    "v_aus": "Ausfahrgeschwindigkeit", "v_ein": "Einfahrgeschwindigkeit", "t_aus": "Ausfahrzeit", "t_ein": "Einfahrzeit",
    "P": "hydraulische Leistung",
}
KONTEXT["pneumatikzylinder"] = dict(_ZYLINDER)
KONTEXT["hydraulikzylinder"] = dict(_ZYLINDER, V="Ölvolumen je Doppelhub (alle Zylinder)")
KONTEXT["einheiten-umrechnen"] = {
    "F": "Kraft", "F_G": "Gewichtskraft", "F_ein": "eingegebene Kraft", "m": "Masse", "m_ein": "eingegebene Masse",
    "g": "Erdbeschleunigung", "f": "Umrechnungsfaktor der gewählten Einheit", "p": "Druck in Pascal",
    "p_ein": "eingegebener Druck", "p_bar": "Druck in bar", "p_N/mm^2": "Druck in N/mm² (= MPa)",
    "x": "eingegebener Wert", "x_SI": "Wert in der Basiseinheit (SI)", "T": "absolute Temperatur in Kelvin",
}
KONTEXT["auflagerkraefte-4-auflager"] = {
    "a": "Auflagerabstand in x-Richtung (von A nach B)", "b": "Auflagerabstand in y-Richtung (von A nach D)",
    "F": "Summe der Lasten", "F_i": "einzelne Last (Eigengewicht bzw. Zusatzlast)", "F_ges": "Gesamtlast (Summe aller Lasten)",
    "x_i": "x-Lage der Last ab Auflager A", "y_i": "y-Lage der Last ab Auflager A",
    "x_s": "x-Lage der Resultierenden (Lastschwerpunkt)", "y_s": "y-Lage der Resultierenden (Lastschwerpunkt)",
    "e_x": "Ausmittigkeit der Resultierenden zur Rahmenmitte in x", "e_y": "Ausmittigkeit der Resultierenden zur Rahmenmitte in y",
    "R_A": "Auflagerkraft A (links vorne, x = 0, y = 0)", "R_B": "Auflagerkraft B (rechts vorne, x = a, y = 0)",
    "R_C": "Auflagerkraft C (rechts hinten, x = a, y = b)", "R_D": "Auflagerkraft D (links hinten, x = 0, y = b)",
    "R_max": "größte Auflagerkraft", "R_zul": "zulässige Last je Auflager (z. B. Maschinenfuß)",
    "M_x": "Momentensumme um die x-Achse", "M_y": "Momentensumme um die y-Achse", "S": "vorhandene Sicherheit der Auflager",
}
KONTEXT["flaechen"] = {
    "A": "Fläche", "U": "Umfang", "U_a": "Umfang außen", "U_i": "Umfang innen",
    "D": "Durchmesser (außen)", "d": "Innendurchmesser bzw. Schenkellänge (Trapez)", "r": "Radius",
    "a": "Seite a (Länge, Grundseite, Kathete bzw. Seitenlänge)", "b": "Seite b (Breite, Kathete) bzw. Bogenlänge (Kreis)",
    "c": "Seite c (Grundseite, oben beim Trapez, Hypotenuse)", "g": "Grundseite", "h": "Höhe",
    "h_c": "Höhe auf die Seite c", "s": "halber Umfang (Heron), Wandstärke (Ring) bzw. Sehnenlänge",
    "e": "Diagonale (Quadrat, Rechteck, Raute) bzw. Eckmaß (Sechskant)", "f": "Diagonale f (Raute)",
    "m": "Mittellinie des Trapezes", "alpha": "Winkel α", "beta": "Winkel β bzw. Innenwinkel", "gamma": "Winkel γ",
    "hat_alpha": "Winkel α im Bogenmaß (α · π / 180°)", "lambda": "Achsenverhältnis (a − b) / (a + b)",
    "L": "Gesamtlänge des Langlochs", "B": "Breite des Langlochs", "l_m": "Mittenabstand der Rundungen",
    "n": "Eckenzahl", "r_u": "Umkreisradius", "r_i": "Inkreisradius", "s_w": "Schlüsselweite SW",
}
KONTEXT["koerper-volumen-masse"] = {
    "V": "Volumen", "V_i": "Innenvolumen (Füllmenge)", "O": "Oberfläche", "M": "Mantelfläche", "A": "Querschnittsfläche",
    "D": "Durchmesser (außen bzw. groß)", "d": "Innendurchmesser, kleiner Durchmesser bzw. Schnurstärke",
    "d_i": "Innendurchmesser des Rings", "a": "Länge bzw. Seite a", "b": "Breite bzw. Seite b",
    "h": "Höhe bzw. Länge", "t": "Wandstärke", "s": "Mantellinie (Kegel) bzw. Wandstärke (Rohr)",
    "e": "Raumdiagonale bzw. Eckmaß (Sechskant)", "h_a": "Höhe der Seitenfläche über a",
    "h_b": "Höhe der Seitenfläche über b", "s_w": "Schlüsselweite SW", "rho": "Dichte des Werkstoffs",
    "m": "Masse je Stück", "m_ges": "Gesamtmasse", "n": "Stückzahl",
}
KONTEXT["flaechentraegheitsmomente"] = {"b": "Breite bzw. Flanschbreite", "h": "Höhe", "e": "Schwerpunktabstand vom Steg"}

KONTEXT["traeger-mit-mehreren-lasten"] = {
    "L": "Trägerlänge", "x": "Laufkoordinate entlang des Trägers (von links)", "x_A": "Lage von Lager A",
    "x_B": "Lage von Lager B", "x_C": "Lage von Lager C", "M": "Biegemoment an der Stelle x",
    "w": "Durchbiegung an der Stelle x", "w_0B": "Durchbiegung an Lager B, wenn es entfernt wird (nur A und C tragen)",
    "delta_BB": "Durchbiegung an B infolge einer Einheitskraft 1 N an B (Nachgiebigkeit)",
}
KONTEXT["schwerpunkt"] = {
    "x_s": "Gesamtschwerpunkt in x", "y_s": "Gesamtschwerpunkt in y", "z_s": "Gesamtschwerpunkt in z",
    "y_i": "y-Lage des Schwerpunkts von Teil i", "z_i": "z-Lage des Schwerpunkts von Teil i",
}
KONTEXT["anschlagmittel"] = {"M": "Neigungs-/Lastfaktor nach EN 818-4 (Tragfähigkeit Gehänge = M · WLL je Strang)",
                             "W": "WLL: Tragfähigkeit (Working Load Limit) je Strang"}
KONTEXT["waelzlager"] = {
    "C": "dynamische Tragzahl (Katalog)", "C_0": "statische Tragzahl (Katalog)", "C_erf": "erforderliche dynamische Tragzahl",
    "K": "Kugellager", "R": "Rollenlager", "L_10": "nominelle Lebensdauer in Mio. Umdrehungen (90 % Erlebenswahrscheinlichkeit)",
    "L_10h": "nominelle Lebensdauer in Betriebsstunden", "L_herf": "geforderte Lebensdauer in Stunden",
    "L_nm": "erweiterte modifizierte Lebensdauer (mit a1 und a_ISO)", "X_0": "Radialfaktor (statisch)",
    "Y_0": "Axialfaktor (statisch)",
}
KONTEXT["passungen"] = {"N": "Nennmaß", "T_B": "Maßtoleranz der Bohrung (ES − EI)", "T_W": "Maßtoleranz der Welle (es − ei)",
                        "T_P": "Passtoleranz = T_B + T_W"}
KONTEXT["pressverband"] = {
    "K": "Hilfsgröße aus Elastizität und Durchmesserverhältnissen von Nabe und Welle", "R": "gemittelte Rautiefe Rz",
    "T": "Temperaturdifferenz zum Fügen (Nabe erwärmen)", "M_terf": "erforderliches Drehmoment",
    "R_eA": "Streckgrenze Nabe (Außenteil)", "R_eI": "Streckgrenze Welle (Innenteil)", "U_max": "Höchstübermaß",
    "U_min": "Mindestübermaß", "alpha_A": "Wärmeausdehnungskoeffizient der Nabe", "mu": "Haftbeiwert in der Fuge",
}
KONTEXT["schweissnaehte"] = {"W_w": "Widerstandsmoment der Nahtfläche", "gamma_M0": "Teilsicherheitsbeiwert Grundwerkstoff",
                             "gamma_M2": "Teilsicherheitsbeiwert Schweißverbindung"}
KONTEXT["federn"] = {"L": "Federlänge", "L_0": "unbelastete Länge", "L_c": "Blocklänge (alle Windungen liegen an)",
                     "R": "Federrate (Kraft je mm Federweg)", "w": "Wickelverhältnis D/d"}
KONTEXT["riemen-kettentrieb"] = {"L": "Riemenlänge (Wirklänge)", "M_1": "Drehmoment treibende Scheibe/Rad",
                                 "M_2": "Drehmoment getriebene Scheibe/Rad", "X": "Gliederzahl (rechnerisch)",
                                 "X_gew": "gewählte Gliederzahl (gerade Zahl)", "z_1": "Zähnezahl treibend",
                                 "z_2": "Zähnezahl getrieben"}
KONTEXT["motorauslegung"] = {"M_Mot": "Motormoment beim Beschleunigen", "M_Motst": "Motormoment bei konstanter Fahrt",
                             "M_N": "Nennmoment des gewählten Motors", "M_R": "Moment an Rad bzw. Trommel",
                             "mu": "Reibungs- bzw. Rollwiderstandszahl"}
KONTEXT["massentraegheit-hochlauf"] = {
    "J": "Massenträgheitsmoment des Körpers", "J_ges": "gesamtes Trägheitsmoment an der Motorwelle",
    "J_red": "auf die Motorwelle reduziertes Trägheitsmoment (J / i²)", "J_zus": "Zusatzträgheit (Motor, Kupplung)",
    "L": "Länge bzw. Dicke", "M_L": "Lastmoment an der Motorwelle", "M_Mot": "Motormoment im Hochlauf",
    "omega": "Winkelgeschwindigkeit", "r": "Abstand der Punktmasse von der Drehachse", "rho": "Dichte",
}
KONTEXT["gewindetrieb"] = {
    "C": "dynamische Tragzahl", "H_1": "Flankenüberdeckung (tragende Gewindetiefe)", "L_10": "Lebensdauer in Mio. Umdrehungen",
    "L_h": "Lebensdauer in Stunden", "L_herf": "geforderte Lebensdauer in Stunden", "M": "Antriebsmoment",
    "M_R": "Moment beim Rückdrehen", "M_S": "Spindelmoment", "mu": "Reibzahl im Gewinde", "rho": "Reibungswinkel",
}
KONTEXT["rohrleitungen"] = {"L": "Leitungslänge", "R": "Reynoldszahl Re", "rho": "Dichte des Mediums"}
KONTEXT["schnittwerte"] = {"L": "Bearbeitungslänge", "M_c": "Schnittmoment am Bohrer", "z": "Zähnezahl des Fräsers"}
KONTEXT["blech-biegen"] = {"L": "gestreckte Länge (Zuschnitt)", "r": "Innenbiegeradius"}
KONTEXT["waermeausdehnung"] = {"L": "Länge bzw. Durchmesser", "L_1": "Länge bei T1", "L_2": "Länge bei T2",
                               "T": "Temperatur", "T_1": "Temperatur vorher", "T_2": "Temperatur nachher",
                               "alpha": "Längenausdehnungskoeffizient", "alpha_2": "Ausdehnungskoeffizient Vergleichswerkstoff"}
KONTEXT["profile-bleche-gewicht"] = {"L": "Länge", "r": "Ausrundungsradius zwischen Steg und Flansch", "rho": "Dichte"}


def schluessel(basis: str, index: str) -> str:
    """\\sigma, {zul} → 'sigma_zul'."""
    basis = basis.lstrip("\\")
    index = re.sub(r"[{}\\,\s]", "", index.lstrip("_")) if index else ""
    return basis + ("_" + index if index else "")


def anzeige(key: str) -> str:
    """'sigma_zul' → 'σzul', 'F_aus' → 'Faus' (lesbar für Tooltips und Export)."""
    b, i = anzeige_teile(key)
    return b + i


def anzeige_teile(key: str):
    """'sigma_zul' → ('σ', 'zul') – Grundzeichen und Index getrennt (für tiefgestellte Darstellung)."""
    punkt = key.startswith("dot")
    basis, _, index = (key[3:] if punkt else key).partition("_")
    for g, z in GRIECH.items():
        index = re.sub(rf"(?<![A-Za-z]){g}(?![A-Za-z])", z, index)
    return GRIECH.get(basis, basis) + ("\u0307" if punkt else ""), index


def tokens(latex: str) -> List[Tuple[int, int, str]]:
    """Fundstellen der Formelzeichen: (Start, Ende, Schlüssel)."""
    out = []
    for m in _TOKEN.finditer(latex):
        basis, index = m.group(1), m.group(2)
        if basis.startswith("\\") and basis[1:] not in GRIECH:
            continue                       # Befehle wie \frac, \sqrt, \cos
        if m.start() > 0 and (latex[m.start() - 1].isalpha() or latex[m.start() - 1] == "\\"):
            continue                       # Teil eines Befehls oder Wortes
        start, key = m.start(), schluessel(basis, index)
        akzent = _AKZENT.search(latex[:start])
        if akzent:                         # \dot V → eigenes Zeichen „V̇“ (Volumenstrom)
            start, key = akzent.start(), "dot" + key
        out.append((start, m.end(), key))
    return out


def erklaerung(key: str, kontext: str = "") -> str:
    k = KONTEXT.get(kontext, {})
    if key in k:
        return k[key]
    if key in ALLGEMEIN:
        return ALLGEMEIN[key]
    basis = key.split("_")[0]          # z. B. 'sigma_xyz' → allgemeine Bedeutung von σ
    return k.get(basis) or ALLGEMEIN.get(basis, "")


def erklaerungen(latex: str, kontext: str = "") -> List[Tuple[str, str, str]]:
    """Formelzeichen einer Formel mit Erklärung: [(Schlüssel, Anzeige, Erklärung)], ohne Doppelte."""
    gesehen, out = set(), []
    for _, _, key in tokens(latex):
        if key in gesehen:
            continue
        gesehen.add(key)
        text = erklaerung(key, kontext)
        if text:
            out.append((key, anzeige(key), text))
    return out


# Abkürzungen in Eingabefeldern: (Kontext, Schlüssel) → Erklärung (Tooltip am Feldnamen)
EINGABE_HILFE: Dict[str, str] = {
    "S": "Erforderliche Sicherheit: um diesen Faktor muss die Grenzbelastung über der vorhandenen liegen. "
         "Übliche Werte: gegen Fließen 1,2–2, gegen Bruch 2–4, gegen Knicken 3–5.",
    "SF": "Erforderliche Sicherheit gegen Zahnfußbruch, üblich 1,4–2,0.",
    "SH": "Erforderliche Sicherheit gegen Grübchen an der Zahnflanke, üblich 1,0–1,3.",
    "KA": "Anwendungsfaktor KA: berücksichtigt Stöße aus Antrieb und Abtrieb. Gleichmäßig 1,0, leichte Stöße 1,25, "
          "mittlere 1,5, starke 1,75 und mehr.",
    "Kv": "Dynamikfaktor Kv: innere Zusatzkräfte durch Verzahnungsabweichungen, je nach Qualität und "
          "Umfangsgeschwindigkeit etwa 1,0–1,5.",
    "a0": "Anstrengungsverhältnis α0: wechselnde Biegung + ruhende Torsion ≈ 0,7, beide gleichartig ≈ 1,0.",
    "muT": "Reibzahl in der Trennfuge μT: Stahl/Stahl trocken ≈ 0,1–0,2.",
    "aA": "Anziehfaktor αA: Streuung der Vorspannkraft. Drehmomentschlüssel ≈ 1,4–1,6, Schlagschrauber ≈ 2,5–4.",
    "muG": "Reibzahl im Gewinde und unter dem Kopf μG: geölt ≈ 0,10–0,14, trocken ≈ 0,14–0,20.",
    "eta": "Wirkungsgrad η: Verluste durch Reibung der Dichtungen. Pneumatik ≈ 0,85–0,95, Hydraulik ≈ 0,9–0,97.",
    "reihe": "Baureihe: Festo und SMC bauen ihre Standardzylinder nach ISO-Normen, die Kolben- und "
             "Stangendurchmesser festlegen. Für andere Zylinder „Eigene Abmessungen eingeben“ wählen.",
    "g": "Baugröße: Kolbendurchmesser und Kolbenstangendurchmesser der gewählten Baureihe.",
    "n": "Anzahl der Doppelhübe (einmal aus- und einfahren) pro Minute – für den Luftverbrauch.",
    "Q": "Förderstrom der Pumpe in Litern pro Minute – bestimmt die Geschwindigkeit des Zylinders.",
    "r": "Ausfahren: Kraft wirkt auf die volle Kolbenfläche (Druckkraft). Einfahren: nur die Ringfläche "
         "neben der Kolbenstange (Zugkraft, kleiner).",
    "p": "Betriebsdruck als Überdruck (Manometeranzeige).",
    "F": "Kraft, die der Zylinder bzw. die Zylinder zusammen aufbringen müssen.",
}
EINGABE_HILFE_KONTEXT: Dict[str, Dict[str, str]] = {
    "auflagerkraefte-4-auflager": {
        "annahme": "Steifer Rahmen: der Rahmen verformt sich nicht, alle Auflager federn gleich (Maschinen, "
                   "verwindungssteife Grundrahmen). Weicher Rahmen: Lasten werden mit dem Hebelgesetz je Richtung "
                   "auf die Ecken verteilt (verwindungsweiche Rahmen, Roste).",
        "zug": "Normale Füße/Auflager können nur drücken. Erhält ein Auflager rechnerisch Zug, hebt es ab "
               "– dann trägt der Rahmen auf drei Auflagern. Verankerte Auflager (Dübel, Schrauben) können Zug aufnehmen.",
        "einheit": "Einheit für alle Lasten und Ergebnisse: kg (Masse, wird mit g = 9,81 m/s² umgerechnet), N oder kN.",
        "a": "Abstand der Auflager in x-Richtung (A → B). Auflager A liegt im Ursprung (x = 0, y = 0).",
        "b": "Abstand der Auflager in y-Richtung (A → D).",
        "G": "Eigengewicht von Rahmen bzw. Maschine, wirkt im Schwerpunkt (x_G, y_G).",
        "xG": "x-Lage des Schwerpunkts, gemessen ab Auflager A. Werte < 0 oder > a liegen außerhalb der Auflager.",
        "yG": "y-Lage des Schwerpunkts, gemessen ab Auflager A.",
        "anz": "Weitere Einzellasten (z. B. Aufbauten, Motor, Nutzlast) mit eigener Lage. Lage von Last 1 kann "
               "auch per Klick in die Draufsicht gesetzt werden.",
        "Rzul": "Zulässige Last je Auflager (z. B. Tragfähigkeit eines Maschinenfußes). 0 = keine Prüfung.",
    },
    "flaechen": {"form": "Form der Fläche. Die benötigten Maße werden darunter angezeigt."},
    "koerper-volumen-masse": {
        "form": "Form des Körpers. Die benötigten Maße werden darunter angezeigt.",
        "dichte": "Werkstoff für die Masseberechnung. Für andere Werkstoffe „Eigene Dichte eingeben“ wählen.",
        "rho": "Dichte in g/cm³ (= kg/dm³ = t/m³).",
        "anzahl": "Stückzahl für die Gesamtmasse.",
    },
    "zahnraeder": {"m": "Normalmodul mn nach DIN 780: Maß für die Zahngröße (Teilkreis-Ø = m · z bei Geradverzahnung).",
                   "beta": "Schrägungswinkel β: 0° = Geradverzahnung, üblich 8–20° bei Schrägverzahnung.",
                   "P": "Übertragene Leistung in kW.", "n1": "Drehzahl des Ritzels (kleineres Rad)."},
    "wellen": {"P": "Übertragene Leistung in kW.", "n": "Drehzahl der Welle.",
               "a0": EINGABE_HILFE["a0"], "Mb": "Biegemoment an der betrachteten Stelle."},
    "schrauben": {"n": "Anzahl der Schrauben, auf die sich die Kräfte verteilen.",
                  "i": "Anzahl der Trennfugen (reibschlüssig übertragende Fugen)."},
    "knickung": {"S": "Erforderliche Sicherheit gegen Knicken, üblich 3–5 (Euler) bzw. 2–4 (Tetmajer)."},
    "passfedern": {"pzul": "Zulässige Flächenpressung der Nabe: Stahl ≈ 90–150 N/mm², Grauguss ≈ 50–80 N/mm²."},
    "flaechenpressung": {"pzul": "Zulässige Flächenpressung, abhängig von Werkstoffpaarung und Belastungsart."},
    "pneumatikzylinder": {"S": "Sicherheitszuschlag auf die erforderliche Kraft. Pneumatik für ruhige Bewegung "
                               "nur bis ca. 70 % auslasten (S ≈ 1,4)."},
    "hydraulikzylinder": {"S": "Sicherheitszuschlag auf die erforderliche Kraft (Reserve für Druckverluste, Reibung)."},
    "einheiten-umrechnen": {"g": "Erdbeschleunigung: Normwert 9,80665 m/s², technisch oft 9,81 m/s².",
                            "wert": "Zahlenwert in der darunter gewählten Einheit.",
                            "temp": "Temperatur in der darunter gewählten Einheit (auch negativ)."},
    "vergleichsspannung": {"sx": "Normalspannung in x-Richtung (Zug +, Druck −).",
                           "sy": "Normalspannung in y-Richtung (Zug +, Druck −).", "tau": "Schubspannung in der x-y-Ebene."},
}


_NUR_ZYLINDER = {"n", "Q", "r", "g", "reihe", "p", "F"}   # Schlüssel mit anderer Bedeutung auf anderen Seiten


EINGABE_HILFE_KONTEXT.update({
    "traeger-mit-mehreren-lasten": {
        "lagerung": "Zwei Lager: Einfeldträger, Lager dürfen auch innen liegen (Kragarme). Drei Lager: Durchlaufträger "
                    "(statisch unbestimmt, gerechnet mit gleicher Biegesteifigkeit über die ganze Länge).",
        "xA": "Abstand von Lager A zum linken Trägerende.", "q": "Gleichmäßig verteilte Last über die ganze Länge, "
        "z. B. Eigengewicht (IPE 200 ≈ 0,22 N/mm).",
        "anz": "Anzahl der Einzellasten. Lasten nach unten positiv eingeben.",
    },
    "schwerpunkt": {"anz": "Anzahl der Teile. Bohrungen oder Ausschnitte mit negativer Masse bzw. Fläche eingeben."},
    "anschlagmittel": {
        "n": "Anzahl der Stränge. Bei 3 und 4 Strängen rechnet EN 818-4 mit höchstens 3 tragenden Strängen, "
             "weil sich die Last nie genau gleich verteilt.",
        "beta": "Winkel jedes Strangs zur Senkrechten. Über 60° ist das Anschlagen nicht zulässig.",
        "wll": "Tragfähigkeit eines einzelnen Strangs laut Kennzeichnung (Anhänger). 0 = nur Kräfte berechnen.",
    },
    "waelzlager": {
        "e": "Grenzwert e aus dem Lagerkatalog (Kegelrollen-/Schrägkugellager). Bei Rillenkugellagern wird e aus Fa/C0 ermittelt.",
        "Y": "Axialfaktor Y aus dem Lagerkatalog für Fa/Fr > e.",
        "aiso": "Lebensdauerbeiwert für Schmierung und Sauberkeit (Herstellerdiagramm). 1 = Normalbedingungen; "
                "gute Schmierung und Sauberkeit ergeben Werte bis über 10, Verschmutzung unter 0,5.",
        "zuv": "90 % ist der Katalogstandard (L10). Höhere Zuverlässigkeit verkürzt die rechnerische Lebensdauer (Faktor a1).",
    },
    "passungen": {"art": "Bewährte Passungen (Einheitsbohrung H bzw. Einheitswelle h), geordnet von großem Spiel bis "
                         "großem Übermaß – oder „Bohrung und Welle frei wählen“ für jede Toleranzklasse.",
                  "d": "Nennmaß 1 … 500 mm (Gültigkeitsbereich der ISO-286-Tabellen).",
                  "b_art": "Toleranzklasse nach ISO 286 oder eigene Abmaße (z. B. aus einer Zeichnung) eingeben.",
                  "w_art": "Toleranzklasse nach ISO 286 oder eigene Abmaße (z. B. aus einer Zeichnung) eingeben.",
                  "b_ga": "Grundabmaß (Lage des Toleranzfelds): A … G über der Nulllinie, H beginnt bei 0, "
                          "K … ZC zunehmend darunter (Übermaß).",
                  "w_ga": "Grundabmaß (Lage des Toleranzfelds): a … g unter der Nulllinie, h endet bei 0, "
                          "k … zc zunehmend darüber (Übermaß).",
                  "b_it": "Toleranzgrad (Größe des Toleranzfelds): kleiner = enger. Üblich IT6 … IT11.",
                  "w_it": "Toleranzgrad (Größe des Toleranzfelds): kleiner = enger. Üblich IT5 … IT11.",
                  "ES": "Oberes Abmaß der Bohrung in µm (1 µm = 0,001 mm).", "EI": "Unteres Abmaß der Bohrung in µm.",
                  "es": "Oberes Abmaß der Welle in µm.", "ei": "Unteres Abmaß der Welle in µm."},
    "pressverband": {
        "uquelle": "Übermaß aus einer ISO-Passung berechnen oder Mindest-/Höchstübermaß direkt eingeben.",
        "DiI": "Bohrung der Hohlwelle; 0 für eine Vollwelle.", "mu": "Haftbeiwert: Stahl/Stahl trocken, Längspressverband "
        "≈ 0,07–0,1; Querpressverband (geschrumpft) ≈ 0,12–0,2.",
        "Mt": "Drehmoment, das sicher übertragen werden soll. 0 = keine Prüfung.",
        "Sr": "Erforderliche Rutschsicherheit, üblich 1,5–2.",
    },
    "schweissnaehte": {
        "a": "Kehlnaht: Höhe des eingeschriebenen gleichschenkligen Dreiecks. Stumpfnaht: Blechdicke (durchgeschweißt).",
        "l": "Wirksame Länge einer Naht (ohne Endkrater). Bei Doppelnähten ist es die Länge jeder einzelnen Naht.",
        "Mb": "Biegemoment um die Nahtachse quer zur Nahtlänge.",
    },
    "federn": {"D": "Mittlerer Windungsdurchmesser = Außendurchmesser − d.", "n": "Anzahl der federnden Windungen "
               "(ohne die angelegten Endwindungen).", "F0": "Innere Vorspannkraft der Zugfeder (Datenblatt); erst "
               "darüber beginnt die Feder sich zu dehnen."},
    "riemen-kettentrieb": {"a": "Gewünschter Achsabstand. Bei Zahnriemen und Ketten wird er auf eine ganze Zahn-/Gliederzahl angepasst."},
    "motorauslegung": {
        "i": "Übersetzung des Getriebes. 0 = aus Motordrehzahl und Abtriebsdrehzahl berechnen.",
        "Sf": "Zuschlag auf die berechnete Leistung für Reserve und Betriebsart (üblich 1,1–1,5).",
        "s": "Verfahrweg für das Bewegungsprofil (Beschleunigen – Konstantfahrt – Bremsen). 0 = ohne.",
        "mu": "Fahrantrieb auf Schiene ≈ 0,005–0,01; Gummirad ≈ 0,02–0,03; Förderband ≈ 0,03–0,05.",
    },
    "massentraegheit-hochlauf": {"i": "Übersetzung zwischen Motor und Last (Motordrehzahl / Lastdrehzahl).",
                                 "Jz": "Trägheitsmoment von Motorläufer, Kupplung und Bremse (Datenblatt).",
                                 "ML": "Lastmoment während des Hochlaufs, bezogen auf die Motorwelle."},
    "gewindetrieb": {"mu": "Reibzahl Stahl/Bronze geschmiert ≈ 0,08–0,12; Stahl/Kunststoff ≈ 0,1–0,15.",
                     "m": "Tragende Länge der Mutter.", "pzul": "Zulässige Flächenpressung: Bronze ≈ 10–15 N/mm², "
                     "Kunststoff ≈ 2–5 N/mm², Grauguss ≈ 5–7 N/mm²."},
    "rohrleitungen": {"zeta": "Summe der Widerstandsbeiwerte aller Bögen, Verschraubungen, Ventile usw.",
                      "art": "Richtwert für die Strömungsgeschwindigkeit, aus dem der empfohlene Durchmesser folgt."},
    "hydrospeicher": {"z": "Isotherm bei langsamem Laden/Entladen (über ca. 3 min), adiabat bei schnellen Vorgängen.",
                      "f": "Vorfülldruck bezogen auf den minimalen Betriebsdruck, üblich 0,9."},
    "schnittwerte": {"vc": "0 = Richtwert aus der Tabelle für Werkstoff und Schneidstoff verwenden.",
                     "f": "Drehen/Bohren: Vorschub je Umdrehung. Fräsen: Vorschub je Zahn fz.",
                     "D": "Drehen: Werkstückdurchmesser. Fräsen/Bohren: Werkzeugdurchmesser."},
    "blech-biegen": {"beta": "Öffnungswinkel zwischen den Schenkeln: 90° = rechtwinklige Kante, 180° wäre flach.",
                     "a": "Schenkellänge als Außenmaß (bis zur Schnittlinie der Außenkanten)."},
    "waermeausdehnung": {"L": "Ausgangslänge oder -durchmesser bei der Temperatur T1."},
    "profile-bleche-gewicht": {"g": "Profilgröße nach Norm (IPE/HEA/HEB: EN 10365, UPN: DIN 1026)."},
})


def eingabe_hilfe(kontext: str, key: str) -> str:
    """Erklärung zu einem Eingabefeld (Tooltip am Feldnamen), leer wenn keine nötig ist."""
    k = EINGABE_HILFE_KONTEXT.get(kontext, {})
    if key in k:
        return k[key]
    if key in _NUR_ZYLINDER and kontext not in ("pneumatikzylinder", "hydraulikzylinder"):
        return ""
    return EINGABE_HILFE.get(key, "")


def markiert(latex: str, kontext: str = ""):
    """Formel für KaTeX mit \\htmlData-Markierungen je Formelzeichen (für Tooltips im Browser).

    Liefert (latex_markiert, {nr: [Anzeige-Grundzeichen, Index, Erklärung]}).
    """
    teile, legende, pos, nummern = [], {}, 0, {}
    for start, ende, key in tokens(latex):
        text = erklaerung(key, kontext)
        if not text:
            continue
        nr = nummern.setdefault(key, len(nummern))
        b, i = anzeige_teile(key)
        legende[nr] = [b, i, text]
        teile.append(latex[pos:start])
        teile.append(f"\\htmlData{{z={nr}}}{{{latex[start:ende]}}}")
        pos = ende
    teile.append(latex[pos:])
    return "".join(teile), legende
