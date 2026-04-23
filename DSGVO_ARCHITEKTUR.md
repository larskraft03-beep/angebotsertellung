# DSGVO-Architektur – Kundendaten nur auf deutschen Servern

> Öffne diese Datei in VS Code mit **Strg+Shift+V** (Markdown-Vorschau) um die Diagramme zu sehen.

---

## Aktueller Zustand – Was läuft wo?

```mermaid
flowchart TD
    LARS["👷 Lars spricht Diktat"]

    subgraph LOKAL["💻 Lokal (Dein PC – sicher)"]
        PARSE["parse_diktat.py"]
        PREIS["berechne_preis.py"]
        PDF["generate_pdf.py"]
        VORLAGE["angebot_vorlage.docx"]
        PREISLISTE["preisliste.md"]
        OUTPUT["Angebot_*.pdf"]
    end

    subgraph USA["🇺🇸 USA – Kundendaten verlassen Deutschland ⚠️"]
        CLAUDE["Anthropic Claude API\n(San Francisco, USA)"]
        GMAIL["Gmail API\n(Google, USA)"]
    end

    subgraph GEPLANT["📧 Produktion (geplant) – auch USA"]
        OUTLOOK["Microsoft Outlook\n(Microsoft, USA/IE)"]
    end

    LARS -->|"Diktat-Text mit\nKundendaten"| CLAUDE
    CLAUDE -->|"Strukturierte\nAngebotsdaten"| LOKAL
    LOKAL --> OUTPUT
    OUTPUT -->|"PDF + Kundenname\nBetreff + E-Mail"| GMAIL
    OUTPUT -->|"künftig"| OUTLOOK

    style USA fill:#ffcccc,stroke:#cc0000
    style GEPLANT fill:#ffe0cc,stroke:#cc6600
    style LOKAL fill:#ccffcc,stroke:#006600
```

---

## Was muss sich ändern?

```mermaid
flowchart LR
    subgraph PROBLEM["⚠️ Probleme (US-Server)"]
        P1["1. Claude API\nAnthropics Server\nin San Francisco"]
        P2["2. Gmail API\nGoogles Server\nin den USA"]
        P3["3. Outlook (geplant)\nMicrosofts Server\nin Irland/USA"]
    end

    subgraph LOESUNG["✅ Lösungen (DE/EU-Server)"]
        L1A["Option A: Claude via\nAWS Bedrock\nRegion: eu-central-1\n(Frankfurt 🇩🇪)"]
        L1B["Option B: Ollama\nlokal auf dem PC\n(100% offline 🇩🇪)"]
        L2A["Option A: IONOS Mail\nServer in Deutschland 🇩🇪\n(SMTP/IMAP)"]
        L2B["Option B: Microsoft 365\nmit EU Data Boundary\n(Daten bleiben in EU 🇪🇺)"]
        L3["Microsoft 365\nEU Data Boundary\n(gleiche Lösung wie E-Mail)"]
    end

    P1 --> L1A
    P1 --> L1B
    P2 --> L2A
    P2 --> L2B
    P3 --> L3

    style PROBLEM fill:#ffcccc,stroke:#cc0000
    style LOESUNG fill:#ccffcc,stroke:#006600
```

---

## Ziel-Architektur (alles DSGVO-konform)

```mermaid
flowchart TD
    LARS["👷 Lars spricht Diktat"]

    subgraph LOKAL["💻 Lokal (Dein PC)"]
        PARSE["parse_diktat.py"]
        PREIS["berechne_preis.py"]
        PDF["generate_pdf.py"]
        VORLAGE["angebot_vorlage.docx"]
        OUTPUT["Angebot_*.pdf"]
    end

    subgraph DEEU["🇩🇪 Deutschland / EU – DSGVO-konform"]
        BEDROCK["Claude via AWS Bedrock\nRegion: eu-central-1 Frankfurt\noder: Ollama lokal (kostenlos)"]
        IONOS["IONOS MailBusiness\nServer: Deutschland\noder: Microsoft 365 EU"]
    end

    LARS -->|"Diktat"| BEDROCK
    BEDROCK -->|"Strukturierte Daten"| LOKAL
    LOKAL --> OUTPUT
    OUTPUT -->|"PDF + E-Mail-Entwurf"| IONOS

    style DEEU fill:#ccffcc,stroke:#006600
    style LOKAL fill:#e0f0ff,stroke:#0066cc
```

---

## Aufwand-Tabelle

| Was ändern? | Aufwand | Kosten | Option |
|---|---|---|---|
| **Claude API → AWS Bedrock (Frankfurt)** | 1–2h | ~gleich wie jetzt | Empfohlen |
| **Claude API → Ollama lokal** | 1–2h | Kostenlos | Wenn kein Internet nötig |
| **Gmail → IONOS MailBusiness** | 1–2h | ~1–3€/Monat | Einfachste Lösung |
| **Gmail → Microsoft 365 Business** | 2–3h | ~6€/Monat | Wenn Outlook gewünscht |

---

## Konkrete Code-Änderungen

### 1. Claude API → AWS Bedrock Frankfurt

```python
# VORHER (tools/*.py)
import anthropic
client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

# NACHHER (AWS Bedrock, Region Frankfurt)
import anthropic
client = anthropic.AnthropicBedrock(
    aws_region="eu-central-1",  # Frankfurt 🇩🇪
    aws_access_key=os.getenv("AWS_ACCESS_KEY_ID"),
    aws_secret_key=os.getenv("AWS_SECRET_ACCESS_KEY"),
)
# Modell-ID: "eu.anthropic.claude-sonnet-4-5-20251001-v1:0"
```

### 2. Gmail → IONOS SMTP

```python
# NACHHER (tools/email_draft.py mit IONOS)
import smtplib
from email.mime.multipart import MIMEMultipart

smtp_host = "smtp.ionos.de"       # Deutsches Rechenzentrum
smtp_port = 587
smtp_user = os.getenv("IONOS_EMAIL")
smtp_pass = os.getenv("IONOS_PASSWORD")
```

---

## .env Anpassungen

```bash
# VORHER
ANTHROPIC_API_KEY=sk-ant-...
GMAIL_CLIENT_ID=...

# NACHHER
AWS_ACCESS_KEY_ID=...            # AWS Bedrock (Frankfurt)
AWS_SECRET_ACCESS_KEY=...
AWS_REGION=eu-central-1

IONOS_EMAIL=lars@schreinerei-kraft.de   # oder deine Domain
IONOS_PASSWORD=...
```

---

*Erstellt: 2026-04-20 | Schreinerei Kraft | DSGVO-Architektur*
