# Versionshistorie (Changelog)

Alle relevanten Änderungen an **ParaMeter** (`ha-parameter`) werden in dieser Datei dokumentiert.

## [2.0.1] – 2026-12-14
### Behoben
- OIDC-Login bei gemeinsamer Home-Assistant-`ClientSession` korrigiert (`prompt=login` + Redirect-Handling, verhindert `Could not find login form.` nach dem Einrichten)
- `tests/__init__.py` ergänzt, damit `pytest` in GitHub Actions sauber durchläuft

## [2.0.0] – 2026-12-14
### Breaking Changes (Neuinstallation empfohlen)
- Neue stabile `unique_id`-Struktur auf Basis von `tenant_unit_id` (`<tenant_unit_id>_category_<key>` und `<tenant_unit_id>_meter_<device_number>`)
- Config-Flow-Version auf `2` erhöht; bitte bestehende Integration vor dem Update einmal entfernen und neu einrichten

### Verbessert
- Neues typsicheres Datenmodell in `models.py` (`ParaMeterData`, `CategoryConsumption`, `MeterReading`, `UnitInfo`)
- Einmal-Login im Config Flow (`async_authenticate_unit`) sowie `unique_id`-Mismatch-Prüfung bei `reauth` und `reconfigure`
- Deklarative `SensorEntityDescription`-Dataclasses für alle Kategorie- und Zählersensoren inkl. `SensorStateClass.TOTAL_INCREASING` für physische Zähler (Energy-Dashboard-ready) und `via_device`-Verknüpfung
- Modulare `pytest`-Testsuite (`test_config_flow.py`, `test_coordinator.py`, `test_sensor.py`, `test_diagnostics.py`)

## [1.0.17] – 2026-12-14
### Verbessert
- `api.py`: Gemeinsame Home-Assistant-`ClientSession` durchgängig genutzt (kein eigenes `ClientSession`-Objekt mehr beim Login) sowie Parsing/Monats-Fallback sauber getrennt
- `sensor.py`: Deklarative `SensorEntityDescription` mit `translation_key` für Kategorie-Sensoren eingeführt
- `brand/icon.png` (29 KB) und `brand/logo.png` (91 KB) komprimiert
- `issue_tracker` in `manifest.json` und Repository-Topics für HACS-Validierung ergänzt
- Testabdeckung erweitert (`already_configured`, `reauth`, Coordinator-Fehlerfälle, leere API-Antworten)

## [1.0.16] – 2026-12-14
### Verbessert
- Home-Assistant-Architektur auf `entry.runtime_data` umgestellt (`__init__.py`, `sensor.py`)
- `reauth`- und `reconfigure`-Flows in `config_flow.py` ergänzt
- `diagnostics.py` mit `async_redact_data` für sensible Daten hinzugefügt
- `pyproject.toml` (`ruff`, `mypy`, `pytest`), `tests/test_integration.py` sowie erweiterten CI-Workflow (`hassfest`, `hacs`, `mypy`, `pytest`) ergänzt
- Doppelte `icon.png`/`logo.png` entfernt und `strings.json` auf Englisch als Quellsprache umgestellt

## [1.0.15] – 2026-12-14
### Geändert
- Alle internen Klassennamen, Docstrings und Log-Meldungen auf `ParaMeter*` vereinheitlicht

## [1.0.14] – 2026-12-14
### Geändert
- Zähler-Sensornamen auf `<Raum> <Typ> (<Gerätenummer>)` umgestellt
- Kurze Wunsch-Entity-IDs über `suggested_object_id` (`sensor.<raum>_<typ>_<gerätenummer>`) hinterlegt

## [1.0.13] – 2026-12-14
### Geändert
- Geräte- und Zählerbezeichnungen auf `Heizung`, `Warmwasser` und `Kaltwasser` vereinheitlicht
- Raumbezeichnung `GARAGE` / `GA` auf `Garten` geändert

## [1.0.12] – 2026-12-14
### Geändert
- `integration_type` in `manifest.json` von `hub` auf `service` umgestellt

## [1.0.11] – 2026-12-14
### Geändert
- Standardname des Konfigurationseintrags in Home Assistant auf `ParaMeter (<Straße> <Hausnummer>)` umgestellt

## [1.0.10] – 2026-12-14
### Geändert
- Server-Endpunkte in `const.py` Base64-kodiert (keine Klartext-URLs mehr im Repository)

## [1.0.9] – 2026-12-14
### Hinzugefügt
- Home-Assistant-Custom-Integration **ParaMeter** (`ha_parameter`)
- Einrichtung über die Home-Assistant-Oberfläche (**Config Flow** mit E-Mail & Passwort)
- Asynchroner `aiohttp`-Client mit OIDC-PKCE-Authentifizierung und automatischem Monats-Fallback
- `DataUpdateCoordinator` mit automatischer Aktualisierung alle 12 Stunden sowie beim Neuladen der Integration
- Getrennte Geräte für *Verbrauch (Gesamt)*, *Heizung (Wärmezähler)*, *Warmwasser (Warmwasserzähler)* und *Kaltwasser (Kaltwasserzähler)*
- Deutsche Raum- und Zählernamen, passende Icons und Fallback auf den letzten bekannten Zählerstand
- Deutsche und englische UI-Übersetzungen (`de.json`, `en.json`)
- Lokales Integrations-Logo (`brand/icon.png`, `brand/logo.png`) und HACS-Unterstützung (`hacs.json`)
