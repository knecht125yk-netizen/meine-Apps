// Interaktive, animierte Diagramme für die Web-Version (reines SVG, keine fremden Bibliotheken).
// Jede Darstellung ist eine Funktion zeichne(p, z) → SVG-Markup, die pro Bild neu aufgerufen wird
// (p = Diagrammdaten aus Python, z = Zeit, Maus, Lastrampe …). Neue Werte werden weich überblendet.
"use strict";

const Diagramme = (() => {
  const F = {
    akzent: "#2563eb", akzentDunkel: "#1d4ed8", akzentHell: "#dbeafe", text: "#0f172a", text2: "#334155",
    grau: "#64748b", rand: "#e2e8f0", gitter: "#eef2f7", rot: "#dc2626", gruen: "#16a34a",
    orange: "#f59e0b", stahl: "#94a3b8", stahlDunkel: "#64748b", stahlHell: "#cbd5e1",
  };
  // Läuft im Browser und in der Desktop-App (QJSEngine, ohne window/Intl)
  const IM_BROWSER = typeof window !== "undefined" && typeof document !== "undefined";
  const BEWEGUNG = !(IM_BROWSER && window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches);
  const ZAHL = typeof Intl !== "undefined" ? new Intl.NumberFormat("de-DE", { maximumSignificantDigits: 4 }) : null;
  function zahlEinfach(v) {   // 4 signifikante Stellen, deutsches Format
    if (v === 0) return "0";
    const e = Math.floor(Math.log10(Math.abs(v)));
    let t = Math.abs(v).toFixed(Math.max(0, 3 - e));
    if (t.includes(".")) t = t.replace(/0+$/, "").replace(/\.$/, "");
    let [ganz, dez] = t.split(".");
    if (e >= 3) { ganz = String(Math.round(Math.abs(v) / 10 ** (e - 3)) * 10 ** (e - 3)); dez = undefined; }
    ganz = ganz.replace(/\B(?=(\d{3})+(?!\d))/g, ".");
    return (v < 0 ? "-" : "") + ganz + (dez ? "," + dez : "");
  }
  const zahl = (v) => (v === null || v === undefined || !Number.isFinite(v)) ? "–" : ZAHL ? ZAHL.format(v) : zahlEinfach(v);
  const esc = (t) => String(t).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
  const glatt = (u) => u * u * (3 - 2 * u);   // Ease-in-out

  // ------------------------------------------------------------------ SVG-Bausteine
  const att = (o) => Object.entries(o).filter(([, v]) => v !== undefined && v !== null)
    .map(([k, v]) => `${k}="${typeof v === "number" ? +v.toFixed(2) : v}"`).join(" ");
  const el = (tag, o = {}, innen = "") => `<${tag} ${att(o)}>${innen}</${tag}>`;
  const linie = (x1, y1, x2, y2, o = {}) => el("line", Object.assign({ x1, y1, x2, y2, stroke: F.grau, "stroke-width": 1 }, o));
  const text = (x, y, t, o = {}) => el("text", Object.assign({ x, y, "font-size": 12, fill: F.text }, o), esc(t));
  const rechteck = (x, y, w, h, o = {}) => el("rect", Object.assign({ x, y, width: Math.max(0, w), height: Math.max(0, h) }, o));
  const kreis = (cx, cy, r, o = {}) => el("circle", Object.assign({ cx, cy, r: Math.max(0, r) }, o));
  const pfad = (pts, zu = false) => pts.length ? pts.map((p, i) => (i ? "L" : "M") + p[0].toFixed(1) + " " + p[1].toFixed(1)).join("") + (zu ? "Z" : "") : "";
  const polygon = (pts, o = {}) => el("path", Object.assign({ d: pfad(pts, true) }, o));
  const polylinie = (pts, o = {}) => el("path", Object.assign({ d: pfad(pts), fill: "none" }, o));

  function pfeil(x1, y1, x2, y2, farbe = F.rot, breite = 2.5, spitze = 10) {
    const w = Math.atan2(y2 - y1, x2 - x1), l = Math.hypot(x2 - x1, y2 - y1);
    if (l < 1) return "";
    const xs = x2 - Math.cos(w) * spitze, ys = y2 - Math.sin(w) * spitze;
    const n = spitze * 0.45;
    return linie(x1, y1, xs, ys, { stroke: farbe, "stroke-width": breite, "stroke-linecap": "round" })
      + polygon([[x2, y2], [xs - Math.sin(w) * n, ys + Math.cos(w) * n], [xs + Math.sin(w) * n, ys - Math.cos(w) * n]], { fill: farbe });
  }

  function skala(d0, d1, r0, r1) {
    const f = (v) => r0 + (v - d0) / ((d1 - d0) || 1) * (r1 - r0);
    f.inv = (r) => d0 + (r - r0) / ((r1 - r0) || 1) * (d1 - d0);
    return f;
  }
  function ticks(a, b, n = 5) {
    if (!Number.isFinite(a) || !Number.isFinite(b)) return [];
    if (a === b) { a -= 1; b += 1; }
    const s0 = (b - a) / n, mag = 10 ** Math.floor(Math.log10(s0)), norm = s0 / mag;
    const s = (norm < 1.5 ? 1 : norm < 3 ? 2 : norm < 7 ? 5 : 10) * mag;
    const out = [];
    for (let v = Math.ceil(a / s - 1e-9) * s; v <= b + s * 1e-9; v += s) out.push(Math.abs(v) < s * 1e-9 ? 0 : v);
    return out;
  }
  // Achsen mit Gitter; b = {x, y, w, h}
  function achsen(b, sx, sy, xt, yt, o = {}) {
    let m = "";
    for (const v of yt) {
      const y = sy(v);
      m += linie(b.x, y, b.x + b.w, y, { stroke: F.gitter });
      m += text(b.x - 6, y + 4, o.yfmt ? o.yfmt(v) : zahl(v), { "text-anchor": "end", "font-size": 10.5, fill: F.grau });
    }
    for (const v of xt) {
      const x = sx(v);
      if (o.xgitter) m += linie(x, b.y, x, b.y + b.h, { stroke: F.gitter });
      m += text(x, b.y + b.h + 15, o.xfmt ? o.xfmt(v) : zahl(v), { "text-anchor": "middle", "font-size": 10.5, fill: F.grau });
    }
    m += linie(b.x, b.y + b.h, b.x + b.w, b.y + b.h, { stroke: F.stahlHell });
    m += linie(b.x, b.y, b.x, b.y + b.h, { stroke: F.stahlHell });
    if (o.xlabel) m += text(b.x + b.w, b.y + b.h + 30, o.xlabel, { "text-anchor": "end", "font-size": 11, fill: F.text2 });
    if (o.ylabel) m += text(b.x, b.y - 8, o.ylabel, { "font-size": 11, fill: F.text2 });
    if (o.titel) m += text(b.x, b.y - (o.ylabel ? 24 : 10), o.titel, { "font-size": 12.5, "font-weight": 700 });
    return m;
  }
  // Tooltip (im SVG), Zeilen als Text; links/rechts je nach Platz
  function tooltip(x, y, zeilen, W, H) {
    const breite = Math.max(...zeilen.map((z) => z.length)) * 6.7 + 20, hoehe = zeilen.length * 17 + 10;
    let tx = x + 14, ty = y - hoehe - 8;
    if (tx + breite > W - 4) tx = x - breite - 14;
    if (ty < 4) ty = y + 14;
    if (ty + hoehe > H - 4) ty = H - hoehe - 4;
    return el("g", { "pointer-events": "none" },
      rechteck(tx, ty, breite, hoehe, { rx: 7, fill: "#0f172a", opacity: 0.92 })
      + zeilen.map((z, i) => text(tx + 10, ty + 20 + i * 17, z, { fill: i ? "#e2e8f0" : "#fff", "font-size": 12, "font-weight": i ? 400 : 700 })).join(""));
  }
  // Farbe für Auslastung 0 … 1 (blau → grün → orange → rot)
  function lastfarbe(u) {
    const stops = [[0, [37, 99, 235]], [0.45, [22, 163, 74]], [0.75, [245, 158, 11]], [1, [220, 38, 38]]];
    u = clamp(u, 0, 1);
    for (let i = 1; i < stops.length; i++) {
      if (u <= stops[i][0]) {
        const [a, ca] = stops[i - 1], [b, cb] = stops[i], t = (u - a) / (b - a);
        return `rgb(${ca.map((c, k) => Math.round(c + (cb[k] - c) * t)).join(",")})`;
      }
    }
    return "rgb(220,38,38)";
  }
  const hinweisText = (W, t) => text(W - 8, 14, t, { "text-anchor": "end", "font-size": 10.5, fill: F.grau, "font-style": "italic" });

  // ------------------------------------------------------------------ Biegung
  function biegung(p, z) {
    const W = 760, H = 460, X0 = 70, X1 = W - 30;
    const n = p.x.length, l = p.l, lam = z.rampe;
    const sx = skala(0, l, X0, X1);
    const Mmax = Math.max(...p.M.map(Math.abs)) || 1, wmax = Math.max(...p.w.map(Math.abs)) || 1;
    const krag = p.lastfall.startsWith("Krag"), einzel = p.lastfall.includes("Einzellast");
    let m = text(X0 - 50, 18, "System – Verformung überhöht dargestellt", { "font-size": 12.5, "font-weight": 700 });
    m += text(X0 - 50, 34, `Last ${Math.round(lam * 100)} %`, { "font-size": 11, fill: F.grau });
    // Träger (Ausgangslage gestrichelt, verformt farbig nach Spannung)
    const y0 = 95, amp = 42;
    m += linie(X0, y0, X1, y0, { stroke: F.stahlHell, "stroke-width": 2, "stroke-dasharray": "5 4" });
    const yb = (i) => y0 + lam * p.w[i] / wmax * amp;
    for (let i = 0; i < n - 1; i++) {
      const u = lam * Math.abs(p.M[i] + p.M[i + 1]) / 2 / Mmax * clamp((p.sigma || 0) / (p.Re || 1) * 1.6, 0.25, 1);
      m += linie(sx(p.x[i]), yb(i), sx(p.x[i + 1]), yb(i + 1), { stroke: lastfarbe(u), "stroke-width": 11, "stroke-linecap": "butt" });
    }
    // Lager
    if (krag) {
      m += rechteck(X0 - 16, y0 - 40, 16, 80, { fill: "url(#schraffur)", stroke: F.stahlDunkel });
    } else {
      for (const x of [X0, X1]) m += polygon([[x, y0 + 6], [x - 11, y0 + 24], [x + 11, y0 + 24]], { fill: F.stahlDunkel });
      m += linie(X1 - 14, y0 + 28, X1 + 14, y0 + 28, { stroke: F.stahlDunkel, "stroke-width": 2 });
    }
    // Lasten (wandern mit der Verformung)
    const idx = (x) => clamp(Math.round(x / l * (n - 1)), 0, n - 1);
    if (einzel) {
      const xF = krag ? l : p.a, i = idx(xF), yy = yb(i) - 6;
      m += pfeil(sx(xF), yy - 50 * (0.4 + 0.6 * lam), sx(xF), yy, F.rot, 3);
      m += text(sx(xF) + 8, yy - 40, "F", { fill: F.rot, "font-weight": 700 });
    } else {
      for (let k = 0; k <= 12; k++) {
        const x = l * k / 12, yy = yb(idx(x)) - 6;
        m += pfeil(sx(x), yy - 30 * (0.3 + 0.7 * lam), sx(x), yy, F.rot, 1.6, 7);
      }
      m += text(sx(l / 2), y0 - 50, "q", { fill: F.rot, "font-weight": 700, "text-anchor": "middle" });
    }
    const iw = p.w.reduce((b, v, i) => Math.abs(v) > Math.abs(p.w[b]) ? i : b, 0);
    m += text(sx(p.x[iw]), yb(iw) + 28, `f = ${zahl(Math.abs(p.w[iw]) * lam)} mm`, { "text-anchor": "middle", "font-size": 11.5, fill: F.text2, "font-weight": 600 });
    // Farblegende
    for (let k = 0; k < 40; k++) m += rechteck(X1 - 160 + k * 4, 22, 4, 8, { fill: lastfarbe(k / 39) });
    m += text(X1 - 166, 30, "Spannung", { "text-anchor": "end", "font-size": 10.5, fill: F.grau });
    m += text(X1 - 160, 42, "niedrig", { "font-size": 9.5, fill: F.grau }) + text(X1, 42, "hoch", { "font-size": 9.5, fill: F.grau, "text-anchor": "end" });

    // Momentenlinie
    const bM = { x: X0, y: 185, w: X1 - X0, h: 105 };
    const Mn = p.M.map((v) => v / 1000 * lam);
    const mlo = Math.min(0, ...Mn), mhi = Math.max(0, ...Mn);
    const syM = skala(Math.min(mlo, -1e-9), Math.max(mhi, 1e-9), bM.y, bM.y + bM.h);   // positive Momente nach unten
    m += achsen(bM, sx, syM, [], ticks(mlo, mhi, 3), { titel: "Biegemoment M in N·m" });
    const ptsM = p.x.map((x, i) => [sx(x), syM(Mn[i])]);
    m += polygon([[sx(0), syM(0)], ...ptsM, [sx(l), syM(0)]], { fill: F.akzent, opacity: 0.18 });
    m += polylinie(ptsM, { stroke: F.akzent, "stroke-width": 2 });
    m += linie(X0, syM(0), X1, syM(0), { stroke: F.stahl });
    // Biegelinie
    const bW = { x: X0, y: 335, w: X1 - X0, h: 85 };
    const wn = p.w.map((v) => v * lam);
    const syW = skala(0, Math.max(wmax, 1e-9), bW.y, bW.y + bW.h);
    m += achsen(bW, sx, syW, ticks(0, l, 6), ticks(0, wmax, 3), { titel: "Biegelinie w in mm", xlabel: "x in mm" });
    m += polylinie(p.x.map((x, i) => [sx(x), syW(wn[i])]), { stroke: F.rot, "stroke-width": 2.2 });
    m += kreis(sx(p.x[iw]), syW(wn[iw]), 4, { fill: F.rot });

    // Maus: Fadenkreuz über alle Felder
    if (z.maus && z.maus.x >= X0 && z.maus.x <= X1) {
      const x = sx.inv(z.maus.x), i = idx(x), xp = sx(p.x[i]);
      m += linie(xp, 50, xp, bW.y + bW.h, { stroke: F.text, "stroke-dasharray": "3 3", opacity: 0.5 });
      m += kreis(xp, yb(i), 5, { fill: "#fff", stroke: F.text, "stroke-width": 2 });
      m += kreis(xp, syM(Mn[i]), 4, { fill: F.akzent }) + kreis(xp, syW(wn[i]), 4, { fill: F.rot });
      const sig = (p.sigma || 0) * Math.abs(p.M[i]) / Mmax * lam;
      m += tooltip(xp, z.maus.y, [`x = ${zahl(p.x[i])} mm`, `M = ${zahl(Mn[i])} N·m`, `w = ${zahl(wn[i])} mm`, `σ_b = ${zahl(sig)} N/mm²`], W, H);
    } else m += hinweisText(W, "Maus über das Diagramm bewegen");
    return { W, H, svg: m };
  }

  // ------------------------------------------------------------------ Knickung
  function knickung(p, z) {
    const W = 760, H = 400;
    let m = "";
    // Stab mit Knickform (Amplitude wächst mit F/F_K)
    const S = p.FK && p.F ? p.FK / p.F : 99;
    const farbe = S >= (p.S_erf || 3) ? F.gruen : S >= 1 ? F.orange : F.rot;
    const xm = 115, yu = 360, yo = 120, Lp = yu - yo;
    const verh = clamp(p.F / (p.FK || 1), 0, 1.4);
    let amp = 6 + 46 * Math.min(verh, 1) * z.rampe;
    if (verh >= 1) amp = 52 + 8 * Math.sin(z.t * 6);   // instabil: Stab „schwingt aus“
    else amp *= 1 + 0.04 * Math.sin(z.t * 2.4);
    const form = (u) => {   // u: 0 unten … 1 oben, Knickform je Eulerfall
      switch (p.fall) {
        case 1: return 1 - Math.cos(Math.PI * u / 2);
        case 3: return Math.sin(Math.PI * u) * Math.sin(Math.PI * u / 2) * 1.3;   // unten eingespannt, oben gelenkig
        case 4: return (1 - Math.cos(2 * Math.PI * u)) / 2;
        default: return Math.sin(Math.PI * u);
      }
    };
    const pts = [];
    for (let k = 0; k <= 40; k++) { const u = k / 40; pts.push([xm + amp * form(u), yu - u * Lp]); }
    m += linie(xm, yu, xm, yo, { stroke: F.stahlHell, "stroke-dasharray": "5 4", "stroke-width": 1.5 });
    m += polylinie(pts, { stroke: farbe, "stroke-width": 9, "stroke-linecap": "round" });
    m += rechteck(xm - 40, yu + 4, 80, 14, { fill: "url(#schraffur)", stroke: F.stahlDunkel });
    const top = pts[pts.length - 1];
    if (p.fall === 4) m += rechteck(top[0] - 40, yo - 18, 80, 14, { fill: "url(#schraffur)", stroke: F.stahlDunkel });
    else if (p.fall !== 1) m += kreis(top[0], yo - 4, 5, { fill: "#fff", stroke: F.stahlDunkel, "stroke-width": 2 });
    m += pfeil(top[0], yo - 50, top[0], yo - 10, F.rot, 3);
    m += text(top[0] + 10, yo - 32, `F = ${zahl(p.F)} N`, { fill: F.rot, "font-size": 11.5, "font-weight": 600 });
    m += text(20, 22, `Eulerfall ${p.fall}`, { "font-size": 12.5, "font-weight": 700 });
    m += text(20, 40, `F / F_K = ${zahl(p.F / (p.FK || 1))}`, { "font-size": 11.5, fill: farbe, "font-weight": 600 });
    if (verh >= 1) m += text(20, 58, "Stab knickt aus!", { fill: F.rot, "font-weight": 700 });

    // Knickspannungsdiagramm
    const b = { x: 290, y: 50, w: 440, h: 290 };
    const lmax = p.lams[p.lams.length - 1], ymax = p.Re * 1.4;
    const sx = skala(0, lmax, b.x, b.x + b.w), sy = skala(0, ymax, b.y + b.h, b.y);
    m += achsen(b, sx, sy, ticks(0, lmax, 6), ticks(0, ymax, 5), { titel: "Knickspannungsdiagramm", ylabel: "σ_K in N/mm²", xlabel: "Schlankheitsgrad λ", xgitter: true });
    // Kurven selbst auf den sichtbaren Bereich begrenzen (kein clipPath – die Desktop-App kann das nicht)
    const eulerPts = p.lams.map((L, i) => [L, p.euler[i]]).filter((q) => q[1] <= ymax).map((q) => [sx(q[0]), sy(q[1])]);
    m += polylinie(eulerPts, { stroke: F.stahl, "stroke-width": 1.4, "stroke-dasharray": "6 4" });
    m += polylinie(p.lams.map((L, i) => [sx(L), sy(Math.min(p.linie[i], ymax))]), { stroke: F.akzent, "stroke-width": 2.6 });
    m += linie(b.x, sy(p.Re), b.x + b.w, sy(p.Re), { stroke: F.grau, "stroke-dasharray": "2 4" }) + text(b.x + b.w - 4, sy(p.Re) - 5, "Re", { "text-anchor": "end", "font-size": 10.5, fill: F.grau });
    m += linie(sx(p.lam0), b.y, sx(p.lam0), b.y + b.h, { stroke: F.gruen, "stroke-dasharray": "3 3" }) + text(sx(p.lam0) + 4, b.y + 12, `λ0 = ${zahl(p.lam0)}`, { "font-size": 10.5, fill: F.gruen });
    // vorhandene Spannung als Linie, Arbeitspunkt pulsierend
    const sd = p.F && p.sK && p.FK ? p.sK * p.F / p.FK : 0;
    if (sd) m += linie(sx(p.lam), sy(sd), sx(p.lam), sy(p.sK), { stroke: farbe, "stroke-width": 2, "stroke-dasharray": "2 2" }) + kreis(sx(p.lam), sy(Math.min(sd, ymax)), 4, { fill: farbe });
    const puls = BEWEGUNG ? 6 + 2.5 * Math.sin(z.t * 4) : 6;
    m += kreis(sx(p.lam), sy(Math.min(p.sK, ymax)), puls + 5, { fill: farbe, opacity: 0.18 }) + kreis(sx(p.lam), sy(Math.min(p.sK, ymax)), 6, { fill: farbe });
    m += text(sx(p.lam) + 10, sy(Math.min(p.sK, ymax)) - 8, `Stab: λ = ${zahl(p.lam)}`, { "font-size": 11, "font-weight": 600, fill: farbe });
    if (z.maus && z.maus.x >= b.x && z.maus.x <= b.x + b.w && z.maus.y >= b.y && z.maus.y <= b.y + b.h + 20) {
      const L = sx.inv(z.maus.x);
      const i = clamp(Math.round((L - p.lams[0]) / (lmax - p.lams[0]) * (p.lams.length - 1)), 0, p.lams.length - 1);
      const s = p.linie[i];
      m += linie(sx(p.lams[i]), b.y, sx(p.lams[i]), b.y + b.h, { stroke: F.text, "stroke-dasharray": "3 3", opacity: 0.5 });
      m += kreis(sx(p.lams[i]), sy(Math.min(s, ymax)), 4.5, { fill: "#fff", stroke: F.akzent, "stroke-width": 2 });
      m += tooltip(sx(p.lams[i]), sy(Math.min(s, ymax)), [`λ = ${zahl(p.lams[i])}`, `σ_K = ${zahl(s)} N/mm²`, p.lams[i] >= p.lam0 ? "elastisch (Euler)" : "unelastisch"], W, H);
    } else m += hinweisText(W, "Maus über die Kurve bewegen");
    return { W, H, svg: m };
  }

  // ------------------------------------------------------------------ Torsion
  function torsion(p, z) {
    const W = 760, H = 420;
    let m = text(20, 22, "Welle unter Torsion – Verdrehung überhöht", { "font-size": 12.5, "font-weight": 700 });
    const x0 = 70, x1 = 560, cy = 105, R = 50, ri = p.d ? R * p.d / p.D : 0;
    const ueber = Math.max(1, 70 / Math.max(Math.abs(p.phi_grad || 0), 1e-6));
    const phiAnz = (p.phi_grad || 0) * Math.min(ueber, 1e6) * z.rampe * Math.PI / 180;
    const dreh = BEWEGUNG && z.laeuft ? z.t * 0.6 : 0;
    // Mantel
    m += rechteck(x0, cy - R, x1 - x0, 2 * R, { fill: "url(#welle)", stroke: F.stahlDunkel });
    m += el("ellipse", { cx: x1, cy, rx: 12, ry: R, fill: "#e2e8f0", stroke: F.stahlDunkel });
    if (ri) m += el("ellipse", { cx: x1, cy, rx: 12 * ri / R, ry: ri, fill: "#fff", stroke: F.stahlDunkel });
    m += rechteck(x0 - 22, cy - R - 22, 22, 2 * R + 44, { fill: "url(#schraffur)", stroke: F.stahlDunkel });
    // Mantellinien, die sich mit φ verdrehen (nur sichtbare Seite)
    for (let k = 0; k < 10; k++) {
      const th0 = k * Math.PI / 5 + dreh * 0;   // Einspannung dreht nicht
      let seg = [], segs = [];
      for (let j = 0; j <= 40; j++) {
        const u = j / 40, th = th0 + phiAnz * u + dreh * u;
        const sichtbar = Math.cos(th) > 0;
        const pt = [x0 + u * (x1 - x0), cy - R * Math.sin(th)];
        if (sichtbar) seg.push(pt); else if (seg.length) { segs.push(seg); seg = []; }
      }
      if (seg.length) segs.push(seg);
      for (const s of segs) m += polylinie(s, { stroke: F.akzentDunkel, "stroke-width": 1.4, opacity: 0.75 });
    }
    // Moment am freien Ende
    m += el("path", { d: `M ${x1 + 30} ${cy + R * 0.9} A 26 ${R + 14} 0 1 0 ${x1 + 30} ${cy - R * 0.9}`, fill: "none", stroke: F.rot, "stroke-width": 3 });
    m += polygon([[x1 + 30, cy - R * 0.9 - 9], [x1 + 41, cy - R * 0.9 + 2], [x1 + 24, cy - R * 0.9 + 5]], { fill: F.rot });
    m += text(x1 + 70, cy + 4, `M_t = ${zahl(p.Mt)} N·m`, { fill: F.rot, "font-weight": 600, "font-size": 12 });
    m += text(x1 + 70, cy + 22, `φ = ${zahl(p.phi_grad)}°`, { fill: F.text2, "font-size": 11.5 });
    if (ueber > 1.5) m += text(x1 + 70, cy + 38, `(× ${zahl(Math.round(ueber))} überhöht)`, { fill: F.grau, "font-size": 10.5 });

    // Querschnitt mit Spannungsfarbe
    const qx = 140, qy = 315, Rq = 75, riq = p.d ? Rq * p.d / p.D : 0;
    m += text(40, 210, "Querschnitt: τ wächst linear mit dem Radius", { "font-size": 12.5, "font-weight": 700 });
    m += kreis(qx, qy, Rq, { fill: "url(#torsionsfarbe)", stroke: F.stahlDunkel });
    if (riq) m += kreis(qx, qy, riq, { fill: "#fff", stroke: F.stahlDunkel });
    for (let k = 0; k < 8; k++) {   // Schubspannungspfeile am Rand
      const a = k * Math.PI / 4 + (BEWEGUNG && z.laeuft ? z.t * 0.6 : 0), r = Rq - 8;
      const px = qx + r * Math.cos(a), py = qy + r * Math.sin(a), l = 18 * z.rampe;
      const tx = -Math.sin(a), ty = Math.cos(a);   // Umfangsrichtung
      m += pfeil(px - tx * l / 2, py - ty * l / 2, px + tx * l / 2, py + ty * l / 2, "#fff", 1.8, 6);
    }
    // τ(r)-Verlauf
    const b = { x: 300, y: 235, w: 420, h: 150 };
    const Rr = p.D / 2, rin = (p.d || 0) / 2;
    const sx = skala(-Rr, Rr, b.x, b.x + b.w), tmax = Math.abs(p.tau) * 1.15 || 1;
    const sy = skala(-tmax, tmax, b.y + b.h, b.y);
    m += achsen(b, sx, sy, ticks(-Rr, Rr, 6), ticks(-tmax, tmax, 4), { ylabel: "τ in N/mm²", xlabel: "Radius r in mm" });
    const tauR = (r) => Math.abs(r) < rin ? 0 : p.tau * r / Rr * z.rampe;
    const pts = [];
    for (let k = 0; k <= 80; k++) { const r = -Rr + 2 * Rr * k / 80; pts.push([sx(r), sy(tauR(r))]); }
    m += polygon([[sx(-Rr), sy(0)], ...pts, [sx(Rr), sy(0)]], { fill: F.rot, opacity: 0.15 });
    m += polylinie(pts, { stroke: F.rot, "stroke-width": 2.2 });
    if (p.tauF) m += linie(b.x, sy(Math.min(p.tauF, tmax)), b.x + b.w, sy(Math.min(p.tauF, tmax)), { stroke: F.grau, "stroke-dasharray": "2 4" });
    if (z.maus && z.maus.x >= b.x && z.maus.x <= b.x + b.w && z.maus.y > b.y - 10) {
      const r = sx.inv(z.maus.x);
      m += kreis(sx(r), sy(tauR(r)), 4.5, { fill: "#fff", stroke: F.rot, "stroke-width": 2 });
      m += tooltip(sx(r), sy(tauR(r)), [`r = ${zahl(r)} mm`, `τ = ${zahl(tauR(r))} N/mm²`], W, H);
    } else m += hinweisText(W, "Maus über den τ-Verlauf bewegen");
    return { W, H, svg: m };
  }

  // ------------------------------------------------------------------ Zug / Druck
  function stab(p, z) {
    const W = 760, H = 300;
    const zug = p.F >= 0, u = Math.abs(p.sigma || 0) / (p.Re || 1);
    const x0 = 90, L0 = 460, cy = 110, h = 44;
    const d = (zug ? 1 : -1) * 70 * z.rampe * clamp(u * 3, 0.25, 1);
    const L = L0 + d, farbe = lastfarbe(clamp(u, 0, 1) * z.rampe);
    let m = text(20, 22, `${zug ? "Zug" : "Druck"}stab – Längenänderung überhöht`, { "font-size": 12.5, "font-weight": 700 });
    m += rechteck(x0 - 24, cy - 55, 24, 110, { fill: "url(#schraffur)", stroke: F.stahlDunkel });
    m += rechteck(x0, cy - h / 2, L0, h, { fill: "none", stroke: F.stahl, "stroke-dasharray": "5 4" });
    // Querkontraktion: Stab wird bei Zug etwas dünner
    const hq = h * (1 - (zug ? 1 : -1) * 0.12 * z.rampe * clamp(u * 3, 0.25, 1));
    m += rechteck(x0, cy - hq / 2, L, hq, { fill: farbe, opacity: 0.85, rx: 3 });
    for (let k = 1; k < 10; k++) m += linie(x0 + L * k / 10, cy - hq / 2, x0 + L * k / 10, cy + hq / 2, { stroke: "#fff", opacity: 0.35 });
    const xe = x0 + L;
    m += zug ? pfeil(xe + 6, cy, xe + 90, cy, F.rot, 3.5) : pfeil(xe + 90, cy, xe + 6, cy, F.rot, 3.5);
    m += text(xe + 48, cy - 16, `F = ${zahl(Math.abs(p.F))} N`, { "text-anchor": "middle", fill: F.rot, "font-weight": 600 });
    m += linie(x0 + L0, cy + 40, x0 + L0, cy + 58, { stroke: F.grau }) + linie(xe, cy + 40, xe, cy + 58, { stroke: F.grau });
    m += text((x0 + L0 + xe) / 2, cy + 74, `Δl = ${zahl(p.dl * z.rampe)} mm`, { "text-anchor": "middle", "font-size": 11.5, fill: F.text2, "font-weight": 600 });
    m += text(x0 + L0 / 2, cy + 74, `l = ${zahl(p.l)} mm`, { "text-anchor": "middle", "font-size": 11, fill: F.grau });
    // Auslastungsanzeige
    const bx = 90, by = 240, bw = 560;
    m += text(bx, by - 10, "Auslastung σ / Re", { "font-size": 12, "font-weight": 600 });
    m += rechteck(bx, by, bw, 16, { rx: 8, fill: F.rand });
    m += rechteck(bx, by, bw * clamp(u * z.rampe, 0, 1), 16, { rx: 8, fill: farbe });
    m += text(bx + bw + 10, by + 13, `${zahl(u * 100 * z.rampe)} %`, { "font-weight": 700, fill: farbe });
    m += text(bx, by + 34, `σ = ${zahl((p.sigma || 0) * z.rampe)} N/mm²   ·   Re = ${zahl(p.Re)} N/mm²`, { "font-size": 11, fill: F.grau });
    return { W, H, svg: m };
  }

  // ------------------------------------------------------------------ Querschnitt
  function querschnitt(p, z) {
    const W = 760, H = 380;
    const polys = p.umriss || [];
    if (!polys.length) return { W, H, svg: "" };
    const alle = [].concat(...polys);
    const r = Math.max(...alle.map((q) => Math.max(Math.abs(q[0]), Math.abs(q[1])))) * 1.2 || 1;
    const cx = W / 2, cy = H / 2 + 8, s = (H / 2 - 30) / r;
    const T = (q) => [cx + q[0] * s, cy - q[1] * s];
    let m = text(20, 22, p.titel || "Querschnitt", { "font-size": 12.5, "font-weight": 700 });
    // Raster
    for (const v of ticks(-r, r, 6)) {
      m += linie(cx + v * s, cy - r * s, cx + v * s, cy + r * s, { stroke: F.gitter });
      m += linie(cx - r * s, cy - v * s, cx + r * s, cy - v * s, { stroke: F.gitter });
      m += text(cx + v * s, cy + r * s + 14, zahl(v), { "text-anchor": "middle", "font-size": 10, fill: F.grau });
    }
    const pfadAlle = polys.map((pl) => pfad(pl.map(T), true)).join(" ");
    m += el("path", { d: pfadAlle, "fill-rule": "evenodd", fill: F.akzent, opacity: 0.25 + 0.15 * z.rampe });
    m += el("path", { d: pfadAlle, "fill-rule": "evenodd", fill: "none", stroke: F.akzent, "stroke-width": 2.2 });
    m += linie(cx - r * s, cy, cx + r * s, cy, { stroke: F.rot, "stroke-dasharray": "8 3 2 3" }) + text(cx + r * s - 10, cy - 6, "y", { fill: F.rot, "font-weight": 700 });
    m += linie(cx, cy + r * s, cx, cy - r * s, { stroke: F.rot, "stroke-dasharray": "8 3 2 3" }) + text(cx + 6, cy - r * s + 12, "z", { fill: F.rot, "font-weight": 700 });
    m += kreis(cx, cy, 4, { fill: F.rot });
    if (z.maus) {
      const y = (z.maus.x - cx) / s, zz = (cy - z.maus.y) / s;
      if (Math.abs(y) <= r && Math.abs(zz) <= r) {
        m += linie(z.maus.x, cy, z.maus.x, z.maus.y, { stroke: F.text, "stroke-dasharray": "2 3", opacity: 0.5 });
        m += linie(cx, z.maus.y, z.maus.x, z.maus.y, { stroke: F.text, "stroke-dasharray": "2 3", opacity: 0.5 });
        m += tooltip(z.maus.x, z.maus.y, [`y = ${zahl(y)} mm`, `z = ${zahl(zz)} mm`, `Abstand e = ${zahl(Math.hypot(y, zz))} mm`], W, H);
      }
    } else m += hinweisText(W, "Maus über den Querschnitt: Koordinaten");
    return { W, H, svg: m };
  }

  // ------------------------------------------------------------------ Balken (Vergleich)
  function balkenDiagramm(werte, grenze, einheit, titel, z, o = {}) {
    const W = o.W || 760, H = o.H || 340;
    const b = o.box || { x: 70, y: 50, w: W - 100, h: H - 100 };
    const namen = Object.keys(werte), v = namen.map((k) => werte[k] ?? 0);
    const vmax = Math.max(...v, grenze || 0) * 1.15 || 1;
    const sy = skala(0, vmax, b.y + b.h, b.y), bw = b.w / namen.length;
    let m = achsen(b, (x) => x, sy, [], ticks(0, vmax, 5), { titel, ylabel: einheit });
    let tip = "";
    namen.forEach((n, i) => {
      const zul = /zul|grenz|erf/i.test(n) && !o.alleFarbig;
      const wert = v[i] * z.rampe;
      const ueber = grenze != null && !zul && v[i] > grenze;
      const farbe = o.farben ? o.farben[i] : zul ? F.stahlHell : ueber ? F.rot : F.akzent;
      const x = b.x + i * bw + bw * 0.18, w = bw * 0.64;
      const aktiv = z.maus && z.maus.x >= b.x + i * bw && z.maus.x < b.x + (i + 1) * bw && z.maus.y >= b.y && z.maus.y <= b.y + b.h + 20;
      m += rechteck(x, sy(wert), w, sy(0) - sy(wert), { rx: 4, fill: farbe, opacity: aktiv ? 1 : 0.88 });
      m += text(x + w / 2, sy(wert) - 6, zahl(wert), { "text-anchor": "middle", "font-size": 11, "font-weight": 600, fill: F.text2 });
      m += text(x + w / 2, b.y + b.h + 16, n, { "text-anchor": "middle", "font-size": 11.5, fill: F.text2 });
      if (o.erf && o.erf[n] != null) m += linie(x - 6, sy(o.erf[n]), x + w + 6, sy(o.erf[n]), { stroke: F.text, "stroke-width": 2, "stroke-dasharray": "5 3" });
      if (aktiv) tip = tooltip(x + w / 2, sy(wert), [n, `${zahl(v[i])} ${einheit}`].concat(grenze != null && !zul ? [`Auslastung ${zahl(v[i] / grenze * 100)} %`] : []).concat(o.erf && o.erf[n] != null ? [`erforderlich ≥ ${zahl(o.erf[n])}`] : []), W, H);
    });
    if (grenze != null) m += linie(b.x, sy(grenze), b.x + b.w, sy(grenze), { stroke: F.gruen, "stroke-width": 1.6, "stroke-dasharray": "6 4" }) + text(b.x + b.w, sy(grenze) - 6, `Grenze ${zahl(grenze)}`, { "text-anchor": "end", "font-size": 10.5, fill: F.gruen });
    return { W, H, svg: m + tip };
  }
  const balken = (p, z) => balkenDiagramm(p.werte, p.grenze, p.einheit || "", p.titel || "", z);
  const pressung = (p, z) => balkenDiagramm({ "p vorhanden": p.p, "p zulässig": p.p_zul }, p.p_zul, "N/mm²", "Flächenpressung", z);

  // ------------------------------------------------------------------ Mohrscher Kreis
  function mohr(p, z) {
    const W = 760, H = 420;
    const b = { x: 60, y: 40, w: 400, h: 340 };
    const m0 = p.m, R = Math.max(p.R, 1e-9), a = (p.sx - p.sy) / 2;
    const lim = Math.max(Math.abs(m0) + R, 1) * 1.15;
    const smin = Math.min(-lim * 0.15, m0 - R * 1.3), smax = Math.max(lim * 0.15, m0 + R * 1.3);
    const spanne = Math.max(smax - smin, 2 * R * 1.3 * b.w / b.h);
    const sx = skala(smin, smin + spanne, b.x, b.x + b.w);
    const k = b.w / spanne;   // gleiche Skalierung in beiden Richtungen
    const cy = b.y + b.h / 2, sy = (t) => cy - t * k;
    let m = achsen(b, sx, (t) => sy(t), ticks(smin, smin + spanne, 6), ticks(-b.h / 2 / k, b.h / 2 / k, 5), { titel: "Mohrscher Spannungskreis", xlabel: "σ in N/mm²", ylabel: "τ in N/mm²", xgitter: true });
    m += linie(b.x, cy, b.x + b.w, cy, { stroke: F.stahl }) + (sx(0) > b.x && sx(0) < b.x + b.w ? linie(sx(0), b.y, sx(0), b.y + b.h, { stroke: F.stahl }) : "");
    m += kreis(sx(m0), cy, R * k, { fill: F.akzentHell, "fill-opacity": 0.5, stroke: F.akzent, "stroke-width": 2.2 });
    // Winkel θ des gedrehten Elements: automatisch umlaufend oder per Maus
    let th = BEWEGUNG && z.laeuft ? (z.t * 0.35) % Math.PI : 0;
    if (z.maus && Math.hypot(z.maus.x - sx(m0), z.maus.y - cy) < R * k * 1.6 && z.maus.x < b.x + b.w + 10) {
      const wink = Math.atan2(-(z.maus.y - cy), z.maus.x - sx(m0));   // Winkel im Kreis = 2θ (relativ zu Punkt X)
      const w0 = Math.atan2(p.tau, a);
      th = ((w0 - wink) / 2 + Math.PI) % Math.PI;
    }
    const sth = m0 + a * Math.cos(2 * th) + p.tau * Math.sin(2 * th);
    const tth = -a * Math.sin(2 * th) + p.tau * Math.cos(2 * th);
    const sth2 = m0 - (sth - m0), tth2 = -tth;
    m += linie(sx(p.sx), sy(p.tau), sx(p.sy), sy(-p.tau), { stroke: F.stahl, "stroke-dasharray": "4 3" });
    m += kreis(sx(p.sx), sy(p.tau), 4, { fill: F.stahlDunkel }) + text(sx(p.sx) + 6, sy(p.tau) - 6, "X", { "font-size": 10.5, fill: F.stahlDunkel });
    m += linie(sx(sth), sy(tth), sx(sth2), sy(tth2), { stroke: F.rot, "stroke-width": 2 });
    m += kreis(sx(sth), sy(tth), 6, { fill: F.rot }) + kreis(sx(sth2), sy(tth2), 4, { fill: F.rot, opacity: 0.6 });
    m += kreis(sx(m0 + R), cy, 5, { fill: F.gruen }) + kreis(sx(m0 - R), cy, 5, { fill: F.gruen });
    m += text(sx(m0 + R) + 6, cy + 16, "σ1", { fill: F.gruen, "font-weight": 700, "font-size": 11 }) + text(sx(m0 - R) - 6, cy + 16, "σ2", { fill: F.gruen, "font-weight": 700, "font-size": 11, "text-anchor": "end" });
    // gedrehtes Element
    const ex = 610, ey = 200, s = 48;
    m += text(500, 40, `Element gedreht um θ = ${zahl(th * 180 / Math.PI)}°`, { "font-size": 12.5, "font-weight": 700 });
    const rot = (x, y) => [ex + x * Math.cos(th) - y * Math.sin(th), ey - (x * Math.sin(th) + y * Math.cos(th))];
    m += polygon([rot(-s, -s), rot(s, -s), rot(s, s), rot(-s, s)], { fill: F.akzentHell, stroke: F.akzent, "stroke-width": 2 });
    const skal = 34 / Math.max(Math.abs(m0) + R, 1);
    const nPfeil = (x, y, nx, ny, wert) => {
      const l = Math.abs(wert) * skal + 4, aus = wert >= 0;
      const [ax, ay] = rot(x, y), [bx2, by2] = rot(x + nx * l, y + ny * l);
      return aus ? pfeil(ax, ay, bx2, by2, F.rot, 2.2, 8) : pfeil(bx2, by2, ax, ay, F.rot, 2.2, 8);
    };
    m += nPfeil(s, 0, 1, 0, sth) + nPfeil(-s, 0, -1, 0, sth) + nPfeil(0, s, 0, 1, sth2) + nPfeil(0, -s, 0, -1, sth2);
    const tl = Math.abs(tth) * skal * 0.9 + 4, sgn = tth >= 0 ? 1 : -1;
    for (const [x, y, dx, dy] of [[s + 5, -tl / 2 * sgn, 0, tl * sgn], [-s - 5, tl / 2 * sgn, 0, -tl * sgn], [-tl / 2 * sgn, s + 5, tl * sgn, 0], [tl / 2 * sgn, -s - 5, -tl * sgn, 0]]) {
      const [ax, ay] = rot(x, y), [bx2, by2] = rot(x + dx, y + dy);
      m += pfeil(ax, ay, bx2, by2, F.orange, 2, 7);
    }
    m += text(500, 330, `σ = ${zahl(sth)} N/mm²`, { fill: F.rot, "font-weight": 600 });
    m += text(500, 350, `τ = ${zahl(tth)} N/mm²`, { fill: F.orange, "font-weight": 600 });
    m += text(500, 375, `σ1 = ${zahl(m0 + R)}  ·  σ2 = ${zahl(m0 - R)} N/mm²`, { "font-size": 11, fill: F.grau });
    m += hinweisText(W, "Maus auf den Kreis: Schnittwinkel wählen");
    return { W, H, svg: m };
  }

  // ------------------------------------------------------------------ Passfeder
  function passfeder(p, z) {
    const W = 760, H = 360;
    const cx = 230, cy = 185, s = 120 / (p.d * 0.8 + 1e-9) * 0.8;
    const R = p.d / 2 * s, Rn = R * 1.6;
    const a = BEWEGUNG && z.laeuft ? z.t * 0.5 : 0;
    const rot = (x, y) => [cx + x * Math.cos(a) - y * Math.sin(a), cy - (x * Math.sin(a) + y * Math.cos(a))];
    let m = text(20, 22, "Welle-Nabe-Verbindung (dreht)", { "font-size": 12.5, "font-weight": 700 });
    m += kreis(cx, cy, Rn, { fill: "#e2e8f0", stroke: F.stahlDunkel, "stroke-width": 1.5 });
    m += kreis(cx, cy, R, { fill: F.akzent, opacity: 0.35, stroke: F.akzent, "stroke-width": 2 });
    const b = p.b * s, h = p.h * s, t1 = p.t1 * s;
    m += polygon([rot(-b / 2, R - t1), rot(b / 2, R - t1), rot(b / 2, R - t1 + h), rot(-b / 2, R - t1 + h)], { fill: F.orange, stroke: "#b45309", "stroke-width": 1.2 });
    for (let k = 0; k < 4; k++) {   // Pressung auf die Flanke
      const yy = R - t1 + h * (0.15 + 0.7 * k / 3);
      const [x1, y1] = rot(b / 2 + 16, yy), [x2, y2] = rot(b / 2 + 2, yy);
      m += pfeil(x1, y1, x2, y2, F.rot, 1.6, 6);
    }
    m += text(cx, cy + 4, `Ø${zahl(p.d)}`, { "text-anchor": "middle", "font-weight": 700 });
    m += text(450, 120, `Passfeder ${zahl(p.b)} × ${zahl(p.h)} mm`, { "font-size": 14, "font-weight": 700 });
    m += text(450, 145, `Nuttiefe Welle t1 = ${zahl(p.t1)} mm`, { fill: F.text2 });
    m += text(450, 165, `tragende Höhe in der Nabe h − t1 = ${zahl(p.h - p.t1)} mm`, { fill: F.text2 });
    m += text(450, 200, "Rote Pfeile: Flächenpressung an der", { fill: F.grau, "font-size": 11.5 });
    m += text(450, 216, "Nutflanke beim Übertragen des Moments", { fill: F.grau, "font-size": 11.5 });
    return { W, H, svg: m };
  }

  // ------------------------------------------------------------------ Zahnräder
  function zahnkontur(zz, rf, ra, mx, my, phase) {
    const tau = 2 * Math.PI / zz, pts = [];
    for (let k = 0; k < zz; k++) {
      const c = phase + k * tau;
      for (const [r, w] of [[rf, -0.5], [rf, -0.32], [ra, -0.14], [ra, 0.14], [rf, 0.32]])
        pts.push([mx + r * Math.cos(c + w * tau), my - r * Math.sin(c + w * tau)]);
    }
    return pts;
  }
  function zahnrad(p, z) {
    const W = 760, H = 400;
    const breite = 430, hoehe = 330, ox = 20, oy = 45;
    const gesamtB = p.d1 / 2 + p.a + p.d2 / 2 + 2 * p.mn, gesamtH = Math.max(p.d1, p.d2) + 2 * p.mn;
    const s = Math.min(breite / gesamtB, hoehe / gesamtH);
    const c1 = [ox + (p.d1 / 2 + p.mn) * s, oy + hoehe / 2], c2 = [c1[0] + p.a * s, c1[1]];
    const u = p.z2 / p.z1;
    const w1 = BEWEGUNG && z.laeuft ? z.t * 2 * Math.PI * 0.12 * Math.min(2.5, Math.max(0.6, 1 / Math.sqrt(u))) : 0;
    const w2 = -w1 / u;
    const r1 = p.d1 / 2 * s, r2 = p.d2 / 2 * s, mn = p.mn * s;
    let m = text(20, 22, "Radpaar im Eingriff", { "font-size": 12.5, "font-weight": 700 });
    m += polygon(zahnkontur(p.z1, r1 - 1.25 * mn, r1 + mn, c1[0], c1[1], w1), { fill: F.akzent, opacity: 0.55, stroke: F.akzentDunkel, "stroke-width": 0.8 });
    m += polygon(zahnkontur(p.z2, r2 - 1.25 * mn, r2 + mn, c2[0], c2[1], Math.PI + Math.PI / p.z2 + w2), { fill: F.orange, opacity: 0.55, stroke: "#b45309", "stroke-width": 0.8 });
    for (const [c, r] of [[c1, r1], [c2, r2]]) {
      m += kreis(c[0], c[1], r, { fill: "none", stroke: F.stahlDunkel, "stroke-dasharray": "4 3", "stroke-width": 0.8 });
      m += kreis(c[0], c[1], Math.max(3, r * 0.18), { fill: "#fff", stroke: F.stahlDunkel });
    }
    // Speichen als Drehmarke
    for (const [c, r, w] of [[c1, r1, w1], [c2, r2, w2]])
      for (let k = 0; k < 3; k++) {
        const a = w + k * 2 * Math.PI / 3;
        m += linie(c[0] + Math.cos(a) * r * 0.2, c[1] - Math.sin(a) * r * 0.2, c[0] + Math.cos(a) * r * 0.6, c[1] - Math.sin(a) * r * 0.6, { stroke: "#fff", "stroke-width": 3, opacity: 0.8 });
      }
    // Wälzpunkt und Umfangskraft
    const C = [c1[0] + r1, c1[1]];
    m += kreis(C[0], C[1], 4, { fill: F.rot });
    m += pfeil(C[0], C[1] + 6, C[0], C[1] + 6 + 55, F.rot, 2.6);
    m += text(C[0] + 8, C[1] + 50, `F_t = ${zahl(p.Ft)} N`, { fill: F.rot, "font-size": 11.5, "font-weight": 600 });
    m += text(c1[0], c1[1] - r1 - mn - 10, `n1 = ${zahl(p.n1)} 1/min`, { "text-anchor": "middle", "font-size": 11, fill: F.akzentDunkel, "font-weight": 600 });
    m += text(c2[0], c2[1] - r2 - mn - 10, `n2 = ${zahl(p.n2)} 1/min`, { "text-anchor": "middle", "font-size": 11, fill: "#b45309", "font-weight": 600 });
    m += text(ox, H - 10, `i = ${zahl(u)} · v = ${zahl(p.v)} m/s · a = ${zahl(p.a)} mm (Drehung verlangsamt)`, { "font-size": 10.5, fill: F.grau });
    const r = balkenDiagramm(p.sicherheiten, null, "", "Sicherheiten (– – erforderlich)", z,
      { W, H, box: { x: 500, y: 60, w: 240, h: 290 }, erf: p.erf, alleFarbig: true,
        farben: Object.keys(p.sicherheiten).map((k) => (p.sicherheiten[k] ?? 99) >= p.erf[k] ? F.gruen : F.rot) });
    return { W, H, svg: m + r.svg };
  }

  // ------------------------------------------------------------------ Pneumatik-/Hydraulikzylinder
  function zylinder(p, z) {
    const W = 760, H = 470;
    // Zykluszeit: Hydraulik aus realen Zeiten (begrenzt), Pneumatik aus Doppelhüben
    let ta, te, zeitraffer = false;
    if (p.hydraulik) {
      ta = clamp(p.t_aus || 1, 0.7, 4); te = clamp(p.t_ein || 1, 0.7, 4);
      zeitraffer = ta !== p.t_aus || te !== p.t_ein;
    } else {
      const halbe = 60 / Math.max(p.spiele || 10, 0.1) / 2;
      ta = te = clamp(halbe * 0.8, 0.6, 3); zeitraffer = halbe * 0.8 !== ta;
    }
    const pause = 0.5, zyklus = ta + pause + te + pause;
    let tz = BEWEGUNG && z.laeuft ? z.t % zyklus : ta + pause / 2;
    let s, phase;
    if (tz < ta) { s = glatt(tz / ta); phase = "aus"; }
    else if (tz < ta + pause) { s = 1; phase = "halt"; }
    else if (tz < ta + pause + te) { s = 1 - glatt((tz - ta - pause) / te); phase = "ein"; }
    else { s = 0; phase = "halt"; }
    // Geometrie der Skizze
    const x0 = 40, Lr = 230, cy = 140, Dp = 84, dp = Math.max(10, Dp * p.d / p.D), wand = 8, kb = 20;
    const hubPx = Lr - kb - 8, kx = x0 + 4 + s * hubPx;
    const druck = p.hydraulik ? "#fb923c" : "#fcd34d", druckHell = p.hydraulik ? "#ffedd5" : "#fef9c3";
    let m = text(20, 22, `${p.hydraulik ? "Hydraulik" : "Pneumatik"}zylinder Ø${zahl(p.D)} / Ø${zahl(p.d)}`, { "font-size": 12.5, "font-weight": 700 });
    m += text(20, 38, `${zahl(p.p)} bar · Hub ${zahl(p.hub)} mm${zeitraffer ? " · Bewegung im Zeitraffer" : ""}`, { "font-size": 11, fill: F.grau });
    // Druckräume
    const links = phase === "aus" || (phase === "halt" && s > 0.5);
    m += rechteck(x0, cy - Dp / 2, kx - x0, Dp, { fill: links ? druck : druckHell });
    m += rechteck(kx + kb, cy - Dp / 2, x0 + Lr - kx - kb, Dp, { fill: links ? druckHell : druck });
    // Rohr, Deckel
    m += rechteck(x0, cy - Dp / 2 - wand, Lr, wand, { fill: F.stahl }) + rechteck(x0, cy + Dp / 2, Lr, wand, { fill: F.stahl });
    m += rechteck(x0 - 14, cy - Dp / 2 - wand - 6, 14, Dp + 2 * wand + 12, { fill: F.stahlDunkel, rx: 2 });
    m += rechteck(x0 + Lr, cy - Dp / 2 - wand - 6, 14, Dp + 2 * wand + 12, { fill: F.stahlDunkel, rx: 2 });
    // Kolben + Stange
    const stEnde = kx + kb + (Lr - kb) + 26;
    m += rechteck(kx + kb, cy - dp / 2, stEnde - kx - kb, dp, { fill: "url(#stange)", stroke: F.stahlDunkel, "stroke-width": 0.8 });
    m += rechteck(kx, cy - Dp / 2 + 1, kb, Dp - 2, { fill: F.akzent, rx: 2 });
    m += rechteck(kx + kb / 2 - 2, cy - Dp / 2 + 1, 4, Dp - 2, { fill: "#1e3a8a", opacity: 0.6 });
    // Anschlüsse mit Strömung
    const fluss = BEWEGUNG && z.laeuft ? (z.t * 40) % 12 : 0;
    for (const [x, aktiv] of [[x0 + 14, phase === "aus"], [x0 + Lr - 14, phase === "ein"]]) {
      m += rechteck(x - 6, cy - Dp / 2 - wand - 26, 12, 26, { fill: F.stahlDunkel });
      if (aktiv) m += linie(x, cy - Dp / 2 - wand - 26, x, cy - Dp / 2 - 2, { stroke: druck, "stroke-width": 5, "stroke-dasharray": "6 6", "stroke-dashoffset": -fluss });
    }
    m += text(x0 + 14, cy - Dp / 2 - wand - 32, "A", { "text-anchor": "middle", "font-size": 10.5, fill: F.grau }) + text(x0 + Lr - 14, cy - Dp / 2 - wand - 32, "B", { "text-anchor": "middle", "font-size": 10.5, fill: F.grau });
    // Kraftpfeil in Lastrichtung
    const Fr = p.aus ? p.F_aus : p.F_ein;
    if ((p.aus && phase === "aus") || (!p.aus && phase === "ein") || !BEWEGUNG || !z.laeuft) {
      m += p.aus ? pfeil(stEnde + 4, cy, stEnde + 52, cy, F.rot, 3.5) : pfeil(stEnde + 52, cy, stEnde + 4, cy, F.rot, 3.5);
      m += text(stEnde + 28, cy - 14, `${zahl(Fr)} N`, { "text-anchor": "middle", fill: F.rot, "font-weight": 700, "font-size": 12 });
    }
    m += text(x0 + Lr / 2, cy + Dp / 2 + wand + 22, phase === "aus" ? "▶ fährt aus" : phase === "ein" ? "◀ fährt ein" : "Endlage", { "text-anchor": "middle", "font-size": 11.5, "font-weight": 600, fill: F.text2 });
    // Anzahl
    m += rechteck(600, 70, 145, 100, { rx: 12, fill: F.akzentHell });
    m += text(672, 108, `${p.n} ×`, { "text-anchor": "middle", "font-size": 30, "font-weight": 800, fill: F.akzentDunkel });
    m += text(672, 130, "Zylinder nötig", { "text-anchor": "middle", "font-size": 12, fill: F.akzentDunkel });
    m += text(672, 150, `gesamt ${zahl(p.n * Fr)} N`, { "text-anchor": "middle", "font-size": 11, fill: F.text2 });

    // Anzahl je Baugröße (anklickbar)
    const gr = p.groessen || [];
    const b = { x: 70, y: 262, w: 660, h: 155 };
    const nmax = Math.max(...gr.map((g) => g.n), 2);
    const lg = (v) => Math.log10(v);
    const sy = skala(0, lg(nmax) * 1.1 + 0.05, b.y + b.h, b.y);
    const yt = [1, 2, 5, 10, 20, 50, 100, 200, 500, 1000, 2000, 5000].filter((v) => v <= nmax * 1.25);
    m += achsen(b, (x) => x, (v) => sy(lg(v)), [], yt, { titel: `Benötigte Anzahl je Baugröße für ${zahl(p.F_erf)} N${p.klickbar ? " (anklicken zum Auswählen)" : ""}`, ylabel: "Anzahl (log.)", xlabel: "Kolben-Ø in mm", yfmt: (v) => String(v) });
    const bw = b.w / gr.length;
    let tip = "", ziel = null;
    gr.forEach((g, i) => {
      const x = b.x + i * bw + bw * 0.15, w = bw * 0.7, gewaehlt = g.D === p.D;
      const hb = Math.max(3, sy(0) - sy(lg(g.n) + 0.05)) * z.rampe;
      const aktiv = z.maus && z.maus.x >= b.x + i * bw && z.maus.x < b.x + (i + 1) * bw && z.maus.y >= b.y - 10 && z.maus.y <= b.y + b.h + 24;
      m += rechteck(x, sy(0) - hb, w, hb, { rx: 3, fill: gewaehlt ? F.akzent : aktiv ? "#93c5fd" : F.stahlHell });
      if (g.n <= 99) m += text(x + w / 2, sy(0) - hb - 5, String(g.n), { "text-anchor": "middle", "font-size": 10.5, "font-weight": gewaehlt ? 700 : 500, fill: F.text2 });
      m += text(x + w / 2, b.y + b.h + 15, String(g.D), { "text-anchor": "middle", "font-size": 10.5, fill: gewaehlt ? F.akzentDunkel : F.grau, "font-weight": gewaehlt ? 700 : 400 });
      if (aktiv) {
        ziel = g;
        tip = tooltip(x + w / 2, sy(0) - hb, [`Ø ${g.D} / Stange Ø ${g.d}`, `F aus = ${zahl(g.F_aus)} N`, `F ein = ${zahl(g.F_ein)} N`, `${g.n} Zylinder nötig`, gewaehlt ? "ausgewählt" : p.klickbar ? "Klicken zum Übernehmen" : "zum Vergleich"], W, H);
      }
    });
    return { W, H, svg: m + tip, cursor: ziel && ziel.D !== p.D && p.klickbar ? "pointer" : "",
      klick: ziel && ziel.D !== p.D && p.klickbar ? { typ: "auswahl", key: "g", wert: `Ø ${ziel.D} (Stange Ø ${ziel.d})` } : null };
  }


  // ------------------------------------------------------------------ Geometrie-Skizze (Flächen, Körper)
  function tonFarbe(t) {
    const a = [29, 78, 216], b = [219, 234, 254], u = clamp(t, 0, 1);
    return `rgb(${a.map((v, i) => Math.round(v + (b[i] - v) * u)).join(",")})`;
  }
  function skizze(p, z) {
    const W = 760, H = 420;
    const pts = [];
    const sammeln = (l) => { for (const q of l) pts.push(q); };
    for (const f of p.flaechen || []) for (const pf of f.pfade) sammeln(pf);
    for (const gr of [p.linien, p.verdeckt, p.hilfs]) for (const l of gr || []) sammeln(l);
    const massPunkte = (m) => {
      const dx = m.bis[0] - m.von[0], dy = m.bis[1] - m.von[1], lg = Math.hypot(dx, dy) || 1;
      const nx = -dy / lg, ny = dx / lg;
      return { nx, ny, a: [m.von[0] + nx * m.abstand, m.von[1] + ny * m.abstand], b: [m.bis[0] + nx * m.abstand, m.bis[1] + ny * m.abstand] };
    };
    for (const m of p.masse || []) { const q = massPunkte(m); pts.push(m.von, m.bis, q.a, q.b); }
    if (!pts.length) return { W, H, svg: "" };
    const xs = pts.map((q) => q[0]), ys = pts.map((q) => q[1]);
    const x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
    const box = { x: 95, y: 50, w: W - 190, h: H - 92 };   // Rand für Maßtexte
    const s = Math.min(box.w / ((x1 - x0) || 1), box.h / ((y1 - y0) || 1));
    const ox = box.x + (box.w - (x1 - x0) * s) / 2, oy = box.y + (box.h + (y1 - y0) * s) / 2;
    const T = (q) => [ox + (q[0] - x0) * s, oy - (q[1] - y0) * s];
    const r = z.rampe;
    let m = text(20, 24, p.titel || "Skizze", { "font-size": 13, "font-weight": 700 });
    // Flächen
    for (const f of p.flaechen || []) {
      const d = f.pfade.map((pf) => pfad(pf.map(T), true)).join(" ");
      if (f.rand) {
        m += el("path", { d, "fill-rule": "evenodd", fill: F.akzent, opacity: (0.22 * r).toFixed(3) });
        m += el("path", { d, "fill-rule": "evenodd", fill: "none", stroke: F.akzent, "stroke-width": 2.4, "stroke-linejoin": "round" });
      } else {
        m += el("path", { d, "fill-rule": "evenodd", fill: f.kugel ? "url(#kugel)" : tonFarbe(f.ton), "fill-opacity": (0.35 + 0.6 * r).toFixed(3),
          stroke: f.kugel ? "none" : tonFarbe(f.ton), "stroke-width": 0.6, "stroke-linejoin": "round" });
      }
    }
    const zug = (l, o) => el("path", Object.assign({ d: pfad(l.map(T)), fill: "none", "stroke-linejoin": "round", "stroke-linecap": "round" }, o));
    for (const l of p.hilfs || []) m += zug(l, { stroke: F.rot, "stroke-width": 1, "stroke-dasharray": "10 3 2 3", opacity: 0.75 });
    for (const l of p.verdeckt || []) m += zug(l, { stroke: F.stahlDunkel, "stroke-width": 1.1, "stroke-dasharray": "5 4" });
    for (const l of p.linien || []) m += zug(l, { stroke: F.akzentDunkel, "stroke-width": p.raum ? 1.8 : 1.6 });
    // Maße
    const mo = clamp((r - 0.35) / 0.65, 0, 1);
    for (const ms of p.masse || []) {
      const q = massPunkte(ms);
      const A = T(ms.von), B = T(ms.bis), a = T(q.a), b = T(q.b);
      const sn = [q.nx, -q.ny];   // Normale in Bildschirmrichtung (y nach unten)
      let g = "";
      if (Math.abs(ms.abstand) > 1e-9) {
        const ue = Math.sign(ms.abstand) * 5;
        g += linie(A[0], A[1], a[0] + sn[0] * ue, a[1] + sn[1] * ue, { stroke: F.grau, "stroke-width": 0.8 });
        g += linie(B[0], B[1], b[0] + sn[0] * ue, b[1] + sn[1] * ue, { stroke: F.grau, "stroke-width": 0.8 });
      }
      const w = Math.atan2(b[1] - a[1], b[0] - a[0]), k = 8, n = 3;
      const spitze = (P, r0) => polygon([P, [P[0] + Math.cos(w + r0) * k - Math.sin(w + r0) * n, P[1] + Math.sin(w + r0) * k + Math.cos(w + r0) * n],
        [P[0] + Math.cos(w + r0) * k + Math.sin(w + r0) * n, P[1] + Math.sin(w + r0) * k - Math.cos(w + r0) * n]], { fill: F.text });
      g += linie(a[0], a[1], b[0], b[1], { stroke: F.text, "stroke-width": 1 }) + spitze(a, 0) + spitze(b, Math.PI);
      const vz = ms.abstand < 0 ? -1 : 1;
      const tx = (a[0] + b[0]) / 2 + sn[0] * 11 * vz, ty = (a[1] + b[1]) / 2 + sn[1] * 11 * vz;
      const bw = ms.text.length * 6.8 + 8;
      g += rechteck(tx - bw / 2, ty - 9, bw, 17, { rx: 4, fill: "#ffffff", opacity: 0.9 });
      g += text(tx, ty + 4, ms.text, { "text-anchor": "middle", "font-size": 12, "font-weight": 600, fill: F.text });
      m += el("g", { opacity: mo.toFixed(3) }, g);
    }
    for (const pt of p.punkte || []) {
      const P = T(pt.p);
      m += text(P[0] + 5, P[1] - 5, pt.text, { "font-size": 12, "font-weight": 600, fill: F.text2 });
    }
    // Hinweis bzw. Ergebnis beim Überfahren
    if (z.maus && z.maus.y > 30) m += tooltip(z.maus.x, z.maus.y, p.info || [], W, H);
    else m += hinweisText(W, "Maus über die Skizze: Ergebnisse");
    return { W, H, svg: m };
  }

  // ------------------------------------------------------------------ Auflagerkräfte (vier Auflager)
  function reaktionen(p, lasten) {   // gleiche Rechnung wie statik.py (für die Vorschau beim Überfahren)
    const a = p.a, b = p.b;
    const Fg = lasten.reduce((s, l) => s + l.F, 0);
    if (!(Fg > 0)) return null;
    const xs = lasten.reduce((s, l) => s + l.F * l.x, 0) / Fg, ys = lasten.reduce((s, l) => s + l.F * l.y, 0) / Fg;
    const E = [[0, 0], [a, 0], [a, b], [0, b]];
    let R;
    if (p.steif) {
      const ex = xs - a / 2, ey = ys - b / 2, vz = [[-1, -1], [1, -1], [1, 1], [-1, 1]];
      R = vz.map(([sx, sy]) => Fg / 4 + sx * Fg * ex / (2 * a) + sy * Fg * ey / (2 * b));
      const innen = xs >= 0 && xs <= a && ys >= 0 && ys <= b;
      if (p.nur_druck && Math.min(...R) < 0 && innen) {
        const k = R.indexOf(Math.min(...R));
        const rest = [0, 1, 2, 3].filter((i) => i !== k);
        const [[x1, y1], [x2, y2], [x3, y3]] = rest.map((i) => E[i]);
        const det = (x2 - x1) * (y3 - y1) - (x3 - x1) * (y2 - y1);
        const l2 = ((xs - x1) * (y3 - y1) - (x3 - x1) * (ys - y1)) / det;
        const l3 = ((x2 - x1) * (ys - y1) - (xs - x1) * (y2 - y1)) / det;
        R = [0, 0, 0, 0];
        [1 - l2 - l3, l2, l3].forEach((l, j) => { R[rest[j]] = Fg * l; });
      }
    } else {
      R = [0, 0, 0, 0];
      for (const l of lasten) {
        const u = l.x / a, v = l.y / b;
        R[0] += l.F * (1 - u) * (1 - v); R[1] += l.F * u * (1 - v); R[2] += l.F * u * v; R[3] += l.F * (1 - u) * v;
      }
    }
    return { R, xs, ys };
  }

  function auflager(p, z) {
    const W = 760, H = 440, E = p.einheit;
    const a = p.a, b = p.b, R = p.R;
    const ziel = p.ziel || {};
    const pts = [[0, 0], [a, b]].concat(p.lasten.map((l) => [l.x, l.y]));
    const x0 = Math.min(...pts.map((q) => q[0])), x1 = Math.max(...pts.map((q) => q[0]));
    const y0 = Math.min(...pts.map((q) => q[1])), y1 = Math.max(...pts.map((q) => q[1]));
    const box = { x: 70, y: 66, w: 390, h: 300 };
    const s = Math.min(box.w / ((x1 - x0) || 1), box.h / ((y1 - y0) || 1));
    const ox = box.x + (box.w - (x1 - x0) * s) / 2, oy = box.y + (box.h + (y1 - y0) * s) / 2;
    const T = (x, y) => [ox + (x - x0) * s, oy - (y - y0) * s];
    const inv = (X, Y) => [(X - ox) / s + x0, (oy - Y) / s + y0];
    let m = text(20, 24, `Draufsicht – ${p.steif ? "steifer" : "weicher"} Rahmen`, { "font-size": 13, "font-weight": 700 });
    // Grundriss: Bereich aller Lasten (Auskragung) und Auflagerrechteck
    const [ax0, ay0] = T(x0, y1), [ax1, ay1] = T(x1, y0);
    if (x0 < 0 || y0 < 0 || x1 > a || y1 > b)
      m += rechteck(ax0 - 14, ay0 - 14, ax1 - ax0 + 28, ay1 - ay0 + 28, { rx: 6, fill: "#f8fafc", stroke: F.stahlHell, "stroke-dasharray": "6 4" });
    const [pa, pb] = [T(0, b), T(a, 0)];
    m += rechteck(pa[0] - 10, pa[1] - 10, pb[0] - pa[0] + 20, pb[1] - pa[1] + 20, { rx: 6, fill: F.stahlHell, opacity: 0.55, stroke: F.stahl, "stroke-width": 1.5 });
    m += linie(pa[0], pa[1], pb[0], pb[1], { stroke: F.stahl, "stroke-dasharray": "3 4" }) + linie(pa[0], pb[1], pb[0], pa[1], { stroke: F.stahl, "stroke-dasharray": "3 4" });
    // Maße a, b
    const A0 = T(0, 0), B0 = T(a, 0), D0 = T(0, b);
    m += pfeil(A0[0] + 2, A0[1] + 50, B0[0], B0[1] + 50, F.grau, 1, 7) + pfeil(B0[0] - 2, B0[1] + 50, A0[0], A0[1] + 50, F.grau, 1, 7);
    m += text((A0[0] + B0[0]) / 2, A0[1] + 46, `a = ${zahl(a)} mm`, { "text-anchor": "middle", "font-size": 11, fill: F.grau });
    m += pfeil(A0[0] - 34, A0[1] - 2, D0[0] - 34, D0[1], F.grau, 1, 7) + pfeil(D0[0] - 34, D0[1] + 2, A0[0] - 34, A0[1], F.grau, 1, 7);
    m += text(A0[0] - 40, (A0[1] + D0[1]) / 2, `b = ${zahl(b)}`, { "text-anchor": "end", "font-size": 11, fill: F.grau });
    // Vorschau: Ziel-Last an die Mausposition setzen
    let vorschau = null, mpos = null;
    if (z.maus && z.maus.x > box.x - 30 && z.maus.x < box.x + box.w + 30 && z.maus.y > box.y - 30 && z.maus.y < box.y + box.h + 30) {
      mpos = inv(z.maus.x, z.maus.y).map((v) => Math.round(v / 10) * 10);
      const lasten = p.lasten.map((l) => l.name === ziel.name ? { name: l.name, F: l.F, x: mpos[0], y: mpos[1] } : l);
      vorschau = reaktionen(p, lasten);
    }
    const Rz = vorschau ? vorschau.R : R;
    const rmax = Math.max(...R.map(Math.abs), ...Rz.map(Math.abs), 1e-9);
    // Lasten
    const viele = p.lasten.length > 6;   // dann nur kurze Namen (L1, L2 …) – Werte stehen in der Tabelle
    for (const l of p.lasten) {
      const bewegt = vorschau && l.name === ziel.name;
      const [X, Y] = bewegt ? T(mpos[0], mpos[1]) : T(l.x, l.y);
      const fall = BEWEGUNG ? (1 - z.rampe) * -40 : 0;
      m += el("g", { opacity: bewegt ? 0.75 : 1 },
        pfeil(X, Y - 34 + fall, X, Y - 3 + fall, l.F >= 0 ? F.orange : F.akzent, 3, 9)
        + kreis(X, Y, 4, { fill: l.F >= 0 ? F.orange : F.akzent })
        + text(X + 7, Y - 22 + fall, viele ? l.name.replace("Eigengewicht ", "").replace("Last ", "L") : `${l.name.replace("Eigengewicht ", "")}: ${zahl(l.F)} ${E}`, { "font-size": 11, "font-weight": 600, fill: F.text2 }));
    }
    // Resultierende
    const rs = vorschau || p;
    const [RX, RY] = T(rs.xs, rs.ys);
    m += linie(RX - 7, RY - 7, RX + 7, RY + 7, { stroke: F.text, "stroke-width": 2.4 }) + linie(RX - 7, RY + 7, RX + 7, RY - 7, { stroke: F.text, "stroke-width": 2.4 });
    m += text(RX, RY + 22, "Resultierende", { "text-anchor": "middle", "font-size": 10.5, fill: F.text2 });
    // Auflager
    [[0, 0], [a, 0], [a, b], [0, b]].forEach(([x, y], i) => {
      const [X, Y] = T(x, y), v = Rz[i], n = "ABCD"[i];
      const farbe = v < -1e-9 ? F.rot : Math.abs(v) < 1e-9 ? F.stahl : F.gruen;
      const rad = (6 + 20 * Math.sqrt(Math.abs(v) / rmax)) * z.rampe;
      m += kreis(X, Y, rad, { fill: farbe, opacity: 0.28 }) + kreis(X, Y, 6, { fill: farbe, stroke: "#fff", "stroke-width": 2 });
      const oben = y > 0;
      m += text(X, Y + (oben ? -rad - 8 : rad + 18), `${n}: ${zahl(v)} ${E}`, { "text-anchor": "middle", "font-size": 12, "font-weight": 700, fill: v < -1e-9 ? F.rot : F.text });
    });
    // Balken der Auflagerkräfte
    const bb = { x: 540, y: 70, w: 200, h: 300 };
    const vmax = Math.max(...Rz, p.R_zul || 0, 0) * 1.15 || 1, vmin = Math.min(...Rz, 0) * 1.15;
    const sy = skala(vmin, vmax, bb.y + bb.h, bb.y);
    m += achsen(bb, (x) => x, sy, [], ticks(vmin, vmax, 5), { titel: "Auflagerkräfte", ylabel: E });
    m += linie(bb.x, sy(0), bb.x + bb.w, sy(0), { stroke: F.stahl });
    const bw = bb.w / 4;
    Rz.forEach((v, i) => {
      const w = v * z.rampe, x = bb.x + i * bw + bw * 0.2;
      const y = Math.min(sy(w), sy(0)), hh = Math.abs(sy(w) - sy(0));
      m += rechteck(x, y, bw * 0.6, hh, { rx: 3, fill: v < -1e-9 ? F.rot : F.gruen, opacity: vorschau ? 0.6 : 0.9 });
      m += text(x + bw * 0.3, v >= 0 ? y - 5 : y + hh + 13, zahl(v), { "text-anchor": "middle", "font-size": 10.5, "font-weight": 600, fill: F.text2 });
      m += text(x + bw * 0.3, bb.y + bb.h + 16, "ABCD"[i], { "text-anchor": "middle", "font-size": 11.5, "font-weight": 700, fill: F.text2 });
    });
    if (p.R_zul > 0) m += linie(bb.x, sy(p.R_zul), bb.x + bb.w, sy(p.R_zul), { stroke: F.rot, "stroke-width": 1.5, "stroke-dasharray": "6 4" })
      + text(bb.x + bb.w, sy(p.R_zul) - 5, `zulässig ${zahl(p.R_zul)}`, { "text-anchor": "end", "font-size": 10.5, fill: F.rot });
    let klick = null, tip = "";
    if (vorschau) {
      tip = tooltip(z.maus.x, z.maus.y, [`${ziel.name} nach x = ${zahl(mpos[0])}, y = ${zahl(mpos[1])} mm`,
        `A ${zahl(Rz[0])} · B ${zahl(Rz[1])} · C ${zahl(Rz[2])} · D ${zahl(Rz[3])} ${E}`, "Klicken: Lage übernehmen"], W, H);
      const werte = {};
      werte[ziel.x] = mpos[0]; werte[ziel.y] = mpos[1];
      klick = { typ: "werte", werte };
    } else m += hinweisText(W, `Maus über die Draufsicht: ${ziel.name || "Last"} verschieben (Vorschau), Klick übernimmt`);
    return { W, H, svg: m + tip, cursor: klick ? "crosshair" : "", klick };
  }


  // ------------------------------------------------------------------ Verläufe (mehrere Felder untereinander)
  const PALETTE = ["#2563eb", "#f59e0b", "#16a34a", "#dc2626", "#64748b", "#7c3aed"];
  function interpol(xs, ys, x) {
    if (!xs.length) return null;
    if (x <= xs[0]) return ys[0];
    for (let i = 1; i < xs.length; i++) {
      if (x <= xs[i]) { const u = (x - xs[i - 1]) / ((xs[i] - xs[i - 1]) || 1); return ys[i - 1] + (ys[i] - ys[i - 1]) * u; }
    }
    return ys[ys.length - 1];
  }
  function verlauf(p, z) {
    const W = 760, felder = p.felder || [];
    const hf = felder.length === 1 ? 300 : felder.length === 2 ? 170 : 130;
    const G = felder.length > 1 ? 66 : 46;   // Abstand zwischen den Feldern (Platz für Achsenzahlen + nächsten Titel)
    const H = 50 + felder.length * (hf + G) + 10;
    const alleX = [].concat(...felder.map((f) => [].concat(...f.kurven.map((k) => k.x))));
    if (!alleX.length) return { W, H, svg: "" };
    const x0 = p.x0 != null ? p.x0 : Math.min(...alleX), x1 = p.x1 != null ? p.x1 : Math.max(...alleX);
    let m = text(20, 24, p.titel || "", { "font-size": 13, "font-weight": 700 });
    let tip = [];
    const bx = { x: 78, w: W - 110 };
    const sx = skala(x0, x1, bx.x, bx.x + bx.w);
    const mx = z.maus && z.maus.x >= bx.x && z.maus.x <= bx.x + bx.w ? sx.inv(z.maus.x) : null;
    const xEnde = x0 + (x1 - x0) * z.rampe;
    felder.forEach((f, fi) => {
      const b = { x: bx.x, y: 50 + fi * (hf + G) + 20, w: bx.w, h: hf };
      const ys = [].concat(...f.kurven.map((k) => k.y)).filter(Number.isFinite).concat(f.grenze != null ? [f.grenze] : []);
      let y0 = Math.min(0, ...ys), y1 = Math.max(0, ...ys);
      if (f.log) { y0 = Math.max(1e-9, Math.min(...ys.filter((v) => v > 0))); y1 = Math.max(...ys); }
      const pad = (y1 - y0) * 0.1 || 1;
      if (!f.log) { y1 += pad; if (y0 < 0) y0 -= pad; }
      const lg = (v) => Math.log10(Math.max(v, 1e-12));
      const sy = f.log ? (() => { const g = skala(lg(y0), lg(y1), b.y + b.h, b.y); const fn = (v) => g(lg(v)); return fn; })() : skala(y0, y1, b.y + b.h, b.y);
      let yt = f.log ? [] : ticks(y0, y1, felder.length > 2 ? 3 : 5);
      if (f.log) for (let e = Math.floor(lg(y0)); e <= Math.ceil(lg(y1)); e++) for (const k of [1, 2, 5]) { const v = k * 10 ** e; if (v >= y0 && v <= y1) yt.push(v); }
      m += achsen(b, sx, sy, fi === felder.length - 1 ? ticks(x0, x1, 6) : [], yt, { titel: f.titel, ylabel: f.einheit, xlabel: fi === felder.length - 1 ? p.xlabel : "", xgitter: true });
      if (!f.log && y0 < 0) m += linie(b.x, sy(0), b.x + b.w, sy(0), { stroke: F.stahl });
      if (fi < felder.length - 1) for (const v of ticks(x0, x1, 6)) m += text(sx(v), b.y + b.h + 14, zahl(v), { "text-anchor": "middle", "font-size": 10, fill: F.grau });
      for (const mk of p.marken || []) m += linie(sx(mk.x), b.y, sx(mk.x), b.y + b.h, { stroke: F.stahl, "stroke-dasharray": "3 3" })
        + (fi === 0 ? text(sx(mk.x) + 4, b.y + 11, mk.text, { "font-size": 10, fill: F.grau }) : "");
      if (f.grenze != null) m += linie(b.x, sy(f.grenze), b.x + b.w, sy(f.grenze), { stroke: F.rot, "stroke-width": 1.4, "stroke-dasharray": "6 4" })
        + text(b.x + b.w, sy(f.grenze) - 5, f.grenze_text || `Grenze ${zahl(f.grenze)}`, { "text-anchor": "end", "font-size": 10.5, fill: F.rot });
      f.kurven.forEach((k, ki) => {
        const farbe = PALETTE[(k.farbe != null ? k.farbe : ki) % PALETTE.length];
        const pts = [];
        for (let i = 0; i < k.x.length; i++) {
          if (!Number.isFinite(k.y[i])) continue;
          if (k.x[i] > xEnde) { const yv = interpol(k.x, k.y, xEnde); pts.push([sx(xEnde), sy(yv)]); break; }
          pts.push([sx(k.x[i]), sy(k.y[i])]);
        }
        if (f.fuellen && ki === 0 && pts.length > 1 && !f.log)
          m += polygon([[pts[0][0], sy(0)]].concat(pts, [[pts[pts.length - 1][0], sy(0)]]), { fill: farbe, opacity: 0.12 });
        m += polylinie(pts, { stroke: farbe, "stroke-width": 2.2, "stroke-dasharray": k.gestrichelt ? "6 4" : null });
        if (f.kurven.length > 1) {
          m += rechteck(b.x + b.w - 150, b.y + 4 + ki * 16, 14, 3, { fill: farbe }) + text(b.x + b.w - 132, b.y + 9 + ki * 16, k.name, { "font-size": 10.5, fill: F.text2 });
        }
        if (mx != null) {
          const yv = interpol(k.x, k.y, mx);
          if (yv != null && Number.isFinite(yv)) {
            m += kreis(sx(mx), sy(yv), 4, { fill: farbe, stroke: "#fff", "stroke-width": 1.5 });
            tip.push(`${k.name}: ${zahl(yv)} ${f.einheit || ""}`.trim());
          }
        }
      });
      for (const pt of (p.punkte || []).filter((q) => (q.feld || 0) === fi)) {
        m += kreis(sx(pt.x), sy(pt.y), 5, { fill: F.rot, stroke: "#fff", "stroke-width": 1.5 });
        if (pt.text) m += text(sx(pt.x) + 8, sy(pt.y) - 8, pt.text, { "font-size": 11, "font-weight": 700, fill: F.rot });
      }
      if (mx != null) m += linie(sx(mx), b.y, sx(mx), b.y + b.h, { stroke: F.text, "stroke-dasharray": "2 3", opacity: 0.5 });
    });
    let t = "";
    if (mx != null && tip.length) t = tooltip(z.maus.x, z.maus.y, [`${p.xname || "x"} = ${zahl(mx)} ${p.xeinheit || ""}`.trim()].concat(tip), W, H);
    else m += hinweisText(W, "Maus über das Diagramm: Werte ablesen");
    return { W, H, svg: m + t };
  }

  // ------------------------------------------------------------------ Toleranzfelder (ISO-Passung)
  function toleranz(p, z) {
    const W = 760, H = 400;
    const b = { x: 74, y: 46, w: 420, h: H - 96 };
    const bo = p.bohrung, we = p.welle;
    const werte = [bo.oben, bo.unten, we.oben, we.unten, 0];
    let lo = Math.min(...werte), hi = Math.max(...werte);
    const rand = (hi - lo) * 0.16 || 5;
    lo -= rand; hi += rand;
    const sy = skala(lo, hi, b.y + b.h, b.y);
    const vz = (v) => (v > 0 ? "+" : "") + zahl(v);
    const r = z.rampe;
    let m = text(b.x - 64, 24, p.titel, { "font-size": 14, "font-weight": 700 });
    m += text(b.x - 64, 40, p.art, { "font-size": 12, fill: p.art === "Spielpassung" ? F.gruen : p.art === "Übermaßpassung" ? F.rot : F.orange, "font-weight": 600 });
    m += text(b.x - 64 + p.art.length * 7 + 10, 40, `·  Nulllinie (0 µm) = Nennmaß Ø${zahl(p.nennmass)} mm`, { "font-size": 11, fill: F.grau });
    for (const v of ticks(lo, hi, 6)) {
      m += linie(b.x, sy(v), b.x + b.w + 260, sy(v), { stroke: F.gitter });
      m += text(b.x - 8, sy(v) + 4, zahl(v), { "text-anchor": "end", "font-size": 10.5, fill: F.grau });
    }
    m += text(b.x - 52, b.y + b.h / 2, "µm", { "font-size": 11, fill: F.grau, transform: `rotate(-90 ${b.x - 52} ${b.y + b.h / 2})`, "text-anchor": "middle" });
    m += linie(b.x, sy(0), b.x + b.w + 260, sy(0), { stroke: F.text, "stroke-width": 1.3, "stroke-dasharray": "7 5" });
    const felder = [[bo, b.x + 60, "#bfdbfe", F.akzent, "Bohrung"], [we, b.x + 230, "#fed7aa", "#ea580c", "Welle"]];
    let tip = "";
    for (const [t, x, hell, farbe, art] of felder) {
      const oben = t.oben * r, unten = t.unten * r, bw = 130;
      const aktiv = z.maus && z.maus.x >= x && z.maus.x <= x + bw && z.maus.y >= sy(t.oben) - 4 && z.maus.y <= sy(t.unten) + 4;
      m += rechteck(x, sy(oben), bw, sy(unten) - sy(oben), { fill: hell, stroke: farbe, "stroke-width": aktiv ? 2.6 : 1.8, rx: 2 });
      m += text(x + bw + 6, sy(oben) + 4, vz(t.oben), { "font-size": 11.5, fill: F.text2 });
      m += text(x + bw + 6, sy(unten) + 4, vz(t.unten), { "font-size": 11.5, fill: F.text2 });
      m += text(x + bw / 2, b.y + b.h + 24, `${art} ${t.name}`, { "text-anchor": "middle", "font-size": 13, "font-weight": 700, fill: farbe });
      if (aktiv) {
        const mm = (v) => (p.nennmass + v / 1000).toFixed(3).replace(".", ",") + " mm";
        tip = tooltip(z.maus.x, z.maus.y, [`${art} ${t.name}`, `oberes Abmaß ${vz(t.oben)} µm`, `unteres Abmaß ${vz(t.unten)} µm`,
          `Höchstmaß ${mm(t.oben)}`, `Mindestmaß ${mm(t.unten)}`, `Toleranz ${zahl(t.oben - t.unten)} µm`], W, H);
      }
    }
    // Maßpfeile: Höchstspiel (ei → ES) und Mindestspiel (es → EI)
    const mass = (x, y1, y2, pos, neg, wert) => {
      const v = y2 - y1;
      let s = linie(x - 9, sy(y1), x + 9, sy(y1), { stroke: F.grau }) + linie(x - 9, sy(y2), x + 9, sy(y2), { stroke: F.grau });
      if (Math.abs(sy(y2) - sy(y1)) > 14) {
        const mitte = (sy(y1) + sy(y2)) / 2;
        s += pfeil(x, mitte, x, sy(y2), F.text, 1.3, 8) + pfeil(x, mitte, x, sy(y1), F.text, 1.3, 8);
      } else s += linie(x, sy(y1), x, sy(y2), { stroke: F.text, "stroke-width": 1.3 });
      s += text(x + 8, (sy(y1) + sy(y2)) / 2 - 3, wert >= 0 ? pos : neg, { "font-size": 11, fill: F.text2 });
      s += text(x + 8, (sy(y1) + sy(y2)) / 2 + 12, `${zahl(Math.abs(wert))} µm`, { "font-size": 12, "font-weight": 700, fill: wert >= 0 ? F.gruen : F.rot });
      return s;
    };
    m += mass(b.x + b.w + 70, we.unten * r, bo.oben * r, "Höchstspiel", "Mindestübermaß", bo.oben - we.unten);
    m += mass(b.x + b.w + 175, we.oben * r, bo.unten * r, "Mindestspiel", "Höchstübermaß", bo.unten - we.oben);
    if (!tip) m += hinweisText(W, "Maus über ein Toleranzfeld: Grenzmaße");
    return { W, H, svg: m + tip };
  }

  // ------------------------------------------------------------------ Verwaltung
  const DARSTELLUNG = {
    biegung: { fn: biegung }, knickung: { fn: knickung, animiert: true }, torsion: { fn: torsion, animiert: true },
    stab: { fn: stab }, querschnitt: { fn: querschnitt }, balken: { fn: balken }, pressung: { fn: pressung },
    mohr: { fn: mohr, animiert: true }, passfeder: { fn: passfeder, animiert: true },
    zahnrad: { fn: zahnrad, animiert: true }, zylinder: { fn: zylinder, animiert: true },
    skizze: { fn: skizze }, auflager: { fn: auflager }, verlauf: { fn: verlauf }, toleranz: { fn: toleranz }, biegebalken: { fn: biegebalken },
  };
  const FEST = new Set(["typ", "z1", "z2", "n", "fall", "lastfall", "hydraulik", "aus", "D", "d", "titel", "einheit", "art", "ziel", "abgehoben", "steif", "nur_druck", "raum", "kugel", "rand", "info", "text", "name", "log", "fuellen", "gestrichelt", "grenze_text", "xlabel", "xname", "xeinheit"]);

  function mischen(a, b, u) {
    if (typeof a === "number" && typeof b === "number") return a + (b - a) * u;
    if (Array.isArray(a) && Array.isArray(b) && a.length === b.length) return b.map((v, i) => mischen(a[i], v, u));
    if (a && b && typeof a === "object" && typeof b === "object" && !Array.isArray(a) && !Array.isArray(b)) {
      const o = {};
      for (const k of Object.keys(b)) o[k] = FEST.has(k) || !(k in a) ? b[k] : mischen(a[k], b[k], u);
      return o;
    }
    return b;
  }

  const DEFS = `<defs>
    <pattern id="schraffur" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
      <rect width="7" height="7" fill="#e2e8f0"/><line x1="0" y1="0" x2="0" y2="7" stroke="#64748b" stroke-width="1.6"/></pattern>
    <linearGradient id="welle" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#cbd5e1"/><stop offset=".35" stop-color="#f8fafc"/><stop offset="1" stop-color="#94a3b8"/></linearGradient>
    <linearGradient id="stange" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#cbd5e1"/><stop offset=".4" stop-color="#ffffff"/><stop offset="1" stop-color="#94a3b8"/></linearGradient>
    <radialGradient id="torsionsfarbe"><stop offset="0" stop-color="#2563eb" stop-opacity=".15"/>
      <stop offset=".6" stop-color="#f59e0b" stop-opacity=".6"/><stop offset="1" stop-color="#dc2626" stop-opacity=".9"/></radialGradient>
    <radialGradient id="kugel" cx=".38" cy=".35" r=".7"><stop offset="0" stop-color="#eff6ff"/>
      <stop offset=".55" stop-color="#93c5fd"/><stop offset="1" stop-color="#1d4ed8"/></radialGradient>
  </defs>`;

  function erstellen(halter, aktion) {
    const leiste = document.createElement("div");
    leiste.className = "dia-leiste";
    const flaeche = document.createElement("div");
    flaeche.className = "dia-flaeche";
    halter.replaceChildren(leiste, flaeche);
    let ziel = null, anzeige = null, von = null, wechselStart = 0;
    let maus = null, laeuft = BEWEGUNG, rampenStart = performance.now(), zeitBasis = performance.now(), pausiertBei = performance.now();
    let raf = 0, aktiv = true, sichtbar = true, letzteKlick = null, letzteGroesse = "";

    const knopf = (titel, beiKlick) => {
      const b = document.createElement("button");
      b.type = "button"; b.className = "dia-knopf"; b.textContent = titel;
      b.addEventListener("click", beiKlick);
      return b;
    };
    const kPlay = knopf("", () => {
      laeuft = !laeuft;
      if (laeuft) zeitBasis += performance.now() - pausiertBei; else pausiertBei = performance.now();
      knoepfeAktualisieren(); planen();
    });
    const kNeu = knopf("↻ Neu abspielen", () => { rampenStart = performance.now(); planen(); });
    const info = document.createElement("span");
    info.className = "dia-info";
    leiste.append(info, kNeu, kPlay);
    function knoepfeAktualisieren() {
      const d = ziel && DARSTELLUNG[ziel.typ];
      kPlay.hidden = !(d && d.animiert && BEWEGUNG);
      kPlay.textContent = laeuft ? "❚❚ Pause" : "▶ Abspielen";
      kNeu.hidden = !BEWEGUNG;
      info.textContent = d && d.animiert && BEWEGUNG ? "Simulation" : "Interaktiv";
    }

    const punkt = (e) => {
      const svg = flaeche.querySelector("svg");
      if (!svg) return null;
      const r = svg.getBoundingClientRect(), vb = svg.viewBox.baseVal;
      return { x: (e.clientX - r.left) / r.width * vb.width, y: (e.clientY - r.top) / r.height * vb.height };
    };
    flaeche.addEventListener("pointermove", (e) => { maus = punkt(e); planen(); });
    flaeche.addEventListener("pointerleave", () => { maus = null; planen(); });
    flaeche.addEventListener("click", (e) => {
      maus = punkt(e); bild(performance.now());
      if (letzteKlick && aktion) aktion(letzteKlick);
    });
    const beobachter = "IntersectionObserver" in window ? new IntersectionObserver((es) => {
      sichtbar = es.some((x) => x.isIntersecting); planen();
    }) : null;
    if (beobachter) beobachter.observe(flaeche);

    function planen() { if (!raf && aktiv) raf = requestAnimationFrame(bild); }

    function bild(jetzt) {
      raf = 0;
      if (!ziel || !aktiv) return;
      const d = DARSTELLUNG[ziel.typ];
      const u = BEWEGUNG ? clamp((jetzt - wechselStart) / 280, 0, 1) : 1;
      anzeige = von && u < 1 ? mischen(von, ziel, glatt(u)) : ziel;
      const rampe = BEWEGUNG ? glatt(clamp((jetzt - rampenStart) / 1100, 0, 1)) : 1;
      const t = ((laeuft ? jetzt : pausiertBei) - zeitBasis) / 1000;
      let erg;
      try { erg = d.fn(anzeige, { t, maus, rampe, laeuft: laeuft && BEWEGUNG }); }
      catch (e) { flaeche.textContent = "Diagramm nicht verfügbar: " + e.message; return; }
      const groesse = erg.W + "x" + erg.H;
      let svg = flaeche.firstElementChild;
      if (!svg || letzteGroesse !== groesse) {
        flaeche.innerHTML = `<svg viewBox="0 0 ${erg.W} ${erg.H}" role="img" aria-label="Diagramm" xmlns="http://www.w3.org/2000/svg">${DEFS}<g></g></svg>`;
        svg = flaeche.firstElementChild;
        letzteGroesse = groesse;
      }
      svg.lastElementChild.innerHTML = erg.svg;
      svg.style.cursor = erg.cursor || "";
      letzteKlick = erg.klick || null;
      const weiter = u < 1 || rampe < 1 || (d.animiert && laeuft && BEWEGUNG);
      if (weiter && sichtbar && !document.hidden) planen();
    }
    document.addEventListener("visibilitychange", planen);

    return {
      setzen(plot) {
        const neuerTyp = !ziel || ziel.typ !== plot.typ;
        von = neuerTyp ? null : anzeige;
        if (neuerTyp) { rampenStart = performance.now(); letzteGroesse = ""; }
        ziel = plot;
        wechselStart = performance.now();
        knoepfeAktualisieren();
        planen();
      },
      zerstoeren() {
        aktiv = false;
        if (raf) cancelAnimationFrame(raf);
        if (beobachter) beobachter.disconnect();
        document.removeEventListener("visibilitychange", planen);
      },
    };
  }

  // ------------------------------------------------------------------ Balkenbiegung: System, Q, M, w
  function biegebalken(p, z) {
    const W = 760, H = 640, bx = 92, bw = 620, r = z.rampe;
    const Lg = p.Lg, X = (x) => bx + x / Lg * bw;
    const n = p.x.length;
    let m = text(16, 22, p.titel, { "font-size": 13.5, "font-weight": 700 });
    // Maus → Stelle x
    let xi = -1;
    if (z.maus && z.maus.x >= bx - 6 && z.maus.x <= bx + bw + 6 && z.maus.y > 40) {
      const xm = clamp((z.maus.x - bx) / bw * Lg, 0, Lg);
      let best = 0;
      for (let i = 1; i < n; i++) if (Math.abs(p.x[i] - xm) < Math.abs(p.x[best] - xm)) best = i;
      xi = best;
    }
    // --- Systemskizze
    const y0 = 112;
    const wmax = Math.max(...p.w.map(Math.abs), 1e-12);
    const ueber = 28 / wmax;
    // Streckenlasten
    const qs = p.lasten.filter((l) => l.art === "q");
    const qmax = Math.max(...qs.map((l) => Math.max(Math.abs(l.q1), Math.abs(l.q2))), 1e-12);
    for (const l of qs) {
      const eg = l.name === "q_eg";
      const ha = (eg ? 6 : 10 + 26 * Math.abs(l.q1) / qmax), hb = (eg ? 6 : 10 + 26 * Math.abs(l.q2) / qmax);
      const xa = X(l.x), xb = X(l.x2), farbe = eg ? F.stahlDunkel : "#ea580c";
      const yb = y0 - 6 - (eg ? 0 : 0);
      m += polygon([[xa, yb], [xa, yb - ha], [xb, yb - hb], [xb, yb]], { fill: eg ? "#e2e8f0" : "#fed7aa", opacity: eg ? 0.8 : 0.6 });
      m += linie(xa, yb - ha, xb, yb - hb, { stroke: farbe, "stroke-width": 1.5 });
      if (!eg) {
        const k = Math.max(2, Math.round((xb - xa) / 26));
        for (let i = 0; i <= k; i++) {
          const u = i / k, hh = ha + u * (hb - ha);
          if (hh > 9) m += pfeil(xa + u * (xb - xa), yb - hh, xa + u * (xb - xa), yb, farbe, 1.3, 6);
        }
        const qt = l.q1 === l.q2 ? `q = ${zahl(l.q1)} N/mm` : `${zahl(l.q1)} → ${zahl(l.q2)} N/mm`;
        m += text((xa + xb) / 2, yb - Math.max(ha, hb) - 6, qt, { "text-anchor": "middle", "font-size": 11, fill: "#c2410c", "font-weight": 600 });
      }
    }
    // Balken und Biegelinie
    m += linie(bx, y0, bx + bw, y0, { stroke: F.text2, "stroke-width": 4, "stroke-linecap": "round" });
    m += polylinie(p.x.map((x, i) => [X(x), y0 + p.w[i] * ueber * r]), { stroke: F.akzent, "stroke-width": 2.2 });
    // Lager
    p.lager.forEach(([x, art, name], i) => {
      const xx = X(x);
      if (art === "einspannung") {
        const d = x > Lg / 2 ? 1 : -1, x0 = xx + d * 2;
        m += rechteck(Math.min(x0, x0 + d * 12), y0 - 24, 12, 48, { fill: "#cbd5e1" });
        m += linie(x0, y0 - 24, x0, y0 + 24, { stroke: F.text2, "stroke-width": 2.5 });
        for (let k = -22; k <= 18; k += 7) m += linie(x0, y0 + k, x0 + d * 10, y0 + k + 6, { stroke: F.stahlDunkel });
      } else {
        m += polygon([[xx, y0 + 3], [xx - 10, y0 + 19], [xx + 10, y0 + 19]], { fill: "#fff", stroke: F.text2, "stroke-width": 2 });
        if (i === 0) for (let k = -10; k <= 6; k += 5) m += linie(xx + k, y0 + 21, xx + k + 4, y0 + 27, { stroke: F.stahlDunkel });
        else m += linie(xx - 12, y0 + 24, xx + 12, y0 + 24, { stroke: F.text2, "stroke-width": 2 });
      }
      m += text(xx, y0 + 42, name, { "text-anchor": "middle", "font-size": 12, "font-weight": 700, fill: F.text2 });
    });
    // Einzellasten und Momente
    for (const l of p.lasten) {
      if (l.art === "F") {
        const xx = X(l.x), ab = l.wert >= 0;
        m += ab ? pfeil(xx, y0 - 52, xx, y0 - 4, F.rot, 2.6, 10) : pfeil(xx, y0 + 48, xx, y0 + 4, F.rot, 2.6, 10);
        m += text(xx + 6, ab ? y0 - 44 : y0 + 46, `${l.name} = ${zahl(Math.abs(l.wert))} N`, { "font-size": 11.5, "font-weight": 700, fill: F.rot });
      }
      if (l.art === "M") {
        const xx = X(l.x), rr = 15, cw = l.wert >= 0;
        m += el("path", { d: `M ${xx - rr} ${y0 - 6} A ${rr} ${rr} 0 1 1 ${xx + rr} ${y0 - 6}`, fill: "none", stroke: F.rot, "stroke-width": 2.2 });
        const sx = cw ? xx + rr : xx - rr;
        m += polygon([[sx, y0 - 1], [sx - 6, y0 - 11], [sx + 6, y0 - 11]], { fill: F.rot });
        m += text(xx, y0 - rr - 14, `${l.name} = ${zahl(Math.abs(l.wert) / 1000)} Nm`, { "text-anchor": "middle", "font-size": 11.5, "font-weight": 700, fill: F.rot });
      }
    }
    m += text(bx + bw, y0 + 58, `Biegelinie ca. ${zahl(Math.round(ueber))}-fach überhöht`, { "text-anchor": "end", "font-size": 10.5, fill: F.grau });
    // Maßlinie Gesamtlänge
    m += pfeil(bx + 2, y0 + 52, bx + bw * 0.02, y0 + 52, F.grau, 1, 1);
    // --- Verläufe
    const baender = [
      { y: 200, h: 118, name: "Querkraft Q(x)", einheit: "N", daten: p.Q, farbe: F.akzent, hell: "#dbeafe", unten: false },
      { y: 352, h: 118, name: "Biegemoment M(x)", einheit: "Nm", daten: p.M, farbe: "#ea580c", hell: "#ffedd5", unten: true },
      { y: 504, h: 118, name: "Durchbiegung w(x)", einheit: "mm", daten: p.w, farbe: F.gruen, hell: "#dcfce7", unten: true },
    ];
    for (const b of baender) {
      const mx = Math.max(...b.daten.map(Math.abs), 1e-12);
      const lo = Math.min(0, ...b.daten), hi = Math.max(0, ...b.daten);
      // Nulllinie so legen, dass beide Vorzeichen Platz haben
      const anteil = (hi - lo) > 0 ? (b.unten ? -lo : hi) / (hi - lo) : 0.5;
      const yN = b.y + 14 + (b.h - 28) * anteil;
      const s = (b.h - 28) / ((hi - lo) || 1);
      const Y = (v) => yN + (b.unten ? v : -v) * s * r;
      m += text(16, b.y - 6, `${b.name} [${b.einheit}]`, { "font-size": 12.5, "font-weight": 700, fill: F.text });
      m += rechteck(bx, b.y, bw, b.h, { fill: "#fbfdff", stroke: F.rand, rx: 4 });
      const pts = p.x.map((x, i) => [X(x), Y(b.daten[i])]);
      m += polygon([[X(p.x[0]), yN], ...pts, [X(p.x[n - 1]), yN]], { fill: b.hell, opacity: 0.85 });
      m += polylinie(pts, { stroke: b.farbe, "stroke-width": 2 });
      m += linie(bx, yN, bx + bw, yN, { stroke: F.text2, "stroke-width": 1 });
      // Extremwerte beschriften
      let iMax = 0, iMin = 0;
      b.daten.forEach((v, i) => { if (v > b.daten[iMax]) iMax = i; if (v < b.daten[iMin]) iMin = i; });
      const marken = [];
      if (Math.abs(b.daten[iMax]) > mx * 0.02) marken.push(iMax);
      if (Math.abs(b.daten[iMin]) > mx * 0.02 && iMin !== iMax) marken.push(iMin);
      for (const i of marken) {
        const xx = X(p.x[i]), yy = Y(b.daten[i]);
        m += kreis(xx, yy, 3.2, { fill: b.farbe });
        const nachUnten = yy > yN;
        const tx = clamp(xx, bx + 30, bx + bw - 30);
        m += text(tx, nachUnten ? Math.min(yy + 15, b.y + b.h - 2) : Math.max(yy - 6, b.y + 11), `${zahl(b.daten[i])} ${b.einheit}`,
          { "text-anchor": "middle", "font-size": 11, "font-weight": 700, fill: F.text });
      }
      if (b.name.startsWith("Biegemoment")) for (const x0 of p.null || []) m += kreis(X(x0), yN, 3, { fill: "#fff", stroke: b.farbe, "stroke-width": 1.5 });
      // x-Achse
      if (b === baender[2]) {
        const tk = ticks(0, Lg, 6);
        tk.forEach((v, i) => {
          m += linie(X(v), b.y + b.h, X(v), b.y + b.h + 4, { stroke: F.grau });
          m += text(X(v), b.y + b.h + 16, zahl(v) + (i === tk.length - 1 ? " mm" : ""), { "text-anchor": "middle", "font-size": 10.5, fill: F.grau });
        });
      }
      b.Y = Y;
    }
    // Lager-Hilfslinien
    for (const [x] of p.lager) m += linie(X(x), 150, X(x), 622, { stroke: F.stahlHell, "stroke-dasharray": "3 4" });
    let tip = "";
    if (xi >= 0) {
      const xx = X(p.x[xi]);
      m += linie(xx, 40, xx, 622, { stroke: F.text, "stroke-width": 1, "stroke-dasharray": "4 3" });
      baender.forEach((b, k) => { m += kreis(xx, b.Y([p.Q, p.M, p.w][k][xi]), 4, { fill: "#fff", stroke: b.farbe, "stroke-width": 2 }); });
      tip = tooltip(xx, z.maus.y, [`x = ${zahl(Math.round(p.x[xi]))} mm`, `Q = ${zahl(p.Q[xi])} N`, `M = ${zahl(p.M[xi])} Nm`,
        `w = ${zahl(p.w[xi])} mm`], W, H);
    } else m += hinweisText(W, "Maus über die Verläufe: Werte an der Stelle x");
    return { W, H, svg: m + tip };
  }

  // ------------------------------------------------------------------ Kleine Bilder für Auswahl-Kacheln
  function lagerSymbol(x, y, art, rechts, erstes) {
    if (art === "einspannung") {
      const d = rechts ? 1 : -1, x0 = x + d * 1.5;
      let m = rechteck(Math.min(x0, x0 + d * 7), y - 14, 7, 28, { fill: "#cbd5e1" });
      m += linie(x0, y - 14, x0, y + 14, { stroke: F.text2, "stroke-width": 2 });
      for (let i = -12; i <= 10; i += 5) m += linie(x0, y + i, x0 + d * 6, y + i + 4, { stroke: F.stahlDunkel, "stroke-width": 1 });
      return m;
    }
    let m = polygon([[x, y + 2], [x - 6, y + 11], [x + 6, y + 11]], { fill: F.text2 });
    if (erstes) for (let i = -6; i <= 4; i += 4) m += linie(x + i, y + 12, x + i + 3, y + 16, { stroke: F.stahlDunkel, "stroke-width": 1 });
    else m += linie(x - 7, y + 14, x + 7, y + 14, { stroke: F.text2, "stroke-width": 1.5 });
    return m;
  }

  function symbolBalken(p) {
    const W = 160, H = 72, x0 = 14, x1 = 146, y = 42;
    const X = (u) => x0 + u * (x1 - x0);
    let m = "";
    // Streckenlasten
    for (const l of p.lasten.filter((l) => l.art === "q")) {
      const qmax = Math.max(...p.lasten.filter((k) => k.art === "q").map((k) => Math.max(Math.abs(k.q1), Math.abs(k.q2))), 1e-9);
      const ha = 7 + 15 * Math.abs(l.q1) / qmax, hb = 7 + 15 * Math.abs(l.q2) / qmax;
      const xa = X(l.x), xb = X(l.x2), n = Math.max(2, Math.round((xb - xa) / 13));
      m += polygon([[xa, y - 3], [xa, y - 3 - ha], [xb, y - 3 - hb], [xb, y - 3]], { fill: "#fed7aa", opacity: 0.55 });
      m += linie(xa, y - 3 - ha, xb, y - 3 - hb, { stroke: "#ea580c", "stroke-width": 1.4 });
      for (let i = 0; i <= n; i++) {
        const u = i / n, xx = xa + u * (xb - xa), hh = ha + u * (hb - ha);
        if (hh > 8) m += pfeil(xx, y - 3 - hh, xx, y - 3, "#ea580c", 1.1, 4);
      }
    }
    // Biegelinie (überhöht)
    const pts = p.w.map((v, i) => [X(i / (p.w.length - 1)), y + v * 9]);
    m += linie(x0, y, x1, y, { stroke: F.text2, "stroke-width": 3, "stroke-linecap": "round" });
    m += polylinie(pts, { stroke: F.akzent, "stroke-width": 1.6 });
    p.lager.forEach(([u, art], i) => { m += lagerSymbol(X(u), y, art, u > 0.5, i === 0); });
    for (const l of p.lasten) {
      if (l.art === "F") m += l.wert >= 0 ? pfeil(X(l.x), y - 26, X(l.x), y - 3, F.rot, 1.6, 6) : pfeil(X(l.x), y + 24, X(l.x), y + 3, F.rot, 1.6, 6);
      if (l.art === "M") {
        const xx = X(l.x), r = 8, cw = l.wert >= 0;
        m += el("path", { d: `M ${xx - r} ${y - 4} A ${r} ${r} 0 1 1 ${xx + r} ${y - 4}`, fill: "none", stroke: F.rot, "stroke-width": 1.5 });
        const sx = cw ? xx + r : xx - r;
        m += polygon([[sx, y - 1], [sx - 4, y - 8], [sx + 4, y - 8]], { fill: F.rot });
      }
    }
    return { W, H, svg: m };
  }

  function symbolPassung(p) {
    const W = 160, H = 72, y0 = 36;
    const werte = [p.B[0], p.B[1], p.W[0], p.W[1], 0];
    const lo = Math.min(...werte), hi = Math.max(...werte), sp = (hi - lo) || 1;
    const sy = (v) => y0 - 5 - (v - (lo + hi) / 2) / sp * 52;
    let m = linie(6, sy(0), 154, sy(0), { stroke: F.text2, "stroke-width": 1.4, "stroke-dasharray": "5 3" });
    const frei = p.frei ? { "stroke-dasharray": "3 2" } : {};   // „frei wählen“: gestrichelte Felder
    m += rechteck(24, sy(p.B[0]), 52, Math.max(1.5, sy(p.B[1]) - sy(p.B[0])), Object.assign({ fill: "#bfdbfe", stroke: F.akzent, "stroke-width": 1.4, rx: 1.5 }, frei));
    m += rechteck(86, sy(p.W[0]), 52, Math.max(1.5, sy(p.W[1]) - sy(p.W[0])), Object.assign({ fill: "#fed7aa", stroke: "#ea580c", "stroke-width": 1.4, rx: 1.5 }, frei));
    m += text(50, H - 1, "Bohrung", { "font-size": 10, fill: F.akzent, "text-anchor": "middle", "font-weight": 700 });
    m += text(112, H - 1, "Welle", { "font-size": 10, fill: "#ea580c", "text-anchor": "middle", "font-weight": 700 });
    return { W, H, svg: m };
  }

  const SYMBOLE = { balken: symbolBalken, passung: symbolPassung };
  function symbolSvg(spec) {
    const f = spec && SYMBOLE[spec.typ];
    if (!f) return "";
    const e = f(spec);
    return `<svg viewBox="0 0 ${e.W} ${e.H}" xmlns="http://www.w3.org/2000/svg" font-family="Segoe UI, Arial, sans-serif" aria-hidden="true">${e.svg}</svg>`;
  }

  // Ein Bild als vollständiges SVG (für die Desktop-App, die selbst animiert)
  function bildSvg(plot, z) {
    const erg = DARSTELLUNG[plot.typ].fn(plot, z);
    return { W: erg.W, H: erg.H, cursor: erg.cursor || "", klick: erg.klick || null,
      animiert: !!DARSTELLUNG[plot.typ].animiert,
      svg: `<svg viewBox="0 0 ${erg.W} ${erg.H}" width="${erg.W}" height="${erg.H}" font-family="Segoe UI, Arial, sans-serif" xmlns="http://www.w3.org/2000/svg">${DEFS}<g>${erg.svg}</g></svg>` };
  }

  return { erstellen, bildSvg, symbolSvg, mischen, kann: (typ) => typ in DARSTELLUNG };
})();
