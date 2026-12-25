/* Excel-Export auf Basis der Original-Vorlage „alkoholreiche Tage“ (vorlage/alkoholreiche_Tage.xlsx).
 * Die Vorlage bleibt mit Formatierung, Farben und Diagramm unverändert; eingefüllt werden nur
 * Datum, Tag und Anlass ab Zeile 3. Die Formeln werden für das jeweilige Jahr gesetzt und rechnen
 * in Excel weiter. Für mehrere Blätter (z. B. ein Blatt pro Jahr oder pro Person) wird das Blatt
 * samt Diagramm kopiert. Braucht fflate (Zip) und Logik. */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory(require("./logik.js"));
  else root.ExcelVorlage = factory(root.Logik);
})(typeof self !== "undefined" ? self : this, function (L) {
  "use strict";

  const ERSTE_ZEILE = 3;
  const VORLAGE_ENDE = 190;           // letzte vorformatierte Zeile der Vorlage
  const dec = new TextDecoder();
  const enc = new TextEncoder();
  const xml = (s) => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  const xmlText = (s) => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  const blattRef = (name) => `'${String(name).replace(/'/g, "''")}'`;

  function ersetzen(text, muster, ersatz, pflicht = true) {
    const passt = typeof muster === "string" ? text.includes(muster) : new RegExp(muster.source, muster.flags.replace("g", "")).test(text);
    if (pflicht && !passt) throw new Error("Vorlage passt nicht: " + muster);
    return text.replace(muster, ersatz);
  }

  /** Inhalt einer Zelle mit Formel austauschen (Stil der Vorlage bleibt) */
  function formel(text, ref, f, v) {
    const re = new RegExp(`(<c r="${ref}"[^>]*>)<f>[^<]*</f><v>[^<]*</v>(</c>)`);
    return ersetzen(text, re, `$1<f>${xmlText(f)}</f><v>${v}</v>$2`);
  }

  /** Leere Zelle der Vorlage (<c r="A5" s="46"/>) mit Wert füllen */
  function fuellen(text, ref, inhalt) {
    const re = new RegExp(`<c r="${ref}"( s="\\d+")?/>`);
    return ersetzen(text, re, (_, s) => `<c r="${ref}"${s || ""}${inhalt}</c>`);
  }
  const zahl = (n) => `><v>${n}</v>`;
  const textZelle = (t) => ` t="inlineStr"><is><t xml:space="preserve">${xmlText(t)}</t></is>`;

  /** Ein Tabellenblatt aus der Vorlage erzeugen */
  function blattXml(vorlage, blatt, erstes) {
    const liste = (blatt.eintraege || [])
      .filter((e) => L.jahrVon(e.datum) === blatt.jahr)
      .sort((a, b) => (a.datum < b.datum ? -1 : 1));
    const n = liste.length;
    const ende = Math.max(VORLAGE_ENDE, n + ERSTE_ZEILE - 1);
    let s = vorlage;

    // Mehr Einträge als vorformatierte Zeilen: Zeilen im Stil der Vorlage anhängen
    if (ende > VORLAGE_ENDE) {
      s = ersetzen(s, new RegExp(`<row r="${VORLAGE_ENDE}"[^>]*>`), `<row r="${VORLAGE_ENDE}" spans="1:3" x14ac:dyDescent="0.25">`);
      s = ersetzen(s, `<c r="A${VORLAGE_ENDE}" s="71"/><c r="B${VORLAGE_ENDE}" s="72"/><c r="C${VORLAGE_ENDE}" s="73"/>`,
        `<c r="A${VORLAGE_ENDE}" s="69"/><c r="B${VORLAGE_ENDE}" s="70"/><c r="C${VORLAGE_ENDE}" s="50"/>`);
      let extra = "";
      for (let r = VORLAGE_ENDE + 1; r <= ende; r++) {
        const letzte = r === ende;
        extra += letzte
          ? `<row r="${r}" spans="1:3" ht="15.75" thickBot="1" x14ac:dyDescent="0.3"><c r="A${r}" s="71"/><c r="B${r}" s="72"/><c r="C${r}" s="73"/></row>`
          : `<row r="${r}" spans="1:3" x14ac:dyDescent="0.25"><c r="A${r}" s="69"/><c r="B${r}" s="70"/><c r="C${r}" s="50"/></row>`;
      }
      s = ersetzen(s, "</sheetData>", extra + "</sheetData>");
    }

    // Titel
    s = ersetzen(s, /<c r="A1"( s="\d+")? t="s"><v>\d+<\/v><\/c>/, (_, st) => `<c r="A1"${st || ""}${textZelle(blatt.titel)}</c>`);

    // Daten
    liste.forEach((e, i) => {
      const r = ERSTE_ZEILE + i;
      s = fuellen(s, `A${r}`, zahl(L.excelSerial(e.datum)));
      s = fuellen(s, `B${r}`, textZelle(L.wochentag(e.datum)));
      if (e.anlass) s = fuellen(s, `C${r}`, textZelle(e.anlass));
    });

    // Auswertung: Formeln fürs Jahr (jeder Monat bis zum letzten Tag) mit aktuellen Werten
    const st = L.statistik(liste, blatt.jahr, `${blatt.jahr}-12-31`);
    const A = `A${ERSTE_ZEILE}:A${ende}`, B = `B${ERSTE_ZEILE}:B${ende}`, j = blatt.jahr;
    for (let m = 0; m < 12; m++) {
      s = formel(s, `F${6 + m}`, `COUNTIFS(${A},">="&DATE(${j},${m + 1},1),${A},"<"&DATE(${j},${m + 2},1))`, st.proMonat[m]);
    }
    L.WOCHENTAGE.forEach((w, i) => { s = formel(s, `I${6 + i}`, `COUNTIF(${B},"${w}")`, st.proWochentag[i]); });
    s = formel(s, "F18", `COUNTA(${B})`, n);
    s = formel(s, "K6", "F18/52", n / 52);

    s = ersetzen(s, /<dimension ref="[^"]*"\/>/, `<dimension ref="A1:L${ende}"/>`);
    s = ersetzen(s, /<autoFilter ref="[^"]*"/, `<autoFilter ref="A2:C${ende}"`, false);
    if (!erstes) {
      s = s.replace(' tabSelected="1"', "");
      s = s.replace(/(<pageSetup[^>]*?) r:id="[^"]*"/, "$1");
    }
    return { xml: s, monate: st.proMonat, ende };
  }

  function diagrammXml(vorlage, name, monate) {
    let s = vorlage.replace(/<c:f>[^<]*!\$F\$6:\$F\$17<\/c:f>/, `<c:f>${xml(blattRef(name))}!$F$6:$F$17</c:f>`);
    monate.forEach((v, i) => {
      s = s.replace(new RegExp(`(<c:val>[\\s\\S]*?<c:pt idx="${i}"><c:v>)[^<]*(</c:v>)`), `$1${v}$2`);
    });
    // Monatsnamen als Beschriftung der x-Achse (in der Vorlage stand dort nur 1–12)
    if (!s.includes("<c:cat>")) {
      const pts = L.MONATE.map((m, i) => `<c:pt idx="${i}"><c:v>${xml(m)}</c:v></c:pt>`).join("");
      s = s.replace("<c:val>", `<c:cat><c:strRef><c:f>${xml(blattRef(name))}!$E$6:$E$17</c:f><c:strCache><c:ptCount val="12"/>${pts}</c:strCache></c:strRef></c:cat><c:val>`);
    }
    return s;
  }

  /**
   * Erzeugt die xlsx-Datei.
   * blaetter: [{ name, titel, jahr, eintraege: [{ datum, anlass }] }]
   * fflate: die Zip-Bibliothek (unzipSync/zipSync)
   */
  function erzeugen(vorlageBytes, blaetter, fflate, jetzt = new Date()) {
    if (!blaetter || !blaetter.length) throw new Error("Keine Blätter");
    const d = fflate.unzipSync(vorlageBytes instanceof Uint8Array ? vorlageBytes : new Uint8Array(vorlageBytes));
    const t = (n) => { if (!d[n]) throw new Error("Vorlage unvollständig: " + n); return dec.decode(d[n]); };
    const sheetT = t("xl/worksheets/sheet1.xml");
    const sheetRelsT = t("xl/worksheets/_rels/sheet1.xml.rels");
    const drawingT = t("xl/drawings/drawing1.xml");
    const drawingRelsT = t("xl/drawings/_rels/drawing1.xml.rels");
    const chartT = t("xl/charts/chart1.xml");
    let workbook = t("xl/workbook.xml");
    let wbRels = t("xl/_rels/workbook.xml.rels");
    let typen = t("[Content_Types].xml");
    let app = t("docProps/app.xml");
    let core = t("docProps/core.xml");
    for (const n of ["xl/worksheets/sheet1.xml", "xl/worksheets/_rels/sheet1.xml.rels", "xl/drawings/drawing1.xml",
      "xl/drawings/_rels/drawing1.xml.rels", "xl/charts/chart1.xml", "xl/calcChain.xml"]) delete d[n];

    const vergeben = new Set();
    const namen = blaetter.map((b) => L.blattName(b.name, vergeben));
    let sheets = "", defNames = "", rels = "", overrides = "";
    blaetter.forEach((b, i) => {
      const nr = i + 1, name = namen[i];
      const { xml: sx, monate, ende } = blattXml(sheetT, b, i === 0);
      d[`xl/worksheets/sheet${nr}.xml`] = enc.encode(sx);
      let sr = sheetRelsT.replace(/Target="\.\.\/drawings\/drawing\d+\.xml"/, `Target="../drawings/drawing${nr}.xml"`);
      if (i > 0) sr = sr.replace(/<Relationship [^>]*printerSettings[^>]*\/>/, "");
      d[`xl/worksheets/_rels/sheet${nr}.xml.rels`] = enc.encode(sr);
      d[`xl/drawings/drawing${nr}.xml`] = enc.encode(drawingT);
      d[`xl/drawings/_rels/drawing${nr}.xml.rels`] = enc.encode(drawingRelsT.replace(/Target="\.\.\/charts\/chart\d+\.xml"/, `Target="../charts/chart${nr}.xml"`));
      d[`xl/charts/chart${nr}.xml`] = enc.encode(diagrammXml(chartT, name, monate));
      sheets += `<sheet name="${xml(name)}" sheetId="${nr}" r:id="rIdBlatt${nr}"/>`;
      defNames += `<definedName name="_xlnm._FilterDatabase" localSheetId="${i}" hidden="1">${xml(blattRef(name))}!$A$2:$C$${ende}</definedName>`;
      rels += `<Relationship Id="rIdBlatt${nr}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet${nr}.xml"/>`;
      overrides += `<Override PartName="/xl/worksheets/sheet${nr}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>`
        + `<Override PartName="/xl/drawings/drawing${nr}.xml" ContentType="application/vnd.openxmlformats-officedocument.drawing+xml"/>`
        + `<Override PartName="/xl/charts/chart${nr}.xml" ContentType="application/vnd.openxmlformats-officedocument.drawingml.chart+xml"/>`;
    });

    workbook = ersetzen(workbook, /<sheets>[\s\S]*?<\/sheets>/, `<sheets>${sheets}</sheets>`);
    workbook = workbook.replace(/<definedNames>[\s\S]*?<\/definedNames>/, "");
    workbook = ersetzen(workbook, "</sheets>", `</sheets><definedNames>${defNames}</definedNames>`);
    workbook = workbook.replace(/<calcPr([^>]*?)\s*\/>/, (_, a) => `<calcPr${a.replace(/\s*fullCalcOnLoad="[^"]*"/, "")} fullCalcOnLoad="1"/>`);
    workbook = workbook.replace(/ activeTab="\d+"/, "");
    d["xl/workbook.xml"] = enc.encode(workbook);

    wbRels = wbRels.replace(/<Relationship [^>]*relationships\/(worksheet|calcChain)"[^>]*\/>/g, "");
    d["xl/_rels/workbook.xml.rels"] = enc.encode(wbRels.replace("</Relationships>", rels + "</Relationships>"));

    typen = typen.replace(/<Override PartName="\/xl\/(worksheets\/sheet|drawings\/drawing|charts\/chart)\d+\.xml"[^>]*\/>/g, "")
      .replace(/<Override PartName="\/xl\/calcChain\.xml"[^>]*\/>/, "");
    d["[Content_Types].xml"] = enc.encode(typen.replace("</Types>", overrides + "</Types>"));

    app = app.replace(/<vt:i4>\d+<\/vt:i4>/, `<vt:i4>${namen.length}</vt:i4>`)
      .replace(/<TitlesOfParts>[\s\S]*?<\/TitlesOfParts>/,
        `<TitlesOfParts><vt:vector size="${namen.length}" baseType="lpstr">${namen.map((n) => `<vt:lpstr>${xml(n)}</vt:lpstr>`).join("")}</vt:vector></TitlesOfParts>`);
    d["docProps/app.xml"] = enc.encode(app);
    const zeit = jetzt.toISOString().replace(/\.\d+Z$/, "Z");
    core = core.replace(/<dcterms:modified([^>]*)>[^<]*</, `<dcterms:modified$1>${zeit}<`)
      .replace(/<cp:lastModifiedBy>[^<]*</, "<cp:lastModifiedBy>Promillo<");
    d["docProps/core.xml"] = enc.encode(core);

    return fflate.zipSync(d, { level: 6 });
  }

  return { erzeugen, blattXml };
});
