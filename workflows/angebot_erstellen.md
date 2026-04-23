# Workflow: Angebot erstellen (Diktat → PDF → Gmail-Entwurf)

## Ziel
Aus einem Sprachdiktat ein vollständiges Angebots-PDF erstellen und als Gmail-Entwurf bereitstellen. Kundendaten kommen aus Lexware (nur bei Abschluss).

## Ablauf

### Schritt 1 – Diktat parsen
```bash
python tools/parse_diktat.py "<diktat-text>" > .tmp/angebot_aktuell.json
```
Ausgabe: JSON mit allen erkannten Feldern (fehlende = null).

### Schritt 2 – Pflichtfelder prüfen
Fehlende Felder → konkret nachfragen, niemals raten.

| Feld | Wenn fehlt |
|---|---|
| `kunde_name` | Nachfragen |
| `leistung` | Nachfragen |
| `masse` | Nachfragen |
| `material` | Nachfragen |
| `wunschtermin` | Platzhalter `[TERMIN KLÄREN]` |
| Adresse / E-Mail | Kommt aus Lexware beim OK-Schritt |

### Schritt 3 – Preisberechnung
```bash
python tools/berechne_preis.py --daten .tmp/angebot_aktuell.json
```
Ergebnis (`summe_netto`, `mwst_betrag`, `summe_brutto`) in `.tmp/angebot_aktuell.json` einarbeiten.

### Schritt 4 – Bearbeitungsmaske anzeigen
Format siehe CLAUDE.md. Warten auf Eingabe des Benutzers.

**Mögliche Antworten:**
- Änderungsangabe → Schritt 4a
- "OK" / "Fertig" / "Gut so" → Schritt 5

### Schritt 4a – Änderung verarbeiten
```bash
python tools/edit_angebot.py --angebot .tmp/angebot_aktuell.json "<änderung>"
```
Dann zurück zu Schritt 4 (Maske erneut zeigen).

### Schritt 5 – Pipeline ausführen (bei OK)
```bash
python tools/angebot_pipeline.py --angebot .tmp/angebot_aktuell.json
```

Die Pipeline erledigt intern:
1. Angebotsnummer generieren (falls fehlend)
2. Lexware-Verbindung öffnen → Kundendaten holen → Verbindung sofort trennen
3. PDF generieren (`tools/generate_pdf.py`)
4. Gmail-Entwurf erstellen (`tools/gmail_draft.py`)
5. Angebot in Lexware vermerken (`tools/lexware_kunde.py`)

### Schritt 6 – Abschluss
- PDF-Pfad ausgeben
- Hinweis auf Gmail-Entwurf
- Fehler in `FEHLER_LOG.md` eintragen (falls aufgetreten)

## Sonderfälle

| Situation | Verhalten |
|---|---|
| Maß unklar | Originalpassage zitieren + konkrete Frage |
| Material nicht in Preisliste | Platzhalter `[PREIS KLÄREN]` + Hinweis |
| Lexware nicht erreichbar | Warnung ausgeben, weiter ohne Adresse |
| Gmail-API-Fehler | Fehler loggen, E-Mail-Text im Chat ausgeben |
| Vorlage fehlt | Fehler + Abbruch mit klarem Hinweis |
