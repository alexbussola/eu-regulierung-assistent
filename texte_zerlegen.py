"""Schritt 2: PDFs laden und nach Artikeln zerlegen.

Liest die beiden Gesetze aus dem Ordner "daten" und speichert sie als viele
kleine Abschnitte in daten/abschnitte.json. Jeder Abschnitt weiß, aus welchem
Gesetz, Artikel und Absatz er stammt.

Starten mit: python texte_zerlegen.py
"""

import json
import re

from pypdf import PdfReader

GESETZE = {
    "AI Act": "daten/ai_act.pdf",
    "DORA": "daten/dora.pdf",
}
ZIEL_DATEI = "daten/abschnitte.json"

# Ist ein Absatz länger als so viele Zeichen, wird er weiter geteilt.
MAX_ZEICHEN = 1200

# Suchmuster (reguläre Ausdrücke) für die Gliederung der Gesetze.
# ^ bedeutet Zeilenanfang, \d+ eine Zahl, [a-z]? ein möglicher Buchstabe (4a).
ARTIKEL = re.compile(r"^Artikel (\d+[a-z]?)$")
ANHANG = re.compile(r"^ANHANG ([IVX]+)$")
KAPITEL = re.compile(r"^(KAPITEL|ABSCHNITT) ")
ABSATZ = re.compile(r"^\((\d+[a-z]?)\) ")          # (1), (2), (1a)
PUNKT = re.compile(r"^([a-z]{1,2}\)|\d+\.) ")      # a), b), 1., 2.

# Zeilen, die nicht zum Gesetzestext gehören
KOPFZEILE = re.compile(r"^0\d{4}R\d{4} — ")        # steht oben auf jeder Seite
MARKIERUNG = re.compile(r"^[▼►]\w+( _+)?$")        # ▼M1 = geänderte Stelle
FUSSNOTE = re.compile(r"^\( \d+ \) ")              # "( 1 ) Verordnung ..."


def zeilen_lesen(pfad):
    """Liest ein PDF und gibt eine Liste aus (Seitenzahl, Zeile) zurück."""
    zeilen = []
    for seitenzahl, seite in enumerate(PdfReader(pfad).pages, start=1):
        for zeile in seite.extract_text().split("\n"):
            zeile = zeile.strip()
            if FUSSNOTE.match(zeile):
                break  # Fußnoten stehen unten: Rest der Seite überspringen
            if zeile and not KOPFZEILE.match(zeile) and not MARKIERUNG.match(zeile):
                zeilen.append((seitenzahl, zeile))
    return zeilen


def artikel_finden(zeilen):
    """Sammelt zu jedem Artikel und jedem Anhang die zugehörigen Zeilen."""
    artikel_liste = []
    aktuell = None  # None = wir sind gerade in keinem Artikel
    for seitenzahl, zeile in zeilen:
        treffer_artikel = ARTIKEL.match(zeile)
        treffer_anhang = ANHANG.match(zeile)
        if treffer_artikel or treffer_anhang:
            if treffer_artikel:
                name = "Artikel " + treffer_artikel.group(1)
            else:
                name = "Anhang " + treffer_anhang.group(1)
            aktuell = {"name": name, "seite": seitenzahl, "zeilen": []}
            artikel_liste.append(aktuell)
        elif KAPITEL.match(zeile):
            aktuell = None  # Kapitelüberschrift gehört zu keinem Artikel
        elif aktuell is not None:
            aktuell["zeilen"].append(zeile)
    return artikel_liste


def titel_abtrennen(zeilen):
    """Trennt die Überschrift (oft mehrere Zeilen) vom eigentlichen Text."""
    # Einfacher Fall: Alles vor Absatz (1) ist die Überschrift.
    for nummer, zeile in enumerate(zeilen[:5]):
        if zeile.startswith("(1) "):
            return zeilen_verbinden(zeilen[:nummer]), zeilen[nummer:]

    # Kein Absatz (1): Die Überschrift geht weiter, solange die Zeile voll ist
    # oder mitten im Satz endet.
    ende = 1
    while ende < len(zeilen) and not PUNKT.match(zeilen[ende]):
        vorige = zeilen[ende - 1]
        if len(vorige) > 60 or vorige.endswith((",", " und", " mit", " die")):
            ende += 1
        else:
            break
    return zeilen_verbinden(zeilen[:ende]), zeilen[ende:]


def zeilen_verbinden(zeilen):
    """Macht aus einzelnen PDF-Zeilen Fließtext und entfernt Silbentrennung."""
    text = "\n".join(zeilen)
    text = text.replace("\u00ad\n", "")                       # "Anfor-|derung"
    text = re.sub(r"-\n(?!und |oder |sowie |bzw)", "-", text)  # "KI-|Systeme"
    return text.replace("\n", " ")


def in_abschnitte_teilen(zeilen):
    """Teilt einen Artikel in Absätze und lange Absätze in kleinere Stücke.

    Gibt eine Liste aus (Absatznummer, Text) zurück.
    """
    stuecke = []
    absatz = None
    gesammelt = []
    for zeile in zeilen:
        neuer_absatz = ABSATZ.match(zeile)
        # Lange Absätze nur an sinnvollen Stellen teilen: vor a), b), 1., 2.
        # oder nach einem Satzende, nie mitten im Satz.
        zu_lang = len("\n".join(gesammelt)) > MAX_ZEICHEN
        gute_stelle = PUNKT.match(zeile) or (
            gesammelt and gesammelt[-1].endswith((".", ";", ":"))
        )
        if gesammelt and (neuer_absatz or (zu_lang and gute_stelle)):
            stuecke.append((absatz, zeilen_verbinden(gesammelt)))
            gesammelt = []
        if neuer_absatz:
            absatz = neuer_absatz.group(1)
        gesammelt.append(zeile)
    if gesammelt:
        stuecke.append((absatz, zeilen_verbinden(gesammelt)))
    return stuecke


def main():
    alle_abschnitte = []
    for gesetz, pfad in GESETZE.items():
        artikel_liste = artikel_finden(zeilen_lesen(pfad))
        anzahl_vorher = len(alle_abschnitte)
        for artikel in artikel_liste:
            titel, text_zeilen = titel_abtrennen(artikel["zeilen"])
            for absatz, text in in_abschnitte_teilen(text_zeilen):
                alle_abschnitte.append({
                    "gesetz": gesetz,
                    "artikel": artikel["name"],
                    "titel": titel,
                    "absatz": absatz,          # None, wenn es keine Absätze gibt
                    "seite": artikel["seite"],  # PDF-Seite, auf der er beginnt
                    "text": text,
                })
        anhaenge = sum(a["name"].startswith("Anhang") for a in artikel_liste)
        print(f"{gesetz}: {len(artikel_liste) - anhaenge} Artikel, "
              f"{anhaenge} Anhänge, "
              f"{len(alle_abschnitte) - anzahl_vorher} Abschnitte")

    with open(ZIEL_DATEI, "w", encoding="utf-8") as datei:
        json.dump(alle_abschnitte, datei, ensure_ascii=False, indent=2)
    print(f"Gespeichert in {ZIEL_DATEI}")

    # Ein Beispiel zum Nachprüfen
    for a in alle_abschnitte:
        if a["gesetz"] == "DORA" and a["artikel"] == "Artikel 19":
            print(f"\nBeispiel: {a['gesetz']}, {a['artikel']}, Absatz {a['absatz']}"
                  f" (PDF-Seite {a['seite']})\n{a['titel']}\n{a['text']}")
            break


if __name__ == "__main__":
    main()
