/* TechHub – Grundgerüst: Helfer, Speicher, Navigation, Startseite, Suche. */
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

/* Zahlen deutsch formatieren */
function z(v, d = 2) {
  if (v == null || v === '' || Number.isNaN(Number(v))) return '–';
  return Number(v).toLocaleString('de-DE', { maximumFractionDigits: d });
}
function zf(v, d = 2) {
  if (v == null || Number.isNaN(Number(v))) return '–';
  return Number(v).toLocaleString('de-DE', { minimumFractionDigits: d, maximumFractionDigits: d });
}
/* Vorzeichenbehaftet (Abmaße) */
function vz(v, d = 1) {
  if (v == null || Number.isNaN(v)) return '–';
  if (Math.abs(v) < 1e-9) return '0';
  return (v > 0 ? '+' : '−') + z(Math.abs(v), d);
}
/* Signifikante Stellen, für Einheiten */
function zs(v) {
  if (!isFinite(v)) return '–';
  if (v === 0) return '0';
  const a = Math.abs(v);
  if (a >= 1e9 || a < 1e-5) return v.toExponential(4).replace('.', ',').replace('e', ' · 10^').replace('+', '');
  const stellen = Math.max(0, 6 - Math.floor(Math.log10(a)) - 1);
  return v.toLocaleString('de-DE', { maximumFractionDigits: Math.min(stellen, 10) });
}
function zahlLesen(s) {
  if (typeof s === 'number') return s;
  const t = String(s).trim().replace(/\s/g, '').replace(/\.(?=\d{3}(\D|$))/g, '').replace(',', '.');
  const v = parseFloat(t);
  return Number.isFinite(v) ? v : NaN;
}

/* ------------------------------------------------------------------ Speicher (nur Komfort, darf fehlen) */
let S = {};
try { S = JSON.parse(localStorage.getItem('techhub') || '{}') || {}; } catch (e) { S = {}; }
S.zuletzt = Array.isArray(S.zuletzt) ? S.zuletzt : [];
S.fav = Array.isArray(S.fav) ? S.fav : [];
S.p = S.p && typeof S.p === 'object' ? S.p : {};
function speichern() { try { localStorage.setItem('techhub', JSON.stringify(S)); } catch (e) { /* ohne Speicher weiter */ } }
function zustand(id, vorgabe) { S.p[id] = Object.assign({}, vorgabe, S.p[id] || {}); return S.p[id]; }

/* ------------------------------------------------------------------ Bausteine */
function chips(name, optionen, aktiv) {
  return `<div class="chips" role="tablist" data-chips="${name}">${optionen.map(o => {
    const [v, t, anz] = Array.isArray(o) ? o : [o, o];
    return `<button type="button" role="tab" class="chip${String(v) === String(aktiv) ? ' aktiv' : ''}" data-v="${esc(v)}" aria-selected="${String(v) === String(aktiv)}">${esc(t)}${anz != null ? `<span class="anz">${anz}</span>` : ''}</button>`;
  }).join('')}</div>`;
}
function kacheln(name, liste, aktiv, cls = '') {
  return `<div class="kacheln ${cls}" data-kacheln="${name}">${liste.map(k =>
    `<button type="button" class="kachel${String(k.v) === String(aktiv) ? ' aktiv' : ''}${k.mitte ? ' mitte' : ''}" data-v="${esc(k.v)}">${k.bild || ''}<b>${esc(k.b)}</b>${k.s != null ? `<small>${esc(k.s)}</small>` : ''}</button>`
  ).join('')}</div>`;
}
function werte(liste, cls = '') {
  return `<div class="werte ${cls}">${liste.filter(Boolean).map(([l, w, e, c]) =>
    `<div class="wert ${c || ''}"><span>${l}</span><b>${w}${e ? `<small>${e}</small>` : ''}</b></div>`).join('')}</div>`;
}
/* spalten: [Titel | {t, links}] ; zeilen: Array von Zellen ; mark = Index ; klick = true → data-i */
function tabelle(spalten, zeilen, mark = -1, klick = false, hoch = false) {
  const kopf = spalten.map(s => typeof s === 'string' ? `<th>${s}</th>` : `<th class="${s.links ? 'links' : ''}">${s.t}</th>`).join('');
  const links = spalten.map(s => typeof s === 'object' && s.links);
  const umbruch = spalten.map(s => typeof s === 'object' && s.umbruch);
  const rumpf = zeilen.map((r, i) => `<tr class="${i === mark ? 'markiert' : ''}${klick ? ' klickbar' : ''}" ${klick ? `data-i="${i}"` : ''}>${r.map((c, j) =>
    `<td class="${links[j] ? 'links' : ''}${umbruch[j] ? ' umbruch' : ''}${c === '–' || c == null ? ' leer' : ''}">${c ?? '–'}</td>`).join('')}</tr>`).join('');
  return `<div class="tabelle-scroll${hoch ? ' tabelle-hoch' : ''}"><table class="tab"><thead><tr>${kopf}</tr></thead><tbody>${rumpf}</tbody></table></div>`;
}
function zahlFeld(id, label, wert, einheit, min, max, schritt, info) {
  const anteil = Math.max(0, Math.min(100, (wert - min) / (max - min) * 100));
  return `<div class="feld"><div class="feld-kopf"><label for="${id}">${label}</label><span class="zahl"><input id="${id}" class="zahl-ein" inputmode="decimal" value="${esc(String(wert).replace('.', ','))}"><span class="einheit">${einheit}</span></span></div>
  <input type="range" id="${id}-r" min="${min}" max="${max}" step="${schritt}" value="${wert}" style="--anteil:${anteil}%" aria-label="${label}">${info ? `<p class="unter">${info}</p>` : ''}</div>`;
}
/* verbindet Zahlfeld + Regler; cb(wert) */
function zahlBinden(el, id, cb) {
  const ein = $('#' + id, el), r = $('#' + id + '-r', el);
  const setze = v => { const a = (v - r.min) / (r.max - r.min) * 100; r.style.setProperty('--anteil', Math.max(0, Math.min(100, a)) + '%'); };
  ein.addEventListener('input', () => { const v = zahlLesen(ein.value); if (Number.isFinite(v)) { r.value = v; setze(v); cb(v); } });
  r.addEventListener('input', () => { const v = Number(r.value); ein.value = String(v).replace('.', ','); setze(v); cb(v); });
}
/* Klick-Delegation: data-chips / data-kacheln / data-i */
function beiKlick(el, karte) {
  el.addEventListener('click', e => {
    const chip = e.target.closest('[data-chips] .chip');
    if (chip && karte.chip) return karte.chip(chip.closest('[data-chips]').dataset.chips, chip.dataset.v);
    const k = e.target.closest('[data-kacheln] .kachel');
    if (k && karte.kachel) return karte.kachel(k.closest('[data-kacheln]').dataset.kacheln, k.dataset.v);
    const z = e.target.closest('tr[data-i]');
    if (z && karte.zeile) return karte.zeile(Number(z.dataset.i), z.closest('[data-tab]')?.dataset.tab);
    const a = e.target.closest('[data-aktion]');
    if (a && karte.aktion) return karte.aktion(a.dataset.aktion, a);
  });
}
function hinweis(text, blau) { return `<div class="hinweis${blau ? ' blau' : ''}">${text}</div>`; }

/* ------------------------------------------------------------------ Icons */
const ICON = {
  logo: '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 19.5V5a2 2 0 0 1 2-2h12v15H6a2 2 0 0 0-2 2z"/><path d="M4 19.5A2 2 0 0 0 6 21.5h12"/><path d="M9 7h5M9 10.5h5"/></svg>',
  logoGross: '<svg width="34" height="34" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4 19.5V5a2 2 0 0 1 2-2h12v15H6a2 2 0 0 0-2 2z"/><path d="M4 19.5A2 2 0 0 0 6 21.5h12"/><path d="M9 7h5M9 10.5h5"/></svg>',
  gewinde: '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><path d="M8 3h8M9 3v18M15 3v18M9 7l6-2M9 11l6-2M9 15l6-2M9 19l6-2"/></svg>',
  toleranz: '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><path d="M3 12h18"/><rect x="5" y="5" width="6" height="5" rx="1"/><rect x="13" y="13" width="6" height="5" rx="1"/></svg>',
  werkstoff: '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"><path d="M12 3 4 7.5v9L12 21l8-4.5v-9z"/><path d="M4 7.5 12 12l8-4.5M12 12v9"/></svg>',
  element: '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><circle cx="12" cy="12" r="8"/><circle cx="12" cy="12" r="3"/><path d="M10.5 4h3v3h-3z"/></svg>',
  zeichnung: '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><rect x="3" y="4" width="18" height="16" rx="1.5"/><path d="M12 20v-5h9M7 9h6M7 12h3"/></svg>',
  hilfe: '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><path d="M7 7h10M7 7l3-3M7 7l3 3M17 17H7M17 17l-3-3M17 17l-3 3"/></svg>',
  menue: '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M4 6h16M4 12h16M4 18h16"/></svg>',
  pfeil: '<svg class="pfeil" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="m6 9 6 6 6-6"/></svg>'
};
const GRUPPEN = [
  ['Gewinde & Verbindungen', 'gewinde'], ['Toleranzen & Oberflächen', 'toleranz'], ['Werkstoffe & Wärmebehandlung', 'werkstoff'],
  ['Maschinenelemente', 'element'], ['Technisches Zeichnen', 'zeichnung'], ['Hilfsmittel', 'hilfe']
];

/* ------------------------------------------------------------------ Router */
const SEITEN = []; // wird in seiten.js gefüllt: {id, gruppe, titel, kurz, text, such, init(el)}
function seiteNach(id) { return SEITEN.find(s => s.id === id); }

function navAufbauen() {
  const q = ($('#nav-suche').value || '').trim().toLowerCase();
  const html = [`<div class="nav-gruppe"><ul><li><a href="#start" data-id="start">⌂ Startseite</a></li></ul></div>`];
  let treffer = 0;
  for (const [g] of GRUPPEN) {
    const liste = SEITEN.filter(s => s.gruppe === g && (!q || (s.titel + ' ' + s.kurz + ' ' + (s.such || '')).toLowerCase().includes(q)));
    treffer += liste.length;
    if (liste.length) html.push(`<div class="nav-gruppe"><p>${esc(g)}</p><ul>${liste.map(s => `<li><a href="#${s.id}" data-id="${s.id}">${esc(s.titel)}</a></li>`).join('')}</ul></div>`);
  }
  if (q && !treffer) html.push('<div class="nav-leer">Kein Bereich gefunden.</div>');
  $('#navigation').innerHTML = html.join('');
  navMarkieren();
}
function navMarkieren() {
  const id = aktuelleId();
  $$('#navigation a').forEach(a => a.classList.toggle('aktiv', a.dataset.id === id));
}
function aktuelleId() { const h = location.hash.replace(/^#\/?/, ''); return seiteNach(h) ? h : 'start'; }

function zeigen() {
  const id = aktuelleId();
  const main = $('#inhalt');
  document.body.classList.remove('menue-offen');
  if (id === 'start') { startseite(main); document.title = 'TechHub'; }
  else {
    const s = seiteNach(id);
    S.zuletzt = [id, ...S.zuletzt.filter(x => x !== id)].slice(0, 6); speichern();
    const fav = S.fav.includes(id);
    main.innerHTML = `<header class="seitenkopf"><div><p class="gruppe">${esc(s.gruppe)}</p><h1>${esc(s.titel)}</h1><p class="beschreibung">${s.text}</p></div>
      <div class="aktionen"><button type="button" class="knopf sekundaer${fav ? ' an' : ''}" id="merken">${fav ? '★ Gemerkt' : '☆ Merken'}</button></div></header><div id="seite"></div>`;
    $('#merken').onclick = () => {
      S.fav = S.fav.includes(id) ? S.fav.filter(x => x !== id) : [...S.fav, id]; speichern();
      const an = S.fav.includes(id); $('#merken').classList.toggle('an', an); $('#merken').textContent = an ? '★ Gemerkt' : '☆ Merken';
    };
    try { s.init($('#seite')); } catch (err) { $('#seite').innerHTML = `<div class="karte"><p>Diese Seite konnte nicht geladen werden: ${esc(err.message)}</p></div>`; console.error(err); }
    document.title = s.titel + ' – TechHub';
  }
  navMarkieren();
  window.scrollTo(0, 0);
  main.focus({ preventScroll: true });
}

/* ------------------------------------------------------------------ Startseite + globale Suche */
function startseite(main) {
  const link = id => { const s = seiteNach(id); return s ? `<a href="#${id}" class="chip">${esc(s.titel)}</a>` : ''; };
  main.innerHTML = `<div class="hero"><div class="hero-icon">${ICON.logoGross}</div><div><h1>TechHub</h1>
    <p>Normen, Tabellen und Kennwerte für den Konstruktionsalltag: Gewinde, Bohrungen, Schlüsselweiten, Passungen, Oberflächen, Werkstoffe, Härteverfahren und Einheiten – schnell nachschlagen, übersichtlich durchklicken.</p></div></div>
    <div class="start-suche"><input id="such" type="search" placeholder="Suchen: M8, H7/g6, 1.4301, 42CrMo4, Nitrieren, DIN 912, PETG …" aria-label="Alles durchsuchen" autocomplete="off"></div>
    ${S.fav.length ? `<div class="zuletzt"><span>Gemerkt</span>${S.fav.map(link).join('')}</div>` : ''}
    ${S.zuletzt.length ? `<div class="zuletzt"><span>Zuletzt</span>${S.zuletzt.map(link).join('')}</div>` : ''}
    <div id="start-inhalt"></div>`;
  const inhalt = $('#start-inhalt');
  const gruppen = () => `<div class="gruppen-raster">${GRUPPEN.map(([g, ic]) => {
    const liste = SEITEN.filter(s => s.gruppe === g);
    return `<section class="gruppen-karte"><header><div class="g-icon">${ICON[ic]}</div><div><h2>${esc(g)}</h2><span>${liste.length} Bereiche</span></div></header>
      <ul>${liste.map(s => `<li><a href="#${s.id}"><b>${esc(s.titel)}</b><small>${esc(s.kurz)}</small></a></li>`).join('')}</ul></section>`;
  }).join('')}</div>`;
  inhalt.innerHTML = gruppen();
  const such = $('#such');
  such.addEventListener('input', () => {
    const q = such.value.trim();
    inhalt.innerHTML = q ? sucheErgebnisse(q) : gruppen();
  });
  inhalt.addEventListener('click', e => {
    const a = e.target.closest('a[data-setze]');
    if (!a) return;
    const [id, json] = [a.dataset.ziel, a.dataset.setze];
    try { S.p[id] = Object.assign({}, S.p[id] || {}, JSON.parse(json)); speichern(); } catch (err) { /* ignorieren */ }
  });
}
function sucheErgebnisse(qRoh) {
  const q = qRoh.toLowerCase().replace(/\s+/g, ' ');
  const qk = q.replace(/[\s.,×x-]/g, '');
  const erg = [];
  const treffer = (art, titel, unter, id, setze) => erg.push({ art, titel, unter, id, setze });
  SEITEN.forEach(s => { if ((s.titel + ' ' + s.kurz + ' ' + (s.such || '')).toLowerCase().includes(q)) treffer('Bereich', s.titel, s.kurz, s.id); });
  WERKSTOFFE.forEach((w, i) => {
    const t = (w.n + ' ' + w.nr + ' ' + w.alt + ' ' + w.kat).toLowerCase();
    if (t.includes(q) || t.replace(/[\s.,-]/g, '').includes(qk)) treffer('Werkstoff', `${w.n}  ${w.nr !== '–' ? '(' + w.nr + ')' : ''}`, w.kat + ' · ' + w.use, 'werkstoffe', { wahl: w.n, gruppe: 'Alle', suche: '' });
  });
  const mg = q.match(/^m\s?(\d+([.,]\d+)?)(\s?[x×]\s?(\d+([.,]\d+)?))?$/i);
  if (mg) {
    const fein = !!mg[3];
    const liste = fein ? GEWINDE_FEIN : GEWINDE_REGEL;
    const gefunden = liste.filter(g => g[0].toLowerCase().replace(/[\s,.]/g, '').startsWith(qk.replace('x', '×')) || g[0].toLowerCase().replace(/[\s,.×]/g, '') === qk.replace(/x/g, ''));
    gefunden.slice(0, 3).forEach(g => {
      treffer('Gewinde', g[0], `Steigung ${z(g[2])} mm · Kernloch ${z(g[3])} mm`, 'gewinde', { art: fein ? 'fein' : 'regel', wahl: g[0] });
      if (!fein) {
        treffer('Durchgangsbohrung', g[0], 'Durchgangsbohrung, Senkungen', 'durchgang', { wahl: g[0] });
        treffer('Schlüsselweite', g[0], 'Sechskant, Innensechskant, Torx', 'schluesselweiten', { wahl: g[0] });
      }
    });
  }
  const pm = qRoh.match(/^\s*([A-Za-z]{1,2})(\d{1,2})\s*\/\s*([A-Za-z]{1,2})(\d{1,2})\s*$/);
  if (pm) treffer('Passung', `${pm[1].toUpperCase()}${pm[2]}/${pm[3].toLowerCase()}${pm[4]}`, 'Passung berechnen', 'passungen', { modus: 'frei', bb: pm[1].toUpperCase(), bg: Number(pm[2]), wb: pm[3].toLowerCase(), wg: Number(pm[4]) });
  DIN_ISO.forEach(d => { const t = (d[0] + ' ' + d[1] + ' ' + d[2]).toLowerCase(); if (t.includes(q) || t.replace(/\s/g, '').includes(qk)) treffer('Normteil', `${d[0]} → ${d[1]}`, d[2], 'normteile'); });
  HAERTEVERFAHREN.forEach(h => { if ((h.n + ' ' + h.kurz + ' ' + h.werkstoffe).toLowerCase().includes(q)) treffer('Härteverfahren', h.n, h.kurz, 'haerteverfahren', { offen: h.id }); });
  BESCHICHTUNGEN.forEach(b => { if ((b.n + ' ' + b.zweck + ' ' + b.basis).toLowerCase().includes(q)) treffer('Beschichtung', b.n, b.zweck, 'beschichtungen', { wahl: b.n }); });
  if (!erg.length) return `<div class="karte"><p class="unter">Nichts gefunden für „${esc(qRoh)}“. Versuche z. B. „M10“, „H7/g6“, „S355“, „Eloxal“ oder „Einsatzhärten“.</p></div>`;
  return `<div class="treffer-liste">${erg.slice(0, 40).map(t => `<a class="treffer" href="#${t.id}" ${t.setze ? `data-ziel="${t.id}" data-setze='${esc(JSON.stringify(t.setze))}'` : ''}><em>${esc(t.art)}</em><b>${esc(t.titel)}</b><small>${esc(t.unter)}</small></a>`).join('')}</div>`;
}

function starten() {
  $('#logo-icon').innerHTML = ICON.logo;
  $('#menue-knopf').innerHTML = ICON.menue;
  navAufbauen();
  $('#nav-suche').addEventListener('input', navAufbauen);
  $('#menue-knopf').addEventListener('click', () => document.body.classList.toggle('menue-offen'));
  $('#abdeckung').addEventListener('click', () => document.body.classList.remove('menue-offen'));
  window.addEventListener('hashchange', zeigen);
  zeigen();
}
