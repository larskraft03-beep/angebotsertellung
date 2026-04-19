"""
Preisberechnung aus der internen Preisliste.
Aufruf: python berechne_preis.py --material "Holz-Alu weiß" --breite 120 --hoehe 140 --stueck 2
Ausgabe: JSON mit netto, mwst, brutto
"""

import json
import argparse
import re
from pathlib import Path

PREISLISTE_PATH = Path(__file__).parent.parent / "preisliste.md"
MWST_SATZ = 0.19


def lade_preisliste() -> str:
    if not PREISLISTE_PATH.exists():
        raise FileNotFoundError(
            f"Preisliste nicht gefunden: {PREISLISTE_PATH}\n"
            "Bitte preisliste.md im Projektordner ablegen."
        )
    return PREISLISTE_PATH.read_text(encoding="utf-8")


def suche_preis(material: str, breite: float, hoehe: float, stueck: int) -> dict:
    preisliste = lade_preisliste()

    # Einfache Muster-Suche in der Preisliste
    # Format erwartet: | Material | Breite | Höhe | Preis/Stück |
    lines = preisliste.splitlines()
    treffer = []

    material_lower = material.lower()
    for line in lines:
        if "|" not in line:
            continue
        cols = [c.strip() for c in line.split("|") if c.strip()]
        if len(cols) < 2:
            continue
        if any(m in cols[0].lower() for m in material_lower.split()):
            treffer.append(cols)

    if not treffer:
        return {
            "preis_netto": None,
            "mwst": None,
            "preis_brutto": None,
            "hinweis": f"[PREIS KLÄREN] – Material '{material}' nicht in Preisliste gefunden.",
        }

    # Ersten Treffer nehmen und Preis extrahieren
    preis_str = treffer[0][-1]
    preis_match = re.search(r"[\d.,]+", preis_str.replace(",", "."))
    if not preis_match:
        return {
            "preis_netto": None,
            "mwst": None,
            "preis_brutto": None,
            "hinweis": f"[PREIS KLÄREN] – Preis für '{material}' konnte nicht gelesen werden.",
        }

    preis_pro_stueck = float(preis_match.group())
    netto = round(preis_pro_stueck * stueck, 2)
    mwst = round(netto * MWST_SATZ, 2)
    brutto = round(netto + mwst, 2)

    return {
        "preis_netto": netto,
        "mwst": mwst,
        "preis_brutto": brutto,
        "hinweis": None,
    }


def formatiere_betrag(wert: float) -> str:
    return f"{wert:,.2f} €".replace(",", "X").replace(".", ",").replace("X", ".")


def main():
    parser = argparse.ArgumentParser(description="Preisberechnung")
    parser.add_argument("--material", required=True)
    parser.add_argument("--breite", type=float, required=True)
    parser.add_argument("--hoehe", type=float, required=True)
    parser.add_argument("--stueck", type=int, default=1)
    args = parser.parse_args()

    ergebnis = suche_preis(args.material, args.breite, args.hoehe, args.stueck)

    if ergebnis["preis_netto"] is not None:
        ergebnis["preis_netto_fmt"] = formatiere_betrag(ergebnis["preis_netto"])
        ergebnis["mwst_fmt"] = formatiere_betrag(ergebnis["mwst"])
        ergebnis["preis_brutto_fmt"] = formatiere_betrag(ergebnis["preis_brutto"])

    print(json.dumps(ergebnis, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
