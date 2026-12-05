/* TechHub – Gruppe „Toleranzen & Oberflächen“ */
const G2 = 'Toleranzen & Oberflächen';

/* ------------------------------------------------------------------ ISO 286 Rechenkern */
function bereich(N) {
  if (!(N > 0 && N <= 500)) return null;
  const f = NENN_GRENZEN.findIndex(g => N <= g);
  return { f, h: HAUPT_ZU_FEIN[f] };
}
function itWert(b, grad) { return IT[b.h][grad - 1]; }
function grundWelle(b, buchst) {
  const t = WELLE_GA[buchst]; if (!t) return null;
  return t.f ? t.f[b.f] : t.h[b.h];
}
/* liefert {o, u} in µm oder {fehler} */
function welle(N, buchst, grad) {
  const b = bereich(N); if (!b) return { fehler: 'Nennmaß außerhalb 1 … 500 mm' };
  const it = itWert(b, grad);
  if (buchst === 'js') return { o: it / 2, u: -it / 2, it };
  if (buchst === 'j') { if (!WELLE_J[grad]) return { fehler: 'j nur für Grad 5, 6, 7 definiert' }; const u = WELLE_J[grad][b.h]; return { o: u + it, u, it }; }
  if (buchst === 'k') { const u = grad >= 4 && grad <= 7 ? WELLE_GA.k.h[b.h] : 0; return { o: u + it, u, it }; }
  const ga = grundWelle(b, buchst);
  if (ga == null) return { fehler: `${buchst} ist für dieses Nennmaß nicht genormt` };
  if ('abcdefgh'.includes(buchst)) return { o: ga, u: ga - it, it };
  return { o: ga + it, u: ga, it };
}
function bohrung(N, B, grad) {
  const b = bereich(N); if (!b) return { fehler: 'Nennmaß außerhalb 1 … 500 mm' };
  const it = itWert(b, grad); const kl = B.toLowerCase();
  const delta = b.h === 0 || grad < 3 ? 0 : itWert(b, grad) - itWert(b, grad - 1);
  if (kl === 'js') return { o: it / 2, u: -it / 2, it };
  if ('abcdefgh'.includes(kl)) { const ei = -grundWelle(b, kl); return { o: ei + it, u: ei, it }; }
  if (kl === 'j') { if (!BOHRUNG_J[grad]) return { fehler: 'J nur für Grad 6, 7, 8 definiert' }; const o = BOHRUNG_J[grad][b.h]; return { o, u: o - it, it }; }
  if (kl === 'k') { const o = grad <= 8 ? -WELLE_GA.k.h[b.h] + delta : 0; return { o, u: o - it, it }; }
  if (kl === 'm') { const m = WELLE_GA.m.h[b.h]; const o = grad <= 8 ? -m + delta : -m; return { o, u: o - it, it }; }
  if (kl === 'n') { const n = WELLE_GA.n.h[b.h]; const o = b.h === 0 ? -4 : grad <= 8 ? -n + delta : 0; return { o, u: o - it, it }; }
  const ga = grundWelle(b, kl); if (ga == null) return { fehler: `${B} ist für dieses Nennmaß nicht genormt` };
  const o = grad <= 7 ? -ga + delta : -ga; return { o, u: o - it, it };
}
function mmAb(um) { if (Math.abs(um) < 1e-9) return '0'; const t = Math.abs(um) % 1 ? 4 : 3; return (um > 0 ? '+' : '−') + zf(Math.abs(um) / 1000, t); }
function passungsart(bo, we) {
  const max = bo.o - we.u, min = bo.u - we.o;
  if (min >= 0) return { art: 'Spielpassung', kl: 'gruen', max, min };
  if (max <= 0) return { art: 'Übermaßpassung', kl: 'rot', max, min };
  return { art: 'Übergangspassung', kl: 'gelb', max, min };
}
function miniPassung(N, B, bg, w, wg) {
  const bo = bohrung(N, B, bg), we = welle(N, w, wg); if (bo.fehler || we.fehler) return '';
  const m = Math.max(Math.abs(bo.o), Math.abs(bo.u), Math.abs(we.o), Math.abs(we.u), 1); const s = 13 / m; const y = v => 16 - v * s;
  return `<svg class="mini" width="58" height="32" viewBox="0 0 58 32" aria-hidden="true"><line x1="2" y1="16" x2="56" y2="16" stroke="#94a3b8" stroke-dasharray="3 2"/>
    <rect x="8" y="${y(bo.o)}" width="18" height="${Math.max(1.5, (bo.o - bo.u) * s)}" rx="1.5" fill="#bfdbfe" stroke="#2563eb"/>
    <rect x="32" y="${y(we.o)}" width="18" height="${Math.max(1.5, (we.o - we.u) * s)}" rx="1.5" fill="#fed7aa" stroke="#ea580c"/></svg>`;
}
function skizzeToleranzfeld(N, bName, bo, wName, we) {
  const W = 640, H = 300, x0 = 80, mitte = 150;
  const vals = [bo.o, bo.u, we.o, we.u, 0]; const mx = Math.max(...vals), mn = Math.min(...vals); const span = Math.max(mx - mn, 1);
  const s = 200 / span; const y = v => 50 + (mx - v) * s;
  const box = (x, o, u, farbe, rand, name) => `<rect x="${x}" y="${y(o)}" width="150" height="${Math.max(2, (o - u) * s)}" rx="4" fill="${farbe}" stroke="${rand}" stroke-width="2"/>
    <text x="${x + 75}" y="${(y(o) + y(u)) / 2 + 5}" text-anchor="middle" font-size="15" font-weight="700" fill="${rand}">${name}</text>
    <text x="${x + 158}" y="${y(o) + 5}" font-size="13" fill="#0f172a">${vz(o, 1)}</text><text x="${x + 158}" y="${y(u) + 5}" font-size="13" fill="#0f172a">${vz(u, 1)}</text>`;
  const ticks = [];
  const schritt = [1, 2, 5, 10, 20, 25, 50, 100, 200, 250, 500, 1000].find(t => span / t <= 8) || 1000;
  for (let v = Math.ceil(mn / schritt) * schritt; v <= mx; v += schritt) ticks.push(`<line x1="${x0 - 6}" y1="${y(v)}" x2="${x0}" y2="${y(v)}" stroke="#94a3b8"/><text x="${x0 - 10}" y="${y(v) + 4}" text-anchor="end" font-size="11.5" fill="#64748b">${vz(v, 0)}</text>`);
  return `<svg class="skizze" viewBox="0 0 ${W} ${H}" role="img" aria-label="Toleranzfelder relativ zur Nulllinie">
    <line x1="${x0}" y1="40" x2="${x0}" y2="262" stroke="#cbd5e1"/>${ticks.join('')}
    <line x1="${x0}" y1="${y(0)}" x2="${W - 20}" y2="${y(0)}" stroke="#0f172a" stroke-width="1.5"/>
    <text x="${W - 22}" y="${y(0) - 7}" text-anchor="end" font-size="12" fill="#0f172a">Nulllinie = Nennmaß ${z(N, 3)} mm</text>
    ${box(x0 + 40, bo.o, bo.u, '#dbeafe', '#2563eb', bName)}${box(x0 + 40 + 230, we.o, we.u, '#ffedd5', '#ea580c', wName)}
    <text x="${x0 + 115}" y="${H - 14}" text-anchor="middle" font-size="12.5" fill="#2563eb">Bohrung</text><text x="${x0 + 345}" y="${H - 14}" text-anchor="middle" font-size="12.5" fill="#ea580c">Welle</text>
    <text x="16" y="24" font-size="11.5" fill="#64748b">Abmaße in µm</text></svg>`;
}

SEITEN.push({
  id: 'passungen', gruppe: G2, titel: 'Passungsrechner ISO 286', kurz: 'Bewährte Passungen oder frei wählen: Abmaße, Grenzmaße, Spiel/Übermaß, Skizze',
  such: 'passung iso 286 toleranz h7 g6 spiel übermaß übergang presspassung einheitsbohrung einheitswelle it grundtoleranz abmaß',
  text: 'Grenzabmaße, Höchst- und Mindestmaße, Spiel bzw. Übermaß und Toleranzfelder nach ISO 286 für 1 … 500 mm – aus bewährten Passungen auswählen oder Bohrung und Welle frei kombinieren (A … Z / a … z, IT1 … IT18).',
  init(el) {
    const st = zustand('passungen', { N: 25, modus: 'EB', bb: 'H', bg: 7, wb: 'g', wg: 6 });
    el.innerHTML = `<div class="raster"><div class="spalte"><div class="karte klebend"><h2>Eingaben</h2><div class="formular">
      ${zahlFeld('pa-n', 'Nennmaß', st.N, 'mm', 1, 500, 1, 'Gültig von 1 bis 500 mm (Tabellen ISO 286-1/-2).')}
      <div class="feld"><span class="feld-titel">Passungssystem</span>${chips('modus', [['EB', 'Einheitsbohrung H'], ['EW', 'Einheitswelle h'], ['frei', 'Frei wählen']], st.modus)}</div>
      <div id="pa-auswahl"></div></div></div></div><div class="spalte" id="pa-erg"></div></div>`;
    const grade = [...Array(18)].map((_, i) => i + 1);
    const auswahl = () => {
      const a = $('#pa-auswahl', el);
      if (st.modus === 'frei') {
        a.innerHTML = `<div class="feld"><span class="feld-titel">Bohrung</span><div class="zwei"><select id="pa-bb" aria-label="Grundabmaß Bohrung">${BUCHSTABEN_BOHRUNG.map(b => `<option ${b === st.bb ? 'selected' : ''}>${b}</option>`).join('')}</select>
          <select id="pa-bg" aria-label="Toleranzgrad Bohrung">${grade.map(g => `<option value="${g}" ${g === Number(st.bg) ? 'selected' : ''}>IT${g}</option>`).join('')}</select></div></div>
          <div class="feld"><span class="feld-titel">Welle</span><div class="zwei"><select id="pa-wb" aria-label="Grundabmaß Welle">${BUCHSTABEN_WELLE.map(b => `<option ${b === st.wb ? 'selected' : ''}>${b}</option>`).join('')}</select>
          <select id="pa-wg" aria-label="Toleranzgrad Welle">${grade.map(g => `<option value="${g}" ${g === Number(st.wg) ? 'selected' : ''}>IT${g}</option>`).join('')}</select></div></div>
          <p class="unter">Übliche Grade: Bohrung IT6–IT11, Welle IT5–IT11. j/J nur in Grad 5–8 genormt.</p>`;
        ['bb', 'bg', 'wb', 'wg'].forEach(k => $('#pa-' + k, a).onchange = e => { st[k] = k.endsWith('g') ? Number(e.target.value) : e.target.value; speichern(); rechne(); });
        return;
      }
      const tab = st.modus === 'EB' ? PASSUNGEN_EB : PASSUNGEN_EW; const farbe = { Spiel: '#16a34a', 'Übergang': '#ca8a04', 'Übermaß': '#dc2626' };
      a.innerHTML = Object.entries(tab).map(([art, liste]) => `<div><div class="gruppen-titel" style="--punkt:${farbe[art]}">${art === 'Übergang' ? 'Übergangs' : art}passungen</div>
        ${kacheln('fav', liste.map(p => { const [B, bg] = [p[0].replace(/\d+/, ''), Number(p[0].replace(/\D+/, ''))], [w, wg] = [p[1].replace(/\d+/, ''), Number(p[1].replace(/\D+/, ''))];
          return { v: p[0] + '/' + p[1], b: p[0] + '/' + p[1], s: p[2], bild: miniPassung(st.N, B, bg, w, wg), mitte: true }; }), `${st.bb}${st.bg}/${st.wb}${st.wg}`, 'weit')}</div>`).join('');
    };
    const rechne = () => {
      const N = st.N; const bo = bohrung(N, st.bb, Number(st.bg)), we = welle(N, st.wb, Number(st.wg));
      const bN = `${st.bb}${st.bg}`, wN = `${st.wb}${st.wg}`; const erg = $('#pa-erg', el);
      if (bo.fehler || we.fehler) { erg.innerHTML = `<div class="karte"><div class="detail-kopf"><div><h3>${z(N, 3)} ${bN}/${wN}</h3></div><span class="abzeichen rot">nicht genormt</span></div>${hinweis(esc(bo.fehler || we.fehler))}</div>`; return; }
      const p = passungsart(bo, we); const tab = [...Object.values(PASSUNGEN_EB).flat(), ...Object.values(PASSUNGEN_EW).flat()].find(x => x[0] === bN && x[1] === wN);
      const mm = v => zf(N + v / 1000, 3);
      const spiel = p.art === 'Spielpassung', ueber = p.art === 'Übermaßpassung';
      erg.innerHTML = `<div class="karte"><div class="detail-kopf"><div><h3>${z(N, 3)} ${bN}/${wN}</h3><p>${tab ? esc(tab[2]) + ' – ' + esc(tab[3]) : 'Freie Kombination'}</p></div><span class="abzeichen ${p.kl}">${p.art}</span></div>
        <div class="zwei" style="gap:16px">
        <div><p class="abschnitt" style="color:#2563eb">Bohrung ${bN}</p>${werte([['Oberes Abmaß ES', vz(bo.o), 'µm'], ['Unteres Abmaß EI', vz(bo.u), 'µm'], ['Höchstmaß', mm(bo.o), 'mm'], ['Mindestmaß', mm(bo.u), 'mm'], ['Toleranz T', z(bo.it, 1), 'µm']])}</div>
        <div><p class="abschnitt" style="color:#ea580c">Welle ${wN}</p>${werte([['Oberes Abmaß es', vz(we.o), 'µm'], ['Unteres Abmaß ei', vz(we.u), 'µm'], ['Höchstmaß', mm(we.o), 'mm'], ['Mindestmaß', mm(we.u), 'mm'], ['Toleranz T', z(we.it, 1), 'µm']])}</div></div>
        <p class="abschnitt">Passung</p>${werte([
          [ueber ? 'Mindestübermaß' : 'Höchstspiel', ueber ? z(-p.max, 1) : vz(p.max), 'µm', 'haupt'],
          [spiel ? 'Mindestspiel' : 'Höchstübermaß', spiel ? vz(p.min) : z(-p.min, 1), 'µm', 'haupt'],
          ['Passtoleranz', z(bo.it + we.it, 1), 'µm'], ['Zeichnungsangabe', `${z(N, 3)} ${bN}/${wN}`, '']])}
        </div><div class="karte"><h2>Toleranzfelder</h2>${skizzeToleranzfeld(N, bN, bo, wN, we)}</div>
        <div class="karte"><h2>Grenzabmaße als Zeichnungseintrag</h2>${werte([['Bohrung', `Ø${z(N, 3)} <small>${mmAb(bo.o)} / ${mmAb(bo.u)}</small>`, ''], ['Welle', `Ø${z(N, 3)} <small>${mmAb(we.o)} / ${mmAb(we.u)}</small>`, '']])}
        <ul class="hinweise"><li>Abmaße aus den Tabellen der ISO 286-1/-2 (Grundtoleranzen und Grundabmaße). Bei Übermaßpassungen Fügetemperatur und Fugendruck prüfen (Pressverband im EngineeringCenter).</li></ul></div>`;
    };
    zahlBinden(el, 'pa-n', v => { if (v >= 1 && v <= 500) { st.N = v; speichern(); if (st.modus !== 'frei') auswahl(); rechne(); } });
    beiKlick(el, {
      chip: (n, v) => { st.modus = v; if (v === 'EB' && st.bb !== 'H') Object.assign(st, { bb: 'H', bg: 7, wb: 'g', wg: 6 }); if (v === 'EW' && st.wb !== 'h') Object.assign(st, { bb: 'G', bg: 7, wb: 'h', wg: 6 });
        speichern(); $$('[data-chips="modus"] .chip', el).forEach(c => c.classList.toggle('aktiv', c.dataset.v === v)); auswahl(); rechne(); },
      kachel: (n, v) => { const [b, w] = v.split('/'); Object.assign(st, { bb: b.replace(/\d+/, ''), bg: Number(b.replace(/\D+/, '')), wb: w.replace(/\d+/, ''), wg: Number(w.replace(/\D+/, '')) }); speichern();
        $$('[data-kacheln="fav"] .kachel', el).forEach(k => k.classList.toggle('aktiv', k.dataset.v === v)); rechne(); }
    });
    auswahl(); rechne();
  }
});

/* ------------------------------------------------------------------ ISO 2768 */
function suche2768(tab, wert) { return tab.grenzen.findIndex(([a, b]) => wert > a && wert <= b || (a === 0.5 && wert >= 0.5 && wert <= b)); }
SEITEN.push({
  id: 'allgemeintoleranzen', gruppe: G2, titel: 'Allgemeintoleranzen ISO 2768', kurz: 'Längen, Radien, Winkel (f/m/c/v) und Form/Lage (H/K/L)',
  such: 'iso 2768 allgemeintoleranz freimaßtoleranz mk mh fh ebenheit rechtwinkligkeit symmetrie lauf',
  text: 'Grenzabmaße für Maße ohne Toleranzangabe nach ISO 2768-1 (Längen, Radien/Fasen, Winkel) und Allgemeintoleranzen für Form und Lage nach ISO 2768-2. Typische Angabe im Schriftfeld: ISO 2768-mK.',
  init(el) {
    const st = zustand('allgemeintoleranzen', { L: 50, k1: 'm', k2: 'K' });
    el.innerHTML = `<div class="raster"><div class="spalte"><div class="karte klebend"><h2>Eingaben</h2><div class="formular">
      ${zahlFeld('at-l', 'Nennmaß', st.L, 'mm', 0.5, 4000, 0.5)}
      <div class="feld"><span class="feld-titel">Toleranzklasse ISO 2768-1</span>${chips('k1', [['f', 'f – fein'], ['m', 'm – mittel'], ['c', 'c – grob'], ['v', 'v – sehr grob']], st.k1)}</div>
      <div class="feld"><span class="feld-titel">Toleranzklasse ISO 2768-2</span>${chips('k2', [['H', 'H'], ['K', 'K'], ['L', 'L']], st.k2)}</div></div></div></div><div class="spalte" id="at-erg"></div></div>`;
    const rechne = () => {
      const L = st.L, k = st.k1, k2 = st.k2;
      const iL = suche2768(ISO2768_LAENGE, L), iR = ISO2768_RADIUS.grenzen.findIndex(([a, b]) => L >= a && L <= b), iW = ISO2768_WINKEL.grenzen.findIndex(([a, b]) => L > a && L <= b);
      const tL = iL >= 0 ? ISO2768_LAENGE[k][iL] : null, tR = iR >= 0 ? ISO2768_RADIUS[k][iR] : null, tW = iW >= 0 ? ISO2768_WINKEL[k][iW] : null;
      const f2 = (t) => { const i = t.grenzen.findIndex(([a, b]) => L > a && L <= b); return i >= 0 ? t[k2][i] : null; };
      $('#at-erg', el).innerHTML = `<div class="karte"><div class="detail-kopf"><div><h3>${z(L, 2)} mm · ISO 2768-${k}${k2}</h3><p>Grenzabmaße für nicht tolerierte Maße</p></div><span class="abzeichen">${tL != null ? '± ' + z(tL, 2) + ' mm' : 'nicht festgelegt'}</span></div>
        ${werte([['Längenmaß', tL != null ? '± ' + z(tL, 2) : '–', 'mm', 'haupt'], ['Radius / Fasenhöhe', tR != null ? '± ' + z(tR, 1) : '–', 'mm'], ['Winkel (kürzerer Schenkel = Nennmaß)', tW || '–', ''],
          ['Geradheit / Ebenheit', z(f2(ISO2768_2.eben), 2) , 'mm'], ['Rechtwinkligkeit (kürzerer Schenkel)', z(f2(ISO2768_2.recht), 2), 'mm'], ['Symmetrie', z(f2(ISO2768_2.sym), 2), 'mm'], ['Lauf (Rund-/Planlauf)', z(ISO2768_2.lauf[k2], 2), 'mm']])}
        ${tL != null ? `<p class="unter" style="margin-top:12px">Grenzmaße: ${zf(L - tL, 2)} … ${zf(L + tL, 2)} mm</p>` : ''}</div>
        <div class="karte"><h2>ISO 2768-1 Längenmaße (± mm)</h2>${tabelle([{ t: 'Nennmaß', links: true }, 'f', 'm', 'c', 'v'], ISO2768_LAENGE.grenzen.map(([a, b], i) => [`${z(a)} … ${z(b)}`, ...['f', 'm', 'c', 'v'].map(c => ISO2768_LAENGE[c][i] != null ? z(ISO2768_LAENGE[c][i], 2) : '–')]), iL)}
        <p class="abschnitt">Winkel nach Länge des kürzeren Schenkels</p>${tabelle([{ t: 'Schenkel', links: true }, 'f / m', 'c', 'v'], ISO2768_WINKEL.grenzen.map(([a, b], i) => [b === Infinity ? `über ${a}` : `${z(a)} … ${z(b)}`, ISO2768_WINKEL.m[i], ISO2768_WINKEL.c[i], ISO2768_WINKEL.v[i]]), iW)}
        <p class="abschnitt">ISO 2768-2 Geradheit und Ebenheit (mm)</p>${tabelle([{ t: 'Nennmaß', links: true }, 'H', 'K', 'L'], ISO2768_2.eben.grenzen.map(([a, b], i) => [`${z(a)} … ${z(b)}`, z(ISO2768_2.eben.H[i], 2), z(ISO2768_2.eben.K[i], 2), z(ISO2768_2.eben.L[i], 2)]))}
        <ul class="hinweise"><li>Die Allgemeintoleranz gilt nur, wenn sie im Schriftfeld steht (z. B. „ISO 2768-mK“). Für Schweißkonstruktionen gilt stattdessen ISO 13920, für Gussteile ISO 8062.</li></ul></div>`;
    };
    zahlBinden(el, 'at-l', v => { st.L = v; speichern(); rechne(); });
    beiKlick(el, { chip: (n, v) => { st[n] = v; speichern(); $$(`[data-chips="${n}"] .chip`, el).forEach(c => c.classList.toggle('aktiv', c.dataset.v === v)); rechne(); } });
    rechne();
  }
});

/* ------------------------------------------------------------------ Oberflächen */
function skizzeOberflaechensymbol() {
  return `<svg class="skizze" viewBox="0 0 520 190" role="img" aria-label="Oberflächensymbol nach ISO 1302 / ISO 21920 mit Positionen a bis e">
    <g stroke="#0f172a" stroke-width="2" fill="none"><path d="M30 110 L50 140 L95 50 L230 50"/><path d="M38 122 L62 122"/></g>
    <g font-size="13" fill="#2563eb"><text x="108" y="44">a  Rauheitskenngröße + Wert, z. B. Ra 1,6</text><text x="108" y="70" fill="#64748b">b  zweite Anforderung</text>
    <text x="236" y="54" fill="#64748b">c  Fertigungsverfahren (geschliffen)</text><text x="16" y="168" fill="#64748b">d  Rillenrichtung</text><text x="70" y="148" fill="#64748b">e  Bearbeitungszugabe</text></g>
    <g transform="translate(350 90)"><g stroke="#0f172a" stroke-width="2" fill="none"><path d="M0 40 L14 60 L44 0"/></g><text x="-10" y="84" font-size="12" fill="#334155">beliebig</text></g>
    <g transform="translate(410 90)"><g stroke="#0f172a" stroke-width="2" fill="none"><path d="M0 40 L14 60 L44 0"/><path d="M0 40 L28 40"/></g><text x="-14" y="84" font-size="12" fill="#334155">abtragend</text></g>
    <g transform="translate(470 90)"><g stroke="#0f172a" stroke-width="2" fill="none"><path d="M0 40 L14 60 L44 0"/><circle cx="14" cy="44" r="7"/></g><text x="-22" y="84" font-size="12" fill="#334155">nicht abtragend</text></g></svg>`;
}
SEITEN.push({
  id: 'oberflaechen', gruppe: G2, titel: 'Oberflächenangaben', kurz: 'Ra/Rz, N-Klassen, Symbole, erreichbare Rauheit je Verfahren, Empfehlungen',
  such: 'rauheit ra rz oberfläche n-klasse oberflächensymbol iso 1302 iso 21920 rillenrichtung schleifen drehen fräsen honen läppen dichtfläche',
  text: 'Rauheitswerte Ra und Rz mit N-Klassen, das Oberflächensymbol nach ISO 21920 (früher ISO 1302), erreichbare Rauheit je Fertigungsverfahren und empfohlene Werte für typische Funktionsflächen.',
  init(el) {
    const st = zustand('oberflaechen', { wahl: 'N7' });
    const zeichne = () => {
      const i = Math.max(0, RAUHEIT.findIndex(r => r[0] === st.wahl)); const r = RAUHEIT[i]; const ra = r[1];
      const lg = v => Math.log10(v); const lo = lg(0.01), hi = lg(60); const pos = v => (lg(v) - lo) / (hi - lo) * 100;
      const balken = VERFAHREN_RA.map(v => { const passt = ra >= v[1] && ra <= v[2];
        return `<div class="balken-zeile" style="grid-template-columns:170px minmax(0,1fr) 92px"><span style="${passt ? 'font-weight:700;color:var(--akzent-dunkel)' : ''}">${esc(v[0])}</span><div class="spur"><div class="fuell ${passt ? '' : 'min'}" style="left:${pos(v[1])}%;width:${pos(v[2]) - pos(v[1])}%"></div><div style="position:absolute;top:-2px;bottom:-2px;width:2px;background:#0f172a;left:${pos(ra)}%"></div></div><span class="w">${z(v[1], 3)}–${z(v[2], 1)}</span></div>`; }).join('');
      el.innerHTML = `<div class="karte"><h2>Rauheitsklasse wählen</h2>${kacheln('wahl', RAUHEIT.map(x => ({ v: x[0], b: 'Ra ' + z(x[1], 3), s: x[0] + ' · Rz ≈ ' + z(x[2], 1), mitte: true })), st.wahl, '')}</div>
        <div class="raster" style="margin-top:20px"><div class="spalte"><div class="karte"><div class="detail-kopf"><div><h3>Ra ${z(ra, 3)} µm</h3><p>${esc(r[4])}</p></div><span class="abzeichen">${r[0]}</span></div>
          ${werte([['Ra (Mittenrauwert)', z(ra, 3), 'µm', 'haupt'], ['Rz ≈ (gemittelte Rautiefe)', z(r[2], 1), 'µm'], ['N-Klasse (ISO 1302 alt)', r[0], ''], ['Dreiecke (DIN 3141 alt)', r[3], '']])}
          <p class="unter" style="margin-top:10px">Ra und Rz hängen nicht fest zusammen; als Faustregel gilt Rz ≈ 4 … 7 · Ra. Für Dichtflächen Rz bzw. Rmax mit angeben.</p></div>
          <div class="karte"><h2>Oberflächensymbol</h2>${skizzeOberflaechensymbol()}
          <p class="abschnitt">Beispiele</p><dl class="info"><dt><code class="zeichnung">√Ra 3,2</code></dt><dd>abtragend bearbeitet, Ra höchstens 3,2 µm (16-%-Regel)</dd>
          <dt><code class="zeichnung">√Rz 6,3</code></dt><dd>gemittelte Rautiefe höchstens 6,3 µm</dd><dt><code class="zeichnung">√Ramax 0,8</code></dt><dd>Höchstwertregel: kein Messwert darf 0,8 überschreiten</dd>
          <dt><code class="zeichnung">√U Ra 1,6 / L Ra 0,4</code></dt><dd>obere und untere Grenze</dd><dt><code class="zeichnung">√Ra 6,3 (√)</code></dt><dd>Sammelangabe im Schriftfeld: alle übrigen Flächen Ra 6,3</dd></dl>
          <p class="abschnitt">Rillenrichtung</p>${tabelle([{ t: 'Zeichen', links: true }, { t: 'Bedeutung', links: true, umbruch: true }], RILLEN.map(x => [`<b>${esc(x[0])}</b>`, esc(x[1])]))}</div></div>
          <div class="spalte"><div class="karte"><h2>Erreichbare Rauheit je Verfahren (Ra in µm, log. Skala)</h2><div class="balken">${balken}</div>
          <p class="unter" style="margin-top:10px">Dunkelblau: Verfahren erreicht Ra ${z(ra, 3)} µm. Schwarzer Strich: gewählter Wert.</p></div>
          <div class="karte"><h2>Empfehlungen für Funktionsflächen</h2>${tabelle([{ t: 'Funktion', links: true, umbruch: true }, { t: 'Empfehlung', links: true }, { t: 'Hinweis', links: true, umbruch: true }], RA_ANWENDUNG.map(a => [esc(a[0]), esc(a[1]), esc(a[2])]))}</div></div></div>`;
    };
    beiKlick(el, { kachel: (n, v) => { st.wahl = v; speichern(); zeichne(); } });
    zeichne();
  }
});

/* ------------------------------------------------------------------ Form- und Lagetoleranzen */
function skizzeToleranzrahmen() {
  return `<svg class="skizze" viewBox="0 0 520 120" role="img" aria-label="Toleranzrahmen Position Durchmesser 0,1 mit Bezügen A B C">
    <g stroke="#0f172a" stroke-width="1.8" fill="#fff"><rect x="20" y="30" width="250" height="40"/><line x1="64" y1="30" x2="64" y2="70"/><line x1="160" y1="30" x2="160" y2="70"/><line x1="196" y1="30" x2="196" y2="70"/><line x1="232" y1="30" x2="232" y2="70"/></g>
    <g font-size="20" text-anchor="middle" fill="#0f172a"><text x="42" y="58" style="font-family:'Segoe UI Symbol','Cambria Math',sans-serif">⌖</text><text x="112" y="57" font-size="16">Ø0,1 Ⓜ</text><text x="178" y="57" font-size="16">A</text><text x="214" y="57" font-size="16">B</text><text x="251" y="57" font-size="16">C</text></g>
    <g font-size="12" fill="#2563eb"><text x="42" y="92" text-anchor="middle">Eigenschaft</text><text x="112" y="92" text-anchor="middle">Toleranz</text><text x="214" y="92" text-anchor="middle">Bezüge 1. 2. 3.</text></g>
    <g font-size="12.5" fill="#334155"><text x="300" y="44">Bezugsbuchstabe in Kasten mit</text><text x="300" y="62">Bezugsdreieck am Bezugselement.</text><text x="300" y="80">Reihenfolge = Rangfolge der Bezüge.</text></g></svg>`;
}
SEITEN.push({
  id: 'formlage', gruppe: G2, titel: 'Form- & Lagetoleranzen', kurz: 'Symbole nach ISO 1101, Bezug ja/nein, Toleranzzone, Modifikatoren',
  such: 'form lage toleranz iso 1101 gd&t geradheit ebenheit rundheit parallelität rechtwinkligkeit position koaxialität lauf mmr maximum material',
  text: 'Die 14 geometrischen Toleranzarten nach ISO 1101 mit Symbol, Bezugspflicht, Form der Toleranzzone und typischer Anwendung – dazu Toleranzrahmen und Modifikatoren.',
  init(el) {
    const st = zustand('formlage', { art: 'Alle' });
    const zeichne = () => {
      const arten = ['Alle', 'Form', 'Richtung', 'Ort', 'Lauf'];
      const liste = GDT.filter(g => st.art === 'Alle' || g[2].includes(st.art));
      el.innerHTML = `<div class="karte"><h2>Toleranzarten</h2>${chips('art', arten, st.art)}<div style="height:14px"></div>
        ${tabelle([{ t: 'Symbol', links: true }, { t: 'Eigenschaft', links: true }, { t: 'Art', links: true }, { t: 'Bezug', links: true }, { t: 'Toleranzzone', links: true, umbruch: true }, { t: 'Beispiel', links: true, umbruch: true }],
          liste.map(g => [`<span class="gdt">${g[0]}</span>`, `<b>${esc(g[1])}</b>`, esc(g[2]), g[3] === true ? '<span class="tag blau">erforderlich</span>' : g[3] === false ? '<span class="tag">ohne</span>' : '<span class="tag">optional</span>', esc(g[4]), esc(g[5])]))}</div>
        <div class="raster" style="margin-top:20px"><div class="karte"><h2>Toleranzrahmen</h2>${skizzeToleranzrahmen()}
          <ul class="hinweise"><li>Theoretisch genaue Maße (eingerahmt) legen die Soll-Lage fest – sie haben keine eigene Toleranz.</li><li>Ohne Angabe gelten Allgemeintoleranzen nach ISO 2768-2 (H/K/L) bzw. ISO 22081.</li></ul></div>
        <div class="karte"><h2>Modifikatoren</h2>${tabelle([{ t: 'Zeichen', links: true }, { t: 'Name', links: true }, { t: 'Bedeutung', links: true, umbruch: true }], GDT_MODIFIKATOREN.map(m => [`<b>${esc(m[0])}</b>`, esc(m[1]), esc(m[2])]))}</div></div>`;
    };
    beiKlick(el, { chip: (n, v) => { st.art = v; speichern(); zeichne(); } });
    zeichne();
  }
});
