# Tablet-App (Android)

Für Sitzkonzerte und Proben: zeigt Marschbücher und Konzertmappen der Stimmen eines Musikers auf einem Android-Tablet (ab Android 8). Das PocketBook bleibt für die Marschmusik; beide Geräte eines Musikers bekommen dieselben Stimmen (Web › Musiker).

## Installation

`tutti-<version>-android.apk` aus dem Release auf das Tablet laden und öffnen. Android fragt einmal, ob Installationen aus dieser Quelle erlaubt sind. Ein Update wird einfach drüber installiert, Noten und Markierungen bleiben. Ausnahme: Fassungen bis 2.4.3 waren je Release anders signiert und müssen vor 2.4.4 einmal deinstalliert werden; dabei gehen die Markierungen verloren.

## Ablauf

1. App öffnen: Sie sucht den Server im WLAN (wie das PocketBook, `docs/discovery.md`) und meldet sich mit einer zufälligen Kennung (`tutti-…`) an.
2. Im Web unter *Musiker* das Tablet einem Musiker zuordnen.
3. *Jetzt synchronisieren*: Stimme wird gewählt (bei einer automatisch), Seiten werden geladen und per SHA-256 geprüft; ein Abbruch lässt den alten Stand gültig.
4. Danach synchronisiert die App von selbst im Hintergrund: beim Öffnen und wenn sie nach mehr als 15 Minuten wieder in den Vordergrund kommt (nicht während Noten offen sind). Die Kopfzeile zeigt den Stand („Stand 14:05“, „Offline“); Tippen darauf synchronisiert sofort.

## Bedienung

- **Bibliothek**: Marschbücher und Konzertmappen als Karten (Umschalter, wenn es beides gibt). Karten und Stücke mit neuen oder geänderten Noten tragen „neu“, bis das Stück geöffnet wird. Oben: Stimme (Tippen wechselt), Stand des Synchronisierens, Einstellungen.
- **Marschbuch/Konzertmappe**: Stücke mit Nummer, Seitenzahl und „markiert“; ab 9 Stücken Suche nach Nummer oder Name.
- **Blättern**: wischen, am linken/rechten Rand tippen oder per Pedal/Tastatur (Bild ↑/↓, Pfeiltasten, Leertaste). Am Ende eines Stücks geht es mit dem nächsten weiter. Tippen in der Mitte blendet die Kopfzeile aus. Konzertmappen quer: zwei A4-Seiten nebeneinander. Der Bildschirm bleibt an, solange Noten offen sind.
- **Vergrößern**: zwei Finger auseinanderziehen, mit einem Finger verschieben, *100 %* setzt zurück. Vergrößert blättert Wischen nicht.
- **Markieren** (Button *Markieren*): Werkzeugleiste unten mit *Stift* (Rot, Blau, Grün, Schwarz; fein, mittel, breit), *Textmarker*, *Radierer* (über eine Markierung wischen oder tippen), *Zeichen* (Atemzeichen, Fermate, Brille, pp–ff, Crescendo, Decrescendo; antippen setzt es), *Text*, *Rückgängig*, *Fertig*. Zeichen und Text gibt es klein, mittel und groß. Die Leiste hat immer dieselbe Größe: oben die Werkzeuge, darunter die Einstellungen des gewählten Werkzeugs. Sie liegt unter der Seite und verdeckt keine Noten; die Seite wird beim Markieren dafür etwas kleiner. Auf schmalen Tablets heißt *Rückgängig* „↺“. Mit zwei Fingern lässt sich auch beim Markieren vergrößern.
- **Zeichen und Texte ändern**: Mit *Zeichen* oder *Text* ein gesetztes Zeichen bzw. einen Text ziehen verschiebt es. Antippen wählt es (gestrichelter Rahmen); dann ändern die Größe-Knöpfe seine Größe. Mit *Text* öffnet Antippen den Text zum Ändern oder Löschen.
- **Update**: Bringt der Server eine neuere App mit, zeigt die Bibliothek „Neue App-Version … auf dem Server“ mit *Installieren* (auch in den Einstellungen). Die App lädt sie vom Server und öffnet die Android-Installation; beim ersten Mal fragt Android, ob Tutti Apps installieren darf.
- **Markierungen** sind persönlich und bleiben nur auf diesem Tablet, auch über Synchronisieren und Updates hinweg; der Server bekommt sie nie. Beim Deinstallieren der App gehen sie verloren. Ersetzt der Kapellmeister im Web eine Seite, auf der Markierungen liegen, bleiben sie stehen; das Synchronisieren meldet es, und die Notenansicht zeigt auf dieser Seite „Markierungen prüfen“, bis *Erledigt* getippt wird.
- **Einstellungen**: Stimme, Server-Adresse, belegter Speicher (Noten nicht mehr zugewiesener Stimmen löscht das Synchronisieren), Seriennummer und Version.

## Technik

`android/`: Kotlin, Jetpack Compose, keine Bibliotheken außer AndroidX. Gestaltung nach dem Design System „Tutti“ (Farben, Instrument Sans als statische Schnitte in `res/font`, Lizenz `android/FONT-LICENSE.txt`, SIL OFL 1.1). Dateien nur unter Stimmen- und Seiten-IDs (`files/tutti/<stimme>/pages/<id>.png`, `files/tutti/annotations/<id>.json`; Format `{"v": 2, "items": […]}`, liest auch v1). Logik ohne Android-APIs in `core/` (Markierungen, Radierer, Zoom, neue und ersetzte Seiten) mit JVM-Tests. Klartext-HTTP nur, weil Tutti bewusst im Heimnetz ohne TLS läuft.

Bildschirmfotos und Ansichts-Tests: `gradle -p android testDebugUnitTest --tests "*ScreenshotTest*" -PtuttiScreens=<ordner>`.

Ganze App gegen den echten Server: `python tools/e2e_tablet.py gradle -p android testDebugUnitTest --tests "*RealServerTest*"` (Port 5000 muss frei sein).

Bauen: `gradle -p android testDebugUnitTest assembleRelease` (JDK 17, Android SDK 34, Gradle 8.9). CI-Job `android`, Release-Datei `tutti-<version>-android.apk`.
