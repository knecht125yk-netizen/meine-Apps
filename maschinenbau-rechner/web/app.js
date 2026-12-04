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

let aktuell = null;
const sitzung = {};          // Zustand nur für diese Sitzung (z. B. Rechenweg aufgeklappt)          // {index, seite, werte, felder}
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
  nav.replaceChildren(h("ul", { class: "nav-start" }, h("li", {}, h("a", { href: "#/start", "data-slug": "start" },
    h("span", { "aria-hidden": "true", text: "⌂ " }), "Startseite"))));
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
    for (const a of document.querySelectorAll("#navigation a")) a.classList.toggle("aktiv", a.dataset.slug === "start");
    if (s !== "start") history.replaceState(null, "", "#/start");
    startseite();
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
  aktuell = { index, seite, werte: zustaende[index], felder: {}, version: 0, ergebnis: null,
    rechenwegOffen: !!sitzung[seite.slug + ":rechenweg"] };
  const zuletzt = speicher.lesen("zuletzt", []).filter((x) => x !== seite.slug);
  speicher.schreiben("zuletzt", [seite.slug, ...zuletzt].slice(0, 5));
  document.title = `${seite.titel} – ${META.name}`;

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

// Feldname, bei Abkürzungen mit Info-Symbol und Erklärung beim Überfahren
function beschriftung(id, p) {
  const l = h("label", { for: id, text: p.label });
  if (p.hilfe) l.append(" ", h("span", { class: "info", tabindex: "0", "data-hilfe": p.hilfe, "aria-label": p.hilfe, text: "i" }));
  return l;
}

// Auswahl als Reiter (Gruppen) und Kacheln mit Bild – z. B. Lagerung und Lastfall
function bildAuswahl(p, id) {
  const w = aktuell.werte;
  const gruppen = p.gruppen || [["", p.optionen]];
  const gruppeVon = (o) => (gruppen.find(([, os]) => os.includes(o)) || gruppen[0])[0];
  let gruppe = gruppeVon(w[p.key]);
  const reiter = h("div", { class: "bild-reiter", role: "tablist", "aria-label": p.label });
  const kacheln = h("div", { class: "bild-kacheln", role: "radiogroup", "aria-label": p.label });
  const symbolCache = bildAuswahl.cache || (bildAuswahl.cache = {});
  const zeigen = () => {
    reiter.replaceChildren(...(gruppen.length > 1 ? gruppen.map(([g, os]) => {
      const b = h("button", { type: "button", class: "chip" + (g === gruppe ? " aktiv" : ""), role: "tab",
        "aria-selected": String(g === gruppe), text: g });
      b.addEventListener("click", () => {
        if (g === gruppe) return;
        gruppe = g;
        if (!os.includes(w[p.key])) { w[p.key] = os[0]; geaendert(); }
        zeigen();
      });
      return b;
    }) : []));
    const os = (gruppen.find(([g]) => g === gruppe) || gruppen[0])[1];
    kacheln.replaceChildren(...os.map((o) => {
      const b = p.bilder[o] || { text: o };
      const k = h("button", { type: "button", class: "kachel" + (o === w[p.key] ? " aktiv" : ""), role: "radio",
        "aria-checked": String(o === w[p.key]), title: b.hilfe || b.text });
      if (b.symbol && typeof Diagramme !== "undefined") {
        const sch = JSON.stringify(b.symbol);
        const bild = h("span", { class: "kachel-bild" });
        bild.innerHTML = symbolCache[sch] || (symbolCache[sch] = Diagramme.symbolSvg(b.symbol));
        k.append(bild);
      }
      if (b.titel) k.append(h("strong", { class: "kachel-titel", text: b.titel }));
      k.append(h("span", { class: "kachel-text", text: b.text }));
      k.addEventListener("click", () => {
        if (w[p.key] === o) return;
        w[p.key] = o;
        zeigen();
        geaendert();
      });
      return k;
    }));
  };
  zeigen();
  const f = h("div", { class: "feld bild-feld", id }, h("span", { class: "feld-titel", text: p.label }), reiter, kacheln);
  f.aktualisieren = () => { gruppe = gruppeVon(w[p.key]); zeigen(); };
  return f;
}

function feldBauen(p) {
  const id = "f-" + p.key;
  const w = aktuell.werte;
  if (p.typ === "zahl") return zahlFeld(p, id, () => w[p.key], (v) => { w[p.key] = v; geaendert(); });
  if (p.typ === "auswahl" && p.bilder) return bildAuswahl(p, id);
  if (p.typ === "auswahl") {
    const sel = h("select", { id, onchange: (e) => { w[p.key] = e.target.value; geaendert(); } },
      p.gruppen ? p.gruppen.map(([g, os]) => h("optgroup", { label: g }, os.map((o) => h("option", { value: o, text: o }))))
        : p.optionen.map((o) => h("option", { value: o, text: o })));
    sel.value = w[p.key];
    return h("div", { class: "feld" }, beschriftung(id, p), sel);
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
    return h("div", { class: "feld" }, beschriftung(id, p), sel, info);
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
    return h("div", { class: "feld" }, beschriftung(id, p), sel, masse);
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
  const feld = h("div", { class: "feld" },
    h("div", { class: "feld-kopf" },
      beschriftung(id, z),
      h("div", { class: "zahl" }, eingabe, h("span", { class: "einheit", text: z.einheit || "" }))),
    regler, fehler);
  feld._zeigen = (v) => { zeigen(v); eingabe.classList.remove("ungueltig"); fehler.textContent = ""; };
  return feld;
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

// Klick im Diagramm (z. B. Baugröße wählen, Lastposition setzen) → Eingabe übernehmen
function diagrammAktion(a) {
  if (!aktuell) return;
  if (a.typ === "werte") {
    for (const [key, v] of Object.entries(a.werte || {})) {
      const p = aktuell.seite.params.find((x) => x.key === key && x.typ === "zahl");
      if (!p) continue;
      const wert = Math.min(p.max, Math.max(p.min, v));
      aktuell.werte[key] = wert;
      const f = aktuell.felder[key];
      if (f && f._zeigen) f._zeigen(wert);
    }
    geaendert();
    return;
  }
  if (a.typ !== "auswahl") return;
  const p = aktuell.seite.params.find((x) => x.key === a.key);
  if (!p || !p.optionen.includes(a.wert)) return;
  aktuell.werte[a.key] = a.wert;
  const sel = $("#f-" + a.key);
  if (sel && sel.aktualisieren) sel.aktualisieren();
  else if (sel) sel.value = a.wert;
  geaendert();
}

function diagrammZeigen(d) {
  const box = $("#diagramm");
  if (!box) return;
  const karte = box.closest("section");
  if (karte) karte.hidden = d.ok && !d.plot;   // Seiten ohne Diagramm (z. B. Umrechnung): Karte ausblenden
  if (!d.ok || !d.plot) {
    diagrammEntfernen();
    box.replaceChildren(h("p", { class: "leer", text: "–" }));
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
// Formel darstellen; jedes Formelzeichen trägt data-z und wird beim Überfahren erklärt
function formel(f) {
  const el = h("span", { class: "formel" });
  const latex = typeof f === "string" ? f : (f.markiert || f.formel);
  try {
    katex.render(latex.replace(/\\frac/g, "\\dfrac"), el, {
      throwOnError: false, strict: "ignore", trust: (c) => c.command === "\\htmlData" });
    if (f.legende) {
      el._legende = f.legende;
      for (const z of el.querySelectorAll("[data-z]")) z.classList.add("zeichen");
    }
  } catch { el.textContent = typeof f === "string" ? f : f.formel; }
  return el;
}

// Auswahlfelder mit abhängigen Einträgen (z. B. Baugrößen der gewählten Baureihe) aktualisieren
function optionenAnpassen(d) {
  let geaendertWert = false;
  for (const [key, liste] of Object.entries(d.optionen || {})) {
    const sel = $("#f-" + key);
    if (!sel || !liste.length) continue;
    const alt = [...sel.options].map((o) => o.value);
    if (alt.join("|") !== liste.join("|")) sel.replaceChildren(...liste.map((o) => h("option", { value: o, text: o })));
    let wert = aktuell.werte[key];
    if (!liste.includes(wert)) {   // nächstgelegene Baugröße wählen
      const zahl = (t) => parseFloat(String(t).replace(/[^0-9.,]/g, " ").trim().split(/\s+/)[0].replace(",", "."));
      const ziel = zahl(wert);
      wert = Number.isFinite(ziel) ? liste.reduce((b, o) => Math.abs(zahl(o) - ziel) < Math.abs(zahl(b) - ziel) ? o : b, liste[0]) : liste[0];
      aktuell.werte[key] = wert;
      geaendertWert = true;
    }
    sel.value = wert;
  }
  return geaendertWert;
}

// Bezeichnungen/Einheiten, die von anderen Eingaben abhängen (z. B. Maße je Form)
function beschriftungenAnpassen(d) {
  for (const [key, b] of Object.entries(d.beschriftungen || {})) {
    const f = aktuell.felder[key];
    if (!f) continue;
    const l = f.querySelector("label");
    if (l && l.firstChild && l.firstChild.nodeType === 3 && l.firstChild.nodeValue !== b.label) l.firstChild.nodeValue = b.label;
    const e = f.querySelector(".einheit");
    if (e && e.textContent !== b.einheit) e.textContent = b.einheit;
  }
}

function ergebnisZeigen(d) {
  beschriftungenAnpassen(d);
  if (optionenAnpassen(d)) { geaendert(); }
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
        formel(n),
        n.eingesetzt ? h("p", { class: "eingesetzt", text: n.eingesetzt }) : null))));
  }
  if (d.kennwerte && d.kennwerte.length) {
    teile.unshift(h("div", { class: "kennwerte" }, d.kennwerte.map(([k, v]) =>
      h("div", { class: "kennwert" }, h("span", { text: k }), h("strong", { text: v })))));
  }
  const liste = h("ol", { class: "schritte" }, d.schritte.map((s) =>
    h("li", {},
      h("div", { class: "schritt-text" },
        h("p", { class: "schritt-titel", text: s.beschreibung }),
        formel(s),
        s.eingesetzt ? h("p", { class: "eingesetzt", text: s.eingesetzt }) : null),
      h("span", { class: "wert", text: s.ergebnis }))));
  if (d.rechenweg_zu) {
    const det = h("details", { class: "rechenweg" },
      h("summary", {}, h("span", { text: "Rechenweg" }), h("small", { text: `${d.schritte.length} Schritte – zum Aufklappen klicken` })),
      liste);
    det.open = aktuell.rechenwegOffen;
    det.addEventListener("toggle", () => { aktuell.rechenwegOffen = det.open; sitzung[aktuell.seite.slug + ":rechenweg"] = det.open; });
    teile.push(det);
  } else {
    teile.push(h("h3", { class: "abschnitt", text: "Rechenweg" }), liste);
  }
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
// Angaben für den Export (Projekt, Bauteil, Bearbeiter) – werden gemerkt
const ANGABEN = [["projekt", "Projekt"], ["bauteil", "Bauteil / Position"], ["bearbeiter", "Bearbeiter"]];
function angabenLesen() {
  const a = speicher.lesen("angaben", null) || { projekt: speicher.lesen("projekt", "") };
  return Object.fromEntries(ANGABEN.map(([k]) => [k, typeof a[k] === "string" ? a[k] : ""]));
}
const BILD = /\.(png|jpe?g|gif|bmp|webp|tiff?)$/i;
const groesseText = (n) => n < 1024 * 1024 ? `${Math.max(1, Math.round(n / 1024))} KB` : `${(n / 1024 / 1024).toFixed(1).replace(".", ",")} MB`;

// Export-Dialog: Angaben, Anhänge und Auswahl der Inhalte. Liefert {angaben, teile, anhaenge} oder null.
function exportDialog(art) {
  const d = aktuell.ergebnis, sl = aktuell.seite.slug;
  const gespeichert = speicher.lesen("export:" + sl, null);
  const tip = $("#tip");
  if (tip) tip.classList.remove("sichtbar");
  const anhaenge = sitzung[sl + ":anhaenge"] ||= [];   // bleiben für diese Seite bis zum Neuladen
  return new Promise((fertig) => {
    const angaben = angabenLesen();
    const felder = ANGABEN.map(([k, t]) => {
      const e = h("input", { type: "text", id: "ex-" + k, maxlength: "200", autocomplete: "off", value: angaben[k] });
      e.value = angaben[k];
      return [k, e, h("div", { class: "export-feld" }, h("label", { for: "ex-" + k }, t, " ", h("small", { text: "(optional)" })), e)];
    });
    const liste = h("ul", { class: "anhang-liste" });
    const zeigen = () => {
      liste.replaceChildren(...anhaenge.map((a, i) => h("li", {},
        h("span", { class: "anhang-symbol", "aria-hidden": "true", text: BILD.test(a.name) ? "🖼" : /\.pdf$/i.test(a.name) ? "📄" : "📎" }),
        h("span", { class: "anhang-name", text: a.name }), h("small", { text: groesseText(a.bytes.byteLength) }),
        h("button", { class: "anhang-weg", type: "button", "aria-label": `${a.name} entfernen`, title: "Entfernen",
          onclick: () => { anhaenge.splice(i, 1); zeigen(); } }, "×"))));
      liste.hidden = !anhaenge.length;
    };
    const datei = h("input", { type: "file", multiple: true, hidden: true });
    datei.addEventListener("change", async () => {
      for (const f of datei.files) {
        if (f.size > 25 * 1024 * 1024) { hinweis(`„${f.name}“ ist größer als 25 MB und wurde nicht hinzugefügt.`, true); continue; }
        anhaenge.push({ name: f.name, bytes: await f.arrayBuffer() });
      }
      datei.value = "";
      zeigen();
    });
    zeigen();
    const boxen = d.teile.map(([k, t]) => {
      const c = h("input", { type: "checkbox", value: k });
      c.checked = gespeichert ? gespeichert.includes(k) : true;
      return h("label", { class: "export-teil" }, c, h("span", { text: t }));
    });
    const dlg = h("dialog", { class: "export-dialog", "aria-labelledby": "export-titel" });
    const schliessen = (wert) => { dlg.close(); dlg.remove(); fertig(wert); };
    const los = h("button", { class: "knopf", type: "button" }, `${art === "pdf" ? "PDF" : "Word"} erstellen`);
    const pruefen = () => { los.disabled = !boxen.some((b) => b.firstChild.checked); };
    boxen.forEach((b) => b.firstChild.addEventListener("change", pruefen));
    los.addEventListener("click", () => {
      const teile = boxen.filter((b) => b.firstChild.checked).map((b) => b.firstChild.value);
      const werte = Object.fromEntries(felder.map(([k, e]) => [k, e.value.trim()]));
      speicher.schreiben("export:" + sl, teile);
      speicher.schreiben("angaben", werte);
      schliessen({ teile, angaben: werte, anhaenge: anhaenge.map((a) => ({ name: a.name, bytes: a.bytes.slice(0) })) });
    });
    dlg.append(
      h("h2", { id: "export-titel", text: `${art === "pdf" ? "PDF" : "Word"} exportieren` }),
      h("h3", { class: "export-abschnitt", text: "Angaben" }),
      h("div", { class: "export-felder" }, felder.map((f) => f[2])),
      h("h3", { class: "export-abschnitt", text: "Bilder & Dateien" }),
      h("p", { class: "beschreibung", text: art === "pdf"
        ? "Bilder werden im Bericht eingefügt, PDF-Dateien hinten angehängt, andere Dateien in das PDF eingebettet."
        : "Bilder werden im Bericht eingefügt. Andere Dateien werden nur aufgelistet (Word kann sie nicht einbetten – dafür den PDF-Export verwenden)." }),
      liste,
      h("button", { class: "knopf-klein", type: "button", onclick: () => datei.click() }, "+ Bilder oder Dateien hinzufügen"),
      datei,
      h("h3", { class: "export-abschnitt", text: "Inhalte" }),
      h("div", { class: "export-teile" }, boxen),
      h("div", { class: "export-knoepfe" },
        h("button", { class: "knopf-klein", type: "button", onclick: () => { boxen.forEach((b) => { b.firstChild.checked = true; }); pruefen(); } }, "Alle"),
        h("button", { class: "knopf-klein", type: "button", onclick: () => { boxen.forEach((b) => { b.firstChild.checked = false; }); pruefen(); } }, "Keine"),
        h("span", { class: "abstand" }),
        h("button", { class: "knopf sekundaer", type: "button", onclick: () => schliessen(null) }, "Abbrechen"),
        los));
    dlg.addEventListener("cancel", (e) => { e.preventDefault(); schliessen(null); });
    document.body.append(dlg);
    pruefen();
    dlg.showModal();
    felder[0][1].focus();
  });
}

async function exportieren(art) {
  const knopf = $(art === "pdf" ? "#export-pdf" : "#export-docx");
  if (!knopf || knopf.disabled || !aktuell.ergebnis) return;
  const wahl = await exportDialog(art);
  if (!wahl) return;
  const alt = knopf.textContent;
  knopf.disabled = true;
  knopf.classList.add("laedt");
  knopf.textContent = "Wird erstellt …";
  try {
    const { name, bytes } = await rufe("export", { art, teile: wahl.teile, ...wahl.angaben, anhaenge: wahl.anhaenge });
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
  const daten = { format: FORMAT, version: 1, ...angabenLesen(), seiten: {} };
  META.seiten.forEach((seite, i) => {
    const sl = slug(seite.titel), eintrag = {};
    const werte = zustaende[i] || speicher.lesen("werte:" + sl, null);
    const std = eigenerStandard(seite);
    if (werte) eintrag.werte = werte;
    if (std) eintrag.standard = std;
    if (werte || std) daten.seiten[sl] = eintrag;
  });
  const url = URL.createObjectURL(new Blob([JSON.stringify(daten, null, 1)], { type: "application/json" }));
  const a = h("a", { href: url, download: "engineeringcenter-einstellungen.json" });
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
  const angaben = angabenLesen();
  for (const [k] of ANGABEN) if (typeof daten[k] === "string") angaben[k] = daten[k].slice(0, 200);
  speicher.schreiben("angaben", angaben);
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
// Startseite
// ---------------------------------------------------------------------------
const GRUPPEN_SYMBOL = {   // einfache Liniensymbole (24×24)
  "Grundbeanspruchungen": "M3 12h18M6 9l-3 3 3 3M18 9l3 3-3 3M8 6v12M16 6v12",
  "Festigkeit & Stabilität": "M12 3l8 4v5c0 5-3.5 8-8 9-4.5-1-8-4-8-9V7l8-4zM9 12l2 2 4-4",
  "Maschinenelemente": "M12 8a4 4 0 100 8 4 4 0 000-8zM12 2v3M12 19v3M2 12h3M19 12h3M4.9 4.9l2.1 2.1M17 17l2.1 2.1M4.9 19.1L7 17M17 7l2.1-2.1",
  "Fluidtechnik": "M2 9h13v6H2zM15 11h7M15 13h7M5 9v6M18 7v10",
  "Hilfsmittel": "M4 7h13l-3-3M20 17H7l3 3",
  "Statik": "M3 6h18M6 6v4M18 6v4M4 14l2-4 2 4zM16 14l2-4 2 4zM2 18h20M12 2v4",
  "Geometrie": "M4 20L12 4l8 16zM15 9a3 3 0 106 0 3 3 0 00-6 0",
  "Antriebstechnik": "M3 9h6v6H3zM9 12h4M13 7a5 5 0 110 10 5 5 0 010-10zM18 12a5 5 0 01-.5 2.2",
  "Werkstatt": "M14.7 6.3a4 4 0 00-5.4 5.4L3 18l3 3 6.3-6.3a4 4 0 005.4-5.4l-2.6 2.6-2.3-.6-.6-2.3z",
  "Querschnitte & Werkstoffe": "M5 4h14M5 20h14M12 4v16M8 4v2M16 4v2M8 18v2M16 18v2",
};
const symbol = (gruppe) => {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("viewBox", "0 0 24 24"); svg.setAttribute("aria-hidden", "true");
  const p = document.createElementNS("http://www.w3.org/2000/svg", "path");
  p.setAttribute("d", GRUPPEN_SYMBOL[gruppe] || GRUPPEN_SYMBOL.Hilfsmittel);
  svg.append(p);
  return svg;
};

function startseite() {
  diagrammEntfernen();
  aktuell = null;
  document.title = META.name;
  const gruppen = {};
  for (const s of [...META.seiten, { ...WERKSTOFF_SEITE, slug: slug(WERKSTOFF_SEITE.titel) }])
    (gruppen[s.gruppe] ||= []).push(s);
  const zuletzt = speicher.lesen("zuletzt", []).map((sl) => META.seiten.find((x) => x.slug === sl)).filter(Boolean);
  $("#inhalt").replaceChildren(...[
    h("section", { class: "start-kopf" },
      h("img", { src: "icon.svg", alt: "", width: 56, height: 56 }),
      h("div", {},
        h("h1", { text: META.name }),
        h("p", { class: "beschreibung", text: "Festigkeit, Statik, Maschinenelemente, Antriebs- und Fluidtechnik, Werkstatt und Geometrie mit vollständigem "
          + "Rechenweg, interaktiven Diagrammen und Export als PDF oder Word." }))),
    zuletzt.length ? h("div", { class: "zuletzt" }, h("span", { text: "Zuletzt verwendet:" }),
      zuletzt.map((s) => h("a", { class: "chip", href: "#/" + s.slug, text: s.titel }))) : null,
    h("div", { class: "kategorien" }, Object.entries(gruppen).map(([g, liste]) =>
      h("section", { class: "kategorie" },
        h("div", { class: "kategorie-kopf" }, h("span", { class: "kategorie-symbol" }, symbol(g)),
          h("div", {}, h("h2", { text: g }), h("p", { text: `${liste.length} ${liste.length === 1 ? "Bereich" : "Bereiche"}` }))),
        h("ul", {}, liste.map((s) => h("li", {}, h("a", { href: "#/" + s.slug },
          h("strong", { text: s.titel }), s.beschreibung ? h("span", { text: s.beschreibung }) : null))))))),
    h("footer", { class: "start-fuss" }, h("span", { text: META.name }), h("span", { text: META.copyright }))].filter(Boolean));
  window.scrollTo(0, 0);
}

// ---------------------------------------------------------------------------
// Erklärungen beim Überfahren (Formelzeichen und Abkürzungen)
// ---------------------------------------------------------------------------
function tooltipEinrichten() {
  const tip = h("div", { id: "tip", class: "tip", role: "tooltip" });
  document.body.append(tip);
  let aktivEl = null;
  const zeigen = (el, inhalt) => {
    aktivEl = el;
    tip.replaceChildren(...inhalt);
    tip.classList.add("sichtbar");
    const r = el.getBoundingClientRect(), t = tip.getBoundingClientRect();
    let x = r.left + r.width / 2 - t.width / 2, y = r.top - t.height - 8;
    if (y < 8) y = r.bottom + 8;
    x = Math.max(8, Math.min(x, innerWidth - t.width - 8));
    tip.style.left = x + "px";
    tip.style.top = y + "px";
  };
  const verstecken = () => { aktivEl = null; tip.classList.remove("sichtbar"); };
  const inhaltFuer = (el) => {
    if (el.dataset.hilfe) return [h("span", { text: el.dataset.hilfe })];
    const f = el.closest(".formel");
    const e = f && f._legende && f._legende[el.dataset.z];
    if (!e) return null;
    const [basis, index, text] = e;
    return [h("strong", { class: "tip-zeichen" }, basis, index ? h("sub", { text: index }) : null), h("span", { text: text })];
  };
  const ziel = (e) => e.target.closest && e.target.closest(".zeichen, .info");
  document.addEventListener("mouseover", (e) => {
    const el = ziel(e);
    if (!el || el === aktivEl) return;
    const inhalt = inhaltFuer(el);
    if (inhalt) zeigen(el, inhalt);
  });
  document.addEventListener("mouseout", (e) => { const el = ziel(e); if (el && !el.contains(e.relatedTarget)) verstecken(); });
  document.addEventListener("focusin", (e) => { const el = ziel(e); const i = el && inhaltFuer(el); if (i) zeigen(el, i); });
  document.addEventListener("focusout", verstecken);
  // Touch: Antippen zeigt die Erklärung, Antippen woanders schließt sie
  document.addEventListener("click", (e) => {
    const el = ziel(e);
    if (el) { const i = inhaltFuer(el); if (i) { e.preventDefault(); zeigen(el, i); } }
    else if (aktivEl) verstecken();
  });
  addEventListener("scroll", verstecken, { passive: true });
}

// ---------------------------------------------------------------------------
// Werkstofftabelle
// ---------------------------------------------------------------------------
function werkstoffSeite() {
  diagrammEntfernen();
  aktuell = null;
  document.title = `Werkstofftabelle – ${META.name}`;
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
  document.title = META.name;
  for (const el of document.querySelectorAll("[data-name]")) el.textContent = META.name;
  for (const el of document.querySelectorAll("[data-copyright]")) el.textContent = META.copyright;
  tooltipEinrichten();
  navigationBauen();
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
