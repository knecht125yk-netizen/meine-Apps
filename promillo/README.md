# Promillo – alkoholreiche Tage

Web-App (PWA) zum Eintragen alkoholreicher Tage, für eine kleine geschlossene Gruppe. Läuft auf iPhone, Android und PC im Browser und lässt sich wie eine App auf den Home-Bildschirm legen. Man braucht keinen App Store und es kostet nichts.

- **Ich:** Tag eintragen (Datum, Anlass, Vorschläge aus früheren Anlässen), ändern, löschen. „Meine Tage“ ist nach Monaten gruppiert und lässt sich monatsweise auf- und zuklappen. Ein Bierglas füllt sich mit den Tagen der Woche. Dazu kommen die Diagramme wie in der Excel-Vorlage („Anzahl der Tage“ pro Monat in den Monatsfarben der Vorlage, Wochentage), eine große Jahreszahl (Tage im gewählten Jahr mit Vergleich zum Vorjahr), Kennzahlen (Ø pro Woche und Ø pro Monat mit einer Nachkommastelle) und persönliche Erfolge (z. B. „Eine Woche Pause“). Über die Jahresleiste oben lassen sich alle Jahre anschauen. Optional lassen sich pro Tag die Getränke antippen (🍺 Bier, 🍷 Wein, 🥂 Sekt, 🥃 Schnaps, 🍹 Cocktail, 🍸 Longdrink; jedes Antippen zählt eins hoch) und ein Erinnerungsfoto anhängen. Das Foto wird verkleinert direkt in Firestore gespeichert, ohne Firebase Storage, deshalb reicht der kostenlose Tarif. Das laufende Jahr sieht nur man selbst.
- **Schnell-Eintrag:** Unter Profil → „📲 Schnell-Eintrag aufs Handy“ steht eine Anleitung. Auf Android lange auf das Promillo-Symbol drücken, dort erscheint „Heute eintragen“, das man auf den Startbildschirm ziehen kann. Auf dem iPhone geht es per Kurzbefehl mit dem Link `index.html?schnell`, auch als Widget auf Home- und Sperrbildschirm.
- **Crew:** Das laufende Jahr der anderen ist **verschwommen**: Man sieht die Form ihrer Diagramme, aber keine Zahlen und keine Liste. **Abgeschlossene Jahre sind ab dem 1. Januar (deutsche Zeit) für die ganze Crew offen**: große Gesamtzahl, echte Diagramme und die Liste mit Anlass, Menge und Foto. Dazu Platz im Ranking, Urkunden und Erfolge.
- **Ranking:** Podest für diesen Monat, den letzten Monat und dieses Jahr, umschaltbar „wenigste“ oder „meiste Tage“. Es zeigt nur Plätze, keine Zahlen.
- **Urkunden:** Sie werden nach jedem abgeschlossenen Monat und Jahr automatisch vergeben. Jede Urkunde lässt sich als Bild teilen.
  - 🐪 Kamel: wenigste Tage
  - 👑 Partykönig/in: meiste Tage
  - 🧘 Pausen-Profi: längste Pause
  - 🎉 Wochenend-Legende: größter Wochenend-Anteil
  - 🔁 Serientäter/in: die meisten Tage am Stück
  - 🎭 Ausreden-Künstler/in: die meisten verschiedenen Anlässe
  - 🧟 Montagsmonster: die meisten Tage von Montag bis Donnerstag
  - 🍻 Freitags-Fan: die meisten Freitage
  - ⚡ Frühstarter/in: der früheste erste Tag im Zeitraum
  - 🐌 Spätzünder/in: der späteste erste Tag im Zeitraum
  - 🚀 Durchstarter/in: mindestens 2 Tage weniger als im Vormonat
  - 📈 Absturz: mindestens 2 Tage mehr als im Vormonat
  - 🎯 Uhrwerk: höchstens 1 Tag Unterschied zum Vormonat
  - ✍️ Ehrlichkeits-Award: der größte Anteil an Tagen, die noch am selben Tag eingetragen wurden

  Eine Urkunde gibt es nur, wenn mindestens zwei Leute mitmachen und nicht alle gleich gut sind. Im Ranking erklärt „Was bedeuten die Urkunden?“ alle Urkunden. „Wer liegt gerade vorne?“ zeigt für den laufenden Monat einen Zwischenstand, also wer die Urkunde bekäme, wenn der Monat jetzt zu Ende wäre.
- **Anlass ist Pflicht:** Ohne Anlass lässt sich kein Tag speichern. Beim Import bekommen Tage ohne Anlass den Text „nicht angegeben“.
- **Erfolge:** 3, 5, 7, 10 und 14 Tage Pause, eine ganze Woche Montag bis Sonntag ohne, ein Wochenende Freitag bis Sonntag ohne, ein Monat mit höchstens 4 Tagen.
- **Chat:** Nachrichten an die Gruppe, Schnell-Emojis, ein roter Punkt bei neuen Nachrichten.
- **Admin:** Anfragen freigeben oder ablehnen, Mitglieder sperren oder entfernen. Dort liegen auch der **Excel-Export** und der **Excel-Import für Mitglieder**. Außerdem kann der Admin bei einem Mitglied alle Tage eines Jahres löschen, etwa wenn ein Import danebenging. Der Excel-Export enthält außer den Jahresblättern aus der Vorlage, wenn vorhanden, die Blätter **Getränke** (Tage mit Menge oder Foto, mit Summen), **Urkunden** und **Fotos** (die Bilder eingebettet).
- **Excel:**
  - Der Export nutzt die Original-Vorlage `vorlage/alkoholreiche_Tage.xlsx` mit Formatierung, Monatsfarben, Formeln und Diagramm. Eine Person ergibt ein Blatt pro Jahr; „Alle“ ergibt ein Blatt pro Person.
  - Importieren kann jede/r die eigene alte Excel-Liste, auch mit mehreren Jahren. Jedes Blatt wird gelesen, aus Spalte A das Datum und aus Spalte C der Anlass.
  - Steht im Blattnamen oder in der Titelzeile ein Jahr (z. B. „2024“ oder „alkoholreiche Tage 2024“), gilt dieses Jahr. In Excel ohne Jahreszahl getippte Daten („6.1.“) haben nämlich das Jahr, in dem sie eingetippt wurden.
  - Vor dem Speichern zeigt die App, wie viele Tage pro Jahr erkannt wurden.
  - Ging ein Import daneben: Unter „Ich“ das Jahr wählen, auf „Alle Tage … löschen“ tippen und zur Bestätigung die Jahreszahl eintippen. Danach neu importieren.
- Animationen: Konfetti beim Eintragen, wachsende Balken, ein Podest, glänzende Urkunden. Bei „Bewegung reduzieren“ im System sind sie aus.

Adresse nach dem Veröffentlichen: `https://knecht125yk-netizen.github.io/meine-Apps/promillo/`

## Wer darf was

| | sieht | schreibt |
|---|---|---|
| nicht angemeldet / angefragt / gesperrt | nichts | nichts |
| freigegebenes Mitglied | die **eigene** Liste genau; von den anderen die abgeschlossenen Jahre komplett, im laufenden Jahr nur verschwommene Formen; Plätze, Urkunden, Erfolge; Chat | nur in die eigene Liste, eigenes Profil, Chat |
| Admin | zusätzlich alle Listen genau (für Ranking, Urkunden und Excel-Export) | gibt frei, sperrt, entfernt; berechnet Ranking und Urkunden |

Ranking und Urkunden berechnet die App des Admins. Veröffentlicht werden nur Plätze und Urkunden, keine Zahlen. Neue Einträge der anderen fließen ins Ranking ein, sobald der Admin die App das nächste Mal offen hat.

Wer sich als Erstes in der App als Admin festlegt, ist Admin. Danach geht das in der App nicht mehr. Ändern lässt es sich nur in der Firebase-Konsole: Dokument `config/admin` löschen, dann kann sich jemand neu festlegen.

Das prüft nicht die App, sondern Firebase selbst über die Regeln in [`firestore.rules`](firestore.rules). Auch wer am Code herumspielt, kommt ohne Freigabe nicht an die Daten.

## Einmalig einrichten (ca. 10 Minuten)

### 1. Firebase-Projekt anlegen (kostenlos, ohne Kreditkarte)
1. <https://console.firebase.google.com> öffnen und mit dem Google-Konto anmelden.
2. **Projekt erstellen** wählen, als Namen z. B. `Promillo` eingeben. Google Analytics wird nicht gebraucht und kann aus bleiben.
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
1. In der **Projektübersicht** auf das Symbol **`</>`** (Web) klicken, einen Namen eingeben (z. B. `Promillo`) und auf „App registrieren“ klicken. Firebase Hosting wird **nicht** gebraucht.
2. Angezeigt wird ein Block `const firebaseConfig = { apiKey: "…", authDomain: "…", … }`. Diese Werte in [`js/firebase-config.js`](js/firebase-config.js) eintragen (oder Claude schicken).
   Die Werte sind **nicht geheim**: Jede Firebase-Web-App liefert sie im Quelltext mit. Geschützt wird über die Regeln aus Schritt 3.

### 5. Starten
1. Die Änderung in den Standard-Branch übernehmen. GitHub Pages veröffentlicht dann automatisch (siehe Haupt-README).
2. Die App öffnen, **Konto anlegen** und **„Mich als Admin festlegen“** antippen.
3. Im Admin-Bereich über **„Link kopieren / teilen“** die anderen einladen. Sie legen ein Konto an und erscheinen dann bei dir unter **Anfragen**.

## Abgemeldet oder Passwort vergessen
- Die Anmeldung bleibt auf dem Gerät gespeichert. Abgemeldet wird man nur über „Abmelden“, durch Löschen der Browserdaten oder auf einem neuen Gerät. Achtung, iPhone: Die App auf dem Home-Bildschirm hat einen eigenen Speicher, dort meldet man sich einmal extra an.
- **Passwort vergessen:** Auf der Anmeldeseite die E-Mail eintragen und „Passwort vergessen“ tippen. Firebase schickt dann einen Link zum Setzen eines neuen Passworts. Kommt nichts an, im Spam-Ordner nachsehen.
- **Admin hilft:** Im Admin-Bereich steht bei jedem Mitglied „🔑 Passwort“. Damit geht dieselbe E-Mail an die Person raus. Passwörter selbst sieht niemand, auch der Admin nicht.
- Wer sich mit Google anmeldet, hat bei Promillo kein Passwort. Einfach wieder „Mit Google anmelden“.
- Die Freigabe hängt am Konto. Nach dem Zurücksetzen ist man also sofort wieder drin, ohne neue Freigabe.

## Auf dem Handy installieren
- **iPhone:** Den Link in **Safari** öffnen, auf **Teilen** und dann **„Zum Home-Bildschirm“** tippen.
- **Android:** Den Link in **Chrome** öffnen, im Menü ⋮ **„App installieren“** bzw. „Zum Startbildschirm hinzufügen“ wählen.

Tipp fürs iPhone: In der Home-Bildschirm-App klappt die Anmeldung mit **E-Mail und Passwort** am zuverlässigsten. „Mit Google anmelden“ funktioniert dort nicht immer.

## Grenzen des Gratis-Tarifs
Der Spark-Tarif erlaubt pro Tag 50.000 Lesevorgänge und 20.000 Schreibvorgänge. Beim Öffnen liest die App alle Einträge der Gruppe. Bei 10 Personen mit je 150 Tagen sind das rund 1.500 Lesevorgänge, also über 30 App-Starts am Tag für die ganze Gruppe. Ist das Limit erreicht, geht bis Mitternacht (US-Zeit) nichts mehr. Es entstehen dabei **keine Kosten**.

## Nach einem Update der Regeln
Wenn sich `firestore.rules` ändert, muss der neue Inhalt einmal in der Firebase-Konsole eingefügt werden: Firestore → Reiter **Regeln** → alles ersetzen → **Veröffentlichen**.

## Aufbau
| Datei | Inhalt |
|---|---|
| `index.html`, `css/style.css` | Oberfläche |
| `js/logik.js` | Rechenlogik ohne Firebase (Statistik, verschwommene Formen, Erfolge, Ranking, Urkunden, Import), getestet |
| `js/excel.js`, `vorlage/alkoholreiche_Tage.xlsx` | Excel-Export: füllt die Original-Vorlage, kopiert Blatt und Diagramm pro Jahr/Person, getestet |
| `js/lib/fflate.js` | Zip-Bibliothek (MIT-Lizenz) für die xlsx-Datei |
| `js/app.js` | Anmeldung, Live-Daten, Ansichten, Animationen, Excel-Import und -Export |
| `js/firebase-config.js` | Zugangsdaten des Firebase-Projekts |
| `firestore.rules` | Zugriffsregeln (in die Firebase-Konsole kopieren) |
| `sw.js`, `manifest.webmanifest`, `icons/` | Installierbare App, App-Dateien offline verfügbar |

Daten in Firestore:
- `config/admin`
- `config/auswertung`: Plätze und Urkunden
- `users/{uid}`: Name, E-Mail, Status, Emoji
- `users/{uid}/eintraege/{JJJJ-MM-TT}`: ein Dokument pro Tag, wie eine Zeile der Vorlage. Dazu kommt die Erstellzeit `erstellt`, die nach dem Anlegen nicht mehr geändert werden kann.
- `users/{uid}/eintraege/{JJJJ-MM-TT}`: Datum, Anlass, optional `menge` (z. B. `{ bier: 3 }`) und `bild: true`
- `users/{uid}/bilder/{JJJJ-MM-TT}`: Erinnerungsfoto als verkleinertes JPEG (Data-URL, unter 900 KB)
- `profile/{uid}`: verschwommene Formen (Werte 0 bis 1 relativ zum eigenen Höchstwert) und die Erfolge
- `nachrichten/{id}`

Firebase wird beim Start aus dem Internet geladen, SheetJS (nur für den Import) beim ersten Import. Bereits geladene Einträge bleiben offline sichtbar. Neue Einträge ohne Netz werden übertragen, sobald wieder Verbindung besteht.

**Hinweise zur Excel-Vorlage:** In der ursprünglichen Datei zählten die Formeln für März und August nur bis zum 30., und sie waren fest auf 2026 eingestellt. Der Export setzt die Monatsformeln für das jeweilige Jahr und zählt bis zum letzten Tag (`DATE(Jahr; Monat+1; 1)` als Grenze). Bei mehr als 188 Tagen werden Zeilen im Stil der Vorlage angehängt. Am Diagramm stehen jetzt die Monatsnamen. Außerdem sind zwei Tippfehler korrigiert („Wochendurchschnitt“, „Anzahl der Tage“). Aus der Vorlage entfernt wurden der Name des Erstellers und der OneDrive-Pfad.

## Tests
```bash
node --test tests/logik.test.js tests/excel.test.js   # Logik und Excel-Export (laufen auch im GitHub-Workflow)
cd tests/regeln && npm install && npm test      # Zugriffsregeln im Firebase-Emulator (Java 25+)
```
Zum Ausprobieren ohne echtes Projekt: `firebase emulators:start --only auth,firestore --project demo-promillo` im App-Ordner starten, die Seite über einen lokalen Webserver öffnen und `?emulator` an die Adresse hängen.
