"""
Diktat parsen – regelbasiert, ohne externe API.
Aufruf: python parse_diktat.py "<diktat-text>"
        oder: python parse_diktat.py --test
Ausgabe: JSON mit allen erkannten Pflichtfeldern (fehlende = null)
"""

import re
import json
import sys
import io
import argparse
from pathlib import Path

ZAHLEN_WOERTER = {
    "ein": 1, "eine": 1, "einem": 1, "einen": 1, "einer": 1,
    "zwei": 2, "drei": 3, "vier": 4, "fünf": 5,
    "sechs": 6, "sieben": 7, "acht": 8, "neun": 9, "zehn": 10,
}

TEST_DEFAULTS = {
    "kunde_name": "Max Mustermann [TEST]",
    "kunde_adresse": "Musterstraße 1, 37213 Eschwege",
    "kunde_email": "test@beispiel.de",
    "leistung": "3 Kunststofffenster einbauen",
    "masse": "2× 150×125 cm, 1× 75×80 cm",
    "material": "Kunststoff Weiß, 2-fach Verglasung",
    "bemerkungen": "TESTLAUF – keine echten Kundendaten",
}


def parse_diktat(text: str, test_modus: bool = False) -> dict:
    result = {
        "kunde_name": None,
        "kunde_adresse": None,
        "kunde_email": None,
        "leistung": None,
        "masse": None,
        "material": None,
        "din_anschlag": None,
        "bemerkungen": None,
    }

    result["kunde_name"]          = _extrahiere_name(text)
    result["masse"]               = _extrahiere_masse(text)
    result["material"]            = _extrahiere_material(text.lower())
    result["leistung"]            = _extrahiere_leistung(text.lower())
    result["din_anschlag"]        = _extrahiere_din(text.lower())
    result["farbe_aussen"]        = _extrahiere_farbe_aussen(text.lower())
    result["sicherheitsbeschlaege"] = _extrahiere_sicherheitsbeschlaege(text.lower())

    if test_modus:
        for feld, wert in TEST_DEFAULTS.items():
            if result.get(feld) is None:
                result[feld] = wert

    return result


# --- Hilfsfunktionen ---

def _parse_zahl(s: str) -> float:
    return float(s.strip().replace(",", "."))


def _extrahiere_name(text: str) -> str | None:
    muster = [
        # "Kunde Kraft", "Kunden Kraft"
        r"(?:Kunde|Kundin|Kunden)\s+([A-ZÄÖÜ][a-zäöüßA-ZÄÖÜ]+(?:\s+[A-ZÄÖÜ][a-zäöüß]+)*)",
        # "Kunde. Kraft" oder "Kunde, Kraft" (Punkt/Komma zwischen Wort und Name)
        r"(?:Kunde|Kundin|Kunden)[.,]\s*([A-ZÄÖÜ][a-zäöüß]+(?:\s+[A-ZÄÖÜ][a-zäöüß]+)?)",
        r"(?:Familie|Fam\.?)\s+([A-ZÄÖÜ][a-zäöüß]+)",
        r"(?:Herr|Frau|Herrn)\s+([A-ZÄÖÜ][a-zäöüß]+(?:\s+[A-ZÄÖÜ][a-zäöüß]+)?)",
        r"(?:für|fuer)\s+(?:die\s+)?(?:Familie\s+)?([A-ZÄÖÜ][a-zäöüß]+(?:\s+[A-ZÄÖÜ][a-zäöüß]+)?)",
        r"Angebot\s+(?:für|fuer)\s+([A-ZÄÖÜ][a-zäöüß]+(?:\s+[A-ZÄÖÜ][a-zäöüß]+)?)",
        # "bei Müller", "beim Kunden Müller" – Außendienst-Diktat
        r"(?:bei|beim)\s+(?:Kunden?\s+)?([A-ZÄÖÜ][a-zäöüß]+(?:\s+[A-ZÄÖÜ][a-zäöüß]+)?)",
        # "[Name] ist der Kundenname / Kunde / Name"
        r"([A-ZÄÖÜ][a-zäöüß]+)\s+ist\s+(?:der|die)\s+(?:Kundenname|Kunde|Name)",
    ]
    for m_str in muster:
        m = re.search(m_str, text)
        if m:
            return m.group(1).strip()
    # Fallback: "kraft ist der name" (Kleinschreibung, umgekehrte Reihenfolge)
    m = re.search(r"([a-zäöüß]+)\s+ist\s+(?:der\s+)?(?:name|kundenname|kunde)\b", text.lower())
    if m:
        return m.group(1).strip().capitalize()
    return None


_ZAHLWORT_METER = {
    "ein": 1, "eine": 1, "einem": 1, "einen": 1, "einer": 1,
    "zwei": 2, "drei": 3, "vier": 4, "fünf": 5,
}


def _parse_laenge_cm(wert_str: str, einheit: str) -> int:
    """Konvertiert Wert + Einheit in Zentimeter."""
    try:
        wert = _parse_zahl(wert_str)
    except ValueError:
        wert = _ZAHLWORT_METER.get(wert_str.lower().strip(), 0)
    if re.match(r"m(?:eter)?$", einheit, re.IGNORECASE):
        return int(round(wert * 100))
    return int(round(wert))  # bereits cm


def _parse_verbundmeter(wert_str: str, rest_str: str) -> int:
    """Parst 'ein Meter 50' oder '1 Meter 50' als 150 cm.
    wert_str = Zahl/Wort vor 'Meter', rest_str = Text danach."""
    try:
        ganzer = _ZAHLWORT_METER.get(wert_str.lower().strip()) or int(float(wert_str.replace(",", ".")))
    except ValueError:
        ganzer = 1
    m = re.match(r"\s+(\d{1,2})\b", rest_str)
    if m:
        cm_anteil = int(m.group(1))
        return ganzer * 100 + cm_anteil
    return ganzer * 100


def _extrahiere_masse(text: str) -> str | None:
    dims = []
    seen = set()

    def add(b, h):
        if 10 <= b <= 600 and 10 <= h <= 600 and (b, h) not in seen:
            dims.append((b, h))
            seen.add((b, h))

    zahlwort = "(?:" + "|".join(_ZAHLWORT_METER.keys()) + ")"
    trenn_tok = r"(?:mal|[×xX*])"

    # Muster 1: "X Meter [Y]" – "ein Meter 50" = 150 cm, "2 Meter" = 200 cm
    verbund_tok = rf"(\d+[,.]?\d*|{zahlwort})\s+(?:meter|m)(\s+\d{{1,2}})?"
    verbund_pat = re.compile(rf"{verbund_tok}\s+{trenn_tok}\s+{verbund_tok}", re.IGNORECASE)
    for m in verbund_pat.finditer(text):
        add(_parse_verbundmeter(m.group(1), m.group(2) or ""),
            _parse_verbundmeter(m.group(3), m.group(4) or ""))

    # Muster 2: Standard mit Einheit – "120 cm mal 140 cm" – nur wenn Muster 1 nichts fand
    # (Muster 1 ist Obermenge für Meter-Angaben; Muster 2 würde sonst Doppeltreffer erzeugen)
    if not dims:
        zahl_tok = rf"(\d+[,.]?\d*|{zahlwort})"
        einheit_tok = r"(meter|m|zentimeter|cm)"
        univ_pat = re.compile(
            rf"{zahl_tok}\s*{einheit_tok}\s+{trenn_tok}\s*{zahl_tok}\s*{einheit_tok}",
            re.IGNORECASE,
        )
        for m in univ_pat.finditer(text):
            add(_parse_laenge_cm(m.group(1), m.group(2)),
                _parse_laenge_cm(m.group(3), m.group(4)))

    # Muster 3: gesprochene Dezimalzahl – "1 75 mal 1 50" = 175 × 150 cm
    # Immer ausführen – hat eigenes Format, kein Überschneidungsrisiko mit Muster 1/2
    gespr_pat = re.compile(r"(\d)\s+(\d{2})\s+(?:mal|[×xX*])\s+(\d)\s+(\d{2})\b", re.IGNORECASE)
    for m in gespr_pat.finditer(text):
        add(int(m.group(1)) * 100 + int(m.group(2)),
            int(m.group(3)) * 100 + int(m.group(4)))

    # Muster 4: cm-Muster ohne Einheitswort – "200 × 100" oder "100x100 cm"
    if not dims:
        cm_pat = re.compile(
            r"(\d{2,3}[,.]?\d*)\s*[×xX*]\s*(\d{2,3}[,.]?\d*)\s*(?:cm)?",
            re.IGNORECASE,
        )
        for m in cm_pat.finditer(text):
            add(int(_parse_zahl(m.group(1))), int(_parse_zahl(m.group(2))))

    if not dims:
        return None

    if len(dims) == 1:
        anzahl = _extrahiere_stueckzahl(text.lower())
        b, h = dims[0]
        if anzahl > 1:
            return f"{anzahl}× {b}×{h} cm"
        return f"{b}×{h} cm"

    return ", ".join(f"1× {b}×{h} cm" for b, h in dims)


def _extrahiere_stueckzahl(t: str) -> int:
    # "3 Fenster", "3 Kunststofffenster", "3 Holzfenster", "3 Haustüren"
    m = re.search(r"(\d+)\s+\w*(?:fenster|haustür|haustuer|stück|stk\.?)\b", t)
    if m:
        return int(m.group(1))
    for wort, zahl in ZAHLEN_WOERTER.items():
        if re.search(rf"\b{wort}\b\s+\w*(?:fenster|stück|stk\.?)\b", t):
            return zahl
    return 1


def _extrahiere_material(t: str) -> str | None:
    teile = []

    if "holz-alu" in t or "holzalu" in t:
        teile.append("Holz-Alu")
    elif "kunststoff" in t or "pvc" in t:
        teile.append("Kunststoff")
    elif "aluminium" in t and ("fenster" in t or "tür" in t):
        teile.append("Aluminium")
    elif "holz" in t and "alu" not in t:
        teile.append("Holz")

    for farbe in ["weiß", "weiss", "anthrazit", "grau", "braun", "schwarz"]:
        if farbe in t:
            teile.append("Weiß" if farbe in ("weiß", "weiss") else farbe.capitalize())
            break

    if "3-fach" in t or "dreifach" in t or "3fach" in t:
        teile.append("3-fach Verglasung")
    elif "2-fach" in t or "zweifach" in t or "2fach" in t:
        teile.append("2-fach Verglasung")

    return ", ".join(teile) if teile else None


def _extrahiere_leistung(t: str) -> str | None:
    leistung = []

    if "ein- und ausbau" in t or ("einbau" in t and "ausbau" in t):
        leistung.append("Ein- und Ausbau")
    elif "einbau" in t:
        leistung.append("Einbau")
    elif "ausbau" in t:
        leistung.append("Ausbau")
    elif "lieferung" in t:
        leistung.append("Lieferung")
    elif "montage" in t:
        leistung.append("Montage")
    elif "reparatur" in t:
        leistung.append("Reparatur")

    n = _extrahiere_stueckzahl(t)
    if "fenster" in t:
        leistung.append(f"{n} Fenster" if n > 1 else "Fenster")
    elif "haustür" in t or "haustuer" in t:
        leistung.append("Haustür")
    elif "balkontür" in t:
        leistung.append("Balkontür")
    elif "terrassentür" in t:
        leistung.append("Terrassentür")
    elif "hebe-schiebe" in t or " hst" in t:
        leistung.append("Hebe-Schiebetür")

    return " – ".join(leistung) if leistung else None


def _extrahiere_farbe_aussen(t: str) -> str | None:
    m = re.search(r"farbe\s+au[ßs]en\s+(wei[ßs]|anthrazit|grau|braun|schwarz)", t)
    if m:
        farbe = m.group(1)
        return "Weiß" if farbe in ("weiß", "weiss") else farbe.capitalize()
    return None


def _extrahiere_sicherheitsbeschlaege(t: str) -> bool:
    return bool(re.search(r"sicherheits?beschl", t))


def _extrahiere_din(t: str) -> str | None:
    # "DIN rechts", "DIN links", "Anschlag rechts/links", "rechter/linker Anschlag"
    muster = [
        (r"\bdin[\s\-]?rechts\b",   "DIN rechts"),
        (r"\bdin[\s\-]?links\b",    "DIN links"),
        (r"\banschlag\s+rechts\b",  "DIN rechts"),
        (r"\banschlag\s+links\b",   "DIN links"),
        (r"\brechter\s+anschlag\b", "DIN rechts"),
        (r"\blinker\s+anschlag\b",  "DIN links"),
        # Spracherkennung liefert manchmal "dein" statt "DIN"
        (r"\bdein[\s\-]?rechts\b",  "DIN rechts"),
        (r"\bdein[\s\-]?links\b",   "DIN links"),
    ]
    for pattern, wert in muster:
        if re.search(pattern, t):
            return wert
    return None


def erstelle_testdaten() -> dict:
    return {"angebotsnummer": "TEST-001", "datum": None, **TEST_DEFAULTS}


def main():
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description="Diktat parsen (regelbasiert)")
    parser.add_argument("--test", action="store_true",
                        help="Testmodus: fehlende Felder mit Platzhalterdaten auffüllen")
    group = parser.add_mutually_exclusive_group(required=False)
    group.add_argument("diktat", nargs="?", help="Diktat als Text")
    group.add_argument("--file", help="Pfad zur Diktat-Textdatei")
    args = parser.parse_args()

    if not args.diktat and not args.file:
        if args.test:
            print(json.dumps(erstelle_testdaten(), ensure_ascii=False, indent=2))
            return
        parser.error("Diktat als Text oder --file angeben (oder nur --test)")

    text = Path(args.file).read_text(encoding="utf-8") if args.file else args.diktat
    result = parse_diktat(text, test_modus=args.test)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
