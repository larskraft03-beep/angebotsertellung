"""
Pipeline: Angebot abschließen (wird bei "OK" ausgeführt).
Schritte: PDF generieren → Gmail-Entwurf erstellen

Lexware ist deaktiviert (Testphase mit Gmail).
Aktivierung: WECHSEL_CHECKLISTE.md befolgen.

Aufruf: python angebot_pipeline.py --angebot .tmp/angebot_aktuell.json
"""

import json
import sys
import io
import subprocess
import argparse
from pathlib import Path
from datetime import date


def _log(msg: str):
    """Status-Output auf stderr – schreibt nie auf stdout (MCP-Kanal)."""
    try:
        print(msg, file=sys.stderr, flush=True)
    except UnicodeEncodeError:
        print(msg.encode("ascii", errors="replace").decode(), file=sys.stderr, flush=True)

ROOT = Path(__file__).parent.parent


def lade_json(pfad: Path) -> dict:
    raw = pfad.read_bytes()
    for enc in ("utf-8-sig", "utf-16", "utf-8", "latin-1"):
        try:
            return json.loads(raw.decode(enc))
        except (UnicodeDecodeError, ValueError):
            continue
    raise ValueError(f"Konnte {pfad} nicht lesen")


def speichere_json(daten: dict, pfad: Path):
    pfad.parent.mkdir(exist_ok=True)
    pfad.write_text(json.dumps(daten, ensure_ascii=False, indent=2), encoding="utf-8")


class KundeNichtGefunden(Exception):
    pass


def schritt_lexware(daten: dict) -> dict:
    """Holt Kundendaten aus Lexware. Überspringt wenn Daten bereits vorhanden."""
    name = daten.get("kunde_name", "")
    if not name:
        raise KundeNichtGefunden("Kein Kundenname im Angebot angegeben.")

    # Wenn E-Mail und Adresse bereits bekannt, kein Lexware-Zugriff nötig
    if daten.get("kunde_email") and daten.get("kunde_adresse"):
        _log("[Lexware] Kundendaten bereits vorhanden – Lexware uebersprungen.")
        return daten

    _log(f"[Lexware] Suche Kundendaten fuer: {name} ...")
    try:
        from lexware_kunde import suche_kunde
        kunde = suche_kunde(name)
        if not kunde:
            raise KundeNichtGefunden(
                f"'{name}' wurde im Lexware-Kundenstamm nicht gefunden.\n"
                f"Bitte prüfen ob der Name korrekt ist oder den Kunden zuerst in Lexware anlegen."
            )
        if not daten.get("kunde_adresse") and kunde.get("kunde_adresse"):
            daten["kunde_adresse"] = kunde["kunde_adresse"]
        if not daten.get("kunde_email") and kunde.get("kunde_email"):
            daten["kunde_email"] = kunde["kunde_email"]
        if not daten.get("kunde_telefon") and kunde.get("kunde_telefon"):
            daten["kunde_telefon"] = kunde["kunde_telefon"]
        _log("[Lexware] OK Kundendaten geladen.")
    except KundeNichtGefunden:
        raise
    except (ImportError, ValueError, Exception) as e:
        # Lexware nicht erreichbar – wenn E-Mail oder Adresse fehlen, nachfragen
        fehlend = []
        if not daten.get("kunde_email"):
            fehlend.append("E-Mail-Adresse")
        if not daten.get("kunde_adresse"):
            fehlend.append("Adresse")
        if fehlend:
            raise KundeNichtGefunden(
                f"Lexware nicht erreichbar ({e}).\n"
                f"Folgende Daten fehlen noch: {', '.join(fehlend)}.\n"
                f"Bitte manuell ergänzen (z.B. 'E-Mail ist müller@example.de')."
            )
        _log("[Lexware] Nicht erreichbar, aber Kundendaten vollstaendig – weiter.")

    return daten


def schritt_angebotsnummer(daten: dict) -> dict:
    """Generiert Angebotsnummer wenn noch nicht vorhanden."""
    if not daten.get("angebotsnummer"):
        import random
        jahr = date.today().year
        nr = random.randint(1, 999)
        daten["angebotsnummer"] = f"{jahr}-{nr:03d}"
        _log(f"[Nr] Angebotsnummer generiert: {daten['angebotsnummer']}")
    if not daten.get("datum"):
        daten["datum"] = date.today().strftime("%d.%m.%Y")
    return daten


def schritt_pdf(angebot_pfad: Path) -> Path | None:
    """Generiert PDF aus Angebotsdaten (direkter Import, kein subprocess)."""
    _log("[PDF] Generiere PDF ...")
    try:
        import importlib.util, sys as _sys
        _spec = importlib.util.spec_from_file_location(
            "generate_pdf", ROOT / "tools" / "generate_pdf.py"
        )
        _mod = importlib.util.module_from_spec(_spec)
        _spec.loader.exec_module(_mod)

        daten = lade_json(angebot_pfad)
        angebotsnummer = daten.get("angebotsnummer") or "XXXX"
        kundenname = (daten.get("kunde_name") or "Unbekannt").replace(" ", "_")
        ausgabe_pfad = ROOT / "output" / f"Angebot_{angebotsnummer}_{kundenname}.pdf"

        html = _mod.rendere_html(daten)
        pdf = _mod.generiere_pdf(html, ausgabe_pfad)
        _log(f"[PDF] OK {pdf.name}")
        return pdf
    except Exception as e:
        import traceback
        _log(f"[PDF] Fehler: {e}\n{traceback.format_exc()}")
        return None


def schritt_gmail(angebot_pfad: Path, pdf_pfad: Path):
    """Erstellt Gmail-Entwurf."""
    _log("[Gmail] Erstelle Entwurf ...")
    script = ROOT / "tools" / "gmail_draft.py"
    try:
        result = subprocess.run(
            [sys.executable, str(script), "--daten", str(angebot_pfad), "--pdf", str(pdf_pfad)],
            capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=str(ROOT),
            timeout=90
        )
    except subprocess.TimeoutExpired:
        _log("[Gmail] Timeout – Google-API hat zu lange gebraucht")
        return False
    if result.returncode != 0:
        _log(f"[Gmail] Fehler:\n{result.stderr}")
        return False
    _log(f"[Gmail] OK {result.stdout.strip()}")
    return True


def schritt_outlook(angebot_pfad: Path, pdf_pfad: Path):
    """Erstellt Outlook-Entwurf via Microsoft Graph API."""
    _log("[Outlook] Erstelle Entwurf ...")
    script = ROOT / "tools" / "outlook_draft.py"
    result = subprocess.run(
        [sys.executable, str(script), "--daten", str(angebot_pfad), "--pdf", str(pdf_pfad)],
        capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=str(ROOT)
    )
    if result.returncode != 0:
        _log(f"[Outlook] Fehler:\n{result.stderr}")
        return False
    _log(f"[Outlook] OK {result.stdout.strip()}")
    return True


def schritt_lexware_speichern(daten: dict):
    """Speichert Angebot in Lexware (optional)."""
    try:
        from lexware_kunde import speichere_angebot_in_lexware
        speichere_angebot_in_lexware(daten)
    except Exception:
        pass  # Nicht kritisch – Angebot wurde bereits erstellt


def pipeline(angebot_pfad_str: str) -> str:
    """Führt die vollständige Pipeline aus und gibt eine Statusmeldung zurück.
    Wirft KundeNichtGefunden wenn Kunde fehlt, RuntimeError bei anderen Fehlern.
    """
    angebot_pfad = Path(angebot_pfad_str)
    daten = lade_json(angebot_pfad)

    daten = schritt_angebotsnummer(daten)
    speichere_json(daten, angebot_pfad)

    # Lexware deaktiviert – Testphase Gmail
    # Reaktivieren wenn Outlook+Lexware eingerichtet: siehe WECHSEL_CHECKLISTE.md

    pdf_pfad = schritt_pdf(angebot_pfad)
    if not pdf_pfad:
        raise RuntimeError("PDF-Generierung fehlgeschlagen.")

    import os
    try:
        from dotenv import load_dotenv
        load_dotenv(ROOT / ".env")
    except ImportError:
        pass

    provider = os.getenv("EMAIL_PROVIDER", "gmail").lower()

    if provider == "outlook":
        email_ok = schritt_outlook(angebot_pfad, pdf_pfad)
        label = "Outlook"
    else:
        email_ok = schritt_gmail(angebot_pfad, pdf_pfad)
        label = "Gmail"

    pdf_name = pdf_pfad.name
    zeilen = [f"✓ PDF erstellt: output/{pdf_name}"]
    if email_ok:
        zeilen.append(f"✓ {label}-Entwurf erstellt – bitte in {label} pruefen und versenden")
    else:
        zeilen.append(
            f"✗ {label}-Entwurf konnte nicht automatisch erstellt werden.\n"
            f"  Das PDF ist aber fertig: output/{pdf_name}\n"
            f"  Bitte Entwurf manuell in {label} anlegen oder nochmal 'Abschicken' sagen."
        )
    return "\n".join(zeilen)


def main():
    parser = argparse.ArgumentParser(description="Angebot abschließen (OK-Pipeline)")
    parser.add_argument("--angebot", required=True, help="Pfad zur Angebot-JSON")
    args = parser.parse_args()

    angebot_pfad = Path(args.angebot)
    if not angebot_pfad.exists():
        print(f"Fehler: Angebot nicht gefunden: {angebot_pfad}", file=sys.stderr)
        sys.exit(1)

    print("\n=== Angebot abschließen ===\n")
    try:
        meldung = pipeline(args.angebot)
        print(meldung)
    except KundeNichtGefunden as e:
        print(str(e))
        sys.exit(2)
    except Exception as e:
        print(f"[FEHLER] {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
