"""Baut die Web-Version des Maschinenbau-Rechners als statische Seite.

    python web/bauen.py ZIELORDNER [--cache ORDNER]

Ergebnis ist ein Ordner, der auf jedem Webserver (z. B. GitHub Pages) liegen kann.
Alles wird selbst gehostet – die Seite lädt nichts von fremden Servern nach:

* Pyodide (Python im Browser) mit den benötigten Paketen (matplotlib, pillow, lxml …)
* KaTeX für die Formeldarstellung
* reportlab und python-docx für den PDF-/Word-Export
* die Rechenlogik ``mbrechner`` (dieselbe wie in der Desktop-App) und ``bruecke.py``

Alle Downloads sind auf feste Versionen und SHA-256-Prüfsummen festgelegt.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import shutil
import tarfile
import urllib.request
from pathlib import Path

HIER = Path(__file__).resolve().parent
PROJEKT = HIER.parent

PYODIDE_VERSION = "314.0.8"
DOWNLOADS = {
    "pyodide": (f"https://github.com/pyodide/pyodide/releases/download/{PYODIDE_VERSION}/"
                f"pyodide-{PYODIDE_VERSION}.tar.bz2",
                "ce4ac9b450c22b1cee278ddda7c12ee5b83acb1f967d0675fff189be6739e574"),
    "katex": ("https://registry.npmjs.org/katex/-/katex-0.16.47.tgz",
              "ad2d1ab2f7fcc227019784320e8a2c5218ff6bb333b36df4136d10365ae29375"),
}
WHEELS = {   # reine Python-Wheels von PyPI (Export)
    "reportlab-5.0.1-py3-none-any.whl": (
        "https://files.pythonhosted.org/packages/db/cb/dacbc268cb68d0428ea2cbd85266195a9ab3e677449589ddae59bd7542ac/"
        "reportlab-5.0.1-py3-none-any.whl",
        "1c36e6bb0e71780c72331eba60da7f602e8d4389a8723825af71342e49d791e8"),
    "python_docx-1.2.0-py3-none-any.whl": (
        "https://files.pythonhosted.org/packages/d0/00/1e03a4989fa5795da308cd774f05b704ace555a70f9bf9d3be057b680bcf/"
        "python_docx-1.2.0-py3-none-any.whl",
        "3fd478f3250fbbbfd3b94fe1e985955737c145627498896a8a6bf81f4baf66c7"),
    "pypdf-6.17.0-py3-none-any.whl": (   # PDF-Anhänge anfügen und Dateien einbetten
        "https://files.pythonhosted.org/packages/c1/08/1e9731038124a9127e1d27848952b86fb32b2f45f8f1b94adc7f0817a6ac/"
        "pypdf-6.17.0-py3-none-any.whl",
        "5bd827266a21553b74d910e350131a6227b72f2ab4209bf372814b8195fa11c5"),
}
# Pyodide-Pakete: Diagramme (beim Start im Hintergrund) und Export (bei Bedarf)
PLOT_PAKETE = ["matplotlib"]
EXPORT_PAKETE = ["pillow", "lxml", "typing-extensions", "charset-normalizer"]
PYODIDE_KERN = ["pyodide.mjs", "pyodide.asm.mjs", "pyodide.asm.wasm", "python_stdlib.zip", "pyodide-lock.json"]

WEB_DATEIEN = ["index.html", "app.js", "diagramme.js", "worker.js", "style.css", "icon.svg",
               "apple-touch-icon.png", "icon-192.png", "icon-512.png", "icon-maskable-512.png", "manifest.webmanifest"]
# Python-Module für den Browser (ohne Qt-Oberfläche)
PYTHON_DATEIEN = ["bruecke.py"] + [f"mbrechner/{n}" for n in (
    "__init__.py", "rechnung.py", "profile.py", "werkstoffe.py", "formeln.py", "elemente.py", "statik.py", "geometrie.py", "antrieb.py", "fluid.py", "werkstatt.py", "balken.py", "balken_profile.py", "seiten.py", "legende.py",
    "darstellung.py", "export.py", "logo.png")]


def _sha256(daten: bytes) -> str:
    return hashlib.sha256(daten).hexdigest()


def holen(url: str, sha: str, cache: Path) -> bytes:
    """Datei aus dem Cache lesen oder herunterladen; Prüfsumme immer kontrollieren."""
    pfad = cache / url.rsplit("/", 1)[-1]
    if pfad.exists() and _sha256(pfad.read_bytes()) == sha:
        return pfad.read_bytes()
    print(f"  lade {url}")
    with urllib.request.urlopen(url, timeout=600) as antwort:
        daten = antwort.read()
    if _sha256(daten) != sha:
        raise SystemExit(f"Prüfsumme falsch für {url}")
    cache.mkdir(parents=True, exist_ok=True)
    pfad.write_bytes(daten)
    return daten


def _abhaengigkeiten(lock: dict, namen) -> set:
    pakete = lock["packages"]
    gesehen: set = set()

    def besuchen(n):
        if n in gesehen:
            return
        gesehen.add(n)
        for d in pakete[n]["depends"]:
            besuchen(d)

    for n in namen:
        besuchen(n)
    return gesehen


def pyodide_kopieren(ziel: Path, cache: Path):
    url, sha = DOWNLOADS["pyodide"]
    entpackt = cache / f"pyodide-{PYODIDE_VERSION}"
    if not (entpackt / "pyodide" / "pyodide-lock.json").exists():
        daten = holen(url, sha, cache)
        print("  entpacke Pyodide …")
        with tarfile.open(fileobj=io.BytesIO(daten), mode="r:bz2") as tar:
            tar.extractall(entpackt, filter="data")
    quelle = entpackt / "pyodide"
    lock = json.loads((quelle / "pyodide-lock.json").read_text())
    dateien = list(PYODIDE_KERN)
    for n in sorted(_abhaengigkeiten(lock, PLOT_PAKETE + EXPORT_PAKETE)):
        dateien.append(lock["packages"][n]["file_name"])
    (ziel / "pyodide").mkdir(parents=True)
    for d in dateien:
        shutil.copy2(quelle / d, ziel / "pyodide" / d)
    return sum((ziel / "pyodide" / d).stat().st_size for d in dateien)


def katex_kopieren(ziel: Path, cache: Path):
    url, sha = DOWNLOADS["katex"]
    daten = holen(url, sha, cache)
    with tarfile.open(fileobj=io.BytesIO(daten), mode="r:gz") as tar:
        for m in tar.getmembers():
            name = m.name.removeprefix("package/dist/")
            if m.isfile() and (name in ("katex.min.js", "katex.min.css") or
                               (name.startswith("fonts/") and name.endswith((".woff2", ".woff")))):
                pfad = ziel / "katex" / name
                pfad.parent.mkdir(parents=True, exist_ok=True)
                pfad.write_bytes(tar.extractfile(m).read())


def bauen(ziel: Path, cache: Path):
    if ziel.exists():
        shutil.rmtree(ziel)
    ziel.mkdir(parents=True)
    print("Web-Dateien …")
    for d in WEB_DATEIEN:
        # diagramme.js liegt im Paket mbrechner (gemeinsam mit der Desktop-App)
        quelle = PROJEKT / "mbrechner" / d if d == "diagramme.js" else HIER / d
        shutil.copy2(quelle, ziel / d)
    print("Python-Quellen …")
    pruef = hashlib.sha256()
    for d in PYTHON_DATEIEN:
        quelle = (HIER if d == "bruecke.py" else PROJEKT) / d
        (ziel / "py" / d).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(quelle, ziel / "py" / d)
        pruef.update(quelle.read_bytes())
    print("Pyodide …")
    groesse = pyodide_kopieren(ziel, cache)
    print("KaTeX …")
    katex_kopieren(ziel, cache)
    print("Export-Bibliotheken …")
    (ziel / "wheels").mkdir()
    for name, (url, sha) in WHEELS.items():
        (ziel / "wheels" / name).write_bytes(holen(url, sha, cache))
    konfig = {
        "version": pruef.hexdigest()[:12],
        "pyodide": PYODIDE_VERSION,
        "python": PYTHON_DATEIEN,
        "export_pakete": EXPORT_PAKETE,
        "wheels": list(WHEELS),
    }
    (ziel / "konfig.json").write_text(json.dumps(konfig, indent=2))
    gesamt = sum(p.stat().st_size for p in ziel.rglob("*") if p.is_file())
    print(f"Fertig: {ziel}  ({gesamt / 1e6:.1f} MB, davon Pyodide {groesse / 1e6:.1f} MB)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ziel", type=Path)
    ap.add_argument("--cache", type=Path, default=Path.home() / ".cache" / "mbrechner-web")
    a = ap.parse_args()
    bauen(a.ziel.resolve(), a.cache.resolve())
