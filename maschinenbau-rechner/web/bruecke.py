"""Brücke zwischen der Web-Oberfläche (JavaScript) und der Python-Rechenlogik.

Läuft im Browser in Pyodide (Web Worker). Alle Funktionen tauschen JSON-Texte aus,
damit auf JavaScript-Seite keine Python-Objekte verwaltet werden müssen.
Die Rechenlogik selbst (mbrechner) ist identisch mit der Desktop-App.
"""
from __future__ import annotations

import io
import json
import math
import os
import tempfile

from mbrechner import COPYRIGHT, NAME, UNTERTITEL
from mbrechner.export import verfuegbare_teile
from mbrechner.legende import eingabe_hilfe, markiert
from mbrechner.profile import MASSE
from mbrechner.rechnung import fmt
from mbrechner.seiten import (Auswahl, GRUPPEN, Material, Profil, Zahl, beschriftungen, optionen, sichtbarkeit, seiten,
                              slug, werte_umwandeln)
from mbrechner.werkstoffe import WERKSTOFFE

SEITEN = seiten()
_letzte = {"rechnung": None}


def _zahl(x):
    """JSON-taugliche Zahl (inf/nan werden zu None)."""
    if isinstance(x, (int, float)) and math.isfinite(x):
        return x
    return None


def _json_sauber(x):
    """inf/nan durch None ersetzen, Tupel zu Listen – für gültiges JSON."""
    if isinstance(x, float):
        return x if math.isfinite(x) else None
    if isinstance(x, dict):
        return {str(k): _json_sauber(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_json_sauber(v) for v in x]
    return x


def _param(p, kontext="") -> dict:
    d = _param_basis(p)
    d["hilfe"] = eingabe_hilfe(kontext, p.key)
    return d


def _param_basis(p) -> dict:
    if isinstance(p, Zahl):
        return {"typ": "zahl", "key": p.key, "label": p.label, "einheit": p.einheit, "std": p.std,
                "min": p.min, "max": p.max, "nachkomma": p.nachkomma, "log": bool(p.log and p.min > 0)}
    if isinstance(p, Auswahl):
        d = {"typ": "auswahl", "key": p.key, "label": p.label, "optionen": list(p.optionen),
             "std": p.std or list(p.optionen)[0]}
        if p.gruppen:
            d["gruppen"] = [[g, list(o)] for g, o in p.gruppen.items()]
        if p.bilder:
            d["bilder"] = p.bilder
        return d
    if isinstance(p, Profil):
        return {"typ": "profil", "key": p.key, "label": "Querschnitt", "nur": list(p.nur), "std": p.std}
    if isinstance(p, Material):
        return {"typ": "werkstoff", "key": p.key, "label": "Werkstoff", "std": p.std}
    raise TypeError(p)


def meta() -> str:
    """Beschreibung aller Seiten, Profile und Werkstoffe für den Aufbau der Oberfläche."""
    return json.dumps({
        "name": NAME, "untertitel": UNTERTITEL, "copyright": COPYRIGHT,
        "gruppen": list(GRUPPEN) + ["Weitere"],
        "seiten": [{"titel": s.titel, "beschreibung": s.beschreibung, "gruppe": s.gruppe, "slug": slug(s.titel),
                    "params": [_param(p, slug(s.titel)) for p in s.params]} for s in SEITEN],
        "masse": {name: [{"key": k, "label": l, "std": std, "min": mn, "max": mx}
                         for k, l, std, mn, mx in masse] for name, masse in MASSE.items()},
        "werkstoffe": [{"name": w.name, "gruppe": w.gruppe, "E": fmt(w.E), "G": fmt(round(w.G)),
                        "Re": fmt(w.Re), "Rm": fmt(w.Rm), "nu": fmt(w.nu), "dichte": fmt(w.dichte),
                        "tetmajer": (f"σK = {w.tetmajer[0]:g} − {w.tetmajer[1]:g}·λ (λ < {w.tetmajer[2]:g})"
                                     if w.tetmajer else "–"),
                        "bemerkung": w.bemerkung} for w in WERKSTOFFE],
    }, ensure_ascii=False)


def rechne(index: int, roh_json: str) -> str:
    """Seite ``index`` mit den Rohwerten rechnen. Liefert Rechnung + Sichtbarkeit der Felder."""
    seite = SEITEN[int(index)]
    roh = json.loads(roh_json)
    sichtbar = sichtbarkeit(seite, roh)   # Bedingungen hängen nur von Auswahl-/Zahlwerten ab
    angebote = optionen(seite, roh)
    texte = beschriftungen(seite, roh)
    try:
        r = seite.rechne(werte_umwandeln(seite, roh))
    except (ValueError, ZeroDivisionError, KeyError) as e:
        _letzte["rechnung"] = None
        return json.dumps({"ok": False, "fehler": str(e) or "Ungültige Eingabe", "sichtbar": sichtbar,
                           "optionen": angebote, "beschriftungen": texte},
                          ensure_ascii=False)
    _letzte["rechnung"] = r

    def formel(latex):
        m, leg = markiert(latex, r.kontext)
        return {"formel": latex, "markiert": m, "legende": leg}

    return json.dumps({
        "ok": True,
        "sichtbar": sichtbar,
        "optionen": angebote,
        "beschriftungen": texte,
        "kennwerte": [list(k) for k in r.kennwerte],
        "rechenweg_zu": r.rechenweg_zu,
        "export_auswahl": r.export_auswahl,
        "teile": [list(t) for t in verfuegbare_teile(r)],
        "titel": r.titel,
        "eingaben": [{"name": e.name, "symbol": e.symbol, "text": e.text()} for e in r.eingaben],
        "schritte": [dict(formel(s.formel), beschreibung=s.beschreibung, ergebnis=s.ergebnis_text(),
                          eingesetzt=s.eingesetzt) for s in r.schritte],
        "nachweise": [dict(formel(n.formel), beschreibung=n.beschreibung, erfuellt=n.erfuellt,
                           vorhanden=fmt(n.vorhanden) if _zahl(n.vorhanden) is not None else "∞",
                           erforderlich=fmt(n.erforderlich), text=n.text(), eingesetzt=n.eingesetzt)
                      for n in r.nachweise],
        "hinweise": list(r.hinweise),
        "alle_erfuellt": r.alle_erfuellt,
        "hat_plot": bool(r.plot),
        "plot": _json_sauber(r.plot) if r.plot else None,
        "tabelle": r.tabelle,
    }, ensure_ascii=False)


def plot_svg() -> str:
    """Diagramm der letzten Rechnung als SVG (benötigt matplotlib)."""
    r = _letzte["rechnung"]
    if not r or not r.plot:
        return ""
    from matplotlib.figure import Figure
    from mbrechner.darstellung import zeichne
    fig = Figure(figsize=(7.2, 4.4), dpi=100)
    zeichne(r.plot, fig)
    buf = io.StringIO()
    fig.savefig(buf, format="svg", bbox_inches="tight", facecolor="white")
    return buf.getvalue()


def exportiere(art: str, projekt: str = "", teile_json: str = "", bauteil: str = "", bearbeiter: str = "",
               anhaenge_json: str = ""):
    """Letzte Rechnung als PDF oder Word exportieren. Liefert (Dateiname, Bytes).

    anhaenge_json: Liste [Dateiname, Pfad im virtuellen Dateisystem] (vom Worker abgelegt).
    """
    r = _letzte["rechnung"]
    if not r:
        raise ValueError("Keine gültige Rechnung vorhanden.")
    from mbrechner.export import als_docx, als_pdf
    name = r.titel.replace(" – ", "_").replace(" ", "_").replace("/", "-")
    pfad = os.path.join(tempfile.gettempdir(), f"{name}.{art}")
    teile = json.loads(teile_json) if teile_json else None
    anhaenge = []
    for dateiname, ort in (json.loads(anhaenge_json) if anhaenge_json else []):
        with open(ort, "rb") as f:
            anhaenge.append((dateiname, f.read()))
        os.remove(ort)
    (als_pdf if art == "pdf" else als_docx)(r, pfad, projekt, teile, bauteil, bearbeiter, anhaenge)
    with open(pfad, "rb") as f:
        return f"{name}.{art}", f.read()
