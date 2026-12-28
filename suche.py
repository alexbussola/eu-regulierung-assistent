"""Schritt 3: Lokale Suche nach passenden Artikeln.

Ein kleines Sprachmodell wandelt jeden Abschnitt und die Frage in Zahlenreihen
um (Embeddings). Texte mit ähnlicher Bedeutung bekommen ähnliche Zahlen. Die
Suche läuft komplett auf dem eigenen Rechner und kostet nichts.

Starten mit: python suche.py "Welche Pflichten hat eine Bank bei einem IT-Vorfall?"
"""

import json
import os
import sys

import numpy as np
from sentence_transformers import SentenceTransformer

ABSCHNITTE_DATEI = "daten/abschnitte.json"
EMBEDDINGS_DATEI = "daten/embeddings.npy"

# Kleines, mehrsprachiges Modell. Wird beim ersten Start heruntergeladen.
MODELL_NAME = "intfloat/multilingual-e5-small"


def abschnitte_laden():
    """Lädt die Abschnitte, die texte_zerlegen.py erstellt hat."""
    with open(ABSCHNITTE_DATEI, encoding="utf-8") as datei:
        return json.load(datei)


def embeddings_laden(modell, abschnitte):
    """Lädt die gespeicherten Embeddings oder berechnet sie neu.

    Das Ergebnis ist eine Tabelle: eine Zeile pro Abschnitt, 384 Zahlen breit.
    """
    # Nur neu rechnen, wenn die Datei fehlt oder älter ist als die Abschnitte.
    if (os.path.exists(EMBEDDINGS_DATEI)
            and os.path.getmtime(EMBEDDINGS_DATEI) > os.path.getmtime(ABSCHNITTE_DATEI)):
        return np.load(EMBEDDINGS_DATEI)

    print("Berechne Embeddings (nur beim ersten Mal nötig) ...")
    # Dieses Modell erwartet "passage: " vor Texten und "query: " vor Fragen.
    # Gesetz und Titel kommen dazu, damit auch der Zusammenhang zählt.
    texte = [
        f"passage: {a['gesetz']}, {a['artikel']}, {a['titel']}: {a['text']}"
        for a in abschnitte
    ]
    embeddings = modell.encode(texte, normalize_embeddings=True, show_progress_bar=True)
    np.save(EMBEDDINGS_DATEI, embeddings)
    return embeddings


def suchen(frage, modell, abschnitte, embeddings, anzahl=5):
    """Gibt die besten Treffer zurück, höchstens einen pro Artikel."""
    frage_embedding = modell.encode("query: " + frage, normalize_embeddings=True)

    # Kosinus-Ähnlichkeit: je höher die Punktzahl, desto ähnlicher die Bedeutung.
    # @ vergleicht die Frage mit allen Abschnitten auf einmal.
    punkte = embeddings @ frage_embedding

    treffer = []
    schon_dabei = set()
    for nummer in np.argsort(-punkte):  # vom besten zum schlechtesten Abschnitt
        abschnitt = abschnitte[nummer]
        artikel = (abschnitt["gesetz"], abschnitt["artikel"])
        if artikel in schon_dabei:
            continue
        schon_dabei.add(artikel)
        treffer.append({**abschnitt, "punkte": float(punkte[nummer])})
        if len(treffer) == anzahl:
            break
    return treffer


def main():
    if len(sys.argv) < 2:
        print('Bitte eine Frage angeben, z. B.: python suche.py "Was ist ein KI-System?"')
        return
    frage = sys.argv[1]

    modell = SentenceTransformer(MODELL_NAME)
    abschnitte = abschnitte_laden()
    embeddings = embeddings_laden(modell, abschnitte)

    print(f"\nFrage: {frage}\n")
    for platz, t in enumerate(suchen(frage, modell, abschnitte, embeddings), start=1):
        absatz = f" Absatz {t['absatz']}" if t["absatz"] else ""
        print(f"{platz}. {t['gesetz']}, {t['artikel']}{absatz} ({t['punkte']:.3f})")
        print(f"   {t['titel']}")


if __name__ == "__main__":
    main()
