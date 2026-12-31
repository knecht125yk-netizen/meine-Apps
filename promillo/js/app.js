/* Promillo – Oberfläche und Firebase-Anbindung.
 * Daten in Firestore:
 *   config/admin                 { uid, seit }                       wer Admin ist
 *   config/auswertung            { ranglisten, urkunden }            Plätze und Urkunden ohne Zahlen (rechnet der Admin)
 *   users/{uid}                  { name, email, status, emoji }      status: angefragt | freigegeben | gesperrt
 *   users/{uid}/eintraege/{tag}  { datum, anlass }                   genaue Liste – nur die Person selbst und der Admin
 *   profile/{uid}                { jahre, erfolge }                  verschwommene Formen für die anderen
 *   nachrichten/{id}             { von, name, text, zeit }           Gruppen-Chat
 */
import { firebaseConfig } from "./firebase-config.js";

const L = window.Logik;
const FB_VERSION = "13.5.1";
const FB_CDN = `https://www.gstatic.com/firebasejs/${FB_VERSION}/`;
const XLSX_URL = "https://cdn.sheetjs.com/xlsx-0.20.3/package/xlsx.mjs";
const EMULATOR = new URLSearchParams(location.search).has("emulator");
// Schnell-Eintrag (App-Verknüpfung, Kurzbefehl): ?schnell öffnet direkt „Heute eintragen“
let schnellStart = new URLSearchParams(location.search).has("schnell");
const SCHNELL_LINK = new URL("index.html?schnell", location.href.split("?")[0].replace(/[^/]*$/, "")).href;
const RUHIG = matchMedia("(prefers-reduced-motion: reduce)").matches;

const $ = (sel, el = document) => el.querySelector(sel);
const $$ = (sel, el = document) => [...el.querySelectorAll(sel)];
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const heute = () => L.isoDatum(new Date());
const zufall = (liste) => liste[Math.floor(Math.random() * liste.length)];
const komma = (z, n = 1) => z.toFixed(n).replace(".", ",");
const inhalt = $("#inhalt");

// Monatsfarben wie in der Excel-Vorlage (für dunklen Hintergrund etwas aufgehellt)
const MONATSFARBEN = ["#9e9e9e", "#4bacc6", "#c4b47a", "#4f81bd", "#e06666", "#9bbb59",
  "#8064a2", "#f79646", "#5b9bd5", "#b373e6", "#2fbf71", "#ffc000"];
// Die ersten 30 bestimmen das Start-Emoji neuer Konten (nicht umsortieren), danach nach Themen
const EMOJIS_START = ["🦊", "🐻", "🐼", "🐨", "🐯", "🦁", "🐸", "🐵", "🐧", "🦉", "🐙", "🦄", "🐲", "🦖", "🐝", "🦩",
  "🐳", "🍕", "🌵", "⚡", "🔥", "🌈", "🎸", "🚀", "👽", "🤠", "😎", "🥳", "🧙", "🏄"];
const EMOJI_GRUPPEN = [
  ["Tiere", ["🦊", "🐻", "🐼", "🐨", "🐯", "🦁", "🐸", "🐵", "🐧", "🦉", "🐙", "🦄", "🐲", "🦖", "🐝", "🦩", "🐳",
    "🐶", "🐱", "🐭", "🐹", "🐰", "🐮", "🐷", "🐔", "🐤", "🦆", "🦅", "🐺", "🐗", "🐴", "🦓", "🦒", "🐘", "🦛", "🦏",
    "🐪", "🦘", "🦥", "🦦", "🦨", "🦔", "🐿️", "🦇", "🐢", "🐍", "🦎", "🐊", "🦈", "🐬", "🦭", "🐠", "🦀", "🦞", "🐌",
    "🦋", "🐞", "🦂", "🕷️", "🦚", "🦜", "🦢", "🦃", "🐓", "🐐", "🐑", "🦙", "🐈‍⬛", "🦍", "🦧"]],
  ["Gesichter", ["😎", "🥳", "🤠", "😇", "🤓", "🧐", "🤪", "😜", "🥴", "😵‍💫", "🤡", "😈", "👻", "💀", "🤖", "👽", "👾",
    "🎃", "😺", "🙈", "🙉", "🙊", "🤩", "😏", "🫠", "🥸", "😴", "🤑", "🤯", "🥶", "🥵"]],
  ["Leute", ["🧙", "🧛", "🧜", "🧚", "🧞", "🦸", "🦹", "🥷", "👑", "🤴", "👸", "🧑‍🚀", "🧑‍🍳", "🧑‍🎤", "🧑‍🚒", "👮",
    "🕵️", "💂", "🧑‍🌾", "🧑‍🔧", "🎅", "🤶", "🧌", "🧟"]],
  ["Essen & Trinken", ["🍕", "🍔", "🌭", "🍟", "🌮", "🥨", "🥐", "🧀", "🥓", "🍗", "🍖", "🍣", "🍜", "🥟", "🍩", "🍪",
    "🎂", "🍰", "🍫", "🍿", "🍉", "🍓", "🍒", "🍋", "🍍", "🥑", "🌶️", "🥕", "🍄", "🍺", "🍻", "🥂", "🍷", "🥃", "🍸",
    "🍹", "🍾", "🧉", "☕", "🧋"]],
  ["Sport & Spaß", ["⚽", "🏀", "🏈", "⚾", "🎾", "🏐", "🏓", "🎳", "⛳", "🏒", "🥊", "🎯", "🎱", "🎮", "🕹️", "🎲",
    "🧩", "♟️", "🎸", "🎺", "🥁", "🎷", "🎤", "🎧", "🎨", "🎬", "🏄", "🚴", "🏂", "⛷️", "🏋️", "🤸", "🧗", "🏆", "🥇"]],
  ["Natur & Wetter", ["🌵", "🌴", "🌲", "🍀", "🌻", "🌹", "🌷", "🌸", "🌈", "⚡", "🔥", "❄️", "☃️", "🌊", "☀️", "🌙",
    "⭐", "🌟", "☄️", "🌍", "🪐", "🌋", "🏔️", "🏝️"]],
  ["Sachen", ["🚀", "🛸", "🚗", "🏎️", "🚜", "🛵", "🚲", "⛵", "✈️", "🚂", "🏰", "🎡", "🎢", "🎪", "💎", "💣", "🧨",
    "🎈", "🎁", "🪩", "🔮", "🧸", "🪅", "💡", "🔔", "⚓", "🧲", "🪓", "🗿", "🛟", "🧯", "🎉"]],
];
const EMOJIS = [...new Set(EMOJI_GRUPPEN.flatMap(([, liste]) => liste))];
const SPRUECHE = ["Prost! 🍻", "Eingetragen – Ehrlichkeit wird belohnt 😇", "Notiert. Wasser trinken nicht vergessen 💧",
  "Läuft! 🎉", "Gespeichert – Kopfweh-Versicherung nicht inklusive 🤕", "Cheers! 🥂", "Ist notiert, Chef 📝"];

let F, auth, db;             // Firebase-Module und Instanzen
const S = {
  user: null, ich: null, ichGeladen: false, adminUid: undefined,
  benutzer: new Map(),       // uid → Benutzerdokument
  meine: [],                 // eigene Einträge
  alle: new Map(),           // nur Admin: uid → Einträge
  profile: new Map(),        // uid → { jahre, erfolge }
  auswertung: null,
  nachrichten: [],
  tab: "liste", jahr: new Date().getFullYear(), detailUid: null,
  rangZeitraum: "monat", rangRichtung: "wenig", urkundenFilter: "alle", urkSort: "zeit",
  registrierName: "", ansicht: "", geladen: { meine: false, profile: false },
};
const abo = { basis: [], mitglied: [], alle: new Map() };

/* ---------- Hilfen ---------- */

let toastTimer;
function toast(text, fehler = false) {
  const t = $("#toast");
  t.textContent = text;
  t.className = "toast zeigen" + (fehler ? " fehler" : "");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => (t.className = "toast"), 3200);
}

function fehlerText(e) {
  const c = (e && e.code) || "";
  const t = {
    "auth/invalid-email": "Die E-Mail-Adresse ist ungültig.",
    "auth/invalid-credential": "E-Mail oder Passwort stimmt nicht.",
    "auth/wrong-password": "E-Mail oder Passwort stimmt nicht.",
    "auth/user-not-found": "E-Mail oder Passwort stimmt nicht.",
    "auth/email-already-in-use": "Für diese E-Mail gibt es schon ein Konto – bitte anmelden.",
    "auth/weak-password": "Das Passwort muss mindestens 6 Zeichen haben.",
    "auth/too-many-requests": "Zu viele Versuche. Bitte kurz warten.",
    "auth/popup-closed-by-user": "Anmeldung abgebrochen.",
    "auth/popup-blocked": "Das Anmeldefenster wurde blockiert. Bitte mit E-Mail anmelden.",
    "auth/network-request-failed": "Keine Internetverbindung.",
    "auth/unauthorized-domain": "Diese Adresse ist in Firebase noch nicht freigeschaltet (Authentication → Einstellungen → Autorisierte Domains).",
    "auth/operation-not-allowed": "Diese Anmeldeart ist in Firebase noch nicht aktiviert.",
    "permission-denied": "Keine Berechtigung. Sind die neuen Firestore-Regeln veröffentlicht?",
    "unavailable": "Keine Verbindung zum Server.",
  }[c];
  return t || (e && e.message) || String(e);
}

const istAdmin = () => !!S.user && S.adminUid === S.user.uid;
const istMitglied = () => istAdmin() || (S.ich && S.ich.status === "freigegeben");
const nameVon = (uid) => (S.benutzer.get(uid) || {}).name || (uid === S.user?.uid && S.ich?.name) || "Unbekannt";
function emojiVon(uid) {
  const e = (S.benutzer.get(uid) || (uid === S.user?.uid ? S.ich : null) || {}).emoji;
  if (e) return e;
  let h = 0;
  for (const c of String(uid)) h = (h * 31 + c.charCodeAt(0)) >>> 0;
  return EMOJIS_START[h % EMOJIS_START.length];
}
const mitglieder = () => [...S.benutzer.entries()]
  .filter(([uid, b]) => b.status === "freigegeben" || uid === S.adminUid)
  .map(([uid, b]) => ({ uid, ...b }))
  .sort((a, b) => (a.uid === S.user.uid ? -1 : b.uid === S.user.uid ? 1 : a.name.localeCompare(b.name, "de")));
const isoVonZeit = (t) => (t && t.toDate ? L.isoDatum(t.toDate()) : null);

function abbestellen(liste) { while (liste.length) { try { liste.pop()(); } catch { /* egal */ } } }
function alleAbosBeenden() { abbestellen(abo.basis); mitgliedAbosBeenden(); }
function mitgliedAbosBeenden() {
  abbestellen(abo.mitglied);
  for (const u of abo.alle.values()) u();
  abo.alle.clear();
  S.benutzer.clear(); S.alle.clear(); S.profile.clear(); S.meine = []; S.nachrichten = []; S.auswertung = null;
  S.geladen = { meine: false, profile: false };
  alleVomServer.clear();
  zuletzt.profil = zuletzt.auswertung = null;
}

/* ---------- Effekte ---------- */

function konfetti(emojis = ["🍺", "🍻", "🥂", "🍷", "🎉", "✨"], anzahl = 26, von) {
  if (RUHIG) return;
  const box = document.createElement("div");
  box.className = "konfetti";
  const x0 = von ? von.x : innerWidth / 2, y0 = von ? von.y : innerHeight * 0.45;
  for (let i = 0; i < anzahl; i++) {
    const s = document.createElement("span");
    s.textContent = zufall(emojis);
    const w = Math.random() * Math.PI * 2, r = 120 + Math.random() * 220;
    s.style.cssText = `left:${x0}px;top:${y0}px;--dx:${Math.cos(w) * r}px;--dy:${Math.sin(w) * r - 120}px;` +
      `--rot:${(Math.random() - 0.5) * 720}deg;--d:${0.9 + Math.random() * 0.8}s;font-size:${18 + Math.random() * 18}px`;
    box.appendChild(s);
  }
  document.body.appendChild(box);
  setTimeout(() => box.remove(), 1900);
}

function zahlenAnimieren(root) {
  for (const el of $$("[data-zahl]", root)) {
    const ziel = Number(el.dataset.zahl), stellen = Number(el.dataset.stellen || 0);
    const fmt = (v) => (stellen ? komma(v, stellen) : String(Math.round(v)));
    if (RUHIG || !ziel) { el.textContent = fmt(ziel); continue; }
    const t0 = performance.now(), dauer = 700;
    const schritt = (t) => {
      const p = Math.min(1, (t - t0) / dauer);
      el.textContent = fmt(ziel * (1 - Math.pow(1 - p, 3)));
      if (p < 1) requestAnimationFrame(schritt);
    };
    requestAnimationFrame(schritt);
  }
}

/* ---------- Start ---------- */

async function start() {
  const cfg = EMULATOR ? { apiKey: "demo-key", authDomain: "localhost", projectId: "demo-promillo", appId: "demo" } : firebaseConfig;
  if (!cfg || !cfg.apiKey || !cfg.projectId) return zeigeEinrichtung();
  try {
    const [appM, authM, fsM] = await Promise.all([
      import(FB_CDN + "firebase-app.js"), import(FB_CDN + "firebase-auth.js"), import(FB_CDN + "firebase-firestore.js"),
    ]);
    F = { ...appM, ...authM, ...fsM };
  } catch (e) {
    inhalt.innerHTML = `<section class="karte mitte"><div class="gross-emoji">📡</div><h2>Keine Verbindung</h2><p>Die App braucht beim ersten Start Internet.</p>
      <button class="knopf" onclick="location.reload()">Neu laden</button></section>`;
    return;
  }
  const app = F.initializeApp(cfg);
  auth = F.getAuth(app);
  auth.languageCode = "de";
  try {
    db = F.initializeFirestore(app, { localCache: F.persistentLocalCache({ tabManager: F.persistentMultipleTabManager() }) });
  } catch {
    db = F.getFirestore(app);
  }
  if (EMULATOR) {
    F.connectAuthEmulator(auth, `http://${location.hostname}:9099`, { disableWarnings: true });
    F.connectFirestoreEmulator(db, location.hostname, 8080);
  }
  F.onAuthStateChanged(auth, angemeldetGeaendert);
}

function zeigeEinrichtung() {
  inhalt.innerHTML = `<section class="karte"><h2>Noch nicht eingerichtet</h2>
    <p>Für den gemeinsamen Speicher muss einmalig ein kostenloses Firebase-Projekt angelegt und in
    <code>js/firebase-config.js</code> eingetragen werden. Die Schritte stehen in der README der App.</p></section>`;
}

function angemeldetGeaendert(user) {
  alleAbosBeenden();
  S.user = user; S.ich = null; S.ichGeladen = false; S.adminUid = undefined; S.detailUid = null; S.ansicht = "";
  if (!user) { kopfZeichnen(); return zeigeAnmeldung(); }
  inhalt.innerHTML = `<div class="laden"><span class="laden-glas">🍺</span>Lädt …</div>`;
  abo.basis.push(F.onSnapshot(F.doc(db, "config/admin"), (snap) => {
    S.adminUid = snap.exists() ? snap.data().uid : null;
    zustandPruefen();
  }, (e) => toast(fehlerText(e), true)));
  abo.basis.push(F.onSnapshot(F.doc(db, "users", user.uid), async (snap) => {
    if (!snap.exists()) {
      S.ich = null; S.ichGeladen = true;
      if (snap.metadata.fromCache) return;      // erst die Antwort des Servers abwarten
      const name = (S.registrierName || user.displayName || (user.email || "").split("@")[0] || "Neu").slice(0, 40);
      try {
        await F.setDoc(F.doc(db, "users", user.uid), { name, email: user.email || "", status: "angefragt", emoji: emojiVon(user.uid), angelegt: F.serverTimestamp() });
      } catch (e) { toast(fehlerText(e), true); }
      return;
    }
    S.ich = snap.data(); S.ichGeladen = true;
    zustandPruefen();
  }, (e) => toast(fehlerText(e), true)));
}

/** Entscheidet nach jeder Änderung an Admin/eigenem Status, was angezeigt wird */
function zustandPruefen() {
  if (!S.user || S.adminUid === undefined || !S.ichGeladen || !S.ich) return;
  if (istAdmin() && S.ich.status !== "freigegeben") {
    F.updateDoc(F.doc(db, "users", S.user.uid), { status: "freigegeben" }).catch((e) => toast(fehlerText(e), true));
  }
  kopfZeichnen();
  if (istMitglied()) {
    if (!abo.mitglied.length) mitgliedAbosStarten();
    if (S.ansicht !== "app") { S.ansicht = "app"; tabZeichnen(); }
  } else {
    if (abo.mitglied.length) mitgliedAbosBeenden();
    S.ansicht = "warten";
    zeigeWarten();
  }
}

// Auch reine Metadaten-Änderungen melden: nur so erfährt die App, wenn Daten aus dem Gerätespeicher vom Server bestätigt sind
const MIT_META = { includeMetadataChanges: true };
let neuVersuche = 0;
function mitgliedAbosStarten() {
  const uid = S.user.uid;
  // Direkt nach Freigabe/Admin-Festlegung kennt der Server den neuen Status evtl. noch nicht → kurz warten und neu verbinden
  const fehler = (e) => {
    if (e && e.code === "permission-denied" && neuVersuche < 5 && istMitglied()) {
      neuVersuche++;
      mitgliedAbosBeenden();
      setTimeout(() => { if (S.user && S.user.uid === uid && istMitglied() && !abo.mitglied.length) { mitgliedAbosStarten(); datenGeaendert(true); } }, 1500 * neuVersuche);
      return;
    }
    toast(fehlerText(e), true);
  };
  abo.mitglied.push(F.onSnapshot(F.collection(db, "users"), (snap) => {
    S.benutzer.clear();
    snap.forEach((d) => S.benutzer.set(d.id, d.data()));
    if (istAdmin()) adminEintraegeAbonnieren();
    datenGeaendert();
  }, fehler));
  abo.mitglied.push(F.onSnapshot(F.collection(db, "users", uid, "eintraege"), MIT_META, (snap) => {
    S.meine = snap.docs.map((d) => eintragAus(d.id, d.data()));
    if (!snap.metadata.fromCache) S.geladen.meine = true;
    profilVeroeffentlichen();
    datenGeaendert();
  }, fehler));
  abo.mitglied.push(F.onSnapshot(F.collection(db, "profile"), MIT_META, (snap) => {
    S.profile.clear();
    snap.forEach((d) => S.profile.set(d.id, d.data()));
    if (!snap.metadata.fromCache) S.geladen.profile = true;
    profilVeroeffentlichen();
    datenGeaendert();
  }, fehler));
  abo.mitglied.push(F.onSnapshot(F.doc(db, "config/auswertung"), (snap) => {
    S.auswertung = snap.exists() ? snap.data({ serverTimestamps: "estimate" }) : null;
    datenGeaendert();
  }, fehler));
  abo.mitglied.push(F.onSnapshot(
    F.query(F.collection(db, "nachrichten"), F.orderBy("zeit", "desc"), F.limit(200)),
    (snap) => {
      S.nachrichten = snap.docs.map((d) => ({ id: d.id, ...d.data({ serverTimestamps: "estimate" }) })).reverse();
      datenGeaendert();
    }, fehler));
}

/** Admin liest alle Listen mit (für Auswertung und Excel-Export) */
const alleVomServer = new Set();
/** Firestore-Dokument → Eintrag (mit optionaler Menge und Foto-Hinweis) */
function eintragAus(id, x) {
  const e = { datum: id, anlass: x.anlass || "" };
  if (x.menge && typeof x.menge === "object") {
    const m = {};
    for (const g of GETRAENKE) if (Number(x.menge[g.id]) > 0) m[g.id] = Math.min(99, Math.round(Number(x.menge[g.id])));
    if (Object.keys(m).length) e.menge = m;
  }
  if (x.bild === true) e.bild = true;
  return e;
}

/* ---------- Getränke & Erinnerungsfotos ---------- */
const GETRAENKE = [
  { id: "bier", emoji: "🍺", name: "Bier" },
  { id: "wein", emoji: "🍷", name: "Wein" },
  { id: "sekt", emoji: "🥂", name: "Sekt" },
  { id: "schnaps", emoji: "🥃", name: "Schnaps" },
  { id: "cocktail", emoji: "🍹", name: "Cocktail" },
  { id: "longdrink", emoji: "🍸", name: "Longdrink" },
];
const mengeText = (m) => GETRAENKE.filter((g) => m && m[g.id]).map((g) => `${g.emoji}\u202f${m[g.id]}`).join(" ");

/** Foto auf höchstens 1200 px verkleinern und als JPEG-Text liefern (passt in ein Firestore-Dokument) */
async function bildVerkleinern(datei) {
  const url = URL.createObjectURL(datei);
  try {
    const img = await new Promise((ok, fehler) => { const i = new Image(); i.onload = () => ok(i); i.onerror = fehler; i.src = url; });
    for (const [max, q] of [[1200, 0.72], [1000, 0.62], [800, 0.55], [640, 0.5]]) {
      const f = Math.min(1, max / Math.max(img.naturalWidth, img.naturalHeight));
      const c = document.createElement("canvas");
      c.width = Math.round(img.naturalWidth * f); c.height = Math.round(img.naturalHeight * f);
      c.getContext("2d").drawImage(img, 0, 0, c.width, c.height);
      const daten = c.toDataURL("image/jpeg", q);
      if (daten.length < 850000) return daten;
    }
    throw new Error("zu groß");
  } finally { URL.revokeObjectURL(url); }
}

/** Erinnerungsfoto eines Tages groß anzeigen */
async function bildZeigen(uid, datum) {
  const { el } = dialog(`<h2>📷 ${esc(L.wochentag(datum))}, ${L.deDatum(datum)}</h2><div class="bild-gross"><span class="leise">Foto wird geladen …</span></div>`, "dialog-bild");
  try {
    const d = await F.getDoc(F.doc(db, "users", uid, "bilder", datum));
    const daten = d.exists() && d.data().bild;
    $(".bild-gross", el).innerHTML = daten && /^data:image\/jpeg;base64,/.test(daten) ? `<img src="${daten}" alt="Erinnerungsfoto vom ${L.deDatum(datum)}">` : `<span class="leise">Kein Foto gefunden.</span>`;
  } catch (e) { $(".bild-gross", el).innerHTML = `<span class="leise">${esc(fehlerText(e))}</span>`; }
}
document.addEventListener("click", (e) => {
  const b = e.target.closest && e.target.closest("[data-bild-datum]");
  if (b) { e.preventDefault(); bildZeigen(b.dataset.bildUid, b.dataset.bildDatum); }
});

function adminEintraegeAbonnieren() {
  const soll = new Set(mitglieder().map((m) => m.uid));
  for (const [uid, u] of abo.alle) if (!soll.has(uid)) { u(); abo.alle.delete(uid); S.alle.delete(uid); alleVomServer.delete(uid); }
  for (const uid of soll) if (!abo.alle.has(uid)) {
    abo.alle.set(uid, F.onSnapshot(F.collection(db, "users", uid, "eintraege"), MIT_META, (s) => {
      if (!s.metadata.fromCache) alleVomServer.add(uid);
      S.alle.set(uid, s.docs.map((d) => {
        const x = d.data({ serverTimestamps: "estimate" });
        return { ...eintragAus(d.id, x), ...(x.erstellt ? { erstellt: isoVonZeit(x.erstellt) } : {}) };
      }));
      auswertungPlanen();
    }, () => { /* z. B. kurz nach dem Entfernen */ }));
  }
  auswertungPlanen();
}

/* ---------- Veröffentlichen: eigenes Profil, Auswertung (Admin) ---------- */

let profilTimer;
/** Eigenes Profil (verschwommene Formen + Erfolge) veröffentlichen – erst wenn Liste und Profil vom Server da sind,
 *  sonst würde beim Start kurz ein leeres Profil geschrieben und alle Erfolge sähen „neu“ aus. */
function profilVeroeffentlichen() {
  clearTimeout(profilTimer);
  profilTimer = setTimeout(() => {
    if (!S.user || !istMitglied() || !S.geladen.meine || !S.geladen.profile) return;
    const neu = { jahre: L.profilFormen(S.meine), erfolge: L.erfolge(S.meine, heute()) };
    erfolgeFeiern(neu.erfolge);
    const alt = S.profile.get(S.user.uid);
    const neuText = JSON.stringify(neu);
    if (alt && JSON.stringify({ jahre: alt.jahre, erfolge: alt.erfolge }) === neuText) return;
    // Nur schreiben, wenn sich das eigene Ergebnis geändert hat. Hat ein anderes Gerät (evtl. mit älterer App-Version)
    // etwas anderes geschrieben, nicht dagegenhalten – sonst überschreiben sich zwei Geräte endlos gegenseitig.
    if (neuText === zuletzt.profil) return;
    zuletzt.profil = neuText;
    F.setDoc(F.doc(db, "profile", S.user.uid), { ...neu, aktualisiert: F.serverTimestamp() }).catch((e) => toast(fehlerText(e), true));
  }, 800);
}
/** Was dieses Gerät zuletzt selbst veröffentlicht hat (pro Sitzung) */
const zuletzt = { profil: null, auswertung: null };

/** Konfetti nur für Erfolge, die auf diesem Gerät noch nie gefeiert wurden (beim ersten Start still merken) */
function erfolgeFeiern(ids) {
  const schluessel = "promilloErfolge:" + S.user.uid;
  const gespeichert = localStorage.getItem(schluessel);
  const gesehen = new Set(gespeichert ? JSON.parse(gespeichert) : ids);
  const frisch = ids.filter((id) => !gesehen.has(id));
  localStorage.setItem(schluessel, JSON.stringify([...new Set([...gesehen, ...ids])]));
  if (!frisch.length) return;
  const e = L.ERFOLGE.find((x) => x.id === frisch[frisch.length - 1]);
  if (e) setTimeout(() => { toast(`Neuer Erfolg: ${e.emoji} ${e.titel}`); konfetti([e.emoji, "✨", "🎉"], 22); }, 600);
}

let auswertungTimer;
function auswertungPlanen() {
  if (!istAdmin()) return;
  clearTimeout(auswertungTimer);
  auswertungTimer = setTimeout(auswertungRechnen, 1500);
}
async function auswertungRechnen(erzwingen = false) {
  if (!istAdmin()) return;
  const ms = mitglieder();
  if (ms.some((m) => !alleVomServer.has(m.uid))) return;   // noch nicht alles vom Server geladen (Cache kann unvollständig sein)
  const personen = ms.map((m) => ({ uid: m.uid, angelegt: isoVonZeit(m.angelegt), eintraege: S.alle.get(m.uid) || [] }));
  const neu = L.auswertung(personen, heute());
  const alt = S.auswertung;
  const neuText = JSON.stringify({ r: neu.ranglisten, u: neu.urkunden, v: neu.vorschau });
  if (!erzwingen && alt && JSON.stringify({ r: alt.ranglisten, u: alt.urkunden, v: alt.vorschau }) === neuText) return;
  // wie beim Profil: einem anderen Admin-Gerät nicht endlos widersprechen
  if (!erzwingen && neuText === zuletzt.auswertung) return;
  zuletzt.auswertung = neuText;
  try { await F.setDoc(F.doc(db, "config/auswertung"), { ...neu, aktualisiert: F.serverTimestamp() }); }
  catch (e) { toast(fehlerText(e), true); }
}

/* ---------- Kopf, Anmeldung, Warten ---------- */

function kopfZeichnen() {
  const k = $("#kopf-rechts");
  if (!S.user || !S.ich) { k.innerHTML = ""; return; }
  k.innerHTML = `<button class="kopf-knopf" id="profil-knopf" aria-haspopup="true"><span class="avatar klein">${emojiVon(S.user.uid)}</span>${esc(S.ich.name)}${istAdmin() ? ' <span class="abzeichen">Admin</span>' : ""}</button>
    <div class="menue" id="menue" hidden>
      <button id="m-schnell">📲 Schnell-Eintrag aufs Handy</button>
      <button id="m-emoji">Emoji wählen</button>
      <button id="m-name">Namen ändern</button>
      <button id="m-ab">Abmelden</button>
    </div>`;
  $("#profil-knopf").onclick = (e) => { e.stopPropagation(); $("#menue").hidden = !$("#menue").hidden; };
  $("#m-ab").onclick = () => F.signOut(auth);
  $("#m-name").onclick = async () => {
    const n = prompt("Wie sollen die anderen dich sehen?", S.ich?.name || "");
    if (n == null) return;
    const name = n.trim().slice(0, 40);
    if (!name) return;
    try { await F.updateDoc(F.doc(db, "users", S.user.uid), { name }); toast("Name geändert"); } catch (e) { toast(fehlerText(e), true); }
  };
  $("#m-emoji").onclick = () => emojiWahl();
  $("#m-schnell").onclick = () => schnellAnleitung();
}

function schnellAnleitung() {
  const { el } = dialog(`<h2>📲 Schnell-Eintrag</h2>
    <p class="leise">Ein Tippen öffnet Promillo mit „Heute eintragen“. Dann einen Anlass-Knopf antippen, wenn du willst noch die Getränke, und fertig.</p>
    <h3>Android</h3>
    <ol class="anleitung">
      <li>Promillo muss über Chrome auf dem Startbildschirm liegen (Chrome-Menü ⋮ → „App installieren“ oder „Zum Startbildschirm hinzufügen“).</li>
      <li><b>Lange auf das Promillo-Symbol drücken</b> – dort steht „Heute eintragen“.</li>
      <li>„Heute eintragen“ festhalten und <b>auf den Startbildschirm ziehen</b>. Fertig: ein eigenes Symbol.</li>
    </ol>
    <h3>iPhone</h3>
    <ol class="anleitung">
      <li>Link unten kopieren.</li>
      <li>App <b>Kurzbefehle</b> öffnen → <b>＋</b> → „Aktion hinzufügen“ → <b>„URL öffnen“</b> suchen → Link einfügen.</li>
      <li>Oben den Namen setzen, z. B. „Promillo 🍻“ → Fertig.</li>
      <li>Startbildschirm lange drücken → <b>Bearbeiten → Widget hinzufügen → Kurzbefehle</b> → deinen Kurzbefehl wählen.
        Für den Sperrbildschirm: Sperrbildschirm lange drücken → Anpassen → Sperrbildschirm → Widgets → Kurzbefehle.</li>
    </ol>
    <p class="leise klein-text">Hinweis fürs iPhone: Der Kurzbefehl öffnet Promillo in Safari, nicht die App vom Home-Bildschirm. Dort musst du dich beim ersten Mal einmal anmelden.</p>
    <div class="link-zeile"><input readonly value="${esc(SCHNELL_LINK)}" aria-label="Link"><button class="knopf klein" id="b-schnell-kopieren">Kopieren</button></div>`, "dialog-schnell");
  $("#b-schnell-kopieren", el).onclick = async () => {
    try { await navigator.clipboard.writeText(SCHNELL_LINK); toast("Link kopiert 📋"); }
    catch { $("input", el).select(); toast("Bitte den Link markieren und kopieren."); }
  };
}
document.addEventListener("click", () => { const m = $("#menue"); if (m) m.hidden = true; });

function dialog(html, klasse = "") {
  const d = document.createElement("div");
  d.className = "dialog-hintergrund";
  d.innerHTML = `<div class="dialog ${klasse}" role="dialog" aria-modal="true">${html}<button class="dialog-zu" aria-label="Schließen">✕</button></div>`;
  const zu = () => { d.classList.add("weg"); setTimeout(() => d.remove(), 200); };
  d.addEventListener("click", (e) => { if (e.target === d || e.target.closest(".dialog-zu")) zu(); });
  document.body.appendChild(d);
  return { el: d, zu };
}

function emojiWahl() {
  const aktuell = emojiVon(S.user.uid);
  const { el, zu } = dialog(`<h2>Dein Emoji</h2><p class="leise">So sehen dich die anderen. ${EMOJIS.length} zur Auswahl.</p>
    ${EMOJI_GRUPPEN.map(([titel, liste]) => `<h3>${esc(titel)}</h3>
      <div class="emoji-gitter">${liste.map((e) => `<button class="${e === aktuell ? "aktiv" : ""}">${e}</button>`).join("")}</div>`).join("")}`, "dialog-emoji");
  $$(".emoji-gitter button", el).forEach((b) => (b.onclick = async () => {
    try { await F.updateDoc(F.doc(db, "users", S.user.uid), { emoji: b.textContent }); konfetti([b.textContent], 14); zu(); }
    catch (e) { toast(fehlerText(e), true); }
  }));
}

function zeigeAnmeldung(modus = "anmelden") {
  $("#leiste").hidden = true;
  const reg = modus === "registrieren";
  inhalt.innerHTML = `<section class="willkommen">
      <div class="glas-gross">${glasSvg(0.62)}</div>
      <h1>Promillo</h1>
      <p>Ehrlich eintragen. Gemeinsam lachen. Heimlich vergleichen.</p>
    </section>
    <section class="karte anmeldung">
    <h2>${reg ? "Konto anlegen" : "Anmelden"}</h2>
    <p class="leise">Nur für eingeladene Leute – der Admin muss dich freigeben.</p>
    <form id="f-anmelden" class="formular">
      ${reg ? '<label>Dein Name (sehen die anderen)<input name="name" required maxlength="40" autocomplete="nickname"></label>' : ""}
      <label>E-Mail<input name="email" type="email" required autocomplete="email"></label>
      <label>Passwort<input name="pw" type="password" required minlength="6" autocomplete="${reg ? "new-password" : "current-password"}"></label>
      <button class="knopf" type="submit">${reg ? "Konto anlegen" : "Anmelden"}</button>
    </form>
    <p class="links">
      <a href="#" id="a-wechsel">${reg ? "Schon ein Konto? Anmelden" : "Neu hier? Konto anlegen"}</a>
      ${reg ? "" : '<a href="#" id="a-vergessen">Passwort vergessen</a>'}
    </p>
    <div class="trenner"><span>oder</span></div>
    <button class="knopf zweit" id="b-google">Mit Google anmelden</button>
    ${reg ? "" : '<p class="leise klein-text mitte-text">Mit Google angemeldet? Dann gibt es kein Passwort – einfach wieder „Mit Google anmelden“.</p>'}
  </section>`;
  $("#a-wechsel").onclick = (e) => { e.preventDefault(); zeigeAnmeldung(reg ? "anmelden" : "registrieren"); };
  if (!reg) $("#a-vergessen").onclick = async (e) => {
    e.preventDefault();
    const email = $("#f-anmelden").email.value.trim() || prompt("E-Mail-Adresse:") || "";
    if (!email) return;
    try { await F.sendPasswordResetEmail(auth, email); toast("Falls es ein Konto gibt, kommt gleich eine E-Mail – auch im Spam-Ordner nachsehen 📬"); } catch (err) { toast(fehlerText(err), true); }
  };
  $("#f-anmelden").onsubmit = async (e) => {
    e.preventDefault();
    const f = e.target, knopf = $("button[type=submit]", f);
    knopf.disabled = true;
    try {
      if (reg) {
        S.registrierName = f.name.value.trim();
        const r = await F.createUserWithEmailAndPassword(auth, f.email.value.trim(), f.pw.value);
        F.updateProfile(r.user, { displayName: S.registrierName }).catch(() => {});
      } else {
        await F.signInWithEmailAndPassword(auth, f.email.value.trim(), f.pw.value);
      }
    } catch (err) { toast(fehlerText(err), true); knopf.disabled = false; }
  };
  $("#b-google").onclick = async () => {
    try { await F.signInWithPopup(auth, new F.GoogleAuthProvider()); } catch (err) { toast(fehlerText(err), true); }
  };
}

function zeigeWarten() {
  $("#leiste").hidden = true;
  if (S.adminUid === null) {
    inhalt.innerHTML = `<section class="karte mitte">
      <div class="gross-emoji wackeln">👑</div>
      <h2>Noch kein Admin</h2>
      <p>Wer sich jetzt als Admin festlegt, entscheidet, wer mitmachen darf. Das geht nur einmal.</p>
      <button class="knopf" id="b-admin">Mich als Admin festlegen</button>
    </section>`;
    $("#b-admin").onclick = async () => {
      if (!confirm("Dich als Admin festlegen? Das lässt sich in der App nicht mehr ändern.")) return;
      try {
        await F.setDoc(F.doc(db, "config/admin"), { uid: S.user.uid, seit: F.serverTimestamp() });
        toast("Du bist jetzt Admin. 👑"); konfetti(["👑", "✨", "🎉"]);
      } catch (e) { toast(fehlerText(e), true); }
    };
    return;
  }
  const gesperrt = S.ich.status === "gesperrt";
  inhalt.innerHTML = `<section class="karte mitte">
    <div class="gross-emoji ${gesperrt ? "" : "wackeln"}">${gesperrt ? "🚫" : "⏳"}</div>
    <h2>${gesperrt ? "Zugang gesperrt" : "Warte auf Freigabe"}</h2>
    <p>${gesperrt
      ? "Der Admin hat deinen Zugang gesperrt."
      : `Hey ${esc(S.ich.name)}, deine Anfrage ist beim Admin. Sobald du freigegeben bist, geht's hier automatisch weiter.`}</p>
    <p class="leise">Angemeldet als ${esc(S.user.email || S.user.uid)}</p>
    <button class="knopf zweit" id="b-ab">Abmelden</button>
  </section>`;
  $("#b-ab").onclick = () => F.signOut(auth);
}

/* ---------- Tabs ---------- */

const TABS = [
  { id: "liste", text: "Ich", icon: "🍺" },
  { id: "crew", text: "Crew", icon: "👀" },
  { id: "ranking", text: "Ranking", icon: "🏆" },
  { id: "chat", text: "Chat", icon: "💬" },
  { id: "admin", text: "Admin", icon: "⚙️", nurAdmin: true },
];

function leisteZeichnen() {
  const l = $("#leiste");
  l.hidden = false;
  l.innerHTML = TABS.filter((t) => !t.nurAdmin || istAdmin()).map((t) => `<button data-tab="${t.id}" class="${S.tab === t.id ? "aktiv" : ""}">
      <span class="tab-icon" aria-hidden="true">${t.icon}</span><span>${t.text}</span>${t.id === "chat" ? '<span class="punkt" id="chat-punkt" hidden></span>' : ""}${t.id === "admin" ? '<span class="punkt zahl" id="admin-punkt" hidden></span>' : ""}
    </button>`).join("");
  $$("button", l).forEach((b) => (b.onclick = () => { S.tab = b.dataset.tab; S.detailUid = null; tabZeichnen(); }));
  hinweisPunkte();
}

function hinweisPunkte() {
  const gelesen = Number(localStorage.getItem("chatGelesen") || 0);
  const ungelesen = S.nachrichten.some((n) => n.von !== S.user.uid && n.zeit && n.zeit.toMillis() > gelesen);
  const cp = $("#chat-punkt"); if (cp) cp.hidden = !ungelesen || S.tab === "chat";
  const ap = $("#admin-punkt");
  if (ap) {
    const n = [...S.benutzer.values()].filter((b) => b.status === "angefragt").length;
    ap.hidden = !n; ap.textContent = n;
  }
}

const ANSICHTEN = {};
function tabZeichnen() {
  if (S.tab === "admin" && !istAdmin()) S.tab = "liste";
  leisteZeichnen();
  inhalt.classList.remove("einblenden", "ruhig"); void inhalt.offsetWidth; inhalt.classList.add("einblenden");
  S.tabSeit = Date.now();
  ANSICHTEN[S.tab].aufbauen();
  datenGeaendert(true);
  window.scrollTo(0, 0);
}

/** Bei jeder Datenänderung nur die Datenbereiche neu füllen (Eingabefelder bleiben stehen) */
function datenGeaendert(erstesMal = false) {
  if (S.ansicht !== "app") return;
  hinweisPunkte();
  // Kurz nach dem Tab-Wechsel wird animiert, spätere Live-Änderungen erscheinen ohne erneutes Einblenden
  const ruhig = !erstesMal && Date.now() - (S.tabSeit || 0) > 1500;
  inhalt.classList.toggle("ruhig", ruhig);
  ANSICHTEN[S.tab].fuellen(!ruhig);
}

/* ---------- Bausteine: Glas, Diagramme ---------- */

/** Bierglas, Füllstand 0 … 1 */
function glasSvg(stand) {
  const h = Math.max(0, Math.min(1, stand));
  const oben = 36 + (1 - h) * 128;
  return `<svg viewBox="0 0 200 220" class="glas" aria-hidden="true">
    <defs><clipPath id="glas-innen"><path d="M48 30h104l-12 168a14 14 0 0 1-14 13H74a14 14 0 0 1-14-13z"/></clipPath>
</defs>
    <g clip-path="url(#glas-innen)">
      <rect x="40" y="0" width="120" height="220" fill="#eef6fb"/>
      <g class="bier" style="transform:translateY(${oben}px)">
        <path class="welle" d="M0 8 Q 25 0 50 8 T 100 8 T 150 8 T 200 8 T 250 8 T 300 8 V 260 H 0 Z" fill="#ffc02e"/>
        ${h > 0.02 ? `<path class="welle schaum" d="M0 6 Q 25 -4 50 6 T 100 6 T 150 6 T 200 6 T 250 6 T 300 6 V 18 H 0 Z" fill="#ffffff"/>` : ""}
        ${h > 0.05 ? [0, 1, 2, 3, 4, 5].map((i) => `<circle class="blase" cx="${70 + i * 12}" cy="${150 - i * 9}" r="${2 + (i % 3)}" style="--v:${i * 0.45}s" fill="#fff6d6"/>`).join("") : ""}
      </g>
    </g>
    <path d="M48 30h104l-12 168a14 14 0 0 1-14 13H74a14 14 0 0 1-14-13z" fill="none" stroke="#3b3a4a" stroke-width="6" stroke-linejoin="round"/>
    <path d="M152 70h16a20 20 0 0 1 20 20v40a20 20 0 0 1-20 20h-20" fill="none" stroke="#3b3a4a" stroke-width="6" stroke-linecap="round"/>
  </svg>`;
}

/** Säulendiagramm „Anzahl der Tage“ wie in der Excel (verschwommen: nur Form, keine Zahlen) */
function monatsDiagramm(werte, verschwommen = false) {
  const max = Math.max(1, ...werte);
  return `<div class="saeulen ${verschwommen ? "verschwommen" : ""}">${werte.map((v, i) => `
    <div class="saeule" style="--h:${(v / max) * 100}%;--c:${MONATSFARBEN[i]};--i:${i}">
      <span class="wert">${verschwommen || !v ? "" : v}</span><div class="balken"></div><span class="lbl">${L.MONATE[i].slice(0, 3)}</span>
    </div>`).join("")}</div>`;
}

function wochentagDiagramm(werte, verschwommen = false) {
  const max = Math.max(1, ...werte);
  return `<div class="tage-balken ${verschwommen ? "verschwommen" : ""}">${werte.map((v, i) => `
    <div class="tb-zeile" style="--i:${i}"><span class="tb-tag">${L.WOCHENTAGE[i].slice(0, 2)}</span>
      <div class="tb-spur"><div class="tb-wert ${i >= 4 ? "we" : ""}" style="--w:${(v / max) * 100}%"></div></div>
      <span class="tb-zahl">${verschwommen ? "" : v}</span></div>`).join("")}</div>`;
}

function jahrOptionen(sel, eintraege, gewaehlt, jahreExtra = []) {
  const js = [...new Set([...L.jahre(eintraege, heute()), ...jahreExtra.map(Number)])].sort((a, b) => b - a);
  sel.innerHTML = js.map((j) => `<option ${j === gewaehlt ? "selected" : ""}>${j}</option>`).join("");
}

/* ---------- Ich (Meine Liste) ---------- */

ANSICHTEN.liste = {
  aufbauen() {
    inhalt.innerHTML = `
      <section class="held">
        <div class="held-glas" id="held-glas"></div>
        <div class="held-text">
          <div class="leise" id="held-hallo"></div>
          <div class="held-zahl"><b data-zahl="0" id="held-woche">0</b><span>/ 7 Tage diese Woche</span></div>
          <div class="pille" id="held-pause"></div>
        </div>
      </section>

      <section class="karte eintragen">
        <form id="f-eintrag">
          <div class="eintrag-reihe">
            <label class="datum-feld"><span>📅</span><input type="date" name="datum" required value="${heute()}" max="2099-12-31" aria-label="Datum"></label>
            <input name="anlass" maxlength="${L.ANLASS_MAX}" placeholder="Anlass – Geburtstag, Grillen, Feierabend …" autocomplete="off" aria-label="Anlass" required>
          </div>
          <div class="chips" id="anlass-chips"></div>
          <div class="extras">
            <div class="extras-titel leise">Optional: Was gab's? <span>(antippen zählt hoch)</span><button type="button" class="chip g-null" id="g-null" hidden>↺ zurücksetzen</button></div>
            <div class="getraenke" id="getraenke"></div>
            <div class="foto-zeile">
              <label class="knopf zweit klein" id="foto-knopf">📷 Erinnerungsfoto<input type="file" id="foto-datei" accept="image/*" hidden></label>
              <span id="foto-vorschau"></span>
            </div>
          </div>
          <button class="knopf riesig" type="submit" id="b-eintragen">🍻 Eintragen</button>
          <p class="hinweis" id="schon-da" hidden>Den Tag hast du schon – speichern ändert nur den Anlass.</p>
        </form>
      </section>

      <section class="jahr-leiste" id="jahr-leiste" aria-label="Jahr wählen"></section>

      <section class="jahres-zahl" id="jahres-zahl"></section>

      <section class="kacheln" id="kacheln"></section>

      <section class="karte">
        <div class="zeile"><h2 id="d-titel">Anzahl der Tage</h2></div>
        <div id="d-monate"></div>
        <div class="zeile abstand"><h2>Wochentage</h2><span class="leise" id="d-gesamt"></span></div>
        <div id="d-wochentage"></div>
      </section>

      <section class="karte">
        <div class="zeile"><h2 id="l-titel">Meine Tage</h2><span class="leise" id="l-sicht">nur für dich sichtbar 🔒</span></div>
        <div class="klapp-knoepfe"><button type="button" class="chip" id="b-alle-auf">Alle aufklappen</button><button type="button" class="chip" id="b-alle-zu">Alle zuklappen</button></div>
        <ul class="eintraege" id="meine-liste"></ul>
      </section>

      <section class="karte klapp-karte">
        <details id="erfolge-klapp" ${localStorage.getItem("erfolgeOffen") === "1" ? "open" : ""}>
          <summary><h2>Deine Erfolge</h2>${infoKnopf("erfolge")}<span class="monat-anzahl" id="erfolge-anzahl"></span><span class="pfeil" aria-hidden="true">›</span></summary>
          <div class="erfolge" id="erfolge"></div>
        </details>
      </section>

      <section class="karte klein-karte">
        <div class="zeile"><span>📥 Alte Excel-Liste übernehmen?</span>
        <label class="knopf zweit klein">Excel importieren<input type="file" id="d-import" accept=".xlsx,.xls,.xlsm,.csv" hidden></label></div>
        <div class="zeile"><span class="leise">Import danebengegangen?</span>
        <button class="knopf zweit klein" id="b-jahr-loeschen"></button></div>
      </section>`;
    const f = $("#f-eintrag");
    // Formular-Zustand für die optionalen Extras
    const extra = { menge: {}, bildNeu: null, bildLoeschen: false };
    const extrasZeichnen = () => {
      const da = S.meine.find((e) => e.datum === f.datum.value);
      $("#getraenke").innerHTML = GETRAENKE.map((g) => `<button type="button" class="getraenk ${extra.menge[g.id] ? "an" : ""}" data-g="${g.id}">
        <span class="g-emoji">${g.emoji}</span><span class="g-name">${g.name}</span>${extra.menge[g.id] ? `<b class="g-zahl">${extra.menge[g.id]}</b>` : ""}</button>`).join("")
;
      $("#g-null").hidden = !Object.keys(extra.menge).length;
      $$("#getraenke .getraenk[data-g]").forEach((b) => (b.onclick = () => { extra.menge[b.dataset.g] = Math.min(99, (extra.menge[b.dataset.g] || 0) + 1); extrasZeichnen(); }));
      $("#g-null").onclick = () => { extra.menge = {}; extrasZeichnen(); };
      const hatBild = extra.bildNeu || (da && da.bild && !extra.bildLoeschen);
      $("#foto-vorschau").innerHTML = extra.bildNeu ? `<img class="foto-mini" src="${extra.bildNeu}" alt=""><button type="button" class="mini" id="foto-weg" aria-label="Foto entfernen">✕</button>`
        : hatBild ? `<button type="button" class="chip" data-bild-uid="${S.user.uid}" data-bild-datum="${da.datum}">📷 Foto ansehen</button><button type="button" class="mini" id="foto-weg" aria-label="Foto entfernen">✕</button>` : "";
      if ($("#foto-weg")) $("#foto-weg").onclick = () => { if (extra.bildNeu) extra.bildNeu = null; else extra.bildLoeschen = true; extrasZeichnen(); };
      $("#foto-knopf").firstChild.textContent = hatBild ? "📷 Anderes Foto" : "📷 Erinnerungsfoto";
    };
    const extrasLaden = () => {
      const da = S.meine.find((e) => e.datum === f.datum.value);
      extra.menge = da && da.menge ? { ...da.menge } : {};
      extra.bildNeu = null; extra.bildLoeschen = false;
      extrasZeichnen();
    };
    $("#foto-datei").onchange = async (e) => {
      const d = e.target.files[0]; e.target.value = "";
      if (!d) return;
      try { extra.bildNeu = await bildVerkleinern(d); extra.bildLoeschen = false; extrasZeichnen(); }
      catch { toast("Das Foto konnte nicht gelesen werden.", true); }
    };
    const pruefen = () => {
      const da = S.meine.find((e) => e.datum === f.datum.value);
      $("#schon-da").hidden = !da;
      $("#b-eintragen").textContent = da ? "✏️ Ändern" : f.datum.value === heute() ? "🍻 Heute eintragen" : "🍻 Eintragen";
    };
    this.pruefen = pruefen;
    this.extrasLaden = extrasLaden;
    extrasLaden();
    f.datum.oninput = () => {
      const da = S.meine.find((e) => e.datum === f.datum.value);
      if (da && !f.anlass.value) f.anlass.value = da.anlass;
      extrasLaden();
      pruefen();
    };
    f.onsubmit = (e) => {
      e.preventDefault();
      const datum = f.datum.value;
      if (!L.gueltigesIso(datum)) return toast("Bitte ein gültiges Datum wählen.", true);
      const anlass = L.anlassBereinigen(f.anlass.value);
      if (!anlass) { f.anlass.focus(); return toast("Bitte einen Anlass eintragen 🙂", true); }
      const alt = S.meine.find((x) => x.datum === datum);
      const neu = !alt;
      const ref = F.doc(db, "users", S.user.uid, "eintraege", datum);
      const bildRef = F.doc(db, "users", S.user.uid, "bilder", datum);
      const menge = Object.keys(extra.menge).length ? { ...extra.menge } : null;
      const bild = !!extra.bildNeu || (!!(alt && alt.bild) && !extra.bildLoeschen);
      const daten = { anlass, geaendert: F.serverTimestamp() };
      if (neu) {
        if (menge) daten.menge = menge;
        if (bild) daten.bild = true;
      } else {
        daten.menge = menge || F.deleteField();
        daten.bild = bild || F.deleteField();
      }
      const bildNeu = extra.bildNeu, bildWeg = !bild && alt && alt.bild;
      (async () => {
        // Foto zuerst speichern, damit der Eintrag nie auf ein fehlendes Foto zeigt
        if (bildNeu) await F.setDoc(bildRef, { datum, bild: bildNeu, geaendert: F.serverTimestamp() });
        await (neu ? F.setDoc(ref, { datum, ...daten, erstellt: F.serverTimestamp() }) : F.updateDoc(ref, daten));
        if (bildWeg) await F.deleteDoc(bildRef);
      })().catch((err) => toast(fehlerText(err), true));
      const r = $("#b-eintragen").getBoundingClientRect();
      if (neu) { konfetti(undefined, 26, { x: r.left + r.width / 2, y: r.top }); toast(zufall(SPRUECHE)); }
      else toast(`${L.deDatum(datum)} geändert`);
      f.anlass.value = ""; f.datum.value = heute();
      extrasLaden();
      S.jahr = L.jahrVon(datum);
      S.jahrGemerkt = { jahr: S.jahr, bis: Date.now() + 5000 };
      monatOeffnen("liste", datum);
      pruefen();
    };
    $("#b-jahr-loeschen").onclick = () => jahrLoeschen(S.user.uid, S.jahr);
    const alleKlappen = (offen) => $$("#meine-liste details").forEach((d) => { d.open = offen; klappStand.set(d.dataset.klapp, offen); });
    $("#b-alle-auf").onclick = () => alleKlappen(true);
    $("#b-alle-zu").onclick = () => alleKlappen(false);
    $("#d-import").onchange = (e) => { const d = e.target.files[0]; e.target.value = ""; if (d) importieren(d, S.user.uid); };
    if (schnellStart) {
      schnellStart = false;
      history.replaceState(null, "", location.pathname + (EMULATOR ? "?emulator" : ""));
      f.datum.value = heute(); extrasLaden(); pruefen();
      setTimeout(() => {
        window.scrollTo({ top: Math.max(0, $(".eintragen").offsetTop - 70), behavior: "smooth" });
        f.anlass.focus();
        $(".eintragen").classList.add("hervorheben");
        setTimeout(() => $(".eintragen") && $(".eintragen").classList.remove("hervorheben"), 1600);
      }, 250);
    }
  },

  fuellen(animieren) {
    const h = heute(), meine = S.meine;
    const st = L.stand(meine, h);
    const pause = L.aktuellePause(meine, h);
    $("#held-glas").innerHTML = glasSvg(st.woche / 7);
    $("#held-hallo").textContent = `Hey ${S.ich.name} ${emojiVon(S.user.uid)}`;
    const hw = $("#held-woche"); hw.dataset.zahl = st.woche;
    $("#held-pause").innerHTML = st.heute ? "🍻 Heute schon eingetragen"
      : pause == null ? "✨ Noch nichts eingetragen" : pause === 1 ? "🌱 Seit gestern nix" : `🌱 Seit ${pause} Tagen nix`;
    $("#held-pause").className = "pille " + (st.heute ? "pille-gold" : "pille-gruen");

    // Jahresauswahl: alle Jahre mit Einträgen (und das laufende)
    const jahreListe = L.jahre(meine, h);
    // Gerade in einem anderen Jahr eingetragen: das Jahr stehen lassen, bis der neue Tag aus der Datenbank kommt
    if (S.jahrGemerkt && S.jahrGemerkt.bis > Date.now() && !jahreListe.includes(S.jahrGemerkt.jahr)) jahreListe.push(S.jahrGemerkt.jahr);
    jahreListe.sort((a, b) => b - a);
    if (!jahreListe.includes(S.jahr)) S.jahr = jahreListe[0];
    $("#jahr-leiste").innerHTML = jahreListe.map((j) => `<button type="button" class="jahr-chip ${j === S.jahr ? "aktiv" : ""}" data-jahr="${j}">${j}</button>`).join("");
    $$("#jahr-leiste button").forEach((b) => (b.onclick = () => { S.jahr = Number(b.dataset.jahr); inhalt.classList.remove("ruhig"); this.fuellen(true); }));
    const laufend = S.jahr === Number(h.slice(0, 4));
    const sn = L.schnitte(meine, S.jahr, h);
    const js = L.statistik(meine, S.jahr, h);
    const topMonat = js.gesamt ? js.proMonat.indexOf(Math.max(...js.proMonat)) : -1;
    $("#kacheln").innerHTML = (laufend
      ? `<div class="kachel"><b data-zahl="${st.monat}">0</b><span>diesen Monat</span></div>`
      : `<div class="kachel"><b class="kachel-text">${topMonat >= 0 ? L.MONATE[topMonat].slice(0, 3) : "–"}</b><span>stärkster Monat</span></div>`) + `
      <div class="kachel"><b data-zahl="${sn.woche}" data-stellen="1">0</b><span>Ø pro Woche</span></div>
      <div class="kachel"><b data-zahl="${sn.monat}" data-stellen="1">0</b><span>Ø pro Monat</span></div>`;
    const vorjahr = L.imJahr(meine, S.jahr - 1).length;
    let vergleich = "";
    if (vorjahr) {
      const diff = sn.gesamt - vorjahr;
      vergleich = diff === 0 ? `genauso viele wie ${S.jahr - 1}` : `${Math.abs(diff)} ${diff > 0 ? "mehr" : "weniger"} als ${S.jahr - 1} (${vorjahr})`;
      if (laufend) vergleich += " – bis jetzt";
    }
    $("#jahres-zahl").innerHTML = `<div class="jz-label">${laufend ? "Tage bisher in" : "Tage in"} ${S.jahr}</div>
      <b class="jz-zahl" data-zahl="${sn.gesamt}">0</b>
      ${vergleich ? `<div class="jz-vergleich ${sn.gesamt - vorjahr > 0 ? "mehr" : sn.gesamt - vorjahr < 0 ? "weniger" : ""}">${sn.gesamt - vorjahr > 0 ? "▲" : sn.gesamt - vorjahr < 0 ? "▼" : "＝"} ${vergleich}</div>` : ""}`;
    $("#d-titel").textContent = `Anzahl der Tage ${S.jahr}`;
    $("#l-titel").textContent = `Meine Tage ${S.jahr}`;
    $("#l-sicht").textContent = laufend ? "nur für dich sichtbar 🔒 (bis 1. Januar)" : "für die Crew sichtbar 📖";
    $("#b-jahr-loeschen").textContent = `🗑️ Alle Tage ${S.jahr} löschen`;
    $("#b-jahr-loeschen").hidden = !js.gesamt;

    const vorschlaege = L.anlassVorschlaege(meine, 8);
    $("#anlass-chips").innerHTML = vorschlaege.map((a) => `<button type="button" class="chip">${esc(a)}</button>`).join("");
    $$("#anlass-chips .chip").forEach((c) => (c.onclick = () => { $("#f-eintrag").anlass.value = c.textContent; }));

    $("#d-monate").innerHTML = monatsDiagramm(js.proMonat);
    $("#d-wochentage").innerHTML = wochentagDiagramm(js.proWochentag);
    $("#d-gesamt").textContent = `${js.gesamt} Tage · Ø ${komma(sn.woche)}/Woche · Ø ${komma(sn.monat)}/Monat`;

    const meineErfolge = new Set(L.erfolge(meine, h));
    $("#erfolge-anzahl").textContent = `${meineErfolge.size} / ${L.ERFOLGE.length}`;
    $("#erfolge-klapp").ontoggle = (e) => localStorage.setItem("erfolgeOffen", e.target.open ? "1" : "0");
    $("#erfolge").innerHTML = L.ERFOLGE.map((e) => `<div class="erfolg ${meineErfolge.has(e.id) ? "an" : ""}" title="${esc(e.text)}">
      <span class="erfolg-emoji">${meineErfolge.has(e.id) ? e.emoji : "🔒"}</span><b>${esc(e.titel)}</b><span>${esc(e.text)}</span></div>`).join("");

    const ul = $("#meine-liste");
    ul.innerHTML = eintragsListe(L.imJahr(meine, S.jahr));
    $$("button[data-aktion]", ul).forEach((b) => (b.onclick = () => {
      const datum = b.closest("li").dataset.datum;
      const e = meine.find((x) => x.datum === datum);
      if (b.dataset.aktion === "loeschen") {
        if (!confirm(`${L.deDatum(datum)} löschen?`)) return;
        F.deleteDoc(F.doc(db, "users", S.user.uid, "eintraege", datum)).catch((err) => toast(fehlerText(err), true));
        if (e && e.bild) F.deleteDoc(F.doc(db, "users", S.user.uid, "bilder", datum)).catch(() => {});
        toast("Gelöscht 🗑️");
      } else {
        const f = $("#f-eintrag");
        f.datum.value = datum; f.anlass.value = e ? e.anlass : "";
        this.extrasLaden();
        this.pruefen();
        f.anlass.focus();
        window.scrollTo({ top: $(".eintragen").offsetTop - 70, behavior: "smooth" });
      }
    }));
    if (this.pruefen) this.pruefen();
    if (animieren) zahlenAnimieren(inhalt); else $$("[data-zahl]", inhalt).forEach((el) => (el.textContent = el.dataset.stellen ? komma(Number(el.dataset.zahl), 1) : el.dataset.zahl));
  },
};

/** Auf-/zugeklappte Monate merken (Schlüssel „liste:2026-11“), damit Live-Updates nichts zuklappen */
const klappStand = new Map();
document.addEventListener("toggle", (e) => {
  const d = e.target;
  if (d && d.dataset && d.dataset.klapp) klappStand.set(d.dataset.klapp, d.open);
}, true);
function monatOeffnen(bereich, datum) { klappStand.set(`${bereich}:${datum.slice(0, 7)}`, true); }

/** Tage nach Monaten gruppiert, jeder Monat auf- und zuklappbar; standardmäßig ist nur der neueste offen */
function eintragsListe(liste, knoepfe = true, bereich = "liste", uid = S.user && S.user.uid) {
  if (!liste.length) return `<li class="leer">Noch keine Tage in diesem Jahr. 😇</li>`;
  const gruppen = [];
  for (const e of liste) {
    const ym = e.datum.slice(0, 7);
    if (!gruppen.length || gruppen[gruppen.length - 1].ym !== ym) gruppen.push({ ym, tage: [] });
    gruppen[gruppen.length - 1].tage.push(e);
  }
  const neuester = gruppen.map((g) => g.ym).sort().pop();
  return gruppen.map((g) => {
    const mi = Number(g.ym.slice(5)) - 1;
    const schluessel = `${bereich}:${g.ym}`;
    const offen = klappStand.has(schluessel) ? klappStand.get(schluessel) : g.ym === neuester;
    return `<li class="monat-gruppe" style="--c:${MONATSFARBEN[mi]}"><details data-klapp="${schluessel}" ${offen ? "open" : ""}>
      <summary><span class="monat-name">${L.MONATE[mi]}</span><span class="monat-anzahl">${g.tage.length} ${g.tage.length === 1 ? "Tag" : "Tage"}</span><span class="pfeil" aria-hidden="true">›</span></summary>
      <ul class="eintraege-innen">${g.tage.map((e) => `<li class="eintrag" data-datum="${e.datum}">
        <span class="datum">${L.deDatum(e.datum).slice(0, 6)}</span>
        <span class="tag">${L.wochentag(e.datum).slice(0, 2)}</span>
        <span class="anlass">${esc(e.anlass) || '<span class="leise">–</span>'}${e.menge || e.bild ? `<span class="extras-zeile">${e.menge ? `<span class="menge">${mengeText(e.menge)}</span>` : ""}${e.bild ? `<button type="button" class="foto-knopf" data-bild-uid="${uid}" data-bild-datum="${e.datum}">📷 Foto</button>` : ""}</span>` : ""}</span>
        ${knoepfe ? '<button class="mini" data-aktion="bearbeiten" aria-label="Bearbeiten">✏️</button><button class="mini" data-aktion="loeschen" aria-label="Löschen">🗑️</button>' : ""}
      </li>`).join("")}</ul></details></li>`;
  }).join("");
}

/* ---------- Crew (die anderen, verschwommen) ---------- */

function rangVon(uid, zeitraum = "monat") {
  const r = S.auswertung && S.auswertung.ranglisten && S.auswertung.ranglisten[zeitraum];
  const p = r && r.plaetze.find((x) => x.uid === uid);
  return p ? { platz: p.platz, von: Math.max(...r.plaetze.map((x) => x.platz)), periode: r.periode } : null;
}
const medaille = (platz) => ["🥇", "🥈", "🥉"][platz - 1] || `#${platz}`;
const urkundenVon = (uid) => ((S.auswertung && S.auswertung.urkunden) || []).filter((u) => u.uids.includes(uid));

const jahrJetztZahl = () => Number(heute().slice(0, 4));

/** Abgeschlossene Jahre der anderen (ab 1. Januar für die Crew offen): uid → { jahr, status, zeit, eintraege } */
const offeneListen = new Map();
function offeneJahreLaden(uid) {
  const jetzt = jahrJetztZahl();
  const alt = offeneListen.get(uid);
  if (alt && alt.jahr === jetzt && (alt.status === "laedt" || Date.now() - alt.zeit < 5 * 60e3)) return;
  offeneListen.set(uid, { jahr: jetzt, status: "laedt", zeit: Date.now(), eintraege: alt ? alt.eintraege : [] });
  F.getDocs(F.query(F.collection(db, "users", uid, "eintraege"), F.where("datum", "<", `${jetzt}-01-01`)))
    .then((snap) => offeneListen.set(uid, { jahr: jetzt, status: "ok", zeit: Date.now(), eintraege: snap.docs.map((d) => eintragAus(d.id, d.data())) }))
    .catch(() => offeneListen.set(uid, { jahr: jetzt, status: "fehler", zeit: Date.now(), eintraege: [] }))
    .then(() => { if (S.tab === "crew" && S.detailUid === uid) ANSICHTEN.crew.fuellen(); });
}

/** Große Jahreszahl (wie unter „Ich“); zahl = null → geheim */
function jahresZahlHtml(jahr, zahl, vorjahr, laufend) {
  if (zahl == null) return `<div class="jz-label">Tage in ${jahr}</div><b class="jz-zahl">🤫</b><div class="jz-vergleich">geheim bis 1. Januar ${jahr + 1}</div>`;
  const diff = vorjahr ? zahl - vorjahr : 0;
  const vergleich = vorjahr ? (diff === 0 ? `genauso viele wie ${jahr - 1}` : `${Math.abs(diff)} ${diff > 0 ? "mehr" : "weniger"} als ${jahr - 1} (${vorjahr})`) + (laufend ? " – bis jetzt" : "") : "";
  return `<div class="jz-label">${laufend ? "Tage bisher in" : "Tage in"} ${jahr}</div><b class="jz-zahl" data-zahl="${zahl}">${zahl}</b>
    ${vergleich ? `<div class="jz-vergleich">${diff > 0 ? "▲" : diff < 0 ? "▼" : "＝"} ${vergleich}</div>` : ""}`;
}

ANSICHTEN.crew = {
  aufbauen() {
    inhalt.innerHTML = S.detailUid
      ? `<section class="karte">
           <div class="zeile"><button class="knopf zweit klein" id="b-zurueck">← Crew</button><select id="jahr-wahl" aria-label="Jahr"></select></div>
           <div class="profil-kopf"><span class="avatar gross" id="p-emoji"></span><div><h2 id="p-name"></h2><div class="leise" id="p-rang"></div></div></div>
           <div class="jahres-zahl" id="p-zahl"></div>
           <div class="privat-hinweis" id="p-hinweis"></div>
           <h3>Anzahl der Tage</h3><div id="p-monate"></div>
           <h3>Wochentage</h3><div id="p-wochentage"></div>
           <h3>Die Liste</h3><div id="p-liste"></div>
         </section>
         <section class="karte"><div class="zeile"><h2>Urkunden & Erfolge</h2>${infoKnopf("beides", "Erklärung")}</div>
           <h3>Erfolge</h3><div class="erfolge" id="p-erfolge"></div>
           <div class="zeile urk-werkzeug"><h3 id="p-urk-titel">Urkunden</h3>${urkSortWahl()}</div><div class="urk-gruppen" id="p-urkunden"></div></section>
         <button class="knopf zweit breit" id="b-schreiben">💬 Nachricht in den Chat</button>`
      : `<section class="seiten-titel"><div class="zeile"><h1>Die Crew</h1>${infoKnopf("beides", "Abzeichen erklärt")}</div><p class="leise">Wie läuft's bei den anderen? Das laufende Jahr bleibt geheim 🤫 – abgeschlossene Jahre sind offen 📖</p></section>
         <section class="karten" id="karten"></section>`;
    if (S.detailUid) {
      const uid = S.detailUid;
      $("#b-zurueck").onclick = () => { S.detailUid = null; tabZeichnen(); };
      $("#jahr-wahl").onchange = (e) => { S.jahr = Number(e.target.value); this.fuellen(true); };
      $("#b-schreiben").onclick = () => { chatVorlage = `@${nameVon(uid)} `; S.tab = "chat"; S.detailUid = null; tabZeichnen(); };
    }
  },

  fuellen() {
    const jahrJetzt = String(new Date().getFullYear());
    if (S.detailUid) {
      const uid = S.detailUid, p = S.profile.get(uid) || { jahre: {}, erfolge: [] };
      const ich = uid === S.user.uid;
      const jetzt = jahrJetztZahl();
      // Echte Einträge: eigene; Admin sieht alles; sonst die offenen (abgeschlossenen) Jahre
      // (auch der Admin sieht das laufende Jahr der anderen hier nur verschwommen – wie alle)
      const offen = ich ? null : istAdmin() ? { status: "ok", eintraege: S.alle.get(uid) || [] } : (offeneJahreLaden(uid), offeneListen.get(uid));
      const echte = ich ? S.meine : offen ? offen.eintraege.filter((e) => L.jahrVon(e.datum) < jetzt) : [];
      const jahre = ich ? L.jahre(S.meine, heute()).map(String)
        : [...new Set([...Object.keys(p.jahre || {}), ...echte.map((e) => String(L.jahrVon(e.datum))), String(jetzt)])];
      if (!jahre.includes(String(S.jahr))) S.jahr = Number(jahre.sort().pop() || jahrJetzt);
      $("#p-emoji").textContent = emojiVon(uid);
      $("#p-name").textContent = nameVon(uid) + (ich ? " (du)" : "");
      const r = rangVon(uid);
      $("#p-rang").textContent = r ? `${medaille(r.platz)} Platz ${r.platz} bei „wenigste Tage“ im ${L.monatName(r.periode)}` : "Noch kein Ranking";
      jahrOptionen($("#jahr-wahl"), [], S.jahr, jahre);
      const sichtbar = ich || (S.jahr < jetzt && offen && offen.status === "ok");
      const laedt = !sichtbar && S.jahr < jetzt && offen && offen.status === "laedt";
      const hinweis = $("#p-hinweis");
      hinweis.classList.toggle("offen", sichtbar && !ich);
      if (sichtbar) {
        const st = L.statistik(echte, S.jahr, heute());
        const sn = L.schnitte(echte, S.jahr, heute());
        $("#p-zahl").hidden = false;
        $("#p-zahl").innerHTML = jahresZahlHtml(S.jahr, st.gesamt, L.imJahr(echte, S.jahr - 1).length, S.jahr === jetzt);
        hinweis.textContent = ich
          ? `🔓 Das bist du. Ø ${komma(sn.woche)} pro Woche, Ø ${komma(sn.monat)} pro Monat. ${S.jahr < jetzt ? "Das Jahr ist abgeschlossen und für die Crew offen." : "Die anderen sehen bei dir nur die Form – bis zum 1. Januar."}`
          : `📖 Abgeschlossen und für die Crew offen. Ø ${komma(sn.woche)} pro Woche, Ø ${komma(sn.monat)} pro Monat.`;
        $("#p-monate").innerHTML = monatsDiagramm(st.proMonat);
        $("#p-wochentage").innerHTML = wochentagDiagramm(st.proWochentag);
        $("#p-liste").innerHTML = `<ul class="eintraege">${eintragsListe(L.imJahr(echte, S.jahr), false, "crew:" + uid, uid)}</ul>`;
      } else if (laedt) {
        $("#p-zahl").hidden = true;
        hinweis.textContent = `📖 ${S.jahr} ist abgeschlossen – wird geladen …`;
        $("#p-monate").innerHTML = ""; $("#p-wochentage").innerHTML = ""; $("#p-liste").innerHTML = "";
      } else {
        const form = (p.jahre || {})[String(S.jahr)] || { m: new Array(12).fill(0), w: new Array(7).fill(0) };
        $("#p-zahl").hidden = false;
        $("#p-zahl").innerHTML = jahresZahlHtml(S.jahr, null);
        hinweis.textContent = S.jahr >= jetzt
          ? `🔒 ${S.jahr} läuft noch – du siehst nur die Form. Am 1. Januar ${S.jahr + 1} wird alles für die Crew offen.`
          : "🔒 Die Liste konnte nicht geladen werden – du siehst nur die Form.";
        $("#p-monate").innerHTML = monatsDiagramm(form.m, true);
        $("#p-wochentage").innerHTML = wochentagDiagramm(form.w, true);
        $("#p-liste").innerHTML = `<div class="nebel-liste">${Array.from({ length: 6 }, (_, i) => `<div class="nebel-zeile" style="--b:${40 + ((i * 37) % 50)}%"></div>`).join("")}<span>🙈 streng geheim</span></div>`;
      }
      const er = new Set(p.erfolge || []);
      $("#p-erfolge").innerHTML = L.ERFOLGE.filter((e) => er.has(e.id)).map((e) => `<div class="erfolg an"><span class="erfolg-emoji">${e.emoji}</span><b>${esc(e.titel)}</b></div>`).join("")
        || `<p class="leise">Noch keine Erfolge.</p>`;
      const pu = urkundenVon(uid);
      $("#p-urk-titel").textContent = pu.length ? `Urkunden (${pu.length})` : "Urkunden";
      $("#p-urkunden").innerHTML = urkundenGruppiert(pu, "crew:" + uid, "📜 Noch keine Urkunde.");
      urkundenKlickbar($("#p-urkunden"));
      return;
    }
    const k = $("#karten");
    const ms = mitglieder();
    if (!ms.length) { k.innerHTML = `<p class="leer">Noch niemand in der Crew.</p>`; return; }
    k.innerHTML = ms.map((m, i) => {
      const p = S.profile.get(m.uid);
      const ich = m.uid === S.user.uid;
      const form = p && p.jahre && p.jahre[jahrJetzt];
      const eigene = ich ? L.statistik(S.meine, Number(jahrJetzt), heute()).proMonat : null;
      const r = rangVon(m.uid);
      const er = (p && p.erfolge) || [];
      const urk = urkundenVon(m.uid).length;
      return `<button class="person" data-uid="${m.uid}" style="--i:${i}">
        <div class="person-kopf"><span class="avatar">${emojiVon(m.uid)}</span>
          <div class="person-name"><strong>${esc(m.name)}${m.uid === S.user.uid ? " <span class='leise'>(du)</span>" : ""}</strong>
          <span class="leise">${r ? `${medaille(r.platz)} im ${L.MONATE[Number(r.periode.slice(5)) - 1]}` : "noch kein Ranking"}${urk ? ` · 📜 ${urk}` : ""}</span></div>
          <span class="schloss">${ich ? "🔓" : "🔒"}</span></div>
        ${ich ? monatsDiagramm(eigene) : form ? monatsDiagramm(form.m, true) : `<div class="leer klein">Noch keine Daten</div>`}
        <div class="mini-erfolge">${L.ERFOLGE.filter((e) => er.includes(e.id)).map((e) => `<span title="${esc(e.titel)}">${e.emoji}</span>`).join("")}</div>
      </button>`;
    }).join("");
    $$(".person", k).forEach((b) => (b.onclick = () => { S.detailUid = b.dataset.uid; S.jahr = new Date().getFullYear(); tabZeichnen(); }));
  },
};

/* ---------- Ranking & Urkunden ---------- */

function urkundeKarte(u, i = 0, vorschau = false) {
  const d = L.URKUNDEN[u.id];
  if (!d) return "";
  return `<button class="urkunde-mini ${vorschau === true ? "vorschau" : ""}" data-u="${esc(JSON.stringify(u))}" ${vorschau === true ? 'data-vorschau="1"' : ""} style="--i:${i}">
    <span class="um-emoji">${d.emoji}</span><b>${esc(L.urkundeTitel(u))}</b>
    <span class="um-text">${esc(d.text)}</span>
    <span>${esc(L.periodeName(u))}</span><span class="um-namen">${u.uids.map((x) => esc(emojiVon(x) + " " + nameVon(x))).join(", ")}</span></button>`;
}

/** Urkunden gruppiert und aufklappbar – nach Zeitraum (neuester offen) oder nach Urkunde */
function urkundenGruppiert(urk, bereich, leerText) {
  if (!urk.length) return `<div class="leer">${leerText}</div>`;
  const nachArt = S.urkSort === "art";
  const gruppen = new Map();
  const sortiert = [...urk].sort((a, b) => (a.periode < b.periode ? 1 : a.periode > b.periode ? -1 : 0));
  for (const u of sortiert) {
    const k = nachArt ? u.id : (u.art === "jahr" ? `${u.periode}-99` : u.periode);   // Jahres-Urkunden vor dem Dezember
    if (!gruppen.has(k)) gruppen.set(k, []);
    gruppen.get(k).push(u);
  }
  let schluessel = [...gruppen.keys()];
  schluessel = nachArt ? Object.keys(L.URKUNDEN).filter((id) => gruppen.has(id)) : schluessel.sort().reverse();
  return schluessel.map((k, i) => {
    const liste = gruppen.get(k);
    const titel = nachArt ? `${L.URKUNDEN[k].emoji} ${L.URKUNDEN[k].titel}` : liste[0].art === "jahr" ? `🏆 Jahr ${liste[0].periode}` : L.monatName(k);
    const id = `urk:${bereich}:${S.urkSort}:${k}`;
    const offen = klappStand.has(id) ? klappStand.get(id) : i === 0;
    return `<details class="urk-gruppe" data-klapp="${esc(id)}" ${offen ? "open" : ""}>
      <summary><span class="monat-name">${esc(titel)}</span><span class="monat-anzahl">${liste.length}</span><span class="pfeil" aria-hidden="true">›</span></summary>
      <div class="urkunden-gitter">${liste.map(urkundeKarte).join("")}</div></details>`;
  }).join("");
}
const urkSortWahl = () => `<select class="urk-sort" aria-label="Urkunden sortieren"><option value="zeit" ${S.urkSort !== "art" ? "selected" : ""}>nach Monat</option><option value="art" ${S.urkSort === "art" ? "selected" : ""}>nach Urkunde</option></select>`;
document.addEventListener("change", (e) => {
  if (!e.target.classList || !e.target.classList.contains("urk-sort")) return;
  S.urkSort = e.target.value;
  ANSICHTEN[S.tab].fuellen();
});

function urkundenKlickbar(root) {
  $$(".urkunde-mini", root).forEach((b) => (b.onclick = () => urkundeZeigen(JSON.parse(b.dataset.u), !!b.dataset.vorschau)));
}

function urkundeZeigen(u, vorschau = false) {
  const d = L.URKUNDEN[u.id];
  const namen = u.uids.map((x) => nameVon(x));
  if (vorschau) {
    dialog(`<div class="urkunde vorschau-gross">
      <div class="u-kopf">VORSCHAU</div>
      <div class="u-emoji">${d.emoji}</div>
      <div class="u-titel">${esc(L.urkundeTitel(u))}</div>
      <div class="u-klein">liegt gerade vorne</div>
      <div class="u-name">${namen.map(esc).join(" & ")}</div>
      <div class="u-text">${esc(d.text)}<br>Zwischenstand ${esc(L.periodeName(u))} – noch nicht verliehen</div>
    </div>`, "dialog-urkunde");
    return;
  }
  const { el } = dialog(`<div class="urkunde">
      <div class="u-glanz"></div>
      <div class="u-kopf">URKUNDE</div>
      <div class="u-emoji">${d.emoji}</div>
      <div class="u-titel">${esc(L.urkundeTitel(u))}</div>
      <div class="u-klein">verliehen an</div>
      <div class="u-name">${namen.map(esc).join(" & ")}</div>
      <div class="u-text">${esc(d.text)}<br>im ${esc(L.periodeName(u))}</div>
      <div class="u-fuss"><span class="u-siegel">P</span><span>Promillo · offiziell beglaubigt 🍻</span></div>
    </div>
    <button class="knopf breit" id="b-urk-bild">📤 Als Bild teilen</button>`, "dialog-urkunde");
  konfetti([d.emoji, "✨", "🎉", "🏆"], 30);
  $("#b-urk-bild", el).onclick = () => urkundeAlsBild(u, namen);
}

/** ℹ️-Knopf: öffnet die Erklärung zu Erfolgen, Urkunden oder beidem */
const infoKnopf = (art, text = "") => `<button type="button" class="info-knopf" data-info="${art}" aria-label="Erklärung anzeigen">ℹ️${text ? ` <span>${text}</span>` : ""}</button>`;
document.addEventListener("click", (e) => {
  const b = e.target.closest && e.target.closest(".info-knopf");
  if (!b) return;
  e.preventDefault(); e.stopPropagation();   // nicht gleichzeitig auf-/zuklappen oder die Person öffnen
  erklaerung(b.dataset.info);
}, true);

function erklaerung(art = "beides") {
  const liste = (eintraege) => `<ul class="erklaerung">${eintraege.map((d) => `<li><span class="um-emoji">${d.emoji}</span><div><b>${esc(d.titel)}</b><span>${esc(d.text)}</span></div></li>`).join("")}</ul>`;
  const erfolge = `<h2>Erfolge 🏅</h2>
    <p class="leise">Persönliche Abzeichen – jede/r kann sie sammeln, unabhängig von den anderen. Einmal erreicht, bleiben sie – außer man trägt nachträglich Tage in eine Pause ein.</p>
    ${liste(L.ERFOLGE)}
    <p class="leise klein-text">Pausen zählen erst, wenn der Tag vorbei ist (heute kann ja noch was kommen). „Saubere Woche“ heißt eine ganze Kalenderwoche Montag bis Sonntag, „Sofa-Wochenende“ Freitag bis Sonntag. Die anderen sehen deine Erfolge, aber keine Zahlen.</p>`;
  const urkunden = `<h2>Urkunden 📜</h2>
    <p class="leise">Werden automatisch nach jedem abgeschlossenen Monat und Jahr an die Besten der Crew verliehen – mit Namen, aber ohne Zahlen.</p>
    ${liste(Object.values(L.URKUNDEN))}
    <p class="leise klein-text">Spielregeln: Es müssen mindestens zwei Leute mitmachen und nicht alle gleich sein. Durchstarter/in und Absturz brauchen mindestens 2 Tage Unterschied zum Vormonat, das Uhrwerk höchstens 1 Tag. Ausreden-Künstler/in ab 3 verschiedenen Anlässen. Der Ehrlichkeits-Award zählt nur Tage, die noch am selben Tag eingetragen wurden. „Wer liegt gerade vorne?“ im Ranking ist nur ein Zwischenstand.</p>`;
  dialog(art === "erfolge" ? erfolge : art === "urkunden" ? urkunden : erfolge + '<hr class="trennlinie">' + urkunden, "dialog-erklaerung");
}

async function urkundeAlsBild(u, namen) {
  const d = L.URKUNDEN[u.id];
  const c = document.createElement("canvas");
  c.width = 1080; c.height = 1350;
  const g = c.getContext("2d");
  const verlauf = g.createLinearGradient(0, 0, 1080, 1350);
  verlauf.addColorStop(0, "#fff8e6"); verlauf.addColorStop(1, "#f6e2b3");
  g.fillStyle = verlauf; g.fillRect(0, 0, 1080, 1350);
  g.strokeStyle = "#c8961e"; g.lineWidth = 18; g.strokeRect(40, 40, 1000, 1270);
  g.lineWidth = 4; g.strokeRect(78, 78, 924, 1194);
  g.textAlign = "center"; g.fillStyle = "#5a3d0a";
  g.font = "800 92px Georgia, serif"; g.fillText("URKUNDE", 540, 230);
  g.font = "220px serif"; g.fillText(d.emoji, 540, 520);
  g.font = "700 64px Georgia, serif"; g.fillText(L.urkundeTitel(u), 540, 660);
  g.font = "italic 40px Georgia, serif"; g.fillText("verliehen an", 540, 750);
  g.font = "800 84px Georgia, serif";
  const name = namen.join(" & ");
  g.fillText(name.length > 22 ? name.slice(0, 21) + "…" : name, 540, 860);
  g.font = "40px Georgia, serif"; g.fillText(d.text, 540, 960); g.fillText("im " + L.periodeName(u), 540, 1015);
  g.fillStyle = "#c8961e"; g.beginPath(); g.arc(540, 1150, 70, 0, Math.PI * 2); g.fill();
  g.fillStyle = "#fff8e6"; g.font = "800 70px Georgia, serif"; g.fillText("P", 540, 1175);
  g.fillStyle = "#5a3d0a"; g.font = "30px Georgia, serif"; g.fillText("Promillo · offiziell beglaubigt", 540, 1262);
  const blob = await new Promise((r) => c.toBlob(r, "image/png"));
  const datei = new File([blob], `Urkunde_${u.id}_${u.periode}.png`, { type: "image/png" });
  if (navigator.canShare && navigator.canShare({ files: [datei] })) {
    try { await navigator.share({ files: [datei], title: L.urkundeTitel(u) }); return; } catch (e) { if (e.name === "AbortError") return; }
  }
  herunterladen(blob, datei.name);
}

ANSICHTEN.ranking = {
  aufbauen() {
    inhalt.innerHTML = `
      <section class="seiten-titel"><h1>Ranking</h1><p class="leise">Nur Plätze, keine Zahlen. Wer ist das Kamel? 🐪</p></section>
      <section class="karte">
        <div class="segmente" id="seg-zeit">
          <button data-z="monat">Monat</button><button data-z="vormonat">Vormonat</button><button data-z="jahr">Jahr</button><button data-z="vorjahr">Vorjahr</button>
        </div>
        <div class="segmente klein" id="seg-richtung">
          <button data-r="wenig">🐪 Wenigste Tage</button><button data-r="viel">👑 Meiste Tage</button>
        </div>
        <div id="podest"></div>
        <ol class="rangliste" id="rangliste"></ol>
        <p class="leise mitte-text" id="rang-stand"></p>
      </section>
      <section class="karte" id="vorschau-karte" hidden>
        <div class="zeile"><h2>🔮 Wer liegt gerade vorne?</h2>${infoKnopf("urkunden")}</div>
        <p class="leise" id="vorschau-text"></p>
        <div class="urkunden-gitter" id="vorschau"></div>
      </section>
      <section class="karte">
        <div class="zeile"><h2>Urkunden 📜 ${infoKnopf("urkunden")}</h2>
          <div class="segmente mini" id="seg-urk"><button data-f="alle">Alle</button><button data-f="meine">Meine</button></div></div>
        <div class="zeile urk-werkzeug"><span class="leise" id="urk-anzahl"></span>${urkSortWahl()}</div>
        <div class="urk-gruppen" id="urkunden"></div>
        <button class="knopf zweit breit abstand-oben" id="b-urk-info">ℹ️ Was bedeuten die Urkunden?</button>
      </section>`;
    const setz = (id, attr, key) => $$(`#${id} button`).forEach((b) => (b.onclick = () => { S[key] = b.dataset[attr]; inhalt.classList.remove("ruhig"); this.fuellen(true); }));
    setz("seg-zeit", "z", "rangZeitraum");
    setz("seg-richtung", "r", "rangRichtung");
    setz("seg-urk", "f", "urkundenFilter");
    $("#b-urk-info").onclick = () => erklaerung("urkunden");
  },

  fuellen(animieren) {
    $$("#seg-zeit button").forEach((b) => b.classList.toggle("aktiv", b.dataset.z === S.rangZeitraum));
    $$("#seg-richtung button").forEach((b) => b.classList.toggle("aktiv", b.dataset.r === S.rangRichtung));
    $$("#seg-urk button").forEach((b) => b.classList.toggle("aktiv", b.dataset.f === S.urkundenFilter));
    const a = S.auswertung;
    const r = a && a.ranglisten && a.ranglisten[S.rangZeitraum];
    if (!r || !r.plaetze.length) {
      $("#podest").innerHTML = r ? `<div class="leer">🏁 Für ${/jahr/.test(S.rangZeitraum) ? r.periode : L.monatName(r.periode)} gibt es kein Ranking – da hat noch niemand mitgemacht.</div>`
        : `<div class="leer">🏁 Noch kein Ranking. ${istAdmin() ? "Es wird gleich berechnet." : "Der Admin muss die App einmal öffnen."}</div>`;
      $("#rangliste").innerHTML = ""; $("#rang-stand").textContent = "";
    } else {
      const max = Math.max(...r.plaetze.map((p) => p.platz));
      const plaetze = r.plaetze.map((p) => ({ uid: p.uid, platz: S.rangRichtung === "wenig" ? p.platz : max + 1 - p.platz }))
        .sort((x, y) => x.platz - y.platz || nameVon(x.uid).localeCompare(nameVon(y.uid), "de"));
      // Trend gegenüber Vormonat (nur bei „Dieser Monat“)
      const vm = S.rangZeitraum === "monat" && a.ranglisten.vormonat;
      const trend = (uid, platz) => {
        if (!vm) return "";
        const alt = vm.plaetze.find((x) => x.uid === uid);
        if (!alt) return "";
        const vmax = Math.max(...vm.plaetze.map((x) => x.platz));
        const altPlatz = S.rangRichtung === "wenig" ? alt.platz : vmax + 1 - alt.platz;
        return altPlatz > platz ? '<span class="trend hoch">▲</span>' : altPlatz < platz ? '<span class="trend runter">▼</span>' : "";
      };
      const stufen = [1, 2, 3].map((pl) => plaetze.filter((p) => p.platz === pl));
      const reihenfolge = [1, 0, 2];   // 2. links, 1. Mitte, 3. rechts
      $("#podest").innerHTML = `<div class="podest ${animieren ? "animiert" : ""}">${reihenfolge.map((i) => `
        <div class="stufe s${i + 1}">
          <div class="stufe-leute">${stufen[i].map((p) => `<div class="stufe-person ${p.uid === S.user.uid ? "ich" : ""}"><span class="avatar">${emojiVon(p.uid)}</span><span>${esc(nameVon(p.uid))} ${trend(p.uid, p.platz)}</span></div>`).join("")}</div>
          <div class="stufe-block"><span>${["🥇", "🥈", "🥉"][i]}</span></div>
        </div>`).join("")}</div>`;
      $("#rangliste").innerHTML = plaetze.filter((p) => p.platz > 3).map((p) => `<li class="${p.uid === S.user.uid ? "ich" : ""}">
          <span class="rang-platz">${p.platz}.</span><span class="avatar klein">${emojiVon(p.uid)}</span><span class="rang-name">${esc(nameVon(p.uid))}</span>${trend(p.uid, p.platz)}</li>`).join("");
      const titel = /jahr/.test(S.rangZeitraum) ? r.periode : L.monatName(r.periode);
      const zeit = a.aktualisiert && a.aktualisiert.toDate ? a.aktualisiert.toDate() : null;
      $("#rang-stand").textContent = `${titel} · Stand ${zeit ? zeit.toLocaleString("de-DE", { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" }) : "–"}`;
    }
    let urk = (a && a.urkunden) || [];
    if (S.urkundenFilter === "meine") urk = urk.filter((u) => u.uids.includes(S.user.uid));
    $("#urk-anzahl").textContent = urk.length ? `${urk.length} Urkunden` : "";
    $("#urkunden").innerHTML = urkundenGruppiert(urk, "rang:" + S.urkundenFilter,
      `📜 ${S.urkundenFilter === "meine" ? "Du hast noch keine Urkunde." : "Urkunden gibt's nach jedem abgeschlossenen Monat."}`);
    urkundenKlickbar($("#urkunden"));
    const vs = (a && a.vorschau) || [];
    $("#vorschau-karte").hidden = !vs.length;
    if (vs.length) {
      const m = L.monatName(vs[0].periode);
      $("#vorschau-text").textContent = `Zwischenstand für ${m} – verliehen wird erst, wenn der Monat vorbei ist. Bis dahin kann sich noch alles drehen!`;
      $("#vorschau").innerHTML = vs.map((u, i) => urkundeKarte(u, i, true)).join("");
      urkundenKlickbar($("#vorschau"));
    }
  },
};

/* ---------- Excel: Import (alle), Export (nur Admin) ---------- */

let xlsxModul;
async function xlsx() {
  if (!xlsxModul) xlsxModul = await import(XLSX_URL);
  return xlsxModul;
}

function herunterladen(blob, name) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob); a.download = name;
  document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 10000);
}

async function dateiAusgeben(daten, name, typ) {
  const blob = new Blob([daten], { type: typ });
  const datei = new File([blob], name, { type: typ });
  if (matchMedia("(pointer: coarse)").matches && navigator.canShare && navigator.canShare({ files: [datei] })) {
    try { await navigator.share({ files: [datei], title: name }); return; } catch (e) { if (e.name === "AbortError") return; }
  }
  herunterladen(blob, name);
}

let vorlageCache;
/** Zusatzblätter für den Export: Getränke, Urkunden, Fotos. personen: [{ uid, name, eintraege }], jahr: nur dieses Jahr (oder null) */
async function exportZusatz(personen, jahr) {
  const mehrere = personen.length > 1;
  const imZeitraum = (e) => jahr == null || L.jahrVon(e.datum) === jahr;
  const tage = personen.flatMap((p) => p.eintraege.filter(imZeitraum).map((e) => ({ ...e, wer: p.name, uid: p.uid })))
    .sort((a, b) => (a.datum < b.datum ? -1 : a.datum > b.datum ? 1 : a.wer.localeCompare(b.wer, "de")));
  const zusatz = [];

  // Getränke: alle Tage mit Menge oder Foto, unten die Summen
  const mitExtra = tage.filter((e) => e.menge || e.bild);
  if (mitExtra.length) {
    const vorn = mehrere ? ["Person"] : [];
    const kopf = [...vorn, "Datum", "Wochentag", "Anlass", ...GETRAENKE.map((g) => g.name), "Gesamt", "Foto"];
    const ersteG = vorn.length + 3;
    const zeilen = mitExtra.map((e, i) => {
      const r = i + 2;
      const gesamt = GETRAENKE.reduce((n, g) => n + ((e.menge && e.menge[g.id]) || 0), 0);
      return [...(mehrere ? [e.wer] : []), { datum: e.datum }, L.wochentag(e.datum), e.anlass,
        ...GETRAENKE.map((g) => (e.menge && e.menge[g.id]) || ""),
        { formel: `SUM(${xlSpalte(ersteG)}${r}:${xlSpalte(ersteG + GETRAENKE.length - 1)}${r})`, wert: gesamt }, e.bild ? "📷 ja" : ""];
    });
    const ende = mitExtra.length + 1;
    zeilen.push([...(mehrere ? [""] : []), "", "", { text: "Summe", stil: 2 },
      ...GETRAENKE.map((g, k) => ({ formel: `SUM(${xlSpalte(ersteG + k)}2:${xlSpalte(ersteG + k)}${ende})`, wert: mitExtra.reduce((n, e) => n + ((e.menge && e.menge[g.id]) || 0), 0), stil: 2 })),
      { formel: `SUM(${xlSpalte(ersteG + GETRAENKE.length)}2:${xlSpalte(ersteG + GETRAENKE.length)}${ende})`, wert: 0, stil: 2 }, ""]);
    zusatz.push({ name: "Getränke", art: "tabelle", kopf, zeilen, breiten: [...(mehrere ? [16] : []), 12.5, 12, 40, ...GETRAENKE.map(() => 10), 9, 8] });
  }

  // Urkunden
  const uids = new Set(personen.map((p) => p.uid));
  const urk = ((S.auswertung && S.auswertung.urkunden) || [])
    .filter((u) => u.uids.some((x) => uids.has(x)) && (jahr == null || String(u.periode).startsWith(String(jahr))))
    .sort((a, b) => (a.periode < b.periode ? 1 : a.periode > b.periode ? -1 : 0));
  if (urk.length) {
    zusatz.push({ name: "Urkunden", art: "tabelle", kopf: ["Zeitraum", "Urkunde", "Für", "Wofür"], breiten: [18, 30, 30, 50],
      zeilen: urk.map((u) => { const d = L.URKUNDEN[u.id] || {}; return [L.periodeName(u), `${d.emoji || ""} ${L.urkundeTitel(u)}`, u.uids.map(nameVon).join(", "), d.text || ""]; }) });
  }

  // Fotos (werden jetzt erst geladen)
  const mitBild = tage.filter((e) => e.bild);
  if (mitBild.length) {
    toast(`${mitBild.length} Fotos werden geladen …`);
    const fotos = [];
    for (const e of mitBild) {
      try {
        const d = await F.getDoc(F.doc(db, "users", e.uid, "bilder", e.datum));
        const daten = d.exists() && d.data().bild;
        if (!daten || !daten.startsWith("data:image/jpeg;base64,")) continue;
        const bin = atob(daten.slice(23)), jpeg = new Uint8Array(bin.length);
        for (let i = 0; i < bin.length; i++) jpeg[i] = bin.charCodeAt(i);
        fotos.push({ datum: e.datum, text: (mehrere ? e.wer + ": " : "") + e.anlass, jpeg });
      } catch { /* einzelnes Foto fehlt – weiter */ }
    }
    if (fotos.length) zusatz.push({ name: "Fotos", art: "fotos", fotos });
  }
  return zusatz;
}
const xlSpalte = (i) => { let t = ""; i++; while (i) { const m = (i - 1) % 26; t = String.fromCharCode(65 + m) + t; i = Math.floor((i - 1) / 26); } return t; };

async function exportieren(blaetter, dateiname, personen = [], jahr = null) {
  if (!istAdmin()) return;
  try {
    if (!vorlageCache) {
      const r = await fetch("vorlage/alkoholreiche_Tage.xlsx");
      if (!r.ok) throw new Error("Vorlage nicht gefunden");
      vorlageCache = new Uint8Array(await r.arrayBuffer());
    }
    const zusatz = personen.length ? await exportZusatz(personen, jahr) : [];
    const daten = window.ExcelVorlage.erzeugen(vorlageCache, blaetter, window.fflate, new Date(), zusatz);
    await dateiAusgeben(daten, dateiname, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet");
    toast("Excel-Datei erstellt 📊");
  } catch (e) { toast("Export fehlgeschlagen: " + e.message, true); }
}
const dateiTeil = (s) => String(s).replace(/[^\wäöüÄÖÜß-]+/g, "_");

/** Einträge einer Person (eigene oder – als Admin – die eines Mitglieds) */
const eintraegeVon = (uid) => (uid === S.user.uid ? S.meine : S.alle.get(uid) || []);

async function importieren(datei, uid) {
  const fuerMich = uid === S.user.uid;
  if (!fuerMich && !istAdmin()) return;
  let X;
  try { X = await xlsx(); } catch { return toast("Excel-Funktion konnte nicht geladen werden (Internet?).", true); }
  let blaetter = [], date1904 = false;
  try {
    const wb = X.read(await datei.arrayBuffer(), { type: "array" });
    date1904 = !!(wb.Workbook && wb.Workbook.WBProps && wb.Workbook.WBProps.date1904);
    blaetter = wb.SheetNames.map((n) => ({ name: n, zeilen: X.utils.sheet_to_json(wb.Sheets[n], { header: 1, raw: true, defval: null }) }));
  } catch { return toast("Die Datei konnte nicht gelesen werden.", true); }
  const { eintraege, korrigiert, proJahr } = L.importBlaetter(blaetter, { date1904 });
  const ohne = eintraege.filter((e) => !e.anlass);
  for (const e of ohne) { e.anlass = "nicht angegeben"; e.ohneAnlass = true; }
  if (!eintraege.length) return toast("Keine Tage gefunden. Erwartet: Datum in Spalte A, Anlass in Spalte C.", true);
  const vorhanden = new Set(eintraegeVon(uid).map((e) => e.datum));
  const doppelt = eintraege.filter((e) => vorhanden.has(e.datum)).length;
  const jahre = Object.keys(proJahr).sort().map((j) => `  ${j}: ${proJahr[j]} Tage`).join("\n");
  if (!confirm(`${eintraege.length} Tage in ${fuerMich ? "deine Liste" : `die Liste von ${nameVon(uid)}`} übernehmen?\n\n${jahre}` +
    (korrigiert ? `\n\n${korrigiert} Tage hatten in Excel ein anderes Jahr gespeichert als ihr Blatt (z. B. „6.1.“ ohne Jahreszahl getippt) – sie kommen ins Jahr des Blatts.` : "") +
    (doppelt ? `\n${doppelt} davon sind schon eingetragen und bekommen den Anlass aus der Datei.` : "") +
    (ohne.length ? `\n${ohne.length} Tage haben keinen Anlass – dort steht dann „nicht angegeben“.` : ""))) return;
  try {
    for (let i = 0; i < eintraege.length; i += 400) {
      const batch = F.writeBatch(db);
      for (const e of eintraege.slice(i, i + 400)) {
        const ref = F.doc(db, "users", uid, "eintraege", e.datum);
        if (vorhanden.has(e.datum) && e.ohneAnlass) continue;
        if (vorhanden.has(e.datum)) batch.update(ref, { anlass: e.anlass, geaendert: F.serverTimestamp() });
        else batch.set(ref, { datum: e.datum, anlass: e.anlass, geaendert: F.serverTimestamp(), erstellt: F.serverTimestamp() });
      }
      await batch.commit();
    }
    toast(`${eintraege.length} Tage importiert 📥`); konfetti(["📥", "📊", "✨"], 18);
  } catch (e) { toast(fehlerText(e), true); }
}

/** Alle Tage eines Jahres löschen (z. B. nach einem verunglückten Import) – mit Sicherheitsabfrage */
async function jahrLoeschen(uid, jahr) {
  const fuerMich = uid === S.user.uid;
  if (!fuerMich && !istAdmin()) return;
  const tage = L.imJahr(eintraegeVon(uid), Number(jahr));
  if (!tage.length) return toast(`Keine Tage in ${jahr}.`);
  const antwort = prompt(`Wirklich alle ${tage.length} Tage aus ${jahr} ${fuerMich ? "aus deiner Liste" : `von ${nameVon(uid)}`} löschen?\n` +
    `Das lässt sich nicht rückgängig machen. Zur Bestätigung die Jahreszahl ${jahr} eintippen:`);
  if (antwort == null) return;
  if (antwort.trim() !== String(jahr)) return toast("Nicht gelöscht – die Jahreszahl stimmte nicht.", true);
  try {
    for (let i = 0; i < tage.length; i += 200) {
      const batch = F.writeBatch(db);
      for (const e of tage.slice(i, i + 200)) {
        batch.delete(F.doc(db, "users", uid, "eintraege", e.datum));
        if (e.bild) batch.delete(F.doc(db, "users", uid, "bilder", e.datum));
      }
      await batch.commit();
    }
    toast(`${tage.length} Tage aus ${jahr} gelöscht 🗑️`);
  } catch (e) { toast(fehlerText(e), true); }
}

/* ---------- Chat ---------- */

let chatVorlage = "";
ANSICHTEN.chat = {
  aufbauen() {
    inhalt.innerHTML = `<section class="chat">
        <ul class="nachrichten" id="nachrichten"></ul>
        <div class="schnell" id="schnell">${["🍻", "😂", "🥴", "💧", "🙈", "🎉"].map((e) => `<button type="button">${e}</button>`).join("")}</div>
        <form id="f-chat" class="chat-eingabe">
          <input name="text" maxlength="1000" placeholder="Nachricht an die Crew …" autocomplete="off" required>
          <button class="knopf" type="submit" aria-label="Senden">➤</button>
        </form>
      </section>`;
    const f = $("#f-chat");
    const senden = (text) => F.addDoc(F.collection(db, "nachrichten"), { von: S.user.uid, name: (S.ich.name || "?").slice(0, 40), text, zeit: F.serverTimestamp() })
      .catch((err) => toast(fehlerText(err), true));
    if (chatVorlage) { f.text.value = chatVorlage; chatVorlage = ""; setTimeout(() => f.text.focus(), 50); }
    f.onsubmit = (e) => {
      e.preventDefault();
      const text = f.text.value.trim();
      if (!text) return;
      senden(text);
      f.text.value = "";
    };
    $$("#schnell button").forEach((b) => (b.onclick = () => { senden(b.textContent); const r = b.getBoundingClientRect(); konfetti([b.textContent], 10, { x: r.left + r.width / 2, y: r.top }); }));
  },

  fuellen() {
    const ul = $("#nachrichten");
    const unten = ul.scrollHeight - ul.scrollTop - ul.clientHeight < 80 || !ul.dataset.gefuellt;
    if (!S.nachrichten.length) ul.innerHTML = `<li class="leer">Noch keine Nachrichten. Sag doch mal Prost! 🍻</li>`;
    else {
      let tag = "";
      ul.innerHTML = S.nachrichten.map((n) => {
        const d = n.zeit ? n.zeit.toDate() : new Date();
        const t = L.isoDatum(d);
        const kopf = t !== tag ? `<li class="tagkopf">${t === heute() ? "Heute" : L.deDatum(t)}</li>` : "";
        tag = t;
        const ich = n.von === S.user.uid;
        const nurEmoji = /^\p{Extended_Pictographic}(\u200d?\p{Extended_Pictographic}|\ufe0f)*$/u.test(n.text);
        return `${kopf}<li class="nachricht ${ich ? "ich" : ""} ${nurEmoji ? "nur-emoji" : ""}" data-id="${n.id}">
          ${ich ? "" : `<span class="avatar klein">${emojiVon(n.von)}</span>`}
          <div class="blase">
            ${ich ? "" : `<span class="von">${esc(nameVon(n.von) !== "Unbekannt" ? nameVon(n.von) : n.name)}</span>`}
            <span class="text">${esc(n.text)}</span>
            <span class="zeit">${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}${ich || istAdmin() ? ' <button class="mini" data-loeschen aria-label="Nachricht löschen">✕</button>' : ""}</span>
          </div>
        </li>`;
      }).join("");
    }
    ul.dataset.gefuellt = "1";
    if (unten) ul.scrollTop = ul.scrollHeight;
    $$("button[data-loeschen]", ul).forEach((b) => (b.onclick = () => {
      if (!confirm("Nachricht löschen?")) return;
      F.deleteDoc(F.doc(db, "nachrichten", b.closest("li").dataset.id)).catch((err) => toast(fehlerText(err), true));
    }));
    const letzte = S.nachrichten[S.nachrichten.length - 1];
    if (letzte && letzte.zeit) localStorage.setItem("chatGelesen", String(Math.max(Date.now(), letzte.zeit.toMillis())));
    const cp = $("#chat-punkt"); if (cp) cp.hidden = true;
  },
};

/* ---------- Admin ---------- */

ANSICHTEN.admin = {
  aufbauen() {
    inhalt.innerHTML = `
      <section class="seiten-titel"><h1>Admin 👑</h1><p class="leise">Nur du siehst diesen Bereich.</p></section>
      <section class="karte"><h2>Anfragen</h2><ul class="personen" id="a-anfragen"></ul></section>
      <section class="karte"><h2>Mitglieder</h2><ul class="personen" id="a-mitglieder"></ul></section>
      <section class="karte"><h2>Gesperrt</h2><ul class="personen" id="a-gesperrt"></ul>
        <p class="leise">Gesperrte sehen nichts mehr, ihre Einträge bleiben erhalten. „Entfernen“ löscht die Person samt Einträgen.</p></section>
      <section class="karte">
        <h2>📊 Excel-Export</h2>
        <p class="leise">Genau im Aufbau deiner Vorlage „alkoholreiche Tage“ – mit Formatierung, Formeln und Diagramm.</p>
        <div class="export-reihe">
          <select id="ex-person" aria-label="Person"></select>
          <button class="knopf" id="b-ex-person">Exportieren</button>
        </div>
        <p class="leise klein-text">Eine Person: ein Blatt pro Jahr.</p>
        <div class="export-reihe">
          <select id="ex-jahr" aria-label="Jahr"></select>
          <button class="knopf zweit" id="b-ex-alle">Alle exportieren</button>
        </div>
        <p class="leise klein-text">Alle: ein Blatt pro Person für das gewählte Jahr.</p>
      </section>
      <section class="karte">
        <h2>📥 Excel-Import für Mitglieder</h2>
        <p class="leise">Spielt eine Excel-Liste in die Liste der gewählten Person ein – wie der Import unter „Ich“.</p>
        <div class="export-reihe">
          <select id="im-person" aria-label="Person"></select>
          <label class="knopf">Excel wählen<input type="file" id="im-datei" accept=".xlsx,.xls,.xlsm,.csv" hidden></label>
        </div>
        <div class="export-reihe abstand-oben">
          <select id="im-jahr" aria-label="Jahr"></select>
          <button class="knopf gefahr klein" id="b-im-loeschen">Jahr löschen</button>
        </div>
        <p class="leise klein-text">Ging ein Import daneben: alle Tage der Person aus dem gewählten Jahr löschen und neu importieren.</p>
      </section>
      <section class="karte"><h2>🏆 Ranking & Urkunden</h2>
        <p class="leise">Wird automatisch berechnet, solange du die App offen hast. Die anderen sehen nur Plätze und Urkunden, keine Zahlen.</p>
        <button class="knopf zweit" id="b-auswerten">Jetzt neu berechnen</button></section>
      <section class="karte"><h2>Jemanden einladen</h2>
        <p>Schick den Link zur App. Die Person legt ein Konto an und taucht dann oben bei den Anfragen auf.</p>
        <button class="knopf zweit" id="b-link">🔗 Link kopieren / teilen</button></section>`;
    $("#b-link").onclick = async () => {
      const url = location.origin + location.pathname;
      if (navigator.share) { try { await navigator.share({ title: "Promillo", url }); return; } catch (e) { if (e.name === "AbortError") return; } }
      try { await navigator.clipboard.writeText(url); toast("Link kopiert 🔗"); } catch { prompt("Link:", url); }
    };
    $("#b-auswerten").onclick = async () => { await auswertungRechnen(true); toast("Ranking aktualisiert 🏆"); };
    $("#b-ex-person").onclick = () => {
      const uid = $("#ex-person").value;
      const liste = S.alle.get(uid) || [];
      const js = L.jahre(liste, heute()).sort((a, b) => a - b);
      exportieren(js.map((j) => ({ name: String(j), titel: `alkoholreiche Tage ${j}`, jahr: j, eintraege: liste })),
        `alkoholreiche_Tage_${dateiTeil(nameVon(uid))}.xlsx`, [{ uid, name: nameVon(uid), eintraege: liste }]);
    };
    $("#im-datei").onchange = (e) => { const d = e.target.files[0]; e.target.value = ""; if (d) importieren(d, $("#im-person").value); };
    $("#im-person").onchange = () => this.fuellen();
    $("#b-im-loeschen").onclick = () => { if ($("#im-jahr").value) jahrLoeschen($("#im-person").value, Number($("#im-jahr").value)); };
    $("#b-ex-alle").onclick = () => {
      const j = Number($("#ex-jahr").value);
      exportieren(mitglieder().map((m) => ({ name: m.name, titel: `alkoholreiche Tage ${j} – ${m.name}`, jahr: j, eintraege: S.alle.get(m.uid) || [] })),
        `alkoholreiche_Tage_${j}_alle.xlsx`, mitglieder().map((m) => ({ uid: m.uid, name: m.name, eintraege: S.alle.get(m.uid) || [] })), j);
    };
  },

  fuellen() {
    const alle = [...S.benutzer.entries()].map(([uid, b]) => ({ uid, ...b })).sort((a, b) => a.name.localeCompare(b.name, "de"));
    const zeile = (b, knoepfe) => `<li data-uid="${b.uid}"><span class="avatar klein">${emojiVon(b.uid)}</span><div class="p-info"><strong>${esc(b.name)}</strong>${b.uid === S.adminUid ? ' <span class="abzeichen">Admin</span>' : ""}
        <div class="leise">${esc(b.email || "")}</div></div><div class="knopfgruppe">${knoepfe}</div></li>`;
    const leer = (t) => `<li class="leer">${t}</li>`;
    const anfragen = alle.filter((b) => b.status === "angefragt");
    const mitgl = alle.filter((b) => b.status === "freigegeben" || b.uid === S.adminUid);
    const gesperrt = alle.filter((b) => b.status === "gesperrt" && b.uid !== S.adminUid);
    $("#a-anfragen").innerHTML = anfragen.length ? anfragen.map((b) => zeile(b,
      `<button class="knopf klein" data-status="freigegeben">Freigeben</button><button class="knopf zweit klein" data-status="gesperrt">Ablehnen</button>`)).join("") : leer("Keine offenen Anfragen.");
    const pwKnopf = (b) => (b.email ? `<button class="knopf zweit klein" data-pw="${esc(b.email)}" title="E-Mail zum Zurücksetzen des Passworts senden">🔑 Passwort</button>` : "");
    $("#a-mitglieder").innerHTML = mitgl.map((b) => zeile(b, b.uid === S.adminUid ? "" : pwKnopf(b) + `<button class="knopf zweit klein" data-status="gesperrt">Sperren</button>`)).join("");
    $("#a-gesperrt").innerHTML = gesperrt.length ? gesperrt.map((b) => zeile(b,
      `<button class="knopf klein" data-status="freigegeben">Freigeben</button><button class="knopf gefahr klein" data-entfernen>Entfernen</button>`)).join("") : leer("Niemand gesperrt.");
    $$("button[data-status]", inhalt).forEach((b) => (b.onclick = async () => {
      const uid = b.closest("li").dataset.uid;
      try {
        await F.updateDoc(F.doc(db, "users", uid), { status: b.dataset.status });
        if (b.dataset.status === "freigegeben") { toast("Freigegeben 🎉"); konfetti(["🎉", emojiVon(uid)], 18); } else toast("Gesperrt 🚫");
      } catch (e) { toast(fehlerText(e), true); }
    }));
    $$("button[data-pw]", inhalt).forEach((b) => (b.onclick = async () => {
      const email = b.dataset.pw;
      if (!confirm(`${nameVon(b.closest("li").dataset.uid)} eine E-Mail zum Zurücksetzen des Passworts an ${email} schicken?`)) return;
      try { await F.sendPasswordResetEmail(auth, email); toast("E-Mail zum Zurücksetzen verschickt 🔑"); } catch (e) { toast(fehlerText(e), true); }
    }));
    $$("button[data-entfernen]", inhalt).forEach((b) => (b.onclick = async () => {
      const uid = b.closest("li").dataset.uid;
      if (!confirm(`${nameVon(uid)} und alle Einträge endgültig löschen?`)) return;
      try {
        const snap = await F.getDocs(F.collection(db, "users", uid, "eintraege"));
        for (let i = 0; i < snap.docs.length; i += 400) {
          const batch = F.writeBatch(db);
          snap.docs.slice(i, i + 400).forEach((d) => batch.delete(d.ref));
          await batch.commit();
        }
        await F.deleteDoc(F.doc(db, "profile", uid)).catch(() => {});
        await F.deleteDoc(F.doc(db, "users", uid));
        toast("Entfernt");
      } catch (e) { toast(fehlerText(e), true); }
    }));
    // Export-Auswahl (Auswahl bleibt bei Live-Änderungen erhalten)
    const sp = $("#ex-person"), alt = sp.value;
    sp.innerHTML = mitgl.map((m) => `<option value="${m.uid}">${esc(emojiVon(m.uid) + " " + m.name)}</option>`).join("");
    if (alt && mitgl.some((m) => m.uid === alt)) sp.value = alt;
    const ip = $("#im-person"), altIp = ip.value;
    ip.innerHTML = mitgl.map((m) => `<option value="${m.uid}">${esc(emojiVon(m.uid) + " " + m.name)}</option>`).join("");
    if (altIp && mitgl.some((m) => m.uid === altIp)) ip.value = altIp;
    const ij = $("#im-jahr"), altIj = ij.value;
    const ijJahre = L.jahre(eintraegeVon(ip.value), heute()).filter((j) => L.imJahr(eintraegeVon(ip.value), j).length).sort((a, b) => b - a);
    ij.innerHTML = ijJahre.length ? ijJahre.map((j) => `<option>${j}</option>`).join("") : `<option value="">keine Tage</option>`;
    if (altIj && ijJahre.includes(Number(altIj))) ij.value = altIj;
    const sj = $("#ex-jahr"), altJ = sj.value;
    const alleTage = [...S.alle.values()].flat();
    jahrOptionen(sj, alleTage, altJ ? Number(altJ) : new Date().getFullYear());
  },
};

start();
