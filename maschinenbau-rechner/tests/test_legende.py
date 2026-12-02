"""Jedes Formelzeichen jeder Seite muss eine Erklärung haben."""
from mbrechner import legende
from mbrechner.einstellungen import slug, werkswerte
from mbrechner.profile import MASSE
from mbrechner.seiten import Auswahl, seiten, werte_umwandeln


def _varianten(seite):
    w = werkswerte(seite)
    out = [w]
    for p in seite.params:
        if isinstance(p, Auswahl) and not p.optionen_von:
            out += [dict(w, **{p.key: o}) for o in p.optionen]
        if isinstance(w.get(p.key), dict):          # Profil: alle Querschnitte
            for name in w[p.key]["alle"]:
                out.append(dict(w, **{p.key: dict(w[p.key], profil=name)}))
    return out


def _rechnungen(seite):
    for v in _varianten(seite):
        roh = {k: ({"profil": x["profil"], "masse": x["alle"][x["profil"]]} if isinstance(x, dict) else x)
               for k, x in v.items()}
        try:
            yield seite.rechne(werte_umwandeln(seite, roh))
        except (ValueError, ZeroDivisionError):
            pass


def test_alle_formelzeichen_erklaert():
    fehlt = []
    for seite in seiten():
        kontext = slug(seite.titel)
        for r in _rechnungen(seite):
            for x in r.schritte + r.nachweise:
                for _, _, key in legende.tokens(x.formel):
                    if not legende.erklaerung(key, kontext):
                        fehlt.append((seite.titel, key, x.formel))
    assert not fehlt, sorted(set((a, b) for a, b, _ in fehlt))


def test_kontext_unterscheidet():
    assert "Hub" in legende.erklaerung("h", "pneumatikzylinder")
    assert "Höhe" in legende.erklaerung("h", "flaechentraegheitsmomente")
    assert legende.anzeige("sigma_zul") == "σzul"
    e = legende.erklaerungen(r"F_{aus} = p\,A_K\,\eta", "pneumatikzylinder")
    assert [k for k, _, _ in e] == ["F_aus", "p", "A_K", "eta"]


def test_eingabe_hilfe():
    assert "Hub" not in legende.eingabe_hilfe("zahnraeder", "n")
    assert legende.eingabe_hilfe("zahnraeder", "KA")
    assert legende.eingabe_hilfe("pneumatikzylinder", "reihe")
    assert legende.eingabe_hilfe("biegung", "F") == ""
