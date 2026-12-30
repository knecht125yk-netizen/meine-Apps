// Prüft firestore.rules im Emulator:  cd tests/regeln && npm install && npm test
import test, { before, after, beforeEach } from "node:test";
import { readFileSync } from "node:fs";
import { initializeTestEnvironment, assertFails, assertSucceeds } from "@firebase/rules-unit-testing";
import { doc, getDoc, getDocs, setDoc, updateDoc, deleteDoc, collection, query, where, serverTimestamp, Timestamp } from "firebase/firestore";

let env;
const db = (uid) => (uid ? env.authenticatedContext(uid).firestore() : env.unauthenticatedContext().firestore());
const neu = (name = "Tester") => ({ name, email: `${name}@beispiel.de`, status: "angefragt", angelegt: serverTimestamp() });
const eintrag = (datum, anlass = "Feier") => ({ datum, anlass, geaendert: serverTimestamp() });

before(async () => {
  const [host, port] = (process.env.FIRESTORE_EMULATOR_HOST || "127.0.0.1:8080").split(":");
  env = await initializeTestEnvironment({
    projectId: "demo-promillo",
    firestore: { host, port: Number(port), rules: readFileSync(new URL("../../firestore.rules", import.meta.url), "utf8") },
  });
});
after(() => env.cleanup());

// Ausgangslage: admin ist Admin, max freigegeben, neu angefragt, bad gesperrt
beforeEach(async () => {
  await env.clearFirestore();
  await env.withSecurityRulesDisabled(async (ctx) => {
    const d = ctx.firestore();
    const t = Timestamp.now();
    await setDoc(doc(d, "config/admin"), { uid: "admin", seit: t });
    await setDoc(doc(d, "users/admin"), { name: "Admin", status: "freigegeben", angelegt: t });
    await setDoc(doc(d, "users/max"), { name: "Max", status: "freigegeben", angelegt: t });
    await setDoc(doc(d, "users/neu"), { name: "Neu", status: "angefragt", angelegt: t });
    await setDoc(doc(d, "users/bad"), { name: "Bad", status: "gesperrt", angelegt: t });
    await setDoc(doc(d, "users/max/eintraege/2026-12-20"), { datum: "2026-12-20", anlass: "Feier", geaendert: t });
    await setDoc(doc(d, "users/admin/eintraege/2019-05-01"), { datum: "2019-05-01", anlass: "Maifest", geaendert: t });
    await setDoc(doc(d, "users/admin/bilder/2019-05-01"), { datum: "2019-05-01", bild: "data:image/jpeg;base64,AAA", geaendert: t });
    await setDoc(doc(d, "nachrichten/n1"), { von: "max", name: "Max", text: "Hallo", zeit: t });
  });
});

test("Admin festlegen: nur einmal, nur für sich selbst", async () => {
  await env.withSecurityRulesDisabled((ctx) => deleteDoc(doc(ctx.firestore(), "config/admin")));
  await assertFails(setDoc(doc(db(null), "config/admin"), { uid: "x", seit: serverTimestamp() }));
  await assertFails(setDoc(doc(db("neu"), "config/admin"), { uid: "max", seit: serverTimestamp() }));
  await assertSucceeds(setDoc(doc(db("neu"), "config/admin"), { uid: "neu", seit: serverTimestamp() }));
  await assertFails(setDoc(doc(db("max"), "config/admin"), { uid: "max", seit: serverTimestamp() }));
  await assertFails(deleteDoc(doc(db("neu"), "config/admin")));
  await assertSucceeds(getDoc(doc(db("max"), "config/admin")));
  await assertFails(getDoc(doc(db(null), "config/admin")));
});

test("Registrieren: nur sich selbst, nur mit Status „angefragt“", async () => {
  await assertSucceeds(setDoc(doc(db("anna"), "users/anna"), neu("Anna")));
  await assertFails(setDoc(doc(db("otto"), "users/otto"), { ...neu("Otto"), status: "freigegeben" }));
  await assertFails(setDoc(doc(db("otto"), "users/fremd"), neu("Otto")));
  await assertFails(setDoc(doc(db("otto"), "users/otto"), { ...neu("Otto"), rolle: "admin" }));
  await assertFails(setDoc(doc(db("otto"), "users/otto"), neu("")));
  await assertFails(setDoc(doc(db(null), "users/otto"), neu("Otto")));
});

test("Angefragte und Gesperrte sehen nur sich selbst", async () => {
  for (const uid of ["neu", "bad"]) {
    await assertSucceeds(getDoc(doc(db(uid), `users/${uid}`)));
    await assertFails(getDoc(doc(db(uid), "users/max")));
    await assertFails(getDocs(collection(db(uid), "users")));
    await assertFails(getDocs(collection(db(uid), "users/max/eintraege")));
    await assertFails(getDocs(collection(db(uid), "nachrichten")));
    await assertFails(setDoc(doc(db(uid), `users/${uid}/eintraege/2026-12-23`), eintrag("2026-12-23")));
  }
});

test("Status ändern kann nur der Admin", async () => {
  await assertFails(updateDoc(doc(db("neu"), "users/neu"), { status: "freigegeben" }));
  await assertFails(updateDoc(doc(db("max"), "users/neu"), { status: "freigegeben" }));
  await assertFails(updateDoc(doc(db("bad"), "users/bad"), { status: "freigegeben" }));
  await assertSucceeds(updateDoc(doc(db("admin"), "users/neu"), { status: "freigegeben" }));
  await assertSucceeds(updateDoc(doc(db("admin"), "users/max"), { status: "gesperrt" }));
  await assertFails(updateDoc(doc(db("admin"), "users/max"), { status: "chef" }));
  // gesperrter Max sieht nichts mehr
  await assertFails(getDocs(collection(db("max"), "users/admin/eintraege")));
});

test("Eigenen Namen ändern geht, fremden nicht", async () => {
  await assertSucceeds(updateDoc(doc(db("neu"), "users/neu"), { name: "Neuer Name" }));
  await assertFails(updateDoc(doc(db("max"), "users/neu"), { name: "Hack" }));
  await assertFails(updateDoc(doc(db("max"), "users/max"), { name: "x".repeat(41) }));
});

test("Genaue Einträge sieht nur die Person selbst und der Admin", async () => {
  await assertSucceeds(getDocs(collection(db("max"), "users/max/eintraege")));
  await assertSucceeds(getDocs(collection(db("admin"), "users/max/eintraege")));
  await assertFails(getDocs(collection(db("max"), "users/admin/eintraege")));
  await assertFails(getDoc(doc(db("max"), "users/admin/eintraege/2026-12-20")));
});

test("Abgeschlossene Jahre (Einträge und Fotos) sind für die Crew offen, das laufende nicht", async () => {
  const jahr = new Date(Date.now() + 3600e3).getUTCFullYear();
  const alt = (wer) => query(collection(db(wer), "users/admin/eintraege"), where("datum", "<", `${jahr}-01-01`));
  await assertSucceeds(getDocs(alt("max")));
  await assertSucceeds(getDoc(doc(db("max"), "users/admin/eintraege/2019-05-01")));
  await assertSucceeds(getDoc(doc(db("max"), "users/admin/bilder/2019-05-01")));
  await assertFails(getDocs(query(collection(db("max"), "users/admin/eintraege"), where("datum", "<", `${jahr + 1}-01-01`))));
  await assertFails(getDoc(doc(db("max"), `users/admin/bilder/${jahr}-01-01`)));
  await assertFails(getDocs(alt("neu")));
  await assertFails(getDoc(doc(db("bad"), "users/admin/bilder/2019-05-01")));
});

test("Menge und Foto: optional, nur eigene", async () => {
  const t = serverTimestamp();
  await assertSucceeds(setDoc(doc(db("max"), "users/max/eintraege/2026-12-26"), { ...eintrag("2026-12-26"), menge: { bier: 3, schnaps: 1 }, bild: true }));
  await assertFails(setDoc(doc(db("max"), "users/max/eintraege/2026-12-27"), { ...eintrag("2026-12-27"), menge: "viel" }));
  await assertFails(setDoc(doc(db("max"), "users/max/eintraege/2026-12-27"), { ...eintrag("2026-12-27"), bild: "ja" }));
  await assertSucceeds(setDoc(doc(db("max"), "users/max/bilder/2026-12-26"), { datum: "2026-12-26", bild: "data:image/jpeg;base64,/9j/4AAQ", geaendert: t }));
  await assertFails(setDoc(doc(db("max"), "users/max/bilder/2026-12-27"), { datum: "2026-12-27", bild: "data:text/html;base64,PGI+", geaendert: t }));
  await assertFails(setDoc(doc(db("max"), "users/max/bilder/2026-12-27"), { datum: "2026-12-27", bild: "data:image/jpeg;base64," + "A".repeat(900000), geaendert: t }));
  await assertFails(setDoc(doc(db("max"), "users/admin/bilder/2026-12-27"), { datum: "2026-12-27", bild: "data:image/jpeg;base64,AA", geaendert: t }));
  await assertSucceeds(deleteDoc(doc(db("max"), "users/max/bilder/2026-12-26")));
});

test("Mitglieder sehen alle Benutzer, schreiben nur in die eigene Liste", async () => {
  await assertSucceeds(getDocs(collection(db("admin"), "users")));
  await assertSucceeds(getDocs(collection(db("max"), "users")));
  await assertSucceeds(setDoc(doc(db("max"), "users/max/eintraege/2026-12-23"), eintrag("2026-12-23", "Weihnachtsfeier")));
  await assertSucceeds(setDoc(doc(db("admin"), "users/max/eintraege/2026-12-24"), eintrag("2026-12-24")));   // Admin-Import
  await assertFails(setDoc(doc(db("max"), "users/admin/eintraege/2026-12-24"), eintrag("2026-12-24")));
  await assertFails(setDoc(doc(db("neu"), "users/max/eintraege/2026-12-22"), eintrag("2026-12-22")));
  await assertFails(setDoc(doc(db("max"), "users/max/eintraege/2026-12-24"), eintrag("2026-12-25")));   // Datum ≠ Dokument
  await assertFails(setDoc(doc(db("max"), "users/max/eintraege/heute"), eintrag("heute")));
  await assertFails(setDoc(doc(db("max"), "users/max/eintraege/2026-12-24"), eintrag("2026-12-24", "x".repeat(201))));
  await assertFails(setDoc(doc(db("max"), "users/max/eintraege/2026-12-24"), { ...eintrag("2026-12-24"), menge: 3 }));
  await assertSucceeds(deleteDoc(doc(db("max"), "users/max/eintraege/2026-12-20")));
});

test("Admin darf Einträge und Benutzer löschen, aber sich nicht selbst", async () => {
  await assertFails(deleteDoc(doc(db("max"), "users/neu")));
  await assertSucceeds(deleteDoc(doc(db("admin"), "users/max/eintraege/2026-12-20")));
  await assertSucceeds(deleteDoc(doc(db("admin"), "users/max")));
  await assertFails(deleteDoc(doc(db("admin"), "users/admin")));
});

test("Emoji: eigenes ändern geht, fremdes nicht", async () => {
  await assertSucceeds(updateDoc(doc(db("max"), "users/max"), { emoji: "🦊" }));
  await assertFails(updateDoc(doc(db("max"), "users/max"), { emoji: "x".repeat(17) }));
  await assertFails(updateDoc(doc(db("max"), "users/admin"), { emoji: "🦊" }));
  await assertSucceeds(setDoc(doc(db("anna"), "users/anna"), { ...neu("Anna"), emoji: "🐼" }));
});

test("Verschwommene Profile: alle Mitglieder lesen, jede/r schreibt nur das eigene", async () => {
  const profil = (extra = {}) => ({ jahre: { 2026: { m: [1, 0.5], w: [0, 1] } }, erfolge: ["erster"], aktualisiert: serverTimestamp(), ...extra });
  await assertSucceeds(setDoc(doc(db("max"), "profile/max"), profil()));
  await assertSucceeds(getDoc(doc(db("admin"), "profile/max")));
  await assertSucceeds(getDocs(collection(db("max"), "profile")));
  await assertFails(setDoc(doc(db("max"), "profile/admin"), profil()));
  await assertFails(setDoc(doc(db("max"), "profile/max"), profil({ anzahl: 12 })));
  await assertSucceeds(setDoc(doc(db("max"), "profile/max"), profil({ tage: { 2025: ["01-06", "03-08"] } })));
  await assertFails(setDoc(doc(db("max"), "profile/max"), profil({ tage: "viele" })));
  await assertFails(setDoc(doc(db("neu"), "profile/neu"), profil()));
  await assertFails(getDocs(collection(db("neu"), "profile")));
});

test("Auswertung schreibt nur der Admin, lesen alle Mitglieder", async () => {
  const a = { aktualisiert: serverTimestamp(), ranglisten: {}, urkunden: [] };
  await assertFails(setDoc(doc(db("max"), "config/auswertung"), a));
  await assertSucceeds(setDoc(doc(db("admin"), "config/auswertung"), a));
  await assertSucceeds(getDoc(doc(db("max"), "config/auswertung")));
  await assertFails(getDoc(doc(db("neu"), "config/auswertung")));
});

test("Gruppen-Chat", async () => {
  const msg = (von, text = "Hi") => ({ von, name: "Max", text, zeit: serverTimestamp() });
  await assertSucceeds(getDocs(collection(db("max"), "nachrichten")));
  await assertSucceeds(setDoc(doc(db("max"), "nachrichten/n2"), msg("max")));
  await assertFails(setDoc(doc(db("max"), "nachrichten/n3"), msg("admin")));
  await assertFails(setDoc(doc(db("max"), "nachrichten/n4"), msg("max", "")));
  await assertFails(setDoc(doc(db("neu"), "nachrichten/n5"), msg("neu")));
  await assertFails(deleteDoc(doc(db("admin"), "users/admin")));
  await assertSucceeds(deleteDoc(doc(db("admin"), "nachrichten/n1")));
  await assertFails(deleteDoc(doc(db("max"), "nachrichten/n2x")));
});

test("Einträge: Anlass Pflicht, Erstellzeit nur beim Anlegen", async () => {
  const ref = (t) => doc(db("max"), `users/max/eintraege/${t}`);
  await assertFails(setDoc(ref("2026-12-24"), eintrag("2026-12-24", "")));
  await assertSucceeds(setDoc(ref("2026-12-24"), { ...eintrag("2026-12-24"), erstellt: serverTimestamp() }));
  await assertFails(setDoc(ref("2026-12-26"), { ...eintrag("2026-12-26"), erstellt: Timestamp.fromDate(new Date("2026-12-26T20:00:00")) }));
  await assertSucceeds(updateDoc(ref("2026-12-24"), { anlass: "Heiligabend", geaendert: serverTimestamp() }));
  await assertFails(updateDoc(ref("2026-12-24"), { anlass: "x", geaendert: serverTimestamp(), erstellt: serverTimestamp() }));
  await assertFails(setDoc(ref("2026-12-24"), eintrag("2026-12-24", "ohne erstellt")));   // Erstellzeit nicht wegschummeln
  await assertSucceeds(updateDoc(ref("2026-12-20"), { anlass: "Adventsfeier", geaendert: serverTimestamp() }));   // alter Eintrag ohne Erstellzeit
  await assertFails(updateDoc(ref("2026-12-20"), { anlass: "", geaendert: serverTimestamp() }));
});
