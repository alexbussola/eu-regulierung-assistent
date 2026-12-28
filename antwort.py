"""Schritt 4: Frage beantworten mit Claude, nur auf Basis der Gesetzestexte.

Ablauf (RAG): passende Artikel suchen -> Artikel und Frage an Claude schicken
-> Antwort mit Quellenangabe ausgeben.

Starten mit: python antwort.py "Welche Pflichten hat eine Bank bei einem IT-Vorfall?"
"""

import os
import re
import sys

import anthropic
from dotenv import load_dotenv
from sentence_transformers import SentenceTransformer

from suche import MODELL_NAME, abschnitte_laden, embeddings_laden, suchen

# Liest den API-Schlüssel und den Modellnamen aus der Datei .env.
load_dotenv()
CLAUDE_MODELL = os.getenv("CLAUDE_MODELL", "claude-haiku-5-5")

ANZAHL_ARTIKEL = 5  # so viele Artikel bekommt Claude zu lesen

# Preise in US-Dollar pro 1 Million Tokens: (Eingabe, Ausgabe), Stand Dez. 2026
PREISE = {
    "claude-haiku-5-5": (0.10, 0.50),
    "claude-sonnet-5-6": (2.00, 10.00),
}

# Die festen Spielregeln für Claude (System-Prompt)
ANWEISUNG = """Du beantwortest Fragen zum EU AI Act und zu DORA.

Regeln:
1. Verwende nur die Artikel, die in der Nachricht stehen. Nutze kein anderes Wissen.
2. Belege jede Aussage direkt dahinter in eckigen Klammern, genau in dieser Form:
   [DORA, Artikel 19 Absatz 4] oder [AI Act, Anhang III].
   Nenne höchstens Absatz und Buchstabe, aber keine Unterabsätze.
3. Nicht jeder Artikel passt zur Frage. Lass unpassende Artikel weg.
4. Steht die Antwort nicht in den Artikeln, schreibe:
   "Dazu finde ich in den vorliegenden Artikeln keine Antwort." Rate nicht.
   Ist nur ein Teil beantwortbar, sage klar, welcher Teil offen bleibt.
5. Antworte auf Deutsch, kurz und verständlich, ohne Rechtsberatung zu geben."""


def ganzer_artikel(treffer, abschnitte):
    """Setzt aus allen Abschnitten wieder den vollständigen Artikel zusammen."""
    return "\n".join(
        a["text"] for a in abschnitte
        if a["gesetz"] == treffer["gesetz"] and a["artikel"] == treffer["artikel"]
    )


def nachricht_bauen(frage, treffer_liste, abschnitte):
    """Baut die Nachricht an Claude: zuerst die Artikel, dann die Frage."""
    teile = []
    for t in treffer_liste:
        teile.append(
            f'<artikel quelle="{t["gesetz"]}, {t["artikel"]}" titel="{t["titel"]}">\n'
            f"{ganzer_artikel(t, abschnitte)}\n</artikel>"
        )
    return "\n\n".join(teile) + f"\n\nFrage: {frage}"


def zitierte_quellen(antwort_text, treffer_liste):
    """Gibt die Treffer zurück, die Claude in der Antwort wirklich nennt."""
    # \b = Wortgrenze, damit "Artikel 1" nicht auch auf "Artikel 19" passt.
    return [
        t for t in treffer_liste
        if re.search(rf"{t['gesetz']}, {t['artikel']}\b", antwort_text)
    ]


def frage_beantworten(frage, such_modell, abschnitte, embeddings):
    """Der komplette Ablauf: suchen, Claude fragen, Quellen bestimmen."""
    treffer_liste = suchen(frage, such_modell, abschnitte, embeddings, ANZAHL_ARTIKEL)

    # Der Client findet den Schlüssel selbst in ANTHROPIC_API_KEY.
    client = anthropic.Anthropic()
    ergebnis = client.messages.create(
        model=CLAUDE_MODELL,
        max_tokens=4000,                      # Obergrenze für die Antwortlänge
        output_config={"effort": "low"},      # wenig Nachdenken = günstiger
        system=ANWEISUNG,
        messages=[{
            "role": "user",
            "content": nachricht_bauen(frage, treffer_liste, abschnitte),
        }],
    )
    # Die Antwort kann aus mehreren Blöcken bestehen, wir brauchen nur den Text.
    text = "".join(block.text for block in ergebnis.content if block.type == "text")
    if ergebnis.stop_reason == "refusal":
        text = "Claude hat diese Frage aus Sicherheitsgründen nicht beantwortet."
    if ergebnis.stop_reason == "max_tokens":
        text += "\n\n(Hinweis: Die Antwort wurde wegen der Länge abgeschnitten.)"

    # Kosten schätzen; bei einem unbekannten Modell steht hier None.
    kosten = None
    if CLAUDE_MODELL in PREISE:
        preis_eingabe, preis_ausgabe = PREISE[CLAUDE_MODELL]
        kosten = (ergebnis.usage.input_tokens * preis_eingabe
                  + ergebnis.usage.output_tokens * preis_ausgabe) / 1_000_000

    return {
        "text": text,
        "treffer": treffer_liste,
        "quellen": zitierte_quellen(text, treffer_liste),
        "kosten": kosten,
    }


def main():
    if len(sys.argv) < 2:
        print('Bitte eine Frage angeben, z. B.: python antwort.py "Was ist ein KI-System?"')
        return
    if not os.getenv("ANTHROPIC_API_KEY"):
        print("Kein API-Schlüssel gefunden. Bitte in der Datei .env eintragen.")
        return
    frage = sys.argv[1]

    such_modell = SentenceTransformer(MODELL_NAME)
    abschnitte = abschnitte_laden()
    embeddings = embeddings_laden(such_modell, abschnitte)
    ergebnis = frage_beantworten(frage, such_modell, abschnitte, embeddings)

    print(f"\nFrage: {frage}\n\n{ergebnis['text']}\n")
    print("Verwendete Quellen:")
    for q in ergebnis["quellen"]:
        print(f"- {q['gesetz']}, {q['artikel']}: {q['titel']} (PDF ab Seite {q['seite']})")
    if not ergebnis["quellen"]:
        print("- keine")
    if ergebnis["kosten"] is not None:
        print(f"\nModell: {CLAUDE_MODELL}, Kosten: ca. {ergebnis['kosten'] * 100:.3f} US-Cent")


if __name__ == "__main__":
    main()
