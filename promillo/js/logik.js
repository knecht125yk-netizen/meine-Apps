/* Reine Logik von Promillo (ohne Firebase und ohne Oberfläche), damit sie mit Node getestet werden kann.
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


  /* ---------- Gruppe: verschwommene Formen, Erfolge, Rangliste, Urkunden ---------- */

  const tageZwischen = (a, b) => Math.round((parseIso(b) - parseIso(a)) / 86400000);
  const plusTage = (iso, n) => { const d = parseIso(iso); d.setDate(d.getDate() + n); return isoDatum(d); };
  const monatsEnde = (ym) => { const [j, m] = ym.split("-").map(Number); return isoDatum(new Date(j, m, 0, 12)); };
  const vormonat = (ym) => { const [j, m] = ym.split("-").map(Number); return m === 1 ? `${j - 1}-12` : `${j}-${zwei(m - 1)}`; };
  const monatName = (ym) => `${MONATE[Number(ym.slice(5)) - 1]} ${ym.slice(0, 4)}`;

  /** Werte relativ zum eigenen Höchstwert (0 … 1, auf 0,1 gerundet) – zeigt die Form, nicht die Anzahl */
  function form(werte) {
    const max = Math.max(0, ...werte);
    return werte.map((v) => (max ? Math.round((v / max) * 10) / 10 : 0));
  }

  /** Öffentliche, verschwommene Formen pro Jahr (für die Ansicht der anderen) */
  function profilFormen(eintraege, maxJahre = 5) {
    const r = {};
    const js = [...new Set(eintraege.map((e) => jahrVon(e.datum)))].sort((a, b) => b - a).slice(0, maxJahre);
    for (const j of js) {
      const st = statistik(eintraege, j, `${j}-12-31`);
      r[String(j)] = { m: form(st.proMonat), w: form(st.proWochentag) };
    }
    return r;
  }

  /** Die Tage der abgeschlossenen Jahre (vor dem Jahr von heuteIso) ohne Anlass: { "2025": ["01-06", …] } */
  function profilTage(eintraege, heuteIso, maxJahre = 25) {
    const r = {};
    const jetzt = jahrVon(heuteIso);
    const js = [...new Set(eintraege.map((e) => jahrVon(e.datum)))].filter((j) => j < jetzt).sort((a, b) => b - a).slice(0, maxJahre);
    for (const j of js) r[String(j)] = [...new Set(eintraege.filter((e) => jahrVon(e.datum) === j).map((e) => e.datum.slice(5)))].sort();
    return r;
  }

  /** Umkehrung: { "2025": ["01-06"] } → [{ datum: "2025-01-06", anlass: null }] */
  function tageZuEintraegen(tage) {
    return Object.entries(tage || {}).flatMap(([j, liste]) => (Array.isArray(liste) ? liste : [])
      .map((md) => `${j}-${md}`).filter(gueltigesIso).map((datum) => ({ datum, anlass: null })));
  }

  /** Längste Zeit am Stück ohne Eintrag im Zeitraum [von, bis] (in Tagen) */
  function laengstePause(eintraege, von, bis) {
    if (bis < von) return 0;
    const tage = [...new Set(eintraege.map((e) => e.datum))].filter((d) => d >= von && d <= bis).sort();
    if (!tage.length) return tageZwischen(von, bis) + 1;
    let max = tageZwischen(von, tage[0]);
    for (let i = 1; i < tage.length; i++) max = Math.max(max, tageZwischen(tage[i - 1], tage[i]) - 1);
    return Math.max(max, tageZwischen(tage[tage.length - 1], bis));
  }

  /** Tage seit dem letzten Eintrag (0 = heute eingetragen, null = noch nie) */
  function aktuellePause(eintraege, heuteIso) {
    const vorbei = eintraege.map((e) => e.datum).filter((d) => d <= heuteIso).sort();
    return vorbei.length ? tageZwischen(vorbei[vorbei.length - 1], heuteIso) : null;
  }

  const ERFOLGE = [
    { id: "erster", emoji: "✍️", titel: "Ehrlich angefangen", text: "Den ersten Tag eingetragen" },
    { id: "pause3", emoji: "🌱", titel: "Kurze Pause", text: "3 Tage am Stück ohne" },
    { id: "pause5", emoji: "🌿", titel: "Halbe Woche", text: "5 Tage am Stück ohne" },
    { id: "pause7", emoji: "🍀", titel: "Eine Woche Pause", text: "7 Tage am Stück ohne" },
    { id: "pause10", emoji: "🌳", titel: "Zehn Tage Pause", text: "10 Tage am Stück ohne" },
    { id: "pause14", emoji: "🏔️", titel: "Zwei Wochen Pause", text: "14 Tage am Stück ohne" },
    { id: "trockeneWoche", emoji: "💧", titel: "Saubere Woche", text: "Eine ganze Woche Mo–So ohne" },
    { id: "wochenendeFrei", emoji: "🛋️", titel: "Sofa-Wochenende", text: "Ein Wochenende Fr–So ohne" },
    { id: "ruhigerMonat", emoji: "😌", titel: "Ruhiger Monat", text: "Einen ganzen Monat mit höchstens 4 Tagen" },
  ];

  /** Persönliche Erfolge (nur Kennungen, keine Zahlen) */
  function erfolge(eintraege, heuteIso) {
    const tage = eintraege.map((e) => e.datum).filter((d) => d <= heuteIso).sort();
    if (!tage.length) return [];
    const r = ["erster"];
    const erster = tage[0], belegt = new Set(tage);
    // nur abgeschlossene Tage zählen (heute kann noch etwas dazukommen)
    const pause = laengstePause(tage.map((datum) => ({ datum })), erster, plusTage(heuteIso, -1));
    for (const n of [3, 5, 7, 10, 14]) if (pause >= n) r.push("pause" + n);
    // Kalenderwochen (Mo–So) und Wochenenden (Fr–So) nach dem ersten Eintrag, die schon vorbei sind
    let woche = false, wochenende = false;
    for (let mo = wochenStart(erster); plusTage(mo, 6) < heuteIso; mo = plusTage(mo, 7)) {
      const frei = (von, n) => { for (let i = 0; i < n; i++) if (belegt.has(plusTage(von, i))) return false; return true; };
      if (mo > erster && frei(mo, 7)) woche = true;
      const fr = plusTage(mo, 4);
      if (fr > erster && frei(fr, 3)) wochenende = true;
    }
    if (woche) r.push("trockeneWoche");
    if (wochenende) r.push("wochenendeFrei");
    // abgeschlossene Monate ab dem Monat nach dem ersten Eintrag
    const proMonat = new Map();
    for (const d of tage) proMonat.set(d.slice(0, 7), (proMonat.get(d.slice(0, 7)) || 0) + 1);
    for (let ym = vormonat(heuteIso.slice(0, 7)); ym > erster.slice(0, 7); ym = vormonat(ym)) {
      if ((proMonat.get(ym) || 0) <= 4) { r.push("ruhigerMonat"); break; }
    }
    return r;
  }

  /** Dichte Ränge: gleiche Werte → gleicher Platz, ohne Lücken (aufsteigend = wenigste zuerst) */
  function raenge(werte /* [{ uid, wert }] */) {
    const stufen = [...new Set(werte.map((w) => w.wert))].sort((a, b) => a - b);
    return werte.map((w) => ({ uid: w.uid, platz: stufen.indexOf(w.wert) + 1 }))
      .sort((a, b) => a.platz - b.platz || (a.uid < b.uid ? -1 : 1));
  }

  const URKUNDEN = {
    kamel: { emoji: "🐪", titel: "Kamel", text: "für die wenigsten alkoholreichen Tage" },
    party: { emoji: "👑", titel: "Partykönig/in", text: "für die meisten alkoholreichen Tage" },
    pause: { emoji: "🧘", titel: "Pausen-Profi", text: "für die längste Pause am Stück" },
    wochenende: { emoji: "🎉", titel: "Wochenend-Legende", text: "für den größten Wochenend-Anteil" },
    durchstarter: { emoji: "🚀", titel: "Durchstarter/in", text: "für die größte Verbesserung zum Vormonat" },
    serie: { emoji: "🔁", titel: "Serientäter/in", text: "für die meisten Tage am Stück" },
    ausreden: { emoji: "🎭", titel: "Ausreden-Künstler/in", text: "für die meisten verschiedenen Anlässe" },
    montag: { emoji: "🧟", titel: "Montagsmonster", text: "für die meisten Tage von Montag bis Donnerstag" },
    freitag: { emoji: "🍻", titel: "Freitags-Fan", text: "für die meisten Freitage" },
    spaet: { emoji: "🐌", titel: "Spätzünder/in", text: "für den spätesten ersten Tag" },
    frueh: { emoji: "⚡", titel: "Frühstarter/in", text: "für den frühesten ersten Tag" },
    absturz: { emoji: "📈", titel: "Absturz", text: "für das größte Plus zum Vormonat" },
    uhrwerk: { emoji: "🎯", titel: "Uhrwerk", text: "für fast genauso viele Tage wie im Vormonat" },
    ehrlich: { emoji: "✍️", titel: "Ehrlichkeits-Award", text: "für die meisten Tage noch am selben Tag eingetragen" },
  };
  const urkundeTitel = (u) => `${URKUNDEN[u.id].titel} ${u.art === "jahr" ? "des Jahres" : "des Monats"}`;
  const periodeName = (u) => (u.art === "jahr" ? u.periode : monatName(u.periode));

  /** Wer zählt im Zeitraum mit: schon Einträge bis zum Ende oder vor Beginn angemeldet */
  function nimmtTeil(p, von, bis) {
    return p.eintraege.some((e) => e.datum <= bis) || (p.angelegt && p.angelegt <= von);
  }

  function laengsteSerie(tage /* sortierte, eindeutige ISO-Daten */) {
    let max = 0, n = 0;
    for (let i = 0; i < tage.length; i++) {
      n = i > 0 && plusTage(tage[i - 1], 1) === tage[i] ? n + 1 : 1;
      max = Math.max(max, n);
    }
    return max;
  }

  function zeitraumWerte(personen, von, bis) {
    return personen.filter((p) => nimmtTeil(p, von, bis)).map((p) => {
      const tage = p.eintraege.filter((e) => e.datum >= von && e.datum <= bis).sort((a, b) => (a.datum < b.datum ? -1 : 1));
      const wt = tage.map((e) => parseIso(e.datum).getDay());
      const we = wt.filter((d) => [0, 5, 6].includes(d)).length;
      const mitZeit = tage.filter((e) => e.erstellt !== undefined);
      return {
        uid: p.uid, anzahl: tage.length, wochenende: tage.length ? we / tage.length : 0, pause: laengstePause(tage, von, bis),
        serie: laengsteSerie(tage.map((e) => e.datum)),
        anlaesse: new Set(tage.map((e) => String(e.anlass || "").trim().toLowerCase()).filter(Boolean)).size,
        montag: wt.filter((d) => d >= 1 && d <= 4).length,
        freitag: wt.filter((d) => d === 5).length,
        ersterTag: tage.length ? tageZwischen(von, tage[0].datum) : null,
        ehrlich: mitZeit.length ? mitZeit.filter((e) => e.erstellt === e.datum).length / mitZeit.length : 0,
        mitZeit: mitZeit.length,
      };
    });
  }

  function besten(werte, feld, richtung) {
    if (!werte.length) return [];
    const ziel = richtung > 0 ? Math.max(...werte.map((w) => w[feld])) : Math.min(...werte.map((w) => w[feld]));
    return werte.filter((w) => w[feld] === ziel).map((w) => w.uid).sort();
  }

  function urkundenFuer(personen, art, periode, von, bis, vorher) {
    const w = zeitraumWerte(personen, von, bis);
    if (w.length < 2) return [];
    const r = [];
    const alleGleich = (feld) => new Set(w.map((x) => x[feld])).size === 1;
    const neu = (id, uids) => uids.length && uids.length < w.length && r.push({ id, art, periode, uids });
    if (!alleGleich("anzahl")) {
      neu("kamel", besten(w, "anzahl", -1));
      neu("party", besten(w, "anzahl", 1));
    }
    if (!alleGleich("pause")) neu("pause", besten(w, "pause", 1));
    const we = w.filter((x) => x.anzahl >= 3 && x.wochenende >= 0.5);
    if (we.length) neu("wochenende", besten(we, "wochenende", 1));
    const mind = (feld, n) => w.filter((x) => x[feld] >= n);
    const serie = mind("serie", 2);
    if (serie.length) neu("serie", besten(serie, "serie", 1));
    const ausreden = mind("anlaesse", 3);
    if (ausreden.length) neu("ausreden", besten(ausreden, "anlaesse", 1));
    const montag = mind("montag", 2);
    if (montag.length) neu("montag", besten(montag, "montag", 1));
    const freitag = mind("freitag", 2);
    if (freitag.length) neu("freitag", besten(freitag, "freitag", 1));
    const mitTag = w.filter((x) => x.ersterTag !== null);
    if (mitTag.length >= 2 && new Set(mitTag.map((x) => x.ersterTag)).size > 1) {
      neu("frueh", besten(mitTag, "ersterTag", -1));
      neu("spaet", besten(mitTag, "ersterTag", 1));
    }
    const ehrlich = w.filter((x) => x.mitZeit >= 2 && x.ehrlich > 0);
    if (ehrlich.length) neu("ehrlich", besten(ehrlich, "ehrlich", 1));
    if (vorher) {
      const alt = new Map(zeitraumWerte(personen, vorher.von, vorher.bis).map((x) => [x.uid, x.anzahl]));
      const diff = w.filter((x) => alt.has(x.uid)).map((x) => ({ uid: x.uid, d: alt.get(x.uid) - x.anzahl, alt: alt.get(x.uid), neu: x.anzahl }));
      const besser = diff.filter((x) => x.d >= 2);
      if (besser.length) neu("durchstarter", besten(besser, "d", 1));
      const schlechter = diff.filter((x) => x.d <= -2).map((x) => ({ uid: x.uid, plus: -x.d }));
      if (schlechter.length) neu("absturz", besten(schlechter, "plus", 1));
      const gleich = diff.filter((x) => x.alt >= 2 && Math.abs(x.d) <= 1).map((x) => ({ uid: x.uid, abw: Math.abs(x.d) }));
      if (gleich.length) neu("uhrwerk", besten(gleich, "abw", -1));
    }
    return r;
  }

  /**
   * Auswertung für die ganze Gruppe (rechnet der Admin, veröffentlicht werden nur Plätze und Urkunden).
   * personen: [{ uid, angelegt: "JJJJ-MM-TT" | null, eintraege }]
   */
  function auswertung(personen, heuteIso, maxMonate = 12, maxJahre = 3) {
    const monat = heuteIso.slice(0, 7), vm = vormonat(monat), jahr = heuteIso.slice(0, 4);
    const rangliste = (periode, von, bis) => ({
      periode, plaetze: raenge(zeitraumWerte(personen, von, bis).map((x) => ({ uid: x.uid, wert: x.anzahl }))),
    });
    const ranglisten = {
      monat: rangliste(monat, `${monat}-01`, heuteIso),
      vormonat: rangliste(vm, `${vm}-01`, monatsEnde(vm)),
      jahr: rangliste(jahr, `${jahr}-01-01`, heuteIso),
      vorjahr: rangliste(String(Number(jahr) - 1), `${Number(jahr) - 1}-01-01`, `${Number(jahr) - 1}-12-31`),
    };

    const anfaenge = personen.flatMap((p) => [p.angelegt, ...p.eintraege.map((e) => e.datum)]).filter(Boolean).sort();
    const urkunden = [];
    if (anfaenge.length) {
      const start = anfaenge[0].slice(0, 7);
      for (let ym = vm, n = 0; ym >= start && n < maxMonate; ym = vormonat(ym), n++) {
        const vor = vormonat(ym);
        urkunden.push(...urkundenFuer(personen, "monat", ym, `${ym}-01`, monatsEnde(ym), { von: `${vor}-01`, bis: monatsEnde(vor) }));
      }
      for (let j = Number(jahr) - 1, n = 0; String(j) >= start.slice(0, 4) && n < maxJahre; j--, n++) {
        urkunden.push(...urkundenFuer(personen, "jahr", String(j), `${j}-01-01`, `${j}-12-31`, null));
      }
    }
    // Vorschau: wer im laufenden Monat gerade vorne liegt (ohne Vergleiche mit dem Vormonat, der Monat ist ja noch nicht fertig)
    const vorschau = urkundenFuer(personen, "monat", monat, `${monat}-01`, heuteIso, null);
    return { ranglisten, urkunden, vorschau };
  }

  /** Text oder Zahl oder Date aus einer Excel-Zelle → "JJJJ-MM-TT" oder null */
  function zelleZuIso(v, date1904 = false) {
    if (v == null || v === "") return null;
    if (v instanceof Date && !isNaN(v)) {
      // Datumszellen kommen als Mitternacht (lokal oder UTC); +12 h landet in beiden Fällen auf dem richtigen Tag
      return isoDatum(new Date(v.getTime() + 12 * 3600000));
    }
    if (typeof v === "number" && v > 20000 && v < 80000) return excelSerialZuIso(date1904 ? v + 1462 : v);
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

  /** Jahreszahl in einem Blattnamen oder Titel („2024“, „alkoholreiche Tage 2024“) */
  function jahrImText(t) {
    const m = String(t == null ? "" : t).match(/(?:^|\D)((?:19|20)\d{2})(?!\d)/);
    return m ? Number(m[1]) : null;
  }

  /**
   * Mehrere Blätter importieren. Gehört ein Blatt erkennbar zu einem Jahr (Blattname oder Titelzeile wie
   * „alkoholreiche Tage 2024“), zählt dieses Jahr: In Excel getippte Daten ohne Jahreszahl („6.1.“) bekommen
   * nämlich das Jahr, in dem sie eingetippt wurden – so landen Tage sonst im falschen Jahr.
   * blaetter: [{ name, zeilen }]; Ergebnis: { eintraege, uebersprungen, korrigiert, proJahr }
   */
  function importBlaetter(blaetter, optionen = {}) {
    const tage = new Map();
    let uebersprungen = 0, korrigiert = 0;
    for (const b of blaetter) {
      let jahr = jahrImText(b.name);
      for (const zeile of b.zeilen || []) {
        if (!zeile || zeile.length === 0) continue;
        let iso = zelleZuIso(zeile[0], optionen.date1904);
        if (!iso) {
          // Titel-/Zwischenzeile mit Jahreszahl (nur Text in Spalte A) legt das Jahr für die folgenden Zeilen fest
          if (typeof zeile[0] === "string" && jahrImText(zeile[0])) jahr = jahrImText(zeile[0]);
          if (zeile[0] != null && zeile[0] !== "") uebersprungen++;
          continue;
        }
        if (jahr && Number(iso.slice(0, 4)) !== jahr) {
          const neu = `${jahr}${iso.slice(4)}`;
          if (gueltigesIso(neu)) { iso = neu; korrigiert++; }
        }
        tage.set(iso, { datum: iso, anlass: anlassBereinigen(zeile[2]) });
      }
    }
    const eintraege = [...tage.values()].sort((a, b) => (a.datum < b.datum ? -1 : 1));
    const proJahr = {};
    for (const e of eintraege) proJahr[e.datum.slice(0, 4)] = (proJahr[e.datum.slice(0, 4)] || 0) + 1;
    return { eintraege, uebersprungen, korrigiert, proJahr };
  }

  /** Ø pro Woche und pro Monat: abgeschlossene Jahre wie in der Vorlage (÷ 52, ÷ 12), das laufende Jahr bezogen auf die bisherige Zeit */
  function schnitte(eintraege, jahr, heuteIso) {
    const st = statistik(eintraege, jahr, heuteIso);
    const heuteJahr = jahrVon(heuteIso);
    if (jahr !== heuteJahr) return { gesamt: st.gesamt, woche: st.gesamt / 52, monat: st.gesamt / 12 };
    const tage = tagImJahr(heuteIso), tageJahr = tagImJahr(`${jahr}-12-31`);
    // Mindestens eine Woche bzw. einen Monat als Teiler – sonst stünde am 1. Januar nach einem Tag „Ø 7 pro Woche“
    return { gesamt: st.gesamt, woche: st.gesamt / Math.max(1, tage / 7), monat: st.gesamt / Math.max(1, tage / (tageJahr / 12)) };
  }

  return {
    WOCHENTAGE, MONATE, ANLASS_MAX,
    isoDatum, gueltigesIso, parseIso, wochentag, deDatum, jahrVon, wochenStart, tagImJahr,
    jahre, imJahr, statistik, stand, anlassBereinigen, anlassVorschlaege,
    excelSerial, excelSerialZuIso, blattName, zelleZuIso, importZeilen, jahrImText, importBlaetter, schnitte,
    plusTage, monatName, vormonat, form, profilFormen, profilTage, tageZuEintraegen, laengstePause, aktuellePause,
    ERFOLGE, erfolge, raenge, URKUNDEN, urkundeTitel, periodeName, auswertung,
  };
});
