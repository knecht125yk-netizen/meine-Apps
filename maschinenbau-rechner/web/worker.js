// Rechenkern im Hintergrund: Pyodide (Python im Browser) mit der Rechenlogik der Desktop-App.
// Kommunikation mit app.js über Nachrichten {id, typ, ...}.
import { loadPyodide } from "./pyodide/pyodide.mjs";

let py = null;
let bruecke = null;
let konfig = null;
let plotBereit = null;   // Promise: matplotlib geladen (erst bei Bedarf)
let exportBereit = null; // Promise: reportlab + python-docx geladen

const status = (text, phase) => postMessage({ typ: "status", text, phase });

async function start() {
  konfig = await (await fetch("./konfig.json", { cache: "no-cache" })).json();
  status("Rechenkern wird geladen …", "kern");
  py = await loadPyodide({ indexURL: new URL("./pyodide/", import.meta.url).href });

  // Python-Quellen (mbrechner + Brücke) ins virtuelle Dateisystem schreiben
  status("Rechenlogik wird vorbereitet …", "kern");
  py.FS.mkdirTree("/home/pyodide/mbrechner");
  await Promise.all(konfig.python.map(async (pfad) => {
    const antwort = await fetch(`./py/${pfad}?v=${konfig.version}`);
    // Bilder (Logo für den Export) binär, Python-Quellen als Text
    const inhalt = pfad.endsWith(".png") ? new Uint8Array(await antwort.arrayBuffer()) : await antwort.text();
    py.FS.writeFile(`/home/pyodide/${pfad}`, inhalt);
  }));
  py.runPython("import sys; sys.path.insert(0, '/home/pyodide')");
  bruecke = py.pyimport("bruecke");
  postMessage({ typ: "bereit", meta: JSON.parse(bruecke.meta()) });
}

// matplotlib nur bei Bedarf laden (Export bzw. Diagramme ohne eigene Web-Darstellung)
function plotVorbereiten() {
  if (!plotBereit) {
    plotBereit = (async () => {
      await py.loadPackage(["matplotlib"], { messageCallback: () => {} });
      py.runPython("import mbrechner.darstellung");
    })();
    plotBereit.catch(() => { plotBereit = null; });
  }
  return plotBereit;
}

function exportVorbereiten() {
  if (!exportBereit) {
    exportBereit = (async () => {
      await plotVorbereiten();
      await py.loadPackage(konfig.export_pakete, { messageCallback: () => {} });
      const wheels = konfig.wheels.map((w) => new URL(`./wheels/${w}`, import.meta.url).href);
      await py.loadPackage(wheels, { messageCallback: () => {} });
    })();
    exportBereit.catch(() => { exportBereit = null; });
  }
  return exportBereit;
}

const gestartet = start().catch((e) => postMessage({ typ: "start_fehler", text: String(e && e.message || e) }));

onmessage = async ({ data: m }) => {
  await gestartet;
  try {
    if (m.typ === "rechne") {
      const daten = JSON.parse(bruecke.rechne(m.index, JSON.stringify(m.werte)));
      postMessage({ id: m.id, typ: "ergebnis", daten });
    } else if (m.typ === "plot") {
      await plotVorbereiten();
      postMessage({ id: m.id, typ: "plot", svg: bruecke.plot_svg() });
    } else if (m.typ === "export") {
      await exportVorbereiten();
      // Anhänge ins virtuelle Dateisystem legen, Python liest sie dort
      const anhaenge = (m.anhaenge || []).map((a, i) => {
        const ort = `/tmp/anhang-${m.id}-${i}`;
        py.FS.writeFile(ort, new Uint8Array(a.bytes));
        return [a.name, ort];
      });
      const erg = bruecke.exportiere(m.art, m.projekt || "", m.teile ? JSON.stringify(m.teile) : "",
        m.bauteil || "", m.bearbeiter || "", JSON.stringify(anhaenge));
      const [name, daten] = erg.toJs();
      erg.destroy();
      const bytes = daten.toJs ? daten.toJs() : daten;
      postMessage({ id: m.id, typ: "datei", name, bytes }, [bytes.buffer]);
    }
  } catch (e) {
    postMessage({ id: m.id, typ: "fehler", text: String(e && e.message || e) });
  }
};
