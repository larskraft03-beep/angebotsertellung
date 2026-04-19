"""
Diktat parsen und Angebotsdaten extrahieren.
Aufruf: python parse_diktat.py "<diktat-text>"
        oder: python parse_diktat.py --file diktat.txt
Ausgabe: JSON mit allen erkannten Pflichtfeldern (fehlende = null)
"""

import sys
import json
import argparse
from pathlib import Path
from anthropic import Anthropic

client = Anthropic()

SYSTEM_PROMPT = """Du bist ein Assistent für die Schreinerei Kraft.
Extrahiere aus dem folgenden Sprachdiktat die Angebotsdaten als JSON.

Gib NUR valides JSON zurück, kein Text davor oder danach.
Fehlende Felder werden als null zurückgegeben – niemals raten oder erfinden.

JSON-Schema:
{
  "kunde_name": "Vor- und Nachname oder null",
  "kunde_adresse": "Straße, PLZ Ort oder null",
  "kunde_email": "E-Mail oder null",
  "leistung": "Was wird eingebaut/gemacht oder null",
  "masse": "Breite x Höhe, Stückzahl oder null",
  "material": "Holzart, Farbe, Modell, Profil oder null",
  "wunschtermin": "Termin oder null",
  "bemerkungen": "Sonstige Hinweise aus dem Diktat oder null"
}"""


def parse_diktat(text: str) -> dict:
    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1024,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": f"Diktat:\n\n{text}"}],
    )
    raw = response.content[0].text.strip()
    return json.loads(raw)


def main():
    parser = argparse.ArgumentParser(description="Diktat parsen")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("diktat", nargs="?", help="Diktat als Text")
    group.add_argument("--file", help="Pfad zur Diktat-Textdatei")
    args = parser.parse_args()

    if args.file:
        text = Path(args.file).read_text(encoding="utf-8")
    else:
        text = args.diktat

    result = parse_diktat(text)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
