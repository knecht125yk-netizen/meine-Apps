/* TechHub – Gruppe „Gewinde & Verbindungen“ */
const G1 = 'Gewinde & Verbindungen';

/* Gewindegeometrie nach ISO 68-1 */
function gewindeMasse(d, P) {
  const d2 = d - 0.649519 * P, d3 = d - 1.226869 * P, D1 = d - 1.082532 * P;
  return { d2, d3, D1, h3: 0.613435 * P, H1: 0.541266 * P, As: Math.PI / 4 * ((d2 + d3) / 2) ** 2, A3: Math.PI / 4 * d3 ** 2 };
}
function skizzeGewinde() {
  // Profil schematisch: Zähne zwischen d (oben) und d3 (unten)
  let pfad = 'M20 130';
  for (let x = 20; x < 300; x += 64) pfad += ` L${x + 6} 130 L${x + 26} 56 L${x + 38} 56 L${x + 58} 130 L${x + 64} 130`;
  return `<svg class="skizze" viewBox="0 0 400 190" role="img" aria-label="Gewindeprofil schematisch">
    <rect x="20" y="130" width="300" height="40" fill="#eff6ff"/>
    <path d="${pfad} L340 130 L340 170 L20 170 Z" fill="#dbeafe" stroke="#2563eb" stroke-width="2" stroke-linejoin="round"/>
    <line x1="10" y1="56" x2="350" y2="56" stroke="#64748b" stroke-dasharray="4 3"/><line x1="10" y1="93" x2="350" y2="93" stroke="#16a34a" stroke-dasharray="4 3"/><line x1="10" y1="130" x2="350" y2="130" stroke="#64748b" stroke-dasharray="4 3"/>
    <text x="356" y="60" font-size="13" fill="#0f172a">d</text><text x="356" y="97" font-size="13" fill="#16a34a">d₂</text><text x="356" y="134" font-size="13" fill="#0f172a">d₃</text>
    <line x1="52" y1="34" x2="116" y2="34" stroke="#0f172a"/><line x1="52" y1="28" x2="52" y2="58" stroke="#94a3b8"/><line x1="116" y1="28" x2="116" y2="58" stroke="#94a3b8"/>
    <path d="M52 34l7-3v6zM116 34l-7-3v6z" fill="#0f172a"/><text x="84" y="27" font-size="13" text-anchor="middle" fill="#0f172a">P</text>
    <text x="175" y="24" font-size="12" fill="#64748b">60° Flankenwinkel</text></svg>`;
}

SEITEN.push({
  id: 'gewinde', gruppe: G1, titel: 'Metrisches Gewinde', kurz: 'Regel- und Feingewinde M1 … M64: Steigung, Kernloch, Durchmesser, Querschnitte',
  such: 'regelgewinde feingewinde kernloch bohrer steigung iso 261 iso 724 spannungsquerschnitt flankendurchmesser',
  text: 'ISO-Regel- und Feingewinde nach ISO 261/724: Steigung, Kernlochbohrer, Flanken- und Kerndurchmesser sowie Spannungsquerschnitt A<sub>s</sub>. Größe anklicken – alle Werte erscheinen darunter.',
  init(el) {
    const st = zustand('gewinde', { art: 'regel', wahl: 'M8' });
    const zeichne = () => {
      const liste = st.art === 'fein' ? GEWINDE_FEIN : GEWINDE_REGEL;
      let i = liste.findIndex(g => g[0] === st.wahl); if (i < 0) { i = st.art === 'fein' ? 4 : 10; st.wahl = liste[i][0]; }
      const [name, d, P, kl] = liste[i]; const m = gewindeMasse(d, P);
      const dg = DURCHGANG.find(x => x[0] === name.split('×')[0]); const sw = SECHSKANT.find(x => x[0] === name.split('×')[0]);
      el.innerHTML = `<div class="raster breit-links"><div class="spalte"><div class="karte"><h2>Gewinde wählen</h2>
        ${chips('art', [['regel', 'Regelgewinde'], ['fein', 'Feingewinde']], st.art)}<div style="height:14px"></div>
        <div class="kachel-liste">${kacheln('wahl', liste.map(g => ({ v: g[0], b: g[0], s: 'P ' + z(g[2]), mitte: true })), st.wahl, 'eng')}</div></div>
        <div class="karte"><h2>Profil</h2>${skizzeGewinde()}<p class="unter">Kernlochbohrer ≈ d − P. Für Gewindeformen (spanlos) gilt ein größerer Bohrer: ≈ d − 0,5·P.</p></div></div>
        <div class="spalte"><div class="karte"><div class="detail-kopf"><div><h3>${esc(name)}</h3><p>${st.art === 'fein' ? 'Metrisches ISO-Feingewinde' : 'Metrisches ISO-Regelgewinde'} · ISO 261 / ISO 724 · Toleranz 6H/6g</p></div><span class="abzeichen">Kernloch Ø ${z(kl)}</span></div>
        ${werte([['Steigung P', z(P, 3), 'mm', 'haupt'], ['Kernlochbohrer', z(kl, 2), 'mm', 'haupt'], ['Gewindeformen-Bohrer', z(Math.round((d - 0.5 * P) * 20) / 20, 2), 'mm'],
          ['Nenn-Ø d', z(d, 3), 'mm'], ['Flanken-Ø d₂', z(m.d2, 3), 'mm'], ['Kern-Ø Bolzen d₃', z(m.d3, 3), 'mm'], ['Kern-Ø Mutter D₁', z(m.D1, 3), 'mm'],
          ['Gewindetiefe h₃', z(m.h3, 3), 'mm'], ['Spannungsquerschnitt Aₛ', z(m.As, 1), 'mm²', 'haupt'], ['Kernquerschnitt A₃', z(m.A3, 1), 'mm²'],
          dg ? ['Durchgangsbohrung (mittel)', z(dg[2]), 'mm'] : null, sw && st.art === 'regel' ? ['Schlüsselweite ISO', z(sw[1]), 'mm'] : null])}
        <ul class="hinweise"><li>Gewindeauslauf und Sacklochtiefe: siehe <a href="#sackloch">Sacklöcher &amp; Einschraubtiefe</a>.</li></ul></div>
        <div class="karte"><h2>Alle ${st.art === 'fein' ? 'Feingewinde' : 'Regelgewinde'}</h2>
        ${tabelle([{ t: 'Gewinde', links: true }, 'P', 'Kernloch', 'd₂', 'd₃', 'D₁', 'Aₛ mm²'], liste.map(g => { const k = gewindeMasse(g[1], g[2]); return [g[0], z(g[2], 3), z(g[3]), z(k.d2, 3), z(k.d3, 3), z(k.D1, 3), z(k.As, 1)]; }), i, true, true)}</div></div></div>`;
    };
    beiKlick(el, {
      chip: (n, v) => { st.art = v; speichern(); zeichne(); },
      kachel: (n, v) => { st.wahl = v; speichern(); zeichne(); },
      zeile: i => { st.wahl = (st.art === 'fein' ? GEWINDE_FEIN : GEWINDE_REGEL)[i][0]; speichern(); zeichne(); }
    });
    zeichne();
  }
});

SEITEN.push({
  id: 'zollgewinde', gruppe: G1, titel: 'Zoll- & Rohrgewinde', kurz: 'G, R, NPT, UNC, UNF: Außen-Ø, Gänge je Zoll, Kernloch',
  such: 'whitworth rohrgewinde bsp bspp npt unc unf zoll iso 228 g1/4 g1/2',
  text: 'Whitworth-Rohrgewinde (G zylindrisch, R kegelig), NPT sowie Unified-Gewinde UNC/UNF mit Außendurchmesser, Gangzahl, Steigung und Kernlochbohrer.',
  init(el) {
    const st = zustand('zollgewinde', { art: 'G', wahl: 'G 1/4' });
    const zeichne = () => {
      const liste = GEWINDE_ZOLL.filter(g => g[4] === st.art);
      let i = liste.findIndex(g => g[0] === st.wahl); if (i < 0) { i = Math.min(1, liste.length - 1); st.wahl = liste[i][0]; }
      const [name, d, tpi, kl, art] = liste[i];
      el.innerHTML = `<div class="raster breit-links"><div class="spalte"><div class="karte"><h2>Gewinde wählen</h2>
        ${chips('art', Object.keys(ZOLL_ARTEN).map(a => [a, a === 'G' ? 'G (BSPP)' : a === 'R' ? 'R (BSPT)' : a]), st.art)}<div style="height:14px"></div>
        ${kacheln('wahl', liste.map(g => ({ v: g[0], b: g[0].replace(/^(G|R|NPT|UNC|UNF) /, ''), s: g[2] + ' Gg/″', mitte: true })), st.wahl, 'eng')}
        <p class="unter" style="margin-top:12px">${ZOLL_ARTEN[st.art]}</p></div></div>
        <div class="spalte"><div class="karte"><div class="detail-kopf"><div><h3>${esc(name)}</h3><p>${ZOLL_ARTEN[art]}</p></div><span class="abzeichen">Kernloch Ø ${z(kl)}</span></div>
        ${werte([['Außen-Ø', z(d, 3), 'mm', 'haupt'], ['Gänge je Zoll', z(tpi, 1), ''], ['Steigung', z(25.4 / tpi, 3), 'mm'], ['Kernlochbohrer', z(kl, 2), 'mm', 'haupt'],
          ['Flankenwinkel', art === 'G' || art === 'R' ? '55°' : '60°', '']])}
        ${art === 'G' ? hinweis('G-Gewinde dichtet nicht im Gewinde: Abdichtung über Dichtring (Form A/B/E nach DIN 3852-2) oder O-Ring. Das Außengewinde-Gegenstück zu Rp ist R.', true) : ''}
        ${art === 'R' || art === 'NPT' ? hinweis('Kegeliges Gewinde 1:16 – dichtet im Gewinde mit Dichtmittel (PTFE-Band, Loctite). Kernloch für kegeliges Gewinde, ggf. mit Kegelreibahle nacharbeiten.', true) : ''}</div>
        <div class="karte"><h2>Übersicht ${esc(st.art)}</h2>${tabelle([{ t: 'Gewinde', links: true }, 'Außen-Ø mm', 'Gg/Zoll', 'Steigung mm', 'Kernloch mm'], liste.map(g => [g[0], z(g[1], 3), z(g[2], 1), z(25.4 / g[2], 3), z(g[3], 2)]), i, true)}</div></div></div>`;
    };
    beiKlick(el, { chip: (n, v) => { st.art = v; speichern(); zeichne(); }, kachel: (n, v) => { st.wahl = v; speichern(); zeichne(); }, zeile: i => { st.wahl = GEWINDE_ZOLL.filter(g => g[4] === st.art)[i][0]; speichern(); zeichne(); } });
    zeichne();
  }
});

function skizzeSenkung(d1, t, dh, typ) {
  const sx = 3.2; const w1 = Math.min(150, d1 * sx * 1.6), wh = w1 * dh / d1, tt = Math.min(70, Math.max(26, t * 4));
  const cx = 170, oben = 40, unten = 160;
  const l1 = cx - w1 / 2, r1 = cx + w1 / 2, lh = cx - wh / 2, rh = cx + wh / 2;
  const kontur = typ === 'kegel'
    ? `M20 ${oben} L${l1} ${oben} L${lh} ${oben + (w1 - wh) / 2} L${lh} ${unten} L20 ${unten} Z M320 ${oben} L${r1} ${oben} L${rh} ${oben + (w1 - wh) / 2} L${rh} ${unten} L320 ${unten} Z`
    : `M20 ${oben} L${l1} ${oben} L${l1} ${oben + tt} L${lh} ${oben + tt} L${lh} ${unten} L20 ${unten} Z M320 ${oben} L${r1} ${oben} L${r1} ${oben + tt} L${rh} ${oben + tt} L${rh} ${unten} L320 ${unten} Z`;
  return `<svg class="skizze" viewBox="0 0 400 200" role="img" aria-label="Senkung im Schnitt">
    <defs><pattern id="schraff" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><line x1="0" y1="0" x2="0" y2="8" stroke="#94a3b8" stroke-width="1.2"/></pattern></defs>
    <path d="${kontur}" fill="url(#schraff)" stroke="#0f172a" stroke-width="2" stroke-linejoin="round"/>
    <line x1="${cx}" y1="18" x2="${cx}" y2="182" stroke="#64748b" stroke-dasharray="14 3 2 3"/>
    <line x1="${l1}" y1="24" x2="${r1}" y2="24" stroke="#2563eb"/><path d="M${l1} 24l7-3v6zM${r1} 24l-7-3v6z" fill="#2563eb"/><text x="${cx}" y="18" text-anchor="middle" font-size="12" fill="#2563eb">${typ === 'kegel' ? 'Senk-Ø' : 'd₁'}</text>
    <line x1="${lh}" y1="176" x2="${rh}" y2="176" stroke="#ea580c"/><path d="M${lh} 176l7-3v6zM${rh} 176l-7-3v6z" fill="#ea580c"/><text x="${cx}" y="194" text-anchor="middle" font-size="12" fill="#ea580c">d_h</text>
    ${typ === 'kegel' ? `<text x="${r1 + 10}" y="${oben + 18}" font-size="12" fill="#64748b">90°</text>` : `<line x1="345" y1="${oben}" x2="345" y2="${oben + tt}" stroke="#16a34a"/><path d="M345 ${oben}l-3 7h6zM345 ${oben + tt}l-3-7h6z" fill="#16a34a"/><line x1="${r1}" y1="${oben + tt}" x2="350" y2="${oben + tt}" stroke="#94a3b8" stroke-dasharray="3 2"/><text x="352" y="${oben + tt / 2 + 4}" font-size="12" fill="#16a34a">t</text>`}</svg>`;
}

SEITEN.push({
  id: 'durchgang', gruppe: G1, titel: 'Durchgangsbohrungen & Senkungen', kurz: 'ISO 273 fein/mittel/grob, Senkungen für ISO 4762, DIN 7984, ISO 10642',
  such: 'durchgangsloch bohrung iso 273 senkung din 974 zylinderschraube senkschraube 90 grad kopf',
  text: 'Durchgangsbohrungen nach ISO 273 und Senkungen für Zylinderschrauben (DIN 974-1) und Senkschrauben 90° – mit Kopfmaßen der Schrauben.',
  init(el) {
    const st = zustand('durchgang', { wahl: 'M8', reihe: 'mittel', kopf: '4762' });
    const zeichne = () => {
      const i = Math.max(0, DURCHGANG.findIndex(x => x[0] === st.wahl)); const dg = DURCHGANG[i]; st.wahl = dg[0];
      const dh = dg[{ fein: 1, mittel: 2, grob: 3 }[st.reihe]];
      const z4762 = ISO4762.find(x => x[0] === st.wahl), z7984 = DIN7984.find(x => x[0] === st.wahl), z10642 = ISO10642.find(x => x[0] === st.wahl);
      const kopfDaten = st.kopf === '4762' ? z4762 : st.kopf === '7984' ? z7984 : z10642;
      let detail = '';
      if (!kopfDaten) detail = hinweis('Für diese Größe ist für den gewählten Schraubentyp keine Senkung hinterlegt.');
      else if (st.kopf === '10642') {
        const senk = Math.ceil((kopfDaten[1] + 0.3) * 10) / 10;
        detail = werte([['Kopf-Ø dₖ max', z(kopfDaten[1], 2), 'mm'], ['Kopfhöhe k max', z(kopfDaten[2], 2), 'mm'], ['Senk-Ø (Empfehlung)', z(senk, 1), 'mm', 'haupt'], ['Senkwinkel', '90°', ''], ['Innensechskant', 'SW ' + z(kopfDaten[3]), '']])
          + skizzeSenkung(senk, 0, dh, 'kegel') + '<p class="unter">Senk-Ø ≈ dₖ max + 0,2 … 0,4 mm, damit der Kopf bündig oder leicht versenkt liegt.</p>';
      } else {
        detail = werte([['Kopf-Ø dₖ', z(kopfDaten[1]), 'mm'], ['Kopfhöhe k', z(kopfDaten[2]), 'mm'], ['Senk-Ø d₁ (H13)', z(kopfDaten[4]), 'mm', 'haupt'], ['Senktiefe t', z(kopfDaten[5], 1), 'mm', 'haupt'], ['Innensechskant', 'SW ' + z(kopfDaten[3]), '']])
          + skizzeSenkung(kopfDaten[4], kopfDaten[5], dh, 'zyl') + '<p class="unter">Senkung DIN 974-1 ohne Unterlegteil; Senktiefe = Kopfhöhe + Zugabe, Kopf liegt leicht vertieft.</p>';
      }
      el.innerHTML = `<div class="raster breit-links"><div class="spalte"><div class="karte"><h2>Gewinde</h2>
        <div class="kachel-liste">${kacheln('wahl', DURCHGANG.map(x => ({ v: x[0], b: x[0], s: 'Ø ' + z(x[2]), mitte: true })), st.wahl, 'eng')}</div>
        <p class="abschnitt">Reihe ISO 273</p>${chips('reihe', [['fein', 'fein'], ['mittel', 'mittel (Standard)'], ['grob', 'grob']], st.reihe)}</div></div>
        <div class="spalte"><div class="karte"><div class="detail-kopf"><div><h3>${esc(st.wahl)} – Durchgangsbohrung</h3><p>ISO 273 · Toleranz H12 (fein), H13 (mittel), H14 (grob)</p></div><span class="abzeichen">Ø ${z(dh)} mm</span></div>
        ${werte([['fein', z(dg[1]), 'mm', st.reihe === 'fein' ? 'haupt' : ''], ['mittel', z(dg[2]), 'mm', st.reihe === 'mittel' ? 'haupt' : ''], ['grob', z(dg[3]), 'mm', st.reihe === 'grob' ? 'haupt' : '']])}
        <p class="abschnitt">Senkung für</p>${chips('kopf', [['4762', 'ISO 4762 (DIN 912)'], ['7984', 'DIN 7984 niedrig'], ['10642', 'ISO 10642 Senkkopf']], st.kopf)}<div style="height:12px"></div>${detail}</div>
        <div class="karte"><h2>Übersicht</h2>${tabelle([{ t: 'Gewinde', links: true }, 'fein', 'mittel', 'grob', 'Senk-Ø 4762', 'Tiefe 4762', 'Senk-Ø 7984', 'Tiefe 7984'],
          DURCHGANG.map(x => { const a = ISO4762.find(y => y[0] === x[0]), b = DIN7984.find(y => y[0] === x[0]); return [x[0], z(x[1]), z(x[2]), z(x[3]), a ? z(a[4]) : '–', a ? z(a[5], 1) : '–', b ? z(b[4]) : '–', b ? z(b[5], 1) : '–']; }), i, true, true)}</div></div></div>`;
    };
    beiKlick(el, { chip: (n, v) => { st[n] = v; speichern(); zeichne(); }, kachel: (n, v) => { st.wahl = v; speichern(); zeichne(); }, zeile: i => { st.wahl = DURCHGANG[i][0]; speichern(); zeichne(); } });
    zeichne();
  }
});

/* ------------------------------------------------------------------ Sackloch */
const SCHRAUBEN_LAENGEN = [3, 4, 5, 6, 8, 10, 12, 14, 16, 18, 20, 22, 25, 28, 30, 35, 40, 45, 50, 55, 60, 65, 70, 75, 80, 90, 100, 110, 120, 130, 140, 150, 160, 180, 200, 220, 240, 260, 280, 300];
function skizzeSackloch(r) {
  const brt = 220, h = 190; const skal = 150 / Math.max(r.tGes, 1);
  const b = r.b * skal, t = r.t * skal, sp = r.spitze * skal; const wk = Math.max(26, Math.min(90, r.dk * skal)), wd = wk * r.d / r.dk;
  const cx = 150, o = 20;
  return `<svg class="skizze" viewBox="0 0 ${brt + 120} ${h + 20}" role="img" aria-label="Sackloch im Schnitt">
    <defs><pattern id="schraff2" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><line x1="0" y1="0" x2="0" y2="8" stroke="#94a3b8" stroke-width="1.2"/></pattern></defs>
    <path d="M30 ${o} L${cx - wk / 2} ${o} L${cx - wk / 2} ${o + t} L${cx} ${o + t + sp} L${cx + wk / 2} ${o + t} L${cx + wk / 2} ${o} L270 ${o} L270 ${o + 190} L30 ${o + 190} Z" fill="url(#schraff2)" stroke="#0f172a" stroke-width="2" stroke-linejoin="round"/>
    <line x1="${cx - wd / 2}" y1="${o}" x2="${cx - wd / 2}" y2="${o + b}" stroke="#2563eb" stroke-width="1.5"/><line x1="${cx + wd / 2}" y1="${o}" x2="${cx + wd / 2}" y2="${o + b}" stroke="#2563eb" stroke-width="1.5"/>
    <line x1="${cx - wd / 2}" y1="${o + b}" x2="${cx + wd / 2}" y2="${o + b}" stroke="#2563eb" stroke-width="1.5"/>
    <line x1="${cx}" y1="${o - 12}" x2="${cx}" y2="${o + t + sp + 12}" stroke="#64748b" stroke-dasharray="14 3 2 3"/>
    <g font-size="12">
    <line x1="290" y1="${o}" x2="290" y2="${o + b}" stroke="#2563eb"/><path d="M290 ${o}l-3 7h6zM290 ${o + b}l-3-7h6z" fill="#2563eb"/><text x="296" y="${o + b / 2 + 4}" fill="#2563eb">b (Gewinde)</text>
    <line x1="315" y1="${o}" x2="315" y2="${o + t}" stroke="#ea580c"/><path d="M315 ${o}l-3 7h6zM315 ${o + t}l-3-7h6z" fill="#ea580c"/><text x="296" y="${o + t + 16}" fill="#ea580c">t (Bohrtiefe)</text>
    <line x1="${cx + wk / 2}" y1="${o + t}" x2="318" y2="${o + t}" stroke="#94a3b8" stroke-dasharray="3 2"/><line x1="${cx + wd / 2}" y1="${o + b}" x2="293" y2="${o + b}" stroke="#94a3b8" stroke-dasharray="3 2"/>
    <text x="${cx}" y="${o + t + sp + 26}" text-anchor="middle" fill="#64748b">118°</text></g></svg>`;
}
SEITEN.push({
  id: 'sackloch', gruppe: G1, titel: 'Sacklöcher & Einschraubtiefe', kurz: 'Mindesteinschraubtiefe je Werkstoff, Gewindetiefe, Bohrtiefe, Schraubenlänge',
  such: 'sackloch grundloch einschraubtiefe gewindetiefe bohrtiefe gewindeauslauf din 76 schraubenlänge klemmlänge',
  text: 'Mindesteinschraubtiefe nach Werkstoff und Festigkeitsklasse, daraus Gewindetiefe, Kernlochtiefe mit Gewindeauslauf (DIN 76-1) und passende Normlänge der Schraube.',
  init(el) {
    const st = zustand('sackloch', { wahl: 'M8', ws: 0, fk: '8.8', klemm: 10 });
    el.innerHTML = `<div class="raster"><div class="spalte"><div class="karte klebend"><h2>Eingaben</h2><div class="formular">
      <div class="feld"><label for="sl-g">Gewinde (Regelgewinde)</label><select id="sl-g">${GEWINDE_REGEL.filter(g => g[1] >= 2).map(g => `<option ${g[0] === st.wahl ? 'selected' : ''}>${g[0]}</option>`).join('')}</select></div>
      <div class="feld"><label for="sl-w">Werkstoff des Bauteils (Mutterngewinde)</label><select id="sl-w">${EINSCHRAUB.map((w, i) => `<option value="${i}" ${i === Number(st.ws) ? 'selected' : ''}>${esc(w[0])}</option>`).join('')}</select></div>
      <div class="feld"><span class="feld-titel">Festigkeitsklasse der Schraube</span>${chips('fk', ['8.8', '10.9', '12.9'], st.fk)}</div>
      ${zahlFeld('sl-k', 'Klemmlänge (Dicke des angeschraubten Teils)', st.klemm, 'mm', 0, 100, 0.5, '0 eingeben, wenn nur die Gewindetiefe gesucht ist.')}
      </div></div></div><div class="spalte" id="sl-erg"></div></div>`;
    const rechne = () => {
      const g = GEWINDE_REGEL.find(x => x[0] === st.wahl) || GEWINDE_REGEL[10]; const [name, d, P, dk] = g;
      const w = EINSCHRAUB[Number(st.ws)] || EINSCHRAUB[0]; const fi = { '8.8': 1, '10.9': 2, '12.9': 3 }[st.fk];
      let f = w[fi], ersatz = false; if (f == null) { f = w[1]; ersatz = true; }
      const le = Math.ceil(f * d * 2) / 2;
      const e1 = AUSLAUF_E1[P] ?? 3 * P;
      const K = Number(st.klemm) || 0;
      let l = null, b = le;
      if (K > 0) { l = SCHRAUBEN_LAENGEN.find(x => x >= K + le) ?? null; if (l) b = Math.ceil((l - K + P) * 2) / 2; }
      const t = Math.ceil((b + e1) * 2) / 2; const spitze = dk / 2 / Math.tan(59 * Math.PI / 180);
      const r = { d, dk, b, t, spitze, tGes: t + spitze };
      $('#sl-erg', el).innerHTML = `<div class="karte"><div class="detail-kopf"><div><h3>${esc(name)} in ${esc(w[0].split(' (')[0])}</h3><p>Schraube ${esc(st.fk)} · Einschraubtiefe = ${z(f, 2)} · d</p></div><span class="abzeichen">Bohrtiefe ${z(t, 1)} mm</span></div>
        ${werte([['Mindesteinschraubtiefe lₑ', z(le, 1), 'mm', 'haupt'], ['Gewindetiefe b (nutzbar)', z(b, 1), 'mm', 'haupt'], ['Gewindeauslauf e₁ (DIN 76)', z(e1, 1), 'mm'],
          ['Kernlochbohrer', z(dk, 2), 'mm'], ['Kernlochtiefe t (zylindrisch)', z(t, 1), 'mm', 'haupt'], ['+ Bohrerspitze 118°', z(spitze, 1), 'mm'],
          K > 0 ? ['Schraubenlänge (Normlänge)', l ? z(l) : '> 300', 'mm', 'ok'] : null, K > 0 && l ? ['Einschraubtiefe tatsächlich', z(l - K, 1), 'mm'] : null])}
        ${skizzeSackloch(r)}
        <ul class="hinweise">${ersatz ? '<li>Für diese Festigkeitsklasse ist der Werkstoff nicht empfehlenswert – Wert der Klasse 8.8 angezeigt. Besser Gewindeeinsatz (Helicoil) oder Durchgangsverschraubung.</li>' : ''}
        <li>Richtwerte für Regelgewinde, volle Ausnutzung der Schraube. Bei Feingewinde und dynamischer Last größere Tiefe wählen; verbindlich nach VDI 2230.</li>
        <li>Bohrtiefe zylindrisch = Gewindetiefe + Gewindeauslauf; in der Zeichnung z. B. „M8 × 16 / Ø6,8 × 22“.</li></ul></div>
        <div class="karte"><h2>Einschraubtiefe als Vielfaches von d</h2>${tabelle([{ t: 'Werkstoff', links: true }, '8.8', '10.9', '12.9'], EINSCHRAUB.map(x => [esc(x[0]), x[1] ? z(x[1], 2) + ' d' : '–', x[2] ? z(x[2], 2) + ' d' : '–', x[3] ? z(x[3], 2) + ' d' : '–']), Number(st.ws), true)}</div>`;
    };
    $('#sl-g', el).onchange = e => { st.wahl = e.target.value; speichern(); rechne(); };
    $('#sl-w', el).onchange = e => { st.ws = Number(e.target.value); speichern(); rechne(); };
    zahlBinden(el, 'sl-k', v => { st.klemm = v; speichern(); rechne(); });
    beiKlick(el, { chip: (n, v) => { st.fk = v; speichern(); $$('[data-chips="fk"] .chip', el).forEach(c => c.classList.toggle('aktiv', c.dataset.v === v)); rechne(); },
      zeile: i => { st.ws = i; $('#sl-w', el).value = i; speichern(); rechne(); } });
    rechne();
  }
});

/* ------------------------------------------------------------------ Schlüsselweiten */
function skizzeSechskant(s) {
  const R = 70, cx = 110, cy = 100; const pkt = [...Array(6)].map((_, i) => { const a = Math.PI / 6 + i * Math.PI / 3; return [cx + R * Math.cos(a), cy + R * Math.sin(a)]; });
  const sh = R * Math.cos(Math.PI / 6);
  return `<svg class="skizze" viewBox="0 0 340 200" role="img" aria-label="Sechskant mit Schlüsselweite und Eckmaß">
    <polygon points="${pkt.map(p => p.join(',')).join(' ')}" fill="#dbeafe" stroke="#2563eb" stroke-width="2"/><circle cx="${cx}" cy="${cy}" r="28" fill="#fff" stroke="#2563eb" stroke-width="1.5"/>
    <line x1="${cx - sh}" y1="${cy + R + 14}" x2="${cx + sh}" y2="${cy + R + 14}" stroke="#0f172a"/><path d="M${cx - sh} ${cy + R + 14}l7-3v6zM${cx + sh} ${cy + R + 14}l-7-3v6z" fill="#0f172a"/>
    <line x1="${cx - sh}" y1="${cy}" x2="${cx - sh}" y2="${cy + R + 18}" stroke="#94a3b8" stroke-dasharray="3 2"/><line x1="${cx + sh}" y1="${cy}" x2="${cx + sh}" y2="${cy + R + 18}" stroke="#94a3b8" stroke-dasharray="3 2"/>
    <text x="${cx}" y="${cy + R + 30}" text-anchor="middle" font-size="13">s = ${z(s)}</text>
    <line x1="${cx}" y1="${cy - R}" x2="${cx}" y2="${cy + R}" stroke="#ea580c" stroke-dasharray="5 3"/>
    <text x="${cx + 10}" y="${cy - R + 18}" font-size="13" fill="#ea580c">e = ${z(s * 2 / Math.sqrt(3), 2)}</text>
    <g font-size="12.5" fill="#334155"><text x="220" y="70">e = s · 2/√3</text><text x="220" y="92">e ≈ 1,155 · s</text><text x="220" y="114">Fläche = 0,866 · s²</text></g></svg>`;
}
SEITEN.push({
  id: 'schluesselweiten', gruppe: G1, titel: 'Schlüsselweiten', kurz: 'Sechskant ISO/DIN, Innensechskant, Torx, Kopf- und Mutterhöhen, Eckmaß',
  such: 'sw schlüsselweite sechskant innensechskant inbus torx eckmaß mutter iso 4017 iso 4032 din 933 din 934 kopfhöhe',
  text: 'Schlüsselweiten für Sechskantschrauben und -muttern (ISO und alte DIN), Innensechskant für Zylinder-, Senk-, Linsenkopfschrauben und Gewindestifte sowie Torx-Größen.',
  init(el) {
    const st = zustand('schluesselweiten', { wahl: 'M8', s: 13 });
    const zeichne = () => {
      const i = Math.max(0, SECHSKANT.findIndex(x => x[0] === st.wahl)); const k = SECHSKANT[i]; st.wahl = k[0];
      const a = ANTRIEBE.find(x => x[0] === st.wahl);
      el.innerHTML = `<div class="raster breit-links"><div class="spalte"><div class="karte"><h2>Gewinde</h2>
        <div class="kachel-liste">${kacheln('wahl', SECHSKANT.map(x => ({ v: x[0], b: x[0], s: 'SW ' + z(x[1]), mitte: true })), st.wahl, 'eng')}</div></div>
        <div class="karte"><h2>Eckmaß aus Schlüsselweite</h2>${zahlFeld('sw-s', 'Schlüsselweite s', st.s, 'mm', 2, 100, 0.5)}<div id="sw-calc" style="margin-top:12px"></div></div></div>
        <div class="spalte"><div class="karte"><div class="detail-kopf"><div><h3>${esc(k[0])}</h3><p>Sechskantschraube ISO 4017/4014 · Mutter ISO 4032</p></div><span class="abzeichen">SW ${z(k[1])}</span></div>
        ${werte([['SW Sechskant ISO', z(k[1]), 'mm', 'haupt'], ['SW nach alter DIN', z(k[2]), 'mm', k[1] !== k[2] ? 'warn' : ''], ['Kopfhöhe k', z(k[3], 1), 'mm'], ['Mutterhöhe m (ISO 4032)', z(k[4], 1), 'mm'], ['Eckmaß e (theor.)', z(k[1] * 2 / Math.sqrt(3), 2), 'mm']])}
        ${k[1] !== k[2] ? hinweis(`Achtung: Bei ${k[0]} unterscheiden sich ISO (SW ${z(k[1])}) und alte DIN 933/934 (SW ${z(k[2])}).`) : ''}
        ${a ? `<p class="abschnitt">Innensechskant / Torx</p>${werte([['ISO 4762 (DIN 912)', a[1] === '–' ? '–' : 'SW ' + z(a[1]), ''], ['DIN 7984 (niedrig)', a[2] === '–' ? '–' : 'SW ' + z(a[2]), ''], ['ISO 10642 (Senkkopf)', a[3] === '–' ? '–' : 'SW ' + z(a[3]), ''], ['ISO 7380 (Linsenkopf)', a[4] === '–' ? '–' : 'SW ' + z(a[4]), ''], ['Gewindestift ISO 4026–4029', a[5] === '–' ? '–' : 'SW ' + z(a[5]), ''], ['Torx ISO 14579', a[6], '']])}` : ''}</div>
        <div class="karte"><h2>Übersicht</h2>${tabelle([{ t: 'Gewinde', links: true }, 'SW ISO', 'SW DIN', 'k', 'm', 'ISO 4762', 'ISO 10642', 'Torx'],
          SECHSKANT.map(x => { const b = ANTRIEBE.find(y => y[0] === x[0]); return [x[0], z(x[1]), x[1] !== x[2] ? `<b style="color:var(--orange)">${z(x[2])}</b>` : z(x[2]), z(x[3], 1), z(x[4], 1), b ? z(b[1]) : '–', b ? (b[3] === '–' ? '–' : z(b[3])) : '–', b ? b[6] : '–']; }), i, true, true)}</div></div></div>`;
      const calc = () => $('#sw-calc', el).innerHTML = skizzeSechskant(st.s);
      zahlBinden(el, 'sw-s', v => { st.s = v; speichern(); calc(); }); calc();
    };
    beiKlick(el, { kachel: (n, v) => { st.wahl = v; speichern(); zeichne(); }, zeile: i => { st.wahl = SECHSKANT[i][0]; speichern(); zeichne(); } });
    zeichne();
  }
});

/* ------------------------------------------------------------------ Anziehdrehmomente */
SEITEN.push({
  id: 'anziehmomente', gruppe: G1, titel: 'Anziehdrehmomente & Festigkeitsklassen', kurz: 'Richtwerte nach VDI 2230 (µ = 0,12), Klassen 4.6 … 12.9, A2/A4',
  such: 'anzugsmoment drehmoment schraube vdi 2230 8.8 10.9 12.9 festigkeitsklasse a2-70 a4-80 iso 898',
  text: 'Anziehdrehmomente für Schaftschrauben mit Regelgewinde (VDI 2230, Gesamtreibungszahl µ = 0,12, 90 % Ausnutzung der Streckgrenze) und Kennwerte der Festigkeitsklassen.',
  init(el) {
    const st = zustand('anziehmomente', { wahl: 'M8', fk: '8.8' });
    const zeichne = () => {
      const i = Math.max(0, ANZIEH.findIndex(x => x[0] === st.wahl)); const a = ANZIEH[i]; st.wahl = a[0];
      const fi = { '8.8': 1, '10.9': 2, '12.9': 3 }[st.fk];
      el.innerHTML = `<div class="raster breit-links"><div class="spalte"><div class="karte"><h2>Auswahl</h2>${chips('fk', ['8.8', '10.9', '12.9'], st.fk)}<div style="height:14px"></div>
        ${kacheln('wahl', ANZIEH.map(x => ({ v: x[0], b: x[0], s: z(x[fi], 1) + ' Nm', mitte: true })), st.wahl, 'eng')}</div>
        <div class="karte"><h2>Festigkeitsklassen</h2>${tabelle([{ t: 'Klasse', links: true }, 'Rm', 'Re / Rp0,2', { t: 'Hinweis', links: true, umbruch: true }], FESTIGKEITSKLASSEN.map(f => [f[0], z(f[1]), z(f[2]), esc(f[3])]), FESTIGKEITSKLASSEN.findIndex(f => f[0] === st.fk))}
        <p class="unter" style="margin-top:8px">Bedeutung 8.8: Rm = 8 · 100 = 800 N/mm², Re = 0,8 · 800 = 640 N/mm².</p></div></div>
        <div class="spalte"><div class="karte"><div class="detail-kopf"><div><h3>${esc(a[0])} · ${esc(st.fk)}</h3><p>Schaftschraube, Regelgewinde, µ<sub>G</sub> = µ<sub>K</sub> = 0,12</p></div><span class="abzeichen">${z(a[fi], 1)} Nm</span></div>
        ${werte([['Klasse 8.8', z(a[1], 1), 'Nm', st.fk === '8.8' ? 'haupt' : ''], ['Klasse 10.9', z(a[2], 1), 'Nm', st.fk === '10.9' ? 'haupt' : ''], ['Klasse 12.9', z(a[3], 1), 'Nm', st.fk === '12.9' ? 'haupt' : ''], ['Edelstahl A2-70 (≈)', z(a[1] * 0.7, 1), 'Nm']])}
        <ul class="hinweise"><li>Richtwerte für geölte, unbeschichtete oder phosphatierte Schrauben. Zinklamelle/verzinkt: Herstellerangaben (µ oft 0,09–0,14).</li>
        <li>Alu- und Kunststoffbauteile: Flächenpressung unter dem Kopf prüfen, ggf. Scheibe vorsehen. Edelstahl A2/A4: Wert ist eine grobe Näherung (≈ 70 % von 8.8), Gefahr des Fressens – Gleitmittel verwenden.</li>
        <li>Für eine genaue Auslegung mit Klemmkraft und Vorspannkraft: Schraubenberechnung im EngineeringCenter.</li></ul></div>
        <div class="karte"><h2>Tabelle Anziehdrehmomente (Nm)</h2>${tabelle([{ t: 'Gewinde', links: true }, '8.8', '10.9', '12.9'], ANZIEH.map(x => [x[0], z(x[1], 1), z(x[2], 1), z(x[3], 1)]), i, true)}</div></div></div>`;
    };
    beiKlick(el, { chip: (n, v) => { st.fk = v; speichern(); zeichne(); }, kachel: (n, v) => { st.wahl = v; speichern(); zeichne(); }, zeile: (i) => { if (i < ANZIEH.length) { st.wahl = ANZIEH[i][0]; speichern(); zeichne(); } } });
    zeichne();
  }
});

/* ------------------------------------------------------------------ Normteile */
SEITEN.push({
  id: 'normteile', gruppe: G1, titel: 'Normteile DIN ↔ ISO', kurz: 'Gegenüberstellung alter DIN- und neuer ISO-Nummern, Scheiben, Stifte',
  such: 'din iso umschlüsselung din 912 din 933 din 934 din 125 din 7991 scheiben zylinderstift spannstift passstift',
  text: 'Welche ISO-Norm ersetzt welche DIN-Norm? Dazu Scheibenmaße nach ISO 7089/7093 und Zylinderstifte.',
  init(el) {
    const st = zustand('normteile', { suche: '' });
    el.innerHTML = `<div class="karte"><h2>DIN ↔ ISO</h2><div class="feld" style="max-width:420px;margin-bottom:14px"><input id="nt-s" class="eingabe voll" type="search" placeholder="Filtern: 912, Senkschraube, Scheibe …" value="${esc(st.suche)}" aria-label="Normteile filtern"></div><div id="nt-tab"></div></div>
      <div class="raster" style="margin-top:20px"><div class="karte"><h2>Scheiben ISO 7089 / ISO 7093</h2>${tabelle([{ t: 'Für', links: true }, 'd₁', 'd₂ normal', 'h', 'd₂ groß', 'h groß'], SCHEIBEN.map(s => [s[0], z(s[1], 1), z(s[2]), z(s[3], 1), z(s[4]), z(s[5], 1)]))}
      <p class="unter" style="margin-top:8px">ISO 7089 (ex DIN 125-A) normale Reihe, ISO 7093 (ex DIN 9021) große Reihe. Härteklasse 200 HV für 8.8, 300 HV für 10.9.</p></div>
      <div class="karte"><h2>Zylinderstifte ISO 8734 / ISO 2338</h2>${tabelle([{ t: 'd (m6)', links: true }, { t: 'Bohrung', links: true }, 'typ. Längen'], STIFTE.map(s => [z(s[0], 1), s[1], s[2]]))}
      <p class="unter" style="margin-top:8px">ISO 8734 (ex DIN 6325): gehärtet, m6 – für Passstiftverbindungen in Stahl. ISO 2338 (ex DIN 7): ungehärtet, m6/h8. Mit Innengewinde (zum Ziehen aus Sacklöchern): ISO 8735.</p></div></div>`;
    const filter = () => {
      const q = st.suche.trim().toLowerCase();
      const liste = DIN_ISO.filter(d => !q || (d.join(' ')).toLowerCase().includes(q));
      $('#nt-tab', el).innerHTML = liste.length ? tabelle([{ t: 'DIN (alt)', links: true }, { t: 'ISO / EN ISO', links: true }, { t: 'Benennung', links: true, umbruch: true }], liste.map(d => [`<b>${esc(d[0])}</b>`, esc(d[1]), esc(d[2])])) : '<p class="unter">Keine Norm gefunden.</p>';
    };
    $('#nt-s', el).addEventListener('input', e => { st.suche = e.target.value; speichern(); filter(); });
    filter();
  }
});
