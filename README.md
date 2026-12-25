# Meine Apps

Sammlung kleiner Programme. Jede App liegt in einem eigenen Ordner und hat dort eine eigene README mit Anleitung und den getroffenen Annahmen.

| App | Plattform | Kurzbeschreibung |
|---|---|---|
| [EngineeringCenter](maschinenbau-rechner/) | Windows (.exe) **und** Web (Browser, ohne Installation) | Biegung, Knickung, Zug/Druck, Torsion, Schub, Flächenpressung, von Mises, Schrauben, Wellen, Passfedern, Zahnräder, Pneumatik- und Hydraulikzylinder (Festo, SMC, Rexroth, Parker), Wälzlager, ISO-Passungen, Pressverband, Schweißnähte, Federn, Riemen-/Kettentrieb, Motorauslegung, Massenträgheit, Gewindetrieb, Rohrleitungen, Hydrospeicher, Auflagerkräfte, Träger mit mehreren Lasten, Schwerpunkt, Anschlagmittel, Schnittwerte, Blech biegen, Wärmeausdehnung, Profilgewichte, Flächen, Volumen & Masse von Körpern, Einheiten-Umrechnung, Profile, Werkstoffe. Formeln werden angezeigt, Export als PDF und Word |
| [TechHub](techhub/) | Web (Browser, ohne Installation) | Nachschlagewerk für die Konstruktion: Regel-, Fein- und Zollgewinde, Durchgangs- und Sacklöcher, Schlüsselweiten, Anziehmomente, Passungen ISO 286, Allgemeintoleranzen, Oberflächen, Form & Lage, Werkstoffkennwerte (inkl. 3D-Druck), Härteverfahren, Beschichtungen, Passfedern, Sicherungsringe, Zeichnungsnormen, Schweißsymbole, Einheiten |
| [Teile-Übersicht](teile-uebersicht/) | Web-App / PWA (PC mit Chrome oder Edge) | CAD-Teile im eigenen Ordner durchsuchen, mit Stichwörtern versehen und kurz benennen, mit Vorschaubildern und Favoriten |
| [Kassenbuch & Rechnungen](kassenbuch/) | Windows (.exe) | Kleinunternehmer (§ 19 UStG): Kunden, Artikel, Angebote → Rechnungen, fortlaufende Nummern, Kassenbuch, Export als PDF, CSV und Excel |
| [Programmsperre](programmsperre/) | Windows (.exe) | Sperrt ausgewählte Programme per PIN (nicht den PC), läuft im Infobereich, Autostart |
| [To-Do-Widget](todo-widget/) | Windows (.exe) | Schwebendes Symbol mit ausklappbarer To-Do-Liste (Priorität, Fälligkeit) |
| [Promillo](promillo/) | Web-App / PWA (iPhone, Android, PC) mit Firebase | Alkoholreiche Tage eintragen, Diagramme wie in der Excel, die anderen nur „verschwommen“, Ranking, Urkunden, Chat, Admin gibt frei und exportiert in die Original-Excel-Vorlage |
| [Trainings-App](trainings-app/) | Web-App / PWA (PC + iPhone, offline) | Kopfrechnen, Englisch (Lektionen und Karteikarten), Kommunikationstraining |

## Windows-Programme herunterladen (.exe)
Die EXE-Dateien baut GitHub automatisch, ohne dass am eigenen PC etwas installiert werden muss:
1. Im Repository den Tab **Actions** öffnen.
2. Links den Workflow **„Windows-Apps bauen“** wählen.
3. Den neuesten Lauf mit grünem Haken öffnen und unten bei **Artifacts** die gewünschte App herunterladen (ZIP mit `.exe` und README).
4. Entpacken und starten. Falls Windows SmartScreen warnt: „Weitere Informationen“ und dann „Trotzdem ausführen“, weil die EXE nicht signiert ist.

Der Workflow (`.github/workflows/windows-build.yml`) führt vor dem Bauen die Tests jeder App aus.

## Web-Apps online (GitHub Pages)
Der Workflow `.github/workflows/pages.yml` testet die Web-Apps und veröffentlicht sie gemeinsam über GitHub Pages:

| Adresse | Inhalt |
|---|---|
| `https://knecht125yk-netizen.github.io/meine-Apps/` | Startseite mit Links |
| `…/meine-Apps/maschinenbau-rechner/` | EngineeringCenter im Browser |
| `…/meine-Apps/techhub/` | TechHub |
| `…/meine-Apps/teile-uebersicht/` | Teile-Übersicht |
| `…/meine-Apps/trainings-app/` | Trainings-App |
| `…/meine-Apps/promillo/` | Promillo (braucht einmalig ein Firebase-Projekt, siehe [promillo/README.md](promillo/README.md)) |

**Einmalig einrichten:** im Repository unter **Settings → Pages → Build and deployment → Source** „**GitHub Actions**“ auswählen. Danach wird bei jeder Änderung im Standard-Branch automatisch neu veröffentlicht (oder manuell unter *Actions → Web-Apps testen & veröffentlichen → Run workflow*).

> Das Repository ist öffentlich, damit ist auch die Seite öffentlich erreichbar. Die Rechner speichern oder senden keine Daten an einen Server. Ausnahme ist Promillo: Die App speichert die Einträge im eigenen Firebase-Projekt, und lesen kann sie nur, wer vom Admin freigegeben wurde.

## Entwickeln
Für alle Windows-Apps: Python 3.11+ und `pip install -r requirements.txt` im jeweiligen Ordner, danach `python app.py`. Tests mit `python -m pytest`.
