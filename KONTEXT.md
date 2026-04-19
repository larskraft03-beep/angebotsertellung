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
| **Ziel dieses Systems** | Sprachdiktate automatisch in fertige Angebots-PDFs + Gmail-Entwürfe umwandeln |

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

## 8. Gmail-Entwurf

Nach der PDF-Erstellung wird automatisch ein **Gmail-Entwurf** erstellt:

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

## 10. Systemarchitektur – WAT Framework

Dieses Projekt folgt der **WAT-Architektur** (Workflows, Agents, Tools). Die Grundidee: KI übernimmt Entscheidungen und Koordination – deterministischer Code übernimmt die Ausführung. Das macht das System zuverlässig und wartbar.

### Die drei Schichten

**Layer 1 – Workflows (Die Anweisungen)**
- Markdown-SOPs gespeichert in `workflows/`
- Jeder Workflow beschreibt: Ziel, benötigte Eingaben, welche Tools zu nutzen sind, erwartete Ausgaben und wie mit Sonderfällen umgegangen wird
- Geschrieben in Klartext – so wie man einem Mitarbeiter eine Aufgabe erklärt

**Layer 2 – Agent (Die Entscheidungsinstanz)**
- Das ist die Rolle von Claude Code
- Workflow lesen → Tools in richtiger Reihenfolge ausführen → Fehler abfangen → bei Unklarheiten nachfragen
- Claude verbindet Absicht (Workflow) mit Ausführung (Tool) – ohne alles selbst direkt zu erledigen
- Beispiel: Für PDF-Generierung nicht selbst basteln, sondern `workflows/pdf_erstellen.md` lesen und dann `tools/generate_pdf.py` aufrufen

**Layer 3 – Tools (Die Ausführung)**
- Python-Skripte in `tools/` – übernehmen die eigentliche Arbeit
- API-Aufrufe, Dateitransformationen, PDF-Erstellung, Gmail-Entwurf
- API-Keys und Zugangsdaten ausschließlich in `.env` – niemals im Code
- Diese Skripte sind konsistent, testbar und schnell

> **Warum das wichtig ist:** Wenn KI jeden Schritt selbst ausführt, sinkt die Genauigkeit schnell. Bei 90% Genauigkeit pro Schritt sind es nach 5 Schritten nur noch 59% Gesamterfolg. Durch deterministische Skripte bleibt Claude auf Orchestrierung fokussiert.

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

---

*Version 1.1 – April 2025 | Schreinerei Kraft | WAT-Framework integriert*
*Nächste Überprüfung: nach 10 erstellten Angeboten oder bei Bedarf*
