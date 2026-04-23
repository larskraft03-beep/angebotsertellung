"""
Outlook-Entwurf erstellen mit PDF-Anhang (Microsoft Graph API).
Aufruf: python outlook_draft.py --daten angebot.json --pdf output/Angebot_*.pdf
Credentials: OUTLOOK_CLIENT_ID, OUTLOOK_TENANT_ID in .env
              (App-Registrierung in Azure Portal nötig – siehe README)

Unterschied zu gmail_draft.py:
  - Auth:   Microsoft OAuth2 via msal statt google-auth
  - API:    https://graph.microsoft.com/v1.0/me/messages (REST+JSON)
  - Anhang: Base64 direkt im JSON-Body statt MIME
  - Scope:  Mail.ReadWrite (statt gmail.compose)
"""

import os
import json
import base64
import argparse
from pathlib import Path

try:
    import msal
    MSAL_VERFUEGBAR = True
except ImportError:
    MSAL_VERFUEGBAR = False

try:
    import requests
    REQUESTS_VERFUEGBAR = True
except ImportError:
    REQUESTS_VERFUEGBAR = False

GRAPH_URL = "https://graph.microsoft.com/v1.0"
SCOPES = ["https://graph.microsoft.com/Mail.ReadWrite"]
TOKEN_PATH = Path(__file__).parent.parent / ".tmp" / "outlook_token.json"


def lade_access_token() -> str:
    client_id = os.getenv("OUTLOOK_CLIENT_ID")
    tenant_id = os.getenv("OUTLOOK_TENANT_ID", "common")

    if not client_id:
        raise ValueError("OUTLOOK_CLIENT_ID nicht in .env gesetzt")

    app = msal.PublicClientApplication(
        client_id=client_id,
        authority=f"https://login.microsoftonline.com/{tenant_id}",
        token_cache=_lade_cache(),
    )

    konten = app.get_accounts()
    if konten:
        ergebnis = app.acquire_token_silent(SCOPES, account=konten[0])
        if ergebnis and "access_token" in ergebnis:
            _speichere_cache(app.token_cache)
            return ergebnis["access_token"]

    # Interaktiver Login (Browser)
    ergebnis = app.acquire_token_interactive(scopes=SCOPES)
    if "access_token" not in ergebnis:
        fehler = ergebnis.get("error_description", str(ergebnis))
        raise RuntimeError(f"Outlook-Login fehlgeschlagen: {fehler}")

    _speichere_cache(app.token_cache)
    return ergebnis["access_token"]


def _lade_cache() -> msal.SerializableTokenCache:
    cache = msal.SerializableTokenCache()
    if TOKEN_PATH.exists():
        cache.deserialize(TOKEN_PATH.read_text())
    return cache


def _speichere_cache(cache: msal.SerializableTokenCache):
    if cache.has_state_changed:
        TOKEN_PATH.parent.mkdir(exist_ok=True)
        TOKEN_PATH.write_text(cache.serialize())


def erstelle_email_text(daten: dict) -> str:
    name = daten.get("kunde_name", "Damen und Herren")
    angebotsnr = daten.get("angebotsnummer", "")
    leistung = daten.get("leistung", "die gewünschte Leistung")
    material = daten.get("material", "")
    material_satz = f" unter Verwendung von {material}" if material else ""

    return (
        f"Sehr geehrte/r {name},\n\n"
        f"vielen Dank für Ihr Interesse an unseren Leistungen. "
        f"Anbei erhalten Sie unser Angebot {angebotsnr} für {leistung}{material_satz}.\n\n"
        f"Das detaillierte Angebot mit allen Positionen und Preisen finden Sie im beigefügten PDF.\n\n"
        f"Für Rückfragen stehen wir Ihnen jederzeit gerne zur Verfügung. "
        f"Wir freuen uns auf eine gute Zusammenarbeit.\n\n"
        f"Mit freundlichen Grüßen\n"
        f"Schreinerei Kraft\n"
        f"{os.getenv('KONTAKT_TELEFON', '[TELEFON]')} | "
        f"{os.getenv('KONTAKT_EMAIL', '[EMAIL]')} | "
        f"{os.getenv('KONTAKT_WEBSEITE', '[WEBSEITE]')}"
    )


def erstelle_entwurf(daten: dict, pdf_pfad: Path) -> str:
    if not MSAL_VERFUEGBAR:
        raise ImportError(
            "msal fehlt. Bitte: pip install msal"
        )
    if not REQUESTS_VERFUEGBAR:
        raise ImportError(
            "requests fehlt. Bitte: pip install requests"
        )

    angebotsnr = daten.get("angebotsnummer", "")
    leistung_kurz = (daten.get("leistung") or "Leistung")[:40]
    empfaenger = daten.get("kunde_email", "")

    pdf_bytes = pdf_pfad.read_bytes()
    pdf_b64 = base64.b64encode(pdf_bytes).decode()

    # Graph API erwartet JSON – kein MIME nötig
    nachricht = {
        "subject": f"Angebot {angebotsnr} – {leistung_kurz} | Schreinerei Kraft",
        "body": {
            "contentType": "Text",
            "content": erstelle_email_text(daten),
        },
        "toRecipients": [
            {"emailAddress": {"address": empfaenger}}
        ] if empfaenger else [],
        "attachments": [
            {
                "@odata.type": "#microsoft.graph.fileAttachment",
                "name": pdf_pfad.name,
                "contentType": "application/pdf",
                "contentBytes": pdf_b64,
            }
        ],
    }

    token = lade_access_token()
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }

    # Entwurf anlegen
    antwort = requests.post(
        f"{GRAPH_URL}/me/messages",
        headers=headers,
        json={"message": nachricht, "saveToSentItems": False},
    )

    if antwort.status_code not in (200, 201):
        raise RuntimeError(
            f"Graph API Fehler {antwort.status_code}: {antwort.text}"
        )

    entwurf_id = antwort.json().get("id", "?")
    return entwurf_id


def main():
    parser = argparse.ArgumentParser(description="Outlook-Entwurf erstellen")
    parser.add_argument("--daten", required=True)
    parser.add_argument("--pdf", required=True)
    args = parser.parse_args()

    daten = json.loads(Path(args.daten).read_text(encoding="utf-8"))
    pdf_pfad = Path(args.pdf)

    if not pdf_pfad.exists():
        raise FileNotFoundError(f"PDF nicht gefunden: {pdf_pfad}")

    entwurf_id = erstelle_entwurf(daten, pdf_pfad)
    print(f"Outlook-Entwurf erstellt (ID: {entwurf_id})")
    print("Bitte in Outlook prüfen und manuell versenden.")


if __name__ == "__main__":
    main()
