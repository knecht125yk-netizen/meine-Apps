/* Trinkliste – Oberfläche und Firebase-Anbindung.
 * Daten in Firestore:
 *   config/admin                 { uid, seit }              wer Admin ist
 *   users/{uid}                  { name, email, status }    status: angefragt | freigegeben | gesperrt
 *   users/{uid}/eintraege/{tag}  { datum, anlass }          ein Dokument pro Tag (JJJJ-MM-TT)
 *   nachrichten/{id}             { von, name, text, zeit }  Gruppen-Chat
 */
import { firebaseConfig } from "./firebase-config.js";

const L = window.Logik;
const FB_VERSION = "13.5.1";
const FB_CDN = `https://www.gstatic.com/firebasejs/${FB_VERSION}/`;
const XLSX_URL = "https://cdn.sheetjs.com/xlsx-0.20.3/package/xlsx.mjs";
const EMULATOR = new URLSearchParams(location.search).has("emulator");

const $ = (sel, el = document) => el.querySelector(sel);
const $$ = (sel, el = document) => [...el.querySelectorAll(sel)];
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const heute = () => L.isoDatum(new Date());
const inhalt = $("#inhalt");

let F, auth, db;            // Firebase-Module und Instanzen
const S = {
  user: null, ich: null, ichGeladen: false, adminUid: undefined,
  benutzer: new Map(),       // uid → Benutzerdokument
  eintraege: new Map(),      // uid → [{ datum, anlass }]
  nachrichten: [],
  tab: "liste", jahr: new Date().getFullYear(),
  statUid: null, statJahr: new Date().getFullYear(), detailUid: null,
  registrierName: "", ansicht: "",
};
const abo = { basis: [], mitglied: [], eintraege: new Map() };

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
    "permission-denied": "Keine Berechtigung.",
    "unavailable": "Keine Verbindung zum Server.",
  }[c];
  return t || (e && e.message) || String(e);
}

const istAdmin = () => !!S.user && S.adminUid === S.user.uid;
const istMitglied = () => istAdmin() || (S.ich && S.ich.status === "freigegeben");
const meineEintraege = () => S.eintraege.get(S.user.uid) || [];
const nameVon = (uid) => (S.benutzer.get(uid) || {}).name || (uid === S.user?.uid && S.ich?.name) || "Unbekannt";
const mitglieder = () => [...S.benutzer.entries()]
  .filter(([uid, b]) => b.status === "freigegeben" || uid === S.adminUid)
  .map(([uid, b]) => ({ uid, ...b }))
  .sort((a, b) => (a.uid === S.user.uid ? -1 : b.uid === S.user.uid ? 1 : a.name.localeCompare(b.name, "de")));

function abbestellen(liste) { while (liste.length) { try { liste.pop()(); } catch { /* egal */ } } }
function alleAbosBeenden() {
  abbestellen(abo.basis);
  mitgliedAbosBeenden();
}
function mitgliedAbosBeenden() {
  abbestellen(abo.mitglied);
  for (const u of abo.eintraege.values()) u();
  abo.eintraege.clear();
  S.benutzer.clear(); S.eintraege.clear(); S.nachrichten = [];
}

/* ---------- Start ---------- */

async function start() {
  const cfg = EMULATOR ? { apiKey: "demo-key", authDomain: "localhost", projectId: "demo-trinkliste", appId: "demo" } : firebaseConfig;
  if (!cfg || !cfg.apiKey || !cfg.projectId) return zeigeEinrichtung();
  try {
    const [appM, authM, fsM] = await Promise.all([
      import(FB_CDN + "firebase-app.js"), import(FB_CDN + "firebase-auth.js"), import(FB_CDN + "firebase-firestore.js"),
    ]);
    F = { ...appM, ...authM, ...fsM };
  } catch (e) {
    inhalt.innerHTML = `<section class="karte mitte"><h2>Keine Verbindung</h2><p>Die App braucht beim ersten Start Internet. Bitte Verbindung prüfen und neu laden.</p>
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
  S.statUid = user.uid;
  inhalt.innerHTML = `<div class="laden">Lädt …</div>`;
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
        await F.setDoc(F.doc(db, "users", user.uid), { name, email: user.email || "", status: "angefragt", angelegt: F.serverTimestamp() });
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
  // Admin ist immer freigegeben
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

function mitgliedAbosStarten() {
  abo.mitglied.push(F.onSnapshot(F.collection(db, "users"), (snap) => {
    S.benutzer.clear();
    snap.forEach((d) => S.benutzer.set(d.id, d.data()));
    // Einträge aller Freigegebenen live mitlesen
    const soll = new Set(mitglieder().map((m) => m.uid));
    for (const [uid, u] of abo.eintraege) if (!soll.has(uid)) { u(); abo.eintraege.delete(uid); S.eintraege.delete(uid); }
    for (const uid of soll) if (!abo.eintraege.has(uid)) {
      abo.eintraege.set(uid, F.onSnapshot(F.collection(db, "users", uid, "eintraege"), (s) => {
        S.eintraege.set(uid, s.docs.map((d) => ({ datum: d.id, anlass: d.data().anlass || "" })));
        datenGeaendert();
      }, () => { /* z. B. kurz nach dem Sperren */ }));
    }
    datenGeaendert();
  }, (e) => toast(fehlerText(e), true)));
  abo.mitglied.push(F.onSnapshot(
    F.query(F.collection(db, "nachrichten"), F.orderBy("zeit", "desc"), F.limit(200)),
    (snap) => {
      S.nachrichten = snap.docs.map((d) => ({ id: d.id, ...d.data({ serverTimestamps: "estimate" }) })).reverse();
      datenGeaendert();
    }, (e) => toast(fehlerText(e), true)));
}

/* ---------- Kopf, Anmeldung, Warten ---------- */

function kopfZeichnen() {
  const k = $("#kopf-rechts");
  if (!S.user) { k.innerHTML = ""; return; }
  k.innerHTML = `<button class="kopf-knopf" id="profil-knopf" aria-haspopup="true">${esc(S.ich?.name || S.user.email || "Profil")}${istAdmin() ? ' <span class="abzeichen">Admin</span>' : ""}</button>
    <div class="menue" id="menue" hidden>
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
}
document.addEventListener("click", () => { const m = $("#menue"); if (m) m.hidden = true; });

function zeigeAnmeldung(modus = "anmelden") {
  $("#leiste").hidden = true;
  const reg = modus === "registrieren";
  inhalt.innerHTML = `<section class="karte anmeldung">
    <h2>${reg ? "Konto anlegen" : "Anmelden"}</h2>
    <p class="leise">Nur für eingeladene Personen. Nach dem ${reg ? "Anlegen" : "ersten Anmelden"} muss der Admin dich freigeben.</p>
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
  </section>`;
  $("#a-wechsel").onclick = (e) => { e.preventDefault(); zeigeAnmeldung(reg ? "anmelden" : "registrieren"); };
  if (!reg) $("#a-vergessen").onclick = async (e) => {
    e.preventDefault();
    const email = $("#f-anmelden").email.value.trim() || prompt("E-Mail-Adresse:") || "";
    if (!email) return;
    try { await F.sendPasswordResetEmail(auth, email); toast("E-Mail zum Zurücksetzen wurde gesendet."); } catch (err) { toast(fehlerText(err), true); }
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
      <h2>Noch kein Admin</h2>
      <p>Diese Trinkliste hat noch keinen Admin. Wer sich jetzt als Admin festlegt, entscheidet, wer mitmachen darf.
      Das geht nur einmal.</p>
      <button class="knopf" id="b-admin">Mich als Admin festlegen</button>
    </section>`;
    $("#b-admin").onclick = async () => {
      if (!confirm("Dich als Admin festlegen? Das lässt sich in der App nicht mehr ändern.")) return;
      try {
        await F.setDoc(F.doc(db, "config/admin"), { uid: S.user.uid, seit: F.serverTimestamp() });
        toast("Du bist jetzt Admin.");
      } catch (e) { toast(fehlerText(e), true); }
    };
    return;
  }
  const gesperrt = S.ich.status === "gesperrt";
  inhalt.innerHTML = `<section class="karte mitte">
    <h2>${gesperrt ? "Zugang gesperrt" : "Warte auf Freigabe"}</h2>
    <p>${gesperrt
      ? "Der Admin hat deinen Zugang gesperrt."
      : `Hallo ${esc(S.ich.name)}, deine Anfrage ist beim Admin angekommen. Sobald du freigegeben bist, geht es hier automatisch weiter.`}</p>
    <p class="leise">Angemeldet als ${esc(S.user.email || S.user.uid)}</p>
    <button class="knopf zweit" id="b-ab">Abmelden</button>
  </section>`;
  $("#b-ab").onclick = () => F.signOut(auth);
}

/* ---------- Tabs ---------- */

const TABS = [
  { id: "liste", text: "Meine Liste", icon: "✎" },
  { id: "gruppe", text: "Gruppe", icon: "👥" },
  { id: "statistik", text: "Statistik", icon: "▦" },
  { id: "chat", text: "Chat", icon: "💬" },
  { id: "admin", text: "Admin", icon: "⚙", nurAdmin: true },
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

function tabZeichnen() {
  if (S.tab === "admin" && !istAdmin()) S.tab = "liste";
  leisteZeichnen();
  ({ liste: listeAufbauen, gruppe: gruppeAufbauen, statistik: statistikAufbauen, chat: chatAufbauen, admin: adminAufbauen })[S.tab]();
  datenGeaendert();
  inhalt.scrollTop = 0; window.scrollTo(0, 0);
}

/** Bei jeder Datenänderung nur die Datenbereiche neu füllen (Eingabefelder bleiben stehen) */
function datenGeaendert() {
  if (S.ansicht !== "app") return;
  hinweisPunkte();
  ({ liste: listeFuellen, gruppe: gruppeFuellen, statistik: statistikFuellen, chat: chatFuellen, admin: adminFuellen })[S.tab]();
}

/* ---------- Meine Liste ---------- */

function listeAufbauen() {
  inhalt.innerHTML = `
    <section class="stand" id="mein-stand"></section>
    <section class="karte">
      <h2>Tag eintragen</h2>
      <form id="f-eintrag" class="formular reihe">
        <label class="schmal">Datum<input type="date" name="datum" required value="${heute()}" max="2099-12-31"></label>
        <label class="breit">Anlass<input name="anlass" maxlength="${L.ANLASS_MAX}" list="anlass-vorschlaege" placeholder="z. B. Geburtstag, Grillen …" autocomplete="off"></label>
        <datalist id="anlass-vorschlaege"></datalist>
        <button class="knopf" type="submit" id="b-eintragen">Eintragen</button>
      </form>
      <p class="hinweis" id="schon-da" hidden>Dieser Tag ist schon eingetragen – Speichern ändert den Anlass.</p>
    </section>
    <section class="karte">
      <div class="zeile"><h2>Meine Tage</h2><select id="jahr-wahl" aria-label="Jahr"></select></div>
      <ul class="eintraege" id="meine-liste"></ul>
    </section>`;
  const f = $("#f-eintrag");
  const pruefen = () => {
    const da = meineEintraege().find((e) => e.datum === f.datum.value);
    $("#schon-da").hidden = !da;
    $("#b-eintragen").textContent = da ? "Ändern" : "Eintragen";
  };
  f.datum.oninput = () => {
    pruefen();
    const da = meineEintraege().find((e) => e.datum === f.datum.value);
    if (da && !f.anlass.value) f.anlass.value = da.anlass;
  };
  f.onsubmit = (e) => {
    e.preventDefault();
    const datum = f.datum.value;
    if (!L.gueltigesIso(datum)) return toast("Bitte ein gültiges Datum wählen.", true);
    const anlass = L.anlassBereinigen(f.anlass.value);
    // Nicht auf den Server warten: offline wird später übertragen
    F.setDoc(F.doc(db, "users", S.user.uid, "eintraege", datum), { datum, anlass, geaendert: F.serverTimestamp() })
      .catch((err) => toast(fehlerText(err), true));
    toast(`${L.deDatum(datum)} gespeichert`);
    f.anlass.value = "";
    f.datum.value = heute();
    S.jahr = L.jahrVon(datum);
    pruefen();
  };
  $("#jahr-wahl").onchange = (e) => { S.jahr = Number(e.target.value); listeFuellen(); };
  listeFuellen.pruefen = pruefen;
}

function standKacheln(st) {
  return `<div class="kachel ${st.heute ? "an" : ""}"><b>${st.heute ? "Ja" : "Nein"}</b><span>heute</span></div>
    <div class="kachel"><b>${st.woche}</b><span>diese Woche</span></div>
    <div class="kachel"><b>${st.monat}</b><span>diesen Monat</span></div>
    <div class="kachel"><b>${st.jahr}</b><span>dieses Jahr</span></div>`;
}

function eintragsListe(liste, bearbeitbar) {
  if (!liste.length) return `<li class="leer">Keine Einträge in diesem Jahr.</li>`;
  let monat = "";
  return liste.map((e) => {
    const m = e.datum.slice(0, 7);
    const kopf = m !== monat ? `<li class="monat">${L.MONATE[Number(m.slice(5)) - 1]}</li>` : "";
    monat = m;
    return `${kopf}<li class="eintrag" data-datum="${e.datum}">
      <span class="datum">${L.deDatum(e.datum).slice(0, 6)}</span>
      <span class="tag">${L.wochentag(e.datum).slice(0, 2)}</span>
      <span class="anlass">${esc(e.anlass) || '<span class="leise">–</span>'}</span>
      ${bearbeitbar ? `<button class="mini" data-aktion="bearbeiten" aria-label="Bearbeiten">✎</button><button class="mini" data-aktion="loeschen" aria-label="Löschen">✕</button>` : ""}
    </li>`;
  }).join("");
}

function jahrOptionen(sel, eintraege, gewaehlt) {
  sel.innerHTML = L.jahre(eintraege, heute()).map((j) => `<option ${j === gewaehlt ? "selected" : ""}>${j}</option>`).join("");
}

function listeFuellen() {
  const meine = meineEintraege();
  $("#mein-stand").innerHTML = standKacheln(L.stand(meine, heute()));
  $("#anlass-vorschlaege").innerHTML = L.anlassVorschlaege(meine).map((a) => `<option value="${esc(a)}">`).join("");
  jahrOptionen($("#jahr-wahl"), meine, S.jahr);
  const ul = $("#meine-liste");
  ul.innerHTML = eintragsListe(L.imJahr(meine, S.jahr), true);
  $$("button[data-aktion]", ul).forEach((b) => (b.onclick = () => {
    const datum = b.closest("li").dataset.datum;
    const e = meine.find((x) => x.datum === datum);
    if (b.dataset.aktion === "loeschen") {
      if (!confirm(`${L.deDatum(datum)} löschen?`)) return;
      F.deleteDoc(F.doc(db, "users", S.user.uid, "eintraege", datum)).catch((err) => toast(fehlerText(err), true));
      toast("Gelöscht");
    } else {
      const f = $("#f-eintrag");
      f.datum.value = datum; f.anlass.value = e ? e.anlass : "";
      listeFuellen.pruefen();
      f.anlass.focus();
      window.scrollTo({ top: 0, behavior: "smooth" });
    }
  }));
  if (listeFuellen.pruefen) listeFuellen.pruefen();
}

/* ---------- Gruppe ---------- */

function gruppeAufbauen() {
  inhalt.innerHTML = S.detailUid
    ? `<section class="karte"><div class="zeile"><button class="knopf zweit klein" id="b-zurueck">← Gruppe</button>
         <select id="jahr-wahl" aria-label="Jahr"></select></div>
         <h2 id="detail-name"></h2><div class="stand" id="detail-stand"></div>
         <p class="leise" id="detail-schnitt"></p>
         <ul class="eintraege" id="detail-liste"></ul>
         <button class="knopf zweit" id="b-schreiben">Nachricht in den Chat</button></section>`
    : `<section class="karten" id="karten"></section>`;
  if (S.detailUid) {
    $("#b-zurueck").onclick = () => { S.detailUid = null; tabZeichnen(); };
    $("#jahr-wahl").onchange = (e) => { S.jahr = Number(e.target.value); gruppeFuellen(); };
    const uid = S.detailUid;
    $("#b-schreiben").onclick = () => { chatVorlage = `@${nameVon(uid)} `; S.tab = "chat"; S.detailUid = null; tabZeichnen(); };
  }
}

function gruppeFuellen() {
  const h = heute();
  if (S.detailUid) {
    const uid = S.detailUid, liste = S.eintraege.get(uid) || [];
    $("#detail-name").textContent = nameVon(uid);
    $("#detail-stand").innerHTML = standKacheln(L.stand(liste, h));
    jahrOptionen($("#jahr-wahl"), liste, S.jahr);
    const st = L.statistik(liste, S.jahr, h);
    $("#detail-schnitt").textContent = `${S.jahr}: ${st.gesamt} Tage · Ø ${st.wochenschnittBisher.toFixed(2).replace(".", ",")} pro Woche`;
    $("#detail-liste").innerHTML = eintragsListe(L.imJahr(liste, S.jahr), false);
    return;
  }
  const k = $("#karten");
  const ms = mitglieder();
  if (!ms.length) { k.innerHTML = `<p class="leer">Noch niemand in der Gruppe.</p>`; return; }
  k.innerHTML = ms.map((m) => {
    const liste = S.eintraege.get(m.uid) || [];
    const st = L.stand(liste, h);
    const schnitt = L.statistik(liste, Number(h.slice(0, 4)), h).wochenschnittBisher;
    const l = st.letzter;
    return `<button class="person ${st.heute ? "heute" : ""}" data-uid="${m.uid}">
      <div class="person-kopf"><strong>${esc(m.name)}${m.uid === S.user.uid ? " (ich)" : ""}</strong>
        <span class="heute-marke">${st.heute ? "heute ✓" : "heute –"}</span></div>
      <div class="zahlen"><span><b>${st.woche}</b> Woche</span><span><b>${st.monat}</b> Monat</span><span><b>${st.jahr}</b> Jahr</span>
        <span><b>${schnitt.toFixed(2).replace(".", ",")}</b> Ø/Woche</span></div>
      <div class="letzter leise">${l ? `Zuletzt: ${L.deDatum(l.datum)}${l.anlass ? " – " + esc(l.anlass) : ""}` : "Noch kein Eintrag"}</div>
    </button>`;
  }).join("");
  $$(".person", k).forEach((b) => (b.onclick = () => { S.detailUid = b.dataset.uid; S.jahr = new Date().getFullYear(); tabZeichnen(); }));
}

/* ---------- Statistik & Excel ---------- */

function statistikAufbauen() {
  inhalt.innerHTML = `
    <section class="karte">
      <div class="zeile"><select id="stat-person" aria-label="Person"></select><select id="stat-jahr" aria-label="Jahr"></select></div>
      <div class="kennzahlen" id="stat-kennzahlen"></div>
      <div class="zwei-spalten">
        <div><h3>Anzahl der Tage</h3><table class="balken" id="stat-monate"></table></div>
        <div><h3>Wochentage</h3><table class="balken" id="stat-wochentage"></table></div>
      </div>
    </section>
    <section class="karte">
      <h2>Excel</h2>
      <p class="leise">Gleicher Aufbau wie die Vorlage „alkoholreiche Tage“: Datum, Tag, Anlass und die Auswertung mit Formeln.</p>
      <div class="knopfreihe">
        <button class="knopf" id="b-export">Ausgewählte Liste exportieren</button>
        <button class="knopf zweit" id="b-export-alle">Alle exportieren (ein Blatt pro Person)</button>
        <label class="knopf zweit">Excel in meine Liste importieren<input type="file" id="d-import" accept=".xlsx,.xls,.xlsm,.csv" hidden></label>
      </div>
    </section>`;
  $("#stat-person").onchange = (e) => { S.statUid = e.target.value; statistikFuellen(); };
  $("#stat-jahr").onchange = (e) => { S.statJahr = Number(e.target.value); statistikFuellen(); };
  $("#b-export").onclick = () => exportieren([S.statUid]);
  $("#b-export-alle").onclick = () => exportieren(mitglieder().map((m) => m.uid));
  $("#d-import").onchange = (e) => { const d = e.target.files[0]; e.target.value = ""; if (d) importieren(d); };
}

function balken(beschriftungen, werte) {
  const max = Math.max(1, ...werte);
  return beschriftungen.map((b, i) => `<tr><th>${b}</th><td><div class="balken-spur"><div class="balken-wert" style="width:${(werte[i] / max) * 100}%"></div></div></td><td class="z">${werte[i]}</td></tr>`).join("");
}

function statistikFuellen() {
  const ms = mitglieder();
  if (!ms.some((m) => m.uid === S.statUid)) S.statUid = S.user.uid;
  $("#stat-person").innerHTML = ms.map((m) => `<option value="${m.uid}" ${m.uid === S.statUid ? "selected" : ""}>${esc(m.name)}${m.uid === S.user.uid ? " (ich)" : ""}</option>`).join("");
  const liste = S.eintraege.get(S.statUid) || [];
  jahrOptionen($("#stat-jahr"), liste, S.statJahr);
  const st = L.statistik(liste, S.statJahr, heute());
  const k = (z) => z.toFixed(2).replace(".", ",");
  $("#stat-kennzahlen").innerHTML = `
    <div class="kachel"><b>${st.gesamt}</b><span>Gesamt Tage</span></div>
    <div class="kachel"><b>${k(st.wochenschnittJahr)}</b><span>Ø pro Woche (aufs Jahr, ÷ 52)</span></div>
    <div class="kachel"><b>${k(st.wochenschnittBisher)}</b><span>Ø pro Woche (bisher)</span></div>`;
  $("#stat-monate").innerHTML = balken(L.MONATE, st.proMonat);
  $("#stat-wochentage").innerHTML = balken(L.WOCHENTAGE, st.proWochentag);
}

let xlsxModul;
async function xlsx() {
  if (!xlsxModul) xlsxModul = await import(XLSX_URL);
  return xlsxModul;
}

async function exportieren(uids) {
  let X;
  try { X = await xlsx(); } catch { return toast("Excel-Funktion konnte nicht geladen werden (Internet?).", true); }
  const jahr = S.statJahr;
  const wb = X.utils.book_new();
  const vergeben = new Set();
  for (const uid of uids) {
    const b = L.excelBlatt(S.eintraege.get(uid) || [], jahr, uids.length > 1 ? nameVon(uid) : "", heute());
    const ws = { "!ref": b.bereich };
    for (const [ref, z] of Object.entries(b.zellen)) ws[ref] = { ...z };
    ws["!merges"] = b.merges.map((m) => X.utils.decode_range(m));
    ws["!cols"] = b.cols.map((w) => ({ wch: w }));
    X.utils.book_append_sheet(wb, ws, L.blattName(uids.length > 1 ? nameVon(uid) : String(jahr), vergeben));
  }
  const name = uids.length > 1 ? `alkoholreiche_Tage_${jahr}_alle.xlsx` : `alkoholreiche_Tage_${jahr}_${nameVon(uids[0]).replace(/[^\wäöüÄÖÜß-]+/g, "_")}.xlsx`;
  const daten = X.write(wb, { type: "array", bookType: "xlsx" });
  const blob = new Blob([daten], { type: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" });
  const datei = new File([blob], name, { type: blob.type });
  // Auf dem Handy (v. a. iPhone als Home-Bildschirm-App) ist „Teilen“ zuverlässiger als ein Download
  if (matchMedia("(pointer: coarse)").matches && navigator.canShare && navigator.canShare({ files: [datei] })) {
    try { await navigator.share({ files: [datei], title: name }); return; } catch (e) { if (e.name === "AbortError") return; }
  }
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob); a.download = name;
  document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 10000);
  toast("Excel-Datei erstellt");
}

async function importieren(datei) {
  let X;
  try { X = await xlsx(); } catch { return toast("Excel-Funktion konnte nicht geladen werden (Internet?).", true); }
  let zeilen = [];
  try {
    const wb = X.read(await datei.arrayBuffer(), { type: "array" });
    for (const n of wb.SheetNames) zeilen = zeilen.concat(X.utils.sheet_to_json(wb.Sheets[n], { header: 1, raw: true, defval: null }));
  } catch { return toast("Die Datei konnte nicht gelesen werden.", true); }
  const { eintraege } = L.importZeilen(zeilen);
  if (!eintraege.length) return toast("Keine Tage gefunden. Erwartet: Datum in Spalte A, Anlass in Spalte C.", true);
  const vorhanden = new Set(meineEintraege().map((e) => e.datum));
  const doppelt = eintraege.filter((e) => vorhanden.has(e.datum)).length;
  if (!confirm(`${eintraege.length} Tage (${L.deDatum(eintraege[0].datum)} bis ${L.deDatum(eintraege[eintraege.length - 1].datum)}) in deine Liste übernehmen?` +
    (doppelt ? `\n${doppelt} davon sind schon eingetragen und bekommen den Anlass aus der Datei.` : ""))) return;
  try {
    for (let i = 0; i < eintraege.length; i += 400) {
      const batch = F.writeBatch(db);
      for (const e of eintraege.slice(i, i + 400)) {
        batch.set(F.doc(db, "users", S.user.uid, "eintraege", e.datum), { datum: e.datum, anlass: e.anlass, geaendert: F.serverTimestamp() });
      }
      await batch.commit();
    }
    toast(`${eintraege.length} Tage importiert`);
  } catch (e) { toast(fehlerText(e), true); }
}

/* ---------- Chat ---------- */

let chatVorlage = "";
function chatAufbauen() {
  inhalt.innerHTML = `<section class="chat">
      <ul class="nachrichten" id="nachrichten"></ul>
      <form id="f-chat" class="chat-eingabe">
        <input name="text" maxlength="1000" placeholder="Nachricht an die Gruppe …" autocomplete="off" required>
        <button class="knopf" type="submit" aria-label="Senden">➤</button>
      </form>
    </section>`;
  const f = $("#f-chat");
  if (chatVorlage) { f.text.value = chatVorlage; chatVorlage = ""; setTimeout(() => f.text.focus(), 50); }
  f.onsubmit = (e) => {
    e.preventDefault();
    const text = f.text.value.trim();
    if (!text) return;
    F.addDoc(F.collection(db, "nachrichten"), { von: S.user.uid, name: (S.ich.name || "?").slice(0, 40), text, zeit: F.serverTimestamp() })
      .catch((err) => toast(fehlerText(err), true));
    f.text.value = "";
  };
}

function chatFuellen() {
  const ul = $("#nachrichten");
  const unten = ul.scrollHeight - ul.scrollTop - ul.clientHeight < 80 || !ul.dataset.gefuellt;
  if (!S.nachrichten.length) ul.innerHTML = `<li class="leer">Noch keine Nachrichten.</li>`;
  else {
    let tag = "";
    ul.innerHTML = S.nachrichten.map((n) => {
      const d = n.zeit ? n.zeit.toDate() : new Date();
      const t = L.isoDatum(d);
      const kopf = t !== tag ? `<li class="tagkopf">${t === heute() ? "Heute" : L.deDatum(t)}</li>` : "";
      tag = t;
      const ich = n.von === S.user.uid;
      return `${kopf}<li class="nachricht ${ich ? "ich" : ""}" data-id="${n.id}">
        ${ich ? "" : `<span class="von">${esc(nameVon(n.von) !== "Unbekannt" ? nameVon(n.von) : n.name)}</span>`}
        <span class="text">${esc(n.text)}</span>
        <span class="zeit">${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}${ich || istAdmin() ? ' <button class="mini" data-loeschen aria-label="Nachricht löschen">✕</button>' : ""}</span>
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
  hinweisPunkteNachChat();
}
function hinweisPunkteNachChat() { const cp = $("#chat-punkt"); if (cp) cp.hidden = true; }

/* ---------- Admin ---------- */

function adminAufbauen() {
  inhalt.innerHTML = `
    <section class="karte"><h2>Anfragen</h2><ul class="personen" id="a-anfragen"></ul></section>
    <section class="karte"><h2>Mitglieder</h2><ul class="personen" id="a-mitglieder"></ul></section>
    <section class="karte"><h2>Gesperrt</h2><ul class="personen" id="a-gesperrt"></ul>
      <p class="leise">Gesperrte sehen nichts mehr, ihre Einträge bleiben erhalten. „Entfernen“ löscht die Person samt Einträgen.</p></section>
    <section class="karte"><h2>Jemanden einladen</h2>
      <p>Schick den Link zur App. Die Person legt ein Konto an und taucht dann oben bei den Anfragen auf.</p>
      <div class="knopfreihe"><button class="knopf zweit" id="b-link">Link kopieren / teilen</button></div></section>`;
  $("#b-link").onclick = async () => {
    const url = location.origin + location.pathname;
    if (navigator.share) { try { await navigator.share({ title: "Trinkliste", url }); return; } catch (e) { if (e.name === "AbortError") return; } }
    try { await navigator.clipboard.writeText(url); toast("Link kopiert"); } catch { prompt("Link:", url); }
  };
}

function adminFuellen() {
  const alle = [...S.benutzer.entries()].map(([uid, b]) => ({ uid, ...b })).sort((a, b) => a.name.localeCompare(b.name, "de"));
  const zeile = (b, knoepfe) => `<li data-uid="${b.uid}"><div><strong>${esc(b.name)}</strong>${b.uid === S.adminUid ? ' <span class="abzeichen">Admin</span>' : ""}
      <div class="leise">${esc(b.email || "")}</div></div><div class="knopfgruppe">${knoepfe}</div></li>`;
  const leer = (t) => `<li class="leer">${t}</li>`;
  const anfragen = alle.filter((b) => b.status === "angefragt");
  const mitgl = alle.filter((b) => b.status === "freigegeben" || b.uid === S.adminUid);
  const gesperrt = alle.filter((b) => b.status === "gesperrt" && b.uid !== S.adminUid);
  $("#a-anfragen").innerHTML = anfragen.length ? anfragen.map((b) => zeile(b,
    `<button class="knopf klein" data-status="freigegeben">Freigeben</button><button class="knopf zweit klein" data-status="gesperrt">Ablehnen</button>`)).join("") : leer("Keine offenen Anfragen.");
  $("#a-mitglieder").innerHTML = mitgl.map((b) => zeile(b, b.uid === S.adminUid ? "" : `<button class="knopf zweit klein" data-status="gesperrt">Sperren</button>`)).join("");
  $("#a-gesperrt").innerHTML = gesperrt.length ? gesperrt.map((b) => zeile(b,
    `<button class="knopf klein" data-status="freigegeben">Freigeben</button><button class="knopf gefahr klein" data-entfernen>Entfernen</button>`)).join("") : leer("Niemand gesperrt.");
  $$("button[data-status]", inhalt).forEach((b) => (b.onclick = async () => {
    const uid = b.closest("li").dataset.uid;
    try { await F.updateDoc(F.doc(db, "users", uid), { status: b.dataset.status }); toast(b.dataset.status === "freigegeben" ? "Freigegeben" : "Gesperrt"); }
    catch (e) { toast(fehlerText(e), true); }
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
      await F.deleteDoc(F.doc(db, "users", uid));
      toast("Entfernt");
    } catch (e) { toast(fehlerText(e), true); }
  }));
}

start();
