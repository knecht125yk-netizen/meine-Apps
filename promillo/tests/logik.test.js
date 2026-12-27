// Ausführen mit:  node --test tests/logik.test.js
const test = require("node:test");
const assert = require("node:assert/strict");
const L = require("../js/logik.js");

const E = (datum, anlass = "") => ({ datum, anlass });

test("Datum: Wochentag, deutsches Format, Gültigkeit", () => {
  assert.equal(L.wochentag("2026-12-23"), "Mittwoch");
  assert.equal(L.wochentag("2026-03-29"), "Sonntag");     // Tag der Zeitumstellung
  assert.equal(L.deDatum("2026-01-05"), "05.01.2026");
  assert.ok(L.gueltigesIso("2028-02-29"));
  assert.ok(!L.gueltigesIso("2026-02-29"));
  assert.ok(!L.gueltigesIso("2026-13-01"));
  assert.ok(!L.gueltigesIso("26-1-1"));
  assert.equal(L.wochenStart("2026-12-27"), "2026-12-21");  // Sonntag → Montag davor
  assert.equal(L.wochenStart("2026-12-21"), "2026-12-21");
  assert.equal(L.tagImJahr("2026-12-31"), 365);
  assert.equal(L.tagImJahr("2028-12-31"), 366);
});

test("Statistik wie in der Excel-Vorlage", () => {
  const liste = [E("2026-01-01"), E("2026-01-31"), E("2026-03-31"), E("2026-08-31"), E("2026-12-26"), E("2025-12-31")];
  const st = L.statistik(liste, 2026, "2026-12-31");
  assert.equal(st.gesamt, 5);
  // Monatsende zählt mit (in der Vorlage fehlten 31.03. und 31.08.)
  assert.deepEqual(st.proMonat, [2, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 1]);
  // 01.01.26 Do, 31.01. Sa, 31.03. Di, 31.08. Mo, 26.12. Sa
  assert.deepEqual(st.proWochentag, [1, 1, 0, 1, 0, 2, 0]);
  assert.equal(st.wochenschnittJahr, 5 / 52);
  assert.ok(Math.abs(st.wochenschnittBisher - 5 / (365 / 7)) < 1e-9);
  assert.equal(L.statistik(liste, 2026, "2026-01-07").wochenschnittBisher, 5);  // 7 Tage = 1 Woche
  assert.equal(L.statistik(liste, 2027, "2026-06-01").wochenschnittBisher, 0);
});

test("Stand für die Gruppenübersicht", () => {
  const liste = [E("2026-12-23", "Weihnachtsfeier"), E("2026-12-21"), E("2026-12-19"), E("2026-11-30"), E("2025-12-23"), E("2026-12-24")];
  const s = L.stand(liste, "2026-12-23");
  assert.equal(s.heute, true);
  assert.equal(s.woche, 2);   // Mo 21. und Mi 23. (24. liegt in der Zukunft)
  assert.equal(s.monat, 3);
  assert.equal(s.jahr, 4);
  assert.equal(s.letzter.anlass, "Weihnachtsfeier");
  assert.deepEqual(L.stand([], "2026-12-23"), { heute: false, woche: 0, monat: 0, jahr: 0, letzter: null });
});

test("Jahre, Sortierung, Anlass-Vorschläge", () => {
  const liste = [E("2024-05-01", "Grillen"), E("2026-02-01", "Geburtstag"), E("2026-03-01", "Grillen"), E("2026-01-01", "")];
  assert.deepEqual(L.jahre(liste, "2026-12-23"), [2026, 2024]);
  assert.deepEqual(L.jahre([], "2027-01-01"), [2027]);
  assert.deepEqual(L.imJahr(liste, 2026).map((e) => e.datum), ["2026-03-01", "2026-02-01", "2026-01-01"]);
  assert.deepEqual(L.anlassVorschlaege(liste), ["Grillen", "Geburtstag"]);
  assert.equal(L.anlassBereinigen("  Party \n bei  Tom "), "Party bei Tom");
  assert.equal(L.anlassBereinigen("x".repeat(500)).length, L.ANLASS_MAX);
  assert.equal(L.anlassBereinigen(null), "");
});

test("Excel: Seriennummern und Blattnamen", () => {
  assert.equal(L.excelSerial("1900-03-01"), 61);
  assert.equal(L.excelSerial("2026-12-23"), 46379);
  assert.equal(L.excelSerialZuIso(46379), "2026-12-23");
  const v = new Set();
  assert.equal(L.blattName("Max", v), "Max");
  assert.equal(L.blattName("max", v), "max (2)");
  assert.equal(L.blattName("a/b:c?", v), "a b c");
  assert.equal(L.blattName("x".repeat(40), v).length, 31);
});

test("Import aus der Excel-Vorlage", () => {
  const zeilen = [
    ["alkoholreiche Tage 2026"],
    ["Datum", "Tag", "Anlass"],
    [L.excelSerial("2026-01-03"), "Samstag", "Geburtstag  Anna"],
    ["14.02.2026", "Samstag", "Valentinstag"],
    ["1.5.26", "", ""],
    [new Date(2026, 5, 6), "Samstag", "Hochzeit"],                 // Mitternacht lokal
    [new Date(Date.UTC(2026, 6, 4)), "Samstag", "Fest"],             // Mitternacht UTC
    ["2026-01-03", "Samstag", "doppelt – überschreibt"],
    ["kein Datum", "", "x"],
    [],
    [null, null, "nur Anlass"],
  ];
  const r = L.importZeilen(zeilen);
  assert.deepEqual(r.eintraege, [
    E("2026-01-03", "doppelt – überschreibt"),
    E("2026-02-14", "Valentinstag"),
    E("2026-05-01", ""),
    E("2026-06-06", "Hochzeit"),
    E("2026-07-04", "Fest"),
  ]);
  assert.equal(r.uebersprungen, 3);   // Titel, Kopfzeile, „kein Datum“
  assert.equal(L.zelleZuIso("31.02.2026"), null);
  assert.equal(L.zelleZuIso(5), null);
});

test("Verschwommene Formen zeigen keine Anzahl", () => {
  assert.deepEqual(L.form([0, 2, 4, 1]), [0, 0.5, 1, 0.3]);
  assert.deepEqual(L.form([0, 0]), [0, 0]);
  // 1 Tag und 10 Tage im selben Monat sehen gleich aus
  assert.deepEqual(L.profilFormen([E("2026-03-02")])["2026"].m, L.profilFormen(Array.from({ length: 10 }, (_, i) => E(`2026-03-${String(i + 1).padStart(2, "0")}`)))["2026"].m);
  const p = L.profilFormen([E("2026-01-05"), E("2026-01-06"), E("2026-02-01"), E("2025-07-07")]);
  assert.deepEqual(Object.keys(p).sort(), ["2025", "2026"]);
  assert.deepEqual(p["2026"].m.slice(0, 3), [1, 0.5, 0]);
  assert.equal(p["2026"].w.length, 7);
});

test("Pausen", () => {
  assert.equal(L.laengstePause([], "2026-01-01", "2026-01-31"), 31);
  assert.equal(L.laengstePause([E("2026-01-10"), E("2026-01-20")], "2026-01-01", "2026-01-31"), 11);   // 21.–31.
  assert.equal(L.laengstePause([E("2026-01-01"), E("2026-01-02")], "2026-01-01", "2026-01-02"), 0);
  assert.equal(L.laengstePause([E("2025-12-31")], "2026-01-01", "2026-01-03"), 3);
  assert.equal(L.aktuellePause([E("2026-12-20"), E("2026-12-30")], "2026-12-25"), 5);
  assert.equal(L.aktuellePause([], "2026-12-25"), null);
});

test("Persönliche Erfolge", () => {
  assert.deepEqual(L.erfolge([], "2026-12-25"), []);
  assert.deepEqual(L.erfolge([E("2026-12-20")], "2026-12-25"), ["erster", "pause3"]);   // 21.–24., heute zählt noch nicht
  assert.deepEqual(L.erfolge([E("2026-12-24")], "2026-12-25"), ["erster"]);
  const r = L.erfolge([E("2026-09-05"), E("2026-09-06"), E("2026-09-30"), E("2026-11-02")], "2026-12-25");
  // Pause 01.10.–01.11. = 32 Tage, Oktober ohne Eintrag, November nur 1 Tag
  assert.deepEqual(r, ["erster", "pause3", "pause5", "pause7", "pause10", "pause14", "trockeneWoche", "wochenendeFrei", "ruhigerMonat"]);
  for (const id of r) assert.ok(L.ERFOLGE.find((e) => e.id === id), id);
  // jeden Freitag, Samstag und Montag: nie eine freie Woche, nie ein freies Wochenende, Pause höchstens 3 Tage
  const tage = [];
  for (let d = "2026-10-02"; d <= "2026-12-25"; d = L.plusTage(d, 1)) if ([1, 5, 6].includes(L.parseIso(d).getDay())) tage.push(E(d));
  assert.deepEqual(L.erfolge(tage, "2026-12-25"), ["erster", "pause3"]);
});

test("Ränge: gleiche Werte teilen sich den Platz", () => {
  assert.deepEqual(L.raenge([{ uid: "a", wert: 3 }, { uid: "b", wert: 1 }, { uid: "c", wert: 3 }, { uid: "d", wert: 5 }]),
    [{ uid: "b", platz: 1 }, { uid: "a", platz: 2 }, { uid: "c", platz: 2 }, { uid: "d", platz: 3 }]);
});

test("Auswertung: Ranglisten und Urkunden", () => {
  const tage = (ym, liste) => liste.map((t) => E(`${ym}-${String(t).padStart(2, "0")}`));
  const personen = [
    { uid: "anna", angelegt: "2026-10-01", eintraege: [...tage("2026-11", [1, 2, 7, 8, 14, 15]), ...tage("2026-10", [3, 4, 10, 11, 17, 18, 24, 25]), ...tage("2026-12", [5])] },
    { uid: "max", angelegt: "2026-10-01", eintraege: [...tage("2026-11", [3, 4, 5, 6, 10, 11, 12, 13, 20, 21]), ...tage("2026-10", [1]), ...tage("2026-12", [1, 2, 3])] },
    { uid: "neu", angelegt: "2026-12-20", eintraege: [] },   // erst im Dezember dazugekommen
  ];
  const a = L.auswertung(personen, "2026-12-25");
  assert.equal(a.ranglisten.monat.periode, "2026-12");
  assert.deepEqual(a.ranglisten.monat.plaetze, [{ uid: "anna", platz: 1 }, { uid: "max", platz: 2 }]);
  assert.deepEqual(a.ranglisten.vormonat.plaetze, [{ uid: "anna", platz: 1 }, { uid: "max", platz: 2 }]);
  assert.equal(a.ranglisten.jahr.periode, "2026");
  const nov = a.urkunden.filter((u) => u.periode === "2026-11");
  const von = (id) => (nov.find((u) => u.id === id) || {}).uids;
  assert.deepEqual(von("kamel"), ["anna"]);
  assert.deepEqual(von("party"), ["max"]);
  assert.deepEqual(von("pause"), ["anna"]);           // Anna 16.–30. (15 Tage), Max 22.–30. (9)
  assert.deepEqual(von("wochenende"), ["anna"]);      // Anna nur Sa/So
  assert.deepEqual(von("durchstarter"), ["anna"]);    // Anna 8 → 6, ab 2 Tagen weniger
  assert.deepEqual(von("serie"), ["max"]);            // Max 3.–6. am Stück
  assert.deepEqual(von("montag"), ["max"]);
  assert.deepEqual(von("freitag"), ["max"]);          // 6., 13., 20.
  assert.deepEqual(von("frueh"), ["anna"]);           // Anna am 1., Max am 3.
  assert.deepEqual(von("spaet"), ["max"]);
  assert.deepEqual(von("absturz"), ["max"]);          // Max 1 → 10
  assert.equal(von("ausreden"), undefined);           // keine Anlässe eingetragen
  assert.equal(von("ehrlich"), undefined);            // keine Erstellzeit bekannt
  const okt = a.urkunden.filter((u) => u.periode === "2026-10");
  assert.ok(okt.find((u) => u.id === "party").uids.includes("anna"));
  assert.ok(nov.every((u) => !u.uids.includes("neu")));
  assert.equal(a.urkunden.filter((u) => u.periode === "2026-12").length, 0);   // laufender Monat noch keine Urkunde
  assert.ok(a.vorschau.length && a.vorschau.every((u) => u.periode === "2026-12"));   // aber eine Vorschau
  assert.deepEqual(a.vorschau.find((u) => u.id === "kamel").uids, ["anna"]);          // Dezember: Anna 1, Max 3
  assert.ok(!a.vorschau.some((u) => ["durchstarter", "absturz", "uhrwerk"].includes(u.id)));
  assert.equal(L.urkundeTitel({ id: "kamel", art: "monat" }), "Kamel des Monats");
  assert.equal(L.periodeName({ art: "monat", periode: "2026-11" }), "November 2026");
  // allein gibt es keine Urkunden
  assert.deepEqual(L.auswertung([personen[0]], "2026-12-25").urkunden, []);
});

test("Urkunden: Ausreden, Uhrwerk, Ehrlichkeit", () => {
  const e = (datum, anlass, erstellt) => ({ datum, anlass, erstellt });
  const personen = [
    { uid: "a", angelegt: "2026-09-01", eintraege: [
      e("2026-10-02", "x"), e("2026-10-09", "x"), e("2026-10-16", "x"),
      e("2026-11-06", "Geburtstag", "2026-11-06"), e("2026-11-13", "Grillen", "2026-11-13"), e("2026-11-20", "Fußball", "2026-11-21")] },
    { uid: "b", angelegt: "2026-09-01", eintraege: [
      e("2026-10-03", "Party"), e("2026-11-07", "Party", "2026-11-09"), e("2026-11-14", "party", "2026-11-14"), e("2026-11-21", "Party", "2026-11-30")] },
  ];
  const nov = L.auswertung(personen, "2026-12-25").urkunden.filter((u) => u.periode === "2026-11");
  const von = (id) => (nov.find((u) => u.id === id) || {}).uids;
  assert.deepEqual(von("ausreden"), ["a"]);   // 3 verschiedene, b nur „Party“
  assert.deepEqual(von("uhrwerk"), ["a"]);    // a 3 → 3, b 1 → 3 zählt nicht
  assert.deepEqual(von("ehrlich"), ["a"]);    // a 2/3, b 1/3
  for (const id of Object.keys(L.URKUNDEN)) assert.ok(L.urkundeTitel({ id, art: "monat" }).endsWith("des Monats"));
});

test("Import mehrerer Blätter: Jahr des Blatts gewinnt", () => {
  const ser = (iso) => L.excelSerial(iso);
  const r = L.importBlaetter([
    // Blatt „2024“, aber in Excel 2025 eingetippt ohne Jahreszahl → Excel hat 2025 gespeichert
    { name: "2024", zeilen: [["alkoholreiche Tage 2024"], ["Datum", "Wochentag", "Anlass"], [ser("2025-01-06"), "", "Dreikönig"], [ser("2025-12-31"), "", "Silvester"]] },
    // Blatt ohne Jahr im Namen, aber mit Titel
    { name: "Tabelle2", zeilen: [["alkoholreiche Tage 2023"], [ser("2024-05-01"), "", "Maifeiertag"], [ser("2024-02-29"), "", "Schalttag"]] },
    // korrektes Blatt bleibt unverändert
    { name: "2026", zeilen: [["alkoholreiche Tage 2026"], [ser("2026-03-07"), "", "Party"]] },
    // ein Blatt mit mehreren Jahren untereinander
    { name: "Alles", zeilen: [["2021"], ["01.02.2021", "", "a"], ["Jahr 2022"], ["01.02.2021", "", "b"]] },
    // ohne Jahresangabe: Datum wie gespeichert
    { name: "Sonstiges", zeilen: [[ser("2020-08-08"), "", "x"]] },
  ]);
  const d = r.eintraege.map((e) => e.datum + " " + e.anlass);
  assert.deepEqual(d, ["2020-08-08 x", "2021-02-01 a", "2022-02-01 b", "2023-05-01 Maifeiertag", "2024-01-06 Dreikönig", "2024-02-29 Schalttag",
    "2024-12-31 Silvester", "2026-03-07 Party"].sort());
  assert.equal(r.korrigiert, 4);   // 2× 2025→2024, 1× 2024→2023, 1× 2021→2022 (Schalttag 2024 → 2023 ungültig, bleibt)
  assert.deepEqual(r.proJahr, { 2020: 1, 2021: 1, 2022: 1, 2023: 1, 2024: 3, 2026: 1 });
  assert.equal(L.jahrImText("alkoholreiche Tage 2024 – Anna"), 2024);
  assert.equal(L.jahrImText("Feier 12345"), null);
  // 1904-Datumssystem (ältere Mac-Excel)
  assert.equal(L.zelleZuIso(ser("2024-03-01") - 1462, true), "2024-03-01");
});

test("Durchschnitt pro Woche und Monat", () => {
  const tage = ["2025-01-01", "2025-02-01", "2025-03-01", "2025-04-01", "2025-05-01", "2025-06-01"].map((d) => E(d));
  const a = L.schnitte(tage, 2025, "2026-12-26");
  assert.equal(a.gesamt, 6); assert.equal(a.woche, 6 / 52); assert.equal(a.monat, 0.5);
  const b = L.schnitte([E("2026-01-10"), E("2026-01-20")], 2026, "2026-01-31");   // nach 31 Tagen
  assert.ok(Math.abs(b.woche - 2 / (31 / 7)) < 1e-9);
  assert.ok(Math.abs(b.monat - 2 / (31 / (365 / 12))) < 1e-9);
});

test("Jahreswechsel: Vorjahres-Ranking, Jahres-Urkunden, Schnitt am 1. Januar", () => {
  const p = [{ uid: "a", eintraege: ["2026-03-01", "2026-05-02", "2026-12-20"].map((d) => E(d)) },
             { uid: "m", eintraege: ["2026-03-01", "2027-01-01"].map((d) => E(d)) }];
  const a = L.auswertung(p, "2027-01-02");
  assert.equal(a.ranglisten.jahr.periode, "2027");
  assert.equal(a.ranglisten.vorjahr.periode, "2026");
  assert.ok(a.urkunden.some((u) => u.art === "jahr" && u.periode === "2026"));
  assert.ok(a.urkunden.some((u) => u.art === "monat" && u.periode === "2026-12"));
  const s = L.schnitte(p[1].eintraege, 2027, "2027-01-01");
  assert.equal(s.woche, 1); assert.equal(s.monat, 1);
  const st = L.stand(p[1].eintraege, "2027-01-01");
  assert.equal(st.jahr, 1); assert.equal(st.monat, 1);
});

test("Profil-Tage: nur abgeschlossene Jahre, ohne Anlass", () => {
  const z = L.profilTage([E("2025-01-07", "geheim"), E("2025-01-06"), E("2024-12-31"), E("2027-01-01")], "2027-01-01");
  assert.deepEqual(z, { 2025: ["01-06", "01-07"], 2024: ["12-31"] });
  assert.ok(!JSON.stringify(z).includes("geheim"));
  assert.deepEqual(L.profilTage([E("2026-05-01")], "2026-12-31"), {});
  const zur = L.tageZuEintraegen({ 2025: ["01-06", "02-30"], 2024: ["12-31"] });
  assert.deepEqual(zur.map((e) => e.datum).sort(), ["2024-12-31", "2025-01-06"]);
  assert.equal(L.statistik(zur, 2025, "2026-01-01").gesamt, 1);
});
