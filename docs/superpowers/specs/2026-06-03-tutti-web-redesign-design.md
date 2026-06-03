# Tutti Web — Komplettes Redesign

**Datum:** 2026-06-03  
**Status:** Genehmigt  
**Scope:** Kompletter Ersatz von `templates/index.html` — neues Layout, neue Optik, gleiche Flask-API

---

## Entscheidungen

| Thema | Entscheidung |
|---|---|
| Umfang | Komplettes Redesign (nicht nur Optik-Patch) |
| Stil | Warm & Einladend — helle Töne, Orange-Akzente, viel Weißraum |
| Navigation | Horizontale Topbar (Tabs) statt Sidebar |
| Hauptkonzept | Kachel-Übersicht (Konzept A) |

---

## Farbpalette

```css
--bg:        #faf7f3   /* Seitenhintergrund, warm-weiß */
--bg2:       #fff5eb   /* Sekundärer Hintergrund */
--white:     #ffffff   /* Karten, Topbar */
--border:    #f0e6d6   /* Trennlinien, Karten-Rahmen */
--border2:   #e5d0b8   /* Stärkere Rahmen */
--accent:    #c2410c   /* Orange-Rot: Primärakzent, aktiver Tab */
--accent-lt: #fff7ed   /* Akzent-Hintergrund hell */
--orange:    #f97316   /* Gradient-Farbe, Covers */
--text:      #1c1007   /* Haupttext */
--text2:     #78523a   /* Sekundärtext */
--text3:     #b5866a   /* Tertiärtext, Labels */
--green:     #16a34a   /* Vollständig */
--green-bg:  #dcfce7
--red-bg:    #fee2e2
```

---

## Struktur

### Topbar (persistent)

```
[ tutti-Logo ] [ Marschbücher ] [ Noten hochladen ] [ Bildeditor ] [ Geräte ]   [ Neues Buch ▶ ]
```

- Höhe 52px, weißer Hintergrund, unterer Border `#f0e6d6`
- Aktiver Tab: `color: #c2410c`, `border-bottom: 2.5px solid #c2410c`
- Logo: Icon (oranges T) + Schriftzug "tutti"
- Rechts: kontextabhängiger Primär-Button (z.B. "Neues Buch" auf Marschbücher-Tab)

### Tab-Seiten

| Tab | Inhalt |
|---|---|
| Marschbücher | Stats-Zeile + Kachel-Grid + Letzte Aktivität (Hauptansicht) |
| Noten hochladen | Bestehender Upload-Flow, neu gestylt |
| Bildeditor | Bestehender Editor, neu gestylt |
| Geräte | Bestehende Geräte-Ansicht, neu gestylt |

Dark-Mode-Toggle bleibt erhalten (Topbar rechts).

---

## Seite: Marschbücher (Hauptansicht)

### Stats-Zeile
4 Kacheln nebeneinander: **Marschbücher / Märsche / Stimmen / Geräte online**  
— weiße Karte, Border `#f0e6d6`, Border-Radius 12px

### Buch-Kacheln (Grid)
- 4 Spalten (responsive: 2 auf < 800px)
- Jede Kachel: farbiger Gradient-Cover (90px hoch) + Buch-Name + Marsch-Anzahl + Fortschrittsbalken (orange → rot)
- Cover-Farbe: wird automatisch nach Buch-Index aus 7 Gradient-Presets gewählt (keine DB-Änderung nötig)
- Hover: `translateY(-2px)` + leichter Schatten
- Letzte Kachel: gestrichelte „+ Buch hinzufügen"-Karte
- „Letzte Aktivität"-Liste darunter (Datum, Typ, farbiger Dot)

### Buch-Detailansicht (nach Klick auf Kachel)
- Breadcrumb: `← Alle Bücher / Marschbuch 2024`
- Buch-Header: Cover-Thumbnail + Name + Fortschrittsbalken + Aktionen (Umbenennen / Auto-nummerieren / + Marsch)
- Warning-Banner wenn unvollständige Märsche vorhanden
- Märsche-Liste:
  - Zeile: `⠿ [Nr] [Name] [Instrument-Dots] [%] [Aktionen on hover]`
  - Dots: grün = vorhanden, rosa = fehlt, grau = nicht zugewiesen
  - Zeilen mit < 50% Vollständigkeit: orange hervorgehoben (`background: #fffbf5`, `border-color: #fed7aa`)
  - Drag & Drop (SortableJS) für Reihenfolge
  - Anzeigenummer inline editierbar (wie bisher)

---

## Marsch-Detailansicht (nach Klick auf Marsch-Zeile)

Expandiert **inline** unterhalb der Marsch-Zeile (kein Seitenwechsel, kein Modal):
- Instrument-Pills gruppiert (Holz / Blech / Schlagwerk) — wie aktuell
- Seiten-Vorschau je Stimme
- Direkter Link zum Bildeditor

---

## Bestehende Funktionen — erhalten

Alle bestehenden JS-Funktionen und API-Aufrufe bleiben unverändert. Nur CSS und HTML-Struktur werden neu geschrieben. Folgende Funktionen explizit erhalten:

- `showPage()` / `_doShowPage()` Tab-Wechsel
- `loadMaersche()`, `saveMaerscheOrder()`, `saveAnzeigenummer()`
- `autoNummerieren()`, `handleFiles()`, `kiUpload()`
- `buildInstrPills()` / `buildEditorInstrPills()`
- `offerUndo()`, `trapFocus()` (WCAG)
- Dark-Mode Toggle (`[data-dark]`)
- Notyf Toasts, SortableJS, hotkeys-js

---

## Technische Constraints

- Vanilla JS — kein Framework-Wechsel
- Einzel-Datei (`templates/index.html`) — keine Build-Pipeline
- Flask-API unverändert
- WCAG AA: skip-link, aria-labels, focus-visible, Kontrastverhältnis ≥ 4.5:1 für Text3

---

## Was sich ändert

| Vorher | Nachher |
|---|---|
| Linke Sidebar (220px fix) | Horizontale Topbar |
| Neutrales Grau/Weiß | Warme Töne, Orange-Akzent |
| Tab-basierte SPA mit 5 Tabs | Gleiche Tabs, neue visuelle Behandlung |
| Tabellen für Märsche | Karten-Grid + Zeilen-Liste mit Dots |
| Separate Dashboard-Seite | Stats direkt auf Marschbücher-Tab |
| Kein Fortschrittsanzeiger | Fortschrittsbalken pro Buch + Dot-Status pro Marsch |
