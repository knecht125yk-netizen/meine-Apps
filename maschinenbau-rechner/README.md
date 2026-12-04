# EngineeringCenter

*© 2026 Yannick Knecht*

Festigkeitsberechnungen für den Maschinenbau mit sichtbarem Rechenweg. Jede Formel wird als Formel angezeigt, Ergebnisse aktualisieren sich live, und die komplette Rechnung lässt sich als **PDF** oder **Word (.docx)** exportieren.

## Funktionen

| Bereich | Inhalt |
|---|---|
| **Biegung** | **Balkenbiegung** nach Euler-Bernoulli: 6 Lagerungen (Träger auf 2 Stützen, Kragträger, beidseitig eingespannt, eingespannt + gestützt, Überhangträger, Träger mit zwei Kragarmen) mit insgesamt 40 Lastfällen – Auswahl über Kategorie-Chips und Bildkacheln. Querschnitte Rechteck, Rund, Rohr, Rechteckrohr, I-Profil, Normprofile (IPE, HEB, I, U, Hohlprofile) oder direkte Eingabe; Werkstoffe mit dickenabhängiger Streckgrenze; Eigengewicht wahlweise. Auflagerkräfte/Einspannmomente, M_max, Biegespannung, Spannungs- und Durchbiegungsnachweis, interaktives Diagramm mit Querkraft-, Momenten- und Biegelinie |
| **Knickung** | 4 Eulerfälle, Knicklänge, Trägheitsradius, **Schlankheitsgrad λ**, Euler (elastisch), **Tetmajer** bzw. Johnson-Parabel (unelastisch), Begrenzung auf Re, Knickspannungsdiagramm |
| **Zug / Druck** | Spannung, Dehnung, Längenänderung |
| **Torsion** | Voll- und Hohlwelle: τ_t, Verdrehwinkel, Schubspannungsverteilung |
| **Schub / Abscheren** | Abscheren (n Scherflächen), Querkraftschub (Rechteck, Rund, Rohr, I/U-Steg) |
| **Flächenpressung** | ebene und projizierte Fläche, erforderliche Länge |
| **Vergleichsspannung** | von Mises (GEH), Hauptspannungen, Mohrscher Kreis |
| **Schrauben** | M3 bis M30, Festigkeitsklassen 4.6 bis 12.9: Klemmkraft, Vorspannkraft, F_M,zul, Anziehdrehmoment |
| **Wellen** | Biegung und Torsion (P, n → M_t), Vergleichsspannung, Mindestdurchmesser |
| **Passfedern** | DIN 6885 Form A mit automatischer Maßwahl, Flächenpressung, erforderliche Länge |
| **Zahnräder** | Stirnradpaar gerade/schräg verzahnt (Modul nach DIN 780): Teil-, Kopf-, Fußkreise, Achsabstand, Profil- und Sprungüberdeckung, Umfangs-, Radial- und Axialkraft, **Zahnfuß- und Flankentragfähigkeit** (vereinfacht nach DIN 3990) für Ritzel und Rad, eigene Zahnrad-Werkstofftabelle (σ_Hlim, σ_Flim), Skizze des Radpaars |
| **Pneumatikzylinder** | doppeltwirkend, Auswahl nach **Baureihe**: Festo DSBC / SMC CP96 (ISO 15552), Festo ADN / SMC C55 (ISO 21287, kompakt), Festo DSNU / SMC C85 (ISO 6432, rund), SMC CQ2 oder eigene Abmessungen. Kolben- und Ringfläche, Aus- und Einfahrkraft, **benötigte Anzahl Zylinder**, Luftverbrauch, kompakte Kraftübersicht der Baureihe beim eingestellten Druck |
| **Hydraulikzylinder** | doppeltwirkend, Baureihe Rexroth CDT3 / Parker HMI (ISO 6020-2, kleine oder große Stange), ISO 3320 typisch oder eigene Abmessungen (z. B. HEISS, Hänchen): Kräfte, Anzahl, Geschwindigkeiten, Hubzeiten, Leistung, Ölvolumen |
| **Auflagerkräfte (4 Auflager)** | Rahmen, Maschine oder Platte auf vier Füßen: Eigengewicht im Schwerpunkt plus bis zu 20 Zusatzlasten (kg, N oder kN). Annahme **steifer Rahmen** (gleich nachgiebige Auflager) oder **weicher Rahmen** (Hebelgesetz je Richtung). Erkennt **Abheben** (dann statisch bestimmt auf 3 Auflagern) und **Kippen**, optional verankerte Auflager und Prüfung gegen zulässige Last je Fuß. Draufsicht mit Vorschau beim Überfahren; ein Klick setzt die Lage von Last 1 |
| **Träger mit mehreren Lasten** | Einfeldträger (Lager frei platzierbar, also auch mit Kragarmen) oder **Durchlaufträger über drei Lager**, bis zu 4 Einzellasten plus Streckenlast. Auflagerkräfte, Querkraft-, Momenten- und Biegelinie in einem Diagramm, Spannungsnachweis |
| **Schwerpunkt** | Gesamtmasse und Gesamtschwerpunkt (x, y, z) aus bis zu 6 Teilen; Bohrungen/Ausschnitte mit negativem Wert. Draufsicht mit Lage von S |
| **Anschlagmittel** | 1–4 Stränge unter Neigungswinkel: Strangkraft, Neigungsfaktor und erforderliche Tragfähigkeit nach EN 818-4 / EN 1492, Prüfung gegen WLL |
| **Wälzlager** | Rillenkugel-, Schrägkugel-, Zylinderrollen-, Kegelrollen-, Pendelrollen- und Axiallager: äquivalente Belastung, **L10, L10h und erweiterte Lebensdauer** (DIN ISO 281, a1, a_ISO), statische Sicherheit, erforderliche Tragzahl, Lebensdauer-Kennlinie |
| **Passungen** | **Passungsrechner nach ISO 286** (Nennmaß 1 … 500 mm): bewährte Passungen nach Einheitsbohrung/Einheitswelle mit Anwendungsbeispielen (Auswahl über Kategorie-Chips und Kacheln mit Toleranzfeld-Bild) oder Bohrung und Welle frei wählen – alle Grundabmaße A … ZC / a … zc mit IT1 … IT18 oder eigene Abmaße. Abmaße, Grenzmaße, Toleranzen, Höchst-/Mindestspiel bzw. -übermaß, Passtoleranz, Passungsart und interaktives Toleranzfeld-Diagramm |
| **Pressverband** | DIN 7190 (elastisch): Übermaß aus ISO-Passung oder direkt, Glättung, Fugendruck, übertragbares Moment und Axialkraft, Spannungen in Nabe und Welle, Fügetemperatur |
| **Schweißnähte** | Kehlnaht ein-/beidseitig und Stumpfnaht unter Normalkraft, Querkraft und Biegung: Nahtspannungen und vereinfachter Nachweis nach EN 1993-1-8 |
| **Federn** | Zylindrische Druck- und Zugfedern (EN 13906-1): Federrate, Kraft, korrigierte Schubspannung, zulässige Spannung des Federdrahts, Blocklänge, Hinweis auf Knickgefahr, Federkennlinie |
| **Riemen- & Kettentrieb** | Keilriemen, Zahnriemen, Rollenketten (DIN 8187): Übersetzung, Riemenlänge bzw. Gliederzahl, angepasster Achsabstand, Umschlingungswinkel, Geschwindigkeit, Kräfte und Wellenbelastung |
| **Motorauslegung** | Hubwerk, Fahrantrieb oder Förderband: Kräfte, Leistung beim Anfahren und konstant, Drehmoment, **Getriebeübersetzung**, Motorvorschlag aus der IEC-Reihe, Bewegungsprofil (Geschwindigkeit und Leistung über der Zeit) |
| **Massenträgheit & Hochlauf** | Vollzylinder, Hohlzylinder, Kugel, Quader, Punktmasse: Trägheitsmoment, Reduktion über das Getriebe, kinetische Energie, **Hochlaufzeit** und Trägheitsverhältnis |
| **Gewindetrieb** | Trapezgewindespindel (Tr 10×2 … Tr 60×9): Antriebsmoment, Wirkungsgrad, Selbsthemmung, Flächenpressung – oder Kugelgewindetrieb: Moment, Leistung, Lebensdauer |
| **Rohrleitungen** | Strömungsgeschwindigkeit, Reynoldszahl, Rohrreibung (laminar/Colebrook), Druckverlust in Rohr und Einzelwiderständen, Verlustleistung, empfohlener Innendurchmesser je Leitungsart |
| **Hydrospeicher** | Blasen-/Membranspeicher isotherm oder adiabat: Vorfülldruck, erforderliches Volumen und Normgröße, Ölvolumen über dem Druck |
| **Schnittwerte** | Drehen, Fräsen, Bohren mit Richtwerten für Bau- und Vergütungsstahl, Edelstahl, Grauguss, Aluminium, Messing und Kunststoff: Drehzahl, Vorschubgeschwindigkeit, Zeitspanvolumen, Schnittkraft (kc nach Kienzle), Leistung, Hauptzeit |
| **Blech biegen** | Gestreckte Länge (Zuschnitt) von L-Winkeln, U- und Z-Profilen nach DIN 6935 mit Korrekturfaktor k und Ausgleichswert v |
| **Wärmeausdehnung** | Längen- und Durchmesseränderung für 14 Werkstoffe, Wärmespannung bei Behinderung, Vergleich zweier Werkstoffe |
| **Profile & Bleche (Gewicht)** | IPE, HEA, HEB, UPN sowie Flach-, Rund-, Vierkantstahl, Rohre, Winkel und Bleche: Querschnitt, Metergewicht, Masse, Flächenmomente der Normprofile |
| **Flächen** | Kreis, Kreisring, Quadrat, Rechteck, Dreiecke (Grundseite/Höhe, drei Seiten nach Heron, rechtwinklig mit Winkeln), Trapez, Parallelogramm, Raute, Kreisausschnitt, Kreisabschnitt, Ellipse, Langloch, regelmäßiges Vieleck, Sechskant (Schlüsselweite): Fläche, Umfang und weitere Maße mit bemaßter Skizze |
| **Körper (Volumen & Masse)** | Rundstab, Rohr, Quader/Platte, Würfel, Vierkantrohr, Sechskantstab, Kugel, Kegel, Kegelstumpf, Pyramide, Torus/O-Ring: Volumen (auch in Litern), Oberfläche, Masse und Gewichtskraft für 18 Werkstoffe oder eigene Dichte, mit Stückzahl. 3D-Skizze mit verdeckten Kanten |
| **Einheiten umrechnen** | Kraft/Gewicht (mit wählbarem g), Druck, Länge, Fläche, Volumen, Masse, Zeit, Geschwindigkeit, Beschleunigung, Drehzahl/Frequenz (1/min, 1/s, Hz, rad/s), Drehmoment, Leistung (W, kW, PS, hp …), Energie/Arbeit, Temperatur (°C, K, °F), Winkel, Volumenstrom, Dichte, Viskosität (kinematisch und dynamisch), Flächenträgheitsmoment – jeweils mit Tabelle aller Einheiten |
| **Flächenträgheitsmomente** | Rechteck, Rund, Rohr, I-Profil, U-Profil (mit Querschnittsskizze) |
| **Sicherheitsnachweis** | allgemeiner Nachweis gegen Re oder Rm |
| **Werkstofftabelle** | 14 gängige Stähle und Aluminiumlegierungen mit E, G, Re/Rp0,2, Rm, ν, ρ, Tetmajer-Werten |

Die Oberfläche ist nach Themen gruppiert (Grundbeanspruchungen, Festigkeit & Stabilität, Statik, Maschinenelemente, Antriebstechnik, Fluidtechnik, Werkstatt, Geometrie, Hilfsmittel, Querschnitte & Werkstoffe). Jede Eingabe hat **Schieberegler und Zahlenfeld**. Bei Kräften und Längen arbeitet der Regler logarithmisch, damit man große Bereiche gut einstellen kann. Oben rechts auf jeder Seite stehen die Buttons **PDF exportieren** und **Word exportieren**. Der Export enthält Eingaben, Formeln, eingesetzte Werte, Zwischenergebnisse, den Nachweis und das Diagramm. Im Export-Dialog lassen sich **Projekt**, **Bauteil / Position** und **Bearbeiter** (jeweils optional) eintragen sowie **Bilder oder Dateien anhängen**: Bilder werden im Bericht eingefügt, PDF-Dateien beim PDF-Export hinten angehängt, andere Dateien in das PDF eingebettet (Word listet sie nur auf).

## Bedienung

- **Startseite:** Beim Start erscheinen alle Bereiche nach Kategorien, darüber die zuletzt verwendeten.
- **Erklärungen:** Mit der Maus über ein Formelzeichen fahren (Web: jedes einzelne Zeichen, Desktop: die ganze Formel) zeigt, wofür es steht. Felder mit Abkürzungen haben ein **ⓘ** mit Erklärung. Im Export gibt es zusätzlich eine Tabelle „Formelzeichen“.
- **Rechenweg:** Auf allen Seiten stehen oben die wichtigsten Ergebnisse als Kacheln. Der ausführliche Rechenweg ist eingeklappt und lässt sich bei Bedarf aufklappen. Beim Export wird gefragt, welche Teile hinein sollen (Eingaben, Ergebnis, Rechenweg, Tabelle, Diagramm, Hinweise, Formelzeichen); die Auswahl wird je Seite gemerkt.
- **Export:** Logo und Name im Kopf, „Seite X von Y“ in der Fußzeile.

## Eigene Standardwerte und Einstellungen

Oben in der Eingabekarte jeder Seite:

| Knopf | Wirkung |
|---|---|
| **★ Als Standard speichern** | Die aktuellen Eingaben werden zum eigenen Standard dieser Seite (z. B. „bei uns immer 6 bar, Ø 63, Zuschlag 1,4“). |
| **Zurücksetzen** | Setzt die Eingaben auf den eigenen Standard bzw., wenn keiner gespeichert ist, auf die Werkseinstellung. |
| **Werkseinstellung** | Löscht den eigenen Standard und setzt die im Programm hinterlegten Werte (nur sichtbar, wenn ein eigener Standard existiert). |

Zusätzlich merkt sich der Rechner automatisch die **zuletzt verwendeten Eingaben** jeder Seite und den Projektnamen.

- **Desktop-App:** gespeichert in `einstellungen.json` im Benutzerordner der App (Windows: `%APPDATA%\EngineeringCenter`). Einstellungen aus der früheren Version „Maschinenbau-Rechner“ werden beim ersten Start automatisch übernommen.
- **Web-Version:** gespeichert im Browser. Wird dort „Browserdaten löschen“ ausgeführt (manche Firmen-PCs machen das beim Abmelden), sind sie weg.
- **Einstellungen sichern / Laden** (unten in der Seitenleiste) speichert alles in eine Datei und lädt sie wieder: als Backup, für einen anderen PC und **zwischen Web-Version und Desktop-App** (gleiches Format). Beim Laden werden nur gültige Werte übernommen.

## Starten

**Variante A: online im Browser (ohne Installation)**
Der Rechner läuft auch als Webseite, z. B. am Firmen-PC, auf dem nichts installiert werden darf:
`https://knecht125yk-netizen.github.io/meine-Apps/maschinenbau-rechner/`

- Funktionen, Formeln, Diagramme und PDF/Word-Export sind identisch mit der Desktop-Version. Im Browser läuft dieselbe Python-Rechenlogik mit [Pyodide](https://pyodide.org).
- **Alle Eingaben bleiben im Browser.** Gerechnet wird lokal auf dem eigenen Rechner, es werden keine Werte an einen Server geschickt.
- Beim ersten Aufruf werden einmalig ca. 13 MB geladen (Start nach wenigen Sekunden). Der erste Export lädt noch matplotlib und die PDF-/Word-Bibliotheken nach (einige Sekunden), danach geht es schnell.
- Alles liegt selbst gehostet auf GitHub Pages; die Seite lädt nichts von fremden Servern (CDNs) nach. Das ist wichtig für Firmennetze mit Filter.
- Die Eingaben jeder Seite und der Projektname werden im Browser gespeichert. „Zurücksetzen“ stellt die Standardwerte wieder her.
- **Interaktive Diagramme** (auch in der Desktop-App): Mit der Maus über das Diagramm fahren zeigt die Werte an der jeweiligen Stelle (z. B. Moment, Durchbiegung und Spannung an jeder Stelle des Trägers). Mehrere Diagramme sind kleine Simulationen: Der Träger biegt sich unter der Last durch und färbt sich nach der Spannung, der Knickstab baucht aus, die Welle verdreht sich, die Zahnräder drehen im richtigen Übersetzungsverhältnis, der Zylinder fährt aus und ein, und beim Mohrschen Kreis lässt sich der Schnittwinkel mit der Maus wählen. Bei den Zylindern kann man eine Baugröße direkt im Diagramm anklicken. Mit „Pause“ hält die Animation an. Wer im Betriebssystem „Bewegung reduzieren“ eingestellt hat, sieht feste Bilder.
- Benötigt einen aktuellen Browser (Edge, Chrome, Firefox oder Safari).

Die Seite veröffentlicht der Workflow `.github/workflows/pages.yml` (siehe unten: *Web-Version*).

**Variante B: fertige .exe**
1. Auf GitHub den Tab **Actions** öffnen und den Workflow **„Windows-Apps bauen“** wählen.
2. Den neuesten erfolgreichen Lauf öffnen und unten bei *Artifacts* **EngineeringCenter** herunterladen.
3. ZIP entpacken und `EngineeringCenter.exe` starten. Windows SmartScreen fragt evtl. nach; dann auf „Weitere Informationen“ und „Trotzdem ausführen“ klicken.

**Variante C: aus dem Quellcode (Python 3.11+)**
```bash
cd maschinenbau-rechner
pip install -r requirements.txt
python app.py
```

Tests: `python -m pytest`

## Web-Version

| Datei | Aufgabe |
|---|---|
| `web/index.html`, `web/style.css`, `web/app.js` | Oberfläche im Browser (Navigation, Eingaben, Ergebnis, Export-Knöpfe) |
| `mbrechner/diagramme.js` | interaktive, animierte SVG-Diagramme (Maus-Werte, Simulationen, weiche Übergänge) – gemeinsam für Web und Desktop |
| `mbrechner/animation.py` | Desktop: führt `diagramme.js` mit Qts JavaScript-Engine aus und zeichnet das SVG mit QtSvg |
| `mbrechner/einstellungen.py` | letzte Eingaben, eigene Standards, Sichern/Laden (Format wie Web-Version) |
| `web/worker.js` | startet Pyodide im Hintergrund (Web Worker), damit die Oberfläche flüssig bleibt |
| `web/bruecke.py` | Python-Brücke zwischen Oberfläche und `mbrechner` (JSON rein, JSON/SVG/Datei raus) |
| `web/bauen.py` | baut die fertige Seite: kopiert Pyodide, KaTeX, reportlab und python-docx (feste Versionen mit Prüfsummen) |
| `mbrechner/seiten.py` | Seiten- und Eingabedefinitionen, gemeinsam für Desktop und Web |

Lokal bauen und ansehen:
```bash
python web/bauen.py ../_site/maschinenbau-rechner
python -m http.server -d ../_site 8000     # dann http://localhost:8000/maschinenbau-rechner/
```
Neue Rechnungen werden nur einmal in `formeln.py` und `seiten.py` angelegt und erscheinen automatisch in beiden Versionen.

## Annahmen und Grenzen
- Einheiten: N, mm, N/mm². Momente werden in N·m eingegeben.
- Biegung erfolgt um die y-Achse (Profil „hochkant“), bei Normprofilen wahlweise um die z-Achse. Die Balkenbiegung wird für jeden Lastfall numerisch gelöst (linear-elastisch, kleine Verformungen, ohne Schubverformung) und für die Standardfälle mit den Lehrbuchformeln gegengeprüft.
- Werkstoffwerte sind typische Mindestwerte für Nenndicken ≤ 16 mm. Für verbindliche Auslegungen gelten die Norm bzw. das Datenblatt.
- Tetmajer-Geraden sind nur für S235 (310 − 1,14·λ) und E295/E335 (335 − 0,62·λ) hinterlegt. Für alle anderen Werkstoffe wird im unelastischen Bereich die **Johnson-Parabel** verwendet. Kurze Stäbe werden auf Re begrenzt.
- Torsion wird nur für Kreis- und Kreisringquerschnitte berechnet, weil es für Rechteck, I- und U-Profile keine einfache geschlossene Formel gibt.
- Die Schraubenberechnung ist vereinfacht nach VDI 2230 (Kraftverhältnis Φ = 0, kein Setzen, keine Temperatureinflüsse, D_Km ≈ 1,3·d) und ersetzt keinen vollständigen VDI-Nachweis.
- Wellen werden statisch nachgewiesen. Ein Dauerfestigkeitsnachweis nach DIN 743 ist nicht enthalten.
- Zahnräder: Evolventen-Nullverzahnung (x = 0, α_n = 20°), Kopffaktor Y_FS als Näherungsformel, Y_ST = 2, Breiten- und Stirnfaktoren K_Hβ, K_Fβ, K_Hα, K_Fα = 1, Lebensdauer-, Schmier- und Rauheitsfaktoren = 1. Kv wird als Eingabe vorgegeben. Werkstoffwerte σ_Hlim/σ_Flim sind Richtwerte der Qualität MQ. Für verbindliche Getriebeauslegungen DIN 3990 bzw. ISO 6336 vollständig anwenden.
- Zylinder-Baureihen: Die Kolben- und Stangendurchmesser der Normreihen (ISO 15552, ISO 21287, ISO 6432, ISO 6020-2) sind durch die Norm festgelegt; Festo DSBC/ADN/DSNU, SMC CP96/C55/C85, Rexroth CDT3 und Parker HMI sind danach gebaut. SMC CQ2 und „ISO 3320 typisch“ sind Richtwerte. Sondervarianten (z. B. verstärkte Kolbenstange, Kurzhub) im Herstellerkatalog prüfen und bei Bedarf „Eigene Abmessungen“ verwenden.
- Zylinder: doppeltwirkend, statische Kraft F = p · A · η (Reibung über den Wirkungsgrad), ohne Gegendruck, Massenkräfte und Endlagendämpfung. Luftverbrauch in Normlitern (1,013 bar), ohne Totvolumen und Leitungen. Die Kolbenstangen der Hydraulikzylinder sind typische Werte. Hersteller verwenden teils andere Durchmesser. Bei langem Hub die Kolbenstange zusätzlich auf Knickung prüfen.
- I- und U-Profile werden parametrisch ohne Ausrundungsradien gerechnet, die Werte liegen daher leicht unter den Tabellenwerten.
