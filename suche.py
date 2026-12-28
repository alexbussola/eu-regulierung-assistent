"""Schritt 3 und 6: Lokale Suche nach passenden Artikeln.

Zwei Verfahren ergänzen sich (hybride Suche):
- Bedeutung:  Ein kleines Sprachmodell wandelt Texte in Zahlenreihen um
              (Embeddings). Ähnliche Bedeutung ergibt ähnliche Zahlen.
- Stichworte: TF-IDF zählt gemeinsame Wortteile. Seltene Wörter wie
              "Kreditwürdigkeit" zählen mehr als häufige wie "System".
Beide laufen auf dem eigenen Rechner und kosten nichts.

Starten mit: python suche.py "Welche Pflichten hat eine Bank bei einem IT-Vorfall?"
"""

import json
import os
import sys

import numpy as np
from sentence_transformers import SentenceTransformer
from sklearn.feature_extraction.text import TfidfVectorizer

ABSCHNITTE_DATEI = "daten/abschnitte.json"
EMBEDDINGS_DATEI = "daten/embeddings.npy"

# Kleines, mehrsprachiges Modell. Wird beim ersten Start heruntergeladen.
MODELL_NAME = "intfloat/multilingual-e5-small"

# Üblicher Standardwert beim Kombinieren von Ranglisten (siehe "suchen").
RRF_KONSTANTE = 60


def embeddings_laden(modell, texte):
    """Lädt die gespeicherten Embeddings oder berechnet sie neu.

    Das Ergebnis ist eine Tabelle: eine Zeile pro Abschnitt, 384 Zahlen breit.
    """
    # Nur neu rechnen, wenn die Datei fehlt oder älter ist als die Abschnitte.
    if (os.path.exists(EMBEDDINGS_DATEI)
            and os.path.getmtime(EMBEDDINGS_DATEI) > os.path.getmtime(ABSCHNITTE_DATEI)):
        return np.load(EMBEDDINGS_DATEI)

    print("Berechne Embeddings (nur beim ersten Mal nötig) ...")
    # Dieses Modell erwartet "passage: " vor Texten und "query: " vor Fragen.
    embeddings = modell.encode(["passage: " + text for text in texte],
                               normalize_embeddings=True, show_progress_bar=True)
    np.save(EMBEDDINGS_DATEI, embeddings)
    return embeddings


def index_laden():
    """Bereitet alles vor, was die Suche braucht, und gibt es gebündelt zurück."""
    with open(ABSCHNITTE_DATEI, encoding="utf-8") as datei:
        abschnitte = json.load(datei)

    # Gesetz und Titel kommen zum Text dazu, damit auch der Zusammenhang zählt.
    texte = [f"{a['gesetz']}, {a['artikel']}, {a['titel']}: {a['text']}" for a in abschnitte]

    modell = SentenceTransformer(MODELL_NAME)

    # Wortteile aus 3 bis 5 Buchstaben statt ganzer Wörter: So passt
    # "Kreditwürdigkeit" auch auf "Kreditwürdigkeitsprüfung".
    stichwort_zaehler = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5),
                                        sublinear_tf=True)
    return {
        "abschnitte": abschnitte,
        "modell": modell,
        "embeddings": embeddings_laden(modell, texte),
        "stichwort_zaehler": stichwort_zaehler,
        "stichwort_tabelle": stichwort_zaehler.fit_transform(texte),
    }


def rangliste(punkte, abschnitte):
    """Macht aus Punkten pro Abschnitt einen Platz pro Artikel.

    Für jeden Artikel zählt sein bester Abschnitt. Ergebnis zum Beispiel:
    {("DORA", "Artikel 19"): 1, ("DORA", "Artikel 23"): 2, ...}
    """
    plaetze = {}
    for nummer in np.argsort(-punkte):  # vom besten zum schlechtesten Abschnitt
        artikel = (abschnitte[nummer]["gesetz"], abschnitte[nummer]["artikel"])
        if artikel not in plaetze:
            plaetze[artikel] = len(plaetze) + 1
    return plaetze


def suchen(frage, index, anzahl=5, verfahren="hybrid"):
    """Gibt die besten Artikel zurück.

    verfahren: "bedeutung", "stichwort" oder "hybrid" (beides kombiniert)
    """
    abschnitte = index["abschnitte"]

    # Kosinus-Ähnlichkeit: @ vergleicht die Frage mit allen Abschnitten auf einmal.
    frage_embedding = index["modell"].encode("query: " + frage, normalize_embeddings=True)
    bedeutung = rangliste(index["embeddings"] @ frage_embedding, abschnitte)

    frage_stichworte = index["stichwort_zaehler"].transform([frage])
    stichwort_punkte = (index["stichwort_tabelle"] @ frage_stichworte.T).toarray().ravel()
    stichwort = rangliste(stichwort_punkte, abschnitte)

    # Die Punkte beider Verfahren sind nicht vergleichbar, die Plätze schon.
    # Reciprocal Rank Fusion: Jeder Platz gibt 1 / (60 + Platz) Punkte, vordere
    # Plätze also mehr. Wer in beiden Listen weit vorne steht, gewinnt.
    if verfahren == "bedeutung":
        listen = [bedeutung]
    elif verfahren == "stichwort":
        listen = [stichwort]
    else:
        listen = [bedeutung, stichwort]
    gesamt = {
        artikel: sum(1 / (RRF_KONSTANTE + liste[artikel]) for liste in listen)
        for artikel in bedeutung
    }
    beste = sorted(gesamt, key=gesamt.get, reverse=True)[:anzahl]

    treffer = []
    for gesetz, name in beste:
        # Titel und Seite stehen in jedem Abschnitt des Artikels: der erste reicht.
        erster = next(a for a in abschnitte if a["gesetz"] == gesetz and a["artikel"] == name)
        treffer.append({
            "gesetz": gesetz,
            "artikel": name,
            "titel": erster["titel"],
            "seite": erster["seite"],
            "platz_bedeutung": bedeutung[(gesetz, name)],
            "platz_stichwort": stichwort[(gesetz, name)],
        })
    return treffer


def main():
    if len(sys.argv) < 2:
        print('Bitte eine Frage angeben, z. B.: python suche.py "Was ist ein KI-System?"')
        return
    frage = sys.argv[1]
    index = index_laden()

    print(f"\nFrage: {frage}\n")
    for platz, t in enumerate(suchen(frage, index), start=1):
        print(f"{platz}. {t['gesetz']}, {t['artikel']}: {t['titel']}")
        print(f"   Bedeutung: Platz {t['platz_bedeutung']}, "
              f"Stichworte: Platz {t['platz_stichwort']}")


if __name__ == "__main__":
    main()
