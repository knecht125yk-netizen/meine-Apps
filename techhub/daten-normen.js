/* TechHub – Normtabellen. Alle Maße in mm, sofern nicht anders angegeben. */

/* ------------------------------------------------------------------ Metrisches ISO-Gewinde (ISO 261 / ISO 724)
   [Bezeichnung, d, P, Kernlochbohrer] */
const GEWINDE_REGEL = [
  ['M1', 1, 0.25, 0.75], ['M1,2', 1.2, 0.25, 0.95], ['M1,4', 1.4, 0.3, 1.1], ['M1,6', 1.6, 0.35, 1.25], ['M2', 2, 0.4, 1.6], ['M2,5', 2.5, 0.45, 2.05],
  ['M3', 3, 0.5, 2.5], ['M4', 4, 0.7, 3.3], ['M5', 5, 0.8, 4.2], ['M6', 6, 1, 5], ['M8', 8, 1.25, 6.8], ['M10', 10, 1.5, 8.5],
  ['M12', 12, 1.75, 10.2], ['M14', 14, 2, 12], ['M16', 16, 2, 14], ['M18', 18, 2.5, 15.5], ['M20', 20, 2.5, 17.5], ['M22', 22, 2.5, 19.5],
  ['M24', 24, 3, 21], ['M27', 27, 3, 24], ['M30', 30, 3.5, 26.5], ['M33', 33, 3.5, 29.5], ['M36', 36, 4, 32], ['M39', 39, 4, 35],
  ['M42', 42, 4.5, 37.5], ['M45', 45, 4.5, 40.5], ['M48', 48, 5, 43], ['M52', 52, 5, 47], ['M56', 56, 5.5, 50.5], ['M60', 60, 5.5, 54.5], ['M64', 64, 6, 58]
];
const GEWINDE_FEIN = [
  ['M3×0,35', 3, 0.35], ['M4×0,5', 4, 0.5], ['M5×0,5', 5, 0.5], ['M6×0,75', 6, 0.75], ['M8×1', 8, 1], ['M10×1', 10, 1], ['M10×1,25', 10, 1.25],
  ['M12×1', 12, 1], ['M12×1,25', 12, 1.25], ['M12×1,5', 12, 1.5], ['M14×1,5', 14, 1.5], ['M16×1,5', 16, 1.5], ['M18×1,5', 18, 1.5], ['M20×1,5', 20, 1.5],
  ['M20×2', 20, 2], ['M22×1,5', 22, 1.5], ['M24×1,5', 24, 1.5], ['M24×2', 24, 2], ['M27×2', 27, 2], ['M30×1,5', 30, 1.5], ['M30×2', 30, 2],
  ['M33×2', 33, 2], ['M36×1,5', 36, 1.5], ['M36×3', 36, 3], ['M39×3', 39, 3], ['M42×3', 42, 3], ['M45×3', 45, 3], ['M48×3', 48, 3],
  ['M52×3', 52, 3], ['M56×4', 56, 4], ['M60×4', 60, 4], ['M64×4', 64, 4]
].map(r => [r[0], r[1], r[2], Math.round((r[1] - r[2]) * 20) / 20]);

/* Zollgewinde: [Bezeichnung, Außen-Ø mm, Gänge/Zoll, Kernloch mm, Art] */
const GEWINDE_ZOLL = [
  ['G 1/8', 9.728, 28, 8.8, 'G'], ['G 1/4', 13.157, 19, 11.8, 'G'], ['G 3/8', 16.662, 19, 15.25, 'G'], ['G 1/2', 20.955, 14, 19, 'G'],
  ['G 5/8', 22.911, 14, 21, 'G'], ['G 3/4', 26.441, 14, 24.5, 'G'], ['G 1', 33.249, 11, 30.5, 'G'], ['G 1 1/4', 41.910, 11, 39, 'G'],
  ['G 1 1/2', 47.803, 11, 45, 'G'], ['G 2', 59.614, 11, 57, 'G'],
  ['R 1/8', 9.728, 28, 8.4, 'R'], ['R 1/4', 13.157, 19, 11.2, 'R'], ['R 3/8', 16.662, 19, 14.75, 'R'], ['R 1/2', 20.955, 14, 18.25, 'R'], ['R 3/4', 26.441, 14, 23.75, 'R'], ['R 1', 33.249, 11, 30, 'R'],
  ['NPT 1/8', 10.287, 27, 8.6, 'NPT'], ['NPT 1/4', 13.716, 18, 11.1, 'NPT'], ['NPT 3/8', 17.145, 18, 14.5, 'NPT'], ['NPT 1/2', 21.336, 14, 17.9, 'NPT'], ['NPT 3/4', 26.670, 14, 23.2, 'NPT'], ['NPT 1', 33.401, 11.5, 29, 'NPT'],
  ['UNC #4-40', 2.845, 40, 2.35, 'UNC'], ['UNC #6-32', 3.505, 32, 2.85, 'UNC'], ['UNC #8-32', 4.166, 32, 3.5, 'UNC'], ['UNC #10-24', 4.826, 24, 3.9, 'UNC'],
  ['UNC 1/4-20', 6.35, 20, 5.1, 'UNC'], ['UNC 5/16-18', 7.938, 18, 6.6, 'UNC'], ['UNC 3/8-16', 9.525, 16, 8, 'UNC'], ['UNC 7/16-14', 11.112, 14, 9.4, 'UNC'],
  ['UNC 1/2-13', 12.7, 13, 10.8, 'UNC'], ['UNC 5/8-11', 15.875, 11, 13.5, 'UNC'], ['UNC 3/4-10', 19.05, 10, 16.5, 'UNC'], ['UNC 1-8', 25.4, 8, 22.25, 'UNC'],
  ['UNF #10-32', 4.826, 32, 4.1, 'UNF'], ['UNF 1/4-28', 6.35, 28, 5.5, 'UNF'], ['UNF 5/16-24', 7.938, 24, 6.9, 'UNF'], ['UNF 3/8-24', 9.525, 24, 8.5, 'UNF'],
  ['UNF 1/2-20', 12.7, 20, 11.5, 'UNF'], ['UNF 5/8-18', 15.875, 18, 14.5, 'UNF'], ['UNF 3/4-16', 19.05, 16, 17.5, 'UNF']
];
const ZOLL_ARTEN = { G: 'Whitworth-Rohrgewinde, zylindrisch (ISO 228-1), nicht im Gewinde dichtend', R: 'Whitworth-Rohrgewinde, kegelig 1:16 (ISO 7-1), im Gewinde dichtend', NPT: 'US-Rohrgewinde, kegelig 1:16, 60° (ANSI B1.20.1)', UNC: 'Unified Coarse, 60° Zollgewinde grob', UNF: 'Unified Fine, 60° Zollgewinde fein' };

/* ------------------------------------------------------------------ Durchgangsbohrungen ISO 273 [Gewinde, fein, mittel, grob] */
const DURCHGANG = [
  ['M1,6', 1.7, 1.8, 2], ['M2', 2.2, 2.4, 2.6], ['M2,5', 2.7, 2.9, 3.1], ['M3', 3.2, 3.4, 3.6], ['M4', 4.3, 4.5, 4.8], ['M5', 5.3, 5.5, 5.8],
  ['M6', 6.4, 6.6, 7], ['M8', 8.4, 9, 10], ['M10', 10.5, 11, 12], ['M12', 13, 13.5, 14.5], ['M14', 15, 15.5, 16.5], ['M16', 17, 17.5, 18.5],
  ['M18', 19, 20, 21], ['M20', 21, 22, 24], ['M22', 23, 24, 26], ['M24', 25, 26, 28], ['M27', 28, 30, 32], ['M30', 31, 33, 35],
  ['M33', 34, 36, 38], ['M36', 37, 39, 42], ['M39', 40, 42, 45], ['M42', 43, 45, 48], ['M45', 46, 48, 52], ['M48', 50, 52, 56],
  ['M52', 54, 56, 62], ['M56', 58, 62, 66], ['M60', 62, 66, 70], ['M64', 66, 70, 74]
];

/* ------------------------------------------------------------------ Schrauben-Kopfmaße
   ISO 4762 Zylinderschraube: [Gewinde, dk, k, s(Innensechskant)], Senkung DIN 974-1 Reihe 1: [d1 Senk-Ø, t Senktiefe] */
const ISO4762 = [
  ['M3', 5.5, 3, 2.5, 6.5, 3.4], ['M4', 7, 4, 3, 8, 4.4], ['M5', 8.5, 5, 4, 10, 5.4], ['M6', 10, 6, 5, 11, 6.4], ['M8', 13, 8, 6, 15, 8.6],
  ['M10', 16, 10, 8, 18, 10.6], ['M12', 18, 12, 10, 20, 12.6], ['M14', 21, 14, 12, 24, 14.6], ['M16', 24, 16, 14, 26, 16.6],
  ['M20', 30, 20, 17, 33, 20.6], ['M24', 36, 24, 19, 40, 24.8], ['M30', 45, 30, 22, 50, 31], ['M36', 54, 36, 27, 58, 37]
];
/* DIN 7984 Zylinderschraube niedriger Kopf: [Gewinde, dk, k, s, Senk-Ø, Senktiefe] */
const DIN7984 = [
  ['M3', 5.5, 2, 2, 6.5, 2.4], ['M4', 7, 2.8, 2.5, 8, 3.2], ['M5', 8.5, 3.5, 3, 10, 3.9], ['M6', 10, 4, 4, 11, 4.4], ['M8', 13, 5, 5, 15, 5.4],
  ['M10', 16, 6, 7, 18, 6.4], ['M12', 18, 7, 8, 20, 7.4], ['M16', 24, 9, 12, 26, 9.4], ['M20', 30, 11, 14, 33, 11.4], ['M24', 36, 13, 17, 40, 13.4]
];
/* ISO 10642 Senkschraube 90°: [Gewinde, dk max, k max, s] */
const ISO10642 = [
  ['M3', 6.72, 1.86, 2], ['M4', 8.96, 2.48, 2.5], ['M5', 11.2, 3.1, 3], ['M6', 13.44, 3.72, 4], ['M8', 17.92, 4.96, 5],
  ['M10', 22.4, 6.2, 6], ['M12', 26.88, 7.44, 8], ['M16', 33.6, 8.8, 10], ['M20', 40.32, 10.16, 12]
];
/* Sechskant ISO 4017/4014 und Mutter ISO 4032: [Gewinde, s ISO, s DIN alt, k Kopfhöhe, m Mutterhöhe] */
const SECHSKANT = [
  ['M1,6', 3.2, 3.2, 1.1, 1.3], ['M2', 4, 4, 1.4, 1.6], ['M2,5', 5, 5, 1.7, 2], ['M3', 5.5, 5.5, 2, 2.4], ['M4', 7, 7, 2.8, 3.2], ['M5', 8, 8, 3.5, 4.7],
  ['M6', 10, 10, 4, 5.2], ['M8', 13, 13, 5.3, 6.8], ['M10', 16, 17, 6.4, 8.4], ['M12', 18, 19, 7.5, 10.8], ['M14', 21, 22, 8.8, 12.8],
  ['M16', 24, 24, 10, 14.8], ['M18', 27, 27, 11.5, 15.8], ['M20', 30, 30, 12.5, 18], ['M22', 34, 32, 14, 19.4], ['M24', 36, 36, 15, 21.5],
  ['M27', 41, 41, 17, 23.8], ['M30', 46, 46, 18.7, 25.6], ['M33', 50, 50, 21, 28.7], ['M36', 55, 55, 22.5, 31], ['M39', 60, 60, 25, 33.4],
  ['M42', 65, 65, 26, 34], ['M48', 75, 75, 30, 38], ['M56', 85, 85, 35, 45], ['M64', 95, 95, 40, 51]
];
/* Innensechskant- und Torx-Antriebe: [Gewinde, ISO 4762, DIN 7984, ISO 10642, ISO 7380, ISO 4026-4029 (Gewindestift), Torx ISO 14579] */
const ANTRIEBE = [
  ['M2', 1.5, '–', 1.25, 1.3, 0.9, 'T6'], ['M2,5', 2, '–', 1.5, 1.5, 1.3, 'T8'], ['M3', 2.5, 2, 2, 2, 1.5, 'T10'], ['M4', 3, 2.5, 2.5, 2.5, 2, 'T20'],
  ['M5', 4, 3, 3, 3, 2.5, 'T25'], ['M6', 5, 4, 4, 4, 3, 'T30'], ['M8', 6, 5, 5, 5, 4, 'T45'], ['M10', 8, 7, 6, 6, 5, 'T50'],
  ['M12', 10, 8, 8, 8, 6, 'T55'], ['M14', 12, '–', 10, '–', '–', 'T60'], ['M16', 14, 12, 10, 10, 8, 'T70'], ['M20', 17, 14, 12, '–', 10, 'T90'],
  ['M24', 19, 17, 14, '–', 12, 'T100'], ['M30', 22, '–', '–', '–', '–', '–'], ['M36', 27, '–', '–', '–', '–', '–']
];

/* ------------------------------------------------------------------ Anziehdrehmomente (VDI 2230, µG = µK = 0,12, 90 % Ausnutzung Re) in Nm */
const ANZIEH = [
  ['M3', 1.3, 1.8, 2.1], ['M4', 3.0, 4.4, 5.1], ['M5', 5.9, 8.7, 10.2], ['M6', 10.1, 14.9, 17.4], ['M8', 24.6, 36.1, 42.2],
  ['M10', 48, 71, 83], ['M12', 84, 123, 144], ['M14', 133, 195, 229], ['M16', 206, 302, 354], ['M18', 295, 421, 492],
  ['M20', 415, 592, 692], ['M22', 567, 807, 945], ['M24', 714, 1017, 1190], ['M27', 1050, 1496, 1750], ['M30', 1428, 2033, 2380]
];
/* Festigkeitsklassen ISO 898-1 / ISO 3506: [Klasse, Rm nenn, Re/Rp0,2, Hinweis] */
const FESTIGKEITSKLASSEN = [
  ['4.6', 400, 240, 'unlegierter Stahl, untergeordnete Verbindungen'], ['5.6', 500, 300, 'Stahlbau, untergeordnet'], ['5.8', 500, 400, 'kaltgeformt'],
  ['6.8', 600, 480, 'kaltgeformt'], ['8.8', 800, 640, 'Standard im Maschinenbau (Rp0,2 660 ab M16 bzw. 640 bis M16)'],
  ['10.9', 1000, 900, 'hochfest, vergütet – Wasserstoffversprödung bei galv. Beschichtung beachten'], ['12.9', 1200, 1080, 'höchstfest, Zylinderschrauben ISO 4762'],
  ['A2-70', 700, 450, 'Edelstahl austenitisch (1.4301), kaltverfestigt'], ['A4-70', 700, 450, 'Edelstahl 1.4401/1.4571'], ['A4-80', 800, 600, 'Edelstahl, hochfest']
];
/* Scheiben ISO 7089 (normal) und ISO 7093 (große Reihe): [Gewinde, d1, d2, h, d2 groß, h groß] */
const SCHEIBEN = [
  ['M3', 3.2, 7, 0.5, 9, 0.8], ['M4', 4.3, 9, 0.8, 12, 1], ['M5', 5.3, 10, 1, 15, 1.2], ['M6', 6.4, 12, 1.6, 18, 1.6], ['M8', 8.4, 16, 1.6, 24, 2],
  ['M10', 10.5, 20, 2, 30, 2.5], ['M12', 13, 24, 2.5, 37, 3], ['M14', 15, 28, 2.5, 44, 3], ['M16', 17, 30, 3, 50, 3], ['M20', 21, 37, 3, 60, 4],
  ['M24', 25, 44, 4, 72, 5], ['M30', 31, 56, 4, 92, 6], ['M36', 37, 66, 5, 110, 8]
];
/* DIN ↔ ISO */
const DIN_ISO = [
  ['DIN 912', 'ISO 4762', 'Zylinderschraube mit Innensechskant'], ['DIN 7984', '–', 'Zylinderschraube mit Innensechskant, niedriger Kopf'],
  ['DIN 6912', '–', 'Zylinderschraube, niedriger Kopf mit Schlüsselführung'], ['DIN 933', 'ISO 4017', 'Sechskantschraube, Gewinde bis Kopf'],
  ['DIN 931', 'ISO 4014', 'Sechskantschraube mit Schaft'], ['DIN 934', 'ISO 4032', 'Sechskantmutter (ISO: höher, andere SW bei M10/M12/M14/M22)'],
  ['DIN 439', 'ISO 4035', 'Sechskantmutter, niedrige Form'], ['DIN 985', 'ISO 10511', 'Sicherungsmutter mit Kunststoffring, niedrig'],
  ['DIN 982', 'ISO 7040', 'Sicherungsmutter mit Kunststoffring, hoch'], ['DIN 1587', '–', 'Hutmutter'],
  ['DIN 7991', 'ISO 10642', 'Senkschraube mit Innensechskant 90°'], ['DIN 7380', 'ISO 7380', 'Linsenkopfschraube mit Innensechskant'],
  ['DIN 913', 'ISO 4026', 'Gewindestift mit Kegelkuppe … Flachkuppe'], ['DIN 914', 'ISO 4027', 'Gewindestift mit Spitze'],
  ['DIN 915', 'ISO 4028', 'Gewindestift mit Zapfen'], ['DIN 916', 'ISO 4029', 'Gewindestift mit Ringschneide'],
  ['DIN 84', 'ISO 1207', 'Zylinderschraube mit Schlitz'], ['DIN 85', 'ISO 1580', 'Flachkopfschraube mit Schlitz'],
  ['DIN 963', 'ISO 2009', 'Senkschraube mit Schlitz'], ['DIN 965', 'ISO 7046', 'Senkschraube mit Kreuzschlitz'],
  ['DIN 7985', 'ISO 7045', 'Linsenschraube mit Kreuzschlitz'], ['DIN 125', 'ISO 7089', 'Scheibe, normale Reihe'],
  ['DIN 9021', 'ISO 7093', 'Scheibe, große Reihe'], ['DIN 433', 'ISO 7092', 'Scheibe, kleine Reihe'],
  ['DIN 7', 'ISO 2338', 'Zylinderstift, ungehärtet m6'], ['DIN 6325', 'ISO 8734', 'Zylinderstift, gehärtet m6'],
  ['DIN 1481', 'ISO 8752', 'Spannstift, schwere Ausführung'], ['DIN 7979', 'ISO 8735', 'Zylinderstift mit Innengewinde'],
  ['DIN 1', 'ISO 2339', 'Kegelstift 1:50'], ['DIN 94', 'ISO 1234', 'Splint'], ['DIN 444', '–', 'Augenschraube'], ['DIN 580', '–', 'Ringschraube'],
  ['DIN 582', '–', 'Ringmutter'], ['DIN 471', '–', 'Sicherungsring für Wellen'], ['DIN 472', '–', 'Sicherungsring für Bohrungen'],
  ['DIN 6885', '–', 'Passfeder hohe Form'], ['DIN 127', '–', 'Federring (zurückgezogen, nicht mehr verwenden)']
];

/* ------------------------------------------------------------------ Sackloch: Gewindeauslauf Grundloch DIN 76-1 Regelfall (e1) je Steigung */
const AUSLAUF_E1 = { 0.25: 1.5, 0.3: 1.8, 0.35: 2.1, 0.4: 2.3, 0.45: 2.6, 0.5: 2.8, 0.7: 3.8, 0.75: 4, 0.8: 4.2, 1: 5.1, 1.25: 6.2, 1.5: 7.3, 1.75: 8.3, 2: 9.3, 2.5: 11.2, 3: 13.1, 3.5: 15.2, 4: 16.8, 4.5: 18.4, 5: 20.8, 5.5: 22.4, 6: 24 };
/* Mindesteinschraubtiefe als Vielfaches von d (Richtwerte, Regelgewinde) [Werkstoff, 8.8, 10.9, 12.9] */
const EINSCHRAUB = [
  ['Stahl Rm < 400 N/mm² (S235)', 1.0, 1.25, 1.4],
  ['Stahl Rm 400–600 N/mm² (S355, C45N)', 0.9, 1.0, 1.2],
  ['Stahl Rm 600–800 N/mm²', 0.8, 0.9, 1.0],
  ['Stahl Rm > 800 N/mm² (vergütet)', 0.8, 0.8, 0.9],
  ['Gusseisen GJL', 1.3, 1.5, 1.6],
  ['Gusseisen GJS', 1.0, 1.2, 1.3],
  ['Edelstahl austenitisch', 1.0, 1.25, 1.4],
  ['Kupferlegierungen / Messing', 1.3, 1.5, null],
  ['Alu ausgehärtet (6082 T6, 7075)', 1.4, 1.6, 1.8],
  ['Alu naturhart (5083, 5754)', 1.6, 2.0, null],
  ['Alu-Guss', 2.0, 2.5, null],
  ['Magnesium', 2.0, 2.5, null],
  ['Kunststoff (mit Gewindeeinsatz empfohlen)', 2.5, null, null]
];

/* ------------------------------------------------------------------ ISO 286 */
const NENN_GRENZEN = [3, 6, 10, 14, 18, 24, 30, 40, 50, 65, 80, 100, 120, 140, 160, 180, 200, 225, 250, 280, 315, 355, 400, 450, 500];
const HAUPT_ZU_FEIN = [0, 1, 2, 3, 3, 4, 4, 5, 5, 6, 6, 7, 7, 8, 8, 8, 9, 9, 9, 10, 10, 11, 11, 12, 12]; // Fein → Hauptbereich (13)
/* IT1 … IT18 in µm je Hauptbereich */
const IT = [
  [0.8, 1.2, 2, 3, 4, 6, 10, 14, 25, 40, 60, 100, 140, 250, 400, 600, 1000, 1400],
  [1, 1.5, 2.5, 4, 5, 8, 12, 18, 30, 48, 75, 120, 180, 300, 480, 750, 1200, 1800],
  [1, 1.5, 2.5, 4, 6, 9, 15, 22, 36, 58, 90, 150, 220, 360, 580, 900, 1500, 2200],
  [1.2, 2, 3, 5, 8, 11, 18, 27, 43, 70, 110, 180, 270, 430, 700, 1100, 1800, 2700],
  [1.5, 2.5, 4, 6, 9, 13, 21, 33, 52, 84, 130, 210, 330, 520, 840, 1300, 2100, 3300],
  [1.5, 2.5, 4, 7, 11, 16, 25, 39, 62, 100, 160, 250, 390, 620, 1000, 1600, 2500, 3900],
  [2, 3, 5, 8, 13, 19, 30, 46, 74, 120, 190, 300, 460, 740, 1200, 1900, 3000, 4600],
  [2.5, 4, 6, 10, 15, 22, 35, 54, 87, 140, 220, 350, 540, 870, 1400, 2200, 3500, 5400],
  [3.5, 5, 8, 12, 18, 25, 40, 63, 100, 160, 250, 400, 630, 1000, 1600, 2500, 4000, 6300],
  [4.5, 7, 10, 14, 20, 29, 46, 72, 115, 185, 290, 460, 720, 1150, 1850, 2900, 4600, 7200],
  [6, 8, 12, 16, 23, 32, 52, 81, 130, 210, 320, 520, 810, 1300, 2100, 3200, 5200, 8100],
  [7, 9, 13, 18, 25, 36, 57, 89, 140, 230, 360, 570, 890, 1400, 2300, 3600, 5700, 8900],
  [8, 10, 15, 20, 27, 40, 63, 97, 155, 250, 400, 630, 970, 1550, 2500, 4000, 6300, 9700]
];
/* Grundabmaße Welle in µm. Fein = 25 Werte, Haupt = 13 Werte. es für a–h, ei für j–zc. */
const WELLE_GA = {
  a: { f: [-270, -270, -280, -290, -290, -300, -300, -310, -320, -340, -360, -380, -410, -460, -520, -580, -660, -740, -820, -920, -1050, -1200, -1350, -1500, -1650] },
  b: { f: [-140, -140, -150, -150, -150, -160, -160, -170, -180, -190, -200, -220, -240, -260, -280, -310, -340, -380, -420, -480, -540, -600, -680, -760, -840] },
  c: { f: [-60, -70, -80, -95, -95, -110, -110, -120, -130, -140, -150, -170, -180, -200, -210, -230, -240, -260, -280, -300, -330, -360, -400, -440, -480] },
  d: { h: [-20, -30, -40, -50, -65, -80, -100, -120, -145, -170, -190, -210, -230] },
  e: { h: [-14, -20, -25, -32, -40, -50, -60, -72, -85, -100, -110, -125, -135] },
  f: { h: [-6, -10, -13, -16, -20, -25, -30, -36, -43, -50, -56, -62, -68] },
  g: { h: [-2, -4, -5, -6, -7, -9, -10, -12, -14, -15, -17, -18, -20] },
  h: { h: [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0] },
  k: { h: [0, 1, 1, 1, 2, 2, 2, 3, 3, 4, 4, 4, 5] },
  m: { h: [2, 4, 6, 7, 8, 9, 11, 13, 15, 17, 20, 21, 23] },
  n: { h: [4, 8, 10, 12, 15, 17, 20, 23, 27, 31, 34, 37, 40] },
  p: { h: [6, 12, 15, 18, 22, 26, 32, 37, 43, 50, 56, 62, 68] },
  r: { f: [10, 15, 19, 23, 23, 28, 28, 34, 34, 41, 43, 51, 54, 63, 65, 68, 77, 80, 84, 94, 98, 108, 114, 126, 132] },
  s: { f: [14, 19, 23, 28, 28, 35, 35, 43, 43, 53, 59, 71, 79, 92, 100, 108, 122, 130, 140, 158, 170, 190, 208, 232, 252] },
  t: { f: [null, null, null, null, null, null, 41, 48, 54, 66, 75, 91, 104, 122, 134, 146, 166, 180, 196, 218, 240, 268, 294, 330, 360] },
  u: { f: [18, 23, 28, 33, 33, 41, 48, 60, 70, 87, 102, 124, 144, 170, 190, 210, 236, 258, 284, 315, 350, 390, 435, 490, 540] },
  x: { f: [20, 28, 34, 40, 45, 54, 64, 80, 97, 122, 146, 178, 210, 248, 280, 310, 350, 385, 425, 475, 525, 590, 660, 740, 820] },
  z: { f: [26, 35, 42, 50, 60, 73, 88, 112, 136, 172, 210, 258, 310, 365, 415, 465, 520, 575, 640, 710, 790, 900, 1000, 1100, 1250] }
};
/* Welle j: ei für IT5/6 und IT7 (Hauptbereiche) */
const WELLE_J = { 5: [-2, -2, -2, -3, -4, -5, -7, -9, -11, -13, -16, -18, -20], 6: [-2, -2, -2, -3, -4, -5, -7, -9, -11, -13, -16, -18, -20], 7: [-4, -4, -5, -6, -8, -10, -12, -15, -18, -21, -26, -28, -32] };
/* Bohrung J: ES für J6, J7, J8 */
const BOHRUNG_J = { 6: [2, 5, 5, 6, 8, 10, 13, 16, 18, 22, 25, 29, 33], 7: [4, 6, 8, 10, 12, 14, 18, 22, 26, 30, 36, 39, 43], 8: [6, 10, 12, 15, 20, 24, 28, 34, 41, 47, 55, 60, 66] };
const BUCHSTABEN_WELLE = ['a', 'b', 'c', 'd', 'e', 'f', 'g', 'h', 'js', 'j', 'k', 'm', 'n', 'p', 'r', 's', 't', 'u', 'x', 'z'];
const BUCHSTABEN_BOHRUNG = BUCHSTABEN_WELLE.map(b => b.toUpperCase().replace('JS', 'JS'));

/* Bewährte Passungen. [Bohrung, Welle, Kurzbeschreibung, Anwendung] */
const PASSUNGEN_EB = {
  Spiel: [
    ['H11', 'c11', 'Sehr großes Spiel', 'Landmaschinen, Gelenke mit Schmutz, grobe Lagerungen'],
    ['H8', 'd9', 'Großes Spiel', 'Distanzbuchsen auf Wellen, Lager mit großer Temperaturdifferenz'],
    ['H8', 'e8', 'Merkliches Spiel', 'Hebellagerungen, Stellringe auf Wellen, mehrfach gelagerte Wellen'],
    ['H8', 'f7', 'Größeres Spiel', 'Wellen-Gleitlagerungen, Kolben in Zylindern'],
    ['H7', 'f7', 'Kleines Spiel', 'Gleitlager allgemein, Schieberäder, Steuerkolben'],
    ['H7', 'g6', 'Geringes Spiel', 'Aufnahmebolzen in Bohrungen, Wellen in Gleitlagern, Kupplungsteile verschiebbar'],
    ['H8', 'h9', 'Kaum merkliches Spiel', 'Distanzbuchsen, Stellringe, leicht montierbare Teile'],
    ['H7', 'h6', 'Ganz geringes Spiel', 'Zentrierungen für Lagerdeckel, Schneidstempel in Stempelplatte, Spannbuchsen']
  ],
  'Übergang': [
    ['H7', 'js6', 'Eher Spiel', 'Riemenscheiben, Zahnräder, Handräder – mit Hand oder Holzhammer fügbar'],
    ['H7', 'k6', 'Spiel oder Übermaß', 'Zahnräder, Kupplungen, Lagerinnenringe bei Umfangslast (klein), mit Hammer fügbar'],
    ['H7', 'm6', 'Eher Übermaß', 'Passstifte, Zahnräder auf Wellen, Wälzlager-Innenring mittlere Last'],
    ['H7', 'n6', 'Übermaß überwiegt', 'Bohrbuchsen, Auflagebolzen in Vorrichtungen, Kupplungen, fest sitzende Lager']
  ],
  'Übermaß': [
    ['H7', 'p6', 'Leichter Presssitz', 'Lagerbuchsen, Zahnkränze, Wälzlager bei hoher Last'],
    ['H7', 'r6', 'Geringes Übermaß', 'Buchsen in Gehäusen, Kupplungen auf Wellenenden'],
    ['H7', 's6', 'Reichliches Übermaß', 'Gleitlagerbuchsen, Kränze auf Schneckenradkörpern'],
    ['H8', 'u8', 'Starkes Übermaß', 'Kupplungen auf Wellenenden, Buchsen in Radnaben (Schrumpfen)'],
    ['H8', 'x8', 'Sehr starkes Übermaß', 'Festsitzende Zapfen und Bunde (bis ca. 24 mm)']
  ]
};
const PASSUNGEN_EW = {
  Spiel: [
    ['C11', 'h11', 'Sehr großes Spiel', 'Grobe Lagerungen, Landmaschinen'],
    ['D10', 'h9', 'Großes Spiel', 'Transmissionswellen, Leerlaufscheiben'],
    ['E9', 'h9', 'Merkliches Spiel', 'Mehrfach gelagerte Wellen, Hebel'],
    ['F8', 'h9', 'Größeres Spiel', 'Gleitlager, Kolben'],
    ['F7', 'h6', 'Kleines Spiel', 'Gleitlager, Schieberäder'],
    ['G7', 'h6', 'Geringes Spiel', 'Verschiebbare Teile, Kupplungsringe'],
    ['H8', 'h9', 'Kaum merkliches Spiel', 'Stellringe, Distanzbuchsen'],
    ['H7', 'h6', 'Ganz geringes Spiel', 'Zentrierungen, gleitende Paarungen von Hand']
  ],
  'Übergang': [
    ['JS7', 'h6', 'Eher Spiel', 'Riemenscheiben, Handräder'],
    ['K7', 'h6', 'Spiel oder Übermaß', 'Zahnräder, Kupplungen, Lageraußenring bei Punktlast'],
    ['M7', 'h6', 'Eher Übermaß', 'Lageraußenringe bei Umfangslast, Passstifte'],
    ['N7', 'h6', 'Übermaß überwiegt', 'Bohrbuchsen, Lagerschalen']
  ],
  'Übermaß': [
    ['P7', 'h6', 'Leichter Presssitz', 'Lagerbuchsen in Gehäusen'],
    ['R7', 'h6', 'Geringes Übermaß', 'Buchsen, Zahnkränze'],
    ['S7', 'h6', 'Reichliches Übermaß', 'Fest sitzende Buchsen, Kränze'],
    ['U8', 'h7', 'Starkes Übermaß', 'Schrumpfverbindungen']
  ]
};

/* ------------------------------------------------------------------ ISO 2768 */
const ISO2768_LAENGE = { // [bis, f, m, c, v]
  grenzen: [[0.5, 3], [3, 6], [6, 30], [30, 120], [120, 400], [400, 1000], [1000, 2000], [2000, 4000]],
  f: [0.05, 0.05, 0.1, 0.15, 0.2, 0.3, 0.5, null], m: [0.1, 0.1, 0.2, 0.3, 0.5, 0.8, 1.2, 2], c: [0.2, 0.3, 0.5, 0.8, 1.2, 2, 3, 4], v: [null, 0.5, 1, 1.5, 2.5, 4, 6, 8]
};
const ISO2768_RADIUS = { grenzen: [[0.5, 3], [3, 6], [6, Infinity]], f: [0.2, 0.5, 1], m: [0.2, 0.5, 1], c: [0.4, 1, 2], v: [0.4, 1, 2] };
const ISO2768_WINKEL = { grenzen: [[0, 10], [10, 50], [50, 120], [120, 400], [400, Infinity]], f: ['±1°', '±0°30′', '±0°20′', '±0°10′', '±0°5′'], m: ['±1°', '±0°30′', '±0°20′', '±0°10′', '±0°5′'], c: ['±1°30′', '±1°', '±0°30′', '±0°15′', '±0°10′'], v: ['±3°', '±2°', '±1°', '±0°30′', '±0°20′'] };
const ISO2768_2 = {
  eben: { grenzen: [[0, 10], [10, 30], [30, 100], [100, 300], [300, 1000], [1000, 3000]], H: [0.02, 0.05, 0.1, 0.2, 0.3, 0.4], K: [0.05, 0.1, 0.2, 0.4, 0.6, 0.8], L: [0.1, 0.2, 0.4, 0.8, 1.2, 1.6] },
  recht: { grenzen: [[0, 100], [100, 300], [300, 1000], [1000, 3000]], H: [0.2, 0.3, 0.4, 0.5], K: [0.4, 0.6, 0.8, 1], L: [0.6, 1, 1.5, 2] },
  sym: { grenzen: [[0, 100], [100, 300], [300, 1000], [1000, 3000]], H: [0.5, 0.5, 0.5, 0.5], K: [0.6, 0.6, 0.8, 1], L: [0.6, 1, 1.5, 2] },
  lauf: { H: 0.1, K: 0.2, L: 0.5 }
};

/* ------------------------------------------------------------------ Oberflächen */
const RAUHEIT = [ // [N-Klasse, Ra µm, Rz ≈ µm, Rauheitsklasse alt (Dreiecke), Beschreibung]
  ['N1', 0.025, 0.2, '▽▽▽▽', 'Spiegelglanz – Endmaße, optische Flächen'], ['N2', 0.05, 0.4, '▽▽▽▽', 'Läppen, Polieren – Messflächen'],
  ['N3', 0.1, 0.8, '▽▽▽▽', 'Superfinish, Honen – Dichtflächen dynamisch, Wälzkörper'], ['N4', 0.2, 1.6, '▽▽▽', 'Feinschleifen – Lagerzapfen, Gleitflächen hoch belastet'],
  ['N5', 0.4, 3.2, '▽▽▽', 'Schleifen – Laufflächen für Radialwellendichtringe, Hydraulikkolben'], ['N6', 0.8, 6.3, '▽▽▽', 'Schleifen, Feindrehen – Passflächen, Lagersitze'],
  ['N7', 1.6, 10, '▽▽', 'Feindrehen/-fräsen, Reiben – Passungen allgemein, Dichtflächen statisch'], ['N8', 3.2, 25, '▽▽', 'Schlichten – Funktionsflächen, Anlageflächen'],
  ['N9', 6.3, 40, '▽', 'Drehen, Fräsen – bearbeitete Flächen ohne besondere Funktion'], ['N10', 12.5, 63, '▽', 'Schruppen – Auflageflächen, Bohrungen für Schrauben'],
  ['N11', 25, 100, '∼', 'Grob bearbeitet, Sägen, Brennschneiden'], ['N12', 50, 200, '∼', 'Rohteiloberfläche, Gießen, Schmieden']
];
const VERFAHREN_RA = [ // [Verfahren, Ra von, Ra bis, Gruppe]
  ['Läppen', 0.012, 0.2, 'Feinbearbeitung'], ['Polieren', 0.012, 0.1, 'Feinbearbeitung'], ['Honen', 0.05, 0.4, 'Feinbearbeitung'], ['Superfinish', 0.025, 0.2, 'Feinbearbeitung'],
  ['Schleifen (fein)', 0.1, 0.8, 'Schleifen'], ['Schleifen (normal)', 0.4, 1.6, 'Schleifen'], ['Feindrehen / Hartdrehen', 0.2, 0.8, 'Spanen'],
  ['Drehen (Schlichten)', 0.8, 3.2, 'Spanen'], ['Drehen (Schruppen)', 6.3, 25, 'Spanen'], ['Fräsen (Schlichten)', 0.8, 3.2, 'Spanen'],
  ['Fräsen (Schruppen)', 3.2, 12.5, 'Spanen'], ['Bohren', 3.2, 12.5, 'Spanen'], ['Reiben', 0.4, 1.6, 'Spanen'], ['Räumen', 0.8, 3.2, 'Spanen'],
  ['Hobeln / Stoßen', 1.6, 12.5, 'Spanen'], ['Sägen', 6.3, 50, 'Trennen'], ['Drahterodieren', 0.2, 3.2, 'Abtragen'], ['Senkerodieren', 0.4, 6.3, 'Abtragen'],
  ['Laserschneiden', 3.2, 25, 'Trennen'], ['Wasserstrahlschneiden', 3.2, 12.5, 'Trennen'], ['Brennschneiden', 12.5, 50, 'Trennen'],
  ['Strahlen (Glasperlen)', 1.6, 6.3, 'Oberfläche'], ['Druckguss', 0.8, 3.2, 'Urformen'], ['Feinguss', 1.6, 6.3, 'Urformen'], ['Sandguss', 12.5, 50, 'Urformen'],
  ['Schmieden', 3.2, 25, 'Umformen'], ['Kaltwalzen / Ziehen', 0.4, 3.2, 'Umformen'],
  ['3D-Druck SLA/DLP', 0.4, 3.2, '3D-Druck'], ['3D-Druck SLS/MJF', 6.3, 12.5, '3D-Druck'], ['3D-Druck FDM', 6.3, 50, '3D-Druck'], ['3D-Druck Metall (LPBF)', 6.3, 20, '3D-Druck']
];
const RA_ANWENDUNG = [ // [Funktion, Ra empfohlen, Hinweis]
  ['Lauffläche Radialwellendichtring', 'Ra 0,2–0,8 (Rz 1–5)', 'drallfrei geschliffen, 45–60 HRC'],
  ['Dichtfläche O-Ring, statisch', 'Ra ≤ 1,6 (Nutgrund ≤ 3,2)', 'Rz ≤ 6,3'],
  ['Dichtfläche O-Ring, dynamisch', 'Ra 0,1–0,4', 'Gegenfläche geschliffen/gehont'],
  ['Hydraulikzylinder-Rohr / Kolbenstange', 'Ra 0,1–0,4 / Ra 0,05–0,2', 'gehont / hartverchromt, poliert'],
  ['Wälzlagersitz Welle', 'Ra 0,4–0,8', 'bis Ø 80 mm: 0,8; Präzision: 0,4'],
  ['Wälzlagersitz Gehäuse', 'Ra 0,8–1,6', ''],
  ['Gleitlagersitz Welle', 'Ra 0,2–0,4', 'hart, geschliffen'],
  ['Passung H7/g6, H7/h6', 'Ra 0,8–1,6', 'Bohrung gerieben, Welle geschliffen/feingedreht'],
  ['Pressverband', 'Ra 0,8–1,6', 'Glättung beim Fügen beachten'],
  ['Passstiftbohrung', 'Ra 0,8', 'gerieben H7'],
  ['Führungsbahn, Linearführung Anschraubfläche', 'Ra 0,8–1,6', 'Ebenheit beachten'],
  ['Zahnflanke', 'Ra 0,4–1,6', 'geschliffen 0,4–0,8; gefräst 1,6–3,2'],
  ['Anlage- und Funktionsflächen', 'Ra 3,2', ''],
  ['Schraubenauflage, Durchgangsbohrung', 'Ra 6,3–12,5', ''],
  ['Sichtflächen ohne Funktion', 'Ra 6,3–25', 'Rohteil oft ausreichend']
];
const RILLEN = [ // [Symbol, Bedeutung]
  ['=', 'parallel zur Projektionsebene der Ansicht'], ['⊥', 'senkrecht zur Projektionsebene'], ['X', 'gekreuzt in zwei schrägen Richtungen'],
  ['M', 'viele Richtungen (z. B. Stirnfräsen)'], ['C', 'annähernd kreisförmig zum Mittelpunkt (Plandrehen)'], ['R', 'annähernd radial zum Mittelpunkt'], ['P', 'nichtrillig, punktförmig (Strahlen, Erodieren)']
];

/* ------------------------------------------------------------------ Form- und Lagetoleranzen ISO 1101 */
const GDT = [
  // [Symbol, Name, Art, Bezug, Toleranzzone, Beispiel]
  ['⏤', 'Geradheit', 'Form', false, 'Zwei parallele Geraden (bzw. Zylinder bei Ø)', 'Achse einer Welle, Führungskante'],
  ['⏥', 'Ebenheit', 'Form', false, 'Zwei parallele Ebenen im Abstand t', 'Dichtfläche, Anschraubfläche Linearführung'],
  ['○', 'Rundheit', 'Form', false, 'Zwei konzentrische Kreise im Abstand t', 'Lagersitz, Kolben'],
  ['⌭', 'Zylinderform', 'Form', false, 'Zwei koaxiale Zylinder im Abstand t', 'Gleitlagerzapfen, Hydraulikkolben'],
  ['⌒', 'Linienform (Profil einer Linie)', 'Form / Lage', null, 'Zwei Hüllinien von Kreisen Ø t um die Sollform', 'Kurvenkontur, Nockenprofil'],
  ['⌓', 'Flächenform (Profil einer Fläche)', 'Form / Lage', null, 'Zwei Hüllflächen von Kugeln Ø t um die Sollform', 'Freiformfläche, Gussteil'],
  ['∥', 'Parallelität', 'Richtung', true, 'Zwei Ebenen/Geraden parallel zum Bezug', 'Gegenüberliegende Führungsflächen'],
  ['⟂', 'Rechtwinkligkeit', 'Richtung', true, 'Zwei Ebenen senkrecht zum Bezug', 'Anschlagfläche zu Bohrung'],
  ['∠', 'Neigung', 'Richtung', true, 'Zwei Ebenen unter theoretisch genauem Winkel', 'Schräge Fläche, Schwalbenschwanz'],
  ['⌖', 'Position', 'Ort', true, 'Zylinder Ø t um die theoretisch genaue Lage', 'Lochbild, Bohrungslage'],
  ['◎', 'Koaxialität / Konzentrizität', 'Ort', true, 'Zylinder Ø t koaxial zur Bezugsachse', 'Absätze einer Welle, Lagersitze'],
  ['⌯', 'Symmetrie', 'Ort', true, 'Zwei Ebenen symmetrisch zur Bezugsmittelebene', 'Passfedernut, Nut-/Federmittel'],
  ['↗', 'Lauf (Rund- / Planlauf)', 'Lauf', true, 'Kreise bzw. Kreisring bei einer Umdrehung', 'Rundlauf Lagersitz, Planlauf Bund'],
  ['⌰', 'Gesamtlauf', 'Lauf', true, 'Zwei koaxiale Zylinder / parallele Ebenen bei Rotation und Verschiebung', 'Lagersitz über ganze Länge']
];
const GDT_MODIFIKATOREN = [
  ['Ⓜ', 'Maximum-Material-Bedingung (MMR)', 'Toleranz wächst, wenn das Formelement vom Maximum-Material-Maß abweicht – ideal für Lochbilder mit Schrauben'],
  ['Ⓛ', 'Minimum-Material-Bedingung (LMR)', 'sichert Mindestwandstärke'],
  ['Ⓔ', 'Hüllbedingung', 'Formelement darf die Hülle mit Maximum-Material-Maß nicht überschreiten (ISO 14405)'],
  ['Ⓕ', 'Freier Zustand', 'für nachgiebige Teile (nicht eingespannt)'],
  ['Ⓟ', 'Projizierte Toleranzzone', 'Toleranz gilt außerhalb des Teils (z. B. Gewinde mit Stiftschraube)'],
  ['CZ', 'Gemeinsame Toleranzzone', 'mehrere Elemente in einer Zone (ISO 1101)'],
  ['Ø', 'Zylindrische Zone', 'vor dem Toleranzwert bei Achsen (Position, Koaxialität, Geradheit einer Achse)'],
  ['[ 50 ]', 'Theoretisch genaues Maß', 'eingerahmt, ohne Toleranz – nur für Position/Neigung/Profil']
];

/* ------------------------------------------------------------------ Maschinenelemente */
/* Passfedern DIN 6885-1 Form A: [Wellen-Ø über, bis, b, h, t1 Welle, t2 Nabe] */
const PASSFEDERN = [
  [6, 8, 2, 2, 1.2, 1], [8, 10, 3, 3, 1.8, 1.4], [10, 12, 4, 4, 2.5, 1.8], [12, 17, 5, 5, 3, 2.3], [17, 22, 6, 6, 3.5, 2.8],
  [22, 30, 8, 7, 4, 3.3], [30, 38, 10, 8, 5, 3.3], [38, 44, 12, 8, 5, 3.3], [44, 50, 14, 9, 5.5, 3.8], [50, 58, 16, 10, 6, 4.3],
  [58, 65, 18, 11, 7, 4.4], [65, 75, 20, 12, 7.5, 4.9], [75, 85, 22, 14, 9, 5.4], [85, 95, 25, 14, 9, 5.4], [95, 110, 28, 16, 10, 6.4],
  [110, 130, 32, 18, 11, 7.4], [130, 150, 36, 20, 12, 8.4], [150, 170, 40, 22, 13, 9.4], [170, 200, 45, 25, 15, 10.4], [200, 230, 50, 28, 17, 11.4]
];
const PASSFEDER_LAENGEN = [6, 8, 10, 12, 14, 16, 18, 20, 22, 25, 28, 32, 36, 40, 45, 50, 56, 63, 70, 80, 90, 100, 110, 125, 140, 160, 180, 200, 220, 250, 280, 320, 360, 400];
/* Sicherungsringe DIN 471 (Welle): [d1, Nut-Ø d2, Nutbreite m (H13), Ringdicke s] */
const RING_471 = [
  [4, 3.8, 0.5, 0.4], [5, 4.8, 0.7, 0.6], [6, 5.7, 0.8, 0.7], [7, 6.7, 0.9, 0.8], [8, 7.6, 0.9, 0.8], [9, 8.6, 1.1, 1], [10, 9.6, 1.1, 1],
  [12, 11.5, 1.1, 1], [14, 13.4, 1.1, 1], [15, 14.3, 1.1, 1], [16, 15.2, 1.1, 1], [17, 16.2, 1.1, 1], [18, 17, 1.3, 1.2], [20, 19, 1.3, 1.2],
  [22, 21, 1.3, 1.2], [25, 23.9, 1.3, 1.2], [28, 26.6, 1.6, 1.5], [30, 28.6, 1.6, 1.5], [32, 30.3, 1.6, 1.5], [35, 33, 1.6, 1.5],
  [40, 37.5, 1.85, 1.75], [45, 42.5, 1.85, 1.75], [50, 47, 2.15, 2], [55, 52, 2.15, 2], [60, 57, 2.15, 2], [65, 62, 2.65, 2.5],
  [70, 67, 2.65, 2.5], [75, 72, 2.65, 2.5], [80, 76.5, 2.65, 2.5], [90, 86.5, 3.15, 3], [100, 96.5, 3.15, 3]
];
/* DIN 472 (Bohrung): [d1, Nut-Ø d2, m, s] */
const RING_472 = [
  [8, 8.4, 0.9, 0.8], [10, 10.4, 1.1, 1], [12, 12.5, 1.1, 1], [14, 14.6, 1.1, 1], [15, 15.7, 1.1, 1], [16, 16.8, 1.1, 1], [18, 19, 1.1, 1],
  [19, 20, 1.1, 1], [20, 21, 1.1, 1], [22, 23, 1.1, 1], [24, 25.2, 1.3, 1.2], [25, 26.2, 1.3, 1.2], [26, 27.2, 1.3, 1.2], [28, 29.4, 1.3, 1.2],
  [30, 31.4, 1.3, 1.2], [32, 33.7, 1.3, 1.2], [35, 37, 1.6, 1.5], [37, 39, 1.6, 1.5], [40, 42.5, 1.85, 1.75], [42, 44.5, 1.85, 1.75],
  [47, 49.5, 1.85, 1.75], [52, 55, 2.15, 2], [55, 58, 2.15, 2], [62, 65, 2.15, 2], [68, 71, 2.65, 2.5], [72, 75, 2.65, 2.5],
  [80, 83.5, 2.65, 2.5], [85, 88.5, 3.15, 3], [90, 93.5, 3.15, 3], [100, 103.5, 3.15, 3]
];
/* Zylinderstifte ISO 8734 / ISO 2338: Standarddurchmesser und Bohrung */
const STIFTE = [ // [d, Bohrung, typ. Längen]
  [1, 'H7 gerieben', '4–10'], [1.5, 'H7', '4–16'], [2, 'H7', '5–20'], [2.5, 'H7', '6–24'], [3, 'H7', '6–30'], [4, 'H7', '8–40'], [5, 'H7', '10–50'],
  [6, 'H7', '12–60'], [8, 'H7', '14–80'], [10, 'H7', '18–100'], [12, 'H7', '22–100'], [16, 'H7', '26–100'], [20, 'H7', '35–100']
];

/* ------------------------------------------------------------------ Härtevergleich (DIN EN ISO 18265, Stahl) [HV, Rm, HB, HRC] */
const HAERTE_TAB = [
  [100, 320, 95, null], [110, 350, 105, null], [120, 385, 114, null], [130, 415, 124, null], [140, 450, 133, null], [150, 480, 143, null],
  [160, 510, 152, null], [170, 545, 162, null], [180, 575, 171, null], [190, 610, 181, null], [200, 640, 190, null], [210, 675, 200, null],
  [220, 705, 209, null], [230, 740, 219, null], [240, 770, 228, 20.3], [250, 800, 238, 22.2], [260, 835, 247, 24], [270, 865, 257, 25.6],
  [280, 900, 266, 27.1], [290, 930, 276, 28.5], [300, 965, 285, 29.8], [310, 995, 295, 31], [320, 1030, 304, 32.2], [330, 1060, 314, 33.3],
  [340, 1095, 323, 34.4], [350, 1125, 333, 35.5], [360, 1155, 342, 36.6], [370, 1190, 352, 37.7], [380, 1220, 361, 38.8], [390, 1255, 371, 39.8],
  [400, 1290, 380, 40.8], [410, 1320, 390, 41.8], [420, 1350, 399, 42.7], [430, 1385, 409, 43.6], [440, 1420, 418, 44.5], [450, 1455, 428, 45.3],
  [460, 1485, 437, 46.1], [470, 1520, 447, 46.9], [480, 1555, 456, 47.7], [490, 1595, 466, 48.4], [500, 1630, 475, 49.1], [510, 1665, 485, 49.8],
  [520, 1700, 494, 50.5], [530, 1740, 504, 51.1], [540, 1775, 513, 51.7], [550, 1810, 523, 52.3], [560, 1845, 532, 53], [570, 1880, 542, 53.6],
  [580, 1920, 551, 54.1], [590, 1955, 561, 54.7], [600, 1995, 570, 55.2], [610, 2030, 580, 55.7], [620, 2070, 589, 56.3], [630, 2105, 599, 56.8],
  [640, 2145, 608, 57.3], [650, 2180, 618, 57.8], [660, null, null, 58.3], [670, null, null, 58.8], [680, null, null, 59.2], [690, null, null, 59.7],
  [700, null, null, 60.1], [720, null, null, 61], [740, null, null, 61.8], [760, null, null, 62.5], [780, null, null, 63.3], [800, null, null, 64],
  [820, null, null, 64.7], [840, null, null, 65.3], [860, null, null, 65.9], [880, null, null, 66.4], [900, null, null, 67], [920, null, null, 67.5], [940, null, null, 68]
];
const HAERTE_PRUEF = [
  ['Vickers HV', 'Diamantpyramide 136°, Diagonale des Eindrucks messen', 'universell, alle Werkstoffe, dünne Schichten (HV0,1 … HV1), Randschicht-Härteverläufe (CHD, NHD)', 'HV 10, HV 1, HV 0,1'],
  ['Brinell HBW', 'Hartmetallkugel 1–10 mm, Eindruckdurchmesser messen', 'weiche bis mittelharte Werkstoffe, Guss, Baustahl, NE-Metalle; grobe Gefüge', 'HBW 10/3000, HBW 2,5/187,5'],
  ['Rockwell HRC', 'Diamantkegel 120°, Eindringtiefe unter Last 150 kgf', 'gehärtete Stähle 20–70 HRC, schnell, in der Werkstatt', 'HRC'],
  ['Rockwell HRB', 'Stahl-/Hartmetallkugel 1/16″, 100 kgf', 'weichere Stähle, Kupfer, Alu (ca. 35–100 HRB)', 'HRBW'],
  ['Rockwell HR15N/30N', 'Diamantkegel, kleine Last', 'dünne gehärtete Schichten, kleine Teile', 'HR15N, HR30N'],
  ['Shore A / D', 'Federbelasteter Eindringkörper', 'Elastomere (A) und harte Kunststoffe (D), TPU, Dichtungen', 'Shore A 70, Shore D 60'],
  ['Leeb HL', 'Rückprallgeschwindigkeit eines Schlagkörpers', 'mobile Prüfung großer Teile vor Ort', 'HLD'],
  ['Martens HM', 'Instrumentierte Eindringprüfung (Kraft-Weg-Kurve)', 'Beschichtungen, PVD, Kunststoffe, Forschung', 'HM 0,5/20/20']
];

/* ------------------------------------------------------------------ Technisches Zeichnen */
const FORMATE = [['A0', 841, 1189], ['A1', 594, 841], ['A2', 420, 594], ['A3', 297, 420], ['A4', 210, 297], ['A5', 148, 210]];
const MASSSTAEBE = { 'Vergrößerung': ['50:1', '20:1', '10:1', '5:1', '2:1'], 'Natürlich': ['1:1'], 'Verkleinerung': ['1:2', '1:5', '1:10', '1:20', '1:50', '1:100', '1:200', '1:500', '1:1000'] };
const LINIEN = [ // [Art, Darstellung (svg dash), Breite, Anwendung]
  ['Volllinie, breit', '', 'b', 'Sichtbare Kanten und Umrisse, Gewindeende, Schnittpfeile'],
  ['Volllinie, schmal', '', 's', 'Maß- und Maßhilfslinien, Hinweislinien, Schraffuren, Gewindegrund, Biegelinien, Lichtkanten'],
  ['Freihandlinie, schmal', 'frei', 's', 'Begrenzung von Teil- und Ausbruchansichten'],
  ['Zickzacklinie, schmal', 'zick', 's', 'Bruchkanten (rechnergestützt)'],
  ['Strichlinie, schmal', '6 3', 's', 'Verdeckte Kanten und Umrisse'],
  ['Strich-Punktlinie, schmal', '14 3 2 3', 's', 'Mittellinien, Symmetrielinien, Teilkreise, Lochkreise'],
  ['Strich-Punktlinie, breit', '14 3 2 3', 'b', 'Kennzeichnung von Bereichen mit Oberflächenbehandlung (z. B. gehärtet), Schnittebenen'],
  ['Strich-Zweipunktlinie, schmal', '14 3 2 2 2 3', 's', 'Umrisse benachbarter Teile, Endstellungen beweglicher Teile, Schwerpunktlinien, Teile vor der Umformung']
];
const LINIENGRUPPEN = [['0,35', '0,35', '0,18', '2,5'], ['0,5', '0,5', '0,25', '3,5'], ['0,7', '0,7', '0,35', '5'], ['1', '1', '0,5', '7']];
const SCHWEISS = [ // [Name, Symbol-ID, Beschreibung]
  ['Kehlnaht', 'kehl', 'Häufigste Naht, Winkel- und T-Stöße; Maß a = Nahtdicke (Kehlnahtdicke), z = Schenkellänge'],
  ['I-Naht', 'i', 'Stumpfstoß ohne Nahtvorbereitung, dünne Bleche (bis ca. 4 mm einseitig)'],
  ['V-Naht', 'v', 'Stumpfstoß mit 60° Öffnungswinkel, ab ca. 3–20 mm'],
  ['HV-Naht', 'hv', 'Einseitig angeschrägt, T-Stoß mit durchgeschweißter Wurzel'],
  ['Y-Naht', 'y', 'V-Naht mit Steg, dickere Bleche'],
  ['U-Naht', 'u', 'Sehr dicke Bleche, weniger Nahtvolumen als V'],
  ['X-Naht (D-V)', 'x', 'Beidseitige V-Naht, dicke Bleche, symmetrischer Verzug'],
  ['Gegenlage', 'gegen', 'Wurzelseite nachgeschweißt'],
  ['Punktnaht', 'punkt', 'Widerstandspunktschweißen, Überlappstoß'],
  ['Lochnaht / Schlitznaht', 'loch', 'Verbindung durch Bohrung/Schlitz im Oberblech']
];
const SCHWEISS_ZUSATZ = [
  ['Ringsum-Naht', 'Kreis am Knick der Pfeillinie'], ['Baustellennaht', 'Fähnchen am Knick der Pfeillinie'], ['Flach (eben)', 'gerader Strich über dem Symbol'],
  ['Konvex (gewölbt)', 'Bogen nach außen'], ['Konkav (hohl)', 'Bogen nach innen'], ['Prozess', 'Gabel am Ende: z. B. 135 MAG, 141 WIG, 111 E-Hand, 131 MIG'],
  ['Bezugslinie', 'Volllinie + Strichlinie; Symbol auf der Volllinie = Naht auf der Pfeilseite, auf der Strichlinie = Gegenseite (ISO 2553 System A)']
];
const KANTEN = [ // ISO 13715
  ['+0,3', 'Außenkante: Grat bis 0,3 mm zulässig'], ['−0,3', 'Außenkante: Abtrag (Fase/Rundung) bis 0,3 mm'], ['±0,3', 'Grat oder Abtrag bis 0,3 mm'],
  ['−0,1 … −0,5', 'Innenkante: Unterschnitt (Freistich) 0,1 bis 0,5'], ['+0,5', 'Innenkante: Übergang (Rundung) bis 0,5'], ['Allgemein', 'Angabe im Schriftfeld: z. B. ISO 13715 −0,3 (alle Kanten gratfrei, gebrochen max. 0,3)']
];
const SCHRIFT = ['1,8', '2,5', '3,5', '5', '7', '10', '14', '20'];
