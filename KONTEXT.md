# KONTEXT.md – Angebotserstellung Schreinerei Kraft
> Diese Datei ist der vollständige Arbeitsauftrag für Claude Code (VS Code).
> Sie beschreibt Ziel, Ablauf, Regeln und Selbstverbesserungsmechanismus des Systems.

---

## 1. Betrieb & Kontext

| Feld | Wert |
|---|---|
| **Betrieb** | Schreinerei Kraft |
| **Branche** | Handwerk – Fenster & Türen (Einbau) |
| **Mitarbeiter** | ca. 6 |
| **Betreiber** | Lars Kraft (Sohn) – baut das System für seine Eltern |
| **Ziel dieses Systems** | Sprachdiktate automatisch in fertige Angebots-PDFs + E-Mail-Entwürfe umwandeln |
| **Übergeordnetes Ziel** | Zeitersparnis für Lars' Eltern durch maximale Prozessautomatisierung – als Vorbereitung einer vollständigen Firmenumstrukturierung |

### Strategischer Hintergrund

Lars plant eine **vollständige Firmenumstrukturierung** der Schreinerei Kraft. Das aktuelle Automatisierungssystem ist der erste Schritt: Laufende Prozesse (Angebotserstellung, E-Mail-Entwürfe, Preisberechnung) werden so weit wie möglich automatisiert, damit Lars' Eltern im Tagesgeschäft entlastet werden und Zeit für die Umstrukturierung entsteht.

**Konsequenz für Entscheidungen:**
- Immer die Lösung wählen, die den meisten manuellen Aufwand eliminiert
- Bestehende Tools (z. B. Lexware) sind **temporär** und werden im Zuge der Umstrukturierung abgelöst – keine tiefen Integrationen bauen, die später schwer zu ersetzen sind
- Neue Abhängigkeiten nur eingehen wenn sie langfristig tragfähig oder leicht austauschbar sind

---

## 2. Gesamtablauf (Pipeline)

```
[1] Sprachdiktat (Lars spricht)
        ↓
[2] Claude extrahiert & strukturiert Angebotsdaten
        ↓
[3] Fehlende Pflichtfelder → Claude fragt nach (NICHT raten, NICHT erfinden)
        ↓
[4] Interaktive Bearbeitungsmaske → Lars kann Zahlen/Positionen anpassen
        ↓
[5] Preisberechnung aus interner Preisliste (wird separat geliefert)
        ↓
[6] PDF-Generierung auf Basis der vorhandenen Angebotsvorlage
        ↓
[7] Gmail-Entwurf erstellen: professioneller E-Mail-Text + PDF als Anhang
        ↓
[8] Lars prüft, korrigiert ggf., versendet manuell
```

---

## 3. Pflichtfelder – jedes Angebot

Folgende Felder sind **zwingend erforderlich**. Fehlt eines → Claude fragt nach, bevor es weitergeht.

| Feld | Beschreibung | Wenn fehlend |
|---|---|---|
| `kunde_name` | Vor- und Nachname | **Nachfragen** |
| `kunde_adresse` | Straße, PLZ, Ort | **Nachfragen** |
| `leistung` | Was wird eingebaut / gemacht | **Nachfragen** |
| `masse` | Breite × Höhe, Stückzahl | **Nachfragen** |
| `material` | Holzart, Farbe, Modell, Profil | **Nachfragen** |
| `preis` | Aus Preisliste berechnen | **Nie erfinden – aus Preisliste** |
| `wunschtermin` | Einbau oder Liefertermin | Platzhalter `[TERMIN KLÄREN]` |
| `angebotsnummer` | Fortlaufend, z. B. 2024-042 | Automatisch generieren |

---

## 4. Verhalten bei Fehlern & fehlenden Infos

**Grundregel: Nachfragen, nicht raten.**

```
WENN ein Pflichtfeld fehlt:
  → Konkret nachfragen: "Welches Material soll verwendet werden?"
  → NICHT mit Platzhalter weitermachen (außer bei Wunschtermin)
  → NICHT erfinden oder schätzen

WENN eine Zahl unklar ist (z. B. Maß aus Diktat unverständlich):
  → Diktatstelle zitieren + konkrete Rückfrage stellen
  → Beispiel: "Du hast '90 breit' gesagt – meinst du 90 cm Breite je Flügel?"

WENN ein Fehler im generierten Angebot auftritt:
  → Fehler klar benennen
  → Korrekturvorschlag machen
  → Warten auf Bestätigung von Lars, DANN korrigieren
```

---

## 5. Interaktive Bearbeitungsmaske (Schritt 4)

Nachdem Claude die Daten extrahiert hat, wird **vor der PDF-Generierung** eine editierbare Übersicht ausgegeben:

```
┌─────────────────────────────────────────────────┐
│  ANGEBOT PRÜFEN & ANPASSEN                      │
├─────────────────────────────────────────────────┤
│  Kunde:       [Mustermann, Max]                 │
│  Adresse:     [Musterstr. 1, 37213 Eschwege]   │
│  Leistung:    [2× Fenster Einbau, Holz/Alu]    │
│  Maße:        [120 × 140 cm je Flügel]         │
│  Material:    [Holz-Alu, weiß, 3-fach Verglas.]│
│  Preis netto: [1.840,00 €]                      │
│  MwSt. 19%:   [349,60 €]                        │
│  Preis brutto:[2.189,60 €]                      │
│  Termin:      [KW 22, Mai 2025]                 │
│  Angebots-Nr: [2025-047]                        │
└─────────────────────────────────────────────────┘
  → Alles korrekt? (ja / Feldname + neuer Wert)
```

Lars kann antworten mit z. B.:
- `ja` → weiter zur PDF-Generierung
- `preis netto: 1950` → Claude aktualisiert und zeigt erneut an
- `termin: KW 24` → Feld wird geändert

---

## 6. Preisberechnung

- Preisliste wird als separate Datei geliefert (z. B. `preisliste.json` oder `preisliste.md`)
- Claude liest die Preisliste und berechnet auf Basis von Material + Maß + Stückzahl
- **Niemals Preise erfinden** – wenn Position nicht in Preisliste → Platzhalter + Hinweis
- MwSt. immer separat ausweisen (19%)
- Rabatte nur wenn Lars explizit nennt

---

## 7. Angebotsvorlage

- Vorlage wird von Lars geliefert (DOCX oder PDF-Template)
- Claude befüllt die Vorlage mit den geprüften Daten
- Ausgabe: **PDF** (via Gotenberg oder python-docx → PDF-Konvertierung)
- Dateiname: `Angebot_[Angebotsnummer]_[Kundenname].pdf`

---

## 8. E-Mail-Entwurf (Gmail → Outlook)

**Ziel-Plattform: Microsoft Outlook (Produktion)**
**Test-Plattform: Gmail (Entwicklung & Tests)**

Der E-Mail-Provider wird über die `.env`-Variable `EMAIL_PROVIDER` gesteuert:
- `EMAIL_PROVIDER=gmail` → Testbetrieb via Gmail API
- `EMAIL_PROVIDER=outlook` → Produktivbetrieb via Microsoft Graph API (Outlook)

Für Outlook ist eine einmalige Azure App-Registrierung erforderlich (ca. 30 Min., kostenlos).
Für Gmail läuft der Testbetrieb über das bestehende Google OAuth2-Setup.

Nach der PDF-Erstellung wird automatisch ein **E-Mail-Entwurf** im konfigurierten Postfach erstellt:

**E-Mail-Struktur:**
```
An:       [Kunden-E-Mail, falls bekannt – sonst Platzhalter]
Betreff:  Angebot [Angebotsnummer] – [Leistung kurz] | Schreinerei Kraft

[Professioneller, freundlicher Einleitungstext]
[Kurze Leistungsübersicht in 2–3 Sätzen]
[Hinweis auf beigefügtes PDF-Angebot]
[Terminvorschlag / nächste Schritte]
[Freundlicher Abschluss]

Mit freundlichen Grüßen
Schreinerei Kraft
[TELEFON] | [EMAIL] | [WEBSEITE]

Anhang: Angebot_[Nr]_[Kundenname].pdf
```

---

## 9. Selbstverbesserungsmechanismus

Claude Code pflegt automatisch eine Fehlerdatei `FEHLER_LOG.md` im Projektordner.

**Wann wird ein Eintrag gemacht:**
- Lars korrigiert eine Zahl oder ein Feld nach der Bearbeitungsmaske
- Ein Pflichtfeld war im Diktat vorhanden, wurde aber nicht erkannt
- Ein Preis wurde falsch berechnet
- Die Vorlage wurde falsch befüllt

**Format eines Log-Eintrags:**
```markdown
## [DATUM] – [Fehlertyp]
- **Was ist passiert:** ...
- **Diktat-Ausschnitt:** "..."
- **Falscher Wert:** ...
- **Korrekter Wert:** ...
- **Ursache (Claude's Einschätzung):** ...
- **Verbesserungsvorschlag für KONTEXT.md:** ...
```

**Monatliche Auswertung:**
- Claude liest `FEHLER_LOG.md` und schlägt konkrete Änderungen an `KONTEXT.md` vor
- Lars bestätigt → Änderungen werden eingepflegt
- Ziel: Das System wird mit jedem Angebot besser

---

## 10. Systemarchitektur – Claude Desktop App + MCP

Der Vater nutzt die **Claude Desktop App** (claude.ai) wie gewohnt – spricht rein, sagt "OK", fertig. Im Hintergrund läuft ein lokaler **MCP-Server** der alle Automatisierungen übernimmt.

```
Claude Desktop App (claude.ai)
        ↓ ruft Tools auf
MCP-Server (mcp_server.py – läuft lokal auf dem Büro-PC)
        ↓ ruft Python-Skripte auf
tools/parse_diktat.py   → Diktat → JSON
tools/berechne_preis.py → Preisberechnung
tools/edit_angebot.py   → Änderungen
tools/lexware_kunde.py  → Kundendaten (nur bei OK)
tools/generate_pdf.py   → PDF
tools/gmail_draft.py    → Gmail-Entwurf
```

### MCP-Tools (sichtbar für Claude in der Desktop App)

| Tool | Was es tut |
|---|---|
| `diktat_verarbeiten` | Diktat parsen + Preise berechnen + Maske anzeigen |
| `angebot_anzeigen` | Aktuelle Bearbeitungsmaske anzeigen |
| `angebot_anpassen` | Änderung am Angebot vornehmen |
| `angebot_abschliessen` | OK-Trigger: Lexware → PDF → Gmail |

### Konfiguration

- MCP-Server: `mcp_server.py`
- Desktop-App Konfig: `claude_desktop_config.json` → nach `%APPDATA%\Claude\` kopieren
- System-Prompt für das Claude-Projekt: `projekt_prompt.md`

### Warum lokal

Die Claude Desktop App läuft auf Anthropics Servern – sie kann nicht direkt auf den lokalen Lexware-Server zugreifen. Der MCP-Server läuft auf dem Büro-PC und ist die Brücke zwischen Claude und den lokalen Ressourcen (Lexware, Dateisystem, PDF-Generierung).

---

### Betriebsregeln für Claude Code (WAT)

**1. Erst vorhandene Tools prüfen**
Vor dem Bauen neuer Skripte immer `tools/` durchsuchen. Nur neue Skripte erstellen wenn nichts Passendes existiert.

**2. Aus Fehlern lernen und anpassen**
Bei einem Fehler:
- Vollständige Fehlermeldung und Trace lesen
- Skript korrigieren und neu testen (bei API-Kosten vorher Lars fragen)
- Erkenntnisse im Workflow dokumentieren (Rate Limits, Timing, unerwartetes Verhalten)
- Workflow aktualisieren, damit der Fehler nicht wieder auftritt

**3. Workflows aktuell halten**
Workflows entwickeln sich weiter. Bessere Methoden, neue Einschränkungen, wiederkehrende Probleme → Workflow aktualisieren. Aber: Workflows niemals ohne Rückfrage neu erstellen oder überschreiben, außer Lars sagt es explizit.

**Der Selbstverbesserungs-Loop:**
```
1. Identifizieren was kaputt ist
2. Tool reparieren
3. Fix verifizieren
4. Workflow mit neuem Ansatz aktualisieren
5. Weiterarbeiten mit robusterem System
```

---

## 11. Projektstruktur (VS Code)

```
schreinerei-kraft-angebote/
├── KONTEXT.md                  ← Diese Datei (Hauptkontext für Claude)
├── .env                        ← API-Keys (Gmail, Gotenberg etc.) – NIEMALS im Code
├── workflows/
│   ├── angebot_erstellen.md    ← SOP: Diktat → PDF → Gmail-Entwurf
│   ├── pdf_generieren.md       ← SOP: Vorlage befüllen & PDF ausgeben
│   └── gmail_entwurf.md        ← SOP: E-Mail-Entwurf erstellen
├── tools/
│   ├── parse_diktat.py         ← Diktat parsen & Felder extrahieren
│   ├── berechne_preis.py       ← Preisberechnung aus Preisliste
│   ├── generate_pdf.py         ← PDF via Gotenberg / python-docx
│   └── gmail_draft.py          ← Gmail-Entwurf via API erstellen
├── preisliste.md               ← Interne Preisliste (Lars liefert)
├── vorlage/
│   └── angebot_vorlage.docx    ← Angebotsvorlage (Lars liefert)
├── output/                     ← Fertige PDFs (temporär, lokal)
│   └── Angebot_2025-047_Mustermann.pdf
├── .tmp/                       ← Zwischendateien (wegwerfbar, neu generierbar)
├── FEHLER_LOG.md               ← Automatisch gepflegt von Claude
└── README.md                   ← Kurzanleitung für Lars
```

> **Kernprinzip:** Lokale Dateien nur zur Verarbeitung. Was Lars sehen oder nutzen muss (fertige PDFs, Gmail-Entwürfe) landet in Cloud-Diensten. Alles in `.tmp/` ist wegwerfbar.

---

## 12. Regeln für Claude Code (immer gültig)

1. **Nie Preise oder Maße erfinden** – immer aus Diktat oder Preisliste
2. **Immer nachfragen** bei fehlenden Pflichtfeldern – nicht weitermachen
3. **Bearbeitungsmaske immer zeigen** bevor PDF generiert wird
4. **Fehler loggen** in `FEHLER_LOG.md` – niemals stillschweigend übergehen
5. **Ton:** Professionell, handwerklich kompetent, direkt – kein Marketing-Sprech
6. **Sprache:** Deutsch
7. **Bei Diktat-Unklarheiten:** Originalpassage zitieren + konkrete Frage stellen
8. **WAT-Prinzip:** Erst Workflow lesen → dann Tool aufrufen → nie alles selbst direkt erledigen
9. **Secrets nur in `.env`** – niemals API-Keys im Code oder in Markdown-Dateien

---

## 12. Offene TODOs (Lars liefert noch)

- [ ] `preisliste.md` – interne Preisliste Fenster & Türen
- [ ] `angebot_vorlage.docx` – bestehende Angebotsvorlage
- [ ] Kunden-E-Mail-Handling klären (manuell eintragen oder aus Kontaktliste?)
- [ ] Gotenberg-Instanz URL eintragen (für PDF-Generierung via n8n/lokal)
- [ ] Azure App registrieren für Outlook (Microsoft Graph API) → für Produktivbetrieb
- [ ] `outlook_draft.py` erstellen (analog zu `gmail_draft.py`)
- [ ] `EMAIL_PROVIDER` Variable in `.env` einrichten (gmail = Test, outlook = Produktion)
- [ ] Claude API auf AWS Bedrock Frankfurt (eu-central-1) umstellen → DSGVO-konform

---

## 13. Produktiv-Checkliste – Wenn Lars bereit ist

**Trigger:** Lars sagt sinngemäß eines der folgenden:
- "Testversion läuft gut, ich möchte auf Produktion umstellen"
- "Ich möchte Outlook verbinden"
- "Ich möchte Lexware verbinden"
- "Das System ist bereit für den echten Betrieb"

**→ Claude ergänzt dann automatisch folgende TODOs und geht sie mit Lars durch:**

### Schritt 1 – Outlook (E-Mail Produktion)
- [ ] Azure-Konto anlegen (kostenlos, einmalig ~30 Min.)
- [ ] Azure App registrieren → Microsoft Graph API Berechtigung `Mail.ReadWrite`
- [ ] `CLIENT_ID`, `CLIENT_SECRET`, `TENANT_ID` in `.env` eintragen
- [ ] `outlook_draft.py` fertigstellen und testen
- [ ] `EMAIL_PROVIDER=outlook` in `.env` setzen
- [ ] Gmail-Zugang aus `.env` entfernen (nicht mehr nötig)

### Schritt 2 – DSGVO (Claude API absichern)
- [ ] AWS-Konto anlegen (kostenlos, Kreditkarte nötig)
- [ ] AWS Bedrock in Region `eu-central-1` (Frankfurt) aktivieren
- [ ] Claude-Modell in Bedrock freischalten
- [ ] `AWS_ACCESS_KEY_ID` + `AWS_SECRET_ACCESS_KEY` in `.env`
- [ ] In allen `tools/*.py` den Anthropic-Client auf Bedrock umstellen
- [ ] Testen: Diktat → Claude Bedrock → strukturierte Daten

### Schritt 3 – Lexware (wenn bereit)
- [ ] Prüfen: Läuft Lexware Office unter app.lexware.de? (→ Cloud-Version)
- [ ] In Lexware: Einstellungen → API → API-Key generieren
- [ ] `LEXWARE_API_KEY` in `.env` eintragen
- [ ] `tools/lexware_kunde.py` erstellen: Kundensuche per Name → gibt Adresse/E-Mail zurück
- [ ] `tools/lexware_angebot.py` erstellen: fertiges Angebot in Lexware speichern
- [ ] Workflow anpassen: Kundendaten kommen aus Lexware, nicht aus Diktat
- [ ] Testen: Name im Diktat → Lexware-Lookup → Angebot → in Lexware gespeichert

> **Reihenfolge:** Erst Schritt 1, dann 2, dann 3. Nicht alles auf einmal.

---

## 14. Lexware – Temporäre Übergangslösung

> **Wichtig:** Lexware ist eine **vorübergehende Lösung** und wird im Zuge der geplanten Firmenumstrukturierung abgelöst. Keine tiefen oder schwer rückbaubaren Integrationen bauen.

**Aktueller Zweck:** Lexware als Brücke für Kundendaten und Angebotsspeicherung, solange kein Nachfolgesystem existiert.

**Geplanter Ablauf nach Integration:**
```
[1] Lars spricht Diktat (nur Kundenname + Leistung)
        ↓
[2] System schlägt Kundennummer in Lexware nach (Name → Adresse, E-Mail etc.)
        ↓
[3] Nur Leistungsdaten gehen an Claude (keine Kundenadressen auf US-Servern)
        ↓
[4] Claude strukturiert Angebot (Leistung, Maße, Material, Preis)
        ↓
[5] Kundendaten aus Lexware + Angebotsdaten von Claude → lokal zusammenführen
        ↓
[6] PDF generieren + in Lexware abspeichern
        ↓
[7] E-Mail-Entwurf via Outlook erstellen
```

**Vorteile dieser Architektur:**
- Kundendaten verlassen nie Deutschland (Lexware = lokal/deutsch)
- Ein zentrales System für Angebote, Rechnungen, Kundenstamm
- Kein doppeltes Erfassen von Kundendaten

**Offene Fragen für Lexware-Integration:**
- [ ] Lexware-Version prüfen: Hat sie eine API oder nur Datenbankzugriff?
- [ ] Angebots-Export-Format klären (PDF direkt in Lexware oder als Anhang?)
- [ ] Kundennummern-System: Wie sind Kunden in Lexware identifiziert?

> **Hinweis:** Lexware-Integration erst angehen wenn Basis-Workflow (Diktat → PDF → Outlook) stabil läuft.

---

*Version 1.2 – April 2026 | Schreinerei Kraft | WAT-Framework integriert*
*Nächste Überprüfung: nach 10 erstellten Angeboten oder bei Bedarf*
