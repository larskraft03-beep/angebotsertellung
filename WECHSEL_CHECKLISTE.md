# Checkliste: Wechsel von Gmail-Test zu Outlook + Lexware (Produktion)

Wenn du bereit bist, das System produktiv zu schalten, diese Liste Punkt für Punkt abarbeiten.

---

## 1. Lexware einrichten

- [ ] Lexware-Zugangsdaten in `.env` eintragen (`LEXWARE_URL`, `LEXWARE_USER`, `LEXWARE_PASS`)
- [ ] Verbindung testen: `python tools/lexware_kunde.py --test`
- [ ] Ersten echten Kunden in Lexware anlegen und Lookup prüfen
- [ ] In `tools/angebot_pipeline.py`: die beiden Lexware-Kommentarzeilen entfernen und `schritt_lexware(daten)` + `schritt_lexware_speichern(daten)` wieder einkommentieren

## 2. Outlook einrichten

- [ ] Outlook-Zugangsdaten in `.env` eintragen: `OUTLOOK_CLIENT_ID`, `OUTLOOK_TENANT_ID`
- [ ] In `.env`: `EMAIL_PROVIDER=outlook` setzen — Pipeline wechselt dann automatisch
- [ ] Verbindung testen: `python tools/outlook_draft.py --daten .tmp/angebot_aktuell.json --pdf output/test.pdf`
- [ ] Beim ersten Aufruf öffnet sich ein Browser-Login (Microsoft OAuth) → einmalig anmelden, Token wird gespeichert

## 3. Gmail deaktivieren

- [ ] Gmail-Credentials aus `.env` entfernen oder auskommentieren (`GMAIL_CREDENTIALS_FILE`)
- [ ] `.tmp/gmail_token.json` löschen

## 4. Abschlusstests

- [ ] Testdiktat eingeben → Angebot prüfen → "OK"
- [ ] PDF landet in `output/` ✓
- [ ] Outlook-Entwurf erscheint im Postausgang ✓
- [ ] Kundendaten kommen automatisch aus Lexware ✓
- [ ] Angebot wird in Lexware zurückgespeichert ✓

## 5. CLAUDE.md + projekt_prompt.md aktualisieren

- [ ] In `CLAUDE.md`: `Email-Provider aktuell: gmail (Test)` → `outlook (Produktion)`
- [ ] Projektanweisungen in Claude Desktop neu einfügen (aktualisierter `projekt_prompt.md`)

---

> Erstellt: 2026-04-21 | Status: Testphase (Gmail aktiv, Lexware deaktiviert)
