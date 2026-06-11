import streamlit as st
import pandas as pd
from google import genai
from PIL import Image
import os
import time

if os.path.exists("logo.png"):
    icon = Image.open("logo.png")
else:
    icon = None

st.set_page_config(page_title="PierwszaPraca.pl", page_icon=icon, layout="wide")

try:
    with open("style.css", "r", encoding="utf-8") as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)
except FileNotFoundError:
    pass

try:
    api_key = st.secrets["GEMINI_API_KEY"]
except KeyError:
    st.error("Błąd: Brak klucza API.")
    st.stop()

if os.path.exists('jobs.csv'):
    df = pd.read_csv('jobs.csv')
    df = df.fillna('Nie podano')
else:
    df = pd.DataFrame(columns=['Firma', 'Branża', 'Stanowisko', 'Lokalizacja', 'Wymagania', 'Link'])

ascii_art = """
<div class="ascii-art">
   ( •_•) 
   / >💼 
</div>
"""
st.markdown(ascii_art, unsafe_allow_html=True)

st.title('PierwszaPraca.pl')

tab1, tab2, tab3, tab4 = st.tabs(["Szukaj Pracy (AI)", "O nas", "Opinie", "Dla Pracodawców"])

with tab1:
    st.write('Platforma dla studentów WSZYSTKICH kierunków. Znajdź idealne dopasowanie w swoim mieście!')

    lista_miast = ["Wszystkie", "Zdalnie", "Lublin", "Warszawa", "Kraków", "Wrocław", "Poznań", "Gdańsk", "Łódź"]
    wybrane_miasto = st.selectbox("Gdzie szukasz pracy lub stażu?", lista_miast)

    if wybrane_miasto == "Wszystkie":
        filtered_df = df
    else:
        filtered_df = df[df['Lokalizacja'].str.contains(wybrane_miasto, case=False, na=False)]

    st.subheader(f'Aktualne oferty ({wybrane_miasto}):')
    st.dataframe(
        filtered_df,
        column_config={"Link": st.column_config.LinkColumn("Aplikuj tutaj")},
        hide_index=True,
        use_container_width=True
    )

    st.divider()

    st.subheader('2. Pozwól AI znaleźć idealną ofertę')
    user_skills = st.text_area('Opisz siebie:', height=100)

    if st.button('Analizuj moje szanse (AI)'):
        if not user_skills:
            st.warning('Proszę, napisz coś o sobie!')
        elif filtered_df.empty:
            st.warning('Niestety, w tej chwili nie mamy ofert dla wybranego miasta.')
        else:
            client = genai.Client(api_key=api_key)
            jobs_text = filtered_df.to_string(index=False)
            
            prompt = f"""
            Jesteś profesjonalnym doradcą zawodowym. Analizujesz rynek pracy dla lokalizacji: {wybrane_miasto}.
            Oto aktualna baza dostępnych ofert z tej lokalizacji:
            {jobs_text}
            
            Profil studenta: "{user_skills}"
            
            Twoje zadanie:
            1. Przeanalizuj profil studenta i wybierz 1-2 najlepsze oferty z podanej bazy.
            2. Wyjaśnij krótko i profesjonalnie, dlaczego te oferty pasują do jego profilu.
            3. Jeśli studentowi brakuje jakiejś umiejętności wymaganej w ofercie, doradź mu, żeby się tego douczył.
            4. Dodaj na końcu linki do wybranych ofert.
            
            Odpowiadaj bezpośrednio do studenta, w profesjonalnym tonie, w języku polskim. Używaj formatowania Markdown.
            """
            
            with st.spinner('Sztuczna inteligencja analizuje Twój profil i oferty (to może chwilę potrwać)...'):
                success = False
                for attempt in range(10):
                    try:
                        response = client.models.generate_content(
                            model='gemini-2.5-flash',
                            contents=prompt
                        )
                        st.success('Gotowe! Oto Twoja spersonalizowana ścieżka kariery:')
                        st.markdown(response.text)
                        success = True
                        break
                    except Exception as e:
                        error_msg = str(e)
                        if '503' in error_msg or 'UNAVAILABLE' in error_msg:
                            time.sleep(5)
                        elif '429' in error_msg or 'RESOURCE_EXHAUSTED' in error_msg:
                            time.sleep(10)
                        else:
                            st.error(f'Wystąpił błąd: {error_msg}')
                            break
                if not success:
                    st.error("Przepraszamy, serwery AI są obecnie bardzo obciążone. Spróbuj ponownie później.")

with tab2:
    st.header("O nas")
    st.write("Jesteśmy zespołem, który wierzy, że szukanie pierwszej pracy nie musi być stresujące.")

with tab3:
    st.header("Opinie naszych użytkowników")
    st.info('"Dzięki PierwszaPraca.pl znalazłem staż w IT w zaledwie 3 dni. AI idealnie dopasowało moje podstawowe umiejętności Pythona do wymogów firmy!" — Michał, student Politechniki.')

with tab4:
    st.header("Strefa Pracodawcy")
    st.write("Szukasz młodych talentów? Zostaw nam swoją ofertę.")
    st.button("Dodaj ofertę pracy (Wkrótce)")