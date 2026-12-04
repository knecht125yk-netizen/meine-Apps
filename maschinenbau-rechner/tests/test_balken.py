"""Balkenbiegung: allgemeiner Löser gegen Lehrbuchformeln und die Seite mit Standardwerten."""
import pytest

from mbrechner import balken as bk
from mbrechner.seiten import seiten, werte_umwandeln

EI = 210000 * 8e6        # beliebig, N·mm²
L = 2000.0


def _rel(a, b, tol=2e-4):
    return abs(a - b) <= tol * max(abs(b), 1e-9)


def test_einfeldtraeger_einzellast_mittig():
    F = 5000.0
    s = bk.loese(L, [bk.Lager(0, "gelenk", "A"), bk.Lager(L, "gelenk", "B")], [bk.Last("F", L / 2, F)], EI)
    (Mmax, xM), (f, xf), _ = bk.extremwerte(s)
    assert _rel(s.reaktionen[0][0], F / 2) and _rel(s.reaktionen[1][0], F / 2)
    assert _rel(Mmax, F * L / 4)
    assert _rel(f, F * L ** 3 / (48 * EI)) and abs(xf - L / 2) < 2


def test_einfeldtraeger_streckenlast():
    q = 2.0
    s = bk.loese(L, [bk.Lager(0, "gelenk", "A"), bk.Lager(L, "gelenk", "B")], [bk.Last("q", 0, 0, L, q, q)], EI)
    (Mmax, _), (f, _), _ = bk.extremwerte(s)
    assert _rel(Mmax, q * L ** 2 / 8)
    assert _rel(f, 5 * q * L ** 4 / (384 * EI))


def test_kragtraeger_einzellast():
    F = 1000.0
    s = bk.loese(L, [bk.Lager(0, "einspannung", "A")], [bk.Last("F", L, F)], EI)
    (Mmax, xM), (f, xf), _ = bk.extremwerte(s)
    assert _rel(Mmax, F * L) and xM == 0
    assert _rel(f, F * L ** 3 / (3 * EI)) and xf == pytest.approx(L)


def test_beidseitig_eingespannt_streckenlast():
    q = 3.0
    s = bk.loese(L, [bk.Lager(0, "einspannung", "A"), bk.Lager(L, "einspannung", "B")], [bk.Last("q", 0, 0, L, q, q)], EI)
    (Mmax, _), (f, _), _ = bk.extremwerte(s)
    assert _rel(Mmax, q * L ** 2 / 12)
    assert _rel(f, q * L ** 4 / (384 * EI))


def test_beidseitig_eingespannt_moment_mittig():
    """Moment M₀ in Feldmitte: Auflagerkräfte ±1,5·M₀/L."""
    M0 = 500e3
    s = bk.loese(L, [bk.Lager(0, "einspannung", "A"), bk.Lager(L, "einspannung", "B")], [bk.Last("M", L / 2, M0)], EI)
    assert _rel(abs(s.reaktionen[0][0]), 1.5 * M0 / L)
    assert _rel(s.reaktionen[0][0], -s.reaktionen[1][0])


def test_alle_lastfaelle_rechnen():
    qs = bk.querschnitt("Rundstab", {"d": 65})
    for fall in bk.FAELLE:
        r = bk.balkenbiegung(fall, dict(bk.STANDARD), qs, "S355J2 (Baustahl)")
        assert r.plot["typ"] == "biegebalken" and len(r.nachweise) == 2
        assert bk.symbol(fall)["typ"] == "balken"


def test_seite_standardwerte_wie_vorlage():
    seite = next(s for s in seiten() if s.titel == "Biegung")
    std = {p.key: p.std for p in seite.params}
    r = seite.rechne(werte_umwandeln(seite, std))
    sp = next(n for n in r.nachweise if "Streckgrenze" in n.beschreibung)
    assert sp.vorhanden == pytest.approx(3.33, abs=0.01)
    texte = " ".join(v for _, v in r.kennwerte)
    assert "4,818" in texte


def test_streckgrenze_nach_dicke():
    ws = next(w for w in bk.BALKEN_WERKSTOFFE if w.name.startswith("S235"))
    assert ws.streckgrenze(10)[0] == 235
    assert ws.streckgrenze(17)[0] == 225
    assert ws.streckgrenze(65)[0] == 215
