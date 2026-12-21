# Tablet-App (Android)

Für Sitzkonzerte und Proben: zeigt Marschbücher und Konzertmappen der Stimmen eines Musikers auf einem Android-Tablet (ab Android 8). Das PocketBook bleibt für die Marschmusik; beide Geräte eines Musikers bekommen dieselben Stimmen (Web › Musiker).

## Installation

`tutti-<version>-android.apk` aus dem Release auf das Tablet laden und öffnen. Android fragt einmal, ob Installationen aus dieser Quelle erlaubt sind. Ein Update wird einfach drüber installiert, Noten und Markierungen bleiben. Ausnahme: Fassungen bis 2.4.3 waren je Release anders signiert und müssen vor 2.4.4 einmal deinstalliert werden; dabei gehen die Markierungen verloren.

## Ablauf

1. App öffnen: Sie sucht den Server im WLAN (wie das PocketBook, `docs/discovery.md`) und meldet sich mit einer zufälligen Kennung (`tutti-…`) an.
2. Im Web unter *Musiker* das Tablet einem Musiker zuordnen.
3. *Jetzt synchronisieren*: Stimme wird gewählt (bei einer automatisch), Seiten werden geladen und per SHA-256 geprüft; ein Abbruch lässt den alten Stand gültig. Danach werden die Markierungen abgeglichen.
4. Danach synchronisiert die App von selbst im Hintergrund: beim Öffnen und wenn sie nach mehr als 15 Minuten wieder in den Vordergrund kommt (nicht während Noten offen sind). Die Kopfzeile zeigt den Stand („Stand 14:05“, „Offline“); Tippen darauf synchronisiert sofort.

## Bedienung

- **Bibliothek**: Marschbücher und Konzertmappen als Karten (Umschalter, wenn es beides gibt). Karten und Stücke mit neuen oder geänderten Noten tragen „neu“, bis das Stück geöffnet wird. Oben: Stimme (Tippen wechselt), Stand des Synchronisierens, Einstellungen.
- **Marschbuch/Konzertmappe**: Stücke mit Nummer, Seitenzahl und „markiert“; ab 9 Stücken Suche nach Nummer oder Name.
- **Blättern**: wischen, am linken/rechten Rand tippen oder per Pedal/Tastatur (Bild ↑/↓, Pfeiltasten, Leertaste). Am Ende eines Stücks geht es mit dem nächsten weiter. Tippen in der Mitte blendet die Kopfzeile aus. Konzertmappen quer: zwei A4-Seiten nebeneinander. Der Bildschirm bleibt an, solange Noten offen sind.
- **Vergrößern**: zwei Finger auseinanderziehen, mit einem Finger verschieben, *100 %* setzt zurück. Vergrößert blättert Wischen nicht.
- **Markieren** (Button *Markieren*): Werkzeugleiste unten mit *Stift* (Rot, Blau, Grün, Schwarz; fein, mittel, breit), *Textmarker*, *Radierer* (über eine Markierung wischen oder tippen), *Zeichen* (Atemzeichen, Fermate, Brille, pp–ff, Crescendo, Decrescendo; antippen setzt es), *Text*, *Rückgängig*, *Fertig*. Mit zwei Fingern lässt sich auch beim Markieren vergrößern.
- **Markierungen sichern**: Sie gehören dem Musiker und werden auf dem Server gesichert – ein paar Sekunden nach der letzten Änderung, beim Verlassen der Noten und bei jedem Synchronisieren. Ein zweites Tablet desselben Musikers oder eine Neuinstallation bekommt sie beim Synchronisieren. Wurde dieselbe Seite auf zwei Tablets geändert, gilt die zuletzt gesicherte. Wird das Tablet einem anderen Musiker zugeordnet, verschwinden die Markierungen des vorigen vom Tablet (auf dem Server bleiben sie).
- **Einstellungen**: Stimme, Server-Adresse, belegter Speicher (Noten nicht mehr zugewiesener Stimmen löscht das Synchronisieren), Seriennummer und Version.

## Technik

`android/`: Kotlin, Jetpack Compose, keine Bibliotheken außer AndroidX. Gestaltung nach dem Design System „Tutti“ (Farben, Instrument Sans als statische Schnitte in `res/font`, Lizenz `android/FONT-LICENSE.txt`, SIL OFL 1.1). Dateien nur unter Stimmen- und Seiten-IDs (`files/tutti/<stimme>/pages/<id>.png`, `files/tutti/annotations/<id>.json`; Format `{"v": 2, "items": […]}`, liest auch v1). Logik ohne Android-APIs in `core/` (Markierungen, Radierer, Abgleich, Zoom, neue Stücke) mit JVM-Tests.. Klartext-HTTP nur, weil Tutti bewusst im Heimnetz ohne TLS läuft.

Bauen: `gradle -p android testDebugUnitTest assembleRelease` (JDK 17, Android SDK 34, Gradle 8.9). CI-Job `android`, Release-Datei `tutti-<version>-android.apk`.
