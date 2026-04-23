"""
Gmail einmalig authorisieren (Token erstellen/erneuern).
Aufruf: py tools/gmail_auth.py
Öffnet Browser → Google-Login → Token wird in .tmp/gmail_token.json gespeichert.
"""

import os
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).parent.parent / ".env")
except ImportError:
    pass

from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials

SCOPES = ["https://www.googleapis.com/auth/gmail.compose"]
TOKEN_PATH = Path(__file__).parent.parent / ".tmp" / "gmail_token.json"


def main():
    creds_datei = os.getenv("GMAIL_CREDENTIALS_FILE")
    if not creds_datei:
        print("FEHLER: GMAIL_CREDENTIALS_FILE nicht in .env gesetzt")
        return

    creds = None
    if TOKEN_PATH.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN_PATH), SCOPES)

    if creds and creds.valid:
        print("Token ist bereits gültig – keine Aktion nötig.")
        return

    if creds and creds.expired and creds.refresh_token:
        print("Token abgelaufen – versuche Refresh ...")
        creds.refresh(Request())
        TOKEN_PATH.write_text(creds.to_json())
        print("Token erfolgreich erneuert.")
        return

    print("Starte Browser-Login ...")
    flow = InstalledAppFlow.from_client_secrets_file(creds_datei, SCOPES)
    creds = flow.run_local_server(port=0)
    TOKEN_PATH.parent.mkdir(exist_ok=True)
    TOKEN_PATH.write_text(creds.to_json())
    print(f"Token gespeichert: {TOKEN_PATH}")
    print("Gmail ist jetzt authorisiert.")


if __name__ == "__main__":
    main()
