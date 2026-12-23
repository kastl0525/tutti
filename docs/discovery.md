# Server-Erkennung (Discovery) – Protokoll v2

PocketBook und Tablet finden den Tutti-Server im WLAN ohne eingetippte IP-Adresse. Alle Pakete sind ASCII, genau ein UDP-Datagramm, ohne Zeilenende (ein abschließendes `\n` bzw. `\r\n` in der Anfrage wird toleriert).

| Richtung | Ziel | Inhalt |
|---|---|---|
| Gerät → Server (Anfrage) | Broadcast `255.255.255.255` an Port `5001` **und** `47801` (und jeweils an die gespeicherte Adresse) | `TUTTI?2` |
| Server → Gerät (Antwort) | Unicast an Absenderadresse/-port | `TUTTI!2 <http_port> <name>` |
| Server → alle (Ankündigung) | alle 3 s, Broadcast **je Interface** an dessen Broadcast-Adresse, Port `5002` | `TUTTI!2 <http_port> <name>` |

- `<http_port>`: Dezimalzahl, normalerweise `5000`.
- `<name>`: `server_name` aus `tutti.toml` (Standard `Tutti`), höchstens 32 Byte; Leer-, Steuer- und Nicht-ASCII-Zeichen werden zu `_`.
- Die Serveradresse ist die Absenderadresse des Pakets.
- Alles andere (anderes Präfix, andere Version, Zusatzzeichen) wird ignoriert und nicht beantwortet.

## Zwei Anfrage-Ports

Der Server hört auf UDP `5001` und `47801`. Ist einer belegt (beobachtet: `tagsrv.exe` auf 5001), läuft die Suche über den anderen; der Server meldet das beim Start als Hinweis. Nur wenn beide belegt sind, warnt er: Dann finden Geräte ihn nur noch über die Ankündigung oder eine eingegebene Adresse. Die App fragt immer auf beiden Ports.

## Warum zwei Wege

- **Anfrage/Antwort** ist schnell, scheitert aber, wenn ein Hotspot Broadcasts vom Gerät blockiert.
- **Ankündigung** pro Interface: Ein Windows-PC hat oft mehrere Interfaces (WLAN, Ethernet, WSL, WARP). Ein einziges Paket an `255.255.255.255` geht nur über eines davon hinaus; deshalb bindet der Server für jedes Interface einen eigenen Socket an dessen Adresse und sendet an dessen Broadcast-Adresse. Fällt ein Interface aus, laufen die anderen weiter.

## Client (PocketBook)

Umsetzung: `app/src/discovery_proto.c` (Parser, `resolve_server`, auf dem Host getestet) und `app/src/discovery_net.c` (Sockets).

1. WLAN verbinden (`NetConnect`, bis zu 5 s auf `NET_CONNECTED` warten) – ohne aktives WLAN kein UDP-Empfang.
2. Ein Socket ist an `0.0.0.0:5002` gebunden (`SO_REUSEADDR`) und empfängt Ankündigungen; ein zweiter sendet `TUTTI?2` an `255.255.255.255` auf Port 5001 und 47801 und zusätzlich per Unicast an die gespeicherte Adresse, jede Sekunde erneut, und empfängt darauf die Unicast-Antwort. Beide werden mit `select` gleichzeitig abgefragt, insgesamt höchstens 3 s.
3. Jedes gültige `TUTTI!2`-Paket von einem der beiden Sockets ergibt eine Kandidaten-Adresse (Absenderadresse + Port, doppelte zählen einmal, höchstens 4). Nach dem ersten Treffer wird noch 0,7 s weiter gehört, weil ein PC mit mehreren Netzwerkadaptern (VPN, VirtualBox, Hyper-V, WSL) unter mehreren Adressen antworten kann, von denen nicht jede vom Gerät erreichbar ist. Gültig heißt: genau `TUTTI!2 <port> <name>`, Port 1–65535 ohne Vorzeichen, Name 1–32 sichtbare ASCII-Zeichen ohne Leerzeichen; ein abschließendes `\n`/`\r\n` wird toleriert. Alles andere wird verworfen.
4. Reihenfolge der Versuche: zuerst die gespeicherte Adresse (die zuletzt funktionierende oder von Hand eingegebene), dann die gefundenen in Empfangsreihenfolge. Die App ruft `GET /api/device/me` der Reihe nach auf; genommen wird die erste, an der die Anmeldung gilt. Kennt kein erreichbarer Server das Gerät, meldet es sich nur am gespeicherten neu an (ohne gespeicherte Adresse am ersten gefundenen); ein fremder Tutti im WLAN ersetzt die Anmeldung nie. Adresse und Name stehen dann in `/mnt/ext1/tutti/config.ini` (`server`, `port`, `server_name`).
5. Hat die Suche nichts gehört, zeigt die App beim Verbinden „Suche ohne Treffer – verwende gespeicherte Adresse …“.
6. Keine Adresse bekannt: „Kein Tutti-Server im WLAN gefunden“. Keine antwortet: „Server nicht erreichbar“ mit der versuchten Adresse.

Es wird bei jedem Sync zuerst gesucht, damit ein Wechsel des Netzes (Probelokal-WLAN ↔ Handy-Hotspot) ohne Eingabe funktioniert.

Der Windows-Firewall-Dialog beim ersten Start muss für private Netze erlaubt werden (UDP 5001 und 47801 eingehend, TCP 5000 eingehend).
