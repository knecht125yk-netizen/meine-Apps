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

  /* ---------- Zusatzblätter (Getränke, Urkunden, Fotos) – schlicht, ohne Vorlage ---------- */
  const NS = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"';
  const spalte = (i) => { let t = ""; i++; while (i) { const m = (i - 1) % 26; t = String.fromCharCode(65 + m) + t; i = Math.floor((i - 1) / 26); } return t; };
  const STIL_KOPF = 2, STIL_DATUM = 46;   // Stile aus der Vorlage: Kopfzeile, Datum

  function zelle(ref, w) {
    if (w == null || w === "") return "";
    if (typeof w === "number") return `<c r="${ref}"><v>${w}</v></c>`;
    if (typeof w === "object" && w.datum) return `<c r="${ref}" s="${STIL_DATUM}"><v>${L.excelSerial(w.datum)}</v></c>`;
    if (typeof w === "object" && w.formel) return `<c r="${ref}"${w.stil ? ` s="${w.stil}"` : ""}><f>${xmlText(w.formel)}</f><v>${w.wert ?? 0}</v></c>`;
    if (typeof w === "object" && "text" in w) return `<c r="${ref}"${w.stil ? ` s="${w.stil}"` : ""} t="inlineStr"><is><t xml:space="preserve">${xmlText(w.text)}</t></is></c>`;
    return `<c r="${ref}" t="inlineStr"><is><t xml:space="preserve">${xmlText(w)}</t></is></c>`;
  }

  /** Tabelle: { kopf: [..], zeilen: [[..]], breiten: [..], titel } */
  function tabelleXml(b) {
    const reihen = [];
    let r = 1;
    if (b.titel) reihen.push(`<row r="${r}">${zelle(`A${r}`, { text: b.titel, stil: STIL_KOPF })}</row>`), r += 2;
    const kopfZeile = r;
    reihen.push(`<row r="${r}">${b.kopf.map((k, i) => zelle(`${spalte(i)}${r}`, { text: k, stil: STIL_KOPF })).join("")}</row>`);
    for (const z of b.zeilen) { r++; reihen.push(`<row r="${r}">${z.map((w, i) => zelle(`${spalte(i)}${r}`, w)).join("")}</row>`); }
    const cols = (b.breiten || []).map((w, i) => `<col min="${i + 1}" max="${i + 1}" width="${w}" customWidth="1"/>`).join("");
    return `<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<worksheet ${NS}><dimension ref="A1:${spalte(Math.max(0, b.kopf.length - 1))}${Math.max(r, 1)}"/>`
      + `<sheetViews><sheetView workbookViewId="0"><pane ySplit="${kopfZeile}" topLeftCell="A${kopfZeile + 1}" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews>`
      + `<sheetFormatPr defaultRowHeight="15"/>${cols ? `<cols>${cols}</cols>` : ""}<sheetData>${reihen.join("")}</sheetData>`
      + `<pageMargins left="0.7" right="0.7" top="0.78740157499999996" bottom="0.78740157499999996" header="0.3" footer="0.3"/></worksheet>`;
  }

  /** Breite/Höhe eines JPEG aus dem SOF-Abschnitt */
  function jpegGroesse(b) {
    let i = 2;
    while (i + 9 < b.length) {
      if (b[i] !== 0xff) { i++; continue; }
      const m = b[i + 1], len = (b[i + 2] << 8) | b[i + 3];
      if (m >= 0xc0 && m <= 0xcf && m !== 0xc4 && m !== 0xc8 && m !== 0xcc) return { h: (b[i + 5] << 8) | b[i + 6], w: (b[i + 7] << 8) | b[i + 8] };
      i += 2 + len;
    }
    return { w: 400, h: 300 };
  }

  /** Fotoblatt: { fotos: [{ datum, text, jpeg: Uint8Array }] } → Blatt, Zeichnung, Bilder */
  function fotoBlatt(b, nr, bildStart) {
    const reihen = [`<row r="1">${zelle("A1", { text: "Datum", stil: STIL_KOPF })}${zelle("B1", { text: "Anlass", stil: STIL_KOPF })}${zelle("C1", { text: "Foto", stil: STIL_KOPF })}</row>`];
    let anker = "", rels = "";
    const medien = {};
    b.fotos.forEach((f, i) => {
      const r = i + 2, { w, h } = jpegGroesse(f.jpeg);
      const fkt = Math.min(1, 320 / w, 240 / h), bw = Math.round(w * fkt), bh = Math.round(h * fkt);
      reihen.push(`<row r="${r}" ht="${Math.round(bh * 0.75 + 8)}" customHeight="1">${zelle(`A${r}`, { datum: f.datum })}${zelle(`B${r}`, f.text || "")}</row>`);
      const bildNr = bildStart + i, rid = `rIdFoto${i + 1}`;
      medien[`xl/media/foto${bildNr}.jpeg`] = f.jpeg;
      rels += `<Relationship Id="${rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="../media/foto${bildNr}.jpeg"/>`;
      anker += `<xdr:oneCellAnchor><xdr:from><xdr:col>2</xdr:col><xdr:colOff>38100</xdr:colOff><xdr:row>${r - 1}</xdr:row><xdr:rowOff>38100</xdr:rowOff></xdr:from>`
        + `<xdr:ext cx="${bw * 9525}" cy="${bh * 9525}"/><xdr:pic><xdr:nvPicPr><xdr:cNvPr id="${i + 2}" name="Foto ${i + 1}"/><xdr:cNvPicPr><a:picLocks noChangeAspect="1"/></xdr:cNvPicPr></xdr:nvPicPr>`
        + `<xdr:blipFill><a:blip r:embed="${rid}"/><a:stretch><a:fillRect/></a:stretch></xdr:blipFill>`
        + `<xdr:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="${bw * 9525}" cy="${bh * 9525}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></xdr:spPr></xdr:pic><xdr:clientData/></xdr:oneCellAnchor>`;
    });
    const n = b.fotos.length;
    const blatt = `<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<worksheet ${NS}><dimension ref="A1:C${n + 1}"/><sheetViews><sheetView workbookViewId="0"/></sheetViews>`
      + `<sheetFormatPr defaultRowHeight="15"/><cols><col min="1" max="1" width="12.5" customWidth="1"/><col min="2" max="2" width="40" customWidth="1"/><col min="3" max="3" width="48" customWidth="1"/></cols>`
      + `<sheetData>${reihen.join("")}</sheetData><pageMargins left="0.7" right="0.7" top="0.78740157499999996" bottom="0.78740157499999996" header="0.3" footer="0.3"/>`
      + (n ? `<drawing r:id="rIdZeichnung"/>` : "") + `</worksheet>`;
    const zeichnung = `<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<xdr:wsDr xmlns:xdr="http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">${anker}</xdr:wsDr>`;
    return {
      blatt, medien, n,
      blattRels: n ? `<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rIdZeichnung" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/drawing" Target="../drawings/drawing${nr}.xml"/></Relationships>` : null,
      zeichnung: n ? zeichnung : null,
      zeichnungRels: n ? `<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">${rels}</Relationships>` : null,
    };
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
   * zusatz: weitere Blätter hinten dran – [{ name, art: "tabelle", kopf, zeilen, breiten, titel } | { name, art: "fotos", fotos }]
   */
  function erzeugen(vorlageBytes, blaetter, fflate, jetzt = new Date(), zusatz = []) {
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

    // Zusatzblätter
    let bildNr = 1, hatJpeg = false;
    zusatz.filter(Boolean).forEach((z, k) => {
      const nr = blaetter.length + k + 1, name = L.blattName(z.name, vergeben);
      namen.push(name);
      if (z.art === "fotos") {
        const f = fotoBlatt(z, nr, bildNr);
        bildNr += f.n;
        d[`xl/worksheets/sheet${nr}.xml`] = enc.encode(f.blatt);
        if (f.n) {
          hatJpeg = true;
          d[`xl/worksheets/_rels/sheet${nr}.xml.rels`] = enc.encode(f.blattRels);
          d[`xl/drawings/drawing${nr}.xml`] = enc.encode(f.zeichnung);
          d[`xl/drawings/_rels/drawing${nr}.xml.rels`] = enc.encode(f.zeichnungRels);
          Object.assign(d, f.medien);
          overrides += `<Override PartName="/xl/drawings/drawing${nr}.xml" ContentType="application/vnd.openxmlformats-officedocument.drawing+xml"/>`;
        }
      } else {
        d[`xl/worksheets/sheet${nr}.xml`] = enc.encode(tabelleXml(z));
      }
      sheets += `<sheet name="${xml(name)}" sheetId="${nr}" r:id="rIdBlatt${nr}"/>`;
      rels += `<Relationship Id="rIdBlatt${nr}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet${nr}.xml"/>`;
      overrides += `<Override PartName="/xl/worksheets/sheet${nr}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>`;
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
    if (hatJpeg && !/Extension="jpeg"/i.test(typen)) typen = typen.replace(/(<Types[^>]*>)/, '$1<Default Extension="jpeg" ContentType="image/jpeg"/>');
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

  return { erzeugen, blattXml, jpegGroesse };
});
