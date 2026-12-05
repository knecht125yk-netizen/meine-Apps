/* TechHub – Gruppe „Werkstoffe & Wärmebehandlung“ */
const G3 = 'Werkstoffe & Wärmebehandlung';

function stufeFuer(w, dicke) {
  if (!dicke || dicke <= 0) return 0;
  const i = w.st.findIndex(s => s[0] == null || dicke <= s[0]);
  return i; // -1 = außerhalb
}
function rmText(s, typ) { return s[2] == null ? '–' : s[3] ? `${z(s[2])} – ${z(s[3])}` : `${typ ? '≈' : '≥'} ${z(s[2])}`; }

SEITEN.push({
  id: 'werkstoffe', gruppe: G3, titel: 'Werkstoffkennwerte', kurz: 'Stahl, Edelstahl, Guss, Alu, Kupfer, Kunststoff, 3D-Druck: Festigkeit und physikalische Werte',
  such: 'werkstoff material kennwerte streckgrenze zugfestigkeit e-modul dichte wärmeausdehnung stahl alu kunststoff 3d-druck pla petg pa12 1.4301 s235 s355 c45 42crmo4',
  text: 'Kennwertkarte für gängige Konstruktionswerkstoffe inkl. 3D-Druck: Streckgrenze und Zugfestigkeit je Maßbereich, E- und Schubmodul, Querkontraktionszahl, Dichte, Wärmeausdehnung und Wärmeleitfähigkeit. Suchen, Gruppe wählen, Werkstoff anklicken.',
  init(el) {
    const st = zustand('werkstoffe', { suche: '', gruppe: 'Alle', wahl: 'S355J2', dicke: '' });
    el.innerHTML = `<div class="raster breit-links"><div class="spalte"><div class="karte klebend"><h2>Werkstoff suchen</h2>
      <div class="feld"><label for="ws-s">Suche (Name, Nummer, Altbezeichnung)</label><input id="ws-s" class="eingabe voll" type="search" placeholder="z. B. S355, 1.4301, St37, GGG40, PETG" value="${esc(st.suche)}" autocomplete="off"></div>
      <div style="height:12px"></div><div id="ws-chips"></div><div style="height:12px"></div><div id="ws-liste" class="kachel-liste"></div></div></div>
      <div class="spalte" id="ws-detail"></div></div>`;
    const gefiltert = () => {
      const q = st.suche.trim().toLowerCase(), qk = q.replace(/[\s.,-]/g, '');
      return WERKSTOFFE.filter(w => (st.gruppe === 'Alle' || w.g === st.gruppe) && (!q || (w.n + ' ' + w.nr + ' ' + w.alt + ' ' + w.kat).toLowerCase().includes(q) || (w.n + w.nr + w.alt).toLowerCase().replace(/[\s.,-]/g, '').includes(qk)));
    };
    const liste = () => {
      const l = gefiltert();
      $('#ws-chips', el).innerHTML = chips('gruppe', WERKSTOFF_GRUPPEN.map(g => [g, g, g === 'Alle' ? WERKSTOFFE.length : WERKSTOFFE.filter(w => w.g === g).length]), st.gruppe);
      $('#ws-liste', el).innerHTML = l.length ? kacheln('wahl', l.map(w => ({ v: w.n, b: w.n, s: w.nr !== '–' ? w.nr : w.kat })), st.wahl) : '<p class="unter">Kein Werkstoff gefunden.</p>';
    };
    const detail = () => {
      const w = WERKSTOFFE.find(x => x.n === st.wahl) || WERKSTOFFE[2];
      const dicke = zahlLesen(st.dicke); const si = stufeFuer(w, dicke); const s = si >= 0 ? w.st[si] : null;
      const hatFest = w.st.some(x => x[1] != null || x[2] != null); const mehrStufen = w.st.length > 1 || w.st[0][0] != null;
      const reLabel = w.reMax ? 'Re max.' : w.plast ? 'Streckspannung' : w.g === 'Alu' || w.g === 'Edelstahl' || w.g === 'Kupfer' || w.druck ? 'Rp0,2 min.' : 'Re min.';
      const typ = !!(w.plast || w.druck);
      const G = w.G || (w.E ? w.E / (2 * (1 + w.nu)) : null);
      const maxSkala = Math.max(...w.st.map(x => x[3] || x[2] || x[1] || 0)) * 1.12 || 100;
      const bar = (lab, v1, v2, cls) => v1 == null ? '' : `<div class="balken-zeile"><span>${lab}</span><div class="spur"><div class="fuell ${cls}" style="left:0;width:${v1 / maxSkala * 100}%"></div>${v2 ? `<div class="fuell zwei" style="left:${v1 / maxSkala * 100}%;width:${(v2 - v1) / maxSkala * 100}%;opacity:.35;background:var(--akzent)"></div>` : ''}</div><span class="w">${v2 ? z(v1) + '–' + z(v2) : z(v1)} N/mm²</span></div>`;
      $('#ws-detail', el).innerHTML = `<div class="karte"><div class="detail-kopf"><div><h3>${esc(w.n)} ${w.nr !== '–' ? `<small>(${esc(w.nr)})</small>` : ''}</h3><p>${esc(w.kat)} · ${esc(w.norm)}${w.zust ? ' · ' + esc(w.zust) : ''}</p><p style="color:var(--text-2)">${esc(w.use)}</p></div><span class="abzeichen ${w.druck ? 'gelb' : ''}">${esc(w.g)}</span></div>
        ${w.alt ? `<p class="unter" style="margin:-6px 0 12px">Auch: ${esc(w.alt)}</p>` : ''}
        ${mehrStufen ? `<div class="feld" style="max-width:380px;margin-bottom:14px"><label for="ws-d">Maßgebende Dicke / Durchmesser t bzw. d (optional)</label><span class="zahl"><input id="ws-d" class="eingabe" inputmode="decimal" value="${esc(st.dicke)}" placeholder="z. B. 25"><span class="einheit">mm</span></span></div>` : ''}
        ${hatFest ? `<p class="abschnitt">Festigkeit ${s && s[0] != null ? `(Maßbereich ≤ ${z(s[0])} mm)` : ''}</p>
          ${s ? werte([s[1] == null && typ ? null : [reLabel + ' [N/mm²]', s[1] != null ? (w.reMax ? '≤ ' : '') + z(s[1]) : '–', '', 'haupt'], ['Rm [N/mm²]', rmText(s, typ), '', 'haupt'], [typ ? 'A [%] typ.' : 'A min. [%]', w.A != null ? z(w.A) : '–', ''], w.haerte ? ['Härte', esc(w.haerte), ''] : null])
            : hinweis(`Für ${z(dicke)} mm sind keine Normwerte hinterlegt (größte Stufe ≤ ${z(w.st[w.st.length - 1][0])} mm). Es wird bewusst nicht extrapoliert.`)}
          ${s ? `<div class="balken" style="margin-top:14px">${bar(w.reMax ? 'Re max' : 'Re', s[1], null, 'min')}${bar('Rm', s[2], s[3], '')}</div>` : ''}`
          : werte([['Härte', w.haerte ? esc(w.haerte) : '–', '', 'haupt']])}
        <p class="abschnitt">Physikalische Kennwerte</p>
        ${werte([['E [N/mm²]', z(w.E), ''], ['G [N/mm²]', G ? z(Math.round(G / 100) * 100) : '–', ''], ['ν [–]', z(w.nu, 3), ''], ['ρ [kg/m³]', z(w.rho), ''], ['α [10⁻⁶/K]', z(w.a, 1), ''], ['λ [W/(m·K)]', z(w.l, 2), '']])}
        ${mehrStufen && hatFest ? `<p class="abschnitt">Festigkeitsstufen nach Abmessung</p>${tabelle([{ t: 'Maßbereich', links: true }, reLabel, 'Rm [N/mm²]'], w.st.map((x, i) => [x[0] == null ? 'alle' : (i === 0 ? '≤ ' : '> ' + z(w.st[i - 1][0]) + ' – ') + z(x[0]) + ' mm', x[1] != null ? z(x[1]) : '–', rmText(x, typ)]), si)}` : ''}
        ${w.x && w.x.length ? `<p class="abschnitt">Weitere Angaben</p><dl class="info">${w.x.map(([a, b]) => `<dt>${esc(a)}</dt><dd>${esc(b)}</dd>`).join('')}</dl>` : ''}
        <p class="quelle">${w.druck ? '3D-Druck: typische Datenblattwerte, stark abhängig von Druckrichtung, Füllgrad, Schichthöhe und Nachbehandlung. Für tragende Teile Probekörper prüfen.' : w.plast ? 'Kunststoff: typische Datenblattwerte bei 23 °C; stark temperatur- und zeitabhängig (Kriechen).' : 'Festigkeitswerte sind Mindestwerte der Norm (reale Chargen liegen meist darüber); physikalische Werte sind typische Werte bei 20 °C.'}</p></div>
        <div class="karte"><h2>Vergleich in der Gruppe ${esc(w.g)}</h2>${tabelle([{ t: 'Werkstoff', links: true }, 'Re/Rp', 'Rm', 'A %', 'E', 'ρ'], WERKSTOFFE.filter(x => x.g === w.g).map(x => [x.n, x.st[0][1] != null ? z(x.st[0][1]) : '–', x.st[0][2] != null ? rmText(x.st[0], x.plast || x.druck) : '–', x.A != null ? z(x.A) : '–', z(x.E), z(x.rho)]), WERKSTOFFE.filter(x => x.g === w.g).indexOf(w), true, true)}</div>`;
      const d = $('#ws-d', el); if (d) d.addEventListener('input', () => { st.dicke = d.value; speichern(); const pos = d.selectionStart; detail(); const n = $('#ws-d', el); n.focus(); n.setSelectionRange(pos, pos); });
    };
    $('#ws-s', el).addEventListener('input', e => { st.suche = e.target.value; speichern(); liste(); });
    beiKlick(el, {
      chip: (n, v) => { st.gruppe = v; speichern(); liste(); },
      kachel: (n, v) => { st.wahl = v; speichern(); $$('[data-kacheln="wahl"] .kachel', el).forEach(k => k.classList.toggle('aktiv', k.dataset.v === v)); detail(); if (innerWidth < 1100) $('#ws-detail', el).scrollIntoView({ behavior: 'smooth' }); },
      zeile: i => { const w = WERKSTOFFE.find(x => x.n === st.wahl); const l = WERKSTOFFE.filter(x => x.g === w.g); st.wahl = l[i].n; speichern(); liste(); detail(); }
    });
    liste(); detail();
  }
});

/* ------------------------------------------------------------------ Härteverfahren */
SEITEN.push({
  id: 'haerteverfahren', gruppe: G3, titel: 'Härteverfahren', kurz: 'Welches Verfahren für welche Funktion: Härte, Tiefe, Verzug, geeignete Werkstoffe',
  such: 'härten einsatzhärten nitrieren plasmanitrieren nitrocarburieren tenifer qpq induktionshärten flammhärten laserhärten vergüten durchhärten borieren carbonitrieren glühen anlassen chd nhd shd',
  text: 'Härte- und Wärmebehandlungsverfahren im Überblick: Zweck, erreichbare Härte und Tiefe, Verzug, geeignete Werkstoffe und die richtige Zeichnungsangabe nach DIN ISO 15787. Oben nach der gewünschten Funktion filtern.',
  init(el) {
    const st = zustand('haerteverfahren', { ziel: 'alle', offen: '' });
    const zeichne = () => {
      const liste = HAERTEVERFAHREN.filter(h => st.ziel === 'alle' || h.ziele.includes(st.ziel));
      const zielName = Object.fromEntries(HAERTE_ZIELE);
      el.innerHTML = `<div class="karte"><h2>Was soll das Bauteil können?</h2>${chips('ziel', [['alle', 'Alle Verfahren'], ...HAERTE_ZIELE], st.ziel)}
        <p class="unter" style="margin-top:10px">${liste.length} passende${liste.length === 1 ? 's' : ''} Verfahren – zum Aufklappen anklicken.</p></div>
        <div class="verfahren-liste" style="margin-top:20px">${liste.map(h => `<details class="verfahren" data-id="${h.id}" ${st.offen === h.id ? 'open' : ''}><summary><h3>${esc(h.n)}</h3><p>${esc(h.kurz)}</p>
          <span class="kennz"><span class="tag blau">${esc(h.haerte.split(' (')[0].split(',')[0])}</span><span class="tag">${esc(h.art)}</span>${ICON.pfeil}</span></summary>
          <div class="inhalt">${werte([['Oberflächenhärte', esc(h.haerte), ''], ['Härtetiefe / Schicht', esc(h.tiefe), ''], ['Verzug', esc(h.verzug), ''], ['Temperatur', esc(h.temp), '']], 'lang')}
          <dl class="info" style="margin-top:12px"><dt>Prinzip</dt><dd>${esc(h.prinzip)}</dd><dt>Geeignete Werkstoffe</dt><dd>${esc(h.werkstoffe)}</dd><dt>Typische Bauteile</dt><dd>${esc(h.anwendung)}</dd>
          <dt>Funktion</dt><dd><span class="tags">${h.ziele.map(zl => `<span class="tag blau">${esc(zielName[zl])}</span>`).join('')}</span></dd>
          <dt>Vorteile</dt><dd>${h.plus.map(esc).join(' · ')}</dd><dt>Nachteile</dt><dd>${h.minus.map(esc).join(' · ')}</dd>
          <dt>Zeichnungsangabe</dt><dd><code class="zeichnung">${esc(h.zeichnung)}</code>${h.norm ? `<br><small style="color:var(--grau)">${esc(h.norm)}</small>` : ''}</dd></dl></div></details>`).join('')}</div>
        <div class="karte" style="margin-top:20px"><h2>Funktion → Verfahren</h2>${tabelle([{ t: 'Verfahren', links: true }, ...HAERTE_ZIELE.map(([, n]) => n)], HAERTEVERFAHREN.map(h => [`<b>${esc(h.n)}</b>`, ...HAERTE_ZIELE.map(([k]) => h.ziele.includes(k) ? '●' : '')]))}</div>
        <div class="karte"><h2>Glühen und Anlassen</h2>${tabelle([{ t: 'Verfahren', links: true }, { t: 'Temperatur', links: true }, { t: 'Zweck', links: true, umbruch: true }], GLUEHVERFAHREN.map(g => [`<b>${esc(g[0])}</b>`, esc(g[1]), esc(g[2])]))}
        <ul class="hinweise"><li>Härtetiefen: CHD (Einsatzhärtungstiefe, Grenzhärte 550 HV), SHD (Einhärtungstiefe beim Randschichthärten), NHD (Nitrierhärtetiefe, Kernhärte + 50 HV). Härtewerte immer mit Toleranz angeben, z. B. 58 +4 HRC.</li>
        <li>Gewinde, Bohrungen für spätere Bearbeitung und Schweißstellen vor dem Härten abdecken bzw. weich lassen und in der Zeichnung kennzeichnen (breite Strich-Punktlinie).</li></ul></div>`;
      $$('.matrix', el);
      $$('details.verfahren', el).forEach(d => d.addEventListener('toggle', () => { if (d.open) { st.offen = d.dataset.id; speichern(); } }));
      $$('.tab td', el).forEach(td => { if (td.textContent === '●') { td.style.textAlign = 'center'; td.style.color = 'var(--akzent)'; } });
    };
    beiKlick(el, { chip: (n, v) => { st.ziel = v; speichern(); zeichne(); } });
    zeichne();
  }
});

/* ------------------------------------------------------------------ Härtevergleich */
function haerteUmrechnen(wert, skala) {
  const sp = { HV: 0, Rm: 1, HB: 2, HRC: 3 }[skala];
  const t = HAERTE_TAB.filter(r => r[sp] != null);
  if (wert < t[0][sp] || wert > t[t.length - 1][sp]) return null;
  for (let i = 0; i < t.length - 1; i++) {
    const a = t[i], b = t[i + 1];
    if (wert >= a[sp] && wert <= b[sp]) {
      const f = (wert - a[sp]) / (b[sp] - a[sp]);
      return [0, 1, 2, 3].map(k => a[k] != null && b[k] != null ? a[k] + f * (b[k] - a[k]) : null);
    }
  }
  return t[t.length - 1];
}
SEITEN.push({
  id: 'haertevergleich', gruppe: G3, titel: 'Härtevergleich HV · HB · HRC · Rm', kurz: 'Umrechnung nach ISO 18265 und Überblick der Härteprüfverfahren',
  such: 'härte umrechnung hrc hv hb vickers brinell rockwell zugfestigkeit iso 18265 din 50150 shore',
  text: 'Härtewerte für unlegierte und niedriglegierte Stähle umrechnen (DIN EN ISO 18265, Tabelle A.1) – Vickers, Brinell, Rockwell C und Zugfestigkeit. Dazu die Prüfverfahren im Überblick.',
  init(el) {
    const st = zustand('haertevergleich', { skala: 'HRC', wert: 58 });
    el.innerHTML = `<div class="raster"><div class="spalte"><div class="karte klebend"><h2>Eingabe</h2><div class="formular">
      <div class="feld"><span class="feld-titel">Bekannter Wert</span>${chips('skala', [['HRC', 'HRC'], ['HV', 'HV'], ['HB', 'HB'], ['Rm', 'Rm N/mm²']], st.skala)}</div>
      <div class="feld"><div class="feld-kopf"><label for="hv-w">Wert</label><span class="zahl"><input id="hv-w" class="eingabe" inputmode="decimal" value="${esc(String(st.wert).replace('.', ','))}"><span class="einheit" id="hv-e">${st.skala === 'Rm' ? 'N/mm²' : st.skala}</span></span></div></div></div>
      <ul class="hinweise"><li>Umrechnungen sind Näherungen und gelten nur für Stahl. Für Kaltarbeitsstahl, Edelstahl und Guss weichen die Werte ab.</li></ul></div></div>
      <div class="spalte" id="hv-erg"></div></div>`;
    const rechne = () => {
      const r = haerteUmrechnen(Number(st.wert), st.skala);
      const nah = r ? HAERTE_TAB.reduce((b, x, i) => Math.abs(x[0] - r[0]) < Math.abs(HAERTE_TAB[b][0] - r[0]) ? i : b, 0) : -1;
      $('#hv-erg', el).innerHTML = `<div class="karte"><div class="detail-kopf"><div><h3>${z(st.wert, 1)} ${st.skala === 'Rm' ? 'N/mm²' : st.skala}</h3><p>entspricht ungefähr</p></div></div>
        ${r ? werte([['Vickers HV', z(r[0], 0), '', st.skala === 'HV' ? '' : 'haupt'], ['Brinell HB', r[2] != null ? z(r[2], 0) : '> 650 HV', ''], ['Rockwell HRC', r[3] != null ? z(r[3], 1) : '< 20', '', st.skala === 'HRC' ? '' : 'haupt'], ['Zugfestigkeit Rm', r[1] != null ? z(Math.round(r[1] / 5) * 5) : '–', 'N/mm²']])
          : hinweis('Wert liegt außerhalb der Tabelle (ca. 100–940 HV, 20–68 HRC, 95–618 HB, 320–2180 N/mm²).')}</div>
        <div class="karte"><h2>Härteprüfverfahren</h2>${tabelle([{ t: 'Verfahren', links: true }, { t: 'Prinzip', links: true, umbruch: true }, { t: 'Anwendung', links: true, umbruch: true }, { t: 'Angabe', links: true }], HAERTE_PRUEF.map(p => [`<b>${esc(p[0])}</b>`, esc(p[1]), esc(p[2]), esc(p[3])]))}</div>
        <div class="karte"><h2>Umwertungstabelle Stahl</h2>${tabelle(['HV', 'HB', 'HRC', 'Rm N/mm²'], HAERTE_TAB.map(x => [z(x[0]), x[2] != null ? z(x[2]) : '–', x[3] != null ? z(x[3], 1) : '–', x[1] != null ? z(x[1]) : '–']), nah, true, true)}</div>`;
    };
    const w = $('#hv-w', el);
    w.addEventListener('input', () => { const v = zahlLesen(w.value); if (Number.isFinite(v)) { st.wert = v; speichern(); rechne(); } });
    beiKlick(el, {
      chip: (n, v) => { st.skala = v; const vorgabe = { HRC: 58, HV: 600, HB: 250, Rm: 800 }[v]; st.wert = vorgabe; w.value = String(vorgabe); $('#hv-e', el).textContent = v === 'Rm' ? 'N/mm²' : v; speichern();
        $$('[data-chips="skala"] .chip', el).forEach(c => c.classList.toggle('aktiv', c.dataset.v === v)); rechne(); },
      zeile: i => { const x = HAERTE_TAB[i]; const sp = { HV: 0, Rm: 1, HB: 2, HRC: 3 }[st.skala]; if (x[sp] != null) { st.wert = x[sp]; w.value = String(x[sp]).replace('.', ','); speichern(); rechne(); } }
    });
    rechne();
  }
});

/* ------------------------------------------------------------------ Beschichtungen */
SEITEN.push({
  id: 'beschichtungen', gruppe: G3, titel: 'Beschichtungen & Oberflächenschutz', kurz: 'Verzinken, Eloxal, Chemisch Nickel, Hartchrom, PVD … mit Schichtdicke und Härte',
  such: 'beschichtung verzinkt galvanisch zinklamelle feuerverzinkt brüniert eloxal eloxiert harteloxal chemisch nickel hartchrom pvd dlc pulverbeschichtung ktl phosphatiert passiviert',
  text: 'Gängige Beschichtungen und Oberflächenbehandlungen mit Grundwerkstoff, Schichtdicke, Härte, Zweck und Hinweisen für die Konstruktion (Maßänderung, Wasserstoffversprödung, Abdecken).',
  init(el) {
    const st = zustand('beschichtungen', { g: 'Alle', wahl: 'Eloxiert (Anodisiert)' });
    const zeichne = () => {
      const gruppen = ['Alle', ...new Set(BESCHICHTUNGEN.map(b => b.g))];
      const liste = BESCHICHTUNGEN.filter(b => st.g === 'Alle' || b.g === st.g);
      const b = BESCHICHTUNGEN.find(x => x.n === st.wahl) || BESCHICHTUNGEN[0];
      el.innerHTML = `<div class="raster breit-links"><div class="spalte"><div class="karte"><h2>Beschichtung wählen</h2>${chips('g', gruppen, st.g)}<div style="height:14px"></div>
        ${kacheln('wahl', liste.map(x => ({ v: x.n, b: x.n, s: x.basis })), st.wahl, 'weit')}</div></div>
        <div class="spalte"><div class="karte"><div class="detail-kopf"><div><h3>${esc(b.n)}</h3><p>${esc(b.zweck)}</p></div><span class="abzeichen">${esc(b.g)}</span></div>
        ${werte([['Schichtdicke', esc(b.dicke), '', 'haupt'], ['Härte', esc(b.haerte), ''], ['Grundwerkstoff', esc(b.basis), '']], 'lang')}
        ${hinweis(esc(b.hinweis))}<p class="abschnitt">Zeichnungsangabe (Beispiel)</p><code class="zeichnung">${esc(b.zeichnung)}</code></div>
        <div class="karte"><h2>Übersicht</h2>${tabelle([{ t: 'Beschichtung', links: true }, { t: 'Grundwerkstoff', links: true, umbruch: true }, { t: 'Dicke', links: true }, { t: 'Härte', links: true }],
          BESCHICHTUNGEN.map(x => [`<b>${esc(x.n)}</b>`, esc(x.basis), esc(x.dicke), esc(x.haerte)]), BESCHICHTUNGEN.indexOf(b), true)}</div></div></div>`;
    };
    beiKlick(el, { chip: (n, v) => { st.g = v; speichern(); zeichne(); }, kachel: (n, v) => { st.wahl = v; speichern(); zeichne(); }, zeile: i => { st.wahl = BESCHICHTUNGEN[i].n; speichern(); zeichne(); } });
    zeichne();
  }
});
