"""Schritt 5: Weboberfläche für den EU-Regulierungs-Assistenten.

Die ganze Logik steckt in suche.py und antwort.py. Diese Datei kümmert sich
nur um die Anzeige.

Starten mit: streamlit run app.py
"""

import os

import anthropic
import streamlit as st
from sentence_transformers import SentenceTransformer

from antwort import CLAUDE_MODELL, frage_beantworten, ganzer_artikel
from suche import MODELL_NAME, abschnitte_laden, embeddings_laden

BEISPIELE = [
    "Welche Pflichten hat eine Bank bei einem schweren IT-Vorfall?",
    "Welche KI-Praktiken sind verboten?",
    "Was muss im Vertrag mit einem Cloud-Anbieter stehen?",
]


# Streamlit führt dieses Skript bei jedem Klick neu aus. cache_resource merkt
# sich das Ergebnis, damit das Suchmodell nur einmal geladen wird.
@st.cache_resource(show_spinner="Suchmodell wird geladen ...")
def suche_vorbereiten():
    such_modell = SentenceTransformer(MODELL_NAME)
    abschnitte = abschnitte_laden()
    embeddings = embeddings_laden(such_modell, abschnitte)
    return such_modell, abschnitte, embeddings


def beispiel_uebernehmen(text):
    """Schreibt eine Beispielfrage in das Eingabefeld."""
    st.session_state.frage = text


def artikel_anzeigen(treffer, abschnitte):
    """Zeigt einen Artikel zum Aufklappen, damit man die Quelle prüfen kann."""
    with st.expander(f"{treffer['gesetz']}, {treffer['artikel']}: {treffer['titel']}"):
        st.caption(f"Im PDF ab Seite {treffer['seite']}")
        # st.text zeigt den Gesetzestext unverändert, ohne Formatierung.
        st.text(ganzer_artikel(treffer, abschnitte))


def ergebnis_anzeigen(ergebnis, abschnitte):
    """Zeigt die Antwort und darunter die Quellen."""
    st.markdown(ergebnis["text"])

    st.subheader("Quellen")
    if ergebnis["quellen"]:
        for treffer in ergebnis["quellen"]:
            artikel_anzeigen(treffer, abschnitte)
    else:
        st.write("Die Antwort stützt sich auf keinen Artikel.")

    # Offen zeigen, was die Suche sonst noch gefunden hat
    nicht_genutzt = [t for t in ergebnis["treffer"] if t not in ergebnis["quellen"]]
    if nicht_genutzt:
        namen = "; ".join(f"{t['gesetz']}, {t['artikel']}" for t in nicht_genutzt)
        st.caption(f"Gefunden, aber nicht verwendet: {namen}")

    if ergebnis["kosten"] is not None:
        st.caption(f"Modell: {CLAUDE_MODELL}, Kosten: ca. "
                   f"{ergebnis['kosten'] * 100:.2f} US-Cent")


st.set_page_config(page_title="EU-Regulierungs-Assistent")
st.title("EU-Regulierungs-Assistent")
st.write("Beantwortet Fragen zum EU AI Act und zu DORA und nennt die Artikel, "
         "auf denen die Antwort beruht.")

if not os.getenv("ANTHROPIC_API_KEY"):
    st.error("Kein API-Schlüssel gefunden. Bitte in der Datei .env eintragen.")
    st.stop()

such_modell, abschnitte, embeddings = suche_vorbereiten()

st.caption("Beispiele zum Anklicken:")
for beispiel in BEISPIELE:
    st.button(beispiel, on_click=beispiel_uebernehmen, args=(beispiel,))

# In einem Formular wird erst beim Absenden gefragt, nicht bei jeder Eingabe.
with st.form("frage_formular"):
    frage = st.text_input("Deine Frage", key="frage", max_chars=500)
    abgeschickt = st.form_submit_button("Frage stellen", type="primary")

if abgeschickt and frage.strip():
    try:
        with st.spinner("Artikel werden gesucht und ausgewertet ..."):
            ergebnis = frage_beantworten(frage, such_modell, abschnitte, embeddings)
        ergebnis_anzeigen(ergebnis, abschnitte)
    except anthropic.AuthenticationError:
        st.error("Der API-Schlüssel ist ungültig oder abgelaufen. Bitte die .env prüfen.")
    except anthropic.APIError as fehler:
        st.error(f"Claude ist gerade nicht erreichbar oder lehnt die Anfrage ab: {fehler}")

st.divider()
st.caption("Lernprojekt, keine Rechtsberatung. Antworten können Fehler enthalten. "
           "Stand der Texte: AI Act 27.07.2026, DORA 27.12.2022 (konsolidiert). "
           "Rechtlich verbindlich ist nur das Amtsblatt der EU.")
