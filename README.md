<p align="center">
  <img src="custom_components/ha_parameter/brand/logo.png" alt="ParaMeter" width="180" />
</p>

# ParaMeter – Home Assistant Custom Integration

Benutzerdefinierte Home-Assistant-Integration zum automatischen Auslesen von Verbrauchs- und Zählerdaten über OIDC-PKCE und eine JSON-API.

## Funktionen
- Einrichtung komplett über die Home-Assistant-Oberfläche (**Config Flow**)
- Keine externen Abhängigkeiten (nutzt nur `aiohttp` aus Home Assistant)
- Regelmäßige Abfrage (standardmäßig alle 12 Stunden sowie bei jedem Neuladen der Integration)
- Sensoren für Verbrauchskategorien (`Heizung`, `Warmwasser`, `Kaltwasser`) sowie alle einzelnen Zähler (inkl. Anfangs-/Endstand, Raum und Vormonatsvergleich als Attribute)

## Installation

### Option 1: Über HACS (Benutzerdefiniertes Repository)
1. Öffne **HACS → Integrationen → ⋮ → Benutzerdefinierte Repositories**.
2. Füge die URL dieses privaten Repositories hinzu (Kategorie: **Integration**).
3. Installiere **ParaMeter** und starte Home Assistant neu.

### Option 2: Manuell
1. Kopiere den Ordner `custom_components/ha_parameter` nach `/config/custom_components/ha_parameter/`.
2. Starte Home Assistant neu.

## Einrichtung
1. Gehe zu **Einstellungen → Geräte & Dienste → Integration hinzufügen**.
2. Suche nach **ParaMeter**.
3. Melde dich mit deiner E-Mail-Adresse und deinem Passwort an.

---

## Rechtliche Hinweise & Haftungsausschluss

- **Inoffizielles Community-Projekt (No Affiliation):** Dies ist ein unabhängiges, inoffizielles Open-Source-Community-Projekt. Es besteht keine offizielle Verbindung, Freigabe, Unterstützung oder Partnerschaft mit dem jeweiligen Dienstanbieter oder Rechteinhaber.
- **Nutzung auf eigenes Risiko & AGB:** Die Nutzung erfolgt ausschließlich mit deinen eigenen Zugangsdaten und in eigener Verantwortung. Bitte prüfe vor der Verwendung selbst, ob die Nutzung mit deinen jeweiligen Vertrags- und Nutzungsbedingungen vereinbar ist.
- **Datenschutz:** Deine Zugangsdaten sowie die abgerufenen Verbrauchs- und Zählerdaten werden ausschließlich lokal in deiner Home-Assistant-Instanz gespeichert und verarbeitet. Durch diese Integration findet keine Weitergabe von Daten an unbeteiligte Dritte statt.

