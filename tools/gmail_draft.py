"""
Gmail-Entwurf erstellen mit PDF-Anhang.
Aufruf: python gmail_draft.py --daten angebot.json --pdf output/Angebot_*.pdf
Credentials: GMAIL_CREDENTIALS_FILE in .env
"""

import os
import json
import base64
import argparse
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).parent.parent / ".env")
except ImportError:
    pass
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.application import MIMEApplication

try:
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from google.auth.transport.requests import Request
    from googleapiclient.discovery import build
    GOOGLE_VERFUEGBAR = True
except ImportError:
    GOOGLE_VERFUEGBAR = False

SCOPES = ["https://www.googleapis.com/auth/gmail.compose"]
TOKEN_PATH = Path(__file__).parent.parent / ".tmp" / "gmail_token.json"


def lade_credentials():
    creds_datei = os.getenv("GMAIL_CREDENTIALS_FILE")
    if not creds_datei:
        raise ValueError("GMAIL_CREDENTIALS_FILE nicht in .env gesetzt")

    creds = None
    if TOKEN_PATH.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN_PATH), SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            raise RuntimeError(
                "Gmail-Token fehlt oder abgelaufen.\n"
                "Bitte einmalig ausführen: py tools/gmail_auth.py\n"
                "Danach funktioniert der automatische Gmail-Entwurf wieder."
            )
        TOKEN_PATH.parent.mkdir(exist_ok=True)
        TOKEN_PATH.write_text(creds.to_json())

    return creds


def erstelle_email_text(daten: dict) -> str:
    name = daten.get("kunde_name", "Damen und Herren")
    angebotsnr = daten.get("angebotsnummer", "")

    return f"""Sehr geehrte/r {name},

vielen Dank für Ihr Interesse an unseren Leistungen. Anbei erhalten Sie unser Angebot {angebotsnr} mit allen Details als PDF.

Für Rückfragen stehen wir Ihnen jederzeit gerne zur Verfügung. Wir freuen uns auf eine gute Zusammenarbeit.

Mit freundlichen Grüßen
Schreinerei Kraft
{os.getenv('KONTAKT_TELEFON', '[TELEFON]')} | {os.getenv('KONTAKT_EMAIL', '[EMAIL]')} | {os.getenv('KONTAKT_WEBSEITE', '[WEBSEITE]')}

--
Datenschutzhinweis: Ihre personenbezogenen Daten werden ausschließlich zur Angebotserstellung und Auftragsabwicklung gemäß Art. 6 Abs. 1 lit. b DSGVO verarbeitet und nicht an Dritte weitergegeben."""


def erstelle_entwurf(daten: dict, pdf_pfad: Path):
    if not GOOGLE_VERFUEGBAR:
        raise ImportError(
            "Google-Bibliotheken nicht installiert.\n"
            "Bitte: pip install google-auth google-auth-oauthlib google-api-python-client"
        )

    angebotsnr = daten.get("angebotsnummer", "")
    leistung_kurz = (daten.get("leistung") or "Leistung")[:40]
    empfaenger = daten.get("kunde_email", "")

    msg = MIMEMultipart()
    msg["To"] = empfaenger
    msg["Subject"] = f"Angebot {angebotsnr} – {leistung_kurz} | Schreinerei Kraft"

    msg.attach(MIMEText(erstelle_email_text(daten), "plain", "utf-8"))

    with open(pdf_pfad, "rb") as f:
        anhang = MIMEApplication(f.read(), _subtype="pdf")
        anhang.add_header(
            "Content-Disposition", "attachment", filename=pdf_pfad.name
        )
        msg.attach(anhang)

    raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()

    creds = lade_credentials()
    service = build("gmail", "v1", credentials=creds)
    entwurf = service.users().drafts().create(
        userId="me", body={"message": {"raw": raw}}
    ).execute()

    return entwurf["id"]


def main():
    parser = argparse.ArgumentParser(description="Gmail-Entwurf erstellen")
    parser.add_argument("--daten", required=True)
    parser.add_argument("--pdf", required=True)
    args = parser.parse_args()

    raw = Path(args.daten).read_bytes()
    for enc in ("utf-16", "utf-8-sig", "utf-8", "latin-1"):
        try:
            daten = json.loads(raw.decode(enc))
            break
        except (UnicodeDecodeError, ValueError):
            continue
    else:
        raise ValueError(f"Konnte {args.daten} nicht dekodieren")
    pdf_pfad = Path(args.pdf)

    if not pdf_pfad.exists():
        raise FileNotFoundError(f"PDF nicht gefunden: {pdf_pfad}")

    entwurf_id = erstelle_entwurf(daten, pdf_pfad)
    print(f"Gmail-Entwurf erstellt (ID: {entwurf_id})")
    print("Bitte in Gmail prüfen und manuell versenden.")


if __name__ == "__main__":
    main()
