# ✅ Testdurchgang – Schreinerei Kraft

---

## Phase 1 – Vorbereitung

### .env Datei anlegen
- [ ] Im Projektordner eine neue Datei namens `.env` erstellen
- [ ] Diese Zeile eintragen: `ANTHROPIC_API_KEY=sk-ant-...`
- [ ] Diese Zeile eintragen: `EMAIL_PROVIDER=gmail`
- [ ] `sk-ant-...` durch deinen echten Key ersetzen *(Key holen: https://console.anthropic.com/settings/keys)*
- [ ] Datei speichern

### Python-Pakete installieren
- [ ] Terminal im Projektordner öffnen *(VS Code: Strg+Ö oder Terminal → Neues Terminal)*
- [ ] Befehl eingeben: `pip install -r requirements.txt`
- [ ] Warten bis Installation abgeschlossen ist (kein Fehler am Ende)
- [ ] WeasyPrint prüfen – Befehl eingeben: `python -c "from weasyprint import HTML; print('OK')"`
- [ ] Ausgabe lautet `OK` → weiter
- [ ] Ausgabe zeigt Fehler → GTK-Runtime installieren: https://github.com/tschoonj/GTK-for-Windows-Runtime-Environment-Installer/releases → dann nochmal `pip install weasyprint`

### Gmail OAuth einrichten
- [ ] Google Cloud Console öffnen: https://console.cloud.google.com
- [ ] Oben links: Projekt auswählen oder neues Projekt anlegen
- [ ] Menü links: "APIs & Dienste" → "Bibliothek" klicken
- [ ] Suchfeld: "Gmail API" eingeben → Ergebnis anklicken → Button "Aktivieren" klicken
- [ ] Menü links: "APIs & Dienste" → "Anmeldedaten" klicken
- [ ] Oben: "+ Anmeldedaten erstellen" → "OAuth 2.0-Client-ID" wählen
- [ ] Anwendungstyp: **Desktop-App** auswählen
- [ ] Name eingeben: z.B. `Schreinerei Kraft`
- [ ] Button "Erstellen" klicken
- [ ] Button "JSON herunterladen" klicken
- [ ] Heruntergeladene Datei umbenennen in `credentials.json`
- [ ] Datei in den Projektordner legen *(neben `.env`)*

---

## Phase 2 – Einzeltests

### Diktat-Parsing testen
- [ ] Im Terminal eingeben: `python tools/parse_diktat.py --test`
- [ ] Ausgabe ist ein JSON-Block ohne Fehlermeldung → Schritt bestanden
- [ ] Echtes Diktat testen – eingeben:
  ```
  python tools/parse_diktat.py "Angebot für Herrn Müller, Hauptstraße 5 in 37213 Witzenhausen, 2 Fenster Holz-Alu weiß, je 100 mal 120 Zentimeter"
  ```
- [ ] JSON zeigt: Name, Adresse, Leistung, Maße, Material korrekt erkannt

### Preisberechnung testen
- [ ] Im Terminal eingeben: `python tools/berechne_preis.py --test`
- [ ] Ausgabe zeigt berechnete Preise (netto + MwSt + brutto) ohne Fehler

### PDF-Generierung testen
- [ ] Im Terminal eingeben: `python tools/generate_pdf.py --test`
- [ ] Im Ordner `output/` nachschauen → neue PDF-Datei vorhanden
- [ ] PDF öffnen → Layout und Inhalt prüfen → sieht aus wie ein Angebot

### Gmail-Entwurf testen
- [ ] Im Terminal eingeben: `python tools/gmail_draft.py --test`
- [ ] Browser öffnet sich automatisch → Google-Konto auswählen
- [ ] Zugriff für die App erlauben → Browser kann danach geschlossen werden
- [ ] Gmail öffnen → Ordner "Entwürfe" → neuer Entwurf vorhanden
- [ ] Entwurf öffnen → Betreff, Text und PDF-Anhang prüfen

---

## Phase 3 – Kompletter Durchlauf

### Alles zusammen testen
- [ ] Testdiktat als Text vorbereiten (mind. Name, Adresse, Leistung, Maße, Material)
- [ ] Diktat parsen: `python tools/parse_diktat.py "...dein Diktat..."`
- [ ] JSON prüfen: Alle Pflichtfelder erkannt?
- [ ] Preis berechnen: `python tools/berechne_preis.py --daten ausgabe.json`
- [ ] Bearbeitungsmaske bestätigen: alle Daten korrekt?
- [ ] PDF generieren: `python tools/generate_pdf.py --daten ausgabe.json`
- [ ] PDF prüfen: Würde dieses Angebot so rausgehen?
- [ ] Gmail-Entwurf erstellen: `python tools/gmail_draft.py --daten ausgabe.json`
- [ ] E-Mail in Gmail prüfen: Text professionell, PDF angehängt?

---

## 🎉 Testdurchgang abgeschlossen

- [ ] Alle Schritte erledigt und bestanden
- [ ] Auffälligkeiten / Fehler notiert für `FEHLER_LOG.md`
