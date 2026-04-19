"""
PDF aus DOCX-Vorlage generieren.
Aufruf: python generate_pdf.py --daten angebot.json
Ausgabe: output/Angebot_[Nr]_[Kundenname].pdf
"""

import os
import json
import argparse
import subprocess
import tempfile
from pathlib import Path
from datetime import date

try:
    import requests
    REQUESTS_VERFUEGBAR = True
except ImportError:
    REQUESTS_VERFUEGBAR = False

try:
    from docx import Document
    DOCX_VERFUEGBAR = True
except ImportError:
    DOCX_VERFUEGBAR = False

VORLAGE_PATH = Path(__file__).parent.parent / "vorlage" / "angebot_vorlage.docx"
OUTPUT_DIR = Path(__file__).parent.parent / "output"


def lade_daten(pfad: str) -> dict:
    return json.loads(Path(pfad).read_text(encoding="utf-8"))


def befuelle_vorlage(daten: dict) -> Path:
    if not DOCX_VERFUEGBAR:
        raise ImportError("python-docx nicht installiert. Bitte: pip install python-docx")
    if not VORLAGE_PATH.exists():
        raise FileNotFoundError(
            f"Vorlage nicht gefunden: {VORLAGE_PATH}\n"
            "Bitte angebot_vorlage.docx im Ordner vorlage/ ablegen."
        )

    doc = Document(VORLAGE_PATH)

    platzhalter = {
        "{{angebotsnummer}}": daten.get("angebotsnummer", "[NR FEHLT]"),
        "{{datum}}": date.today().strftime("%d.%m.%Y"),
        "{{kunde_name}}": daten.get("kunde_name", "[NAME FEHLT]"),
        "{{kunde_adresse}}": daten.get("kunde_adresse", "[ADRESSE FEHLT]"),
        "{{leistung}}": daten.get("leistung", "[LEISTUNG FEHLT]"),
        "{{masse}}": daten.get("masse", "[MASSE FEHLT]"),
        "{{material}}": daten.get("material", "[MATERIAL FEHLT]"),
        "{{preis_netto}}": daten.get("preis_netto_fmt", "[PREIS KLÄREN]"),
        "{{mwst}}": daten.get("mwst_fmt", "[MWST KLÄREN]"),
        "{{preis_brutto}}": daten.get("preis_brutto_fmt", "[PREIS KLÄREN]"),
        "{{wunschtermin}}": daten.get("wunschtermin") or "[TERMIN KLÄREN]",
    }

    def ersetze_in_absatz(absatz):
        for key, val in platzhalter.items():
            if key in absatz.text:
                for run in absatz.runs:
                    if key in run.text:
                        run.text = run.text.replace(key, val)

    for absatz in doc.paragraphs:
        ersetze_in_absatz(absatz)
    for tabelle in doc.tables:
        for zeile in tabelle.rows:
            for zelle in zeile.cells:
                for absatz in zelle.paragraphs:
                    ersetze_in_absatz(absatz)

    tmp = Path(tempfile.mktemp(suffix=".docx", dir=Path(__file__).parent.parent / ".tmp"))
    doc.save(tmp)
    return tmp


def konvertiere_zu_pdf(docx_pfad: Path, ausgabe_pfad: Path) -> Path:
    gotenberg_url = os.getenv("GOTENBERG_URL")

    if gotenberg_url and REQUESTS_VERFUEGBAR:
        try:
            with open(docx_pfad, "rb") as f:
                response = requests.post(
                    f"{gotenberg_url}/forms/libreoffice/convert",
                    files={"files": (docx_pfad.name, f)},
                    timeout=30,
                )
            response.raise_for_status()
            ausgabe_pfad.write_bytes(response.content)
            return ausgabe_pfad
        except Exception as e:
            print(f"Gotenberg nicht erreichbar ({e}), versuche LibreOffice...")

    # Fallback: LibreOffice
    result = subprocess.run(
        ["libreoffice", "--headless", "--convert-to", "pdf", "--outdir",
         str(OUTPUT_DIR), str(docx_pfad)],
        capture_output=True, text=True
    )
    if result.returncode != 0:
        raise RuntimeError(f"LibreOffice-Fehler: {result.stderr}")

    # LibreOffice benennt die Datei selbst – umbenennen
    generiert = OUTPUT_DIR / (docx_pfad.stem + ".pdf")
    if generiert.exists():
        generiert.rename(ausgabe_pfad)
    return ausgabe_pfad


def main():
    parser = argparse.ArgumentParser(description="PDF generieren")
    parser.add_argument("--daten", required=True, help="Pfad zur JSON-Datei mit Angebotsdaten")
    args = parser.parse_args()

    daten = lade_daten(args.daten)

    angebotsnummer = daten.get("angebotsnummer", "XXXX")
    kundenname = daten.get("kunde_name", "Unbekannt").replace(" ", "_")
    ausgabe_pfad = OUTPUT_DIR / f"Angebot_{angebotsnummer}_{kundenname}.pdf"

    OUTPUT_DIR.mkdir(exist_ok=True)

    print("Befülle Vorlage...")
    docx_tmp = befuelle_vorlage(daten)

    print("Konvertiere zu PDF...")
    pdf = konvertiere_zu_pdf(docx_tmp, ausgabe_pfad)

    docx_tmp.unlink(missing_ok=True)

    print(f"PDF erstellt: {pdf}")


if __name__ == "__main__":
    main()
