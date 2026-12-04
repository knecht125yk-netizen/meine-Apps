"""Grafische Oberfläche (PySide6) des EngineeringCenter."""
from __future__ import annotations

import html
import math
import os
import sys
from typing import Dict, List, Optional

from PySide6.QtCore import QEvent, QLocale, QSize, QStandardPaths, Qt, QTimer, QUrl, Signal
from PySide6.QtCore import QByteArray, QRectF
from PySide6.QtGui import QColor, QDesktopServices, QFont, QIcon, QImage, QPainter, QPixmap, QTextDocument
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (QApplication, QCheckBox, QComboBox, QDialog, QDialogButtonBox, QGridLayout,
                               QToolTip, QToolButton, QButtonGroup, QDoubleSpinBox, QFileDialog, QFormLayout,
                               QFrame, QGraphicsDropShadowEffect, QHBoxLayout, QHeaderView, QLabel,
                               QLineEdit, QListWidget, QListWidgetItem, QMainWindow, QMessageBox,
                               QPushButton, QScrollArea, QSizePolicy, QSlider, QSplitter, QStackedWidget,
                               QTableWidget, QTableWidgetItem, QTextBrowser, QVBoxLayout, QWidget)

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure

from . import animation
from .darstellung import FARBEN as F, formel_png, zeichne
from .einstellungen import Einstellungen
from . import COPYRIGHT, NAME, UNTERTITEL
from .export import als_docx, als_pdf, verfuegbare_teile
from .legende import anzeige_teile, eingabe_hilfe, erklaerungen
from .profile import MASSE, berechne as profil_berechnen
from .rechnung import Rechnung, fmt
from .seiten import Auswahl, GRUPPEN, Material, Profil, Seite, Zahl, beschriftungen, optionen, seiten, slug
from .werkstoffe import WERKSTOFFE, werkstoff


# ---------------------------------------------------------------------------
# Eingabe-Widgets
# ---------------------------------------------------------------------------

def _combo() -> QComboBox:
    """Auswahlfeld, das sich an die verfügbare Breite anpasst statt an den längsten Eintrag."""
    c = QComboBox()
    c.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
    c.setMinimumContentsLength(12)
    return c


def _combo_gruppen(c: QComboBox, gruppen: dict):
    """Einträge mit nicht wählbaren Gruppenüberschriften einfügen."""
    for g, eintraege in gruppen.items():
        c.addItem(g.upper())
        item = c.model().item(c.count() - 1)
        item.setEnabled(False)
        f = item.font()
        f.setBold(True)
        f.setPointSize(max(7, f.pointSize() - 1))
        item.setFont(f)
        for e in eintraege:
            c.addItem("   " + e, e)
    c.setCurrentIndex(1)


def _combo_text(c) -> str:
    """Gewählter Eintrag (bei gruppierten Feldern ohne Einrückung)."""
    if isinstance(c, BildAuswahl):
        return c.wert()
    d = c.currentData()
    return d if isinstance(d, str) else c.currentText()


def _combo_setzen(c, text: str):
    if isinstance(c, BildAuswahl):
        c.setzen(text)
        return
    i = c.findData(text)
    if i < 0:
        i = c.findText(text)
    if i >= 0:
        c.setCurrentIndex(i)


def _symbol_icon(spec: dict, breite: int = 104, hoehe: int = 60) -> Optional[QIcon]:
    svg = animation.symbol_svg(spec) if spec else None
    if not svg:
        return None
    r = QSvgRenderer(QByteArray(svg.encode("utf-8")))
    dpr = 2.0
    pm = QPixmap(int(breite * dpr), int(hoehe * dpr))
    pm.fill(Qt.transparent)
    pm.setDevicePixelRatio(dpr)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    vb = r.viewBoxF()
    s = min(breite / vb.width(), hoehe / vb.height()) if vb.width() and vb.height() else 1
    w, h = vb.width() * s, vb.height() * s
    r.render(p, QRectF((breite - w) / 2, (hoehe - h) / 2, w, h))
    p.end()
    return QIcon(pm)


class _Kachel(QPushButton):
    """Bildkachel: Symbol oben, umbrechender Text darunter."""

    def __init__(self, info: dict, opt: str):
        super().__init__()
        self.setObjectName("kachel")
        self.setCheckable(True)
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip(opt)
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
        self.setMinimumWidth(60)
        self._hoehe = 120 if info.get("titel") else 104
        lay = QVBoxLayout(self)
        lay.setContentsMargins(4, 6, 4, 6)
        lay.setSpacing(3)
        bild = QLabel()
        bild.setAlignment(Qt.AlignCenter)
        icon = _symbol_icon(info.get("symbol"), 96, 52)
        if icon:
            bild.setPixmap(icon.pixmap(QSize(96, 52)))
        bild.setMinimumWidth(10)
        bild.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
        lay.addWidget(bild)
        if info.get("titel"):
            t = QLabel(info["titel"])
            t.setObjectName("kacheltitel")
            t.setAlignment(Qt.AlignCenter)
            lay.addWidget(t)
        text = QLabel(info.get("text", opt))
        text.setObjectName("kacheltext")
        text.setAlignment(Qt.AlignCenter)
        text.setWordWrap(True)
        text.setMinimumWidth(10)
        lay.addWidget(text)
        lay.addStretch(1)
        for w in self.findChildren(QLabel):
            w.setAttribute(Qt.WA_TransparentForMouseEvents)

    def sizeHint(self):
        return QSize(90, self._hoehe)

    def minimumSizeHint(self):
        return QSize(60, self._hoehe)


class BildAuswahl(QWidget):
    """Kategorisch wählen: Chips je Gruppe, darunter Bildkacheln (wie im Web)."""
    geaendert = Signal()
    SPALTEN = 3

    def __init__(self, a: Auswahl):
        super().__init__()
        self.a = a
        self.gruppen = dict(a.gruppen) if a.gruppen else {"": list(a.optionen)}
        self._wert = a.std or next(iter(self.gruppen.values()))[0]
        self._gruppe = self._gruppe_von(self._wert)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)
        self.titel = QLabel(a.label)
        self.titel.setObjectName("feldname")
        lay.addWidget(self.titel)
        self.chips: Dict[str, QPushButton] = {}
        if len(self.gruppen) > 1:
            chips = QGridLayout()
            chips.setSpacing(6)
            for i, g in enumerate(self.gruppen):
                b = QPushButton(g)
                b.setObjectName("chip")
                b.setCheckable(True)
                b.setCursor(Qt.PointingHandCursor)
                b.clicked.connect(lambda _=False, g=g: self._gruppe_waehlen(g))
                b.setMinimumWidth(10)
                b.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
                b.setToolTip(g)
                chips.addWidget(b, i // 2, i % 2)
                self.chips[g] = b
            lay.addLayout(chips)
        self.kacheln = QGridLayout()
        self.kacheln.setSpacing(6)
        lay.addLayout(self.kacheln)
        self._knoepfe: Dict[str, QToolButton] = {}
        self._aufbauen()

    def _gruppe_von(self, wert: str) -> str:
        for g, liste in self.gruppen.items():
            if wert in liste:
                return g
        return next(iter(self.gruppen))

    def _aufbauen(self):
        while self.kacheln.count():
            it = self.kacheln.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
        self._knoepfe = {}
        for g, b in self.chips.items():
            b.setChecked(g == self._gruppe)
        bilder = self.a.bilder or {}
        for i, opt in enumerate(self.gruppen[self._gruppe]):
            info = bilder.get(opt, {})
            b = _Kachel(info, opt)
            b.setChecked(opt == self._wert)
            b.clicked.connect(lambda _=False, o=opt: self.setzen(o, melden=True))
            self.kacheln.addWidget(b, i // self.SPALTEN, i % self.SPALTEN)
            self._knoepfe[opt] = b

    def _gruppe_waehlen(self, g: str):
        self._gruppe = g
        if self._wert not in self.gruppen[g]:
            self._wert = self.gruppen[g][0]
            self._aufbauen()
            if not self.signalsBlocked():
                self.geaendert.emit()
        else:
            self._aufbauen()

    def wert(self) -> str:
        return self._wert

    def setzen(self, text: str, melden: bool = False):
        if not any(text in l for l in self.gruppen.values()):
            return
        neu = text != self._wert
        self._wert = text
        g = self._gruppe_von(text)
        if g != self._gruppe:
            self._gruppe = g
            self._aufbauen()
        else:
            for o, b in self._knoepfe.items():
                b.setChecked(o == text)
        if neu and melden and not self.signalsBlocked():
            self.geaendert.emit()


class ZahlEingabe(QWidget):
    """Schieberegler + Zahlenfeld, synchronisiert."""
    geaendert = Signal()
    SCHRITTE = 1000

    def __init__(self, z: Zahl):
        super().__init__()
        self.z = z
        self.log = z.log and z.min > 0
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(10)
        self.slider = QSlider(Qt.Horizontal)
        self.slider.setRange(0, self.SCHRITTE)
        self.slider.setMinimumWidth(70)
        self.spin = QDoubleSpinBox()
        self.spin.setDecimals(z.nachkomma)
        self.spin.setRange(z.min, z.max)
        self.spin.setSingleStep(10 ** -z.nachkomma if z.nachkomma else 1)
        self.spin.setValue(z.std)
        self.spin.setMinimumWidth(92)
        self.spin.setKeyboardTracking(False)
        self.spin.setGroupSeparatorShown(True)
        self.spin.setButtonSymbols(QDoubleSpinBox.NoButtons)
        self.spin.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        einheit = QLabel(z.einheit)
        einheit.setObjectName("einheit")
        einheit.setMinimumWidth(40)
        self.einheit = einheit
        lay.addWidget(self.slider, 3)
        lay.addWidget(self.spin, 2)
        lay.addWidget(einheit)
        self._sperre = False
        self._slider_setzen(z.std)
        self.slider.valueChanged.connect(self._von_slider)
        self.spin.valueChanged.connect(self._von_spin)

    def _zu_pos(self, v):
        z = self.z
        if self.log:
            v = max(v, z.min)
            return round(self.SCHRITTE * math.log(v / z.min) / math.log(z.max / z.min))
        return round(self.SCHRITTE * (v - z.min) / (z.max - z.min))

    def _von_pos(self, p):
        z = self.z
        if self.log:
            return z.min * (z.max / z.min) ** (p / self.SCHRITTE)
        return z.min + (z.max - z.min) * p / self.SCHRITTE

    def _slider_setzen(self, v):
        self._sperre = True
        self.slider.setValue(self._zu_pos(v))
        self._sperre = False

    def _von_slider(self, p):
        if self._sperre:
            return
        v = self._von_pos(p)
        # auf "schöne" Werte runden
        if abs(v) >= 10:
            stellen = max(0, 2 - int(math.floor(math.log10(abs(v)))))
            v = round(v, -int(math.floor(math.log10(abs(v)))) + 2) if stellen == 0 else round(v, stellen)
        self._sperre = True
        self.spin.setValue(v)
        self._sperre = False
        self.geaendert.emit()

    def _von_spin(self, v):
        if self._sperre:
            return
        self._slider_setzen(v)
        self.geaendert.emit()

    def wert(self) -> float:
        return self.spin.value()

    def setzen(self, v: float):
        self._sperre = True
        self.spin.setValue(v)
        self._slider_setzen(v)
        self._sperre = False


class ProfilEingabe(QWidget):
    geaendert = Signal()

    def __init__(self, p: Profil):
        super().__init__()
        lay = QFormLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setVerticalSpacing(10)
        lay.setRowWrapPolicy(QFormLayout.WrapLongRows)   # bei wenig Platz Maßname über das Feld setzen
        self.combo = _combo()
        self.combo.addItems(list(p.nur))
        self.combo.setCurrentText(p.std)
        lay.addRow(self.combo)
        self.felder: Dict[str, Dict[str, ZahlEingabe]] = {}
        self.zeilen: Dict[str, List[QWidget]] = {}
        for name in p.nur:
            self.felder[name] = {}
            self.zeilen[name] = []
            for key, label, std, mn, mx in MASSE[name]:
                w = ZahlEingabe(Zahl(key, label, "mm", std, mn, mx, 1, log=mn > 0))
                w.geaendert.connect(self.geaendert)
                lbl = QLabel(label)
                lbl.setObjectName("feldname")
                lay.addRow(lbl, w)
                self.felder[name][key] = w
                self.zeilen[name] += [lbl, w]
        self.combo.currentTextChanged.connect(self._umschalten)
        self._umschalten()

    def _umschalten(self, *_):
        aktiv = self.combo.currentText()
        for name, ws in self.zeilen.items():
            for w in ws:
                w.setVisible(name == aktiv)
        self.geaendert.emit()

    def wert(self):
        name = self.combo.currentText()
        return profil_berechnen(name, {k: w.wert() for k, w in self.felder[name].items()})

    def roh(self) -> dict:
        return {"profil": self.combo.currentText(),
                "alle": {n: {k: w.wert() for k, w in f.items()} for n, f in self.felder.items()}}

    def setzen(self, roh: dict):
        for n, masse in roh.get("alle", {}).items():
            for k, v in masse.items():
                if n in self.felder and k in self.felder[n]:
                    self.felder[n][k].setzen(v)
        self.combo.blockSignals(True)
        self.combo.setCurrentText(roh.get("profil", self.combo.currentText()))
        self.combo.blockSignals(False)
        self._umschalten()


class WerkstoffEingabe(QWidget):
    geaendert = Signal()

    def __init__(self, m: Material):
        super().__init__()
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(4)
        self.combo = _combo()
        for w in WERKSTOFFE:
            self.combo.addItem(f"{w.name}  ·  {w.gruppe}", w.name)
        self.combo.setCurrentIndex([w.name for w in WERKSTOFFE].index(m.std))
        self.info = QLabel()
        self.info.setObjectName("hinweis")
        self.info.setWordWrap(True)
        lay.addWidget(self.combo)
        lay.addWidget(self.info)
        self.combo.currentIndexChanged.connect(self._neu)
        self._neu()

    def _neu(self, *_):
        w = self.wert()
        self.info.setText(f"E = {fmt(w.E)}  ·  Re = {fmt(w.Re)}  ·  Rm = {fmt(w.Rm)}  N/mm²")
        self.geaendert.emit()

    def wert(self):
        return werkstoff(self.combo.currentData())

    def roh(self) -> str:
        return self.combo.currentData()

    def setzen(self, name: str):
        i = self.combo.findData(name)
        if i >= 0:
            self.combo.setCurrentIndex(i)


def _karte(widget: QWidget, titel: str = "") -> QFrame:
    """Widget in eine weiße Karte mit Titel und leichtem Schatten packen."""
    k = QFrame()
    k.setObjectName("karte")
    lay = QVBoxLayout(k)
    lay.setContentsMargins(18, 14, 18, 16)
    lay.setSpacing(10)
    if titel:
        t = QLabel(titel.upper())
        t.setObjectName("kartentitel")
        lay.addWidget(t)
    lay.addWidget(widget, 1)
    schatten = QGraphicsDropShadowEffect(k)
    schatten.setBlurRadius(18)
    schatten.setOffset(0, 2)
    schatten.setColor(QColor(15, 23, 42, 22))
    k.setGraphicsEffect(schatten)
    return k


# ---------------------------------------------------------------------------
# Berechnungsseite
# ---------------------------------------------------------------------------

class RechenSeite(QWidget):
    def __init__(self, seite: Seite, hauptfenster: "Hauptfenster"):
        super().__init__()
        self.seite = seite
        self.titel = seite.titel
        self.params = seite.params
        self.rechne = seite.rechne
        self.haupt = hauptfenster
        self.widgets: Dict[str, QWidget] = {}
        self.zeilen: Dict[str, List[QWidget]] = {}
        self.rechnung: Optional[Rechnung] = None

        aussen = QVBoxLayout(self)
        aussen.setContentsMargins(28, 22, 28, 22)
        aussen.setSpacing(16)

        # Kopfzeile
        kopf = QHBoxLayout()
        texte = QVBoxLayout()
        texte.setSpacing(2)
        g = QLabel(seite.gruppe.upper())
        g.setObjectName("gruppe")
        t = QLabel(seite.titel)
        t.setObjectName("seitentitel")
        b = QLabel(seite.beschreibung)
        b.setObjectName("beschreibung")
        b.setWordWrap(True)
        texte.addWidget(g)
        texte.addWidget(t)
        texte.addWidget(b)
        kopf.addLayout(texte, 1)
        self.btn_pdf = QPushButton("PDF exportieren")
        self.btn_docx = QPushButton("Word exportieren")
        self.btn_docx.setObjectName("sekundaer")
        for btn in (self.btn_docx, self.btn_pdf):
            btn.setCursor(Qt.PointingHandCursor)
            kopf.addWidget(btn, 0, Qt.AlignBottom)
        self.btn_pdf.clicked.connect(lambda: self.exportieren("pdf"))
        self.btn_docx.clicked.connect(lambda: self.exportieren("docx"))
        aussen.addLayout(kopf)

        split = QSplitter(Qt.Horizontal)
        split.setChildrenCollapsible(False)
        split.setHandleWidth(16)
        aussen.addWidget(split, 1)

        # Eingaben
        eingabe = QWidget()
        eingabe.setObjectName("formular")
        form = QFormLayout(eingabe)
        form.setContentsMargins(0, 0, 6, 0)
        form.setLabelAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        form.setHorizontalSpacing(16)
        form.setVerticalSpacing(12)
        for p in self.params:
            if isinstance(p, Zahl):
                w = ZahlEingabe(p)
                lbl = QLabel(p.label)
            elif isinstance(p, Auswahl) and p.bilder:
                w = BildAuswahl(p)
                lbl = QLabel(p.label)
                lbl.hide()
            elif isinstance(p, Auswahl):
                w = _combo()
                if p.gruppen:
                    _combo_gruppen(w, p.gruppen)
                else:
                    w.addItems(list(p.optionen))
                if p.std:
                    _combo_setzen(w, p.std)
                w.currentIndexChanged.connect(self._planen)
                lbl = QLabel(p.label)
            elif isinstance(p, Profil):
                w = ProfilEingabe(p)
                lbl = QLabel("Querschnitt")
            elif isinstance(p, Material):
                w = WerkstoffEingabe(p)
                lbl = QLabel("Werkstoff")
            else:
                continue
            lbl.setObjectName("feldname")
            lbl.setWordWrap(True)          # lange Feldnamen umbrechen statt das Formular zu verbreitern
            lbl.setMinimumWidth(130)
            lbl.setMaximumWidth(175)
            hilfe = eingabe_hilfe(slug(seite.titel), p.key)
            lbl.setProperty("info", bool(hilfe))
            if hilfe:
                lbl.setText(lbl.text() + "  ⓘ")
                lbl.setToolTip(f"<div style='max-width:320px'>{html.escape(hilfe)}</div>")
                lbl.setCursor(Qt.WhatsThisCursor)
            if hasattr(w, "geaendert"):
                w.geaendert.connect(self._planen)
            if isinstance(w, BildAuswahl):
                form.addRow(w)
                self.widgets[p.key] = w
                self.zeilen[p.key] = [w]
                continue
            form.addRow(lbl, w)
            self.widgets[p.key] = w
            self.zeilen[p.key] = [lbl, w]
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setWidget(eingabe)
        eingabe_box = QWidget()
        eb = QVBoxLayout(eingabe_box)
        eb.setContentsMargins(0, 0, 0, 0)
        eb.setSpacing(10)
        leiste = QHBoxLayout()
        leiste.setSpacing(6)
        self.std_info = QLabel()
        self.std_info.setObjectName("std_info")
        self.k_std = QPushButton("★ Als Standard speichern")
        self.k_std.setToolTip("Die aktuellen Eingaben dieser Seite als eigenen Standard speichern.\n"
                              "„Zurücksetzen“ stellt danach diese Werte wieder her.")
        self.k_zurueck = QPushButton("Zurücksetzen")
        self.k_zurueck.setToolTip("Eingaben auf den Standard (eigenen oder Werkseinstellung) setzen.")
        self.k_werk = QPushButton("Werkseinstellung")
        self.k_werk.setToolTip("Eigenen Standard löschen und die im Programm hinterlegten Werte setzen.")
        for k in (self.k_std, self.k_zurueck, self.k_werk):
            k.setObjectName("klein")
            k.setCursor(Qt.PointingHandCursor)
        self.k_std.clicked.connect(self.als_standard)
        self.k_zurueck.clicked.connect(self.zuruecksetzen)
        self.k_werk.clicked.connect(self.werkseinstellung)
        leiste.addWidget(self.std_info)
        leiste.addStretch()
        for k in (self.k_std, self.k_zurueck, self.k_werk):
            leiste.addWidget(k)
        eb.addLayout(leiste)
        eb.addWidget(scroll, 1)
        links = _karte(eingabe_box, "Eingaben")
        links.setMinimumWidth(470)
        split.addWidget(links)

        # Ergebnisse + Diagramm
        rechts = QSplitter(Qt.Vertical)
        rechts.setChildrenCollapsible(False)
        rechts.setHandleWidth(16)
        self.ausgabe = QTextBrowser()
        self.ausgabe.setOpenExternalLinks(False)
        self.ausgabe.setOpenLinks(False)
        self.ausgabe.anchorClicked.connect(self._link)
        self.ausgabe.viewport().installEventFilter(self)
        self._legenden = {}
        self._rechenweg_offen = False
        self._anhaenge: List[str] = []   # Dateien für den Export (bleiben bis zum Schließen)
        self.ausgabe.setFrameShape(QFrame.NoFrame)
        rechts.addWidget(_karte(self.ausgabe, "Ergebnis"))
        self.dia = None
        self.figur = self.canvas = None
        if animation.verfuegbar():
            self.dia = animation.DiagrammAnsicht()
            self.dia.aktion.connect(self._diagramm_aktion)
            self.dia_karte = _karte(self.dia, "Diagramm")
        else:   # Rückfall: statisches matplotlib-Diagramm
            self.figur = Figure(figsize=(6, 4), dpi=96, facecolor="white")
            self.canvas = FigureCanvasQTAgg(self.figur)
            self.canvas.setMinimumHeight(240)
            self.dia_karte = _karte(self.canvas, "Diagramm")
        rechts.addWidget(self.dia_karte)
        rechts.setSizes([420, 440])
        split.addWidget(rechts)
        split.setSizes([470, 820])

        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.setInterval(80)
        self.timer.timeout.connect(self.aktualisieren)
        self.werte_setzen(self.haupt.einst.werte(seite))
        self._std_info_aktualisieren()
        self.aktualisieren()

    # -- Werte ---------------------------------------------------------------
    def werte(self) -> dict:
        out = {}
        for p in self.params:
            w = self.widgets[p.key]
            if isinstance(p, Auswahl):
                out[p.key] = _combo_text(w)
            else:
                out[p.key] = w.wert()
        return out

    def roh_werte(self) -> dict:
        """Eingaben im Speicherformat (siehe einstellungen.py)."""
        out = {}
        for p in self.params:
            w = self.widgets[p.key]
            if isinstance(p, Auswahl):
                out[p.key] = _combo_text(w)
            elif isinstance(p, (Profil, Material)):
                out[p.key] = w.roh()
            else:
                out[p.key] = w.wert()
        return out

    def werte_setzen(self, roh: dict):
        for p in self.params:
            if p.key not in roh:
                continue
            w = self.widgets[p.key]
            w.blockSignals(True)
            if isinstance(p, Auswahl):
                _combo_setzen(w, roh[p.key])
            else:
                w.setzen(roh[p.key])
            w.blockSignals(False)
        self._planen()

    def _planen(self, *_):
        self.timer.start()
        self.haupt.merken_planen()

    def _std_info_aktualisieren(self):
        eigen = self.haupt.einst.hat_eigenen_standard(self.seite)
        self.std_info.setText("★ Eigener Standard" if eigen else "")
        self.k_werk.setVisible(eigen)

    def als_standard(self):
        self.haupt.einst.standard_speichern(self.seite, self.roh_werte())
        self.haupt.einst_speichern()
        self._std_info_aktualisieren()
        self.haupt.statusBar().showMessage(f"Eingaben für „{self.titel}“ als eigener Standard gespeichert.", 5000)

    def zuruecksetzen(self):
        self.werte_setzen(self.haupt.einst.standard(self.seite))
        eigen = self.haupt.einst.hat_eigenen_standard(self.seite)
        self.haupt.statusBar().showMessage(
            "Eingaben auf den eigenen Standard gesetzt." if eigen else "Eingaben auf die Werkseinstellung gesetzt.", 5000)

    def werkseinstellung(self):
        if QMessageBox.question(self, "Werkseinstellung",
                                f"Eigenen Standard für „{self.titel}“ löschen und die Werkseinstellung setzen?"
                                ) != QMessageBox.Yes:
            return
        self.haupt.einst.standard_loeschen(self.seite)
        self.werte_setzen(self.haupt.einst.standard(self.seite))
        self.haupt.einst_speichern()
        self._std_info_aktualisieren()

    def _diagramm_aktion(self, a: dict):
        """Klick im Diagramm, z. B. Baugröße eines Zylinders übernehmen."""
        if a.get("typ") == "werte":
            for key, v in (a.get("werte") or {}).items():
                w = self.widgets.get(key)
                if isinstance(w, ZahlEingabe):
                    w.setzen(min(w.z.max, max(w.z.min, float(v))))
            self._planen()
            return
        w = self.widgets.get(a.get("key"))
        if a.get("typ") == "auswahl" and isinstance(w, (QComboBox, BildAuswahl)):
            _combo_setzen(w, a.get("wert", ""))

    def _optionen_anpassen(self):
        """Auswahlfelder mit abhängigen Einträgen (Baugrößen je Baureihe) aktualisieren."""
        angebot = optionen(self.seite, {p.key: (_combo_text(self.widgets[p.key]) if isinstance(p, Auswahl) else None)
                                         for p in self.params})
        for key, liste in angebot.items():
            combo = self.widgets[key]
            alt = [combo.itemText(i) for i in range(combo.count())]
            if alt == liste or not liste:
                continue
            wert = _combo_text(combo)
            if wert not in liste:   # nächstgelegene Baugröße wählen
                import re
                zahl = lambda t: float((re.findall(r"\d+(?:[.,]\d+)?", t) or ["0"])[0].replace(",", "."))
                wert = min(liste, key=lambda o: abs(zahl(o) - zahl(wert))) if wert else liste[0]
            combo.blockSignals(True)
            combo.clear()
            combo.addItems(liste)
            combo.setCurrentText(wert)
            combo.blockSignals(False)

    def aktualisieren(self):
        self._optionen_anpassen()
        try:
            werte = self.werte()
        except ValueError as e:
            self._fehler(str(e))
            return
        for key, b in beschriftungen(self.seite, werte).items():
            lbl, w = self.zeilen[key]
            lbl.setText(b["label"] + ("  ⓘ" if lbl.property("info") else ""))
            w.einheit.setText(b["einheit"])
        for p in self.params:
            if p.sichtbar:
                an = bool(p.sichtbar(werte))
                for w in self.zeilen[p.key]:
                    w.setVisible(an)
        try:
            r = self.rechne(werte)
        except (ValueError, ZeroDivisionError) as e:
            self._fehler(str(e) or "Ungültige Eingabe")
            return
        self.rechnung = r
        self.ausgabe.setHtml(self._html(r))
        self.dia_karte.setVisible(bool(r.plot))
        if self.dia is not None:
            if r.plot:
                self.dia.setzen(r.plot)
        else:
            try:
                zeichne(r.plot, self.figur)
            except Exception as e:  # Diagramm darf die Rechnung nicht blockieren
                self.figur.clear()
                self.figur.text(0.5, 0.5, f"Diagramm nicht verfügbar: {e}", ha="center")
            self.canvas.draw_idle()
        self.btn_pdf.setEnabled(True)
        self.btn_docx.setEnabled(True)

    def _fehler(self, text):
        self.rechnung = None
        self.ausgabe.setHtml(
            f"<table width='100%' cellpadding='12'><tr><td style='background:{F['rot_hell']};"
            f"color:{F['rot_dunkel']};font-size:14px'><b>Eingabe prüfen</b><br>{html.escape(text)}"
            f"</td></tr></table>")
        if self.figur is not None:
            self.figur.clear()
            self.canvas.draw_idle()
        self.btn_pdf.setEnabled(False)
        self.btn_docx.setEnabled(False)

    def _bild(self, latex, farbe=F["text"]) -> str:
        name = f"formel://{abs(hash((latex, farbe)))}"
        img = QImage.fromData(formel_png(latex, 14, 110, farbe))
        self.ausgabe.document().addResource(QTextDocument.ImageResource, QUrl(name), img)
        zeichen = erklaerungen(latex, self.rechnung.kontext if self.rechnung else "")
        if not zeichen:
            return f"<img src='{name}'>"
        nr = len(self._legenden)
        zeilen = "".join(f"<tr><td style='padding-right:10px'><i><b>{html.escape(anzeige_teile(k)[0])}</b>"
                         f"<sub>{html.escape(anzeige_teile(k)[1])}</sub></i></td><td>{html.escape(t)}</td></tr>"
                         for k, _, t in zeichen)
        self._legenden[nr] = f"<table cellspacing='0' cellpadding='2'>{zeilen}</table>"
        return f"<a href='leg:{nr}' style='text-decoration:none'><img src='{name}'></a>"

    def eventFilter(self, obj, e):
        """Tooltip mit den Formelzeichen, wenn die Maus über einer Formel steht."""
        if obj is self.ausgabe.viewport() and e.type() == QEvent.ToolTip:
            anker = self.ausgabe.anchorAt(e.pos())
            if anker.startswith("leg:") and int(anker[4:]) in self._legenden:
                QToolTip.showText(e.globalPos(), self._legenden[int(anker[4:])], self.ausgabe)
            else:
                QToolTip.hideText()
            return True
        return super().eventFilter(obj, e)

    def _link(self, url: QUrl):
        if url.toString() == "rechenweg:umschalten":
            self._rechenweg_offen = not self._rechenweg_offen
            pos = self.ausgabe.verticalScrollBar().value()
            self.ausgabe.setHtml(self._html(self.rechnung))
            self.ausgabe.verticalScrollBar().setValue(pos)

    def _html(self, r: Rechnung) -> str:
        self._legenden = {}
        h = [f"<style>body{{color:{F['text']};}} .k{{color:{F['grau']};font-size:11px;}}"
             f" .t{{color:{F['grau']};font-size:11px;font-weight:bold;}} a{{text-decoration:none;}}</style>"]
        if r.kennwerte:
            h.append("<table width='100%' cellpadding='9' cellspacing='4'><tr>")
            proz = 100 // min(3, len(r.kennwerte))
            for i, (k, v) in enumerate(r.kennwerte):
                if i and i % 3 == 0:          # höchstens drei Kacheln je Zeile
                    h.append("</tr><tr>")
                h.append(f"<td width='{proz}%' style='background:{F['akzent_hell']}'><span style='color:{F['akzent_dunkel']};"
                         f"font-size:11px'><b>{html.escape(k)}</b></span><br>"
                         f"<span style='font-size:17px'><b>{html.escape(v)}</b></span></td>")
            h.append("</tr></table><br>")
        if r.nachweise:
            ok = r.alle_erfuellt
            n_ok = sum(n.erfuellt for n in r.nachweise)
            bg, fg = (F["gruen_hell"], F["gruen_dunkel"]) if ok else (F["rot_hell"], F["rot_dunkel"])
            text = "✔  Alle Nachweise erfüllt" if ok else "✘  Nachweis nicht erfüllt"
            h.append(f"<table width='100%' cellpadding='10' cellspacing='0'><tr>"
                     f"<td style='background:{bg};color:{fg};font-size:15px'><b>{text}</b></td>"
                     f"<td align='right' style='background:{bg};color:{fg}'>{n_ok} von {len(r.nachweise)}</td>"
                     f"</tr></table><br>")
            h.append("<table width='100%' cellpadding='6' cellspacing='0'>")
            for n in r.nachweise:
                fg = F["gruen"] if n.erfuellt else F["rot"]
                badge_bg = F["gruen_hell"] if n.erfuellt else F["rot_hell"]
                badge = "OK" if n.erfuellt else "NICHT OK"
                h.append(f"<tr><td><b>{html.escape(n.beschreibung)}</b><br>{self._bild(n.formel)}</td>"
                         f"<td align='right' valign='middle' style='font-size:17px;color:{fg}'>"
                         f"<b>{fmt(n.vorhanden)}</b><br><span class='k'>erf. ≥ {fmt(n.erforderlich)}</span></td>"
                         f"<td align='center' valign='middle' width='74' style='background:{badge_bg};"
                         f"color:{fg};font-size:11px'><b>{badge}</b></td></tr>")
                h.append("<tr><td colspan='3' style='font-size:4px'>&nbsp;</td></tr>")
            h.append("</table>")
        zeigen = not r.rechenweg_zu or self._rechenweg_offen
        if r.rechenweg_zu:
            pfeil = "▾" if zeigen else "▸"
            text = "Rechenweg ausblenden" if zeigen else f"Rechenweg anzeigen ({len(r.schritte)} Schritte)"
            h.append(f"<p><a href='rechenweg:umschalten' style='color:{F['akzent']};font-weight:bold'>"
                     f"{pfeil} {text}</a></p>")
        else:
            h.append("<p class='t'>RECHENWEG</p>")
        h.append("<table width='100%' cellpadding='6' cellspacing='0'>")
        for i, s in enumerate(r.schritte if zeigen else [], 1):
            bg = F["flaeche"] if i % 2 else "#ffffff"
            h.append(f"<tr><td width='28' valign='top' style='background:{bg};color:{F['akzent']}'><b>{i}</b></td>"
                     f"<td style='background:{bg}'><b>{html.escape(s.beschreibung)}</b><br>{self._bild(s.formel)}"
                     + (f"<br><span class='k'>{html.escape(s.eingesetzt)}</span>" if s.eingesetzt else "")
                     + f"</td><td align='right' valign='middle' style='background:{bg};font-size:15px;"
                       f"color:{F['akzent']}'><b>{s.ergebnis_text()}</b></td></tr>")
        h.append("</table>")
        if r.tabelle:
            tab = r.tabelle
            h.append(f"<p class='t'>{html.escape(tab['titel'].upper())}</p>"
                     "<table width='100%' cellpadding='5' cellspacing='0'><tr>"
                     + "".join(f"<td style='color:{F['grau']}'><b>{html.escape(c)}</b></td>" for c in tab["spalten"])
                     + "</tr>")
            for i, zeile in enumerate(tab["zeilen"]):
                bg = F["akzent_hell"] if i == tab.get("markiert") else (F["flaeche"] if i % 2 else "#ffffff")
                fett = i == tab.get("markiert")
                h.append("<tr>" + "".join(
                    f"<td style='background:{bg}'>{'<b>' if fett else ''}{html.escape(c)}{'</b>' if fett else ''}</td>"
                    for c in zeile) + "</tr>")
            h.append("</table>")
        if r.hinweise:
            h.append("<p class='t'>HINWEISE</p><table width='100%' cellpadding='8' cellspacing='0'>")
            for x in r.hinweise:
                h.append(f"<tr><td style='background:{F['gelb_hell']};color:{F['gelb_dunkel']}'>"
                         f"{html.escape(x)}</td></tr><tr><td style='font-size:3px'>&nbsp;</td></tr>")
            h.append("</table>")
        return "".join(h)

    # -- Export --------------------------------------------------------------
    def _export_dialog(self, art):
        """Export-Dialog: Angaben (Projekt, Bauteil, Bearbeiter), Anhänge und Inhalte. None = abgebrochen."""
        sl = slug(self.titel)
        merk = self.haupt.einst.daten.setdefault("export", {})
        verfuegbar = verfuegbare_teile(self.rechnung)
        dlg = QDialog(self)
        dlg.setWindowTitle(f"{'PDF' if art == 'pdf' else 'Word'} exportieren")
        dlg.setMinimumWidth(460)
        lay = QVBoxLayout(dlg)

        def abschnitt(text):
            l = QLabel(text.upper())
            l.setStyleSheet(f"font-size:11px;font-weight:700;color:{F['grau']};margin-top:8px;")
            lay.addWidget(l)

        abschnitt("Angaben")
        form = QFormLayout()
        angaben = self.haupt.einst.angaben()
        felder = {}
        for k, t in (("projekt", "Projekt"), ("bauteil", "Bauteil / Position"), ("bearbeiter", "Bearbeiter")):
            e = QLineEdit(angaben.get(k, ""))
            e.setPlaceholderText("optional")
            e.setMaxLength(200)
            felder[k] = e
            form.addRow(f"{t} (optional)", e)
        lay.addLayout(form)

        abschnitt("Bilder & Dateien")
        info = QLabel("Bilder werden im Bericht eingefügt, PDF-Dateien hinten angehängt, andere Dateien in das PDF "
                      "eingebettet." if art == "pdf" else
                      "Bilder werden im Bericht eingefügt. Andere Dateien werden nur aufgelistet – Word kann sie "
                      "nicht einbetten (dafür den PDF-Export verwenden).")
        info.setObjectName("beschreibung")
        info.setWordWrap(True)
        lay.addWidget(info)
        liste = QListWidget()
        liste.setMaximumHeight(110)
        for pfad in self._anhaenge:
            liste.addItem(pfad)
        lay.addWidget(liste)
        zeile = QHBoxLayout()
        k_dazu = QPushButton("+ Bilder oder Dateien hinzufügen …")
        k_weg = QPushButton("Entfernen")
        for k in (k_dazu, k_weg):
            k.setObjectName("klein")
            zeile.addWidget(k)
        zeile.addStretch()
        lay.addLayout(zeile)

        def dazu():
            pfade, _ = QFileDialog.getOpenFileNames(dlg, "Bilder oder Dateien hinzufügen", self.haupt.letzter_ordner,
                                                    "Bilder und Dateien (*.*);;Bilder (*.png *.jpg *.jpeg *.gif *.bmp "
                                                    "*.webp *.tif *.tiff);;PDF (*.pdf)")
            for p_ in pfade:
                if os.path.getsize(p_) > 25 * 1024 * 1024:
                    QMessageBox.warning(dlg, "Anhang", f"{os.path.basename(p_)} ist größer als 25 MB.")
                    continue
                liste.addItem(p_)
            if pfade:
                self.haupt.letzter_ordner = os.path.dirname(pfade[0])

        def weg():
            for item in liste.selectedItems():
                liste.takeItem(liste.row(item))

        k_dazu.clicked.connect(dazu)
        k_weg.clicked.connect(weg)
        k_weg.setEnabled(False)
        liste.itemSelectionChanged.connect(lambda: k_weg.setEnabled(bool(liste.selectedItems())))

        abschnitt("Inhalte")
        boxen = []
        for k, t in verfuegbar:
            c = QCheckBox(t)
            c.setChecked(k in merk.get(sl, [k for k, _ in verfuegbar]))
            c.setProperty("teil", k)
            lay.addWidget(c)
            boxen.append(c)
        knoepfe = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        knoepfe.button(QDialogButtonBox.Ok).setText(f"{'PDF' if art == 'pdf' else 'Word'} erstellen")
        knoepfe.button(QDialogButtonBox.Cancel).setText("Abbrechen")
        knoepfe.button(QDialogButtonBox.Cancel).setObjectName("sekundaer")
        knoepfe.accepted.connect(dlg.accept)
        knoepfe.rejected.connect(dlg.reject)
        pruefen = lambda *_: knoepfe.button(QDialogButtonBox.Ok).setEnabled(any(b.isChecked() for b in boxen))
        for b in boxen:
            b.toggled.connect(pruefen)
        pruefen()
        lay.addSpacing(8)
        lay.addWidget(knoepfe)
        if dlg.exec() != QDialog.Accepted:
            return None
        teile = [b.property("teil") for b in boxen if b.isChecked()]
        merk[sl] = teile
        werte = {k: e.text().strip() for k, e in felder.items()}
        self.haupt.einst.angaben_setzen(werte)
        self._anhaenge = [liste.item(i).text() for i in range(liste.count())]
        self.haupt.einst_speichern()
        return teile, werte, list(self._anhaenge)

    def exportieren(self, art):
        if not self.rechnung:
            return
        wahl = self._export_dialog(art)
        if wahl is None:
            return
        teile, angaben, dateien = wahl
        name = self.rechnung.titel.replace(" – ", "_").replace(" ", "_").replace("/", "-")
        filt = "PDF (*.pdf)" if art == "pdf" else "Word (*.docx)"
        start = os.path.join(self.haupt.letzter_ordner, f"{name}.{art}")
        pfad, _ = QFileDialog.getSaveFileName(self, "Rechnung exportieren", start, filt)
        if not pfad:
            return
        if not pfad.lower().endswith("." + art):
            pfad += "." + art
        self.haupt.letzter_ordner = os.path.dirname(pfad)
        try:
            QApplication.setOverrideCursor(Qt.WaitCursor)
            anhaenge = []
            for d in dateien:
                with open(d, "rb") as f:
                    anhaenge.append((os.path.basename(d), f.read()))
            (als_pdf if art == "pdf" else als_docx)(self.rechnung, pfad, angaben["projekt"], teile,
                                                    angaben["bauteil"], angaben["bearbeiter"], anhaenge)
        except PermissionError:
            QApplication.restoreOverrideCursor()
            QMessageBox.warning(self, "Export", "Datei ist gesperrt (evtl. noch geöffnet?).")
            return
        except Exception as e:
            QApplication.restoreOverrideCursor()
            QMessageBox.critical(self, "Export fehlgeschlagen", str(e))
            return
        QApplication.restoreOverrideCursor()
        if QMessageBox.question(self, "Export", f"Gespeichert:\n{pfad}\n\nJetzt öffnen?") == QMessageBox.Yes:
            QDesktopServices.openUrl(QUrl.fromLocalFile(pfad))


class WerkstoffSeite(QWidget):
    def __init__(self):
        super().__init__()
        lay = QVBoxLayout(self)
        lay.setContentsMargins(28, 22, 28, 22)
        lay.setSpacing(16)
        g = QLabel("QUERSCHNITTE & WERKSTOFFE")
        g.setObjectName("gruppe")
        t = QLabel("Werkstofftabelle")
        t.setObjectName("seitentitel")
        info = QLabel("Typische Mindestwerte für Nenndicken ≤ 16 mm. Für verbindliche Auslegungen "
                      "Normen bzw. Datenblätter verwenden. G = E / (2·(1+ν)).")
        info.setObjectName("beschreibung")
        info.setWordWrap(True)
        kopf = QVBoxLayout()
        kopf.setSpacing(2)
        for w in (g, t, info):
            kopf.addWidget(w)
        lay.addLayout(kopf)
        spalten = ["Werkstoff", "Gruppe", "E [N/mm²]", "G [N/mm²]", "Re / Rp0,2 [N/mm²]",
                   "Rm [N/mm²]", "ν", "ρ [g/cm³]", "Tetmajer", "Bemerkung"]
        tab = QTableWidget(len(WERKSTOFFE), len(spalten))
        tab.setHorizontalHeaderLabels(spalten)
        for i, w in enumerate(WERKSTOFFE):
            tet = f"σK = {w.tetmajer[0]:g} − {w.tetmajer[1]:g}·λ (λ < {w.tetmajer[2]:g})" if w.tetmajer else "–"
            for j, v in enumerate([w.name, w.gruppe, fmt(w.E), fmt(round(w.G)), fmt(w.Re), fmt(w.Rm),
                                   fmt(w.nu), fmt(w.dichte), tet, w.bemerkung]):
                item = QTableWidgetItem(v)
                item.setFlags(item.flags() & ~Qt.ItemIsEditable)
                tab.setItem(i, j, item)
        tab.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        tab.horizontalHeader().setStretchLastSection(True)
        tab.verticalHeader().setVisible(False)
        tab.setShowGrid(False)
        tab.setAlternatingRowColors(True)
        tab.setSortingEnabled(True)
        tab.setFrameShape(QFrame.NoFrame)
        lay.addWidget(_karte(tab), 1)


# ---------------------------------------------------------------------------
# Hauptfenster
# ---------------------------------------------------------------------------

STIL = f"""
* {{ font-family: "Segoe UI", "Inter", "Helvetica Neue", Arial, sans-serif; font-size: 13px; color: {F['text']}; }}
QMainWindow, QStackedWidget, QStackedWidget > QWidget {{ background: {F['hintergrund']}; }}

/* Seitenleiste */
QFrame#seitenleiste {{ background: {F['nav']}; }}
QFrame#seitenleiste QLabel {{ color: #e2e8f0; background: transparent; }}
QLabel#logo {{ font-size: 15px; font-weight: 700; }}
QLabel#logo_unter {{ color: #94a3b8; font-size: 11px; }}
QListWidget#navigation {{ background: transparent; border: none; outline: 0; color: #cbd5e1; }}
QListWidget#navigation::item {{ padding: 7px 12px; margin: 1px 10px; border-radius: 7px; }}
QListWidget#navigation::item:hover {{ background: #1e293b; }}
QListWidget#navigation::item:selected {{ background: {F['akzent']}; color: white; }}
QLineEdit#projekt {{ background: #1e293b; border: 1px solid #334155; color: #e2e8f0; border-radius: 7px;
                     padding: 7px 10px; margin: 0 10px; }}

/* Inhalt */
QLabel#gruppe {{ color: {F['akzent']}; font-size: 11px; font-weight: 700; }}
QLabel#seitentitel {{ font-size: 24px; font-weight: 700; }}
QLabel#beschreibung {{ color: {F['grau']}; font-size: 13px; }}
QFrame#karte {{ background: white; border: 1px solid {F['rand']}; border-radius: 12px; }}
QFrame#karte QLabel {{ background: transparent; }}
QWidget#formular, QScrollArea > QWidget > QWidget {{ background: white; }}
QLabel#starttitel {{ font-size: 30px; font-weight: 700; }}
QWidget#startinhalt {{ background: {F['hintergrund']}; }}
QPushButton#startlink {{ background: transparent; color: {F['text']}; border: none; text-align: left;
                        padding: 7px 8px; font-weight: 600; font-size: 14px; border-radius: 7px; }}
QPushButton#startlink:hover {{ background: {F['flaeche']}; color: {F['akzent']}; }}
QLabel#kartentitel {{ color: {F['grau']}; font-size: 11px; font-weight: 700; }}
QLabel#feldname {{ color: #334155; }}
QLabel#einheit, QLabel#hinweis {{ color: {F['grau']}; font-size: 12px; }}

QPushButton {{ background: {F['akzent']}; color: white; border: none; border-radius: 8px;
               padding: 9px 16px; font-weight: 600; }}
QPushButton:hover {{ background: {F['akzent_dunkel']}; }}
QPushButton:disabled {{ background: #cbd5e1; color: #f8fafc; }}
QPushButton#sekundaer {{ background: white; color: {F['text']}; border: 1px solid {F['rand']}; }}
QPushButton#sekundaer:hover {{ background: {F['flaeche']}; }}
QPushButton#klein {{ background: white; color: #334155; border: 1px solid #cbd5e1; border-radius: 7px;
                     padding: 4px 10px; font-weight: 600; font-size: 12px; }}
QPushButton#klein:hover {{ background: {F['flaeche']}; }}
QPushButton#leiste {{ background: #1e293b; color: #e2e8f0; border: 1px solid #334155; border-radius: 7px;
                      padding: 6px 8px; font-weight: 600; font-size: 12px; }}
QPushButton#leiste:hover {{ background: #334155; }}
QPushButton#chip {{ background: white; color: #334155; border: 1px solid #cbd5e1; border-radius: 14px;
                    padding: 5px 10px; font-weight: 600; font-size: 12px; }}
QPushButton#chip:hover {{ border-color: {F['akzent']}; }}
QPushButton#chip:checked {{ background: {F['akzent']}; color: white; border-color: {F['akzent']}; }}
QPushButton#kachel {{ background: white; border: 1px solid {F['rand']}; border-radius: 9px; padding: 0; }}
QPushButton#kachel:hover {{ background: white; border-color: {F['akzent']}; }}
QPushButton#kachel:checked {{ background: {F['akzent_hell']}; border: 2px solid {F['akzent']}; }}
QPushButton#kachel QLabel {{ background: transparent; }}
QLabel#kacheltext {{ color: #334155; font-size: 11px; }}
QLabel#kacheltitel {{ color: {F['text']}; font-size: 12px; font-weight: 700; }}
QFrame#karte QLabel#dia_info {{ color: {F['akzent']}; background: {F['akzent_hell']}; border-radius: 9px; padding: 2px 9px;
                   font-size: 11px; font-weight: 700; }}
QFrame#karte QLabel#std_info {{ color: #b45309; font-size: 12px; font-weight: 600; }}

QDoubleSpinBox, QComboBox, QLineEdit {{ background: white; border: 1px solid #cbd5e1; border-radius: 7px;
                                       padding: 5px 9px; min-height: 20px;
                                       selection-background-color: {F['akzent']}; }}
QDoubleSpinBox:focus, QComboBox:focus, QLineEdit:focus {{ border: 1px solid {F['akzent']}; }}
QComboBox::drop-down {{ border: none; width: 22px; }}
QComboBox QAbstractItemView {{ background: white; border: 1px solid {F['rand']};
                               selection-background-color: {F['akzent_hell']}; selection-color: {F['text']};
                               outline: 0; padding: 4px; }}

QSlider::groove:horizontal {{ height: 4px; background: #e2e8f0; border-radius: 2px; }}
QSlider::sub-page:horizontal {{ background: {F['akzent']}; border-radius: 2px; }}
QSlider::handle:horizontal {{ background: white; border: 2px solid {F['akzent']}; width: 12px; height: 12px;
                              margin: -6px 0; border-radius: 8px; }}
QSlider::handle:horizontal:hover {{ background: {F['akzent_hell']}; }}

QSplitter::handle {{ background: transparent; }}
QTextBrowser {{ background: white; border: none; }}
QScrollBar:vertical {{ background: transparent; width: 10px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: #cbd5e1; border-radius: 4px; min-height: 30px; }}
QScrollBar::handle:vertical:hover {{ background: #94a3b8; }}
QScrollBar:horizontal {{ background: transparent; height: 10px; margin: 2px; }}
QScrollBar::handle:horizontal {{ background: #cbd5e1; border-radius: 4px; min-width: 30px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}

QTableWidget {{ background: white; alternate-background-color: {F['flaeche']}; border: none;
                selection-background-color: {F['akzent_hell']}; selection-color: {F['text']}; }}
QHeaderView::section {{ background: white; color: {F['grau']}; font-weight: 700; border: none;
                        border-bottom: 1px solid {F['rand']}; padding: 8px 6px; }}
QStatusBar {{ background: white; color: {F['grau']}; border-top: 1px solid {F['rand']}; }}
QToolTip {{ background: {F['nav']}; color: white; border: none; padding: 6px; }}
"""


def _logo(groesse: int):
    from PySide6.QtGui import QPixmap
    pfad = os.path.join(os.path.dirname(__file__), "logo.png")
    pm = QPixmap(pfad)
    return pm.scaled(groesse, groesse, Qt.KeepAspectRatio, Qt.SmoothTransformation) if not pm.isNull() else pm


class StartSeite(QWidget):
    """Startseite mit Kategorien (Gruppen) und den zuletzt verwendeten Bereichen."""

    def __init__(self, haupt: "Hauptfenster"):
        super().__init__()
        self.haupt = haupt
        aussen = QVBoxLayout(self)
        aussen.setContentsMargins(0, 0, 0, 0)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.NoFrame)
        aussen.addWidget(self.scroll)

    def aufbauen(self):
        inhalt = QWidget()
        inhalt.setObjectName("startinhalt")
        lay = QVBoxLayout(inhalt)
        lay.setContentsMargins(32, 28, 32, 24)
        lay.setSpacing(18)
        kopf = QHBoxLayout()
        kopf.setSpacing(18)
        bild = QLabel()
        bild.setPixmap(_logo(60))
        kopf.addWidget(bild, 0, Qt.AlignTop)
        texte = QVBoxLayout()
        t = QLabel(NAME)
        t.setObjectName("starttitel")
        b = QLabel("Festigkeit, Statik, Maschinenelemente, Antriebs- und Fluidtechnik, Werkstatt und Geometrie mit vollständigem Rechenweg, "
                   "interaktiven Diagrammen und Export als PDF oder Word.")
        b.setObjectName("beschreibung")
        b.setWordWrap(True)
        texte.addWidget(t)
        texte.addWidget(b)
        kopf.addLayout(texte, 1)
        lay.addLayout(kopf)

        gruppen: Dict[str, list] = {}
        for s in self.haupt._seiten:
            gruppen.setdefault(s.gruppe, []).append((s.titel, s.beschreibung))
        gruppen.setdefault("Querschnitte & Werkstoffe", []).append(("Werkstofftabelle", "Kennwerte gängiger Stähle und Aluminiumlegierungen"))
        raster = QGridLayout()
        raster.setSpacing(16)
        for i, (g, liste) in enumerate(gruppen.items()):
            box = QWidget()
            bl = QVBoxLayout(box)
            bl.setContentsMargins(0, 0, 0, 0)
            bl.setSpacing(2)
            unter = QLabel(f"{len(liste)} {'Bereich' if len(liste) == 1 else 'Bereiche'}")
            unter.setObjectName("hinweis")
            bl.addWidget(unter)
            bl.addSpacing(6)
            for titel, beschreibung in liste:
                k = QPushButton(titel)
                k.setObjectName("startlink")
                k.setToolTip(beschreibung)
                k.setCursor(Qt.PointingHandCursor)
                k.clicked.connect(lambda _=False, t=titel: self.haupt.zeige(t))
                bl.addWidget(k)
            bl.addStretch()
            raster.addWidget(_karte(box, g), i // 3, i % 3)
        lay.addLayout(raster)
        lay.addStretch()
        fuss = QHBoxLayout()
        for text in (NAME, COPYRIGHT):
            l = QLabel(text)
            l.setObjectName("hinweis")
            fuss.addWidget(l)
            fuss.addStretch() if text == NAME else None
        lay.addLayout(fuss)
        self.scroll.setWidget(inhalt)


class Hauptfenster(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(NAME)
        self.resize(1440, 900)
        self.letzter_ordner = os.path.expanduser("~")
        self._seiten = seiten()
        ordner = QStandardPaths.writableLocation(QStandardPaths.AppDataLocation) or os.path.expanduser("~/.mbrechner")
        datei = os.path.join(ordner, "einstellungen.json")
        # Einstellungen von früheren Programmnamen übernehmen
        for frueher in ("Engineering Center", "Maschinenbau-Rechner"):
            alt = os.path.join(os.path.dirname(ordner), frueher, "einstellungen.json")
            if not os.path.exists(datei) and os.path.exists(alt):
                try:
                    os.makedirs(ordner, exist_ok=True)
                    import shutil
                    shutil.copy2(alt, datei)
                except OSError:
                    pass
        self.einst = Einstellungen(datei, self._seiten)
        self._merk_timer = QTimer(self)
        self._merk_timer.setSingleShot(True)
        self._merk_timer.setInterval(800)
        self._merk_timer.timeout.connect(self._alles_merken)
        zentral = QWidget()
        lay = QHBoxLayout(zentral)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        # Seitenleiste
        leiste = QFrame()
        leiste.setObjectName("seitenleiste")
        leiste.setFixedWidth(250)
        links = QVBoxLayout(leiste)
        links.setContentsMargins(0, 22, 0, 16)
        links.setSpacing(4)
        kopf = QHBoxLayout()
        kopf.setContentsMargins(20, 0, 12, 0)
        kopf.setSpacing(10)
        bild = QLabel()
        bild.setPixmap(_logo(30))
        texte = QVBoxLayout()
        texte.setSpacing(0)
        logo = QLabel(NAME)
        logo.setObjectName("logo")
        unter = QLabel(UNTERTITEL)
        unter.setObjectName("logo_unter")
        texte.addWidget(logo)
        texte.addWidget(unter)
        kopf.addWidget(bild)
        kopf.addLayout(texte, 1)
        links.addLayout(kopf)
        links.addSpacing(14)
        self.liste = QListWidget()
        self.liste.setObjectName("navigation")
        self.liste.setFocusPolicy(Qt.NoFocus)
        self.liste.setVerticalScrollMode(QListWidget.ScrollPerPixel)
        links.addWidget(self.liste, 1)
        knoepfe = QHBoxLayout()
        knoepfe.setContentsMargins(10, 4, 10, 0)
        k_sichern = QPushButton("Einstellungen sichern …")
        k_laden = QPushButton("Laden …")
        for k, tipp in ((k_sichern, "Alle Eingaben und eigenen Standards als Datei sichern (Backup oder für einen anderen PC)."),
                        (k_laden, "Gesicherte Einstellungen laden – auch aus der Web-Version.")):
            k.setObjectName("leiste")
            k.setToolTip(tipp)
            k.setCursor(Qt.PointingHandCursor)
            knoepfe.addWidget(k)
        k_sichern.clicked.connect(self.einstellungen_sichern)
        k_laden.clicked.connect(self.einstellungen_laden)
        links.addLayout(knoepfe)
        rechte = QLabel(COPYRIGHT)
        rechte.setObjectName("logo_unter")
        rechte.setContentsMargins(22, 8, 12, 0)
        links.addWidget(rechte)
        lay.addWidget(leiste)

        self.stack = QStackedWidget()
        lay.addWidget(self.stack, 1)
        self._zeile_zu_seite: Dict[int, int] = {}

        start = QListWidgetItem("⌂  Startseite")
        self.liste.addItem(start)
        self._zeile_zu_seite[0] = self.stack.count()
        self.startseite = StartSeite(self)
        self.stack.addWidget(self.startseite)

        gruppe_alt = None
        self.rechenseiten = []
        for s in self._seiten:
            if s.gruppe != gruppe_alt:
                self._kopf(s.gruppe)
                gruppe_alt = s.gruppe
            seite = RechenSeite(s, self)
            self.rechenseiten.append(seite)
            self._eintrag(s.titel, seite)
        self._eintrag("Werkstofftabelle", WerkstoffSeite())

        self.liste.currentRowChanged.connect(self._wechseln)
        self.liste.setCurrentRow(0)
        self.startseite.aufbauen()
        self.setCentralWidget(zentral)
        self.statusBar().showMessage("Werte per Schieberegler oder Zahlenfeld ändern – das Ergebnis "
                                     "aktualisiert sich sofort.")

    # -- Einstellungen -------------------------------------------------------
    def merken_planen(self):
        self._merk_timer.start()

    def _alles_merken(self):
        for seite in getattr(self, "rechenseiten", []):
            self.einst.werte_merken(seite.seite, seite.roh_werte())
        self.einst_speichern()

    def einst_speichern(self):
        try:
            self.einst.speichern()
        except OSError as e:
            self.statusBar().showMessage(f"Einstellungen konnten nicht gespeichert werden: {e}", 8000)

    def closeEvent(self, e):
        self._alles_merken()
        super().closeEvent(e)

    def einstellungen_sichern(self):
        self._alles_merken()
        pfad, _ = QFileDialog.getSaveFileName(self, "Einstellungen sichern",
                                              os.path.join(self.letzter_ordner, "maschinenbau-rechner-einstellungen.json"),
                                              "Einstellungen (*.json)")
        if not pfad:
            return
        try:
            self.einst.exportieren(pfad)
        except OSError as e:
            QMessageBox.warning(self, "Einstellungen sichern", str(e))
            return
        self.statusBar().showMessage(f"Einstellungen gesichert: {pfad}", 6000)

    def einstellungen_laden(self):
        pfad, _ = QFileDialog.getOpenFileName(self, "Einstellungen laden", self.letzter_ordner,
                                              "Einstellungen (*.json)")
        if not pfad:
            return
        try:
            anzahl = self.einst.importieren(pfad)
        except (OSError, ValueError) as e:
            QMessageBox.warning(self, "Einstellungen laden", f"Die Datei konnte nicht geladen werden:\n{e}")
            return
        for seite in self.rechenseiten:
            seite.werte_setzen(self.einst.werte(seite.seite))
            seite._std_info_aktualisieren()
        self.statusBar().showMessage(f"Einstellungen für {anzahl} Seiten geladen.", 6000)

    def _kopf(self, text):
        if self.liste.count():
            abstand = QListWidgetItem("")
            abstand.setFlags(Qt.NoItemFlags)
            abstand.setSizeHint(QSize(10, 8))
            self.liste.addItem(abstand)
        item = QListWidgetItem(text.upper())
        item.setFlags(Qt.NoItemFlags)
        f = QFont()
        f.setPointSize(8)
        f.setBold(True)
        item.setFont(f)
        item.setForeground(QColor("#64748b"))
        self.liste.addItem(item)

    def _eintrag(self, titel, widget):
        self.liste.addItem(QListWidgetItem(titel))
        self._zeile_zu_seite[self.liste.count() - 1] = self.stack.count()
        self.stack.addWidget(widget)

    def zeige(self, titel: str):
        """Seite über ihren Titel öffnen (z. B. von der Startseite)."""
        for i in range(self.liste.count()):
            if self.liste.item(i).text() == titel:
                self.liste.setCurrentRow(i)
                return

    def _wechseln(self, zeile):
        if zeile in self._zeile_zu_seite:
            self.stack.setCurrentIndex(self._zeile_zu_seite[zeile])


def _deutsch(app):
    """Qt-Standardtexte (OK, Abbrechen, Speichern …) auf Deutsch."""
    from PySide6.QtCore import QLibraryInfo, QTranslator
    t = QTranslator(app)
    if t.load(QLocale(QLocale.German, QLocale.Germany), "qtbase", "_",
              QLibraryInfo.path(QLibraryInfo.TranslationsPath)):
        app.installTranslator(t)
        app._uebersetzer = t


def main():
    QLocale.setDefault(QLocale(QLocale.German, QLocale.Germany))
    app = QApplication(sys.argv)
    app.setApplicationName(NAME)
    _deutsch(app)
    app.setStyle("Fusion")
    app.setStyleSheet(STIL)
    fenster = Hauptfenster()
    fenster.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
