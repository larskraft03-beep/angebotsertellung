# Workflow: PDF generieren

## Ziel
Angebotsvorlage mit geprüften Daten befüllen und als PDF ausgeben.

## Benötigte Eingaben
- Angebotsdaten (JSON, vollständig und geprüft)
- `vorlage/angebot_vorlage.docx`

## Tool
`tools/generate_pdf.py`

## Schritte

### Schritt 1 – Vorlage prüfen
Sicherstellen dass `vorlage/angebot_vorlage.docx` existiert.
Falls nicht → Fehler ausgeben, Abbruch. Lars informieren.

### Schritt 2 – Platzhalter befüllen
| Platzhalter | Wert |
|---|---|
| `{{angebotsnummer}}` | z. B. `2025-047` |
| `{{datum}}` | Aktuelles Datum (TT.MM.JJJJ) |
| `{{kunde_name}}` | Vollständiger Name |
| `{{kunde_adresse}}` | Straße, PLZ Ort |
| `{{leistung}}` | Leistungsbeschreibung |
| `{{masse}}` | Maße und Stückzahl |
| `{{material}}` | Material, Farbe, Modell |
| `{{preis_netto}}` | Nettobetrag (1.840,00 €) |
| `{{mwst}}` | MwSt.-Betrag |
| `{{preis_brutto}}` | Bruttobetrag |
| `{{wunschtermin}}` | Termin oder `[TERMIN KLÄREN]` |

### Schritt 3 – PDF konvertieren
1. Gotenberg API (URL aus `.env`: `GOTENBERG_URL`)
2. Fallback: LibreOffice CLI

### Schritt 4 – Datei speichern
`output/Angebot_[Angebotsnummer]_[Kundenname].pdf`
