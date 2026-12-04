"""Animierte, interaktive Diagramme für die Desktop-App.

Nutzt dieselben Zeichenfunktionen wie die Web-Version (``diagramme.js``): Qts eingebaute
JavaScript-Engine (QJSEngine) erzeugt pro Bild ein SVG, QtSvg zeichnet es. So gibt es die
Simulationen nur einmal und Desktop und Web sehen gleich aus.
"""
from __future__ import annotations

import json
import math
import time
from pathlib import Path
from typing import Optional

from PySide6.QtCore import QByteArray, QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QPainter
from PySide6.QtQml import QJSEngine, QJSValue
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QSizePolicy, QVBoxLayout, QWidget

JS_DATEI = Path(__file__).with_name("diagramme.js")
BILDTAKT_MS = 33          # ca. 30 Bilder pro Sekunde
UEBERGANG_S = 0.28        # Überblendung bei neuen Werten
RAMPE_S = 1.1             # „Belastung aufbringen“ beim Öffnen
ANIMIERT = {"knickung", "torsion", "mohr", "passfeder", "zahnrad", "zylinder"}   # wie in diagramme.js

_engine: Optional[QJSEngine] = None
_diagramme: Optional[QJSValue] = None


def _js():
    """Gemeinsame JS-Engine mit geladenem diagramme.js (oder None, wenn das nicht klappt)."""
    global _engine, _diagramme
    if _engine is None:
        _engine = QJSEngine()
        quelle = JS_DATEI.read_text(encoding="utf-8").replace('"use strict";', "")
        erg = _engine.evaluate(quelle + "\n;this.Diagramme = Diagramme;", str(JS_DATEI))
        if erg.isError():
            raise RuntimeError(f"diagramme.js: {erg.toString()}")
        _diagramme = _engine.globalObject().property("Diagramme")
    return _engine, _diagramme


def verfuegbar() -> bool:
    try:
        _js()
        return True
    except Exception:
        return False


def _glatt(u: float) -> float:
    return u * u * (3 - 2 * u)


class _Flaeche(QWidget):
    """Zeichenfläche: rendert das aktuelle SVG-Bild, meldet Maus und Klicks."""
    klick = Signal(dict)

    def __init__(self, ansicht: "DiagrammAnsicht"):
        super().__init__()
        self.ansicht = ansicht
        self.setMouseTracking(True)
        self.setMinimumHeight(240)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self._rect = QRectF()
        self._vb = (760.0, 400.0)
        self._klickziel = None

    def maus_in_viewbox(self, pos: QPointF):
        r = self._rect
        if r.width() <= 0 or not r.contains(pos):
            return None
        return ((pos.x() - r.x()) / r.width() * self._vb[0], (pos.y() - r.y()) / r.height() * self._vb[1])

    def mouseMoveEvent(self, e):
        self.ansicht.maus = self.maus_in_viewbox(e.position())
        self.update()

    def leaveEvent(self, e):
        self.ansicht.maus = None
        self.update()

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton and self._klickziel:
            self.klick.emit(dict(self._klickziel))

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), QColor("white"))
        bild = self.ansicht.bild()
        if not bild:
            p.end()
            return
        svg, W, H, cursor, klick = bild
        self._vb = (W, H)
        s = min(self.width() / W, self.height() / H)
        self._rect = QRectF((self.width() - W * s) / 2, (self.height() - H * s) / 2, W * s, H * s)
        QSvgRenderer(QByteArray(svg.encode("utf-8"))).render(p, self._rect)
        p.end()
        self._klickziel = klick
        self.setCursor(Qt.PointingHandCursor if cursor == "pointer" else Qt.ArrowCursor)


class DiagrammAnsicht(QWidget):
    """Diagramm mit Werkzeugleiste (Simulation/Interaktiv, Neu abspielen, Pause)."""
    aktion = Signal(dict)

    def __init__(self):
        super().__init__()
        self.engine, self.js = _js()
        self.maus = None
        self.laeuft = True
        self._ziel = None            # QJSValue mit den aktuellen Diagrammdaten
        self._von = None             # Startwerte der Überblendung
        self._typ = None
        self._wechsel = 0.0
        self._rampe_start = time.monotonic()
        self._zeit_basis = time.monotonic()
        self._pause_bei = time.monotonic()
        self._animiert = False
        self._anzeige = None

        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)
        leiste = QHBoxLayout()
        self.info = QLabel("INTERAKTIV")
        self.info.setObjectName("dia_info")
        self.k_neu = QPushButton("↻ Neu abspielen")
        self.k_play = QPushButton("❚❚ Pause")
        for k in (self.k_neu, self.k_play):
            k.setObjectName("klein")
            k.setCursor(Qt.PointingHandCursor)
        self.k_neu.clicked.connect(self.neu_abspielen)
        self.k_play.clicked.connect(self.umschalten)
        leiste.addWidget(self.info)
        leiste.addStretch()
        leiste.addWidget(self.k_neu)
        leiste.addWidget(self.k_play)
        lay.addLayout(leiste)
        self.flaeche = _Flaeche(self)
        self.flaeche.klick.connect(self.aktion)
        lay.addWidget(self.flaeche, 1)

        self.timer = QTimer(self)
        self.timer.setInterval(BILDTAKT_MS)
        self.timer.timeout.connect(self._takt)

    # -- Steuerung -----------------------------------------------------------
    def setzen(self, plot: dict):
        daten = self.engine.evaluate("(" + json.dumps(sauber(plot), allow_nan=False, default=_json_zahl) + ")")
        neu = plot.get("typ") != self._typ
        self._von = None if neu or self._anzeige is None else self._anzeige
        if neu:
            self._rampe_start = time.monotonic()
        self._typ = plot.get("typ")
        self._ziel = daten
        self._wechsel = time.monotonic()
        self._animiert = plot.get("typ") in ANIMIERT
        self.info.setText("SIMULATION" if self._animiert else "INTERAKTIV")
        self.k_play.setVisible(self._animiert)
        self._starten()

    def neu_abspielen(self):
        self._rampe_start = time.monotonic()
        self._starten()

    def umschalten(self):
        jetzt = time.monotonic()
        self.laeuft = not self.laeuft
        if self.laeuft:
            self._zeit_basis += jetzt - self._pause_bei
        else:
            self._pause_bei = jetzt
        self.k_play.setText("❚❚ Pause" if self.laeuft else "▶ Abspielen")
        self._starten()

    def _starten(self):
        if self.isVisible() and not self.timer.isActive():
            self.timer.start()
        self.flaeche.update()

    def _takt(self):
        jetzt = time.monotonic()
        weiter = (jetzt - self._wechsel < UEBERGANG_S or jetzt - self._rampe_start < RAMPE_S
                  or (self._animiert and self.laeuft) or self.maus is not None)
        self.flaeche.update()
        if not weiter:
            self.timer.stop()

    def showEvent(self, e):
        super().showEvent(e)
        self._starten()

    def hideEvent(self, e):
        super().hideEvent(e)
        self.timer.stop()

    # -- Bild ----------------------------------------------------------------
    def bild(self):
        if self._ziel is None:
            return None
        jetzt = time.monotonic()
        u = min(1.0, (jetzt - self._wechsel) / UEBERGANG_S)
        if self._von is not None and u < 1:
            anzeige = self.js.property("mischen").call([self._von, self._ziel, QJSValue(_glatt(u))])
        else:
            anzeige = self._ziel
        self._anzeige = anzeige
        z = self.engine.newObject()
        z.setProperty("t", ((jetzt if self.laeuft else self._pause_bei) - self._zeit_basis))
        z.setProperty("rampe", _glatt(min(1.0, (jetzt - self._rampe_start) / RAMPE_S)))
        z.setProperty("laeuft", self.laeuft)
        if self.maus:
            m = self.engine.newObject()
            m.setProperty("x", self.maus[0])
            m.setProperty("y", self.maus[1])
            z.setProperty("maus", m)
        else:
            z.setProperty("maus", QJSValue(QJSValue.NullValue))
        erg = self.js.property("bildSvg").call([anzeige, z])
        if erg.isError():
            return None
        klick = erg.property("klick")
        klick = None if klick.isNull() or klick.isUndefined() else klick.toVariant()
        return (erg.property("svg").toString(), erg.property("W").toNumber(), erg.property("H").toNumber(),
                erg.property("cursor").toString(), klick)


def _json_zahl(x):
    """Zahlen, die json nicht kennt (z. B. numpy), als float ausgeben."""
    try:
        v = float(x)
    except (TypeError, ValueError):
        return str(x)
    return v if math.isfinite(v) else None


def sauber(x):
    """inf/nan → None (JSON-tauglich)."""
    if isinstance(x, float):
        return x if math.isfinite(x) else None
    if isinstance(x, dict):
        return {str(k): sauber(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [sauber(v) for v in x]
    return x


_symbol_cache: dict = {}


def symbol_svg(spec: dict) -> Optional[str]:
    """Kleines Vorschaubild (Lagerung/Lastfall, Passung …) als SVG-Text – dieselben Bilder wie im Web."""
    key = json.dumps(spec, sort_keys=True)
    if key not in _symbol_cache:
        try:
            engine, js = _js()
            wert = engine.globalObject().property("JSON").property("parse").call([key])
            erg = js.property("symbolSvg").call([wert])
            _symbol_cache[key] = None if erg.isError() else erg.toString()
        except Exception:
            _symbol_cache[key] = None
    return _symbol_cache[key]
