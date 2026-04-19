# Workflow: Angebot erstellen (Diktat → PDF → Gmail-Entwurf)

## Ziel
Aus einem Sprachdiktat von Lars ein vollständiges, geprüftes Angebots-PDF erstellen und als Gmail-Entwurf bereitstellen.

## Benötigte Eingaben
- Sprachdiktat (Text oder Transkript)
- `preisliste.md` (muss vorhanden sein)
- `vorlage/angebot_vorlage.docx` (muss vorhanden sein)

## Schritte

### Schritt 1 – Diktat parsen
Tool aufrufen: `tools/parse_diktat.py`
- Eingabe: Diktat-Text
- Ausgabe: JSON mit allen erkannten Feldern
- Fehlende Pflichtfelder werden als `null` zurückgegeben

### Schritt 2 – Pflichtfelder prüfen
Folgende Felder müssen gefüllt sein (siehe KONTEXT.md §3):
- `kunde_name`, `kunde_adresse`, `leistung`, `masse`, `material`, `preis`

Für jedes fehlende Feld: **Konkret nachfragen – niemals raten oder erfinden.**
Wunschtermin fehlt → Platzhalter `[TERMIN KLÄREN]` setzen (einzige Ausnahme).

### Schritt 3 – Preisberechnung
Tool aufrufen: `tools/berechne_preis.py`
- Eingabe: Material, Maße, Stückzahl aus geparsten Daten
- Ausgabe: Nettobetrag, MwSt. (19%), Bruttobetrag
- Wenn Position nicht in Preisliste: Platzhalter `[PREIS KLÄREN]` + Hinweis an Lars

### Schritt 4 – Bearbeitungsmaske anzeigen
Übersicht aller Felder ausgeben (Format siehe KONTEXT.md §5).
Warten auf Bestätigung von Lars:
- `ja` → weiter zu Schritt 5
- `[Feldname]: [Wert]` → Feld aktualisieren, Maske erneut anzeigen

### Schritt 5 – PDF generieren
Workflow lesen: `workflows/pdf_generieren.md`
Tool aufrufen: `tools/generate_pdf.py`

### Schritt 6 – Gmail-Entwurf erstellen
Workflow lesen: `workflows/gmail_entwurf.md`
Tool aufrufen: `tools/gmail_draft.py`

### Schritt 7 – Abschluss
- Lars informieren: PDF-Pfad + Gmail-Entwurf-Link
- Fehler aus diesem Durchlauf (falls vorhanden) in `FEHLER_LOG.md` eintragen

## Sonderfälle
| Situation | Verhalten |
|---|---|
| Maß aus Diktat unklar | Originalpassage zitieren + konkrete Frage |
| Preis nicht in Preisliste | Platzhalter setzen + Hinweis |
| Vorlage nicht gefunden | Fehler ausgeben, Abbruch mit Hinweis |
| Gmail-API-Fehler | Fehler loggen, E-Mail-Text trotzdem ausgeben |
