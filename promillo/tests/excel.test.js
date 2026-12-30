// Ausführen mit:  node --test tests/excel.test.js
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const L = require("../js/logik.js");
const X = require("../js/excel.js");
const fflate = require("../js/lib/fflate.js");

const vorlage = fs.readFileSync(path.join(__dirname, "../vorlage/alkoholreiche_Tage.xlsx"));
const dec = new TextDecoder();
const lesen = (bytes) => {
  const d = fflate.unzipSync(bytes);
  return (n) => (d[n] ? dec.decode(d[n]) : undefined);
};
const E = (datum, anlass = "") => ({ datum, anlass });

test("Vorlage ist bereinigt (keine persönlichen Daten, keine Rechenkette)", () => {
  const t = lesen(new Uint8Array(vorlage));
  assert.ok(!t("docProps/core.xml").includes("Knecht"));
  assert.ok(!t("xl/workbook.xml").includes("docs.live.net"));
  assert.equal(t("xl/calcChain.xml"), undefined);
  assert.ok(t("xl/sharedStrings.xml").includes("Wochendurchschnitt"));
});

test("Ein Blatt: Daten, Titel und Formeln im Aufbau der Vorlage", () => {
  const out = X.erzeugen(vorlage, [{ name: "2026", titel: "alkoholreiche Tage 2026", jahr: 2026,
    eintraege: [E("2026-12-23", "Feier & <Spaß>"), E("2026-03-31", "Feierabend"), E("2026-08-31"), E("2025-01-01", "anderes Jahr")] }], fflate);
  const t = lesen(out);
  const s = t("xl/worksheets/sheet1.xml");
  // Formatierung der Vorlage bleibt (Stil-Nummern), Werte sind eingefüllt, aufsteigend sortiert
  assert.match(s, /<c r="A3" s="46"><v>46112<\/v><\/c>/);            // 31.03.2026
  assert.match(s, /<c r="B3" s="43" t="inlineStr"><is><t xml:space="preserve">Dienstag<\/t>/);
  assert.match(s, /<c r="C5" s="47" t="inlineStr"><is><t xml:space="preserve">Feier &amp; &lt;Spaß&gt;<\/t>/);
  assert.match(s, /<c r="C4" s="47"\/>/);                              // kein Anlass → leer
  assert.match(s, /<c r="A6" s="46"\/>/);                              // 2025 gehört nicht hinein
  assert.match(s, /<c r="A1" s="74" t="inlineStr"><is><t xml:space="preserve">alkoholreiche Tage 2026<\/t>/);
  // März und August zählen bis zum 31.
  assert.ok(s.includes('<c r="F8" s="20"><f>COUNTIFS(A3:A190,"&gt;="&amp;DATE(2026,3,1),A3:A190,"&lt;"&amp;DATE(2026,4,1))</f><v>1</v></c>'));
  assert.ok(s.includes('<f>COUNTIFS(A3:A190,"&gt;="&amp;DATE(2026,8,1),A3:A190,"&lt;"&amp;DATE(2026,9,1))</f><v>1</v>'));
  assert.ok(s.includes('<f>COUNTIF(B3:B190,"Mittwoch")</f><v>1</v>'));
  assert.ok(s.includes('<f>COUNTA(B3:B190)</f><v>3</v>'));
  assert.ok(s.includes(`<f>F18/52</f><v>${3 / 52}</v>`));
  assert.ok(s.includes('tabSelected="1"'));
  // Diagramm bezieht sich auf das Blatt und hat Monatsnamen
  const c = t("xl/charts/chart1.xml");
  assert.ok(c.includes("<c:f>&apos;2026&apos;!$F$6:$F$17</c:f>") || c.includes("<c:f>'2026'!$F$6:$F$17</c:f>"));
  assert.ok(c.includes("<c:v>März</c:v>"));
  assert.ok(c.includes("Anzahl der Tage"));
  const wb = t("xl/workbook.xml");
  assert.ok(wb.includes('<sheet name="2026" sheetId="1" r:id="rIdBlatt1"/>'));
  assert.ok(wb.includes('fullCalcOnLoad="1"'));
});

test("Mehrere Blätter mit Diagramm, Sonderzeichen im Namen, viele Einträge", () => {
  const viele = [];
  for (let i = 0; i < 200; i++) viele.push(E(L.excelSerialZuIso(L.excelSerial("2027-01-01") + i), `Tag ${i}`));
  const out = X.erzeugen(vorlage, [
    { name: "Max's Liste", titel: "alkoholreiche Tage 2026 – Max", jahr: 2026, eintraege: [E("2026-05-01")] },
    { name: "Anna", titel: "alkoholreiche Tage 2027 – Anna", jahr: 2027, eintraege: viele },
    { name: "anna", titel: "x", jahr: 2027, eintraege: [] },
  ], fflate);
  const t = lesen(out);
  const wb = t("xl/workbook.xml");
  assert.ok(wb.includes(`<sheet name="Max&apos;s Liste"`) || wb.includes(`<sheet name="Max's Liste"`));
  assert.ok(wb.includes('<sheet name="anna (2)" sheetId="3" r:id="rIdBlatt3"/>'));
  assert.ok(wb.includes(`'Max''s Liste'!$A$2:$C$190`));
  for (const n of [1, 2, 3]) {
    assert.ok(t(`xl/worksheets/sheet${n}.xml`), "Blatt " + n);
    assert.ok(t(`xl/charts/chart${n}.xml`), "Diagramm " + n);
    assert.ok(t("[Content_Types].xml").includes(`/xl/charts/chart${n}.xml`));
    assert.ok(t("xl/_rels/workbook.xml.rels").includes(`worksheets/sheet${n}.xml`));
    assert.ok(t(`xl/worksheets/_rels/sheet${n}.xml.rels`).includes(`drawing${n}.xml`));
  }
  assert.ok(!t("xl/worksheets/sheet2.xml").includes("tabSelected"));
  assert.ok(!t("xl/worksheets/_rels/sheet2.xml.rels").includes("printerSettings"));
  const s2 = t("xl/worksheets/sheet2.xml");
  assert.ok(s2.includes('<dimension ref="A1:L202"/>'));
  assert.ok(s2.includes('<f>COUNTA(B3:B202)</f><v>200</v>'));
  assert.match(s2, /<row r="202"[^>]*thickBot="1"[^>]*><c r="A202" s="71"><v>\d+<\/v><\/c>/);
  assert.match(s2, /<c r="A190" s="69">/);
  assert.ok(t("docProps/app.xml").includes('<vt:vector size="3" baseType="lpstr">'));
  assert.ok(t("xl/charts/chart2.xml").includes("<c:v>31</c:v>"));  // Januar 2027 voll
  assert.throws(() => X.erzeugen(vorlage, [], fflate));
});

test("Zusatzblätter: Getränke, Urkunden, Fotos", () => {
  const jpeg = Uint8Array.from(Buffer.from("/9j/4AAQSkZJRgABAQAAAQABAAD/2wBDAA0JCgsKCA0LCgsODg0PEyAVExISEyccHhcgLikxMC4pLSwzOko+MzZGNywtQFdBRkxOUlNSMj5aYVpQYEpRUk//2wBDAQ4ODhMREyYVFSZPNS01T09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT0//wAARCAAMABADASIAAhEBAxEB/8QAHwAAAQUBAQEBAQEAAAAAAAAAAAECAwQFBgcICQoL/8QAtRAAAgEDAwIEAwUFBAQAAAF9AQIDAAQRBRIhMUEGE1FhByJxFDKBkaEII0KxwRVS0fAkM2JyggkKFhcYGRolJicoKSo0NTY3ODk6Q0RFRkdISUpTVFVWV1hZWmNkZWZnaGlqc3R1dnd4eXqDhIWGh4iJipKTlJWWl5iZmqKjpKWmp6ipqrKztLW2t7i5usLDxMXGx8jJytLT1NXW19jZ2uHi4+Tl5ufo6erx8vP09fb3+Pn6/8QAHwEAAwEBAQEBAQEBAQAAAAAAAAECAwQFBgcICQoL/8QAtREAAgECBAQDBAcFBAQAAQJ3AAECAxEEBSExBhJBUQdhcRMiMoEIFEKRobHBCSMzUvAVYnLRChYkNOEl8RcYGRomJygpKjU2Nzg5OkNERUZHSElKU1RVVldYWVpjZGVmZ2hpanN0dXZ3eHl6goOEhYaHiImKkpOUlZaXmJmaoqOkpaanqKmqsrO0tba3uLm6wsPExcbHyMnK0tPU1dbX2Nna4uPk5ebn6Onq8vP09fb3+Pn6/9oADAMBAAIRAxEAPwDpKKKK+QPcP//Z", "base64"));
  assert.deepEqual(X.jpegGroesse(jpeg), { w: 16, h: 12 });
  const bytes = X.erzeugen(vorlage, [{ name: "2025", titel: "alkoholreiche Tage 2025", jahr: 2025, eintraege: [E("2025-12-31", "Silvester")] }], fflate, new Date(), [
    { name: "Getränke", art: "tabelle", kopf: ["Datum", "Anlass", "Bier"], zeilen: [[{ datum: "2025-12-31" }, "Silvester & <Party>", 3], ["", { text: "Summe", stil: 2 }, { formel: "SUM(C2:C2)", wert: 3 }]] },
    { name: "Urkunden", art: "tabelle", kopf: ["Zeitraum", "Urkunde"], zeilen: [["2025", "🐪 Kamel des Jahres"]] },
    { name: "Fotos", art: "fotos", fotos: [{ datum: "2025-12-31", text: "Silvester", jpeg }] },
  ]);
  const t = lesen(bytes);
  const wb = t("xl/workbook.xml");
  assert.ok(wb.includes('name="Getränke"') && wb.includes('name="Urkunden"') && wb.includes('name="Fotos"'));
  assert.ok(t("xl/worksheets/sheet2.xml").includes("Silvester &amp; &lt;Party&gt;"));
  assert.ok(t("xl/worksheets/sheet2.xml").includes("<f>SUM(C2:C2)</f>"));
  assert.ok(t("xl/worksheets/sheet4.xml").includes('<drawing r:id="rIdZeichnung"/>'));
  assert.ok(t("xl/drawings/drawing4.xml").includes('r:embed="rIdFoto1"'));
  assert.ok(t("xl/drawings/_rels/drawing4.xml.rels").includes("../media/foto1.jpeg"));
  assert.ok(t("[Content_Types].xml").includes('Extension="jpeg"') && t("[Content_Types].xml").includes("/xl/worksheets/sheet4.xml"));
  assert.ok(fflate.unzipSync(bytes)["xl/media/foto1.jpeg"].length === jpeg.length);
  assert.ok(t("docProps/app.xml").includes('<vt:vector size="4"'));
  if (process.env.EXPORT_DATEI) fs.writeFileSync(process.env.EXPORT_DATEI, bytes);
});
