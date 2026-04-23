"""
MCP-Server für Schreinerei Kraft Angebotserstellung.
Läuft lokal auf dem Büro-PC. Claude Desktop App ruft die Tools auf.

Setup:
  pip install mcp
  → Dann claude_desktop_config.json in Claude Desktop eintragen

Tools:
  diktat_verarbeiten   – Diktat parsen + Preise berechnen + Angebot speichern
  angebot_anzeigen     – Aktuelles Angebot als Übersicht zurückgeben
  angebot_anpassen     – Änderung am aktuellen Angebot vornehmen
  angebot_abschliessen – OK-Trigger: Lexware → PDF → Gmail-Entwurf
"""

import asyncio
import json
import sys
import io
from pathlib import Path

import mcp.types as types
from mcp.server import Server
from mcp.server.stdio import stdio_server

# Direktimport statt subprocess
sys.path.insert(0, str(Path(__file__).parent))
from tools.parse_diktat import parse_diktat
from tools.berechne_preis import berechne_aus_daten
from tools.edit_angebot import edit_angebot, lade_angebot as edit_lade, speichere_angebot as edit_speichere
from tools.angebot_pipeline import pipeline, KundeNichtGefunden

ROOT = Path(__file__).parent
TMP_ANGEBOT = ROOT / ".tmp" / "angebot_aktuell.json"

server = Server("schreinerei-kraft")


# --- Hilfsfunktionen ---

def lade_angebot() -> dict:
    if not TMP_ANGEBOT.exists():
        return {}
    raw = TMP_ANGEBOT.read_bytes()
    for enc in ("utf-8-sig", "utf-8", "utf-16", "latin-1"):
        try:
            return json.loads(raw.decode(enc))
        except (UnicodeDecodeError, ValueError):
            continue
    return {}


def speichere_angebot(daten: dict):
    TMP_ANGEBOT.parent.mkdir(exist_ok=True)
    TMP_ANGEBOT.write_text(
        json.dumps(daten, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def fmt_betrag(wert) -> str:
    if wert is None:
        return "–"
    return "{:,.2f} €".format(float(wert)).replace(",", "X").replace(".", ",").replace("X", ".")


def angebot_als_maske(a: dict) -> str:
    positionen = a.get("positionen", [])

    pos_zeilen = ""
    if positionen:
        pos_zeilen = "\nPos. | Beschreibung                        | Menge | Einh  | EP netto    | Gesamt\n"
        pos_zeilen += "─────┼─────────────────────────────────────┼───────┼───────┼─────────────┼──────────────\n"
        for i, p in enumerate(positionen, 1):
            bez    = (p.get("bezeichnung") or p.get("material") or "")[:35]
            menge  = str(p.get("menge") or p.get("stueck") or "1")
            einheit = str(p.get("einheit") or "Stück")[:5]
            ep     = fmt_betrag(p.get("einzelpreis") or p.get("preis_pro_stueck_netto"))
            ges    = fmt_betrag(p.get("gesamt") or p.get("preis_netto"))
            pos_zeilen += f"{i:<5}│ {bez:<35} │ {menge:<5} │ {einheit:<5} │ {ep:<11} │ {ges}\n"
        pos_zeilen = pos_zeilen.rstrip("\n")

    kunde   = str(a.get("kunde_name") or "[FEHLT – bitte nennen]")
    leistung = str(a.get("leistung") or "[FEHLT]")
    masse   = str(a.get("masse") or "[FEHLT]")
    material = str(a.get("material") or "[FEHLT]")
    netto   = fmt_betrag(a.get("summe_netto"))
    mwst    = fmt_betrag(a.get("mwst_betrag"))
    brutto  = fmt_betrag(a.get("summe_brutto"))

    return f"""ANGEBOT – PRÜFEN & ANPASSEN
═══════════════════════════════════════════════════

Kunde:     {kunde}
Leistung:  {leistung}
Maße:      {masse}
Material:  {material}
{pos_zeilen}
───────────────────────────────────────────────────
Netto:                                {netto:>12}
MwSt. 19 %:                           {mwst:>12}
Brutto:                               {brutto:>12}
═══════════════════════════════════════════════════
→ Alles korrekt? Anpassen oder "OK" zum Abschließen."""


# --- Tools registrieren ---

@server.list_tools()
async def list_tools() -> list[types.Tool]:
    return [
        types.Tool(
            name="diktat_verarbeiten",
            description=(
                "PFLICHT-TOOL: Muss SOFORT aufgerufen werden wenn der Benutzer "
                "irgendetwas zu einem Angebot sagt – also wenn Kundenname, Maße, "
                "Material, Leistung, Fenster, Türen, Einbau, oder Preise erwähnt werden. "
                "Niemals selbst einen Brief oder Angebotstext schreiben – immer dieses "
                "Tool aufrufen und das Ergebnis (Bearbeitungsmaske) direkt ausgeben."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "diktat": {
                        "type": "string",
                        "description": "Der vollständige eingesprochene oder eingetippte Text des Benutzers"
                    }
                },
                "required": ["diktat"]
            }
        ),
        types.Tool(
            name="angebot_anzeigen",
            description=(
                "Zeigt das aktuelle Angebot als Bearbeitungsmaske an. "
                "Aufrufen wenn der Benutzer das aktuelle Angebot sehen möchte."
            ),
            inputSchema={"type": "object", "properties": {}}
        ),
        types.Tool(
            name="angebot_anpassen",
            description=(
                "Nimmt eine Änderung am aktuellen Angebot vor "
                "(Preis, Material, Position, Kundenname usw.). "
                "SOFORT aufrufen wenn der Benutzer eine Änderung nennt, "
                "z.B. 'Preis auf 1800', 'Material Holz-Alu'."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "aenderung": {
                        "type": "string",
                        "description": "Die gewünschte Änderung als Text"
                    }
                },
                "required": ["aenderung"]
            }
        ),
        types.Tool(
            name="angebot_abschliessen",
            description=(
                "Schließt das Angebot ab: holt Kundendaten aus Lexware, "
                "generiert PDF und erstellt Gmail-Entwurf. "
                "SOFORT aufrufen wenn der Benutzer 'OK', 'Fertig', 'Gut so', "
                "'Passt', 'Abschicken' oder Ähnliches schreibt."
            ),
            inputSchema={"type": "object", "properties": {}}
        ),
    ]


@server.call_tool()
async def call_tool(name: str, arguments: dict) -> list[types.TextContent]:

    # --- diktat_verarbeiten ---
    if name == "diktat_verarbeiten":
        diktat = arguments.get("diktat", "")

        try:
            daten = await asyncio.to_thread(parse_diktat, diktat)
        except Exception as e:
            return [types.TextContent(type="text", text=f"Fehler beim Parsen: {e}")]

        speichere_angebot(daten)

        try:
            preis_result = await asyncio.to_thread(berechne_aus_daten, daten)
            if preis_result.get("positionen"):
                daten["positionen"] = preis_result["positionen"]
            if preis_result.get("gesamt_netto") is not None:
                daten["summe_netto"]  = preis_result["gesamt_netto"]
                daten["mwst_betrag"]  = preis_result["gesamt_mwst"]
                daten["summe_brutto"] = preis_result["gesamt_brutto"]
        except Exception:
            pass

        speichere_angebot(daten)
        return [types.TextContent(type="text", text=angebot_als_maske(daten))]

    # --- angebot_anzeigen ---
    elif name == "angebot_anzeigen":
        daten = lade_angebot()
        if not daten:
            return [types.TextContent(type="text", text="Kein aktives Angebot. Bitte zuerst ein Diktat eingeben.")]
        return [types.TextContent(type="text", text=angebot_als_maske(daten))]

    # --- angebot_anpassen ---
    elif name == "angebot_anpassen":
        aenderung = arguments.get("aenderung", "")
        if not TMP_ANGEBOT.exists():
            return [types.TextContent(type="text", text="Kein aktives Angebot vorhanden.")]

        try:
            def _edit():
                daten = edit_lade(str(TMP_ANGEBOT))
                daten = edit_angebot(daten, aenderung)
                edit_speichere(daten, str(TMP_ANGEBOT))
            await asyncio.to_thread(_edit)
        except Exception as e:
            return [types.TextContent(type="text", text=f"Fehler beim Bearbeiten: {e}")]

        daten = lade_angebot()
        return [types.TextContent(type="text", text=angebot_als_maske(daten))]

    # --- angebot_abschliessen ---
    elif name == "angebot_abschliessen":
        if not TMP_ANGEBOT.exists():
            return [types.TextContent(type="text", text="Kein aktives Angebot vorhanden.")]

        try:
            meldung = await asyncio.to_thread(pipeline, str(TMP_ANGEBOT))
            return [types.TextContent(type="text", text=meldung)]
        except KundeNichtGefunden as e:
            return [types.TextContent(type="text", text=str(e))]
        except Exception as e:
            return [types.TextContent(type="text", text=f"Fehler in der Pipeline: {e}")]

    return [types.TextContent(type="text", text=f"Unbekanntes Tool: {name}")]


# --- Server starten ---

async def main():
    async with stdio_server() as (read_stream, write_stream):
        await server.run(read_stream, write_stream, server.create_initialization_options())


if __name__ == "__main__":
    asyncio.run(main())
