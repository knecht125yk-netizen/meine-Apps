/* Reine Logik der Trinkliste (ohne Firebase und ohne Oberfläche), damit sie mit Node getestet werden kann.
 * Aufbau wie die Excel-Vorlage „alkoholreiche Tage“: ein Eintrag pro Tag mit Datum, Wochentag und Anlass. */
(function (root, factory) {
  const L = factory();
  if (typeof module === "object" && module.exports) module.exports = L;
  else root.Logik = L;
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  const WOCHENTAGE_JS = ["Sonntag", "Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag"];
  const WOCHENTAGE = ["Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"];
  const MONATE = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August",
    "September", "Oktober", "November", "Dezember"];
  const ANLASS_MAX = 200;

  const zwei = (n) => String(n).padStart(2, "0");

  /** Datum (lokale Zeit) → "JJJJ-MM-TT" */
  function isoDatum(d) {
    return `${d.getFullYear()}-${zwei(d.getMonth() + 1)}-${zwei(d.getDate())}`;
  }

  function gueltigesIso(s) {
    if (typeof s !== "string" || !/^\d{4}-\d{2}-\d{2}$/.test(s)) return false;
    const [j, m, t] = s.split("-").map(Number);
    const d = new Date(j, m - 1, t);
    return d.getFullYear() === j && d.getMonth() === m - 1 && d.getDate() === t;
  }

  /** "JJJJ-MM-TT" → Date (12 Uhr lokal, damit Zeitumstellungen nichts verschieben) */
  function parseIso(s) {
    const [j, m, t] = s.split("-").map(Number);
    return new Date(j, m - 1, t, 12);
  }

  const wochentag = (iso) => WOCHENTAGE_JS[parseIso(iso).getDay()];
  const deDatum = (iso) => { const [j, m, t] = iso.split("-"); return `${t}.${m}.${j}`; };
  const jahrVon = (iso) => Number(iso.slice(0, 4));

  /** Montag der Woche, in der das Datum liegt */
  function wochenStart(iso) {
    const d = parseIso(iso);
    d.setDate(d.getDate() - ((d.getDay() + 6) % 7));
    return isoDatum(d);
  }

  function tagImJahr(iso) {
    const d = parseIso(iso);
    return Math.round((d - new Date(d.getFullYear(), 0, 1, 12)) / 86400000) + 1;
  }

  /** Alle Jahre mit Einträgen (absteigend), das aktuelle Jahr ist immer dabei */
  function jahre(eintraege, heuteIso) {
    const s = new Set(eintraege.map((e) => jahrVon(e.datum)));
    s.add(jahrVon(heuteIso));
    return [...s].sort((a, b) => b - a);
  }

  /** Einträge eines Jahres, nach Datum sortiert (neueste zuerst) */
  function imJahr(eintraege, jahr) {
    return eintraege.filter((e) => jahrVon(e.datum) === jahr).sort((a, b) => (a.datum < b.datum ? 1 : -1));
  }

  /** Auswertung wie in der Excel-Vorlage: Tage pro Monat, pro Wochentag, Gesamt, Wochenschnitt */
  function statistik(eintraege, jahr, heuteIso) {
    const liste = eintraege.filter((e) => jahrVon(e.datum) === jahr);
    const proMonat = new Array(12).fill(0);
    const proWochentag = new Array(7).fill(0);   // Montag … Sonntag
    for (const e of liste) {
      const d = parseIso(e.datum);
      proMonat[d.getMonth()]++;
      proWochentag[(d.getDay() + 6) % 7]++;
    }
    const gesamt = liste.length;
    const heuteJahr = jahrVon(heuteIso);
    const tageImJahr = tagImJahr(`${jahr}-12-31`);
    let wochenBisher;
    if (jahr < heuteJahr) wochenBisher = tageImJahr / 7;
    else if (jahr === heuteJahr) wochenBisher = tagImJahr(heuteIso) / 7;
    else wochenBisher = 0;
    return {
      jahr, gesamt, proMonat, proWochentag,
      wochenschnittJahr: gesamt / 52,                                   // wie in der Vorlage: Gesamt / 52
      wochenschnittBisher: wochenBisher > 0 ? gesamt / wochenBisher : 0, // bezogen auf die bisher vergangenen Wochen
    };
  }

  /** Kurzer Stand einer Person für die Gruppenübersicht */
  function stand(eintraege, heuteIso) {
    const woche = wochenStart(heuteIso);
    const monat = heuteIso.slice(0, 7);
    const jahr = heuteIso.slice(0, 4);
    let letzter = null;
    const r = { heute: false, woche: 0, monat: 0, jahr: 0, letzter: null };
    for (const e of eintraege) {
      if (e.datum > heuteIso) continue;          // vorausgetragene Tage zählen erst, wenn sie da sind
      if (e.datum === heuteIso) r.heute = true;
      if (e.datum >= woche) r.woche++;
      if (e.datum.startsWith(monat)) r.monat++;
      if (e.datum.startsWith(jahr)) r.jahr++;
      if (!letzter || e.datum > letzter.datum) letzter = e;
    }
    r.letzter = letzter;
    return r;
  }

  function anlassBereinigen(text) {
    return String(text == null ? "" : text).replace(/\s+/g, " ").trim().slice(0, ANLASS_MAX);
  }

  /** Häufig verwendete Anlässe (für Vorschläge beim Eintragen) */
  function anlassVorschlaege(eintraege, max = 15) {
    const z = new Map();
    for (const e of eintraege) if (e.anlass) z.set(e.anlass, (z.get(e.anlass) || 0) + 1);
    return [...z.entries()].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0])).slice(0, max).map((x) => x[0]);
  }

  /* ---------- Excel ---------- */

  /** "JJJJ-MM-TT" → Excel-Seriennummer (Tage seit 30.12.1899) */
  function excelSerial(iso) {
    const [j, m, t] = iso.split("-").map(Number);
    return Math.round((Date.UTC(j, m - 1, t) - Date.UTC(1899, 11, 30)) / 86400000);
  }

  function excelSerialZuIso(n) {
    const d = new Date(Date.UTC(1899, 11, 30) + Math.round(n) * 86400000);
    return `${d.getUTCFullYear()}-${zwei(d.getUTCMonth() + 1)}-${zwei(d.getUTCDate())}`;
  }

  function blattName(name, vergeben) {
    let basis = String(name || "Blatt").replace(/[\\/?*[\]:]/g, " ").trim().slice(0, 31) || "Blatt";
    let n = basis, i = 2;
    while (vergeben && vergeben.has(n.toLowerCase())) { const z = ` (${i++})`; n = basis.slice(0, 31 - z.length) + z; }
    if (vergeben) vergeben.add(n.toLowerCase());
    return n;
  }

  /**
   * Inhalt eines Tabellenblatts im Aufbau der Vorlage (unabhängig von der Excel-Bibliothek):
   * zellen: { "A1": { v, t: "s"|"n", f?, z? } }, merges: ["A1:C1", …], cols: Spaltenbreiten
   * Die Formeln rechnen in Excel weiter, wenn man dort Zeilen ergänzt; v enthält die aktuellen Werte.
   */
  function excelBlatt(eintraege, jahr, titelZusatz, heuteIso) {
    const liste = eintraege.filter((e) => jahrVon(e.datum) === jahr).sort((a, b) => (a.datum < b.datum ? -1 : 1));
    const st = statistik(liste, jahr, heuteIso || `${jahr}-12-31`);
    const ende = Math.max(190, liste.length + 2);
    const A = `A3:A${ende}`, B = `B3:B${ende}`;
    const z = {};
    const s = (ref, v) => { z[ref] = { t: "s", v }; };
    const f = (ref, formel, v) => { z[ref] = { t: "n", f: formel, v }; };

    s("A1", `alkoholreiche Tage ${jahr}` + (titelZusatz ? ` – ${titelZusatz}` : ""));
    s("A2", "Datum"); s("B2", "Tag"); s("C2", "Anlass");
    liste.forEach((e, i) => {
      const r = i + 3;
      z[`A${r}`] = { t: "n", v: excelSerial(e.datum), z: "DD.MM.YYYY" };
      s(`B${r}`, wochentag(e.datum));
      if (e.anlass) s(`C${r}`, e.anlass);
    });

    s("E5", "Anzahl der Tage"); s("H5", "Wochentage"); s("K5", "Wochendurchschnitt (aufs Jahr gerechnet)");
    MONATE.forEach((m, i) => {
      s(`E${6 + i}`, m);
      // DATE(j;13;1) ist in Excel der 1.1. des Folgejahres, damit stimmt jeder Monat bis zum letzten Tag
      f(`F${6 + i}`, `COUNTIFS(${A},">="&DATE(${jahr},${i + 1},1),${A},"<"&DATE(${jahr},${i + 2},1))`, st.proMonat[i]);
    });
    WOCHENTAGE.forEach((w, i) => {
      s(`H${6 + i}`, w);
      f(`I${6 + i}`, `COUNTIF(${B},"${w}")`, st.proWochentag[i]);
    });
    s("E18", "Gesamt Tage");
    f("F18", `COUNT(${A})`, st.gesamt);
    z.K6 = { t: "n", f: "F18/52", v: st.wochenschnittJahr, z: "0.00" };

    return {
      zellen: z,
      bereich: `A1:K${ende}`,
      merges: ["A1:C1", "E5:F5", "H5:I5"],
      cols: [12, 12, 34, 3, 14, 8, 3, 12, 8, 3, 40],
    };
  }

  /** Text oder Zahl oder Date aus einer Excel-Zelle → "JJJJ-MM-TT" oder null */
  function zelleZuIso(v) {
    if (v == null || v === "") return null;
    if (v instanceof Date && !isNaN(v)) {
      // Datumszellen kommen als Mitternacht (lokal oder UTC); +12 h landet in beiden Fällen auf dem richtigen Tag
      return isoDatum(new Date(v.getTime() + 12 * 3600000));
    }
    if (typeof v === "number" && v > 20000 && v < 80000) return excelSerialZuIso(v);
    const t = String(v).trim();
    let m = t.match(/^(\d{1,2})\.(\d{1,2})\.(\d{2}|\d{4})$/);
    if (m) {
      const j = m[3].length === 2 ? 2000 + Number(m[3]) : Number(m[3]);
      const iso = `${j}-${zwei(m[2])}-${zwei(m[1])}`;
      return gueltigesIso(iso) ? iso : null;
    }
    m = t.match(/^(\d{4})-(\d{2})-(\d{2})/);
    if (m && gueltigesIso(m[0])) return m[0];
    return null;
  }

  /**
   * Zeilen aus einer Excel-Tabelle der Vorlage (Spalte A Datum, C Anlass) → Einträge.
   * Kopfzeilen und leere Zeilen werden übersprungen, doppelte Tage zusammengefasst (letzter gewinnt).
   */
  function importZeilen(zeilen) {
    const tage = new Map();
    let uebersprungen = 0;
    for (const zeile of zeilen) {
      if (!zeile || zeile.length === 0) continue;
      const iso = zelleZuIso(zeile[0]);
      if (!iso) { if (zeile[0] != null && zeile[0] !== "") uebersprungen++; continue; }
      tage.set(iso, { datum: iso, anlass: anlassBereinigen(zeile[2]) });
    }
    const eintraege = [...tage.values()].sort((a, b) => (a.datum < b.datum ? -1 : 1));
    return { eintraege, uebersprungen };
  }

  return {
    WOCHENTAGE, MONATE, ANLASS_MAX,
    isoDatum, gueltigesIso, parseIso, wochentag, deDatum, jahrVon, wochenStart, tagImJahr,
    jahre, imJahr, statistik, stand, anlassBereinigen, anlassVorschlaege,
    excelSerial, excelSerialZuIso, blattName, excelBlatt, zelleZuIso, importZeilen,
  };
});
