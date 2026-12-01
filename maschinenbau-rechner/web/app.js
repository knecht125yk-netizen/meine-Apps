// Maschinenbau-Rechner – Web-Oberfläche.
// Die Rechnung selbst läuft in worker.js (Python/Pyodide), hier nur Darstellung und Eingaben.
"use strict";

const $ = (sel, el = document) => el.querySelector(sel);
const h = (tag, attrs = {}, ...kinder) => {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v === undefined || v === null || v === false) continue;
    if (k === "class") el.className = v;
    else if (k === "text") el.textContent = v;
    else if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
    else el.setAttribute(k, v === true ? "" : v);
  }
  for (const kind of kinder.flat()) if (kind !== null && kind !== undefined && kind !== false)
    el.append(kind instanceof Node ? kind : document.createTextNode(kind));
  return el;
};

// ---------------------------------------------------------------------------
// Speicher (nur Komfort: Projektname, letzte Seite, Eingaben – darf fehlen)
// ---------------------------------------------------------------------------
const speicher = {
  lesen(k, std) {
    try { const v = localStorage.getItem("mbr:" + k); return v === null ? std : JSON.parse(v); }
    catch { return std; }
  },
  schreiben(k, v) { try { localStorage.setItem("mbr:" + k, JSON.stringify(v)); } catch { /* egal */ } },
  loeschen(k) { try { localStorage.removeItem("mbr:" + k); } catch { /* egal */ } },
};

// ---------------------------------------------------------------------------
// Worker-Anbindung
// ---------------------------------------------------------------------------
const worker = new Worker("./worker.js", { type: "module" });
let naechsteId = 1;
const offen = new Map();
const rufe = (typ, daten = {}) => new Promise((ok, fehler) => {
  const id = naechsteId++;
  offen.set(id, { ok, fehler });
  worker.postMessage({ id, typ, ...daten });
});

let META = null;
let aktivesDiagramm = null;   // interaktives Diagramm der aktuellen Seite

worker.onmessage = ({ data: m }) => {
  if (m.id && offen.has(m.id)) {
    const { ok, fehler } = offen.get(m.id);
    offen.delete(m.id);
    if (m.typ === "fehler") fehler(new Error(m.text)); else ok(m);
    return;
  }
  if (m.typ === "status") $("#lade-text").textContent = m.text;
  else if (m.typ === "bereit") { META = m.meta; starten(); }
  else if (m.typ === "start_fehler") startFehler(m.text);
};
worker.onerror = (e) => startFehler(e.message || "Der Rechenkern konnte nicht gestartet werden.");

function startFehler(text) {
  $("#laden").classList.add("fehler");
  $("#lade-text").textContent = "Der Rechenkern konnte nicht geladen werden.";
  $("#lade-detail").textContent = "Bitte einen aktuellen Browser verwenden (Chrome, Edge, Firefox oder Safari) "
    + "und die Seite neu laden. Technische Meldung: " + text;
}

// ---------------------------------------------------------------------------
// Zahlen: Anzeige mit Komma, Eingabe mit Komma oder Punkt
// ---------------------------------------------------------------------------
const zahlText = (v, nk) => Number(v).toFixed(nk).replace(".", ",");
function zahlLesen(text) {
  let t = String(text).trim().replace(/\s/g, "");
  if (t.includes(",")) t = t.replace(/\./g, "").replace(",", ".");
  const v = Number(t);
  return t === "" || !Number.isFinite(v) ? null : v;
}
const SCHRITTE = 1000;
const zuPos = (z, v) => z.log
  ? Math.round(SCHRITTE * Math.log(Math.max(v, z.min) / z.min) / Math.log(z.max / z.min))
  : Math.round(SCHRITTE * (v - z.min) / (z.max - z.min));
function vonPos(z, p) {
  let v = z.log ? z.min * (z.max / z.min) ** (p / SCHRITTE) : z.min + (z.max - z.min) * p / SCHRITTE;
  if (Math.abs(v) >= 10) {   // auf "schöne" Werte runden (wie Desktop)
    const e = Math.floor(Math.log10(Math.abs(v)));
    const f = 10 ** (e - 2);
    v = Math.round(v / f) * f;
  }
  const f = 10 ** z.nachkomma;
  return Math.min(z.max, Math.max(z.min, Math.round(v * f) / f));
}

// ---------------------------------------------------------------------------
// Seitenstruktur
// ---------------------------------------------------------------------------
const slug = (t) => t.toLowerCase().replace(/ä/g, "ae").replace(/ö/g, "oe").replace(/ü/g, "ue")
  .replace(/ß/g, "ss").replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
const WERKSTOFF_SEITE = { titel: "Werkstofftabelle", gruppe: "Querschnitte & Werkstoffe", tabelle: true };

let aktuell = null;          // {index, seite, werte, felder}
const zustaende = {};        // Eingabewerte je Seite (bleiben beim Wechseln erhalten)

// Werkseinstellung = im Programm hinterlegte Werte
function werkWerte(seite) {
  const w = {};
  for (const p of seite.params) {
    if (p.typ === "zahl") w[p.key] = p.std;
    else if (p.typ === "auswahl") w[p.key] = p.std;
    else if (p.typ === "werkstoff") w[p.key] = p.std;
    else if (p.typ === "profil") {
      const masse = {};
      for (const name of p.nur) masse[name] = Object.fromEntries(META.masse[name].map((m) => [m.key, m.std]));
      w[p.key] = { profil: p.std, alle: masse };
    }
  }
  return w;
}

// Gültige Werte aus „quelle“ übernehmen, sonst „basis“ (wie mbrechner/einstellungen.py)
function pruefen(seite, quelle, basis) {
  const w = JSON.parse(JSON.stringify(basis || werkWerte(seite)));
  if (!quelle || typeof quelle !== "object") return w;
  const istZahl = (v) => typeof v === "number" && Number.isFinite(v);
  for (const p of seite.params) {
    const v = quelle[p.key];
    if (v === undefined || v === null) continue;
    if (p.typ === "zahl" && istZahl(v) && v >= p.min && v <= p.max) w[p.key] = v;
    else if (p.typ === "auswahl" && p.optionen.includes(v)) w[p.key] = v;
    else if (p.typ === "werkstoff" && META.werkstoffe.some((x) => x.name === v)) w[p.key] = v;
    else if (p.typ === "profil" && typeof v === "object" && p.nur.includes(v.profil)) {
      w[p.key].profil = v.profil;
      for (const name of p.nur) {
        const masse = (v.alle || {})[name] || {};
        for (const m of META.masse[name]) {
          const x = masse[m.key];
          if (istZahl(x) && x >= m.min && x <= m.max) w[p.key].alle[name][m.key] = x;
        }
      }
    }
  }
  return w;
}

const eigenerStandard = (seite) => speicher.lesen("standard:" + slug(seite.titel), null);
const standardWerte = (seite) => pruefen(seite, eigenerStandard(seite));

function werteLaden(index, seite) {
  return pruefen(seite, speicher.lesen("werte:" + slug(seite.titel), null), standardWerte(seite));
}

function rohWerte() {
  const out = {};
  for (const p of aktuell.seite.params) {
    const v = aktuell.werte[p.key];
    out[p.key] = p.typ === "profil" ? { profil: v.profil, masse: v.alle[v.profil] } : v;
  }
  return out;
}

// ---------------------------------------------------------------------------
// Navigation
// ---------------------------------------------------------------------------
function navigationBauen() {
  const nav = $("#navigation");
  nav.replaceChildren();
  const alle = [...META.seiten.map((s, i) => ({ ...s, index: i })), WERKSTOFF_SEITE];
  let gruppe = null;
  let liste = null;
  for (const s of alle) {
    if (s.gruppe !== gruppe) {
      gruppe = s.gruppe;
      liste = h("ul");
      nav.append(h("div", { class: "nav-gruppe" }, h("p", { text: gruppe }), liste));
    }
    liste.append(h("li", {}, h("a", { href: "#/" + slug(s.titel), "data-slug": slug(s.titel), text: s.titel })));
  }
}

function route() {
  const s = decodeURIComponent(location.hash.replace(/^#\/?/, ""));
  const index = META.seiten.findIndex((x) => slug(x.titel) === s);
  document.body.classList.remove("menue-offen");
  for (const a of document.querySelectorAll("#navigation a"))
    a.classList.toggle("aktiv", a.dataset.slug === (index >= 0 ? s : slug(WERKSTOFF_SEITE.titel)) &&
      (index >= 0 || s === slug(WERKSTOFF_SEITE.titel)));
  if (s === slug(WERKSTOFF_SEITE.titel)) { werkstoffSeite(); speicher.schreiben("seite", s); return; }
  if (index < 0) {
    const letzte = speicher.lesen("seite", "");
    const ziel = META.seiten.some((x) => slug(x.titel) === letzte) || letzte === slug(WERKSTOFF_SEITE.titel)
      ? letzte : slug(META.seiten[0].titel);
    location.replace("#/" + ziel);
    return;
  }
  speicher.schreiben("seite", s);
  rechenSeite(index);
}

function kopf(seite, mitExport) {
  const k = h("header", { class: "seitenkopf" },
    h("div", {},
      h("p", { class: "gruppe", text: seite.gruppe }),
      h("h1", { text: seite.titel }),
      seite.beschreibung ? h("p", { class: "beschreibung", text: seite.beschreibung }) : null));
  if (mitExport) {
    k.append(h("div", { class: "aktionen" },
      h("button", { class: "knopf sekundaer", id: "export-docx", type: "button", onclick: () => exportieren("docx") }, "Word"),
      h("button", { class: "knopf", id: "export-pdf", type: "button", onclick: () => exportieren("pdf") }, "PDF")));
  }
  return k;
}

// ---------------------------------------------------------------------------
// Rechenseite
// ---------------------------------------------------------------------------
function rechenSeite(index) {
  const seite = META.seiten[index];
  if (!zustaende[index]) zustaende[index] = werteLaden(index, seite);
  diagrammEntfernen();
  aktuell = { index, seite, werte: zustaende[index], felder: {}, version: 0, ergebnis: null };
  document.title = `${seite.titel} – Maschinenbau-Rechner`;

  const form = h("form", { class: "formular", onsubmit: (e) => e.preventDefault() });
  for (const p of seite.params) {
    const feld = feldBauen(p);
    aktuell.felder[p.key] = feld;
    form.append(feld);
  }
  const inhalt = $("#inhalt");
  inhalt.replaceChildren(
    kopf(seite, true),
    h("div", { class: "raster" },
      h("section", { class: "karte eingaben" },
        h("div", { class: "karten-kopf" }, h("h2", { text: "Eingaben" }), h("span", { id: "std-info", class: "std-info" })),
        h("div", { class: "std-leiste" },
          h("button", { class: "knopf-klein", type: "button", onclick: alsStandard,
            title: "Die aktuellen Eingaben dieser Seite als eigenen Standard speichern. „Zurücksetzen“ stellt danach diese Werte wieder her." }, "★ Als Standard speichern"),
          h("button", { class: "knopf-klein", type: "button", onclick: zuruecksetzen,
            title: "Eingaben auf den Standard setzen (eigenen oder Werkseinstellung)" }, "Zurücksetzen"),
          h("button", { class: "knopf-klein", id: "werk", type: "button", onclick: werkseinstellung,
            title: "Eigenen Standard löschen und die im Programm hinterlegten Werte setzen" }, "Werkseinstellung")),
        form),
      h("div", { class: "spalte" },
        h("section", { class: "karte" }, h("h2", { text: "Ergebnis" }), h("div", { id: "ergebnis", "aria-live": "polite" })),
        h("section", { class: "karte" }, h("h2", { text: "Diagramm" }),
          h("div", { id: "diagramm" })))));
  inhalt.scrollTop = 0;
  window.scrollTo(0, 0);
  stdInfo();
  anfordern();
}

function feldBauen(p) {
  const id = "f-" + p.key;
  const w = aktuell.werte;
  if (p.typ === "zahl") return zahlFeld(p, id, () => w[p.key], (v) => { w[p.key] = v; geaendert(); });
  if (p.typ === "auswahl") {
    const sel = h("select", { id, onchange: (e) => { w[p.key] = e.target.value; geaendert(); } },
      p.optionen.map((o) => h("option", { value: o, text: o })));
    sel.value = w[p.key];
    return h("div", { class: "feld" }, h("label", { for: id, text: p.label }), sel);
  }
  if (p.typ === "werkstoff") {
    const info = h("p", { class: "feld-info" });
    const zeigen = () => {
      const x = META.werkstoffe.find((m) => m.name === w[p.key]);
      info.textContent = `E = ${x.E} · Re = ${x.Re} · Rm = ${x.Rm} N/mm²`;
    };
    const gruppen = {};
    for (const m of META.werkstoffe) (gruppen[m.gruppe] ||= []).push(m);
    const sel = h("select", { id, onchange: (e) => { w[p.key] = e.target.value; zeigen(); geaendert(); } },
      Object.entries(gruppen).map(([g, ms]) => h("optgroup", { label: g },
        ms.map((m) => h("option", { value: m.name, text: m.name })))));
    sel.value = w[p.key];
    zeigen();
    return h("div", { class: "feld" }, h("label", { for: id, text: p.label }), sel, info);
  }
  if (p.typ === "profil") {
    const v = w[p.key];
    const masse = h("div", { class: "unterfelder" });
    const zeigen = () => {
      masse.replaceChildren(...META.masse[v.profil].map((m) => zahlFeld(
        { key: m.key, label: m.label, einheit: "mm", min: m.min, max: m.max, nachkomma: 1, log: m.min > 0 },
        `${id}-${m.key}`, () => v.alle[v.profil][m.key], (x) => { v.alle[v.profil][m.key] = x; geaendert(); })));
    };
    const sel = h("select", { id, onchange: (e) => { v.profil = e.target.value; zeigen(); geaendert(); } },
      p.nur.map((o) => h("option", { value: o, text: o })));
    sel.value = v.profil;
    zeigen();
    return h("div", { class: "feld" }, h("label", { for: id, text: p.label }), sel, masse);
  }
  return h("div");
}

function zahlFeld(z, id, lesen, schreiben) {
  const eingabe = h("input", { id, type: "text", inputmode: "decimal", autocomplete: "off", spellcheck: "false" });
  const regler = h("input", { type: "range", min: 0, max: SCHRITTE, step: 1, tabindex: "-1", "aria-label": z.label });
  const fehler = h("p", { class: "feld-fehler" });
  const zeigen = (v) => {
    eingabe.value = zahlText(v, z.nachkomma);
    regler.value = zuPos(z, v);
    regler.style.setProperty("--anteil", (regler.value / SCHRITTE * 100) + "%");
  };
  zeigen(lesen());
  regler.addEventListener("input", () => {
    const v = vonPos(z, Number(regler.value));
    eingabe.value = zahlText(v, z.nachkomma);
    regler.style.setProperty("--anteil", (regler.value / SCHRITTE * 100) + "%");
    eingabe.classList.remove("ungueltig");
    fehler.textContent = "";
    schreiben(v);
  });
  const uebernehmen = (endgueltig) => {
    const v = zahlLesen(eingabe.value);
    if (v === null || v < z.min || v > z.max) {
      eingabe.classList.add("ungueltig");
      fehler.textContent = `Bitte einen Wert zwischen ${zahlText(z.min, z.nachkomma)} und ${zahlText(z.max, z.nachkomma)} eingeben.`;
      if (endgueltig) { zeigen(lesen()); eingabe.classList.remove("ungueltig"); fehler.textContent = ""; }
      return;
    }
    eingabe.classList.remove("ungueltig");
    fehler.textContent = "";
    regler.value = zuPos(z, v);
    regler.style.setProperty("--anteil", (regler.value / SCHRITTE * 100) + "%");
    if (endgueltig) eingabe.value = zahlText(v, z.nachkomma);
    if (v !== lesen()) schreiben(v);
  };
  eingabe.addEventListener("input", () => uebernehmen(false));
  eingabe.addEventListener("change", () => uebernehmen(true));
  eingabe.addEventListener("keydown", (e) => {
    if (e.key !== "ArrowUp" && e.key !== "ArrowDown") return;
    e.preventDefault();
    const schritt = (10 ** -z.nachkomma) * (e.shiftKey ? 10 : 1) * (e.key === "ArrowUp" ? 1 : -1);
    const v = Math.min(z.max, Math.max(z.min, Math.round((lesen() + schritt) * 10 ** z.nachkomma) / 10 ** z.nachkomma));
    zeigen(v);
    schreiben(v);
  });
  return h("div", { class: "feld" },
    h("div", { class: "feld-kopf" },
      h("label", { for: id, text: z.label }),
      h("div", { class: "zahl" }, eingabe, z.einheit ? h("span", { class: "einheit", text: z.einheit }) : null)),
    regler, fehler);
}

// ---------------------------------------------------------------------------
// Rechnen (immer nur eine Anfrage gleichzeitig, Zwischenstände werden übersprungen)
// ---------------------------------------------------------------------------
let beschaeftigt = false;
let nochmal = false;
let speichernTimer = 0;

function geaendert() {
  clearTimeout(speichernTimer);
  const { seite, werte } = aktuell;
  speichernTimer = setTimeout(() => speicher.schreiben("werte:" + slug(seite.titel), werte), 400);
  anfordern();
}

async function anfordern() {
  if (beschaeftigt) { nochmal = true; return; }
  beschaeftigt = true;
  nochmal = false;
  const seite = aktuell;
  ++seite.version;
  try {
    const { daten } = await rufe("rechne", { index: seite.index, werte: rohWerte() });
    if (seite === aktuell) {
      seite.ergebnis = daten;
      ergebnisZeigen(daten);
      diagrammZeigen(daten);
    }
  } catch (e) {
    if (seite === aktuell) ergebnisZeigen({ ok: false, fehler: e.message, sichtbar: {} });
  } finally {
    beschaeftigt = false;
    if (nochmal) anfordern();
  }
}

function diagrammEntfernen() {
  if (aktivesDiagramm) aktivesDiagramm.zerstoeren();
  aktivesDiagramm = null;
}

// Klick im Diagramm (z. B. Baugröße wählen) → Eingabe übernehmen
function diagrammAktion(a) {
  if (!aktuell || a.typ !== "auswahl") return;
  const p = aktuell.seite.params.find((x) => x.key === a.key);
  if (!p || !p.optionen.includes(a.wert)) return;
  aktuell.werte[a.key] = a.wert;
  const sel = $("#f-" + a.key);
  if (sel) sel.value = a.wert;
  geaendert();
}

function diagrammZeigen(d) {
  const box = $("#diagramm");
  if (!box) return;
  if (!d.ok || !d.plot) {
    diagrammEntfernen();
    box.replaceChildren(h("p", { class: "leer", text: d.ok ? "Kein Diagramm für diese Rechnung." : "–" }));
    return;
  }
  if (Diagramme.kann(d.plot.typ)) {
    if (!aktivesDiagramm) aktivesDiagramm = Diagramme.erstellen(box, diagrammAktion);
    aktivesDiagramm.setzen(d.plot);
    return;
  }
  diagrammEntfernen();   // Rückfall: statisches Diagramm aus matplotlib
  matplotlibDiagramm();
}

let plotLaeuft = false;
let plotWartet = false;
async function matplotlibDiagramm() {
  if (plotLaeuft) { plotWartet = true; return; }
  plotLaeuft = true;
  plotWartet = false;
  const seite = aktuell;
  const version = seite.version;
  $("#diagramm").replaceChildren(h("p", { class: "leer lade-klein", text: "Diagramm wird geladen …" }));
  try {
    const { svg } = await rufe("plot");
    if (seite === aktuell && version === seite.version && svg) {
      const box = $("#diagramm");
      box.innerHTML = svg;
      const el = box.querySelector("svg");
      if (el) { el.removeAttribute("width"); el.removeAttribute("height"); el.setAttribute("role", "img"); }
    }
  } catch (e) {
    if (seite === aktuell) $("#diagramm").replaceChildren(h("p", { class: "leer", text: "Diagramm nicht verfügbar: " + e.message }));
  } finally {
    plotLaeuft = false;
    if (plotWartet) matplotlibDiagramm();
  }
}

// ---------------------------------------------------------------------------
// Ergebnisdarstellung
// ---------------------------------------------------------------------------
function formel(latex) {
  const el = h("span", { class: "formel" });
  try {
    katex.render(latex.replace(/\\frac/g, "\\dfrac"), el, { throwOnError: false, strict: "ignore" });
  } catch { el.textContent = latex; }
  return el;
}

function ergebnisZeigen(d) {
  // Felder ein-/ausblenden
  for (const [key, an] of Object.entries(d.sichtbar || {})) {
    const f = aktuell.felder[key];
    if (f) f.hidden = !an;
  }
  const box = $("#ergebnis");
  const exportKnoepfe = ["#export-pdf", "#export-docx"].map((s) => $(s)).filter(Boolean);
  exportKnoepfe.forEach((b) => { b.disabled = !d.ok; });
  if (!d.ok) {
    box.replaceChildren(h("div", { class: "meldung fehler" }, h("strong", { text: "Eingabe prüfen" }), h("p", { text: d.fehler })));
    diagrammZeigen(d);
    return;
  }
  const teile = [];
  if (d.nachweise.length) {
    const nOk = d.nachweise.filter((n) => n.erfuellt).length;
    teile.push(h("div", { class: "status " + (d.alle_erfuellt ? "ok" : "nok") },
      h("span", { class: "status-icon", "aria-hidden": "true", text: d.alle_erfuellt ? "✓" : "!" }),
      h("strong", { text: d.alle_erfuellt ? "Alle Nachweise erfüllt" : "Nachweis nicht erfüllt" }),
      h("span", { class: "status-zahl", text: `${nOk} von ${d.nachweise.length}` })));
    teile.push(h("div", { class: "nachweise" }, d.nachweise.map((n) =>
      h("article", { class: "nachweis " + (n.erfuellt ? "ok" : "nok") },
        h("div", { class: "nachweis-kopf" },
          h("h3", { text: n.beschreibung }),
          h("span", { class: "abzeichen", text: n.erfuellt ? "OK" : "nicht OK" })),
        h("div", { class: "nachweis-wert" },
          h("span", { class: "gross", text: n.vorhanden }),
          h("span", { class: "klein", text: `erforderlich ≥ ${n.erforderlich}` })),
        formel(n.formel),
        n.eingesetzt ? h("p", { class: "eingesetzt", text: n.eingesetzt }) : null))));
  }
  teile.push(h("h3", { class: "abschnitt", text: "Rechenweg" }));
  teile.push(h("ol", { class: "schritte" }, d.schritte.map((s) =>
    h("li", {},
      h("div", { class: "schritt-text" },
        h("p", { class: "schritt-titel", text: s.beschreibung }),
        formel(s.formel),
        s.eingesetzt ? h("p", { class: "eingesetzt", text: s.eingesetzt }) : null),
      h("span", { class: "wert", text: s.ergebnis })))));
  if (d.tabelle) {
    const t = d.tabelle;
    teile.push(h("h3", { class: "abschnitt", text: t.titel }));
    teile.push(h("div", { class: "uebersicht-scroll" }, h("table", { class: "uebersicht" },
      h("thead", {}, h("tr", {}, t.spalten.map((x) => h("th", { scope: "col", text: x })))),
      h("tbody", {}, t.zeilen.map((z, i) => h("tr", { class: i === t.markiert ? "markiert" : null },
        z.map((x) => h("td", { text: x }))))))));
  }
  if (d.hinweise.length) {
    teile.push(h("h3", { class: "abschnitt", text: "Hinweise" }));
    teile.push(h("ul", { class: "hinweise" }, d.hinweise.map((x) => h("li", { text: x }))));
  }
  box.replaceChildren(...teile);
}

// ---------------------------------------------------------------------------
// Export, Zurücksetzen
// ---------------------------------------------------------------------------
async function exportieren(art) {
  const knopf = $(art === "pdf" ? "#export-pdf" : "#export-docx");
  if (!knopf || knopf.disabled) return;
  const alt = knopf.textContent;
  knopf.disabled = true;
  knopf.classList.add("laedt");
  knopf.textContent = "Wird erstellt …";
  try {
    const { name, bytes } = await rufe("export", { art, projekt: $("#projekt").value.trim() });
    const typ = art === "pdf" ? "application/pdf"
      : "application/vnd.openxmlformats-officedocument.wordprocessingml.document";
    const url = URL.createObjectURL(new Blob([bytes], { type: typ }));
    // Umlaute ersetzen – manche Browser verwerfen sonst den Dateinamen
    const dateiname = name.replace(/Ø/g, "D").replace(/ä/g, "ae").replace(/ö/g, "oe").replace(/ü/g, "ue").replace(/Ä/g, "Ae")
      .replace(/Ö/g, "Oe").replace(/Ü/g, "Ue").replace(/ß/g, "ss").replace(/[^\w.\-]+/g, "_");
    const a = h("a", { href: url, download: dateiname });
    document.body.append(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 30000);
    hinweis(`${dateiname} wurde heruntergeladen.`);
  } catch (e) {
    hinweis("Export fehlgeschlagen: " + e.message, true);
  } finally {
    knopf.classList.remove("laedt");
    knopf.textContent = alt;
    knopf.disabled = !(aktuell && aktuell.ergebnis && aktuell.ergebnis.ok);
  }
}

function stdInfo() {
  const eigen = !!eigenerStandard(aktuell.seite);
  $("#std-info").textContent = eigen ? "★ Eigener Standard" : "";
  $("#werk").hidden = !eigen;
}

function alsStandard() {
  const { seite, werte } = aktuell;
  speicher.schreiben("standard:" + slug(seite.titel), werte);
  stdInfo();
  hinweis(`Eingaben für „${seite.titel}“ als eigener Standard gespeichert.`);
}

function zuruecksetzen() {
  const { index, seite } = aktuell;
  zustaende[index] = standardWerte(seite);
  speicher.schreiben("werte:" + slug(seite.titel), zustaende[index]);
  rechenSeite(index);
  hinweis(eigenerStandard(seite) ? "Eingaben auf den eigenen Standard gesetzt." : "Eingaben auf die Werkseinstellung gesetzt.");
}

function werkseinstellung() {
  const { seite } = aktuell;
  if (!confirm(`Eigenen Standard für „${seite.titel}“ löschen und die Werkseinstellung setzen?`)) return;
  speicher.loeschen("standard:" + slug(seite.titel));
  zuruecksetzen();
}

// ---------------------------------------------------------------------------
// Einstellungen sichern / laden (gleiches Format wie die Desktop-App)
// ---------------------------------------------------------------------------
const FORMAT = "maschinenbau-rechner-einstellungen";

function einstellungenSichern() {
  const daten = { format: FORMAT, version: 1, projekt: $("#projekt").value, seiten: {} };
  META.seiten.forEach((seite, i) => {
    const sl = slug(seite.titel), eintrag = {};
    const werte = zustaende[i] || speicher.lesen("werte:" + sl, null);
    const std = eigenerStandard(seite);
    if (werte) eintrag.werte = werte;
    if (std) eintrag.standard = std;
    if (werte || std) daten.seiten[sl] = eintrag;
  });
  const url = URL.createObjectURL(new Blob([JSON.stringify(daten, null, 1)], { type: "application/json" }));
  const a = h("a", { href: url, download: "maschinenbau-rechner-einstellungen.json" });
  document.body.append(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 30000);
  hinweis("Einstellungen wurden als Datei gesichert.");
}

async function einstellungenLaden(datei) {
  let daten;
  try { daten = JSON.parse(await datei.text()); } catch { daten = null; }
  if (!daten || daten.format !== FORMAT) { hinweis("Das ist keine Einstellungsdatei des Maschinenbau-Rechners.", true); return; }
  let anzahl = 0;
  META.seiten.forEach((seite, i) => {
    const eintrag = (daten.seiten || {})[slug(seite.titel)];
    if (!eintrag || typeof eintrag !== "object") return;
    const sl = slug(seite.titel);
    if (eintrag.standard && typeof eintrag.standard === "object") speicher.schreiben("standard:" + sl, pruefen(seite, eintrag.standard));
    if (eintrag.werte && typeof eintrag.werte === "object") speicher.schreiben("werte:" + sl, pruefen(seite, eintrag.werte, standardWerte(seite)));
    delete zustaende[i];
    anzahl++;
  });
  if (typeof daten.projekt === "string") { $("#projekt").value = daten.projekt.slice(0, 200); speicher.schreiben("projekt", $("#projekt").value); }
  route();
  hinweis(`Einstellungen für ${anzahl} Seiten geladen.`);
}

let hinweisTimer = 0;
function hinweis(text, fehler = false) {
  const el = $("#toast");
  el.textContent = text;
  el.className = "toast sichtbar" + (fehler ? " fehler" : "");
  clearTimeout(hinweisTimer);
  hinweisTimer = setTimeout(() => { el.className = "toast"; }, 4000);
}

// ---------------------------------------------------------------------------
// Werkstofftabelle
// ---------------------------------------------------------------------------
function werkstoffSeite() {
  diagrammEntfernen();
  aktuell = null;
  document.title = "Werkstofftabelle – Maschinenbau-Rechner";
  const spalten = [["name", "Werkstoff"], ["gruppe", "Gruppe"], ["E", "E [N/mm²]"], ["G", "G [N/mm²]"],
    ["Re", "Re / Rp0,2 [N/mm²]"], ["Rm", "Rm [N/mm²]"], ["nu", "ν"], ["dichte", "ρ [g/cm³]"],
    ["tetmajer", "Tetmajer"], ["bemerkung", "Bemerkung"]];
  $("#inhalt").replaceChildren(
    kopf({ ...WERKSTOFF_SEITE, beschreibung: "Typische Mindestwerte für Nenndicken ≤ 16 mm. Für verbindliche "
      + "Auslegungen Normen bzw. Datenblätter verwenden. G = E / (2·(1+ν))." }, false),
    h("section", { class: "karte tabelle-karte" },
      h("div", { class: "tabelle-scroll" },
        h("table", { class: "tabelle" },
          h("thead", {}, h("tr", {}, spalten.map(([, t]) => h("th", { scope: "col", text: t })))),
          h("tbody", {}, META.werkstoffe.map((w) => h("tr", {}, spalten.map(([k], i) =>
            i === 0 ? h("th", { scope: "row", text: w[k] }) : h("td", { text: w[k] })))))))));
  window.scrollTo(0, 0);
}

// ---------------------------------------------------------------------------
// Start
// ---------------------------------------------------------------------------
function starten() {
  navigationBauen();
  const projekt = $("#projekt");
  projekt.value = speicher.lesen("projekt", "");
  projekt.addEventListener("input", () => speicher.schreiben("projekt", projekt.value));
  $("#sichern").addEventListener("click", einstellungenSichern);
  $("#laden-knopf").addEventListener("click", () => $("#laden-datei").click());
  $("#laden-datei").addEventListener("change", (e) => { const f = e.target.files[0]; e.target.value = ""; if (f) einstellungenLaden(f); });
  $("#menue").addEventListener("click", () => document.body.classList.toggle("menue-offen"));
  $("#abdeckung").addEventListener("click", () => document.body.classList.remove("menue-offen"));
  window.addEventListener("hashchange", route);
  route();
  $("#laden").classList.add("weg");
  setTimeout(() => $("#laden").remove(), 400);
}
