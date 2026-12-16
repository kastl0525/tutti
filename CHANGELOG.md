# Changelog

## 2.0.0 (in Arbeit)

Kompletter Neuaufbau als Monorepo (`server/`, `web/`, `app/`). Keine Kompatibilität zu v1.

- Server als Python-Paket mit REST-API auf IDs, Auslieferung als Windows-`.exe`.
- Web-Oberfläche neu in Svelte, ohne CDN-Abhängigkeiten.
- PocketBook-App in testbare Module zerlegt; Sync über ein Manifest pro Instrument.
- Geräte registrieren sich mit Token; Geräte lassen sich im Web löschen.
- Login gegen Durchprobieren gedrosselt.
- Ein gemeinsamer Instrument-Katalog in `shared/instruments.json`.
