# Tablet-App (Android)

Für Sitzkonzerte und Proben: zeigt Marschbücher und Konzertmappen der Stimmen eines Musikers auf einem Android-Tablet (ab Android 8). Das PocketBook bleibt für die Marschmusik; beide Geräte eines Musikers bekommen dieselben Stimmen (Web › Musiker).

## Installation

`tutti-<version>-android.apk` aus dem Release auf das Tablet laden und öffnen. Android fragt einmal, ob Installationen aus dieser Quelle erlaubt sind. Ein Update wird einfach drüber installiert, Noten und Markierungen bleiben. Ausnahme: Fassungen bis 2.4.3 waren je Release anders signiert und müssen vor 2.4.4 einmal deinstalliert werden; dabei gehen die Markierungen verloren.

## Ablauf

1. App öffnen: Sie sucht den Server im WLAN (wie das PocketBook, `docs/discovery.md`) und meldet sich mit einer zufälligen Kennung (`tutti-…`) an.
2. Im Web unter *Musiker* das Tablet einem Musiker zuordnen.
3. *Synchronisieren*: Stimme wird gewählt (bei einer automatisch), Seiten werden geladen und per SHA-256 geprüft; ein Abbruch lässt den alten Stand gültig.

## Bedienung

- Reiter *Marschbücher* und *Konzertmappen*, darin Märsche bzw. Stücke mit Nummer.
- Blättern: wischen, am linken/rechten Bildschirmrand tippen oder per Pedal/Tastatur (Bild ↑/↓, Pfeiltasten, Leertaste). Am Ende eines Stücks geht es mit dem nächsten weiter. Tippen in der Mitte blendet die Kopfzeile aus.
- Konzertmappen quer: zwei A4-Seiten nebeneinander.
- Markieren: Stift Rot, Blau, Grün oder Textmarker wählen, zeichnen, *Rückgängig*, *Fertig*. Markierungen bleiben auf dem Tablet (je Seite), auch nach einem Sync.

## Technik

`android/`: Kotlin, Jetpack Compose, keine Bibliotheken außer AndroidX. Dateien nur unter Stimmen- und Seiten-IDs (`files/tutti/<stimme>/pages/<id>.png`, `files/tutti/annotations/<id>.json`). Klartext-HTTP nur, weil Tutti bewusst im Heimnetz ohne TLS läuft.

Bauen: `gradle -p android testDebugUnitTest assembleRelease` (JDK 17, Android SDK 34, Gradle 8.9). CI-Job `android`, Release-Datei `tutti-<version>-android.apk`.
