# Trinkliste – alkoholreiche Tage

Web-App (PWA) zum Eintragen alkoholreicher Tage, für eine kleine geschlossene Gruppe. Läuft auf iPhone, Android und PC im Browser und lässt sich wie eine App auf den Home-Bildschirm legen. Man braucht keinen App Store und es kostet nichts.

- **Meine Liste:** Tag eintragen (Datum und Anlass), ändern, löschen. Oben steht der eigene Stand: heute, diese Woche, dieser Monat, dieses Jahr.
- **Gruppe:** Der Stand aller Mitglieder, **live**. Trägt jemand etwas ein, sehen es die anderen sofort. Tippt man auf eine Person, sieht man ihre Liste (nur lesen).
- **Statistik:** Wie in der Excel-Vorlage: Tage pro Monat, pro Wochentag, Gesamt, Wochendurchschnitt (Gesamt ÷ 52 und „bisher“).
- **Excel:** Export im Aufbau der Vorlage „alkoholreiche Tage“, mit Formeln. Wahlweise eine Person oder alle (ein Blatt pro Person). Import einer ausgefüllten Vorlage in die eigene Liste.
- **Chat:** Nachrichten an die Gruppe. Ein roter Punkt zeigt neue Nachrichten.
- **Admin:** Anfragen freigeben oder ablehnen, Mitglieder sperren, wieder freigeben oder ganz entfernen.

Adresse nach dem Veröffentlichen: `https://knecht125yk-netizen.github.io/meine-Apps/trinkliste/`

## Wer darf was

| | sieht andere | schreibt |
|---|---|---|
| nicht angemeldet / angefragt / gesperrt | nichts | nichts |
| freigegebenes Mitglied | alle Listen, Chat | nur in die **eigene** Liste, Chat |
| Admin | alles | eigene Liste, Chat; gibt frei, sperrt, entfernt |

Wer sich als Erstes in der App als Admin festlegt, ist Admin. Danach geht das in der App nicht mehr. Ändern lässt es sich nur in der Firebase-Konsole: Dokument `config/admin` löschen, dann kann sich jemand neu festlegen.

Das prüft nicht die App, sondern Firebase selbst über die Regeln in [`firestore.rules`](firestore.rules). Auch wer am Code herumspielt, kommt ohne Freigabe nicht an die Daten.

## Einmalig einrichten (ca. 10 Minuten)

### 1. Firebase-Projekt anlegen (kostenlos, ohne Kreditkarte)
1. <https://console.firebase.google.com> öffnen und mit dem Google-Konto anmelden.
2. **Projekt erstellen** wählen, als Namen z. B. `trinkliste` eingeben. Google Analytics wird nicht gebraucht und kann aus bleiben.
3. Der Tarif bleibt **Spark (kostenlos)**. Nicht auf „Blaze“ upgraden.

### 2. Anmeldung einschalten
1. Links **Erstellen → Authentication → Jetzt starten** wählen.
2. Unter **Sign-in method / Anmeldemethode**:
   - **E-Mail-Adresse/Passwort** aktivieren und speichern.
   - **Google** aktivieren, die Support-E-Mail auswählen und speichern. Das ist optional.
3. Unter **Einstellungen → Autorisierte Domains → Domain hinzufügen** `knecht125yk-netizen.github.io` eintragen.

### 3. Datenbank anlegen
1. Links **Erstellen → Firestore Database → Datenbank erstellen** wählen.
2. Als Standort in Europa z. B. `europe-west3 (Frankfurt)` nehmen. Der Standort lässt sich später nicht mehr ändern.
3. **Im Produktionsmodus starten** wählen.
4. Den Reiter **Regeln** öffnen, den gesamten Inhalt durch [`firestore.rules`](firestore.rules) ersetzen und auf **Veröffentlichen** klicken.

### 4. Web-App registrieren und Zugangsdaten eintragen
1. In der **Projektübersicht** auf das Symbol **`</>`** (Web) klicken, einen Namen eingeben (z. B. `Trinkliste`) und auf „App registrieren“ klicken. Firebase Hosting wird **nicht** gebraucht.
2. Angezeigt wird ein Block `const firebaseConfig = { apiKey: "…", authDomain: "…", … }`. Diese Werte in [`js/firebase-config.js`](js/firebase-config.js) eintragen (oder Claude schicken).
   Die Werte sind **nicht geheim**: Jede Firebase-Web-App liefert sie im Quelltext mit. Geschützt wird über die Regeln aus Schritt 3.

### 5. Starten
1. Die Änderung in den Standard-Branch übernehmen. GitHub Pages veröffentlicht dann automatisch (siehe Haupt-README).
2. Die App öffnen, **Konto anlegen** und **„Mich als Admin festlegen“** antippen.
3. Im Admin-Bereich über **„Link kopieren / teilen“** die anderen einladen. Sie legen ein Konto an und erscheinen dann bei dir unter **Anfragen**.

## Auf dem Handy installieren
- **iPhone:** Den Link in **Safari** öffnen, auf **Teilen** und dann **„Zum Home-Bildschirm“** tippen.
- **Android:** Den Link in **Chrome** öffnen, im Menü ⋮ **„App installieren“** bzw. „Zum Startbildschirm hinzufügen“ wählen.

Tipp fürs iPhone: In der Home-Bildschirm-App klappt die Anmeldung mit **E-Mail und Passwort** am zuverlässigsten. „Mit Google anmelden“ funktioniert dort nicht immer.

## Grenzen des Gratis-Tarifs
Der Spark-Tarif erlaubt pro Tag 50.000 Lesevorgänge und 20.000 Schreibvorgänge. Beim Öffnen liest die App alle Einträge der Gruppe. Bei 10 Personen mit je 150 Tagen sind das rund 1.500 Lesevorgänge, also über 30 App-Starts am Tag für die ganze Gruppe. Ist das Limit erreicht, geht bis Mitternacht (US-Zeit) nichts mehr. Es entstehen dabei **keine Kosten**.

## Aufbau
| Datei | Inhalt |
|---|---|
| `index.html`, `css/style.css` | Oberfläche |
| `js/logik.js` | Rechenlogik ohne Firebase (Statistik, Excel-Aufbau, Import), getestet |
| `js/app.js` | Anmeldung, Live-Daten, Ansichten, Excel-Export und -Import |
| `js/firebase-config.js` | Zugangsdaten des Firebase-Projekts |
| `firestore.rules` | Zugriffsregeln (in die Firebase-Konsole kopieren) |
| `sw.js`, `manifest.webmanifest`, `icons/` | Installierbare App, App-Dateien offline verfügbar |

Daten in Firestore: `config/admin`, `users/{uid}` (Name, E-Mail, Status), `users/{uid}/eintraege/{JJJJ-MM-TT}` (ein Dokument pro Tag, wie eine Zeile der Vorlage) und `nachrichten/{id}`.

Firebase und die Excel-Bibliothek (SheetJS) werden beim Start aus dem Internet geladen. Bereits geladene Einträge bleiben offline sichtbar. Neue Einträge ohne Netz werden übertragen, sobald wieder Verbindung besteht.

**Hinweise zur Excel-Vorlage:** In der Vorlage zählen die Formeln für März und August nur bis zum 30. Der 31.03. und der 31.08. fehlen also. Der Export rechnet jeden Monat bis zum letzten Tag (`DATE(Jahr; Monat+1; 1)` als Grenze). „Gesamt Tage“ zählt die Datumszellen.

## Tests
```bash
node --test tests/logik.test.js                 # Rechenlogik (läuft auch im GitHub-Workflow)
cd tests/regeln && npm install && npm test      # Zugriffsregeln im Firebase-Emulator (Java 25+)
```
Zum Ausprobieren ohne echtes Projekt: `firebase emulators:start --only auth,firestore --project demo-trinkliste` im App-Ordner starten, die Seite über einen lokalen Webserver öffnen und `?emulator` an die Adresse hängen.
