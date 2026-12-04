import math

import pytest

from mbrechner import formeln as f
from mbrechner.profile import berechne
from mbrechner.werkstoffe import werkstoff

S235 = werkstoff("S235JR")


def approx(x, rel=1e-6):
    return pytest.approx(x, rel=rel)


# --- Profile ---------------------------------------------------------------

def test_rechteck():
    q = berechne("Rechteck", {"b": 20, "h": 40})
    assert q.A == 800
    assert q.Iy == approx(20 * 40 ** 3 / 12)
    assert q.Wy == approx(20 * 40 ** 2 / 6)
    assert q.Iz == approx(40 * 20 ** 3 / 12)


def test_rund_und_rohr():
    q = berechne("Rund", {"d": 30})
    assert q.Iy == approx(math.pi * 30 ** 4 / 64)
    assert q.Wt == approx(math.pi * 30 ** 3 / 16)
    r = berechne("Rohr", {"D": 40, "d": 30})
    assert r.A == approx(math.pi * (40 ** 2 - 30 ** 2) / 4)
    assert r.Ip == approx(math.pi * (40 ** 4 - 30 ** 4) / 32)
    with pytest.raises(ValueError):
        berechne("Rohr", {"D": 30, "d": 40})


def test_i_profil_ipe200_naeherung():
    # IPE 200 (ohne Ausrundungsradien): Tabelle Iy = 1943 cm⁴ inkl. Radien
    q = berechne("I-Profil", {"h": 200, "b": 100, "s": 5.6, "t": 8.5})
    assert q.A == approx(2 * 100 * 8.5 + 183 * 5.6)
    assert 1.80e7 < q.Iy < 1.95e7


def test_u_profil_schwerpunkt():
    q = berechne("U-Profil", {"h": 100, "b": 50, "s": 6, "t": 8.5})
    assert 0 < q.ez < 25
    assert q.Iz > 0 and q.Iy > q.Iz


# --- Biegung ---------------------------------------------------------------

def test_einfeldtraeger_mitte_entspricht_standardformel():
    q = berechne("Rechteck", {"b": 20, "h": 40})
    F, l = 1000, 1000
    r = f.biegung(f.LASTFAELLE[0], F, l, l / 2, q, S235)
    assert r.wert("M_max") == approx(F * l / 4)
    assert r.wert("f_max") == approx(F * l ** 3 / (48 * S235.E * q.Iy))
    assert r.wert(r"\sigma_b") == approx(F * l / 4 / q.Wy)
    # Biegelinie: Maximum stimmt mit Formel überein
    assert max(r.plot["w"]) == approx(r.wert("f_max"), rel=1e-3)


def test_einfeldtraeger_ausmittig_numerisch():
    q = berechne("Rund", {"d": 30})
    r = f.biegung(f.LASTFAELLE[0], 2000, 800, 200, q, S235)
    assert max(r.plot["w"]) == approx(r.wert("f_max"), rel=1e-3)
    assert r.wert("F_A") + r.wert("F_B") == approx(2000)


def test_streckenlast_und_kragtraeger():
    q = berechne("Rechteck", {"b": 20, "h": 40})
    E, I = S235.E, q.Iy
    r = f.biegung(f.LASTFAELLE[1], 2.0, 1000, 0, q, S235)
    assert r.wert("M_max") == approx(2 * 1000 ** 2 / 8)
    assert r.wert("f_max") == approx(5 * 2 * 1000 ** 4 / (384 * E * I))
    r = f.biegung(f.LASTFAELLE[2], 500, 600, 0, q, S235)
    assert r.wert("f_max") == approx(500 * 600 ** 3 / (3 * E * I))
    assert r.plot["w"][-1] == approx(r.wert("f_max"))
    r = f.biegung(f.LASTFAELLE[3], 1.0, 600, 0, q, S235)
    assert r.wert("f_max") == approx(600 ** 4 / (8 * E * I))
    assert r.plot["w"][-1] == approx(r.wert("f_max"))


def test_biegung_nachweis():
    q = berechne("Rechteck", {"b": 20, "h": 40})
    r = f.biegung(f.LASTFAELLE[2], 500, 600, 0, q, S235, S_erf=1.5)
    sigma = 500 * 600 / q.Wy
    assert r.nachweise[0].vorhanden == approx(235 / sigma)
    assert r.nachweise[0].erfuellt == (235 / sigma >= 1.5)


# --- Knickung --------------------------------------------------------------

def test_euler_elastisch():
    q = berechne("Rund", {"d": 20})
    r = f.knickung(2, 2000, 1000, q, S235)
    i = 20 / 4
    lam = 2000 / i
    assert r.wert(r"\lambda") == approx(lam)
    assert r.wert("F_K") == approx(math.pi ** 2 * S235.E * q.I_min / 2000 ** 2)


def test_eulerfaelle_knicklaengen():
    q = berechne("Rund", {"d": 20})
    for fall, beta in [(1, 2.0), (2, 1.0), (3, 0.7), (4, 0.5)]:
        r = f.knickung(fall, 1000, 1000, q, S235)
        assert r.wert("l_k") == approx(beta * 1000)


def test_tetmajer_bereich():
    q = berechne("Rund", {"d": 40})  # i = 10
    r = f.knickung(2, 800, 1000, q, S235)  # λ = 80 < 104
    assert r.wert(r"\sigma_K") == approx(310 - 1.14 * 80)


def test_kurzer_stab_auf_re_begrenzt():
    q = berechne("Rund", {"d": 40})
    r = f.knickung(4, 100, 1000, q, S235)  # λ = 5
    assert r.wert(r"\sigma_{K,eff}") == approx(235)


def test_johnson_fuer_werkstoff_ohne_tetmajer():
    alu = werkstoff("EN AW-6082 T6")
    q = berechne("Rund", {"d": 40})
    r = f.knickung(2, 400, 1000, q, alu)  # λ = 40
    erwartet = alu.Re - alu.Re ** 2 / (4 * math.pi ** 2 * alu.E) * 40 ** 2
    assert r.wert(r"\sigma_K") == approx(erwartet)


# --- Zug, Torsion, Schub, Pressung ----------------------------------------

def test_zug():
    q = berechne("Rund", {"d": 10})
    r = f.zug_druck(10000, 1000, q, S235)
    assert r.wert(r"\sigma") == approx(10000 / q.A)
    assert r.wert(r"\Delta l") == approx(10000 * 1000 / (S235.E * q.A))


def test_torsion():
    q = berechne("Rund", {"d": 30})
    r = f.torsion(100, 500, q, S235)
    assert r.wert(r"\tau_t") == approx(100000 / (math.pi * 30 ** 3 / 16))
    G = 210000 / 2.6
    assert r.wert(r"\varphi") == approx(100000 * 500 / (G * q.Ip))
    with pytest.raises(ValueError):
        f.torsion(100, 500, berechne("Rechteck", {"b": 10, "h": 10}), S235)


def test_schub():
    q = berechne("Rund", {"d": 10})
    r = f.schub(f.SCHUBARTEN[0], 5000, q, S235, n=2)
    assert r.wert(r"\tau") == approx(5000 / (2 * q.A))
    q2 = berechne("Rechteck", {"b": 10, "h": 20})
    r = f.schub(f.SCHUBARTEN[1], 1000, q2, S235)
    assert r.wert(r"\tau") == approx(1.5 * 1000 / 200)


def test_flaechenpressung():
    r = f.flaechenpressung(f.PRESSUNGSARTEN[1], 10000, 20, 25, 100)
    assert r.wert("p") == approx(20)
    assert r.nachweise[0].erfuellt


def test_von_mises():
    r = f.vergleichsspannung(100, 0, 50, S235)
    assert r.wert(r"\sigma_v") == approx(math.sqrt(100 ** 2 + 3 * 50 ** 2))
    assert r.wert(r"\sigma_1") + r.wert(r"\sigma_2") == approx(100)
    # reiner Schub: σv = √3 τ
    r = f.vergleichsspannung(0, 0, 10, S235)
    assert r.wert(r"\sigma_v") == approx(math.sqrt(3) * 10)


# --- Schrauben, Welle, Passfeder ------------------------------------------

def test_schraube_m10_88_vorspannkraft_plausibel():
    r = f.schraube("M10", "8.8", FA=0, FQ=0)
    # Größenordnung laut VDI-2230-Tabellen: M10 8.8, μG = 0,12 → F_M ≈ 26–30 kN, M_A ≈ 50 Nm
    assert 24000 < r.wert("F_Mzul") < 31000
    assert r.wert("M_A") == pytest.approx(50, rel=0.15)


def test_schraube_klemmkraft():
    r = f.schraube("M12", "8.8", FA=4000, FQ=6000, n=2, mu_T=0.15, i=1, alpha_A=1.6)
    assert r.wert("F_Kerf") == approx(3000 / 0.15)
    assert r.wert("F_Mmax") == approx(1.6 * (20000 + 2000))


def test_welle():
    w = werkstoff("E335")
    r = f.welle(10, 1450, 50, 30, w)
    Mt = 9550 * 10 / 1450
    assert r.wert("M_t") == approx(Mt)
    tt = 16 * Mt * 1000 / (math.pi * 30 ** 3)
    sb = 32 * 50000 / (math.pi * 30 ** 3)
    assert r.wert(r"\sigma_v") == approx(math.sqrt(sb ** 2 + 3 * (0.7 * tt) ** 2))
    # Mit d_erf ergibt sich genau σv = σzul
    d_erf = r.wert("d_erf")
    r2 = f.welle(10, 1450, 50, d_erf, w)
    assert r2.wert(r"\sigma_v") == approx(w.Re / 2.0, rel=1e-6)


def test_passfeder():
    assert f.passfeder_masse(30) == (8, 7, 4.0)
    assert f.passfeder_masse(40) == (12, 8, 5.0)
    r = f.passfeder(40, 200, 50, 90)
    p = 2 * 200000 / (40 * 3 * 38)
    assert r.wert("p") == approx(p)
    with pytest.raises(ValueError):
        f.passfeder_masse(200)


def test_sicherheitsnachweis():
    r = f.sicherheitsnachweis(100, f.GRENZEN[0], S235, 1.5)
    assert r.nachweise[0].vorhanden == approx(2.35)
    assert r.alle_erfuellt
    r = f.sicherheitsnachweis(200, f.GRENZEN[0], S235, 1.5)
    assert not r.alle_erfuellt


def test_querschnittswerte_rechnung():
    r = f.querschnittswerte("Rohr", {"D": 40, "d": 30})
    assert r.wert("I_p") > 0


# --- Zahnräder -------------------------------------------------------------

def test_zahnrad_geradverzahnt():
    r = f.zahnrad(5.5, 1450, 2, 20, 61, 25, 0, "16MnCr5 (einsatzgehärtet)", "42CrMo4 (vergütet)")
    assert r.wert("u") == approx(61 / 20)
    assert r.wert("d_1") == approx(40)
    assert r.wert("d_a2") == approx(126)
    assert r.wert("d_f1") == approx(35)
    assert r.wert("a") == approx(81)
    T1 = 9550 * 5.5 / 1450
    assert r.wert("F_t") == approx(2 * T1 * 1000 / 40)
    assert r.wert("F_r") == approx(r.wert("F_t") * math.tan(math.radians(20)))
    assert r.wert("F_a") == approx(0, rel=1e-9) or abs(r.wert("F_a")) < 1e-9
    assert r.wert("Z_E") == pytest.approx(189.8, abs=0.1)     # Stahl/Stahl
    assert r.wert("Z_H") == pytest.approx(2.495, abs=0.002)   # β = 0, x = 0
    assert 1.5 < r.wert(r"\varepsilon_\alpha") < 1.8          # typisch für z = 20/61
    assert r.wert(r"\varepsilon_\beta") == approx(0, rel=1e-9) or r.wert(r"\varepsilon_\beta") < 1e-12
    assert len(r.nachweise) == 4


def test_zahnrad_schraeg_kraefte_und_geometrie():
    r = f.zahnrad(10, 1000, 3, 25, 50, 40, 15, "C45E (vergütet)", "C45E (vergütet)")
    mt = 3 / math.cos(math.radians(15))
    assert r.wert("m_t") == approx(mt)
    assert r.wert("d_2") == approx(50 * mt)
    assert r.wert("F_a") == approx(r.wert("F_t") * math.tan(math.radians(15)))
    assert r.wert(r"\varepsilon_\beta") == approx(40 * math.sin(math.radians(15)) / (3 * math.pi))
    # Schrägverzahnung senkt die Flankenpressung gegenüber gerader Verzahnung
    gerade = f.zahnrad(10, 1000, 3, 25, 50, 40, 0, "C45E (vergütet)", "C45E (vergütet)")
    assert r.wert("F_t") < gerade.wert("F_t")


def test_zahnrad_hinweise_und_fehler():
    r = f.zahnrad(1, 1000, 2, 12, 40, 20, 0, "C45E (vergütet)", "C45E (vergütet)")
    assert any("Unterschnitt" in h for h in r.hinweise)
    with pytest.raises(ValueError):
        f.zahnrad(1, 1000, 2, 4, 40, 20, 0, "C45E (vergütet)", "C45E (vergütet)")


def test_zahnrad_ueberlast_nicht_erfuellt():
    r = f.zahnrad(200, 500, 1, 20, 40, 10, 0, "EN-GJL-250 (Grauguss)", "EN-GJL-250 (Grauguss)")
    assert not r.alle_erfuellt


# --- Pneumatik- und Hydraulikzylinder ---------------------------------------

def test_pneumatikzylinder_kraefte_und_anzahl():
    r = f.zylinder("Pneumatik", 6, 50, 20, 100, 3000, f.RICHTUNGEN[0], 0.9, 1.2, spiele_min=10)
    AK = math.pi * 50 ** 2 / 4
    AR = math.pi * (50 ** 2 - 20 ** 2) / 4
    assert r.wert("A_K") == approx(AK)
    assert r.wert("F_aus") == approx(0.6 * AK * 0.9)
    assert r.wert("F_ein") == approx(0.6 * AR * 0.9)
    assert r.wert("n") == math.ceil(1.2 * 3000 / (0.6 * AK * 0.9))   # = 4
    assert r.wert("V_dh") == approx((AK + AR) * 100 * (6 + 1.013) / 1.013 / 1e6)
    assert r.alle_erfuellt
    assert r.tabelle["zeilen"][r.tabelle["markiert"]][0] == "Ø 50"


def test_zylinder_einfahren_braucht_mehr_zylinder():
    aus = f.zylinder("Pneumatik", 6, 32, 12, 50, 2000, f.RICHTUNGEN[0], 0.9, 1.0)
    ein = f.zylinder("Pneumatik", 6, 32, 12, 50, 2000, f.RICHTUNGEN[1], 0.9, 1.0)
    assert ein.wert("n") >= aus.wert("n")


def test_hydraulikzylinder_geschwindigkeit_und_leistung():
    r = f.zylinder("Hydraulik", 160, 63, 36, 300, 50000, f.RICHTUNGEN[0], 0.95, 1.1, Q_lmin=40)
    AK = math.pi * 63 ** 2 / 4
    n = r.wert("n")
    assert n == math.ceil(1.1 * 50000 / (16 * AK * 0.95))
    assert r.wert("v_aus") == approx(40e6 / 60 / (n * AK) / 1000)
    assert r.wert("P") == approx(160 * 40 / 600)
    # mit n Zylindern reicht der erforderliche Druck aus
    assert r.wert("p_erf") <= 160 + 1e-9


def test_zylinder_ungueltig():
    with pytest.raises(ValueError):
        f.zylinder("Pneumatik", 6, 20, 25, 50, 100, f.RICHTUNGEN[0], 0.9)


# ---------------------------------------------------------------------------
# Statik und Geometrie
# ---------------------------------------------------------------------------
from mbrechner import geometrie as geo  # noqa: E402
from mbrechner import statik  # noqa: E402


def test_vier_auflager_mittig_gleich_verteilt():
    r = statik.vier_punkte(1000, 600, [("G", 400, 500, 300)])
    assert r.plot["R"] == pytest.approx([100, 100, 100, 100])


def test_vier_auflager_steif_und_gleichgewicht():
    lasten = [("G", 400, 600, 400), ("Last 1", 200, 950, 300)]
    for annahme in statik.ANNAHMEN:
        R = statik.vier_punkte(1200, 800, lasten, annahme).plot["R"]
        assert sum(R) == pytest.approx(600)
        assert R[1] * 1200 + R[2] * 1200 == pytest.approx(400 * 600 + 200 * 950)   # ΣM um y-Achse
        assert R[2] * 800 + R[3] * 800 == pytest.approx(400 * 400 + 200 * 300)     # ΣM um x-Achse
    R = statik.vier_punkte(1200, 800, lasten).plot["R"]
    assert R == pytest.approx([133.333, 191.667, 166.667, 108.333], rel=1e-4)


def test_vier_auflager_abheben_und_verankert():
    lasten = [("G", 400, 600, 400), ("Last 1", 600, 1500, 900)]
    r = statik.vier_punkte(1200, 800, lasten)
    assert r.plot["abgehoben"] == "A"
    assert r.plot["R"] == pytest.approx([0, 125, 825, 50])
    v = statik.vier_punkte(1200, 800, lasten, zug=statik.ZUG[1]).plot["R"]
    assert v[0] == pytest.approx(-162.5)


def test_vier_auflager_kippen_und_nachweis():
    r = statik.vier_punkte(1000, 1000, [("G", 100, 1500, 500)], R_zul=50)
    assert any("kippt" in h for h in r.hinweise)
    r = statik.vier_punkte(1000, 1000, [("G", 400, 500, 500)], R_zul=150)
    assert r.alle_erfuellt
    assert not statik.vier_punkte(1000, 1000, [("G", 400, 500, 500)], R_zul=90).alle_erfuellt


def _w(**k):
    return dict(dict(D=100, d=60, a=100, b=60, c=80, h=50, r=50, alpha=90, n=6, sw=24, t=5), **k)


def test_flaechen():
    assert geo.flaeche("Kreis", _w(D=100)).wert("A") == pytest.approx(math.pi * 2500)
    assert geo.flaeche("Kreisring", _w()).wert("A") == pytest.approx(math.pi * (100 ** 2 - 60 ** 2) / 4)
    r = geo.flaeche("Dreieck (drei Seiten)", _w(a=3, b=4, c=5))
    assert r.wert("A") == pytest.approx(6)
    assert r.wert(r"\gamma") == pytest.approx(90)
    assert geo.flaeche("Sechskant (Schlüsselweite)", _w(sw=24)).wert("e") == pytest.approx(27.7128, rel=1e-5)
    assert geo.flaeche("Kreisausschnitt (Sektor)", _w(r=10, alpha=360)).wert("A") == pytest.approx(math.pi * 100)
    assert geo.flaeche("Kreisabschnitt (Segment)", _w(r=10, alpha=180)).wert("A") == pytest.approx(math.pi * 50)
    assert geo.flaeche("Regelmäßiges Vieleck", _w(n=4, a=10)).wert("A") == pytest.approx(100)
    assert geo.flaeche("Langloch", _w(a=60, b=60)).wert("A") == pytest.approx(math.pi * 900)
    e = geo.flaeche("Ellipse", _w(a=100, b=100))
    assert e.wert("U") == pytest.approx(math.pi * 100)
    with pytest.raises(ValueError):
        geo.flaeche("Dreieck (drei Seiten)", _w(a=1, b=1, c=5))
    for form in geo.FLAECHEN:
        assert geo.flaeche(form, _w()).plot["typ"] == "skizze"


def test_koerper():
    r = geo.koerper("Würfel", _w(a=100), "Stahl – 7,85 g/cm³")
    assert r.wert("V") == pytest.approx(1e6)
    assert r.wert("m") == pytest.approx(7.85)
    assert geo.koerper("Kugel", _w(D=10), "Wasser – 1,0 g/cm³").wert("V") == pytest.approx(math.pi * 1000 / 6)
    k = geo.koerper("Kegelstumpf", _w(D=40, d=40, h=10), geo.EIGENE_DICHTE, rho_eigen=2, anzahl=3)
    assert k.wert("V") == pytest.approx(math.pi * 400 * 10)
    assert k.wert("m_ges") == pytest.approx(3 * k.wert("m"))
    assert geo.koerper("Rohr (Hohlzylinder)", _w(D=60, d=40, h=1000), "Stahl – 7,85 g/cm³").wert("m") == \
        pytest.approx(math.pi * (3600 - 1600) / 4 * 1000 * 7.85e-6)
    with pytest.raises(ValueError):
        geo.koerper("Rechteckrohr / Vierkantrohr", _w(a=20, b=20, t=10), "Stahl – 7,85 g/cm³")
    for form in geo.KOERPER:
        p = geo.koerper(form, _w(), "Stahl – 7,85 g/cm³").plot
        assert p["typ"] == "skizze" and p["linien"]


# --- Runde 3: Maschinenelemente, Antrieb, Statik, Fluid, Werkstatt -------------------------------------
from mbrechner import antrieb, elemente as el, fluid, werkstatt as ws
from mbrechner.profile import berechne as _profil
from mbrechner.werkstoffe import werkstoff as _wst


def test_waelzlager_lebensdauer():
    r = el.waelzlager(el.LAGERARTEN[0], 14, 7.8, 2, 0, 1500, 20000, "90 % (Standard L10)", 0.37, 1.6, 1, 1)
    assert r.wert("L_10") == pytest.approx(343)                 # (14/2)³
    assert r.wert("L_10h") == pytest.approx(343e6 / 90000)
    assert r.wert("C_erf") == pytest.approx(2 * 1800 ** (1 / 3))


@pytest.mark.parametrize("d,klasse,erwartet", [(25, "k6", (15, 2)), (25, "g6", (-7, -20)), (40, "s6", (59, 43)),
                                                (60, "f7", (-30, -60)), (100, "r6", (73, 51))])
def test_iso286_welle(d, klasse, erwartet):
    assert el.welle_abmasse(d, klasse) == erwartet


@pytest.mark.parametrize("d,klasse,erwartet", [(25, "H7", (21, 0)), (40, "K7", (7, -18)), (30, "N9", (0, -52)),
                                                (50, "P7", (-17, -42))])
def test_iso286_bohrung(d, klasse, erwartet):
    assert el.bohrung_abmasse(d, klasse) == erwartet


def test_passung_spiel_und_uebermass():
    r = el.passung(25, "H7", "k6")
    assert r.wert("P_SH") == 19 and r.wert("P_SM") == -15


@pytest.mark.parametrize("klasse,erwartet", [("K7", (6, -15)), ("M7", (0, -21)), ("N7", (-7, -28)),
                                             ("P7", (-14, -35)), ("R7", (-20, -41)), ("S7", (-27, -48)),
                                             ("JS7", (10.5, -10.5))])
def test_iso286_bohrung_25mm(klasse, erwartet):
    assert el.bohrung_abmasse(25, klasse) == pytest.approx(erwartet)


def test_iso286_sonderfaelle():
    assert el.welle_abmasse(40, "u8") == (99, 60)
    with pytest.raises(ValueError):
        el.welle_abmasse(25, "j9")


def test_passung_seite_vorgabe_und_eigene_abmasse():
    from mbrechner import seiten
    w = {p.key: p.std if p.std is not None else p.optionen[0] for p in seiten._passung_params()}
    r = seiten._passung_rechnen(w)
    assert r.wert("P_SH") == 41 and r.wert("P_SM") == 7          # H7/g6 bei 25 mm
    p = r.plot
    assert p["typ"] == "toleranz" and p["bohrung"]["oben"] == 21 and p["welle"]["unten"] == -20
    w.update(art=el.EIGENE_KLASSEN, b_art="Eigene Abmaße", ES=30, EI=10, w_art="Toleranzklasse", w_ga="h", w_it="IT6")
    r = seiten._passung_rechnen(w)
    assert r.wert("P_SH") == 43 and r.wert("P_SM") == 10


def test_feder_rate():
    r = el.feder("Druckfeder", 2, 16, 8, 60, 15)
    assert r.wert("R") == pytest.approx(81500 * 2 ** 4 / (8 * 16 ** 3 * 8))
    assert r.wert("F") == pytest.approx(r.wert("R") * 15)


def test_pressverband_und_schweissnaht_rechnen():
    a, i = _wst("S355J2"), _wst("C45E (vergütet)")
    r = el.pressverband(40, 80, 0, 40, 43 - 25, 59, a.E, a.nu, a.Re, i.E, i.nu, i.Re, 0.12, 6.3, 4, 11.5e-6, 200, 1.5, "H7/s6")
    assert r.schritte and r.nachweise
    r = el.schweissnaht(el.NAHTARTEN[0], 4, 100, 20000, 15000, 500, list(el.SCHWEISS_STAHL)[0], 1.25)
    assert r.nachweise


def test_zugmittel_alle_arten():
    for art in el.ZUGMITTEL:
        r = el.zugmittel(art, 3, 1450, 400, 100, 200, 19, 38, 15.875 if art == "Rollenkette" else 8)
        assert r.kennwerte


def test_anschlagmittel_zwei_straenge():
    r = statik.anschlag(2000, "2 Stränge", 45, 0)
    assert r.wert("F_S") == pytest.approx(2000 * 9.81 / (2 * math.cos(math.radians(45))))
    with pytest.raises(ValueError):
        statik.anschlag(2000, "2 Stränge", 70, 0)


def test_durchlauftraeger_gleichlast():
    # Zweifeldträger, gleiche Felder, Gleichlast: Mittellager 1,25·q·l, Endlager 0,375·q·l
    r = statik.traeger(2000, statik.LAGERUNGEN[1], 0, 1000, 2000, 1.0, [], _profil("Rechteck", {"b": 40, "h": 80}),
                       _wst("S235JR"))
    assert r.wert("F_B") == pytest.approx(1250, rel=1e-3)
    assert r.wert("F_A") == pytest.approx(375, rel=1e-3)


def test_einfeldtraeger_einzellast():
    r = statik.traeger(1000, statik.LAGERUNGEN[0], 0, 1000, 0, 0, [(1000, 250)], _profil("Rechteck", {"b": 40, "h": 80}),
                       _wst("S235JR"))
    assert r.wert("F_A") == pytest.approx(750) and r.wert("F_B") == pytest.approx(250)


def test_schwerpunkt():
    r = statik.schwerpunkt([("a", 1, 0, 0, 0), ("b", 3, 100, 40, 0)])
    assert r.wert("x_s") == pytest.approx(75) and r.wert("y_s") == pytest.approx(30)


def test_traegheit_vollzylinder():
    r = antrieb.traegheit(antrieb.TRAEG_FORMEN[0], 300, 100, 50, 100, 7.85, 10, 0.005, 10, 145, 20, 5)
    m = 7850 * math.pi * 0.3 ** 2 / 4 * 0.05
    assert r.wert("m") == pytest.approx(m) and r.wert("J") == pytest.approx(m * 0.3 ** 2 / 8)


def test_motor_und_gewindetrieb_alle_arten():
    for art in antrieb.ANTRIEBSARTEN:
        assert antrieb.motor(art, 1000, 0.5, 1, 200, 0.85, 0, 0.02, 0, 1450, 1.2, 10).kennwerte
    for art in antrieb.SPINDELARTEN:
        assert antrieb.gewindetrieb(art, 5000, 20, "Tr 20×4", 0.1, 30, 10, 20, 5, 0.9, 12, 10000).kennwerte


def test_rohrleitung_und_speicher():
    r = fluid.rohrleitung(40, 12, 5, list(fluid.MEDIEN)[0], 0, 0, "Hydraulikschlauch (k = 0,02 mm)", 2,
                          list(fluid.LEITUNGEN)[0])
    assert r.wert("v") == pytest.approx(40 / 60000 / (math.pi * 0.012 ** 2 / 4))
    assert r.wert("Re") == pytest.approx(r.wert("v") * 12 / 46 * 1000)
    r = fluid.hydrospeicher(100, 180, 1.5, fluid.ZUSTAND[0])
    assert r.wert("V_0") == pytest.approx(1.5 / (91 / 101 - 91 / 181))


def test_werkstatt():
    r = ws.waermeausdehnung("Stahl (unlegiert)", 1000, 20, 80)
    assert r.wert(r"\Delta L") == pytest.approx(0.69)
    r = ws.profil_gewicht("IPE", "IPE 200", 0, 0, 0, 6, 1, list(ws.DICHTE_STAHL)[0])
    assert r.wert("m_L") == pytest.approx(22.4, rel=0.005) and r.wert("I_y") == pytest.approx(1943, rel=0.002)
    for v in ws.VERFAHREN:
        r = ws.schnittwerte(v, list(ws.ZERSPAN)[0], ws.SCHNEIDSTOFFE[0], 50, 200, 0.2, 4, 2, 20, 100, 0.8)
        assert r.wert("n") == pytest.approx(200 * 1000 / (math.pi * 50))
    for f in ws.BIEGEFORMEN:
        assert ws.blech_biegen(f, 2, 2, 90, 50, 30, 50).wert("L") > 0
