# EU-Regulierungs-Assistent

*[English version below](#eu-regulation-assistant)*

Ein KI-Assistent, der Fragen zum **EU AI Act** und zu **DORA** (Digital Operational Resilience Act) beantwortet. Er antwortet nur auf Basis der Gesetzestexte, nennt die verwendeten Artikel und soll offen sagen, wenn er keine Antwort findet.

![Weboberfläche mit einer Frage zu Chatbots, der Antwort und der Quelle AI Act Artikel 50](bilder/screenshot.png)

## So funktioniert es

Das Projekt nutzt **RAG** (Retrieval-Augmented Generation): erst suchen, dann antworten.

1. **Zerlegen** (`texte_zerlegen.py`): Die PDFs werden nach Artikeln und Absätzen in 985 Abschnitte geteilt.
2. **Suchen** (`suche.py`): Zwei lokale Verfahren finden die fünf passendsten Artikel. Die Suche nach Bedeutung (Embeddings) erkennt Umschreibungen, die Stichwortsuche (TF-IDF) erkennt Fachbegriffe. Beide Ranglisten werden kombiniert (Reciprocal Rank Fusion).
3. **Antworten** (`antwort.py`): Claude bekommt die Frage und die vollständigen Artikel und muss jede Aussage belegen.
4. **Anzeigen** (`app.py`): Die Weboberfläche zeigt Antwort und Quellen. Jeder Artikel lässt sich zum Nachprüfen aufklappen.

## Starten (macOS)

Voraussetzungen: Python 3.14 und ein eigener API-Schlüssel aus der [Claude Console](https://platform.claude.com) (kostenpflichtig, mit Claude Haiku 5.5 rund 0,2 US-Cent pro Frage).

```bash
git clone https://github.com/alexbussola/eu-regulierung-assistent.git
cd eu-regulierung-assistent
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt

cp .env.example .env           # danach den API-Schlüssel in .env eintragen
python texte_zerlegen.py       # zerlegt die PDFs in Abschnitte
streamlit run app.py           # öffnet die Weboberfläche
```

Beim ersten Start wird das Suchmodell heruntergeladen (rund 500 MB). Das Claude-Modell lässt sich in der `.env` umstellen.

## Ergebnis der Testfragen

Zu 20 Fragen in Alltagssprache wurde vorab der Artikel festgelegt, der die Antwort enthält. Mit den **Testfragen** wurden Schwächen der ersten Suche gefunden. Die **Kontrollfragen** entstanden vor der Verbesserung und wurden danach nicht mehr geändert.

| Richtiger Artikel unter den ersten 5 | Testfragen | Kontrollfragen | Gesamt |
|---|---|---|---|
| Nur Bedeutung (erste Version) | 8 von 10 | 7 von 10 | 15 von 20 |
| Nur Stichworte | 7 von 10 | 7 von 10 | 14 von 20 |
| **Kombiniert (aktuelle Version)** | **9 von 10** | **7 von 10** | **16 von 20** |

In den fertigen Antworten (Claude Haiku 5.5) wurde der richtige Artikel ebenfalls bei **16 von 20** Fragen als Quelle genannt. Alle vier Fehler entstanden in der Suche: Der richtige Artikel war dort nicht unter den ersten fünf.

Der Unterschied zwischen 15 und 16 ist klein und kann Zufall sein. Gemessen wird nur, ob die richtige Quelle genannt wird, nicht ob jede Aussage stimmt.

```bash
python testen.py                 # nur die Suche, kostenlos
python testen.py --mit-claude    # auch die Antworten, rund 4 US-Cent
```

## Grenzen

- **Keine Rechtsberatung.** Antworten können falsch oder unvollständig sein und müssen am Gesetzestext geprüft werden.
- **Quellen garantieren keine Vollständigkeit.** Findet die Suche den entscheidenden Artikel nicht, fehlt er auch in der Antwort.
- **Nur zwei Gesetze.** Technische Standards fehlen. DORA regelt zum Beispiel die genauen Meldefristen für IT-Vorfälle nicht selbst.
- **Fester Stand.** Verwendet werden konsolidierte Fassungen (AI Act: 27.07.2026, DORA: 27.12.2022). Rechtlich verbindlich ist nur das Amtsblatt der EU.
- **Nur für den eigenen Rechner.** Es gibt keine Anmeldung und kein Limit pro Nutzer.
- **Datenschutz:** Die Suche läuft lokal, aber Frage und gefundene Artikel werden an die Claude-API geschickt. Keine vertraulichen Daten eingeben.

## Hinweis

Dieses Lernprojekt ist mit Unterstützung von KI (Claude) entstanden. Gesetzestexte: [EUR-Lex](https://eur-lex.europa.eu), © Europäische Union.

---

# EU Regulation Assistant

An AI assistant that answers questions about the **EU AI Act** and **DORA** (Digital Operational Resilience Act). It answers only from the legal texts, cites the articles it used and is instructed to say so when it finds no answer. The interface, code comments and legal texts are in German.

## How it works

The project uses **RAG** (retrieval-augmented generation): search first, then answer.

1. **Split** (`texte_zerlegen.py`): the PDFs are split by article and paragraph into 985 chunks.
2. **Search** (`suche.py`): two local methods find the five best matching articles. Semantic search (embeddings) handles paraphrases, keyword search (TF-IDF) handles technical terms. The two rankings are combined with reciprocal rank fusion.
3. **Answer** (`antwort.py`): Claude receives the question and the full articles and has to support every statement with a citation.
4. **Display** (`app.py`): the web interface shows the answer and its sources. Each article can be expanded and checked.

## How to run it (macOS)

You need Python 3.14 and your own API key from the [Claude Console](https://platform.claude.com) (paid, about 0.2 US cents per question with Claude Haiku 5.5).

```bash
git clone https://github.com/alexbussola/eu-regulierung-assistent.git
cd eu-regulierung-assistent
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt

cp .env.example .env           # then add your API key to .env
python texte_zerlegen.py       # splits the PDFs into chunks
streamlit run app.py           # opens the web interface
```

The search model (about 500 MB) is downloaded on first start. The Claude model can be changed in `.env`.

## Test results

For 20 everyday-language questions, the article containing the answer was defined in advance. The **test questions** revealed weaknesses in the first search version. The **control questions** were written before the improvement and not changed afterwards.

| Correct article in the top 5 | Test questions | Control questions | Total |
|---|---|---|---|
| Semantic only (first version) | 8 of 10 | 7 of 10 | 15 of 20 |
| Keywords only | 7 of 10 | 7 of 10 | 14 of 20 |
| **Combined (current version)** | **9 of 10** | **7 of 10** | **16 of 20** |

The final answers (Claude Haiku 5.5) also cited the correct article for **16 of 20** questions. All four errors came from the search step, where the correct article was not in the top five.

The difference between 15 and 16 is small and may be due to chance. The test only checks whether the correct source is cited, not whether every statement is right.

## Limitations

- **Not legal advice.** Answers can be wrong or incomplete and must be checked against the legal text.
- **Citations do not guarantee completeness.** If the search misses the key article, the answer misses it too.
- **Two laws only.** Technical standards are not included. DORA itself, for example, does not set the exact reporting deadlines for IT incidents.
- **Fixed versions.** The project uses consolidated texts (AI Act: 27 July 2026, DORA: 27 December 2022). Only the Official Journal of the EU is legally binding.
- **Local use only.** There is no login and no per-user limit.
- **Privacy:** the search runs locally, but the question and the retrieved articles are sent to the Claude API. Do not enter confidential data.

## Note

This learning project was built with the help of AI (Claude). Legal texts: [EUR-Lex](https://eur-lex.europa.eu), © European Union.
