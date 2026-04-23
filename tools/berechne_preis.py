"""
Preisberechnung aus der internen Preisliste.
Aufruf: python berechne_preis.py --material "Holz-Alu weiß" --breite 120 --hoehe 140 --stueck 2
        oder: python berechne_preis.py --daten angebot.json
        oder: python berechne_preis.py --test
Ausgabe: JSON mit netto, mwst, brutto
"""

import json
import argparse
import re
import sys
from pathlib import Path

PREISLISTE_PATH = Path(__file__).parent.parent / "preisliste.md"
MWST_SATZ = 0.19


# --- Preisliste einlesen und parsen ---

def lade_preisliste_text():
    if not PREISLISTE_PATH.exists():
        raise FileNotFoundError(
            f"Preisliste nicht gefunden: {PREISLISTE_PATH}\n"
            "Bitte preisliste.md im Projektordner ablegen."
        )
    return PREISLISTE_PATH.read_text(encoding="utf-8")


def parse_preisliste(text):
    """Parst preisliste.md -> { Sektion: { Untersektion: [ {Spalte: Wert} ] } }"""
    result = {}
    current_section = None
    current_subsection = None
    table_headers = []

    for line in text.splitlines():
        s = line.strip()

        if s.startswith("## ") and not s.startswith("### "):
            current_section = s[3:].strip()
            result[current_section] = {}
            current_subsection = None
            table_headers = []

        elif s.startswith("#### "):
            current_subsection = s[5:].strip()
            if current_section:
                result[current_section][current_subsection] = []
            table_headers = []

        elif s.startswith("### "):
            current_subsection = s[4:].strip()
            if current_section:
                result[current_section][current_subsection] = []
            table_headers = []

        elif s.startswith("|") and current_section and current_subsection:
            cols = [c.strip() for c in s.split("|") if c.strip()]
            if not cols:
                continue
            if all(re.match(r"^[-:]+$", c) for c in cols):
                continue
            if not table_headers:
                table_headers = cols
            else:
                row = {}
                for i, header in enumerate(table_headers):
                    row[header] = cols[i] if i < len(cols) else ""
                result[current_section][current_subsection].append(row)

        elif not s.startswith("|"):
            table_headers = []

    return result


# --- Material -> Abschnitt zuordnen ---

MATERIAL_SEKTIONEN = [
    # Geordnet nach Spezifitaet (spezifischste zuerst)
    (lambda m: "holz-alu" in m or "holzalu" in m,
     "Fenster", "Holz-Alu Fenster (Premium)"),
    (lambda m: "kunststoff" in m and ("3-fach" in m or "dreifach" in m or "3fach" in m),
     "Fenster", "Kunststofffenster (3-fach Verglasung)"),
    (lambda m: "kunststoff" in m,
     "Fenster", "Kunststofffenster (2-fach Verglasung)"),
    (lambda m: "holzfenster" in m or ("holz" in m and "alu" not in m and "haustür" not in m),
     "Fenster", "Holzfenster"),
    (lambda m: "hebe-schiebe" in m or "hst" in m or ("schiebe" in m and "tür" in m),
     "Terrassentüren / Balkontüren", "Hebe-Schiebetüren (HST)"),
    (lambda m: "balkon" in m or "terrassen" in m,
     "Terrassentüren / Balkontüren", "Normale Balkontür"),
    (lambda m: "aluminium" in m and ("haustür" in m or "haustuer" in m),
     "Haustüren", "Aluminium Haustüren"),
    (lambda m: "holz" in m and ("haustür" in m or "haustuer" in m),
     "Haustüren", "Holz Haustüren"),
    (lambda m: "haustür" in m or "haustuer" in m,
     "Haustüren", "Kunststoff Haustüren"),
]


def finde_abschnitt(material, preisliste):
    """Gibt (Sektion, Untersektion) zurueck die zum Material passt."""
    ml = material.lower()
    for bedingung, sektion, untersektion in MATERIAL_SEKTIONEN:
        if bedingung(ml):
            if sektion in preisliste and untersektion in preisliste[sektion]:
                return sektion, untersektion
    return None, None


# --- Groessen-Matching ---

def extrahiere_cm(text):
    """Extrahiert (breite, hoehe) aus '120 x 140 cm' -> (120.0, 140.0)."""
    match = re.search(r"(\d+[,.]?\d*)\s*[x\xd7X*]\s*(\d+[,.]?\d*)", text)
    if match:
        b = float(match.group(1).replace(",", "."))
        h = float(match.group(2).replace(",", "."))
        return (b, h)
    return None


def finde_naechste_groesse(rows, breite, hoehe):
    """Findet kleinste Standard-Groesse die Breite x Hoehe abdeckt (beide Seiten >=)."""
    passende = []
    alle = []

    for row in rows:
        first_val = list(row.values())[0]
        masse = extrahiere_cm(first_val)
        if masse is None:
            continue
        sb, sh = masse
        alle.append((sb, sh, row))
        if sb >= breite and sh >= hoehe:
            passende.append((sb * sh, row))

    if passende:
        passende.sort(key=lambda x: x[0])
        return passende[0][1]

    # Fallback: naechste Groesse nach Manhattan-Distanz
    if alle:
        alle.sort(key=lambda x: abs(x[0] - breite) + abs(x[1] - hoehe))
        return alle[0][2]

    return None


def extrahiere_preis(wert):
    """Extrahiert erste Zahl aus '1.400' oder '250 pro Fenster' -> float."""
    wert_clean = wert.replace(".", "").replace(",", ".")
    match = re.search(r"\d+(?:\.\d+)?", wert_clean)
    if match:
        return float(match.group())
    return None


# --- Kernberechnung ---

def berechne_preis(material, breite, hoehe, stueck):
    """Berechnet Preis fuer eine Position."""
    preisliste = parse_preisliste(lade_preisliste_text())

    sektion, untersektion = finde_abschnitt(material, preisliste)
    if not sektion:
        return {
            "preis_netto": None,
            "mwst": None,
            "preis_brutto": None,
            "hinweis": f"[PREIS KLÄREN] – Material '{material}' nicht in Preisliste gefunden.",
        }

    rows = preisliste[sektion][untersektion]
    zeile = finde_naechste_groesse(rows, breite, hoehe)

    if not zeile:
        return {
            "preis_netto": None,
            "mwst": None,
            "preis_brutto": None,
            "hinweis": (
                f"[PREIS KLÄREN] – Keine passende Groesse fuer "
                f"{breite}x{hoehe} cm in '{untersektion}'."
            ),
        }

    preis_pro_stueck = extrahiere_preis(list(zeile.values())[-1])
    if preis_pro_stueck is None:
        return {
            "preis_netto": None,
            "mwst": None,
            "preis_brutto": None,
            "hinweis": f"[PREIS KLÄREN] – Preis konnte nicht gelesen werden: '{list(zeile.values())[-1]}'",
        }

    netto = round(preis_pro_stueck * stueck, 2)
    mwst_val = round(netto * MWST_SATZ, 2)
    brutto = round(netto + mwst_val, 2)

    return {
        "material": material,
        "stueck": stueck,
        "groesse_angefragt": f"{breite} x {hoehe} cm",
        "groesse_standard": list(zeile.values())[0],
        "preis_pro_stueck_netto": preis_pro_stueck,
        "preis_netto": netto,
        "mwst": mwst_val,
        "preis_brutto": brutto,
        "preis_netto_fmt": fmt_betrag(netto),
        "mwst_fmt": fmt_betrag(mwst_val),
        "preis_brutto_fmt": fmt_betrag(brutto),
        "hinweis": None,
    }


def fmt_betrag(wert):
    return "{:,.2f} EUR".format(wert).replace(",", "X").replace(".", ",").replace("X", ".")


# --- Masse-Parser fuer --daten Modus ---

def parse_masse(masse_str):
    """Extrahiert [(stueck, breite, hoehe)] aus Masse-String.
    Beispiel: '2x 150x125 cm, 1x 75x80 cm' -> [(2, 150.0, 125.0), (1, 75.0, 80.0)]
    """
    positionen = []
    pattern = re.finditer(
        r"(?:(\d+)\s*[x\xd7X*]\s*)?(\d+[,.]?\d*)\s*[x\xd7X*]\s*(\d+[,.]?\d*)\s*(?:cm)?",
        masse_str
    )
    for m in pattern:
        stueck = int(m.group(1)) if m.group(1) else 1
        breite = float(m.group(2).replace(",", "."))
        hoehe = float(m.group(3).replace(",", "."))
        positionen.append((stueck, breite, hoehe))
    return positionen


def _pos(bezeichnung, art_nr, menge, einheit, einzelpreis):
    """Erstellt eine normierte Positionszeile."""
    gesamt = round(float(menge) * float(einzelpreis), 2)
    return {
        "bezeichnung": bezeichnung,
        "art_nr": art_nr,
        "menge": menge,
        "einheit": einheit,
        "einzelpreis": einzelpreis,
        "preis_netto": gesamt,
        "gesamt": gesamt,
    }


def berechne_aus_daten(daten):
    """Berechnet Gesamtpreis aus parse_diktat.py Output-Dict.
    Bei Fenster-Angeboten werden automatisch ergänzt:
    Entsorgung, Farbe außen, Montage, Abdichtung, 2 Gesellen.
    """
    material    = daten.get("material") or ""
    masse_str   = daten.get("masse") or ""
    leistung    = (daten.get("leistung") or "").lower()
    farbe_aussen = daten.get("farbe_aussen")
    sicherheit  = daten.get("sicherheitsbeschlaege", False)

    if not material:
        return {"fehler": "Kein Material angegeben.", "positionen": [], "gesamt_netto": None}
    if not masse_str:
        return {"fehler": "Keine Masse angegeben.", "positionen": [], "gesamt_netto": None}

    positionen_masse = parse_masse(masse_str)
    if not positionen_masse:
        return {
            "fehler": f"Masse konnten nicht gelesen werden: '{masse_str}'",
            "positionen": [],
            "gesamt_netto": None,
        }

    positionen = []
    gesamt_netto = 0.0
    ist_fenster = "fenster" in leistung or "fenster" in material.lower()
    anzahl_fenster = sum(s for s, _, _ in positionen_masse)

    # --- Material-Positionen (Fensterpreis) ---
    for stueck, breite, hoehe in positionen_masse:
        ergebnis = berechne_preis(material, breite, hoehe, stueck)
        ergebnis.setdefault("bezeichnung", material)
        ergebnis.setdefault("menge", stueck)
        ergebnis.setdefault("einheit", "Stück")
        ergebnis.setdefault("einzelpreis", ergebnis.get("preis_pro_stueck_netto"))
        ergebnis.setdefault("gesamt", ergebnis.get("preis_netto"))
        positionen.append(ergebnis)
        if ergebnis.get("preis_netto") is not None:
            gesamt_netto += ergebnis["preis_netto"]

    # --- Automatische Fenster-Positionen ---
    if ist_fenster:
        # Farbe außen (nur wenn im Diktat genannt)
        if farbe_aussen:
            p = _pos(f"Farbe außen {farbe_aussen}", "Extras", anzahl_fenster, "Stück", 115.0)
            positionen.append(p)
            gesamt_netto += p["gesamt"]

        # Sicherheitsbeschläge (nur wenn im Diktat genannt)
        if sicherheit:
            p = _pos("Sicherheitsbeschläge", "Extras", anzahl_fenster, "Stück", 85.0)
            positionen.append(p)
            gesamt_netto += p["gesamt"]

        # Entsorgung alte Fenster – immer
        p = _pos("Entsorgung alte Fenster", "1761", anzahl_fenster, "Stück", 20.0)
        positionen.append(p)
        gesamt_netto += p["gesamt"]

        # Montage – wenn Ausbau/Einbau in Leistung
        if "ausbau" in leistung or "einbau" in leistung:
            p = _pos("Ausbau + Einbau Fenster", "", anzahl_fenster, "Stück", 250.0)
            positionen.append(p)
            gesamt_netto += p["gesamt"]

            p = _pos("Innenabdichtung", "", anzahl_fenster, "Stück", 55.0)
            positionen.append(p)
            gesamt_netto += p["gesamt"]

            p = _pos("Außenanschluss", "", anzahl_fenster, "Stück", 55.0)
            positionen.append(p)
            gesamt_netto += p["gesamt"]

        # Arbeitszeit: 4 Std./Fenster, 2 Gesellen (Art. 1585, 75 €/Std.)
        stunden_pro_geselle = (4 * anzahl_fenster) // 2
        for i in range(1, 3):
            p = _pos(f"Geselle {i} (Art. 1585)", "1585", stunden_pro_geselle, "Std.", 75.0)
            positionen.append(p)
            gesamt_netto += p["gesamt"]

    gesamt_netto = round(gesamt_netto, 2)
    gesamt_mwst = round(gesamt_netto * MWST_SATZ, 2)
    gesamt_brutto = round(gesamt_netto + gesamt_mwst, 2)

    return {
        "positionen": positionen,
        "gesamt_netto": gesamt_netto,
        "gesamt_mwst": gesamt_mwst,
        "gesamt_brutto": gesamt_brutto,
        "gesamt_netto_fmt": fmt_betrag(gesamt_netto),
        "gesamt_mwst_fmt": fmt_betrag(gesamt_mwst),
        "gesamt_brutto_fmt": fmt_betrag(gesamt_brutto),
    }


# --- CLI ---

def main():
    parser = argparse.ArgumentParser(description="Preisberechnung aus Preisliste")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--test", action="store_true",
                       help="Testmodus mit Beispieldaten")
    group.add_argument("--daten", metavar="FILE",
                       help="JSON-Datei aus parse_diktat.py")
    group.add_argument("--material",
                       help="Material (z.B. 'Holz-Alu weiss')")

    parser.add_argument("--breite", type=float, help="Breite in cm")
    parser.add_argument("--hoehe", type=float, help="Hoehe in cm")
    parser.add_argument("--stueck", type=int, default=1, help="Stueckzahl")

    args = parser.parse_args()

    if args.test:
        testdaten = {
            "material": "Kunststoff weiss, 2-fach Verglasung",
            "masse": "2x 150x125 cm, 1x 75x80 cm",
        }
        print("=== Testmodus – Beispieldaten ===")
        print(json.dumps(testdaten, ensure_ascii=False, indent=2))
        print("\n=== Ergebnis ===")
        ergebnis = berechne_aus_daten(testdaten)
        print(json.dumps(ergebnis, ensure_ascii=False, indent=2))

    elif args.daten:
        pfad = Path(args.daten)
        if not pfad.exists():
            print(f"Fehler: Datei nicht gefunden: {pfad}", file=sys.stderr)
            sys.exit(1)
        raw = pfad.read_bytes()
        for enc in ("utf-8-sig", "utf-16", "utf-8", "cp1252"):
            try:
                daten = json.loads(raw.decode(enc))
                break
            except (UnicodeDecodeError, ValueError):
                continue
        else:
            print("Fehler: Datei konnte nicht gelesen werden (unbekanntes Encoding)", file=sys.stderr)
            sys.exit(1)
        ergebnis = berechne_aus_daten(daten)
        print(json.dumps(ergebnis, ensure_ascii=False, indent=2))

    elif args.material:
        if not args.breite or not args.hoehe:
            parser.error("--breite und --hoehe sind erforderlich wenn --material angegeben")
        ergebnis = berechne_preis(args.material, args.breite, args.hoehe, args.stueck)
        print(json.dumps(ergebnis, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
