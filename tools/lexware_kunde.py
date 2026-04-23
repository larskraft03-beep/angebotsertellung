"""
Kundendaten aus Lexware (lokaler Server) abrufen.
Verbindung wird nur kurz aufgebaut und sofort nach Abfrage getrennt.

Aufruf: python lexware_kunde.py --name "Max Mustermann"
Ausgabe: JSON mit Adresse, E-Mail, Telefon

Voraussetzung: pip install fdb
Verbindungsdaten in .env:
  LEXWARE_HOST=192.168.x.x
  LEXWARE_DB=/pfad/zur/lexware.fdb
  LEXWARE_USER=SYSDBA
  LEXWARE_PASSWORD=masterkey
"""

import os
import json
import argparse
from dotenv import load_dotenv

load_dotenv()

# --- Verbindungsdaten aus .env ---
LEXWARE_HOST     = os.getenv("LEXWARE_HOST", "")
LEXWARE_DB       = os.getenv("LEXWARE_DB", "")
LEXWARE_USER     = os.getenv("LEXWARE_USER", "SYSDBA")
LEXWARE_PASSWORD = os.getenv("LEXWARE_PASSWORD", "masterkey")


def verbinde_lexware():
    """Öffnet Firebird-Verbindung zu Lexware. Nur kurz offen halten."""
    try:
        import fdb
    except ImportError:
        raise ImportError(
            "fdb nicht installiert. Bitte: pip install fdb\n"
            "Außerdem muss der Firebird-Client auf dem PC installiert sein."
        )

    if not LEXWARE_HOST or not LEXWARE_DB:
        raise ValueError(
            "LEXWARE_HOST und LEXWARE_DB fehlen in .env.\n"
            "Bitte eintragen: Server-IP und Pfad zur .fdb-Datei."
        )

    return fdb.connect(
        host=LEXWARE_HOST,
        database=LEXWARE_DB,
        user=LEXWARE_USER,
        password=LEXWARE_PASSWORD,
        charset="WIN1252",
    )


def suche_kunde(name: str) -> dict | None:
    """
    Sucht Kunden in Lexware nach Name.
    Gibt dict mit Kundendaten zurück, oder None wenn nicht gefunden.

    HINWEIS: Die Spaltennamen hängen von der Lexware-Version ab.
    Falls Fehler → LEXWARE_TABELLE und Spaltennamen in .env anpassen.
    """
    tabelle  = os.getenv("LEXWARE_TABELLE", "ADRESSEN")
    col_name = os.getenv("LEXWARE_COL_NAME", "NAME")
    col_str1 = os.getenv("LEXWARE_COL_STRASSE", "STRASSE")
    col_plz  = os.getenv("LEXWARE_COL_PLZ", "PLZ")
    col_ort  = os.getenv("LEXWARE_COL_ORT", "ORT")
    col_mail = os.getenv("LEXWARE_COL_EMAIL", "EMAIL")
    col_tel  = os.getenv("LEXWARE_COL_TELEFON", "TELEFON")

    con = None
    try:
        con = verbinde_lexware()
        cur = con.cursor()

        # Suche nach Name (Groß/Kleinschreibung egal)
        sql = f"""
            SELECT {col_name}, {col_str1}, {col_plz}, {col_ort}, {col_mail}, {col_tel}
            FROM {tabelle}
            WHERE UPPER({col_name}) LIKE UPPER(?)
            ROWS 5
        """
        suchbegriff = f"%{name.strip()}%"
        cur.execute(sql, (suchbegriff,))
        zeilen = cur.fetchall()

        if not zeilen:
            return None

        # Erste Treffer nehmen (beste Übereinstimmung)
        z = zeilen[0]
        return {
            "kunde_name":    z[0].strip() if z[0] else name,
            "kunde_adresse": f"{z[1].strip()}, {z[2].strip()} {z[3].strip()}".strip(", ") if z[1] else None,
            "kunde_email":   z[4].strip() if z[4] else None,
            "kunde_telefon": z[5].strip() if z[5] else None,
            "aus_lexware":   True,
        }

    finally:
        if con:
            con.close()


def speichere_angebot_in_lexware(angebot: dict):
    """
    Speichert Angebotsnummer + Betrag im Lexware-Kundenstamm als Notiz.

    TODO: Sobald Lexware-Tabellenstruktur bekannt ist, hier die
    korrekte INSERT/UPDATE-Anweisung für Angebote eintragen.
    """
    # Platzhalter – wird nach erster Verbindung mit echten Tabellennamen befüllt
    print("[Lexware] Angebot-Speicherung noch nicht konfiguriert → bitte KONTEXT.md §14 lesen")


def main():
    parser = argparse.ArgumentParser(description="Kundendaten aus Lexware abrufen")
    parser.add_argument("--name", required=True, help="Kundenname zum Suchen")
    args = parser.parse_args()

    ergebnis = suche_kunde(args.name)
    if ergebnis:
        print(json.dumps(ergebnis, ensure_ascii=False, indent=2))
    else:
        print(json.dumps({"gefunden": False, "name": args.name}, ensure_ascii=False))


if __name__ == "__main__":
    main()
