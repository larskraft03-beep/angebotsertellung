# Workflow: Gmail-Entwurf erstellen

## Ziel
Nach PDF-Erstellung automatisch einen professionellen Gmail-Entwurf mit PDF-Anhang erstellen.

## Benötigte Eingaben
- Angebotsdaten (JSON)
- PDF-Pfad (`output/Angebot_*.pdf`)
- Gmail API Credentials (aus `.env`)

## Tool
`tools/gmail_draft.py`

## E-Mail-Struktur

```
An:      [kunde_email – falls bekannt, sonst leer lassen]
Betreff: Angebot [Angebotsnummer] – [Leistung kurz] | Schreinerei Kraft

Sehr geehrte/r [Anrede + Kundenname],

vielen Dank für Ihr Interesse. Anbei erhalten Sie unser Angebot
[Angebotsnummer] für [Leistung].

[2–3 Sätze zur Leistung und den verwendeten Materialien]

Als Wunschtermin haben wir [Wunschtermin] vorgemerkt.
Bitte melden Sie sich, falls Sie Fragen haben oder Anpassungen wünschen.

Mit freundlichen Grüßen
Schreinerei Kraft
[TELEFON] | [EMAIL] | [WEBSEITE]

Anhang: Angebot_[Nr]_[Kundenname].pdf
```

## Schritte

### Schritt 1 – E-Mail-Text generieren
Text auf Basis der Angebotsdaten erstellen. Ton: professionell, handwerklich kompetent, kein Marketing-Sprech.

### Schritt 2 – PDF anhängen
PDF aus `output/` als Anhang hinzufügen.

### Schritt 3 – Entwurf speichern
Via Gmail API als Entwurf speichern (NICHT senden).
Lars versendet manuell nach Prüfung.

## Fehlerbehandlung
- Gmail API nicht erreichbar → E-Mail-Text trotzdem ausgeben, Fehler loggen
- PDF nicht gefunden → Abbruch mit Hinweis
