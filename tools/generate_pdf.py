"""
PDF aus HTML-Vorlage generieren.
Aufruf: python generate_pdf.py --daten angebot.json
Ausgabe: output/Angebot_[Nr]_[Kundenname].pdf

Abhängigkeiten: pip install weasyprint jinja2
"""

import re
import json
import argparse
from pathlib import Path
from datetime import date

try:
    from jinja2 import Template
    JINJA2_OK = True
except ImportError:
    JINJA2_OK = False

try:
    from weasyprint import HTML
    WEASYPRINT_OK = True
except ImportError:
    WEASYPRINT_OK = False

VORLAGE_PATH = Path(__file__).parent.parent / "vorlage" / "angebot_vorlage.html"
OUTPUT_DIR   = Path(__file__).parent.parent / "output"


def lade_daten(pfad: str) -> dict:
    raw = Path(pfad).read_bytes()
    for enc in ("utf-16", "utf-8-sig", "utf-8", "latin-1"):
        try:
            return json.loads(raw.decode(enc))
        except (UnicodeDecodeError, ValueError):
            continue
    raise ValueError(f"Konnte {pfad} nicht dekodieren")


_LEHRJAHR_RE = re.compile(
    r"lehrling\s+bis\s+zum\s+(\d+)\.\s*lehrjahr",
    re.IGNORECASE,
)
_MITARBEITER_TITEL = re.compile(
    r"^(Geselle|Gesellin|Meister|Meisterin|Auszubildender?|Lehrling|Helfer|Monteur)\b",
    re.IGNORECASE,
)

def _normalisiere_mitarbeiter(bezeichnung: str) -> str:
    """Entfernt persönliche Namen aus Stunden-Positionen.
    'Geselle Keim' → 'Geselle'
    'Lehrling bis zum 2. Lehrjahr' → 'Auszubildender 2. Lehrjahr'
    """
    b = bezeichnung.strip()
    m = _LEHRJAHR_RE.search(b)
    if m:
        return f"Auszubildender {m.group(1)}. Lehrjahr"
    m = _MITARBEITER_TITEL.match(b)
    if m:
        return m.group(1).capitalize()
    return b


def rendere_html(daten: dict) -> str:
    if not JINJA2_OK:
        raise ImportError("jinja2 fehlt. Bitte: pip install jinja2")
    if not VORLAGE_PATH.exists():
        raise FileNotFoundError(f"HTML-Vorlage nicht gefunden: {VORLAGE_PATH}")

    def eur(wert):
        return "{:,.2f}".format(float(wert)).replace(",", "X").replace(".", ",").replace("X", ".")

    vorlage_text = VORLAGE_PATH.read_text(encoding="utf-8")
    from jinja2 import Environment
    env = Environment()
    env.filters["eur"] = eur
    tmpl = env.from_string(vorlage_text)

    # Berechnungen sicherstellen
    positionen = daten.get("positionen", [])
    leistung_global = daten.get("leistung", "")
    for pos in positionen:
        # Felder aus berechne_preis.py normalisieren
        if "menge" not in pos:
            pos["menge"] = pos.get("stueck", 1)
        if "einzelpreis" not in pos:
            pos["einzelpreis"] = pos.get("preis_pro_stueck_netto", 0)
        if "gesamt" not in pos:
            pos["gesamt"] = pos.get("preis_netto") or round(pos["menge"] * pos["einzelpreis"], 2)
        if "einheit" not in pos:
            pos["einheit"] = "Stk."
        # bezeichnung aus vorhandenen Feldern zusammensetzen wenn fehlend
        if not pos.get("bezeichnung"):
            teile = []
            if pos.get("material"):
                teile.append(pos["material"])
            if pos.get("groesse_angefragt"):
                groesse = pos["groesse_angefragt"].replace("x", "×").replace("X", "×")
                teile.append(groesse)
            pos["bezeichnung"] = "\n".join(teile) if teile else "–"
        # Mitarbeiternamen aus Stunden-Positionen entfernen
        if pos.get("einheit") in ("Std.", "Stunden", "h") or pos.get("typ") == "lohn":
            pos["bezeichnung"] = _normalisiere_mitarbeiter(pos["bezeichnung"])

    # berechne_preis.py nutzt gesamt_netto/gesamt_mwst/gesamt_brutto
    preispositionen = [p for p in positionen if p.get("typ") != "arbeitsaufwand"]
    summe_netto  = daten.get("summe_netto")  or daten.get("gesamt_netto")  or sum(p.get("gesamt", 0) for p in preispositionen)
    mwst_betrag  = daten.get("mwst_betrag")  or daten.get("gesamt_mwst")   or round(summe_netto * 0.19, 2)
    summe_brutto = daten.get("summe_brutto") or daten.get("gesamt_brutto") or round(summe_netto + mwst_betrag, 2)

    def _str(val, fallback=""):
        return str(val) if val is not None else fallback

    return tmpl.render(
        datum                 = daten.get("datum") or date.today().strftime("%d.%m.%Y"),
        angebotsnummer        = _str(daten.get("angebotsnummer"), "[NR FEHLT]"),
        kunden_nr             = _str(daten.get("kunden_nr")),
        kunde_name            = _str(daten.get("kunde_name"), "[NAME FEHLT]"),
        kunde_adresse         = _str(daten.get("kunde_adresse")),
        kunde_telefon         = _str(daten.get("kunde_telefon")),
        kunde_email           = _str(daten.get("kunde_email")),
        leistungsbeschreibung = _str(daten.get("leistungsbeschreibung") or daten.get("leistung")),
        produktbeschreibung   = _str(daten.get("produktbeschreibung")),
        positionen            = positionen,
        summe_netto           = summe_netto,
        mwst_betrag           = mwst_betrag,
        summe_brutto          = summe_brutto,
    )


def generiere_pdf(html_inhalt: str, ausgabe_pfad: Path) -> Path:
    if not WEASYPRINT_OK:
        raise ImportError("weasyprint fehlt. Bitte: pip install weasyprint")
    OUTPUT_DIR.mkdir(exist_ok=True)
    vorlage_dir = Path(__file__).parent.parent / "vorlage"
    HTML(string=html_inhalt, base_url=str(vorlage_dir)).write_pdf(str(ausgabe_pfad))
    return ausgabe_pfad


def main():
    parser = argparse.ArgumentParser(description="Angebots-PDF generieren")
    parser.add_argument("--daten", required=True, help="Pfad zur JSON-Datei mit Angebotsdaten")
    args = parser.parse_args()

    daten = lade_daten(args.daten)

    angebotsnummer = daten.get("angebotsnummer") or "XXXX"
    kundenname     = (daten.get("kunde_name") or "Unbekannt").replace(" ", "_")
    ausgabe_pfad   = OUTPUT_DIR / f"Angebot_{angebotsnummer}_{kundenname}.pdf"

    print("Rendere HTML-Vorlage...")
    html = rendere_html(daten)

    print("Konvertiere zu PDF...")
    pdf = generiere_pdf(html, ausgabe_pfad)

    print(f"PDF erstellt: {pdf}")
    return str(pdf)


if __name__ == "__main__":
    main()
