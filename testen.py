"""Schritt 6: Prüfen, wie oft die richtige Quelle gefunden wird.

Zu jeder Frage ist der Artikel festgelegt, der die Antwort enthält.
- testfragen.json:     damit wurden Schwächen der ersten Suche gefunden
- kontrollfragen.json: neue Fragen, geschrieben vor der Verbesserung

Gemessen werden zwei Dinge:
1. Suche:  Auf welchem Platz steht der erwartete Artikel? (kostenlos)
2. Claude: Nennt die fertige Antwort den Artikel als Quelle? (kostet etwas)

Starten mit: python testen.py                (nur Suche)
             python testen.py --mit-claude   (Suche und Antworten)
"""

import json
import sys

from antwort import ANZAHL_ARTIKEL, CLAUDE_MODELL, frage_beantworten
from suche import index_laden, suchen

FRAGEN_DATEIEN = ["testfragen.json", "kontrollfragen.json"]
VERFAHREN = ["bedeutung", "stichwort", "hybrid"]


def quelle(treffer):
    """Macht aus einem Treffer einen Namen wie "DORA, Artikel 19"."""
    return f"{treffer['gesetz']}, {treffer['artikel']}"


def platz_finden(erwartet, treffer_liste):
    """Gibt den Platz des erwarteten Artikels in der Trefferliste zurück."""
    return [quelle(t) for t in treffer_liste].index(erwartet) + 1


def suche_testen(fragen, index):
    """Test 1: Vergleicht, wie gut die drei Suchverfahren abschneiden."""
    print("Platz des erwarteten Artikels je Suchverfahren:\n")
    print("Bedeutung  Stichwort  Hybrid  Erwartet / Frage")
    gefunden = dict.fromkeys(VERFAHREN, 0)
    for test in fragen:
        plaetze = []
        for verfahren in VERFAHREN:
            # anzahl=None: alle Artikel zurückgeben, damit jeder Platz sichtbar ist
            treffer_liste = suchen(test["frage"], index, None, verfahren)
            platz = platz_finden(test["erwartet"], treffer_liste)
            plaetze.append(platz)
            gefunden[verfahren] += platz <= ANZAHL_ARTIKEL
        print(f"{plaetze[0]:>9}  {plaetze[1]:>9}  {plaetze[2]:>6}  "
              f"{test['erwartet']} / {test['frage']}")

    print(f"\nUnter den ersten {ANZAHL_ARTIKEL}:")
    for verfahren in VERFAHREN:
        print(f"  {verfahren:<10} {gefunden[verfahren]} von {len(fragen)}")


def claude_testen(fragen, index):
    """Test 2: Nennt die Antwort den richtigen Artikel als Quelle?"""
    print(f"\nAntworten mit {CLAUDE_MODELL}:")
    richtig = 0
    kosten = 0
    for test in fragen:
        ergebnis = frage_beantworten(test["frage"], index)
        genannt = [quelle(q) for q in ergebnis["quellen"]]
        ok = test["erwartet"] in genannt
        richtig += ok
        kosten += ergebnis["kosten"] or 0
        print(f"{'richtig' if ok else 'FALSCH':<8} {test['frage']}")
        print(f"         erwartet: {test['erwartet']} | genannt: {'; '.join(genannt) or 'keine'}")
    print(f"\nRichtige Quelle genannt: {richtig} von {len(fragen)}")
    print(f"Kosten: ca. {kosten * 100:.2f} US-Cent")


def main():
    index = index_laden()
    for dateiname in FRAGEN_DATEIEN:
        with open(dateiname, encoding="utf-8") as datei:
            fragen = json.load(datei)
        print(f"\n=== {dateiname} ===")
        suche_testen(fragen, index)
        if "--mit-claude" in sys.argv:
            claude_testen(fragen, index)


if __name__ == "__main__":
    main()
