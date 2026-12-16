# Server-Erkennung (Discovery) – Protokoll v2

Das PocketBook findet den Tutti-Server im WLAN ohne eingetippte IP-Adresse. Alle Pakete sind ASCII, genau ein UDP-Datagramm, ohne Zeilenende (ein abschließendes `\n` bzw. `\r\n` in der Anfrage wird toleriert).

| Richtung | Ziel | Inhalt |
|---|---|---|
| Gerät → Server (Anfrage) | Broadcast `255.255.255.255:5001` (und gespeicherte Adresse) | `TUTTI?2` |
| Server → Gerät (Antwort) | Unicast an Absenderadresse/-port | `TUTTI!2 <http_port> <name>` |
| Server → alle (Ankündigung) | alle 3 s, Broadcast **je Interface** an dessen Broadcast-Adresse, Port `5002` | `TUTTI!2 <http_port> <name>` |

- `<http_port>`: Dezimalzahl, normalerweise `5000`.
- `<name>`: `server_name` aus `tutti.toml` (Standard `Tutti`), höchstens 32 Byte; Leer-, Steuer- und Nicht-ASCII-Zeichen werden zu `_`.
- Die Serveradresse ist die Absenderadresse des Pakets.
- Alles andere (anderes Präfix, andere Version, Zusatzzeichen) wird ignoriert und nicht beantwortet.

## Warum zwei Wege

- **Anfrage/Antwort** ist schnell, scheitert aber, wenn ein Hotspot Broadcasts vom Gerät blockiert.
- **Ankündigung** pro Interface: Ein Windows-PC hat oft mehrere Interfaces (WLAN, Ethernet, WSL, WARP). Ein einziges Paket an `255.255.255.255` geht nur über eines davon hinaus; deshalb bindet der Server für jedes Interface einen eigenen Socket an dessen Adresse und sendet an dessen Broadcast-Adresse. Fällt ein Interface aus, laufen die anderen weiter.

## Client (PocketBook)

1. WLAN verbinden (ohne aktives WLAN kein UDP-Empfang).
2. Auf UDP 5002 lauschen und gleichzeitig `TUTTI?2` an 5001 senden (Broadcast und gespeicherte Adresse); bis zu ~3 s warten.
3. Erstes gültiges `TUTTI!2`-Paket gewinnt; Adresse und Port werden gespeichert.
4. Kommt nichts, die gespeicherte Adresse verwenden.

Der Windows-Firewall-Dialog beim ersten Start muss für private Netze erlaubt werden (UDP 5001 eingehend, TCP 5000 eingehend).
