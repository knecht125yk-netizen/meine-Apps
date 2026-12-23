// Prüft firestore.rules im Emulator:  cd tests/regeln && npm install && npm test
import test, { before, after, beforeEach } from "node:test";
import { readFileSync } from "node:fs";
import { initializeTestEnvironment, assertFails, assertSucceeds } from "@firebase/rules-unit-testing";
import { doc, getDoc, getDocs, setDoc, updateDoc, deleteDoc, collection, serverTimestamp, Timestamp } from "firebase/firestore";

let env;
const db = (uid) => (uid ? env.authenticatedContext(uid).firestore() : env.unauthenticatedContext().firestore());
const neu = (name = "Tester") => ({ name, email: `${name}@beispiel.de`, status: "angefragt", angelegt: serverTimestamp() });
const eintrag = (datum, anlass = "") => ({ datum, anlass, geaendert: serverTimestamp() });

before(async () => {
  const [host, port] = (process.env.FIRESTORE_EMULATOR_HOST || "127.0.0.1:8080").split(":");
  env = await initializeTestEnvironment({
    projectId: "demo-trinkliste",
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

test("Mitglieder sehen alle Listen, schreiben nur in die eigene", async () => {
  await assertSucceeds(getDocs(collection(db("admin"), "users")));
  await assertSucceeds(getDocs(collection(db("admin"), "users/max/eintraege")));
  await assertSucceeds(setDoc(doc(db("max"), "users/max/eintraege/2026-12-23"), eintrag("2026-12-23", "Weihnachtsfeier")));
  await assertFails(setDoc(doc(db("admin"), "users/max/eintraege/2026-12-24"), eintrag("2026-12-24")));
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
