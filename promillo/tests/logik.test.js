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

test("Excel-Blatt hat den Aufbau der Vorlage", () => {
  const b = L.excelBlatt([E("2026-12-23", "Feier"), E("2026-01-02"), E("2025-05-05")], 2026, "Max", "2026-12-31");
  const z = b.zellen;
  assert.equal(z.A1.v, "alkoholreiche Tage 2026 – Max");
  assert.deepEqual([z.A2.v, z.B2.v, z.C2.v], ["Datum", "Tag", "Anlass"]);
  assert.equal(z.A3.v, L.excelSerial("2026-01-02"));   // aufsteigend wie in der Vorlage
  assert.equal(z.A3.z, "DD.MM.YYYY");
  assert.equal(z.B3.v, "Freitag");
  assert.equal(z.C3, undefined);
  assert.equal(z.C4.v, "Feier");
  assert.equal(z.A5, undefined);                       // 2025 gehört nicht ins Blatt 2026
  assert.equal(z.E6.v, "Januar");
  assert.equal(z.F6.f, 'COUNTIFS(A3:A190,">="&DATE(2026,1,1),A3:A190,"<"&DATE(2026,2,1))');
  assert.equal(z.F6.v, 1);
  assert.equal(z.F17.v, 1);
  assert.equal(z.H12.v, "Sonntag");
  assert.equal(z.I6.f, 'COUNTIF(B3:B190,"Montag")');
  assert.equal(z.F18.v, 2);
  assert.equal(z.K6.f, "F18/52");
  assert.deepEqual(b.merges, ["A1:C1", "E5:F5", "H5:I5"]);
  // mehr als 188 Einträge → Formelbereich wächst mit
  const viele = [];
  for (let i = 0; i < 200; i++) viele.push(E(L.excelSerialZuIso(L.excelSerial("2026-01-01") + i)));
  const b2 = L.excelBlatt(viele, 2026, "", "2026-12-31");
  assert.equal(b2.bereich, "A1:K202");
  assert.match(b2.zellen.F18.f, /A3:A202/);
  assert.equal(b2.zellen.A1.v, "alkoholreiche Tage 2026");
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
