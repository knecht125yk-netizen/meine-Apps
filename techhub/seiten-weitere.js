/* TechHub – Maschinenelemente, Technisches Zeichnen, Hilfsmittel */
const G4 = 'Maschinenelemente', G5 = 'Technisches Zeichnen', G6 = 'Hilfsmittel';

/* ------------------------------------------------------------------ Passfedern */
function skizzePassfeder(d, p) {
  const R = 70, cx = 120, cy = 110, s = R / (d / 2); const b = p[2] * s, t1 = p[4] * s, h = p[3] * s;
  const yNut = cy - R + t1; const halb = Math.sqrt(Math.max(0, R * R - (b / 2) ** 2)); const yRand = cy - halb;
  return `<svg class="skizze" viewBox="0 0 360 210" role="img" aria-label="Wellenquerschnitt mit Passfedernut">
    <path d="M${cx - b / 2} ${yRand} A${R} ${R} 0 1 0 ${cx + b / 2} ${yRand} L${cx + b / 2} ${yNut} L${cx - b / 2} ${yNut} Z" fill="#dbeafe" stroke="#2563eb" stroke-width="2"/>
    <rect x="${cx - b / 2}" y="${yNut - h}" width="${b}" height="${h}" fill="#fed7aa" stroke="#ea580c" stroke-width="2"/>
    <line x1="${cx - R - 10}" y1="${cy}" x2="${cx + R + 10}" y2="${cy}" stroke="#64748b" stroke-dasharray="14 3 2 3"/><line x1="${cx}" y1="${yNut - h - 10}" x2="${cx}" y2="${cy + R + 10}" stroke="#64748b" stroke-dasharray="14 3 2 3"/>
    <g font-size="12.5"><line x1="${cx + R + 24}" y1="${cy - R}" x2="${cx + R + 24}" y2="${yNut}" stroke="#2563eb"/><path d="M${cx + R + 24} ${cy - R}l-3 6h6zM${cx + R + 24} ${yNut}l-3-6h6z" fill="#2563eb"/><text x="${cx + R + 30}" y="${(cy - R + yNut) / 2 + 4}" fill="#2563eb">t₁ = ${z(p[4], 1)}</text>
    <line x1="${cx + b / 2}" y1="${yNut}" x2="${cx + R + 28}" y2="${yNut}" stroke="#94a3b8" stroke-dasharray="3 2"/>
    <line x1="${cx - b / 2}" y1="${yNut - h - 14}" x2="${cx + b / 2}" y2="${yNut - h - 14}" stroke="#ea580c"/><text x="${cx}" y="${yNut - h - 20}" text-anchor="middle" fill="#ea580c">b = ${z(p[2])}</text>
    <text x="${cx - b / 2 - 8}" y="${yNut - h / 2 + 4}" text-anchor="end" fill="#ea580c">h = ${z(p[3])}</text>
    <text x="${cx}" y="${cy + R + 26}" text-anchor="middle" fill="#0f172a">Ø ${z(d)}</text></g></svg>`;
}
SEITEN.push({
  id: 'passfedern', gruppe: G4, titel: 'Passfedern DIN 6885', kurz: 'Abmessungen b × h, Nuttiefen Welle/Nabe, Toleranzen, Normlängen',
  such: 'passfeder nut din 6885 keilwelle nabe wellennut nabennut p9 n9 js9',
  text: 'Passfedern hohe Form nach DIN 6885-1: Querschnitt b × h nach Wellendurchmesser, Nuttiefe in Welle (t₁) und Nabe (t₂), Nuttoleranzen und Normlängen.',
  init(el) {
    const st = zustand('passfedern', { d: 30 });
    el.innerHTML = `<div class="raster"><div class="spalte"><div class="karte klebend"><h2>Eingaben</h2><div class="formular">${zahlFeld('pf-d', 'Wellendurchmesser d', st.d, 'mm', 7, 230, 1)}</div>
      <p class="abschnitt">Nuttoleranzen</p>${tabelle([{ t: 'Sitz', links: true }, 'Welle', 'Nabe'], [['fest (Regelfall)', 'P9', 'P9'], ['leicht', 'N9', 'JS9'], ['gleitend (verschiebbar)', 'H9', 'D10']])}
      <p class="unter" style="margin-top:8px">Passfederbreite b: h9. Nuttiefe t₁/t₂: +0,1 bis b = 6, +0,2 bis b = 22, +0,3 darüber.</p></div></div><div class="spalte" id="pf-erg"></div></div>`;
    const rechne = () => {
      const d = st.d; const i = PASSFEDERN.findIndex(p => d > p[0] && d <= p[1]); const erg = $('#pf-erg', el);
      if (i < 0) { erg.innerHTML = `<div class="karte">${hinweis('Wellendurchmesser außerhalb von 6 … 230 mm.')}</div>`; return; }
      const p = PASSFEDERN[i]; const lmin = PASSFEDER_LAENGEN.find(l => l >= Math.max(p[2] * 1.5, 1.2 * d * 0.6)) || PASSFEDER_LAENGEN[0];
      erg.innerHTML = `<div class="karte"><div class="detail-kopf"><div><h3>Passfeder ${p[2]} × ${p[3]}</h3><p>für Wellen über ${z(p[0])} bis ${z(p[1])} mm · DIN 6885-1 Form A (rundstirnig)</p></div><span class="abzeichen">b × h = ${p[2]} × ${p[3]}</span></div>
        ${werte([['Breite b (h9)', z(p[2]), 'mm', 'haupt'], ['Höhe h', z(p[3]), 'mm', 'haupt'], ['Nuttiefe Welle t₁', z(p[4], 1), 'mm'], ['Nuttiefe Nabe t₂', z(p[5], 1), 'mm'], ['Maß d − t₁', z(d - p[4], 1), 'mm'], ['Maß d + t₂', z(d + p[5], 1), 'mm']])}
        ${skizzePassfeder(d, p)}
        <p class="abschnitt">Normlängen l</p><div class="tags">${PASSFEDER_LAENGEN.filter(l => l >= p[2] * 1.2 && l <= p[2] * 12).map(l => `<span class="tag">${l}</span>`).join('')}</div>
        <ul class="hinweise"><li>Bezeichnung: Passfeder DIN 6885 – A ${p[2]} × ${p[3]} × l. Tragende Länge bei Form A: l − b. Nachweis der Flächenpressung: Passfedern im EngineeringCenter.</li></ul></div>
        <div class="karte"><h2>Übersicht DIN 6885-1</h2>${tabelle([{ t: 'Welle über … bis', links: true }, 'b × h', 't₁', 't₂'], PASSFEDERN.map(x => [`${z(x[0])} … ${z(x[1])}`, `${x[2]} × ${x[3]}`, z(x[4], 1), z(x[5], 1)]), i, true, true)}</div>`;
    };
    zahlBinden(el, 'pf-d', v => { st.d = v; speichern(); rechne(); });
    beiKlick(el, { zeile: i => { const p = PASSFEDERN[i]; st.d = Math.round((p[0] + p[1]) / 2); $('#pf-d', el).value = st.d; const r = $('#pf-d-r', el); r.value = st.d; r.dispatchEvent(new Event('input')); speichern(); } });
    rechne();
  }
});

/* ------------------------------------------------------------------ Sicherungsringe */
SEITEN.push({
  id: 'sicherungsringe', gruppe: G4, titel: 'Sicherungsringe DIN 471/472', kurz: 'Nutdurchmesser, Nutbreite und Ringdicke für Wellen und Bohrungen',
  such: 'sicherungsring seegerring din 471 din 472 nut welle bohrung circlip',
  text: 'Sicherungsringe für Wellen (DIN 471) und Bohrungen (DIN 472): Nutdurchmesser, Nutbreite m (H13) und Ringdicke s.',
  init(el) {
    const st = zustand('sicherungsringe', { art: '471', wahl: 20 });
    const zeichne = () => {
      const liste = st.art === '471' ? RING_471 : RING_472; let i = liste.findIndex(r => r[0] === Number(st.wahl)); if (i < 0) { i = Math.floor(liste.length / 2); st.wahl = liste[i][0]; }
      const r = liste[i]; const welle = st.art === '471';
      el.innerHTML = `<div class="raster breit-links"><div class="spalte"><div class="karte"><h2>Auswahl</h2>${chips('art', [['471', 'DIN 471 – Welle'], ['472', 'DIN 472 – Bohrung']], st.art)}<div style="height:14px"></div>
        <div class="kachel-liste">${kacheln('wahl', liste.map(x => ({ v: x[0], b: 'Ø ' + z(x[0]), s: 'Nut ' + z(x[1], 1), mitte: true })), st.wahl, 'eng')}</div></div></div>
        <div class="spalte"><div class="karte"><div class="detail-kopf"><div><h3>Sicherungsring DIN ${st.art} – ${z(r[0])} × ${z(r[3], 2)}</h3><p>${welle ? 'für Wellen' : 'für Bohrungen'} · Regelausführung</p></div><span class="abzeichen">Nut Ø ${z(r[1], 2)}</span></div>
        ${werte([[welle ? 'Wellen-Ø d₁' : 'Bohrungs-Ø d₁', z(r[0]), 'mm'], ['Nutdurchmesser d₂', z(r[1], 2), 'mm', 'haupt'], ['Nutbreite m (H13)', z(r[2], 2), 'mm', 'haupt'], ['Ringdicke s', z(r[3], 2), 'mm'], ['Nuttiefe (d₁−d₂)/2', z(Math.abs(r[0] - r[1]) / 2, 2), 'mm']])}
        <ul class="hinweise"><li>Bundabstand der Nut zum Wellenende mindestens ca. 3 × Nuttiefe. Nutgrund h11 (Welle) bzw. H11 (Bohrung). Für hohe Axialkräfte: Stützscheibe oder DIN 471 schwere Reihe.</li></ul></div>
        <div class="karte"><h2>Übersicht DIN ${st.art}</h2>${tabelle([{ t: 'd₁', links: true }, 'Nut-Ø d₂', 'Nutbreite m', 'Ringdicke s'], liste.map(x => [z(x[0]), z(x[1], 2), z(x[2], 2), z(x[3], 2)]), i, true, true)}</div></div></div>`;
    };
    beiKlick(el, { chip: (n, v) => { st.art = v; speichern(); zeichne(); }, kachel: (n, v) => { st.wahl = Number(v); speichern(); zeichne(); }, zeile: i => { st.wahl = (st.art === '471' ? RING_471 : RING_472)[i][0]; speichern(); zeichne(); } });
    zeichne();
  }
});

/* ------------------------------------------------------------------ Zeichnung */
function linieSvg(art, breite) {
  const w = breite === 'b' ? 2.6 : 1.2;
  if (art === 'frei') return `<svg width="180" height="16" viewBox="0 0 180 16"><path d="M4 8 C20 2, 34 14, 50 8 S82 3, 98 9 S130 13, 146 7 S170 6, 176 8" fill="none" stroke="#0f172a" stroke-width="${w}"/></svg>`;
  if (art === 'zick') return `<svg width="180" height="16" viewBox="0 0 180 16"><path d="M4 8 H80 L86 2 L92 14 L98 8 H176" fill="none" stroke="#0f172a" stroke-width="${w}"/></svg>`;
  return `<svg width="180" height="16" viewBox="0 0 180 16"><line x1="4" y1="8" x2="176" y2="8" stroke="#0f172a" stroke-width="${w}" ${art ? `stroke-dasharray="${art}"` : ''}/></svg>`;
}
SEITEN.push({
  id: 'zeichnung', gruppe: G5, titel: 'Zeichnungsnormen', kurz: 'Blattformate, Maßstäbe, Linienarten, Liniengruppen, Schriftgrößen, Werkstückkanten',
  such: 'zeichnung format a4 a3 maßstab linienart iso 128 strichlinie mittellinie liniengruppe schrift kanten iso 13715 grat',
  text: 'Grundlagen der technischen Zeichnung: Blattformate nach ISO 5457, Maßstäbe ISO 5455, Linienarten und -breiten ISO 128, Schriftgrößen und Angaben für Werkstückkanten nach ISO 13715.',
  init(el) {
    el.innerHTML = `<div class="karte"><h2>Linienarten ISO 128</h2>${tabelle([{ t: 'Darstellung', links: true }, { t: 'Linienart', links: true }, { t: 'Anwendung', links: true, umbruch: true }], LINIEN.map(l => [linieSvg(l[1], l[2]), `<b>${esc(l[0])}</b>`, esc(l[3])]))}</div>
      <div class="raster" style="margin-top:20px"><div class="spalte"><div class="karte"><h2>Blattformate (ISO 216 / ISO 5457)</h2>${tabelle([{ t: 'Format', links: true }, 'Breite', 'Höhe', 'Fläche m²'], FORMATE.map(f => [`<b>${f[0]}</b>`, z(f[1]), z(f[2]), z(f[1] * f[2] / 1e6, 4)]))}
        <p class="unter" style="margin-top:8px">Rand 20 mm links (Heftrand), 10 mm sonst. Schriftfeld unten rechts (ISO 7200).</p></div>
        <div class="karte"><h2>Maßstäbe ISO 5455</h2>${Object.entries(MASSSTAEBE).map(([k, v]) => `<p class="abschnitt">${k}</p><div class="tags">${v.map(m => `<span class="tag blau">${m}</span>`).join('')}</div>`).join('')}</div></div>
        <div class="spalte"><div class="karte"><h2>Liniengruppen (mm)</h2>${tabelle([{ t: 'Gruppe', links: true }, 'breit', 'schmal', 'Schrift h'], LINIENGRUPPEN.map(g => [`<b>${g[0]}</b>`, g[1], g[2], g[3]]))}
          <p class="unter" style="margin-top:8px">Üblich: Liniengruppe 0,5 für A4–A2, 0,7 für A1/A0. Verhältnis breit : schmal = 2 : 1.</p>
          <p class="abschnitt">Schriftgrößen ISO 3098 (mm)</p><div class="tags">${SCHRIFT.map(s => `<span class="tag">${s}</span>`).join('')}</div></div>
        <div class="karte"><h2>Werkstückkanten ISO 13715</h2>${tabelle([{ t: 'Angabe', links: true }, { t: 'Bedeutung', links: true, umbruch: true }], KANTEN.map(k => [`<code class="zeichnung">${esc(k[0])}</code>`, esc(k[1])]))}</div></div></div>`;
  }
});

/* ------------------------------------------------------------------ Schweißsymbole */
function schweissSymbol(id) {
  const s = 'stroke="#0f172a" stroke-width="2" fill="none"';
  const basis = `<line x1="6" y1="40" x2="74" y2="40" stroke="#0f172a" stroke-width="1.5"/>`;
  const m = {
    kehl: `<path d="M30 40 V18 L52 40" ${s}/>`, i: `<path d="M34 40 V20 M46 40 V20" ${s}/>`, v: `<path d="M26 18 L40 40 L54 18" ${s}/>`,
    hv: `<path d="M34 40 V18 M34 40 L54 18" ${s}/>`, y: `<path d="M26 16 L40 30 L54 16 M40 30 V40" ${s}/>`, u: `<path d="M40 40 V34 M28 16 Q28 34 40 34 Q52 34 52 16" ${s}/>`,
    x: `<path d="M26 18 L40 40 L54 18 M26 62 L40 40 L54 62" ${s}/>`, gegen: `<path d="M28 40 Q40 22 52 40" ${s}/>`, punkt: `<circle cx="40" cy="40" r="9" ${s}/>`, loch: `<path d="M28 40 V24 H52 V40" ${s}/>`
  };
  return `<svg width="80" height="66" viewBox="0 0 80 66" aria-hidden="true">${basis}${m[id] || ''}</svg>`;
}
SEITEN.push({
  id: 'schweissen', gruppe: G5, titel: 'Schweißsymbole ISO 2553', kurz: 'Nahtarten, Zusatzsymbole, Bemaßung von Kehlnähten, Prozessnummern',
  such: 'schweißen schweißnaht kehlnaht v-naht hv-naht symbol iso 2553 a-maß ringsum baustelle 135 141',
  text: 'Grundsymbole für Schweißnähte nach ISO 2553, Zusatzzeichen und Bemaßung. Die Kehlnaht wird mit dem a-Maß (Nahtdicke) angegeben, z. B. a5.',
  init(el) {
    el.innerHTML = `<div class="karte"><h2>Grundsymbole</h2><div class="kacheln weit">${SCHWEISS.map(s => `<div class="kachel mitte" style="cursor:default">${schweissSymbol(s[1])}<b>${esc(s[0])}</b><small style="white-space:normal">${esc(s[2])}</small></div>`).join('')}</div></div>
      <div class="raster" style="margin-top:20px"><div class="karte"><h2>Zusatzangaben</h2>${tabelle([{ t: 'Angabe', links: true }, { t: 'Darstellung', links: true, umbruch: true }], SCHWEISS_ZUSATZ.map(x => [`<b>${esc(x[0])}</b>`, esc(x[1])]))}</div>
      <div class="karte"><h2>Bemaßung Kehlnaht</h2><dl class="info"><dt><code class="zeichnung">a5</code></dt><dd>Kehlnahtdicke 5 mm (Höhe des eingeschriebenen gleichschenkligen Dreiecks)</dd><dt><code class="zeichnung">z7</code></dt><dd>Schenkellänge 7 mm (z ≈ a · √2)</dd>
        <dt><code class="zeichnung">a5 ◣ 4 × 50 (100)</code></dt><dd>Unterbrochene Naht: 4 Nähte je 50 mm, Abstand 100 mm</dd><dt>Faustregel</dt><dd>a ≥ 3 mm; a ≤ 0,7 · t<sub>min</sub>; für volle Tragfähigkeit beidseitig a ≈ 0,5 · t (S235)</dd>
        <dt>Prozesse ISO 4063</dt><dd>111 Lichtbogenhand · 131 MIG · 135 MAG · 141 WIG · 21 Punkt · 52 Laser</dd></dl>
        <ul class="hinweise"><li>Für Schweißkonstruktionen gelten statt ISO 2768 die Allgemeintoleranzen ISO 13920 (z. B. „ISO 13920-BE“).</li></ul></div></div>`;
  }
});

/* ------------------------------------------------------------------ Einheiten */
const EINHEITEN = {
  'Länge': [['mm', 1e-3], ['µm', 1e-6], ['cm', 1e-2], ['dm', 0.1], ['m', 1], ['km', 1000], ['in (Zoll)', 0.0254], ['ft (Fuß)', 0.3048], ['yd', 0.9144], ['mi (Meile)', 1609.344], ['thou / mil', 2.54e-5], ['sm (Seemeile)', 1852]],
  'Fläche': [['mm²', 1e-6], ['cm²', 1e-4], ['dm²', 1e-2], ['m²', 1], ['a (Ar)', 100], ['ha', 1e4], ['km²', 1e6], ['in²', 6.4516e-4], ['ft²', 0.09290304]],
  'Volumen': [['mm³', 1e-9], ['cm³ = ml', 1e-6], ['dm³ = l', 1e-3], ['m³', 1], ['in³', 1.6387064e-5], ['ft³', 0.028316846592], ['gal (US)', 3.785411784e-3], ['gal (UK)', 4.54609e-3]],
  'Masse': [['mg', 1e-6], ['g', 1e-3], ['kg', 1], ['t', 1000], ['lb', 0.45359237], ['oz', 0.028349523125]],
  'Kraft': [['N', 1], ['kN', 1e3], ['MN', 1e6], ['daN', 10], ['kp', 9.80665], ['lbf', 4.4482216153], ['kg (Gewichtskraft)', 9.80665], ['t (Gewichtskraft)', 9806.65]],
  'Druck / Spannung': [['Pa', 1], ['kPa', 1e3], ['MPa = N/mm²', 1e6], ['GPa', 1e9], ['bar', 1e5], ['mbar', 100], ['psi', 6894.757293], ['ksi', 6894757.293], ['at = kp/cm²', 98066.5], ['atm', 101325], ['Torr = mmHg', 133.322368], ['mWS', 9806.65]],
  'Drehmoment': [['Nm', 1], ['Nmm', 1e-3], ['kNm', 1e3], ['kpm', 9.80665], ['lbf·ft', 1.3558179483], ['lbf·in', 0.112984829], ['ozf·in', 0.0070615518]],
  'Leistung': [['W', 1], ['kW', 1e3], ['MW', 1e6], ['PS', 735.49875], ['hp', 745.69987158], ['kcal/h', 1.163], ['BTU/h', 0.29307107]],
  'Energie / Arbeit': [['J = Nm = Ws', 1], ['kJ', 1e3], ['MJ', 1e6], ['Wh', 3600], ['kWh', 3.6e6], ['cal', 4.1868], ['kcal', 4186.8], ['BTU', 1055.05585]],
  'Temperatur': [['°C', 0], ['K', 0], ['°F', 0]],
  'Geschwindigkeit': [['m/s', 1], ['m/min', 1 / 60], ['km/h', 1 / 3.6], ['mm/s', 1e-3], ['mm/min', 1 / 60000], ['ft/min', 0.00508], ['mph', 0.44704], ['kn (Knoten)', 1852 / 3600]],
  'Drehzahl': [['1/min (U/min)', 1 / 60], ['1/s = Hz', 1], ['rad/s', 1 / (2 * Math.PI)], ['°/s', 1 / 360]],
  'Winkel': [['° (Grad)', Math.PI / 180], ['rad', 1], ['mrad', 1e-3], ['gon', Math.PI / 200], ['′ (Bogenminute)', Math.PI / 10800], ['″ (Bogensekunde)', Math.PI / 648000], ['Umdrehung', 2 * Math.PI]],
  'Dichte': [['kg/m³', 1], ['g/cm³ = kg/dm³', 1000], ['t/m³', 1000], ['lb/in³', 27679.9047], ['lb/ft³', 16.0184634]],
  'Volumenstrom': [['l/min', 1 / 60000], ['l/s', 1e-3], ['l/h', 1 / 3.6e6], ['m³/h', 1 / 3600], ['m³/s', 1], ['cm³/min', 1 / 6e7], ['gal/min (US)', 6.30901964e-5], ['cfm = ft³/min', 4.71947443e-4]],
  'Massenträgheit': [['kg·m²', 1], ['kg·cm²', 1e-4], ['kg·mm²', 1e-6], ['g·cm²', 1e-7], ['lb·in²', 2.926396535e-4], ['lb·ft²', 0.0421401101]],
  'Viskosität': [['mm²/s = cSt', 1e-6], ['m²/s', 1], ['St (Stokes)', 1e-4]],
  'Zeit': [['ms', 1e-3], ['s', 1], ['min', 60], ['h', 3600], ['d (Tag)', 86400], ['Woche', 604800]]
};
function tempUm(v, von, nach) {
  const c = von === '°C' ? v : von === 'K' ? v - 273.15 : (v - 32) * 5 / 9;
  return nach === '°C' ? c : nach === 'K' ? c + 273.15 : c * 9 / 5 + 32;
}
SEITEN.push({
  id: 'einheiten', gruppe: G6, titel: 'Einheiten umrechnen', kurz: 'Länge, Fläche, Volumen, Masse, Kraft, Druck, Moment, Leistung, Energie, Temperatur …',
  such: 'einheit umrechnen umrechner zoll inch mm bar psi nm lbf ft kw ps temperatur fahrenheit drehzahl volumenstrom dichte',
  text: 'Wert und Einheit eingeben – alle anderen Einheiten der Größe erscheinen sofort. Eine Ergebniskachel anklicken, um mit ihr weiterzurechnen. Darunter eine Zoll-Bruch-Tabelle.',
  init(el) {
    const st = zustand('einheiten', { kat: 'Länge', von: 'in (Zoll)', wert: 1 });
    el.innerHTML = `<div class="karte"><h2>Größe</h2>${chips('kat', Object.keys(EINHEITEN), st.kat)}
      <div class="zwei" style="margin-top:16px;max-width:560px"><div class="feld"><label for="eh-w">Wert</label><input id="eh-w" class="eingabe voll" inputmode="decimal" value="${esc(String(st.wert).replace('.', ','))}"></div>
      <div class="feld"><label for="eh-v">Einheit</label><select id="eh-v"></select></div></div></div>
      <div class="karte"><h2 id="eh-titel">Ergebnis</h2><div id="eh-erg" class="umrechnung"></div></div><div id="eh-zoll"></div>`;
    const sel = $('#eh-v', el), ein = $('#eh-w', el);
    const optionen = () => { const l = EINHEITEN[st.kat]; if (!l.some(u => u[0] === st.von)) st.von = l[0][0]; sel.innerHTML = l.map(u => `<option ${u[0] === st.von ? 'selected' : ''}>${esc(u[0])}</option>`).join(''); };
    const rechne = () => {
      const v = zahlLesen(ein.value); const l = EINHEITEN[st.kat];
      $('#eh-titel', el).textContent = Number.isFinite(v) ? `${zs(v)} ${st.von} entspricht` : 'Ergebnis';
      $('#eh-erg', el).innerHTML = !Number.isFinite(v) ? '<p class="unter">Bitte eine Zahl eingeben.</p>' : l.map(([n, f]) => {
        const r = st.kat === 'Temperatur' ? tempUm(v, st.von, n) : v * l.find(u => u[0] === st.von)[1] / f;
        return `<button type="button" class="umr${n === st.von ? ' aktiv' : ''}" data-aktion="nimm" data-e="${esc(n)}" data-w="${r}"><b>${zs(r)}</b><span>${esc(n)}</span></button>`;
      }).join('');
      $('#eh-zoll', el).innerHTML = st.kat === 'Länge' ? `<div class="karte"><h2>Zoll-Brüche in mm</h2>${tabelle([{ t: 'Zoll', links: true }, 'mm', { t: 'Zoll', links: true }, 'mm', { t: 'Zoll', links: true }, 'mm', { t: 'Zoll', links: true }, 'mm'],
        [...Array(16)].map((_, i) => [0, 16, 32, 48].flatMap(o => { const n = i + 1 + o; const g = (a, b) => b ? g(b, a % b) : a; const t = g(n, 64); return [`${n / t}/${64 / t}″`, zf(n * 25.4 / 64, 3)]; })))}</div>` : '';
    };
    ein.addEventListener('input', () => { const v = zahlLesen(ein.value); if (Number.isFinite(v)) { st.wert = v; speichern(); } rechne(); });
    sel.addEventListener('change', () => { st.von = sel.value; speichern(); rechne(); });
    beiKlick(el, {
      chip: (n, v) => { st.kat = v; speichern(); $$('[data-chips="kat"] .chip', el).forEach(c => c.classList.toggle('aktiv', c.dataset.v === v)); optionen(); rechne(); },
      aktion: (a, knopf) => { if (a !== 'nimm') return; const w = Number(knopf.dataset.w); st.von = knopf.dataset.e; st.wert = Number(w.toPrecision(10)); ein.value = String(st.wert).replace('.', ','); sel.value = st.von; speichern(); rechne(); }
    });
    optionen(); rechne();
  }
});

starten();
