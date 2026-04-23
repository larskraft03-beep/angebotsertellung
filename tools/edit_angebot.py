"""
Bestehendes Angebot regelbasiert bearbeiten – ohne externe API.
Aufruf: python edit_angebot.py --angebot .tmp/angebot_aktuell.json "<änderungstext>"
"""

import re
import json
import sys
import io
import argparse
from pathlib import Path

MWST = 0.19


def lade_angebot(pfad: str) -> dict:
    raw = Path(pfad).read_bytes()
    for enc in ("utf-8-sig", "utf-16", "utf-8", "latin-1"):
        try:
            return json.loads(raw.decode(enc))
        except (UnicodeDecodeError, ValueError):
            continue
    raise ValueError(f"Konnte {pfad} nicht lesen")


def speichere_angebot(daten: dict, pfad: str):
    Path(pfad).write_text(
        json.dumps(daten, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def _parse_betrag(text: str) -> float | None:
    """Extrahiert erste Zahl aus Text ('1.800', '1800 Euro', '1.800,00')."""
    s = text.replace(".", "").replace(",", ".")
    m = re.search(r"\d+(?:\.\d+)?", s)
    return float(m.group()) if m else None


def _recalc(daten: dict) -> dict:
    """Summen aus Positionen neu berechnen, falls Positionen vorhanden."""
    positionen = daten.get("positionen", [])
    if not positionen:
        return daten

    gesamt_netto = 0.0
    for pos in positionen:
        menge = float(pos.get("menge") or pos.get("stueck") or 1)
        ep = float(pos.get("einzelpreis") or pos.get("preis_pro_stueck_netto") or 0)
        gesamt = round(menge * ep, 2)
        pos["gesamt"] = gesamt
        pos["preis_netto"] = gesamt
        gesamt_netto += gesamt

    gesamt_netto = round(gesamt_netto, 2)
    daten["summe_netto"]  = gesamt_netto
    daten["mwst_betrag"]  = round(gesamt_netto * MWST, 2)
    daten["summe_brutto"] = round(gesamt_netto + daten["mwst_betrag"], 2)
    return daten


STOPWOERTER = frozenset(("der", "die", "das", "ein", "ist", "ja", "nein", "und", "für", "mit"))
ORDINALZAHLEN = {"erst": 1, "zweit": 2, "dritt": 3, "viert": 4, "fünft": 5}


def _aendere_verglasung_pos(daten: dict, idx: int, fach: int) -> dict:
    positionen = daten.get("positionen", [])
    if 0 <= idx < len(positionen):
        pos = positionen[idx]
        alt = pos.get("material", pos.get("bezeichnung", ""))
        neu = re.sub(r"\d-fach\s*Verglasung", f"{fach}-fach Verglasung", alt, flags=re.IGNORECASE)
        if neu == alt:
            neu = alt.rstrip() + f" {fach}-fach Verglasung"
        pos["material"] = neu
        positionen[idx] = pos
        daten["positionen"] = positionen
    return daten


def edit_angebot(daten: dict, aenderung: str) -> dict:
    t = aenderung.lower().strip()
    geaendert = False

    # --- Gesamtpreis / Netto ändern (exklusiv zu Brutto) ---
    if re.search(r"(?:gesamt)?preis(?:\s+netto)?\s*[:\s]\s*[\d.,]+", t) or \
       re.search(r"(?:netto|summe)\s*[:\s]\s*[\d.,]+", t) or \
       re.search(r"(?:gesamt)?preis\s+(?:auf\s+)?[\d.,]+", t) or \
       re.search(r"(?:netto|summe)\s+(?:auf\s+)?[\d.,]+", t):
        betrag = _parse_betrag(re.sub(r".*?(\d[\d.,]*)\s*(?:euro|€|eur)?", r"\1", t))
        if betrag is not None:
            daten["summe_netto"]  = betrag
            daten["mwst_betrag"]  = round(betrag * MWST, 2)
            daten["summe_brutto"] = round(betrag + daten["mwst_betrag"], 2)
            geaendert = True
        return daten

    # --- Brutto-Preis setzen (exklusiv) ---
    if re.search(r"brutto\s+(?:auf\s+)?[\d.,]+", t):
        betrag = _parse_betrag(t)
        if betrag is not None:
            netto = round(betrag / (1 + MWST), 2)
            daten["summe_brutto"] = betrag
            daten["summe_netto"]  = netto
            daten["mwst_betrag"]  = round(betrag - netto, 2)
        return daten

    # --- Kundenname (kann zusammen mit anderen Änderungen vorkommen) ---
    m_name = re.search(
        r"(?:kunde|name|kundenname)\s+(?:ist\s+|auf\s+)?([a-zA-ZÄÖÜäöüß]+(?:\s+[a-zA-ZÄÖÜäöüß]+)?)",
        t,
    ) or re.search(
        r"([a-zA-ZÄÖÜäöüß]+)\s+ist\s+(?:der\s+|die\s+)?(?:name|kundenname|kunde)\b",
        t,
    )
    if m_name:
        kandidat = m_name.group(1).strip()
        if kandidat.lower() not in STOPWOERTER:
            daten["kunde_name"] = kandidat.capitalize()
            geaendert = True

    # --- E-Mail ---
    m_email = re.search(r"[\w.+-]+@[\w.-]+\.\w+", aenderung)
    if m_email:
        daten["kunde_email"] = m_email.group(0)
        geaendert = True

    # --- Adresse ---
    if re.search(r"adresse|straße|strasse|plz|ort", t):
        rest = re.sub(r"(?:adresse|straße|strasse|plz|ort)\s+(?:ist\s+)?", "", aenderung, flags=re.IGNORECASE).strip()
        if rest:
            daten["kunde_adresse"] = rest
            geaendert = True

    # --- Maße aktualisieren ---
    m_masse = re.search(
        r"\bma[ßs]e?\s*[:\s]\s*(.+?)(?:\.\s+[A-ZÄÖÜ]|$)",
        aenderung, re.IGNORECASE
    )
    if m_masse:
        masse_val = m_masse.group(1).strip().rstrip(".,")
        if masse_val:
            daten["masse"] = masse_val
            geaendert = True

    # --- Verglasung einer Position: "das 3te soll 3-fach", "position 2 auf 2-fach" ---
    m_vg = re.search(
        r"(?:(?:das\s+)?(\d+)\s*\.\s*te[rs]?|das\s+(\d+)te)"
        r"(?:\s+fenster)?\s+(?:soll|hat|bekommt|mit|auf)?\s*(\d+)[\s\-]*fach",
        t,
    ) or re.search(r"position\s+(\d+)\s+(?:auf\s+)?(\d+)[\s\-]*fach", t)
    if m_vg:
        grps = [g for g in m_vg.groups() if g is not None]
        if len(grps) >= 2:
            daten = _aendere_verglasung_pos(daten, int(grps[0]) - 1, int(grps[1]))
            geaendert = True
    else:
        for ordinal, nr in ORDINALZAHLEN.items():
            m_ord = re.search(rf"\b{ordinal}e[rs]?\b.*?(\d+)[\s\-]*fach", t)
            if m_ord:
                daten = _aendere_verglasung_pos(daten, nr - 1, int(m_ord.group(1)))
                geaendert = True
                break

    # --- Material global (nur wenn explizit "material" oder "verglasung" erwähnt) ---
    if not geaendert and (re.search(r"\bmaterial\b|\bverglasung\b", t) or
                          re.search(r"\b(?:auf|zu|ist)\s+(?:holz|kunststoff|alu|pvc)\b", t)):
        rest = re.sub(r"(?:material|verglasung|ist\s+jetzt|auf)\s+", "", aenderung, flags=re.IGNORECASE).strip()
        if rest:
            daten["material"] = rest
            geaendert = True

    # --- Angebotsnummer ---
    if re.search(r"angebotsnummer|nummer|nr\.?", t):
        m = re.search(r"[\w-]{4,}", re.sub(r"angebotsnummer|nummer|nr\.?", "", aenderung, flags=re.IGNORECASE))
        if m:
            daten["angebotsnummer"] = m.group(0).strip()
            geaendert = True

    # --- Position Einzelpreis: "Position 1 Einzelpreis 500" ---
    m_ep = re.search(r"position\s+(\d+)\s+(?:einzelpreis|ep|preis)\s+(?:auf\s+)?([\d.,]+)", t)
    if m_ep:
        idx = int(m_ep.group(1)) - 1
        ep = _parse_betrag(m_ep.group(2))
        positionen = daten.get("positionen", [])
        if 0 <= idx < len(positionen) and ep is not None:
            positionen[idx]["einzelpreis"] = ep
            positionen[idx]["preis_pro_stueck_netto"] = ep
            daten["positionen"] = positionen
            daten = _recalc(daten)
            geaendert = True

    # --- Position Menge: "Position 1 Menge 3" ---
    m_menge = re.search(r"position\s+(\d+)\s+(?:menge|stück|anzahl)\s+(?:auf\s+)?(\d+)", t)
    if m_menge:
        idx = int(m_menge.group(1)) - 1
        menge = int(m_menge.group(2))
        positionen = daten.get("positionen", [])
        if 0 <= idx < len(positionen):
            positionen[idx]["menge"] = menge
            positionen[idx]["stueck"] = menge
            daten["positionen"] = positionen
            daten = _recalc(daten)
            geaendert = True

    # --- Position Prozent: "pos 2 um 10% teurer" ---
    m_pct = re.search(
        r"(?:pos(?:ition)?\s*(\d+))\s+(?:um\s+)?([\d.,]+)\s*%\s*"
        r"(?:(teurer|mehr|erhöhen|rauf)|(billiger|günstiger|weniger|rabatt|runter))",
        t,
    )
    if m_pct:
        idx = int(m_pct.group(1)) - 1
        pct = _parse_betrag(m_pct.group(2)) / 100
        positionen = daten.get("positionen", [])
        if 0 <= idx < len(positionen):
            ep = float(positionen[idx].get("einzelpreis") or positionen[idx].get("preis_pro_stueck_netto") or 0)
            faktor = (1 + pct) if m_pct.group(3) else (1 - pct)
            ep_neu = round(ep * faktor, 2)
            positionen[idx]["einzelpreis"] = ep_neu
            positionen[idx]["preis_pro_stueck_netto"] = ep_neu
            daten["positionen"] = positionen
            daten = _recalc(daten)
            geaendert = True

    # --- Position löschen: "Position 2 löschen" ---
    m_del = re.search(r"position\s+(\d+)\s+(?:löschen|entfernen|streichen)", t)
    if m_del:
        idx = int(m_del.group(1)) - 1
        positionen = daten.get("positionen", [])
        if 0 <= idx < len(positionen):
            positionen.pop(idx)
            daten["positionen"] = positionen
            daten = _recalc(daten)
            geaendert = True

    # --- Rabatt: "Rabatt 10 Prozent" ---
    m_rabatt = re.search(r"rabatt\s+([\d.,]+)\s*(?:prozent|%)", t)
    if m_rabatt:
        pct = _parse_betrag(m_rabatt.group(1)) / 100
        netto = daten.get("summe_netto")
        if netto:
            netto_neu = round(netto * (1 - pct), 2)
            daten["summe_netto"]  = netto_neu
            daten["mwst_betrag"]  = round(netto_neu * MWST, 2)
            daten["summe_brutto"] = round(netto_neu + daten["mwst_betrag"], 2)
            geaendert = True

    # Fallback: Bemerkung anhängen
    if not geaendert and aenderung.strip():
        daten["bemerkungen"] = (daten.get("bemerkungen") or "") + f" | {aenderung.strip()}"

    return daten


def main():
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description="Angebot regelbasiert bearbeiten")
    parser.add_argument("--angebot", required=True, help="Pfad zur Angebot-JSON")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("aenderung", nargs="?", help="Änderungsanweisung als Text")
    group.add_argument("--file", help="Änderungsanweisung aus Textdatei")
    args = parser.parse_args()

    diktat = Path(args.file).read_text(encoding="utf-8") if args.file else args.aenderung

    daten = lade_angebot(args.angebot)
    daten = edit_angebot(daten, diktat)
    speichere_angebot(daten, args.angebot)
    print(json.dumps(daten, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
