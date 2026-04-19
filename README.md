# Schreinerei Kraft – Angebotssystem

Sprachdiktat → PDF-Angebot → Gmail-Entwurf

## Schnellstart

### 1. Abhängigkeiten installieren
```bash
pip install anthropic python-docx requests google-auth google-auth-oauthlib google-api-python-client
```

### 2. `.env` ausfüllen
- `ANTHROPIC_API_KEY` eintragen
- `GMAIL_CREDENTIALS_FILE` auf deine OAuth2-Datei zeigen lassen
- Kontaktdaten eintragen

### 3. Fehlende Dateien ablegen
- `preisliste.md` – deine echten Preise eintragen
- `vorlage/angebot_vorlage.docx` – deine Angebotsvorlage mit Platzhaltern (z. B. `{{kunde_name}}`)

### 4. Diktat eingeben
In VS Code mit Claude Code:
```
Diktat: "Kunde Müller, Musterstraße 5 in 37213 Eschwege, 
         2 Fenster Holz-Alu weiß 3-fach, 120 breit 140 hoch, 
         Einbau KW 22"
```

Claude führt dann automatisch die Pipeline aus (Extraktion → Prüfung → Bearbeitungsmaske → PDF → Gmail).

---

## Projektstruktur

```
schreinerei-kraft-angebote/
├── KONTEXT.md          ← Hauptkontext für Claude (WAT-Framework)
├── .env                ← API-Keys (nicht teilen!)
├── preisliste.md       ← Interne Preisliste (Lars pflegt)
├── workflows/          ← SOPs für Claude
├── tools/              ← Python-Skripte (Ausführung)
├── vorlage/            ← angebot_vorlage.docx (Lars liefert)
├── output/             ← Fertige PDFs
├── .tmp/               ← Zwischendateien (wegwerfbar)
└── FEHLER_LOG.md       ← Automatisch gepflegt
```

## Noch offen (Lars liefert)
- [ ] Echte Preise in `preisliste.md` eintragen
- [ ] `vorlage/angebot_vorlage.docx` ablegen
- [ ] Gmail OAuth2-Credentials einrichten
- [ ] Gotenberg-URL in `.env` eintragen (optional)
