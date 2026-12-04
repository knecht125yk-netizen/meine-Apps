"""Dauerhafte Einstellungen: letzte Eingaben, eigene Standardwerte und Projektname.

Das Dateiformat ist dasselbe wie beim „Einstellungen sichern“ der Web-Version, eine
gesicherte Datei kann also in beiden geladen werden::

    {"format": "maschinenbau-rechner-einstellungen", "version": 1, "projekt": "…",
     "seiten": {"zahnraeder": {"werte": {…}, "standard": {…}}, …}}

Eingabewerte je Seite: Zahl → float, Auswahl → Text, Werkstoff → Name,
Profil → {"profil": "Rohr", "alle": {"Rohr": {"D": 40, "d": 30}, …}}.
"""
from __future__ import annotations

import json
import os
from typing import Dict, Optional

from .profile import MASSE
from .seiten import Auswahl, Material, Profil, Seite, Zahl, slug  # noqa: F401 (slug wird weitergereicht)
from .werkstoffe import WERKSTOFFE

FORMAT = "maschinenbau-rechner-einstellungen"
VERSION = 1


def werkswerte(seite: Seite) -> dict:
    """Die im Programm hinterlegten Standardwerte einer Seite."""
    w = {}
    for p in seite.params:
        if isinstance(p, Zahl):
            w[p.key] = float(p.std)
        elif isinstance(p, Auswahl):
            w[p.key] = p.std or list(p.optionen)[0]
        elif isinstance(p, Material):
            w[p.key] = p.std
        elif isinstance(p, Profil):
            w[p.key] = {"profil": p.std,
                        "alle": {n: {k: float(std) for k, _, std, _, _ in MASSE[n]} for n in p.nur}}
    return w


def pruefen(seite: Seite, quelle: Optional[dict], basis: Optional[dict] = None) -> dict:
    """Gültige Werte aus ``quelle`` übernehmen, alles andere aus ``basis`` (bzw. Werkswerten).

    Unbekannte Schlüssel, falsche Typen und Werte außerhalb der Grenzen werden ignoriert,
    damit eine beschädigte oder alte Datei das Programm nicht stört.
    """
    w = json.loads(json.dumps(basis)) if basis else werkswerte(seite)
    if not isinstance(quelle, dict):
        return w
    namen = {x.name for x in WERKSTOFFE}
    for p in seite.params:
        v = quelle.get(p.key)
        if v is None:
            continue
        if isinstance(p, Zahl):
            if isinstance(v, (int, float)) and not isinstance(v, bool) and p.min <= v <= p.max:
                w[p.key] = float(v)
        elif isinstance(p, Auswahl):
            if v in list(p.optionen):
                w[p.key] = v
        elif isinstance(p, Material):
            if v in namen:
                w[p.key] = v
        elif isinstance(p, Profil):
            if isinstance(v, dict) and v.get("profil") in list(p.nur):
                w[p.key]["profil"] = v["profil"]
                alle = v.get("alle") if isinstance(v.get("alle"), dict) else {}
                for n in p.nur:
                    for k, _, _, mn, mx in MASSE[n]:
                        x = (alle.get(n) or {}).get(k) if isinstance(alle.get(n), dict) else None
                        if isinstance(x, (int, float)) and not isinstance(x, bool) and mn <= x <= mx:
                            w[p.key]["alle"][n][k] = float(x)
    return w


ANGABEN_KEYS = ("projekt", "bauteil", "bearbeiter")   # Angaben für den Export


class Einstellungen:
    """Einstellungen in einer JSON-Datei (Desktop: im Benutzerordner der App)."""

    def __init__(self, pfad: str, seiten):
        self.pfad = pfad
        self.seiten: Dict[str, Seite] = {slug(s.titel): s for s in seiten}
        self.daten = {"format": FORMAT, "version": VERSION, "projekt": "", "seiten": {}}
        self.laden()

    # -- Datei ---------------------------------------------------------------
    def laden(self):
        try:
            with open(self.pfad, encoding="utf-8") as f:
                self.uebernehmen(json.load(f))
        except (OSError, ValueError):
            pass   # keine oder unlesbare Datei → Werkswerte

    def speichern(self):
        os.makedirs(os.path.dirname(self.pfad) or ".", exist_ok=True)
        tmp = self.pfad + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(self.daten, f, ensure_ascii=False, indent=1)
        os.replace(tmp, self.pfad)   # atomar: nie eine halb geschriebene Datei

    def uebernehmen(self, daten: dict) -> int:
        """Gesicherte Einstellungen (geprüft) übernehmen. Liefert die Zahl erkannter Seiten."""
        if not isinstance(daten, dict) or daten.get("format") != FORMAT:
            raise ValueError("Keine Einstellungsdatei des Maschinenbau-Rechners.")
        for k in ANGABEN_KEYS:
            if isinstance(daten.get(k), str):
                self.daten[k] = daten[k][:200]
        anzahl = 0
        for sl, eintrag in (daten.get("seiten") or {}).items():
            if sl not in self.seiten or not isinstance(eintrag, dict):
                continue
            seite = self.seiten[sl]
            neu = {}
            if isinstance(eintrag.get("standard"), dict):
                neu["standard"] = pruefen(seite, eintrag["standard"])
            if isinstance(eintrag.get("werte"), dict):
                neu["werte"] = pruefen(seite, eintrag["werte"], neu.get("standard"))
            if neu:
                self.daten["seiten"][sl] = neu
                anzahl += 1
        return anzahl

    def exportieren(self, pfad: str):
        with open(pfad, "w", encoding="utf-8") as f:
            json.dump(self.daten, f, ensure_ascii=False, indent=1)

    def importieren(self, pfad: str) -> int:
        with open(pfad, encoding="utf-8") as f:
            anzahl = self.uebernehmen(json.load(f))
        self.speichern()
        return anzahl

    # -- Werte je Seite ------------------------------------------------------
    def _eintrag(self, seite: Seite) -> dict:
        return self.daten["seiten"].setdefault(slug(seite.titel), {})

    def standard(self, seite: Seite) -> dict:
        """Eigener Standard, falls gespeichert, sonst Werkswerte."""
        return pruefen(seite, self._eintrag(seite).get("standard"))

    def hat_eigenen_standard(self, seite: Seite) -> bool:
        return "standard" in self.daten["seiten"].get(slug(seite.titel), {})

    def werte(self, seite: Seite) -> dict:
        """Zuletzt verwendete Werte (fallen auf den Standard zurück)."""
        return pruefen(seite, self._eintrag(seite).get("werte"), self.standard(seite))

    def werte_merken(self, seite: Seite, werte: dict):
        self._eintrag(seite)["werte"] = werte

    def standard_speichern(self, seite: Seite, werte: dict):
        self._eintrag(seite)["standard"] = json.loads(json.dumps(werte))

    def standard_loeschen(self, seite: Seite):
        self._eintrag(seite).pop("standard", None)

    @property
    def projekt(self) -> str:
        return self.daten.get("projekt", "")

    @projekt.setter
    def projekt(self, text: str):
        self.daten["projekt"] = text

    def angaben(self) -> dict:
        """Projekt, Bauteil / Position, Bearbeiter (für den Export)."""
        return {k: self.daten.get(k, "") if isinstance(self.daten.get(k, ""), str) else "" for k in ANGABEN_KEYS}

    def angaben_setzen(self, angaben: dict):
        for k in ANGABEN_KEYS:
            if isinstance(angaben.get(k), str):
                self.daten[k] = angaben[k][:200]
